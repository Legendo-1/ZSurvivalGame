#include "HCStep3Lib.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "EdGraphSchema_K2.h"
#include "Editor.h"
#include "Engine/StaticMesh.h"
#include "StructUtils/UserDefinedStruct.h"
#include "EngineUtils.h"
#include "Kismet2/StructureEditorUtils.h"
#include "UserDefinedStructure/UserDefinedStructEditorData.h"
#include "Landscape.h"
#include "LandscapeInfo.h"
#include "LandscapeLayerInfoObject.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "PCGComponent.h"
#include "WorldPartition/HLOD/HLODLayer.h"
#include "WorldPartition/WorldPartition.h"
#include "WorldPartition/RuntimeHashSet/RuntimePartition.h"
#include "WorldPartition/RuntimeHashSet/RuntimePartitionLHGrid.h"
#include "WorldPartition/RuntimeHashSet/WorldPartitionRuntimeHashSet.h"

FString UHCStep3Lib::MakePatch(const FString& Directory, const TArray<FString>& Layers, const FString& InfoPath, int32 FirstX, int32 FirstY, int32 Num, UMaterialInterface* Material)
{
    UWorld* World = GEditor->GetEditorWorldContext().World();
    if (TActorIterator<ALandscape>(World)) return TEXT("The map already has a landscape");
    constexpr int32 Quads = 126, Full = 2017;
    if (FirstX < 0 || FirstY < 0 || Num < 1 || (FirstX + Num) * Quads >= Full || (FirstY + Num) * Quads >= Full) return TEXT("Patch outside the biome");
    const int32 Size = Num * Quads + 1, X0 = FirstX * Quads, Y0 = FirstY * Quads;
    TArray<uint8> Raw;
    if (!FFileHelper::LoadFileToArray(Raw, *(Directory / TEXT("land.r16"))) || Raw.Num() != Full * Full * 2) return TEXT("Missing land.r16");
    const uint16* All = reinterpret_cast<const uint16*>(Raw.GetData());
    TArray<uint16> Heights;
    Heights.Reserve(Size * Size);
    for (int32 Y = 0; Y < Size; ++Y) Heights.Append(All + (Y0 + Y) * Full + X0, Size);
    TArray<FLandscapeImportLayerInfo> Import;
    for (const FString& Layer : Layers)
    {
        TArray<uint8> W;
        if (!FFileHelper::LoadFileToArray(W, *(Directory / TEXT("weights") / Layer + TEXT(".raw"))) || W.Num() != Full * Full) return TEXT("Missing weights of ") + Layer;
        FLandscapeImportLayerInfo& Info = Import.AddDefaulted_GetRef();
        Info.LayerName = FName(*Layer);
        const FString File = TEXT("LI_HC_") + Layer;
        Info.LayerInfo = LoadObject<ULandscapeLayerInfoObject>(nullptr, *(InfoPath / File + TEXT(".") + File));
        if (!Info.LayerInfo) return TEXT("Missing ") + File;
        Info.LayerData.Reserve(Size * Size);
        for (int32 Y = 0; Y < Size; ++Y) Info.LayerData.Append(W.GetData() + (Y0 + Y) * Full + X0, Size);
    }
    TMap<FGuid, TArray<uint16>> HeightMap;
    HeightMap.Add(FGuid(), MoveTemp(Heights));
    TMap<FGuid, TArray<FLandscapeImportLayerInfo>> LayerMap;
    LayerMap.Add(FGuid(), Import);
    const double Step = 200000.0 / 2016;
    auto* Land = World->SpawnActor<ALandscape>(FVector(-100000 + X0 * Step, -100000 + Y0 * Step, 55000), FRotator::ZeroRotator);
    Land->SetActorLabel(TEXT("AssetTest Landscape"));
    Land->SetActorScale3D(FVector(Step, Step, 214.84375));
    Land->LandscapeMaterial = Material;
    Land->Import(FGuid::NewGuid(), 0, 0, Size - 1, Size - 1, 2, 63, HeightMap, *Directory, LayerMap, ELandscapeImportAlphamapType::Additive, TArrayView<const FLandscapeLayer>());
    for (const FLandscapeImportLayerInfo& Info : Import)
        if (!Land->HasTargetLayer(Info.LayerName)) Land->AddTargetLayer(Info.LayerName, FLandscapeTargetLayerSettings(Info.LayerInfo), true);
    Land->GetLandscapeInfo()->UpdateLayerInfoMap(Land);
    Land->ForceLayersFullUpdate();
    return FString::Printf(TEXT("OK %d components"), Land->LandscapeComponents.Num());
}

