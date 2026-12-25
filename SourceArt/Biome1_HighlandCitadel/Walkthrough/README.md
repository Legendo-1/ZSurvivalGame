# HighCitadel_Biome1

Open `/Game/Maps/Biome1_HighlandCitadel/HighCitadel_Biome1` in UE 5.8. The player starts on the loch shore. For the reverse view from the highlands, turn back toward the loch. The alpine trail crosses the gorge to the east, then doubles back up the mountain before the second bridge. The earlier test map has its own separate assets.

[Compare all 22 views](review.html) locally. The viewer reads the original paintings and the captures in `Saved/HighCitadel/Views`. The World Outliner folder `HighCitadel/Walkthrough` contains the matching camera actors. Pilot a camera to compare the scene in the editor.

## Realism Step 1 (21 December 2026)

The captures show the game view: `check.py` renders the 22 views through the editor's level viewport (`editor.viewport_shot`), with Lumen GI and reflections, the map's post-process and eye adaptation; the `SceneCapture2D` renders without Lumen here (`HC_VIEW_METHOD=scene` still uses it). `run.ps1 check` with the 22 views takes about 2 minutes in all. `probe.py` renders `HC_PROBE` shots the same way with `HC_PROBE_VIEWPORT=1`.

`run.ps1 rig` builds the one light rig in **HighCitadel/Rig** (`rig.py`: sun, sky dome and graded panorama `T_HC_Sky`, sky light, height fog, `HC_Grade`, `MPC_HC_Grade`) and hides the old lights. `run.ps1 strip` with `HC_STRIP=moor,gate,town,chasm,citadel` (any subset) removes the camera-keyed tricks and the emissive fills area by area; see the docstring of `strip.py`. Retired actors were hidden in **HighCitadel/Retired** and deleted after Kevin's PIE check (`HC_STRIP=purge`). Shaders nothing loads any more are in `Retired/`. Stage captures and brightness reports: `Saved/HighCitadel/Step1_*` (`brightness.py`, `sheet.py`). Spec and findings: `Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP1_LIGHTING_RIG.md`. The sections below describe the passes before Step 1: their emissive ambient (`Amb`, `Haze`, `BOUNCE`), camera windows and per-area skies are gone.

## Realism Step 2 (21 December 2026)

The landscape uses `MI_HC_Landscape` (textures, weightmaps, Runtime Virtual Texture, a physical material per layer) instead of `M_Fell`. `landscape.py` builds it (`run.ps1 landscape`, stages in `HC_LAND`), `ground_layers.py` computes the weightmaps from the map's heights, `ground_layer.hlsl` and `ground_blend.hlsl` are the shader code, `ground_far.hlsl` the cheap version on the far ranges. After any change to the terrain or the path, rerun the steps under As built in `Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP2_LANDSCAPE_MATERIAL.md`: `refresh` moves the ground but not the layers. The weightmaps go in through `HCGroundLib` in the helper plugin (`Saved/HighlandPhase3A/Plugins/HCCheckpoint`).

`grade.py` holds the values of `MPC_HC_Grade`. `renderflags.py` runs before every save: it keeps the far ranges out of shadows and ray tracing, the small plants out of ray tracing and Nanite on the rock skins, and rebuilds the landscape's physical materials, so the map opens without warnings (`run.ps1 renderflags` runs it alone). `audit_meshes.py` is the read-only check behind it (`HC_PROBE_EXEC`).

`run.ps1` now fails when a material doesn't compile, because such captures show Unreal's grey default. `probe.py` can profile the GPU: `HC_PROBE_PROFILE=4` with `HC_PROBE_VIEWPORT=1`. `HC_SHOT_SIZE=1920x1080` sets the size of viewport shots (the README pictures use it; the default is 1152x648).

## Realism Step 3 (22 December 2026)

Scanned rocks and dead wood replace script meshes, placed by PCG. `step3.py` imports the meshes and builds the materials (`run.ps1 step3`, stages in `HC_STEP3`), `step3_test.py` builds `L_HC_AssetTest`, `step3_pcg.py` builds the mesh table and the graphs and places them, `pcg_masks.py` writes the mask they read. The assets, their sources and their shaders live in `SourceArt/Environment/Shared`. How to rebuild, how to swap a mesh and what was measured: `Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP3_ORGANIC_PALETTE.md`, As built.

The PCG rocks are the first streamed content in this map. **In the editor they only show once their region is loaded:** in the World Partition window, drag a box over the moor, right-click, Load Region From Selection. The editor remembers it. In play they stream by themselves.

`REPLACED` in `editor.py` lists the script meshes that PCG took over, so `refresh` and `moor` don't bring them back. `HC_LEVEL` points `probe` and `step3` at another map in the folder, `HC_PROBE_LIVE=240` writes a CSV profile per shot, and `HC_STREAM_TEXTURES=1` keeps texture streaming on. The scripts need the helper plugin in `Saved/HighlandPhase3A/Plugins/HCCheckpoint`, which Git ignores; its source is tracked (Local tools below).

## Realism Step 3b (23 December 2026)

The Fab packs are in and PCG dresses every area. `audit_packs.py`, `step3b_export.py`, `step3b_pine.py` and `step3b_kit.py` turn the packs into our own meshes and materials; `step3_pcg.py` places one area at a time (`HC_AREA`). The 11 replaced script meshes were deleted in Step 3c. Results, open points and rebuild steps: `Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP3_ORGANIC_PALETTE.md`, "As built, Step 3b".

## Realism Step 3c (23 December 2026)

Snow that follows the ground, wind-battered pines, natural outcrops, real firs in the chasm, and HLOD.

- `cone_firs.py` takes the paper firs out of the rock meshes and lists them in `cone_firs.json`. `town_meshes.py` runs it by itself.
- `step3c.py` has the stages `heroes`, `cliffwalk`, `chasmfirs`, `hlod`, `purge` and `cleanup`. `cleanup` only lists; it deletes with `HC_CLEANUP=yes`.
- After any new planting: `HC_STEP3=chasmfirs,hlod`, then `run.ps1 hlod` to rebuild the HLOD actors. That build works on one mesh at a time and stops itself when memory runs out.
- `check_staged.py` proves before a commit that nothing made from a Fab pack is staged. The repository is public.

Results and open points: the spec, "As built, Step 3c".

## Realism Step 4 (24 and 25 December 2026)

Every building of the walkthrough comes from two kits in `../Architecture`: `highland_kit.py` (walls, frames, roofs, windows, towers, battlements) and `gothic_kit.py` (piers, vaults, tracery, spires, buttresses). Spec, results and open points: `Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP4_ARCHITECTURE.md`.

