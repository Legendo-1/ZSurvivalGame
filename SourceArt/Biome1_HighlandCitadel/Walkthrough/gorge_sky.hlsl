// Paintings 04 to 06: a low, heavy overcast over the river valley and the gorge. Dark cloud
// masses overhead, paler cloud low in the north behind the peaks at the head of the valley,
// no blue breaks. Same cloud field as clouds.hlsl (the shore), a little darker.
float3 v=-normalize(Sight);
float el=max(.012,v.z);
float2 uv=v.xy*1.6/(.3+el);
float2 w=uv*.37+float2(5.3,1.9);
float warp=0.;
for(int j=0;j<3;j++){
 float2 c=floor(w),f=frac(w);
 f=f*f*(3.-2.*f);
 float4 x=c.x+float4(0,1,0,1),y=c.y+float4(0,0,1,1);
 float4 h=frac(sin(x*37.71+y*91.13)*4375.85);
 warp+=(lerp(lerp(h.x,h.y,f.x),lerp(h.z,h.w,f.x),f.y)-.5)*exp2(-float(j));
 w=w*2.03+1.7;
}
uv+=float2(1.4,-.9)*warp;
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
// Dark cloud bases, rims catching the light from above the deck.
float body=smoothstep(.28,.8,m);
float rim=smoothstep(.62,.86,m)*(1.-smoothstep(.86,.98,m));
float3 under=float3(.082,.09,.102);
float3 lit=float3(.32,.338,.365);
float3 deck=lerp(under,lit,body)+rim*float3(.06,.064,.07);
float zenith=smoothstep(.05,.55,el);
deck*=lerp(1.,.62,zenith);
// The light under the deck, brightest low over the head of the valley.
float north=smoothstep(-.3,.9,-v.y);
float3 glow=lerp(float3(.3,.32,.35),float3(.55,.58,.62),north)*(.88+.24*m);
float band=1.-smoothstep(.02,.2+.08*m,el);
float3 sky=lerp(deck,glow,band);
return 5.6*sky;
