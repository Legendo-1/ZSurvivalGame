# Cinder Wardens

A co-op, third-person dark fantasy action-RPG set in the 19th century, made with Unreal Engine 5.8 and C++ (work in progress).

![A vaulted Gothic hall with a stone fire pit, crafting stations on both sides, and a throne under tall windows](Docs/Media/hub_21_throne_hall.jpg)

*The throne hall, the hub where players craft, rest and set out from. All in-engine pictures on this page are captured in the Unreal editor viewport.*

The repository is called **ZSurvivalGame** because the project started as a zombie survival prototype. I later decided to make an action-RPG instead, but kept the repo name.

## The game

A co-op, third-person **dark fantasy action-RPG set in the 19th century**, souls-like with some Bloodborne and Remnant inspiration.

* **Souls-like combat** with melee weapons and period firearms (revolvers, early automatic pistols and rifles). Once you start an attack or a dodge you're committed to it, and enemies have to be read and dodged.
* **Co-op for up to 4 players.** One player hosts, and each player brings their own saved character into any game.
* **Hub and zones:** a safe hub for crafting and upgrades, and hand-made zones with loop-back shortcuts, hidden areas, puzzles and bosses. The hub and two zones are in progress: a city district built around a cathedral, and Biome 1, The Highland Citadel.
* **Deep crafting you discover yourself:** there's no recipe list. Players combine items and experiment to find out what works.
* **Builds come from traits and gear,** not stats that lock you into one play style. Traits can be reset at any time.

## Biome 1: The Highland Citadel

A walk from a glacial loch, over the moor and up a gorge, through a fortified mountain village and past a waterfall chasm to the citadel at the top. The great door at the end of the citadel's cloister leads into the throne hall, which is a small map of its own. Light, landscape, vegetation and modular buildings are in place along the whole route. Gameplay comes next: enemies, shortcuts, secrets and a boss.

| | |
|:-:|:-:|
| ![A glacial loch with a sea stack and driftwood on the shore](Docs/Media/biome1_01_loch.jpg)<br>Loch and sea stack | ![A trail along a river through a wooded highland valley](Docs/Media/biome1_04_valley_trail.jpg)<br>Trail through the highland valley |
| ![A gatehouse with two lit towers beside a stone bridge over a river](Docs/Media/biome1_06_outer_gate.jpg)<br>Outer gate and gorge bridge | ![Timber houses with lit windows, street lamps and a forge along a cobbled street](Docs/Media/biome1_08_village_square.jpg)<br>Village square |
| ![A cliff path beside a waterfall, with a watchtower and a bridge over a misty chasm](Docs/Media/biome1_13_weeping_chasm.jpg)<br>Weeping Chasm, watchtower and bridge | ![An iron bridge with street lamps to a Gothic cathedral and a lit, ruined porch](Docs/Media/biome1_17_gothic_citadel.jpg)<br>Bridge to the Gothic citadel |
| ![A terrace with iron railings and vaulted arches high above a misty valley](Docs/Media/biome1_19_citadel_overlook.jpg)<br>Overlook on the citadel's upper terrace | ![A vaulted cloister with lanterns and braziers in front of a great wooden door](Docs/Media/biome1_20_cloister.jpg)<br>Cloister and the great door to the throne hall |

Every area is built towards a concept painting and checked from the same camera position. Painting on the left, Unreal Engine 5.8 on the right:

![Three rows, the outer gate, the village square and the throne hall: concept painting on the left, the same view in Unreal Engine 5.8 on the right](Docs/Media/biome1_concept_vs_engine.jpg)

## Repository layout

```
ZSurvivalGame/
├── Source/                      C++ game code
│   └── ZSurvivalGame/           AbilitySystem, AI, Combat, Crafting, Items, Progression, SaveGame, UI, Weapons, World, Tests, ...
├── Content/                     Unreal assets and maps (Git LFS)
│   ├── Maps/                    Zone1_CityDistrict, Biome1_HighlandCitadel and Hub_ThroneHall
│   └── Environment/Shared/      Landscape and master materials, buildings and props, PCG graphs, rocks and plants
├── SourceArt/                   Blender and Unreal Python scripts, source meshes and textures
├── Docs/                        Setup, design and workflow
│   ├── Systems/                 One guide per gameplay system
│   ├── Biomes/                  Plan, world design, specs and build log per biome
│   └── Media/                   The pictures on this page
├── Config/                      Project settings, input and gameplay tags
└── ZSurvivalGame.uproject
```

