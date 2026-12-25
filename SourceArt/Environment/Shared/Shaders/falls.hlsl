// M_HC_Falls, see-through and two-sided: water falling over rock (mesh, UVs and colours: Biome1 Walkthrough/waterfall.py).
// UV0: metres across the fall, seconds since the crest. VC: R how much water, G foam, B soft meeting with rock and pools, A unbroken water.
// Tex: R falling plumes, G strands, B froth, A wide patches, each spread evenly over 0 to 1.
// The patterns sit in the water, at "seconds since the crest minus now": they speed up and stretch with the fall, as the water does.
float age = max(UV0.y, 0.), born = UV0.y - Time * Speed, x = UV0.x;
float gust = Texture2DSample(Tex, TexSampler, float2(x / 13., born / 5.3)).a;
x += (gust - .5) * .7 * saturate(age);
float2 ua = float2(x / 6.1, born / 1.55), ub = float2(x / 3.4 + .41, born / .97 + .23), uc = float2(x / 1.7 + .17, born / .41);
float4 a = Texture2DSample(Tex, TexSampler, ua), b = Texture2DSample(Tex, TexSampler, ub), c = Texture2DSample(Tex, TexSampler, uc);

// How much is there (Flow: more of it everywhere): unbroken over the crest and in the pool, torn into plumes on the way down. Read blurred (Blur, mips), so that the water has soft edges.
float broken = smoothstep(.15, 2.2, age) * (1. - VC.a), strand = .6 * b.g + .4 * c.g, plume = .55 * a.r + .45 * b.r;
float body = saturate((.55 * Texture2DSampleBias(Tex, TexSampler, ua, Blur).r + .45 * Texture2DSampleBias(Tex, TexSampler, ub, Blur).r - .5) * 1.7 + .5);
float amount = VC.r * Flow * lerp(1.7, 1.5 + .5 * (gust - .5), broken);
float cover = saturate((amount - (1. - body)) / lerp(.6, 1.1, broken)) * saturate(VC.b * 1.8 - .8 * (1. - c.b));

// White where air is in it.
float froth = saturate((.35 * strand + .2 * c.b + .45 * plume - .5) * 1.6 + .5);
float white = smoothstep(0., 1., saturate(VC.g * 1.5 - (1. - froth) * .7 + .12));
float3 thin = lerp(Deep, Foam * .34, broken);                                 // a torn veil is grey, not black
float3 col = lerp(thin, Foam, white) * lerp(.55, 1.08, .7 * plume + .3 * strand) * GBright;

// Relief from the same patterns; foam scatters light, so it also faces the sky a little.
float3 n = normalize(N); n = dot(n, V) < 0. ? -n : n;
float3 side = normalize(cross(n, float3(0., 0., 1.)) + float3(1e-4, 0., 0.)), down = cross(n, side);
float2 r = (Texture2DSample(TexN, TexNSampler, ua).xy + Texture2DSample(TexN, TexNSampler, ub).xy - 1.) * Relief;
n = normalize(n - side * r.x + down * r.y); n = normalize(n + float3(0., 0., .9) * white);
NormalOut = n; RoughOut = lerp(.13, .74, white); AOOut = lerp(.65, 1., body);

// Soft edges: it thins out where rock or a pool stands close behind it (Soften, cm). Deep in the chasm the mist hides it: Unreal draws local fog on see-through surfaces only up to 60 m.
OpacityOut = cover * saturate((SceneZ - Z) / Soften) * lerp(1., lerp(.3, 1., smoothstep(MistDeep, MistTop, Height)), saturate((Z - 4000.) / 5000.));
return col;
