# Highland Citadel handoff

> **What this file is:** the build log for the AI that continues the work. What was built and measured, how to rebuild and re-check it, and the "paste into a fresh chat" block at the bottom. Work done before the gates existed is recorded under three checkpoints: the **draft terrain** (Python heightmap and masks), the **Unreal import checkpoint** and the **water and ground checkpoint**. Earlier documents called these checkpoints Phase 2, 3A and 3B; some file names still do (`L_HC_Phase3A_Test`, `Saved/HighlandPhase3A`, `Saved/HighlandPhase3B`, `Phase3B.cpp`). They are only names. Status and next steps are in [WORKFLOW.md](WORKFLOW.md); the numbers are in [WORLD_DESIGN_DOC.md](WORLD_DESIGN_DOC.md).

**Gate 2 greybox checkpoint, 5 December 2026.** The [Highland Citadel World Partition test map](../../../Content/Maps/Biome1_HighlandCitadel/L_HC_Phase3A_Test.umap) now has the stamped switchback routes and the Gate 2 greybox. The full climb from the gate to the Citadel courtyard walks in PIE, and every Section 5 sightline target passes with the greybox in place. Kevin's own walk, the timing and `stat unit` on the laptop are still open. Gate 3 has not started. The earlier checkpoints follow the Gate 2 section.

[Master plan](PLAN.md) · [Metric specifications and sightlines](WORLD_DESIGN_DOC.md) · [Map](BIOME_MAP_SCHEMATIC.svg) · [Terrain exports](../../../SourceArt/Biome1_HighlandCitadel/Terrain/) · [North-up shaded relief](../../../SourceArt/Biome1_HighlandCitadel/TerrainRelief.png)

## Concept-match rebuild (6 December 2026)

Kevin's rule: **the concept paintings are the plan for the landscape**, ahead of the world map and the earlier numbers. The terrain, water and greybox of `L_HC_Phase3A_Test` were rebuilt so that a camera standing where each painting is taken from sees the same cliffs, distances, bridges and silhouettes. The layout is in WORLD_DESIGN_DOC.md §2A. This replaces the Gate 2 terrain and greybox below: the `G2_` actors (214) were removed, and so were the Eastern Braid and Peat Fens Outflow water bodies. Both can be rebuilt from `Gate2/` and the water checkpoint scripts if ever wanted.

**Source.** Everything comes from two plain-Python files in [`SourceArt/Biome1_HighlandCitadel/Concept/`](../../../SourceArt/Biome1_HighlandCitadel/Concept/):
- `concept_world.py`: the terrain as one function `height(x, y)` covering the 2 km map, the vista skirt and the far ranges out to 24 km. It also holds every landmark as a named constant (tiers, Grand Stair, gate, ledges, falls, lake, stack, bluff, ribs, horns and ridges) and the eight concept cameras in `VIEWS`.
- `concept_layout.py`: the greybox boxes (houses, stairs, gatehouse, viaduct, bridges, watchtower, Citadel, outpost), markers and stairs.

**Tools in the same folder.**

| Tool | What it does |
|---|---|
| `preview.py` (Blender, about 40 s) | Renders the concept views beside their paintings into `Saved/HighlandConcept/compare/`. `blender -b --factory-startup --python preview.py -- 01 05 06 --n 1001 --res 560` |
| `raycast.py`, `sky.py` | What a concept camera sees at a painting pixel, and the terrain skyline per column. Use these to place a feature where the painting has it: `python raycast.py 06 0.6,0.36`, `python sky.py 05` |
| `ue/export_layout.py` | Writes `Saved/HighlandConcept/ue/layout.json` (boxes, markers, cameras, walk routes). Unreal's Python has no numpy, so the editor script reads this file. |
| `ue/bake.py` (Blender, about 3 min) | Writes `concept.r16`, the ten ground masks, `water.json`, `falls.json` and `SM_HC_VistaSkirt.fbx` (to 24 km) into `Saved/HighlandConcept/ue/`. |
| `ue/run_concept.ps1 -Mode build\|greybox\|capture\|verify` | Runs `ue/concept_editor.py` headless (close the editor first). **build** applies the heights, masks, water, falls sheet, skirt and greybox, then saves. **capture** renders the eight concept cameras. **verify** checks the Landscape against `concept.r16` byte for byte and walks three routes in PIE. |
| `ue/compare_ue.py` (Blender) | Crops the captures to the paintings' frame and writes `Saved/HighlandConcept/ue/compare/` and `sheet_ue.png`, `sheet_ue2.png`. |

