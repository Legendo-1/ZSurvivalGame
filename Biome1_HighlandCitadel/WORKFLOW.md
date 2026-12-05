# Highland Citadel — Revised Workflow (v2)

> Replaces the workflow split in [PLAN.md](PLAN.md) and the original ChatGPT environment workflow from Phase 3B onward. The design itself ([WORLD_DESIGN_DOC.md](WORLD_DESIGN_DOC.md)) and the finished terrain and water work stay.
> Written 5 December 2026, at the Phase 3B checkpoint ([PHASE_2_HANDOFF.md](PHASE_2_HANDOFF.md)).

## Why change the workflow

Phases 1–3B delivered a lot: a clear design, concept art, a reproducible terrain pipeline, a World Partition map, water and a ground material. Three problems in how the work is done are showing up now:

1. **The numbers came before the play.** Pad heights and positions were locked in a document before any terrain existed. The straight line from the upper Moraine bench (235 m) to Canyon Pinch (420 m) is 217 m long and climbs 185 m, an average of 40°. From Canyon Pinch to Crown Spire (780 m) it is 301 m and climbs 360 m, 50° on average. No terrain can be walked at those angles. The two ascent stalls in Phase 3B are not a terrain bug. They are built into the design, and only paths, stairs, switchbacks and the lift can solve them.
2. **Verification measures the wrong things.** The checks prove sub-millimetre seams and byte-for-byte height codes, but the things that make the level work (can you walk it, can you see the Citadel, does it look like the concept art) were only tested late, and they failed.
3. **The terrain looks procedural, not natural.** The shaded relief shows box-shaped pads with hard vertical steps, river channels that look like extruded tubes, basalt ribs as straight parallel lines and visible horizontal/vertical banding. The concept map ([00_Biome1_World_Map.jpg](ConceptArt/00_Biome1_World_Map.jpg)) is organic. The plan named Gaea 2.0 for this, but the code-only route was used instead.

## What changes from the original ChatGPT workflow

The original workflow (ChatGPT as lead, Claude for PCG and optimization, Gemini as art director, nine phases over four weeks) got a lot right. It stays in this version:

- Gemini as art director and visual reviewer, with screenshots sent for critique.
- Water before vegetation, so nothing grows underwater.
- A self-texturing landscape auto-material that can still be painted by hand.
- Fab/Megascans assets instead of thousands of AI-generated meshes, chosen for licence, wind support, variations and Nanite.
- PCG with exclusion zones in place before the buildings.
- Profiling with real numbers from Unreal Insights, and the results handed to the AI instead of letting it guess.
- Start small and reach production quality before expanding.

What changes, and why:

| Original | Change | Why |
|---|---|---|
| ChatGPT (chat) is the lead and implements terrain, the Unreal setup, materials, water and lighting. Claude does PCG and optimization. | **One implementer** that works directly in the project. The others review or make images. | Regular ChatGPT can't touch the project, so you end up copying by hand. Two agents editing the same map and the same materials will overwrite each other. Claude Code is already connected to the editor through the UE 5.8 MCP plugin. |
| Gemini decides the biomes, landmarks and reserved areas before Unreal is opened. | Gemini makes images and reviews. **Playability decides the numbers.** | That's how the pads ended up at heights that can't be walked between. |
| "A playable but bare landscape you can walk around" is a single line in phase 3. | **A route you can actually walk** is its own gate (Gate 1), with sightlines and timing. | That's where the project is stuck now. |
| Optimization comes last (phase 9). | **Measure at every gate** on the RTX 2070 laptop. | Problems found late cost much more to fix. |
| One 1 km² test area, then expand. | **Finish the main route first** (corridor), then expand. | The 2 km map already exists. The corridor gives the same "small first" without throwing work away. |
| Four-week plan. | **Gates with done criteria** and no dates. | Weeks 1–2 of the plan are already done in a different order. Done criteria matter more than dates. |
| No source control or handoff discipline. | Commit per gate, one source of truth, a fixed session routine. | Three agents writing docs at once is already causing contradictions (see rule 4 below). |

