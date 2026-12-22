#include "HCCheckpointLib.h"
#include "Editor.h"
#include "EngineUtils.h"
#include "ActorFactories/ActorFactory.h"
#include "WaterBodyLakeActor.h"
#include "WaterBodyRiverActor.h"
#include "WaterBodyComponent.h"
#include "WaterSplineComponent.h"
#include "WaterSplineMetadata.h"
#include "WaterZoneActor.h"
#include "WaterSubsystem.h"
#include "GameFramework/Character.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/FileHelper.h"
#include "WorldPartition/WorldPartition.h"
#include "GameFramework/PlayerController.h"
#include "AssetCompilingManager.h"
#include "ShaderCompiler.h"
#include "RenderingThread.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInterface.h"

static UWorld* CheckpointWorld()
{
    auto* World = GEditor->GetEditorWorldContext().World();
    return World && World->GetPackage()->GetName() == TEXT("/Game/Maps/Biome1_HighlandCitadel/L_HC_Phase3A_Test") ? World : nullptr;
}

FString UHCCheckpointLib::SetWater(const FString& Label, bool Lake, const TArray<FVector>& Points, const TArray<FVector2D>& Dimensions)
{
    auto* World = CheckpointWorld();
    if (!World || Points.Num() < 3 || Points.Num() != Dimensions.Num()) return TEXT("Invalid water input");
    AWaterZone* Zone = nullptr;
    for (AWaterZone* Found : TActorRange<AWaterZone>(World)) Zone = Found;
    if (!Zone)
    {
        Zone = World->SpawnActor<AWaterZone>();
        Zone->SetActorLabel(TEXT("Highland Citadel Water Zone"));
        Zone->SetIsSpatiallyLoaded(false);
    }
    Zone->SetZoneExtent(FVector2D(216000,216000));
    Zone->MarkPackageDirty();
    AWaterBody* Body = nullptr;
    for (AWaterBody* Found : TActorRange<AWaterBody>(World)) if (Found->GetActorLabel() == Label) Body = Found;
    UClass* Class = Lake ? AWaterBodyLake::StaticClass() : AWaterBodyRiver::StaticClass();
    if (!Body)
    {
        auto* Factory = GEditor->FindActorFactoryForActorClass(Class);
        if (!Factory) return TEXT("Missing water actor factory");
        FActorSpawnParameters Params;
        Params.CustomPreSpawnInitialization = [](AActor* Actor) {
            auto* Water = CastChecked<AWaterBody>(Actor);
            auto* Comp = Water->GetWaterBodyComponent();
            FindFProperty<FBoolProperty>(Comp->GetClass(), TEXT("bAffectsLandscape"))->SetPropertyValue_InContainer(Comp, false);
        };
        Body = Cast<AWaterBody>(Factory->CreateActor(Class, World->PersistentLevel, FTransform(Points[0]), Params));
    }
    if (!Body || Body->GetClass() != Class) return TEXT("Water spawn failed");
    Body->Modify();
    Body->SetActorLabel(Label);
    Body->SetIsSpatiallyLoaded(false);
    Body->SetActorLocation(Points[0]);
    auto* Comp = Body->GetWaterBodyComponent();
    auto* Spline = Body->GetWaterSpline();
    auto* Metadata = Body->GetWaterSplineMetadata();
    if (Comp->AffectsLandscape()) return TEXT("Water deformation active");
    Comp->SetWaterZoneOverride(Zone);
    // Use the actual spline mesh on narrow channels, including both steep steps of the falls.
    if (!Lake) Comp->SetWaterMeshOverride(GetDefault<UWaterSubsystem>()->DefaultRiverMesh);
    Spline->Modify();
    Metadata->Modify();
    Spline->ClearSplinePoints(false);
    Spline->SetClosedLoop(Lake, false);
    for (int32 I=0; I<Points.Num(); ++I)
    {
        Spline->AddSplinePoint(Points[I], ESplineCoordinateSpace::World, false);
        Spline->SetSplinePointType(I, ESplinePointType::CurveClamped, false);
        Metadata->RiverWidth.Points[I].OutVal = Dimensions[I].X;
        Metadata->Depth.Points[I].OutVal = Dimensions[I].Y;
    }
    Spline->UpdateSpline();
    Spline->K2_SynchronizeAndBroadcastDataChange();
    FOnWaterBodyChangedParams Changes;
    Changes.bShapeOrPositionChanged = true;
    Comp->OnWaterBodyChanged(Changes);
    Body->MarkPackageDirty();
    return TEXT("OK");
}

void UHCCheckpointLib::PrepareWalk()
{
    if (auto* World = CheckpointWorld()) World->GetWorldPartition()->SetEnableStreaming(false);
}

bool UHCCheckpointLib::FitFalls(UStaticMesh* Mesh, UMaterialInterface* Material)
{
    UWorld* World=CheckpointWorld();
    if (!World || !Mesh || !Material) return false;
    for (AWaterBodyRiver* River : TActorRange<AWaterBodyRiver>(World))
    {
        if (River->GetActorLabel()!=TEXT("Weeping Chasm")) continue;
        River->Modify();
        River->GetWaterBodyComponent()->SetWaterBodyStaticMeshEnabled(false);
        auto* Sheet=FindObject<UStaticMeshComponent>(River,TEXT("WeepingChasmSheet"));
        if (!Sheet)
        {
            Sheet=NewObject<UStaticMeshComponent>(River,TEXT("WeepingChasmSheet"),RF_Transactional);
            River->AddInstanceComponent(Sheet);
            Sheet->SetupAttachment(River->GetRootComponent());
            Sheet->SetMobility(EComponentMobility::Static);
            Sheet->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Sheet->SetCanEverAffectNavigation(false);
            Sheet->RegisterComponent();
        }
        Sheet->SetStaticMesh(Mesh);
        Sheet->SetMaterial(0,Material);
        River->MarkPackageDirty();
        return true;
    }
    return false;
}

