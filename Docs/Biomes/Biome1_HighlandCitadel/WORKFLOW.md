# Biome 1 — The Highland Citadel: status and next steps

> Biome 1 follows the shared [ENVIRONMENT_WORKFLOW.md](../../ENVIRONMENT_WORKFLOW.md), which is used for every biome. This file only covers where Biome 1 stands and what Biome 1 needs.
> Updated 21 December 2026: the walkthrough look target is finished, and the realism track (Steps 1–3, specs in [Specs/](Specs/)) is planned and ready for prompt 11. Kevin decided:
>
> - `HighCitadel_Biome1` is the Biome 1 map.
> - The performance target is 60 fps.
> - The renderer features stay on: hardware ray tracing, Virtual Shadow Maps, volumetric fog and Substrate (Step 1 benchmark, 21 December 2026: views 01, 08 and 19 at about 15.1, 13.2 and 10.4 ms of game GPU).
>
> Realism Steps 1 (lighting rig) and 2 (landscape material) are done. Step 3 (organic palette) is built, polished and committed (24 December 2026): scanned rocks, trees and plants in every area, ground snow on trees and rocks, real firs in the chasm, and HLOD. Step 4 ([architecture](#step-4--architecture), the hub map and the moving falls) is done and committed. Playtested and approved in PIE by Kevin on 25 December 2026; formal per-view PIE GPU ms logging deferred (it stays on the lists of Steps 3 and 4).
>
> The open Gate 2 items moved to the new map ([HANDOFF.md](HANDOFF.md) has the legacy greybox checkpoint of 6 December). Biome work is counted in **gates** (see [ENVIRONMENT_WORKFLOW.md](../../ENVIRONMENT_WORKFLOW.md)). "Phase" only means a stage of the whole game's roadmap in [DESIGN.md](../../DESIGN.md).

## Which file does what

| File | What it is | Who changes it | Open it when you ask… |
|---|---|---|---|
| [ENVIRONMENT_WORKFLOW.md](../../ENVIRONMENT_WORKFLOW.md) | The method for every biome: the gates, the roles, the prompt templates | Rarely; Claude Code when Kevin changes the method | "How do we work, and who does what?" |
| [PLAN.md](PLAN.md) | The Gate 1 brief: name, creative decisions, concept-art index, the first roadmap. History and creative direction | Almost never | "What was the original idea?" |
| [WORLD_DESIGN_DOC.md](WORLD_DESIGN_DOC.md) | The spec: every coordinate, height, landmark, sightline and design decision | Claude Code, in the same session as any decision that changes a number | "Where is it, how high, why this way?" |
| **WORKFLOW.md** (this file) | Status by gate, the checklists, and the next prompts with which AI gets each | Claude Code at the end of each session (ticks boxes) | "Where are we and what do I do next?" |
| [HANDOFF.md](HANDOFF.md) | The build log: what was built and measured, how to rebuild and re-check it, and the "paste into a fresh chat" block | Claude Code at the end of each session | "What exactly exists, and how do I rerun it?" or starting a fresh chat |
| [Specs/](Specs/) | Specs for the realism track: [lighting rig](Specs/STEP1_LIGHTING_RIG.md), [landscape material](Specs/STEP2_LANDSCAPE_MATERIAL.md), [organic palette](Specs/STEP3_ORGANIC_PALETTE.md), [architecture](Specs/STEP4_ARCHITECTURE.md) | Claude Code, when a step's plan changes | "What exactly does this step build, and when is it done?" |
| [Walkthrough README](../../../SourceArt/Biome1_HighlandCitadel/Walkthrough/README.md) | How the walkthrough map and its 22 review views are built and captured | Claude Code, with each walkthrough pass | "How do I rebuild or re-capture the views?" |

## What Biome 1 taught us

These lessons are built into the shared workflow:

1. **The numbers came before the play.** Pad heights were locked in the design doc before any terrain existed. From the upper Moraine bench (235 m) to Canyon Pinch (420 m) it is 217 m in a straight line and 185 m up, 40° on average. From Canyon Pinch to Crown Spire (780 m) it is 301 m and 360 m up, 50° on average. No terrain can be walked at those angles. The ascent stalls in the water and ground checkpoint test come from the design, not from a bug, and only paths, switchbacks, stairs and the lift can solve them.
2. **Verification measured the wrong things.** Sub-millimetre seams and byte-exact heights were proved, but walking the route and the sightlines were tested late, and they failed.
3. **The terrain looks procedural.** The shaded relief shows box-shaped pads with vertical cuts, tube-like river channels, straight parallel basalt ribs and horizontal/vertical banding. The concept map is organic. The plan named Gaea, but a Python-only route was used.
4. **The order got mixed up.** Terrain import and water were finished before the route was greyboxed. They stay, but they get re-checked after Gates 2 and 3.

## Status by gate

Checked against the files in the project, not just the handoff. The map and materials were made by Codex between 01:38 and 16:12 on 5 December.

| Gate | Status | What exists / what's missing |
|---|---|---|
| 0 Setup | Done | World Partition map `Content/Maps/Biome1_HighlandCitadel/L_HC_Phase3A_Test`, Water and PCG plugins on, surface types Rock, Mud, Grass, Cobble and Water with borrowed footstep sounds (see AUDIO.md). Committed and tagged `biome1-gate0` |
| 1 Brief and concept | Done | WORLD_DESIGN_DOC.md, biome map, 10 concept images. Its numbers count as a draft until Gate 2 |
| 2 Playable greybox | **In progress** | Rebuilt on 6–7 December to match the concept paintings (WORLD_DESIGN_DOC.md §2A, HANDOFF.md "Concept-match rebuild"): new terrain, water, vista and far ranges, and a `CG_` greybox in `L_HC_Phase3A_Test`, with the eight painting cameras placed in the level. The Gate 2 `G2_` greybox and stamped routes were replaced. That map is now **frozen as the legacy reference**. The open items move to `HighCitadel_Biome1`: Kevin's walk, timing, `stat unit`, edges, lock numbers |
| 3 Natural terrain | Not started | Heightmap and 12 masks made with Python. They work as constraints, but the look must be redone |
| 4 Water | Done early | 2 lakes, 6 river reaches, `M_HC_SurfaceWater`. Weeping Chasm sheet needs a final check. Re-check after Gate 3 |
| 5 Light, assets and materials | **In progress** | Realism track Steps 1–3 below, specs in [Specs/](Specs/). Step 1 (lighting rig) is done and benchmarked. Step 2 is done: `MI_HC_Landscape` replaced the procedural `M_Fell`, with real textures, a Runtime Virtual Texture and a physical material per layer. Step 3 is done except the frame times per view in PIE (deferred, 25 December 2026): all areas are dressed with Poly Haven and Fab scans, with HLOD to 2,500 m ([STEP3_ORGANIC_PALETTE.md](Specs/STEP3_ORGANIC_PALETTE.md)) |
| 6 Dress the critical path | Started | The Weeping Falls have moving water, spray and mist (25 December 2026, with Step 4). Rocks, trees and lights of the walkthrough came with Steps 1–4; what the levels' gameplay needs is still open |
| 7 Architecture and gameplay | **In progress** | Realism track Step 4 below. All buildings of the walkthrough and the hub map are built from our own kits. Playtested and approved in PIE by Kevin on 25 December 2026; formal per-view PIE GPU ms logging deferred. Of the gameplay, only the doors between the biome and the hub work |
| 8 Expand | Not started | — |

### Two maps

**Decided 21 December 2026: `HighCitadel_Biome1` is the Biome 1 map.**

- **`L_HC_Phase3A_Test`**: the Gate 0–2 map. **Frozen as the legacy Gate 2 reference:** don't change it, and don't build new work in it. It holds the concept-match terrain of 6–7 December, the `CG_` greybox, the eight concept cameras, the Gate 2 routes and measurements, `M_HC_Ground` and `M_HC_SurfaceWater`.
- **`HighCitadel_Biome1`**: the Biome 1 map, first built as the walkthrough (13–21 December). Its terrain spans 17–902 m. The route climbs from 62 m on the loch shore to about 330 m at the citadel, and the citadel buildings stand at 341–347 m. It follows the journey paintings in `ConceptArt/Walkthrough/` with its own heightfield (`Walkthrough/bake.py`). It has 22 review cameras `HCW_View_00b` to `HCW_View_21`, and is dressed with Blender-script meshes and materials until it matches the paintings (final sheet `Saved/HighCitadel/SecondPass.jpg`). Committed 22 December 2026 with realism Steps 1–3.

The walkthrough is a **look target**, not a shippable build. Its mood relies on camera-keyed material tricks, an emissive "ambient" on every surface, and captures with their own exposure and no Lumen, so the player in PIE doesn't see what the captures show. The realism track rebuilds that look with real light and real assets, in `HighCitadel_Biome1`.

What this means:

- The open Gate 2 items (walk, timing, `stat unit`, edges, lock) are done in `HighCitadel_Biome1`.
- Gaea (Gate 3) uses its heightfield `HighCitadel.r16` as the guide.
- WORLD_DESIGN_DOC.md §4 elevations are rescaled to it: patchy snow from about 130–160 m, heavy snow from about 240 m, treeline about 250–280 m. Its other coordinates are rewritten when the route is locked.

## Biome 1 checklists

### Gate 0 — finish setup
- [x] Enable the **PCG** plugin in `ZSurvivalGame.uproject`.
- [x] Add the missing physical surface types. The design uses Rock, Mud, Grass, Cobble and Water. The project only has Concrete, Dirt, Glass, Gravel, Leaves, Metal, Sand, Slush, Snow and Wood. Decide the mapping and update AUDIO.md footsteps to match. These are shared by all biomes.
- [x] Add `__pycache__/` to `.gitignore`.
- [x] `PHASE_3B_VIEWS.jpg` is referenced in the handoff but isn't in the folder. Regenerate it or remove the link. (Link removed: Gate 2 makes new views.)
- [x] Commit the map, `Content/__ExternalActors__/Maps/Biome1_HighlandCitadel`, `Content/Maps/Biome1_HighlandCitadel`, `Biome1_HighlandCitadel/`, `SourceArt/Biome1_HighlandCitadel/`, `ENVIRONMENT_WORKFLOW.md` and the Water/MCP changes in `.uproject` and `DefaultEngine.ini`.

### Concept match (6–7 December 2026)
- [x] Rebuild terrain, water and greybox from the paintings (`SourceArt/Biome1_HighlandCitadel/Concept/`). The eight concept cameras are placed in the level as `CG_Concept View NN`.
- [x] Far ranges on every horizon, vista skirt to 24 km.
- [ ] Kevin reviews `Saved/HighlandConcept/ue/sheet_ue.png` and `sheet_ue2.png` against the paintings, and decides on the conflicts listed in WORLD_DESIGN_DOC.md §2A.
- [ ] Re-place the cable cage and winch for the new layout (the Gate 2 positions belong to the old one).

### Gate 2 — make the route walkable

The ticked items were done in the legacy map `L_HC_Phase3A_Test`. The open ones are now done in `HighCitadel_Biome1`, along its walkthrough route (views 00b–21), and their coordinates are rewritten for it.

- [x] **Moraine upper bench → Canyon Pinch:** 185 m up, so about 400 m of path at 25° (320 m at 30°). Switchbacks along the cliff beside the Weeping Chasm, as in concept 04. *Route A: 486 m stamped, steepest 28.0°, then the low bridge onto the pad.*
- [x] **Canyon Pinch → Crown Spire:** 360 m up, so about 770 m of path at 25° (620 m at 30°). Switchbacks, stairs, a bridge or tunnels. The pulley lift is a shortcut on top of this, not the route itself. *Route B: causeway, 691 m of switchbacks (steepest 29.7°), then a viaduct across the cleft and a cliff stair to the forecourt at the cathedral front. The lift became a one-span cable cage.*
- [x] **Cloven Tooth summit:** a blocking volume, or a small standable top if players should reach it. *Neither: no walkable ground connects to within 60 m of either peak, so nothing is needed. Re-check after Gate 3.*
- [x] **Greybox buildings** at real heights: gate towers, village blocks on the three terraces, watchtower, Citadel and its terrace.
- [ ] **Arrival and travel points.** Mark where players arrive from the hub (the Outer Highlands Trail at (1450, 700) is the current test start) and the fast-travel points: the Bonfire Outpost on Terrace 2 and the Citadel. Walk from each one. *Marked, plus the Pinch lantern, and a PlayerStart at the trail. Harness walks pass through the lantern and end in the Citadel courtyard. Still to do: walk out from each point yourself.*
- [ ] **Edges.** Biome 1 is its own map, reached through the hub or fast travel. Check that every edge of the 2 km area ends in a natural barrier. In WORLD_DESIGN_DOC.md, the "border to Biome 2" (§6) and the "road east to future biomes" (§4) become a visual road that ends at a barrier or a travel point.
- [x] **Re-run the five sightlines** from WORLD_DESIGN_DOC.md §5 with the greybox in place. For each one that fails: move the camera point, lower a rim, or rewrite that line. Write down the choice. *Choices are in WORLD_DESIGN_DOC.md §5.*
- [ ] **Time the walk** from the Outer Highlands Trail to the Crown terrace.
- [ ] **Performance baseline:** `stat unit` on the RTX 2070 laptop at three points.
- [ ] **Lock** the final numbers in WORLD_DESIGN_DOC.md. Also fix the river crossings there: the handoff moved them to (990, 740) at the gate and (1110, 1020) at the village, but the design doc still says (940, 740).

### Gate 3 — natural terrain
- [ ] **Pick the terrain tool. Recommended: Gaea, run by Kevin, with Python for the constraints.** Gaea's erosion gives the gullies, talus fans, ridges and layered cliffs the concept art shows, which the Python terrain only imitates. Python stays for everything that must be exact: Claude Code re-stamps the pads, routes and water beds over the Gaea output and re-runs every check. (Editions per QuadSpinner's order and download pages, 6 December 2026:)
  - **Community (free):** try it first. Same nodes, but export is capped at 1024 × 1024 (about 2 m between samples on our 2 km map, half our resolution) and it is **non-commercial only**, so terrain made with it can't ship in the game.
  - **Indie ($99, revenue under $100K):** the one to buy if you like the result. Commercial use, builds up to 8192 × 8192, the free Gaea2Unreal bridge. No command-line automation, so Kevin runs Gaea in its window.
  - **Professional ($199):** adds automation, which would let Claude Code run the Gaea builds itself. Not needed.
  - Gaea 3 was a release-candidate beta with export disabled at the end of November (release announced for 4 December). Check whether it is out before buying; Gaea 2 is supported through 2027.
  - Other options: sculpting and erosion in UE over the import, or a better Python pipeline. Both are weaker on the look.
- [ ] Pads with natural benches or retaining walls instead of vertical cuts; channels with varied width, undercut banks and gravel bars; basalt ribs as an irregular spine; remove the banding.
- [ ] Re-run `verify_terrain.py`, the Gate 2 walk, the sightlines and the water beds.

## Realism track (from 21 December 2026)

Decided on 21 December 2026, after Kevin asked how to make the walkthrough look real: stones with poor shapes and repeating textures, trees that all look alike, and hard building edges. The rules are in [ENVIRONMENT_WORKFLOW.md](../../ENVIRONMENT_WORKFLOW.md#realism-rules-decided-21-december-2026). The order is light first, then ground, then organic assets, then architecture. Each step is judged in PIE and against the 22 review views, with the paintings and `SecondPass.jpg` as the target.

| Step | Spec | Depends on | Model |
|---|---|---|---|
| 1 Lighting rig, sky, fog, grade, benchmark | [STEP1_LIGHTING_RIG.md](Specs/STEP1_LIGHTING_RIG.md) | Nothing. It can start now | Opus 5.5 |
| 2 Master landscape material (and later the Gaea terrain) | [STEP2_LANDSCAPE_MATERIAL.md](Specs/STEP2_LANDSCAPE_MATERIAL.md) | Step 1. Gaea also needs the route in `HighCitadel_Biome1` walked and locked | Opus 5.5 |
| 3 Organic palette and PCG | [STEP3_ORGANIC_PALETTE.md](Specs/STEP3_ORGANIC_PALETTE.md) | Step 1, Step 2's ground layers, Kevin's approval of the list | Opus 5.5 for the master materials and PCG, Sonnet 5.5 for imports |
| 4 Architecture | Gate 7, realism rules 13–15: modular Highland kit on 2 trim sheets, bevels, decals. Phases 4a (lower village), 4b (upper village, gate, abbey, chasm) and 4c (citadel, hub map). Spec: [STEP4_ARCHITECTURE.md](Specs/STEP4_ARCHITECTURE.md) | Steps 1–3, the hub decision (made) | Opus 5.5 |

### Step 1 — lighting rig (done 21 December 2026)
- [x] Commit or back up the walkthrough work. Copy the current captures to `Saved/HighCitadel/_Archive/BeforeStep1/`.
- [x] Captures through the map's post-process with Lumen, no capture-only settings (the editor's level viewport: scene captures run without Lumen here).
- [x] Build the rig (as built: EV100 2.25–2.65 and no interior volumes, see the spec's findings):
  - one sun;
  - the 20 km sky dome, with the height fog's cutoff at about 18 km so the dome isn't fogged;
  - a captured-scene sky light with real-time capture off;
  - height fog with volumetric fog, and local fog volumes;
  - the unbound post-process volume (min EV100 −0.5, max 1.5);
  - `MPC_HC_Grade`;
  - interior post-process volumes with a 3–5 m blend radius.
- [x] Remove the camera-keyed tricks area by area (moor and loch, river gate, town, citadel), including the painted loch reflection (`M_Loch`). The search for camera-position terms comes back empty. The retired actors are deleted.
- [x] Benchmark at views 01, 08 and 19, at the target setting: Lumen software tracing (with `r.Lumen.TraceMeshSDFs 1`) against hardware tracing, volumetric fog, Virtual Shadow Maps, Substrate.
- [x] **Kevin:** frame-rate target confirmed:
  - 60 fps, at most 16.6 ms on the GPU;
  - 1080p with TSR at about 67–75% (Quality), High scalability, on the RTX 2070 laptop;
  - Medium is the floor if combat effects push High over budget.
- [x] **Kevin:** decide which renderer features stay: hardware ray tracing, Virtual Shadow Maps, volumetric fog and Substrate all stay on (results in the spec).
- [x] **Kevin:** the mood holds in PIE at the three benchmark points.

### Step 2 — landscape material
- [x] Download the Poly Haven ground sets listed in the spec (2K).
- [x] Recompute the masks from the current heightfield and write the layer weightmaps, with this map's elevations: patchy snow from about 130–160 m, heavy snow from about 240 m.
- [x] Build `M_Landscape_Master`, `MF_HC_LandscapeLayer`, `MI_HC_Landscape`, the Runtime Virtual Texture volume, and a physical material per layer.
  - Normals in BC5, roughness and AO in BC1.
  - No RVT on slopes over 38°: use the world-aligned rock there.
- [x] Retire `M_Fell`: off the landscape and no longer built.
- [x] Delete the unused `M_Fell` asset (22 December 2026, PIE check passed) and the 11 unused ground sets.
- [ ] Delete `ground.hlsl` once Step 3 replaces the script rocks (`M_Crags`).
- [x] Footsteps right on every layer. Cost measured in the editor: level with `M_Fell` (spec, As built).
- [x] No visible tiling from 2 to 50 m (Gemini, prompt 14; Kevin in PIE). Gemini's three tweaks are in: track water, warmer turf, stone and snow on the alpine path, darker cliffs (spec, Polish pass).
- [x] Physical materials rebuilt, so the map opens without the landscape warning.
- [ ] PIE frame time at views 01, 08 and 19 with the Step 2 ground (Kevin). The screenshots of 22 December show the Step 1 ground. *The Step 3 PIE test below covers this: tick both together.*

### Step 3 — organic palette
- [x] **Kevin:** approve the shopping list in the spec (Fab packs claimed and added, 23 December 2026).
- [x] Test map `L_HC_AssetTest`: every Poly Haven rock, dead wood and the fern stand-in under the Step 1 rig, on real Biome 1 ground; cost measured.
- [x] **Kevin:** approve the look of views 01–03 in PIE (22 December 2026, with the Poly Haven rocks, before the Fab packs).
- [x] Master materials `M_HC_Rock`, `M_HC_Bark`, `M_HC_Foliage`, the ground blend through the virtual textures, and `SOURCES.md`.
- [x] PCG graphs for the three passes and the exclusion, driven by one mesh table (spec, As built). All of them run in the test map.
- [x] Swap the Fab trees and plants into the mesh table, then switch passes 1 and 3 on (Step 3b, 23 December 2026).
- [x] Step 3c: Kevin's review of Step 3b worked in (snow on trees and rocks, no summer alder, natural outcrops, fuller pines, real firs in the chasm).
- [x] **Kevin:** review Step 3b (23 December 2026). The five fixes are worked in and measured in the editor (spec, Results of Step 3c).
- [x] PCG area by area: moor, river gate, town and gorge edges, citadel (Step 3b). Treeline at about 250–280 m; the citadel terrace firs are placed by hand.
- [x] Fix the two viewport warnings from the Step 1 benchmark: 236 → 72 MiB always-resident ray tracing memory (limit 80), no VSM overflow (`renderflags.py`, STEP2 spec, Polish pass).
- [x] Two runtime grids:
  - the main grid (128 m cells, 256 m range) for ground cover and small props;
  - `Trees_Cliffs` (about 400–512 m range) for trees, boulders and cliffs, with HLOD beyond.
- [x] HLOD for `Trees_Cliffs` out to 2,500 m (Step 3c). Rebuild it after every new planting: `run.ps1 hlod`.
- [x] Delete the replaced script meshes of the moor: `SM_MR_Wood`, `SM_MR_Slabs` and `SM_LochStrata` (22 December 2026, after Kevin's PIE check of views 01–03; copies in `Saved/HighCitadel/Backup_MoorMeshes_Deleted`).
- [x] Delete the 11 script meshes Step 3b replaced (Step 3c, on Kevin's word; Git has them in `d8bdc62`).
- [x] Sources, licences and tiers written down: Fab Standard (Personal or Professional) or CC0 only (`SourceArt/Environment/Shared/SOURCES.md`).
- [x] No Fab files in the public repository: `.gitignore`, and `check_staged.py` before every commit.
- [ ] **Kevin: the Step 3 PIE test.** Log the numbers in the [spec](Specs/STEP3_ORGANIC_PALETTE.md#pie-test-to-fill-in). *Deferred on 25 December 2026: Kevin approved the look and the frame rate in play, and the numbers per view come later.*
  1. Open `HighCitadel_Biome1` and play in a new window at 1920 × 1080, on the RTX 2070 laptop, plugged in.
  2. In the console, in this order (the first command resets the second):
     - `Scalability 2` (High; the editor stays on High afterwards)
     - `r.ScreenPercentage 70` (renders at about 1344 × 756)
     - `stat unit`
     - `stat gpu`
  3. Go to each view, wait about 10 seconds until streaming and shaders settle, and write down the GPU time. The commands teleport to the review cameras; the game camera then stands a little behind that point.

     | View | Teleport |
     |---|---|
     | 01 loch | `BugItGo -31000 89300 6400 -2.65 -105.6 0` |
     | 04 valley | `BugItGo -2150 35700 10435 1.7 -90.6 0` |
     | 08 village square | `BugItGo 114 -1100 15660 14.5 -99.12 0` |
     | 19 overlook | `BugItGo 23220 -65680 34500 -6 -27 0` |

  4. HLOD at 512 m. `BugItGo` leaves the character floating: type `Walk`. Then walk from 01 towards 04 and watch the far trees and cliffs as they come within about 512 m. They should swap without popping, flashing or changing colour.
     - `wp.Runtime.HLOD 0` should make the far trees and cliffs vanish, `wp.Runtime.HLOD 1` should bring them back. If nothing changes, HLOD isn't loading in play.
     - Loose boulders under 1.5 m only show within 512 m. That is on purpose; note it if it bothers you.
  5. On the same walk: no neighbouring trees or rocks that read as copies, and no visible edge where the ground cover starts.
  - **Pass:** at most 16.6 ms GPU at all four views, and no visible pop-in. Subtract the editor's own UI from the GPU time (1.52 ms in the Step 1 test).

### Step 4 — architecture
Spec: [STEP4_ARCHITECTURE.md](Specs/STEP4_ARCHITECTURE.md). Three phases, each reviewed before the next starts.

**Phase 4a, lower village (07–10):**
- [x] Hub decision recorded: the Throne Hall becomes its own map.
- [x] Map and external actors backed up to `Saved/HighCitadel/Backup_BeforeStep4`.
- [x] Trim sheets, `M_HC_Arch_Master`, `M_HC_Arch_Window` and `highland_kit.py`.
- [x] Meshes built in Blender: 15 street houses, 6 shared houses for the 29 plots behind, covered bridge, hearth refuge, streets, props.
- [x] Meshes imported and placed, old `SM_VX_*` actors replaced on 07–10, rebuild guard tested.
- [x] Checks (`run.ps1 check`, 0 problems), GPU time (at most +0.88 ms), ray tracing memory (28.5 MiB), 1080p captures and `sheet_07-10.jpg` in `Saved/HighCitadel/Step4a_Village/`. Numbers: [As built](Specs/STEP4_ARCHITECTURE.md#as-built-phase-4a).
- [x] Tripo props in place of the stand-ins, and a cooler, tighter street light (evening of 24 December). List, licence and credits of all models: [Tripo README](../../../SourceArt/Biome1_HighlandCitadel/Architecture/Tripo/README.md).

**Phase 4b, upper village, gate, abbey and chasm (02–07, 11–15), night of 24–25 December 2026:**
- [x] Upper village houses and turning stairs (11–12).
- [x] Outer gate, towers and viaduct (04–07).
- [x] Moor abbey ruins (02–03).
- [x] Chasm watchtower and bridges (12–15), the crags as closed rock, mist in the chasm.
- [x] Same checks, captures and sheet as 4a. Numbers: [As built](Specs/STEP4_ARCHITECTURE.md#as-built-phase-4b).

**Phase 4c, citadel and hub (16–21), 25 December 2026:**
- [x] Cathedral, iron bridge, gate, porch and court (16–18), overlook (19), cloister with the closed portal door (20).
- [x] The citadel shows complete from far away (00b, 07–10, 15) without popping: always loaded, kept cheap by Nanite. HLOD of the trees and cliffs rebuilt.
- [x] View 19: real conifers and worn mountains in the eastern valley.
- [x] `Hub_ThroneHall` as its own map (21): hall, light rig, player start, travel marker, and the door to the cloister.
- [x] `SM_TH_Hall`, its indoor props and its lights are out of `HighCitadel_Biome1` (Kevin asked for that on 24 December, once the hub map passed its checks). Copies: `Saved/HighCitadel/Backup_AfterStep4b`.
- [x] Checks of both maps (0 problems), cost, all 22 views, sheets and close-ups in `Saved/HighCitadel/Step4_Final/`. Numbers: [As built](Specs/STEP4_ARCHITECTURE.md#as-built-phase-4c).

**For the whole step:**
- [x] **Kevin's review of the look, and his walk in PIE** (both maps). Playtested and approved in PIE by Kevin on 25 December 2026; formal per-view PIE GPU ms logging deferred.
- [x] Committed on Kevin's word, 25 December 2026, together with the polish round below.
- [ ] Deferred: GPU time in PIE, `stat unit` at 08, 16 and in the hub, together with the Step 3 test above.
- [ ] The travel stone in the hub (gameplay code, not made yet). The door works, see below.

**Polish round, 25 December 2026** (Kevin's list; numbers: [As built](Specs/STEP4_ARCHITECTURE.md#as-built-polish-round)):
- [x] Moor path between 01 and 02: natural banks in place of the spikes. Only 3 of the 256 landscape tiles changed.
- [x] Carved peaks behind the village and the citadel (00b, 08, 16).
- [x] The Weeping Falls move, with foam, spray and mist (12–14), for 0.3 to 0.7 ms.
- [x] The great door between the cloister and the throne hall works in both directions, tested in the real game (`run.ps1 gametest`).
- [x] Also fixed: floors without collision in front of the great doors, and holes in the cliffs of 12–17.
- [x] `Tripo/Processed/` is out of Git: the commit adds 1.49 GB to Git LFS, down from about 2.1 GB.
- [x] README and its pictures show Step 4.
- [x] Checks of both maps, cost and captures: `Saved/HighCitadel/Step4_Polished/`.

## Hub decision: the Throne Hall is its own map

**Decided by Kevin, 24 December 2026.** The Throne Hall (view 21) becomes **its own small, fast-loading hub map**, `/Game/Maps/Hub_ThroneHall`. It is still the Citadel's Throne Room: players enter it through the grand portal door at the end of the cloister (view 20), with a short load.

- **Why:** players start in the hub and fast-travel from it. They don't load 2 km of mountain on every visit, and the hub's frame time doesn't depend on Biome 1's.
- **Before the first climb:** players start in the hub, so it is reachable before they have climbed to the Citadel.
- **Built on 25 December 2026** (Phase 4c, `run.ps1 hub`). The old hall is out of `HighCitadel_Biome1`; the closed portal door and the outside of the hall stay there. View 21 is taken in the hub map.
- **The great doors work** (25 December 2026): `HC_Door_ToThroneHall` in the cloister and `HC_Door_ToCloister` in the hall open the other map ([MULTIPLAYER.md](../../Systems/MULTIPLAYER.md#doors-to-other-levels)). **Still to make:** the travel stone, a marker with a tag now (`HC_FastTravel_Anchor`).
- This settles the old difference between [DESIGN.md](../../DESIGN.md) (the hub is its own small static level) and [WORLD_DESIGN_DOC.md](WORLD_DESIGN_DOC.md) (the hub is the Throne Room): it is both.

## Next steps: what to prompt, and to which AI

Codex is not in this list on purpose: since Gate 2, **Claude Code is the only one that edits the project**. ChatGPT/Codex reviews plans (you paste them), Gemini/Antigravity reviews screenshots and makes art, and you play, decide and commit. The draft terrain, import and water were built by Codex before this workflow.

| Gate | Claude Code | ChatGPT / Codex | Gemini / Antigravity | Kevin |
|---|---|---|---|---|
| 2 Greybox (finishing) | Sonnet 5.5: lock the numbers, tick the gate | — | Screenshot review vs concepts 01, 03, 04, 05 | Walk, time, `stat unit`, screenshots, commit |
| 3 Natural terrain | Opus 5.5: plan, guide images, Gaea recipe, re-stamp, import, verify | Review the plan | Shaded relief and overhead vs the concept map | Run Gaea, walk the route again |
| 4 Water re-check | Sonnet 5.5 | — | — | Look at it in play |
| 5 Light, assets and materials (realism Steps 1–3) | Opus 5.5 for the rig, the master materials and PCG, Sonnet 5.5 for imports | Second opinion on the material graph | Review the shopping list in STEP3; tiling and look reviews | Check the mood in PIE, record the benchmark and choose the renderer features, approve and buy the list |
| 6 Dress the critical path | Opus 5.5: cliff kit, PCG tuning, light and fog per area, optimization | Review the PCG plan | Ground-level screenshot review | Profile on the RTX 2070 laptop |
| 7 Architecture | Opus 5.5 with the Blender kits | Review the plan | Concept paint-overs | Review each phase; the hub is [decided](#hub-decision-the-throne-hall-is-its-own-map) |

Steps 1–4 below are done. Continue at step 5.

**1. Claude Code — Sonnet 5.5: Gate 0** *(done)*
> Read Docs/ENVIRONMENT_WORKFLOW.md and Docs/Biomes/Biome1_HighlandCitadel/WORKFLOW.md. Do the Gate 0 checklist for Biome 1: enable the PCG plugin, add `__pycache__/` to .gitignore, and propose a mapping for the missing physical surface types (Rock, Mud, Grass, Cobble, Water) and the Docs/Systems/AUDIO.md footsteps, but wait for my yes before changing them. Then show me git status and the commit you'd make for the Highland Citadel work. Don't commit until I say so. Tick the boxes when done.

**2. Claude Code — Opus 5.5: Gate 2 plan** *(done)*
> Read Docs/ENVIRONMENT_WORKFLOW.md, Docs/Biomes/Biome1_HighlandCitadel/WORKFLOW.md, WORLD_DESIGN_DOC.md and HANDOFF.md, and look at concept images 01, 04 and 05. Plan Gate 2 for Biome 1: the switchback routes from the upper Moraine bench to Canyon Pinch and from Canyon Pinch to Crown Spire (grade 25–30°), the summit fix, and greybox boxes for the buildings at real heights. Keep all five pad cores, the three Moraine terraces and the water beds. Give me the plan as a short list with coordinates and path lengths, plus anything you'd change in the design. Don't build anything yet.

**3. ChatGPT — 6.2 High: review the plan** *(done)*
Paste the plan from step 2 with the "review a plan" prompt in ENVIRONMENT_WORKFLOW.md. Bring the answer back to Claude Code.

**4. Claude Code — Opus 5.5: build the greybox** *(done, including the front approach to the Citadel)*
> Here is the review: [paste]. Update the plan where you agree, and tell me where you don't. Then build the Gate 2 greybox in L_HC_Phase3A_Test, re-run the five sightlines, and update the handoff. Stop before Gate 3.

**5. You:** walk the whole route in PIE at normal speed, take screenshots from the five sightline points and time the walk.

**6. Gemini — strongest model: review**
Use the "screenshot review" prompt in ENVIRONMENT_WORKFLOW.md with concept images 01, 03, 04 and 05 and your screenshots. Here the main question is silhouettes and framing, not textures.

**7. Claude Code — Sonnet 5.5:** lock the numbers in WORLD_DESIGN_DOC.md, tick Gate 2 and update the handoff.

**8. You: try Gaea Community (free).** Install it and follow a beginner mountain-and-erosion tutorial for an hour, to judge whether you like working in it before step 9 asks you to.

**9. Claude Code — Opus 5.5: Gate 3 plan**
> Read Docs/ENVIRONMENT_WORKFLOW.md, Docs/Biomes/Biome1_HighlandCitadel/WORKFLOW.md (Gate 3) and HANDOFF.md, and look at concept images 00, 01, 06 and 09 next to TerrainRelief.png. Plan Gate 3 with Gaea: which guide images you export for me, the node recipe I build step by step, what I export, and how you re-stamp the pads, routes and water beds and re-check everything. Don't change the map yet.

**10. ChatGPT — 6.2 High:** review the Gate 3 plan, then back to Claude Code to build it with you running Gaea.

### Realism track prompts

Step 1 doesn't wait for steps 5–10 above: their walk, timing and lock now happen in `HighCitadel_Biome1` (prompts 5 and 7 apply to it). The map decision is made. Before prompt 11, commit the walkthrough work, or let prompt 11 back it up first.

**11. Claude Code — Opus 5.5: Step 1, lighting rig**
> Read Docs/ENVIRONMENT_WORKFLOW.md (realism rules), Docs/Biomes/Biome1_HighlandCitadel/WORKFLOW.md (realism track) and Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP1_LIGHTING_RIG.md. Back up the walkthrough as the spec says. Then switch the captures to the game's post-process with Lumen and capture the 22 views as they stand. Build the rig and grade, then remove the camera-keyed tricks area by area (moor, river gate, town, citadel), capturing after each. Keep the look of SecondPass.jpg. Report the brightness check per view, and anything that lost its look. Don't commit.

**12. You:** look at it in PIE at views 01, 08 and 19. Run the benchmark switches from the spec with `stat unit` and `stat gpu` on the RTX 2070 laptop, at 1080p, TSR 67–75% and High. Software Lumen always goes with `r.Lumen.TraceMeshSDFs 1`. Then decide which renderer features stay, against the 60 fps target.

**13. Claude Code — Opus 5.5: Step 2, landscape material**
> Read Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP2_LANDSCAPE_MATERIAL.md. Download the listed Poly Haven ground sets, recompute the masks from the current heightfield, write the layer weightmaps, and build the master landscape material, its Biome 1 instance, the Runtime Virtual Texture and the physical materials. Retire M_Fell. Capture the 22 views and close-ups at 03 and 16. Don't commit.

**14. Gemini — strongest model: tiling and palette review** of the step 13 captures against the paintings, with the "screenshot review" prompt. Then review the shopping list in Specs/STEP3_ORGANIC_PALETTE.md: fill in exact Fab products for each search term that meet its acceptance rules, with links and prices.

**15. You:** approve the list, and claim or buy the Fab items.

**16. Claude Code — Opus 5.5: Step 3, organic palette** (done 24 December 2026, except the PIE test)
> Read Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP3_ORGANIC_PALETTE.md, As built. The Fab packs are in Content/[folder]. Check them against the acceptance rules, give them instances of our master materials, put them in DT_HC_Biome1_Palette (and ROWS in step3_pcg.py), and generate all passes in L_HC_AssetTest first. After my yes, switch passes 1 and 3 on for the moor, build HLOD for Trees_Cliffs, then do the river gate (04–06). Don't commit.

**17. Claude Code — Opus 5.6: Step 4, Phase 4a** *(done, 24 December 2026)*
> Read Docs/ENVIRONMENT_WORKFLOW.md (realism rules 13–15), Docs/Biomes/Biome1_HighlandCitadel/WORKFLOW.md and Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP4_ARCHITECTURE.md. Build Phase 4a: the shared trim sheets, M_HC_Arch_Master, highland_kit.py and the lower village (07–10). Check the Tripo credits first, and make at most 6 models. Run the checks, capture 00b and 07–10 at 1080p, and build the comparison sheet. Don't commit.

**18. You:** clear the Tripo plan and credits, and start the night run of 24 December. *(done)*

**19. Claude Code — Opus 5.6: Step 4, Phase 4b** *(done, 25 December 2026)*
> Read Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP4_ARCHITECTURE.md (As built, Phase 4a) and SourceArt/Biome1_HighlandCitadel/Walkthrough/README.md. Apply my review notes on 4a: [paste]. Then build Phase 4b with the same kit and materials: upper village (11–12), outer gate and viaduct (05–07), moor abbey ruins (02–03), chasm watchtower and bridges (13–15). Back up the map first, use the rebuild guard, and run the same checks and captures. Don't commit.

**20. Claude Code — Opus 5.6: Step 4, Phase 4c** *(done, 25 December 2026)*
> Read Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP4_ARCHITECTURE.md. Build Phase 4c: the citadel (16–20) with the same kit, and Hub_ThroneHall (21) as its own map behind the portal door. Leave SM_TH_Hall in HighCitadel_Biome1 until I have seen the hub map. Don't commit.

**21. You:** look at the sheets in `Saved/HighCitadel/Step4_Final/` and `Step4_Polished/`, and walk both maps in PIE (Step 4, "For the whole step"). *(done, 25 December 2026)*

**22. Claude Code — Opus 5.6: Step 4, review and commit** *(done, 25 December 2026)*
> Read Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP4_ARCHITECTURE.md (As built, Phases 4b and 4c and the polish round, and "Open after Step 4"). Apply my review notes: [paste]. Run the checks of both maps, then run check_staged.py and commit Step 4 as I say. Leave the frozen L_HC_Phase3A_Test, its 17 assets and the .uproject out.
