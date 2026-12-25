// M_HC_Arch_Master: every surface of the building kit (Specs/STEP4_ARCHITECTURE.md). UVs come from the kit, the weather from
// the baked vertex colour (VC: R lying snow, G damp, B occlusion, A tone), the baked height above the ground (UV1.x, metres;
// 9: stands on nothing), place, slope and the ground's virtual textures (read a few mips down, so no single cobble smears up a wall).
// Nothing here depends on the view.
float3 p = P * .01;                                               // metres
float3x3 TBN = (float3x3)Parameters.TangentToWorld;
float3 gn = normalize(TBN[2]);
float3 tn = NT; tn.xy *= NormalAmt;
float3 wn = normalize(mul(normalize(tn), TBN));
float ao = lerp(1., MT.r, AOAmt), rough = saturate(MT.g * RoughScale), metal = MT.b * MetalAmt;
// The texture as a pattern around 1, on the target albedo, then the biome's grade.
float3 W = float3(.3, .59, .11);
float3 c = DT.rgb / max(MeanCol, 1e-3);
c = lerp(dot(c, W).xxx, c, 1. - Desat); c = max(lerp(1., c, Contrast), .02) * Target;
c = lerp(c, max(c * MetalBright, .03), metal);
float lies = step(.9, FlatBlend);                                 // a drift: the landscape's own snow, so none of the architecture's tone or grade
c *= lerp(lerp(.62, 1.38, VC.a) * lerp(.84, 1.16, Macro.r), 1., lies);
float lum = dot(c, W); c = lerp(lerp(c, lum.xxx, GDesat) * float3(1. + GWarm, 1., 1. - 1.6 * GWarm) * GBright, min(c, .56), lies);
// Grime: soot and dirt in the corners the sky does not reach, in runs down the wall.
float run = saturate(.55 * Macro.g + .45 * Streak);
float grime = saturate(VC.b * .9 + (run - .55) * 1.1) * GrimeAmt;
c *= lerp(1., float3(.50, .47, .43), grime); rough = lerp(rough, max(rough, .78), grime * .6);
// Splash and rising damp: the first metre over the ground, ragged, darker and brown.
float hgt = UV1.x, known = 1. - smoothstep(3., 5., hgt);
float up = saturate(gn.z);
float splash = known * (1. - smoothstep(.12, .75 + .7 * Macro.b, hgt));
splash = max(splash, VC.g * .55) * FootAmt;
c = lerp(c, c * float3(.58, .53, .46), splash * .85);
// Wet: damp stone 0.18 to 0.32, more at the foot and on ledges, in patches.
float patchy = smoothstep(.34, .74, .55 * Macro.b + .45 * Macro.a);
float wet = saturate(WetAmt * patchy + splash * .75 + up * .35 * WetAmt + GWet) * (1. - .5 * grime) * step(.001, WetAmt);
wet *= 1. - .85 * saturate(VC.b * 1.4 - .4);                      // sheltered corners stay dry
c *= 1. - .34 * wet; rough = lerp(rough, lerp(.32, .18, Macro.r) + .12 * (1. - MT.r), wet * .8);
// Moss and lichen (ruins): cushions on what lies open to the sky and down from there into the joints, pale crusts on the bare faces.
if (MossAmt > 0.) {
    float bed = VC.r * .85 + .38 * saturate(wn.z + .15) + .30 * VC.b + .25 * splash + .22 * (1. - MT.r) + .55 * (Macro.g - .5) + .35 * (Streak - .5);
    float moss = smoothstep(.46, .74, bed * MossAmt), crust = smoothstep(.60, .68, Macro.a * .6 + Streak * .5) * (1. - moss) * MossAmt * .55;
    float3 green = lerp(float3(.026, .031, .012), float3(.070, .076, .024), saturate(Macro.b * 1.2 - .1)) * lerp(.65, 1.35, saturate(dot(DT.rgb / max(MeanCol, 1e-3), W) * .5)) * GBright;
    c = lerp(c, float3(.150, .160, .130) * GBright, crust); c = lerp(c, green, moss * .92);
    rough = lerp(rough, .88, max(moss, crust * .6)); wet *= 1. - moss; wn = normalize(lerp(wn, gn, moss * .45));
}
// Snow: where the kit's ray casts saw the sky, hollows and joints first, thinner on steep faces.
float hold = .45 * Macro.g + .30 * (1. - MT.r) + .25 * Macro.a + .18 * saturate(wn.z - .6);
float cover = VC.r * SnowAmt;
float snow = smoothstep(.0, .22, cover - (1. - hold) * .92 + .10);
snow = max(snow, SnowDust * smoothstep(.55, .8, hold) * smoothstep(.25, .6, wn.z));
c = lerp(c, SnowCol.rgb * lerp(.93, 1.05, Macro.b), snow); rough = lerp(rough, .78, snow); metal *= 1. - snow;
wn = normalize(lerp(wn, gn, snow * .65)); ao = lerp(ao, 1., snow * .6);
// Ground contact: the last centimetres take the street's own colour, roughness and normal with a ragged edge, where the
// landscape really is what the piece stands on (not on floors, decks or other props). Snow drifts thin out into it (FlatBlend 1).
float agree = GroundZ > 1. ? 1. - smoothstep(.45, 1., abs(p.z - GroundZ * .01 - hgt)) : 0.;
float white = smoothstep(.14, .30, dot(RVTColor, W)), pale = white * (1. - lies);      // blown snow ends in a crisp line and holds in the joints, dirt creeps up softly
float line_ = hgt / BlendHeight + lerp(.8, 1.3, pale) * (lerp(Macro.a, .5 * (Macro.a + Macro.b), pale) - .5) + lerp(.6, -.9, pale) * (1. - MT.r);
float soft = lerp(.45, .10, pale);
float foot = known * agree * (1. - smoothstep(.53 - soft, .53 + soft, line_)) * lerp(1., FlatBlend, up) * step(-1.5, hgt) * (1. - white * lies);
float into = foot * (.80 + .20 * FlatBlend);
c = lerp(c, RVTColor, into); rough = lerp(rough, RVTRough, into); wn = normalize(lerp(wn, RVTNormal, foot * lerp(.4, .9, FlatBlend))); metal *= 1. - foot;
NormalOut = wn; RoughOut = clamp(rough, .08, 1.); AOOut = ao * (1. - .55 * VC.b); MetalOut = saturate(metal);
return max(c, .008);
