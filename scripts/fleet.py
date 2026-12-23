"""Core functions: card chronology, waiting-time rule (2), downtime ratio (3), Weibull estimators, risk (4)-(5), reserve (6).
Cards: CSV with columns bus, make, date (YYYY-MM-DD), odo_km, service (one of SERVICES), system, part, and optionally
no_driver (1 = the gap that ends at this row was a period without a driver).  Distances are in thousand km inside the models."""
import numpy as np, pandas as pd
from scipy.optimize import minimize
from scipy.stats import binom, betabinom
UNSCHED='unscheduled'

def read_cards(path):
    d=pd.read_csv(path,parse_dates=['date']); d['odo']=d.odo_km/1000.
    if 'no_driver' not in d: d['no_driver']=0
    d=d.sort_values(['bus','date','odo'],kind='stable').reset_index(drop=True)
    back=d.groupby('bus').odo.diff()<0
    if back.any(): print(f'warning: {int(back.sum())} rows with a falling odometer are dropped'); d=d[~back].reset_index(drop=True)
    return d

def days(d):
    """one row per bus and day (several card rows of one day are one workshop visit)"""
    return d.groupby(['make','bus','date'],as_index=False).agg(odo=('odo','max'),no_driver=('no_driver','max'))

# ---------------------------------------------------------------- waiting time, equations (2) and (3)
def waiting(v,ratio=.5,dmin=2,dmax=45):
    """v = days(cards).  Returns the interval table with the inferred waiting time w (days)."""
    g=v.groupby('bus'); x=v.assign(dt=g.date.diff().dt.days,dl=g.odo.diff())
    x['lmed']=(x.dl/x.dt).groupby(x.bus).transform('median'); x=x.dropna(subset=['dt']).copy()
    ok=(x.dt>=dmin)&(x.dt<=dmax)&(x.dl/(x.lmed*x.dt)<ratio)&(x.no_driver==0)
    x['w']=np.where(ok,x.dt-x.dl/x.lmed,0.); return x

def downtime(cards,**k):
    """Waiting share and blocking ratio q.  Every workshop day counts as one downtime day and an inferred waiting time is added
    to the visit that ends the gap: D = 1 + w.  Gaps are intervals between consecutive visits of one bus, so they cannot overlap,
    and a calendar day is counted at most once.  q = sum(max(D-1,0))/sum(T)."""
    v=days(cards); x=waiting(v,**k); T=v.groupby('bus').date.agg(lambda s:(s.max()-s.min()).days+1).sum()
    vis=v.merge(cards[cards.service==UNSCHED][['bus','date']].drop_duplicates(),on=['bus','date']); w=x.w.sum()
    return dict(waiting_days=w,waiting_share=w/(w+len(vis)),q=w/T,intervals=int((x.w>0).sum()),visits=len(vis))

# ---------------------------------------------------------------- Weibull estimators
def lives(cards,part,end_odo):
    """complete distances, running (right-censored) distances and first lives of one part type"""
    c=cards[(cards.part==part)&(cards.service==UNSCHED)]; full=[];cens=[]
    for b,g in c.groupby('bus'):
        o=np.unique(g.odo.values); full+=list(np.diff(o)); cens.append(end_odo[b]-o[-1])
    full=np.array([x for x in full if x>0]); return full,np.array([x for x in cens if x>0])

def nll(p,full,cens,entry=None,ev=None,ex=None):
    b,h=np.exp(p); z=-(np.sum(np.log(b/h)+(b-1)*np.log(full/h)-(full/h)**b)-np.sum((cens/h)**b))
    if entry is not None:   # lives first seen at a known age `entry`, left at age ex with event ev: left truncation
        z-=np.sum(ev*(np.log(b/h)+(b-1)*np.log(ex/h)))-np.sum((ex/h)**b)+np.sum((entry/h)**b)
    return z if np.isfinite(z) else 1e12

def weibull(full,cens=np.zeros(0),**k):
    """maximum likelihood; cens empty = complete distances only (the deployed estimator)"""
    r=minimize(nll,[0.,np.log((full.sum()+cens.sum())/max(len(full),1))],args=(full,cens)+tuple(k.get(n) for n in('entry','ev','ex')),method='Nelder-Mead',options=dict(xatol=1e-5,fatol=1e-7,maxiter=2000))
    return tuple(np.exp(r.x))

def cond_risk(a,dl,beta,eta): return 1-np.exp((a/eta)**beta-((a+dl)/eta)**beta)          # equation (4)

# ---------------------------------------------------------------- reserve, equation (6)
def cover(n,z,q,rho=0.):
    """probability that at most z of n buses are blocked; rho = intra-day correlation (beta-binomial)"""
    if rho==0: return binom.cdf(z,n,q)
    a=q*(1-rho)/rho; b=(1-q)*(1-rho)/rho; return betabinom.cdf(z,n,a,b)
def reserve(lines,q,rho=0.,level=.98): return next(z for z in range(60) if cover(lines+z,z,q,rho)>=level)
