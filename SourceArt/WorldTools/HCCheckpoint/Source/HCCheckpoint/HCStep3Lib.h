#pragma once
#include "Kismet/BlueprintFunctionLibrary.h"
#include "HCStep3Lib.generated.h"
class UMaterialInterface;
class UUserDefinedStruct;
// Realism Step 3 (Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP3_ORGANIC_PALETTE.md): the test map's landscape patch, the two
// World Partition runtime grids, and the row type of the PCG mesh table. Editor only; no asset refers to this plugin.
UCLASS()
class UHCStep3Lib : public UBlueprintFunctionLibrary {
 GENERATED_BODY()
public:
 // A landscape of Num x Num components cut out of the 2017 x 2017 Biome 1 data (Directory/land.r16 and
 // Directory/weights/<Layer>.raw), standing where it stands in HighCitadel_Biome1, with that map's layer infos.
 UFUNCTION(BlueprintCallable) static FString MakePatch(const FString& Directory, const TArray<FString>& Layers, const FString& InfoPath, int32 FirstX, int32 FirstY, int32 Num, UMaterialInterface* Material);
 // The main runtime grid's cell and loading range, and a second, wider grid called WideName (all in cm).
 UFUNCTION(BlueprintCallable) static FString ConfigureGrids(int32 MainCell, int32 MainRange, const FString& WideName, int32 WideCell, int32 WideRange);
 UFUNCTION(BlueprintCallable) static FString GridReport();
 // How many PCG components of the open map are generating, cleaning up or refreshing right now.
 UFUNCTION(BlueprintCallable) static int32 PCGBusy();
 // One HLOD layer for one runtime grid, and none for the others (the map's default layers would build merged meshes of everything).
 UFUNCTION(BlueprintCallable) static FString ConfigureHLOD(const FString& GridName, class UHLODLayer* Layer, int32 Cell, int32 Range);
 // A user-defined struct asset, so the data table needs no C++ type. Fields: "Name:kind", kind = mesh, material, name, float, int or bool.
 UFUNCTION(BlueprintCallable) static UUserDefinedStruct* MakeRowStruct(const FString& PackagePath, const TArray<FString>& Fields);
};
