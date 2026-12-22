"""Walkthrough 04–06. Build one continuous river, switchback and gorge floor."""
before_valley=H.copy()
before_valley_d=d.copy()
approach=[(-15,-412,105),(-20,-384,103),(-23,-358,101),(-24,-350,100.5),
          (-23.6,-343,100.15),(-24,-338,100),(-27,-331,100.25),
          (-28,-323,100.64),(-24,-312,101.45),(-22,-301,102.2),
          (-26,-281,105),(-22,-259,107),(-13,-233,110),(-17,-211,113),
          (-13,-187,116.3),(-12,-169,119),(-8,-155,121.6),(-9,-144,123.4),
          (-8.62,-138,124.44),(-5.3,-131,125.98),(-3,-125,127.23),(-2.8,-119,128.68),
          (-5,-109,131.12),(-5.14,-101,133.25),(-5.48,-96,134.46),
          (-5.61,-92,135.42),(-5.57,-89,136.13),(-5.33,-85,137),
          (-4.88,-81,137.9),(-4.36,-77,138.75),(-3.7,-70,140.15),(-2.95,-63,141.85),
          (-1.7,-55,143.7),(-.88,-50.6,144.6),(0,-46,145),(1.1,-40,145),(0,-33,145)]
road=road[:road.index(approach[0])]+approach+road[road.index(approach[-1])+1:]
channel=[(-84,-406,82),(-55,-380,89),(-47,-359,96.9),(-40.8,-347,98.06),
         (-36.3,-334,98.77),(-44,-321,99.2),(-37,-300,99.97),(-43,-277,101),
         (-39,-257,102.4),(-33,-238,104),(-40,-209,106.5),(-34,-187,109.5),
         (-26,-165,114.6),(-26,-143,120.38),(-22.4,-129,122.69),(-25,-119,123.44),
         (-26,-109,125.5),(-27,-96,127.62),(-24,-84,130.2),(-22,-70,133.2),
         (-28,-53,138.1),(-37,-32,142.35),(-42,-22,144.9),(-48,-10,147.1),
         (-52,-2,148.05),(-58,9,148.81),(-66,23,149.59),(-76,38,150.05),
         (-80,57,151.1),(-90,75,153.55),(-103,98,160)]
def river_width(y):
    return np.interp(y,[-406,-373,-340,-274,-187,-150,-125,-94,-67,-32,-10,12,38,65,98],
                     [12,6,4.7,5.38,6.7,6.9,6.45,6.2,8.15,7.1,6.65,5.9,6,6.8,11.65])
def section(pts,y,index):
    return np.interp(y,[v[1] for v in pts],[v[index] for v in pts])
