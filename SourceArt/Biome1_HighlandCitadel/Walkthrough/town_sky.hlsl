// Paintings 07 to 15: a low storm overcast over the village, the gorge and the ascent.
// The cloud field of gorge_sky.hlsl. Over the lower village at dusk (07 to 11) the deck is
// darker and bluer, in the gorge and on the ascent (12 to 15) a heavier grey with paler
// cloud low behind the peaks.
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
float north=-Eye.y*.01;
float gorge=smoothstep(90.,190.,north);
float body=smoothstep(.28,.8,m);
float rim=smoothstep(.62,.86,m)*(1.-smoothstep(.86,.98,m));
// Paintings 12 to 15: storm cloud over the gorge, darker masses with paler rims.
float3 under=lerp(float3(.06,.075,.1),float3(.058,.062,.07),gorge);
float3 lit=lerp(float3(.24,.28,.34),float3(.25,.262,.282),gorge);
// Paintings 16 and 17: a paler, broken overcast over the citadel.
float high=smoothstep(540.,580.,north);
lit=lerp(lit,float3(.42,.44,.47),high);
under=lerp(under,float3(.13,.135,.15),high);
float3 deck=lerp(under,lit,body)+rim*float3(.06,.064,.07);
float zenith=smoothstep(.05,.55,el);
deck*=lerp(1.,.62,zenith);
// Paler light under the deck, low behind the mountains ahead.
float ahead=smoothstep(-.3,.9,-v.y);
// From the gorge up (12 to 18) the pale band is lower and greyer: paintings 13 to 17 keep
// heavy cloud down to the peaks.
float3 glow=lerp(lerp(float3(.24,.28,.34),float3(.25,.27,.3),gorge),lerp(float3(.4,.46,.54),float3(.37,.4,.44),gorge),ahead)*(.88+.24*m);
float band=1.-smoothstep(.02,lerp(.13,.07,gorge)+.07*m,el);
glow=lerp(glow,float3(.52,.54,.57)*(.88+.24*m),high);
return lerp(5.,5.4,gorge)*lerp(1.,1.12,high)*lerp(deck,glow,band);
