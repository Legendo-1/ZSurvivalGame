"""Shape the three shared shore views. All adjustments are in world space."""
# Saddle behind the southwest inlet. Reduce the near-vertical band separating
# the water and distant hills and let the ridge fall away behind the island.
saddle=98+21*smooth(15,200,abs(Y+842+.12*(X+714)))+10*n+fine*.45
saddle+=smooth(-811,-995,X)*22
blend(np.minimum(H,saddle),smooth(-590,-745,X)*smooth(-712,-766,Y)*smooth(-1000,-925,Y))
blend(np.maximum(H,144-ellipse(-481,-957,241,108)*53+n*7+fine*.37),
      smooth(-924,-966,Y)*smooth(-1000,-978,Y))
# West ridge rises gradually toward the southwest. Use heavily weathered,
# long folds, with a lower shoulder extending between the horns and the loch.
def fell(cx,cy,w,l,top,skew,rough):
    r=np.hypot((X-cx+skew*(Y-cy)+6*m+2*q)/w,(Y-cy+6*n)/l)
    return top-(top-70)*r**.94+(8*n+fine*.88)*rough
peaks=np.full_like(H,47)
for args in [(-862,-562,208,195,183,.13,.52),(-820,-501,178,182,177,.23,.54),
             (-853,-443,173,237,174,.47,.44),(-753,-416,109,159,154,.79,.47),
             (-686,-432,186,140,147,.8,.65),(-575,-395,162,137,119,.2,.58),
             (-543,-318,130,129,118,.6,.43),(-496,-285,127,83,109,.22,.42),
             (-402,-308,88,106,124,.45,.81),(-337,-319,104,101,138,.16,.71),
             (-297,-307,114,131,177,-.21,.95),(-248,-266,128,114,193,-.22,1.),
             (-232,-291,119,131,204,-.55,.82),(-208,-276,95,128,200,-.21,.62)]:
    peaks=np.maximum(peaks,fell(*args))
blend(np.maximum(H,peaks),smooth(-175,-202,X)*smooth(-990,-894,X)*smooth(-696,-594,Y)*smooth(-152,-226,Y)*smooth(27,56,D))
blend(np.minimum(H,162+n*10+fine*.64),smooth(-730,-808,X)*smooth(-591,-651,Y)*smooth(-815,-745,Y))
# A rounded snow shoulder, visible above the dark pine belt.
blend(np.maximum(H,160+n*4+fine*.45-ellipse(-810,-492,222,242)**1.7*47),
      smooth(-641,-729,X)*smooth(-996,-951,X)*smooth(-699,-618,Y)*smooth(-287,-369,Y))
# Offset the lake-facing edge of the bluff. Rocky nose at the water, shelf of
# heather on top, tapering beach on the east. Preserve the inlet to the river.
nose=ellipse(-290,-535,110,83)+.046*m+.022*q+.011*p
cap=87+3.2*n+fine*.37-1.4*smooth(-303,-253,X)
headZ=53+smooth(1.18,.71,nose)*(cap-53)+fine*.4
blend(np.maximum(H,headZ),smooth(1.36,.96,nose)*smooth(18,34,D))
# Rounding off the cliff at the outer bend keeps the slope continuous across
# the island sight line as the player ascends to the highlands.
flank=90+.176*(Y+694)+.161*(X+48)+m*.83+q*.33+n*.64
blend(flank,smooth(-114,-65,X)*smooth(-5,-25,X)*smooth(-699,-675,Y)*smooth(-611,-638,Y)*smooth(3,10,d))
blend(110+q*.12,smooth(1.7,.65,ellipse(-28,-627,4,4.8))*smooth(2,4,d))
blend(grade+np.clip(H-grade,-.31*d,.31*d)+.05*q,smooth(9,3,d)*smooth(1.8,4,d)*smooth(-620,-639,Y)*smooth(-696,-679,Y))
# One continuous slope across the inside of the switchback, including both
# arch footings. Preserve the centreline down to the original tread.
knoll=102.05+.035*(X+75)+.257*(Y+638)+.37*m+.18*q+.09*p
blend(knoll,smooth(-90,-82,X)*smooth(-22,-52,X)*smooth(-681,-658,Y)*smooth(-613,-628,Y)*smooth(1.6,4.8,d))
blend(grade+np.clip(H-grade,-.27*d,.27*d),smooth(7,2,d)*smooth(-88,-79,X)*smooth(-36,-52,X)*smooth(-680,-649,Y)*smooth(-605,-627,Y))
# Scalloped far shore seen from the highland path, with a low spit and a
# notch open to the central basin. Trees are set out on the higher ground.
spit=ellipse(-546,-746,166,49)+.135*m+.048*q
blend(np.maximum(H,55+16*smooth(1.25,.70,spit)+2*n+fine*.21),smooth(1.39,.95,spit)*smooth(-430,-479,X))
# Two near ribbons of peat cut by a tidal pool and a band of glacial gravel.
# Coordinates here measure metres along the beach and across the water.
r,t=forex,along
swale=59.62+.092*q+.115*p
bar=abs(t-16.9-.15*r-.68*q-.38*p)
bar2=abs(t-12.75+.12*r+.88*q+.44*p)
bog=swale+.76*smooth(2.95,.39,bar)*smooth(6,1,r)
bog+=.67*smooth(2.17,.41,bar2)*smooth(4,1,r)
bog+=.68*smooth(-3,-5,r)*smooth(14.3,10.2,t)
bog+=.59*smooth(9.45,7.9,t)*smooth(3.6,1,r)
bog+=.62*smooth(2.5,.48,abs(r-1.25+.23*p))*smooth(13.6,9.6,t)
gravel=60.04+.128*(r-.334*t-.33*q-.52*m)+.086*p+.062*q
bog=np.maximum(bog,gravel)
blend(bog,smooth(32,21,t)*smooth(3.2,7.2,t)*smooth(26,14,abs(r))*smooth(2.35,4.25,d))
del peaks,bog,swale,gravel,bar,bar2,saddle,flank,headZ
stage('west_bank.py')
