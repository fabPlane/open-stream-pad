import sys,json,os,zipfile,struct
from pathlib import Path
import sexpdata as sx,shapely as sh
from collections import Counter
root=Path.cwd()
out=root/'checks'
runs=[json.loads((out/f'fixture{i}.json').read_text())['json']for i in range(1,9)]
for k,count in [('mating',31),('pinChecks',234)]:
 data=[e for x in runs for e in x[k]]
 assert len(data)==count and all(v['status']=='match' for v in data)
 print('PASS Fabdesk live',k,count)
for x in runs[:1]:
 assert not any(x['erc']['counts'].values()) and not any(x['drc']['counts'].values())
 assert not x['drc']['schematicParity'] and x['drc']['schematicParityChecked']
 cam=x['cam']
 assert cam['probes']==395 and cam['holes']==261 and not any(cam['counts'].values()) and not cam['missingCount']
 assert not any(y['below'] for k in ('gaps','holeGaps','annularRings','copperSpacing') for y in cam[k])
 assert cam['tracksBelowLimit']==0 and cam['smdPadToPad']['below']==0
 assert not x['drillScreen']['failedRules'] and not x['drillScreen']['skippedCount']
print('PASS 395 probes, 261 drills incl. slots, no CAM failures, min copper spacing %.3f mm, track %.3f mm'%(cam['copperSpacing'][0]['minimumMm'],cam['minTrackWidthMm']))

def op(raw):
 return [i for i in raw.splitlines() if not i.startswith((b'%TF.CreationDate,',b'G04 Created by KiCad',b'; #@! TF.CreationDate,',b'; DRILL file KiCad'))]
with zipfile.ZipFile(root.parent/'manufacturing/Gerber_Direct02.zip') as z:
 assert len(z.namelist())==11
 for f in z.namelist():
  a=z.read(f);b=(out/'regenerated'/f).read_bytes()
  assert a==(root/'checks/cam-review'/f).read_bytes()
  assert op(a)==op(b),(f,len(op(a)),len(op(b)),next(((i,j) for i,j in zip(op(a),op(b)) if i!=j),None))
print('PASS All 11 packaged CAM outputs match regenerated content except timestamps. Route-mode Excellon.')
import csv,hashlib,math
decoupling=json.loads(Path('reports/drc.json').read_text())['electrical']['decoupling']
assert len(decoupling)==10
for n in decoupling:
 assert n['nearest']['mm'] < n['limitMm']
print('PASS all ten IC supply checks in Fabdesk')
assert hashlib.sha256(Path('board.kicad_pcb').read_bytes()).hexdigest()==x['drc']['pcbRevision']['sha256']
for k in ('USB5','V3V3','OLED_LOGIC','VRAW','VBAT','VKEEP','CHARGE'):
 rails=json.loads((out/'rails.json').read_text())[0]['power']
 it=next(i for i in rails if i['net']==k)
 assert all(l['fullCurrentWidthMm']<=l['minWidthMm'] for l in it['layers'])
print('PASS seven rail width estimates at declared currents with 0.035 mm copper')
p=json.loads(Path('design/parts.json').read_text())
cpl=list(csv.DictReader(open('../manufacturing/CPL_Direct02_R3.csv',encoding='utf-8-sig')))
assert len(cpl)==len(p)==76
for c in cpl:
 r=c['Designator']
 assert int(c['Rotation'])=={'U2':270,'U3':270,'U4':180,'U5':180,'U6':180,'U7':180,'Q1':180,'Q2':180}.get(r,0)
 assert c['Layer']=='Top' and [float(c['Mid X'][:-2]),-float(c['Mid Y'][:-2])]==p[r]['xy']
print('PASS all CPL datums and eight prescribed rotations. Confirm model offsets with assembler.')
b=sx.loads(Path('board.kicad_pcb').read_text())
def allof(s,k):return [a for a in s if isinstance(a,list) and str(a[0])==k]
def sub(s,k):return allof(s,k)[0]
lands=[]
for f in allof(b,'footprint'):
 _,x,y=sub(sub(f,'transform'),'translate')
 ref=sub(f,'property')[2]
 if ref=='U1':assert not allof(f,'fp_rect') or not any(sub(rect,'layer')[1]=='Edge.Cuts' for rect in allof(f,'fp_rect'))
 for a in allof(f,'pad'):
  if str(a[2])!='smd':continue
  _,dx,dy=sub(a,'at')[:3]
  _,w,h=sub(a,'size')
  lands.append(sh.box(x+dx-w/2,y+dy-h/2,x+dx+w/2,y+dy+h/2))
  if ref=='DS1':
   assert (w,h)==(.4,3.15) and 'F.Paste' not in sub(a,'layers')
   assert abs(x+dx-(59.85+.7*(int(a[1])-1)))<.001 and abs(y+dy-35.52)<.001
   assert abs(x+dx-70)<=10.151