| Zone script | Builds | Plan |
|---|---|---|
| `lower_village.py`, `highland_props.py` | 07–10, and the kit-made props | `step4_village.json` |
| `upper_village.py` | 11, 12, 00b | `step4_upper.json` |
| `moor_ruins.py` | 02, 03 | `step4_moor.json` |
| `outer_gate.py` | 04–07 | `step4_gate.json` |
| `chasm_pass.py` | 12–15 | `step4_chasm.json` |
| `cathedral.py`, `citadel_high.py`, `cloister.py` | 16–20 | `step4_cathedral.json`, `step4_citadel.json`, `step4_cloister.json` |
| `hub_hall.py` | 21, on its own map | `hub_hall.json` |

1. **Meshes** (Blender): `<zone>.py -- only WatchTower,WatchBridge` builds single meshes, no argument builds the whole zone, `0/4` to `3/4` split it over four runs side by side. Then `<zone>.py -- plan` writes where everything stands. What the scripts share is in `zone.py`. `lower_village.py` has its own copy of these arguments.
2. **Unreal, biome:** `run.ps1 arch`. Stages in `HC_ARCH`: `textures`, `materials`, `meshes`, `place`, and only when asked for `rock`, `fog` and `woods`. `HC_ARCH_ONLY=House_03,Lamp` imports only those meshes (names without `SM_HA_`; a wrong name imports nothing and says nothing). It ends with the check, unless `HC_SKIP_CHECK=1`.
3. **Unreal, hub:** `run.ps1 hub` builds `/Game/Maps/Hub_ThroneHall` (`hub.py`), walks it and takes view 21.
4. **Check:** `run.ps1 check` walks both maps and captures 00b to 20 in the biome and 21 in the hub.

Rock, mist and woods of this step, all in this folder:

- `crag_rock.py` and `citadel_rock.py` turn the script crags into one closed rock each; `HC_ARCH=rock` with `HC_ROCK=SM_VX_CragPines` imports them (`arch_rock.py`). `CUT` in `crag_rock.py` keeps the gorge stairs clear. The crags have no collision, so the route check can't tell when one of them blocks the way.
- `fog_volumes.json` holds the seven local fog volumes in metres, `HC_ARCH=fog` sets them. `RETIRED` in `fog_volumes.py` lists the older mist cards and slabs that stay hidden.
- `valley_woods.py` and `woods.py` (`HC_ARCH=woods`) plant the eastern valley of view 19 and the hill behind the lower village. `far_peaks.py` builds the mountains behind that valley, and those north of the citadel.

**Polish round** (25 December 2026; results in the spec, "As built, polish round"):

| Script | What it does | Into Unreal |
|---|---|---|
| `moor_banks.py` | Natural banks for the moor path between 01 and 02 | `run.ps1 landscape` with `HC_LAND=patch,verify`: writes one window of the landscape and saves only the tiles it touches |
| `far_peaks.py -- <Saved/HighCitadel> NorthPeaks` | Carved rock over the smooth cones of `SM_NorthernRanges` (or `EastPeaks`, view 19) | `HC_ARCH=rock` with `HC_ROCK=SM_VX_NorthPeaks` |
| `waterfall.py` | The Weeping Falls: ledges, water, its two textures and `step4_water.json` | `HC_ARCH=water` (`arch_water.py`: material, meshes and Niagara spray) |
| `travel_doors.py` | The doors players use between the two maps, and where they arrive | `HC_ARCH=doors` in the biome, `run.ps1 hub` in the hall |
| `town_props.py` | The cliff skins `SM_TP_Rock_*`, now without gaps | `HC_ARCH=rock` with `HC_ROCK=SM_TP_Rock_Exit,...` |

`run.ps1 gametest` starts the real game (about a minute, no pictures, its own save folder) and goes through the great door and back. `HC_TESTS=ZSurvivalGame.LockOn` runs other automation tests of the game.

Particles stand still in an unattended editor, so captures move them by hand: `run_particles()` in `editor.py`. A visible floor has no collision of its own: give every place where a player can stand a `s.hull_box` in the zone script. `run.ps1 check` can't see a missing one next to the route.

**Rebuild guard.** Each `step4_*.json` lists the old actors that Step 4 took over. Every old mode skips them, and `editor.py` places Step 4 again afterwards. `layout` refuses to run on the finished map unless `HC_LAYOUT=1`. The old modes also rewrite all 256 landscape tiles, so back up before you run one.

The grade for buildings is `ArchDesat`, `ArchBright` and `ArchWarmth` in `grade.py`. The collection behind it, `MPC_HC_Grade`, is full: one more value makes Unreal mark all 256 landscape tiles as changed. Tripo props: `../Architecture/Tripo/README.md`.

## Lakeshore pass

For views 01–03, compare the artwork or any of the four earlier versions with the latest capture. In **Overlay** mode the slider controls how much of the Unreal capture you see over the reference. In **Split slider** mode it moves the boundary. **Previous pass** reads `Saved/HighCitadel/_Archive/Before05`. The earlier sets live under `_Archive/Before04`, `_Archive/Before03`, `_Archive/Before02` and `_Archive/Before01`. Compare the paintings, previous pass and current terrain (`Saved/HighCitadel/Lakeshore.jpg`)

The beach, loch, western pass and ridge paths are in `lake.py` and `shore_profiles.py`, called by `bake.py`. The trail rejoins the original route at (23, −579, 120) m. The lake mesh generator creates separate outcrops, shoreline shingle, boundary fences, pine stands, grasses and paired peaks. The two ridges in `shore_crags.py` share one mesh. These are scenery meshes with no separate collision. The underlying Landscape supports movement.

After capturing the saved cameras, run `silhouettes.py` with NumPy to compare 38 hand-selected skyline positions against the previous pass. The projection uses the heightfield, mountain grids and cloud dome bounds. It omits trees, the summit of the island rock, architecture and terrain beyond the Landscape. Results in `Saved/HighCitadel/shore_silhouettes.json` estimate vertical discrepancies as fractions of the image height. They measure just the sampled skyline.

The western shoulder, its lower tree line and the near pool are shaped in `west_bank.py`. The FBX export step in `surface.py` triangulates the basalt and shoreline pines, creates local texture coordinates and tests both surface tangent directions. These meshes use world-space materials.

