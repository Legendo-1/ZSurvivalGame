// M_HC_Crag: the script crags of the town, gorge and chasm (Walkthrough/crag_rock.py) and the rock skins of town_props.py.
// The two planes a surface faces most, a near texture and a large one, tilted beds, wet streaks; snow, wet, moss and how open
// the spot is come from the vertex colour. Everything depends on place, slope and distance only, never on the view.
struct HCCrag {
  float2 uv(float3 q, int k) { return k == 0 ? float2(q.y, -q.z) : k == 1 ? float2(q.x + 3.7, -q.z) : q.xy + 7.1; }
  float2 du(float3 q, int k) { return k == 0 ? float2(q.y, -q.z) : k == 1 ? float2(q.x, -q.z) : q.xy; }
  float3 bend(float2 n, int k) { return k == 0 ? float3(0., n.x, -n.y) : k == 1 ? float3(n.x, 0., -n.y) : float3(n.x, n.y, 0.); }
} K;
float3 p = P * .01, gx = ddx(p), gy = ddy(p), gn = normalize(N), a = abs(gn); float d = length(P - Eye) * .01;
int k1 = a.x > a.y && a.x > a.z ? 0 : a.y > a.z ? 1 : 2, k3 = a.x < a.y && a.x < a.z ? 0 : a.y < a.z ? 1 : 2, k2 = 3 - k1 - k3;
if (k1 == k3) { k3 = (k1 + 1) % 3; k2 = 3 - k1 - k3; }
float2 w = saturate((float2(a[k1], a[k2]) - .52) / .48); w = w * w * w + float2(1e-4, 0.); w /= w.x + w.y;
// Beds: thin layers that dip a little, each with its own tone.
float bed = dot(p, float3(.17, -.24, .955)); float4 warp = Macro.SampleGrad(MacroSampler, p.xy / 31. + p.z / 47., gx.xy / 31., gy.xy / 31.);
float2 bu = float2(bed + 2.6 * (warp.r - .5), .5) / float2(9.7, 1.); float4 band = Macro.SampleGrad(MacroSampler, bu, float2(dot(gx, float3(.17, -.24, .955)) / 9.7, 0.), float2(dot(gy, float3(.17, -.24, .955)) / 9.7, 0.));
float3 c = 0., big = 0., bend = 0., bigb = 0.; float2 m = 0.; float s1 = 1. / Tile, s2 = 1. / BigTile;
for (int i = 0; i < 2; i++) {
  int k = i ? k2 : k1; float v = i ? w.y : w.x; if (v < .02) continue;
  float2 q = K.uv(p, k), x = K.du(gx, k), y = K.du(gy, k);
  c += v * NearD.SampleGrad(NearDSampler, q * s1, x * s1, y * s1).rgb; m += v * NearM.SampleGrad(NearMSampler, q * s1, x * s1, y * s1).rg;
  bend += v * K.bend(NearN.SampleGrad(NearNSampler, q * s1, x * s1, y * s1).xy * 2. - 1., k);
  big += v * BigD.SampleGrad(BigDSampler, q * s2, x * s2, y * s2).rgb; bigb += v * K.bend(BigN.SampleGrad(BigNSampler, q * s2, x * s2, y * s2).xy * 2. - 1., k);
}
float3 wn = normalize(gn + (bend * lerp(1., .6, smoothstep(30., 120., d)) + bigb * .8) * NormalAmt);
float3 L3 = float3(.3, .59, .11); float open_ = lerp(1., VC.a, CavityAmt), near = dot(c, L3) / dot(MeanCol, L3), far = dot(big, L3) / .11;
// Colour: own texture on a target albedo, then the biome's grade for rock.
c = lerp(c / MeanCol, near.xxx, Desat) * Target; c *= lerp(1., clamp(far, .45, 1.7), .55) * lerp(.72, 1.28, band.g) * lerp(.9, 1.1, warp.b);
float lum = dot(c, L3); c = lerp(c, lum.xxx, GDesat) * GTint * GBright; c *= lerp(.38, 1., open_);
float rough = saturate(lerp(.72, .95, m.g)), ao = lerp(1., m.r, .8) * lerp(.35, 1., open_);
float moss = saturate(VC.b * MossAmt * (.5 + warp.g)) * saturate(1.3 - .6 * near);
c = lerp(c, float3(.052, .055, .026) * lerp(.7, 1.3, band.r), moss * .8); rough = lerp(rough, .92, moss);
// Water runs down the steep sides and lies on the ledges; the light of the sky shows on it.
float wet = saturate(VC.g * WetAmt * (.55 + .9 * warp.a) + GWet) * (1. - .5 * moss);
c *= lerp(1., .58, wet); rough = lerp(rough, lerp(.2, .42, saturate(near * .5)), wet * .9);
// Snow lies where the vertex colour says, hollows of the stone first.
float snow = smoothstep(.34, .6, VC.r * SnowAmt + .22 * (1. - saturate(near * .7)) * step(.02, VC.r) + .2 * (wn.z - gn.z)) * smoothstep(.25, .5, wn.z * .5 + gn.z * .5);
c = lerp(c, float3(.47, .51, .57) * lerp(.9, 1.05, warp.g), snow); rough = lerp(rough, .8, snow); wn = normalize(lerp(wn, gn, snow * .75)); ao = lerp(ao, 1., snow * .7);
NormalOut = wn; RoughOut = saturate(rough); AOOut = ao;
return max(c, .012);
