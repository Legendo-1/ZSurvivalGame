# Biome 1 — The Highland Citadel: status and next steps

> Biome 1 follows the shared [ENVIRONMENT_WORKFLOW.md](../ENVIRONMENT_WORKFLOW.md), which is used for every biome. This file only covers where Biome 1 stands and what Biome 1 needs.
> Updated 5 December 2026, at the Phase 3B checkpoint ([PHASE_2_HANDOFF.md](PHASE_2_HANDOFF.md)). The old phase names in [PLAN.md](PLAN.md) map to the gates below.

## What Biome 1 taught us

These lessons are built into the shared workflow:

1. **The numbers came before the play.** Pad heights were locked in the design doc before any terrain existed. From the upper Moraine bench (235 m) to Canyon Pinch (420 m) it is 217 m in a straight line and 185 m up, 40° on average. From Canyon Pinch to Crown Spire (780 m) it is 301 m and 360 m up, 50° on average. No terrain can be walked at those angles. The ascent stalls in Phase 3B come from the design, not from a bug, and only paths, switchbacks, stairs and the lift can solve them.
2. **Verification measured the wrong things.** Sub-millimetre seams and byte-exact heights were proved, but walking the route and the sightlines were tested late, and they failed.
3. **The terrain looks procedural.** The shaded relief shows box-shaped pads with vertical cuts, tube-like river channels, straight parallel basalt ribs and horizontal/vertical banding. The concept map is organic. The plan named Gaea, but a Python-only route was used.
4. **The order got mixed up.** Terrain import and water were finished before the route was greyboxed. They stay, but they get re-checked after Gates 2 and 3.

## Status by gate

Checked against the files in the project, not just the handoff. The map and materials were made by Codex between 01:38 and 16:12 on 5 December.

| Gate | Status | What exists / what's missing |
|---|---|---|
| 0 Setup | Done | World Partition map `Content/Maps/Biome1_HighlandCitadel/L_HC_Phase3A_Test`, Water and PCG plugins on, surface types Rock, Mud, Grass, Cobble and Water with borrowed footstep sounds (see AUDIO.md). Committed and tagged `biome1-gate0` |
| 1 Brief and concept | Done | WORLD_DESIGN_DOC.md, biome map, 10 concept images. Its numbers count as a draft until Gate 2 |
| 2 Playable greybox | **In progress, blocked** | Terrain imported and pads checked. Walk test failed at (1048, 1199) and (921, 1339). 4 of 5 sightlines fail. No paths or greybox buildings yet |
| 3 Natural terrain | Not started | Heightmap and 12 masks made with Python. They work as constraints, but the look must be redone |
| 4 Water | Done early | 2 lakes, 6 river reaches, `M_HC_SurfaceWater`. Weeping Chasm sheet needs a final check. Re-check after Gate 3 |
| 5 Assets and materials | Started | `Ground/M_HC_Ground` blends biome, slope, snow, moisture and wetness. Should become the shared master material with a Biome 1 instance. No real textures, paint override or physical materials yet. No asset list |
| 6 Dress the critical path | Not started | Only temporary review lights |
| 7 Architecture and gameplay | Not started | Blender kits `house_kit.py` and `gothic_kit.py` exist from the city district |
| 8 Expand | Not started | — |

## Biome 1 checklists

### Gate 0 — finish setup
- [x] Enable the **PCG** plugin in `ZSurvivalGame.uproject`.
- [x] Add the missing physical surface types. The design uses Rock, Mud, Grass, Cobble and Water. The project only has Concrete, Dirt, Glass, Gravel, Leaves, Metal, Sand, Slush, Snow and Wood. Decide the mapping and update AUDIO.md footsteps to match. These are shared by all biomes.
- [x] Add `__pycache__/` to `.gitignore`.
- [x] `PHASE_3B_VIEWS.jpg` is referenced in the handoff but isn't in the folder. Regenerate it or remove the link. (Link removed: Gate 2 makes new views.)
- [x] Commit the map, `Content/__ExternalActors__/Maps/Biome1_HighlandCitadel`, `Content/Maps/Biome1_HighlandCitadel`, `Biome1_HighlandCitadel/`, `SourceArt/Biome1_HighlandCitadel/`, `ENVIRONMENT_WORKFLOW.md` and the Water/MCP changes in `.uproject` and `DefaultEngine.ini`.

