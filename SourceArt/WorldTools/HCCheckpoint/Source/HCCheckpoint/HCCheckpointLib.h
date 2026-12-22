#pragma once
#include "Kismet/BlueprintFunctionLibrary.h"
#include "HCCheckpointLib.generated.h"
UCLASS()
class UHCCheckpointLib : public UBlueprintFunctionLibrary {
 GENERATED_BODY()
public:
 UFUNCTION(BlueprintCallable) static FString MakeTerrain(const FString& Source);
 UFUNCTION(BlueprintCallable) static FString ReadGeometry(const FString& Directory);
 UFUNCTION(BlueprintCallable) static FString ApplyHeights(const FString& R16Path);
 UFUNCTION(BlueprintCallable) static FString SetWater(const FString& Label, bool Lake, const TArray<FVector>& Points, const TArray<FVector2D>& Dimensions);
 UFUNCTION(BlueprintCallable) static FString WalkRoute(const TArray<FVector>& Points, const FString& Output);
 UFUNCTION(BlueprintCallable) static void PrepareWalk();
 UFUNCTION(BlueprintCallable) static void FinishGroundRendering();
 UFUNCTION(BlueprintCallable) static bool FitFalls(UStaticMesh* Mesh, UMaterialInterface* Material);
};
