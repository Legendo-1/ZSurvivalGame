# World Design Document — Biome 1: The Highland Citadel

> **What this file is:** the spec. What the biome *is*: coordinates, heights, landmarks, sub-biomes, sightlines, progression and the design decisions. When a decision changes a number, it is changed here in the same session. It does not track progress ([WORKFLOW.md](WORKFLOW.md) does) or record what was built ([HANDOFF.md](HANDOFF.md) does).  
> **Version:** 1.2 (Gate 1 design by Antigravity; Gate 2 decisions added 5–6 December 2026; concept-match layout, section 2A, 6 December 2026. Numbers count as a draft until Gate 2 is closed and they are locked.)  
> **Implementer:** Claude Code. The draft terrain, Unreal import and water were built by Codex before the gates. See [ENVIRONMENT_WORKFLOW.md](../../ENVIRONMENT_WORKFLOW.md) for roles.  
> **Game:** *Cinder Wardens* (Repository: `ZSurvivalGame`)  
> **Engine:** Unreal Engine 5.8 (C++ / GAS / World Partition / Nanite / Lumen / PCG / Water Plugin)  
> **Genre:** 19th-century Gothic/Victorian dark-fantasy Souls-like / *Remnant*-inspired 1–4 player co-op action-RPG  
> **Official Biome & Citadel Name:** **The Highland Citadel**
> **Biome 1 map (decided 21 December 2026):** `HighCitadel_Biome1`, the walkthrough map built from `ConceptArt/Walkthrough/` (scripts in `SourceArt/Biome1_HighlandCitadel/Walkthrough/`). `L_HC_Phase3A_Test` is frozen as the legacy Gate 2 reference.
>
> - Its terrain spans 17–902 m. The route climbs from 62 m on the loch shore to about 330 m of ground at the citadel, and the citadel buildings stand at 341–347 m.
> - **§4 elevations are rescaled to this map:** patchy snow from about 130–160 m, heavy snow from about 240 m, treeline about 250–280 m.
> - Other coordinates and heights in this document (the 1,100 m Z scale, the pads with Crown Spire at 780 m, the landmarks, the sightlines and the routes) still describe the legacy layout. They are rewritten for `HighCitadel_Biome1` when its route is walked and locked.

---

## 1. Creative Vision & IP Guardrails

### Core Fantasy
**The Highland Citadel** is a bleak, late-November northern maritime massif (evoking the Scottish Highlands and western Norway) crowned by a towering 19th-century Gothic basalt fortress. Players explore an unbroken `2 km × 2 km` vertical landscape—ascending from fog-choked lowland peat fens, obsidian glacial water, windswept moors, and boreal pine ravines, breaking through a fortified industrial-Gothic gorge gate into a corrupted tiered mountain village, surviving a roaring waterfall canyon switchback, and claiming **The Highland Citadel** at the summit.

Inside the Citadel lies **The Throne Room**—a soaring rectangular vaulted basalt hall converted into the game's **primary Safe Hub**, on its own small map behind the Citadel's portal door (*Remnant* Ward 13 style: full NPC roster, crafting stations, weapon upgrades/mods, trait management, fast travel). Far below in the hostile village, a tiny sheltered **Bonfire Outpost** offers only minimal respite and 1–2 frontier NPCs, giving the vertical climb and its loop-back pulley lift real weight.

### Non-Negotiable IP / Copyright Safety Rules
The vertical fortress progression draws on universal medieval/alpine architecture (Meteora monasteries, Scottish highland castles, Victorian viaducts), **never** HBO / *Game of Thrones* expression:
- **Zero borrowed names or heraldry:** Never use "Eyrie", "Bloody Gate", "Moon Door", "Sky Cells", "Vale", or falcon/moon motifs.
- **Zero rock-arch silhouette:** The Citadel is fused directly into a sheer, jagged black basalt spire (**Crown Spire**) backed by a twin-pronged summit (**Cloven Tooth**)—never perched on a stone arch.
- **Original Throne Room geometry:** The Safe Hub Throne Room is a **long rectangular vaulted Gothic basalt nave** with tall lancet windows—never a bright circular hall with curved staircases or a circular floor pit. (Any citadel execution/hazard drop elsewhere uses a rusted iron grate or cantilevered stone ledge.)
- **19th-century dark-industrial aesthetic:** Weathered dark basalt/slate, cast iron piping, riveted winch gears, steep slate roofs, brick smokestacks, and flickering orange gas streetlamps replace generic high-fantasy pale stone and medieval timber.

---

## 2. Scale, Coordinate System & Terrain Export Contract

The draft terrain was generated in Python/NumPy (by Codex), not in Gaea 2.0 as first planned. Gate 3 rebuilds the look, and the tool is chosen there (see [WORKFLOW.md](WORKFLOW.md), Gate 3). Whatever makes the terrain, the specifications and export package below are the contract, and Claude Code re-stamps the pads, routes and water beds on top and re-runs the checks.

### Landscape Specifications
| Parameter | Value | Notes |
|---|---|---|
| **Playable Footprint** | `2,000 m × 2,000 m` (`2 km × 2 km`) | ~25–30 min brisk traversal end-to-end on foot |
| **Heightmap Resolution** | `2017 × 2017` px (`1.0 m` vertex spacing) | Standard UE5 Landscape size (`63×63` quads, `2×2` sections, `16×16` components) |
| **Elevation Range (Z)** | `0 m` (Lowland Fens floor) → `1,100 m` (Cloven Tooth peak) | Vertical span = `1,100 m` (`110,000 cm`) |
| **UE5 Landscape Z Scale** | `214.84375` (`1100 / 512 × 100`) | Maps 16-bit `[0..65535]` cleanly to `[0..1100 m]` in UE5 |
| **Vista Skirt** | `8,000 m × 8,000 m` surrounding non-playable ring | Exported as decimated Nanite mesh (`SM_HighlandCitadel_VistaSkirt.fbx`) + HLOD mountain cards |
| **World Partition Grid** | `128 m` cell size, `256 m` loading range | Keeps RTX 2070 laptop & RTX 5070 desktop frame budgets stable |