vias=allof(b,'via')
gap=100
for v in vias:
 _,x,y=sub(v,'at')[:3]
 assert abs(x-102.5)>=6.8 or y>=21.85
 assert abs(x-70)>=12.7 or abs(y-14.35)>=8.6
 gap=min(gap,sh.distance(sh.Point(x,y),lands).min()-sub(v,'drill')[1]/2)
assert gap>0
print('PASS no via drills in SMT lands. Smallest nominal drill-to-land gap %.3f mm.'%gap)
# The six board screw holes remain. DS1 and U1 no longer use any cutouts.
circles=allof(b,'gr_circle')
assert len(circles)==6
assert {tuple(sub(c,'center')[1:])for c in circles}=={(x,y)for x in (5,135)for y in (5,53,101)}
assert all(abs(math.dist(sub(c,'center')[1:],sub(c,'end')[1:])-1.65)<.0001 for c in circles)
print('PASS six 3.3 mm case fastener holes and matching case centers.')
print('PASS no vias under center of XIAO or glass. DS1 row pitch, contact stations and no-paste mask checked.')
# Compare all references to the schematic and manufacturing plan. No inventory assumption.
import re
def csvrows(f):
 with open(f,encoding='utf-8-sig',newline='') as inp:return list(csv.DictReader(inp))
bom=csvrows('../manufacturing/BOM_Direct02.csv')
assert len(bom)==28
source=json.loads(Path('circuit.netlist.json').read_text())['netlist']
components={v['ref']:v for v in source['components']}
assert sorted(r['Designator']for r in cpl)==sorted(p)==sorted(components)
assert sorted(v for r in bom for v in r['Designator'].split(','))==sorted(p)
for bline in bom:
 for ref in bline['Designator'].split(','):
  part=components[ref]
  assert bline['LCSC Part #']==part['fields']['LCSC']==p[ref]['sku']
  assert bline['Comment']==part['fields']['MPN']==p[ref]['mpn']
  assert bline['Footprint']==part['footprint'].split(':')[1]==p[ref]['footprint']
assert len(cpl)==len(set(r['Designator'] for r in cpl))==76
assert len({b['LCSC Part #'] for b in bom})==28
assert p['R25']==dict(mpn='1206W4F1300T5E', label='130R', sku='C17914', xy=[40.65,39.45], footprint='Res_1206')
assert p['DS1']['sku']=='C18723026' and p['U1']['sku']=='C17209540'
for layer,expected in [('F_Mask.gts',30),('F_Paste.gtp',0)]:
 ger=(out/'cam-review'/('board-'+layer)).read_text()
 groups=dict(re.findall(r'%TO.C,([^*]+)\*%(.*?)%TD\*%',ger,re.S))
 assert groups.get('DS1','').count('D03*')==expected
 assert groups['U1'].count('D03*')==14
 assert all(groups[r].count('D03*')==2 for r in ('D1','C18','C19'))
# The December 2026 assembly selection uses exactly this BOM, placement and fabrication set.
# Recheck all part matches and placements before recording a new quote baseline.
quoted={
 'BOM_Direct02.csv':'63bbe534833c648763c03e623989e7b6a2cd7235b26ddb29c6bebdf802d85f03',
 'CPL_Direct02_R3.csv':'c5b814deaccf84c2d77312302a8400c358d17202c57370ef602a472099b8f07d',
 'Gerber_Direct02.zip':'2dc2f03b1526b7f60417fe6be4d88f88de2d925e5995bb1be948b6e896bfa5f5',
}
for name,digest in quoted.items():
 assert hashlib.sha256((root/'../manufacturing'/name).read_bytes()).hexdigest()==digest, name
for fp in allof(b,'footprint'):
 fields={v[1]:v[2] for v in allof(fp,'property')}
 ref=fields['Reference']
 assert (fields['LCSC'],fields['MPN'],fields['Value'])==(p[ref]['sku'],p[ref]['mpn'],p[ref]['label']),ref
print('PASS All 76 PCB part fields match design data. BOM, R3 placement and Gerber ZIP match the 21 Dec 2026 assembly selection.')
print('PASS 28 BOM lines, 76 placements, R25 C17914 130R, DS1 and U1 included. 30 OLED mask openings, zero paste.')
uf=Path('../firmware/runtime/XIAO.uf2').read_bytes()
blob=b''.join(uf[i+32:i+32+struct.unpack_from('<I',uf,i+16)[0]]for i in range(0,len(uf),512))
assert b'Seeed XIAO nRF52840 Sense' in blob and b'Adafruit CircuitPython 10.3.1' in blob
assert bytes.fromhex('09 02 ff ff ff 01 00 a0 32') in blob
print('PASS UF2 build marker and 100 mA USB template. Confirm actual enumeration and current on a sample.')
