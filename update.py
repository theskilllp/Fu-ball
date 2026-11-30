import os,json,math,datetime as dt
from pathlib import Path
import requests
LEAGUES={'BL1':'Bundesliga','PL':'Premier League','PD':'La Liga','SA':'Serie A','FL1':'Ligue 1'}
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
 key=os.environ.get('FOOTBALL_DATA_KEY','').strip()
 if not key: raise RuntimeError('FOOTBALL_DATA_KEY fehlt in GitHub Secrets')
 now=dt.datetime.now(dt.timezone.utc); out=[]; errors=[]
 for code,name in LEAGUES.items():
  try:
   res=requests.get(f'https://api.football-data.org/v4/competitions/{code}/matches',headers={'X-Auth-Token':key},timeout=45)
   res.raise_for_status(); matches=res.json()['matches']; rows=[]; fixtures=[]
   for f in matches:
    kickoff=dt.datetime.fromisoformat(f['utcDate'].replace('Z','+00:00')); h=f['homeTeam']; a=f['awayTeam']; g=f['score']['fullTime']
    if f['status']=='FINISHED' and kickoff<now and g['home'] is not None and g['away'] is not None: rows.append((kickoff.date(),h['id'],a['id'],g['home'],g['away']))
    if f['status'] in ('SCHEDULED','TIMED') and now<=kickoff<=now+dt.timedelta(days=14) and h['id'] and a['id']: fixtures.append((f,h,a))
   if len(rows)<30: raise ValueError('Zu wenig abgeschlossene Spiele der aktuellen Saison')
   for f,h,a in fixtures: out.append({'league':name,'date':f['utcDate'],'home':h['name'],'away':a['name'],'scores':predict(rows,h['id'],a['id']),'samples':len(rows)})
  except Exception as e: errors.append(f'{name}: {e}')
 if errors: raise RuntimeError('; '.join(errors))
 Path('predictions.json').write_text(json.dumps({'updated':now.isoformat(),'games':sorted(out,key=lambda x:x['date']),'warnings':errors},ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__': run()
