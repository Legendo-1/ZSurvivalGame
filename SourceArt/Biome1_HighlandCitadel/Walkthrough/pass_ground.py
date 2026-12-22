"""Walkthrough 13 to 15, in metres, east / north / elevation."""
from pathlib import Path
import numpy as np
WEST=[(6.0, 277, 225), (5.22, 289, 230.8), (10.98, 301, 237.3), (13.71, 311.9, 243.45), (16.05, 320.5, 247.36), (14.18, 326, 249.4), (11.61,331.6,250.45),
      (10.05,335.5,251.16),(10.57,338.5,251.83),(10.42,341.5,252.82),
      (7.14,345.8,254.03),(4.18,350.23,255.46),(4.43,354.7,257.35),
      (7.49,360,260.52),(8.2,364,261.65),(9.34,369.5,262.19),
      (9.45,373.,262.54),(9.91,376.,262.88),(13.69,381.52,263.69),
      (14.09,384.36,264.1),(11.52,388.42,264.71),(11.25,391.7,265.1),
      (14.07,395.16,265.7),(18.45,398.47,266.24),(22.1,401.3,266.72),
      (26.25, 405.62, 267.8), (32.52, 410.2, 268.4), (41.5, 414.6, 269.64), (51.59, 424.52, 272.45), (56.7, 436.0, 273.82), (57.0, 442, 274), (57.0, 450, 274)]
