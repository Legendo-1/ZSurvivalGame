# Step 1: lighting rig, sky, fog and grade (Biome 1)

> Part of the realism track in [WORKFLOW.md](../WORKFLOW.md#realism-track-from-21-december-2026). It follows the [realism rules](../../../ENVIRONMENT_WORKFLOW.md#realism-rules-decided-21-december-2026). Written 21 December 2026.
> Values marked *start* are first guesses, to be tuned against the reference images. They aren't locked.
> **Done 21 December 2026:** rig built, camera-keyed tricks stripped, tuning pass, Kevin's PIE check and benchmark (below). The retired actors were deleted (`run.ps1 strip` with `HC_STRIP=purge`).

## Goal

Keep the mood of the 22 walkthrough views with one real lighting rig that the player sees in PIE from anywhere. The reference is the "now" column of `Saved/HighCitadel/SecondPass.jpg`, next to the paintings in `ConceptArt/Walkthrough/`. Today much of that mood comes from camera-keyed and capture-only tricks (listed below), so a player walking the map sees something else. Every later step (landscape material, scanned assets, architecture) is judged under this rig.

## Before starting

- Step 1 works in `/Game/Maps/Biome1_HighlandCitadel/HighCitadel_Biome1`, **the Biome 1 map** (decided 21 December 2026). It is built by the scripts in `SourceArt/Biome1_HighlandCitadel/Walkthrough/` (see its README). `L_HC_Phase3A_Test` is frozen as the legacy Gate 2 reference: don't change it.
- When Step 1 started, the walkthrough work was not committed, so it was backed up first (`Saved/HighCitadel/Backup_*`). It was committed with Steps 1–3 on 22 December 2026.
- Copy the current 22 captures to `Saved/HighCitadel/_Archive/BeforeStep1/` as the reference.

Coordinates below are walkthrough coordinates (`cameras.py`): metres, x east, y north, z up. Unreal units are centimetres with y flipped.

## What has to go

All paths are under `SourceArt/Biome1_HighlandCitadel/Walkthrough/`.

| Trick | Where | What it does | Replace with |
|---|---|---|---|
| `BOUNCE` emissive ambient | `editor.py` (`BOUNCE`, `bounce_for()`), reused by `moor.py` | Adds sky light, valley mist and cloud as emission on every surface material, switched by camera y (`south`, `valleyLight`, `sightRange`) | Sky light, Lumen GI, height fog, local fog volumes |
| Camera-window terms in surface materials | `editor.py`: `townLight`, `upperLight`, `lowerStreet`, `defile`, `nwFace`, `highWalk`, `ascent`, the sky masks near lines 256–268, the pine frost near line 328. `ground.hlsl`: `distant`, `bank`, `fromValley`, `coldAir` | Haze, cold air and light that exist only while the camera is in one area | Fog volumes and one grade. Fades by distance alone (`grit`) may stay |
| Skies per stretch of the walk | `CloudCanopy`, `ValleySky`, `VillageSky`, `HighClouds`, `CitadelSky` (`editor.py`, `clouds.hlsl`, `town_sky.hlsl`), `HCW_TownClouds`, `HCW_Pass_HighClouds`, the overlook sky cylinder and haze sheets (`throne_meshes.py`) | A different sky depending on where the camera stands | One sky dome |
| Mist that exists for one camera | `M_TH_Mist` (`OVERLOOK` in `throne.py`), `M_TP_ValeMist` (`town.py`, view 00b), moor and river mist (`HOME` in `moor_meshes.py` and `gate_meshes.py`, `near` in `moor.py` and `rivergate.py`), `chasm_mist.py` (camera y window) | Cloud that fades out when you leave the review point | Local fog volumes. Cards only where they hold up from every side and fade by distance alone |
| Painted lake reflection | `M_Loch` on `SM_LochAndRiver`: `loch.hlsl`, plus the `Loch` branch of `bounce_for()` in `editor.py` | The reflection is painted into the base colour: a hard-coded sky gradient and cloud veil, and ridges ray-marched from `T_LochRelief`. On top of that comes a `BOUNCE` emissive, roughness 0.32, opaque. It won't reflect the new dome | A **lean** water surface for the RTX 2070 (decided 21 December 2026): an opaque, dark, smooth material (roughness about 0.03–0.08) with procedural ripple normals. It reflects the dome and the ranges through the normal Lumen reflections. No ray-traced translucency, no refraction, no Single Layer Water |
| Fill sun | `HCW_CloudLight` in `cameras.py`: a second directional light, 2.55 lux, no shadows | Fake sky fill | Sky light intensity |
| Citadel sun on lighting channel 1 | `HCW_TH_IndoorSun` (`throne.py`, softened in `town.py`); the `TH_*` meshes take channel 1 only | A second sun just for the citadel | The one sun with Lumen. The hall's fill lights stay as real lights on channel 0 |
| Emissive fills on surfaces | `MI_TH_*Out` (emissive 4), the `Amb` parameters (`rivergate.py` and the town materials) | Brightens surfaces without any light | Real light and the grade |
| Capture-only settings | `check.py` and `probe.py`: fixed exposure (EV100 1), Bloom and Eye Adaptation off, views 01–18 without Lumen, `LUMEN_VIEWS` exposure biases for 19–21 | The captures differ from the game | Captures through the map's post-process with Lumen |
| Engine default sky cubemap | `HCW_Overcast` uses `/Engine/MapTemplates/Sky/DaylightAmbientCubemap` | Generic sky light | A captured-scene sky light that captures the dome |

**Check for "done":** production material code may use the camera only inside `distance(camera, pixel)`. Search the HLSL and the Python material code for `Eye.x`, `Eye.y`, `Eye.z`, or `CameraPositionWS` used outside a distance, and for `distance(E, float3(` with a constant point. None may remain.

## The rig

One script builds it (replacing the light part of `cameras.py`) in the folder `HighCitadel/Light`.

| Actor | Settings (*start*) | Notes |
|---|---|---|
| `HC_Sun` (directional light) | Movable, 3–4 lux (now 3.4), slightly cool white (6500–7000 K), pitch −34° and yaw −135° as now, source angle 2–5° for soft overcast shadows, atmosphere sun light on, volumetric scattering 1 | WORLD_DESIGN_DOC §7 asks for 18–25° elevation. Compare both against the paintings |
| `HC_SkyDome` | An inverted sphere of about 20 km radius on the map centre, with the opaque unlit material `M_HC_SkyDome` flagged *Is Sky*, no shadows, always loaded. The far ranges (`SM_NorthernRanges`, `bake.py`) end about 8.4 km from the centre, and the cameras stay within about 1 km of it | Panorama: start from a Poly Haven sky-only HDRI (CC0): `kloofendal_overcast_puresky`, `snow_field_puresky` or `overcast_soil_puresky`. Grade it darker and colder in the material (Tint, Exposure, Rotation, horizon haze). Where a view needs the paintings' heavy cloud masses, paint over the panorama (Gemini). One dome for the whole map |
| `HC_SkyLight` | Movable, source type **Captured Scene** with **real-time capture off** (`bRealTimeCapture = false`). The overcast doesn't change, so it isn't worth a capture every frame on the RTX 2070. The default sky distance threshold (1.5 km) takes in the dome, the far ranges and the atmosphere. Lower hemisphere dark (about 0.02 grey). Intensity tuned until shaded rock reads like the reference | Replaces the default cubemap and the fill sun. **Recapture after every rig change** (the rig script ends with `recapture_sky()`, with the dome loaded). Check in the packaged-build test that the capture holds |
| `HC_SkyAtmosphere` | Kept for aerial perspective and the sun's colour. Its own sky is hidden behind the dome | Remove it if the dome and height fog alone match the far ranges |
| `HC_HeightFog` | **Built (21 December 2026, after the tuning pass): density 0.02, falloff 0.1 (half the density every ~70 m), base 90 m, max opacity 0.8**, start distance 32 m, inscattering colour from the graded sky cubemap `T_HC_Sky` (tint 0.60, 0.67, 0.79), so the far ranges fade into the overcast instead of a flat navy. Second fog layer: density 0.0025, falloff 0.001, 300 m up, a thin veil on the far ranges (UE gives it the same colour). Planned: density 0.027, falloff 0.003, inscattering (0.24, 0.32, 0.43). In the game view the near-flat falloff left the overlook (19) and the overview (00b) under a pale veil; with the fog off 19 showed its dark ridges over the valley mist. A second fog layer for the low valley haze. **Volumetric fog on**, for lamp halos and light shafts. **Fog Cutoff Distance about 18 km** | An opaque material can't turn height fog off, and at this density the fog would cover the dome completely. The walkthrough's town domes had to be translucent with fogging off for this reason. The cutoff leaves only the dome (at least 19 km from any camera) unfogged, while the far ranges (at most about 9.5 km away) stay fogged. Paint the horizon haze into the dome so the two meet without a seam. If the ranges wash out, lower Fog Max Opacity a little (0.9–0.95) rather than thinning the fog. Volumetric fog cost is part of the benchmark |
| Local fog volumes | See the next table. **Built:** `HC_Fog_EastValley` (19; centre 1239, 612, 100 m, radius 1100 m) and `HC_Fog_Chasm` (00b, 12–16; centre 70, 440, 120 m, radius 400 m), height fog only (extinction 0.0015 and 0.0025 per metre, falloff 635 and 500), albedo (0.72, 0.8, 0.92). UE scales a local fog volume by its largest axis, so each is a sphere | Replace the camera-gated mist |
| `HC_Grade` (post-process volume) | Unbound. Auto exposure (histogram). **Built (21 December 2026): min EV100 2.25, max EV100 2.65, compensation +1** (the engine default; 0 made every view about 1.5 EV darker), measured in the game view with Lumen on the views already stripped (01–06). A floor of −0.5 let the eye open the town and the throne room 1–2 EV past SecondPass, so the range stays narrow (planned: min −0.5, max 1.5). The low end lets the eye open up in doorways without a pop, and keeps the bright north lancets of view 21 from clipping. Local exposure as the project sets it. Bloom 0.3–0.5, vignette 0.3, saturation 0.85, shadows slightly cool, highlights slightly warm, film grain off or at most 0.1, Lumen final gather quality 1 | The same volume drives PIE and the captures |
| Interior post-process volumes | **Not built (21 December 2026): not needed.** With Lumen the interiors come out at or above SecondPass without compensation (10 and 07 within 0.5 EV; 20 and 21 brighter, not darker). Planned: bound volumes in the cloister and hall (20, 21), the refuge (10) and the gate passage (07), with exposure compensation in place of the old capture biases. **Blend Radius 3–5 m** on each | The player walks through them. The blend radius stops the exposure from popping at doorways |
| `MPC_HC_Grade` (material parameter collection) | `RockDesat`, `RockTint`, `RockBright`, `FoliageDesat`, `FoliageTint`, `FoliageBright`, `GroundDesat`, `GroundTint`, `GroundBright`, `Wetness`, `SnowLine` | Every master material reads it from Step 2 on |

Lamps, braziers, hearths and lit windows stay real point and spot lights at 2200–2700 K (WORLD_DESIGN_DOC §7), with volumetric scattering 1–3 so they glow in the fog. Keep lantern glass emission low enough not to clip: the lanterns of 18 and 21 render white today, because the light inside each lantern blows out its glass.

## Local fog volumes

Find the exact extents with probes.

| Volume | Where | Judged in views | Replaces |
|---|---|---|---|
| Loch | Just above the water north of view 01 (about 55–65 m) | 01, 02, 03 | Moor mist cards over the water |
| Peat pools | The pools and reeds in front of view 01 | 01 | Moor wisps |
| River gorge | The river below the gate road | 04, 05, 06 | River gate mist cards |
| Lower street | Inside the gate, the lower village street | 07, 08, 09 | `townLight` haze, `coldAir` |
| Weeping Chasm | The chasm and the falls beside the cliff path | 12, 13, 14 | `chasm_mist.py`, the spray haze |
| Chasm below the alpine stairs | West of the stairs | 15, 16, 17 | `SM_TP_Mist` veils |
| Gorge below the citadel rock | Between the village and the citadel | 00b | `SM_TP_ValeMist` |
| East valley | The valley floor below the overlook (bearing about 60° from view 19, 450 m and further) | 19 | Overlook mist cards |

Waterfall spray stays a Niagara job at Gate 6.

**Fog on water.**

- `M_Loch` (`SM_LochAndRiver`) is opaque, so local fog volumes already apply to it. The falls were opaque too (`M_Spray`); since 25 December 2026 they are see-through (`M_HC_Falls`), and get local fog up to 60 m from the camera.
- When either becomes translucent (the new water surface, a translucent falls sheet), turn on the project setting `r.LocalFogVolume.ApplyOnTranslucent` (read at startup, so restart the editor), and keep Apply Fogging on in the material.
- Check both in the captures of 01 and the chasm views.

## Order of work

1. Make `check.py` and `probe.py` capture through the map's post-process with Lumen for every view and no overrides. Capture the 22 views as they stand. This shows what the player sees today, with the old tricks on top of real light.
2. Build the rig and the grade next to the current lights (old lights hidden), and capture again.
3. Strip the tricks one area at a time, capturing after each: moor and loch (01–03, including the new loch water), river gate (04–06), town (07–18), citadel (19–21). Retune fog volumes and the grade, not the surface materials.
4. Delete the old lights, sky cards, gated mist actors and their materials. Keep the review cameras `HCW_View_*`.

Lumen captures need many frames (64 per view for 19–21 today), so a full capture will take longer. Note the new time in the README.

## Findings (21 December 2026)

- **Scene captures run without Lumen here.** Lumen GI and reflections on or off, the reflection method, `r.RayTracing.SceneCaptures 1` and *render in main renderer* all gave identical `SceneCapture2D` images, and a perfect mirror on the loch showed only the sky light. The captures therefore go through the **editor's level viewport** in game view (`editor.viewport_shot`: a transient camera piloted per view, `HighResShot 1152x648`, 96 frames to settle), which renders with Lumen GI and reflections, the map's post-process and eye adaptation. `check.py` uses it for the 22 views (`HC_VIEW_METHOD=scene` falls back to the capture), `probe.py` with `HC_PROBE_VIEWPORT=1`. `run.ps1 check` with the 22 views takes about 2 minutes in all.
- **The emissive fill had to go with the camera windows.** In the game view the `BOUNCE` fill (albedo times about 0.47 as emission on every surface) stacked on Lumen GI and was bounced again by it: every view came out 1–2.4 EV over SecondPass. No surface material has an emissive fill now, except the waterfall spray (`bounce_for('Spray')`, distance only).
- **One sky:** the graded Poly Haven panorama (`sky_grade.py` → `Textures/Sky/HC_Sky_Graded.hdr`, cube `T_HC_Sky`) drives the dome and the height fog's inscattering colour, so the far ranges fade into the overcast.
- **Stages** (`run.ps1 strip` with `HC_STRIP=moor`, `gate`, `town`, `chasm`, `citadel`; captures in `Saved/HighCitadel/Step1_*`): the retired actors (CloudCanopy, ValleyCanopy, TownClouds, Pass_HighClouds, TH_IndoorSun) are hidden in the Outliner folder `HighCitadel/Retired`; TP_CitadelSky is gone (town.py no longer spawns it); the overlook backdrop and haze sheets sit behind the invisible `M_HC_Retired` until `throne_meshes.py` (which no longer builds them) is rerun. After Kevin's PIE check and benchmark the five retired actors were deleted (`HC_STRIP=purge`, list in `Saved/HighCitadel/purged.json`; the 22 captures moved by at most 0.07 EV, which is capture noise). The four old global lights (`HCW_WinterSun`, `HCW_CloudLight`, `HCW_Overcast`, `HCW_Mist`) stay in the map switched off by `rig.py`, because `cameras.py` still spawns them on a `refresh`; they go when `cameras.py` loses them.
- **Tuning pass (21 December 2026, `run.ps1 strip` with `HC_STRIP=rig,tune`; captures in `Step1_10_Tuned`):** layered height fog and the two local fog volumes above; sky light 1.35 tinted (0.86, 0.93, 1.0); `HC_Grade` shadow gain (0.90, 0.96, 1.12); the cloister lanterns 38 cd / 7.5 m and their fills 44 cd / 7 m (were 70/11 and 80/10); the loch's ripples halved and its roughness 0.03–0.05 (was 0.045–0.07). 19 went from +0.78 to +0.49 EV, 00b from +0.87 to +0.61, 20 from +1.34 to +0.83.
- **Still open:** the shaded gorge (04–06) and the town shadows (07–11, 18) moved only a little (04 −0.54); the court (18) and the cloister (20) stay warmer than the paintings; the window glass of the hall (emissive 14), the overlook's sky fill light (`TH_OverlookSkyFill`) and the cool `CloisterSteps` fill at the view 20 camera are light stand-ins that remain.

## Acceptance

- Kevin, in PIE at the three benchmark points, sees the same mood as the captures: dark overcast, a cold palette, warm lamps.
- Each of the 22 captures stays within about ±0.5 EV of its `SecondPass.jpg` "now" image in mean brightness, unless it moved closer to its painting, and has no large clipped or crushed areas. A small script can report both.
- The search above finds no camera-position terms.
- The benchmark below is recorded.

## Benchmark (realism rule 16)

**Target (confirmed by Kevin, 21 December 2026):**

- 60 fps, at most 16.6 ms on the GPU.
- 1080p output with TSR at about 67–75% screen percentage (the Quality mode), on the High scalability preset.
- Measured on the RTX 2070 laptop.
- Medium scalability is the 60 fps floor if combat effects push High over budget.

**How to measure.**

- On that laptop, at that setting (`r.ScreenPercentage 67` and `75`, scalability High), at view 01 (loch), view 08 (village square) and view 19 (overlook).
- Before and after the rig: `stat unit`, `stat gpu`, and the frame time with each switch below changed on its own.

| Switch | How |
|---|---|
| Lumen hardware tracing | `r.Lumen.HardwareRayTracing 1` |
| Lumen software tracing | `r.Lumen.HardwareRayTracing 0` **together with** `r.Lumen.TraceMeshSDFs 1`. `DefaultEngine.ini` sets `r.Lumen.TraceMeshSDFs=0`, which leaves software Lumen only the coarse global distance field, and light leaks through the village, cloister and hall. Mesh distance fields are already generated (`r.GenerateMeshDistanceFields=True`), so the switch works at runtime. If software Lumen is kept, set `r.Lumen.TraceMeshSDFs=1` in `DefaultEngine.ini` |
| Volumetric fog | `r.VolumetricFog 0` / `1` |
| Virtual Shadow Maps | `r.Shadow.Virtual.Enable 0` / `1` |
| Substrate | Project setting `r.Substrate`. It needs a restart and a shader rebuild, so test it last |

`Config/DefaultEngine.ini` has hardware ray tracing, Virtual Shadow Maps and Substrate all on.

### Results (Kevin, RTX 2070 laptop, 21 December 2026)

High scalability, render resolution 1320 × 746 (1080p output at about 69% TSR), hardware ray tracing, Virtual Shadow Maps, volumetric fog and Substrate all on, measured in PIE after the tuning pass. "Game GPU" is the GPU time minus the editor's own UI and primitives (1.52 ms in each reading).

| View | GPU (`stat unit`) | Queue | Game GPU | Lumen | Shadows (VSM) | Volumetric fog | TSR | VRAM |
|---|---|---|---|---|---|---|---|---|
| 01 loch | 16.34 ms | 16.66 ms | **≈ 15.1 ms** | 2.71 ms | 1.65 ms | 0.17 ms | 2.08 ms | 3.62 / 7.07 GB |
| 08 village | 14.33 ms | 14.61 ms | **≈ 13.2 ms** | 2.78 ms | 1.27 ms | 0.16 ms | 1.96 ms | 3.62 / 7.07 GB |
| 19 overlook | 11.71 ms | 11.83 ms | **≈ 10.4 ms** | 2.27 ms | 1.21 ms | 0.16 ms | 1.86 ms | 3.65 / 7.07 GB |

Switches tested on their own, earlier, at the village overlook on Epic:

| Switch | Effect |
|---|---|
| Virtual Shadow Maps off (shadow maps instead) | **+4.53 ms**: shadows 1.75 → 6.28 ms |
| Software Lumen with `r.Lumen.TraceMeshSDFs 1` instead of hardware | **+1.46 ms**: Lumen 5.77 → 7.23 ms |
| Volumetric fog | 0.87 ms on Epic, 0.16 ms on High |
| Substrate off | Not tested: it needs a restart and a shader rebuild, and all three views are already under 16.6 ms |

**Decision (Kevin, 21 December 2026):** hardware ray tracing, Virtual Shadow Maps, volumetric fog and Substrate **all stay on**. All three views fit 16.6 ms; view 01 has the least headroom (about 1.5 ms), so later steps measure there first.

**Warnings seen in the viewport, for Step 3:**

- "Ray tracing geometry: always-resident memory exceeds 20% of the budget (236.98 MiB / 400 MiB)".
- "[VSM] Non-Nanite marking job queue overflow" at view 19.

Both come from the large non-Nanite horizon and range meshes. In Step 3: turn off shadow casting and ray-tracing visibility on the distant horizon and range meshes, and turn on World Partition streaming for the new grids.
