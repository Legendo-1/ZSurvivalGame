// M_HC_Arch_Decal: a little more of what already lies on the street: snow, mud, or the setts themselves under water. The same textures at
// the same world coordinates as the landscape, laid in by the height of each stone with the landscape's own formula (ground_blend.hlsl):
// joints fill first, high stones stand out, and a patch ends the way the painted layers do.
float3 L = float3(.3, .59, .11);
float2 e = abs(UV0 - .5) * 2.; float hill = 1. - smoothstep(.10, 1., length(e));                        // an oval, ragged by noise ...
float n = lerp(.75 * Noise.r + .25 * Noise.g, .45 * Noise.g + .35 * Noise.b + .2 * Noise.a, Ragged);
float w = clamp(hill * Amount + (n - .5) * Break - .10, 0., Most) * saturate(hill * 6.);                // ... and never deep enough to bury the stones
float s = saturate((w * 1.7 - .675 + Stand * (.5 - Stones) + .2 * (Noise.a - .5)) / Band) * saturate(w * 8.);
float3 c = lerp(Fill, dot(Fill, L).xxx, Desat) * Tint;
c = lerp(c, lerp(c, dot(c, L).xxx, GDesat) * GTint * GBright, Graded);
ColourOut = min(c, .56) * (1. - Slush * 4. * s * (1. - s));                                             // thin snow is slush
NormalOut = normalize(lerp(StreetN, float3(0., 0., 1.), Level) + float3(FillN.xy * Relief, 0.));        // water lies level
return s * Opacity * lerp(1., 1. - smoothstep(.12, .28, dot(StreetBlur, L)), OffSnow);                  // no mud and no pools on lying snow
