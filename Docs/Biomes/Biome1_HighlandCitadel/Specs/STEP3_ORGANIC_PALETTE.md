# Step 3: organic asset palette and PCG (Biome 1)

> Part of the realism track in [WORKFLOW.md](../WORKFLOW.md#realism-track-from-21-december-2026). It follows the [realism rules](../../../ENVIRONMENT_WORKFLOW.md#realism-rules-decided-21-december-2026), especially 7–12. Written 21 December 2026.
> This is the shopping list for Gate 5. Kevin approves it before anything is downloaded or bought.

## Status (24 December 2026)

- [x] Pipeline with free Poly Haven scans, rocks and dead wood on the moor and loch: [As built](#as-built-22-december-2026)
- [x] Fab packs wired in, every area dressed: [As built, Step 3b](#as-built-step-3b-23-december-2026)
- [x] Kevin's review of Step 3b, polish, HLOD and cleanup: [As built, Step 3c](#as-built-step-3c-23-december-2026)
- [x] Sources, licences and tiers: `SourceArt/Environment/Shared/SOURCES.md`
- [x] Committed: the pipeline on 22 December, Steps 3b and 3c on 24 December 2026
- [ ] **Kevin's PIE test:** High, `r.ScreenPercentage 70`, `stat unit` and `stat gpu` at 01, 04, 08 and 19, and HLOD pop-in at 512 m. Steps: [WORKFLOW.md, Step 3](../WORKFLOW.md#step-3--organic-palette). Results: [PIE test](#pie-test-to-fill-in)

## Goal

Replace the script-made rocks, trees, grass and reeds in `HighCitadel_Biome1` (the Biome 1 map) with a small set of scanned assets, placed by PCG under the Step 1 rig and on the Step 2 ground. A few meshes, many instances. Variation comes from rotation, scale, tint, the snow, moss and wet masks in the material, and the placement rules in WORLD_DESIGN_DOC §4.

Elevations are this map's, measured in [STEP2](STEP2_LANDSCAPE_MATERIAL.md#elevations-in-highcitadel_biome1):

- **Treeline** at about 250–280 m.
- **Patchy snow** from about 130–160 m, **heavy snow** from about 240 m.
- The citadel stands at 341–347 m, and the peaks around it reach about 900 m.

## What Poly Haven can and can't supply

Poly Haven (CC0, free) was checked against its asset list on 21 December 2026:

| Kind | Examples | Triangles | Verdict |
|---|---|---|---|
| Rocks and cliffs | `rock_face_01` 20k (7 m), `rock_face_02` 30k (5 m), `mountainside` 288k (10 m), `boulder_01` 124k (1.8 m), `rock_moss_set_01` and `_02` about 60k each (sets spread over 8 m) | 20k–290k | **Usable** as Nanite meshes |
| Dead wood | `dead_tree_trunk` 102k (3 m log), `dead_tree_trunk_02` 156k (4 m), `tree_stump_01` 41k, `tree_stump_02` 62k, `dry_branches_medium_01` 17k | 17k–160k | **Usable** as Nanite props (solid geometry, no alpha) |
| Trees | `fir_tree_01` 7.9 million, `pine_tree_01` 17.4 million, `fir_sapling_medium` 2.3 million, `pine_sapling_small` 0.4 million | millions | **Not usable.** Built for offline rendering, several trees per file, no game LODs |
| Grass and plants | `grass_medium_01` 1.6 million (one 7 m set), `moss_01` 246k (0.8 m), `fern_02` 6k (2 m set) | | Grass and moss **not usable**. `fern_02` can stand in for bracken while testing |

So rocks and dead wood can come from Poly Haven. Trees and ground cover have to come from Fab (Megascans or other game-ready packs) or SpeedTree. Our own RealityScan captures of real rocks are always welcome.

## The palette

Caps from realism rule 8. The whole biome uses about 25 unique organic meshes.

### Rocks and cliffs: 6 meshes, used in every sub-biome

| # | Mesh | Use | Source (first choice, then fallback) |
|---|---|---|---|
| R1 | Cliff face, tall | Hero cliffs on slopes over 45° (WDD §4: 15–30 m assemblies of 6–8 pieces), chasm walls, the river gorge | Fab: dark basalt or slate cliff, search "basalt cliff", "Icelandic cliff", "slate cliff". Fallback: Poly Haven `rock_face_01` |
| R2 | Cliff face, wide or ledge | Ledges and banks, the edges of rock benches, bases of R1 assemblies | Fab, same family as R1. Fallback: `mountainside` |
| R3 | Boulder, large | Erratics on the moor and valley, the river boulders | Poly Haven `boulder_01` |
| R4 | Boulder group, mossy | Boreal forest and riverbanks, ecotones | Poly Haven `rock_moss_set_01` or `_02` (choose one) |
| R5 | Slab outcrop, tilted | Jointed slab outcrops on the moor (today `SM_MR_Slabs`), basalt ribs on the grasslands | Fab: "slate outcrop", "layered rock". Fallback: `rock_face_02` |
| R6 | Scree and rubble pile | Foot of cliffs, scree slopes 32–38°, path edges | Fab: "scree", "rubble", "rock pile". The landscape Scree layer does most of the work |

All rocks use **one** master rock material (`M_HC_Rock`):

- the asset's own textures, darkened and desaturated through `MPC_HC_Grade` (rock albedo never below 0.04);
- a tiling detail normal for close-ups;
- world-aligned snow on upward faces (the same rule as the landscape);
- moss on north faces and wet ground (WDD §4);
- a darker, smoother wet band near water;
- the ground colour blended in at the base, read from the Runtime Virtual Texture (Step 2).

One boulder can then be dry, mossy or snow-capped without being a new mesh.

### Trees: 3 species, 2–3 variants each

| # | Species | Variants | Where (WDD §4) | Source |
|---|---|---|---|---|
| T1 | Scots pine (wind-twisted) | Tall straight; leaning wind-bent; old with a broken crown | Boreal forest, loch headland and shores, moor edges, citadel rock | Fab, search "Scots pine", "Pinus sylvestris", "black pine" (a close silhouette). Or SpeedTree |
| T2 | Norway spruce or a dark fir | Tall; medium; young | Gorges, valley fir clusters, the river gate valley, the citadel terrace | Fab, search "Norway spruce", "Picea abies", "fir". Or SpeedTree |
| T3 | Dead tree | Standing dead conifer (snag); gnarled bare broadleaf (hawthorn-like); broken stump-snag | Peat fens (bleached snags), ecotones (WDD §4 rule 1), the moor (solitary hawthorns), battlefields | Fab, search "dead tree", "snag", "dead pine", "hawthorn bare". A bare tree with no leaves can be Nanite |

**Later, if the budget allows:** silver birch for the valley, and willow and alder for the lake basin. Until then, the valley and lake use T1 and T2 at low density with T3.

Snow on branches comes from the material (upward faces and the `SnowLine` value in `MPC_HC_Grade`), not from separate snowy meshes.

### Dead wood: 4 meshes (PCG pass 2)

| # | Mesh | Source |
|---|---|---|
| D1 | Fallen log | Poly Haven `dead_tree_trunk_02` (4 m, with LODs) |
| D2 | Short log or driftwood | Poly Haven `dead_tree_trunk` (3 m) |
| D3 | Stump | Poly Haven `tree_stump_01` or `_02` (choose one) |
| D4 | Branch pile | Poly Haven `dry_branches_medium_01` |

These share the bark master material with the trees. Bleached driftwood on the loch shore is a material instance (paler, drier), not a new mesh.

### Ground cover: 2–3 clumps per sub-biome, 8–10 meshes in total (PCG pass 3)

| # | Clump | Variants | Where | Source |
|---|---|---|---|---|
| G1 | Moor grass tussock, golden-brown | Knee-high; short | Grasslands, moor, valley (as sedge), frozen tussocks in alpine lee cracks | Fab, search "tussock grass", "moor grass", "Molinia", "dry grass clump" |
| G2 | Heather, muted crimson | Flowering; dry brown | Grasslands, moor, ecotones | Fab, search "heather", "Calluna vulgaris" |
| G3 | Bracken fern | Upright; brown and collapsed (winter) | Boreal forest, ecotones, valley edges | Fab, search "bracken", "Pteridium". Test stand-in: Poly Haven `fern_02` |
| G4 | Reeds and cattails | Reed bed; cattail | Lake shores, peat pools, river margins | Fab, search "reeds", "cattail", "bulrush", "Typha" |
| G5 | Gorse or a low bare shrub (optional) | One | Grasslands, roadside | Fab, search "gorse", "bare shrub" |

Lichen and moss mats are in the rock and landscape materials, not meshes. Snow on plants comes from the material.

### Per sub-biome (WDD §4)

| Sub-biome | Trees | Rocks | Dead wood | Ground cover |
|---|---|---|---|---|
| 1 High Alpine Massif | None above the treeline (about 250–280 m) | R1, R2, R6 heavy; R3 | None | G1 (short, frozen) in lee cracks only |
| 2 Gorge and Boreal Forest | T1, T2 dense; T3 in clearings | R4, R1 in ravines | D1–D4 dense | G3 dense, G1 |
| 3 Glacial Valley | T2 clusters, T1 sparse | R3 erratics, R4 | D1, D3 | G1 (as sedge), G3 at edges |
| 4 Highland Grasslands | T3 hawthorn-like, solitary | R5 basalt ribs, R3 | D3 rare | G1, G2 dense, G5 |
| 5 Lake and River Basin | T1 on headlands, T3 | R3 in the river, R6 on banks | D2 (driftwood) | G4, G1 |
| 6 Peat Fens | T3 bleached snags | Few | D2 | G4 dense, G1 on hummocks |

## Accepting an asset

Check every asset before it enters `Content/Environment/Shared/` or the biome folder:

- **Licence.**
  - Allowed: the **Fab Standard License**, in either tier, or **CC0** (all of Poly Haven).
    - The **Personal** tier (for buyers with no more than $100,000 of gross revenue in the last 12 months, as the Fab EULA counts it) allows commercial release of a game, the same as **Professional**.
  - Not allowed: non-commercial Creative Commons licences (CC BY-NC and the like) and Editorial licences.
  - Write the source, licence and tier of each asset in a `SOURCES.md` next to it.
- **Scale and pivot.** Real-world size in centimetres, +Z up, pivot at the base centre (trees at the root flare).
- **Triangles.**
  - Rocks and dead wood: Nanite, at most about 300k source triangles.
  - Trees: game LODs with LOD0 at most about 60k triangles for a 15–25 m tree, or a Nanite version that measures well in the test map (realism rule 12).
  - Grass and heather clumps: at most about 3k triangles at LOD0, no Nanite unless it measures cheaper.
- **Textures.**
  - 2K by default. 4K only for hero cliffs (R1, R2).
  - Texel density about 512 px per metre on things the player passes close to, with a detail normal for close-ups.
- **Wind.**
  - Trees: Pivot Painter or SpeedTree wind.
  - Plants: simple vertex-colour wind.
  - All of it scaled by one wind value in the material collection.
  - World Position Offset off beyond 60–80 m (the component's *World Position Offset Disable Distance*).
- **Collision.**
  - Trees: a trunk capsule only.
  - Rocks: simplified hulls.
  - Ground cover: no collision.
- **Materials.** Re-pointed to our master materials (rock, foliage, bark). No asset keeps its own master material.
- **Look.** It reads as dark fantasy under the Step 1 rig: silhouette, decay, a muted palette. Compare with the paintings.

## Placement (PCG)

The WDD §4 rules, in three passes plus exclusion:

- **Pass 1, trees.**
  - Slope under 32°, density from the biome masks and elevation.
  - Thinning towards the treeline from about 220 m, and no trees above about 250–280 m (with noise, so the line isn't flat).
  - Self-pruning by distance between trees.
  - Thin the trees out through each 40–60 m ecotone and mix in T3 and bracken.
  - **Exception (decided 21 December 2026):** the sheltered firs on the citadel terrace and round the overlook (330–345 m, today `SM_TH_Firs`, seen in views 16–21) are **hand-placed hero trees**, not PCG scatter. They use the T2 species with the best variant, and each is placed and turned for its view.
- **Pass 2, rocks and dead wood.** Boulders and logs from `M_HC_Flow_Wetness` and `M_HC_Wear_Scree`, debris along undercut banks. Cliff assemblies (R1, R2) are placed by hand or by a separate cliff graph on slopes over 45°.
- **Pass 3, ground cover.** Filtered by canopy shade and moisture. Heather and tussock on the moors and grasslands, bracken under and between trees, reeds at the water's edge.
- **Exclusion.** `PCG_BuildPad_Exclusion` from `M_HC_BuildPads`, plus the walk routes, roads and the village streets.

**Cull distances** (realism rule 10):

| Layer | End cull (*start*) |
|---|---|
| Grass and heather (G1, G2) | 50 m |
| Bracken and reeds (G3, G4) | 100 m |
| Shrubs (G5) | 200 m |
| Small rocks and rubble (R6) | 150 m |
| Dead wood (D1–D4) | 150 m |
| Boulders, cliffs and trees | Not culled. They stream on the wide grid (below), with HLOD beyond it |

The Moor turf and Forest floor layers of the landscape (Step 2) must match the grass and fern colours, so that culling at 50–100 m shows no edge.

**Two World Partition runtime grids.** The walkthrough views look across kilometres (00b, 04, 19). If trees loaded only 256 m around the player, they would pop in at 256 m right across those views.

| Grid | Cells / loading range (*start*) | What goes on it |
|---|---|---|
| Main | 128 m / 256 m, as in the Gate 2 map. Check what `HighCitadel_Biome1` uses and set it to match | Ground cover, dead wood, small rocks and rubble, small props |
| `Trees_Cliffs` | 256 m / about 400–512 m | Trees, boulders, cliff assemblies |

- Beyond the wide grid's range, forests and cliffs show as HLOD built from the same actors.
- Until HLOD works, keep the far forest meshes (`SM_PineBelts`, `SM_V_CragPines`) as distance stand-ins.
- Run tree and cliff placement and ground cover as separate PCG graphs (or separate hierarchical generation levels), so each output can go to its own grid. In the test map, check how PCG in 5.8 assigns its partition actors to a runtime grid.
- Measure the streaming memory of the wide grid at the three benchmark points.

**Streaming.** PCG runs partitioned in the editor and saves its results into World Partition cells. No merged meshes, and no `is_spatially_loaded = False` on dressing (today `editor.py` sets it on every static mesh actor). Runtime PCG for grass can come later, after a memory test.

## What gets replaced

All of these are made by the walkthrough scripts today. Replace one area at a time and keep the 22 review cameras.

| Today | Area | Replaced by |
|---|---|---|
| `SM_MR_Trees`, `SM_LochPines`, `SM_PineBelts` | Moor, loch, far shores | T1, T2 by PCG, plus HLOD |
| `SM_RG_Firs`, `SM_GorgeFir`, `SM_TH_Firs`, `SM_TH_Forest`, `SM_V_CragPines` (the card-branch "Needle" firs) | River gate, valley, citadel | T2, T1 by PCG, plus HLOD |
| `SM_MR_Grass`, `SM_FellGrass`, `SM_Tussocks`, `SM_RiverHeather`, `SM_RG_Plants` | Moor, fells, river gate | G1, G2, G3, G5 |
| `SM_MR_Reeds` | Peat pools of 01 | G4 |
| `SM_MR_Wood` | Loch shore | D1, D2 (bleached) |
| `SM_GorgeStones`, `SM_RG_Stones` | River and valley | R3, R4 |
| `SM_MR_Slabs`, `SM_LochStrata` | Moor outcrops, loch shore | R5 |
| `SM_TP_Rock_*`, `SM_RG_Cliffs`, `SM_RiverCliffs`, `SM_Basalt`, `SM_V_ChasmWall`, `SM_V_PassRock`, `SM_VX_PassRock` | Rock skins over steep landscape (12–17), gorge cliffs, chasm | R1, R2 assemblies. Check the Nanite Overdraw view, and don't bury large hidden volumes |
| `SM_Shingle` | Loch shore | Landscape Shingle layer (Step 2) and R6 |

These stay for now: the far ranges (`SM_NorthernRanges`, `SM_WestHorns`, the vista skirt) until Gaea, and the falls (`SM_WeepingFalls`) until Gate 6. (Both changed on 25 December 2026: carved peaks stand over the smooth ranges in the north and east, and new falls replace the old ones. See [STEP4_ARCHITECTURE.md](STEP4_ARCHITECTURE.md#as-built-polish-round).) The mist meshes are handled in Step 1. The buildings and ruins (`SM_MR_Ruins`, `SM_TP_Gothic`, `SM_TH_*` architecture) are Gate 7: modular kits on trim sheets.

## Order of work

1. **Test map** (`L_HC_AssetTest`): import one asset of each kind (R1, R3, T1, G1, G2) with the master materials, under the Step 1 rig. Kevin approves the look in PIE. Measure the cost: `stat gpu`, the Nanite Overdraw view, memory.
2. Buy or download the rest of the approved list.
3. **PCG** in the moor area (views 01–03) first: three passes and exclusion. Then the river gate (04–06), the valley and village edges (07–18), the citadel (19–21).
4. Delete the replaced meshes for each area once its views hold up.
5. Set up HLOD for trees, and retire `SM_PineBelts` and `SM_V_CragPines`.

## As built (22 December 2026)

### Assets

Ten Poly Haven scans (CC0, 2K, 4K for R1 and R2) became 18 game meshes in `Content/Environment/Shared/{Rocks,DeadWood,GroundCover}`. Links, authors and licences: `SourceArt/Environment/Shared/SOURCES.md`. Every mesh was checked in Unreal: real size, pivot at the base centre, hull count, under 300k triangles.

| Slot | Mesh | Triangles | Hulls | Notes |
|---|---|---|---|---|
| R1 | `SM_HC_Cliff_Tall` (`rock_face_01`) | 20,174 | 17 | One-sided scan sheet: only against terrain |
| R2 | `SM_HC_Cliff_Ledge` (`mountainside`) | 153,472 | 20 | One-sided scan sheet |
| R3 | `SM_HC_Boulder_Large` (`boulder_01`) | 66,122 | 4 | Also the sea stack, 6.5–10 times larger and stretched |
| R4 | `SM_HC_Rock_Moss_A` to `F` (`rock_moss_set_01`) | 5,000–16,548 | 1 each | The set split into its six rocks. Its AO map is black underneath, so AO is off |
| R5 | `SM_HC_Slab` (`rock_face_02`) | 59,083 | 9 | The scan is an open sheet; it got a back (second material slot, the landscape's tiling cliff rock) |
| D1 | `SM_HC_Log` (`dead_tree_trunk_02`) | 83,128 | 5 | |
| D2 | `SM_HC_Driftwood` (`dead_tree_trunk`) | 101,802 | 3 | |
| D3 | `SM_HC_Stump` (`tree_stump_01`) | 41,046 | 1 | |
| D4 | `SM_HC_BranchPile` (`dry_branches_medium_01`) | 50,726 | none | A pile assembled from the scan's three branches |
| G3 stand-in | `SM_HC_Fern_A` to `D` (`fern_02`) | 784–2,384 | none | No Nanite, not in ray tracing |

Rocks and dead wood are Nanite with a fallback of about 4,000 triangles.

**Materials** in `Content/Environment/Shared/Materials`: `M_HC_Rock`, `M_HC_Bark` and `M_HC_Foliage`, one instance per scan, and `MI_HC_Driftwood*` (paler, dry, dark at the water line). Shader code in `SourceArt/Environment/Shared/Shaders`.

- Each scan is tinted from its measured mean albedo to a target colour, then graded by `MPC_HC_Grade`. Rock never goes below 0.04.
- Snow follows `SnowLine`. Moss sits on tops and north sides. Rocks are wet near water and on damp ground.
- The foot takes the ground's colour, roughness and normal from the virtual textures over 0.5–1 m, and never more than about 40% of the mesh's height.
- Plants bend in the wind. World Position Offset is off beyond 70 m.

### Swapping in the Fab packs

1. Import the pack, check it against [Accepting an asset](#accepting-an-asset), and give it an instance of `M_HC_Foliage` or `M_HC_Bark`.
2. Open `Content/Maps/Biome1_HighlandCitadel/PCG/DT_HC_Biome1_Palette` and change the **Mesh** cell of its rows. `StandInFor` names what each stand-in waits for: `T1_Pine`, `T2_Spruce`, `T3_Dead`, `G1_Tussock`, `G2_Heather`, `G3_Bracken_*`, `G4_Reeds`. Add rows for variants; `Weight` sets how often each is picked. No graph changes.
3. Put the same change in `ROWS` in `Walkthrough/step3_pcg.py`: the `tables` stage rewrites the table from there.
4. Generate again in `L_HC_AssetTest`, then switch passes 1 and 3 on in the biome map.

### PCG

| Graph | Runtime grid | Places | End cull |
|---|---|---|---|
| `PCG_HC_Pass1_Trees` | `Trees_Cliffs` | Trees on the forest floor under 32°, thinning from about 220 m, none above 250–280 m; lone dead trees on the moor | None |
| `PCG_HC_Pass2_Rocks` | `Trees_Cliffs` | Boulder fields, slab outcrops, cliff faces, the sea stack | None |
| `PCG_HC_Pass2_DeadWood` | Main | Driftwood on the storm line, stumps and logs on the forest floor, rubble | 150 m |
| `PCG_HC_Pass3_GroundCover` | Main | Bracken, heather, tussock, reeds | 50–100 m, wind off at 70 m |

- **Exclusion:** the subgraph `PCG_BuildPad_Exclusion` reads `T_HC_PCG_Masks` (`Walkthrough/pcg_masks.py`): routes, streets, pads, ruins, fences, buildings, water, the player start and 3.5 m round each review camera. The mask also holds the driftwood band, the outcrops with their lean, and the cliff faces.
- **Runtime grids:** PCG 5.8 has no setting for the runtime grid of its partition actors, so they all land on the main grid. `step3_pcg.py` sets `Trees_Cliffs` on them after generating. Regenerating by hand in the editor needs the same check.
- **Grids:** main 128 m cells, 256 m range; `Trees_Cliffs` 256 m cells, 512 m range.
- Only pass 2 is placed in the biome map. All four passes run in `L_HC_AssetTest`, with ferns and one script fir as stand-ins.

### Moor and loch (views 01–03)

4,367 instances and 5 hand-placed mossy boulders (`HC_Hero_Boulder_*`, the foreground of painting 02) replace `SM_MR_Wood`, `SM_MR_Slabs` and `SM_LochStrata`. Kevin approved the views in PIE on 22 December, and those three are deleted, actors and meshes. The area scripts no longer import or place them (`REPLACED` in `editor.py`); copies are in `Saved/HighCitadel/Backup_MoorMeshes_Deleted`. The beach stumps and logs inside `SM_FellFence` are cut out; the fences stay.

**Checked on every instance:** none on a route, in a building or a ruin, none reaching the track, none in the water. Streaming generation has no errors.

### Measured

Editor viewport, High, same session; compare with each other, not with PIE.

| | GPU frame |
|---|---|
| View 01: old script meshes → scans | 8.66 / 8.81 → 8.93 / 8.94 ms |
| View 02 | 8.50 / 8.51 → 8.73 / 8.82 ms |
| View 03 | 8.15 → 8.42 ms |
| Test map: nothing, rocks and wood, everything with 105,000 stand-in plants | 7.12–7.72, 7.35–7.83, 7.84–8.11 ms |

- Always-resident ray tracing memory: 69 MiB (limit 80). Texture streaming asks for about 190 MB; video memory in use 3.6 of 7.2 GB.
- Nanite Overdraw: moderate on the slabs and the stack, low elsewhere. The hot spots are the town's stacked rock skins far behind (`overdraw_moor.jpg`), which R1 and R2 replace later.
- Nanite on those skins (Step 2) saves 1.2–1.8 ms at views 01, 05 and 08.
- All 22 views stay within 0.05 EV of Step 2.

Captures: `Saved/HighCitadel/Step3_Moor` (`sheet_01-03.jpg`: painting, Step 2, Step 3; `CloseUps/closeups.jpg`) and `Saved/HighCitadel/Step3_AssetTest`.

### Still open

- **The slabs are craggy, not columnar.** Paintings 02 and 03 show straight jointed columns. This is the strongest reason to get the Fab basalt or slate pack (R1, R5).
- **The sea stack is a broad crag**, not the thin pinnacle of painting 01.
- **Nothing shows beyond 512 m in play** until HLOD is built: the stack and the outcrops pop in across the long views (00b, 04).
- The pebbles (`SM_Shingle`) are faceted close up, and the reeds, heather and grass blades are still script meshes.
- `rock_moss_set_01` has about 150 pixels per metre at 2K, below the 512 target. Its detail normal hides most of it.
- No PIE frame time yet.

### Rebuild

From `SourceArt/Biome1_HighlandCitadel/Walkthrough/`, scripts in `SourceArt/Environment/Shared/Scripts` first: `fetch_models.py`, `prepare_models.py`, then `pcg_masks.py` (after `ground_layers.py`). Then `run.ps1 step3` with `HC_SKIP_CHECK=1`, `HC_LOCH_LEVEL=60` and `HC_STEP3` = `import,materials,report`, `tables,graphs`, `testmap`, `pcgtest` (with `HC_LEVEL=L_HC_AssetTest`) or `grids,beach,place`.

## As built, Step 3b (23 December 2026)

Committed together with Step 3c, which works in Kevin's review of it. This replaces the stand-ins and the "Swapping in the Fab packs" steps above.

**Palette.** 28 meshes against a cap of about 25; the table is `ROWS` in `Walkthrough/step3_pcg.py`, written to `DT_HC_Biome1_Palette`. Assets, ids and what was left out: `SourceArt/Environment/Shared/SOURCES.md`. The packs themselves stay outside the game's references: every mesh used is a copy in `Content/Environment/Shared` with an `M_HC_Rock`, `M_HC_Bark` or `M_HC_Foliage` instance.

- The Megaplant pines are rebuilt as plain static meshes. No PVE skeletal tree is in any map, so the packaged-build test of Rule 12 was not needed or run.
- Trees are Nanite with preserved area and a ray tracing fallback of about 2,500 triangles, and have no Lumen cards. Plants have four plain levels, no collision and no shadow. Wind stops at 70 m for trees and 35 m for plants.
- Leaf textures keep their alpha coverage in the mips. Without it the grass vanished at 15 m.

**Placement.** `HC_AREA` = `Moor`, `RiverGate`, `Town` or `Citadel` limits `place` to one area. Areas don't overlap. The mask (`pcg_masks.py`) also holds the river banks, the old fir sites at the gate, the cliff patches of the gorge, a band near the routes for ground cover, and a view cone per review camera without trees (14 m deep over the whole picture, 45 m in the middle).

**Retired** (and deleted in Step 3c). `SM_MR_Trees`, `SM_LochPines`, `SM_MR_Grass`, `SM_FellGrass`, `SM_Tussocks`, `SM_MR_Reeds`, `SM_RG_Firs`, `SM_RG_Plants`, `SM_RiverHeather`, `SM_RG_Stones` and `SM_TH_Firs` were hidden in the outliner folder `HighCitadel/Retired`; Git has their meshes in `d8bdc62`. `REPLACED` in `editor.py` stops the area scripts from placing them again. The terrace firs are 11 hand-placed heroes, `HC_Hero_Fir_01` to `11`. `SM_PineBelts`, `SM_V_CragPines` and `SM_TH_Forest` stay as distant stand-ins until there is tree HLOD.

**Rebuild:** `HC_STEP3` = `tables,graphs,place` with `HC_AREA`, after `pcg_masks.py`. The graphs are shared: after changing them, place every area again.

### Results of Step 3b

Editor viewport on the RTX 2070, High. Compare the numbers with each other, not with PIE.

| View | 01 | 02 | 03 | 04 | 05 | 06 | 12 | 14 | 16 | 19 | 20 | 21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Before (ms GPU) | 8.89 | 8.58 | 8.31 | 9.58 | 9.61 | 9.48 | 8.15 | 8.84 | 8.19 | 7.33 | 7.74 | 8.05 |
| After | 9.44 | 8.93 | 9.72 | 11.97 | 10.01 | 8.96 | 8.51 | 8.97 | 8.42 | 8.51 | 9.04 | 8.57 |

- Always-resident ray tracing memory: 69.4 → 31.2 MiB (limit 80). Video memory in use about 4.0 GB.
- Every tree, plant, rock, cliff and log placed (about 221,000): none on a route or building, none reaching the track. The full route check passed after all areas were placed; the moor was replanted once more afterwards and passed the instance check.
- Nanite Overdraw: low on all scans, high in tree crowns. Views 12 and 14 are very hot round the falls; how much of that was there before Step 3b was not measured.
- `M_HC_Rock`: the Icelandic Rock Cliff normal makes no visible difference and is not used. The Icelandic Moss colour makes a barely visible one, costs under 3 MB and stays. `HC_ROCK_DETAIL=fab` and `HC_ROCK_MOSS=plain` rebuild the variants.

Sheets (painting, Step 3a, now): `Saved/HighCitadel/_Archive/Step3b_Moor`, `_Archive/Step3b_Gate`, `_Archive/Step3b_TownCitadel`, `_Archive/Step3b_AssetTest`.

### Open after Step 3b

- **View 01:** the reeds read as thin and leafy against the painting's bulrushes, and the big driftwood in the left foreground is gone.
- **Views 02, 03:** the outcrops are straight blocks, closer to the paintings, but not columns.
- **View 04:** the forest on the right stands taller, darker and nearer than painted, and is the dearest view (+2.4 ms).
- **Views 05, 06:** trees and boulders carry much less snow than the paintings; the firs beside the gatehouse and the boulders in the yard are gone. The yard counts as route, so nothing is planted there.
- **Town and gorge (07–18):** the change is small. The script rock skins stay; the cliff scans only dress patches of them.
- HLOD for `Trees_Cliffs`, PIE frame times, and a packaged build are not done.

## As built, Step 3c (23 December 2026)

Kevin's review of Step 3b (five fixes), the polish list before it, and HLOD. Committed 24 December 2026.

**Snow on trees and rocks** (`foliage.hlsl`, `surface.hlsl`). At 135–145 m the Step 3b curve gave no snow at all. Now:

- The height curve starts at 115 m (`SnowLine` − 125), and both shaders read the snow lying on the ground from `T_HC_GroundSnow`; the larger of the two counts.
- Needle cards stand at every angle, so on trees the shader asks how open a spot is to the sky (far out on its limb, or near the top) instead of using `Nw.z`. Small plants still use the normal.
- Snow scales with each leaf's own mean brightness (`Leaf brightness`). Against a fixed value whole cards went flat white and looked like paper.

**Leaves far away.** The bare trunks on the skylines came from the opacity mask in the small mips, not from Nanite. The mask is multiplied from 15 to 75 m (`Leaf fill far away`: pine and hemlock 1.83, spruce 1.38) and left alone up close.

**Palette.** The summer alder is out. `SM_HC_Cliff_Quarry` only stands on the river gorge walls; the moor outcrops are coast slabs and basalt ledges, leaning up to 36°. The two pines are rebuilt: trunk cut below the crown, lowest limbs reused further down, wind-swept, 21 m with the crown from 2.5 m, on their three baked levels without Nanite. The headlands mix them with hemlock and tall spruce. No dead pines are planted: 10 m of bare trunk reads as a telephone pole. The 24 pale trunks in `SM_FellFence` are gone too.

**Chasm and cliff walk.** 420 paper-cone firs were built into `SM_VX_CragPines`, `SM_VX_ChasmWall`, `SM_VX_PassRock` and `SM_VX_CitadelRock`. `cone_firs.py` cuts them out (the rock itself is unchanged) and `step3c.py chasmfirs` stands real spruces and hemlocks on the same spots, and on those of the belts in `SM_PineBelts`: 1,358 trees, 631 of them within 350 m of the route. `SM_PineBelts` is hidden in `HighCitadel/Replaced`, not deleted.

**Citadel firs.** Four of the 11 hero firs were rooted on the slope far below the hall terrace and came out 60–100 m tall, with needles as big as paddles. They now stand on the shoulder right behind the railing, 13–22 m tall.

**HLOD.** Layer `HLOD_HC_TreesCliffs` (instancing, nothing under 1.5 m), 512 m cells, seen to 2,500 m. 46 HLOD actors, 3.2 MB, which hold references only. The layer has to be on the PCG volume before it generates; set on the partition actors afterwards it crashes the next generation. Rebuild after every planting: `HC_STEP3=chasmfirs,hlod`, then `run.ps1 hlod`, again with `HC_HLOD_RESUME` if it asks for it.

**Deleted.** The 11 retired script meshes (Git: `d8bdc62`), the alder, and 155 old copies of Fab-made assets outside `Content/Environment/Shared/Fab`.

### Results of Step 3c

Editor viewport on the RTX 2070, High, as in Step 3b. Runs differ by about 0.3 ms.

| View | 01 | 02 | 03 | 04 | 05 | 06 | 08 | 12 | 13 | 14 | 16 | 19 | 20 | 21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Step 3b (ms GPU) | 9.44 | 8.93 | 9.72 | 11.97 | 10.01 | 8.96 | – | 8.51 | – | 8.97 | 8.42 | 8.51 | 9.04 | 8.57 |
| Step 3c | 10.01 | 9.61 | 10.08 | 11.67 | 9.82 | 9.34 | 8.22 | 8.71 | 8.80 | 9.16 | 8.29 | 8.35 | 9.29 | 8.68 |

- Ray tracing memory (limit 80 MiB): 30.1 always resident; everything referenced, 76.6 at most (view 14). Video memory in use 3.5–3.8 GB.
- Placed by PCG: 4,075 trees, 16,439 rocks, 373 cliffs, 198,414 plants, 844 dead wood. None on a route or building, none reaching the track. The full route check passes.
- HLOD against the real thing, views 01, 03 and 04: no visible difference. All 478 cliffs and 5,422 of 5,449 trees are in it (the other 27 are small saplings); 3,100 small boulders are left out on purpose.

Sheets (painting, now): `Saved/HighCitadel/Step3c_Final/sheetA.jpg` (00b–10) and `sheetB.jpg` (11–21).

### PIE test (to fill in)

Kevin runs this; the steps are in [WORKFLOW.md, Step 3](../WORKFLOW.md#step-3--organic-palette). "Game GPU" is the `stat unit` GPU time minus the editor's own UI (1.52 ms in the Step 1 test). The target is 16.6 ms.

| View | Step 1 game GPU in PIE | Step 3 GPU (`stat unit`) | Step 3 game GPU | Notes |
|---|---|---|---|---|
| 01 loch | ≈ 15.1 ms | | | |
| 04 valley | not measured | | | |
| 08 village square | ≈ 13.2 ms | | | |
| 19 overlook | ≈ 10.4 ms | | | |

- HLOD switch at 512 m (popping, flashing, colour change):
- Copies side by side, edge of the ground cover:

### Open after Step 3c

- The PIE test above. No PIE frame times yet, and the switch to HLOD at 512 m has not been seen in play.
- A packaged build has not been tried.
- **Views 02, 03:** the outcrops look natural now, but lie lower and flatter than the steep, stacked slabs of the paintings.
- **View 04:** the forest on the right is still darker and denser than painted, and the view is still the dearest.
- **View 19:** ~~the valley forest (`SM_TH_Forest`) is still made of far stand-ins.~~ Solved in [Step 4](STEP4_ARCHITECTURE.md#view-19-and-the-woods), 25 December 2026: real conifers in its place.
- **Views 08–11, 16–18:** hardly touched by this step; their gap to the paintings is buildings and light. The buildings came with [Step 4](STEP4_ARCHITECTURE.md).

## Acceptance

- No two neighbouring trees or rocks read as copies (Gemini on views 01–06; Kevin in PIE).
- The ground cover has no visible cull line when walking.
- Frame time at the three benchmark points stays within the Step 1 target.
- Streaming memory (`stat streaming`) stays within budget.
- Every asset has its source and licence written down.
