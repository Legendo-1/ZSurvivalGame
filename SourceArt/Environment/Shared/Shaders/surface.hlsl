// M_HC_Rock and M_HC_Bark: a scanned asset on the biome's palette (Specs/STEP3_ORGANIC_PALETTE.md).
// DT colour, NT tangent normal, MT (ambient occlusion, roughness), DN detail normal, Macro 4 noise fields,
// Masks the landscape's wetness in R. Everything depends on place, slope and distance only, never on the view.
float3 p = P * .01;                                               // metres
float3x3 TBN = (float3x3)Parameters.TangentToWorld;
float3 gn = normalize(TBN[2]);
float d = length(P - Eye) * .01;
float3 tn = NT;
tn.xy += DN.xy * DetailAmt * (1. - smoothstep(8., 25., d));       // close-up detail
float3 wn = normalize(mul(normalize(tn), TBN));
float ao = lerp(1., MT.r, AOAmt), rough = saturate(MT.g * RoughScale);
// Palette: own texture, less saturated, tinted to the target albedo, then the biome's grade.
float3 c = DT.rgb; float lum = dot(c, float3(.3, .59, .11));
c = lerp(c, lum.xxx, Desat) * Tint;
lum = dot(c, float3(.3, .59, .11));
c = lerp(c, lum.xxx, GDesat) * GTint * GBright * lerp(.88, 1.12, Macro.r);
lum = dot(c, float3(.3, .59, .11));
c *= max(1., Floor / max(lum, 1e-4));                             // rock never darker than charcoal
// Moss: tops and north sides (north is -Y), more on damp ground, none under the heavy snow.
float damp = Masks.r;
float north = saturate(-wn.y * .6 + .4);
float moss = saturate(wn.z * .55 + north * .45 + .5 * (Macro.g - .5) + .35 * damp + .25 * (1. - ao) - .55) * 2.2;
float lying = max(smoothstep(.12, .6, GroundSnow) * GroundSnowAmt, SnowMin);     // snow on the ground around it, below the snow line too
moss = saturate(moss * MossAmt) * (1. - smoothstep(SnowLine - 40., SnowLine + 10., p.z)) * (1. - .6 * lying);
float3 mc = lerp(float3(.045, .050, .020), float3(.105, .108, .042), saturate(lum * 6. * Macro.b + .2));
c = lerp(c, mc, moss * .85); rough = lerp(rough, .9, moss); wn = normalize(lerp(wn, gn, moss * .35));
// Wet: a dark smooth band above the water level, and the damp ground creeping up the first half metre.
float above = p.z - WaterLevel;
float wet = WaterLevel > 0. ? 1. - smoothstep(BandHeight * .55, BandHeight, above + .25 * (Macro.b - .5)) : 0.;
float hgt = p.z - GroundZ * .01;                                  // metres above the landscape (height virtual texture)
float known = GroundZ > 1. ? 1. : 0.;                             // 0 where there is no virtual texture to read
wet = max(wet, known * damp * .8 * (1. - smoothstep(.2, .7, hgt)));
wet = saturate(wet) * (1. - .5 * moss);
c *= 1. - .45 * wet; rough = lerp(rough, .2, wet * .85);
// Snow: patches from 125 m under the snow line (115 m in this biome) that close up at it, and on whatever stands on snowy ground; on faces that look up, hollows first.
float cover = max(smoothstep(SnowLine - 125., SnowLine + 5., p.z + 30. * (Macro.a - .5)), lying * lerp(.6, .95, Macro.a));
float hold = saturate(.55 * Macro.g + .3 * (1. - ao) + .35 * saturate(wn.z));
float start = .88 - 1.02 * cover;                                 // a thin cover already shows on the best places
float snow = smoothstep(start, start + .2, hold) * smoothstep(.45, .72, gn.z * .6 + wn.z * .4) * saturate(cover * 5.) * SnowAmt;
lum = dot(c, float3(.3, .59, .11)); c *= max(1., Floor / max(lum, 1e-4));
c = lerp(c, float3(.47, .51, .56) * lerp(.92, 1.05, Macro.b), snow); rough = lerp(rough, .8, snow);
wn = normalize(lerp(wn, gn, snow * .7)); ao = lerp(ao, 1., snow * .6);
// The foot takes the landscape's own colour, roughness and normal over the last half metre or so, with a ragged edge.
float foot = known * (1. - smoothstep(BlendHeight * .15, BlendHeight, hgt + BlendHeight * .7 * (Macro.a - .5) + .15 * (1. - ao)));
// Small rocks keep their crown: the blend also ends at a share of the mesh's own height.
foot *= 1. - smoothstep(.12, .42, Local.z * .01 / max(MeshHeight, .05) - Buried);
foot *= saturate(1.25 - d / 160.);
float grain = clamp(dot(DT.rgb, float3(.3, .59, .11)) / max(MeanLum, 1e-3), .55, 1.5);   // the stone still shows under the dirt
c = lerp(c, RVTColor * lerp(1., grain, .6), foot); rough = lerp(rough, RVTRough, foot);
wn = normalize(lerp(wn, RVTNormal, foot * .6));
NormalOut = wn; RoughOut = saturate(rough); AOOut = ao * lerp(1., .8, foot);
return c;
