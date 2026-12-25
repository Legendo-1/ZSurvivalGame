// M_HC_Arch_Flame, additive cards: tongues that rise, split and thin out. UV1 0..1 (V down), VC.g phase per card.
float2 q = float2(UV1.x - .5, 1. - UV1.y); float ph = VC.g * 17.3, t = Time * 1.15 + ph;
float2 s = float2(q.x * 2.1 + ph, q.y * 1.5 - t);
float a = sin(s.x * 5.1 + 2.1 * sin(s.y * 3.3)) * .5 + sin(s.x * 9.7 - s.y * 6.1 + 1.7 * sin(s.y * 2.1)) * .3 + sin(s.y * 11.3 + s.x * 3.) * .2;
float x = q.x + a * .085 * q.y + .03 * sin(t * 2.7) * q.y;
float width = .40 * pow(saturate(1. - q.y), .72) * smoothstep(-.06, .12, q.y) * (1. + .22 * a);
float tongues = .62 + .38 * sin(x * 31. + a * 2.6 + ph) * saturate(q.y * 2.2);
float body = saturate((width * tongues - abs(x)) / .10);
float hot = saturate(body * 1.25 - q.y * .85);
return (float3(1., .17, .018) * body + float3(1., .42, .07) * hot * 1.1 + float3(1., .66, .26) * hot * hot * hot * .8) * smoothstep(1., .55, q.y) * Glow;