To build and run it, start with [SETUP.md](Docs/SETUP.md). The Fab packs behind most of Biome 1's trees, plants and cliff scans aren't in the repository, because their licence doesn't allow sharing the files. A clone opens without them; [SOURCES.md](SourceArt/Environment/Shared/SOURCES.md) explains how to add them.

## Gameplay systems (C++ / GAS)

* **Combat:** light and heavy melee combos, hitboxes that follow the blade, poise and staggers, dodges with invulnerability frames, lock-on, hit feedback (hit-stop, hit flash, camera shake), and an input buffer. Guns use hitscan shooting with aiming, reloading and headshots.
* **Enemy AI:** sight, close-range and hit senses, co-op targeting by distance and threat, combat states (approach, circle, attack, stagger), and enemies that pick between several attacks. Zombies and a Stone Golem so far.
* **Inventory and equipment:** data-driven items built from fragments, an equipment window (short gun, long gun, melee weapon, head/torso/leg armor, a necklace and four rings), pickups, loot tables and an interact key.
* **Crafting:** hidden recipes found by combining items, tools that have a quality and wear out, crafting stations, tradeskills that only go up by crafting, and weapon upgrades and mods.
* **Progression:** character levels from kills, trait points (also from bosses and hidden tomes), and traits that can be reset.
* **Saving:** each player's character is saved on their own PC and checked by the host on joining. The world's progress is in the host's save. Saves are crash-safe with a backup.
* **Travel:** doors between levels, used with the interact key. The screen fades out, the whole party travels, and everyone arrives at the right entrance with their own character.
* **Multiplayer:** listen server with the Gameplay Ability System, client prediction and replication.
* **UI:** HUD and an inventory screen with drag-and-drop combining and a character panel.
* **Audio and effects:** GameplayCue-driven sounds and effects set per weapon, enemy and item, plus surface-aware footsteps.

## Environment and technical art pipeline (UE 5.8, Biome 1)

* **Lighting:** one rig for the whole map, with no per-camera tricks. Lumen global illumination and reflections with hardware ray tracing, Virtual Shadow Maps, a sky dome from a graded HDRI panorama that also colours the fog, volumetric fog, and Local Fog Volumes in the valley and the chasm.
* **Landscape:** a master material with eight height-blended layers (rock, scree, turf, forest, mud, snow, shingle, cobble), a Runtime Virtual Texture, and world-aligned rock on slopes over 38°. Each layer has its own physical material for footsteps. Python computes the masks from the heightfield, and a small C++ editor plugin (`HCCheckpoint`) writes the weightmaps and builds the physical materials.
* **Vegetation and rocks:** three partitioned PCG passes (trees; rocks, cliffs and dead wood; ground cover) place about 220,000 instances from one mesh table and keep them off routes, buildings and water. Rocks and trees read the landscape's snow mask, so their snow follows the ground.
* **Asset preparation:** scripted in Blender. The pines come as experimental Procedural Vegetation Editor trees and are converted offline to plain static meshes with baked needle cards and three LODs.
* **Streaming:** two World Partition grids (ground cover to 256 m, trees and cliffs to 512 m) and instanced HLOD for trees and cliffs out to 2.5 km.
* **Buildings:** modular kits scripted in Blender. In Biome 1, [`highland_kit.py`](SourceArt/Biome1_HighlandCitadel/Architecture/highland_kit.py) makes the houses, gates and bridges, and [`gothic_kit.py`](SourceArt/Biome1_HighlandCitadel/Architecture/gothic_kit.py) makes the abbey, the cathedral and the hall. All edges are bevelled, the surfaces share two trim sheets, and snow, moss, damp and wear are baked into vertex colours. The city district's cathedral and houses have two kits of their own.
* **Props:** about 60 statues, carvings and pieces of furniture are AI-made meshes. [A script](SourceArt/Biome1_HighlandCitadel/Architecture/prep_tripo_props.py) removes the shadows painted into their textures, makes new roughness, normal and metal maps, and adds weather and collision.
* **Waterfall:** curved sheets of water with a scrolling, see-through shader that softens where the water meets rock and pool, Niagara spray, and fog volumes in the chasm. Water and spray cost 0.3 to 0.7 ms.
* **Checks:** 22 fixed review cameras are captured by script and compared with the paintings, an automated check tests the whole route for gaps and obstacles, and an automation test goes through the door to the throne hall and back.