def sculpt():
    sl=grid(-312,255,-414,-23)
    x,y=xy(sl)
    a,b,c,e=(m0[sl] for m0 in (n,m,q,p))
    rib=4.1*b+1.15*c+.42*e
    rx=section(channel,y,0);water=section(channel,y,2)
    px=section(approach,y,0);bed=section(approach,y,2)
    # Valley sides step out from the bank and draw in around the bridge.
    throat=smooth(-247,-103,y)
    wallL=np.interp(y,[-412,-325,-246,-179,-126,-91,-61,-28],[-216,-189,-158,-133,-101,-73,-56,-54])
    wallR=np.interp(y,[-412,-330,-247,-174,-126,-90,-64,-28],[174,138,103,75,52,31,17,14])
    wallL+=7*a+rib
    wallR+=5*a+rib*.73
    throatWall=np.interp(y,[-172,-134,-108,-85,-66,-50,-34],[-95,-53,-44,-38,-35,-38,-48])
    eastWall=np.interp(y,[-172,-136,-110,-96,-84,-76,-63,-48,-32],[65,31,22,13,7,6,9,14,19])
    wallL=mix(wallL,throatWall+rib*.49,smooth(-168,-124,y))
    wallR=mix(wallR,eastWall+rib*.52,smooth(-168,-121,y))
    wallL-=smooth(-201,-120,y)*smooth(-64,-108,y)*5.8
    wallR+=14.*smooth(-278,-191,y)*smooth(-100,-158,y)
    towall=np.maximum(wallL-x,x-wallR)
    stream=np.abs(x-rx)-river_width(y)+.44*c+.38*b+.23*e
    side=x<rx
    alongbank=np.maximum(0,stream)
    offset=abs(x-px)
    floor=bed+.10*offset+np.maximum(0,offset-22)*.19+np.maximum(0,offset-60)*.33
    floor+=3.4*a+rib*.39
    # The opposite side dips under the opening of the central arch.
    bank=water+.36+np.maximum(0,stream)*(.178+throat*.16)+.22*c+.12*e
    floor=np.where(side,mix(bank,floor,smooth(8,56,alongbank)),floor)
    bankHeight=water-2.7+smooth(-3.,2.6,stream)*3.23+.16*e+.16*c
    trailShelf=bed+np.clip(floor-bed,-.29*offset,.29*offset)
    floor=np.where(side,floor,trailShelf)
    floor=mix(bankHeight,floor,smooth(.05,mix(8.,5.4,throat),stream))
    # Folded rock buttresses. Lower saddles leave open sky above the viaduct.
    face=smooth(-9.-12*(1-throat),19.+21*(1-throat),towall)
    high=180+43*throat+np.minimum(67,np.maximum(0,towall)*.49)
    high+=13*a+rib*1.5+np.where(side,-4,6)
    high+=np.maximum(0,42-ellipse_local(x,y,-154,-160,2.9,2.8))
    high+=np.maximum(0,40-ellipse_local(x,y,144,-162,2.6,3.6))
    # Round off the outer shoulders before the gorge. Leave a broken ridge
    # rising behind the narrower walls, with a dip on either side.
    ridge=np.interp(y,[-389,-305,-253,-213,-168,-125,-86,-42,-25],
                    [128,131,140,146,170,173,190,193,195])
    crest=ridge+6.8*a+2.7*b+1.2*c+4.8*np.sin(x*.11+y*.033)
    crest+=9.*np.sin(x*.047-y*.022)*smooth(-293,-165,y)
    crest-=smooth(-280,-195,y)*smooth(-106,-145,y)*(8.+12.*smooth(52,106,x))
    crest-=smooth(-234,-155,y)*smooth(-85,-118,y)*smooth(-60,-120,x)*6.
    high=np.minimum(high,crest)
    floor=mix(floor,high,face)
    floor=np.minimum(floor,np.maximum(bed+2.,crest+3.))
    # Soft moor shoulders give way to a wooded trough, then the cliff wall.
    shoulder=bed+np.maximum(offset-5,0)*.114+np.maximum(offset-24,0)*.22+2.1*a+.5*b
    floor=mix(floor,shoulder,smooth(-369,-322,y)*smooth(-165,-249,y)*smooth(5.,14.,stream)*smooth(95.,54.,offset))
    # Broad rocky terraces outside the crest, then a steep cut on the inside.
    ramp=bed+np.minimum(offset,14)*.068+.25*c+.09*e
    ramp=mix(ramp,floor,smooth(4,17,offset))
    floor=mix(floor,ramp,smooth(1,7,stream)*smooth(22,8,offset))
    floor=mix(floor,bed+e*.036,smooth(5.4,1.86,offset))
    floor=mix(floor,145+.05*e,smooth(-57,-49,y)*smooth(13,9,abs(x)))
    # Taper the inner lip along the sight line to the central span.
    lip=np.interp(y,[-134,-116,-100,-92,-83,-69,-54,-41,-32],[-14,-10,-11.4,-11.3,-10,-8.1,-12.5,-17,-21])
    lower=water+.33+np.clip((x-lip)*.54,-.24,3.)+.18*e
    cut=smooth(-137,-115,y)*smooth(-34,-42,y)*smooth(1.5,-1.1,x-lip)*smooth(-2,1,x-rx)
    floor=mix(floor,np.minimum(floor,lower),cut)
    # A stable shoulder below the lamps and hut, with the drop just beyond.
    shoulder=smooth(-109,-98,y)*smooth(-48,-56,y)*smooth(5.5,3.4,offset)
    floor=mix(floor,bed+.055*c+.035*e,shoulder)
    # Keep a bench beneath the gate towers.
    floor=mix(floor,145.,smooth(19,13,abs(x))*smooth(-57,-49,y)*smooth(-31,-40,y)*smooth(2,5,offset))
    fade=smooth(-412,-378,y)*smooth(-24,-39,y)*smooth(-309,-227,x)*smooth(249,182,x)
    # Leave the highlands facing the loch unchanged.
    fade*=1-smooth(-229,-307,y)*smooth(-118,-170,x)
    H[sl]=mix(H[sl],floor,fade)
    # Seam with the earlier reaches, clear of the tower and house footings.
    seam=smooth(6,1,stream)*smooth(-406,-396,y)*smooth(-23,-29,y)
    H[sl]=mix(H[sl],bankHeight,seam)
    # The outer two plots extend south past the edge of the village.
    frontage=smooth(9.,7.1,np.maximum(abs(abs(x)-19.),abs(y+20.)))
    H[sl]=mix(H[sl],before_valley[sl],frontage)
def ellipse_local(x,y,a,b,w,h):return np.hypot((x-a)/w,(y-b)/h)
sculpt()
def upstream():
    # Pass beneath the central span and around the western ends of the terraces.
    sl=grid(-128,-27,-38,103)
    x,y=xy(sl)
    rx=section(channel,y,0);water=section(channel,y,2)
    bank=abs(x-rx)-river_width(y)+.35*q[sl]+.26*m[sl]
    margin=smooth(-38,-29,y)*smooth(-27,-31,x)*smooth(103,96,y)*smooth(-128,-120,x)
    for px,py,_,*rest in plots:
        if px<0 and py<115:
            margin*=smooth(8.,11.,np.maximum(abs(x-px),abs(y-py)))
    bed=water-3.05+smooth(-2.8,2.45,bank)*3.58+.18*q[sl]+.14*p[sl]
    shelf=water+.47+np.maximum(bank,0)*.33+.33*m[sl]+.24*q[sl]
    bed=mix(bed,shelf,smooth(.65,3.6,bank))
    H[sl]=mix(H[sl],bed,margin*smooth(12.,3.,bank))
upstream()
v_dist,v_level=nearest(approach)
blend(v_level+.021*p,smooth(4.7,1.95,v_dist)*smooth(-417,-403,Y)*smooth(-31,-41,Y))
d=mix(d,v_dist,smooth(-419,-405,Y)*smooth(-29,-45,Y))
del v_level,v_dist
# The rest of the river and all village terraces retain their original data.
assert np.array_equal(H[Y<=-420],before_valley[Y<=-420])
protected=(Y>=-23)&((X>=-27)|(X<=-128)|(Y>=103))
assert np.array_equal(H[protected],before_valley[protected])
for px,py,_,*rest in plots:
    pad_slice=grid(px-7,px+7,py-7,py+7)
    assert np.array_equal(H[pad_slice],before_valley[pad_slice]),(px,py)
