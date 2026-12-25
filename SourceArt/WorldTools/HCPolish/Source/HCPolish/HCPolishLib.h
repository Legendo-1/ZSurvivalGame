#pragma once
#include "Kismet/BlueprintFunctionLibrary.h"
#include "HCPolishLib.generated.h"
class UNiagaraSystem;
// Editor helpers for small, local changes to a finished map (Biome 1: Walkthrough/README.md, "Local tools").
UCLASS()
class UHCPolishLib : public UBlueprintFunctionLibrary {
 GENERATED_BODY()
public:
 // Writes a window of the 2017 x 2017 landscape (vertices X0..X1, Y0..Y1, row = landscape Y) into its base edit layer:
 // Directory/heights.r16 (uint16) and Directory/<Layer>.raw (uint8 weights) for the layers named. Only the tiles the
 // window touches are merged again and marked as changed. Returns "OK ..." with the names of the changed tiles.
 UFUNCTION(BlueprintCallable) static FString PatchLandscape(const FString& Directory, int32 X0, int32 Y0, int32 X1, int32 Y1, const TArray<FString>& Layers, const FString& LayerInfoPath);
 // The lightweight (stateless) emitters of a Niagara system. They have no Blueprint access, so their modules are set as text.
 UFUNCTION(BlueprintCallable) static TArray<UObject*> LightweightEmitters(UNiagaraSystem* System);
 // Another emitter in the same system, copied from the one at Index.
 UFUNCTION(BlueprintCallable) static UObject* CopyEmitter(UNiagaraSystem* System, int32 Index, FName Name);
 // Compiles a Niagara system and waits for it. False if it can't run.
 UFUNCTION(BlueprintCallable) static bool BuildSystem(UNiagaraSystem* System);
 // Every editable property of an object as text, one "Name=Value" per entry.
 UFUNCTION(BlueprintCallable) static TArray<FString> GetText(const UObject* Object);
 // Sets one property from text, as the editor's paste does. Returns "OK" or what went wrong.
 UFUNCTION(BlueprintCallable) static FString SetText(UObject* Object, const FString& Property, const FString& Value);
 // Turns the realtime mode of the level viewports on or off. Without it the editor's world ticks no particles; the level
 // editor subsystem's own function only lifts its own override. Returns how many viewports are realtime now.
 UFUNCTION(BlueprintCallable) static int32 SetRealtime(bool bOn);
};