**Performance.** The target is 60 fps at 1080p (High, TSR at about 70%) on an RTX 2070 laptop.

|Measured|GPU time|
|-|-|
|In play, lighting rig, before the vegetation: loch / village / overlook|15.1 / 13.2 / 10.4 ms|
|Editor viewport, everything placed, 22 views|8.0–11.7 ms|
|In play, everything placed|Playtested smooth on target hardware (per-view pass pending)|

Ray tracing geometry takes 9 MiB of always-resident memory (30 MiB before the new buildings) and at most 66 MiB in any view, against a limit of 80 MiB. Video memory in use is 3.5–4.0 GB, and 2.6 GB in the throne hall.

## Documentation

**Project** ([Docs/](Docs/))

|File|What it's for|
|-|-|
|[SETUP.md](Docs/SETUP.md)|What to install and do after cloning: Unreal Engine 5.8, plugins, Git LFS, the Visual Studio components needed to compile|
|[DESIGN.md](Docs/DESIGN.md)|The original architecture and roadmap: the hub-and-zones world, core mechanics and the development phases with what's done. Written when the game was still a zombie survival game|
|[Art\_and\_Environment\_design.md](Docs/Art_and_Environment_design.md)|The art direction (19th-century dark fantasy) and the list of period firearms the weapons are based on|
|[ENVIRONMENT\_WORKFLOW.md](Docs/ENVIRONMENT_WORKFLOW.md)|How every biome goes from an idea to a playable, dressed level: the gates, the roles and the realism rules|
|[EDITOR\_TASKS.md](Docs/EDITOR_TASKS.md)|A temporary checklist of work to do in the editor (animations, meshes, sounds, tuning). Deleted once everything in it is done|
|[NOTES.md](Docs/NOTES.md)|Lessons learned (Mixamo animations, editing animations, foot IK, ...) and known issues|

**Gameplay systems** ([Docs/Systems/](Docs/Systems/)): how each one works and how to extend it in the editor

|File|What it's for|
|-|-|
|[COMBAT.md](Docs/Systems/COMBAT.md)|Melee combat: controls, combos, hitboxes, hit feedback, spacing, poise and staggers, dodging, lock-on, and how to make melee weapons and attack animations|
|[AI.md](Docs/Systems/AI.md)|How enemies notice you, choose whom to fight in co-op, their combat states, their attacks, and how to set up a new kind of enemy (including the Stone Golem)|
|[ITEMS.md](Docs/Systems/ITEMS.md)|Items, inventory, equipment, weapons and ammo, pickups, loot and interacting, and how to add new items|
|[CRAFTING.md](Docs/Systems/CRAFTING.md)|Crafting by combining items, tradeskills, tools, crafting stations, weapon upgrades and mods, and how to add recipes|
|[PROGRESSION.md](Docs/Systems/PROGRESSION.md)|Character levels, trait points and traits, and how to add new traits|
|[SAVING.md](Docs/Systems/SAVING.md)|How characters and world progress are saved, save slots, what the host checks, and the plan for a Steam release|
|[MULTIPLAYER.md](Docs/Systems/MULTIPLAYER.md)|How actions, abilities, weapons, enemies, damage and death work across host and clients, and which class owns what|
|[UI.md](Docs/Systems/UI.md)|The inventory screen and HUD, changing their keys, and giving them your own look|
|[ANIMATION.md](Docs/Systems/ANIMATION.md)|How the character's animations are connected, from the C++ character through the Animation Blueprint to montages|
|[AUDIO.md](Docs/Systems/AUDIO.md)|How sounds, particle effects and animations are hooked up to game events (GameplayCues, anim notifies, footsteps)|

