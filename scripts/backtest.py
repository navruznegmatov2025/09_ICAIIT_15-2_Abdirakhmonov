"""Rolling-origin evaluation of the 30-day risk.  usage: backtest.py CARDS.csv OUTDIR [first=YYYY-MM] [horizon=30]
Everything used at an origin (part list, Weibull and fleet rates, daily mileage, logistic regression, kappa) comes from rows dated before it.
Models: complete = Weibull from complete distances (deployed), censored = right-censored likelihood, logit = logistic regression on odometer,
days since entry, daily mileage and unscheduled records of 90 days, count = the last feature alone."""
import sys,json,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,pandas as pd
from scipy.optimize import minimize
from scipy.stats import rankdata
from fleet import *
MINLIVES=12; NOMODEL=('other','sensor','tyre');       # catch-all groups are counted as repairs but not modelled
HIST=90; LEVELS=(0,.1,.3,.6,1.0000001); NAMES=('routine','next service','night window','before release')

def auc(y,s):
    y=np.asarray(y,bool); n1=y.sum(); n0=len(y)-n1
    return np.nan if n1==0 or n0==0 else (rankdata(s)[y].sum()-n1*(n1+1)/2)/(n1*n0)
def brier(y,p): return float(np.mean((np.asarray(p)-y)**2))

def features(past,t):
    """bus-level state at origin t from rows before t"""
    g=past.groupby('bus'); last=g.agg(date=('date','max'),odo=('odo','max'),first=('date','min')); r=past[past.date>=t-pd.Timedelta(days=HIST)]
    base=past[past.date<t-pd.Timedelta(days=HIST)].groupby('bus').agg(o0=('odo','max'),d0=('date','max')); f=last.join(base)
    f['lday']=((f.odo-f.o0)/(f.date-f.d0).dt.days.clip(lower=1)); allday=(f.odo-g.odo.min())/(f.date-f['first']).dt.days.clip(lower=1)
    f['lday']=f.lday.where(f.lday>0,allday).clip(lower=1e-3); f['now']=f.odo+f.lday*(t-f.date).dt.days      # odometer projected to the origin
    f['cnt']=r[r.service==UNSCHED].groupby('bus').size().reindex(f.index).fillna(0.); f['age']=(t-f['first']).dt.days/365.25; return f

def fit(past,f,censored):
    """Weibull (beta, eta) of the parts with enough complete lives and constant fleet rates"""
    P={}; R={}; u=past[past.service==UNSCHED]; km=(f.now-past.groupby('bus').odo.min()).sum()
    for k,g in u.groupby('part'):
        if k in NOMODEL: continue
        full,cens=lives(past,k,f.now)
        if len(full)>=MINLIVES: P[k]=weibull(full,cens if censored else np.zeros(0))
        R[k]=len(g)/km
    return P,R

def expect(past,f,P,R,H):
    """expected failures E (sum of P_ik) and raw risk Q (product form) of every bus over H days"""
    E=pd.Series(0.,f.index); S=pd.Series(1.,f.index); lastrep=past[past.service==UNSCHED].groupby(['bus','part']).odo.max()
    for k in P:
        a=(f.now-lastrep.xs(k,level='part').reindex(f.index)); dl=f.lday*H
        p=np.where(a.isna(),1-np.exp(-R[k]*dl),cond_risk(a.fillna(0).clip(lower=0),dl,*P[k])); E+=p; S*=1-p
    return E,1-S

def logit_fit(X,y,l2=1.):
    m,s=X.mean(0),X.std(0); s=np.where(s>0,s,1); Z=np.c_[np.ones(len(X)),(X-m)/s]; o=lambda b:np.sum(np.logaddexp(0,Z@b)-y*(Z@b))+l2/2*np.sum(b[1:]**2)
    b=minimize(o,np.zeros(Z.shape[1]),method='BFGS').x; return lambda X_:1/(1+np.exp(-np.c_[np.ones(len(X_)),(X_-m)/s]@b))

