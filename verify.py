"""Check this complete Value 07 kit offline with Python 3.10+. No CAD dependencies."""
from pathlib import Path
import csv,json,hashlib,zipfile,random
from decimal import Decimal as D

base=Path(__file__).resolve().parent
hw=base/'hardware'
mf=base/'manufacturing'
checks=hw/'checks'
NEW_STL={'01-Tray.stl','02-Direct-round.stl','Alt-OLED-square.stl','Fit-Display-off-board.stl'}
NEW_PLATES={'01-Tray.3mf','02-Round-cover.3mf','Alt-02-Square-cover.3mf'}
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def verify():
    if not __debug__:raise RuntimeError('Run without -O to enable all checks')
    # Fingerprints of the reviewed set. A mixed or edited kit stops here.
    listed=set()
    for line in (checks/'kit-hashes.txt').read_text().splitlines():
        expected,k=line.split('  ',1)
        assert digest(base/k)==expected,'Changed file: '+k
        listed.add(k)
    for folder in ('manufacturing','enclosure/stl','enclosure/plates','firmware/CIRCUITPY','firmware/runtime'):
        found={p.relative_to(base).as_posix() for p in (base/folder).iterdir() if p.is_file() and not p.name.startswith('.') and p.name not in ('README.md','SHA256SUMS')}
        assert found<=listed,('Unknown file',found-listed)
    assert digest(hw/'board.kicad_pcb')=='a89a189cb4af4dd81e848253858b6ca305737874b849e745ac9505678d1a409b'
    project=json.loads((hw/'fabdesk.json').read_text())
    assert (project['board']['widthMm'],project['board']['heightMm'],project['board']['layers'])==(140,106,2)
    drc=json.loads((hw/'reports/drc.json').read_text());erc=json.loads((hw/'reports/erc.json').read_text())
    assert drc['counts']=={'errors':0,'warnings':0,'unconnected':0} and not drc['schematicParity'] and drc['schematicParityChecked']
    assert drc['pcbRevision']['sha256']==digest(hw/'board.kicad_pcb') and erc['counts']=={'errors':0,'warnings':0}
    for line in (mf/'SHA256SUMS').read_text().splitlines():
        expected,k=line.split()
        assert digest(mf/k)==expected,k
    with zipfile.ZipFile(mf/'Gerber_Value07.zip') as z:
        assert z.testzip() is None and len(z.namelist())==11
        for n in z.namelist():assert z.read(n)==(checks/'cam-review'/n).read_bytes(),n
    bom=rows(mf/'BOM_Value07.csv');cpl=rows(mf/'CPL_Value07.csv');stock=rows(base/'docs/parts.csv')
    parts=json.loads((hw/'Build/parts.json').read_text())
    assert len(stock)==len(bom)==len({r['LCSC Part #'] for r in bom})==17
    assert len(cpl)==len(parts)==len({r['Designator'] for r in cpl})==57
    visited=set()
    for r,line in zip(bom,stock):
        refs=r['Designator'].split(',')
        assert (r['Designator'],r['LCSC Part #'],r['Comment'])==(line['Designators'],line['JLCPCB number'],line['Part'])
        for ref in refs:
            p=parts[ref]
            assert ref not in visited and (p['sku'],p['mpn'],p['footprint'])==(r['LCSC Part #'],r['Comment'],r['Footprint']),ref
            visited.add(ref)
        assert len(refs)==int(line['Per PCB']) and len(refs)*5==int(line['On five'])<=int(line['Estimated quantity'])
    assert visited==set(parts)=={r['Designator'] for r in cpl}
    for ref,sku in [('DS1','C5248080'),('J1','C492403'),('U1','C17209540'),('ENC1','C470748')]:assert parts[ref]['sku']==sku
    assert parts['DS1']['xy']==parts['J1']['xy'],'The display module sits on its header'
    for r in cpl:
        ref=r['Designator'];x,y=parts[ref]['xy']
        assert r['Layer']=='Top' and float(r['Mid X'].removesuffix('mm'))==x and float(r['Mid Y'].removesuffix('mm'))==-y,ref
        assert float(r['Rotation'])==(270 if ref in ('U2','U3') else 180 if ref in ('U4','U12') else 0),ref
    # The display plugs in the wrong way round if these four nets move.
    pads={a:n for a,n in PINS.items()}
    nets=json.loads((hw/'circuit.netlist.json').read_text())['netlist']['nets']
    actual={q['pin']:n['name'] for n in nets for q in n['nodes'] if q['ref']=='DS1'}
    assert actual==pads,actual
    subtotal=sum(D(r['Estimated line USD'])for r in stock).quantize(D('.01'))
    costs=[D(r['USD'])for r in rows(base/'docs/costs.csv')]
    assert costs[2]==subtotal and sum(costs[:8])==costs[8] and costs[8]+costs[9]==costs[10] and (costs[10]/5).quantize(D('.01'))==costs[11]
    print('PASS Value 07 board, schematic reports, 11 factory layers and drills, and firmware fingerprints.')
    print('PASS 57 placements, 17 part numbers, 285 placements on five boards. Display pins GND, VCC, SCL, SDA.')
    print('Estimate USD %s for five with rail removal. Not a quote. No stock check or production approval.'%costs[10])
    for rel,report,id_key,hash_key,reps,new,total in [
        ('stl','slice-checks.csv','STL','STL SHA-256',8,NEW_STL,15),('plates','plate-checks.csv','plate','sha256',4,NEW_PLATES,8)]:
        files={p.name:digest(p)for p in (base/'enclosure'/rel).glob('*') if p.is_file() and not p.name.startswith('.')}
        records=rows(checks/report)
        assert len(files)==total and len(records)==(total-len(new))*reps and new<=set(files)
        for name,h in files.items():
            matches=[r for r in records if r[id_key]==name]
            if name in new:assert not matches,name;continue
            assert len(matches)==reps and all(r[hash_key]==h and int(r.get('alerts',r.get('Slicer alerts')))==0 for r in matches),name
    print('PASS 11 of 15 STLs and 5 of 8 plates match recorded slicer checks. The new tray, covers and display sample have no slicer record yet.')
    log=checks/'endurance'
    hashes=json.loads((log/'hashes.json').read_text())
    assert len(hashes)==8
    for key,h in hashes.items():
        f=base/'firmware/CIRCUITPY'/Path(key).name if key.startswith('firmware/') else hw/key
        assert digest(f)==h,key
    days=rows(log/'days.csv');summary=json.loads((log/'totals.json').read_text())
    assert len(days)==summary['days']==len({r['seed']for r in days})>=8
    for key,v in summary['counts'].items():assert sum(int(r[key])for r in days)==v,key
    assert summary['counts']['down']==summary['counts']['up']>0
    assert [int(r['seed']) for r in days]==random.Random(0xDA0397).sample(range(10000,2147483647),120)[:len(days)]
    assert all(int(r['down'])==int(r['up'])>0 and int(r['standby'])>0 for r in days)
    print('PASS %d independently seeded simulated days with matched firmware and balanced key presses and releases.'%len(days))
    print('These checks cover the files. The assembly, fit and USB power checks for a real board are in docs/status.md.')
PINS={'1':'GND','2':'OLED_3V','3':'SCL','4':'SDA'}
if __name__=='__main__':verify()
