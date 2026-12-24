# Biome 1 — The Highland Citadel (Master Plan)

> **What this file is:** the original brief from Gate 1 (made with Antigravity/Gemini): the biome's name, the creative decisions, the concept-art index and the first roadmap. It is history plus the creative direction. **Status and next steps live in [WORKFLOW.md](WORKFLOW.md)**, the numbers in [WORLD_DESIGN_DOC.md](WORLD_DESIGN_DOC.md), and what was built in [HANDOFF.md](HANDOFF.md).

> **Official In-Game Name:** **The Highland Citadel** (Biome 1 & Summit Citadel)  
> **Project:** ZSurvivalGame (*Cinder Wardens*) — Unreal Engine 5.8 (C++ / GAS / 1–4 Player Co-op Dark-Fantasy Action-RPG)  
> **Genre & Tone:** 19th-century Gothic/Victorian dark fantasy (*Bloodborne*, *Dark Souls*, *Remnant*, *Anarchy Online* crafting)  
> **Workflow Split** (roles are set in [`ENVIRONMENT_WORKFLOW.md`](../../ENVIRONMENT_WORKFLOW.md)):
> - **Gate 1 (Antigravity/Gemini — Design & Art Direction, done):** World Design Document ([`WORLD_DESIGN_DOC.md`](WORLD_DESIGN_DOC.md)), annotated Biome Map ([`BIOME_MAP_SCHEMATIC.svg`](BIOME_MAP_SCHEMATIC.svg) + [`00_Biome1_World_Map.jpg`](ConceptArt/Walkthrough/00a_World_Map_Illustrated.jpg)), and complete Visual Reference suite ([`ConceptArt/`](ConceptArt/)).
> - **Before the gates (Codex, done 5 December 2026):** the draft Python terrain, masks, vista skirt, Unreal import and water. Codex was the implementer then.
> - **From Gate 2 on (Claude Code — implementer):** routes, greybox, terrain look, materials, PCG, lighting, architecture. **ChatGPT/Codex reviews plans** and does not edit the project. **Gemini/Antigravity** does concept art and screenshot reviews. **Kevin** plays, decides and commits.

---

## 1. Locked Design Decisions

| Decision | Locked Choice |
|---|---|
| **Official Biome & Citadel Name** | **The Highland Citadel** |
| **Outer Gate Placement** | **Option A — Valley Mouth (`~140 m`)**, sealing off the Moraine Amphitheater village from the wild southern/eastern biomes. Escalating flow: *Outer Wilderness → Outer Gate → Base Village → Canyon Pinch → The Highland Citadel*. |
| **Base Village Role (Moraine Amphitheater, `~210 m`)** | **Hostile / corrupted combat district** with **1 small Bonfire-style Safe Outpost** tucked inside (checkpoint + 1–2 frontier NPCs, NOT a full safe hub). |
| **Primary Safe Hub** | **The Throne Room inside The Highland Citadel (`~780 m`)** — full *Ward 13*-style sanctuary (NPC roster, crafting stations, weapon upgrades/mods, trait management, fast travel). Rectangular Gothic vaulted basalt nave (100% copyright-safe, NOT circular). |
| **Terrain Authoring Tool** | **Reopened at Gate 3.** Gaea 2.0 was planned, but the draft terrain was built in Python/NumPy. For the natural look, Gaea (run by Kevin) with Claude Code preparing the inputs and re-stamping the pads and routes is recommended. See [WORKFLOW.md](WORKFLOW.md), Gate 3. |

---

## 2. Gate 1 Deliverables (Design & Art Direction Package)

