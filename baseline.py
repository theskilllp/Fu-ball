import math
from collections import defaultdict
MODELS=['Poisson bisher','Form + Heimvorteil','Dixon-Coles','Elo + Tore','Ensemble']
def distributions(rows,h,a):
 now=max(r[0] for r in rows)
 def rates(half,k):
  w=[2**(-(now-r[0]).days/half) for r in rows]; total=sum(w)
  mh=sum(r[3]*v for r,v in zip(rows,w))/total; ma=sum(r[4]*v for r,v in zip(rows,w))/total
  def avg(team,side,idx,prior):
   z=[(r[idx],v) for r,v in zip(rows,w) if r[side]==team]; return (sum(x*v for x,v in z)+k*prior)/(sum(v for x,v in z)+k)
  return avg(h,1,3,mh)*avg(a,2,3,mh)/max(.1,mh),avg(a,2,4,ma)*avg(h,1,4,ma)/max(.1,ma)
 def grid(x,y,rho=0):
  x=max(.15,min(5,x)); y=max(.15,min(5,y)); p={}
  for i in range(16):
   for j in range(16):
    tau={(0,0):1-x*y*rho,(0,1):1+x*rho,(1,0):1+y*rho,(1,1):1-rho}.get((i,j),1)
    p[f'{i}:{j}']=math.exp(-x-y)*x**i*y**j/math.factorial(i)/math.factorial(j)*max(.01,tau)
  z=sum(p.values()); return {s:v/z for s,v in p.items()}
 x,y=rates(180,5); u,v=rates(45,3)
 elo=defaultdict(lambda:1500.)
 for _,b,c,i,j in sorted(rows):
  e=1/(1+10**((elo[c]-elo[b]-65)/400)); delta=24*((1 if i>j else .5 if i==j else 0)-e); elo[b]+=delta; elo[c]-=delta
 f=max(-.65,min(.65,(elo[h]-elo[a])/650))
 ps=[grid(x,y),grid(u,v),grid(u,v,-.08),grid((x+u)/2*math.exp(f),(y+v)/2*math.exp(-f))]; ps.append({s:sum(p[s] for p in ps)/4 for s in ps[0]}); return dict(zip(MODELS,ps))
def top(p): return [{'score':s,'p':round(v*100,2)} for s,v in sorted(p.items(),key=lambda x:-x[1])[:5]]
def choose(stats):
 return max(MODELS,key=lambda m:(stats[m][0],stats[m][1],-stats[m][2])) if sum(stats[MODELS[0]][:2])>=0 and stats[MODELS[0]][3]>=30 else MODELS[-1]
def evaluate(rows,completed,cutoff):
 stats={m:[0,0,0.,0] for m in MODELS}; tests=[]; last=None; selected=MODELS[-1]
 for ident,day,h,a,actual in sorted(completed,key=lambda r:r[1]):
  past=[r for r in rows if r[0]<day]
  if len(past)<30: continue
  if day!=last: selected=choose(stats); last=day
  ps=distributions(past,h,a); scores=top(ps[selected]); tests.append({'id':ident,'day':day.isoformat(),'home':h,'away':a,'actual':actual,'scores':scores,'samples':len(past),'model':selected})
  # Same-day outcomes cannot influence model choice: defer updates until next day.
  for m,p in ps.items():
   t=top(p); stats[m][0]+=t[0]['score']==actual; stats[m][1]+=actual in [s['score'] for s in t]; stats[m][2]-=math.log(max(1e-12,p.get(actual,0))); stats[m][3]+=1
 return tests,stats