Rebuild order: `export_layout.py` → `bake.py` → `run_concept.ps1 -Mode build` → `-Mode capture` → `compare_ue.py` → `-Mode verify`. Then compare `sheet_ue*.png` with the paintings.

## Gate 2 greybox (5 December 2026)

> Superseded by the concept-match rebuild above. The `G2_` greybox and the stamped routes are no longer in the map; the scripts still rebuild them.

Everything is generated from [`gate2_layout.py`](../../../SourceArt/Biome1_HighlandCitadel/Gate2/gate2_layout.py), the single source for route points, boxes, markers, sightlines and walks. Design decisions are in WORLD_DESIGN_DOC.md: a one-span cable cage, a lantern checkpoint at Canyon Pinch, the front approach to the Citadel (viaduct and cliff stair to the main portal), and the low Pinch bridge.

**Routes stamped into the terrain.** [`stamp_routes.py`](../../../SourceArt/Biome1_HighlandCitadel/Gate2/stamp_routes.py) writes `Terrain/T_HC_Heightmap_Gate2.png` and `Saved/HighlandGate2/gate2.r16`. The draft terrain's `T_HC_Heightmap.png` is unchanged. Paths are 5 m wide (3.5 m for the winch path) with 10 m flat landings, and banks are cut or filled at about 63°. Hairpins are split into two landings 8 m apart. 29,126 vertices changed, all inside x 730–1330, y 1140–1730, with at most 53.6 m of fill and 31.8 m of cut. The pad cores, the river bed with 14 m either side, and the tarn are unchanged, checked vertex for vertex.

| Route | From → to | Stamped length | Steepest 5 m along the path | Steepest ground across the path |
|---|---|---|---|---|
| A, village to Pinch | (858, 1166) 235 m → gorge ledge → bridge west end (890, 1362) 420 m | 486 m | 28.0° | 35.5° |
| Bridge and causeway | Bridge deck x 887–942 at y 1362 → pad → south gate (950, 1320) → causeway to (1037, 1330) | greybox decks | flat | — |
| B, Pinch to Crown | (1035, 1328) 420 m → switchbacks up the east side → viaduct head landing (1288.5, 1577.5) 696 m | 691 m | 29.7° | 34.4° |
| South viaduct and stair | Head → bend pier (1240, 1525) → across the cleft → corner buttress (1141, 1556) 710 m → flight 1 west to (1025, 1556) 766 m → flight 2 east → forecourt (1060, 1570) 780 m | 172 m of deck, 132 m of stair | deck 2.4–6.3°, flights 27.8° and 28.3° | — |
| W, winch access | Spire Foot shelf (1060, 1468) 542 m → winch top platform (988, 1376) 518 m | 127 m | 22.8° | 37.1° |

The cable cage stays at least 21.5 m above the ground (closest at (1042, 1181), by the lower station). The winch drops 98 m from its top platform to the pad's north-east corner.

**Greybox.** [`gate2_editor.py`](../../../SourceArt/Biome1_HighlandCitadel/Gate2/gate2_editor.py) writes `gate2.r16` into the Landscape edit layer and places 215 actors labelled `G2_` in the outliner folder `Gate2_Greybox`. They are also in the editor data layer `DL_HC_Gate2_Greybox`, so they can be hidden in one click. The greybox is made of engine cubes:

