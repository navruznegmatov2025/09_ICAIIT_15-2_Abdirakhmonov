"""Table 3: estimators on synthetic fleets with known life distribution.  usage: censoring.py OUT.csv
Fleet: 32 buses, observed distance uniform in 0.6-1.4 x 139.4 thousand km; part installed U(0,2) x eta thousand km before observation starts; perfect renewal at
replacement; horizon 3.24 thousand km; replications with fewer than 12 complete lives are skipped; 500 kept; seed 2026."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,pandas as pd; from fleet import *
g=np.random.default_rng(2026); rows=[]
for name,b,h in(('Release bearing',2.08,33.9),('Spring leaf',1.17,9.5),('Long-lived part',2.,90.)):
    A=[];n=0
    while len(A)<500:
        n+=1; full=[];cens=[];ent=[];ev=[];ex=[]
        for _ in range(32):
            k=139.4*g.uniform(.6,1.4); x=-h*g.uniform(0,2); inst=x
            while True:
                nx=x+h*g.weibull(b)
                if nx>=0: break
                x=nx
            # life running at the start of observation: known age -x at entry (left-truncated)
            ent.append(-x); ev.append(float(nx<k)); ex.append(min(nx,k)-x); x=nx
            if x<k:
                while True:
                    nx=x+h*g.weibull(b)
                    if nx<k: full.append(nx-x); x=nx
                    else: cens.append(k-x); break
        full=np.array(full);cens=np.array(cens);ent,ev,ex=map(np.array,(ent,ev,ex))
        if len(full)<12: continue
        c=weibull(full); r=weibull(full,cens); l=weibull(full,cens,entry=ent,ev=ev,ex=ex); H=3.24; f=lambda p:cond_risk(cens,H,*p).mean(); A.append((*c,f(c),*r,f(r),*l,f(l),f((b,h)),len(full),len(cens)))
    A=np.array(A); m,s=A.mean(0),A.std(0,ddof=1); share=m[11]/(m[10]+m[11])
    for i,e in enumerate(('complete only','right-censored','right-censored, first lives left-truncated')): rows.append(dict(part=name,beta_true=b,eta_true=h,risk_true=m[9],estimator=e,beta=m[3*i],beta_sd=s[3*i],eta=m[3*i+1],eta_sd=s[3*i+1],risk=m[3*i+2],risk_sd=s[3*i+2],complete_lives=m[10],running_lives=m[11],censored_share=share,skipped=n-500))
d=pd.DataFrame(rows); d.to_csv(sys.argv[1],index=False); print(d.round(3).to_string())
