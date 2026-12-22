// Long white ribbons intermittently break into spray where the water
// meets the stair-stepped ledges. Heights follow the two authored lips.
float drop=saturate((266.1-p.z)/32.);
float2 w=float2(p.x+.194*p.y+.129*p.z,p.z);
float gust=field.sampleAt(w*float2(.67,.23));
float plume=field.sampleAt(.54*w+.22*gust)+.47*field.sampleAt(w*1.57);
float2 flow=float2(w.x+.248*gust+.083*plume,p.z*.068);
float filament=field.sampleAt(flow*1.42)+.41*field.sampleAt(flow*4.31)+.24*field.sampleAt(flow*11.6);
float impact=1.-smoothstep(0.,7.3,abs(p.z-266.1));
impact=max(impact,.69*(1.-smoothstep(0.,3.8,abs(p.z-246.3))));
float bubble=field.sampleAt(2.73*w)+.44*field.sampleAt(6.85*w);
float breakup=clamp(.21+.21*drop+.38*impact,.2,.95);
float foam=smoothstep(-.88,1.04,filament*.55+breakup*(plume+.31*bubble)+.13*gust+.16+impact*.3);
float wave=field.sampleAt(w*float2(.94,.36)+.4*plume)+.44*field.sampleAt(w*float2(1.9,1.37)+.43*gust);
foam=saturate(foam+.27*wave+.088*bubble);
float3 stream=lerp(float3(.085,.128,.145),float3(.701,.79,.85),foam);
return stream*(.94+.1*plume+.083*bubble+.105*impact);