def run(cards,first=None,H=30):
    rows=[]; info=[]
    for make,c in cards.groupby('make'):
        end=c.groupby('bus').date.max(); start=c.groupby('bus').date.min(); T=pd.date_range(c.date.min()+pd.offsets.MonthBegin(1),c.date.max(),freq='MS'); H_=pd.Timedelta(days=H); hist=[]
        for t in T:
            past=c[c.date<t]                                                                      # nothing after the origin is used, not even to clean odometer readings
            if not len(past): continue
            past=add_distance(past).dropna(subset=['odo'])
            f=features(past,t); models={n:fit(past,f,n=='censored') for n in('complete','censored')}; P0=models['complete'][0]
            if not P0: continue
            fut=c[(c.date>=t)&(c.date<t+H_)&(c.service==UNSCHED)&c.part.isin(P0)]; ob=fut.groupby('bus').size().reindex(f.index).fillna(0.)
            elig=((t-start.reindex(f.index)).dt.days>=HIST)&(end.reindex(f.index)>=t+H_)      # 90 days of history, observed for the horizon
            r=pd.DataFrame(dict(make=make,origin=t,bus=f.index,y=(ob>0).astype(int).values,n=ob.values,odo=f.now.values,age=f.age.values,lday=f.lday.values,cnt=f.cnt.values,elig=elig.values))
            for n,(P,R) in models.items(): E,Q=expect(past,f,P,R,H); r['E_'+n]=E.values; r['Q_'+n]=Q.values
            done=[h for h in hist if h.origin.iloc[0]+H_<=t]                                     # outcome window closed before the origin
            for n in models:
                k=np.nan
                if done and done[-1].elig.any(): h=done[-1][done[-1].elig]; k=h.n.sum()/h['E_'+n].sum()
                r['k_'+n]=k; r['C_'+n]=1-np.exp(-k*r['E_'+n])                                       # equation (5)
            if done:
                h=pd.concat(done); h=h[h.elig]; F=['odo','age','lday','cnt']
                if len(h)>=30 and 0<h.y.mean()<1: r['Q_logit']=logit_fit(h[F].values.astype(float),h.y.values)(r[F].values.astype(float))
            hist.append(r); info+=[dict(make=make,origin=t,model=n,part=k,beta=v[0],eta=v[1],complete=len(lives(past,k,f.now)[0]),running=len(lives(past,k,f.now)[1])) for n,(P,R) in models.items() for k,v in P.items()]
            rows.append(r)
    d=pd.concat(rows); d=d[d.elig]
    if 'Q_logit' not in d: d['Q_logit']=np.nan
    if first: d=d[d.origin>=pd.Timestamp(first+'-01')]
    return d.dropna(subset=['C_complete','C_censored','Q_logit']).reset_index(drop=True),pd.DataFrame(info)

SCORES={'complete, raw':'Q_complete','complete, calibrated':'C_complete','censored, raw':'Q_censored','censored, calibrated':'C_censored','logistic regression':'Q_logit','recent count':'cnt'}
def top5(d,s): return np.mean([g.sort_values(s,ascending=False,kind='stable').y.head(5).mean() for _,g in d.groupby('origin')])
def table(d):
    o=[]
    for make,g in d.groupby('make'):
        b=g.y.mean()
        for n,s in SCORES.items(): o.append(dict(make=make,model=n,bus_months=len(g),origins=g.origin.nunique(),base_rate=b,AUC=auc(g.y,g[s]),AUC_within=pigeonhole(g,s,within=True,B=1)[0],top5=top5(g,s),mean_risk=np.nan if s=='cnt' else g[s].mean(),brier=np.nan if s=='cnt' else brier(g.y,g[s]),brier_const=b*(1-b)))
    return pd.DataFrame(o)
def pairs(d,s,within):
    """matrix of concordance (failed bus i ranked above bus j without failure); within = only pairs of the same origin"""
    y=d.y.values==1; v=d[s].values; o=pd.factorize(d.origin)[0]; K=(v[y][:,None]>v[~y][None])+.5*(v[y][:,None]==v[~y][None]); M=(o[y][:,None]==o[~y][None]) if within else np.ones(K.shape,bool); return K*M,M.astype(float),y
