"""Elevations in metres, +Y north. Local refinement for the first three cameras."""
original=H.copy()
old_d=d.copy()
def horizon(x,y,h):
    # Pair of granite horns on a common saddle, behind the loch.
    west=smooth(-300,-940,x)*smooth(-1900,-950,y)
    shoulder=128+55*noise(x,y,175,77)+smooth(-525,590,y)*130
    for a,b,w,l,z in [(-1054,243,311,282,318),(-946,296,256,305,305),(-1570,20,470,360,220)]:
        radius=np.hypot((x-a)/w,(y-b)/l)
        shoulder=np.maximum(shoulder,z-(z-131)*radius**.7)
    for k,s in enumerate((83,41,18,9,4)):
        shoulder+=s**.72*(.44-abs(noise(x-.35*y,y,s,613+k)))*1.34
    h=mix(h,shoulder,west*smooth(1680,500,y))
    far=smooth(1250,2220,np.maximum(abs(x),abs(y)))*smooth(150,-640,y)
    return mix(h,h*.27+41,far)
moor=[(-310,-893,62),(-302,-889,62),(-292,-882,62.5),(-274,-877,63),(-248,-873,63),
      (-212,-865,64),(-168,-842,66),(-129,-819,69),(-94,-802,72),(-69,-778,76),
      (-45,-765,79),(-35,-747,82),(-38,-727,85),(-42,-710,87),
      (-44,-704,88),(-46,-697,89),(-50,-690,90.35),(-52,-682,91.75),
      (-56,-677,92.85),(-64,-672,94.45),(-70,-666,96),(-77,-657,98),
      (-83,-646,100.3),(-84,-637,102.2),(-80,-629,103.5),(-73,-623,105.5),
      (-63,-621,107.5),(-55,-619,109),(-48,-620,111),(-41,-620,112.4),
      (-34,-615,114),(-27,-611,115.7),(-21,-612,117),(-16,-609,119),(-9,-605,121),
      (5,-597,122.4),(23,-579,120)]
road=moor+road[11:]
blend(horizon(X,Y,H),smooth(-420,-550,Y))
hill=87+.195*(X+42)+.173*(Y+710)+n*4.4+m*1.5+q*.58+p*.16
hill-=smooth(-608,-508,Y)*(Y+608)*.27
hill+=smooth(-85,-62,X)*smooth(-642,-608,Y)*smooth(-560,-609,Y)*6
hill+=smooth(-109,-52,X)*smooth(-725,-760,Y)*smooth(-862,-811,Y)*5
blend(hill,smooth(-224,-72,X)*smooth(293,94,X)*smooth(-947,-853,Y)*smooth(-430,-524,Y))
rim=ellipse(-395,-660,316,223)+.024*n+.011*m+.004*q
blend(51+3*n+fine*.27,smooth(1.069,.935,rim))
blend(97+18*n+fine*.76,smooth(1.3,.89,ellipse(-650,-460,342,102))*smooth(.94,1.3,rim))
head=ellipse(-243,-529,143,91)+.096*n+.048*m+.017*q
blend(89+n*6+fine*.65,smooth(1.23,.78,head)*smooth(-646,-599,Y))
blend(54+fine*.34,smooth(-106,-154,X)*smooth(-382,-348,X)*smooth(58,19,abs(Y+631-(X+124)*.162)+5*m+3*q))
blend(61.5+n*2.1+q*.78+m*.8,smooth(1.28,.63,ellipse(-579,-808,144,77)+.23*n+.08*m))
# Rills through peat and shingle. Coordinates relative to the first camera.
forex=(X+310)*.965926+(Y+893)*.258819
along=-(X+310)*.258819+(Y+893)*.965926
shore=forex-1-.29*along-.11*np.maximum(0,along-25)+n*2+1.36*q+.62*p
beach=59.89+np.clip(shore*.087,-4,3)+.18*q+.15*p+.32*m
beach+=1.2*smooth(11,0,along)
beach+=.66*smooth(8,1,abs(along-12))*smooth(22,9,abs(forex))
blend(beach,smooth(107,60,along)*smooth(-10,1,along)*smooth(88,41,abs(forex)))
blend(59.98+p*.18+q*.2+m*.08,smooth(12,6,abs(forex+4))*smooth(15,8,abs(along-9))*smooth(2,6,along))
core=ellipse(-424,-677,29,22)+.09*q+.045*p
blend(55+8*smooth(1.28,.7,core)+16*smooth(.95,.14,core)+fine*.45,smooth(1.6,1.28,core))
def nearest(pts):
    dist=np.full_like(H,500);z=np.zeros_like(H)
    for (x,y,h),(x1,y1,h1) in zip(pts,pts[1:]):
        sl=grid(min(x,x1)-56,max(x,x1)+56,min(y,y1)-56,max(y,y1)+56)
        a,b=x1-x,y1-y;u=X[sl]-x;v=Y[sl]-y
        t=np.clip((u*a+v*b)/(a*a+b*b),0,1)
        r=np.hypot(u-t*a,v-t*b)
        z[sl]=np.where(r<dist[sl],mix(h,h1,t),z[sl])
        dist[sl]=np.minimum(r,dist[sl])
    return dist,z
