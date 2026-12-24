// M_HC_Foliage: leaves and grass on the biome's palette. Colour only; wind.hlsl moves it.
float3 p = P * .01;
float3 c = DT.rgb; float lum = dot(c, float3(.3, .59, .11)), needle = smoothstep(.35, 1.35, lum / max(Bright, .01));     // against the leaf's own mean, so snow keeps the needles' pattern
c = lerp(c, lum.xxx, Desat) * Tint;
c *= lerp(1. - Vary, 1. + Vary, Rand);                            // per plant
c = lerp(c, lum * DryTint, saturate(DryAmt * lerp(.5, 1.5, Rand)));   // brown, winter plants
lum = dot(c, float3(.3, .59, .11));
c = lerp(c, lum.xxx, GDesat) * GTint * GBright * lerp(.85, 1.15, Macro.r);
c *= lerp(FootDark, 1., saturate(Local.z * .01 / max(FootHeight, .01)));   // dark at the root, where the ground shades it
// Snow. A conifer's needle cards stand at every angle, and the pines' normals point away from the crown's middle, so Nw.z alone finds hardly anything
// that looks up. On trees the question is how open the spot is to the sky instead: far out on its limb, or near the top. Both sides of a card count.
float tree = smoothstep(3., 5., Height), high = saturate(Local.z * .01 / max(Height, .1));
float outer = smoothstep(.30, .85, length(Local.xy) * .01 / max(CrownR * (1.04 - high), .18));       // against a cone, widest at the foot
float open = max(outer * lerp(.65, 1., high), smoothstep(.65, .95, high));
float up = lerp(saturate(Nw.z), open * lerp(.42, 1., abs(Nw.z)), tree);
float lying = max(smoothstep(.12, .6, GroundSnow) * GroundSnowAmt, SnowMin);     // snow on the ground around it, below the snow line too
float cover = max(smoothstep(SnowLine - 125., SnowLine + 5., p.z + 30. * (Macro.a - .5)), lying * lerp(.6, .95, Rand));
cover = min(cover, lerp(.55, .80, Rand));                         // never all of it: up close whole white cards look like paper
float start = .86 - .88 * cover;                                  // a thin cover already shows on the best places
float snow = smoothstep(start, start + .2, .6 * Macro.g + .5 * up) * up * saturate(cover * 5.) * SnowAmt * lerp(.32, .95, needle);
c = lerp(c, float3(.47, .51, .56) * lerp(.55, 1.08, needle), snow);         // the needles show through
RoughOut = lerp(saturate(MT.g * RoughScale), .8, snow);
SubOut = c * Through * (1. - snow);                               // light through the leaf
return c;
