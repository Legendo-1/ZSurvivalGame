// M_HC_FarGround: the far ranges beyond the 2 km landscape, in the landscape's colours and with its
// height rules (ground_layers.py), by place only. One rock scale, one snow and turf sample, two macro samples.
float3 p = P * .01; float3 g = normalize(Ng);
SamplerState S = View.MaterialTextureBilinearWrapedSampler;
float4 mb = Texture2DSample(Macro, S, p.xy / 900.), ms = Texture2DSample(Macro, S, p.xy / 170. + p.z * .0013);
float2 a = pow(abs(g.xy), 4.); a /= max(a.x + a.y, 1e-4);
float top = smoothstep(.788, .848, g.z);
float4 r = Texture2DSample(Rock, S, p.xy / 22.) * top + (1. - top) * (Texture2DSample(Rock, S, float2(p.y, -p.z) / 22.) * a.x + Texture2DSample(Rock, S, float2(p.x, -p.z) / 22.) * a.y);
float3 rock = lerp(r.rgb, dot(r.rgb, float3(.3, .59, .11)).xxx, .75) * RockCol * lerp(.72, 1.28, ms.r * .6 + mb.g * .4);
float3 t = Texture2DSample(Turf, S, p.xy / 15.).rgb; t = lerp(t, dot(t, float3(.3, .59, .11)).xxx, .75) * TurfCol * lerp(.85, 1.15, mb.r);
float grass = smoothstep(.848, .93, g.z) * (1. - smoothstep(170., 260., p.z + 50. * (ms.g - .5)));
float3 c = lerp(rock, t, grass);
float lum = dot(c, float3(.3, .59, .11));
c = lerp(c, lum.xxx, RockDesat) * RockTint * RockBright;
float east = smoothstep(262., 330., p.x) * smoothstep(430., 520., -p.y);
float snow = smoothstep(215., 265., p.z + 60. * (ms.g - .5)) * smoothstep(.6, .76, g.z + .14 * (ms.b - .5));
snow *= 1. - east * (1. - .8 * smoothstep(.8, .93, g.z + .1 * (ms.b - .5)) * smoothstep(.4, .62, ms.r));
float3 sc = min(Texture2DSample(Snow, S, p.xy / 15.).rgb * SnowCol, .56);
RoughOut = lerp(.9, .8, snow);
return max(lerp(c, sc, snow), .0031);
