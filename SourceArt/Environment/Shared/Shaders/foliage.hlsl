// M_HC_Foliage: leaves and grass on the biome's palette. Colour only; wind.hlsl moves it.
float3 p = P * .01;
float3 c = DT.rgb; float lum = dot(c, float3(.3, .59, .11));
c = lerp(c, lum.xxx, Desat) * Tint;
c *= lerp(1. - Vary, 1. + Vary, Rand);                            // per plant
c = lerp(c, lum * DryTint, saturate(DryAmt * lerp(.5, 1.5, Rand)));   // brown, winter plants
lum = dot(c, float3(.3, .59, .11));
c = lerp(c, lum.xxx, GDesat) * GTint * GBright * lerp(.85, 1.15, Macro.r);
c *= lerp(FootDark, 1., saturate(Local.z * .01 / max(FootHeight, .01)));   // dark at the root, where the ground shades it
float up = saturate(Nw.z);
float cover = smoothstep(SnowLine - 110., SnowLine + 5., p.z + 30. * (Macro.a - .5));
float snow = smoothstep(.95 - cover, 1.15 - cover, .6 * Macro.g + .5 * up) * up * saturate(cover * 5.) * SnowAmt;
c = lerp(c, float3(.47, .51, .56), snow);
RoughOut = lerp(saturate(MT.g * RoughScale), .8, snow);
SubOut = c * Through * (1. - snow);                               // light through the leaf
return c;
