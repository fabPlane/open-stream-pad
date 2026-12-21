"""Check bootloader payload format, actual report descriptors and commands independently of bindings."""
from pathlib import Path
import sys,struct,json,hashlib
project=Path(__file__).resolve().parents[1]
firm=project/'firmware'
if not (firm/'banks.json').is_file():firm=project.parent/'firmware/CIRCUITPY'
sys.path.insert(0,str(firm))
from controls import report
def run(path):
 blob=path.read_bytes()
 assert hashlib.sha256(blob).hexdigest()=='b5b8128fdd705be50ba5dd70b355fc497c3ed6fcfd03c7f4ba1b11d3d90afa7d'
 assert len(blob)%512==0
 count=len(blob)//512
 payload=bytearray()
 for idx in range(count):
  mark1,mark2,flag,addr,size,block,total,family=struct.unpack_from('<8I',blob,idx*512)
  assert (mark1,mark2,flag,size,family)==(0x0A324655,0x9E5D5157,0x2000,256,0xADA52840)
  assert (addr,block,total)==((0x27000 if idx==0 else 0x28000+(idx-1)*256),idx,count)
  assert struct.unpack_from('<I',blob,idx*512+508)[0]==0x0AB16F30
  payload.extend(blob[idx*512+32:idx*512+32+size])
 assert b'CircuitPython 10.3.1' in payload and b'Seeed XIAO nRF52840 Sense' in payload
 for name in ('monotonic_ns','IncrementalEncoder','usb_connected','send_report','writeto_then_readfrom'):
  assert name.encode() in payload,name
 # CircuitPython tag 10.3.1 shared-module/usb_hid/report_descriptors.c
 # Verify the whole descriptor embedded in the binary, not just a version string.
 descs=[bytes.fromhex('05010906a1018501050719e029e71500250175019508810295017508810195057501050819012905910295017503910195067508150026ff00050719002aff008100c0'),
        bytes.fromhex('050c0901a1018503751095011501268c0219012a8c028100c0')]
 for desc in descs:assert payload.count(desc)==1
 # Verify the 100 mA configuration template. Check actual enumeration on a powered sample.
 cfg=bytes.fromhex('0902ffffff0100a032')
 assert payload.count(cfg)==1
 print('UF2',count,'blocks, nRF52840, CircuitPython 10.3.1. Configuration template copies',payload.count(cfg))
 print('Matched stock keyboard and consumer control report descriptors in the UF2.')
 media={'Mute':0xe2,'Volume Up':0xe9,'Volume Down':0xea,'Play/Pause':0xcd,'Next Track':0xb5,'Prev Track':0xb6,'Stop':0xb7}
 for name,k in media.items():assert report(name)==(12,struct.pack('<H',k))
 for line in ('','Shift '):
  header=bytes((2 if line else 0,0))
  for i,k in enumerate((*range(0x3a,0x46),*range(0x68,0x74)),1):
   assert report(line+'F'+str(i))==(1,header+bytes([k])+bytes(5))
  for i,k in enumerate([0x62,*range(0x59,0x62)]):
   assert report(line+'Numpad '+str(i))==(1,header+bytes([k])+bytes(5))
 profiles=json.loads((firm/'banks.json').read_text())
 assert len(profiles)==3 and all(len(z)==15 for z in profiles)
 for rows in profiles:
  assert len({report(row['send'])for row in rows})==15
 for invalid in ('F0','F25','Shift Shift F4','Numpad 10','Volume','Mute all'):
  try:report(invalid)
  except ValueError:pass
  else:raise AssertionError(invalid)
 print('PASS 75 valid shortcut encodings and six invalid strings. The 45 default slots are unique within each bank.')
 print('Physical enumeration, bootloader 0.6.1 or later, bank labels, host shortcuts and measured current require a device.')
if __name__=='__main__':
 path=project/'usb/XIAO.uf2'
 if not path.is_file():path=project.parent/'firmware/runtime/XIAO.uf2'
 run(path)
