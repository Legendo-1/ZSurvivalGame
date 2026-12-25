# Environment Workflow (all biomes)

How every biome in *Cinder Wardens* goes from an idea to a playable, dressed level. Every biome uses the same gates, roles and folder layout. Biome 1, The Highland Citadel, is the first to use it. Its status and next steps are in [Docs/Biomes/Biome1_HighlandCitadel/WORKFLOW.md](Biomes/Biome1_HighlandCitadel/WORKFLOW.md).

This replaces the environment workflow ChatGPT suggested (ChatGPT as lead, Claude for PCG, Gemini as art director, nine steps in four weeks). The good parts of that workflow are kept. See [What changed from the ChatGPT workflow](#what-changed-from-the-chatgpt-workflow) at the bottom.

**Gate or phase?** A **gate** is one step in building a single biome: Gates 0–8 below, each ending with a check Kevin does before the next gate starts. A **phase** is a stage of the whole game's development roadmap in [DESIGN.md](DESIGN.md): Phase 1 combat, Phase 2 items, Phase 3 loot and crafting, Phase 4 level assembly. Biomes are built during Phase 4, gate by gate. Biome documents use only gates.

## Principles

1. **Play first, polish later.** Nothing is dressed until Kevin has walked it himself at normal speed.
2. **Numbers come from playing, not from documents.** A design doc can propose heights and positions. They are locked only after the greybox has been walked (Gate 2).
3. **Each gate ends with a human check.** Kevin plays it and compares screenshots side by side with the concept art. An AI report saying "verified" is not enough.
4. **Reasonable tolerances.** 1 cm for heights and seams. Don't spend time proving anything finer.
5. **One source of truth per biome.** The biome's design doc says what the biome *is*. The handoff says what *happened*. When a decision changes a number, update the design doc in the same session.
6. **One implementer at a time.** Only one agent edits the repo and the editor. The others review or make images.
7. **Measure, don't guess.** Performance questions are answered with `stat unit`, Unreal Insights and GPU profiling on the weakest target (RTX 2070 laptop), and those numbers go to the AI.
8. **Build once, reuse everywhere.** Materials, PCG graphs, assets, lighting presets and scripts are made as shared templates with a per-biome instance (see [Shared library](#shared-library)).

## Roles and models

| Who | Model | Does | Does not |
|---|---|---|---|
| **Kevin** | — | Decisions, taste, playtests at each gate, approving asset lists, Git commits | Accept "verified" without playing it |
| **Implementer: Claude Code** | **Opus 5.5** for planning, terrain and route design, PCG systems, hard bugs and optimization. **Sonnet 5.5** for routine edits, scripts and docs. | C++, Unreal Python, landscape, water, materials, PCG, lighting and editor work through the UE 5.8 MCP plugin, Blender scripts, handoffs and docs | Change the design without asking |
| **Reviewer: ChatGPT / Codex** | The strongest model in the ChatGPT picker (6.2 High) | Reviews the implementer's plan before a big step: mistakes, missing cases, simpler options. Second opinion on material graphs, water and PCG setups. | Edit files at the same time as the implementer |
| **Art director: Gemini / Antigravity** | The strongest Gemini model on the plan for briefs and reviews, a lighter one for simple asset searches | Biome brief, concept art, paint-overs of in-engine screenshots, asset shopping lists, screenshot reviews of colour, light, density and realism | Write coordinates or specs the implementer must follow without a playtest |

Codex is a reviewer here: it reads the plan and answers, but does not edit the project. (Codex built Biome 1's draft terrain, import and water before this workflow existed.) If you ever make Codex the implementer, swap the two rows. What matters is that only one of them writes.

**Tools that aren't AI.** Gaea (terrain erosion) runs only in its own window unless you buy the Professional edition, so at Gate 3 Kevin runs Gaea by hand from a step-by-step recipe, and Claude Code prepares the inputs and takes over the exported files.

## Folder layout per biome

```
Docs/Biomes/BiomeN_Name/          Design and process docs
  PLAN.md                         The Gate 1 brief: name, creative decisions, concept-art index (rarely changes)
  WORLD_DESIGN_DOC.md             The spec: what the biome is, with every number (locked at Gate 2)
  WORKFLOW.md                     Status by gate, checklists, and the next prompts and which AI gets each
  HANDOFF.md                      What was built and measured, how to rerun it, and the "paste into a fresh chat" block
  Specs/                          Specs for the big steps: lighting rig, landscape material, asset palette
  ConceptArt/                     Concept art and paint-overs
SourceArt/BiomeN_Name/            Terrain sources, masks, biome-specific scripts
Content/Maps/BiomeN_Name/         The biome's World Partition map and biome-only assets
Content/Environment/Shared/       Shared library (all biomes)
SourceArt/WorldTools/             Shared scripts and the source of the editor plugins HCCheckpoint and HCPolish (all biomes)
```


Which one to open: *"Where are we and what do I do next?"* → WORKFLOW.md. *"How high is the Citadel, where does the route go?"* → WORLD_DESIGN_DOC.md. *"What exactly was built, and how do I rebuild or check it?"* → the handoff. *"What was the original idea?"* → PLAN.md and the concept art.

## Shared library

Everything that more than one biome will need is built as a template with a per-biome instance:

| Shared | Per biome |
|---|---|
| Master landscape material (layers with height blending, tiling breakup, wetness, snow, Runtime Virtual Texture output, a physical material per layer) | Material instance with that biome's textures and colours |
| Master rock, foliage and architecture materials, all reading one grade Material Parameter Collection (desaturation, tint, brightness, wetness, snow) | Collection values and texture sets for that biome |
| PCG graph templates (trees, debris, ground cover, shoreline, exclusion) | Parameters and mesh lists for that biome |
| Asset library under `Content/Environment/Shared/` | Only species and rocks unique to that biome |
| Lighting rigs: authored sky dome, sun, sky light, height fog, local fog volumes, post-process (overcast, night, interior hub, …) | Tweaks for that biome's mood |
| Trim sheets and modular kit pieces (Gothic stone, slate, timber, iron) | Kit variants and decals for that biome |
| Terrain, mask and verification scripts | A config file with that biome's size, pads and channels |
| Physical surface types and footstep sounds | — |
| Performance budget table | Measured numbers for that biome |

Don't generalize too early. Biome 1 builds things for itself, but keeps them parameterized. When Biome 2 needs one, move it to `Shared/` or `WorldTools/` then.

## Realism rules (decided 21 December 2026)

Biome 1's walkthrough was matched to the concept paintings in 22 review captures. Much of that look came from tricks that only work for those cameras: an emissive "ambient" added to every surface material, mist and sky cards that switch on by camera position, and captures with their own exposure and no Lumen. A player walking the map doesn't see that. These rules apply to every biome from now on. The target is FromSoftware-style dark fantasy (mood, silhouette, wet dark materials), not a bright photoreal tech demo.

**Light and atmosphere**

1. **Lighting rig and grade first.** The biome gets its final lighting rig and post-process before any asset is imported or judged (Gate 5, step 1). Assets are approved under that light.
2. **One rig, real lights only.** One sun, one sky light, height fog, local fog volumes, and one unbound post-process volume per map. Fill lights are fine when they are real light actors that work from every viewpoint. No second "fill" sun, and no emissive ambient in surface materials.
3. **Authored sky, not Volumetric Clouds by default.** A painted or HDRI sky dome (material flagged *Is Sky*, captured by the sky light), with Exponential Height Fog and Local Fog Volumes. It is cheaper on the RTX 2070 laptop and closer to the brooding skies of the paintings. Use Volumetric Clouds only where a view needs them and the measured budget allows.
4. **Materials use the camera only through distance.** Fading detail or wind with distance to the camera is fine. Switching anything on or off by where the camera stands (camera x/y/z windows, distance to a fixed review point) is not.
5. **Review captures show what the player sees.** Captures use the map's own post-process volume, Lumen, eye adaptation and bloom. No capture-only exposure, show flags or per-view biases. An interior that needs a different exposure gets a bound post-process volume, which the player walks through too.
6. **Grade the assets, then the frame.** Every master material reads the grade Material Parameter Collection, so scanned assets land on the biome's palette (darker, less saturated). Roughness carries the look: wet stone 0.15–0.30, dry moss, bark and grass 0.75–0.92.

**Organic assets**

7. **Organic assets come from scans, not scripts.** Rocks, cliffs, trees, grass and ground cover come from Fab/Megascans, Poly Haven or our own RealityScan captures. Blender and Python scripts stay for greybox, layout, exact constraints (pads, routes, water beds) and architecture kits.
8. **A small palette, many instances.** Each unique mesh costs memory and streaming; more instances of the same mesh are cheap. Per biome: about 5 rock and cliff meshes, 2–3 tree species with 2–3 variants each, and 2–3 ground-cover clumps per sub-biome. Variation comes from rotation, scale, tint, dead and broken variants, and placement rules.
9. **Nanite is not free.** Dense source meshes still cost disk, streaming memory and raster time. Dense Nanite meshes are for rocks, cliffs and hero props. Foliage stays lean: game-ready LODs, or solid-geometry Nanite foliage proven in the test map. When cliffs are kitbashed from overlapping rocks, check the Nanite Overdraw view and don't bury large hidden volumes.
10. **Cull per layer.** Starting end-cull distances: grass about 50 m, small plants about 100 m, bushes and ferns about 200 m, small rocks about 150 m. Trees, boulders and cliffs stream on a second, wider runtime grid (about 400–512 m loading range) with HLOD beyond it, so they don't pop in across long views. World Position Offset (wind) is off beyond 60–80 m.
11. **Stream it.** Organic dressing is placed by partitioned PCG or as instances in World Partition cells. No merged meshes of hundreds of trees. Actors stay spatially loaded unless they must always be resident (the sky dome).
12. **Experimental features only after a packaged build.** The Procedural Vegetation Editor, Nanite Foliage and Mesh Terrain stay in a test map until a packaged Windows build that uses them runs.

**Architecture**

13. **Modular kits on trim sheets.** Buildings are modular kits (walls, corners, windows, arches, trims) textured with 1–2 trim sheets plus tiling materials, at one texel density. Kit pieces get 2–4 cm bevels on stone and 1–2 cm on wood, with weighted normals. Don't bevel greybox boxes that will be replaced.
14. **AI meshes for props only.** Meshy and Tripo models are fine for statues, gargoyles and organic props once their materials are fixed (no baked light, real roughness). Not for walkable buildings: they bring baked lighting, uneven texel density, warped UVs and bad collision.
15. **Masks, not hand-painted vertex colours.** Moss, dirt, snow and wetness come from vertex-colour masks written by our scripts, world-aligned masks in the material, decals, or Mesh Texture Color painting. Don't brush vertex colours by hand onto dense Nanite meshes.

**Measure early**

16. **Benchmark the renderer at Gate 5, step 1:** Lumen with software tracing against hardware ray tracing, Virtual Shadow Maps, volumetric fog and Substrate, with `stat unit` and `stat gpu` on the RTX 2070 laptop. Keep what the budget allows.

## How the biomes connect (decided 5 December 2026)

**Each biome is its own map, reached through the hub or fast travel.** No biome borders another one you can walk into. This follows the hub-and-spoke model in [DESIGN.md](DESIGN.md).

What that means for every biome:
- **Its own World Partition map** under `Content/Maps/BiomeN_Name/`, with its own streaming settings and performance budget.
- **Edges are scenery, not borders.** The playable area ends in natural barriers (cliffs, deep water, dense forest, ruins), with a vista skirt and horizon cards behind. Roads or valleys that lead "towards the next biome" are visual only, or end at a travel point.
- **Arrival and travel points.** Every biome has at least one arrival point from the hub. Every checkpoint (bonfire, outpost) is a fast-travel target once it has been found. These are placed at Gate 2 and walked like the rest of the route.
- **Co-op and saving.** The host's world save records unlocked travel points and shortcuts per biome. Each map is loaded on its own, so one biome's size doesn't affect another's.

**Where the hub lives (decided 24 December, built 25 December 2026):** on its own small map, `/Game/Maps/Hub_ThroneHall`. It is the Throne Hall of Biome 1's Citadel, entered through the Citadel's portal door. See [Docs/Biomes/Biome1_HighlandCitadel/WORKFLOW.md](Biomes/Biome1_HighlandCitadel/WORKFLOW.md#hub-decision-the-throne-hall-is-its-own-map).

## Gates for each biome

### Gate 0 — Setup
- Folders as above, an empty World Partition map for the biome, plugins on (World Partition, Water, PCG), physical surface types for the biome's grounds.
- The biome is registered as a destination in the hub's fast-travel list (even if it is only a placeholder).
- Commit the starting point.

**Done when:** the map opens, the project builds, and everything is committed.

### Gate 1 — Brief and concept (Gemini)
- One-page brief: role in the game, critical path from entry to goal, landmarks, sub-biomes, mood, rough size, travel time, where buildings will go.
- Concept art: a map view and 5–10 key views along the critical path.
- Coordinates and heights are a **draft** at this stage.

**Done when:** Kevin approves the brief and the concept art.

### Gate 2 — Playable greybox (Claude Code)
1. Rough terrain: a quick heightmap or sculpt that is good enough to walk on.
2. Building pads at their draft heights.
3. **Paths for every climb.** Path length ≈ height difference ÷ tan(grade). At 25° that is about 2.1 m of path for every metre of climb, and at 30° about 1.7 m. Switchbacks, stairs and ramps as greybox. Lifts and ladders are shortcuts on top of the route, not instead of it.
4. Buildings as simple boxes at their real heights. Arrival point from the hub and checkpoint/fast-travel points as markers.
5. The biome's sightlines, tested from those positions.
6. Time the walk from the arrival point to the goal, and from each fast-travel point to the next.
7. Performance baseline: `stat unit` at three points.
8. **Then** lock the numbers in WORLD_DESIGN_DOC.md.

**Done when:** Kevin walks the critical path at normal speed, the sightlines pass, and the numbers are locked.

### Gate 3 — Natural terrain (Claude Code + Kevin in Gaea, or UE sculpting)
- Rebuild the terrain for the look, with the greybox numbers as fixed constraints: erosion, natural benches around the pads, varied channels and cliffs.
- With Gaea: Claude Code exports the guide images (current heightmap, pad, route and water masks) and writes the node recipe. Kevin builds it in Gaea and exports the heightmap and masks. Claude Code resamples them, re-stamps the pads, routes and beds exactly, imports and verifies.
- Export the masks: slope, flow/wetness, scree, snow, moisture, biome weights, pads.
- Re-run the Gate 2 walk and sightlines. Terrain changes can break the route.
- Gemini review: the shaded relief and an overhead shot next to the concept map.

**Done when:** the terrain reads as the same place as the concept map, and the route still works.

### Gate 4 — Water (Claude Code)
- Water bodies with splines (lakes, rivers), with landscape deformation only where the pads are protected.
- Water is placed before vegetation, so nothing grows underwater.

**Done when:** all water renders and sits correctly in its beds, seen in play.

### Gate 5 — Light, assets and materials
1. **Claude Code:** the lighting rig, sky dome, fog and post-process grade (realism rules 1–6), and the renderer benchmark (rule 16). Kevin checks it in PIE before any asset is chosen.
2. **Gemini:** an asset shopping list from the concept art and sub-biome table, within the palette caps of realism rule 8. Check the shared library first, and buy only what is missing. Requirements: licence allows a commercial game, several variations per species, wind support, game-ready LODs or tested Nanite, one visual style.
3. **Kevin** approves the list.
4. **Claude Code:** import, the master landscape material and its biome instance (tiling breakup, Runtime Virtual Texture, a physical material per layer), and master rock and foliage materials that read the grade collection.

**Done when:** the rig is locked, the ground uses real textures with no visible tiling from 2 to 50 m, and footsteps sound right on every surface.

### Gate 6 — Dress the critical path (Claude Code)
A corridor of about 150 m on each side of the critical path, at final quality, before the rest of the map:
1. Cliff and rock kit on steep slopes.
2. PCG in three passes (trees, debris, ground cover) with exclusion zones for pads, paths and water. Partitioned, so one area can be regenerated alone.
3. Tune light and fog per area. The rig itself was set at Gate 5.
4. VFX (waterfall mist, embers, dust) with Niagara.
5. **Gemini** reviews ground-level screenshots against the concept art.
6. **Profile** on the RTX 2070 laptop, and give the numbers to Claude for cull distances, HLOD, shadows and PCG grid sizes.

Experimental features (Nanite Foliage, Procedural Vegetation Editor, Mesh Terrain) only in a separate test map until a packaged Windows build that uses them runs (realism rule 12).

**Done when:** the corridor matches the key concept images and runs at the target FPS on the RTX 2070 laptop.

### Gate 7 — Architecture and gameplay on the critical path
Buildings as modular kits on trim sheets with bevelled edges (realism rules 13–15), grime and moss decals where they meet the ground, then safe outposts, shortcuts, enemies and a boss. With this done, the biome has a playable vertical slice.

### Gate 8 — Expand
The rest of the biome, off the critical path: landmarks, hidden areas, gathering nodes, side routes. Each new area goes through: walk → look → dress → review → measure.

## Session routine

**Implementer, at the start:** read this file, the biome's WORKFLOW.md and HANDOFF.md, and run `git status`. Say which biome, gate and checkbox you are working on.

**Before a big step** (new PCG system, material rewrite, terrain change): write the plan in a few lines and wait. Kevin pastes it to the reviewer and brings the answer back.

**At the end:** update the handoff and its "paste into a fresh chat" block, update WORLD_DESIGN_DOC.md if a number changed, tick the boxes in the biome's checklist, and list the files to commit.

## Prompt templates

Replace `{BIOME}` with the biome folder name, for example `Biome1_HighlandCitadel`.

**Claude Code (Opus 5.5): start or resume a session**
> Read Docs/ENVIRONMENT_WORKFLOW.md, then Docs/Biomes/{BIOME}/WORKFLOW.md or PLAN.md, then the latest handoff in Docs/Biomes/{BIOME}/, and check git status. Tell me which gate we are at and what the next unchecked item is. Propose a plan for it in a few lines and wait for my yes before you change terrain, maps or materials.

**ChatGPT (6.2 High): review a plan**
> I'm building a 19th-century dark-fantasy co-op action-RPG in Unreal Engine 5.8 (C++, World Partition, PCG, Water plugin). Here is my implementer's plan for the next step: [paste plan]. Review it as a senior Unreal environment and technical artist. List mistakes, missing cases, performance risks on an RTX 2070 laptop, and anything simpler that would give the same result. Don't rewrite the whole plan.

**Gemini (strongest model): screenshot review**
> Attached: concept art [names] and in-engine screenshots from the same positions. Compare them as an environment art director. List the 5 biggest differences in shape, colour, light, density and realism, most important first, and say what to change for each. Be concrete (e.g. "fog too dense past 200 m"), not general.

**Gemini (strongest model): asset shopping list**
> Attached: concept art and this sub-biome table: [paste]. Make a shopping list of Fab/Megascans assets that fits all of it: trees, bushes, ground cover, rocks, cliffs, debris. For each: what it is, how many variations are needed, and why. Requirements: licence for a commercial game, wind support, game-ready LODs or Nanite, one consistent style, and a small palette: about 5 rocks and cliffs, 2–3 tree species with 2–3 variants each, 2–3 ground-cover clumps per sub-biome. Prefer dead, gnarled and broken variants that suit dark fantasy. Don't list anything already in this library: [paste list].

## What changed from the ChatGPT workflow

**Kept:** Gemini as art director with screenshot reviews; water before vegetation; a self-texturing auto-material that can be painted over; Fab/Megascans instead of thousands of AI-generated meshes; PCG with exclusion zones before buildings; profiling with real numbers handed to the AI; start small, then expand.

| ChatGPT workflow | This workflow | Why |
|---|---|---|
| ChatGPT (chat) leads and implements terrain, setup, materials, water and lighting. Claude does PCG and optimization. | One implementer that works directly in the project. The others review or make images. | Regular ChatGPT can't touch the project, so everything gets copied by hand. Two agents editing the same map and materials overwrite each other. |
| Gemini decides the biomes, landmarks, heights and reserved areas before Unreal is opened. | Gemini writes the brief and draws. Numbers are locked after the greybox is walked. | In Biome 1 this produced building pads at heights that can't be walked between (40–50° average). |
| "A playable but bare landscape" is one line in step 3. | A walkable route is its own gate, with paths, sightlines and timing. | It is the most important check, and the one that failed in Biome 1. |
| Optimization comes last. | Measure at every gate on the RTX 2070 laptop. | Problems found late cost much more to fix. |
| A 1 km² test area, then expand. | The critical path first, then expand. | Same "small first", built where the game actually happens. |
| Four-week plan. | Gates with done criteria. | Done criteria matter more than dates, and work rarely happens in the planned order. |
| Built for one world. | Shared library, the same gates for every biome, and each biome as its own map reached from the hub. | Cinder Wardens will have many biomes. |
| No source control or handoff discipline. | Commit per gate, one source of truth, a session routine. | Several agents writing docs at once already caused contradictions in Biome 1. |
