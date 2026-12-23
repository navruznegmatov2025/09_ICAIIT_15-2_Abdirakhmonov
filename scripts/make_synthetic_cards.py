"""SYNTHETIC cards in the input format, only to test the scripts.  They are generated from the assumed parameters below and are not data of any operator.
usage: make_synthetic_cards.py OUT.csv [seed]"""
import sys,numpy as np,pandas as pd
g=np.random.default_rng(int(sys.argv[2]) if len(sys.argv)>2 else 2026); rows=[]
PARTS={'release bearing':(2.08,33.9),'spring leaf':(1.17,9.5),'brake pads':(2.4,28.),'alternator':(1.6,70.),'water pump':(2.,90.),'V-belt':(1.8,40.),'door valve':(1.1,45.)}
for make,nb,start,end,lday in(('SYN-A',32,'2021-11-01','2025-06-30',.108),('SYN-B',19,'2024-09-01','2026-07-31',.19)):
    for i in range(nb):
        bus=f'{make}-{i+1:02d}'; l=lday*g.uniform(.6,1.4); frail=g.gamma(8,1/8); date=pd.Timestamp(start)+pd.Timedelta(days=int(g.integers(0,60))); E=pd.Timestamp(end); odo=g.uniform(20,150) if make=='SYN-A' else g.uniform(0,20)
        nxt={k:h/frail*g.weibull(b)*g.uniform(0,1) for k,(b,h) in PARTS.items()}; nxt={k:odo+v for k,v in nxt.items()}; to=odo+10; rows.append((bus,make,date,odo,'TO-1','','',0))
        while date<E:
            date+=pd.Timedelta(days=1); odo+=l*g.gamma(12,1/12)*(g.random()>.07)
            for k,v in list(nxt.items()):
                if odo>=v:
                    if g.random()<.25: date+=pd.Timedelta(days=int(1+g.geometric(.2)))        # waiting for the part, true value known here
                    if date<=E: rows.append((bus,make,date,odo,'unscheduled','',k,0))
                    b,h=PARTS[k]; nxt[k]=odo+h/frail*g.weibull(b)
            if odo>=to and date<=E: rows.append((bus,make,date,odo,'TO-1','','',0)); to=odo+10
d=pd.DataFrame(rows,columns='bus make date odo_km service system part no_driver'.split()); d['odo_km']=(d.odo_km*1000).round().astype(int); d['date']=d.date.dt.strftime('%Y-%m-%d'); d.to_csv(sys.argv[1],index=False); print(len(d),'rows',d.make.value_counts().to_dict())
