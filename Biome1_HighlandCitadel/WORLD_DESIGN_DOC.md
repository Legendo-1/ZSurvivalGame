# World Design Document — Biome 1: The Highland Citadel

> **Version:** 1.0 (Phase 1 Design Lock — Ready for Codex Gaea 2.0 & UE5.8 Handoff)  
> **Game:** *Cinder Wardens* (Repository: `ZSurvivalGame`)  
> **Engine:** Unreal Engine 5.8 (C++ / GAS / World Partition / Nanite / Lumen / PCG / Water Plugin)  
> **Genre:** 19th-century Gothic/Victorian dark-fantasy Souls-like / *Remnant*-inspired 1–4 player co-op action-RPG  
> **Official Biome & Citadel Name:** **The Highland Citadel**

---

## 1. Creative Vision & IP Guardrails

### Core Fantasy
**The Highland Citadel** is a bleak, late-November northern maritime massif (evoking the Scottish Highlands and western Norway) crowned by a towering 19th-century Gothic basalt fortress. Players explore an unbroken `2 km × 2 km` vertical landscape—ascending from fog-choked lowland peat fens, obsidian glacial water, windswept moors, and boreal pine ravines, breaking through a fortified industrial-Gothic gorge gate into a corrupted tiered mountain village, surviving a roaring waterfall canyon switchback, and claiming **The Highland Citadel** at the summit.

Inside the Citadel lies **The Throne Room**—a soaring rectangular vaulted basalt hall converted into the game's **primary Safe Hub** (*Remnant* Ward 13 style: full NPC roster, crafting stations, weapon upgrades/mods, trait management, fast travel). Far below in the hostile village, a tiny sheltered **Bonfire Outpost** offers only minimal respite and 1–2 frontier NPCs, giving the vertical climb and its loop-back pulley lift real weight.

### Non-Negotiable IP / Copyright Safety Rules
The vertical fortress progression draws on universal medieval/alpine architecture (Meteora monasteries, Scottish highland castles, Victorian viaducts), **never** HBO / *Game of Thrones* expression:
- **Zero borrowed names or heraldry:** Never use "Eyrie", "Bloody Gate", "Moon Door", "Sky Cells", "Vale", or falcon/moon motifs.
- **Zero rock-arch silhouette:** The Citadel is fused directly into a sheer, jagged black basalt spire (**Crown Spire**) backed by a twin-pronged summit (**Cloven Tooth**)—never perched on a stone arch.
- **Original Throne Room geometry:** The Safe Hub Throne Room is a **long rectangular vaulted Gothic basalt nave** with tall lancet windows—never a bright circular hall with curved staircases or a circular floor pit. (Any citadel execution/hazard drop elsewhere uses a rusted iron grate or cantilevered stone ledge.)
- **19th-century dark-industrial aesthetic:** Weathered dark basalt/slate, cast iron piping, riveted winch gears, steep slate roofs, brick smokestacks, and flickering orange gas streetlamps replace generic high-fantasy pale stone and medieval timber.

---

## 2. Scale, Coordinate System & Gaea 2.0 Export Contract (Codex Handoff)

Codex will generate the terrain procedurally in **Gaea 2.0** (no manual sculpting of macro landforms) and import it into Unreal Engine 5.8.

### Landscape Specifications
| Parameter | Value | Notes |
|---|---|---|
| **Playable Footprint** | `2,000 m × 2,000 m` (`2 km × 2 km`) | ~25–30 min brisk traversal end-to-end on foot |
| **Heightmap Resolution** | `2017 × 2017` px (`1.0 m` vertex spacing) | Standard UE5 Landscape size (`63×63` quads, `2×2` sections, `16×16` components) |
| **Elevation Range (Z)** | `0 m` (Lowland Fens floor) → `1,100 m` (Cloven Tooth peak) | Vertical span = `1,100 m` (`110,000 cm`) |
| **UE5 Landscape Z Scale** | `214.84375` (`1100 / 512 × 100`) | Maps 16-bit `[0..65535]` cleanly to `[0..1100 m]` in UE5 |
| **Vista Skirt** | `8,000 m × 8,000 m` surrounding non-playable ring | Exported as decimated Nanite mesh (`SM_HighlandCitadel_VistaSkirt.fbx`) + HLOD mountain cards |
| **World Partition Grid** | `128 m` cell size, `256 m` loading range | Keeps RTX 2070 laptop & RTX 5070 desktop frame budgets stable |

