# ZSurvival

Action-RPG in C++ with Unreal Engine 5 (work in progress).

The name is **ZSurvival** because the project started as a zombie survival prototype. I later decided to make an action-RPG instead, but kept the repo name. Will change name later.

## The game

A co-op, third-person **dark fantasy action-RPG set in the 19th century**, souls-like with some Bloodborne and Remnant inspiration.

* **Souls-like combat** with melee weapons and period firearms (revolvers, early automatic pistols and rifles). Once you start an attack or a dodge you're committed to it, and enemies have to be read and dodged.
* **Co-op for up to 4 players.** One player hosts, and each player brings their own saved character into any game.
* **Hub and zones:** a safe hub for crafting and upgrades, and hand-made zones with loop-back shortcuts, hidden areas, puzzles and bosses. The first zone is a city district built around a cathedral.
* **Deep crafting you discover yourself:** there's no recipe list. Players combine items and experiment to find out what works.
* **Builds come from traits and gear,** not stats that lock you into one play style. Traits can be reset at any time.

## Systems

* **Combat:** light and heavy melee combos, hitboxes that follow the blade, poise and staggers, dodges with invulnerability frames, lock-on, hit feedback (hit-stop, hit flash, camera shake), and an input buffer. Guns use hitscan shooting with aiming, reloading and headshots.
* **Enemy AI:** sight, close-range and hit senses, co-op targeting by distance and threat, combat states (approach, circle, attack, stagger), and enemies that pick between several attacks. Zombies and a Stone Golem so far.
* **Inventory and equipment:** data-driven items built from fragments, an equipment window (short gun, long gun, melee weapon, head/torso/leg armor, a necklace and four rings), pickups, loot tables and an interact key.
* **Crafting:** hidden recipes found by combining items, tools that have a quality and wear out, crafting stations, tradeskills that only go up by crafting, and weapon upgrades and mods.
* **Progression:** character levels from kills, trait points (also from bosses and hidden tomes), and traits that can be reset.
* **Saving:** each player's character is saved on their own PC and checked by the host on joining. The world's progress is in the host's save. Saves are crash-safe with a backup.
* **Multiplayer:** listen server with the Gameplay Ability System, client prediction and replication.
* **UI:** HUD and an inventory screen with drag-and-drop combining and a character panel.
* **Audio and effects:** GameplayCue-driven sounds and effects set per weapon, enemy and item, plus surface-aware footsteps.

## Documentation

The Markdown files in the repo root explain how each system works and how to extend it in the editor.

|File|What it's for|
|-|-|
|[SETUP.md](SETUP.md)|What to install and do after cloning: Unreal Engine 5.8, plugins, Git LFS, the Visual Studio components needed to compile|
|[DESIGN.md](DESIGN.md)|The original architecture and roadmap: the hub-and-zones world, core mechanics and the development phases with what's done. Written when the game was still a zombie survival game|
|[Art\_and\_Environment\_design.md](Art_and_Environment_design.md)|The art direction (19th-century dark fantasy) and the list of period firearms the weapons are based on|
|[COMBAT.md](COMBAT.md)|Melee combat: controls, combos, hitboxes, hit feedback, spacing, poise and staggers, dodging, lock-on, and how to make melee weapons and attack animations|
|[AI.md](AI.md)|How enemies notice you, choose whom to fight in co-op, their combat states, their attacks, and how to set up a new kind of enemy (including the Stone Golem)|
|[ITEMS.md](ITEMS.md)|Items, inventory, equipment, weapons and ammo, pickups, loot and interacting, and how to add new items|
|[CRAFTING.md](CRAFTING.md)|Crafting by combining items, tradeskills, tools, crafting stations, weapon upgrades and mods, and how to add recipes|
|[PROGRESSION.md](PROGRESSION.md)|Character levels, trait points and traits, and how to add new traits|
|[SAVING.md](SAVING.md)|How characters and world progress are saved, save slots, what the host checks, and the plan for a Steam release|
|[MULTIPLAYER.md](MULTIPLAYER.md)|How actions, abilities, weapons, enemies, damage and death work across host and clients, and which class owns what|
|[UI.md](UI.md)|The inventory screen and HUD, changing their keys, and giving them your own look|
|[ANIMATION.md](ANIMATION.md)|How the character's animations are connected, from the C++ character through the Animation Blueprint to montages|
|[AUDIO.md](AUDIO.md)|How sounds, particle effects and animations are hooked up to game events (GameplayCues, anim notifies, footsteps)|
|[EDITOR\_TASKS.md](EDITOR_TASKS.md)|A temporary checklist of work to do in the editor (animations, meshes, sounds, tuning). Deleted once everything in it is done|
|[NOTES.md](NOTES.md)|Lessons learned (Mixamo animations, editing animations, foot IK, ...) and known issues|

Notes for specific art pipelines live next to their source files:

|File|What it's for|
|-|-|
|[SourceArt/AnimationTools/README.md](SourceArt/AnimationTools/README.md)|The Blender tools for creating character animations (starting with a keypoint dataset generator) and how to run them|
|[SourceArt/Houses/HOUSE\_LEDGER.md](SourceArt/Houses/HOUSE_LEDGER.md)|The plan, rules and progress for rebuilding 30 houses for the city district as clean, procedural buildings|
|[SourceArt/Cathedral/v3/statues/STATUES.md](SourceArt/Cathedral/v3/statues/STATUES.md)|The statues for the cathedral front: one per niche, with the prompts and settings used to generate them|

## Built with

**Engine and code**
* **Unreal Engine 5.8** and **C++**, with Visual Studio. Blueprints are used for content: animation blueprints, widgets, and class defaults.
* **Gameplay Ability System** for abilities, attributes (health, stamina, poise), damage, and GameplayCues for sounds and effects.
* **Enhanced Input** and **AI Perception** for controls and enemy senses.
* **Unreal's automation tests** for parts of the AI and lock-on code.

**Art pipeline**
* **Blender 5.2**, scripted with Python. The cathedral and the city houses are built procedurally from reusable kits (`gothic_kit.py`, `house_kit.py`) instead of being modelled by hand, and then imported and placed in the level by Unreal Python scripts.
* **Meshy** (AI image and text to 3D) for concept models, used as visual and colour references for the buildings, and for props such as the cathedral's statues.
* **Mixamo** and an animation pack for character animations, retargeted to the UE5 mannequin.
* **Unreal Python editor scripting** for importing, setting up materials and collision, and placing assets, so the pipeline from Blender to the level is repeatable.

**Workflow**
* **Git** with **Git LFS** for the large binary assets.
* **AI-assisted development with Claude Code**, for the C++, the Blender and Unreal Python scripts, and the documentation. It also runs scripts directly in the open Unreal editor and in headless Blender.