**Biome 1** ([Docs/Biomes/Biome1\_HighlandCitadel/](Docs/Biomes/Biome1_HighlandCitadel/))

|File|What it's for|
|-|-|
|[WORKFLOW.md](Docs/Biomes/Biome1_HighlandCitadel/WORKFLOW.md)|Status and checklists: where the biome stands and what comes next|
|[WORLD\_DESIGN\_DOC.md](Docs/Biomes/Biome1_HighlandCitadel/WORLD_DESIGN_DOC.md)|The spec: coordinates, heights, landmarks, sightlines and design decisions|
|[PLAN.md](Docs/Biomes/Biome1_HighlandCitadel/PLAN.md)|The original brief and the index of the concept paintings|
|[HANDOFF.md](Docs/Biomes/Biome1_HighlandCitadel/HANDOFF.md)|The build log: what was built and measured, and how to rebuild it|
|[Lighting rig](Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP1_LIGHTING_RIG.md), [landscape material](Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP2_LANDSCAPE_MATERIAL.md), [vegetation and rocks](Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP3_ORGANIC_PALETTE.md), [buildings and props](Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP4_ARCHITECTURE.md)|The specs, with what was built, what it costs and what is still open|

**Art pipelines** ([SourceArt/](SourceArt/README.md)), next to their source files

|File|What it's for|
|-|-|
|[SourceArt/README.md](SourceArt/README.md)|What is in each source art folder|
|[Walkthrough/README.md](SourceArt/Biome1_HighlandCitadel/Walkthrough/README.md)|How the Biome 1 map is generated, dressed, checked and captured|
|[Architecture/Tripo/README.md](SourceArt/Biome1_HighlandCitadel/Architecture/Tripo/README.md)|The AI-made props: every prompt and setting, and how a raw model becomes a game prop|
|[SourceArt/AnimationTools/README.md](SourceArt/AnimationTools/README.md)|The Blender tools for creating character animations (starting with a keypoint dataset generator) and how to run them|
|[SourceArt/Houses/HOUSE\_LEDGER.md](SourceArt/Houses/HOUSE_LEDGER.md)|The plan, rules and progress for rebuilding 30 houses for the city district as clean, procedural buildings|
|[SourceArt/Cathedral/v3/statues/STATUES.md](SourceArt/Cathedral/v3/statues/STATUES.md)|The statues for the cathedral front: one per niche, with the prompts and settings used to generate them|

## Built with

**Engine and code**
* **Unreal Engine 5.8** and **C++**, with Visual Studio. Blueprints are used for content: animation blueprints, widgets, and class defaults.
* **Gameplay Ability System** for abilities, attributes (health, stamina, poise), damage, and GameplayCues for sounds and effects.
* **Enhanced Input** and **AI Perception** for controls and enemy senses.
* **Unreal's automation tests** for parts of the AI, lock-on and level travel code.

**Art pipeline**
* **Blender 5.2**, scripted with Python. The buildings are made procedurally from reusable kits instead of being modelled by hand, and then imported and placed in the level by Unreal Python scripts.
* **Meshy** (AI image and text to 3D) for concept models, used as visual and colour references for the city's buildings, and for the statues of its cathedral.
* **Tripo** (AI text to 3D) for the statues, carvings and furniture of Biome 1 and the throne hall.
* **Gemini** for the concept paintings, and for reviewing screenshots against them.
* **Poly Haven** (CC0) and **Fab / Quixel Megascans** scans for rocks, trees, plants and ground. Sources and licences are in [SOURCES.md](SourceArt/Environment/Shared/SOURCES.md).
* **Mixamo** and an animation pack for character animations, retargeted to the UE5 mannequin.
* **Unreal Python editor scripting** for importing, setting up materials and collision, and placing assets, so the pipeline from Blender to the level is repeatable.

**Workflow**
* **Git** with **Git LFS** for the large binary assets.
* **AI-assisted development with Claude Code**, for the C++, the Blender and Unreal Python scripts, and the documentation. It also runs scripts directly in the open Unreal editor and in headless Blender.