EAST=[(57,450,274),(107.9,450,274),(111.9,453.5,274),(114.13,460.8,274.1),(116.56,464,274.52),(121.66,468.9,277.06),(124.6,472.7,278.12),(123.1,476.1,278.46),(114.58,485.3,281.8),(114.94,489.37,282.6),(122.42,494.5,285.21),(140.28,501.7,290.46),(144.4,505.3,291.6),(143.7,509.5,292.32),(132.24,519.17,298.4),(133.12,523.,299.1),(156.38,530.6,306.12),(173.26,539.3,311.3),(175.2,542.7,312.4),(168,551.1,316.6),(169.28,554.72,317.25),(196,558,325),(221.61,563.4,333.2),(230,568,335),(230,581,335)]
def mountain_pass(H,road):
    a=next(i for i,r in enumerate(road) if r[1]==277)
    b=next(i for i,r in enumerate(road) if r[1]==581)
    road[a:b+1]=WEST[:-1]+EAST
    sl=np.s_[417:737,909:1280]
    j,i=np.mgrid[sl]
    x,y=(i-1008)/1.008,(1008-j)/1.008
    h=H[sl]
    def f(a,b,v):
        t=np.clip((v-a)/(b-a),0,1)
        return t*t*(3-2*t)
    def waves(x,y):
        return np.sin(x+.21*y)*np.cos(y-.15*x)+.42*np.sin(2.31*x-.79*y)+.29*np.cos(4.1*x+3.4*y)
    w=waves(x*.13,y*.087)
    r=waves(x*.61,y*.36)
    crag=w*3.3+r*1.45+waves(x*1.4,y*.96)*.63
    def blend(z,weight):
        h[:]+=weight*(z-h)
    def route(points):
        d=np.full(x.shape,999.);g=d.copy()
        for (a,b,z),(u,v,h1) in zip(points,points[1:]):
            dx=u-a;dy=v-b
            t=np.clip(((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy),0,1)
            dist=np.hypot(x-a-t*dx,y-b-t*dy)
            g=np.where(dist<d,z+(h1-z)*t,g);d=np.minimum(d,dist)
        return d,g
    # A deep bed opens on the outside of each bend. The inside is rock.
    wd,wz=route(WEST)
    ex,ny,ht=np.array(WEST).T
    axis=np.interp(y,ny,ex);off=x-axis
    grade=np.interp(y,ny,ht)
    bed=115+.044*(y-375)+crag*1.25
    inner=grade+np.maximum(0,-off-2.8)*2.91+crag*1.27
    rim=grade-.55+crag*.43+np.minimum(0,4.-off)*2.66
    wmass=np.where(off<0,inner,rim)
    wmass+=f(2.88,7.88,off+.19*r)*(bed-wmass)
    blend(wmass,f(276,286,y)*f(415,394,y)*f(-22.,-7.,off)*f(81,56,x))
    # Lower the remote ridge above the source so the broken peaks are visible.
    crown=288.+.42*(y-417)+crag*1.29
    for a,b,z,l,k in [(-43,442,358,1.2,1.55),(-26,470,361,1.7,1.29),
                         (3,478,353,1.19,1.52),(16,469,335,1.45,1.2),(-18,400,327,1.13,2.2)]:
        crown=np.maximum(crown,z-np.hypot(l*(x-a+crag*.68),k*(y-b))+crag)
    blend(crown,f(-92,-47,x)*f(45,12,x)*f(372,407,y)*f(555,492,y))
    # Cascades feed a collecting pool behind the causeway. Its outlet passes
    # under the masonry and falls south-east into the same bed as the river.
    basin=265.1+.39*crag
    crest=291.2+.12*(y-421)+crag*.46
    shelf=basin+f(415.8,420.8,y-.43*w)*(crest-basin)
    shelf+=f(422.,449.,y)*(crown-shelf)
    shelf+=f(7,18,abs(x-14.5))*np.maximum(0,crown-shelf)*.75
    blend(shelf,f(-7,7,x)*f(40,26,x)*f(388,411,y)*f(451,433,y))
    blend(265.2+crag*.25,f(1,11,x)*f(28,22,x)*f(383,395,y)*f(418,414,y))
    spill=266.18+.14*crag
    edge=400.+.54*(x-28)
    blend(bed+f(-3,0,y-edge)*(spill-bed),f(17,24,x)*f(40,33,x)*f(384,396,y)*f(419,410,y))
    # Undercut the lip just beyond the walkway. Outflow sheets cross
    # this edge, with the west side breaking first.
    seam=399.8+.57*(x-27.)+.17*r
    blend(bed+f(-3.42,-.53,y-seam)*(265.63+.14*r-bed),
          f(17.4,22.,x)*f(39.,31.,x)*f(374.,391.,y)*f(407.,402.,y))
    # Tilt the top edge of the source, preserving a slightly higher
    # island of exposed rock in the middle of the stream.
    source=291.62-.17*r+1.25*f(1.8,.7,abs(x-11.1))
    blend(basin+f(415.15,419.62,y-.21*r)*(source-basin),
          f(1.,6.,x)*f(25.,19.,x)*f(411.,414.,y)*f(430.,423.,y))
    # Granite promontory beneath the tower.
    rock=271+crag*.28+np.clip((y-441)*.15,-4.,2.)
    front=np.interp(x,[27,35,44,55,62,67],[405,410,416,423,432,436])
    prom=f(400,414,y)*f(28,36,x)*f(73,64,x)*f(486,458,y)
    blend(bed+f(-6.,1.,y-front+w*.94)*(rock-bed),prom)
    blend(273.93,f(11.,7.4,np.maximum(abs(x-57),abs(y-450))))
    # The opposing bank closes in to frame the river between the falls and
    # the arch. Hold this new knuckle below the earlier view from the village.
    bank=np.interp(y,[330,353,376,393,414,431,447],[87,78,74,76,87,97,102])
    right=251.+.31*(y-370)+crag*1.2+np.clip(x-bank-4,0,23)*1.06
    right=np.minimum(right,219+.36*(y-330)+np.maximum(x-76,0)*1.21+crag)
    blend(bed+(right-bed)*f(-4.5,3.,x-bank+w),f(330,360,y)*f(447,424,y)*f(46,66,x)*f(113,94,x))
    blend(np.minimum(h,bed),f(46,58,x)*f(78,60,x)*f(348,369,y)*f(419,401,y))
    # Beyond the east gate the cut slope rises beside a continuous chain
    # of hairpin turns. The west side drops away to the central cleft.
    ed,ez=route(EAST[1:])
    yy=[450,461,474,487,502,514,521,534,545,555,568,581]
    spine=np.interp(y,yy,[274,274,277,282,289,294,298,306,313,317,330,333])
    rim=np.interp(y,yy,[103,106,107,110,116,123,127,131,140,158,181,197])
    top=spine+.07*(x-130)+crag*.68
    face=np.interp(y,yy,[125,130,134,149,155,161,174,194,208,226,245,250])
    top+=np.maximum(0.,x-face)*1.66
    top=np.minimum(top,ez+np.maximum(0.,ed-3.1)*1.32+abs(crag))
    foot=124+.08*(y-450)+crag*2.
    net=foot+(top-foot)*f(-7,1,x-rim+w*.78)
    east=f(79,94,x)*f(265,229,x)*f(429,447,y)*f(585,561,y)
    blend(net,east)
    # Follow a snow apron between the turns. Grade away the protruding
    # ridges that cut across the line of the stairs when seen from the gate.
    ramp=np.interp(y,[452,464,476,487,502,518,535,559],[273.8,274.24,277.1,281.45,288.,296.51,304.,317.])
    shoulder=ramp+.105*(x-rim-8.)+.23*crag+.073*r
    shoulder+=np.maximum(x-face+2.41,0)*1.37
    shoulder=np.minimum(shoulder,ez-.36+np.maximum(ed-2.33,0)*1.32)
    # Roughen the exposed bank, retaining a clear margin at every step.
    shoulder+=np.minimum(1.,np.maximum(0.,ed-3.1)*.51)*(.27*w+.24*r)
    blend(shoulder,f(449.,458.,y)*f(561.,543.,y)*f(-1.,2.25,x-rim)*f(12.,1.,x-face))
    # The upper gap below the cathedral bridge stays open.
    blend(np.minimum(h,155+crag+.34*(y-530)),f(47,79,x)*f(1.,-6.,x-rim)*f(467,493,y)*f(586,553,y))
    # Retain a level deck and clear the gate pivot.
    blend(273.91,f(94,102,x)*f(122,113,x)*f(11.6,4.7,abs(y-450)))
    h[(x>68)&(x<109)&(abs(y-450)<3.8)]=np.minimum(273.89,h[(x>68)&(x<109)&(abs(y-450)<3.8)])
    for d,g,weight,width in [(wd,wz,f(276,279,y),2.12),(ed,ez,f(582,577,y),2.53)]:
        blend(g-.28+.016*d,f(width+1.88,width+.22,d)*weight)
    blend(273.93,f(7.,4.,np.maximum(abs(x-57),abs(y-450))))
    blend(335.-.045,f(3.9,2.6,abs(x-230))*f(577,580,y)*f(586,582,y))
    return (sl,np.maximum(f(4.7,2.,wd)*f(277,280,y),f(5.,2.3,ed)*f(581,578,y)),np.clip(1.-np.minimum(wd,ed)/3.2,0,1))