void UHCCheckpointLib::FinishGroundRendering()
{
    if (GShaderCompilingManager) GShaderCompilingManager->FinishAllCompilation();
    FAssetCompilingManager::Get().FinishAllCompilation();
    if (auto* World=CheckpointWorld()) World->SendAllEndOfFrameUpdates();
    FlushRenderingCommands();
}

FString UHCCheckpointLib::WalkRoute(const TArray<FVector>& Points, const FString& Output)
{
    UWorld* World = GEditor->PlayWorld;
    if (!World || !World->HasBegunPlay() || !World->GetMapName().EndsWith(TEXT("L_HC_Phase3A_Test")) || Points.Num() < 2) return TEXT("No running Highland Citadel play world");
    auto* Class = LoadClass<ACharacter>(nullptr, TEXT("/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter.BP_ThirdPersonCharacter_C"));
    if (!Class) return TEXT("Missing project character");
    FActorSpawnParameters Params;
    Params.ObjectFlags = RF_Transient;
    Params.bCreateActorPackage = false;
    Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto* Pawn = World->SpawnActor<ACharacter>(Class, Points[0] + FVector(0,0,Class->GetDefaultObject<ACharacter>()->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+4), FRotator::ZeroRotator, Params);
    if (!Pawn) return TEXT("Character spawn failed");
    auto* Controller = World->GetFirstPlayerController();
    if (Controller) Controller->Possess(Pawn);
    auto* Move = Pawn->GetCharacterMovement();
    Move->bRunPhysicsWithNoController = true;
    bool bSummit = Output.Contains(TEXT("summit-"));
    Move->SetMovementMode(bSummit ? MOVE_Falling : MOVE_Walking);
    FString Log = FString::Printf(TEXT("%s %s %s capsule %.1f x %.1f cm floor %.2f deg\n"), *World->GetMapName(), *Class->GetName(), *Move->GetClass()->GetName(), Pawn->GetCapsuleComponent()->GetScaledCapsuleRadius(), Pawn->GetCapsuleComponent()->GetScaledCapsuleHalfHeight(), Move->GetWalkableFloorAngle());
    int32 Index = 1;
    int32 Ticks = 0, Falling = 0, Grounded = 0;
    double MinBottomGap=BIG_NUMBER;
    int32 FloorHits=0;
    FCollisionQueryParams Query(SCENE_QUERY_STAT(HCSummitCollision),true,Pawn);
    double Best = BIG_NUMBER;
    int32 NoProgress = 0;
    FVector Location = Pawn->GetActorLocation();
    while (Index < Points.Num() && NoProgress < 150 && Ticks < 100000)
    {
        FVector Delta = Points[Index] - Location;
        Delta.Z = 0;
        double Dist = Delta.Size();
        if (Dist < (Index == Points.Num()-1 ? 8 : 45))
        {
            ++Index;
            Best = BIG_NUMBER;
            NoProgress = 0;
            continue;
        }
        if (Dist < Best - 3) { Best = Dist; NoProgress=0; }
        else ++NoProgress;
        Pawn->AddMovementInput(Delta.GetSafeNormal(), FMath::Clamp(Dist/90.0, 0.15, 1.0), true);
        Move->TickComponent(1.f/60.f, LEVELTICK_All, &Move->PrimaryComponentTick);
        Location = Pawn->GetActorLocation();
        if (bSummit)
        {
            FHitResult Hit;
            const FVector XY(Location.X+.25,Location.Y+.25,0);
            if (World->LineTraceSingleByChannel(Hit,XY+FVector(0,0,160000),XY-FVector(0,0,2000),ECC_Visibility,Query))
            {
                ++FloorHits;
                MinBottomGap=FMath::Min(MinBottomGap,Location.Z-Pawn->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()-Hit.ImpactPoint.Z);
            }
        }
        Falling += Move->IsFalling();
        Grounded += Move->IsMovingOnGround();
        if ((Ticks++ % 30) == 0) Log += FString::Printf(TEXT("%d %d %.2f %.2f %.2f %d\n"), Ticks, Index,Location.X,Location.Y,Location.Z,int(Move->MovementMode));
    }
    FString Result = FString::Printf(TEXT("%s waypoint %d/%d at %.2f %.2f %.2f cm; %d ticks, %d grounded, %d falling"), Index==Points.Num()?TEXT("REACHED"):TEXT("STOPPED"), Index, Points.Num(), Location.X,Location.Y,Location.Z,Ticks,Grounded,Falling);
    if (bSummit) Result+=FString::Printf(TEXT("; %d bed measurements, minimum capsule-bottom gap %.2f cm"),FloorHits,MinBottomGap);
    FFileHelper::SaveStringToFile(Log+Result,*Output);
    if (Controller) Controller->UnPossess();
    World->DestroyActor(Pawn);
    return Result;
}