## Status on 5 December 2026, against the original ChatGPT checklist

Checked against the files in the project, not just the handoff. The map and materials were made by Codex between 01:38 and 16:12 on 5 December.

| Original checklist item | Status | What exists / what's missing |
|---|---|---|
| Design world and biomes | Done | WORLD_DESIGN_DOC.md, biome map, 10 concept images |
| Generate terrain and masks | Done, but must be redone for the look | 16-bit heightmap and 12 masks in `SourceArt/Biome1_HighlandCitadel/Terrain/`, made with Python instead of Gaea. Looks artificial → Gate 2 |
| Set up Unreal Engine project | Partly | World Partition map `Content/Maps/Biome1_HighlandCitadel/L_HC_Phase3A_Test`, Water plugin on. Missing: PCG plugin, physical surface types → Gate 0 |
| Import landscape | Done | 2 km landscape + 8 km vista skirt, pads checked |
| Add rivers and lakes | Done, mostly | 2 lakes and 6 river reaches, `M_HC_SurfaceWater`. Weeping Chasm sheet needs a final check; waterfall mist not started → Gate 3 |
| Build landscape auto material | Started | `Ground/M_HC_Ground` blends biome, slope, snow, moisture and wetness masks. Missing: real textures from the asset list, paint override, physical materials → Gate 3 |
| Select tree and vegetation packs | Not started | → Gate 3a |
| Import rocks and ground assets | Not started | → Gate 3b |
| Create basic vegetation materials | Not started | → Gate 3b |
| Forest, grass, rock and bush PCG | Not started | Only the build-pad mask exists → Gate 3b |
| Add biome rules and exclusion zones | Not started | Biome masks exist and are ready for PCG → Gate 3b |
| Lighting and atmosphere | Not started | Only temporary review lights → Gate 3b |
| Polish terrain transitions | Not started | → Gate 2 |
| Review screenshots with Gemini | Not started | → Gates 2 and 3c |
| Profile and optimize | Not started | → every gate, starting with Gate 1 |
| Test the playable environment | Tested, failed | Can't walk to Canyon Pinch or Crown Spire, 4 of 5 sightlines fail → Gate 1 |

## Core rules for the rest of Biome 1

1. **Play first, polish later.** Nothing gets dressed until Kevin has walked it himself at normal speed.
2. **Each gate has a human check.** An AI report saying "verified" is not enough. Each gate ends with Kevin playing it and comparing screenshots side by side with the concept art.
3. **Reasonable tolerances.** 1 cm is enough for heights and seams. Don't spend time proving anything finer.
4. **One source of truth.** When a decision changes a number, update WORLD_DESIGN_DOC.md in the same session. The handoff file says what happened, not what the design is. (Example: the river crossing at the gate moved to (990, 740) and past the village to (1110, 1020), but the design doc still says the river runs under the gate at (940, 740).)
5. **One implementer at a time.** Only one agent edits the repo and the editor. The others review or make images.
6. **Measure, don't guess.** Performance questions are answered with `stat unit`, Unreal Insights and GPU profiling, and those numbers go to the AI.

## Roles and models

| Who | Model | Does | Does not |
|---|---|---|---|
| **Kevin** | — | Decisions, taste, playtests at each gate, Git commits | Accept "verified" without playing it |
| **Implementer: Claude Code** | Opus 5.5 for planning, PCG design, hard bugs and optimization. Sonnet 5.5 for routine edits and scripts. | C++, Unreal Python, landscape, water, materials, PCG, lighting and editor work through the UE 5.8 MCP plugin, Blender scripts, keeping docs current | Change the design without asking |
| **Reviewer: ChatGPT / Codex** | The strongest model in your ChatGPT picker (6.2 High) for reviews | Read the plan or diff before a big step and look for mistakes, missing cases and simpler options. Second opinion on material graphs and water setups. | Edit files at the same time as the implementer |
| **Art director: Gemini / Antigravity** | The highest-reasoning Gemini model you have for reviews. A lighter one for simple asset searches. | Concept art and paint-overs of in-engine screenshots. Asset shopping list from the concept art. Screenshot reviews of colour, light, density and realism at each gate. | Write coordinates or specs that the implementer must follow blindly |