The loch material traces reflected rays through a half-metre grid covering 1,024 m on each side. It uses the Landscape elevations, mountain surfaces, rock vertices and estimated tree crowns at planted positions. The texture cannot reproduce individual branches, overhangs or moving objects. For elevation edits, run `reflect.py` with the updated R16 file, `shore_objects.npz` and `shore_crags.npz`, then reimport `T_LochRelief`. Use the full bake and refresh for tree or rock edits as well. The packed height and surface data need linear, uncompressed sampling.

### Moor dressing (paintings 01 to 03)

`moor_meshes.py` builds the dressing for the shore, the shoreline ascent and the highland trail in Blender (`blender -b --factory-startup --python moor_meshes.py`, about a minute). It reads the heightfield and the road from the bake, so rerun it after any bake that moves the ground or the path near the moor. It writes:

* `SM_MR_Ruins`: the coursed-rubble abbey walls with pointed arches (the double arch on the crest, the nave arcade on the left of view 03, the tall single arch on its right) and fallen blocks.
* `SM_MR_Slabs` (replaced by PCG rocks in Step 3; written, but no longer imported): the outcrops of jointed columns, toppled one way like books on a shelf and stepping down from a crest (`SLABS` lists position, height, lean, ranks, columns and dip), and the mossy boulders.
* `SM_MR_Wood` (replaced by scanned driftwood in Step 3; no longer imported), `SM_MR_Reeds`: the upturned stumps and logs on the shingle and the bulrushes round the peat pools of view 01.
* `SM_MR_Grass`: tussocks, heather in patches along the track and flat stones in the mud.
* `SM_MR_Trees`: the fir forest on the western slopes of view 01 and the Scots pines on the headland.
* `SM_MR_Mist`: camera-facing mist and low-cloud cards. Vertex blue names the view each card was set for; the material fades a card out 90 to 220 m from that camera.
* `T_MR_Mist.png`, the soft mist texture.

Vertex colours carry moss (R), wetness (G) and grime (B). Ruins and slabs block movement; the rest has no collision, and nothing stands within 2.3 m of the trail centre.

`run.ps1 moor` rebuilds the Fell, Crags and cloud canopy materials, imports the PolyHaven `dark_rock` set and the meshes, builds the `M_MR_*` and `M_Moor*` materials, places the actors in the Outliner folder `HighCitadel/Moor` and runs `check.py`. `layout.py` calls `moor.py` in place of the old abbey greyboxes, so `refresh` and `lake` rebuild the moor as well. With `HC_SKIP_CHECK` set, `run.ps1 moor` renders the `HC_PROBE` shots instead of the full check. `clouds.hlsl` is the shore's overcast: a warped cloud deck, darker overhead, with a pale band over the northern horizon. In `ground.hlsl` the track south of 420 m is dark peat mud with puddles in the ruts and hollows. The stumps, the dipping strata and the moor stones that `lake_meshes.py` used to make are now in the moor meshes; its loops still run so that the rest of its random scatter is unchanged.

## River valley and outer gate

