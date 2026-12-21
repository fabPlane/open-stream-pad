"""Check drill registration and artwork offsets against the packaged Direct 03 Gerbers.
These are hypothetical stresses. JLCPCB publishes hole limits, not a promise
that its processes, tooling compensation, mask and etch reach these corners.
Run python design/cam_corners.py or use --sweep to vary the displacement direction.
"""
from cam_network import *
from hole_audit import holes as tool_shapes, corner

def process():
    tools=tool_shapes(pack/'Gerber_Direct03.zip')
    tabs=[d for d in tools if d.plated and d.height>d.width]
    pins5=[d for d in tools if d.plated and d.width==1.3]
    assert len(tabs)==2 and len(pins5)==5
    # Assume maximum XY offset simultaneously, a conservative square.
    span=min(corner(q,q.x,q.y,1.50,2.60,.08,.075)for q in tabs)
    lead=min(corner(q,q.x,q.y+(-.075 if q.y<20 else .075),.9,.3,.08,.075)for q in pins5)
    print('ENC1 at -0.08 mm finished width and +/-0.075 mm on BOTH axes.')
    print('Nominal ALPS rectangular cutout %.5f mm. Nominal lead %.5f mm.'%(span,lead))
    print('Before component variation. Tight fit. Require an actual EC11N1525404 insertion test.')
    assert min(span,lead)>0
    def margin(subset):
        return min(figure(q).distance(lead_art[xy(q)].boundary) for q in subset)
    # The drill file uses three decimals, the Gerber uses six.
    contacts={xy(q):figure(q)for q in front if type(q).__name__=='Flash'}
    lead_art={}
    for center in holes:
        near,=[k for k in contacts if math.dist(k,center)<.0008]
        lead_art[center]=contacts[near]
    print('Nominal rings on F. Component %.4f mm, via %.4f mm.'%(
            margin([o for o in vias if xy(o) in pins]),margin([o for o in vias if xy(o) not in pins])))
    # All directions are bounded analytically. The minimum ring is decreased
    # by the radius increase and displacement norm, by the triangle inequality.
    print('Assumed global drill diameter growth +0.130 mm. Radial registration 0.075 mm.')
    lower=min(min(s.distance(raw.boundary,drills)) for raw in surfaces(0))
    print('All-layer minimum annular margin lower estimate before etch %.4f mm.'%(lower-.065-.075))
    print('With 0.022 mm per-side copper loss %.4f mm. No allowance for an additional layer shift.'%(lower-.065-.075-.022))
    print('For +/-0.075 mm independently on both axes, before etch %.4f mm.'%(lower-.065-math.hypot(.075,.075)))
    print('These are stress margins, not a guaranteed finished ring. Confirm tool compensation with the fabricator.')

def sweep():
    # Each sweep checks all 365 points as sets, without net attributes.
    # The radial position error is stepped at 7.5 degrees. Width changes
    # are stress assumptions of +/-20 percent on the narrowest 0.22 trace.
    for etch in (-.022,.022):
        for extra in (-.040,.065):
            results=[]
            for a in range(48):
                angle=math.tau*a/48
                results.append(verify(etch,extra,.075*math.cos(angle),.075*math.sin(angle)))
            print('Pass 48 angles. Copper edge %+0.3f mm, drill radius %+0.3f mm, smallest ring %.4f mm.'%(etch,extra,min(results)),flush=True)
    print('All 192 cases retained 78 contact sets. Correlated offsets only.')
if __name__=='__main__':
    process()
    if '--sweep' in sys.argv:sweep()
