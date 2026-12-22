#include "HCGroundLib.h"
#include "Editor.h"
#include "EngineUtils.h"
#include "Landscape.h"
#include "LandscapeInfo.h"
#include "LandscapeComponent.h"
#include "LandscapeEdit.h"
#include "LandscapeEditLayer.h"
#include "LandscapeLayerInfoObject.h"
#include "LandscapeUtils.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "Misc/FileHelper.h"
#include "RenderingThread.h"
#include "Misc/CoreDelegates.h"
#include "ContentStreaming.h"
#include "TextureCompiler.h"
#include "Engine/Texture2D.h"
#include "Engine/Engine.h"

static ALandscape* FindLand(FString& Error)
{
    UWorld* World = GEditor->GetEditorWorldContext().World();
    TActorIterator<ALandscape> Lands(World);
    if (!Lands) { Error = TEXT("Missing landscape"); return nullptr; }
    ULandscapeInfo* Info = Lands->GetLandscapeInfo();
    if (!Info || Info->XYtoComponentMap.Num() != 256)
    {
        Error = FString::Printf(TEXT("Loaded %d components"), Info ? Info->XYtoComponentMap.Num() : -1);
        return nullptr;
    }
    return *Lands;
}

FString UHCGroundLib::ExportHeights(const FString& R16Path)
{
    FString Error;
    ALandscape* Land = FindLand(Error);
    if (!Land) return Error;
    TArray<uint16> Heights;
    Heights.SetNumZeroed(2017 * 2017);
    FLandscapeEditDataInterface Edit(Land->GetLandscapeInfo());
    Edit.GetHeightDataFast(0, 0, 2016, 2016, Heights.GetData(), 2017);
    if (!FFileHelper::SaveArrayToFile(MakeArrayView(reinterpret_cast<const uint8*>(Heights.GetData()), Heights.Num() * 2), *R16Path))
        return TEXT("Height dump failed");
    return TEXT("OK");
}

FString UHCGroundLib::ApplyWeights(const FString& Directory, const TArray<FString>& Layers, const TArray<FString>& PhysMaterials, const FString& AssetPath)
{
    FString Error;
    ALandscape* Land = FindLand(Error);
    if (!Land) return Error;
    if (Layers.Num() != PhysMaterials.Num()) return TEXT("Layers and physical materials differ in number");
    ULandscapeInfo* Info = Land->GetLandscapeInfo();
    TArray<ULandscapeLayerInfoObject*> Infos;
    TArray<TArray<uint8>> Data;
    for (int32 I = 0; I < Layers.Num(); ++I)
    {
        const FName Name(*Layers[I]);
        const FString File = TEXT("LI_HC_") + Layers[I];
        auto* LayerInfo = Cast<ULandscapeLayerInfoObject>(StaticLoadObject(ULandscapeLayerInfoObject::StaticClass(), nullptr, *(AssetPath / File + TEXT(".") + File), nullptr, LOAD_NoWarn | LOAD_Quiet));
        if (!LayerInfo) LayerInfo = UE::Landscape::CreateTargetLayerInfo(Name, AssetPath, File);
        if (!LayerInfo) return TEXT("Could not create ") + File;
        auto* Phys = LoadObject<UPhysicalMaterial>(nullptr, *PhysMaterials[I]);
        if (!Phys) return TEXT("Missing physical material ") + PhysMaterials[I];
        LayerInfo->Modify();
        LayerInfo->SetLayerName(Name, false);
        LayerInfo->SetPhysicalMaterial(Phys, false);
        LayerInfo->MarkPackageDirty();
        if (Land->HasTargetLayer(Name)) Land->UpdateTargetLayer(Name, FLandscapeTargetLayerSettings(LayerInfo), true);
        else Land->AddTargetLayer(Name, FLandscapeTargetLayerSettings(LayerInfo), true);
        TArray<uint8> Bytes;
        if (!FFileHelper::LoadFileToArray(Bytes, *(Directory / Layers[I] + TEXT(".raw"))) || Bytes.Num() != 2017 * 2017)
            return TEXT("Expected a 2017 x 2017 uint8 file for ") + Layers[I];
        Infos.Add(LayerInfo);
        Data.Add(MoveTemp(Bytes));
    }
    Info->UpdateLayerInfoMap(Land);
    Land->Modify();
    const ULandscapeEditLayerBase* Base = Land->GetEditLayerConst(0);
    if (!Base) return TEXT("Missing base edit layer");
    {
        FScopedSetLandscapeEditingLayer Scope(Land, Base->GetGuid(), [Land] { Land->RequestLayersContentUpdateForceAll(); });
        FLandscapeEditDataInterface Edit(Info, Base->GetGuid());
        for (int32 I = 0; I < Infos.Num(); ++I)
            Edit.SetAlphaData(Infos[I], 0, 0, 2016, 2016, Data[I].GetData(), 2017, ELandscapeLayerPaintingRestriction::None);
        Edit.Flush();
    }
    Land->ForceLayersFullUpdate();
    for (const auto& Pair : Info->XYtoComponentMap) Pair.Value->MarkPackageDirty();
    Land->MarkPackageDirty();
    return FString::Printf(TEXT("OK %d layers"), Infos.Num());
}