- **Valley Mouth:** gatehouse with a 6 m passage (x 937–943), twin 30 m turrets, and the viaduct over the river at (990, 732).
- **Village:** house rows along the streets of the three terraces. Two 30° stairs per riser (x 800 and x 1040), each with a 6 m top landing. The walled Bonfire Outpost and brazier on Terrace 2 east. The chapel with a 35 m tower. The cable cage lower station.
- **Canyon Pinch:** watchtower, south gate, bridge, causeway, both winch platforms.
- **Crown:** throne-room nave with the main portal in its south front, keep, south towers with spires to 860 m, terrace parapets (open where the stair arrives), south balcony, cable top station and headframe, and the cable. The portal is dressing: the nave is still a solid box.
- **Crown approach:** the south viaduct with its piers and bend pier, two stair flights on buttresses and piers, and the forecourt landing. All of it is always loaded, so it reads from the valley.

The Crown, the Pinch tower and the cable are always loaded, so they show from the valley at the 256 m loading range. The cable has no collision. Markers (post, label, target point) show the arrival point, the three fast-travel points (Bonfire Outpost, Pinch lantern, Citadel courtyard), the culvert and the shortcut ends. A `PlayerStart` is placed at the Outer Highlands Trail (1450, 700). The map had none.

**Checks** (all pass; results are in `Saved/HighlandGate2/`):

- **Terrain:** the reopened Landscape equals `gate2.r16` byte for byte. The pads, the water beds and everything outside the edit area equal the water and ground checkpoint dump. No ground within 60 m of either Cloven Tooth peak connects to anywhere a player can stand at 44.77°. The summit stays unreachable, so it gets no blocking volume. [`verify_gate2.py`](../../../SourceArt/Biome1_HighlandCitadel/Gate2/verify_gate2.py) replaces the earlier whole-landscape check.
- **PIE walks** with `BP_ThirdPersonCharacter`. All reached their end, grounded the whole way, never falling:
  - The earlier approach walk from the gate approach to Terrace 1, now through the gate passage.
  - Both stair pairs, Terrace 1 to Terrace 3.
  - Route A plus the bridge, lantern, gate and causeway.
  - Route B over the viaduct and up the cliff stair to the forecourt, then round to the courtyard.
  - The winch access path.

  These are harness walks at 60 steps/s with the whole map loaded. They prove the route connects, not how it feels.
- **Sightlines:** 27 of 27 targets from six cameras. Three cameras moved and the targets were made precise; WORLD_DESIGN_DOC.md §5 lists each change.

**Known gaps for Gate 3:**
- The slope mask `M_HC_Slope` is not regenerated, so stamped paths can still render with the cliff material.
- The banks are raw 63° cut and fill.
- The ledge edges are bare heightmap.
- Stairs are smooth ramps. Steps are dressing.
- The HCCheckpoint helper plugin (with the new `ApplyHeights`) is loaded from `Saved/HighlandPhase3A/Plugins/HCCheckpoint`, which is not in Git. Its source is tracked in `SourceArt/WorldTools/HCCheckpoint`; the Walkthrough `README.md` (Local tools) says how to restore and build it.

**Rerun.** Close the editor first. From the repository root:

```powershell
$g2 = 'SourceArt/Biome1_HighlandCitadel/Gate2'
& 'C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe' "$g2/stamp_routes.py"
powershell -File "$g2/run_gate2.ps1" -Mode build    # apply heights, rebuild the G2_ greybox, save
powershell -File "$g2/run_gate2.ps1" -Mode verify   # heights, sightlines, PIE walks
& 'C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe' "$g2/verify_gate2.py"
```

## Draft terrain (Python, before the gates)

