"""Check this complete Direct 03 kit offline with Python 3.10+. No CAD dependencies."""
from pathlib import Path
import csv,json,hashlib,zipfile,random
from decimal import Decimal as D

base=Path(__file__).resolve().parent
hw=base/'hardware'
mf=base/'manufacturing'
checks=hw/'checks'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def verify():
    if not __debug__:raise RuntimeError('Run without -O to enable all checks')
    assert digest(hw/'board.kicad_pcb')=='e5069e18e92ee1d7fa9298ef4e2edf4d58ff80f50257d4e37b8fd3f537f78cdb'
    assert digest(hw/'board.kicad_sch')=='70274e085ceb148a3308240cc2ecc85df33fe31b09930f41c2e3aa3f9d61b77b'
    assert digest(hw/'circuit.netlist.json')=='bc2053926565ff8bdb602a80c34a266115a9d5a8db0406e809c17cb35cdfe311'
    assert digest(mf/'SHA256SUMS')=='7ecf4cb6496da3e7c47a4773e2e0cedd6c328699902f828f84a5b39318f61754'
    # Keep these snapshots separate from later catalog readings or local customizations.
    assert digest(base/'docs/parts.csv')=='945cc263a31349df7458e32d3ae18f0483b5617962f29e347840ce66403a57cf'
    assert digest(base/'docs/costs.csv')=='8ed2f2f582fe42d6ed5fbe479e8cc376ac55c3e93e721d27ddb0589cc97ba08a'
    assert digest(base/'firmware/runtime/XIAO.uf2')=='b5b8128fdd705be50ba5dd70b355fc497c3ed6fcfd03c7f4ba1b11d3d90afa7d'
    assert digest(hw/'design/gesture_sweep.py')=='98916e8ebd7a68cdfe32dc5f47f44883aef3eb93fa619b876226134023d51a70'
    project=json.loads((hw/'fabdesk.json').read_text())
    assert project['board']==dict(widthMm=140,heightMm=106,layers=4) and not project['allowedDrcWarnings']
    drc=(checks/'drc.rpt').read_text()
    assert all('Found 0 '+kind in drc for kind in ('DRC violations','unconnected pads','Footprint errors'))
    assert 'ERC messages: 0  Errors 0  Warnings 0' in (checks/'erc.rpt').read_text()
    for path,root in [(mf/'SHA256SUMS',mf),(checks/'firmware-hashes.txt',base)]:
        for line in path.read_text().splitlines():
            expected,k=line.split()
            assert digest(root/k)==expected,k
    with zipfile.ZipFile(mf/'Gerber_Direct03.zip') as z:
        assert len(z.namelist())==13 and z.testzip() is None
        for n in z.namelist():assert z.read(n)==(checks/'cam-review'/n).read_bytes(),n
    bom=rows(mf/'BOM_Direct03.csv')
    cpl=rows(mf/'CPL_Direct03_R4.csv')
    stock=rows(base/'docs/parts.csv')
    parts=json.loads((hw/'Build/parts.json').read_text())
    assert len(stock)==len(bom)==len({r['LCSC Part #'] for r in bom})==30
    assert len(cpl)==len(parts)==len({r['Designator'] for r in cpl})==97
    docs=checks/'catalog-check.csv'
    assert digest(docs)=='80dbaf2703f9d93c1391619b4248b239566156ac688a970bfb3e6673f2f2084c'
    records=rows(docs)
    assert len(records)==30
    for spec,line in zip(records,stock):
        assert (spec['References'],spec['JLCPCB number'],spec['Manufacturer number'])==(
            line['Designators'],line['JLCPCB number'],line['Part'])
    visited=set()
    for r,line in zip(bom,stock):
        refs=r['Designator'].split(',')
        assert r['Designator']==line['Designators']
        assert r['LCSC Part #']==line['JLCPCB number']
        assert r['Comment']==line['Part']
        for ref in refs:
            p=parts[ref]
            assert ref not in visited and (p['sku'],p['mpn'],p['footprint'])==(r['LCSC Part #'],r['Comment'],r['Footprint']),ref
            visited.add(ref)
        n=len(refs)
        assert n==int(line['Per PCB']) and n*5==int(line['On five'])
        assert int(line['Catalog stock'])>=int(line['Quoted quantity'])==n*5+int(line['Allowance'])
    assert visited==set(parts) and parts['R25']['sku']=='C17914'
    assert parts['R25']==dict(mpn='1206W4F1300T5E',label='130R',sku='C17914',xy=[40.65,39.45],footprint='Res_1206')
    survey=rows(checks/'placement-check.csv')
    footprint={r['Reference']:r for r in survey}
    assert len(survey)==len(footprint)==97 and set(footprint)==visited
    assert set(r['Designator'] for r in cpl)==visited
    for ref,sku,count in [('DS1','C18723026',30),('U1','C17209540',14),('ENC1','C470748',7)]:
        assert parts[ref]['sku']==sku and int(footprint[ref]['Pad count'])==count
        rec,=[line for line in stock if line['JLCPCB number']==sku]
        assert int(rec['On five'])==5 and int(rec['Quoted quantity'])>=5
    for r in cpl:
        ref=r['Designator']
        x,y=parts[ref]['xy']
        f=footprint[ref]
        assert (f['JLCPCB'],f['MPN'])==(parts[ref]['sku'],parts[ref]['mpn']),ref
        assert float(f['Board datum X'])==x and float(f['Board datum Y down'])==y,ref
        assert float(f['CPL angle'])==float(r['Rotation']),ref
        assert r['Layer']=='Top'
        assert float(r['Mid X'][:-2])==x and float(r['Mid Y'][:-2])==-y,ref
        assert float(r['Rotation'])==(270 if ref in ('U2','U3') else 180 if ref in {'U'+str(i)for i in range(4,13)} else 0),ref
    assert sum(int(r['Quoted quantity'])for r in stock)==688
    subtotal=sum(D(r['Line USD'])for r in stock).quantize(D('.01'))
    costs=[D(r['USD'])for r in rows(base/'docs/costs.csv')]
    assert costs[2]==subtotal==D('145.39')
    assert sum(costs[:8])==costs[8]==D('302.36')
    assert sum(costs[8:10])==costs[10]==D('305.67')
    assert (costs[10]/5).quantize(D('.01'))==costs[11]
    print('PASS Direct 03 board, schematic, 13 manufacturing layers/files and firmware fingerprints.')
    print('PASS 97 placements, 30 stock snapshot lines, 485 placements on five boards, 688 priced units.')
    print('Estimate USD 305.67 with separate rail removal. No live stock check, reservation or production approval.')
    for rel,report,id_key,hash_key,reps in [
        ('stl','slice-checks.csv','STL','STL SHA-256',8),('plates','plate-checks.csv','plate','sha256',4)]:
        files={p.name:digest(p)for p in (base/'enclosure'/rel).glob('*') if p.is_file() and not p.name.startswith('.')}
        records=rows(checks/report)
        assert len(files)==(15 if rel=='stl' else 8)
        assert len(records)==len(files)*reps
        for name,h in files.items():
            matches=[r for r in records if r[id_key]==name and r[hash_key]==h]
            assert len(matches)==reps and all(int(r.get('alerts',r.get('Slicer alerts')))==0 for r in matches),name
            if rel=='stl':
                assert all(float(r['Nozzle mm'])==.4 and not int(r['Support moves']) for r in matches),name
                assert {(r['Perimeters'],float(r['Layer mm'])) for r in matches}=={
                    (kind,h) for kind in ('arachne','classic') for h in (.12,.16,.20,.24)},name
            else:
                assert {(r['generator'],float(r['layer_mm'])) for r in matches}=={
                    ('arachne',.12),('arachne',.2),('classic',.16),('classic',.24)},name
    print('PASS all 15 STL and 8 plate fingerprints match the recorded slice checks.')
    log=checks/'endurance'
    assert log.is_dir(),'The endurance report is missing'
    hashes=json.loads((log/'hashes.json').read_text())
    assert len(hashes)==8
    for key,h in hashes.items():
        f=base/'firmware/CIRCUITPY'/Path(key).name if key.startswith('firmware/') else hw/key
        assert digest(f)==h,key
    days=rows(log/'days.csv')
    summary=json.loads((log/'totals.json').read_text())
    assert len(days)==summary['days']==len({r['seed']for r in days})==120
    for key,v in summary['counts'].items():assert sum(int(r[key])for r in days)==v,key
    assert summary['counts']['scans']==2690007055
    assert summary['counts']['down']==summary['counts']['up']==26284472
    assert [int(r['day']) for r in days]==list(range(1,121))
    assert [int(r['seed']) for r in days]==random.Random(0xDA0397).sample(range(10000,2147483647),120)
    assert all(int(r['down'])==int(r['up'])>0 and int(r['standby'])>0 for r in days)
    print('PASS 120 independently seeded simulated days with matched firmware and balanced HID presses and releases.')
    print('These checks cover the files. The assembly, fit and USB power checks for a real board are in docs/status.md.')
if __name__=='__main__':verify()