FString UHCGroundLib::LayerReport()
{
    FString Error;
    ALandscape* Land = FindLand(Error);
    if (!Land) return Error;
    FString Out;
    for (const auto& Pair : Land->GetLandscapeInfo()->XYtoComponentMap)
    {
        Out += FString::Printf(TEXT("%d,%d:"), Pair.Key.X, Pair.Key.Y);
        bool First = true;
        for (const FWeightmapLayerAllocationInfo& Alloc : Pair.Value->GetWeightmapLayerAllocations(false))
        {
            if (!Alloc.LayerInfo) continue;
            Out += (First ? TEXT("") : TEXT("+")) + Alloc.LayerInfo->GetLayerName().ToString();
            First = false;
        }
        Out += TEXT(";");
    }
    return Out;
}

TArray<FString> UHCGroundLib::SurfaceAt(const TArray<FVector>& Points, bool bSimple)
{
    TArray<ALandscapeProxy*> Proxies;
    for (TActorIterator<ALandscapeProxy> It(GEditor->GetEditorWorldContext().World()); It; ++It) Proxies.Add(*It);
    TArray<FString> Out;
    for (const FVector& Point : Points)
    {
        UPhysicalMaterial* Found = nullptr;
        for (ALandscapeProxy* Proxy : Proxies)
            if ((Found = Proxy->GetPhysicalMaterialAtLocation(Point, bSimple ? EHeightfieldSource::Simple : EHeightfieldSource::Complex)) != nullptr) break;
        Out.Add(GetNameSafe(Found));
    }
    return Out;
}

FString UHCGroundLib::BuildPhysicalMaterials()
{
    UWorld* World = GEditor->GetEditorWorldContext().World();
    int32 Built = 0, Left = 0, NoProxy = 0, NoWeights = 0, Rounds = 0;
    // The first pass asks the landscape to keep its weightmaps resident; they have to be streamed in before a component
    // accepts its new state. An editor does this over a few ticks.
    for (; Rounds < 40; ++Rounds)
    {
        Built = Left = NoProxy = NoWeights = 0;
        for (TActorIterator<ALandscapeProxy> It(World); It; ++It)
        {
            for (ULandscapeComponent* Component : It->LandscapeComponents)
            {
                if (!Component) continue;
                if (!Component->SceneProxy) ++NoProxy;
                for (UTexture2D* Weightmap : Component->GetWeightmapTextures())
                {
                    if (!Weightmap) continue;
                    FTextureCompilingManager::Get().FinishCompilation({ Weightmap });
                    Weightmap->WaitForStreaming();
                    if (!Weightmap->bForceMiplevelsToBeResident || Weightmap->IsDefaultTexture() || Weightmap->HasPendingInitOrStreaming() || !Weightmap->IsFullyStreamedIn()) ++NoWeights;
                }
            }
            if (It->BuildPhysicalMaterial()) { ++Built; It->MarkPackageDirty(); }
            if (It->GetOudatedPhysicalMaterialComponentsCount() > 0) ++Left;
        }
        if (Left == 0) break;
        World->SendAllEndOfFrameUpdates();
        IStreamingManager::Get().Tick(.05f, true);
        IStreamingManager::Get().BlockTillAllRequestsFinished();
        FlushRenderingCommands();
        FPlatformProcess::Sleep(.05f);
    }
    return FString::Printf(TEXT("still outdated %d after %d rounds (no scene proxy %d, weightmaps not ready %d)"), Left, Rounds + 1, NoProxy, NoWeights);
}

FString UHCGroundLib::LandscapeOutdated()
{
    UWorld* World = GEditor->GetEditorWorldContext().World();
    int32 Phys = 0, Grass = 0, Nanite = 0, Dirty = 0, All = 0;
    for (TActorIterator<ALandscapeProxy> It(World); It; ++It)
    {
        ++All;
        if (It->GetOudatedPhysicalMaterialComponentsCount() > 0) ++Phys;
        if (It->GetOutdatedGrassMapCount() > 0) ++Grass;
        if (!It->IsNaniteMeshUpToDate()) ++Nanite;
        if (It->GetPackage()->IsDirty()) ++Dirty;
    }
    return FString::Printf(TEXT("proxies %d, physical materials %d, grass maps %d, nanite %d, unsaved %d"), All, Phys, Grass, Nanite, Dirty);
}

// The engine keeps its debug messages private; an explicit instantiation may name private members.
template <typename Tag, typename Tag::Type Member> struct THCPrivate { friend typename Tag::Type HCGet(Tag) { return Member; } };
struct FHCKeyed { using Type = TMap<int32, FScreenMessageString> UEngine::*; friend Type HCGet(FHCKeyed); };
struct FHCPriority { using Type = TArray<FScreenMessageString> UEngine::*; friend Type HCGet(FHCPriority); };
template struct THCPrivate<FHCKeyed, &UEngine::ScreenMessages>;
template struct THCPrivate<FHCPriority, &UEngine::PriorityScreenMessages>;

TArray<FString> UHCGroundLib::ScreenWarnings()
{
    TArray<FString> Out;
    if (GEngine)
    {
        for (const auto& Pair : GEngine->*HCGet(FHCKeyed())) Out.Add(Pair.Value.ScreenMessage);
        for (const FScreenMessageString& Message : GEngine->*HCGet(FHCPriority())) Out.Add(Message.ScreenMessage);
        GEngine->ClearOnScreenDebugMessages();   // nothing draws them here, so a message that stopped firing would stay
    }
    TMultiMap<FCoreDelegates::EOnScreenMessageSeverity, FText> Extra;
    FCoreDelegates::OnGetOnScreenMessages.Broadcast(Extra);
    for (const auto& Pair : Extra) Out.Add(Pair.Value.ToString());
    return Out;
}
