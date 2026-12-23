"""Buses blocked per day, inferred from the cards with (2), and the fit of (6) and of its beta-binomial extension.  usage: reserve_cards.py CARDS.csv OUT.csv
A bus counts as blocked on the last round(w) days of a gap with waiting time w.  A bus is observed from its first to its last card row.
q and the intra-day correlation rho are fitted by maximum likelihood to the daily counts of a group (route or make) in a quarter; days are treated as exchangeable."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,pandas as pd; from fleet import *; from scipy.stats import betabinom,binom
c=read_cards(sys.argv[1]); v=days(c); x=waiting(v); x=x[x.w>0]; rows=[]
def fit(k,n):
    f=lambda p:-np.sum(betabinom.logpmf(k,n,*(lambda q,r:(q*(1-r)/r,(1-q)*(1-r)/r))(1/(1+np.exp(-p[0])),1/(1+np.exp(-p[1])))))
    r=minimize(f,[np.log(max(k.mean()/n.mean(),1e-3)),-3.],method='Nelder-Mead',options=dict(maxiter=2000)); return 1/(1+np.exp(-r.x))
route=c.groupby('bus').route.first().astype(str) if 'route' in c else pd.Series('',c.bus.unique())
for m,g in v.groupby('make'):
    span=g.groupby('bus').date.agg(['min','max'])
    T=pd.date_range(g.date.min(),g.date.max()); N=pd.DataFrame(0,T,span.index); B=N.copy()
    for b,(a,z) in span.iterrows(): N.loc[a:z,b]=1
    for _,r in x[x.make==m].iterrows(): k=int(round(r.w)); B.loc[r.date-pd.Timedelta(days=k):r.date-pd.Timedelta(days=1),r.bus]=1
    groups={'all':list(span.index)}; R=route[span.index]
    if R.nunique()>1: groups.update({f'route {q}':list(R.index[R==q]) for q in sorted(R.unique())})
    for name,bs in groups.items():
        n=N[bs].sum(axis=1); k=B[bs].sum(axis=1); full=n>=.9*len(bs)
        for per,h in [('all',n[full])]+list(n[full].groupby(n[full].index.to_period('Q'))):
            if len(h)<60: continue
            kk,nn=k[h.index].values,h.values; q=kk.sum()/nn.sum()
            if q==0: rows.append(dict(make=m,group=name,period=str(per),buses=len(bs),days=len(h),q=0.,rho=0.)); continue
            qq,rho=fit(kk,nn); o=dict(make=m,group=name,period=str(per),buses=len(bs),days=len(h),q=q,rho=rho)
            if name.startswith('route'):
                A=8; z=len(bs)-A; o.update(lines=A,reserve=z,uncovered_days=int((kk>z).sum()),binomial_days=float(len(h)*(1-cover(len(bs),z,q))),betabinomial_days=float(len(h)*(1-cover(len(bs),z,q,max(rho,1e-6)))),reserve_binomial=reserve(A,q),reserve_betabinomial=reserve(A,q,max(rho,1e-6)))
            rows.append(o)
o=pd.DataFrame(rows); o.to_csv(sys.argv[2],index=False); pd.set_option('display.width',250); print(o.round(4).to_string())