1. **[`WORLD_DESIGN_DOC.md`](WORLD_DESIGN_DOC.md)** — Full World Design Document for the implementer containing:
   - Exact `2000 m × 2000 m` (`2017 × 2017`) coordinate table (metric + Gaea UV), elevations, slopes, and build-pad footprints.
   - Gaea 2.0 node strategy and 16-bit heightmap / 8-bit mask export contract.
   - All 6 sub-biomes, ecotone rules, PBR albedo/roughness specs, and UE5 Physical Material mapping.
   - All 5 natural landmarks and sightline validation matrix.
   - Full progression layout (Outer Wilderness → Outer Gate → Hostile Base Village + Bonfire Outpost → Canyon Pinch → Highland Citadel + Throne Room Safe Hub) and loop-back shortcuts.
   - IP/copyright safety guardrails.
2. **Biome Maps:**
   - **[`BIOME_MAP_SCHEMATIC.svg`](BIOME_MAP_SCHEMATIC.svg)** — Precision `2000 m × 2000 m` gridded schematic with elevation contours, build pads, landmarks, hydrology, safe zones, progression flow, and shortcuts (for the implementer and level blockout).
   - **[`ConceptArt/00_Biome1_World_Map.jpg`](ConceptArt/Walkthrough/00a_World_Map_Illustrated.jpg)** — Illustrated 19th-century Victorian topographic expedition map.
3. **Visual Reference Suite ([`ConceptArt/`](ConceptArt/)):**

| File | Subject | Primary Production Use |
|---|---|---|
| [`00_Biome1_World_Map.jpg`](ConceptArt/Walkthrough/00a_World_Map_Illustrated.jpg) | Top-down 19th-century topographic terrain & biome map | Visual topography & biome composition reference |
| [`01_Establishing_Valley_And_CrownSpire.jpg`](ConceptArt/Walkthrough/00b_Establishing_Overview_Valley_And_Citadel.jpg) | Wide establishing view from the tiered valley town looking north to The Highland Citadel & Cloven Tooth | Vertical silhouette, vista skirt scale, palette key |
| [`02_Village_Square_CombatDistrict.jpg`](ConceptArt/Walkthrough/08_Village_Square_CombatDistrict.jpg) | Hostile snow-dusted Gothic-Victorian village street with gaslamps, iron pipes, and dark alleys | `house_kit.py` adaptation, combat lane width, street dressing |
| [`03_Outer_Gate_And_Gorge.jpg`](ConceptArt/Walkthrough/06_Outer_Gate_And_Gorge.jpg) | Twin-turret Gothic-industrial Outer Gate (`~140 m`), iron winch portcullis, gorge viaduct, barricades | Valley Mouth choke-point architecture & river gorge framing |
| [`04_Canyon_Pinch_And_WeepingChasm.jpg`](ConceptArt/Walkthrough/13_Canyon_Pinch_And_WeepingChasm.jpg) | Narrow cliff switchback (`~420 m`), rusted iron railings, 90 m Weeping Chasm waterfall, checkpoint bridge | Vertical traversal hazard, Nanite cliff kit, waterfall mist VFX |
| [`05_CrownSpire_Upper_Terrace.jpg`](ConceptArt/Walkthrough/19_Citadel_Upper_Terrace_Overlook.jpg) | High-altitude snow-covered Gothic terrace (`~780 m`) with ruined arches, iron balustrade, and valley overlook | Summit exterior architecture (`gothic_kit.py`) & aerial vista check |
| [`06_Outer_Wilderness_Highlands_And_Fens.jpg`](ConceptArt/Walkthrough/03_Outer_Wilderness_Highlands_Trail.jpg) | Windswept highland moors, tilted hexagonal basalt ribs, ruined arches, boreal edge, Bleached Grove, lake | Multi-biome Gaea/PCG transition & foliage density target |
| [`07_Citadel_ThroneRoom_SafeHub.jpg`](ConceptArt/Walkthrough/21_Citadel_ThroneRoom_SafeHub.jpg) | Rectangular vaulted Gothic basalt Throne Room converted into the *Ward 13*-style Safe Hub | Main hub interior layout, crafting benches, warm hearth vs. cold mountain light |
| [`08_Village_Safe_Outpost_Refuge.jpg`](ConceptArt/Walkthrough/10_Village_Bonfire_SafeOutpost.jpg) | Small bonfire-style safe courtyard tucked inside the hostile Moraine Amphitheater village | Checkpoint refuge scale, brazier lighting, gate framing into hostile streets |
| [`09_GlacialLake_And_PeatFens_Natural.jpg`](ConceptArt/Walkthrough/01_Start_GlacialLake_And_PeatFens.jpg) | Pure-nature view (zero buildings) of Sunken Mirror lake, sea-stack island, Lakehead Bluff, and Peat Fens | Pure Gaea terrain, UE5 Water Plugin, and lowland PCG visual target |

