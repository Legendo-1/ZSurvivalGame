// M_HC_Arch_Ember: coals. Black crust with open glowing seams; undersides glow, tops carry a little ash. Noise: macro noise on small world UVs.
float n = .55 * Noise.g + .45 * Noise.b, pulse = .92 + .08 * sin(Time * .35 + Noise.r * 19.);
float crust = smoothstep(.40, .60, n), top = saturate(N.z);
float heat = lerp(1., .05 + .30 * (1. - top), crust) * lerp(1., .72, top) * pulse;
Emissive = lerp(float3(.70, .040, .003), float3(1., .30, .035), saturate(heat * 1.15)) * heat * heat * Glow;
return lerp(float3(.009, .008, .008), float3(.034, .032, .030), top * Noise.a * crust);
