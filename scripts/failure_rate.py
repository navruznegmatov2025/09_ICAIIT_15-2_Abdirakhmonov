"""Fleet failure rate w(L) = w100 (L/100)^b: unscheduled records per 1000 km in 20,000-km odometer bins with at least 60,000 bus-km, log-log regression.
Buses that entered the records with more than 150,000 km are left out.  usage: failure_rate.py CARDS.csv"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np; from fleet import *
for m,g in read_cards(sys.argv[1]).groupby('make'):
    a=g.groupby('bus').odo.agg(['min','max']); a=a[a['min']<150]; e=np.arange(0,601,20.); km=np.array([np.clip(np.minimum(a['max'],h)-np.maximum(a['min'],l),0,None).sum() for l,h in zip(e[:-1],e[1:])])
    n=np.histogram(g.odo[(g.service==UNSCHED)&g.bus.isin(a.index)],e)[0]; k=(km>=60)&(n>0); x=np.log((e[:-1]+10)[k]/100); y=np.log(n[k]/km[k]); b,l=np.polyfit(x,y,1); r=y-b*x-l
    print(m,len(a),'buses: w100 %.3f, b %.2f, R2 %.2f, bins %d'%(np.exp(l),b,1-(r**2).sum()/((y-y.mean())**2).sum(),k.sum()))
