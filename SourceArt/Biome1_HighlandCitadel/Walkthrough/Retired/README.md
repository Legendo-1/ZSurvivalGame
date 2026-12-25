# Retired shaders

Camera-keyed material code taken out of the build in realism Step 1 (21 December 2026). Nothing
loads these files any more; they are kept for reference.

- `loch.hlsl`: the painted loch reflection (M_Loch), replaced by the lean M_LochWater (editor.water_material).
- `clouds.hlsl`: the old per-area cloud domes.
- `valley_sky.hlsl`: the valley sky switched by camera y (ValleyCanopy, retired).
- `gorge_sky.hlsl`: the overcast above the valley and the gorge (ValleySky, retired; its material code left `editor.py` in Step 4).

`town_sky.hlsl` stays in the folder because the pre-Step 1 modes `village` and `passlight` still
read it; those modes rebuild the old per-area skies and are not to be run on the Step 1 map.
