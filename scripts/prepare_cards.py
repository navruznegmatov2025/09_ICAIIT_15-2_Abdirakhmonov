"""Transcribed cards (parse_cards.py) -> anonymous input table of the evaluation.  usage: prepare_cards.py RAW.csv OUT.csv KEY.csv
Kept: numbered, dated rows that are not struck out.  Tyres are flagged as service "tyre" (they are managed separately) and are not part of the 4,750 records.
odo_km is the reading as written; it is cleaned in fleet.distance().
Bus codes replace the number plates; drivers, phone numbers and remarks are dropped."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,pandas as pd; from classify import *
d=pd.read_csv(sys.argv[1]); d['date']=pd.to_datetime(d.date,errors='coerce'); d['odo']=pd.to_numeric(d.odo,errors='coerce'); d=d[pd.to_numeric(d.no,errors='coerce').notna()&d.date.notna()].reset_index(drop=True)
q=pd.to_numeric(d.qty.astype(str).str.replace(',','.'),errors='coerce')
c=[classify(a,b,x,y,z) for a,b,x,y,z in zip(d.name,d.cat.fillna(''),d.note.fillna(''),d.unit.fillna(''),q)]; d['service']=[x[0] for x in c]; d['part']=[x[1] for x in c]
d=d[~d.service.isin(['note','deleted'])].copy(); d['make']=np.where(d.model.str.contains('CRRC'),'CRRC','Golden Dragon')
KEY=sys.argv[3]                                                   # private file plate -> code, drawn once at random and never published
if not os.path.exists(KEY):
    g=np.random.default_rng(); k=[(b,('GD' if m[0]=='G' else 'CR')+f'-{i:02d}') for m,h in d.groupby('make') for i,b in enumerate(g.permutation(sorted(h.bus.unique())),1)]; pd.DataFrame(k,columns=['plate','code']).to_csv(KEY,index=False)
code=dict(pd.read_csv(KEY).values)
d['bus']=d.bus.map(code); d['odo_km']=d.odo.where(d.odo>0).round().astype('Int64'); d['system']=''; d['no_driver']=d.driver.fillna('').str.lower().str.contains('без вод').astype(int); d['route']=d.route.astype(str).str.extract(r'(\d+)')[0].fillna('')
d['date']=d.date.dt.strftime('%Y-%m-%d'); d=d.sort_values(['make','bus','date','odo_km'],kind='stable')[['bus','make','route','date','odo_km','service','system','part','no_driver']]; d.to_csv(sys.argv[2],index=False)
t=pd.crosstab(d.service,d.make); print(t); print('without tyres',(t.drop(index='tyre')).sum().to_dict())
from fleet import read_cards
x=read_cards(sys.argv[2]); print('odometer readings not accepted or missing',x.groupby('make').odo_ok.agg(lambda s:int((~s).sum())).to_dict(),'million km',(x.groupby(['make','bus']).odo.agg(lambda s:s.max()-s.min()).groupby('make').sum()/1e3).round(2).to_dict())
