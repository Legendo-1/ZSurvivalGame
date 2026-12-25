# Source art

Scripts and source files behind the assets in `Content/`. Most meshes are built by Blender Python scripts, exported as FBX, and imported and placed by Unreal Python scripts, so they can be rebuilt from here. Script names ending in `_ue.py` run inside Unreal; the others run in Blender or with Blender's Python.

|Folder|What's in it|
|-|-|
|`AnimationTools/`|Blender tools for creating character animations, starting with a keypoint dataset generator. Start with its [README](AnimationTools/README.md)|
|`Biome1_HighlandCitadel/`|Terrain, landscape, buildings, vegetation, lighting and checks for Biome 1. `Walkthrough/` builds the current map ([README](Biome1_HighlandCitadel/Walkthrough/README.md)); `Concept/`, `Gate2/`, `Terrain/` and `GaeaInputs/` belong to the earlier test map|
|`Cathedral/`|The city district's Gothic cathedral. `v3/` is the current build, made from `gothic_kit.py`, with the [statues](Cathedral/v3/statues/STATUES.md). It is modelled on the cathedral in Girona; the reference photos the scripts name are in `References/`, which is local only (ignored by Git), because they come from the web|
|`Environment/`|The library every biome shares: Poly Haven scans, game meshes, shaders and preparation scripts. Sources and licences are in [SOURCES.md](Environment/Shared/SOURCES.md)|
|`Houses/`|The city district's houses, built from `house_kit.py` and one spec per house. Plan, rules and progress are in the [ledger](Houses/HOUSE_LEDGER.md); `References/` holds the concept sheets|
|`Mixamo/`|Source animations for the pistol and rifle, retargeted to the UE5 mannequin|
|`WorldTools/`|Two C++ editor plugins the environment scripts use: `HCCheckpoint` for landscape weightmaps, physical materials and PCG setup, `HCPolish` for small changes to a finished landscape and for building Niagara effects by script|

The Fab packs used in Biome 1, and the files made from them, are not in the repository, because their licence doesn't allow sharing them.
