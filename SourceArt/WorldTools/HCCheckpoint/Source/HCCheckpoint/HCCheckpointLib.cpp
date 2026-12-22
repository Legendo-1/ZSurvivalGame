#include "HCCheckpointLib.h"
#include "Editor.h"
#include "EngineUtils.h"
#include "ImageUtils.h"
#include "ImageCore.h"
#include "Landscape.h"
#include "LandscapeInfo.h"
#include "LandscapeComponent.h"
#include "LandscapeDataAccess.h"
#include "LandscapeSubsystem.h"
#include "WorldPartition/WorldPartition.h"
#include "WorldPartition/RuntimeHashSet/WorldPartitionRuntimeHashSet.h"
#include "WorldPartition/RuntimeHashSet/RuntimePartition.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Components/StaticMeshComponent.h"
#include "StaticMeshResources.h"
#include "Misc/FileHelper.h"
#include "Modules/ModuleManager.h"

IMPLEMENT_MODULE(FDefaultModuleImpl, HCCheckpoint)

static UObject* MainGrid(UWorldPartition* WP)
{
    UObject* Hash = WP->RuntimeHash;
    auto* Prop = FindFProperty<FArrayProperty>(Hash->GetClass(), TEXT("RuntimePartitions"));
    if (!Prop) return nullptr;
    FScriptArrayHelper Array(Prop, Prop->ContainerPtrToValuePtr<void>(Hash));
    return Array.Num() == 1 ? reinterpret_cast<FRuntimePartitionDesc*>(Array.GetRawPtr(0))->MainLayer.Get() : nullptr;
}

FString UHCCheckpointLib::MakeTerrain(const FString& Source)
{
    UWorld* World = GEditor->GetEditorWorldContext().World();
    auto* WP = World->GetWorldPartition();
    if (!WP || TActorIterator<ALandscape>(World)) return TEXT("Expected empty partitioned map");
    UObject* Grid = MainGrid(WP);
    if (!Grid) return TEXT("Missing main runtime grid");
    WP->SetEnableStreaming(true);
    FindFProperty<FUInt32Property>(Grid->GetClass(), TEXT("CellSize"))->SetPropertyValue_InContainer(Grid, 12800);
    FindFProperty<FIntProperty>(Grid->GetClass(), TEXT("LoadingRange"))->SetPropertyValue_InContainer(Grid, 25600);
    World->MarkPackageDirty();
    FImage Image;
    if (!FImageUtils::LoadImage(*Source, Image) || Image.SizeX != 2017 || Image.SizeY != 2017 || Image.Format != ERawImageFormat::G16)
        return TEXT("Expected a 2017-square G16 PNG");
    TMap<FGuid, TArray<uint16>> Heights;
    Heights.Add(FGuid()).Append(Image.AsG16().GetData(), 2017 * 2017);
    TMap<FGuid, TArray<FLandscapeImportLayerInfo>> Layers;
    Layers.Add(FGuid());
    auto* Land = World->SpawnActor<ALandscape>(FVector(-100000,-100000,55000), FRotator::ZeroRotator);
    Land->SetActorLabel(TEXT("Highland Citadel Landscape"));
    Land->SetActorScale3D(FVector(200000.0/2016,200000.0/2016,214.84375));
    Land->Import(FGuid::NewGuid(),0,0,2016,2016,2,63,Heights,*Source,Layers,ELandscapeImportAlphamapType::Additive,TArrayView<const FLandscapeLayer>());
    Land->GetLandscapeInfo()->UpdateLayerInfoMap(Land);
    Land->ForceLayersFullUpdate();
    World->GetSubsystem<ULandscapeSubsystem>()->ChangeGridSize(Land->GetLandscapeInfo(),1);
    Land->ForceLayersFullUpdate();
    return TEXT("OK");
}

