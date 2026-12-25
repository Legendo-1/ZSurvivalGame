// M_HC_Mist, see-through sprites lit by the light around them: spray over falling water. PC: colour and strength of the particle, Rnd: 0..1 per particle.
// Thins out where something stands close behind it (Meet, cm) and close to the eye (Near, cm).
float2 q = UV0 * 2. - 1.; float r = saturate(1. - dot(q, q));
float2 at = UV0 * float2(.42, .21) + Rnd * float2(7.3, 3.1);
float4 a = Texture2DSample(Tex, TexSampler, at + Time * float2(.011, -.017)), b = Texture2DSample(Tex, TexSampler, at * 2.3 + .37 + Time * float2(-.019, -.031));
float puff = saturate((.5 * a.a + .3 * b.a + .2 * b.b) * 1.9 - .5);
OpacityOut = saturate(r * r * lerp(1., puff, Break) * PC.a) * saturate((SceneZ - Z) / Meet) * saturate((Z - .25 * Near) / Near);
return Tint * PC.rgb * GBright;
