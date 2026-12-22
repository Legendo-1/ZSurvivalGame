// Paintings 01 to 03: a heavy, grey overcast. Darker cloud masses overhead, a paler band
// under the deck towards the horizon, no blue breaks.
float3 v=-normalize(Sight);
float el=max(.012,v.z);
float2 uv=v.xy*1.45/(.34+el);
float2 w=uv*.37+float2(3.1,7.7);
float warp=0.;
for(int j=0;j<3;j++){
 float2 c=floor(w),f=frac(w);
 f=f*f*(3.-2.*f);
 float4 x=c.x+float4(0,1,0,1),y=c.y+float4(0,0,1,1);
 float4 h=frac(sin(x*37.71+y*91.13)*4375.85);
 warp+=(lerp(lerp(h.x,h.y,f.x),lerp(h.z,h.w,f.x),f.y)-.5)*exp2(-float(j));
 w=w*2.03+1.7;
}
uv+=float2(1.3,-.8)*warp;
float m=0.;
for(int k=0;k<6;k++){
 float2 c=floor(uv),f=frac(uv);
 f=f*f*(3.-2.*f);
 float4 x=c.x+float4(0,1,0,1),y=c.y+float4(0,0,1,1);
 float4 h=frac(sin(x*51.47+y*73.17)*1754.18);
 m+=lerp(lerp(h.x,h.y,f.x),lerp(h.z,h.w,f.x),f.y)*exp2(-float(k));
 uv=uv*2.09+5.27;
}
m*=.5;
// Cloud bases are dark and the rims catch the light from above the deck.
float body=smoothstep(.3,.78,m);
float rim=smoothstep(.62,.86,m)*(1.-smoothstep(.86,.98,m));
float3 under=float3(.128,.139,.156);
float3 lit=float3(.33,.35,.38);
float3 deck=lerp(under,lit,body)+rim*float3(.07,.075,.08);
float zenith=smoothstep(.06,.62,el);
deck*=lerp(1.,.7,zenith);
// The light under the deck: brightest low in the north, behind the peaks.
float north=smoothstep(-.2,.85,-v.y);
float3 glow=lerp(float3(.34,.36,.39),float3(.64,.67,.71),north)*(.9+.2*m);
float band=1.-smoothstep(.01,.16+.06*m,el);
float3 sky=lerp(deck,glow,band);
return 6.7*sky;