4. **Continuous Walkable Sequence ([`ConceptArt/Walkthrough/`](ConceptArt/Walkthrough/)):**
   All **21 continuous walkable steps (`01` → `21`)** plus overview maps (`00a`, `00b`) sorted in exact **South → North walking order** so you can click straight through from the lake shoreline up into the Citadel Throne Room while keeping the original `00–09` Gate-1 IDs in `ConceptArt/` intact for `preview.py` and `compare_ue.py`:

| Walk Step | File | Connection / Walkable Path |
|---|---|---|
| `00a` | [`00a_World_Map_Illustrated.jpg`](ConceptArt/Walkthrough/00a_World_Map_Illustrated.jpg) | Topographic overview map (copy of `00`) |
| `00b` | [`00b_Establishing_Overview_Valley_And_Citadel.jpg`](ConceptArt/Walkthrough/00b_Establishing_Overview_Valley_And_Citadel.jpg) | Wide vertical overview (copy of `01`) |
| `01` | [`01_Start_GlacialLake_And_PeatFens.jpg`](ConceptArt/Walkthrough/01_Start_GlacialLake_And_PeatFens.jpg) | **Start (`~45 m`):** Sunken Mirror lake shore, Lakehead Bluff & Peat Fens (`09`) |
| `02` | [`02_Path_Shoreline_Up_To_Highlands.jpg`](ConceptArt/Walkthrough/02_Path_Shoreline_Up_To_Highlands.jpg) | **Bridge `01 → 03`:** Muddy trail halfway up Lakehead Bluff climbing toward moorland arches & Basalt Ribs |
| `03` | [`03_Outer_Wilderness_Highlands_Trail.jpg`](ConceptArt/Walkthrough/03_Outer_Wilderness_Highlands_Trail.jpg) | **Highlands (`~160 m`):** Moorland ridge trail, ruined arches, Basalt Ribs & Bleached Grove (`06`) |
| `04` | [`04_Path_Highlands_Into_SnowyRiverValley.jpg`](ConceptArt/Walkthrough/04_Path_Highlands_Into_SnowyRiverValley.jpg) | **Bridge `03 → 05`:** Leaving open highland moors into snowy pine treeline & braided river valley |
| `05` | [`05_Path_GorgeRoad_Approach_To_OuterGate.jpg`](ConceptArt/Walkthrough/05_Path_GorgeRoad_Approach_To_OuterGate.jpg) | **Bridge `04 → 06`:** Snowy gorge wagon road beside icy river approaching Outer Gate (~50% scale) |
| `06` | [`06_Outer_Gate_And_Gorge.jpg`](ConceptArt/Walkthrough/06_Outer_Gate_And_Gorge.jpg) | **Outer Gate (`~140 m`):** Twin-turret Gothic-industrial gatehouse & gorge viaduct (`03`) |
| `07` | [`07_Path_Through_OuterGate_Into_LowerVillage.jpg`](ConceptArt/Walkthrough/07_Path_Through_OuterGate_Into_LowerVillage.jpg) | **Bridge `06 → 08`:** Stepping through spiked portcullis arch into Terrace 1 lower plaza & uphill road |
| `08` | [`08_Village_Square_CombatDistrict.jpg`](ConceptArt/Walkthrough/08_Village_Square_CombatDistrict.jpg) | **Base Village (`~210 m`):** Hostile Gothic-Victorian village square, forge & covered street arch (`02`) |
| `09` | [`09_Path_VillageAlley_To_BonfireOutpost.jpg`](ConceptArt/Walkthrough/09_Path_VillageAlley_To_BonfireOutpost.jpg) | **Bridge `08 → 10`:** 25 m past forge toward covered arch, turning right to ajar iron gate of Bonfire Outpost |
| `10` | [`10_Village_Bonfire_SafeOutpost.jpg`](ConceptArt/Walkthrough/10_Village_Bonfire_SafeOutpost.jpg) | **Bonfire Outpost (`~205 m`):** Vaulted stone refuge, iron brazier & 2 NPCs (`08`) |
| `11` | [`11_Path_UnderCoveredArch_Up_UpperVillageTerraces.jpg`](ConceptArt/Walkthrough/11_Path_UnderCoveredArch_Up_UpperVillageTerraces.jpg) | **Bridge `10 → 12`:** Stepping directly under the covered street arch and climbing Upper Village Terraces 2 → 3 |
| `12` | [`12_Path_UpperVillage_Exit_To_CliffSwitchback.jpg`](ConceptArt/Walkthrough/12_Path_UpperVillage_Exit_To_CliffSwitchback.jpg) | **Bridge `11 → 13`:** Terrace 3 exit stairs leaving final gables onto iron-fenced basalt cliff pass |
| `13` | [`13_Canyon_Pinch_And_WeepingChasm.jpg`](ConceptArt/Walkthrough/13_Canyon_Pinch_And_WeepingChasm.jpg) | **Canyon Pinch (`~420 m`):** Cliff switchback, 90 m Weeping Chasm waterfall & watchtower bridge (`04`) |
| `14` | [`14_Path_PastWaterfallSpray_To_WatchtowerBridge.jpg`](ConceptArt/Walkthrough/14_Path_PastWaterfallSpray_To_WatchtowerBridge.jpg) | **Bridge `13 → 15`:** Advancing past the waterfall spray straight up to the enlarged watchtower gate & gorge bridge |
| `15` | [`15_Path_Crossing_CanyonBridge_To_ChasmAscent.jpg`](ConceptArt/Walkthrough/15_Path_Crossing_CanyonBridge_To_ChasmAscent.jpg) | **Bridge `14 → 16`:** Stepping off far end of bridge past watchtower onto above-treeline snow stairs |
| `16` | [`16_Path_TopOfAlpineStairs_Reveal_ChasmBridge.jpg`](ConceptArt/Walkthrough/16_Path_TopOfAlpineStairs_Reveal_ChasmBridge.jpg) | **Bridge `15 → 17`:** Top of chained alpine switchback stairs revealing the 40 m chasm & Citadel girder bridge |
| `17` | [`17_Path_ChasmBridge_To_CitadelMainGate.jpg`](ConceptArt/Walkthrough/17_Path_ChasmBridge_To_CitadelMainGate.jpg) | **Bridge `16 → 18`:** Crossing 40 m basalt chasm girder bridge up to Citadel main gate & Upper Terrace cloister |
| `18` | [`18_Path_ThroughCitadelGate_To_UpperTerraceSteps.jpg`](ConceptArt/Walkthrough/18_Path_ThroughCitadelGate_To_UpperTerraceSteps.jpg) | **Bridge `17 → 19`:** Stepping through Citadel main gate arch showing ruined cloister steps branching right to Upper Terrace |
| `19` | [`19_Citadel_Upper_Terrace_Overlook.jpg`](ConceptArt/Walkthrough/19_Citadel_Upper_Terrace_Overlook.jpg) | **Upper Terrace (`~780 m`):** High-altitude snow-covered Gothic cloister overlook (`05`) |
| `20` | [`20_Path_UpperTerrace_Cloister_To_ThroneRoomDoors.jpg`](ConceptArt/Walkthrough/20_Path_UpperTerrace_Cloister_To_ThroneRoomDoors.jpg) | **Bridge `19 → 21`:** Turning off snowy terrace down sconce-lit vaulted gallery into open Throne Room doors |
| `21` | [`21_Citadel_ThroneRoom_SafeHub.jpg`](ConceptArt/Walkthrough/21_Citadel_ThroneRoom_SafeHub.jpg) | **Throne Room Safe Hub (`~780 m`):** Rectangular Gothic basalt nave (*Ward 13* hub, `07`) |

