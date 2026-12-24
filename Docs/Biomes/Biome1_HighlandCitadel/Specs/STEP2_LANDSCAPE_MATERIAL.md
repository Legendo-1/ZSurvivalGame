# Step 2: terrain and master landscape material (Biome 1)

> Part of the realism track in [WORKFLOW.md](../WORKFLOW.md#realism-track-from-21-december-2026). It follows the [realism rules](../../../ENVIRONMENT_WORKFLOW.md#realism-rules-decided-21-december-2026). Written 21 December 2026.
> Values marked *start* are first guesses, to be tuned under the Step 1 rig.
> **Done and committed 22 December 2026.** Kevin's PIE check passed and Gemini's review is worked in: [As built](#as-built-21-december-2026) and [Polish pass](#polish-pass-22-december-2026).

## Goal

Replace the procedural ground with a shared master landscape material and a Biome 1 instance. The material uses real textures, shows no visible tiling from 2 to 50 m, carries wet roughness, writes a Runtime Virtual Texture (RVT) and gives each layer a footstep surface.

Step 2 works in `HighCitadel_Biome1`, the Biome 1 map. Its landscape takes its heights from `HighCitadel.r16`, which `Walkthrough/bake.py` writes and `editor.py` applies. Today it uses `M_Fell` (`ground.hlsl`): procedural colour from noise, with no texture samples, no RVT and no physical materials. The older `Ground/M_HC_Ground` blends biome, slope, snow, moisture and wetness, also without textures. It belongs to the frozen legacy map `L_HC_Phase3A_Test` and stays there. The new material replaces `M_Fell`.

## Depends on

- **Step 1:** the rig and `MPC_HC_Grade`, so the ground is judged under real light.
- **Terrain:** the material can be built on today's heightfield and masks.
  - The Gaea terrain (Gate 3) waits until the route in `HighCitadel_Biome1` is walked and locked: Kevin's walk, timing, `stat unit`, locked numbers.
  - In Gaea, use this map's heightfield as the guide, then re-stamp the paths, pads and water beds, so the 22 view compositions and the walkable climb survive.
  - When Gaea arrives the material stays the same, and only the masks are exported again.

## Elevations in `HighCitadel_Biome1`

Measured from `HighCitadel.r16` on 21 December 2026:

| What | Height |
|---|---|
| The terrain as a whole, including the surrounding peaks | 17–902 m. Median 144 m, 95% below 602 m |
| The route | 62 m on the loch shore (view 01) to about 330 m of ground at the citadel (view 16) |
| Citadel buildings and the throne hall (views 16–21) | 341–347 m |

WORLD_DESIGN_DOC §4 used to set snow at 450 m and the treeline at 580 m. Those numbers belong to the legacy layout, which was 1,100 m high with the citadel at 780 m. For this map:

- **Patchy snow from about 130–160 m.**
- **Heavy snow from about 240 m.**
- **Treeline at about 250–280 m.**

The look target agrees with these numbers:

- `ground.hlsl` fades snow in between about 70 and 180 m, with a snowline of about 148 m (±40) on the rock walls.
- The river valley of views 04–06 (104–136 m) shows patchy snow, so sheltered drifts reach down to about 100 m there.

## How layers are placed

The layers can be placed in two ways:

- **(a) Computed in the material** from slope, height and masks everywhere, as `ground.hlsl` does. Every pixel then samples every layer.
- **(b) Written as weightmaps by a script** using the same rules, then imported. Unreal compiles and samples only the layers present in each landscape component. That is usually 3–4 layers instead of 8, and the result can still be painted by hand.

**Use (b).** The script lives with the terrain scripts in `SourceArt/Biome1_HighlandCitadel/`.

- **Inputs:** the heightfield **as it stands in the map**, and masks recomputed from it: slope, flow wetness, scree (`M_HC_Wear_Scree`), deposits, snow, soil moisture, the six biome weights, plus the path and pad masks.
  - Don't reuse the PNGs in `SourceArt/Biome1_HighlandCitadel/Terrain/` as they are. They date from 5 December and belong to the first terrain. The concept-match rebuild baked its own masks to `Saved/HighlandConcept/ue/`, and the walkthrough map has a different heightfield again.
  - HANDOFF.md already notes that `M_HC_Slope` was never regenerated, so stamped paths can render as cliff.
  - Export the current heights from the map first, and recompute every mask from them.
- **Outputs:** one 8-bit weightmap per layer, summing to 1.

Snow and wetness also act on top of the layers inside the material (see below).

## Layers

Rules come from WORLD_DESIGN_DOC §4, with the elevations above. Textures are Poly Haven (CC0), checked against its asset list on 21 December 2026. "In the repo" means already in `SourceArt/Biome1_HighlandCitadel/Textures/PolyHaven/`.

| Layer | Rule | Footsteps | Texture candidates | Tile near / far (*start*) |
|---|---|---|---|---|
| Rock | Slope over 38°, plus bare ridges. Nanite cliff pieces cover slopes over 45° | `PM_Rock` | `dark_rock` (in the repo); test `rock_face_03`, `cliff_side`, `lichen_rock` | 4 m / 20 m, world-aligned on steep faces |
| Scree | 32–38° below cliffs, scree mask | `PM_Gravel` | `gravel_stones`, `rocks_ground_05`, `rocky_trail` | 2.5 m / 12 m |
| Moor turf | Gentle slopes on the moors (01–04) and in the valley | `PM_Grass` | `withered_grass`, `sparse_grass` | 3 m / 15 m |
| Forest floor | Boreal ravines, and later under trees (from the PCG tree density) | `PM_Dirt` | `forest_ground_04` (pine needles), `forest_floor` | 3 m / 15 m |
| Mud and peat | High flow wetness, the fens, path ruts | `PM_Mud` | `brown_mud_02`, `muddy_tracks`, `mud_forest` | 2.5 m / 12 m |
| Snow | Heavy above about 240 m where normal z is over 0.65. Patchy from about 130–160 m up to 240 m (noise and the sheltered-drift mask). Drifts down to about 100 m in the sheltered river valley (views 04–06) | `PM_Snow` | `snow_02` (in the repo), `snow_03` | 3 m / 15 m |
| Shingle (painted) | Loch and river shores | `PM_Gravel` | `dry_river_pebbles`, `river_small_rocks` | 2 m / 10 m |
| Cobble (painted) | Village streets and courts that are Landscape | `PM_Cobble` | `cobblestone_floor_001` (in the repo) | 2 m / 10 m |

The physical materials `PM_*` already exist in `Content/Physics/`. Each layer's Layer Info gets its physical material, so the landscape reports the dominant layer under the player's foot. Check every layer against the footsteps in AUDIO.md.

Download at 2K. Use 4K only for Rock and Snow, and only if close-ups need it. Poly Haven has no heather or black peat ground. If turf and mud don't read as moor and peat under the grade, look on Fab.

## Inside one layer (material function `MF_HC_LandscapeLayer`)

- **Three textures per layer.**
  - `D`: albedo RGB plus height in alpha (BC7, sRGB).
  - `N`: normal XY (**BC5**, Unreal's Normalmap compression).
  - `M`: roughness and AO (**BC1**, Unreal's Masks compression, linear).
  - Don't pack roughness and AO into the normal texture in BC7. BC7 compresses the channels of a block together, so roughness errors would show as blocky highlights on wet rock and mud.
  - Shared wrap samplers, so the 16-sampler limit doesn't apply.
  - Beyond about 30 m the landscape reads the RVT instead (below), so the extra texture costs only close up.
- **Two scales.** A near tile and a far tile (4–5 times larger), blended by camera distance from 15 to 60 m (*start*).
- **Macro variation.** One shared noise texture `T_HC_Macro`, sampled at 40 m and 170 m. It multiplies albedo by 0.85–1.15 and shifts the hue slightly (*start*), which breaks repeats across whole hillsides.
- **Random tiling.** The engine's `TextureVariation` function, on the near scale of Rock and Moor turf only, because it doubles their samples.
- **Height blending between layers** (`LB_HeightBlend`, using the height in `D.a`): grass settles into rock cracks, and snow fills hollows first.
- **Rock on steep faces.** World-aligned projection that picks the X or Y plane by the normal: two planes, not full triplanar. This stops the stretching on cliffs.

## Over all layers

- **Wetness:** from `M_HC_Flow_Wetness`, low ground near water and `MPC_HC_Grade.Wetness`.
  - Albedo × (1 − 0.3 × wet).
  - Roughness towards 0.15–0.30.
  - Puddles where wet is over 0.8 and the slope under 5°: roughness about 0.05 and a flattened normal.
- **Snow:** albedo at most 0.72–0.80 sRGB, never pure white (WORLD_DESIGN_DOC §7). Edges turn to darker, smoother slush.
- **Dark rock:** albedo never below 0.04 sRGB.
- **Grade:** desaturation, tint and brightness from `MPC_HC_Grade` (the Ground values).
- **Distance:** beyond about 150 m, only the far scale and macro variation are used. The far ranges and vista skirt (`SM_NorthernRanges` with `M_Crags`) get a cheap far material in the same colours.

## Runtime Virtual Texture

- An RVT volume over the 2 km landscape, with one RVT asset for base colour, normal and roughness, and one for world height.
- The landscape writes to it. Its own shading reads the RVT beyond about 30 m, which is cheap, and keeps the full layers close up. Settle the switch distance with the benchmark.
- **Not on steep faces.** The RVT is a top-down projection, so on a cliff one texel covers metres of height, and the texture smears down the face.
  - Read it only on gentle and moderate slopes.
  - Across about 32–38° blend to the two-plane world-aligned Rock layer, and use Rock alone above 38°, at every distance. Far away, its far scale is enough.
- Rocks, cliffs and building plinths read it to blend their bottom 0.5–1 m into the ground colour, so there is no hard seam.
- Virtual resolution *start*: about 4–8 cm per texel. Watch the memory in `stat VirtualTexturing`.

## What leaves `ground.hlsl`

- Procedural colours, banding and every camera term go.
- The ideas worth keeping become layer rules:
  - the snow rule;
  - the dark steep walls with snow on the ledges (Rock layer plus snow);
  - the court flagstones of view 18 (painted Cobble layer, or meshes).

## As built (21 December 2026)

**Rebuild**, from `SourceArt/Biome1_HighlandCitadel/Walkthrough/`:

1. `run.ps1 landscape` with `HC_LAND=export`: the map's heights to `Saved/HighCitadel/Ground/land.r16` (identical to `HighCitadel.r16` today).
2. `fetch_ground.py` (all 19 candidate sets, 2K, in `Textures/PolyHavenGround/`; since the polish pass only the 8 in use), `ground_layers.py` (masks and weightmaps) and `pack_ground.py` (albedo + height, macro noise), with Blender's Python.
3. `run.ps1 landscape` with `HC_LAND=textures,weights,material,verify`, then `run.ps1 check`.

**Assets.** Shared, in `Content/Environment/Shared/Landscape`: `M_Landscape_Master`, `MF_HC_LandscapeLayer`, `T_HC_Macro` and the layer textures. Biome 1, in `Content/Maps/Biome1_HighlandCitadel/Landscape`: `MI_HC_Landscape`, `M_HC_FarGround`, the layer infos `LI_HC_*`, `T_HC_GroundMasks`, `RVT_HC_Ground` (6.1 cm per texel) and `RVT_HC_Height` (24 cm).

**Sets chosen.** Rock `rock_face_03` (`lichen_rock` was tested and looks like woven fabric on big cliffs; `dark_rock` is near black), Scree `gravel_stones`, Turf `sparse_grass`, Forest `forest_ground_04`, Mud `brown_mud_02`, Snow `snow_02`, Shingle `river_small_rocks`, Cobble `cobblestone_floor_001` (its AO map is black, so its AO is off). Each layer's tint is computed from the set's mean albedo and the colour `ground.hlsl` gave that surface, which keeps the approved palette.

**Where it differs from the plan above:**

- **Random tiling** is written in the layer function (two offsets picked by the macro noise) instead of the engine's `TextureVariation`. Same cost: twice the near samples, on Rock and Turf only.
- **Height blending** is done in the blend code instead of `LB_HeightBlend` nodes, so snow can fill the hollows of whatever lies under it. A layer a component doesn't have is still compiled out.
- **The Runtime Virtual Texture saves nothing measurable yet** (below). It stays on, for Step 3's ground blending. `Read virtual texture` = 0 in `MI_HC_Landscape` turns the landscape's own read off.
- **`ground.hlsl` stays until Step 3.** The landscape and the far ranges no longer use it, but `M_Crags` (script rocks) and the noise in a few other script materials do. `M_Fell` is deleted (22 December 2026).
- Turf also has heather patches and light and dark grass, set in the instance.

**Checks:**

- **Look:** all 22 views within 0.16 EV of the Step 1 captures (`Saved/HighCitadel/Step2_Final`: `sheetA.jpg`, `sheetB.jpg`, `CloseUps/closeups.jpg`).
- **Footsteps:** right on every layer, read from the cooked collision that the game's footstep trace uses (`HC_LAND=verify`). Editor traces can't tell: they hit an editor-only shape without materials.
- **Layers:** 175 of 256 components use 4 layers or fewer, 52 use 5, 29 use 6 to 8 (mostly valley and town).
- **Cost** (editor viewport, High, same run conditions; compare with each other, not with PIE). Base pass without Nanite, and its ratio to the depth prepass, which cancels the laptop's clock changes:

| View | `M_Fell` | New | New, without the virtual texture read |
|---|---|---|---|
| 01 loch | 2.54 ms (1.29) | 2.33 ms (1.30) | 2.29 ms (1.29) |
| 08 village | 1.67 ms (1.22) | 1.68 ms (1.24) | 1.64 ms (1.23) |
| 19 overlook | 0.62 ms (1.43) | 0.48 ms (1.39) | 0.55 ms (1.37) |

Frames that draw new virtual texture pages add about 0.2–0.4 ms, so moving fast should be checked in PIE.

**Still open:**

- The foreground of 03 still shows more mud than water: the first 10 m of track there climb 14–19 degrees, and water stands only up to about 14 (gone at 17). 02 and 04 have it.
- The weightmap grid is 1 m, so patches smaller than that come only from the height blend.
- `Wetness` in `MPC_HC_Grade` is baked into virtual texture pages: change it at runtime and the distant ground needs its pages refreshed.

## Polish pass (22 December 2026)

From Gemini's review (prompt 14) and Kevin's PIE check:

- **Track water** (02–05): stands in the mud's own low pockets (the height in `T_PH_brown_mud_02_D`), deeper in the two wheel ruts. Full up to 14 degrees of climb, gone at 17, roughness 0.06–0.12, albedo halved, no ambient occlusion on the water. `Track water level` in `MI_HC_Landscape` raises or lowers it. The old rule flooded the flat track at 04 as one sheet; now mud stands up between the pools.
- **Turf** warmer: target albedo (0.120, 0.080, 0.037), was (0.105, 0.076, 0.045).
- **Alpine path above about 250 m** (13–17): the brown at the 16 bridgehead was the moor **turf** layer (39–54% of the path there), not mud; there is no mud layer above 230 m. The path and about 10 m beside it are now dark rock under packed snow.
- **`RockBright` 0.85** (was 1.0) in `MPC_HC_Grade`, now set by `Walkthrough/grade.py`. It reads on the landscape and the far ranges only: cliffs, scree and ranges 15% darker, cobble and shingle about 7%. The script crags (`M_Crags`) don't read it.
- **Physical materials rebuilt.** The map opened with "256 Landscape actors with physical materials need to be rebuilt" because Unreal computes that state on an editor tick, after the script had saved. `HCGroundLib.build_physical_materials()` now runs before every save.
- **Viewport warnings gone** (`Walkthrough/renderflags.py`, run before every save). Measured at view 19 with shadow caching off:

| Change (added up) | Always-resident ray tracing memory (limit 80 MiB) | VSM marking queue overflow |
|---|---|---|
| Before | 236 MiB | yes |
| Far ranges: no shadows, not in ray tracing | 225 MiB | gone |
| Grass, heather, plants, shingle not in ray tracing | 138 MiB | gone |
| Nanite on the 12 rock skins (fallback 12%) | **72 MiB** | gone |

  The memory counts the last LOD of every loaded mesh whose **asset** supports ray tracing; the component's `visible_in_ray_tracing` doesn't change it. That leaves about 8 MiB for new meshes until Step 3 removes old ones. The map has no vista skirt (that belongs to the legacy map).

**Checks:** footsteps right on every layer; 175 of 256 components still use 4 layers or fewer; all 22 views within 0.13 EV of Step 1 (`Saved/HighCitadel/Step2_Final`). Kevin's PIE screenshots of 22 December show the Step 1 ground, so there is **no PIE frame time for the Step 2 ground yet**.

## Acceptance

- No visible tiling from 2 to 50 m. Gemini reviews views 01–05 and close-ups at 03 and 16; Kevin checks in PIE.
- Footsteps are right on every layer.
- Most components use 4 layers or fewer (Landscape layer-usage view).
- The landscape's base-pass cost is measured at the three benchmark points (`stat gpu`, Shader Complexity view) and fits the Step 1 budget.
