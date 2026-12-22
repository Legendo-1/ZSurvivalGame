float3 p=P*.01;
if(p.y<435.) return float3(.035,.082,.103)*(1.+.12*sin(P.y*.1+sin(P.x*.04)));
float3 ray=normalize(p-Eye*.01);
// A broken surface on the open water and a calmer film in the peat pools.
float wind=sin(p.y*13.62+1.2*sin(p.x*2.6+p.y*.51))+.48*sin(p.x*5.3+p.y*27.3);
float capillary=.47*sin(45.2*p.y+6.13*p.x+wind)+.4*cos(p.x*9.31-p.y*68.2);
float waviness=(wind+capillary)*.0026;
ray=normalize(float3(ray.x+capillary*.0027,ray.y-waviness,-ray.z+waviness));
float3 sky=lerp(float3(.47,.62,.78),float3(1.21,1.4,1.58),smoothstep(.012,.189,ray.z));
float2 cloudUv=ray.xy/(.255+max(0.,ray.z));
float veil=.84+.09*sin(cloudUv.x*2.+sin(cloudUv.y*5.))+.055*cos(cloudUv.y*8.+1.2*sin(cloudUv.x*5.));
float3 reflection=sky*veil;
float tPrev=0.;
// Red and green hold whole and fractional metres above the lake bed.
// Blue distinguishes bare slopes, stone columns and the tree canopy.
[loop] for(int i=1;i<=66;i++){
    float t=(.45*i+.181*i*i)*(1.+waviness*2.2);
    float3 pos=p+ray*t;
    float2 uv=(pos.xy+float2(964.,0.))/1024.;
    if(any(uv<=0.) || any(uv>=1.))break;
    float3 data=Texture2DSampleLevel(Relief,ReliefSampler,uv,0).rgb;
    if(dot(data.rg,float2(255.,1.))+48.>pos.z+.22){
        [unroll] for(int k=0;k<3;k++){
            float testT=.5*(tPrev+t);
            float3 q=p+ray*testT;
            float3 probe=Texture2DSampleLevel(Relief,ReliefSampler,(q.xy+float2(964.,0.))/1024.,0).rgb;
            if(dot(probe.rg,float2(255.,1.))+48.>q.z+.22){
                t=testT;
                pos=q;
                data=probe;
            }else tPrev=testT;
        }
        float detail=.8+.17*sin(pos.x*.32+sin(pos.y*.6))+.10*cos(pos.y*1.7+pos.z*.67);
        float haze=smoothstep(185.,745.,t);
        float3 coast=lerp(float3(.061,.061,.069),float3(.143,.189,.24),haze);
        float3 fir=float3(.027,.041,.043)+haze*float3(.072,.083,.10);
        float3 stone=float3(.029,.037,.049)+haze*float3(.099,.107,.129);
        float3 surface=lerp(coast,stone,smoothstep(.34,.53,data.b));
        surface=lerp(surface,fir,smoothstep(.68,.87,data.b));
        reflection=surface*(.47+.54*detail)+sky*.014;
        // Blur the bottom of the reflected ridges into the cloud bank.
        float high=smoothstep(.087,.241,ray.z)*smoothstep(247.,522.,t);
        reflection=lerp(reflection,sky,high*.79);
        break;
    }
    tPrev=t;
}
float fresnel=.12+.84*pow(1.-saturate(ray.z),3.5);
float pool=smoothstep(.23,.44,ray.z);
return lerp(float3(.092,.077,.063),reflection,fresnel*(1.-.76*pool))*(1.+.019*wind);
