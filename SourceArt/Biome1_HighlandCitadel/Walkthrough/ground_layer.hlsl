// MF_HC_LandscapeLayer: one landscape layer (Specs/STEP2_LANDSCAPE_MATERIAL.md). World-space mapping.
// D albedo + height (BC7), N normal XY (BC5, DirectX), M ao R, roughness G (BC1).
// Tile near, far (m); NearAmt 1 = near scale only, 0 = far scale only; Vary 0..1 noise for random tiling;
// Mode x: 1 = two-plane projection on steep faces, y: 1 = random tiling on the near scale;
// Active 0 skips every sample (the Runtime Virtual Texture is read instead).
// Derivatives are taken outside the branches, so the samples can sit inside them.
struct HCLayer {
  float3 p, gx, gy;
  void one(Texture2D D, Texture2D N, Texture2D M, SamplerState S, float2 uv, float2 ux, float2 uy, float w,
           inout float4 d, inout float2 n, inout float2 m) {
    d += w * D.SampleGrad(S, uv, ux, uy);
    n += w * (N.SampleGrad(S, uv, ux, uy).xy * 2. - 1.);
    m += w * M.SampleGrad(S, uv, ux, uy).rg;
  }
  // One projection plane at both scales, with optional random tiling (two offsets picked by noise).
  void plane(Texture2D D, Texture2D N, Texture2D M, SamplerState S, float2 q, float2 qx, float2 qy, float2 tile,
             float nearAmt, float vary, float random, float w, inout float4 d, inout float2 n, inout float2 m) {
    if (nearAmt < .999) one(D, N, M, S, q / tile.y, qx / tile.y, qy / tile.y, w * (1. - nearAmt), d, n, m);
    if (nearAmt > .001) {
      float2 uv = q / tile.x, ux = qx / tile.x, uy = qy / tile.x;
      float a = w * nearAmt;
      if (random > .5) {
        float k = vary * 9.; float i = floor(k), f = frac(k);
        float mixv = smoothstep(.25, .75, f);
        one(D, N, M, S, uv + sin(float2(3., 7.) * i), ux, uy, a * (1. - mixv), d, n, m);
        one(D, N, M, S, uv + sin(float2(3., 7.) * (i + 1.)), ux, uy, a * mixv, d, n, m);
      } else one(D, N, M, S, uv, ux, uy, a, d, n, m);
    }
  }
};
HCLayer L;
L.p = P * .01; L.gx = ddx(L.p); L.gy = ddy(L.p);
SamplerState S = View.MaterialTextureBilinearWrapedSampler;
float3 g = normalize(Ng);
float4 d = 0.; float2 m = 0.; float3 bend = 0.;
[branch] if (Active > .5) {
  float top = Mode.x > .5 ? smoothstep(.788, .848, g.z) : 1.;      // 38 to 32 degrees
  if (top > .001) {
    float2 n = 0.;
    L.plane(D, N, M, S, L.p.xy, L.gx.xy, L.gy.xy, Tile, NearAmt, Vary, Mode.y, top, d, n, m);
    bend += float3(n, 0.);
  }
  if (top < .999) {
    float2 a = pow(abs(g.xy), 4.); a = (1. - top) * a / max(a.x + a.y, 1e-4);
    if (a.x > .02) { float2 n = 0.; L.plane(D, N, M, S, float2(L.p.y, -L.p.z), float2(L.gx.y, -L.gx.z), float2(L.gy.y, -L.gy.z), Tile, NearAmt, Vary, Mode.y, a.x, d, n, m); bend += float3(0., n.x, -n.y); }
    if (a.y > .02) { float2 n = 0.; L.plane(D, N, M, S, float2(L.p.x, -L.p.z), float2(L.gx.x, -L.gx.z), float2(L.gy.x, -L.gy.z), Tile, NearAmt, Vary, Mode.y, a.y, d, n, m); bend += float3(n.x, 0., -n.y); }
  }
}
float3 c = lerp(d.rgb, dot(d.rgb, float3(.3, .59, .11)).xxx, Adjust.x) * Tint;
NR = float4(normalize(g + bend * Adjust.z), saturate(m.g * Adjust.y));
AO = lerp(1., m.r, Adjust.w);
return float4(c, d.a);