FString UHCCheckpointLib::ReadGeometry(const FString& Directory)
{
    UWorld* World = GEditor->GetEditorWorldContext().World();
    auto* WP = World->GetWorldPartition();
    if (!WP || !WP->IsStreamingEnabled()) return TEXT("Streaming disabled");
    auto* Grid = MainGrid(WP);
    if (!Grid || FindFProperty<FUInt32Property>(Grid->GetClass(), TEXT("CellSize"))->GetPropertyValue_InContainer(Grid) != 12800 ||
        FindFProperty<FIntProperty>(Grid->GetClass(), TEXT("LoadingRange"))->GetPropertyValue_InContainer(Grid) != 25600)
        return TEXT("Runtime grid mismatch");
    TActorIterator<ALandscape> Lands(World);
    if (!Lands) return TEXT("Missing landscape");
    auto* Info = Lands->GetLandscapeInfo();
    if (Info->XYtoComponentMap.Num() != 256) return FString::Printf(TEXT("Loaded %d components"), Info->XYtoComponentMap.Num());
    TArray<uint16> Heights;
    Heights.SetNumUninitialized(2017*2017);
    for (const auto& Pair : Info->XYtoComponentMap)
    {
        auto* Comp = Pair.Value;
        const FIntPoint Base = Comp->GetSectionBase();
        if (Comp->NumSubsections != 2 || Comp->SubsectionSizeQuads != 63 || Base != Pair.Key*126 ||
            Base.GetMin() < 0 || Base.GetMax() > 1890) return TEXT("Component layout mismatch");
        FLandscapeComponentDataInterface Data(Comp,0,false);
        for (int Y=0; Y<=126; ++Y) for (int X=0; X<=126; ++X)
        {
            int I=Base.X+X, J=Base.Y+Y;
            uint16 H=Data.GetHeight(X,Y);
            const FVector Expected(-100000.0+I*200000.0/2016,-100000.0+J*200000.0/2016,H*110000.0/65536);
            if (!Expected.Equals(Data.GetWorldVertex(X,Y),0.05)) return TEXT("World-space transform mismatch");
            Heights[J*2017+I]=H;
        }
    }
    if (!FFileHelper::SaveArrayToFile(MakeArrayView(reinterpret_cast<const uint8*>(Heights.GetData()),Heights.Num()*2),*(Directory/TEXT("land.r16")))) return TEXT("Height dump failed");
    for (TActorIterator<AStaticMeshActor> It(World);It;++It)
    {
        auto* Comp=It->GetStaticMeshComponent();
        if (!Comp->GetStaticMesh() || Comp->GetStaticMesh()->GetName()!=TEXT("SM_HC_VistaSkirt")) continue;
        auto& LOD=Comp->GetStaticMesh()->GetRenderData()->LODResources[0];
        if (LOD.GetNumTriangles()!=55692) return FString::Printf(TEXT("Skirt LOD0 triangles: %u"),LOD.GetNumTriangles());
        auto& Positions=LOD.VertexBuffers.PositionVertexBuffer;
        TArray<FVector> Points;
        for(uint32 I=0; I<Positions.GetNumVertices(); ++I)
            Points.Add(Comp->GetComponentTransform().TransformPosition(FVector(Positions.VertexPosition(I))));
        if (!FFileHelper::SaveArrayToFile(MakeArrayView(reinterpret_cast<const uint8*>(Points.GetData()),Points.Num()*sizeof(FVector)),*(Directory/TEXT("skirt.xyz")))) return TEXT("Skirt dump failed");
        return TEXT("OK");
    }
    return TEXT("Missing skirt");
}


// Gate 2: write a full 2017 x 2017 height grid (raw little-endian uint16, row-major north-up) into the
// existing landscape's base edit layer. Every component must be loaded.
#include "LandscapeEdit.h"
#include "LandscapeEditLayer.h"
FString UHCCheckpointLib::ApplyHeights(const FString& R16Path)
{
    UWorld* World = GEditor->GetEditorWorldContext().World();
    TActorIterator<ALandscape> Lands(World);
    if (!Lands) return TEXT("Missing landscape");
    ALandscape* Land = *Lands;
    ULandscapeInfo* Info = Land->GetLandscapeInfo();
    if (!Info || Info->XYtoComponentMap.Num() != 256) return FString::Printf(TEXT("Loaded %d components"), Info ? Info->XYtoComponentMap.Num() : -1);
    TArray<uint8> Bytes;
    if (!FFileHelper::LoadFileToArray(Bytes, *R16Path) || Bytes.Num() != 2017*2017*2) return TEXT("Expected a 2017 x 2017 r16 file");
    const uint16* Data = reinterpret_cast<const uint16*>(Bytes.GetData());
    Land->Modify();
    if (Land->HasLayersContent())
    {
        const ULandscapeEditLayerBase* Layer = Land->GetEditLayerConst(0);
        if (!Layer) return TEXT("Missing base edit layer");
        const FGuid Guid = Layer->GetGuid();
        {
            FScopedSetLandscapeEditingLayer Scope(Land, Guid, [Land]{ Land->RequestLayersContentUpdateForceAll(); });
            FLandscapeEditDataInterface Edit(Info, Guid);
            Edit.SetHeightData(0, 0, 2016, 2016, Data, 2017, true);
            Edit.Flush();
        }
        Land->ForceLayersFullUpdate();
    }
    else
    {
        FLandscapeEditDataInterface Edit(Info);
        Edit.SetHeightData(0, 0, 2016, 2016, Data, 2017, true);
        Edit.Flush();
    }
    for (const auto& Pair : Info->XYtoComponentMap) Pair.Value->MarkPackageDirty();
    Land->MarkPackageDirty();
    return Land->HasLayersContent() ? TEXT("OK layers") : TEXT("OK");
}
