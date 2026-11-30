import os,json,math,datetime as dt
from pathlib import Path
import requests
LEAGUES={78:('Bundesliga','D1'),39:('Premier League','E0'),140:('La Liga','SP1'),135:('Serie A','I1'),61:('Ligue 1','F1')}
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
def run():
 key=os.environ['API_FOOTBALL_KEY']; today=dt.datetime.now(dt.timezone.utc).date(); season=today.year-(today.month<7)
 out=[]; errors=[]
 for lid,(name,code) in LEAGUES.items():
  try:
   rows=[]; fixtures=[]
   # Use API team IDs consistently, avoiding mismatched club names.
   for yr in (season-2,season-1,season):
    try:
     res=requests.get('https://v3.football.api-sports.io/fixtures',headers={'x-apisports-key':key},params={'league':lid,'season':yr},timeout=45); res.raise_for_status(); data=res.json()
     if data.get('errors'): raise ValueError(str(data['errors']))
     for f in data['response']:
      date=dt.date.fromisoformat(f['fixture']['date'][:10]); h=f['teams']['home']; a=f['teams']['away']; status=f['fixture']['status']['short']; g=f['goals']
      if status=='FT' and date<today and g['home'] is not None and g['away'] is not None: rows.append((date,h['id'],a['id'],g['home'],g['away']))
      if yr==season and status in ('NS','TBD') and today<=date<=today+dt.timedelta(days=14): fixtures.append((f,h,a))
    except Exception as e: errors.append(f'{name} {yr}: {e}')
   if len(rows)<30: raise ValueError('Zu wenig historische Ergebnisse')
   for f,h,a in fixtures:
    out.append({'league':name,'date':f['fixture']['date'],'home':h['name'],'away':a['name'],'scores':predict(rows,h['id'],a['id']),'samples':len(rows)})
  except Exception as e: errors.append(f'{name}: {e}')
 if not out and errors: raise RuntimeError('; '.join(errors))
 Path('predictions.json').write_text(json.dumps({'updated':dt.datetime.now(dt.timezone.utc).isoformat(),'games':sorted(out,key=lambda x:x['date']),'warnings':errors},ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__': run()
