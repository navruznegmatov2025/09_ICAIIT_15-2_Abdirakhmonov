"""Figure 4 from the output folder of backtest.py.  usage: figure4.py BACKTEST_FOLDER OUT.png   (needs matplotlib; makes named Golden Dragon and CRRC)"""
import sys,numpy as np,pandas as pd,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
d=pd.read_csv(sys.argv[1]+'/bus_months.csv'); R=pd.read_csv(sys.argv[1]+'/reliability.csv'); g=d[d.make=='Golden Dragon']; h=d[d.make=='CRRC']
def roc(y,s):
    o=np.argsort(-s,kind='stable'); y=y[o]; s=s[o]; k=np.r_[np.where(np.diff(s))[0],len(s)-1]; return np.r_[0,np.cumsum(1-y)[k]/(1-y).sum()],np.r_[0,np.cumsum(y)[k]/y.sum()]
plt.rcParams.update({'font.family':'STIXGeneral','mathtext.fontset':'stix','font.size':9,'xtick.labelsize':7,'ytick.labelsize':7,'axes.labelsize':9,'legend.fontsize':7,'legend.frameon':False,'axes.spines.top':False,'axes.spines.right':False})
fig,(a,b)=plt.subplots(2,1,figsize=(2.95,3.55),height_ratios=[1.1,1])
for x in(a,b): x.plot([0,1],[0,1],color='#aaaaaa',lw=.7)
for z,s,l,c,st,w in((g,'Q_censored','GD, risk model','#1b6ca8','-',1.7),(g,'Q_logit','GD, logistic','#1b6ca8',(0,(4,1.4)),1.2),(g,'cnt','GD, recent count','#1b6ca8',(0,(1,1.2)),1.3),(h,'Q_censored','CRRC, risk model','#c0531f','-',1.7),(h,'cnt','CRRC, recent count','#c0531f',(0,(1,1.2)),1.3)): a.plot(*roc(z.y.values,z[s].values),color=c,ls=st,lw=w,label=l)
a.set(xlabel='False positive rate',ylabel='True positive rate',xlim=(-.02,1.02),ylim=(-.02,1.03)); a.legend(loc='lower right',bbox_to_anchor=(1.03,-.04),handlelength=1.8,labelspacing=.12,borderaxespad=.2)
for s,l,m,c,f in(('Q_complete','complete-only fit','s','#8a8a8a','white'),('C_complete',r'complete-only, with $\kappa$','^','#444444','#444444'),('Q_censored','censored fit','o','#1b6ca8','#1b6ca8')): z=R[(R.make=='Golden Dragon')&(R.score==s)]; b.plot(z.predicted,z.observed,marker=m,color=c,mfc=f,ms=4.2,lw=1.2,label=l)
b.set(xlabel='Predicted 30-day risk',ylabel='Observed frequency',xlim=(0,1),ylim=(0,1)); b.legend(loc='upper left',handlelength=1.8,labelspacing=.15,borderaxespad=.1)
a.text(-.2,1,'(a)',transform=a.transAxes); b.text(-.2,1,'(b)',transform=b.transAxes); fig.tight_layout(h_pad=.5); fig.savefig(sys.argv[2],dpi=400)
