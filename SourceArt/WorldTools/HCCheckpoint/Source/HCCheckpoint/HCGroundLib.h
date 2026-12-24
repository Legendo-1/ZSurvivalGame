#pragma once
#include "Kismet/BlueprintFunctionLibrary.h"
#include "HCGroundLib.generated.h"
// Realism Step 2 (Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP2_LANDSCAPE_MATERIAL.md): the heights as they stand in
// the map, and the layer weightmaps written by SourceArt/Biome1_HighlandCitadel/Walkthrough/ground_layers.py.
UCLASS()
class UHCGroundLib : public UBlueprintFunctionLibrary {
 GENERATED_BODY()
public:
 // The final (merged) heights of the 2017 x 2017 landscape as raw little-endian uint16, row = landscape Y.
 UFUNCTION(BlueprintCallable) static FString ExportHeights(const FString& R16Path);
 // For each layer: find or create the layer info asset AssetPath/LI_HC_<Layer> with its physical material,
 // make it a target layer of the landscape, and write Directory/<Layer>.raw (2017 x 2017 uint8 weights,
 // all layers summing to 255) into the base edit layer. Components only get the layers they use.
 UFUNCTION(BlueprintCallable) static FString ApplyWeights(const FString& Directory, const TArray<FString>& Layers, const TArray<FString>& PhysMaterials, const FString& AssetPath);
 // Per component: the painted layers in its final weightmaps ("X,Y:Rock+Snow;..."), for the layer budget.
 UFUNCTION(BlueprintCallable) static FString LayerReport();
 // The physical material the game's collision has at each point (the cooked heightfield, complex or simple),
 // "None" where there is none. Editor traces hit an editor-only shape without materials, so they can't tell.
 UFUNCTION(BlueprintCallable) static TArray<FString> SurfaceAt(const TArray<FVector>& Points, bool bSimple);
 // The physical-material state of every landscape proxy, up to date before a save. The engine only computes it on
 // an editor tick; a script that saves without ticking leaves "N Landscape actors with physical materials need to
 // be rebuilt" on the map. Returns "still outdated 0 ..." when done. Save the proxies afterwards.
 UFUNCTION(BlueprintCallable) static FString BuildPhysicalMaterials();
 // Landscape proxies whose physical materials, grass maps or Nanite meshes are out of date (what the editor warns about).
 UFUNCTION(BlueprintCallable) static FString LandscapeOutdated();
 // The warnings the editor draws over the viewport right now: engine debug messages (ray tracing geometry memory)
 // and the renderer's own (virtual shadow map overflows, shown for about 10 s after the last one).
 UFUNCTION(BlueprintCallable) static TArray<FString> ScreenWarnings();
};
