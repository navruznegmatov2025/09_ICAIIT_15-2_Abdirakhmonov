"""Reserve check of (6) for the two routes in the paper: correlation between buses, correlation between days.  usage: reserve.py OUT.csv
Input that is measured: q, buses and lines; rho and the outage length are assumptions that are varied."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,pandas as pd; from fleet import *
o=[]
for route,lines,z,q in(('No. 8',8,1,.016),('No. 9',8,2,.085)):
    for rho in(0,.02,.05,.1,.2): P=cover(lines+z,z,q,rho); o.append(dict(route=route,lines=lines,reserve=z,q=q,rho=rho,P=P,days_of_92=92*(1-P),reserve_for_098=reserve(lines,q,rho)))
o=pd.DataFrame(o); o.to_csv(sys.argv[1],index=False); print(o.round(4).to_string())
# days are not independent when an outage lasts several days: two-state Markov chain per bus with stationary share q and mean outage length m
g=np.random.default_rng(2026); N=40000
for m in(1/(1-.085),2,3,5):
    out=1/m; into=out*.085/(1-.085); s=g.random((N,10))<.085; short=np.zeros(N,int)
    for _ in range(92): short+=s.sum(1)>2; u=g.random(s.shape); s=np.where(s,u>=out,u<into)
    print('route No. 9, mean outage %.2f days: mean uncovered days %.2f, P(6 or more of 92) = %.3f'%(m,short.mean(),(short>=6).mean()))
