# Sources of the shared environment assets

Every asset here has a licence that allows a commercial game. Written by `Scripts/fetch_models.py` on 22 December 2026.

## Models from Poly Haven

Licence: **CC0** (public domain, no attribution needed; https://polyhaven.com/license). Triangle counts are the ones the site gives for the download; the game meshes are listed in STEP3_ORGANIC_PALETTE.md.

| Slot | Asset | Use | Triangles | Size (m) | Textures | Authors | Licence |
|---|---|---|---|---|---|---|---|
| R1 | [rock_face_01](https://polyhaven.com/a/rock_face_01) | Cliff face, tall (fallback until a Fab basalt cliff is chosen) | 20,174 | 7.11 × 5.62 × 4.98 | 4K | Dario Barresi | CC0 |
| R2 | [mountainside](https://polyhaven.com/a/mountainside) | Cliff face, wide or ledge (fallback) | 287,755 | 10.21 × 5.25 × 10.53 | 4K | Dario Barresi, Rico Cilliers | CC0 |
| R3 | [boulder_01](https://polyhaven.com/a/boulder_01) | Boulder, large | 123,976 | 1.27 × 1.83 × 1.0 | 2K | Rico Cilliers | CC0 |
| R4 | [rock_moss_set_01](https://polyhaven.com/a/rock_moss_set_01) | Boulder group, mossy | 63,127 | 8.0 × 6.95 × 1.77 | 2K | Kless Gyzen | CC0 |
| R5 | [rock_face_02](https://polyhaven.com/a/rock_face_02) | Slab outcrop, tilted (fallback) | 29,566 | 4.87 × 3.47 × 4.73 | 2K | Dario Barresi, Rico Cilliers | CC0 |
| D1 | [dead_tree_trunk_02](https://polyhaven.com/a/dead_tree_trunk_02) | Fallen log | 155,864 | 4.05 × 1.06 × 1.06 | 2K | Jenelle van Heerden, Rico Cilliers | CC0 |
| D2 | [dead_tree_trunk](https://polyhaven.com/a/dead_tree_trunk) | Short log, loch driftwood | 101,802 | 3.05 × 0.28 × 0.29 | 2K | Rob Tuytel | CC0 |
| D3 | [tree_stump_01](https://polyhaven.com/a/tree_stump_01) | Stump | 41,046 | 1.43 × 1.59 × 0.57 | 2K | Rob Tuytel | CC0 |
| D4 | [dry_branches_medium_01](https://polyhaven.com/a/dry_branches_medium_01) | Branch pile | 16,803 | 1.06 × 1.3 × 0.34 | 2K | Rico Cilliers | CC0 |
| G3 stand-in | [fern_02](https://polyhaven.com/a/fern_02) | Bracken stand-in for testing, until the Fab ground cover arrives | 6,232 | 1.97 × 1.72 × 0.43 | 2K | Rob Tuytel, Rico Cilliers | CC0 |

## Ground textures from Poly Haven (Step 2)

Licence: **CC0**. 2K, in `Biome1_HighlandCitadel/Textures/PolyHavenGround/`.

| Landscape layer | Asset | Licence |
|---|---|---|
| Rock | [rock_face_03](https://polyhaven.com/a/rock_face_03) | CC0 |
| Scree | [gravel_stones](https://polyhaven.com/a/gravel_stones) | CC0 |
| Turf | [sparse_grass](https://polyhaven.com/a/sparse_grass) | CC0 |
| Forest | [forest_ground_04](https://polyhaven.com/a/forest_ground_04) | CC0 |
| Mud | [brown_mud_02](https://polyhaven.com/a/brown_mud_02) | CC0 |
| Snow | [snow_02](https://polyhaven.com/a/snow_02) | CC0 |
| Shingle | [river_small_rocks](https://polyhaven.com/a/river_small_rocks) | CC0 |
| Cobble | [cobblestone_floor_001](https://polyhaven.com/a/cobblestone_floor_001) | CC0 |

## Building textures and trim sheets (Step 4)

Licence: **CC0**. 2K. The first six are in `Shared/Architecture/PolyHaven/`, the others in `Biome1_HighlandCitadel/Textures/`.

| Used for | Asset | Authors |
|---|---|---|
| Dark rubble walls, retaining walls | [rustic_stone_wall](https://polyhaven.com/a/rustic_stone_wall) | Dimitrios Savva |
| Vault and undercroft masonry | [medieval_blocks_03](https://polyhaven.com/a/medieval_blocks_03) | Rob Tuytel |
| Adzed oak (trim sheet source) | [rough_wood](https://polyhaven.com/a/rough_wood) | Rob Tuytel |
| Plank infill, floors | [weathered_planks](https://polyhaven.com/a/weathered_planks) | Dario Barresi, Dimitrios Savva |
| Chimneys | [medieval_red_brick](https://polyhaven.com/a/medieval_red_brick) | Rob Tuytel |
| Fetched, not used | [plastered_stone_wall](https://polyhaven.com/a/plastered_stone_wall) | Rob Tuytel |
| Roofs | [roof_slates_03](https://polyhaven.com/a/roof_slates_03) | Poly Haven |
| Plaster | [white_rough_plaster](https://polyhaven.com/a/white_rough_plaster) | Poly Haven |
| Steps and floors | [cobblestone_floor_001](https://polyhaven.com/a/cobblestone_floor_001) | Poly Haven |
| Worn paving of the citadel, the cloister and the throne hall | [rock_tile_floor](https://polyhaven.com/a/rock_tile_floor) | Charlotte Baglioni |
| Material made, on no mesh yet | [quatrefoil_jacquard_fabric](https://polyhaven.com/a/quatrefoil_jacquard_fabric) | colormass, Rico Cilliers |
| Material made, on no mesh yet | [brown_leather](https://polyhaven.com/a/brown_leather) | Rob Tuytel |

`T_HC_Trim_Stone` and `T_HC_Trim_TimberIron` are **our own**, written by `Shared/Architecture/trims.py` from the CC0 textures above and from other Poly Haven sets already in `Textures/PolyHaven/`. `T_HC_Hall_Cloth` (rugs, banners, the map on the war table) is our own as well, drawn by `Shared/Architecture/hall_cloth.py`; the crest on the banners is a rendering of our Tripo crest.

## Tripo

AI-made meshes, for props, statues and carved ornaments only (realism rule 14). **62 props, made on 24 and 25 December 2026 in Tripo Studio with model `v3.5-20261108`.**

- **Licence:** paid plan with a full commercial licence (Kevin, 24 December 2026). [Terms](https://www.tripo3d.ai/terms).
- **Made from our own text prompts.** One test used a crop of our painting 10 and was dropped. No pictures or models of other people went in.
- **Proof of origin:** task id, model id, prompt and settings of all 74 generations are in `Biome1_HighlandCitadel/Architecture/Tripo/README.md` and `models.json` beside it.
- **In Git:** the imported assets in `Content/Environment/Shared/Architecture`. On disk only: the raw `.glb` files (`Tripo/Raw`, 208 MB) and the cleaned meshes and textures that `prep_tripo_props.py` makes from them (`Tripo/Processed`, 650 MB). **Keep a backup of `Raw`: nothing in Git can bring it back.**

| Group | Props |
|---|---|
| Statues, gargoyles, reliefs, tombs | StatueSaint, StatueKnight, StatueWarden, StatueQueen, Guardian, GargoyleA, GargoyleB, Tympanum, GateRelief, AbbeyRelief, Crest, CitadelCrest, Capital, Finial, Tomb, Reliquary, Urn, Shrine, Fountain, CelticCross, BrokenCross, GravestoneA, GravestoneB, GravestoneC |
| Furniture and workplaces | Throne, WarTable, MasterForge, Alchemy, GunBench, Anvil, Grindstone, Bookshelf, AltarTable, MapCabinet, Lectern, Armchair, WarChest |
| Weapons and armour | WeaponRack, SpearRack, MusketStand, ArmourStand, Ballista |
| Iron, light and fire | StreetLamp, Cresset, CloisterBrazier, Candelabra, Cauldron, FirePit, DoorKnocker, WatchBell |
| Street and small things | Cart, Wagon, MarketGoods, TavernSign, SmithySign, ApothecarySign, ScrollBarrel, Books, HerbCrate, Backpack, PeltBear, DeerHide |

## Fab

Licence: **Fab Standard License, Personal tier**; the Quixel Megascans were claimed free (as Kevin stated on 23 December 2026). The licence covers use in the game, not passing the files on as assets, and this repository is public, so **the raw packs, the exported files and everything made from them stay out of Git** (`.gitignore`). Our own copies are all in `Content/Environment/Shared/Fab`; the CC0 meshes, the master materials and the graphs beside that folder are in Git. What the game uses is made from them by `Walkthrough/step3b_export.py`, `Scripts/prepare_fab.py`, `Scripts/prepare_trees.py` and `Walkthrough/step3b_kit.py`. The packs are in `Content/Fab`, `Content/PN_interactiveSpruceForest`, `Content/Frostscape`, `Content/BlackAlder` and `Content/Megaplant_Library`.

| Slot | In the game | Fab asset (id) | Pack |
|---|---|---|---|
| R1 | `SM_HC_Cliff_Quarry` (river gorge walls only) | Quarry Cliff (`uchoab3fa`) | Quixel Megascans |
| R2, R5 | `SM_HC_Cliff_Basalt` | Tundra Icelandic Rock Ledge Volcanic Large 11 (`yicqdew`) | Quixel Megascans |
| R3 | `SM_HC_SeaStack` | Coast Rauk Cliff L 04 (`wfhkbgwbw`) | Quixel Megascans |
| R4 | `SM_HC_Boulder_Nordic` | Nordic Forest Cluster Rock Medium (`xfplcbf`) | Quixel Megascans |
| R5 | `SM_HC_Slab_Coast` | Huge Nordic Coastal Cliff (`vefkehbva`) | Quixel Megascans |
| R6 | `SM_HC_Debris` | Military Trenches Debris Patch Rock Corner (`ydyqbjds`) | Quixel Megascans |
| T1 | `SM_HC_Pine_B`, `SM_HC_Pine_C` | Baltic Pine 01 B and C, rebuilt as static meshes with baked needle cards; the bare trunk is cut below the crown, so 25 m forest poles became 21 m open-grown pines | Megaplant Library |
| T2 | `SM_HC_Spruce_Full`, `SM_HC_Spruce_Tall` | `spruce_full_01`, `spruce_half_02` | PN Interactive Spruce Forest |
| T2 | `SM_HC_Hemlock` | `SM_Hemlock_E` | Frostscape |
| T3 | `SM_HC_Snag_A` (made, not planted) | Dead Pine A, rebuilt as a static mesh | Megaplant Library |
| T3 | `SM_HC_DeadTree_Pruned` | Pruned Tree (`vdeled3va`) | Quixel Megascans |
| D3 | `SM_HC_Stump_Gnarled` | Shrubland Australian Tree Stump Wood Medium 04 (`ximcbcns`) | Quixel Megascans |
| G1 | `SM_HC_Grass_Gold`, `SM_HC_Grass_Clump`, `SM_HC_Grass_Tall` | Reed Grass (`slBjG`), Grass Clumps (`rbdoo`), Wheat Grass (`tdcrdbur`) | Quixel Megascans |
| G2 | `SM_HC_Heather` | Bilberry (`wmqlahuqx`), tinted to heather | Quixel Megascans |
| G3 | `SM_HC_Bracken`, `SM_HC_Fern` | Bracken Fern (`seEoW`), Common Fern (`rhDso`) | Quixel Megascans |
| G4 | `SM_HC_Reeds`, `SM_HC_CottonGrass` | Giant Reed (`sjllX`), Cotton Grass (`wlykecdia`) | Quixel Megascans |
| G5 | `SM_HC_DeadShrub` | Dead Shrubs (`vdknafgha`) | Quixel Megascans |

### After a fresh clone

The maps and the palette table point at `Content/Environment/Shared/Fab`, which a clone doesn't have. Without it the CC0 rocks, dead wood and ferns show, and the trees, plants and cliff scans are missing. To get them back:

1. Claim and add the packs above from your own Fab account.
2. Run `run.ps1 step3` with `HC_STEP3` = `fabexport`, then `prepare_fab.py` and `prepare_trees.py` in Blender, then `materials,kit,kitmats,kitlods,kitcheck`.

The names and paths come out the same, so the maps should find the meshes again without planting anew. (Not tried on a fresh clone yet.)

Downloaded but not used: the Black Alder pack (summer leaves, wrong for a winter conifer forest; out since Step 3c), Icelandic Moss `smkmagnb` (a barely visible gain in Step 3b, dropped in Step 3c), Huge Nordic Coastal Cliff `ullqbb1ga`, Large Nordic Coastal Cliff `ulkiejkva`, Quarry Cliff `uchwaffda`, Nordic Forest Cluster Rock Moss `tixkdaafa`, Dead Tree `qlEtl` and `rlthg`, Tundra Grass `wk2oaeyqx`, Icelandic Rock Cliff `smokagcp`, and the Megaplant Aleppo Pine, Norway Maple and Norway Spruce.
