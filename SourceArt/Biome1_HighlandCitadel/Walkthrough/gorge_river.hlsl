// World position and the shared noise field are defined by the material builder.
float2 flow=p.xy;
float bend=field.sampleAt(flow*.29)+.32*field.sampleAt(flow*.84);
float2 st=flow+float2(.38*bend+.24*sin(.81*p.y),.43*bend+.22*sin(.65*p.x));
float pool=field.sampleAt(st*float2(.35,.24));
float riffle=field.sampleAt(st*float2(.57,1.76))+.42*field.sampleAt(st*float2(1.62,5.16));
float grains=field.sampleAt(st*float2(4.,11.))+.49*field.sampleAt(st*19.);
float breakers=smoothstep(.06,.77,field.sampleAt(st*float2(.29,.55))+.31*bend+.16);
float eddy=.5+.5*sin(p.y*.83+sin(.77*p.x)+.42*sin(.52*p.y));
float foam=smoothstep(.53,.92,.46*riffle+.23*grains+.45*breakers+.34*pow(eddy,6.)+.28*(1.-abs(N.z)));
float light=saturate(.38+.32*pool+.27*riffle+.085*grains+.19*breakers);
float3 river=lerp(float3(.025,.074,.082),float3(.24,.346,.362),light);
return lerp(river,float3(.72,.825,.845)*(.96+.13*grains),foam);
