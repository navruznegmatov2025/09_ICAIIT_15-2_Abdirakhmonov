"""Workbook of transcribed repair cards -> one table row per card row (still with plates and names: PRIVATE, not published).  usage: parse_cards.py BOOK.xlsx OUT.csv"""
import sys,openpyxl,re,pandas as pd,datetime as dt
w=openpyxl.load_workbook(sys.argv[1]); out=[]
for s in w:
    bus=model=route=None; page=None
    for r in s.iter_rows():
        v=[c.value for c in r]; a=str(v[0]) if v[0] is not None else ''
        if 'ЙЎНАЛИШ' in a.upper() or "YO'NALISH" in a.upper(): route=re.match(r'\s*(\d+)',a).group(1) if re.match(r'\s*(\d+)',a) else a; continue
        if a.startswith('Марка'): model=v[2]; continue
        if a.startswith('Гос'): bus=v[2]; continue
        if bus is None or a in('№','Заборная карта') or a.startswith('Изоҳ') or all(x is None for x in v): continue
        k=str(v[10]) if v[10] is not None else ''; m=re.search(r'(\d+)-саҳифа',k); page=m.group(1) if m else page
        out.append(dict(sheet=s.title,row=r[0].row,route=route,bus=bus,model=model,page=page,no=v[0],name=v[1],date=v[2],unit=v[3],qty=v[4],cat=v[5],nxt=v[6],odo=v[7],driver=v[8],note=v[10],strike=bool(r[1].font and r[1].font.strike)))
d=pd.DataFrame(out); d.to_csv(sys.argv[2],index=False); print(len(d),d.groupby('sheet').agg(rows=('row','size'),buses=('bus','nunique')))
