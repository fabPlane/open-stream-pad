"""Compare all placements to Fabdesk's CAM export before generating quote files."""
import csv,json,zipfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
plane_count=json.loads((root/'circuit.netlist.json').read_text())['board']['copperLayers']
assert plane_count in (2,4)
ncam=9+plane_count
parts=json.loads((root/'Build/parts.json').read_text())
rows=list(csv.DictReader((root/'exports/cam/assembly/board-pos.csv').open()))
assert len(rows)==len(parts)==97 and set(parts)=={r['Ref']for r in rows}
for row in rows:
    p=parts[row['Ref']]
    assert row['Side']=='top' and float(row['Rot'])==0
    assert [float(row['PosX']),-float(row['PosY'])]==p['xy']
    assert p['label']==row['Val'] and p['footprint']==row['Package']
dest=root.parent/'manufacturing'
assert parts['R25']==dict(mpn='1206W4F1300T5E', label='130R', sku='C17914', xy=[40.65,39.45], footprint='Res_1206')
assert parts['DS1']['sku']=='C18723026' and parts['U1']['sku']=='C17209540'
dest.mkdir(exist_ok=True)
assert len({p['sku'] for p in parts.values()})==30
group={}
with (dest/'CPL_Direct03_R4.csv').open('w',encoding='utf-8-sig',newline='') as out:
    w=csv.writer(out)
    w.writerow(['Designator','Mid X','Mid Y','Layer','Rotation'])
    for r,p in parts.items():
        group.setdefault((p['mpn'],p['footprint'],p['sku']),[]).append(r)
        x,y=p['xy']
        w.writerow([r,'%.6fmm'%x,'%.6fmm'%(-y),'Top',270 if r in ('U2','U3') else 180 if r in tuple('U'+str(i) for i in range(4,13)) else 0])
with (dest/'BOM_Direct03.csv').open('w',encoding='utf-8-sig',newline='') as out:
    w=csv.writer(out)
    w.writerow(['Comment','Designator','Footprint','LCSC Part #'])
    for (mpn,foot,sku),refs in group.items():w.writerow([mpn,','.join(refs),foot,sku])
# The release archive is built only from the checked route-mode drill and Gerber set.
files=sorted((root/'checks/cam-review').iterdir())
assert len(files)==ncam and all(f.is_file() for f in files)
# Preserve the original quote bytes. The checks below refuse mismatched files.
archive=dest/'Gerber_Direct03.zip'
if not archive.exists():
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for f in files:
            header=zipfile.ZipInfo(f.name,date_time=(2026,12,21,0,0,0))
            header.compress_type=zipfile.ZIP_DEFLATED
            header.external_attr=0o100644<<16
            z.writestr(header,f.read_bytes())
with zipfile.ZipFile(dest/'Gerber_Direct03.zip') as z:
    assert sorted(z.namelist())==[f.name for f in files]
    for n in z.namelist(): assert z.read(n)==(root/'checks/cam-review'/n).read_bytes()
print(len(group),'stock numbers',len(parts),'placements. All packaged Gerber/drill files match CAM inputs.')
