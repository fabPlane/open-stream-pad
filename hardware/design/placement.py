"""Compare all placements to Fabdesk's CAM export before generating quote files."""
import csv,json,zipfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
parts=json.loads((root/'design/parts.json').read_text())
rows=list(csv.DictReader((root/'exports/cam/assembly/board-pos.csv').open()))
assert len(rows)==len(parts)==76 and set(parts)=={r['Ref']for r in rows}
for row in rows:
    p=parts[row['Ref']]
    assert row['Side']=='top' and float(row['Rot'])==0
    assert [float(row['PosX']),-float(row['PosY'])]==p['xy']
    assert p['label']==row['Val'] and p['footprint']==row['Package']
dest=root.parent/'manufacturing'
group={}
with (dest/'CPL_Direct02_R3.csv').open('w',encoding='utf-8-sig',newline='') as out:
    w=csv.writer(out)
    w.writerow(['Designator','Mid X','Mid Y','Layer','Rotation'])
    for r,p in parts.items():
        group.setdefault((p['mpn'],p['footprint'],p['sku']),[]).append(r)
        x,y=p['xy']
        w.writerow([r,'%.6fmm'%x,'%.6fmm'%(-y),'Top',270 if r in ('U2','U3') else 180 if r in ('Q1','Q2','U4','U5','U6','U7') else 0])
with (dest/'BOM_Direct02.csv').open('w',encoding='utf-8-sig',newline='') as out:
    w=csv.writer(out)
    w.writerow(['Comment','Designator','Footprint','LCSC Part #'])
    for (mpn,foot,sku),refs in group.items():w.writerow([mpn,','.join(refs),foot,sku])
# The release archive is built only from the checked route-mode drill and Gerber set.
files=sorted((root/'checks/cam-review').iterdir())
assert len(files)==11 and all(f.is_file() for f in files)
with zipfile.ZipFile(dest/'Gerber_Direct02.zip','w',zipfile.ZIP_DEFLATED) as z:
    for f in files:z.write(f,f.name)
with zipfile.ZipFile(dest/'Gerber_Direct02.zip') as z:
    assert len(z.namelist())==11
    for n in z.namelist(): assert z.read(n)==(root/'checks/cam-review'/n).read_bytes()
print(len(group),'stock numbers',len(parts),'placements. All 11 Gerber/drill files match CAM inputs.')

# Optional alternate quote only if the factory declines the post-reflow operation.
alt=root/'checks/optional-without-display'
alt.mkdir(exist_ok=True)
for kind in ('CPL_Direct02_R3','BOM_Direct02'):
    with (dest/(kind+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    extra=[r for r in rows if r['Designator']=='DS1']
    assert len(extra)==1
    with (alt/(kind+'_omit_DS1.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(r for r in rows if r['Designator']!='DS1')