---

## 3. Original Production Roadmap (replaced by the gates)

This roadmap came before [`ENVIRONMENT_WORKFLOW.md`](../../ENVIRONMENT_WORKFLOW.md). Each section is labelled with the gate it belongs to now. Don't tick boxes here; [WORKFLOW.md](WORKFLOW.md) tracks the status.

### Gate 1 — World Design, Biome Map & Visual References *(Antigravity, done)*
- [x] Create `Biome1_HighlandCitadel/` folder and lock design decisions.
- [x] Author the full [`WORLD_DESIGN_DOC.md`](WORLD_DESIGN_DOC.md).
- [x] Produce gridded [`BIOME_MAP_SCHEMATIC.svg`](BIOME_MAP_SCHEMATIC.svg) and illustrated [`00_Biome1_World_Map.jpg`](ConceptArt/Walkthrough/00a_World_Map_Illustrated.jpg).
- [x] Complete full 10-image visual reference suite in [`ConceptArt/`](ConceptArt/).

### Gate 3, draft — Terrain & Mask Generation *(Codex, done in Python instead of Gaea; the look is redone at Gate 3 by Claude Code + Kevin)*
- [x] Build the terrain graph in Python/NumPy using the user-approved code-based route. See [the handoff](HANDOFF.md) for decisions, verification and the next milestone.
- [x] Carve all 5 reserved build pads and verify every buildable vertex.
- [x] Export the 16-bit heightmap, erosion/biome/pad masks, 8 km vista skirt and horizon cards to `SourceArt/Biome1_HighlandCitadel/Terrain/`.