If you would rather keep Codex as the implementer, swap the implementer and reviewer rows. What matters is that only one of them writes.

## Gate 0 — Housekeeping (one evening)

- [ ] Commit the test map, `Content/__ExternalActors__` and `__ExternalObjects__` for it, and the Phase 2 source art. Per the handoff they exist only on this PC.
- [ ] Enable the **PCG** plugin in `ZSurvivalGame.uproject`. It is not on the list yet, and Phase 3C needs it.
- [ ] Add the missing physical surface types. The design uses Rock, Mud, Grass, Cobble and Water. The project only has Concrete, Dirt, Glass, Gravel, Leaves, Metal, Sand, Slush, Snow and Wood. Decide the mapping and update AUDIO.md footsteps to match.
- [ ] Add `__pycache__/` to `.gitignore`.
- [ ] `PHASE_3B_VIEWS.jpg` is referenced in the handoff but isn't in the folder. Regenerate it or remove the link.

## Gate 1 — Playable route greybox (replaces the Phase 3B sign-off)

Goal: walk from the Outer Highlands Trail to the Crown Spire terrace without cheats.

1. **Lay out the climbs as paths, not slopes.** At a comfortable 25° grade, the Moraine → Canyon Pinch climb needs about 400 m of path. Canyon Pinch → Crown Spire needs about 770 m (about 620 m at 30°). Draw them as Landscape splines or greybox ramps and stairs that follow the cliff, as the concept art shows. The lift and the kick-down ladder are shortcuts *on top of* this route, not instead of it.
2. **Fix the summit footing.** The Cloven Tooth peak is a landmark, not a destination. Block it with a blocking volume, or flatten a small standable top if players should reach it.
3. **Greybox the buildings at their real heights.** Simple boxes for the gate towers, village blocks, watchtower and Citadel. Sightlines from the bare ground at 1.7 m eye height do not represent the game: the Crown terrace will be a raised structure, and the village will have rooftops.
4. **Re-run the five Section 5 sightlines with the greybox in place.** Where a view still fails, choose for each one: move the camera point, lower a rim, or rewrite that line of the design doc. Write down the choice.
5. **Time the walk.** The design says 25–30 minutes across the map. Note the real time for the critical path.
6. **First performance baseline.** `stat unit` on the RTX 2070 laptop at three points along the route, written into the handoff.

**Done when:** Kevin walks the whole route in PIE at normal speed and every sightline passes, or its design-doc line has been changed on purpose.

## Gate 2 — Make the terrain look natural

Goal: the bare terrain from the air should look like the concept map, not like a diagram.

- Feed the constraint masks you already have (`GaeaInputs/PadElevation.png` and `PadBlend.png`) into **Gaea 2.0** as originally planned, or sculpt over the import with the Landscape erosion and smooth tools in UE. Use the NumPy pipeline for the constraints (pads, channels, coordinates), not for the look.
- Pads: keep the flat cores, but make the edges look like natural benches, moraine shelves or future retaining walls, not vertical cuts.
- Channels: vary width and depth, add undercut banks and gravel bars.
- Basalt ribs: break the straight lines into an irregular spine. Hero meshes will do most of this later.
- Find and remove the horizontal/vertical banding in the relief.
- Afterwards re-run `verify_terrain.py` **and the Gate 1 walk and sightlines**. Terrain changes can break the route.
- **Gemini review:** send the shaded relief and an overhead shot together with the concept map, and ask what reads as artificial.