static TArray<FRuntimePartitionDesc>* Partitions(UObject*& Hash)
{
    UWorldPartition* WP = GEditor->GetEditorWorldContext().World()->GetWorldPartition();
    Hash = WP ? static_cast<UObject*>(WP->RuntimeHash) : nullptr;
    auto* Prop = Hash ? FindFProperty<FArrayProperty>(Hash->GetClass(), TEXT("RuntimePartitions")) : nullptr;
    return Prop ? Prop->ContainerPtrToValuePtr<TArray<FRuntimePartitionDesc>>(Hash) : nullptr;
}

static void SetGrid(URuntimePartition* Grid, int32 Cell, int32 Range)
{
    Grid->Modify();
    if (auto* Size = FindFProperty<FUInt32Property>(Grid->GetClass(), TEXT("CellSize"))) Size->SetPropertyValue_InContainer(Grid, Cell);
    if (auto* Load = FindFProperty<FIntProperty>(Grid->GetClass(), TEXT("LoadingRange"))) Load->SetPropertyValue_InContainer(Grid, Range);
}

FString UHCStep3Lib::ConfigureGrids(int32 MainCell, int32 MainRange, const FString& WideName, int32 WideCell, int32 WideRange)
{
    UObject* Hash = nullptr;
    TArray<FRuntimePartitionDesc>* Grids = Partitions(Hash);
    if (!Grids || Grids->IsEmpty()) return TEXT("No runtime hash set on this map");
    Hash->Modify();
    UWorldPartition* WP = GEditor->GetEditorWorldContext().World()->GetWorldPartition();
    if (!WP->IsStreamingEnabled()) WP->SetEnableStreaming(true);
    SetGrid((*Grids)[0].MainLayer, MainCell, MainRange);
    FRuntimePartitionDesc* Wide = Grids->FindByPredicate([&](const FRuntimePartitionDesc& D) { return D.Name == FName(*WideName); });
    if (!Wide)
    {
        Wide = &Grids->AddDefaulted_GetRef();
        Wide->Name = FName(*WideName);
        Wide->Class = URuntimePartitionLHGrid::StaticClass();
        Wide->MainLayer = NewObject<URuntimePartitionLHGrid>(Hash, NAME_None, RF_Transactional);
        if (auto* Prop = FindFProperty<FNameProperty>(Wide->MainLayer->GetClass(), TEXT("Name"))) Prop->SetPropertyValue_InContainer(Wide->MainLayer, FName(*WideName));
    }
    SetGrid(Wide->MainLayer, WideCell, WideRange);
    // Flat cells like the main grid: by default a new grid also splits by height.
    auto* Flat = FindFProperty<FBoolProperty>(Wide->MainLayer->GetClass(), TEXT("bIs2D"));
    auto* MainFlat = FindFProperty<FBoolProperty>((*Grids)[0].MainLayer->GetClass(), TEXT("bIs2D"));
    if (Flat && MainFlat) Flat->SetPropertyValue_InContainer(Wide->MainLayer, MainFlat->GetPropertyValue_InContainer((*Grids)[0].MainLayer));
    WP->MarkPackageDirty();
    GEditor->GetEditorWorldContext().World()->MarkPackageDirty();
    return GridReport();
}

int32 UHCStep3Lib::PCGBusy()
{
    int32 Busy = 0;
    for (TActorIterator<AActor> It(GEditor->GetEditorWorldContext().World()); It; ++It)
        It->ForEachComponent<UPCGComponent>(false, [&Busy](const UPCGComponent* C) { Busy += C->IsGenerating() || C->IsCleaningUp() || C->IsRefreshInProgress(); });
    return Busy;
}

FString UHCStep3Lib::ConfigureHLOD(const FString& GridName, UHLODLayer* Layer, int32 Cell, int32 Range)
{
    UObject* Hash = nullptr;
    TArray<FRuntimePartitionDesc>* Grids = Partitions(Hash);
    if (!Grids || !Layer) return TEXT("No runtime hash set or no layer");
    FRuntimePartitionDesc* Grid = Grids->FindByPredicate([&](const FRuntimePartitionDesc& D) { return D.Name == FName(*GridName); });
    if (!Grid || !Grid->MainLayer) return TEXT("No grid ") + GridName;
    Hash->Modify();
    UWorldPartition* WP = GEditor->GetEditorWorldContext().World()->GetWorldPartition();
    WP->Modify();
    WP->SetDefaultHLODLayer(nullptr);
    for (FRuntimePartitionDesc& D : *Grids) D.HLODSetups.Empty();
    FRuntimePartitionHLODSetup& Setup = Grid->HLODSetups.AddDefaulted_GetRef();
    Setup.Name = FName(*(GridName + TEXT("_HLOD")));
    Setup.RowDisplayName = Setup.Name;
    Setup.HLODLayers = { Layer };
    Setup.PartitionLayer = Grid->MainLayer->CreateHLODRuntimePartition(0);
    if (auto* Prop = FindFProperty<FNameProperty>(Setup.PartitionLayer->GetClass(), TEXT("Name"))) Prop->SetPropertyValue_InContainer(Setup.PartitionLayer, Setup.Name);
    SetGrid(Setup.PartitionLayer, Cell, Range);
    WP->MarkPackageDirty();
    GEditor->GetEditorWorldContext().World()->MarkPackageDirty();
    return GridReport();
}

