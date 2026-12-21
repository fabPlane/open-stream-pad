"""Repeat seeded virtual days using the shipped keyboard entry point. Run on a desktop."""
import argparse,ast,collections,csv,hashlib,json,os,random,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
p=Path(__file__).resolve().parents[1]
def marks():
 f=p/'firmware'
 if not (f/'banks.json').is_file():f=p.parent/'firmware/CIRCUITPY'
 files={'firmware/'+x.name:x for x in sorted([*f.glob('*.py'),*f.glob('*.json')])}
 files.update({'design/'+x:p/'design'/x for x in ['fault_tests.py','simulate.py']})
 return {k:hashlib.sha256(v.read_bytes()).hexdigest() for k,v in files.items()}
def run_day(dayseed):
 i,seed=dayseed
 report=target/f'day-{i:03d}.txt'
 if not report.exists():
  proc=subprocess.run([sys.executable,'-B','-u','design/fault_tests.py','--seed',str(seed),'--hours','24','--system-only'],cwd=p,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
  if proc.returncode:
   report.with_suffix('.failure').write_text(proc.stdout)
   raise RuntimeError(seed,proc.stdout[-480:])
  assert marks()==fingerprints
  report.write_text(proc.stdout)
 text=report.read_text().splitlines()[-1]
 assert f'Seed {seed} ' in text and text.startswith('Virtual elapsed 24.')
 stats=ast.literal_eval(text[text.index('{'):])
 assert stats['down']==stats['up'] and stats['down']>0 and stats['standby']>0
 return dict(day=i,seed=seed,**stats)
if __name__=='__main__':
 ap=argparse.ArgumentParser()
 ap.add_argument('path',type=Path,help='Empty output directory or partial results from this build')
 ap.add_argument('--days',type=int,default=1,choices=range(1,121),metavar='1..120')
 ap.add_argument('--jobs',type=int,choices=(1,2,3,4),default=1)
 opts=ap.parse_args()
 target=opts.path.resolve()
 target.mkdir(parents=True,exist_ok=True)
 fingerprints=marks()
 mp=target/'hashes.json'
 if mp.exists():assert json.loads(mp.read_text())==fingerprints,'Use a separate directory for each build'
 elif any(target.iterdir()):raise ValueError('Output directory must be empty')
 mp.write_text(json.dumps(fingerprints,indent=1)+'\n')
 seeds=random.Random(0xDA0397).sample(range(10000,2147483647),120)
 totals=collections.Counter()
 with ThreadPoolExecutor(opts.jobs) as pool,(target/'days.csv').open('w',newline='') as out:
  for row in pool.map(run_day,enumerate(seeds[:opts.days],1)):
   day=row['day']
   if day==1:
    w=csv.DictWriter(out,fieldnames=list(row.keys()))
    w.writeheader()
   w.writerow(row);out.flush()
   totals.update({k:v for k,v in row.items() if k not in ('day','seed')})
   print('Day',day,'completed.',row['scans'],'scans.',row['down'],'pairs.',flush=True)
   (target/'totals.json').write_text(json.dumps(dict(days=day,counts=totals),indent=1)+'\n')
 assert marks()==fingerprints
 print('Complete',dict(totals))
