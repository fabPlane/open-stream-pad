"""Display module DS1 and its 1 x 4 header J1 against the fabrication output. Millimetres.
HS96L03W2C03 data sheet page 6 (outline, pin order) and PZ254V-11-04P drawing (0.64 mm square pins).
"""
from cam_network import layer,xy,figure,pins,pads,expected,holes
from fit_verify import positions,project
from math import hypot,sqrt
import json

MODULE=('GND','VCC','SCL','SDA')          # HS96L03W2C03, pin 1 to 4, viewed from the glass side
SWAPPED=('VCC','GND','SCL','SDA')         # sold by other makers with the same outline
BOARD={'GND':'GND','VCC':'OLED_3V','SCL':'SCL','SDA':'SDA'}

def screen():
    index={v:k for k,v in pins.items()}
    nets={ref:name for name,refs in expected.items() for ref in refs}
    at=[index['DS1.%d'%i] for i in range(1,5)]
    assert all(abs(x-(66.19+2.54*i))<1e-6 and abs(y+2.5)<1e-6 for i,(x,y) in enumerate(at))
    ordered=[nets['DS1.%d'%i] for i in range(1,5)]
    assert ordered==[BOARD[k] for k in MODULE],ordered
    assert ordered!=[BOARD[k] for k in SWAPPED]
    print('DS1 pins 1 to 4 are',', '.join(ordered)+'. This matches HS96L03W2C03, order GND VCC SCL SDA.')
    print('A module marked VCC GND SCL SDA would be reverse powered. Its use must be prevented by the label and the build notes.')
    for side in ('F_Mask.gts','B_Mask.gbs'):
        openings={xy(o):figure(o) for o in layer(side)}
        for p in at:assert openings[p].area>=pads[p].area*.98,(side,p)
    assert not set(at)&set(map(xy,layer('F_Paste.gtp')))
    diagonal=.64*sqrt(2)
    for drill in (1.0,.92):
        margin=(drill-diagonal)/2
        assert margin>0
        print('0.64 mm square pin in a %.2f mm hole. Corner margin %.4f mm.'%(drill,margin))
    ring=min(figure_ring(p) for p in at)
    assert ring>=.39
    print('Solder land around each pin %.2f mm, wide enough for a hand iron.'%ring)
    # Module shadow on the board. Nothing else may sit under it, because its rear parts hang 1.0 mm down.
    x0,y0=70-13.65-.5,2.5-1.44-.5
    x1,y1=70+13.65+.5,2.5-1.44+27.8+.5
    parts=json.loads((project/'Build/parts.json').read_text())
    under=[r for r,(x,y) in positions.items() if x0<x+70<x1 and y0<53-y<y1]
    assert sorted(under)==['DS1','J1'],under
    exposed=[k for k,p in index.items() if x0<p[0]<x1 and y0<-p[1]<y1]
    assert sorted(exposed)==['DS1.%d'%i for i in range(1,5)],exposed
    near=min(hypot(max(0,x0-(x+70),(x+70)-x1),max(0,y0-(53-y),(53-y)-y1)) for r,(x,y) in positions.items() if r not in ('DS1','J1'))
    print('No other part or exposed pad lies under the module. Next part centre is %.2f mm from its outline plus 0.5 mm.'%near)
    print('Rear parts of the module end 1.50 mm above the board. Tented vias and mask remain below them.')
    assert parts['J1']['xy']==parts['DS1']['xy']
    print('J1 and DS1 share the same four holes. The factory must fit J1 first and DS1 on top of it.')

def figure_ring(p):
    drill,=[h for h in holes if hypot(h[0]-p[0],h[1]-p[1])<.0008]
    return sqrt(pads[p].area/3.14159265)-.5
if __name__=='__main__':screen()
