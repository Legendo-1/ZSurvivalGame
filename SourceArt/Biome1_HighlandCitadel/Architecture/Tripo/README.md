# Tripo hero props

AI-made meshes for props, statues and carved ornaments only, never for anything you walk on or through (realism rule 14).

**Status, 25 December 2026: 74 models generated, 62 turned into props, 60 of those on the maps.** All were made in the night of 24–25 December 2026 for Step 4 ([spec](../../../../Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP4_ARCHITECTURE.md)). Every prompt, setting and id is in [`models.json`](models.json).

## Plan, licence and credits

- **Paid plan with a commercial licence, 3,200 credits, no limit set** (Kevin, 24 December 2026). Terms: [tripo3d.ai/terms](https://www.tripo3d.ai/terms).
- **Credits used: about 3,080, an estimate.** None of the Tripo tools shows the balance or the price of a task. Read the real balance in Tripo Studio before ordering more.

| Price list | Standard texture (62 models) | Detailed texture (12 models) | Together |
|---|---|---|---|
| Tripo's table for this model version ([H3.5 Preview](https://developers.tripo3d.ai/en/docs/h35-model)). It fits the [Studio price page](https://www.tripo3d.ai/product-doc/studio/getting-started/pricing-credits): 30 for the model, texture extra | 40 | 50 | **3,080** |
| Tripo's [help page for these tools](https://www.tripo3d.ai/help/mcp/how-do-credits-work-with-tripo-studio-mcp), written for older models: 15 for the model, 10 for its texture | 25 | 25 or more | 1,850 or more |

The prices come from web searches on 24 and 25 December 2026. No task was refused for lack of credits, so it can't have been more than the 3,200 on the account.

## Settings

Family `hd`, model `v3.5-20261108`, texture, PBR and delight on, exported as `.glb` with 2K textures (the portal relief with 4K). The face limit follows the size of the prop, 40,000 to 250,000.

## From raw file to game prop

1. Export the model to `Raw/<Name>_<roll>.glb`. That folder is on disk only, not in Git.
2. Add a line to `PROPS` in [`prep_tripo_props.py`](../prep_tripo_props.py): source, real size, which way it faces, triangle budget, how dark and rough the material should be.
3. `blender -b --factory-startup --python prep_tripo_props.py -- Lectern,Tomb` (no names: all of them). It divides out painted-in shadows, makes roughness, normal, metal and AO maps, bakes the weather, and adds convex collision. The result lands in `Processed/`, which is on disk only as well: this script makes it again from `Raw/`.
4. `run.ps1 arch` with `HC_ARCH=meshes,place` and `HC_ARCH_ONLY=Lectern,Tomb`. A processed prop always wins over the stand-in of the same name in `highland_props.py`.

`prep_tripo_props.py -- selftest` checks the cleaning without any Tripo file: it paints shadows on a cart whose true colours are known, and must get closer to the true colours.

## What works

- **Good at the first try:** carved stone (statues, reliefs, tombs, capitals), carved furniture, full workbenches.
- **Weak:** thin iron. Lamps came out bulky, chandeliers bent, fire baskets with loose bars. The kit makes those better.
- Name what must *not* be there (ground, snow, flames, people, text), or it becomes part of the mesh.
- For hides, ask for one flat hide seen from above. "Wolf pelt" gave a whole animal with six legs.

## Props in the game

The number behind a place says how many stand there. Texture is the size Tripo made; the game uses 1K for most props and 2K for the 15 largest.

| Prop | What | Where | Texture | Roll | Task id | Model id |
|---|---|---|---|---|---|---|
| `StreetLamp` | Tall iron lamp with a glass lantern | citadel court and bridge (5), overlook and cloister (2) | 2K | Lamp_a1 | `01a2a95d-1d6b-7c5c-9a4e-a409cec783e6` | `01a2a95e-2c60-7003-8eb8-0f9b12830140` |
| `Cart` | Two-wheeled handcart | upper village, lower village (2) | 2K | Cart_a1 | `01a2a95d-21eb-7bcf-9bda-cc6430f3301a` | `01a2a95e-649f-7d98-9855-ec0d3b5b68b3` |
| `Wagon` | Covered supply wagon | lower village | 2K | Wagon_a1 | `01a2a95f-2c27-70b7-a290-bef131f46adc` | `01a2a960-6fbe-7b88-9a27-f8823e9825c7` |
| `Cresset` | Iron fire basket on a stand | chasm (2), outer gate, upper village, lower village | 2K | Brazier_b1 | `01a2a973-8c4a-7e1e-82db-f933ddfb3d2e` | `01a2a975-9c4f-7cb2-9495-89b3af2e6ebd` |
| `Crest` | Shield with a wolf's head | chasm, outer gate, lower village | 2K | Crest_a1 | `01a2a95d-24c5-783b-b74a-9db39870b1bc` | `01a2a95e-8768-7eef-abc3-cde7a5fd5f7f` |
| `Anvil` | Anvil on an oak stump | lower village, throne hall | 2K | Anvil_b1 | `01a2a961-c18e-7705-8534-60c82f7b539b` | `01a2a962-f79d-72b9-8ac4-54f622639073` |
| `TavernSign` | Hanging sign, stag | lower village | 2K | TavernSign_a1 | `01a2a95f-25f8-7da6-8989-c9c9e344ee8c` | `01a2a960-1621-7dfd-91f6-9d2e091aec17` |
| `SmithySign` | Hanging sign, smithy | lower village | 2K | SmithySign_a1 | `01a2a95f-2921-7129-920e-656ce577ab2d` | `01a2a960-05c4-7686-9912-d7d4fd9a7a61` |
| `GargoyleA` | Crouching water spout | cathedral (2), chasm (4), lower village (2) | 2K | GargoyleSpout_a1 | `01a2a95f-2efc-7e60-a976-5f8225189542` | `01a2a960-835c-7890-a706-d806d4005cfb` |
| `MarketGoods` | Crates, sacks and baskets | upper village, lower village | 2K | MarketGoods_a1 | `01a2a95f-31f5-7e24-a1b5-d41d7a544039` | `01a2a960-647c-7a13-b0ac-7ea44a1a8137` |
| `Fountain` | Wall fountain with a trough | upper village, lower village | 2K | Fountain_a1 | `01a2a961-c79b-718d-b307-c303e89a8c8d` | `01a2a962-c430-7486-aa43-a1fa0a6940bc` |
| `CelticCross` | Tall ringed cross | abbey ruins | 2K | CelticCross_a1 | `01a2a961-ca70-71ad-9a00-791d5ecd91b6` | `01a2a962-a0ab-7a38-9506-b91fa56497d3` |
| `BrokenCross` | Broken cross | abbey ruins | 2K | BrokenCross_a2 | `01a2a963-6930-7e97-8426-e0d5b3a2161c` | `01a2a964-8a9a-799b-a170-2ab60475fe92` |
| `GravestoneA` | Leaning gravestone | abbey ruins (2) | 2K | GravestoneA_a1 | `01a2a961-cd78-7edb-a7d7-5c15f42d9c48` | `01a2a962-e7c5-76fe-9c17-de2399cd482e` |
| `GravestoneB` | Gravestone, round top | abbey ruins (2) | 2K | GravestoneB_a1 | `01a2a969-3dcc-7460-9bba-a62e8fc034d0` | `01a2a96a-8917-756a-88ae-907e1cc4e41f` |
| `Guardian` | Stone beast on a plinth | outer gate (2) | 2K | Guardian_a2 | `01a2a963-6c2d-7bc0-841b-fa8ffe6d8ff1` | `01a2a964-95b2-7bc3-85f9-5ec687a4bac3` |
| `Shrine` | Wayside shrine | upper village | 2K | Shrine_a1 | `01a2a965-9350-7ea7-aaea-03fe8a88c2b7` | `01a2a966-8c08-7d1d-9c65-2c2d0a7727ea` |
| `GateRelief` | Long carved relief | outer gate | 2K | GateRelief_a1 | `01a2a965-906a-70bd-b3f5-3f12df8aab08` | `01a2a966-a63c-7652-8fd1-5129798fbf8d` |
| `GravestoneC` | Gravestone with skull and hourglass | abbey ruins | 2K | GravestoneC_a1 | `01a2a98c-938b-7b0a-b554-f933079b1686` | `01a2a98d-a963-706e-99c7-ac6e66b7b8f8` |
| `AbbeyRelief` | Relief with four monks | citadel court and bridge, overlook and cloister, abbey ruins, throne hall (2) | 2K | AbbeyRelief_a1 | `01a2a981-e054-7b06-84a9-cb4c162359a9` | `01a2a983-52f1-7bae-bbd7-6811940b797b` |
| `Tomb` | Tomb with a lying knight | citadel court and bridge, overlook and cloister (2), abbey ruins, throne hall | 2K | Tomb_a1 | `01a2a981-e32b-78e9-92fd-7c16f1424f42` | `01a2a983-7177-7629-acbd-32634341372a` |
| `WatchBell` | Watch bell in a frame | chasm, outer gate | 2K | WatchBell_a1 | `01a2a981-e60d-7ecc-b30d-28e6854b83dc` | `01a2a983-1442-7e36-8cb3-6212df165b62` |
| `Cauldron` | Cauldron on a tripod | upper village, throne hall | 2K | Cauldron_b1 | `01a2a98c-796b-7413-8db7-c754bc440cdf` | `01a2a98d-5233-7a73-b673-f91dd79e5eeb` |
| `Ballista` | Ballista | outer gate | 2K | Ballista_b1 | `01a2a98c-851a-7084-8375-7e197280e69b` | `01a2a98d-65a1-7455-a518-eb9126b5e98b` |
| `SpearRack` | Spear rack | chasm, outer gate, throne hall | 2K | SpearRack_a1 | `01a2a98c-8ad4-76c2-abb4-42965fd2b54f` | `01a2a98d-d4fe-70a3-9d51-ae08552aeeac` |
| `ApothecarySign` | Hanging sign, apothecary | upper village | 2K | ApothecarySign_a1 | `01a2a98c-8dd0-7733-842b-84affb90e045` | `01a2a98d-63fe-701c-9b1f-ac8a1eb639fa` |
| `WeaponRack` | Weapon rack | upper village, lower village, throne hall | 2K | WeaponRack_a1 | `01a2a969-40d3-7e8e-ae9a-ac18a3cee60c` | `01a2a96a-a357-7ea7-8836-d1c2b86c63b4` |
| `StatueSaint` | Saint in an arched niche | cathedral, overlook and cloister | 2K | StatueSaint_a1 | `01a2a964-04f1-7238-998a-f5b2d10f2d65` | `01a2a965-0de3-72f8-a76c-fc0fc9353b1f` |
| `StatueKnight` | Knight | cathedral (2), throne hall | 2K | StatueKnight_a1 | `01a2a965-8d90-7235-9e35-9d919f462121` | `01a2a966-bb13-744b-90ff-dd2e0e5bba9b` |
| `StatueWarden` | Hooded warden | cathedral (2), throne hall | 2K | StatueWarden_a1 | `01a2a970-e503-7587-8646-f64f93c811e2` | `01a2a972-c591-7614-b69f-58a5e47daca5` |
| `StatueQueen` | Queen | cathedral, overlook and cloister | 2K | StatueQueen_a1 | `01a2a970-e7fd-78e6-a5ca-34514200539d` | `01a2a972-eafe-70d3-8a59-e7c3be133f60` |
| `GargoyleB` | Horned gargoyle | cathedral (2), overlook and cloister (2) | 2K | GargoyleB_a1 | `01a2a971-104a-74bb-9848-31877110030c` | `01a2a973-3d76-7b21-a3f5-37798a5ee14a` |
| `Tympanum` | Portal relief under the arch | cathedral | 4K | Tympanum_a1 | `01a2a970-eaec-7a7a-9931-deb91b87f879` | `01a2a972-f92c-767f-b5e2-184936593ecb` |
| `CitadelCrest` | Large crest | throne hall | 2K | CitadelCrest_a1 | `01a2a970-edd3-7a8e-a986-c45ff2ed33a7` | `01a2a972-e86d-7ef8-8b02-e8e83a09a997` |
| `Urn` | Stone urn | citadel court and bridge (2), overlook and cloister, throne hall (2) | 2K | Urn_a1 | `01a2a970-f0db-7028-bd56-a62aca8044df` | `01a2a972-da80-7ec1-8ec0-8f36fb3734c7` |
| `CloisterBrazier` | Carved brazier | citadel court and bridge, overlook and cloister (2) | 2K | CloisterBrazier_a1 | `01a2a970-f3db-7414-a0fd-1d9d71998dd0` | `01a2a972-afe6-711f-a1be-eb00619a90a4` |
| `Candelabra` | Standing candelabrum | throne hall (2) | 2K | Candelabra_a1 | `01a2a969-43c4-7dd3-8ab2-21ffdd6a39fe` | `01a2a96a-4607-7e4c-bd9a-60b39a88d934` |
| `WarTable` | Map table | throne hall | 4K | WarTable_a1 | `01a2a969-46c2-7242-9607-46098a365ce1` | `01a2a96b-275b-7874-abc5-9bf4aaf0c0dc` |
| `WarChest` | Iron-bound chest | chasm, outer gate, throne hall (3) | 2K | WarChest_a1 | `01a2a969-49c2-7c62-9141-d65bbe15cb21` | `01a2a96a-ba98-700b-8e40-6e73435e5d99` |
| `ArmourStand` | Armour on a stand | throne hall (2) | 2K | ArmourStand_a1 | `01a2a969-4cb3-733c-a498-7b4a376be218` | `01a2a96a-794e-7457-b140-74f247d83287` |
| `MasterForge` | Large forge with a hood | throne hall | 4K | MasterForge_a1 | `01a2a969-4fac-722b-a22c-a37aff4c7ade` | `01a2a96a-ec65-7455-9df2-bbc499b12c90` |
| `Capital` | Leaf capital of the hall piers | throne hall (24) | 2K | Capital_a1 | `01a2a981-d757-7a5e-bd6a-c6bbafa1a988` | `01a2a983-a0dd-7234-9a20-ac55772a9ef0` |
| `Finial` | Leaf cross for a gable | *not placed* | 2K | Finial_a1 | `01a2a98c-90b1-7835-a2e0-21d2563b5547` | `01a2a98d-9521-7f36-805b-dd34ed3e54e9` |
| `Reliquary` | Small stone chapel | citadel court and bridge, overlook and cloister, upper village, throne hall | 2K | Reliquary_a1 | `01a2a981-da70-7756-bd0e-822019f03fe6` | `01a2a983-50be-7c87-9928-8fa0fa0de015` |
| `DoorKnocker` | Wolf-head door knocker | cathedral (2), overlook and cloister (2) | 2K | DoorKnocker_a1 | `01a2a98c-8233-7695-824a-89118ba40118` | `01a2a98d-7de2-7669-a75a-349b854680de` |
| `Grindstone` | Grindstone | throne hall | 2K | Grindstone_a1 | `01a2a981-d45a-7af2-9448-16b99c71070f` | `01a2a983-436d-7924-8445-41812bfcbe92` |
| `Alchemy` | Alchemy bench | throne hall | 4K | Alchemy_a1 | `01a2a981-ec0e-75c5-9f20-7bf09d23f523` | `01a2a984-01b5-7c1d-912c-e84a9f6171b4` |
| `GunBench` | Gunsmith bench | throne hall | 4K | GunBench_a1 | `01a2a981-ef0e-7914-8265-f7b462e7efb5` | `01a2a983-749d-7b81-a18b-2f8c900dafd2` |
| `Bookshelf` | Carved bookshelf | throne hall (3) | 4K | Bookshelf_a1 | `01a2a98c-7f49-746b-82d3-dc1b7bc2217a` | `01a2a98d-c7af-72d4-96e8-31b3bb46c9fa` |
| `Lectern` | Raven lectern | throne hall | 2K | Lectern_a1 | `01a2a98c-87ef-7ac5-b4c8-8b8f003e772a` | `01a2a98d-7970-7264-b5bd-70e9b1419546` |
| `FirePit` | Fire pit | *not placed* | 4K | FirePit_a1 | `01a2a98c-7c50-7c0f-9c88-09fe52fe0ef3` | `01a2a98d-e7d2-74e5-a07b-08044c2ba3e1` |
| `Throne` | High throne | throne hall | 4K | Throne_a1 | `01a2a964-020c-765c-9104-e2f1f8f6588a` | `01a2a965-8f08-7b6f-915d-61b9284d9d33` |
| `AltarTable` | Altar table with nine niches | throne hall | 4K | AltarTable_b1 | `01a2aaf9-43a9-7b63-b337-74e46ef011ab` | `01a2aafa-93d3-7105-9b0d-dfe2b9bc7dff` |
| `MapCabinet` | Map cabinet | throne hall | 4K | MapCabinet_a1 | `01a2aaf1-0b8c-7a8c-aa20-22d160e9dd84` | `01a2aaf2-60e4-733a-8be0-786d4ca6e436` |
| `ScrollBarrel` | Barrel of scrolls | throne hall | 2K | ScrollBarrel_a1 | `01a2aaf1-0e7c-743f-96f5-5be811a21c6e` | `01a2aaf2-3237-7f34-9e86-87dc229cb01c` |
| `Books` | Stack of books | throne hall (3) | 2K | Books_a1 | `01a2aaf1-115f-72f2-a03e-6a5c65a402d9` | `01a2aaf2-85e4-73d4-b598-0fe8082d9b62` |
| `HerbCrate` | Crate of herbs | throne hall (2) | 2K | HerbCrate_a1 | `01a2aaf1-1440-72a1-bcd9-6c3dda4a7326` | `01a2aaf2-7b5c-7a94-a92c-ddd26d478c9f` |
| `MusketStand` | Musket stand | throne hall | 2K | MusketStand_a1 | `01a2aaf1-1f79-734d-96ed-3d357181a6cb` | `01a2aaf2-38c6-7d2f-a52f-b238f0598a65` |
| `Backpack` | Backpack | throne hall | 2K | Backpack_a1 | `01a2aaf1-2276-7aaf-9ddb-91ea8ee50ac5` | `01a2aaf2-5852-7052-8ab2-6e00d17fc953` |
| `Armchair` | Carved armchair | throne hall (2) | 2K | Armchair_a1 | `01a2aaf1-2558-7a3e-9125-5b9690da8062` | `01a2aaf2-3154-70a1-aec4-04ac1fb5e3d8` |
| `PeltBear` | Bear pelt | throne hall | 2K | PeltBear_a1 | `01a2aaf1-05e7-76ad-afc6-b6e78992af39` | `01a2aaf2-190d-70d5-83fc-cc4adcd58077` |
| `DeerHide` | Deer hide | throne hall | 2K | DeerHide_a1 | `01a2ab16-1e6f-7e42-aec7-83e5ee739a01` | `01a2ab17-0921-74fc-974d-4b0d5015ce29` |

`Finial` and `FirePit` are imported but not placed: the kit's own gable crosses and the fire pit built stone by stone looked better.

## Made but not used

| Roll | Why not | Texture | Task id | Model id |
|---|---|---|---|---|
| Anvil_a1 | A chest floated beside the anvil; second roll used | 2K | `01a2a95d-27af-7a19-a2a3-e3e98428f737` | `01a2a95e-6e6d-78b3-afc7-185d10c34c25` |
| NoticeBoard_a1 | Lumpy posts next to our timber: the kit version is better | 2K | `01a2a961-c4c9-754a-b95c-f521c4e198f9` | `01a2a962-deba-79a2-8e2c-c8d223e42299` |
| Brazier_a1 | Loose pieces in the air | 2K | `01a2a963-ff27-7e8e-9e8f-394d2178e943` | `01a2a965-570f-7a45-a9f9-c82618eefcd2` |
| Brazier_i1 | The flame was modelled as a solid (made from the fire basket of painting 10) | 2K | `01a2a96b-a6a5-7354-a72c-5a9182de46e0` | `01a2a96d-25ec-7da9-aa7d-7cdc38b09eba` |
| GargoyleC_a1 | A dragon that can't work as a water spout | 2K | `01a2a970-e212-7ec2-8416-cc1c09c20462` | `01a2a972-5513-75a5-a6d0-219c091bd2c7` |
| Cauldron_a1 | Floating bits; second roll used | 2K | `01a2a981-dd52-74c7-9463-a84425152856` | `01a2a982-c3c6-7a14-8559-adde13b15972` |
| Ballista_a1 | Came out in separate parts; second roll used | 2K | `01a2a981-e920-74aa-b5dd-cb93edf36f0b` | `01a2a983-6a66-794a-ab99-3fcad310c876` |
| AltarTable_a1 | Good, but too high for its width; second roll used | 4K | `01a2aaf1-02ec-78d6-8dc8-814de3a0e851` | `01a2aaf2-6edc-7864-9a6e-069669bffbe4` |
| PeltPale_a1 | Good, but the deer hide fits the painting better | 2K | `01a2aaf1-2829-77f8-b7f2-a7bff24a7e0d` | `01a2aaf2-28d4-7989-8e27-f8c39ab9e1d0` |
| AltarTable_c1 | Good (raven front), but too high for its width; kept as a spare | 4K | `01a2aaf9-4c7b-7a68-85d2-fdc047233137` | `01a2aafa-d6a6-7d7a-ac7a-87a8f28ef41d` |
| Chandelier_a1 | Bent ring with loose ends | 2K | `01a2aaf9-4f70-7039-84db-af2363318aae` | `01a2aafa-53e0-7edb-b216-949dbf02a6cf` |
| WolfHide_a1 | Six legs and a whole body instead of a flat hide | 2K | `01a2ab16-1b81-7184-ae76-5d1c790fb4cb` | `01a2ab17-1cab-710f-bd07-14e522a10372` |
