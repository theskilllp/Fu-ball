import os,json,math,datetime as dt
import traceback
from pathlib import Path
import requests
from model import evaluate, distributions, choose, top, fit
LEAGUES={'BL1':'Bundesliga','PL':'Premier League','PD':'La Liga','SA':'Serie A','FL1':'Ligue 1','CL':'Champions League'}
ALIASES={'bayern munich':'bayern munich','bayern munchen':'bayern munich','bayern münchen':'bayern munich'}
def norm(s):
 import unicodedata,re
 s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()
 return re.sub(r'[^a-z0-9]','',s)
def predict(rows,h,a):
 # Recency-weighted, shrunk home/away scoring rates.
 now=max(r[0] for r in rows); weights=[2**(-max(0,(now-r[0]).days)/180) for r in rows]
 def avg(idx,team=None,side=None,prior=1.3):
  pairs=[(r[idx],w) for r,w in zip(rows,weights) if team is None or r[side]==team]
  k=5 if team is not None else 0
  return (sum(v*w for v,w in pairs)+k*prior)/(sum(w for _,w in pairs)+k)
 mh,ma=avg(3),avg(4)
 x=max(.15,min(5,avg(3,h,1,mh)*avg(3,a,2,mh)/max(.1,mh)))
 y=max(.15,min(5,avg(4,a,2,ma)*avg(4,h,1,ma)/max(.1,ma)))
 p=[(i,j,math.exp(-x-y)*x**i*y**j/math.factorial(i)/math.factorial(j)) for i in range(16) for j in range(16)]
 return [{'score':f'{i}:{j}','p':round(v*100,2)} for i,j,v in sorted(p,key=lambda t:t[2],reverse=True)[:5]]
import csv, io, time
from zoneinfo import ZoneInfo
EXTRA={'TUR_1_super-lig':'Süper Lig','GER_CUP_dfb-pokal':'DFB-Pokal','UEFA_1_europa-league':'Europa League','UEFA_1_conference-league':'Conference League'}
BASE='https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data'
def parse(t): return dt.datetime.fromisoformat(t.replace('Z','+00:00'))
def fetch_csv(folder,kind,season):
 r=requests.get(f'{BASE}/{folder}/{kind}_{season}.csv',timeout=40); r.raise_for_status(); return list(csv.DictReader(io.StringIO(r.text)))
def turkey_history(yr, names):
 season=f'{yr%100:02d}{(yr+1)%100:02d}'
 r=requests.get(f'https://www.football-data.co.uk/mmz4281/{season}/T1.csv',timeout=40)
 r.raise_for_status()
 def key(name):
  return norm(name.replace('ı','i'))
 mapping={key(n):n for n in names}
 rows=[]
 for f in csv.DictReader(io.StringIO(r.content.decode('cp1252'))):
  try:
   day=dt.datetime.strptime(f['Date'],'%d/%m/%Y').date()
   h,a=mapping.get(key(f['HomeTeam'])),mapping.get(key(f['AwayTeam']))
   if h and a and h!=a: rows.append((day,h,a,int(f['FTHG']),int(f['FTAG'])))
  except (ValueError,TypeError,KeyError): continue
 if not rows: raise ValueError('Keine eindeutig zugeordneten historischen Spiele')
 return rows
