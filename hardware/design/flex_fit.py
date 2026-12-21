"""DS1 registration on actual front mask and copper. Projected 2D geometry only.
Wisevision X096-2864KSWPG01-H30, Rev A, page 5. Millimeters.
"""
from cam_network import layer,xy,figure,pins,pads,expected,s,box
from shapely.affinity import rotate,translate
from itertools import product

def screen():
    ids=['DS1.'+str(i)for i in range(1,31)]
    index={v:k for k,v in pins.items()}
    centers=[index[ref]for ref in ids]
    assert all(abs(x-(59.85+.70*i))<1e-6 and abs(y+35.52)<1e-6 for i,(x,y)in enumerate(centers))
    assert not set(centers)&set(map(xy,layer('F_Paste.gtp')))
    mask={xy(o):figure(o) for o in layer('F_Mask.gts')}
    lands=[mask[q].intersection(pads[q])for q in centers]
    for a in lands:
        u,v,w,h=a.bounds
        assert abs(w-u-.4)<.0001 and abs(h-v-3.15)<.0001
    nets={ref:name for name,items in expected.items() for ref in items}
    ordered=[nets[ref] for ref in ids]
    assert ordered==('GND FLY2_HI FLY2_LO FLY1_HI FLY1_LO VBAT'.split()+['NC DS1.7']+
        'GND OLED_LOGIC GND OLED_LOGIC GND GND OLED_RST GND GND GND SCL SDA SDA GND GND GND GND GND ISCREEN VCOMH PUMP GND GND'.split())
    print('DS1. All 30 exposed solder lands at 0.70 pitch. No paste. Pin 1 left in component view.')
    print('Panel 24.70 x 16.60 mm, centered X 70.00. Nominal glass top Y 6.00, contact row Y 35.52 down.')
    print('Align fingers first. Assumptions beyond sheet p5 include straight evenly spaced fingers,')
    print('center alignment +/-0.075 X, +/-0.15 Y and +/-0.40 degree angular error about row center.')
    small=1.;cover=1.;gap=1.;tail=1.;cases=0
    # Full tolerance endpoints for span, contact width and contact length.
    # The data sheet supplies an overall pitch span. This model uses linear pitch.
    for span,width,length,dx,dy,angle in product((20.25,20.35),(.37,.43),(1.8,2.2),(-.075,.075),(-.15,.15),(-.4,.4)):
        for i,q in enumerate(lands):
            x=(i-14.5)*span/29
            f=box(x-width/2,-length/2,x+width/2,length/2)
            f=translate(rotate(f,angle,origin=(0,0)),70+dx,-35.52+dy)
            overlap=f.intersection(q).area
            cover=min(cover,overlap/f.area)
            small=min(small,overlap)
            tail=min(tail,f.bounds[1]-q.bounds[1],q.bounds[3]-f.bounds[3])
            for j in (i-1,i+1):
                if 0<=j<30:gap=min(gap,f.distance(lands[j]))
            cases+=1
    print('%d projected finger checks. Minimum overlap %.4f mm2, coverage %.2f percent.'%(cases,small,100*cover))
    print('Minimum gap to adjacent exposed pad %.4f mm, remaining pad length at either end %.4f mm.'%(gap,tail))
    assert cases==1920 and cover>.65 and gap>.14 and tail>.2
    displaced=translate(lands[0],.70,0)
    assert not displaced.intersects(lands[0])and displaced.intersection(lands[1]).area>1
    print('Detected a one-pitch shift. Areas are geometric overlap only. Actual metal, contact face, solder, peel and retention require inspection.')
if __name__=='__main__':screen()