### Gate 2 — make the route walkable
- [ ] **Moraine upper bench → Canyon Pinch:** 185 m up, so about 400 m of path at 25° (320 m at 30°). Switchbacks along the cliff beside the Weeping Chasm, as in concept 04.
- [ ] **Canyon Pinch → Crown Spire:** 360 m up, so about 770 m of path at 25° (620 m at 30°). Switchbacks, stairs, a bridge or tunnels. The pulley lift is a shortcut on top of this, not the route itself.
- [ ] **Cloven Tooth summit:** a blocking volume, or a small standable top if players should reach it.
- [ ] **Greybox buildings** at real heights: gate towers, village blocks on the three terraces, watchtower, Citadel and its terrace.
- [ ] **Arrival and travel points.** Mark where players arrive from the hub (the Outer Highlands Trail at (1450, 700) is the current test start) and the fast-travel points: the Bonfire Outpost on Terrace 2 and the Citadel. Walk from each one.
- [ ] **Edges.** Biome 1 is its own map, reached through the hub or fast travel. Check that every edge of the 2 km area ends in a natural barrier. In WORLD_DESIGN_DOC.md, the "border to Biome 2" (§6) and the "road east to future biomes" (§4) become a visual road that ends at a barrier or a travel point.
- [ ] **Re-run the five sightlines** from WORLD_DESIGN_DOC.md §5 with the greybox in place. For each one that fails: move the camera point, lower a rim, or rewrite that line. Write down the choice.
- [ ] **Time the walk** from the Outer Highlands Trail to the Crown terrace.
- [ ] **Performance baseline:** `stat unit` on the RTX 2070 laptop at three points.
- [ ] **Lock** the final numbers in WORLD_DESIGN_DOC.md. Also fix the river crossings there: the handoff moved them to (990, 740) at the gate and (1110, 1020) at the village, but the design doc still says (940, 740).

### Gate 3 — natural terrain
- [ ] Choose between Gaea 2.0 with the existing `GaeaInputs/PadElevation.png` and `PadBlend.png`, sculpting and erosion in UE over the import, or a better Python pipeline. Use the Python route for constraints (pads, paths, channels) either way.
- [ ] Pads with natural benches or retaining walls instead of vertical cuts; channels with varied width, undercut banks and gravel bars; basalt ribs as an irregular spine; remove the banding.
- [ ] Re-run `verify_terrain.py`, the Gate 2 walk, the sightlines and the water beds.

## Open question for Kevin: where does the hub live?

Biomes are reached through the hub or fast travel. Two documents disagree on what the hub is:
- [DESIGN.md](../DESIGN.md) says the hub is **its own small static level**.
- [WORLD_DESIGN_DOC.md](WORLD_DESIGN_DOC.md) makes the **Throne Room inside the Citadel at the top of Biome 1** the game's main hub.

Options:
1. **The Throne Room is its own small map.** The Citadel door in Biome 1 leads into it with a short load. It looks like part of the Citadel, but loads fast, and players don't load 2 km of mountain every time they go to the hub. *Recommended.*
2. **The Throne Room is part of the Biome 1 map.** Seamless, but every hub visit loads Biome 1, and the hub's performance depends on the mountain's.
3. **A separate hub somewhere else,** and the Throne Room is only Biome 1's goal.

Also decide how players reach the hub before they have climbed to the Citadel the first time.

Decide before Gate 7 (architecture). It doesn't block Gate 2.

## Next steps: what to prompt, and to which AI

Do these in order. Each step waits for the one before.

**1. Claude Code — Sonnet 5.5: Gate 0**
> Read ENVIRONMENT_WORKFLOW.md and Biome1_HighlandCitadel/WORKFLOW.md. Do the Gate 0 checklist for Biome 1: enable the PCG plugin, add `__pycache__/` to .gitignore, and propose a mapping for the missing physical surface types (Rock, Mud, Grass, Cobble, Water) and the AUDIO.md footsteps, but wait for my yes before changing them. Then show me git status and the commit you'd make for the Highland Citadel work. Don't commit until I say so. Tick the boxes when done.

**2. Claude Code — Opus 5.5: Gate 2 plan**
> Read ENVIRONMENT_WORKFLOW.md, Biome1_HighlandCitadel/WORKFLOW.md, WORLD_DESIGN_DOC.md and PHASE_2_HANDOFF.md, and look at concept images 01, 04 and 05. Plan Gate 2 for Biome 1: the switchback routes from the upper Moraine bench to Canyon Pinch and from Canyon Pinch to Crown Spire (grade 25–30°), the summit fix, and greybox boxes for the buildings at real heights. Keep all five pad cores, the three Moraine terraces and the water beds. Give me the plan as a short list with coordinates and path lengths, plus anything you'd change in the design. Don't build anything yet.

**3. ChatGPT — 6.2 High: review the plan**
Paste the plan from step 2 with the "review a plan" prompt in ENVIRONMENT_WORKFLOW.md. Bring the answer back to Claude Code.

**4. Claude Code — Opus 5.5: build the greybox**
> Here is the review: [paste]. Update the plan where you agree, and tell me where you don't. Then build the Gate 2 greybox in L_HC_Phase3A_Test, re-run the five sightlines, and update the handoff. Stop before Gate 3.

**5. You:** walk the whole route in PIE at normal speed, take screenshots from the five sightline points and time the walk.

**6. Gemini — strongest model: review**
Use the "screenshot review" prompt in ENVIRONMENT_WORKFLOW.md with concept images 01, 03, 04 and 05 and your screenshots. Here the main question is silhouettes and framing, not textures.

**7. Claude Code — Sonnet 5.5:** lock the numbers in WORLD_DESIGN_DOC.md, tick Gate 2 and update the handoff. Then Gate 3.