FString UHCStep3Lib::GridReport()
{
    UObject* Hash = nullptr;
    TArray<FRuntimePartitionDesc>* Grids = Partitions(Hash);
    if (!Grids) return TEXT("none");
    FString Out = FString::Printf(TEXT("streaming %d"), GEditor->GetEditorWorldContext().World()->GetWorldPartition()->IsStreamingEnabled());
    for (const FRuntimePartitionDesc& D : *Grids)
    {
        if (!D.MainLayer) continue;
        auto* Size = FindFProperty<FUInt32Property>(D.MainLayer->GetClass(), TEXT("CellSize"));
        auto* Load = FindFProperty<FIntProperty>(D.MainLayer->GetClass(), TEXT("LoadingRange"));
        Out += FString::Printf(TEXT("; %s (%s) cell %d m, range %d m"), *D.Name.ToString(), *D.MainLayer->GetClass()->GetName(),
            Size ? Size->GetPropertyValue_InContainer(D.MainLayer) / 100 : 0, Load ? Load->GetPropertyValue_InContainer(D.MainLayer) / 100 : 0);
        for (const FRuntimePartitionHLODSetup& H : D.HLODSetups)
            Out += FString::Printf(TEXT(" + HLOD %s [%s] cell %d m, range %d m"), *H.Name.ToString(), H.HLODLayers.Num() && H.HLODLayers[0] ? *H.HLODLayers[0]->GetName() : TEXT("no layer"),
                Size && H.PartitionLayer ? Size->GetPropertyValue_InContainer(H.PartitionLayer) / 100 : 0, Load && H.PartitionLayer ? Load->GetPropertyValue_InContainer(H.PartitionLayer) / 100 : 0);
    }
    const UHLODLayer* Default = GEditor->GetEditorWorldContext().World()->GetWorldPartition()->GetDefaultHLODLayer();
    return Out + TEXT("; default HLOD layer ") + (Default ? Default->GetName() : TEXT("none"));
}

UUserDefinedStruct* UHCStep3Lib::MakeRowStruct(const FString& PackagePath, const TArray<FString>& Fields)
{
    const FString Name = FPackageName::GetShortName(PackagePath);
    if (auto* Old = LoadObject<UUserDefinedStruct>(nullptr, *(PackagePath + TEXT(".") + Name), nullptr, LOAD_NoWarn | LOAD_Quiet)) return Old;
    UPackage* Package = CreatePackage(*PackagePath);
    UUserDefinedStruct* Struct = FStructureEditorUtils::CreateUserDefinedStruct(Package, FName(*Name), RF_Public | RF_Standalone | RF_Transactional);
    if (!Struct) return nullptr;
    const FGuid First = FStructureEditorUtils::GetVarDesc(Struct)[0].VarGuid;   // a new struct starts with one placeholder
    for (const FString& Field : Fields)
    {
        FString Label, Kind;
        if (!Field.Split(TEXT(":"), &Label, &Kind)) return nullptr;
        FEdGraphPinType Type;
        if (Kind == TEXT("mesh")) { Type.PinCategory = UEdGraphSchema_K2::PC_SoftObject; Type.PinSubCategoryObject = UStaticMesh::StaticClass(); }
        else if (Kind == TEXT("material")) { Type.PinCategory = UEdGraphSchema_K2::PC_SoftObject; Type.PinSubCategoryObject = UMaterialInterface::StaticClass(); }
        else if (Kind == TEXT("name")) Type.PinCategory = UEdGraphSchema_K2::PC_Name;
        else if (Kind == TEXT("int")) Type.PinCategory = UEdGraphSchema_K2::PC_Int;
        else if (Kind == TEXT("bool")) Type.PinCategory = UEdGraphSchema_K2::PC_Boolean;
        else { Type.PinCategory = UEdGraphSchema_K2::PC_Real; Type.PinSubCategory = UEdGraphSchema_K2::PC_Double; }
        if (!FStructureEditorUtils::AddVariable(Struct, Type)) return nullptr;
        FStructureEditorUtils::RenameVariable(Struct, FStructureEditorUtils::GetVarDesc(Struct).Last().VarGuid, Label);
    }
    FStructureEditorUtils::RemoveVariable(Struct, First);
    FAssetRegistryModule::AssetCreated(Struct);
    Package->MarkPackageDirty();
    return Struct;
}
