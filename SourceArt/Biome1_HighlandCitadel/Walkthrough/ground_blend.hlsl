// M_Landscape_Master: height blend of the painted layers, then snow, macro variation, wetness, grade
// and the Runtime Virtual Texture at a distance (Specs/STEP2_LANDSCAPE_MATERIAL.md).
// W0..W7 weights, A0..A7 albedo + height, B0..B7 world normal + roughness, C0..C7 ambient occlusion:
// 0 Rock, 1 Scree, 2 Turf, 3 Forest, 4 Mud, 5 Snow, 6 Shingle, 7 Cobble. A layer a component does not
// have comes in as a literal 0, so its branch and its texture samples are compiled out.
float3 g = normalize(Ng);
float3 col = 0.; float4 nr = 0.; float ao = 0.; float sum = 0.; float hb = 0.; float rockAmt = 0.;
float top = 0.;
#define HC_TOP(W,A) if (W > 0.) top = max(top, A.a * .6 + W);
HC_TOP(W0,A0) HC_TOP(W1,A1) HC_TOP(W2,A2) HC_TOP(W3,A3) HC_TOP(W4,A4) HC_TOP(W6,A6) HC_TOP(W7,A7)
float speck = DetailA * .6 + DetailB * .4;                        // 1 to 9 m noise, about .5
// Moor turf: heather in patches, and pale and dark grass (paintings 02 and 03).
float4 turf = A2;
if (W2 > 0.) {
  float patch = MacroA * .45 + speck * .55;
  turf.rgb *= lerp(1. - TurfPatch, 1. + TurfPatch, smoothstep(.3, .7, speck));
  turf.rgb *= lerp((1.).xxx, HeatherTint, smoothstep(.52, .68, patch));
}
#define HC_ADD(W,A,B,C,R) if (W > 0.) { float b = max(A.a * .6 + W - top + HeightDepth, 0.) * saturate(W * 12.); \
  col += A.rgb * b; nr += B * b; ao += C * b; hb += A.a * b; rockAmt += R * b; sum += b; }
HC_ADD(W0,A0,B0,C0,1.) HC_ADD(W1,A1,B1,C1,1.) HC_ADD(W2,turf,B2,C2,0.) HC_ADD(W3,A3,B3,C3,0.)
HC_ADD(W4,A4,B4,C4,0.) HC_ADD(W6,A6,B6,C6,.5) HC_ADD(W7,A7,B7,C7,.5)
float inv = 1. / max(sum, 1e-4);
col *= inv; nr *= inv; ao = sum > 0. ? ao * inv : 1.; hb *= inv; rockAmt *= inv;
if (sum <= 0.) nr = float4(g, .9);
// Macro variation breaks repeats over whole hillsides.
float broad = MacroA * .5 + MacroB * .5;
float3 macro = lerp(1. - MacroAmt, 1. + MacroAmt, broad) * lerp(float3(1.03, 1., .96), float3(.97, 1., 1.04), MacroB);
col *= macro;
// Grade (MPC_HC_Grade), ground and rock.
float lum = dot(col, float3(.3, .59, .11));
col = lerp(lerp(col, lum.xxx, GroundDesat) * GroundTint * GroundBright, lerp(col, lum.xxx, RockDesat) * RockTint * RockBright, rockAmt);
// Wetness: the flow and shore mask, the ruts, and the weather. Puddles stand on the flat only.
float wet = saturate(max(Masks.r, Wetness)) * smoothstep(.5, .8, g.z);
float puddle = smoothstep(.8, .95, wet - .3 * hb + .35 * speck) * smoothstep(.9945, .9975, g.z);   // under 5 degrees
// On the setts water stands in the two ruts and in hollows, up to about 11 degrees.
float rut = 1. - smoothstep(.07, .18, abs(Masks.g - .62 + .16 * (DetailB - .5)));
float pond = max(rut * smoothstep(.42, .56, speck), smoothstep(.6, .7, speck));
puddle = max(puddle, saturate(W7 * .5) * smoothstep(.3, .5, Masks.g) * pond * smoothstep(.975, .988, g.z));
// On the mud tracks (paintings 02 to 05) it stands only in the mud's own low pockets (A4.a, its height map):
// deeper in the ruts and on the flat, full up to 14 degrees of climb, gone at 17. Mud stands up between them.
float depth = 0.;
if (W4 > 0.) {
  float track = saturate(W4 * 1.4) * smoothstep(.3, .5, Masks.g);
  depth = TrackWater + .17 * rut + .2 * (speck - .5) + .04 * smoothstep(.99, .9975, g.z) - A4.a;
  puddle = lerp(puddle, smoothstep(-.02, .03, depth) * smoothstep(.956, .970, g.z), track);
}
col *= 1. - .3 * wet;
nr.w = lerp(nr.w, lerp(.62, .22, saturate(1.15 - 1.3 * hb)), wet * .85);          // wet hollows, drier stones
col = lerp(col, col * .5, puddle); nr.w = lerp(nr.w, lerp(.12, .06, saturate(max(depth * 8., 1. - W4))), puddle);
nr.xyz = lerp(nr.xyz, float3(0., 0., 1.), puddle);
ao = lerp(ao, 1., puddle);            // the water surface lies open: the mud's own AO would dim the sky in it
// Snow lies on top: hollows first, thin on the high stones, with darker, smoother slush at its edge.
if (W5 > 0.) {
  float fill = W5 * 1.7 - .35 + .45 * (1. - hb) + .25 * Masks.b + .2 * (A5.a - .5) + .3 * (MacroA - .5);
  float s = saturate((fill - .55) / .3) * saturate(W5 * 8.);
  s = lerp(s, 1., smoothstep(.85, 1., W5));
  float slush = 4. * s * (1. - s);
  float3 sc = min(A5.rgb * lerp(.95, 1.05, MacroB), .56);
  col = lerp(col, sc, s) * (1. - .28 * slush);
  nr = lerp(nr, B5, s); nr.w = lerp(nr.w, .42, slush * .6);
  ao = lerp(ao, C5, s);
}
col = max(col, .0031);                                           // dark rock floor: 0.04 sRGB
// Far away the virtual texture already holds this result.
col = lerp(col, RVTColor, FarMix);
nr.xyz = normalize(lerp(nr.xyz, RVTNormal, FarMix)); nr.w = lerp(nr.w, RVTRough, FarMix);
NormalOut = nr.xyz; RoughOut = saturate(nr.w); AOOut = lerp(ao, 1., FarMix);
#undef HC_TOP
#undef HC_ADD
return col;