[Open view 06](review.html#06) or compare all three river views (`Saved/HighCitadel/RiverGate.jpg`) (rows 04 to 06: painting, previous pass, current). **Previous pass** shows the greybox gate before the dressing below. **Before the gorge finish** shows the terrain before the upstream channel and vegetation changes. **Before the gate turn** and **First valley blockout** show the earlier compositions. Their captures live in `Saved/HighCitadel` under `_Archive/BeforeGateDressing`, `_Archive/BeforeGorgeFinish`, `_Archive/BeforeBend` and `_Archive/BeforeValley` respectively.

The final bend approaches the gate at about 11° east of north. The arch pivots at the existing passage centre, so the path still joins the village at the original elevation. The viaduct angles away from the viewer toward the east. The two front lanterns mark the edges of the road. The material uses distance to the centreline in the path texture to place both wheel ruts.

Run `gate_survey.py` after the Unreal check to project the camera 06 road centreline and gate landmarks onto a 960 × 540 frame. The five reference points are estimates taken from the painting. The results in `Saved/HighCitadel/gate_survey.json` describe those landmarks only. Compare the actual captures for visibility, silhouettes and texture detail.

`valley.py` sculpts the road, streambed and both walls in the main Landscape. `valley_meshes.py` places the stream surface, exposed rock, trees, grass, gravel and fences. The gatehouse, viaduct and dressing come from `gate_meshes.py` and `rivergate.py` (next section) in the **HighCitadel/River Gate** folder; `gate.py` keeps the old greyboxes but nothing runs it now. The central gate passage and the viaduct use separate elevations. The bridge serves as scenery and has no planned player route across it.

After the Blender bake, run `valley_survey.py` with NumPy to compare heights and plots with the previous pass and project the gate and bridge onto cameras 04–06. River visibility is estimated against the heightfield at five cross sections. Scenery and structures can still obstruct the view.

The stream continues beneath the main span and turns west around the village to join the upper channel. `upstream_bed` in `checks.json` samples the loaded Landscape every metre north of the bridge. Depth is the difference between the nominal water surface and the ground at the channel centre. The water and rock meshes are scenery. The measurements exclude waves and protruding rocks.

After a bake limited to the cliff geometry, `run.ps1 gate -RefreshCliffs` also reimports `SM_RiverCliffs`. Use the full valley import when the heightfield, road mask, river surface or other meshes have changed. (The separate skies of the valley, the village and the shore are retired: the rig's dome is the one sky.)

With the editor closed, `run.ps1 valley` applies the terrain, path, shared cliff, forest and water edits, imports the six valley meshes and rebuilds the gate group (`rivergate.py`, so run `gate_meshes.py` first) and cameras 04–07. It retains the existing loch reflection data. Use `run.ps1 gate` to update the gate, cloud placement, greybox materials and those cameras with the terrain left in place. Camera 07 looks out from the passage along the rotated gate axis. Both modes capture the result. Follow with `run.ps1 check` for a clean reload.

The `gorge_lane` entry in `Saved/HighCitadel/checks.json` records the extra clearance samples along the valley road. A 42 cm radius capsule is tested 1.08 m either side of the centreline at intervals of up to 75 cm. This checks the edges of a three metre lane. It does not guarantee clearance of continuous movement between the samples.

### Valley and gate dressing (paintings 04 to 06)

`gate_meshes.py` builds the dressing for the highland road into the valley (04), the gorge road (05) and the outer gate (06) in Blender (`blender -b --factory-startup --python gate_meshes.py`, about two minutes). It reads the heightfield, the road and river of `valley.py`, and the bake's `SM_GorgeFir.fbx` (tree sites) and `SM_RiverCliffs.fbx`, so rerun it after any bake. It writes to `Saved/HighCitadel`:

- `SM_RG_Gate`: the gatehouse (round towers with machicolations, bell-cast slate cones and lit windows, the pointed arch with voussoirs and three lit lancets, barrels, wings, the passage to the village), the viaduct with round arches and cutwaters, the link deck, the plank guard hut, six stone lamp pillars, road posts and five spiked barricades. Collision: complex as simple.
- `SM_RG_Iron`: portcullis (oak grid two thirds raised), winch drums with spoked wheels, pulleys and chains, lanterns, the viaduct railing.
- `SM_RG_Glow`: window panes and lantern glass. `SM_RG_Timber`: hoist beams, the split-rail fence of 04 and the two-board signposts.
- `SM_RG_Firs`: firs on the 1,309 sites of `SM_GorgeFir`, needle-card firs within 55 to 85 m of cameras 04 to 06 and layered skirt firs elsewhere; snow grows toward the gate.
- `SM_RG_Cliffs`: the `SM_RiverCliffs` crags with metre UVs and snow on their ledges. `SM_RG_Stones`: river boulders, lichen-grey erratics (04), snow-capped boulders (05, 06).
- `SM_RG_Plants`: tussocks and heather on the verges of 04, dry grass through the snow of 05 and 06, bare shrubs. `SM_RG_Mist`: mist banks and low cloud set per view.
- `rivergate_lights.json`: the six lamp lanterns and the hut lantern.

Vertex colour on the surfaces is R snow (sky-facing faces not sheltered by the gate, from BVH rays), G wetness, B moss; on the firs R is snow; on the mist B names the view a card was set for.

`run.ps1 rivergate` rebuilds Fell, Crags and ValleySky, builds `M_RG_Surface` (the PolyHaven sets `throne.py` imported, tiled in metres, with snow, wetness, moss and the map's emissive ambient), `M_RG_Leaf`, `M_RG_Glow`, `M_RG_Mist` and the `MI_RG_*` instances, imports the meshes, replaces the greyboxes in **HighCitadel/River Gate**, puts the new cliffs, firs, stones and fence on the bake actors `HCW_SM_RiverCliffs`, `HCW_SM_GorgeFir`, `HCW_SM_GorgeStones` and `HCW_SM_ValleyTimber` (each slot gets the mesh's own material), spawns the lights and runs `check.py`. The `Amb` parameter scales the ambient from the albedo: faces the sun does not reach need 1.4 (masonry) to 3.6 (boulders) to read as stone. `Haze` keeps near masonry clear of the valley mist and fades back to 1 from 70 to 190 m, so the gate takes the mist in view 04. `layout.py` runs `rivergate.py` in place of `gate.py`, inside the part that `refresh` and `lake` run, and modes `valley` and `gate` run it too. With `HC_SKIP_CHECK` set, `run.ps1 rivergate` renders the `HC_PROBE` shots instead of the full check.

In `ground.hlsl` the highland track of 04 is the moor's dark peat mud with puddles and slush on its lips, with snow patches in the grass. Seen from cameras in the valley (`fromValley`), the snow line of the highland walls is higher and the snow on the walls and the gorge rims lies in patches with dark rock between; from the moor (01 to 03) the valley keeps its earlier snow. `gate_survey.py` takes the lamps from `rivergate_lights.json` and the tower windows and arch apex of the new gate.

## Building replacement

Each of the 79 houses has its own folder under `HighCitadel/Village/Plots`. Of these, 64 use a replaceable shell. The other 15 have separate blocks for the main volume, roof and chimney. Keep the foundation if the replacement needs a retaining wall. Check eaves, doors, alleys and changes in elevation when placing final meshes. The dimensions are estimates from people, storeys, roads and stairs in the paintings.

## Scope

The editable Landscape spans 2 × 2 km at about one metre per vertex. A scenic mesh extends the horizon. The primary climb is laid out in metres in `bake.py`. East corresponds to Unreal +X and north to −Y. The panoramic mesh, basalt, tree belts, falls and water are separate non-colliding visual proxies. The new alpine stair mesh provides collision for the treads and chain railings above the sculpted slopes. World Partition streaming is disabled for review of the distant silhouettes. Performance, gameplay, water interaction and final art are open work.

## Route scale

Lengths follow the centreline and include elevation change. They are estimates for this blockout. The outpost is a separate 24 m detour.

| Section | Length | Elevation |
|---|---:|---:|
| Loch shore to moor | 578 m | 62–120 m |
| Moor through river valley to outer gate | 555 m | 120–145 m |
| Gate to covered arch | 111 m | 145–162 m |
| Upper village | 154 m | 162–202 m |
| Cliff road to watchtower | 292 m | 202–274 m |
| Watchtower to east bank | 51 m | 274 m |
| Alpine switchbacks | 253 m | 274–335 m |
| Final bridge and gate stair | 80 m | 335–341 m |
| Terrace to throne dais | 87 m | 341–345 m |

The automated checks use vertical ground traces and capsule clearance samples, including the path to the outpost. An isolated ray miss is retested 1.5 cm to either side of a Landscape triangle seam. These tests do not simulate a player's movement or check every side street.

## Lower village

[Open the comparison at 07](review.html#07) or view the three paintings, previous pass and new captures (`Saved/HighCitadel/LowerVillage.jpg`). The gate exit, market street and outpost entrance look towards the same covered bridge. **Previous pass** shows the village before the east-bank and outpost revisions. **Earlier terraces** shows the village before the transept, landing and cliff road revisions. **Before cathedral correction** selects the earlier view with the misplaced village keep. **Earlier village** shows the straight staircase in `_Archive/BeforeVillage02`. **First village blockout** opens the earlier massing in `_Archive/BeforeVillage`. View 10 is inside the shelter for continuity.

Beyond the bridge, four flights of 8, 19, 19 and 10 steps climb from 162 to 172 metres, with a landing at each turn. The first landing opens to the west. The route rejoins the existing upper street 104 m north of the map origin. The hillside and stairs share the same profile. Adjust `flights` in `village_ground.py` to change both. View 11 looks through the bridge towards that first landing.

Each of the 64 rebuilt plots has a single replaceable shell under **HighCitadel/Village/Plots**. The plot register (`Saved/HighCitadel/LowerVillagePlots.csv`) lists the actor label, Unreal coordinates in centimetres, wall dimensions in metres and approximate height to the ridge. The origin is at the centre of the lot at grade. Measure any projecting balconies or awnings on the replacement model separately. The street lamps, outer gate machinery, covered bridge and shelter are under **HighCitadel/Village/Lower**. The distant landmark is the cathedral across the Crown Bridge. Its transept, upper spire and pinnacles are grouped in `HCW_CathedralSpirework` in **HighCitadel/Crown**. The entrance camera looks over the roofs towards the same spire seen above the hearth, with the crossing at 194 m east and 727 m north. The nave centre is at Unreal X 19400, Y -70600 cm. Remove the spirework with the nave, buttresses and towers when replacing the cathedral.

## Upper village and cliff exit

[Open view 10](review.html#10) or compare views 10 to 12 (`Saved/HighCitadel/UpperVillage.jpg`). **Previous pass** refers to the captures in `_Archive/BeforeChasm`. **Earlier terraces** refers to the images in `_Archive/BeforeTerraces02`. **First blockout** refers to `_Archive/BeforeTerraces`. Enter the shelter from the market, pass the hearth, and leave through the uphill gate. Turn left to rejoin the market and continue through the covered arch. Above the first four flights are three long flights with 56 steps each. The final six steps lead to an exposed bend between three houses on the left and plots 44 and 57 on the ledges below. The cliff road rejoins the existing trail 277 metres north of the origin.

The framing measurements (`Saved/HighCitadel/VillageFraming.csv`) project 18 landmarks into the 1152 by 648 captures. Positive offsets point right or down. The reference positions were estimated by hand. Use the comparison viewer to judge the silhouettes and how much of each landmark is visible. The village survey (`Saved/HighCitadel/village_survey.json`) also records the smallest estimated horizontal clearance between a 42 cm radius capsule and the stair post caps along the two test lines, each 1.5 m from the centre.

The **Hide the cathedral** option in 07 and 10 compares two captures of the same scene. Only the component list for the transient capture changes. In **Split slider** mode move the divider across the skyline. The saved map retains the cathedral. The gate at eye level (`Saved/HighCitadel/Cathedral/GateEye.png`) uses a 1.75 m eye height.

The ground profile, plots and northern ridge are in `village_ground.py`. The standalone script rebuilds the local heights and mask from `Saved/HighCitadel/_Archive/BeforeVillage`. Use the full bake for ridge edits so the basalt and trees follow the new elevations. Run `village_meshes.py` in Blender after a standalone ground edit. Run `run.ps1 village` to reapply the Landscape and path mask, update the village actors and record the camera views. Include `-RefreshCliffs` after changing the ridge. This also reimports the basalt and pine assets. Rebuilding replaces the generated actors and unapplied changes to the heightfield.

Use `run.ps1 check` to verify the saved actors, centre path, lane edges and outpost. It checks the tread height in three places on each step and at intervals across the landings. Run `village_survey.py` with NumPy to check the heightfield boundaries, measure wall and roof spacing, project the gallery and regenerate the plot list. The roof calculation uses conservative rectangular projections for the six house kits. The castle and towers are excluded. The camera positions and footprints are inferred from painted perspectives.

Check houses 35 and 68 together when replacing the greyboxes. Their walls are 1.555 m apart. The estimated gap between the eaves is only 0.165 m. The latest measurements are in the village survey (`Saved/HighCitadel/village_survey.json`).

The saddle behind the falls frames the distant crest in views 08 and 11. The survey checks the approach through 277 m north and the summit path from 581 m north against the previous route. The waterfall and the intervening path share the new gorge terrain. The background crest joins the range mesh beyond the northern Landscape boundary. The local cloud mesh recedes through the pass so the far ridge remains visible as the player approaches. Rebuild with `bake.py` and `run.ps1 village -RefreshCliffs` to update both the Landscape and the northern range. `run.ps1 shadows` is an offscreen diagnostic. It compares shadows from the scenery and buildings with shadows from the whole map and exits without saving any changes.

## Gorge and ascent

[Open view 13](review.html#13) or compare 13 to 15 (`Saved/HighCitadel/Chasm.jpg`). **Previous pass** uses the captures in `_Archive/BeforePass02`. **Before the cliff walk** uses `_Archive/BeforePass`. See the crossing at walking height (`Saved/HighCitadel/Crossing.jpg`) in six temporary cameras placed 1.75 m above the traced floor.

Follow the iron railing along the west cliff. The path passes in front of the upper falls and turns north toward the watchtower. Turn right inside the tower at 57 m east, 450 m north. Cross the arch through the eastern gate at 105.4 m east. Turn left onto the switchbacks and climb from 274 m to 335 m. The final bridge begins at 230 m east, 581 m north and leads to the cathedral terrace.

`pass_ground.py` shapes the Landscape and route after `chasm.py`. The waterfall ribbons came from `falls.py` via `bake.py`; `waterfall.py` replaced them in the polish round of Step 4. The tower, paved ledges, rails and crags come from `pass_meshes.py` and `pass_details.py` via `village_meshes.py`. The bridge and eastern gate use the adjoining geometry from `crossing_meshes.py`. The tower is a separate greybox with its origin at floor level.

Use `run.ps1 travel` for the offscreen Play in Editor test. It runs the project player character at normal jog speed with a fixed simulation step. It positions the character once at the west road at 277 m north and applies movement input over the chasm bridge and through the citadel gate to the upper terrace at 676 m north. It uses a unique save profile and no changes to the map. See the movement report (`Saved/HighCitadel/travel.json`) for the actual capsule size, waypoint positions, times and maximum errors in metres.

The editable Landscape renders with Nanite. Saving the Landscape builds its Nanite components, which can make a full terrain rebuild take several minutes. `run.ps1 mountains -RefreshCliffs` updates the heights, trail texture and waterfall and builds the Landscape. `run.ps1 mountains` by itself only updates the rendering data. The read-only `check` mode reports saved components and shadow flags under `terrain_renderer` in `checks.json`.

Run the full bake, then `run.ps1 pass -RefreshCliffs` for terrain changes, and `waterfall.py` again if the rock behind the falls moved. After an edit confined to the bank heights, `SM_WeepingFalls` and `SM_V_PassRock`, use `run.ps1 pass -RefreshBank` to reuse the walk and tower. For changes limited to the new upper road meshes, run `village_meshes.py` in Blender and use `run.ps1 pass`. This also refreshes the three cameras, mist and surface materials. After exporting the village meshes, `run.ps1 outcrops` updates the exposed cliffs, snow and rocks without modifying the terrain or paving. Use `run.ps1 passlight` to change the cloud and stone materials alone. Run `run.ps1 check` to verify the saved level. The east bank test samples the ground at 130 positions between the first stair runs. The west ledge and mountain crossing tests trace both sides of the travel lane at 1.03 m from the centre. The CSV in `Saved/HighCitadel/Cathedral` measures the visible pixels that change in the upper part of the frame after excluding only the cathedral components.

## Chasm bridge and citadel gate

[Open view 16](review.html#16) or compare 16 to 18 (`Saved/HighCitadel/Citadel.jpg`). **Previous pass** uses the captures in `_Archive/BeforeCitadel`, taken before this stage. Views 13 to 15 offer the same set as **Before the citadel**. See the route at walking height (`Saved/HighCitadel/CitadelWalk.jpg`) in nine temporary captures from `check.py` between the top of the alpine stairs and the courtyard.

From the top of the alpine stairs the route runs west along the landing and north to the bridgehead. It crosses the chasm on a diagonal iron truss bridge, climbs eleven risers into the gatehouse, passes through the vaulted porch and takes its seven-step staircase onto the upper terrace. It rejoins the old road at 681 m north. The ground north and east of the terrace is left for views 19 to 21. `HCW_EastBellKeep` stays out of the map, and `citadel.py` and `check.py` both assert this.

`citadel_ground.py` shapes the terrain between about 109 and 290 m east and 534 and 766 m north. It covers the landing, the rock needle east of the bridgehead, the cut that opens the valley west of the cathedral plateau, the promontory under the gate and terraces, the ravine under and beside the bridge, and the grading under the route. `village_ground.town()` calls it and saves the heights it replaces as `Saved/HighCitadel/CitadelBase.npz`. `pass_meshes.py` lays out the older pass crags against those heights, so their random shapes stay the same, and drops the 79 pieces that would stand in the new terrain. `citadel_meshes.py` runs at the end of `pass_meshes.py`. It builds `SM_V_CitadelBridge`, `SM_V_CitadelGate` (gatehouse, porch, terraces, loggia and courtyard), `SM_V_CitadelRock` (crags and firs, no collision) and `SM_V_CathedralFront`, a Gothic front on the south face of the cathedral greybox that stays inside its silhouette. It also writes the lamp positions to `citadel_lights.json`. Each building is a separate function, so it can be replaced on its own. Material index 21 in `village.hlsl` is the rusted bridge iron.

After the full bake, `run.ps1 citadel` applies the heights and path mask and reimports `SM_V_AscentWalk`, `SM_V_PassRock` and `SM_Basalt` (hidden on the map since Step 4). Set `HC_CITADEL_REIMPORT` to change that list. It rebuilds the Fell, Crags and greybox materials and the pass lighting, replaces the citadel actors, lights and cameras 16 to 18, gives the cathedral greybox the masonry finish and runs `check.py` after saving. The upper-walk lighting terms in `editor.py` now fade out between 840 and 880 m north, so they reach the citadel. `layout.py` builds the citadel through `citadel.py` in place of the old crown bridge, gate and gallery blocks. `run.ps1 check` traces both lane edges across the citadel at 1.03 m from the centre and measures every riser on the gate and porch stairs.

## Upper terrace, cloister and throne hall

[Open view 19](review.html#19) or compare 19 to 21 (`Saved/HighCitadel/Throne.jpg`). **Previous pass** uses the captures in `_Archive/BeforeThrone`, taken with the old greybox crown. The people in paintings 20 and 21 and the player are not modelled.

From the top of the porch stairs the route turns east onto the overlook (painting 19): a balcony on the bastion with a loggia, a lamp post and iron railings above the eastern valley. It climbs north up the cloister walk (painting 20), through the open doors and into the throne hall (painting 21): a nave with clustered piers, side aisles with a forge, a map table, shelves and chests, a fire pit with rugs, banners and a dais with the throne under three traceried lancets. `east_valley.py` shapes the valley below the overlook and `bake.py` applies it. `citadel_ground.py` holds the route up to the hall.

`throne_meshes.py` builds everything in Blender (`blender -b --factory-startup --python throne_meshes.py`, about 40 s): `SM_TH_Overlook`, `SM_TH_Cloister`, `SM_TH_Hall`, `SM_TH_Iron`, `SM_TH_Props`, `SM_TH_Soft`, `SM_TH_Firs`, `SM_TH_Forest` (the valley firs, Nanite) and `SM_TH_Mist` (mist banks, low cloud, haze and an overcast backdrop for view 19, faded out away from the overlook). Vertex colours carry snow (R), wetness (G) and grime (B); snow is traced against the roofs, so it lies only where the sky reaches and drifts in from open sides. It writes the lamps and fill lights to `throne_lights.json` and the textures it paints (rug, banners, maps, cloud) next to the meshes.

`run.ps1 throne` imports the PolyHaven texture sets and the meshes, builds the `M_TH_*` materials, rebuilds Fell and Crags, places the lights and cameras 19 to 21, saves and captures those three views with Lumen (`LUMEN_VIEWS` in `check.py`). `layout.py` calls `throne.py` in place of the old crown greybox. The cloister and hall are on lighting channel 1 with their own shadowed copy of the sun, so the map's shadowless fill light does not reach inside. The east turret of the cathedral spirework now starts on the hall's aisle roof (`village_meshes.py`); `run.ps1 throne` reimports `SM_V_Spirework`. `ground.hlsl` and the ambient terms in `editor.py` give the eastern valley (east of 262 m, north of 430 m) dark rock with snow on ledges only.

Order after a full bake: `moor_meshes.py` and `gate_meshes.py` (Blender), `refresh`, `citadel`, `throne`. `run.ps1 probe` renders test shots without saving (`probe.py`).

## Town finish (paintings 07 to 18)

The village, the cliff exit, the gorge, the ascent and the citadel keep their geometry from `village_meshes.py`, `pass_meshes.py` and `citadel_meshes.py`; this pass gives them real surfaces, rock over the steep terrain, dressing and a storm sky. Three Blender scripts write to `Saved/HighCitadel`, then `run.ps1 town` brings everything in:

- `town_meshes.py` (`blender -b --factory-startup --python town_meshes.py`, a few minutes; `HC_ONLY=Plot0,Refuge,...` for some): reads each `SM_V_*.fbx` and writes `SM_VX_*.fbx` with one material slot per surface (Stone, Dressed, Oak, Slate, Plaster, Window, Shutter, Iron, Lamp, Snow, Canvas, Fire, Dark, Far, IceRock, Paving, Pine, Crag, Flags, Slabs, Track, BridgeIron; the citadel meshes take Keep* slots) and vertex colour R snow (up-facing faces open to the sky, by BVH rays; how much by metres north), G wetness (most in the gorge spray), B grime at wall feet or moss on the crags. Run it after any change to `village_meshes.py`, `pass_meshes.py` or `citadel_meshes.py`.
- `town_props.py` (about 20 s): `SM_TP_Rock_<region>` rock skins over the steep Landscape faces the cameras see (GorgeW and GorgeE for 13 and 14, Exit for 12, Ascent for 15, Northwest for the massif left of 16 and 17): the heightfield block is voxel remeshed, its steep faces kept and pushed out into layered, faceted crags (Voronoi chunks, strata, joints; the Northwest skin adds ribs and gullies with snow streaks), held back within 4 m of the route, no collision. `SM_TP_Props` (cart, barrels, crates, sacks, log stacks for 07 and 08; crates, bedrolls, sack and barrel in the refuge of 10, off the hearth walk), `SM_TP_Drifts` (snow banked along the street kerbs) and `SM_TP_CitadelSky` (the overcast dome for 16 to 18).
- `village_meshes.py`: the refuge vault now springs at 2.3 to 2.8 m, so camera 10 sees its ribs.

`run.ps1 town` (`town.py`) imports the PolyHaven sets under `Textures/PolyHaven` (castle_wall_slates, cobblestone_floor_001, roof_slates_03 and white_rough_plaster are new), builds `M_VX_Surface` (world-space triplanar, so the non-uniformly scaled house plots keep square stones; snow from vertex colour or flat tops, `GorgeSnow` thins it in the gorge, wetness, grime, moss; `Amb` scales the map's emissive ambient from the albedo, as in `M_RG_Surface`), `M_VX_Glow` (leaded panes, lamps, fire) and the `MI_VX_*` instances in `/Walkthrough/Town`. It imports every `SM_VX_*` and `SM_TP_*` whose FBX is newer than the saved asset (`HC_TOWN_FORCE` reimports all), puts the new meshes on every actor that shows an `SM_V_*` mesh and copies their slot materials, gives the cathedral greyboxes `MI_VX_KeepBlock`, spawns the dressing in **HighCitadel/Town** and rebuilds the skies. editor.py runs `town.py` after the layout, village, pass, passlight, outcrops, citadel and throne modes, so a rebuild keeps the finish.

Before deleting or reimporting a mesh `town.py` collects the actors that use it: a force-deleted static mesh leaves every actor that showed it empty, and that is saved with the map. Custom HLSL in these materials samples with `Texture2DSample(T,TSampler,uv)`: `T.Sample` does not compile for the ray-tracing hit shaders.

The sky domes from the village up (`VillageSky` 07 to 14, `HighClouds` 15, `CitadelSky` 16 to 18, all from `town_sky.hlsl`, dark blue-grey over the lower village and heavier grey from the gorge up) are translucent with fogging off: they sit 500 m and more away, where the height fog covered three quarters of the cloud. Each dome shows only while the camera is in its stretch of the route (editor.py, by `Eye.y`), and draws first (`translucency_sort_priority` -100) so mist cards stay in front.

### Second finish pass (paintings 00b to 21)

A later pass pushed every view closer to its painting. The scripts before it are kept in `Saved/HighCitadel/Backup_Before4h`.

- **Cameras** (`cameras.py`; `town.py` moves the `HCW_View_*` actors to match and rewrites `views.json`): 00b now stands west of the lower village looking NNE (-75, -20, 200, bearing 20, pitch 10, FOV 52), with the village below, the citadel in the gorge and the dark cliffs. 15 turns 4.5 degrees right so the tower stands at the left edge. 16 and 17 look up at the cathedral (pitch 11 and 8.5). 20 stands on the cloister steps (238.6, 686.6), turned 14 degrees towards the open arcade.
- **Ground** (`ground.hlsl`, `M_Fell` and `M_Crags`, which `town.py` rebuilds): steep faces north of -25 m (not the east valley, the streets, the path or the snowy ascent) become dark rock with snow on ledges and in gullies (`walls`). The street haze (`townLight` in `editor.py`) and `coldAir` apply only to cameras within 40 to 70 m of the street, so 00b keeps its contrast.
- **House kits**: the 15 greybox plots that had no house (19 to 23, 27 to 31, 55, 56, 65 to 67) get a textured `SM_VX_Plot*` kit (`House_NN_Kit`, BlockAll); their body, gable and chimney boxes are hidden and their plinths take KeepBlock.
- **Massif and spire** (`town_props.py`): the Northwest skin has broken ledge bands and patchy snow in a darker `CliffFar` instance with ambient; the gorge skins carry less snow. A new `Spire` skin covers the crown rock behind the cathedral, whose Landscape faces drew diagonal beams in 16 and 17. `nwFace` in `editor.py` thins the haze on the massif, cathedral and spire for cameras north of 400 m.
- **Mist** (`SM_TP_Mist`, `MI_TH_TownMist`, a child of `MI_TH_Mist` at twice its brightness): 37 cards over the open chasm west of the stairs, the far ones low and dense, the near ones tall veils in front of the massif. They turn to camera 16 and stay left of the cathedral. Each card must be over open ground 40 m or more from any face, or the depth fade of `M_TH_Mist` hides it.
- **Overlook mist (19)**: `town.py` sets `MI_TH_Mist` Density to .5 (the town's `MI_TH_TownMist` keeps 1), and `throne_meshes.py` keeps the scattered cards below 430 m. The forested valley now shows between the banks, as in the painting.
- **Massif snow (16, 17)**: broad noise zones on the Northwest skin carry snowfields over the gentler ground in some places and leave bare rock in others, so the ledge snow no longer lines up in columns.
- **Gorge sky (12 to 15)**: `town_sky.hlsl` darkens the cloud deck over the gorge to storm grey.
- **Citadel sun**: `town.py` gives `HCW_TH_IndoorSun` (the channel 1 sun of the citadel meshes) a 12 degree source angle at 80 % intensity, for soft overcast shadows in 19 to 21.
- **Flames**: the `M_VX_Glow` flame shading runs from a hot yellow base to deep orange tips, and `MI_VX_Fire` glows at 5 instead of 10, so the braziers of 08 and 10 no longer clip to white.
- **Moor mist (01 to 03)**: in `moor_meshes.py` the wisps over the water of 01 are at 45 % and the banks on the far water at about 40 % of their old density, so the loch mirrors the rock and the peaks. The bank along the right-hand shore stays. The nearest cloud over the woods of 02 and 03 is at about 60 %, so the trees show through as painted. Rebuild with Blender `moor_meshes.py`, then `run.ps1 moor`, then `run.ps1 town`.
- **Valley cloud for 00b** (`SM_TP_ValeMist`, `M_TP_ValeMist` built by `town.py`): 46 cards in the gorge between the village and the citadel, turned to camera 00b, kept off the citadel itself. The material shows them only while the camera is within about 60 m of 00b, so 12 to 14 in the gorge do not see them; its depth fade is 18 m.
- **Cathedral** (`SM_TP_Gothic`): buttress pinnacles, two front spires, the crossing spire, eave parapets with small pinnacles and lit lancets with mullions. `town.py` hides the 36 stepped `M_Roof` caps it replaces and gives the nave roofs `KeepRoof`. `KeepBlock` is darker.
- **Skies**: `HighClouds` is retired (mask 0) and `CitadelSky` covers north 437 to 645 (15 to 18). Above north 540 `town_sky.hlsl` paints a paler, broken overcast. In `throne_meshes.py` the haze sheets round the overlook now fade out at their top edge, which drew a curved line across the sky of 19. `MI_TH_Haze` is darker. `MI_TH_Sky` keeps the values from `throne.py`, because a darker sky turned the peaks into pale cut-outs.
- **Far peaks of 19** (`eastV` in `ground.hlsl`, also on `SM_NorthernRanges` through `M_Crags`): less snow above 700 m and in the gullies. Thinner or capped height fog and less aerial perspective were tried for their pale look and changed nothing useful, so `town.py` keeps the fog and atmosphere as `cameras.py` sets them. A full check reloads the saved map, so a fog or atmosphere change must go through `modify()` and `set_editor_property`; the runtime setters are not saved.
- **Lower village**: two fire baskets with warm lights for 08 (`town_props.py` writes `town_lights.json`, `town.py` spawns `Brazier_*`).
- **Overlook, cloister and hall** (overrides in `town.py` after the `throne` mode): the loggia of `HCW_TH_Overlook` takes `MI_TH_*Out` children with an emissive fill of 4. `MI_TH_Floor` is darker with half snow, so the balcony and cloister read as wet flags under slush. `MI_TH_Ashlar` is darker. `MI_TH_Needle` firs carry some snow. `MI_TH_Glass` glows (emissive 14), and two cold `HallDaylight` lights (600 cd) stand under the north windows of the hall (21). They need lighting channels 0 and 1, because `throne.py` puts the indoor meshes on channel 1 only.
- **Hall props** (`throne_meshes.py` `furnishings`): crates and a chest by the east piers, a barrel, a writing table with candles by the west piers and two candle stands beside the fire pit. `check.py` keeps a walk at x 235.9 clear, so the table stops 0.7 m short of it.
- **Citadel court** (`court` in `ground.hlsl`): the Landscape of the court in 18 is laid with large flagstones under patchy snow.

To rebuild after this pass, run `blender ... town_props.py`, then `blender ... throne_meshes.py` and `run.ps1 throne` (only if the throne meshes changed), and `moor_meshes.py` with `run.ps1 moor` (only if the moor meshes changed), then `run.ps1 town`. Run `town` last, because it reapplies the `MI_TH_*` overrides that `throne` resets.

## Local tools

The level opens without the generator. The scripts depend on this workstation's Blender 5.2 and two editor plugins under `Saved/`, HCCheckpoint and HCPolish. Generated inputs, logs and captures go under `Saved/HighCitadel`. Keep the map, its World Partition external actors and objects, both HLOD layer assets and the Walkthrough Content folder together.

**Helper plugins.** The C++ source of both is tracked in `SourceArt/WorldTools`. After changing the copy in `Saved/`, copy the changed files back there, or Git won't have them. To restore HCCheckpoint on another computer:

1. Copy `SourceArt/WorldTools/HCCheckpoint` to `Saved/HighlandPhase3A/Plugins/HCCheckpoint`.
2. Beside `Plugins`, add the small project it is built with. `HCStage.uproject`:
   ```json
   {"FileVersion":3,"EngineAssociation":"5.8","Plugins":[{"Name":"HCCheckpoint","Enabled":true},{"Name":"PythonScriptPlugin","Enabled":true},{"Name":"Water","Enabled":true}]}
   ```
   and `Source/HCStageEditor.Target.cs`:
   ```csharp
   using UnrealBuildTool;
   public class HCStageEditorTarget : TargetRules {
    public HCStageEditorTarget(TargetInfo target) : base(target) { Type = TargetType.Editor; DefaultBuildSettings = BuildSettingsVersion.Latest; IncludeOrderVersion = EngineIncludeOrderVersion.Latest; }
   }
   ```
3. Close Unreal (Live Coding blocks the build) and run `Build.bat HCStageEditor Win64 Development "-Project=<repository>/Saved/HighlandPhase3A/HCStage.uproject" -NoHotReload -NoUBA`. `Build.bat` is in the engine's `Engine/Build/BatchFiles`. `RunUAT BuildPlugin` doesn't work: it asks for a Category on every function.
4. **HCPolish** the same way: copy it to `Saved/HighCitadel/PolishStage/Plugins/HCPolish`, name the project `HCPolishStage` (plugins HCPolish, PythonScriptPlugin and Niagara; target `HCPolishStageEditor`), and build that. `run.ps1` loads both.

* Run `bake.py` with Blender in background mode to generate the elevation, path mask, meshes and plot positions. `lake_survey.py` uses NumPy to compare the terrain, route and plots with the original blockout. `survey.py` checks the broader climb.
* With the editor closed, `run.ps1 terrain` followed by `run.ps1 layout` creates the map from the bake. Rebuilding replaces generated content. Preserve manual edits first.
* `run.ps1 refresh` reapplies terrain and materials, replaces scenery, lights, moor ruins and cameras, and captures the result. After a full import, `run.ps1 lake` skips reimporting the shared range, water, distant forest, waterfall, twin peak and cliff meshes. Use `refresh` if any of those have changed.
* `run.ps1 detail` rebuilds the materials and reimports the seven scenery meshes generated in `lake_meshes.py`. It leaves the existing heights, path and reflection textures, cameras, lighting and layout in place. Use this only for changes limited to those meshes and materials.
* `run.ps1 check` reopens the saved map and writes the collision report and captures without saving the world. The verification process uses `-NoTextureStreaming` so that the first shots include full-resolution Landscape height textures. This leaves project and normal editor settings unchanged. Each composition is rendered over multiple frames to allow Nanite streaming. The check records detail levels for the shore components and tests all 22 cameras for position, direction and field of view, the main sun and fill priorities, house count, cliff foundations and the main route. It uses visibility traces and clearance samples, without running a pawn through Play in Editor.
* `review.ps1` exports paired reference sheets. The HTML viewer also works directly from the individual captures.
