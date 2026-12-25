#include "HCPolishLib.h"
#include "AssetCompilingManager.h"
#include "ContentStreaming.h"
#include "Editor.h"
#include "EngineUtils.h"
#include "Landscape.h"
#include "LandscapeComponent.h"
#include "LandscapeEdit.h"
#include "LandscapeEditLayer.h"
#include "LandscapeInfo.h"
#include "LandscapeLayerInfoObject.h"
#include "LevelEditorViewport.h"
#include "Misc/FileHelper.h"
#include "Misc/OutputDeviceNull.h"
#include "Misc/StringOutputDevice.h"
#include "Modules/ModuleManager.h"
#include "NiagaraEmitterHandle.h"
#include "NiagaraSystem.h"
#include "RenderingThread.h"

IMPLEMENT_MODULE(FDefaultModuleImpl, HCPolish)

FString UHCPolishLib::PatchLandscape(const FString& Directory, int32 X0, int32 Y0, int32 X1, int32 Y1, const TArray<FString>& Layers, const FString& LayerInfoPath)
{
    UWorld* World = GEditor->GetEditorWorldContext().World();
    TActorIterator<ALandscape> Lands(World);
    ULandscapeInfo* Info = Lands ? Lands->GetLandscapeInfo() : nullptr;
    if (!Info || Info->XYtoComponentMap.Num() != 256) return FString::Printf(TEXT("Loaded %d of 256 tiles"), Info ? Info->XYtoComponentMap.Num() : 0);
    ALandscape* Land = *Lands;
    const ULandscapeEditLayerBase* Base = Land->GetEditLayerConst(0);
    if (!Base) return TEXT("Missing base edit layer");

    const int32 Width = X1 - X0 + 1, Count = Width * (Y1 - Y0 + 1);
    TArray<uint8> Bytes;
    if (!FFileHelper::LoadFileToArray(Bytes, *(Directory / TEXT("heights.r16"))) || Bytes.Num() != Count * 2) return TEXT("heights.r16 doesn't fit the window");
    TArray<uint16> Wanted, Before, After;
    Wanted.SetNumUninitialized(Count);
    FMemory::Memcpy(Wanted.GetData(), Bytes.GetData(), Bytes.Num());
    TArray<ULandscapeLayerInfoObject*> Infos;
    TArray<TArray<uint8>> Weights;
    for (const FString& Layer : Layers)
    {
        const FString File = TEXT("LI_HC_") + Layer;
        auto* LayerInfo = LoadObject<ULandscapeLayerInfoObject>(nullptr, *(LayerInfoPath / File + TEXT(".") + File));
        if (!LayerInfo) return TEXT("Missing ") + File;
        if (!FFileHelper::LoadFileToArray(Bytes, *(Directory / Layer + TEXT(".raw"))) || Bytes.Num() != Count) return Layer + TEXT(".raw doesn't fit the window");
        Infos.Add(LayerInfo);
        Weights.Add(MoveTemp(Bytes));
    }

    // With more than one layer in play the base layer isn't the ground, and the window would land wrong.
    auto Worst = [&](const TArray<uint16>& A, const TArray<uint16>& B) { int32 Most = 0; for (int32 I = 0; I < Count; ++I) Most = FMath::Max(Most, FMath::Abs(int32(A[I]) - int32(B[I]))); return Most; };
    auto Read = [&](FLandscapeEditDataInterface&& Edit, TArray<uint16>& Out) { Out.SetNumZeroed(Count); Edit.GetHeightDataFast(X0, Y0, X1, Y1, Out.GetData(), Width); };
    Read(FLandscapeEditDataInterface(Info), Before);
    Read(FLandscapeEditDataInterface(Info, Base->GetGuid()), After);
    if (Worst(Before, After) > 1) return FString::Printf(TEXT("The base layer is not the ground here (%d steps apart)"), Worst(Before, After));

    // The merge reads the layer textures from the graphics card, so they have to be there first.
    auto Settle = []
    {
        FAssetCompilingManager::Get().FinishAllCompilation();
        IStreamingManager::Get().Tick(.05f, true);
        IStreamingManager::Get().BlockTillAllRequestsFinished();
        FlushRenderingCommands();
    };
    Settle();
    {
        FScopedSetLandscapeEditingLayer Scope(Land, Base->GetGuid(), [Land] { Land->RequestLayersContentUpdate(ELandscapeLayerUpdateMode::Update_All); });
        FLandscapeEditDataInterface Edit(Info, Base->GetGuid());
        Edit.SetHeightData(X0, Y0, X1, Y1, Wanted.GetData(), Width, true);
        for (int32 I = 0; I < Infos.Num(); ++I) Edit.SetAlphaData(Infos[I], X0, Y0, X1, Y1, Weights[I].GetData(), Width, ELandscapeLayerPaintingRestriction::None);
        Edit.Flush();
    }
    int32 Off = MAX_int32, Round = 0;
    for (; Round < 20 && Off > 1; ++Round)
    {
        Settle();
        Land->ForceUpdateLayersContent();
        Read(FLandscapeEditDataInterface(Info), After);
        Off = Worst(After, Wanted);
    }
    if (Off > 1) return FString::Printf(TEXT("The merged ground is still %d steps off"), Off);
    FString Changed;
    for (TActorIterator<ALandscapeProxy> It(World); It; ++It) if (It->GetPackage()->IsDirty()) Changed += TEXT(" ") + It->GetActorLabel();
    return FString::Printf(TEXT("OK %d vertices, %d layers, %d rounds, changed:%s"), Count, Infos.Num(), Round, *Changed);
}

