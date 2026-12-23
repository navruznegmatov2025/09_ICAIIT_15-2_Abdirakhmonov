"""Weibull parameters on all cards: complete distances only against the censored likelihood, with cluster-bootstrap (bus) standard errors.  usage: weibull_cards.py CARDS.csv OUT.csv"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,pandas as pd; from fleet import *
c=read_cards(sys.argv[1]); g=np.random.default_rng(2026); o=[]
for m,d in c.groupby('make'):
    e=d.groupby('bus').odo.max(); buses=list(e.index); u=d[d.service==UNSCHED]
    for p,n in u.part.value_counts().items():
        if p in('other','sensor'): continue
        L={b:lives(u[u.bus==b],p,e) for b in buses if len(u[(u.bus==b)&(u.part==p)])}; F=lambda S:(np.concatenate([L[b][0] for b in S]),np.concatenate([L[b][1] for b in S])); full,run=F(L)
        if len(full)<12: continue
        a,z=weibull(full),weibull(full,run); H=u.groupby('bus').odo.max(); dl=(d.groupby('bus').odo.agg(lambda s:s.max()-s.min())/d.groupby('bus').date.agg(lambda s:(s.max()-s.min()).days)).mean()*30; R=lambda q:cond_risk(run,dl,*q).mean(); bs=[]
        for _ in range(200):
            f,r=F(list(g.choice(list(L),len(L))))
            if len(f)>=5: bs.append((*weibull(f),*weibull(f,r)))
        s=np.std(bs,0,ddof=1); o.append(dict(make=m,part=p,records=n,complete=len(full),running=len(run),share_running=len(run)/(len(run)+len(full)),beta_complete=a[0],beta_complete_se=s[0],eta_complete=a[1],eta_complete_se=s[1],beta_censored=z[0],beta_censored_se=s[2],eta_censored=z[1],eta_censored_se=s[3],risk30_complete=R(a),risk30_censored=R(z)))
o=pd.DataFrame(o); o.to_csv(sys.argv[2],index=False); pd.set_option('display.width',250); print(o.round(3).to_string())