1. Prepared six geographic biome weights with 50 m transition bands, the combined pad exclusion and separate elevation/blend constraints. Seven flat surfaces represent the five pads. The three village terraces are at 185, 210 and 235 m. Lakehead Bluff has a flat 250 × 180 m footprint at 95 m per user direction.
2. Generated the 2 km playable terrain in metres. The graph combines a northern massif with two summit teeth, a sheltered valley, western catchment, eastern basalt ribs, lake, tarn and southeastern fen. It carves the channel profiles, pins the pads, routes runoff to the steepest of eight neighboring cells on a 4 m grid, moves sediment downslope and relaxes steep slopes on the full grid. Flow, scree, deposits, snow, moisture and slope masks use the same north-up coordinates. Slope maps 0–90 degrees to 0–255. Biome masks are geographic weights for later material and PCG rules.
3. Stitched the skirt's inner edge to all 8,064 unique boundary samples of the decoded heightmap. The outer square is 8 km wide, centered on the playable area. The skirt has 55,692 triangles. A separate 504-triangle silhouette mesh supplies distant HLOD cards.
4. Verified PNG checksums, bit depths and dimensions, 150,220 flat reserved samples, biome weights summing to 255 at every vertex, landmark elevations, channel samples, and lake/tarn beds below their water planes. Both FBXs re-imported into Blender with matching triangle counts and maximum coordinate drift below 0.5 mm. Reviewed the shaded relief.

## Unreal import checkpoint (UE 5.8.4)

The saved map is `/Game/Maps/Biome1_HighlandCitadel/L_HC_Phase3A_Test`. It uses World Partition streaming with **128 m cells and a 256 m loading range**. Each of the 256 spatially loaded Landscape streaming proxies owns one 125 m component. The vista skirt is always loaded. To inspect the full Landscape in the editor, load the central 2 km square in the World Partition window and select Unlit viewport mode.

- **Landscape scale and orientation.** Reopened the map in a fresh editor session and loaded its external actors. Read the final Landscape component heights and world positions. All 2,017 × 2,017 height codes matched the original PNG in row order. The 16 × 16 components have 2 × 2 sections of 63 quads each. The northwest corner is (−100000, −100000) cm, east is +X and south is +Y. The width and depth are each 200,000 cm. The northern summit reaches 1,099.983 m. A vertical collision trace at Crown Spire hit (6000, −62000, 77999.67) cm.
- **Vista skirt and seam.** Imported `SM_HC_VistaSkirt.fbx` with scene-unit conversion and placed the mesh at the world origin with identity rotation and unit scale. Its LOD 0 has 55,692 triangles and measures 8,000.0006 m across both axes. Compared its world-space render vertices with the corresponding Landscape boundary vertices along all four edges. All 8,064 unique samples aligned, including the asymmetric northern ridge. Maximum 3D separation was 0.168 mm and maximum vertical separation was 0.040 mm. These measurements use the full-resolution geometry.
- **Pad footprints and collision.** Checked all 150,220 reserved Landscape vertices against the specified rectangles. Every core was flat. Vertical collision traces at the seven centers agreed with the design elevations to within 1 cm.

| Pad | Design center XY (m) | Flat core (m) | Measured Landscape elevation (m) |
|---|---|---|---|
| P1 Crown Spire | 1060, 1620 | 140 × 90 | 780.0003 |
| P2 Canyon Pinch | 950, 1340 | 22 × 60 | 420.0027 |
| P3 Moraine, lower / middle / upper | 920, 915 / 920, 1020 / 920, 1125 | 320 × 90 each | 185.0006 / 209.9930 / 235.0021 |
| P4 Valley Mouth | 940, 740 | 60 × 40 | 140.0009 |
| P5 Lakehead Bluff | 1140, 520 | 250 × 180 | 95.0012 |

**Collision observation for the traversal test.** Vertical visibility traces missed at the exact northern summit vertex and 2 m due west on the same grid line. Moving the summit trace 2.5 mm on each horizontal axis produced hits on both sides at 1,099.966–1,099.969 m. The saved heightfield contains the peak, and all seven pad-center traces hit. Check character movement near the summit during the ascent test.

## Water and ground checkpoint (UE 5.8.4)