d,grade=nearest(road)
blend(grade+np.clip(H-grade,-.39*d,.39*d)+.12*q,smooth(32,9,d)*smooth(-452,-523,Y))
blend(grade+.035*p,smooth(5.5,1.75,d)*smooth(-452,-523,Y))
# Cut the waterside shoulder back, preserving the outer edge of the trail.
lip=np.interp(Y,[-740,-710,-697,-692,-688,-682,-672,-665,-656,-646,-637,-629],
              [-36,-42,-46,-51,-59,-63,-62,-67,-78,-83,-84,-80]).astype('f')-X
bank=87+.18*(Y+710)-np.maximum(0,lip-1.8)*.43+.57*q+.94*m
blend(np.minimum(bank,H),smooth(1.9,6,lip)*smooth(-754,-714,Y)*smooth(-633,-667,Y)*smooth(86,48,lip)*smooth(1.75,4,d))
blend(grade+q*.19,smooth(9,3,d)*smooth(-624,-650,Y)*smooth(-729,-703,Y)*smooth(7,-1,lip))
blend(original,smooth(26,9,D)*smooth(-566,-503,Y))
blend(original,smooth(-521,-422,Y))
blend(original,smooth(-579,-538,Y)*smooth(17,3,d))
d=np.where(Y>=-450,old_d,d)
H[Y>=-420]=original[Y>=-420]

# A western pass splits the fells behind the island. Preserve the river bed
# and the entire climb beyond the moor, including the mountain-side houses.
west=smooth(-174,-312,X)*smooth(-550,-419,Y)*smooth(476,267,Y)*smooth(34,86,D)
passx=-530-(Y+210)*.29
low=67+smooth(19,360,abs(X-passx))*63+smooth(-439,255,Y)*22
low+=9*n+fine*.88+noise(X,Y,163,86)*15
low+=smooth(-260,35,Y)*smooth(-445,-260,X)*39
blend(np.minimum(H,low),west)
# Keep the western shore high at the sides. Two low headlands frame the view
# across the water. Their positions leave a sight line to the black stack.
blend(84+11*n+fine*.45,smooth(1.24,.67,ellipse(-653,-561,204,90)+.12*m)*smooth(-762,-648,Y))
spit=ellipse(-143,-724,104,50)+.092*m+.027*q
woodland=64+19*smooth(1.17,.19,spit)+n*6+m*2+q*.72
blend(np.maximum(H,woodland),smooth(1.3,.91,spit)*smooth(4,13,d))
blend(73+8*n+3*m+q*.75,smooth(1.23,.64,ellipse(-542,-755,193,42)+.12*m+.07*q)*smooth(-427,-498,X))
# Break the uniform near bank into bog hollows and hummocks, with a gravel bar
# where the path leaves the water. Retain the measured grade down the middle.
marsh=60.07+p*.38+q*.25+.1*n
marsh-=.34*smooth(1.2,.55,ellipse(-312,-886,3.5,1.9))
blend(marsh,smooth(24,11,abs(forex))*smooth(2,6,along)*smooth(19,10,along)*smooth(1.8,3.1,d))
blend(60+.09*shore+.15*q+.09*p,smooth(2.3,5,forex)*smooth(27,12,along)*smooth(1,6,along)*smooth(2.2,3.5,d))
blend(grade+.018*p,smooth(2.75,1.6,d)*smooth(-450,-523,Y))
blend(grade+np.clip(H-grade,-.21*d,.21*d)+.06*q,smooth(15,3,d)*smooth(1.7,4,d)*smooth(-564,-598,Y)*smooth(-729,-699,Y))
stage('shore_profiles.py')
H[(Y>=-420)&(X>=-174)]=original[(Y>=-420)&(X>=-174)]
