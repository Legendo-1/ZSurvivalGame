float3 v=normalize(P-Eye);
float2 uv=v.xy*3.38/(.38+max(.005,v.z));
float m=0.;
for(int k=0;k<7;k++){
    float2 c=floor(uv),f=frac(uv);
    f=f*f*(3.-2.*f);
    float4 x=c.x+float4(0,1,0,1),y=c.y+float4(0,0,1,1);
    float4 h=frac((x*17.+y*83.)*.1031);
    h*=h+33.33;
    h=frac(h*(h+h));
    m+=lerp(lerp(h.x,h.y,f.x),lerp(h.z,h.w,f.x),f.y)*exp2(-float(k));
    uv=mul(float2x2(1.67,-1.23,1.23,1.67),uv)+5.27;
}
float3 dark=float3(.084,.137,.189);
float3 silver=float3(.81,.93,1.055);
float opening=smoothstep(.44,1.54,m);
float distant=smoothstep(164.,350.,Eye.y*.01);
float3 stratus=lerp(dark,silver,opening);
float3 horizon=float3(1.57,1.81,2.045)*(.71+.39*m);
float elevation=smoothstep(lerp(.11,.045,distant),lerp(.52,.34,distant),v.z);
return lerp(horizon,stratus,elevation)*lerp(1.14,1.44,distant);
