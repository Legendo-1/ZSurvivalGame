// M_HC_Arch_Glow, lantern glass: a small flame behind sooty panes. UV1 0..1 on each pane, VC.g seed. The glass stays amber; only
// the flame itself is bright enough to turn pale in the tone curve.
float2 q = float2(UV1.x, 1. - UV1.y); float t = Time * 1.7 + VC.g * 37.;
float flick = .90 + .07 * sin(t * 5.1) * sin(t * 2.3 + 1.) + .03 * sin(t * 17.);
float2 d = (q - float2(.5 + .02 * sin(t * 3.), .36)) * float2(1.5, 1.); float r2 = dot(d, d);
float edge = smoothstep(0., .14, min(q.x, 1. - q.x)) * smoothstep(0., .10, min(q.y, 1. - q.y));
float2 f = (q - float2(.5 + .015 * sin(t * 3.), .34)) * float2(5.2, 2.6); float flame = exp(-dot(f, f) * 2.2);
return (Warm.rgb * (.16 + .62 * exp(-r2 * 7.)) + float3(1., .60, .20) * flame * 1.7) * lerp(.30, 1., edge) * flick * Glow;