def pigeonhole(d,s1,s2=None,within=False,B=2000,seed=2026):
    """two-way (bus x origin) bootstrap: buses and origins are resampled independently and their weights multiplied; AUC of s1 or difference of the AUCs"""
    g=np.random.default_rng(seed); bi,bu=pd.factorize(d.bus); oi,ou=pd.factorize(d.origin); K,M,y=pairs(d,s1,within); D=K-pairs(d,s2,within)[0] if s2 else K; out=[]
    for _ in range(B):
        w=np.bincount(g.integers(0,len(bu),len(bu)),minlength=len(bu))[bi]*np.bincount(g.integers(0,len(ou),len(ou)),minlength=len(ou))[oi].astype(float); a,b=w[y],w[~y]; n=a@M@b
        if n>0: out.append(a@D@b/n)
    return D.sum()/M.sum(),*np.percentile(out,[2.5,97.5])
def workload(d,s):
    """action levels: buses per origin, share of all bus-months, observed failure frequency, share of failing bus-months caught"""
    o=[]
    for make,g in d.groupby('make'):
        k=pd.cut(g[s],LEVELS,right=False,labels=NAMES)
        for n in NAMES: h=g[k==n]; o.append(dict(make=make,score=s,level=n,bus_months=len(h),buses_per_origin=len(h)/g.origin.nunique(),hit_rate=h.y.mean() if len(h) else np.nan,share_of_failures=h.y.sum()/max(g.y.sum(),1)))
    return pd.DataFrame(o)

if __name__=='__main__':
    kw=dict(a.split('=') for a in sys.argv[3:]); O=sys.argv[2]; os.makedirs(O,exist_ok=True); d,info=run(read_cards(sys.argv[1],clean=False),kw.get('first'),int(kw.get('horizon',30)))
    d.to_csv(O+'/bus_months.csv',index=False); info.to_csv(O+'/weibull_by_origin.csv',index=False); t=table(d); t.to_csv(O+'/table2.csv',index=False); print(t.round(3).to_string())
    ci=[]
    for m,g in d.groupby('make'):
        for a,b in(('complete, raw','recent count'),('complete, raw','logistic regression'),('censored, raw','recent count'),('censored, raw','logistic regression'),('censored, raw','complete, raw'),('logistic regression','recent count')):
            for wi in(False,True): x=pigeonhole(g,SCORES[a],SCORES[b],wi); ci.append(dict(make=m,difference=f'{a} - {b}',pairs='within origin' if wi else 'pooled',estimate=x[0],lo=x[1],hi=x[2]))
    ci=pd.DataFrame(ci); ci.to_csv(O+'/auc_differences.csv',index=False); print(ci.round(3).to_string())
    w=pd.concat([workload(d,s) for s in('C_complete','Q_censored','C_censored','Q_logit')]); w.to_csv(O+'/action_levels.csv',index=False); print(w.round(3).to_string())
    q=[dict(make=m,origin=str(t)[:10],buses=len(g),base_rate=g.y.mean(),kappa_complete=g.k_complete.iloc[0],kappa_censored=g.k_censored.iloc[0],**{'AUC '+n:auc(g.y,g[s]) for n,s in SCORES.items()},**{'top5 '+n:g.sort_values(s,ascending=False,kind='stable').y.head(5).mean() for n,s in SCORES.items()}) for (m,t),g in d.groupby(['make','origin'])]
    pd.DataFrame(q).to_csv(O+'/by_origin.csv',index=False)
    r=[dict(make=m,score=s,quintile=int(k)+1,n=len(h),predicted=h[s].mean(),observed=h.y.mean()) for m,g in d.groupby('make') for s in('Q_complete','C_complete','Q_censored','C_censored','Q_logit') for k,h in g.groupby(pd.qcut(g[s].rank(method='first'),5,labels=False))]
    pd.DataFrame(r).to_csv(O+'/reliability.csv',index=False)
    # does (5) keep the ranking of the raw risk?
    from scipy.stats import spearmanr
    for m,g in d.groupby('make'): print(m,'within-origin Spearman of Q and Qc: min %.4f'%min(spearmanr(h.Q_complete,h.C_complete)[0] for _,h in g.groupby('origin')),'pooled AUC raw/calibrated %.4f / %.4f'%(auc(g.y,g.Q_complete),auc(g.y,g.C_complete)))
