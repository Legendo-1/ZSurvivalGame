"""Broad west-facing snow shoulder, stepped forest edge and eroded strand."""
# Long crest that rises out of sight to the left from the water. The ridge
# breaks at the outflow and returns in the opposite view as a low saddle.
spine=-902+.30*(Y+611)+8*n+3*m
top=np.interp(Y,[-833,-709,-638,-581,-506,-441,-369,-270],
              [115,139,178,189,177,164,142,121]).astype('f')
top+=6*n+1.8*m+q*.55
radius=(X-spine)/(175+24*n)
snowbank=top-53*abs(radius)**1.53+fine*.44
blend(np.maximum(H,snowbank),smooth(-999,-948,X)*smooth(-610,-757,X)*smooth(-787,-657,Y)*smooth(-265,-380,Y))
# Extend a gently sloping spur between the twin peaks and the open pass.
shoulder=153-57*ellipse(-595,-330,145,93)**1.42+5*n+fine*.39
blend(np.maximum(shoulder,H),smooth(-470,-515,X)*smooth(-510,-377,Y))
# Descending ramps and terraces along the lake replace the flat band that
# used to appear behind the stack when viewed from water level.
slope=66+.34*(Y+517)-.046*(X+543)+7*n+fine*.56
mask=smooth(-765,-647,X)*smooth(-398,-516,X)*smooth(-603,-518,Y)*smooth(-352,-449,Y)
blend(np.minimum(H,slope),mask)
blend(np.minimum(H,61.4+2*n+fine*.26),smooth(1.33,.57,ellipse(-519,-687,53,80)))
# Undulating gravel bars beside the near pool. The two breaks in the bank
# connect it visually to the shallows, with a dry mossy lip at the front.
peats=60.07+.169*p+.156*q+.076*m
peats-=.49*smooth(1.13,.59,np.hypot((r+1.23)/3.14,(t-10.72-.15*r)/1.97))
peats-=.27*smooth(1.1,.31,np.hypot((r-2.23)/1.3,(t-11.67)/1.56))
peats+=.20*smooth(1.06,.5,np.hypot((r+2.43)/1.06,(t-9.13)/.91))
blend(peats,smooth(5.7,3.8,abs(r+.69))*smooth(5.2,8,t)*smooth(15.82,12.6,t)*smooth(2,4,d))
del top,spine,radius,mask,slope,snowbank,peats,shoulder
