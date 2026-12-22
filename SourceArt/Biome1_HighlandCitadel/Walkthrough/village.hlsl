// Each modular mesh has a material index in the integer part of U.
int k=(int)floor(MapUV.x);
float2 faceUV=frac(MapUV);
float3 n=normalize(N);
float up=saturate(n.z);
float2 flat=float2(p.x+.39*p.y,p.z);
if(abs(n.x)>.67)flat.x=p.y+.39*p.x;
if(abs(n.z)>.86)flat=p.xy;
float2 st=flat+.012*field.sampleAt(flat*4.9);
float f=field.sampleAt(flat*3.3)+.69*field.sampleAt(flat*13.51)+.51*field.sampleAt(flat*33.7);
float streak=field.sampleAt(flat*float2(15.2,1.9));
float soft=field.sampleAt(p.xy*.86+p.z*.34);
float2 grid=(st+float2(.01*f,.007*soft+.006*streak))*float2(1.91,3.62);
grid.x+=field.hash(floor(grid.yy))*5.13;
float2 cell=abs(frac(grid)-.5);
float joint=max(cell.y,cell.x);
float chip=field.hash(floor(grid))-.5;
float shade=1.-.71*smoothstep(.43,.495,joint)+.27*smoothstep(.31,.423,joint);
float3 rock=float3(.084,.093,.106)*(.87+.16*f+.35*chip+.11*soft)*shade;
float3 tint=rock;
if(k==1)tint=float3(.138,.151,.162)*(.85+.12*soft+.17*f);
if(k==2)tint=float3(.052,.042,.037)*(.84+.21*streak+.13*f);
if(k==3){
    float2 tile=float2(flat.x,flat.y*1.23+dot(p.xy,abs(n.xy))*.27)*float2(3.7,4.3);
    tile.x+=field.hash(floor(tile.yy));
    float ridge=1.-.47*smoothstep(.30,.49,abs(frac(tile.y)-.5));
    tint=float3(.054,.068,.087)*ridge*(.78+.31*f+.23*field.hash(floor(tile)));
    float ice=smoothstep(.14,.74,soft+.54*f+1.91*(up-.63));
    tint=lerp(tint,float3(.51,.6,.68)*(.83+.11*f),ice*step(.4,up));
}
if(k==4)tint=float3(.185,.184,.171)*(.94+.11*f+.16*soft);
if(k==5 || k==6){
    float weave=max(abs(frac((faceUV.x+faceUV.y)*8.)-.5),abs(frac((faceUV.x-faceUV.y)*8.)-.5));
    tint=(k==5 ? float3(.98,.431,.135) : float3(.024,.032,.045))*(.63+.16*f+.17*soft)*(1.-.48*smoothstep(.36,.46,weave));
}
if(k==7)tint=float3(.024,.027,.031)*(.9+.16*f);
if(k==8)tint=float3(3.24,1.61,.51);
if(k==9)tint=float3(.54,.63,.73)*(.86+.12*f);
if(k==10)tint=float3(.094,.081,.069)*(.93+.28*f+.28*soft);
if(k==11)tint=float3(3.35,.51,.024)*(.75+.34*f+.16*soft)*lerp(1.4,.56,smoothstep(159.54,160.19,p.z));
if(k==12)tint=float3(.012,.014,.018);
if(k==13)tint=rock*.32;
if(k==14){
    float ice=smoothstep(.16,.63,f*.38+.48*soft);
    tint=lerp(float3(.091,.104,.116)*(.78+.21*f),float3(.34,.41,.5),ice*up);
    tint*=.88+.12*faceUV.y;
}
if(k==15){
    float2 paving=p.xy*float2(2.94,4.73);
    paving.x+=field.hash(floor(paving.yy))*3.11;
    float2 d=abs(frac(paving)-.5);
    float edge=1.-smoothstep(.385,.505,max(d.x,d.y)+f*.034);
    tint=float3(.071,.072,.079)*(.58+.71*field.hash(floor(paving))+.25*f)*(.22+.78*edge);
}
if(k==16)tint=lerp(float3(.017,.033,.034)*(.94+.41*f),float3(.39,.45,.49),smoothstep(.68,.97,up+f*.21));
if(k==17){
    float strata=field.sampleAt(float2(flat.x*.15,flat.y*1.36+soft*.35+flat.x*.39));
    float crag=.96+.18*f+.21*streak+.21*soft+.31*strata;
    float ledge=smoothstep(.65,.91,up+f*.18+.09*strata);
    float alpine=smoothstep(442.,465.,-p.y)*smoothstep(250.,282.,p.z);
    float dust=smoothstep(.24,.75,up+.18*f+.14*strata+.27*soft);
    float westRock=smoothstep(311.,330.,-p.y)*(1.-smoothstep(401.,420.,-p.y))*(1.-smoothstep(19.,38.,p.x));
    float schist=field.sampleAt(float2(flat.x*.34,flat.y*1.63+flat.x*.18)+.17*soft);
    float seam=smoothstep(.014,.127,abs(schist+.28*strata));
    crag=clamp(crag+.33*schist+.23*soft,.37,1.72)*(.65+.35*seam);
    ledge*=1.-.86*westRock;
    float rim=smoothstep(109.,121.,p.x)*(1.-smoothstep(160.,195.,p.x));
    dust=max(dust,rim*smoothstep(.18,.52,up+.16*soft+.11*f));
    ledge=max(ledge,dust*alpine);
    tint=lerp(float3(.061,.067,.073)*crag,float3(.43,.47,.53)*(.9+.14*f),ledge);
}
// The existing WatchBridge collision slab has standard cube UVs.
if(p.x>62. && p.x<110.1 && abs(p.y+450.)<3.03 && abs(p.z-274.085)<.024 && up>.96)k=18;
if(k==20){
    float tracks=field.sampleAt(flat*.584)+.38*soft+.29*f;
    tint=float3(.53,.611,.68)*(.94+.081*tracks+.052*f);
}
if(k==18 || k==19){
    float2 stone=(flat+.016*f+.031*soft+.012*streak)*(k==18 ? float2(2.7,4.33) : float2(1.16,1.82));
    stone.x+=3.73*field.hash(floor(stone.yy));
    float2 seam=abs(frac(stone)-.5);
    float rim=max(seam.x,seam.y)+f*.037+.029*length(seam);
    float rise=.26+.74*(1.-smoothstep(.397,.5,rim))+.22*smoothstep(.27,.41,rim);
    tint=float3(.066,.078,.093)*(.76+.56*field.hash(floor(stone))+.19*f+.1*soft)*rise;
    float worn=smoothstep(.033,.69,.35*f+.41*soft+.26*streak+.33*float(k==19));
    float drift=smoothstep(428.,457.,-p.y)*saturate(up)*worn;
    float frost=smoothstep(438.,465.,-p.y);
    tint*=1.09+.46*frost+.26*soft;
    tint=lerp(tint,float3(.5,.57,.64)*(.92+.12*f),drift);
    float sheen=smoothstep(.14,.68,.66*soft+.27*streak+.24*f);
    tint+=sheen*rise*float3(.064,.075,.082)*up;
    float wet=smoothstep(290.,320.,-p.y)*(1.-smoothstep(410.,431.,-p.y));
    float mud=smoothstep(.045,.72,field.sampleAt(flat*.91)+.28*f+.36*streak);
    tint=lerp(tint*lerp(float3(1.,1.,1.),float3(1.19,1.06,.89),wet),
              float3(.081,.069,.044)*(.8+.26*soft+.28*f),wet*mud*.48);
}
if(k==21){
    // Riveted bridge iron: dark scale with rust bleeding down the members.
    float scale=field.sampleAt(flat*7.3)+.45*streak+.3*f;
    tint=lerp(float3(.03,.027,.026),float3(.118,.054,.026),smoothstep(-.25,.6,scale))*(.84+.2*soft);
    tint=lerp(tint,float3(.47,.53,.6),smoothstep(.8,.99,up+.2*f)*.62);
}
if(k==0 && p.x>7. && p.x<18. && p.y < -31. && p.y > -42.) tint*=.67+.29*soft+.18*chip;
if(k==0)tint*=.87+.22*abs(n.y);
if(k<3)tint=lerp(tint,float3(.49,.54,.63),smoothstep(.72,.99,up+.24*f)*.68);
return max(tint,float3(.004,.005,.006));