// The class of the lightweight emitters is internal to Niagara: only its UObject side is used here.
static UObject* EmitterOf(const FNiagaraEmitterHandle& Handle) { return Handle.GetEmitterMode() == ENiagaraEmitterMode::Stateless ? reinterpret_cast<UObject*>(Handle.GetStatelessEmitter()) : nullptr; }

TArray<UObject*> UHCPolishLib::LightweightEmitters(UNiagaraSystem* System)
{
    TArray<UObject*> Out;
    if (System) for (const FNiagaraEmitterHandle& Handle : System->GetEmitterHandles()) if (UObject* Emitter = EmitterOf(Handle)) Out.Add(Emitter);
    return Out;
}

UObject* UHCPolishLib::CopyEmitter(UNiagaraSystem* System, int32 Index, FName Name)
{
    if (!System || !System->GetEmitterHandles().IsValidIndex(Index)) return nullptr;
    const FNiagaraEmitterHandle Source = System->GetEmitterHandles()[Index];
    return EmitterOf(System->DuplicateEmitterHandle(Source, Name));
}

bool UHCPolishLib::BuildSystem(UNiagaraSystem* System)
{
    if (!System) return false;
    System->Modify();
    System->RequestCompile(true);
    System->WaitForCompilationComplete(true, false);
    System->MarkPackageDirty();
    return System->IsValid() && System->IsReadyToRun();
}

TArray<FString> UHCPolishLib::GetText(const UObject* Object)
{
    TArray<FString> Out;
    if (!Object) return Out;
    for (TFieldIterator<FProperty> It(Object->GetClass()); It; ++It)
    {
        if (!It->HasAnyPropertyFlags(CPF_Edit)) continue;
        FString Value;
        It->ExportText_InContainer(0, Value, Object, nullptr, const_cast<UObject*>(Object), PPF_None);
        Out.Add(It->GetName() + TEXT("=") + Value);
    }
    return Out;
}

FString UHCPolishLib::SetText(UObject* Object, const FString& Property, const FString& Value)
{
    FProperty* Found = Object ? FindFProperty<FProperty>(Object->GetClass(), *Property) : nullptr;
    if (!Found) return FString::Printf(TEXT("%s has no property %s"), *GetNameSafe(Object), *Property);
    FStringOutputDevice Errors;
    Object->Modify();
    Object->PreEditChange(Found);
    const TCHAR* End = Found->ImportText_InContainer(*Value, Object, Object, PPF_None, &Errors);
    FPropertyChangedEvent Event(Found, EPropertyChangeType::ValueSet);
    Object->PostEditChangeProperty(Event);
    return End && Errors.IsEmpty() ? FString(TEXT("OK")) : FString::Printf(TEXT("%s.%s: can't read '%s' %s"), *Object->GetName(), *Property, *Value, *Errors);
}

int32 UHCPolishLib::SetRealtime(bool bOn)
{
    int32 On = 0;
    if (GEditor) for (FLevelEditorViewportClient* Client : GEditor->GetLevelViewportClients()) 
    {
        const FText Name = FText::FromString(TEXT("HCPolish"));     // on top of the override that an unattended editor sets
        if (Client->HasRealtimeOverride(Name)) Client->RemoveRealtimeOverride(Name);
        Client->AddRealtimeOverride(bOn, Name);
        On += Client->IsRealtime();
    }
    return On;
}