### Gates 4–6 — UE5.8 World Partition Landscape, Water & PCG *(import and water by Codex; the rest is Gates 5–6, Claude Code)*
- [x] Import heightmap into World Partition level `Content/Maps/Biome1_HighlandCitadel` (`128 m` cells, `256 m` loading range).
- [ ] Build slope/altitude/wetness Landscape Auto-Material with Physical Materials hooked into `AUDIO.md` footsteps.
- [ ] Set up UE5 Water Plugin (`WaterBodyLake`, `WaterBodyRiver`), Nanite cliff/boulder kit, and 3-pass PCG biome graphs with `PCG_BuildPad_Exclusion` splines.
- [ ] Configure Lumen overcast maritime lighting, 3-layer fog, and run a pure-nature traversal & sightline playtest.

### Gate 7 — Architecture, Safe Hubs, Shortcuts & Encounters *(Claude Code + Blender Python kits)*
- [ ] Outer Gate (`~140 m`) + drainage culvert shortcut.
- [ ] Hostile Moraine Amphitheater Village (`~210 m`, adapting `SourceArt/Houses/house_kit.py`) + Bonfire Safe Outpost (`1–2` NPCs).
- [ ] Canyon Pinch (`~420 m`) switchbacks, checkpoint watchtower, and kick-down shortcut.
- [ ] The Highland Citadel (`~780 m`, adapting `SourceArt/Cathedral/v3/gothic_kit.py`), Upper Terrace, **Throne Room Safe Hub**, and counterweighted iron pulley-lift shortcut to the village.
- [ ] Populate co-op enemy spawners, boss arena, environmental harvesting nodes, and hidden crafting tomes.
