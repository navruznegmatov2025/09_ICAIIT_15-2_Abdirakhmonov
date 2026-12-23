"""Core functions: card chronology, waiting-time rule (2), downtime ratio (3), Weibull estimators, risk (4)-(5), reserve (6).
Cards: CSV with columns bus, make, date (YYYY-MM-DD), odo_km (reading as written, may be empty), service (one of SERVICES), system, part, and optionally
no_driver (1 = the gap that ends at this row was a period without a driver).  Distances are in thousand km inside the models."""
import numpy as np, pandas as pd
from scipy.optimize import minimize
from scipy.stats import binom, betabinom
UNSCHED='unscheduled'

def distance(date,odo,C=6.):
    """distance run (thousand km) at every row of one bus from odometer readings (km) that may be missing, misread or restarted.
    Dynamic programming keeps the subset of visits with the most readings that is non-decreasing and implies at most 400 km a day + 1,500 km; a replaced odometer is
    assumed where that saves more than C visits, and the distance is then continued at the mean daily mileage.  Other rows are interpolated in time and, after the last
    accepted reading, extrapolated at that mileage.  Returns (distance, accepted)."""
    date=pd.to_datetime(pd.Series(date)).reset_index(drop=True); odo=pd.Series(odo,dtype=float).reset_index(drop=True); d0=date.min(); day=(date-d0).dt.days.values
    v=pd.DataFrame(dict(D=day,O=odo.values)); v=v[v.O>0].groupby(['D','O'],as_index=False).size().sort_values(['D','O']); D,O,W=v.D.values,v.O.values,v['size'].values.astype(float); n=len(v)
    if n==0: return np.full(len(odo),np.nan),np.zeros(len(odo),bool)
    best=W.copy(); prev=-np.ones(n,int); seg=np.zeros(n,int)
    for i in range(1,n):
        up=(O[i]>=O[:i])&(O[i]-O[:i]<=400*(D[i]-D[:i])+1500); g=np.where(up,best[:i]+W[i],np.where(D[i]>D[:i],best[:i]+W[i]-C,-1.)); k=int(np.argmax(g))
        if g[k]>best[i]: best[i]=g[k]; prev[i]=k; seg[i]=0 if up[k] else 1
    k=int(np.argmax(best)); keep=[]
    while k>=0: keep.append(k); k=prev[k]
    keep=keep[::-1]; kd,ko=D[keep],O[keep]; st=np.diff(ko); dd=np.diff(kd); new=seg[keep][1:]==1; rate=st[~new].sum()/max(dd[~new].sum(),1); st=np.where(new,rate*dd,st)
    ko2=ko[0]+np.r_[0,np.cumsum(st)]; m=dict(zip(zip(kd,ko),ko2)); ok=np.array([(a,o) in m for a,o in zip(day,odo)])
    x=np.array([m[(a,o)] if t else np.interp(a,kd,ko2)+rate*max(a-kd[-1],0) for a,o,t in zip(day,odo,ok)]); return x/1000,ok

def add_distance(d):
    """d: raw rows; adds odo = distance run in thousand km, computed from these rows only"""
    out=[]
    for _,g in d.groupby('bus',sort=False): g=g.copy(); g['odo'],g['odo_ok']=distance(g.date,g.odo_km); out.append(g)
    return pd.concat(out).sort_values(['bus','date','odo'],kind='stable').reset_index(drop=True)

def read_cards(path,clean=True):
    d=pd.read_csv(path,parse_dates=['date'],keep_default_na=False,na_values={'odo_km':['']}); d['odo_km']=pd.to_numeric(d.odo_km,errors='coerce'); d=d[d.service!='tyre']
    if 'no_driver' not in d: d['no_driver']=0
    d=d.sort_values(['bus','date','odo_km'],kind='stable').reset_index(drop=True); return add_distance(d) if clean else d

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
    """Downtime of a visit: the workshop day plus the waiting time of the gap that ends at it, D = 1 + w.  Gaps lie between consecutive visits of one bus, so they cannot
    overlap and a calendar day is counted at most once.
    waiting_share: waiting days before unscheduled repairs / (these + repair days).   q = sum(max(D-1,0)) over all visits / observed calendar days, equation (3)."""
    v=days(cards); x=waiting(v,**k); T=v.groupby('bus').date.agg(lambda s:(s.max()-s.min()).days+1).sum(); r=cards[cards.service==UNSCHED][['bus','date']].drop_duplicates()
    y=x.merge(r,on=['bus','date']); wr=y.w.sum(); return dict(waiting_share=wr/(wr+len(r)),q=x.w.sum()/T,waiting_days_repairs=wr,repair_days=len(r),within_one_day=1-(y.w>1).sum()/len(r),gaps=int((x.w>0).sum()))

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