**Water.** Sunken Mirror and High Glacial Tarn use closed `WaterBodyLake` shorelines at 45 m and 680 m. Six connected or tributary `WaterBodyRiver` reaches follow the measured channels. The Upper Gorge Cascade feeds Weeping Chasm, which drops from 512.44 m to 422.40 m across its two steps before joining the Valley Artery. The lower artery and eastern braid meet the lake, the Western Boreal Tributary enters its western bay, and the Peat Fens Outflow drains east. The artery skirts the west shoulder of Canyon Pinch and passes the corrected village and gate beds at (1110, 1020) and (990, 740). All eight actors have Landscape deformation disabled. The Water plugin and its query-only collision profile are enabled for normal project loads.

**Water rendering.** The bodies use spline-generated static surfaces and `Water/M_HC_SurfaceWater` for ripples and cascade foam. The zone's dynamic tile mesh is hidden. A fresh editor session loaded a renderable surface for each of the eight actors. Paired captures with each actor visible and hidden verified that each contributed to the rendered view. The Weeping Chasm ribbon broke into visible triangles at the steep ledges even at full Landscape resolution. A continuous sheet fitted to the two drops is undergoing a final reopen check.

Reopened the saved map and verified all 706 spline knots against their placement coordinates. Sampled each river segment at its ends and quarter points against UE Landscape collision. All 2,038 samples were above the bed. Minimum centerline clearances were 1.24 m in the upper gorge, 0.95 m over the falls, 0.83 m in the artery, 0.82 m in the eastern braid, 0.87 m in the western tributary and 0.54 m in the fen outflow.

**Ground and pads.** The Landscape and all 256 streaming proxies resolve to `Ground/M_HC_Ground`. Its north-up, world-space texture sampling uses all six biome weights, slope, snow, soil moisture and flow wetness. The material blends the biome soils, applies a basalt cliff override near 38°, and uses snow and moisture to vary surface color and roughness. All ten mask textures have sRGB disabled.

The reopened Landscape's 4,068,289 height codes matched the import checkpoint dump byte for byte. This includes all 150,220 reserved vertices and the full rectangular cores listed above. Post-water vertical collision results at the centers were as follows.

| Crown Spire | Canyon Pinch | Moraine lower | Moraine middle | Moraine upper | Valley Mouth | Lakehead Bluff |
|---|---|---|---|---|---|---|
| 779.997 m | 420.001 m | 185.001 m | 209.993 m | 235.002 m | 140.000 m | 95.001 m |

**Ascent.** In standalone Play In Editor, `BP_ThirdPersonCharacter` ran its project movement component at 60 physics steps/s, using its 35 cm radius, 90 cm half-height capsule and 44.77° walkable floor limit. For this accelerated test the 2 km Landscape was resident. The continuous ground route went from (1450, 700) through the gate approach, Valley Mouth and the lower, middle and upper Moraine terraces. It stalled at approximately (1048, 1199), before Canyon Pinch. A separate attempt from the Canyon Pinch pad toward Crown Spire stalled at approximately (921, 1339). A full-resolution slope-mask connectivity check also puts both upper pads in separate regions at the character's walking angle. A continuous upper approach needs a route-design decision.

**Northern summit collision.** The exact vertical visibility rays at heightmap vertex (1044, 110) and 2 m west both missed again. Vertical sweeps of the project-sized capsule hit Landscape at both locations. The contact heights were 1,099.983 m at the tip and 1,091.702 m on the uphill side of the capsule at the western probe. In PIE, a character placed at ground height made no sustained walking progress east or west. Four further attempts started 3 m above the terrain with eastward or westward input. All four remained in falling mode during the short test and stayed above the sampled terrain. The character slid downslope on the eastward attempt from the western probe. The local movement issue is unstable footing on the steep peak. These runs showed no capsule fall-through.

**Section 5 sightlines.** Checks used the five specified coordinates with the eye 1.70 m above Landscape collision. The table records terrain and water visible at this checkpoint. Checks included rays to point landmarks and a 5 × 5 spread across broad targets. Sloped and stepped terrain can hide a pad center while exposing its rim.

