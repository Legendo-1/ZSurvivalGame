# Step 4: modular architecture and hero props (Biome 1)

> Part of the realism track in [WORKFLOW.md](../WORKFLOW.md#realism-track-from-21-december-2026). It follows the [realism rules](../../../ENVIRONMENT_WORKFLOW.md#realism-rules-decided-21-december-2026), above all 13–15. Written 24 December 2026.

## Status

**Playtested and approved in PIE by Kevin on 25 December 2026; formal per-view PIE GPU ms logging deferred.**

Phase 4a, 24 December 2026:

- [x] Hub decision recorded, spec written, map backed up to `Saved/HighCitadel/Backup_BeforeStep4`
- [x] Trim sheets, building materials (compiled in Unreal) and `highland_kit.py`
- [x] All 42 meshes of the lower village built in Blender, with no gaps
- [x] Imported and placed on the map, rebuild guard tested
- [x] Checks, GPU and ray tracing numbers, captures and sheet: see [As built](#as-built-phase-4a)
- [x] Tripo props in place of the stand-ins, street lamps with tighter pools of light, cooler upper storeys: see [Second round](#second-round-24-december-2026-evening)
- [x] Kevin's walk in PIE, and the commit (25 December 2026)

Phase 4b, night of 24–25 December 2026:

- [x] Upper village, turning stairs and cliff lane (11, 12, 00b)
- [x] Moor abbey ruins (02, 03)
- [x] Outer gate and viaduct (04–07)
- [x] Chasm walk, watchtower, both bridges and the climb (12–15), crags merged into closed rock, chasm mist
- [x] Checks, cost, captures and sheets: see [As built, Phase 4b](#as-built-phase-4b)
- [x] Kevin's review, a walk in PIE, and the commit (25 December 2026)

Phase 4c, night and morning of 25 December 2026:

- [x] Cathedral, iron bridge, gate, porch and court (16–18), overlook (19), cloister with the closed portal door (20)
- [x] The citadel shows from afar (00b, 07–10, 15) without popping; HLOD rebuilt
- [x] View 19: real conifers and worn mountains in the eastern valley
- [x] `Hub_ThroneHall`, the throne hall as its own map (21); the old hall is gone from `HighCitadel_Biome1`
- [x] Checks of both maps, cost, captures and sheets: see [As built, Phase 4c](#as-built-phase-4c)
- [x] Kevin's review, a walk in PIE through both maps, and the commit (25 December 2026)

## Goal

Replace the script-made placeholder buildings in `HighCitadel_Biome1` with buildings that hold up when a player stands next to them: dark rubble stone, jettied oak frames, steep snowy slates, leaded glass with a room behind it. Everything is built for this biome, to match the paintings in `ConceptArt/Walkthrough/`. The City District houses and the Girona cathedral are **not** reused; only their way of working is (geometry, UVs, collision).

What was wrong with the placeholders:

- Hard box edges catch no light, so walls read as cardboard under an overcast sky.
- One material for a whole house, with colour from the script and no real texture.
- Windows are flat yellow glowing quads.
- Houses are stretched copies of six kits, and nothing joins them to the street.

## Decisions

| Question | Decision |
|---|---|
| Where the hub lives | The Throne Hall (21) becomes its own map, `/Game/Maps/Hub_ThroneHall`, entered through the Citadel's portal door at the end of the cloister (20). Kevin, 24 December 2026. See [WORKFLOW.md](../WORKFLOW.md#hub-decision-the-throne-hall-is-its-own-map) |
| How buildings are made | Python in Blender from one kit, [`highland_kit.py`](../../../../SourceArt/Biome1_HighlandCitadel/Architecture/highland_kit.py). No hand modelling, so every building can be rebuilt |
| Textures | 2 trim sheets for every edge and beam, CC0 Poly Haven tiling sets for the surfaces between them. One texel density: 512 px per metre on the trims |
| AI meshes | Tripo for props, statues and carved ornaments only, never for anything you walk on or through. Paid plan, no limit on the number of models (Kevin, 24 December 2026). Every model has to beat the kit version in the engine, or it is dropped |
| Light | Real lights only. A lit window glows a little (about 2.6 nits), and never lights the street by itself |

## The shared parts (Phase 4a)

### Trim sheets

`SourceArt/Environment/Shared/Architecture/trims.py` writes both sheets from CC0 textures: 2048 px for 4 m, with colour, normal, and a mask (R occlusion, G roughness, B metal). `trims.json` lists the strips.

| Sheet | Strips |
|---|---|
| `T_HC_Trim_Stone` | ashlar, two dressed-stone courses, cornice, sill, tread, plinth, coping, Gothic moulding |
| `T_HC_Trim_TimberIron` | two adzed beams, pegged beam, door planks, bargeboard, frame, siding, iron strap, iron, rust, beam end |

### Materials

In `/Game/Environment/Shared/Architecture/Materials`, built by `run.ps1 arch`. The HLSL is in `SourceArt/Environment/Shared/Shaders/arch*.hlsl`.

| Material | Does |
|---|---|
| `M_HC_Arch_Master` | Every wall, beam, roof and floor, with 13 instances. Reads the grade from `MPC_HC_Grade` (`ArchDesat`, `ArchBright`, `ArchWarmth`, `Wetness`). Adds soot in corners, runs down walls, splash and damp at the foot, wet stone at roughness 0.18–0.32, and snow where the bake saw the sky. On bare ground, the last centimetres of a wall take the street's own colour, roughness and normal from `RVT_HC_Ground`. On snowy ground the wall ends in a ragged snow line. Snow drifts use the landscape's own snow, without the building tone |
| `M_HC_Arch_Window` | Leaded diamond panes, each tilted a little, set back in the frame. Behind them a room drawn by ray, so it shifts as you walk past: beamed ceiling, panelled walls, a cupboard, one hanging lamp, and curtains just inside the glass. Frost creeps in from the edges. Dark windows are the same material without the lamp |
| `M_HC_Arch_Glow`, `_Ember`, `_Flame` | Lantern glass, coals, and flame cards |
| `M_HC_Arch_Decal` | Mud, trodden snow and wet pools along the wall feet and down the street, placed by script. Made from the landscape's own textures: a patch fills the joints between the setts first and leaves the tops of the stones bare |

### Mesh contract

Every building script follows this, so all of them share the same materials:

- **UV0**: metres along a trim strip, or the tiling texture's own repeat. **UV1**: 0–1 across each window pane; everywhere else its first number is the height above the ground in metres (9 = stands on nothing), which drives splash, damp and the blend with the street.
- **Vertex colour, baked by ray casts**: R lying snow (sky seen from above), G damp, B occlusion, A tone of the single stone or beam. No hand painting (rule 15).
- **Bevels**: 2.6 cm on stone, 1.3 cm on wood, on every structural edge. Big faces keep their flat normal and the bevel blends between them (weighted normals).
- **Collision**: convex `UCX_` hulls only, answering both movement and traces. No per-triangle collision.
- **Watertight**: about 5,000 test rays per house from outside. None may meet the back of a face through a gap wider than about 2 mm.
- **Nanite** for buildings, with a small fallback mesh for ray tracing. Props get three LODs instead, and nothing under 1 m is ray traced.

### Tripo props

[`prep_tripo_props.py`](../../../../SourceArt/Biome1_HighlandCitadel/Architecture/prep_tripo_props.py) turns a raw `.glb` into a game prop: real size, pivot on the ground, triangle budget, painted-in shadows fitted against the mesh's real sky exposure and divided out, own roughness, normal and AO maps, and convex collision. The list of models, the credits and the steps are in [`Architecture/Tripo/README.md`](../../../../SourceArt/Biome1_HighlandCitadel/Architecture/Tripo/README.md).

## Phases

### Phase 4a: lower village (views 07–10)

| What | How |
|---|---|
| 15 street houses (plots 1–7, 33–37, 68–70) | One unique mesh each, on the exact plot |
| 29 houses behind them (plots 15–18, 25, 26, 45–51, 58–64, 71–79) | 6 shared meshes, scaled to their plots |
| Covered bridge gallery (08, 09) | Stone arch with a timber gallery on top, and a crest on the keystone |
| Hearth refuge (10) | Vaulted undercroft with iron gates, brazier, benches |
| Gate passage winch (07) | The hoist with its chains and two lanterns, in the place of the old passage lights |
| Streets | Kerbs, retaining walls and steps |
| Props | Lamps, carts, braziers, barrels, crates, sacks, logs, anvil |

Where houses stand close, each one's overhang is limited to its own half of the gap. The tightest gap is by plots 35 and 68: 1.555 m between walls, 0.165 m between eaves.

### Phase 4b: upper village, gate, abbey and chasm

| Views | What | Replaces |
|---|---|---|
| 11–12 | The other 20 houses of `LowerVillagePlots.csv` (plots 8–14, 24, 32, 38–44, 52–54, 57, uphill of the bridge) and the turning stairs | `SM_VX_Plot*` on the upper plots, `SM_VX_TurnStairs`, `SM_VX_CliffLane` |
| 05–07 | Outer gate, its towers and the viaduct | `SM_RG_Gate`, `SM_RG_Iron`, `SM_RG_Timber`, `SM_VX_Portcullis` |
| 02–03 | Moor abbey ruins: broken pointed arches, coursed rubble, heavy moss | `SM_MR_Ruins` |
| 13–15 | Chasm watchtower, both bridges, the walk along the wall | `SM_VX_WatchHouse`, `SM_VX_EastGate`, `SM_VX_GorgeWalk`, `SM_VX_ChasmWall` (its masonry) |

New kit pieces: round and square towers, battlements, broken wall tops, big voussoir arches, iron girders. New texture work: moss on ruins, from the same baked masks.

### Phase 4c: citadel and hub

| Views | What | Replaces |
|---|---|---|
| 16–17 | Truss and arch bridge over the chasm, main gate | `SM_VX_CitadelBridge`, `SM_VX_CitadelGate` |
| 16–18 | Citadel front, belfry, spires, forecourt | `SM_VX_CathedralFront`, `SM_VX_Belfry`, `SM_VX_Spirework`, `SM_TP_Gothic` |
| 19 | Upper terrace overlook | `SM_TH_Overlook`, `SM_TH_Iron` |
| 20 | Cloister, with the grand portal door to the hub at its end | `SM_TH_Cloister` |
| 21 | **`Hub_ThroneHall`**: the hall as its own map, with its own light rig, player start and fast-travel point | `SM_TH_Hall`, `SM_TH_Props`, `SM_TH_Soft`: these leave `HighCitadel_Biome1` once the hub map works |

New kit pieces, in [`gothic_kit.py`](../../../../SourceArt/Biome1_HighlandCitadel/Architecture/gothic_kit.py): clustered piers, ribbed vaults, tracery and wheel windows, crocketed gables, pinnacles and spires, flying buttresses, pierced parapets, the great door.

The citadel shows from almost every view, so its buildings are always loaded and Nanite makes them cheap from afar. They need no HLOD of their own; HLOD stays with the trees and cliffs.

## Done when (each phase)

| Check | 4a | 4b | 4c |
|---|---|---|---|
| No material compile errors | Yes | Yes | Yes, both maps |
| `run.ps1 check` passes: route, stair risers and capsule clearance | Yes, 0 problems | Yes, 0 problems | Yes, 0 problems, both maps |
| Editor GPU time within about 1 ms of the phase before, at every view it touches | Yes, at most +0.88 ms | Yes, 8.0–11.2 ms | Yes, at most +0.63 ms. The hub is new: 11.6–12.2 ms |
| Always-resident ray tracing memory under 80 MiB, no new virtual shadow map or Nanite overflow warnings | Yes, 28.5 MiB, no warnings | Yes, 17.2 MiB, no warnings | Yes, 10.3 MiB (hub 4.3), no warnings |
| 1080p captures and a sheet: painting, before, after | Yes | Yes | Yes, all 22 views |
| Kevin's walk in PIE | Approved | Approved | Approved |

## Rebuild guard

Each zone script writes its own plan, `Architecture/step4_<zone>.json`: the actors to place, and the labels of the old ones it took over. Every old build mode (`moor`, `rivergate`, `gate`, `valley`, `village`, `pass`, `passlight`, `outcrops`, `town`, `citadel`, `throne`) skips those labels, and `editor.py` runs `arch.py`'s place stage again afterwards. So the old `SM_VX_*`, `SM_TP_*` and `SM_TH_*` boxes can't come back, and neither can the two cloud cards that `village` used to bring back (`HCW_TownClouds`, `HCW_Pass_HighClouds`).

- **`layout` refuses to run on the finished map.** It would lay out the first greyboxes again. `HC_LAYOUT=1` overrules that.
- **How it was tested:** on 24 December `town`, `rivergate` and `village` ran for real on a copy. On 25 December all eleven modes ran in memory only: 0 actors differed afterwards, and nothing was saved. A real run also rewrites all 256 landscape tiles, so back up first and put the tiles back.
- The hub has no old modes. `run.ps1 hub` builds it from `hub_hall.json`.

## As built, Phase 4a

Built, checked and measured on 24 December 2026. Committed on 25 December 2026, after Kevin's playtest.

### On the map

- **128 actors from 40 meshes:** 15 street houses, 29 houses behind them (6 shared meshes), the covered bridge, the hearth refuge, the gate winch, one mesh for kerbs, retaining walls and steps, and 80 props. With them 27 lights and 145 decals.
- 82 old actors are gone: 63 were replaced under the same name, and 19 are no longer needed (17 old lights, 2 old prop meshes). All 82 are in `Saved/HighCitadel/Backup_BeforeStep4`.
- A street house has 37,000 to 77,000 triangles, the bridge 105,000. All 42 meshes together have 1.5 million.
- **Gaps:** 0 in about 5,000 test rays per house, and 0 in the bridge.
- The 5 Tripo props are still stand-ins from `highland_props.py`: lamp, cart, brazier, crest, anvil.

### Checks

`run.ps1 check` on the final map, points tested and problems found:

| Route | Village lane | Terrace steps | Upper lane | Outpost exit | Hearth floor | Upper stairs | Clearance |
|---|---|---|---|---|---|---|---|
| 6,452 / 0 | 574 / 0 | 240 / 0 | 694 / 0 | 137 / 0 | 33 / 0 | 174 / 0 | 0 problems |

The routes outside the village (mountain, citadel, gorge, west approach, east bank, riverbed) also have 0 problems. The `arch`, `probe` and `check` logs show no material compile errors. The old build modes (`town`, `rivergate`, `village`) do log "Failed to compile Material" while they rebuild a material one input at a time. That is not new, and the finished materials compile.

### Cost

Editor viewport on the RTX 2070, High, 240 frames per view, as in Step 3c. Runs differ by about 0.3 ms. Compare the numbers with each other, not with PIE.

| View | 00b | 06 | 07 | 08 | 09 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|
| Step 3c (ms GPU) | 8.39 | 9.34 | 8.96 | 8.22 | 7.88 | 7.85 | 7.79 | 8.71 |
| Step 4a (ms GPU) | 8.33 | 9.12 | 8.95 | 8.34 | 8.46 | 8.73 | 8.09 | 8.67 |
| Difference | −0.06 | −0.22 | −0.01 | +0.12 | +0.58 | +0.88 | +0.30 | −0.04 |

- View 10 rises most. Its fire casts real shadows now.
- Ray tracing memory (limit 80 MiB): 30.1 → **28.5 always resident**. Everything referenced: 69.2 at most (00b).
- Video memory in use 3.5–3.9 GB. Draw calls 757–1,491; the most is view 07, up from 1,137.
- Virtual shadow maps: no warnings in any view. The overflow warning that view 08 had before is gone.
- Nanite overdraw: the new buildings stay in the normal range. The bright bars in views 07–11 come from one old mesh, the script-made chasm wall `SM_VX_PassRock`: they stay when all of Step 4 is hidden, and go when only that mesh is hidden. Nanite's draw pass still costs just 0.20–0.25 ms in views 08 and 09. Fix it with the chasm in Phase 4b.

### Captures

In `Saved/HighCitadel/Step4a_Village/`, all 1920 × 1080: `00b`, `07`–`11`, and close-ups of a house corner, a wall foot, a lantern, the forge, the street, and one window from two places. Sheets: `sheet_07-10.jpg` and `sheet_00b.jpg` (painting, Step 3c, Step 4a) and `sheet_closeups.jpg`.

View 00b hardly changes: it mostly shows the upper village, which is Phase 4b.

### Learned

- **`MPC_HC_Grade` and the landscape:** when the collection grows past a storage step (4 numbers or 1 colour each), it gets a new id, and Unreal marks all 256 landscape tiles as outdated. A colour for the building tint did that. The tint is now one number, `ArchWarmth`, which fits in the space that was there, so the tiles are back to their committed state and stay there. The collection is now full: the next number or colour added to it will mark the tiles again. They only differ in a stored check value, so they can be reverted when that happens, as long as the collection goes back too.
- **Thin details from the runtime virtual texture look grainy.** Unreal picks its mip with per-pixel noise, and one texel is 6 cm. So walls only take soft colour from it, and the decals read the landscape's textures directly.
- **Local fog volumes need both a radial and a height extinction.** With one of them at 0, nothing is drawn. `HCW_StreetMist` was fixed. Step 1's `HC_Fog_EastValley` and `HC_Fog_Chasm` had radial 0, so they drew nothing. `HC_Fog_Chasm` was fixed in Phase 4b.

### Second round, 24 December 2026, evening

- **Tripo props** replaced the stand-ins where they were better: cart, anvil, crest, tavern and smithy signs, supply wagon, market goods, gargoyle, fountain, fire basket. The street lamp and the notice board stay kit pieces: the Tripo versions were too bulky or lumpy. Every model with task id and prompt: [`Architecture/Tripo/README.md`](../../../../SourceArt/Biome1_HighlandCitadel/Architecture/Tripo/README.md).
- **Cooler streets:** the lamps have hoods now (light profile `IES_HC_Lantern`: down and sideways, not up) and a tighter radius. The upper gables and the middle of the street read slate-blue again.
- Full check: 0 problems. Backup: `Saved/HighCitadel/Backup_AfterStep4a`. Pictures: `Saved/HighCitadel/Step4a_Tripo/`.

## As built, Phase 4b

Built, checked and measured in the night of 24–25 December 2026. Committed on 25 December 2026, after Kevin's playtest.

| Zone | Script | What stands there |
|---|---|---|
| Upper village | `upper_village.py` | The 20 upper houses, the turning stairs, the upper street, the cliff lane, and their props |
| Moor ruins | `moor_ruins.py` | Double arch on the crest, broken nave arcade, tall porch arch, fallen stones, carved crosses and gravestones, one abbey relief |
| Outer gate | `outer_gate.py` | Gatehouse with two round towers, portcullis, lancets and wall reliefs, viaduct, guard hut, spiked barricades, lamp pillars, guardians |
| Chasm | `chasm_pass.py` | Walk along the wall, watchtower, both bridges, the climb of view 15 with its chain posts |

Map now: 285 Step 4 actors, 69 lights and 232 decals. Each zone script writes its own `step4_<zone>.json`.

**Rock.** The crags of the town, gorge and chasm were thousands of overlapping blocks: 78 to 88% of their surface lay inside other blocks, and Nanite drew all of it. That was the cause of the bright overdraw bars in 07–11. `crag_rock.py` turns each crag into one closed rock, keeps the visible surface and the trees where they were, and carves beds and joints near the route. The material is `M_HC_Crag`.

| Mesh | Surface before | After |
|---|---|---|
| `SM_VX_PassRock` | 3,918,928 m² | 511,839 m² |
| `SM_VX_ChasmWall` | 1,181,157 m² | 153,420 m² |
| `SM_VX_CragPines` | 710,371 m² | 76,748 m² (with the cutting of [Phase 4c](#rock-and-mist)) |
| `SM_VX_CitadelRock` | 234,974 m² | 105,056 m² |
| `SM_RG_Cliffs` | 264,540 m² | 57,379 m² |

**Mist.** `HC_Fog_Chasm` works now, with a small radial extinction, and there is a second volume under the watchtower bridge. More volumes followed in Phase 4c. `fog_volumes.json` holds the values in metres; `fog_volumes.py` turns them into Unreal's units (it reads extinction per sphere radius).

**Light in deep vaults.** Lumen alone leaves the covered lane black. A soft, sky-coloured rect light the size of the opening stands for the daylight there (`HCW_Daylight_*`).

**Landmarks from afar.** After a jump of the camera, Nanite first shows the smallest version of a mesh, and that gatehouse had no spires and no windows. Landmarks now keep 128 to 1,024 KB of their detail loaded at all times (`resident=` in the zone scripts).

### Checks and cost, Phase 4b

Full check on 25 December, 00:21: 0 problems on every route, stair and lane; 256 landscape tiles unchanged; no material compile errors.

| View | 00b | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ms GPU | 8.39 | 9.32 | 10.09 | 11.18 | 9.31 | 8.96 | 9.01 | 8.25 | 8.46 | 8.55 | 8.03 | 8.74 | 8.44 | 8.92 | 8.74 |

- Ray tracing memory that always stays loaded: **17.2 MiB** (28.5 after 4a, limit 80). Referenced: 68.3 at most.
- Video memory in use: 3.4–4.0 GB. No virtual shadow map or Nanite warnings.
- Pictures and sheets: `Saved/HighCitadel/Step4b/`. Backup: `Saved/HighCitadel/Backup_AfterStep4b`.

### Changed after Phase 4b

- The coping of the watchtower bridge carries real lying snow, the fire basket stands beside the tower door, and the watch bell hangs past the far gate, where people see it. Both had stood in a dip below the path.
- The town streets got soft daylight at the covered lane, the turning stairs and the upper street. Lumen alone left them too dark; it costs up to 0.6 ms in views 07–11.

## As built, Phase 4c

Built, checked and measured on 25 December 2026. Committed on 25 December 2026, after Kevin's playtest.

| Zone | Script | What stands there |
|---|---|---|
| Cathedral | `cathedral.py` | West front with a deep portal, carved relief, niche statues, the great window and two turrets; eight bays a side with flying buttresses; transept with wheel windows, tower and crocketed spire; the choir |
| Citadel | `citadel_high.py` | The path to the bridge, the iron bridge on lattice girders, the gate with its broad steps, the vaulted porch, the ruined walk, the terrace with its pavilion, the court with chain posts, two tall arches of a fallen transept |
| Cloister | `cloister.py` | The overlook, three vaulted bays with blind tracery, the closed door in its five orders, tombs, the hall seen from outside, the bell tower |
| Throne hall | `hub_hall.py` | The hall of [the hub map](#the-hub-map) |

Tripo ornaments: four different statues, two gargoyles, the portal relief, door knockers, crest, urns, tombs, a small stone chapel, braziers and lamps. List: [`Architecture/Tripo/README.md`](../../../../SourceArt/Biome1_HighlandCitadel/Architecture/Tripo/README.md).

**The biome map now:** 386 Step 4 actors, 94 lights and 232 decals.

- **Seen from afar:** all buildings are always loaded, and the landmarks keep 64 to 1,024 KB of their Nanite detail in memory, so the citadel stands complete in 00b, 07–10 and 15. Ray tracing uses a small stand-in with 3 to 5% of the triangles.
- **The old hall is gone** from the map: `SM_TH_Hall`, `SM_TH_Props`, `SM_TH_Soft` and every light inside. They are in `Saved/HighCitadel/Backup_AfterStep4b`.
- **Seven old actors are hidden, not deleted,** in the folder `HighCitadel/Replaced`: six mist cards that ended in hard edges (`HCW_TP_Mist`, `HCW_TP_ValeMist`, `HCW_TH_Mist`, `HCW_ChasmMist_15`, `_16`, `_24`; since the polish round every `HCW_ChasmMist_*`) and `HCW_SM_Basalt`, smooth slabs in front of the detailed crag. The list is `RETIRED` in `fog_volumes.py`.
- **Cameras 19 and 20** moved a little to match their paintings better. `HCW_View_21` stands in the hub map.

### View 19 and the woods

- `valley_woods.py` puts 11,842 Step 3 conifers where the paper forest `SM_TH_Forest` stood, thinner with the distance, and 177 on the bare hill behind the lower village (00b). `woods.py` plants them as instances.
- `far_peaks.py` (then `east_peaks.py`) builds `SM_VX_EastPeaks`: the smooth cones beyond the valley, raised a little and worn down by simulated water.
- `HC_Fog_EastValley` draws now, and a second, thinner volume lies over the lake. The ridges stay dark.

### Rock and mist

- `SM_VX_CitadelRock` got a snowy shoulder under the cathedral and crags under the terraces (`citadel_rock.py`).
- **A rock stood across the gorge stairs.** `SM_VX_CragPines` covered the steps between views 12 and 13 (metre 1,488 to 1,503 of the route), and a player would have walked through it. The route check can't see that, because the crags have no collision. It has a cutting there now (`CUT` in `crag_rock.py`). To find such places, the whole walk was photographed every 38 m, and every rock near the route was tested against the walking space by its real shape: 0 places left.
- Seven local fog volumes: Weeping Chasm, iron bridge, cathedral, great rock, village, eastern valley and its lake (`fog_volumes.json`).

### The hub map

`/Game/Maps/Hub_ThroneHall`, built by `run.ps1 hub` from `hub_hall.json`. No World Partition, landscape or planting: everything is there once the map has loaded.

- **The hall:** five vaulted bays with side aisles and an apse with three tall windows; clustered piers with carved capitals; the fire pit in the middle; a red carpet up to the high throne.
- **Stations:** gunsmith, forge, anvil and grindstone on the left; war table, map cabinet and alchemy on the right; weapon racks, armour, chests and books in the aisles. No placeholder boxes.
- **Light:** the biome's overcast sky seen from indoors, a low soft sun behind the northern windows, the fire and the lanterns, all casting shadows. `HC_Grade` is bound to the hall and has the biome's values.
- **Travel:** `Start_Hub` (the player start) stands inside the door, and `HC_Door_ToCloister` opens the biome map (made in the [polish round](#doors-between-the-two-maps-20-21)). `HC_FastTravel_Anchor` (the stone rose in the floor) is a marker with a tag.
- 149 actors, 30 lights and 5 soft daylight openings.

### Checks and cost, Phase 4c

`run.ps1 check` walks and captures both maps. Last run on 25 December, 07:10, from a cold start, points tested and problems found:

| Route | Village lane | Terrace | Upper lane | Upper stairs | Outpost exit | Hearth floor | Gorge lane | West approach | Mountain route | Citadel route | East bank | Riverbed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 6,415 / 0 | 574 / 0 | 240 / 0 | 694 / 0 | 174 / 0 | 137 / 0 | 33 / 0 | 1,068 / 0 | 924 / 0 | 1,586 / 0 | 610 / 0 | 130 / 0 | 130 / 0 |

- **Hub:** 178 m² of floor can be reached from the player start, the highest step is 25.5 cm, and all 15 stations can be reached.
- No material compile errors, no virtual shadow map warnings, and Git sees none of the 256 landscape tiles as changed.

Editor viewport on the RTX 2070, High, as in the phases before. Runs differ by about 0.3 ms.

| View | 00b | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Step 3c (ms GPU) | 8.39 | 10.01 | 9.61 | 10.08 | 11.67 | 9.82 | 9.34 | 8.96 | 8.22 | 7.88 | 7.85 |
| Step 4, final | 8.30 | 9.76 | 9.45 | 10.10 | 11.17 | 9.31 | 8.89 | 9.35 | 8.88 | 9.02 | 9.03 |

| View | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Step 3c (ms GPU) | 7.79 | 8.71 | 8.80 | 9.16 | 8.73 | 8.29 | 8.29 | 7.93 | 8.35 | 9.29 | 8.68 |
| Step 4, final | 8.61 | 8.91 | 8.43 | 8.44 | 8.08 | 7.90 | 8.04 | 8.74 | 8.75 | 8.84 | 11.73 (hub) |

- On average the biome costs what it did before Step 4: 8.95 ms, 8.91 before.
- **Ray tracing memory that always stays loaded: 10.3 MiB** (30.1 after Step 3c, limit 80), hub 4.3. Referenced: 35–67 MiB.
- Video memory in use: 3.5–4.1 GB, hub 2.5–2.6 GB. Draw calls: 367–1,428.
- After this measurement only the bell, the fire basket and the bridge's snow changed.

### Captures, Phase 4c

In `Saved/HighCitadel/Step4_Final/`, all 1920 × 1080: the 22 views, `sheetA.jpg` (00b–10) and `sheetB.jpg` (11–21) with painting, Step 3c and Step 4, 30 close-ups in `closeups/`, and their sheets `sheet_closeups_4b.jpg` and `sheet_closeups_4c.jpg`. The full check log lies beside them.

## As built, polish round

Built, checked and measured on 25 December 2026, after the first review. Committed on 25 December 2026, after Kevin's playtest.

### Moor path between 01 and 02

The bake had cut the path 4 to 8 m deep through two hummocks. On the 1 m grid of the landscape, the edges of that cut turned into rows of teeth. `moor_banks.py` wears the ground back until it is no steeper beside the path than a grown-over bank (metre 50 to 215 of the route).

| Ground beside the path | Median slope | 95% | Steepest | Steeper than 45° |
|---|---|---|---|---|
| Before | 25° | 70° | 79° | 1,010 cells of 1 m² |
| After | 27° | 37° | 58° | 36 |

- The path itself keeps its height, and 20 m away nothing changes.
- **Only 3 landscape tiles** changed, and the 4 PCG actors whose rocks and plants stand on them. The other 253 tiles are byte for byte those of the last commit.
- `run.ps1 landscape` with `HC_LAND=patch,verify` writes such a window through the helper plugin `HCPolish` and saves only what it touched (`SAVE_ONLY` in `editor.py`). The physical materials are rebuilt before saving, so Unreal has nothing left to rebuild.

### Far peaks (00b, 08, 16)

`far_peaks.py` took over from `east_peaks.py` and builds both ranges with the same simulated water: `SM_VX_EastPeaks` as before, and `SM_VX_NorthPeaks` (223,418 triangles) over the smooth cones of `SM_NorthernRanges`. The northern peaks get sharp summits and ridges first, because water alone leaves a round cone round. No collision, no shadow, not in ray tracing. The two smooth hills at the top right of 00b are the landscape itself.

### Weeping Falls (12–14)

`waterfall.py` and `arch_water.py` replace the flat strips of `falls.py`.

- **Shape:** wet ledges on the smooth rock wall, then the water worked out column by column: it leaps off the crest, speeds up, slides where the wall comes out to meet it, and breaks white on every ledge. Dark rock shows between the strands.
- **Material** (`M_HC_Falls`, `falls.hlsl`): the patterns move at the speed of the falling water. It is see-through, with foam and gaps, and soft where the water meets rock and pool. Nothing glows: all light comes from the rig.
- **Spray:** four Niagara actors with lightweight emitters, at the pool, on the lower lip and deep in the chasm. The mist between the walls is `HC_Fog_Chasm`.
- All old mist cards of the chasm glowed by themselves, and are hidden now.
- **Cost** of water and spray together, shown and hidden in the same run: 0.7 ms in view 12, 0.6 ms in 13, 0.3 ms in 14 (limit: about 1 ms).
- **Tuning:** `Amount of water` in `M_HC_Falls`. The water is up to three layers deep, and each layer has a material slot of its own, so that Unreal draws them from the back to the front.

### Doors between the two maps (20, 21)

The great door at the end of the cloister and the door of the hall are real ways through now: `AZTravelDoor` in C++, on the interaction system the pickups use. The prompts are "[E] Enter the Throne Hall" and "[E] Return to the Cloister". The screen fades out, the other map opens, and the player stands inside its door with everything they carried. How it works, also for co-op: [MULTIPLAYER.md](../../../Systems/MULTIPLAYER.md#doors-to-other-levels).

- `travel_doors.py` places both doors and both player starts. `run.ps1 check` tests on both maps that the door is in reach and in sight, that there is a floor and room at the start, and that the closed leaves stop a player.
- `run.ps1 gametest` starts the real game and goes through both doors.
- The stone rose in the hall (`HC_FastTravel_Anchor`) is still only a marker.

### Found on the way

- **No floor in front of the great doors.** The stone in the recess of three doors (cathedral, cloister, hall) had no collision, and a player would have sunk into it. The overlook's collision lay 30 cm below its paving. Both are fixed.
- **Holes in the cliffs (12–17).** The black shards in the rock of view 12 were gaps in the script-made skins `SM_TP_Rock_*`: one looked behind them. `town_props.py` closes small gaps and tucks the rim into the ground.

### Texture sizes

Nothing changed, because no prop under 1.2 m has a 2K texture: all of them have 1K already, and the smallest prop with 2K is the 2.2 m abbey relief. 512 px for the small ones would free about 8 MB of video memory, and wood, leather and pages get visibly softer up close.

### Git

`Architecture/Tripo/Processed/` (652 MB) is on disk only, like `Raw/`: `prep_tripo_props.py` makes it from `Raw/`. **Nothing in Git can bring `Raw/` back (208 MB), so keep a copy of it.** Step 4 adds 1.49 GB to Git LFS, down from about 2.1 GB. The largest file is `SM_VX_PassRock` (146 MB).

### Checks and cost, polish round

`run.ps1 check` finds 0 problems on both maps, and the hub walk covers 179 m². Editor viewport on the RTX 2070, High. Runs differ by about 0.3 ms. The falls got a third more water after this measurement, which adds about 0.1 ms in 13 and 14.

| View | 00b | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ms GPU | 8.54 | 9.79 | 9.41 | 10.04 | 11.30 | 9.45 | 9.01 | 9.14 | 9.00 | 9.14 | 9.22 |

| View | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ms GPU | 8.55 | 8.95 | 8.87 | 8.88 | 8.34 | 7.99 | 8.22 | 8.81 | 8.82 | 9.06 | 11.73 (hub, Phase 4c) |

- Average of the biome: 9.07 ms (8.95 before this round).
- **Ray tracing memory that always stays loaded: 9.0 MiB** (10.3 before; limit 80), hub 4.3. Referenced: 66 MiB at most.
- Video memory in use: 3.5–4.0 GB, hub 2.6 GB.

Captures: `Saved/HighCitadel/Step4_Polished/`, all 1920 × 1080: the 22 views, `sheet_polished_A.jpg` (00b, 01, 02, 08) and `sheet_polished_B.jpg` (12, 13, 14, 16) with painting, Phase 4c and now, and close-ups of the falls, the cloister door and the moor path.

## Open after Step 4

- **GPU time per view in PIE** (deferred): `stat unit` at 08, 16 and in the hub. Kevin approved the look and the frame rate in play.
- **The travel stone** in the hall is only a marker so far.
- **The gorge river** (`SM_GorgeRiver`) doesn't flow yet, unlike the falls that feed it.
- **A sharp notch on the skyline of the moor**, about (113 to 133, −775) m: a cut like the one at the moor path, in a hill away from the route.