**Done when:** the shaded relief and an overhead in-engine shot, side by side with `00_Biome1_World_Map.jpg`, read as the same place.

## Gate 3 — Dress the critical path only

Goal: one corridor at final quality before the whole map is touched. The corridor is about 150 m on each side of the route Outer Gate → Village → Canyon Pinch → Crown Spire.

**3a. Asset list (Gemini, before anything is placed).** Give Gemini the concept images 01, 03, 04, 05, 06 and 09 and the sub-biome table in WORLD_DESIGN_DOC.md §4. Ask for a shopping list from Fab/Megascans: Scots pine, Norway spruce, silver birch, dead white pine, bracken, heather, moor grass, mossy boulders, basalt cliffs and columns, deadfall. Requirements: licence allows a commercial game, several variations per species, wind support, Nanite or good LODs, one consistent visual style. Kevin approves the list before anything is downloaded.

**3b. Build (implementer).**
1. Finish the auto-material: slope, height, wetness and snow from the masks, editable parameters, and a paint layer for manual overrides. Decide Landscape Grass Output vs. PCG for short grass.
2. Cliff and boulder kit (Nanite) on slopes over 45°.
3. PCG graphs in three passes (trees, debris, ground cover) with pad exclusion, *only inside the corridor volume*. Keep it partitioned, so one area can be regenerated without rebuilding the whole world.
4. Physical materials on the landscape layers, and a check that footsteps sound right.
5. Lighting and three-layer fog.
6. Waterfall mist with Niagara, and the continuous Weeping Chasm sheet.

Use Nanite Foliage and the Procedural Vegetation Editor only in a separate test map until they are proven. They are experimental. The fallback is ordinary Nanite meshes from Fab.

**3c. Review and measure.**
- Gemini reviews ground-level screenshots against the concept art: colour, light, vegetation density, realism.
- Profile on the RTX 2070 laptop with Unreal Insights. Give the numbers to Claude, and let it propose cull distances, HLOD, shadow and PCG grid settings from them.

**Done when:** the corridor matches concept images 01, 03, 04 and 05 in screenshots, and runs at target FPS on the **RTX 2070 laptop** (the weakest target), measured with `stat unit`. Write down the numbers in the handoff.

## Gate 4 — Architecture and gameplay on the corridor (Phase 4, first part)

Outer Gate, village, Bonfire Outpost, Canyon Pinch watchtower and Crown Spire with the Throne Room. Then shortcuts, enemies and one boss. With this done, the critical path is a playable vertical slice of Cinder Wardens.

## Gate 5 — Expand

Only now: dress the rest of the six sub-biomes, landmarks off the path (Bleached Grove, Basalt Ribs, Sunken Mirror stack), gathering nodes and hidden areas. Each sub-biome goes through the same steps: walk → look → dress → review → measure.

## Session routine for the implementer

At the start of each session:
1. Read this file, then the latest handoff, then `git status`.
2. Say which gate and which checkbox you are working on.

Before a big step (new PCG system, material rewrite, terrain change):
1. Write the plan in a few lines.
2. Kevin pastes it to the reviewer (ChatGPT) and brings the answer back.

At the end of each session:
1. Update the handoff: what changed, what was checked, what is blocked. Keep the "Paste into a fresh chat" block.
2. Update WORLD_DESIGN_DOC.md if any design number changed.
3. Tick the boxes in this file.
4. List the files Kevin should commit.

## Paste into a fresh chat

> Resume Highland Citadel. Read Biome1_HighlandCitadel/WORKFLOW.md, then PHASE_2_HANDOFF.md, and check Git status. We are at Gate 0/1. Start with the first unchecked item. Before changing terrain or map files, tell me the plan and wait for my yes. Keep all five pad cores, the three Moraine terraces and the verified water beds unless I approve a change.