| Camera in design metres | Result |
|---|---|
| Outer Highlands Trail (1450, 700) | Both Cloven Tooth tips and the Sunken Mirror sea-stack have clear rays. Terrain hides the sampled Crown Spire pad, basalt ribs and Valley Mouth. |
| Outer Gate approach (940, 620) | Both nearby braid samples are visible. Only 1/25 samples on each of Valley Mouth and the lower Moraine bench is visible. Terrain hides the middle and upper benches, gate crossing and Crown pad. |
| Moraine lower bench (920, 920) | Both summit teeth and the upper waterfall step are visible. Only 1/25 middle-bench samples is exposed. The upper bench, notch sample and Crown pad are occluded. The requested Crown framing fails. |
| Canyon Pinch switchback (930, 1340) | The upper drop, ledge and plunge pool are visible, as are parts of all three village benches and the south face of Crown Spire. The upstream lip and Crown pad center are hidden. The bare terrain supports the intended down-valley view. |
| Crown upper terrace (1060, 1580) | The near rim obscures the sampled valley benches, gate, grove, ribs and lake from standing height. The specified 270° overlook fails at this coordinate. |

A camera and water review sheet (one heading at each of the five standing positions and three overhead water views) was captured for this checkpoint but not kept. Gate 2 re-runs the five sightlines with the greybox in place and makes new views. The captures use temporary review lights. Fog, spray, vegetation and rooftops belong to later milestones. The terrain occlusions above are already present at the structure-free checkpoint. The heightfield, pad footprints and specified camera coordinates were retained for review.

## Import settings and later placement decisions

- Use `T_HC_Heightmap.png` in Landscape Mode. Select 63 quads/section, 2 × 2 sections/component and 16 × 16 components. Set XY scale to **99.206349 cm** so the 2,016 intervals span exactly 2,000 m. Set Z scale to **214.84375** and Landscape Z location to **55,000 cm**. This places black at 0 m and white at about 1,099.98 m.
- Center the playable area on world XY origin. The north-west sample belongs at UE XY **(−100000, −100000) cm**. Design metres map to UE centimetres as `(100*(X-1000), 100*(1000-Y), 100*Z)`. Verify using Crown Spire at **(6000, −62000, 78000) cm**. Apply the same image orientation to all masks. Import auxiliary masks as linear data, with sRGB disabled when used as textures.
- Place the skirt centered at world origin at ground datum Z=0. The FBX exporter embeds metric units. Verify an 800,000 cm outer width and orientation against the asymmetric northern ridge before enabling Nanite. Use the horizon cards as a far-distance replacement in the HLOD setup.
- The original table puts riverbeds inside two mandatory flat foundations. A single heightfield can store one elevation at each XY. The gate pad stays at (940,740), 140 m. Its 125 m bed crosses at **(990,740)**. At village latitude, the bed passes **(1110,1020)** along the eastern edge of the terrace group. Route the water splines and the viaduct to those channels. Use 45 m for the lake surface and 680 m for the tarn.
- P2 uses a 22 × 60 m bench. P3 has 320 × 90 m flat cores separated by 15 m risers. Protect the cores when adding Water actors with landscape deformation. Real buildings belong to Gate 7; the Gate 2 boxes stand in for them.

## Rebuild or verify

Run in PowerShell from the repository root. Each command is a separate checkpoint. Run the verifier alone to check existing PNGs and refresh the small relief preview. The FBX script reads the exported heightmap, writes both meshes and checks their round trip.

```powershell
$src = 'SourceArt/Biome1_HighlandCitadel'
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2'
$python = "$blender/5.2/python/bin/python.exe"
$env:PYTHONDONTWRITEBYTECODE = '1'
& $python "$src/prepare_constraints.py"
& $python "$src/generate_terrain.py"
& $python "$src/verify_terrain.py"
& "$blender/blender.exe" --background --factory-startup --python-exit-code 1 --python "$src/export_vista.py"
```

## Checkpoints and next gates

