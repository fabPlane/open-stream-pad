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
assert parts['R25']==dict(mpn='1206W4F1300T5E', label='130R', sku='C17914', xy=[40.65,39.45], footprint='Res_1206')
assert parts['DS1']['sku']=='C18723026' and parts['U1']['sku']=='C17209540'
assert len({p['sku'] for p in parts.values()})==28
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
# Preserve an already verified ZIP exactly, including timestamps and compression.
archive=dest/'Gerber_Direct02.zip'
if not archive.exists():
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for f in files:z.write(f,f.name)
with zipfile.ZipFile(dest/'Gerber_Direct02.zip') as z:
    assert sorted(z.namelist())==[f.name for f in files]
    for n in z.namelist(): assert z.read(n)==(root/'checks/cam-review'/n).read_bytes()
print(len(group),'stock numbers',len(parts),'placements. All 11 Gerber/drill files match CAM inputs.')
