// M_HC_Arch_Window: leaded glass set back in its frame. UV0 metres and UV1 0..1 on the pane (V runs down after import),
// VC: R lit, G seed, B frost. The room behind is a box the view ray is followed into (3.2 m wide, 2.6 m high, 2.6 m deep): beamed
// ceiling, panelled walls, a cupboard, a floor, one hanging lamp that lights them; curtains just inside the glass.
float2 q = float2(UV1.x, 1. - UV1.y), m = float2(UV0.x, 1. - UV0.y);
float2 size = clamp(m / max(q, .02), .25, 4.);                    // pane size in metres
float3x3 TBN = (float3x3)Parameters.TangentToWorld;
float3 gn = normalize(TBN[2]), right = normalize(TBN[0]), upv = float3(0, 0, 1);
float dist = length(P - Eye) * .01; float seed = VC.g, lit = VC.r;
// Diamond quarrels in lead cames; far away the lead becomes an even dimming.
float2 g = float2(m.x / LeadCell.x + m.y / LeadCell.y, m.x / LeadCell.x - m.y / LeadCell.y);
float2 id = floor(g), f = abs(frac(g) - .5); float edge = (.5 - max(f.x, f.y)) * LeadCell.x * .86;
float px = max(fwidth(m.x) + fwidth(m.y), 1e-5) * .7, w = .007;
float lead = (1. - smoothstep(w - px, w + px, edge)) * saturate(2.2 - px / w * .55);
float leadFar = 2. * w / (LeadCell.x * .5) * saturate(px / w * .55 - 1.2);
float h1 = frac(sin(dot(id, float2(12.98, 78.23)) + seed * 91.7) * 43758.5), h2 = frac(sin(dot(id, float2(39.3, 11.13)) + seed * 57.1) * 24634.6);
float2 wave = float2(sin(m.x * 21. + m.y * 9. + seed * 40.), sin(m.y * 17. - m.x * 13. + seed * 23.)) * .012;
float2 tilt = (float2(h1, h2) - .5) * .085 * (1. - lead) + wave + clamp((frac(g.x) - .5) * lead * .8, -.4, .4);
float3 n = normalize(gn + right * tilt.x + upv * tilt.y);
// Frost creeps in from the frame, thickest at the sill; soot in the corners.
float rim = min(min(q.x, 1. - q.x) * size.x, min(q.y * .55, 1. - q.y) * size.y);
float frost = saturate((VC.b * .30 + .16 * (Noise.g - .5) - rim) / .16) * (.45 + .75 * Noise.b) * FrostAmt;
float dirt = saturate((.10 + .14 * (Noise.r - .4) - rim) / .10) * .8;
// The room.
float3 r = normalize(P - Eye); float3 rd = float3(dot(r, right), r.z, max(-dot(r, gn), .12)); rd.xy += tilt * .3;
float2 a = q + rd.xy / rd.z * .16 / size;                         // the curtains
float open = .30 + .16 * frac(seed * 7.3), fold = .5 + .5 * sin(a.x * size.x * 46. + 1.5 * sin(a.y * 5.));
float curtain = smoothstep(open - .03, open + .02, abs(a.x - .5)) * step(.12, frac(seed * 13.7));
float3 o = float3((q - .5) * size, 0.), e3 = float3(rd.x > 0. ? 1.6 : -1.6, rd.y > 0. ? 1.05 : -1.55, 2.6), k3 = (e3 - o) / (rd + (1. - step(1e-3, abs(rd))) * 2e-3);
float hitT = min(k3.x, min(k3.y, k3.z)); float3 h3 = o + rd * hitT;   // where the ray ends, metres from the middle of the pane
float3 lampAt = float3((frac(seed * 5.1) - .5) * 1.5, .30 + .25 * frac(seed * 3.7), 1.1 + .7 * frac(seed * 8.9)), toL = lampAt - h3; float l2 = dot(toL, toL); float3 wallN; float wood;
if (hitT == k3.y) { wallN = float3(0., rd.y > 0. ? -1. : 1., 0.); wood = rd.y > 0. ? lerp(1., .30, step(.36, abs(frac(h3.x * 1.45 + seed) - .5))) : .45; }                       // ceiling beams; floor
else if (hitT == k3.x) { wallN = float3(rd.x > 0. ? -1. : 1., 0., 0.); wood = h3.y < -.55 ? .5 : .85; }                                                                            // side walls with panelling
else { wallN = float3(0., 0., -1.); float2 cup = abs(h3.xy - float2((frac(seed * 11.3) - .5) * 1.9, -.45)); wood = cup.x < .48 && cup.y < .95 ? (min(abs(frac(h3.y * 2.3) - .5), .48 - cup.x) < .05 ? .10 : .34) : h3.y < -.55 ? .55 : .95; }   // back wall, cupboard
float glow = 1. / (.35 + .9 * l2), facing = .25 + .75 * saturate(dot(wallN, toL / sqrt(l2 + .01)));
float3 room = Warm.rgb * wood * (glow * facing + .05);
float3 pl = o + rd * clamp(dot(lampAt - o, rd) / dot(rd, rd), 0., hitT) - lampAt; room += float3(1., .62, .22) * exp(-dot(pl, pl) * 210.) * 2.2 + Warm.rgb * exp(-dot(pl, pl) * 16.) * .35;     // the lamp itself and its halo
room = lerp(room, Warm.rgb * float3(1., .70, .5) * (.13 + .26 * fold) * (.45 + .8 / (1. + dot(q - .5, q - .5) * 6.)), curtain);
float through = (1. - lead) * (1. - leadFar) * (1. - .8 * dirt) * lerp(.80, 1.08, h1);
EmissiveOut = room * lerp(1., .62, saturate(frost)) * through * lit * Glow;
RoughOut = lerp(lerp(.07 + .10 * h2, .5, max(lead, dirt)), .62, saturate(frost)); NormalOut = n; MetalOut = 0.;
float3 glass = float3(.016, .019, .022);
return lerp(lerp(lerp(glass, float3(.045, .046, .048), max(lead, leadFar)), float3(.03, .027, .023), dirt), float3(.42, .46, .52), saturate(frost) * .75);