| Checkpoint | State | Completion check |
|---|---|---|
| Unreal import checkpoint | Complete | Reopened the separate World Partition map and verified the runtime grid, Landscape, skirt seam and all five pads. |
| Water and ground checkpoint | Checked | Water, layers and all five pads verified. The upper route and the sightlines were resolved in Gate 2. |
| Gate 2, playable greybox | Built and checked in `L_HC_Phase3A_Test`, which has been **frozen as the legacy reference** since 21 December 2026 | Routes stamped, greybox placed, walks and sightlines pass. The remaining items (walk at normal speed, timing, `stat unit` at three points, edge barriers, lock the numbers) are now done in `HighCitadel_Biome1`, the Biome 1 map. |
| Gate 3, natural terrain | Pending | Rebuild the look (Gaea recommended) with the routes and pads as fixed constraints, then re-run every Gate 2 check. |
| Walkthrough look target (`HighCitadel_Biome1`) | Finished 21 December 2026, committed 22 December | 22 review views matched to the journey paintings with Blender-script meshes and camera-keyed material tricks. Final sheet `Saved/HighCitadel/SecondPass.jpg`. How to rebuild: `SourceArt/Biome1_HighlandCitadel/Walkthrough/README.md`. |
| Gates 5–6, realism track | Steps 1–3 done and committed (Step 3 on 24 December 2026). Deferred: the frame times per view in PIE | Step 1 lighting rig: one rig, no camera-keyed tricks, retired actors deleted; Kevin's PIE benchmark on the RTX 2070 (High, about 69% TSR, all renderer features on): views 01, 08 and 19 at about 15.1, 13.2 and 10.4 ms of game GPU, all features kept (`Specs/STEP1_LIGHTING_RIG.md`, Results). Step 2 landscape material: done, with Gemini's review worked in, the map's landscape and viewport warnings fixed, and no PIE frame time for the new ground yet (`Specs/STEP2_LANDSCAPE_MATERIAL.md`, Polish pass). Step 3 organic palette: 18 meshes from Poly Haven scans, three master materials, `L_HC_AssetTest`, four PCG graphs on two runtime grids, rocks and dead wood on the moor and loch (Kevin approved views 01–03 in PIE, and the three old moor meshes are deleted); Step 3b puts the Fab trees, plants and cliffs in all areas (`Specs/STEP3_ORGANIC_PALETTE.md`, As built, Step 3b); Step 3c works in Kevin's review, adds HLOD to 2,500 m and deletes the 11 replaced script meshes (As built, Step 3c). Both were built on 23 December and committed on 24 December 2026. Snapshot of the state before Step 3: `Saved/HighCitadel/Backup_AfterStep2`. Then the cliff kit, per-area light and fog, and performance in play. |
| Gate 7, architecture (realism Step 4) and gameplay | Step 4 (phases 4a, 4b and 4c and a polish round) **done and committed**, 25 December 2026. Playtested and approved in PIE by Kevin on 25 December 2026; formal per-view PIE GPU ms logging deferred | Spec, results and open points: [STEP4_ARCHITECTURE.md](Specs/STEP4_ARCHITECTURE.md). Every building of the walkthrough comes from our own kits in `SourceArt/Biome1_HighlandCitadel/Architecture`: lower and upper village, outer gate and viaduct, moor abbey, chasm tower and bridges, citadel, cloister. 60 Tripo props dress them. The Throne Hall (21) is its own small map, `/Game/Maps/Hub_ThroneHall`, behind the great door at the end of the cloister (20); the old hall is out of `HighCitadel_Biome1`. The door opens the other map in both directions (`AZTravelDoor`). The polish round added moving falls with spray, carved peaks and natural banks at the moor path. Both maps pass `run.ps1 check` with 0 problems. Cost on the RTX 2070 in the editor: 8.0–11.3 ms in the biome, 11.6–12.2 ms in the hub. Shortcuts and encounters follow, per the master plan. |

Step 4 of the realism track, what the next session needs to know:

