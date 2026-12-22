// Wind for plants without baked wind data: they bend from the root, more towards the tip, in slow gusts with a quick
// flutter. Local is the position in the plant (cm, root at 0). Off by distance: World Position Offset Disable Distance.
float h = saturate(Local.z / max(Height * 100., 1.));
float2 dir = normalize(float2(.8, .6));
float gust = .5 + .5 * sin(Time * 1.1 - dot(P.xy, dir) * .0035 + sin(P.x * .0011) * 2.);
float flutter = sin(Time * 6.3 + dot(P, float3(.043, .037, .051)));
float bend = h * h * (gust + .18 * flutter) * Strength * Wind * Height * 100.;
return float3(dir * bend, -.35 * bend * h);