def run():
 now=dt.datetime.now(dt.timezone.utc); key=os.getenv('FOOTBALL_DATA_KEY','').strip(); path=Path('predictions.json')
 old=json.loads(path.read_text()) if path.exists() else {}; archive=old.get('archive',{}); games=[]; warnings=[]; success=0; historical=old.get("backtest",{}); comparison=old.get("comparison",{})
 year=now.year if now.month>=7 else now.year-1; season=f'{year%100:02d}{(year+1)%100:02d}'
 for code,name in {**LEAGUES,**EXTRA}.items():
  try:
   rows=[]; fixtures=[]; finals={}; completed=[]; crests={}
   if code in LEAGUES:
    if not key: raise ValueError('FOOTBALL_DATA_KEY fehlt')
    time.sleep(7)
    r=requests.get(f'https://api.football-data.org/v4/competitions/{code}/matches',headers={'X-Auth-Token':key},timeout=40); r.raise_for_status()
    for f in r.json()['matches']:
     t=parse(f['utcDate']); h=f['homeTeam']['name']; a=f['awayTeam']['name']; g=f['score']['fullTime']; ident=f'{code}:{f["id"]}'
     if not h or not a: continue
     crests[h]=f['homeTeam'].get('crest'); crests[a]=f['awayTeam'].get('crest')
     if f['status']=='FINISHED' and t<now and g['home'] is not None and g['away'] is not None:
      # For cup matches, regularTime is needed if extra time or penalties occurred.
      if f['score'].get('duration') not in (None,'REGULAR'):
       g=f['score'].get('regularTime',{})
      if g.get('home') is not None and g.get('away') is not None:
       rows.append((t.date(),h,a,g['home'],g['away'])); finals[ident]=f'{g["home"]}:{g["away"]}'; completed.append((ident,t.date(),h,a,finals[ident]))
     elif f['status'] in ('TIMED','SCHEDULED'): fixtures.append((ident,t,h,a))
   else:
    for f in fetch_csv(code,'results',season):
     day=dt.date.fromisoformat(f['date']); h=f['home']; a=f['away']; ident=f'{code}:{day}:{h}:{a}'
     if day>=now.date() or not f.get('ft_home','').isdigit() or not f.get('ft_away','').isdigit(): continue
     x,y=int(f['ft_home']),int(f['ft_away']); rows.append((day,h,a,x,y)); finals[ident]=f'{x}:{y}'; completed.append((ident,day,h,a,finals[ident]))
    for f in fetch_csv(code,'fixtures',season):
     if not f.get('time'): continue
     day=dt.date.fromisoformat(f['date']); h=f['home']; a=f['away']; t=dt.datetime.fromisoformat(f"{day}T{f['time']}").replace(tzinfo=dt.timezone(dt.timedelta(hours=1)))
     fixtures.append((f'{code}:{day}:{h}:{a}',t,h,a))
   # Historical seasons, if the free provider permits them.
   for yr in (year-2,year-1):
    try:
     if code in LEAGUES:
      time.sleep(7)
      rr=requests.get(f'https://api.football-data.org/v4/competitions/{code}/matches',params={'season':yr},headers={'X-Auth-Token':key},timeout=30); rr.raise_for_status()
      for f in rr.json()['matches']:
       if f['status']!='FINISHED': continue
       g=f['score']['fullTime'] if f['score'].get('duration') in (None,'REGULAR') else f['score'].get('regularTime',{})
       h,a=f['homeTeam']['name'],f['awayTeam']['name']
       if h and a and g.get('home') is not None and g.get('away') is not None: rows.append((parse(f['utcDate']).date(),h,a,g['home'],g['away']))
     else:
      for f in fetch_csv(code,'results',f'{yr%100:02d}{(yr+1)%100:02d}'):
       if f.get('ft_home','').isdigit() and f.get('ft_away','').isdigit(): rows.append((dt.date.fromisoformat(f['date']),f['home'],f['away'],int(f['ft_home']),int(f['ft_away'])))
    except Exception as exc:
     if code=='TUR_1_super-lig':
      try:
       extra=turkey_history(yr,{n for row in rows for n in row[1:3]} | {n for _,_,h,a in fixtures for n in (h,a)})
       rows.extend(extra)
       warnings.append(f'{name}: Saison {yr}: {len(extra)} zusätzliche zugeordnete Spiele (football-data.co.uk; möglicherweise unvollständig)')
       continue
      except Exception as fallback:
       print(f'{name} {yr}: Ersatzquelle {type(fallback).__name__}')
     print(f'{name} {yr}: {type(exc).__name__}, HTTP {getattr(getattr(exc,"response",None),"status_code",None)}')
     warnings.append(f'{name}: historische Saison {yr} nicht verfügbar')
   rows=list(set(r for r in rows if isinstance(r[3],int) and isinstance(r[4],int) and r[3]>=0 and r[4]>=0))
   # Conservative cutoff: only results from earlier UTC calendar days.
   rows.sort()
   tested,stats,temp=evaluate(rows,completed,now.date()-dt.timedelta(days=90))
   selected=choose(stats); trained=fit(rows); comparison[name]={'selected':selected,'stats':stats,'temperature':temp}
   historical[name]=[dict(g,league=name) for g in tested if g['day'] >= (now.date()-dt.timedelta(days=90)).isoformat()]
   for ident,score in finals.items():
    if ident in archive: archive[ident]['actual']=score
   if len(rows)<5: raise ValueError('Zu wenige Ergebnisse für ein Modell')
   for ident,t,h,a in fixtures:
    if not now<t<=now+dt.timedelta(days=14): continue
    if not h or not a: continue
    prob=distributions(rows,h,a,trained,temp,t.date())[selected]; scores=top(prob); outcome=[0.,0.,0.]
    for score,v in prob.items():
     i,j=map(int,score.split(':')); outcome[0 if i>j else 1 if i==j else 2]+=v
    item={'id':ident,'league':name,'date':t.isoformat(),'home':h,'away':a,'scores':scores,'outcome':outcome,'team_samples':min(sum(h in r[1:3] for r in rows),sum(a in r[1:3] for r in rows)),'samples':len(rows),'model':selected,'source':'football-data.org' if code in LEAGUES else 'open-matchday','generated':now.isoformat(),'home_crest':crests.get(h),'away_crest':crests.get(a)}
    games.append(item); archive[ident]=item.copy()
   success+=1
  except Exception as e:
   traceback.print_exc()
   warnings.append(f'{name}: {type(e).__name__} – Datenabruf oder Datenformat fehlgeschlagen')
   games.extend(g for g in old.get('games',[]) if g['league']==name and parse(g['date'])>now)
 if not success: raise RuntimeError('Keine Datenquelle erfolgreich: '+ '; '.join(warnings))
 path.write_text(json.dumps({'updated':now.isoformat(),'games':sorted(games,key=lambda x:x['date']),'warnings':warnings,'archive':archive,'backtest':historical,'comparison':comparison},ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__': run()