- **Pictures:** `Saved/HighCitadel/Step4_Final/` (22 views, `sheetA.jpg`, `sheetB.jpg`, close-ups), and `Step4_Polished/` for the state after the polish round. **Backups:** `Saved/HighCitadel/Backup_BeforeStep4`, `_AfterStep4a`, `_AfterStep4b`, `_AfterStep4c`, `_AfterPolish`.
- **Rebuild:** a zone script in Blender, then `run.ps1 arch` (biome) or `run.ps1 hub`. Steps: [Walkthrough README](../../../SourceArt/Biome1_HighlandCitadel/Walkthrough/README.md), Realism Step 4.
- **Don't run the old build modes on the finished map** without a backup: they rewrite all 256 landscape tiles. `layout` refuses to run.
- **`MPC_HC_Grade` is full.** One more value in it marks all 256 landscape tiles as changed.
- **Small changes to the ground:** `HC_LAND=patch,verify` with `run.ps1 landscape` writes one window and saves only the tiles it touches (example: `moor_banks.py`).

Step 3 of the realism track, item by item:

- [x] Build: palette, master materials, PCG in all areas
- [x] Polish: ground snow on trees and rocks, fuller pines, natural outcrops, real firs in the chasm and at the citadel
- [x] HLOD for trees and cliffs, 512 m to 2,500 m
- [x] Cleanup: replaced meshes and the summer alder deleted, Fab files kept out of Git
- [ ] **Kevin's PIE test:** High, `r.ScreenPercentage 70`, `stat unit` and `stat gpu` at 01, 04, 08 and 19, and HLOD pop-in at 512 m. Steps: [WORKFLOW.md, Step 3](WORKFLOW.md#step-3--organic-palette). Log: [spec, PIE test](Specs/STEP3_ORGANIC_PALETTE.md#pie-test-to-fill-in). *Deferred on 25 December 2026: the look and the frame rate in play are approved, the numbers come later.*

Keep the map's external actor packages with the map. Check current Git status before resuming.

## Paste into a fresh chat

For the realism track (the walkthrough map):

> Resume Highland Citadel after realism Step 4 (done and committed on 25 December 2026). Read Docs/ENVIRONMENT_WORKFLOW.md (realism rules), Docs/Biomes/Biome1_HighlandCitadel/WORKFLOW.md ("Two maps" and "Realism track"), Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP1_LIGHTING_RIG.md (results) and STEP2_LANDSCAPE_MATERIAL.md, STEP4_ARCHITECTURE.md (As built and "Open after Step 4") and SourceArt/Biome1_HighlandCitadel/Walkthrough/README.md, and check Git status. Steps 1 to 3 are done and committed: every area is dressed with Poly Haven and Fab scans, with HLOD (Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP3_ORGANIC_PALETTE.md, As built, Step 3c). Step 4 is built, checked, approved by Kevin in PIE and committed, in HighCitadel_Biome1 and Hub_ThroneHall. The GPU times per view in PIE (WORKFLOW.md, Steps 3 and 4) are deferred on Kevin's word: log them in the specs when Kevin has them. The repository is public: run check_staged.py before every commit. Next come the points under "Open after Step 4". Keep the 22 HCW_View cameras. Don't commit, and preserve unrelated local changes: the changed files of the frozen `L_HC_Phase3A_Test`, the 17 assets only it uses (Ground masks, vista skirt, `DL_HC_*`, Water) and the Aura switch in the .uproject stay uncommitted on purpose.

Legacy only, if the frozen Gate 2 map (`L_HC_Phase3A_Test`) is ever reopened:

> Resume Highland Citadel from the Gate 2 greybox checkpoint. Read Docs/Biomes/Biome1_HighlandCitadel/HANDOFF.md (Gate 2 section first), Docs/Biomes/Biome1_HighlandCitadel/WORKFLOW.md and SourceArt/Biome1_HighlandCitadel/Gate2/gate2_layout.py, and check Git status. Kevin's walk notes, timing, `stat unit` numbers and the Gemini screenshot review come next: apply them in gate2_layout.py, then rerun stamp_routes.py, run_gate2.ps1 build and verify, and verify_gate2.py. Keep the pad cores, the three Moraine terraces and the water beds unchanged. Don't start Gate 3 and preserve unrelated local changes.