### Coordinate Convention (Used Throughout This Document & `BIOME_MAP_SCHEMATIC.svg`)
- **Metric Coordinates `(X, Y)`:** Origin `(0, 0)` at the **Southwest corner** of the playable `2000 m × 2000 m` square.
  - `X` increases **East** (`0 m` = West edge, `2000 m` = East edge).
  - `Y` increases **North** (`0 m` = South edge, `2000 m` = North edge).
  - *(Note for UE5 import: if centering landscape at `(0, 0)`, subtract `1000 m` from X and Y, and invert Y if needed to match UE's +Y South/+X East convention.)*
- **Gaea UV Coordinates `(U, V)`:** Normalized `[0.00 – 1.00]`, where `U = X / 2000` (West → East) and `V = Y / 2000` (South → North; flip `1 - V` for top-down image pixel rows).

### Required Gaea 2.0 Export Package (Target Folder: `SourceArt/Biome1_HighlandCitadel/Terrain/`)
| Filename | Format | Bit Depth | Purpose in UE5.8 |
|---|---|---|---|
| `T_HC_Heightmap.png` | Grayscale PNG | **16-bit** | Primary UE5 Landscape heightmap (`2017×2017`) |
| `M_HC_Flow_Wetness.png` | Grayscale PNG | 8-bit | Hydraulic flow channels → wet rock roughness (`0.15–0.30`), mud ruts, PCG riverbank debris |
| `M_HC_Wear_Scree.png` | Grayscale PNG | 8-bit | Thermal erosion talus/scree → frost-shattered gravel material & boulder scattering |
| `M_HC_Slope.png` | Grayscale PNG | 8-bit | Reference slope mask (UE auto-material also computes real-time slope `> 38°` cliff override) |
| `M_HC_Snow.png` | Grayscale PNG | 8-bit | High-altitude snowdrift accumulation (`> 450 m` + lee-side pockets) |
| `M_HC_SoilMoisture.png` | Grayscale PNG | 8-bit | Drives wet peat fens, marsh reeds, valley loam vs. dry eastern rain-shadow moorland |
| `M_HC_BuildPads.png` | Grayscale PNG | 8-bit | White (`255`) on the 5 flattened architectural pads → drives PCG exclusion & foundation flatness |
| `SM_HC_VistaSkirt.fbx` | Static Mesh | — | Low-cost `8 km` outer mountain horizon ring seamlessly stitched to the `2 km` border |

### Recommended Gaea Node Architecture (starting point for Gate 3 if Gaea is chosen)
1. **Macro Shaping:** Combine a northern fault-block ridge (`Mountain` / `Fold` / `Fault` biased to `V ∈ [0.72, 1.00]`, rising to `1,100 m`), a central U-shaped `Glacial` valley trough (`U ∈ [0.32, 0.65], V ∈ [0.32, 0.72]`), an eastern tilted rain-shadow plateau (`U ∈ [0.62, 1.00], V ∈ [0.28, 0.78]`, `200–350 m`), and a southern alluvial basin (`V ∈ [0.00, 0.32]`, `0–120 m`).
2. **Pre-Erosion Build-Pad Pinning:** Mask and shape the 5 build-pad elevations (`Crown Spire 780 m`, `Canyon Pinch 420 m`, `Moraine Amphitheater 210 m` with 3 stepped terraces, `Valley Mouth 140 m`, `Lakehead Bluff 95 m`) *before* final detail passes, then protect their flat cores with soft radial masks during erosion so edges blend organically into cliffs without ruining playable slopes.
3. **Erosion & Hydrology:** Run `Wizard` / `Erosion_2` (hydraulic + thermal talus) and `Snow` nodes; carve the headwater tarn (`680 m`), the `90 m` Weeping Chasm drop, the braided valley river, and the Sunken Mirror lake basin (`~45 m` water plane).
4. **Mask Extraction:** Export `Flow`, `Wear`, `Deposits`, `Slope`, `Snow`, `Moisture`, and the combined `BuildPads` mask alongside the 16-bit heightmap.

---

## 2A. Concept-match layout (6 December 2026) — the concept paintings rule

Kevin's rule from 6 December 2026: **the concept paintings in `ConceptArt/` are the plan for the landscape.** Where the world map, the schematic or the earlier tables disagree with a painting, the painting wins. The layout below was rebuilt so that a level camera with the painting's lens shift, standing at the place the painting is taken from, sees the same cliffs, distances, bridges and silhouettes. Where this section and sections 3, 5 and 6 disagree, this section is right; those sections keep the Gate 1–2 numbers for history.

The source of truth is code, not this table: [`concept_world.py`](../../../SourceArt/Biome1_HighlandCitadel/Concept/concept_world.py) (the terrain as one function of `(x, y)`, every landmark as a named constant, and the eight concept cameras in `VIEWS`) and [`concept_layout.py`](../../../SourceArt/Biome1_HighlandCitadel/Concept/concept_layout.py) (the greybox). Coordinates are design metres as in section 2: `x` east, `y` north, `z` height.

**The concept cameras.** Each painting is a level view with its horizon shifted up or down (the paintings keep verticals parallel), fitted to points matched between the painting and the world. Since 7 December 2026 `preview.py`, `compare_ue.py` and the Unreal cameras use the **walkthrough numbers** (`ConceptArt/Walkthrough/`, see section 8); the tools read the paintings from that folder. Every walkthrough picture except 00a (the map) has a camera. Two are matched only loosely. 02: from the moor its twin-horned peak would fill twice the painted height, and the moor's north valley wall stands much nearer than the painted slopes, so the camera keeps the painting's arrangement (water low on the left, ribs and valley wall on the right, a far peak ahead) without its distances. 12: read literally it puts the Citadel 500–600 m from the tower bridge, which would break 00b, so the near structure (tower, bridge, stair foot) is fitted and the Citadel reads larger than painted.

| View | Painting (walkthrough) | Eye `(x, y, z)` | Looks | Horizontal FOV | Lens shift |
|---|---|---|---|---|---|
| 00b | Establishing overview of the valley and the Citadel | Over the village, 47 m above the T5 street `(1056, 1174, 347)` | N (yaw 97.5°) | 91.1° | +0.157 |
| 01 | Start: glacial lake and peat fens | South bay shore `(1272, −38, 48.3)` | N | 76.8° | −0.019 |
| 03 | Outer wilderness highlands trail | Moor Knoll `(1850, 827)`, standing | SW to the lake | 90° | −0.148 |
| 05 | Outer Gate and gorge | Approach road crest `(998, 540)`, standing | N (yaw 93.9°) | 61° | +0.070 |
| 07 | Village square, combat district | T3 middle street `(1055, 1040)`, standing | E to the street gate | 75° | +0.095 |
| 09 | Village bonfire safe outpost | Under the outpost vault `(1042, 1080)`, standing | N up the Grand Stair | 90° | +0.063 |
| 02 | Shoreline up to the highlands | east end of the moor `(1900, 600, 72)` | W (yaw 166°) | 80° | −0.047 |
| 04 | Highland approach to the Outer Gate | approach road `(1041, 500, 155.5)` | N (yaw 101.8°) | 90° | −0.011 |
| 06 | Through the Outer Gate into the lower village | gate vault passage `(1011, 708, 151.8)` | N (yaw 98°) | 84.4° | +0.157 |
| 08 | Village alley to the Bonfire Outpost | Outpost Lane `(1023, 1084, 290)` | NE (yaw 60.8°) | 100° | +0.026 |
| 10 | Upper village exit to the Pinch ledge | ledge start `(1089, 1481, 395)` | W (yaw 186°) | 90.6° | −0.037 |
| 11 | Canyon Pinch and Weeping Chasm | Pinch ledge `(1094, 1484.5, 394.7)` | W | 68.4° | −0.005 |
| 12 | Tower bridge to the Chasm Ascent | Pinch ledge west end `(903, 1449, 399)` | NE (yaw 53°) | 100° | +0.099 |
| 13 | Chasm Bridge to the main gate | Chasm Head `(984, 1654, 505)` | ESE (yaw −20°) | 80° | +0.030 |
| 14 | Citadel upper terrace overlook | SW balcony `(1041, 1551, 509)` | SSW (yaw −104°) | 85° | −0.061 |
| 15 | Upper terrace cloister to the Throne Room doors | cloister walk `(1138.5, 1560, 508.5)` | E (yaw 0°) | 85° | −0.015 |

**Key places.**

| Place | Where | Height | Notes |
|---|---|---|---|
| Citadel shelf (P1) | centre `(1105, 1595)`, 150 × 84 m | 505 m | Cathedral front faces south with twin towers and spires (to ~640 m); the basalt Crown Spire rises behind it to 880 m. The SW balcony `(1041, 1549)` is the 14 overlook. The main gate is at the shelf's west end, at the head of the gate stair (13). At the terrace's east end the Throne Hall `(1172, 1577)` (24 × 45 m, eaves 533 m, below the Keep's) faces west down a cloister walk along the south rim, x 1131–1160: wall on the left, five piers open to the valley on the right, on a built platform where a notch of the crag cuts into the terrace (15). |
| Crag Ward | two rock ledges on the crag's south-west face, `x` 992–1078, `y` 1538–1554 | 470 and 484 m | 00b: tall narrow gabled houses climb right up to the Citadel's foot. Roofs stay under the SW balcony deck (504 m), and the rock under the balcony is left bare, so 14 looks out over them. |
| Village (P3) | 8 terraces between `y` 840 and 1440, `x` 875 → the East Chasm rim (which swings west to `x` ≈ 1090 beside the upper Grand Stair, as 00b shows) | 168, 208, 250, 288, 300, 318, 345, 385 m | Concave stack (the lower risers are tall, the upper ones short) so the upper rows show above the lower ones from the south, as in concept 01. Houses stand at the back of each terrace in two rows with a middle street. |
| Grand Stair | straight from `(1036, 1040)` to `(1092, 1452)` | 250 → 385 m | Points straight at the Citadel. One 30° flight per riser, 5 m wide. |
| Bonfire Outpost | T4, astride the Grand Stair, centre `(1044, 1088)` | 288 m | Walled court with a vaulted hall on the south side, south and north gates on the stair line (09 looks out of the north gate up the stair to the Citadel). A 6 m pointed west gate opens onto **Outpost Lane** (`x` 1018–1030, kept clear of houses on T4), which runs north to a lane gate under a timber gallery at `y` 1132 (walkthrough 08). |
| Chasm Lookout | bastion on the East Chasm rim `(1126, 1090)` | deck 313 m | Concept 01 is taken from it; the tall houses of the Lookout Quarter stand on a 12 m rock step beside it. |
| Street gate | T3 middle street, `x` 1100 | 250 m | 16 m wide, arch 6 × 7 m, gallery on top (concept 02). |
| Outer Gate (P4) | `(1012, 705)` | 150 m | Gate towers 28 m apart (`x` 998 and 1026), west wing out to `x` 972. The approach road crests at 153.8 m where concept 03 is taken (`y` 540) and runs steadily down to the gate; east of the road the valley wall is a sheer rock face to about 215 m. Viaduct west from the wing to the far gorge wall at `x` 916; town bridge north over the river to T1. |
| Bridge Street | the town bridge from the Outer Gate `(1012, 752)` north to T1 `(1012, 838)` | 152 → 168 m | Walkthrough 06: an inhabited bridge, an 8 m street between two rows of tall houses that start right behind the gate vault (`y` 718, on the causeway), ending at the T1 gatehouse (arch under a timber gallery, towers either side). No open bridge between the gate and the town. |
| Ledge houses | two tall houses at the start of the Pinch ledge, `(1078, 1467)` and `(1067, 1463)`, on a block filling the hollow between the ledge and T8 | 393.5 m | Walkthrough 10: houses on the walker's left as the ledge begins; the Pinch wall takes over west of `x` 1060 (11). |
| Canyon Pinch (P2) | from the T8 promenade `(1137, 1441)` up a stair onto the slot's south wall, west along it, round the gorge-head bowl | 386 → 400 m, rising gently | Walkthrough 10 and 11. The Weeping Chasm falls (lip `(842, 1460)` 452 m, a ~48 m wide cascade → plunge pool `(906, 1470)` 250 m, a 200 m drop) pour across the ledge's causeway, 54 m above it. Lantern checkpoint `(990, 1458)`. The ledge is cut into the Pinch wall: rock rises from its inner (south) edge to about 433 m, so the walker has a cliff on the left (11) and the top tier is out of sight below it. |
| Watchtower and bridge | tower rock `(905, 1510)` | 400 m | Gate passage through the tower; arched bridge east over the cleft to `(950, 1528)` (12). |
| Chasm Ascent | one straight stair from `(958, 1533)` to `(982, 1660)` up the crag's snowy west shoulder | 400 → 497 m (about 37°) | Walkthrough 12. Chain rails both sides. **No switchbacks anywhere on the way to the Citadel**, and none of it shows in 00b. |
| West Chasm and Chasm Bridge | chasm between the crag's west shoulder and the Citadel shelf, floor about 320 m; iron truss bridge from the Chasm Head landing `(988, 1664)` to `(1031, 1628)` | bridge 497 m, 47 m long | Walkthrough 13: the bridge lands at the main gate stair, a 9 m wide flight up to the gate between two turrets at 505 m. |
| Sunken Mirror (L5) | ellipse centre `(1060, 265)`, radii 440 × 195 m, plus a south bay at `(1190, 60)` | water 45 m | Sea-stack `(1150, 335)` to 112 m. Steep wooded banks north and west; low shingle and peat to the south and east (concept 09). |
| Lakehead Bluff (P5) | `(1365, 545)` | 70 m | Low flat heather headland with a cliff to the lake (09). Kept low so concept 06 sees the lake over it. |
| Basalt ribs (L3) | `(1690, 775)`, 300 × 90 m | slabs to 66 m | Right of the moor path, as in concept 06; their tops reach the 06 viewer's eye level. |
| Moor Knoll | `(1865, 840)` | ~173 m | The rise the moor path comes over (walkthrough 03 is taken from it). The moor below it falls to 50–55 m towards the lake and is flat and boggy there. |
| East Chasm far rim | strip `x` 1125–1480, `y` 840–1560, east of the village | 205 → 430 m | The forested shelf 00b looks across the chasm to. It ends at `x` ≈ 1480: east of that the moor rises gently north (120 m at `y` 850, 175 m at `y` 1000) to the East Ridge, so 01 and 02 see open moor and hills there, not a mesa with a 150 m cliff. |
| Twin peaks (L1, Cloven Tooth) | `(600, 2760)` and `(770, 2800)`, beyond the north edge | 1560 and 1510 m | Seen over the Citadel in concept 01. |
| The Warden | `(519, −1406)`, beyond the south-west edge | 1350 m | The great horn in concept 05. Its west ridge runs on through peaks of 840–1250 m to `(−3000, −2900)`, the jagged line right of the horn; the Warden's Shoulder `(1300, −2450)`, about 1950 m, is the dark massif left of it. |
| South Wood | ridge from `(−200, −650)` to `(2100, −560)` | 270–370 m | Forested hills beyond the south fens (05 middle distance, 06 far hills). |
| Far ranges | 3.5–24 km from the map centre, all round | up to 2600 m north, 2000–2300 m east, 1500–1700 m south, 650–800 m west and south-west | Mountains on every horizon (`far_ranges` in `concept_world.py`). Kept low in the west and south-west, where concept 06 sees rolling hills. |
| Long Water | vista lake centred `(−1150, −1150)`, 1.1 km long, pointing away from the Citadel | 58 m | The lake in the valley right of centre in concept 05, 3–4 km from the balcony, under the Warden's west ridge. |

**Water.** High Glacial Tarn `(805, 1712)` at 612 m → Upper Gorge Cascade down to the Weeping Chasm lip (452 m) → the falls into the gorge-head bowl (250 m) → east along the slot → south down the East Chasm (240 → 140 m) under the village's east rim → under the town bridge `(1010, 815)` → under the viaduct `(955, 710)` at 124 m → the Sunken Mirror at `(1030, 380)`. The Western Boreal Tributary comes down its own gorge from `(690, 1010)` and joins right under the viaduct at `(952, 716)`; its gorge runs straight back north-north-west from there, so concept 03 looks up it through the viaduct's arches. The Eastern Braid and the Peat Fens Outflow are gone.

**What the paintings cannot all have at once.** The paintings do not share one geometry, so the world is a compromise, fitted to within about 20–60 px per painting:
- The twin peaks are huge and near in 01 (35° above the horizon) but small and far in 09. 01 wins, so in 09 the mountains behind the lake stand taller than painted, and the Citadel shows in the distance where 09 has none.
- 03 needs cliffs about 250 m high either side of the gate, and in 06 the same cliffs show about 2° higher than the painted hills.
- 05 wants mountains 7–16° above the horizon from the balcony (the Warden, its west ridge, the Shoulder). Seen from the lower Moor Knoll, the same mountains stand 12–25° high in concept 06, where the painting has low hills under cloud. 05 wins; in 06 they read as peaks going into the cloud.
- 05 has deep forested valleys all round; the world has the lake basin and the moors south of the village, so part of 05's middle distance is open low ground (hidden by the arch and the balcony in the painting's own framing).

## 3. Spatial Master Coordinate Table (Landmarks, Hydrology & Build Pads)

> Superseded where it differs from section 2A (6 December 2026). Kept for the history of Gates 1–2.

All coordinates correspond directly to [`BIOME_MAP_SCHEMATIC.svg`](BIOME_MAP_SCHEMATIC.svg) and [`ConceptArt/00_Biome1_World_Map.jpg`](ConceptArt/Walkthrough/00a_World_Map_Illustrated.jpg).

### A. Reserved Architectural Build Pads (Zero Structures in Gaea Terrain Pass)
| ID | Name | Center `(X, Y)` m | Gaea UV `(U, V)` | Elevation `Z` | Flat Footprint & Slope | Role in Gameplay |
|---|---|---|---|---|---|---|
| **P1** | **The Highland Citadel (Crown Spire)** | `(1060, 1620)` | `(0.53, 0.81)` | `~780 m` | `140 m × 90 m` plateau (`< 5°`), isolated by a `40 m` chasm on its south/west side | Summit Fortress, Upper Terrace overlook, **Throne Room Safe Hub**, Boss/Summit encounter |
| **P2** | **Canyon Pinch (Waycastle)** | `(950, 1340)` | `(0.48, 0.67)` | `~420 m` | `22 m`-wide bench squeezed between `80 m` vertical cliffs beside waterfall | Upper Checkpoint Watchtower, iron-arch gorge bridge, high-risk vertical choke point |
| **P3** | **Moraine Amphitheater (Base Village)** | `(920, 1020)` | `(0.46, 0.51)` | `~185–235 m` (avg `210 m`) | 3 stepped south-facing glacial benches (`80–120 m` deep each, `< 8°` slope), ~`320 m` wide | **Hostile/corrupted Gothic combat district** + **1 small Bonfire Safe Outpost** (`~205 m`, east-central bench) |
| **P4** | **Valley Mouth (Outer Gate)** | `(940, 740)` | `(0.47, 0.37)` | `~140 m` | `60 m × 40 m` road pinch & gorge bridge abutment over the valley river | **Outer Gate (Option A — Locked)**: twin-turret Gothic-industrial gate sealing village from wilderness |
| **P5** | **Lakehead Bluff** | `(1140, 520)` | `(0.57, 0.26)` | `~95 m` | `250 m × 180 m` headland (`6°–10°` slope down to shingle beach) | Reserved empty headland for future cathedral ruin / lakeside harbor dungeon expansion |

### B. Five Natural Landmarks ("Weenies")
| ID | Landmark | Center `(X, Y)` m | Gaea UV `(U, V)` | Elevation `Z` | Visual Signature & Navigation Function |
|---|---|---|---|---|---|
| **L1** | **The Cloven Tooth** | `(980, 1880)` | `(0.49, 0.94)` | `1,080 m` | Twin-pronged jagged black basalt peak visible from ~80% of the map; central notch acts as a natural due-North compass framing the Citadel |
| **L2** | **The Weeping Chasm** | `(910, 1400)` | `(0.46, 0.70)` | `510 → 420 m` | `90 m` segmented waterfall plunging into a misty plunge pool right beside Canyon Pinch; spray plume + roar pull players uphill |
| **L3** | **Giant's Causeway Ribs** | `(1640, 1140)` | `(0.82, 0.57)` | `260–340 m` | Diagonal spine of tilted hexagonal basalt columns bursting through eastern moor grass; natural ramp & scouting ridge |
| **L4** | **The Bleached Grove** | `(320, 1000)` | `(0.16, 0.50)` | `220–260 m` | `120 m` circular clearing of ancient lightning-killed white pines standing starkly against dark green spruce; eerie encounter/puzzle site |
| **L5** | **The Sunken Mirror** | `(1240, 260)` | `(0.62, 0.13)` | `45 m` water / `110 m` stack | Mirror-still dark obsidian glacial lake with a single jagged basalt sea-stack island reflecting the northern massif |

### C. Hydrology Spine
1. **High Glacial Tarn:** `(800, 1620)`, `~680 m` elevation — fed by northern cirque snowpack.
2. **Upper Gorge Cascade & Weeping Chasm:** `(800, 1620) → (910, 1400) → (950, 1280)` — drops from `680 m` through the `90 m` waterfall into the canyon floor.
3. **Valley Artery & Braided River:** Curves around the eastern base of the Moraine Amphitheater `(1110, 1020)`, passes under the Outer Gate viaduct at `(990, 740)`, east of the gate pad (`~125 m` riverbed), and braids across dark gravel bars `(860, 460)` into the lake.
4. **Western Boreal Tributary:** Drains NW ravines `(240, 1680) → (480, 740) → (760, 340)` into the western bay of Sunken Mirror.
5. **Sunken Mirror Glacial Lake:** Spans `X ∈ [680, 1580], Y ∈ [40, 440]` at a constant `~45 m` water surface elevation (`WaterBodyLake`).
6. **Southeast Peat Fens Outflow:** Drains from `(1560, 220)` across `X ∈ [1560, 2000], Y ∈ [0, 420]` (`0–40 m` elevation) into stagnant marsh pools and ground fog.

---

## 4. The Six Sub-Biomes & Procedural Rules

Drive both the **UE5 Landscape Auto-Material** and **PCG Biome Graphs** mathematically via Elevation, Slope, World Normal, and Gaea Masks.

> **Rescaled 21 December 2026 to `HighCitadel_Biome1`** (heights measured from `HighCitadel.r16`; the legacy values are in brackets). The spatial zones are still in the design grid (walkthrough `x = X − 1000`, `y = Y − 1000`). Step 2 redraws them from this map's layout when it recomputes the biome masks ([Specs/STEP2_LANDSCAPE_MATERIAL.md](Specs/STEP2_LANDSCAPE_MATERIAL.md)).

| # | Sub-Biome | Spatial Zone | Elevation | Slope | Soil & Rock | Vegetation & Clutter | Physical Material (`AUDIO.md`) | Gameplay & Gathering Role |
|---|---|---|---|---|---|---|---|---|
| **1** | **High Alpine Massif** | North (`Y > 1420`) | `~250–900 m` (`580–1,100 m`) | `35°–85°` cliffs; `32°–38°` scree | Dark fractured slate, black basalt, frost gravel, wind-packed snow | Zero trees above the treeline, `~250–280 m` (`580 m`); crustose lichen, frozen tussock grass in lee cracks | `PM_Rock`, `PM_Snow`, `PM_Gravel` | Vertical drop hazards, sniper/elite perches, rare alpine ore & reagents |
| **2** | **Sub-Alpine Gorge & Boreal Forest** | NW & SW (`X < 740`, `Y ∈ [260, 1650]`) + Gorge flanks | `~90–280 m` (`300–580 m`) | Steep V-ravines & rocky benches | Acidic dark topsoil, wet shale, mossy boulders, shadow snow | Wind-twisted Scots pine, tall Norway spruce, deadfall logs, dense bracken fern | `PM_Dirt`, `PM_Mud`, `PM_Rock`, `PM_Snow` | Tight ambush sightlines, timber/resin harvesting, Stone Golem / heavy melee pockets |
| **3** | **Sheltered Glacial Valley** | Center (`X ∈ [640, 1260]`, `Y ∈ [680, 1260]`) | `~110–220 m`; gate and village 136–202 m (`120–300 m`) | Rolling moraine hills & stepped shelves (`0°–15°`) | Dark loam, alluvial cobbles, frost-heaved mud ruts | Silver birch stands, dark fir clusters, dry sedge, mossy boulders | `PM_Cobble`, `PM_Mud`, `PM_Dirt`, `PM_Snow` | Houses the **Hostile Base Village** & **Outer Gate**; readable street & courtyard combat |
| **4** | **Windswept Highland Grasslands** | East (`X > 1220`, `Y ∈ [440, 1600]`) | `~70–250 m`; the moor trail of views 02–03 at 90–125 m (`150–350 m`) | Undulating swells + exposed basalt ribs | Peaty turf, thin stony soil, wind-eroded dirt banks | Knee-high golden-brown moor grass, muted crimson heather, gorse, solitary hawthorns | `PM_Grass`, `PM_Dirt`, `PM_Rock` | Long rifle sightlines, flanking routes, ruined boundary arches, road east to future biomes |
| **5** | **Glacial Lake & River Basin** | South-Central (`X ∈ [540, 1600]`, `Y < 580`) | `~45–140 m`; loch shore 62 m, river valley of views 04–06 104–136 m (`40–120 m`) | Flat floodplains, shingle beaches, undercut banks | Smooth dark river cobbles, wet black silt, driftwood | Weeping willows, alder thickets, reed beds, submerged mossy rocks | `PM_Water`, `PM_Gravel`, `PM_Mud` | Natural navigation highway, Lakehead Bluff vista, hidden sea-stack shrine |
| **6** | **Lowland Peat Fens** | Southeast (`X > 1540`, `Y < 460`) | `~50–100 m` (`0–40 m`) | Dead-flat sink basin with raised dry hummocks | Saturated black peat, stagnant tea-colored pools, chalky marl | Bleached dead snags, bog myrtle, sphagnum moss mats, tall cattails | `PM_Mud`, `PM_Water`, `PM_Grass` | Oppressive ground fog, restricted dry-hummock footing, rare crafting/alchemy reagents |

### Mandatory Transition & PCG Rules
1. **Ecotone Width (`40–60 m`):** Never hard-cut between biomes. Across every biome boundary, reduce tree height/density linearly over `40–60 m`, mixing standing dead timber and tall bracken before opening into heather/moorland.
2. **Slope Cliff Override (`> 38°`):** Universal tri-planar dark fractured basalt/slate material replaces soil/grass above `38°`. Mask slopes `> 45°` with `6–8` all-sided **Nanite hero cliff assemblies** (`15–30 m` tall).
3. **World-Normal Snow & Moss:**
   - Heavy snow accumulates where `Altitude > ~240 m` AND `WorldAlignedNormal.Z > 0.65`. Patchy snow from `~130–160 m`, modulated by the sheltered-drift mask, reaches down to `~100 m` in the river valley of views 04–06. (Legacy: `> 450 m`, drifts down to `~200 m` in the village.)
   - Damp moss accumulates where `Altitude < ~240 m` AND `Normal.Y > 0.2` (north-facing shade) OR high flow wetness. (Legacy: `< 450 m`.)
4. **PCG 3-Pass Hierarchy:**
   - *Pass 1 (Macro):* Trees (`slope < 32°`, distance self-pruning, none above the `~250–280 m` treeline; the few firs on the citadel terrace are placed by hand). Tree meshes per [Specs/STEP3_ORGANIC_PALETTE.md](Specs/STEP3_ORGANIC_PALETTE.md).
   - *Pass 2 (Meso):* Deadfall logs, mossy boulders, undercut bank debris driven by `M_HC_Flow_Wetness` and `M_HC_Wear_Scree`.
   - *Pass 3 (Micro):* Bracken ferns, crimson heather, tussock grass, river pebbles filtered by canopy shade & moisture (WPO wind disabled beyond `60–80 m`).
   - *Exclusion Layer:* Dedicated `PCG_BuildPad_Exclusion` splines matching `M_HC_BuildPads.png` keep all 5 pads clean on toggle.

---

## 5. Sightline Validation Matrix

> Since 6 December 2026 the eight concept cameras in section 2A are the views to check after every terrain change. The table below is the Gate 2 matrix, for the old layout.

Verify these camera sightlines after every terrain change (Gate 2 greybox, Gate 3 terrain), with the greybox in place. The Gate 2 results and camera changes follow the table.

| Camera Vantage | Must Clearly See |
|---|---|
| **Outer Highlands Trail (`1450, 700`)** | Cloven Tooth + Crown Spire silhouette to the NNW, Giant's Causeway Ribs to the NE, Sunken Mirror sea-stack to the SW, Valley Mouth choke point to the W. |
| **Approach to Outer Gate (`940, 620`)** | Braided river entering the gorge, tight flanking cliffs of Valley Mouth, rising tiered benches of Moraine Amphitheater behind, Crown Spire towering above. |
| **Moraine Village Lower Bench (`920, 920`)** | Stepped upward terraces leading north, Weeping Chasm mist plume above, Crown Spire directly framed below the Cloven Tooth notch (matches `01_Establishing_Valley_And_CrownSpire.jpg`). |
| **Canyon Pinch Switchback (`930, 1340`)** | 90 m Weeping Chasm plunging into fog on the left, vertiginous drop back down toward the village roofs, sheer Crown Spire cliff ahead. |
| **Crown Spire Upper Terrace (`1060, 1580`)** | Unobstructed 270° aerial view over Moraine Village, Outer Gate gorge, Boreal Forest + Bleached Grove to the SW, Basalt Ribs to the E, and Sunken Mirror Lake to the S (matches `05_CrownSpire_Upper_Terrace.jpg`). |

**Gate 2 check with the greybox in place (5 December 2026).** Each target counts as seen if a ray from 1.7 m above the floor (deck or ground) is clear, ends within 3 m of the target, or first hits the target building. Every target below passes. The `G2_Sightline` cameras in `L_HC_Phase3A_Test` stand at these points. Changes from the table above:

| Camera (design m) | Change | Seen |
|---|---|---|
| Outer Highlands Trail `(1450, 700)` | None | Citadel south tower and keep, both Cloven Tooth peaks, sea-stack, SW end of the basalt ribs (the ribs ray only just clears the slope) |
| Outer Gate approach `(940, 620)` | None | Both gate turrets, Citadel south tower. The village stays hidden behind the gate, as intended |
| Moraine lower terrace, south edge `(920, 875)` | Moved 45 m south from `(920, 920)` to the terrace edge. The Weeping Chasm target is the spray above the lip (525 m), not the lip itself. The notch is checked as its two peaks: the ground in the notch is hidden by a few metres, but both peaks show, so the notch reads in silhouette | Terrace 2 and 3 roofs, spray above the falls, Citadel south tower, both Cloven Tooth peaks |
| Canyon Pinch bridge `(915, 1362)` | Moved onto the bridge deck. From 30 m below the falls the lip shelf is hidden behind the top edge of the drop, so the targets are the falls face and the spray plume (540 m) | Falls face up to 500 m, spray plume, plunge pool, Citadel south tower |
| Canyon Pinch ledge, looking back `(892, 1298)` | New. The bridge sits too low to see the village: the gorge bank hides the roofs by under 1.5 m. The view down to the roofs is from the outer edge of the ledge, 65 m before the bridge | Terrace 3 roofs |
| Crown balcony `(993, 1568)` | Moved from the pad edge `(1060, 1580)` to a balcony at the south parapet, 1 m below the terrace. From the terrace the rim hides the valley. The grove is checked at its tree tops (25 m) | Terrace 1 and 2 roofs, gate turret, Bleached Grove tree tops, Sunken Mirror centre and sea-stack, basalt ribs |

---

## 6. Progression Architecture, Safe Zones & Loop-Back Shortcuts (Locked)

> The progression order and the zone roles still hold. Heights and places changed with the concept-match layout (section 2A): the Citadel stands at 530 m, not 780 m; the village has eight terraces, not three; the Bonfire Outpost is on Terrace 4 astride the Grand Stair; the Canyon Pinch is a ledge round the gorge head under the falls, with the watchtower on a rock pinnacle and its bridge to the north ledge. The Gate 2 cable-cage line and winch positions below belong to the old layout and have to be placed again.

### Escalating South-to-North Progression Flow
```text
[1. OUTER WILDERNESS (S / SW / E / SE)]  — Open exploration, gathering, hidden ruins, border to Biome 2
                 │
                 ▼  (Muddy carriage road funnels into gorge)
[2. OUTER GATE — Valley Mouth (~140 m)]  — Heavy fortified choke point sealing the valley (Option A)
                 │  ↳ Shortcut: Hidden frozen river drainage culvert flanks behind the portcullis
                 ▼
[3. BASE VILLAGE — Moraine Amphitheater (~210 m)] — HOSTILE/CORRUPTED 19th-c. Gothic combat district (3 terraces)
                 │  ↳ Contains: SMALL BONFIRE SAFE OUTPOST (1–2 NPCs, checkpoint brazier, barred gate)
                 ▼
[4. CANYON PINCH (~420 m)] — Cliff switchback, 90 m Weeping Chasm waterfall, fortified watchtower bridge
                 │  ↳ Contains: LANTERN CHECKPOINT (no NPCs), past the bridge fight
                 │  ↳ Shortcut: Cliff winch cage from the gorge-wall top skips the switchback ambush below the Spire Foot shelf
                 ▼
[5. THE HIGHLAND CITADEL — Crown Spire (~780 m)] — Summit fortress, Upper Terrace, Summit Encounter
                 │  ↳ Interior: THRONE ROOM SAFE HUB (Ward 13 style — full NPCs, crafting, upgrades, fast travel)
                 │    Its own map, Hub_ThroneHall, behind the portal door at the end of the cloister
                 │  ↳ Master Loop-Back Shortcut: Counterweighted Iron Cable Cage (one span) ↔ Moraine Village Upper Terrace
```

### Detailed Zone Specifications

#### 1. Outer Gate — Valley Mouth (`~140 m`, Pad P4)
- **Visual Reference:** [`ConceptArt/03_Outer_Gate_And_Gorge.jpg`](ConceptArt/Walkthrough/06_Outer_Gate_And_Gorge.jpg)
- **Function:** Hard boundary separating the open southern/eastern wilderness from the fortified valley. Features a twin-turret dark stone Gothic-industrial gatehouse, recessed pointed arch with iron portcullis and external winch gear, arched stone viaduct spanning the icy river gorge, wooden cheval-de-frise barricades, and warm gas lanterns on stone bollards.
- **Gameplay:** Rifle-armed corrupted sentries hold the viaduct and gate turrets. Players can fight straight through the barricades or discover the **frozen river drainage culvert** beneath the east viaduct pier to flank inside and crank the portcullis winch open permanently.

#### 2. Hostile Base Village — Moraine Amphitheater (`~210 m`, Pad P3)
- **Visual References:** [`ConceptArt/01_Establishing_Valley_And_CrownSpire.jpg`](ConceptArt/Walkthrough/00b_Establishing_Overview_Valley_And_Citadel.jpg), [`ConceptArt/02_Village_Square_CombatDistrict.jpg`](ConceptArt/Walkthrough/08_Village_Square_CombatDistrict.jpg), [`ConceptArt/08_Village_Safe_Outpost_Refuge.jpg`](ConceptArt/Walkthrough/10_Village_Bonfire_SafeOutpost.jpg)
- **Architecture Pipeline (as built, realism Step 4):** its own kit, `SourceArt/Biome1_HighlandCitadel/Architecture/highland_kit.py`: dark rubble, jettied oak frames, wet slate, snow-capped gables, brick chimneys and warm street lamps across the stepped terraces. The city district's `SourceArt/Houses/` are not reused.
- **Combat District Role:** This is a **hostile, corrupted Souls/Bloodborne district**—not a safe town. Tight snow-slush cobblestone lanes, stepped stone stairways between terraces, arched street overpasses, patrolling infected militia/hunters, ambush rooftops, and locked shortcut gates connecting Terrace 1 ↔ Terrace 2 ↔ Terrace 3.
- **Small Bonfire Safe Outpost (`~205 m`, tucked on Terrace 2 east side):**
  - A cramped, defensible vaulted stone courtyard behind a heavy wrought-iron gate.
  - Anchored by a roaring ornate **iron fire brazier** (checkpoint / respawn / fast-travel link once discovered).
  - Houses **1–2 weary frontier NPCs** (e.g., a lantern-keeper scout / emergency ammo & consumable peddler) — **intentionally NOT a full crafting or upgrade hub**, creating strong tension and motivation to push up to the Citadel.

#### 3. Canyon Pinch & Weeping Chasm (`~420 m`, Pad P2)
- **Visual Reference:** [`ConceptArt/04_Canyon_Pinch_And_WeepingChasm.jpg`](ConceptArt/Walkthrough/13_Canyon_Pinch_And_WeepingChasm.jpg)
- **Function:** High-tension vertical gauntlet climbing out of the village along a narrow wet-cobblestone cliff switchback bordered by broken wrought-iron fencing. The `90 m` Weeping Chasm waterfall roars directly beside the path, drenching the stone and filling the chasm with mist.
- **Gameplay:** Ends at a `22 m`-wide fortified stone-and-iron arch bridge and watchtower guarding the upper ascent (ideal placement for a heavy-poise elite such as a **Stone Golem** from `AI.md` or rifle crossfire). Unlocking the **cliff winch cage** above the watchtower creates a permanent bypass past the switchback ambush. A **hidden grotto behind the waterfall plunge pool** holds a secret crafting tome / weapon mod blueprint.
- **Layout (Gate 2 decisions, 5 December 2026):** The climb from the village arrives on a ledge inside the gorge and crosses to the pad on a low stone bridge about 30 m below the falls, with the water only about 5 m under the deck. That is accepted: the bridge is about spray, noise and close water, and the big drop belongs to the ledge before it. A **lantern checkpoint** (no NPCs, room for a full party to respawn) stands on the pad past the bridge fight and the watchtower. The way on leaves through a gate at the south end of the pad and a causeway round the foot of the east gorge wall. The **cliff winch** is a slanted cage on the gorge wall, from a platform on the wall top (reached from the Spire Foot shelf) down to the pad's north-east corner.

#### 4. The Highland Citadel & Throne Room Safe Hub (`~780 m`, Pad P1)
- **Visual References:** [`ConceptArt/05_CrownSpire_Upper_Terrace.jpg`](ConceptArt/Walkthrough/19_Citadel_Upper_Terrace_Overlook.jpg), [`ConceptArt/07_Citadel_ThroneRoom_SafeHub.jpg`](ConceptArt/Walkthrough/21_Citadel_ThroneRoom_SafeHub.jpg)
- **Architecture Pipeline (as built, realism Step 4):** its own kit, `SourceArt/Biome1_HighlandCitadel/Architecture/gothic_kit.py`: dark weathered masonry, pointed ribbed vaults, tracery, crocketed spires and flying buttresses at the foot of the Crown Spire rock. The city district's `SourceArt/Cathedral/` is not reused.
- **Approach (Gate 2 decision, revised 5 December 2026 to match concept 01):** The climb arrives at the **front**. Switchbacks take the east shoulder up to about 696 m. From there an arched viaduct swings round the foot of the south face and crosses the deep cleft east of the Crown. A stair built on buttresses against the sheer south face then climbs in two flights, under the cathedral front, to a forecourt between the two south towers, facing the main portal. The valley opens below the whole way up, so the arrival is the great door, not a hidden view. The quiet south-west balcony (concept 05) stays the overlook. The Citadel fast-travel point is in the courtyard east of the nave. The earlier plan, a north-east back gate, was dropped because it gave the cathedral front no approach.
- **Upper Terrace (`~780 m`, South/West Rim):** Quiet, snow-covered Gothic cloister overlook with ruined pointed arches, ornate wrought-iron railings, a solitary warm gas lamp, and a breathtaking vista down over the entire `2 km × 2 km` world. Ideal for story beat dialogues, vista rewards, and resting between expeditions.
- **The Throne Room — Primary Safe Hub (*Ward 13* Model):**
  - **Its own map (decided 24 December 2026):** the hall is a small, fast-loading map, `/Game/Maps/Hub_ThroneHall`, entered through the grand portal door at the end of the cloister (view 20). Players start there and fast-travel from it, without loading Biome 1. **Built on 25 December 2026** ([STEP4_ARCHITECTURE.md](Specs/STEP4_ARCHITECTURE.md#the-hub-map)): five vaulted bays and an apse, about 16 × 21 m to walk in, the player start inside the door, the travel stone (a stone rose in the floor) 4 m further. The great door leads to the cloister and back; the stone is only a marker so far.
  - **Geometry:** Grand **rectangular** vaulted dark basalt Gothic nave with tall leaded lancet windows overlooking swirling mountain clouds and snow-dusted peaks, and a weathered stone-and-iron high-backed throne on a stepped dais at the north end.
  - **Hub Facilities:** Converted into a warm, heavily equipped hunter headquarters powered by a central roaring stone hearth and ornate iron gas candelabras. As built: gunsmith, forge, anvil and grindstone on the left, war table, map cabinet and alchemy on the right, weapon racks, armour, chests and books in the aisles. No NPCs yet:
    - **Gunsmith & Weaponsmith Bench:** Weapon upgrades, period firearm crafting, Barrel/Sight/Magazine mod installation (`CRAFTING.md`).
    - **Alchemical / Tradeskill Workbench:** Item experimentation & hidden recipe discovery (*Anarchy Online* style).
    - **Cartographic War Table:** Fast travel to unlocked bonfire outposts (and future Biomes 2, 3, etc.) + co-op host expedition staging (`MULTIPLAYER.md`).
    - **Full NPC Roster:** Gunsmith, scholar/lore-keeper, armor/gear quartermaster, trait reset attendant (`PROGRESSION.md`).
- **Master Loop-Back Shortcut (changed at Gate 2, 5 December 2026):** Once the player reaches the Citadel courtyard, they unlock a **19th-century counterweighted iron cable cage** that runs in one span from a headframe on the Crown's south rim down to the north-east corner of the Moraine Village upper terrace (near the Bonfire Outpost), turning the entire vertical mountain into a tight interconnected loop. It replaces the vertical-shaft lift, which can't work because the Citadel and the upper terrace are about 420 m apart horizontally. The cable is about 690 m long and stays above the ground the whole way; the iron cage swinging over the gorge in the fog is meant to be seen from the whole village.

---

## 7. Visual Direction, PBR Rules & UE5.8 Lumen Lighting

### Color & Albedo Budget (`70 / 25 / 5`)
- **70% Dominant:** Cold slate greys, wet charcoal basalt, desaturated dark pine needles, overcast steel-blue sky.
  - **Hard PBR Clamps:** Dark wet rock albedo `>= 0.04–0.08` sRGB (never pure black); snow albedo `<= 0.72–0.80` sRGB (never pure white, preventing Lumen GI blowout).
- **25% Secondary:** Peat umber, dead autumn bracken, olive-ochre moor grass, weathered lichen pale-green.
- **5% Accents:**
  - *Natural:* Iron-oxide rust streaks in cliff seams, muted crimson heather, pale silver birch bark.
  - *Man-Made:* Flickering warm amber gas streetlamps (`2200K–2700K`), braziers, forge embers, and warm Throne Room hearthlight—creating immediate visual readability between human refuges and cold wilderness.

### Overcast Maritime Lighting & 3-Layer Fog (UE5.8 Lumen)
- **Sky & Sun:** Real-time capture `SkyLight` + low-angle weak `DirectionalLight` (`18°–25°` elevation) raking across basalt cliff strata. The sky is an authored dome (graded sky-only HDRI with paint-over, flagged *Is Sky*), not `VolumetricCloud` (decided 21 December 2026, realism rule 3). Breaks in the cloud are painted into the dome. Full rig: [Specs/STEP1_LIGHTING_RIG.md](Specs/STEP1_LIGHTING_RIG.md).
- **Roughness Contrast:** Under diffused overcast skies, roughness sells realism: wet basalt, snow-slush, cobbles, and riverbanks at `0.15–0.30` roughness vs. dry moss, pine bark, and sedge grass at `0.75–0.92`.
- **3-Layer Fog:**
  1. *Local Ground Mist:* Tightly bounded `ExponentialHeightFog` / local volumetric fog actors in the Weeping Chasm gorge, Sunken Mirror lake surface, and Lowland Peat Fens.
  2. *Mid-Ground Haze:* Desaturates silhouettes past `~300 m` so valley gables separate cleanly from the black cliffs behind them.
  3. *Far-Field Aerial Perspective:* Cool slate-blue scattering blending the `2 km` playable rim seamlessly into the `8 km` vista skirt.

---

## 8. Visual Reference Directory (`ConceptArt/`)

| # | Filename | Covers | Reference Type |
|---|---|---|---|
| `00` | [`00_Biome1_World_Map.jpg`](ConceptArt/Walkthrough/00a_World_Map_Illustrated.jpg) | Full `2 km × 2 km` topography & hydrology | Illustrated expedition map |
| `01` | [`01_Establishing_Valley_And_CrownSpire.jpg`](ConceptArt/Walkthrough/00b_Establishing_Overview_Valley_And_Citadel.jpg) | Moraine Village + Highland Citadel + Cloven Tooth | Key silhouette & scale shot |
| `02` | [`02_Village_Square_CombatDistrict.jpg`](ConceptArt/Walkthrough/08_Village_Square_CombatDistrict.jpg) | Hostile Moraine Amphitheater village streets | Street architecture & mood |
| `03` | [`03_Outer_Gate_And_Gorge.jpg`](ConceptArt/Walkthrough/06_Outer_Gate_And_Gorge.jpg) | Valley Mouth Outer Gate (`~140 m`) & river viaduct | Choke-point gate design |
| `04` | [`04_Canyon_Pinch_And_WeepingChasm.jpg`](ConceptArt/Walkthrough/13_Canyon_Pinch_And_WeepingChasm.jpg) | Canyon Pinch (`~420 m`) + 90 m waterfall + bridge | Cliff traversal & VFX target |
| `05` | [`05_CrownSpire_Upper_Terrace.jpg`](ConceptArt/Walkthrough/19_Citadel_Upper_Terrace_Overlook.jpg) | Highland Citadel Upper Terrace (`~780 m`) | Summit exterior & vista |
| `06` | [`06_Outer_Wilderness_Highlands_And_Fens.jpg`](ConceptArt/Walkthrough/03_Outer_Wilderness_Highlands_Trail.jpg) | Highlands, Basalt Ribs, Boreal edge, Bleached Grove | Multi-biome PCG target |
| `07` | [`07_Citadel_ThroneRoom_SafeHub.jpg`](ConceptArt/Walkthrough/21_Citadel_ThroneRoom_SafeHub.jpg) | Highland Citadel Throne Room (Ward 13 Safe Hub) | Primary safe hub interior |
| `08` | [`08_Village_Safe_Outpost_Refuge.jpg`](ConceptArt/Walkthrough/10_Village_Bonfire_SafeOutpost.jpg) | Moraine Village small Bonfire Safe Outpost | Checkpoint refuge & contrast |
| `09` | [`09_GlacialLake_And_PeatFens_Natural.jpg`](ConceptArt/Walkthrough/01_Start_GlacialLake_And_PeatFens.jpg) | Sunken Mirror, Lakehead Bluff, Peat Fens (zero buildings) | Pure Gaea & Water Plugin target |
| `Map` | [`BIOME_MAP_SCHEMATIC.svg`](BIOME_MAP_SCHEMATIC.svg) | Exact `2000 m × 2000 m` gridded schematic | Coordinate blueprint for the implementer |

### Continuous Walkable Sequence (`ConceptArt/Walkthrough/`)
For uninterrupted South → North visual traversal open [`ConceptArt/Walkthrough/`](ConceptArt/Walkthrough/) and step straight through all **21 continuous frames (`01` → `21`)**:
- **`01` → `02` → `03` → `04` → `05` → `06`:** Sunken Mirror shoreline (`01`) → Climbing Lakehead Bluff (`02`) → Outer Highlands ridge (`03`) → Descending off moors into snowy pine & river valley (`04`) → Snowy gorge river approach (`05`) → Outer Gate & Viaduct (`06`)
- **`06` → `07` → `08` → `09` → `10`:** Stepping through Outer Gate portcullis into Terrace 1 (`07`) → Village Square (`08`) → Past forge toward covered arch & Bonfire gate (`09`) → Inside Bonfire Safe Outpost (`10`)
- **`10` → `11` → `12` → `13` → `14` → `15`:** Stepping under the covered street arch up Upper Village Terraces (`11`) → Terrace 3 exit onto cliff path (`12`) → Canyon Pinch ledge & Weeping Chasm (`13`) → Past waterfall spray to enlarged watchtower gate & bridge (`14`) → Off far end of bridge onto alpine snow stairs (`15`)
- **`15` → `16` → `17` → `18` → `19` → `20` → `21`:** Cresting top of chained alpine stairs revealing 40 m chasm & girder bridge (`16`) → Crossing chasm girder bridge to Citadel main gate & cloister (`17`) → Stepping through main gate arch showing cloister steps branching right (`18`) → Upper Terrace overlook (`19`) → Vaulted cloister gallery to the Throne Room portal (`20`), the door to the hub map → Throne Room Safe Hub (`21`, its own map `Hub_ThroneHall`)
