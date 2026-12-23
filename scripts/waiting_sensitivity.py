"""Sensitivity of the waiting share and of q to the three thresholds of (2).  usage: waiting_sensitivity.py CARDS.csv OUT.csv"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import pandas as pd; from fleet import *
c=read_cards(sys.argv[1]); o=[dict(make=m,ratio=r,min_days=a,max_days=b,**downtime(g,ratio=r,dmin=a,dmax=b)) for m,g in c.groupby('make') for r in(.3,.4,.5,.6,.7) for a in(2,3,4) for b in(30,45,60)]
o=pd.DataFrame(o); o.to_csv(sys.argv[2],index=False)
for m,g in o.groupby('make'):
    d=g[(g.ratio==.5)&(g.min_days==2)&(g.max_days==45)].iloc[0]; print(m,'default: waiting share %.3f, q %.4f'%(d.waiting_share,d.q),'| range over the grid: %.3f-%.3f, q %.4f-%.4f'%(g.waiting_share.min(),g.waiting_share.max(),g.q.min(),g.q.max()))
