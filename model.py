import math
from collections import defaultdict
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from baseline import distributions as legacy, top
MODELS=['V6.1 Ensemble','Form + Dixon-Coles','Elo + Tore','ML Poisson','Kalibriertes Ensemble']
def features(rows,h,a,day):
 def team(t):
  z=[(r[3],r[4]) if r[1]==t else (r[4],r[3]) for r in rows if t in r[1:3]]
  return [v for n in (5,10,20) for v in (np.mean([x[0] for x in z[-n:]]) if z else 1.3,np.mean([x[1] for x in z[-n:]]) if z else 1.3)]+[len(z),min(30,(day-max((r[0] for r in rows if t in r[1:3]),default=day)).days)]
 return team(h)+team(a)
def grid(x,y):
 x,y=np.clip([x,y],.1,7); p={f'{i}:{j}':math.exp(-x-y)*x**i*y**j/math.factorial(i)/math.factorial(j) for i in range(16) for j in range(16)}; z=sum(p.values()); return {k:v/z for k,v in p.items()}
def fit(rows):
 X=[]; Y=[]; past=[]
 for day in sorted({r[0] for r in rows}):
  batch=[r for r in rows if r[0]==day]
  if len(past)>=30:
   for r in batch: X.append(features(past,r[1],r[2],day)); Y.append(r[3:5])
  past.extend(batch)
 if len(X)<100:return None
 return [HistGradientBoostingRegressor(loss='poisson',max_iter=65,max_leaf_nodes=9,l2_regularization=3,random_state=7).fit(X,np.array(Y)[:,i]) for i in range(2)]
def distributions(rows,h,a,models=None,temp=1,day=None):
 p=legacy(rows,h,a); b=p['Ensemble']; d=p['Dixon-Coles']; e=p['Elo + Tore']; day=day or max(r[0] for r in rows)
 ml=grid(*[m.predict([features(rows,h,a,day)])[0] for m in models]) if models else b
 mix={k:(b[k]+d[k]+e[k]+ml[k])/4 for k in b}; mix={k:v**(1/temp) for k,v in mix.items()}; z=sum(mix.values()); mix={k:v/z for k,v in mix.items()}
 return dict(zip(MODELS,[b,d,e,ml,mix]))
def choose(stats):
 base=stats[MODELS[0]]; return min(MODELS,key=lambda m:stats[m][2]/max(1,stats[m][3])) if base[3]>=50 else MODELS[0]
def evaluate(rows,completed,cutoff):
 stats={m:[0,0,0.,0] for m in MODELS}; tests=[]; models=None; lastfit=None; temp=1.; calibration={t:0. for t in (.85,1.,1.15,1.3)}; ncal=0
 for day in sorted({r[1] for r in completed if r[1]>=cutoff}):
  past=[r for r in rows if r[0]<day]
  if len(past)<30:continue
  if lastfit is None or (day-lastfit).days>=14: models=fit(past); lastfit=day
  selected=choose(stats); temp=min(calibration,key=calibration.get) if ncal>=50 else 1.
  for ident,_,h,a,actual in [r for r in completed if r[1]==day]:
   ps=distributions(past,h,a,models,temp,day); scores=top(ps[selected]); tests.append(dict(id=ident,day=day.isoformat(),home=h,away=a,actual=actual,scores=scores,samples=len(past),model=selected))
   for m,p in ps.items():
    t=top(p); stats[m][0]+=t[0]['score']==actual; stats[m][1]+=actual in [s['score'] for s in t]; stats[m][2]-=math.log(max(1e-12,p.get(actual,0))); stats[m][3]+=1
   p=ps[MODELS[-1]]
   for t in calibration:
    q={k:v**(temp/t) for k,v in p.items()}; calibration[t]-=math.log(max(1e-12,q.get(actual,0)/sum(q.values())))
   ncal+=1
 return tests,stats,min(calibration,key=calibration.get) if ncal>=50 else 1.