### Coordinate Convention (Used Throughout This Document & `BIOME_MAP_SCHEMATIC.svg`)
- **Metric Coordinates `(X, Y)`:** Origin `(0, 0)` at the **Southwest corner** of the playable `2000 m × 2000 m` square.
  - `X` increases **East** (`0 m` = West edge, `2000 m` = East edge).
  - `Y` increases **North** (`0 m` = South edge, `2000 m` = North edge).
  - *(Note for UE5 import: if centering landscape at `(0, 0)`, subtract `1000 m` from X and Y, and invert Y if needed to match UE's +Y South/+X East convention.)*
- **Gaea UV Coordinates `(U, V)`:** Normalized `[0.00 – 1.00]`, where `U = X / 2000` (West → East) and `V = Y / 2000` (South → North; flip `1 - V` for top-down image pixel rows).

### Required Gaea 2.0 Export Package (Target Folder: `SourceArt/Biome1_HighlandCitadel/Terrain/`)
| Filename | Format | Bit Depth | Purpose in UE5.8 |
|---|---|---|---|
| `T_HC_Heightmap.png` | Grayscale PNG | **16-bit** | Primary UE5 Landscape heightmap (`2017×2017`) |
| `M_HC_Flow_Wetness.png` | Grayscale PNG | 8-bit | Hydraulic flow channels → wet rock roughness (`0.15–0.30`), mud ruts, PCG riverbank debris |
| `M_HC_Wear_Scree.png` | Grayscale PNG | 8-bit | Thermal erosion talus/scree → frost-shattered gravel material & boulder scattering |
| `M_HC_Slope.png` | Grayscale PNG | 8-bit | Reference slope mask (UE auto-material also computes real-time slope `> 38°` cliff override) |
| `M_HC_Snow.png` | Grayscale PNG | 8-bit | High-altitude snowdrift accumulation (`> 450 m` + lee-side pockets) |
| `M_HC_SoilMoisture.png` | Grayscale PNG | 8-bit | Drives wet peat fens, marsh reeds, valley loam vs. dry eastern rain-shadow moorland |
| `M_HC_BuildPads.png` | Grayscale PNG | 8-bit | White (`255`) on the 5 flattened architectural pads → drives PCG exclusion & foundation flatness |
| `SM_HC_VistaSkirt.fbx` | Static Mesh | — | Low-cost `8 km` outer mountain horizon ring seamlessly stitched to the `2 km` border |

### Recommended Gaea 2.0 Node Architecture (For Codex)
1. **Macro Shaping:** Combine a northern fault-block ridge (`Mountain` / `Fold` / `Fault` biased to `V ∈ [0.72, 1.00]`, rising to `1,100 m`), a central U-shaped `Glacial` valley trough (`U ∈ [0.32, 0.65], V ∈ [0.32, 0.72]`), an eastern tilted rain-shadow plateau (`U ∈ [0.62, 1.00], V ∈ [0.28, 0.78]`, `200–350 m`), and a southern alluvial basin (`V ∈ [0.00, 0.32]`, `0–120 m`).
2. **Pre-Erosion Build-Pad Pinning:** Mask and shape the 5 build-pad elevations (`Crown Spire 780 m`, `Canyon Pinch 420 m`, `Moraine Amphitheater 210 m` with 3 stepped terraces, `Valley Mouth 140 m`, `Lakehead Bluff 95 m`) *before* final detail passes, then protect their flat cores with soft radial masks during erosion so edges blend organically into cliffs without ruining playable slopes.
3. **Erosion & Hydrology:** Run `Wizard` / `Erosion_2` (hydraulic + thermal talus) and `Snow` nodes; carve the headwater tarn (`680 m`), the `90 m` Weeping Chasm drop, the braided valley river, and the Sunken Mirror lake basin (`~45 m` water plane).
4. **Mask Extraction:** Export `Flow`, `Wear`, `Deposits`, `Slope`, `Snow`, `Moisture`, and the combined `BuildPads` mask alongside the 16-bit heightmap.

---

## 3. Spatial Master Coordinate Table (Landmarks, Hydrology & Build Pads)

All coordinates correspond directly to [`BIOME_MAP_SCHEMATIC.svg`](BIOME_MAP_SCHEMATIC.svg) and [`ConceptArt/00_Biome1_World_Map.jpg`](ConceptArt/00_Biome1_World_Map.jpg).

### A. Reserved Architectural Build Pads (Zero Structures in Gaea Terrain Pass)
| ID | Name | Center `(X, Y)` m | Gaea UV `(U, V)` | Elevation `Z` | Flat Footprint & Slope | Role in Gameplay |
|---|---|---|---|---|---|---|
| **P1** | **The Highland Citadel (Crown Spire)** | `(1060, 1620)` | `(0.53, 0.81)` | `~780 m` | `140 m × 90 m` plateau (`< 5°`), isolated by a `40 m` chasm on its south/west side | Summit Fortress, Upper Terrace overlook, **Throne Room Safe Hub**, Boss/Summit encounter |
| **P2** | **Canyon Pinch (Waycastle)** | `(950, 1340)` | `(0.48, 0.67)` | `~420 m` | `22 m`-wide bench squeezed between `80 m` vertical cliffs beside waterfall | Upper Checkpoint Watchtower, iron-arch gorge bridge, high-risk vertical choke point |
| **P3** | **Moraine Amphitheater (Base Village)** | `(920, 1020)` | `(0.46, 0.51)` | `~185–235 m` (avg `210 m`) | 3 stepped south-facing glacial benches (`80–120 m` deep each, `< 8°` slope), ~`320 m` wide | **Hostile/corrupted Gothic combat district** + **1 small Bonfire Safe Outpost** (`~205 m`, east-central bench) |
| **P4** | **Valley Mouth (Outer Gate)** | `(940, 740)` | `(0.47, 0.37)` | `~140 m` | `60 m × 40 m` road pinch & gorge bridge abutment over the valley river | **Outer Gate (Option A — Locked)**: twin-turret Gothic-industrial gate sealing village from wilderness |
| **P5** | **Lakehead Bluff** | `(1140, 520)` | `(0.57, 0.26)` | `~95 m` | `250 m × 180 m` headland (`6°–10°` slope down to shingle beach) | Reserved empty headland for future cathedral ruin / lakeside harbor dungeon expansion |

### B. Five Natural Landmarks ("Weenies")
| ID | Landmark | Center `(X, Y)` m | Gaea UV `(U, V)` | Elevation `Z` | Visual Signature & Navigation Function |
|---|---|---|---|---|---|
| **L1** | **The Cloven Tooth** | `(980, 1880)` | `(0.49, 0.94)` | `1,080 m` | Twin-pronged jagged black basalt peak visible from ~80% of the map; central notch acts as a natural due-North compass framing the Citadel |
| **L2** | **The Weeping Chasm** | `(910, 1400)` | `(0.46, 0.70)` | `510 → 420 m` | `90 m` segmented waterfall plunging into a misty plunge pool right beside Canyon Pinch; spray plume + roar pull players uphill |
| **L3** | **Giant's Causeway Ribs** | `(1640, 1140)` | `(0.82, 0.57)` | `260–340 m` | Diagonal spine of tilted hexagonal basalt columns bursting through eastern moor grass; natural ramp & scouting ridge |
| **L4** | **The Bleached Grove** | `(320, 1000)` | `(0.16, 0.50)` | `220–260 m` | `120 m` circular clearing of ancient lightning-killed white pines standing starkly against dark green spruce; eerie encounter/puzzle site |
| **L5** | **The Sunken Mirror** | `(1240, 260)` | `(0.62, 0.13)` | `45 m` water / `110 m` stack | Mirror-still dark obsidian glacial lake with a single jagged basalt sea-stack island reflecting the northern massif |

### C. Hydrology Spine
1. **High Glacial Tarn:** `(800, 1620)`, `~680 m` elevation — fed by northern cirque snowpack.
2. **Upper Gorge Cascade & Weeping Chasm:** `(800, 1620) → (910, 1400) → (950, 1280)` — drops from `680 m` through the `90 m` waterfall into the canyon floor.
3. **Valley Artery & Braided River:** Curves around the eastern base of the Moraine Amphitheater `(1060, 1020)`, passes under the Outer Gate viaduct at `(940, 740)` (`~125 m` riverbed), and braids across dark gravel bars `(860, 460)` into the lake.
4. **Western Boreal Tributary:** Drains NW ravines `(240, 1680) → (480, 740) → (760, 340)` into the western bay of Sunken Mirror.
5. **Sunken Mirror Glacial Lake:** Spans `X ∈ [680, 1580], Y ∈ [40, 440]` at a constant `~45 m` water surface elevation (`WaterBodyLake`).
6. **Southeast Peat Fens Outflow:** Drains from `(1560, 220)` across `X ∈ [1560, 2000], Y ∈ [0, 420]` (`0–40 m` elevation) into stagnant marsh pools and ground fog.

---

## 4. The Six Sub-Biomes & Procedural Rules

Drive both the **UE5 Landscape Auto-Material** and **PCG Biome Graphs** mathematically via Elevation, Slope, World Normal, and Gaea Masks.

| # | Sub-Biome | Spatial Zone | Elevation | Slope | Soil & Rock | Vegetation & Clutter | Physical Material (`AUDIO.md`) | Gameplay & Gathering Role |
|---|---|---|---|---|---|---|---|---|
| **1** | **High Alpine Massif** | North (`Y > 1420`) | `580–1,100 m` | `35°–85°` cliffs; `32°–38°` scree | Dark fractured slate, black basalt, frost gravel, wind-packed snow | Zero trees above `580 m`; crustose lichen, frozen tussock grass in lee cracks | `PM_Rock`, `PM_Snow`, `PM_Gravel` | Vertical drop hazards, sniper/elite perches, rare alpine ore & reagents |
| **2** | **Sub-Alpine Gorge & Boreal Forest** | NW & SW (`X < 740`, `Y ∈ [260, 1650]`) + Gorge flanks | `300–580 m` | Steep V-ravines & rocky benches | Acidic dark topsoil, wet shale, mossy boulders, shadow snow | Wind-twisted Scots pine, tall Norway spruce, deadfall logs, dense bracken fern | `PM_Dirt`, `PM_Mud`, `PM_Rock`, `PM_Snow` | Tight ambush sightlines, timber/resin harvesting, Stone Golem / heavy melee pockets |
| **3** | **Sheltered Glacial Valley** | Center (`X ∈ [640, 1260]`, `Y ∈ [680, 1260]`) | `120–300 m` | Rolling moraine hills & stepped shelves (`0°–15°`) | Dark loam, alluvial cobbles, frost-heaved mud ruts | Silver birch stands, dark fir clusters, dry sedge, mossy boulders | `PM_Cobble`, `PM_Mud`, `PM_Dirt`, `PM_Snow` | Houses the **Hostile Base Village** & **Outer Gate**; readable street & courtyard combat |
| **4** | **Windswept Highland Grasslands** | East (`X > 1220`, `Y ∈ [440, 1600]`) | `150–350 m` | Undulating swells + exposed basalt ribs | Peaty turf, thin stony soil, wind-eroded dirt banks | Knee-high golden-brown moor grass, muted crimson heather, gorse, solitary hawthorns | `PM_Grass`, `PM_Dirt`, `PM_Rock` | Long rifle sightlines, flanking routes, ruined boundary arches, road east to future biomes |
| **5** | **Glacial Lake & River Basin** | South-Central (`X ∈ [540, 1600]`, `Y < 580`) | `40–120 m` | Flat floodplains, shingle beaches, undercut banks | Smooth dark river cobbles, wet black silt, driftwood | Weeping willows, alder thickets, reed beds, submerged mossy rocks | `PM_Water`, `PM_Gravel`, `PM_Mud` | Natural navigation highway, Lakehead Bluff vista, hidden sea-stack shrine |
| **6** | **Lowland Peat Fens** | Southeast (`X > 1540`, `Y < 460`) | `0–40 m` | Dead-flat sink basin with raised dry hummocks | Saturated black peat, stagnant tea-colored pools, chalky marl | Bleached dead snags, bog myrtle, sphagnum moss mats, tall cattails | `PM_Mud`, `PM_Water`, `PM_Grass` | Oppressive ground fog, restricted dry-hummock footing, rare crafting/alchemy reagents |

### Mandatory Transition & PCG Rules
1. **Ecotone Width (`40–60 m`):** Never hard-cut between biomes. Across every biome boundary, reduce tree height/density linearly over `40–60 m`, mixing standing dead timber and tall bracken before opening into heather/moorland.
2. **Slope Cliff Override (`> 38°`):** Universal tri-planar dark fractured basalt/slate material replaces soil/grass above `38°`. Mask slopes `> 45°` with `6–8` all-sided **Nanite hero cliff assemblies** (`15–30 m` tall).
3. **World-Normal Snow & Moss:**
   - Snow accumulates where `Altitude > 450 m` AND `WorldAlignedNormal.Z > 0.65` (modulated by `M_HC_Snow.png` for sheltered drifts down to `~200 m` in the village).
   - Damp moss accumulates where `Altitude < 450 m` AND `Normal.Y > 0.2` (north-facing shade) OR high `M_HC_Flow_Wetness.png`.
4. **PCG 3-Pass Hierarchy:**
   - *Pass 1 (Macro):* Trees (`slope < 32°`, distance self-pruning, Nanite trunks/branches).
   - *Pass 2 (Meso):* Deadfall logs, mossy boulders, undercut bank debris driven by `M_HC_Flow_Wetness` and `M_HC_Wear_Scree`.
   - *Pass 3 (Micro):* Bracken ferns, crimson heather, tussock grass, river pebbles filtered by canopy shade & moisture (WPO wind disabled beyond `60–80 m`).
   - *Exclusion Layer:* Dedicated `PCG_BuildPad_Exclusion` splines matching `M_HC_BuildPads.png` keep all 5 pads clean on toggle.

---

## 5. Sightline Validation Matrix (For Codex Post-Import Check)

Once the Gaea heightmap is imported into UE5, verify these 5 camera sightlines *before* placing a single building:

| Camera Vantage | Must Clearly See |
|---|---|
| **Outer Highlands Trail (`1450, 700`)** | Cloven Tooth + Crown Spire silhouette to the NNW, Giant's Causeway Ribs to the NE, Sunken Mirror sea-stack to the SW, Valley Mouth choke point to the W. |
| **Approach to Outer Gate (`940, 620`)** | Braided river entering the gorge, tight flanking cliffs of Valley Mouth, rising tiered benches of Moraine Amphitheater behind, Crown Spire towering above. |
| **Moraine Village Lower Bench (`920, 920`)** | Stepped upward terraces leading north, Weeping Chasm mist plume above, Crown Spire directly framed below the Cloven Tooth notch (matches `01_Establishing_Valley_And_CrownSpire.jpg`). |
| **Canyon Pinch Switchback (`930, 1340`)** | 90 m Weeping Chasm plunging into fog on the left, vertiginous drop back down toward the village roofs, sheer Crown Spire cliff ahead. |
| **Crown Spire Upper Terrace (`1060, 1580`)** | Unobstructed 270° aerial view over Moraine Village, Outer Gate gorge, Boreal Forest + Bleached Grove to the SW, Basalt Ribs to the E, and Sunken Mirror Lake to the S (matches `05_CrownSpire_Upper_Terrace.jpg`). |

---

## 6. Progression Architecture, Safe Zones & Loop-Back Shortcuts (Locked)

### Escalating South-to-North Progression Flow
```text
[1. OUTER WILDERNESS (S / SW / E / SE)]  — Open exploration, gathering, hidden ruins, border to Biome 2
                 │
                 ▼  (Muddy carriage road funnels into gorge)
[2. OUTER GATE — Valley Mouth (~140 m)]  — Heavy fortified choke point sealing the valley (Option A)
                 │  ↳ Shortcut: Hidden frozen river drainage culvert flanks behind the portcullis
                 ▼
[3. BASE VILLAGE — Moraine Amphitheater (~210 m)] — HOSTILE/CORRUPTED 19th-c. Gothic combat district (3 terraces)
                 │  ↳ Contains: SMALL BONFIRE SAFE OUTPOST (1–2 NPCs, checkpoint brazier, barred gate)
                 ▼
[4. CANYON PINCH (~420 m)] — Cliff switchback, 90 m Weeping Chasm waterfall, fortified watchtower bridge
                 │  ↳ Shortcut: Kick-down iron ladder / winch gate skips outer switchback ambush
                 ▼
[5. THE HIGHLAND CITADEL — Crown Spire (~780 m)] — Summit fortress, Upper Terrace, Summit Encounter
                 │  ↳ Interior: THRONE ROOM SAFE HUB (Ward 13 style — full NPCs, crafting, upgrades, fast travel)
                 │  ↳ Master Loop-Back Shortcut: Counterweighted Iron Pulley Lift ↔ Moraine Village Upper Terrace
```

### Detailed Zone Specifications

#### 1. Outer Gate — Valley Mouth (`~140 m`, Pad P4)
- **Visual Reference:** [`ConceptArt/03_Outer_Gate_And_Gorge.jpg`](ConceptArt/03_Outer_Gate_And_Gorge.jpg)
- **Function:** Hard boundary separating the open southern/eastern wilderness from the fortified valley. Features a twin-turret dark stone Gothic-industrial gatehouse, recessed pointed arch with iron portcullis and external winch gear, arched stone viaduct spanning the icy river gorge, wooden cheval-de-frise barricades, and warm gas lanterns on stone bollards.
- **Gameplay:** Rifle-armed corrupted sentries hold the viaduct and gate turrets. Players can fight straight through the barricades or discover the **frozen river drainage culvert** beneath the east viaduct pier to flank inside and crank the portcullis winch open permanently.

#### 2. Hostile Base Village — Moraine Amphitheater (`~210 m`, Pad P3)
- **Visual References:** [`ConceptArt/01_Establishing_Valley_And_CrownSpire.jpg`](ConceptArt/01_Establishing_Valley_And_CrownSpire.jpg), [`ConceptArt/02_Village_Square_CombatDistrict.jpg`](ConceptArt/02_Village_Square_CombatDistrict.jpg), [`ConceptArt/08_Village_Safe_Outpost_Refuge.jpg`](ConceptArt/08_Village_Safe_Outpost_Refuge.jpg)
- **Architecture Pipeline:** Reuse and adapt the procedural buildings from `SourceArt/Houses/` (`house_kit.py` + `make_house_materials_ue.py`), reskinned for wet slate, snow-capped gables, brick smokestacks, iron drainage pipes, and flickering orange gas streetlamps across the three stepped glacial terraces.
- **Combat District Role:** This is a **hostile, corrupted Souls/Bloodborne district**—not a safe town. Tight snow-slush cobblestone lanes, stepped stone stairways between terraces, arched street overpasses, patrolling infected militia/hunters, ambush rooftops, and locked shortcut gates connecting Terrace 1 ↔ Terrace 2 ↔ Terrace 3.
- **Small Bonfire Safe Outpost (`~205 m`, tucked on Terrace 2 east side):**
  - A cramped, defensible vaulted stone courtyard behind a heavy wrought-iron gate.
  - Anchored by a roaring ornate **iron fire brazier** (checkpoint / respawn / fast-travel link once discovered).
  - Houses **1–2 weary frontier NPCs** (e.g., a lantern-keeper scout / emergency ammo & consumable peddler) — **intentionally NOT a full crafting or upgrade hub**, creating strong tension and motivation to push up to the Citadel.

#### 3. Canyon Pinch & Weeping Chasm (`~420 m`, Pad P2)
- **Visual Reference:** [`ConceptArt/04_Canyon_Pinch_And_WeepingChasm.jpg`](ConceptArt/04_Canyon_Pinch_And_WeepingChasm.jpg)
- **Function:** High-tension vertical gauntlet climbing out of the village along a narrow wet-cobblestone cliff switchback bordered by broken wrought-iron fencing. The `90 m` Weeping Chasm waterfall roars directly beside the path, drenching the stone and filling the chasm with mist.
- **Gameplay:** Ends at a `22 m`-wide fortified stone-and-iron arch bridge and watchtower guarding the upper ascent (ideal placement for a heavy-poise elite such as a **Stone Golem** from `AI.md` or rifle crossfire). Unlocking the **kick-down iron ladder / cliff winch** above the watchtower creates a permanent bypass past the switchback ambush. A **hidden grotto behind the waterfall plunge pool** holds a secret crafting tome / weapon mod blueprint.

#### 4. The Highland Citadel & Throne Room Safe Hub (`~780 m`, Pad P1)
- **Visual References:** [`ConceptArt/05_CrownSpire_Upper_Terrace.jpg`](ConceptArt/05_CrownSpire_Upper_Terrace.jpg), [`ConceptArt/07_Citadel_ThroneRoom_SafeHub.jpg`](ConceptArt/07_Citadel_ThroneRoom_SafeHub.jpg)
- **Architecture Pipeline:** Adapt `SourceArt/Cathedral/` (`gothic_kit.py`) into dark weathered basalt masonry, pointed ribbed vaults, iron spires, and buttresses fused directly into the Crown Spire rock.
- **Upper Terrace (`~780 m`, South/West Rim):** Quiet, snow-covered Gothic cloister overlook with ruined pointed arches, ornate wrought-iron railings, a solitary warm gas lamp, and a breathtaking vista down over the entire `2 km × 2 km` world. Ideal for story beat dialogues, vista rewards, and resting between expeditions.
- **The Throne Room — Primary Safe Hub (*Ward 13* Model):**
  - **Geometry:** Grand **rectangular** vaulted dark basalt Gothic nave with tall leaded lancet windows overlooking swirling mountain clouds and snow-dusted peaks, and a weathered stone-and-iron high-backed throne on a stepped dais at the north end.
  - **Hub Facilities:** Converted into a warm, heavily equipped hunter headquarters powered by a central roaring stone hearth and ornate iron gas candelabras:
    - **Gunsmith & Weaponsmith Bench:** Weapon upgrades, period firearm crafting, Barrel/Sight/Magazine mod installation (`CRAFTING.md`).
    - **Alchemical / Tradeskill Workbench:** Item experimentation & hidden recipe discovery (*Anarchy Online* style).
    - **Cartographic War Table:** Fast travel to unlocked bonfire outposts (and future Biomes 2, 3, etc.) + co-op host expedition staging (`MULTIPLAYER.md`).
    - **Full NPC Roster:** Gunsmith, scholar/lore-keeper, armor/gear quartermaster, trait reset attendant (`PROGRESSION.md`).
- **Master Loop-Back Shortcut:** Once the player reaches the Citadel courtyard, they unlock a **19th-century counterweighted iron pulley cage lift** descending a vertical basalt shaft directly back to the upper terrace of the Moraine Village (near the Bonfire Outpost), turning the entire vertical mountain into a tight interconnected loop.

---

## 7. Visual Direction, PBR Rules & UE5.8 Lumen Lighting

### Color & Albedo Budget (`70 / 25 / 5`)
- **70% Dominant:** Cold slate greys, wet charcoal basalt, desaturated dark pine needles, overcast steel-blue sky.
  - **Hard PBR Clamps:** Dark wet rock albedo `>= 0.04–0.08` sRGB (never pure black); snow albedo `<= 0.72–0.80` sRGB (never pure white, preventing Lumen GI blowout).
- **25% Secondary:** Peat umber, dead autumn bracken, olive-ochre moor grass, weathered lichen pale-green.
- **5% Accents:**
  - *Natural:* Iron-oxide rust streaks in cliff seams, muted crimson heather, pale silver birch bark.
  - *Man-Made:* Flickering warm amber gas streetlamps (`2200K–2700K`), braziers, forge embers, and warm Throne Room hearthlight—creating immediate visual readability between human refuges and cold wilderness.

### Overcast Maritime Lighting & 3-Layer Fog (UE5.8 Lumen)
- **Sky & Sun:** Real-time capture `SkyLight` + low-angle weak `DirectionalLight` (`18°–25°` elevation) breaking selectively through `VolumetricCloud` gaps to rake across basalt cliff strata.
- **Roughness Contrast:** Under diffused overcast skies, roughness sells realism: wet basalt, snow-slush, cobbles, and riverbanks at `0.15–0.30` roughness vs. dry moss, pine bark, and sedge grass at `0.75–0.92`.
- **3-Layer Fog:**
  1. *Local Ground Mist:* Tightly bounded `ExponentialHeightFog` / local volumetric fog actors in the Weeping Chasm gorge, Sunken Mirror lake surface, and Lowland Peat Fens.
  2. *Mid-Ground Haze:* Desaturates silhouettes past `~300 m` so valley gables separate cleanly from the black cliffs behind them.
  3. *Far-Field Aerial Perspective:* Cool slate-blue scattering blending the `2 km` playable rim seamlessly into the `8 km` vista skirt.

---

## 8. Visual Reference Directory (`ConceptArt/`)

| # | Filename | Covers | Reference Type |
|---|---|---|---|
| `00` | [`00_Biome1_World_Map.jpg`](ConceptArt/00_Biome1_World_Map.jpg) | Full `2 km × 2 km` topography & hydrology | Illustrated expedition map |
| `01` | [`01_Establishing_Valley_And_CrownSpire.jpg`](ConceptArt/01_Establishing_Valley_And_CrownSpire.jpg) | Moraine Village + Highland Citadel + Cloven Tooth | Key silhouette & scale shot |
| `02` | [`02_Village_Square_CombatDistrict.jpg`](ConceptArt/02_Village_Square_CombatDistrict.jpg) | Hostile Moraine Amphitheater village streets | Street architecture & mood |
| `03` | [`03_Outer_Gate_And_Gorge.jpg`](ConceptArt/03_Outer_Gate_And_Gorge.jpg) | Valley Mouth Outer Gate (`~140 m`) & river viaduct | Choke-point gate design |
| `04` | [`04_Canyon_Pinch_And_WeepingChasm.jpg`](ConceptArt/04_Canyon_Pinch_And_WeepingChasm.jpg) | Canyon Pinch (`~420 m`) + 90 m waterfall + bridge | Cliff traversal & VFX target |
| `05` | [`05_CrownSpire_Upper_Terrace.jpg`](ConceptArt/05_CrownSpire_Upper_Terrace.jpg) | Highland Citadel Upper Terrace (`~780 m`) | Summit exterior & vista |
| `06` | [`06_Outer_Wilderness_Highlands_And_Fens.jpg`](ConceptArt/06_Outer_Wilderness_Highlands_And_Fens.jpg) | Highlands, Basalt Ribs, Boreal edge, Bleached Grove | Multi-biome PCG target |
| `07` | [`07_Citadel_ThroneRoom_SafeHub.jpg`](ConceptArt/07_Citadel_ThroneRoom_SafeHub.jpg) | Highland Citadel Throne Room (Ward 13 Safe Hub) | Primary safe hub interior |
| `08` | [`08_Village_Safe_Outpost_Refuge.jpg`](ConceptArt/08_Village_Safe_Outpost_Refuge.jpg) | Moraine Village small Bonfire Safe Outpost | Checkpoint refuge & contrast |
| `09` | [`09_GlacialLake_And_PeatFens_Natural.jpg`](ConceptArt/09_GlacialLake_And_PeatFens_Natural.jpg) | Sunken Mirror, Lakehead Bluff, Peat Fens (zero buildings) | Pure Gaea & Water Plugin target |
| `Map` | [`BIOME_MAP_SCHEMATIC.svg`](BIOME_MAP_SCHEMATIC.svg) | Exact `2000 m × 2000 m` gridded schematic | Codex coordinate blueprint |
