# Highland Citadel terrain handoff

**Phase 3B checkpoint, 5 December 2026.** Water and ground are saved in the [Highland Citadel World Partition test map](../Content/Maps/Biome1_HighlandCitadel/L_HC_Phase3A_Test.umap). The upper ascent and several Section 5 sightlines block sign-off. Phase 3C is pending.

[Master plan](PLAN.md) · [Metric specifications and sightlines](WORLD_DESIGN_DOC.md) · [Map](BIOME_MAP_SCHEMATIC.svg) · [Terrain exports](../SourceArt/Biome1_HighlandCitadel/Terrain/) · [North-up shaded relief](../SourceArt/Biome1_HighlandCitadel/TerrainRelief.png)

## Completed work

1. Prepared six geographic biome weights with 50 m transition bands, the combined pad exclusion and separate elevation/blend constraints. Seven flat surfaces represent the five pads. The three village terraces are at 185, 210 and 235 m. Lakehead Bluff has a flat 250 × 180 m footprint at 95 m per user direction.
2. Generated the 2 km playable terrain in metres. The graph combines a northern massif with two summit teeth, a sheltered valley, western catchment, eastern basalt ribs, lake, tarn and southeastern fen. It carves the channel profiles, pins the pads, routes runoff to the steepest of eight neighboring cells on a 4 m grid, moves sediment downslope and relaxes steep slopes on the full grid. Flow, scree, deposits, snow, moisture and slope masks use the same north-up coordinates. Slope maps 0–90 degrees to 0–255. Biome masks are geographic weights for later material and PCG rules.
3. Stitched the skirt's inner edge to all 8,064 unique boundary samples of the decoded heightmap. The outer square is 8 km wide, centered on the playable area. The skirt has 55,692 triangles. A separate 504-triangle silhouette mesh supplies distant HLOD cards.
4. Verified PNG checksums, bit depths and dimensions, 150,220 flat reserved samples, biome weights summing to 255 at every vertex, landmark elevations, channel samples, and lake/tarn beds below their water planes. Both FBXs re-imported into Blender with matching triangle counts and maximum coordinate drift below 0.5 mm. Reviewed the shaded relief.

## Phase 3A results in Unreal Engine 5.8.4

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

**Collision observation for Phase 3B traversal.** Vertical visibility traces missed at the exact northern summit vertex and 2 m due west on the same grid line. Moving the summit trace 2.5 mm on each horizontal axis produced hits on both sides at 1,099.966–1,099.969 m. The saved heightfield contains the peak, and all seven pad-center traces hit. Check character movement near the summit during the ascent test.

## Phase 3B results in Unreal Engine 5.8.4

**Water.** Sunken Mirror and High Glacial Tarn use closed `WaterBodyLake` shorelines at 45 m and 680 m. Six connected or tributary `WaterBodyRiver` reaches follow the measured channels. The Upper Gorge Cascade feeds Weeping Chasm, which drops from 512.44 m to 422.40 m across its two steps before joining the Valley Artery. The lower artery and eastern braid meet the lake, the Western Boreal Tributary enters its western bay, and the Peat Fens Outflow drains east. The artery skirts the west shoulder of Canyon Pinch and passes the corrected village and gate beds at (1110, 1020) and (990, 740). All eight actors have Landscape deformation disabled. The Water plugin and its query-only collision profile are enabled for normal project loads.

**Water rendering.** The bodies use spline-generated static surfaces and `Water/M_HC_SurfaceWater` for ripples and cascade foam. The zone's dynamic tile mesh is hidden. A fresh editor session loaded a renderable surface for each of the eight actors. Paired captures with each actor visible and hidden verified that each contributed to the rendered view. The Weeping Chasm ribbon broke into visible triangles at the steep ledges even at full Landscape resolution. A continuous sheet fitted to the two drops is undergoing a final reopen check.

Reopened the saved map and verified all 706 spline knots against their placement coordinates. Sampled each river segment at its ends and quarter points against UE Landscape collision. All 2,038 samples were above the bed. Minimum centerline clearances were 1.24 m in the upper gorge, 0.95 m over the falls, 0.83 m in the artery, 0.82 m in the eastern braid, 0.87 m in the western tributary and 0.54 m in the fen outflow.

**Ground and pads.** The Landscape and all 256 streaming proxies resolve to `Ground/M_HC_Ground`. Its north-up, world-space texture sampling uses all six biome weights, slope, snow, soil moisture and flow wetness. The material blends the biome soils, applies a basalt cliff override near 38°, and uses snow and moisture to vary surface color and roughness. All ten mask textures have sRGB disabled.

The reopened Landscape's 4,068,289 height codes matched the Phase 3A dump byte for byte. This includes all 150,220 reserved vertices and the full rectangular cores listed above. Post-water vertical collision results at the centers were as follows.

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
- The original table puts riverbeds inside two mandatory flat foundations. A single heightfield can store one elevation at each XY. The gate pad stays at (940,740), 140 m. Its 125 m bed crosses at **(990,740)**. At village latitude, the bed passes **(1110,1020)** along the eastern edge of the terrace group. Route the Phase 3 water splines and later viaduct to those channels. Use 45 m for the lake surface and 680 m for the tarn.
- P2 uses a 22 × 60 m bench. P3 has 320 × 90 m flat cores separated by 15 m risers. Protect the cores when adding Water actors with landscape deformation. All structures belong to Phase 4.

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

## Next milestones

| Checkpoint | State | Completion check |
|---|---|---|
| Phase 3A, Unreal import | Complete | Reopened the separate World Partition map and verified the runtime grid, Landscape, skirt seam and all five pads. |
| Phase 3B, water and ground | Checked; sign-off blocked | Water, layers and all five pads verified. Resolve the upper walking route and the failed sightlines before advancing. |
| Phase 3C, environment | Pending | Add cliff kit, PCG exclusion, vegetation, physical materials, fog and lighting. Validate the structure-free environment and performance in play. |
| Phase 4, architecture and gameplay | Pending | Build the outer gate, village, waycastle and summit hub, then shortcuts and encounters per the master plan. |

At the start of Phase 3A, Git showed existing edits to `PLAN.md` and `ZSurvivalGame.uproject`, plus the untracked handoff and Phase 2 source art. The new map, skirt and map-specific external actor packages are local workspace files. Keep the external actors with the map. Check current Git status before resuming.

## Paste into a fresh chat

> Resume Highland Citadel from the Phase 3B checkpoint. Read Biome1_HighlandCitadel/PHASE_2_HANDOFF.md, open its camera sheet and check Git status. In the existing L_HC_Phase3A_Test map, review the ascent stops at (1048, 1199) and (921, 1339), the northern summit footing and the failed Section 5 sightlines. Propose the smallest route or viewpoint revisions that preserve all five pad footprints, all three Moraine terraces and the verified water beds. Keep Phase 3C pending and preserve unrelated local changes.
