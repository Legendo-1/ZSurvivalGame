// Copyright Epic Games, Inc. All Rights Reserved.

#include "World/ZTravelDoor.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/ArrowComponent.h"
#include "Components/BoxComponent.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Misc/PackageName.h"
#include "TimerManager.h"
#include "ZSurvivalGame.h"
#include "ZSurvivalGameTypes.h"

#define LOCTEXT_NAMESPACE "ZTravelDoor"

namespace
{
	// how long the screen takes to come back in the other level: covers the first moments, while its light and textures settle
	constexpr float FadeInTime = 1.5f;
}

AZTravelDoor::AZTravelDoor()
{
	PrimaryActorTick.bCanEverTick = false;

	// nothing about it changes while playing: replicated so the interaction can name it
	bReplicates = true;
	SetReplicateMovement(false);
	NetDormancy = DORM_Initial;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	InteractionBox = CreateDefaultSubobject<UBoxComponent>(TEXT("InteractionBox"));
	InteractionBox->SetupAttachment(Root);
	InteractionBox->InitBoxExtent(FVector(20.f, 110.f, 130.f));
	InteractionBox->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	InteractionBox->SetCollisionObjectType(ECC_WorldDynamic);
	InteractionBox->SetCollisionResponseToAllChannels(ECR_Ignore);
	InteractionBox->SetCollisionResponseToChannel(ZTraceChannel_Interaction, ECR_Block);
	InteractionBox->SetCanEverAffectNavigation(false);

#if WITH_EDITORONLY_DATA
	PlayerSideArrow = CreateEditorOnlyDefaultSubobject<UArrowComponent>(TEXT("PlayerSideArrow"));
	if (PlayerSideArrow)
	{
		PlayerSideArrow->SetupAttachment(Root);
		PlayerSideArrow->ArrowColor = FColor::Cyan;
		PlayerSideArrow->ArrowSize = 2.f;
	}
#endif

	TravelText = LOCTEXT("Enter", "Enter");
}

FString AZTravelDoor::MakeTravelURL(const FString& LevelPackage, FName ArrivalTag)
{
	// Playing in the editor renames the open level (UEDPIE_0_...), and the doors that lead to it with it.
	// NoSeamlessTravel: one level at a time in memory. It also has to stand between the level and the #tag: ServerTravel takes
	// everything before the first ? for the level's name, and a # isn't allowed in one
	FString URL = UWorld::RemovePIEPrefix(LevelPackage) + TEXT("?NoSeamlessTravel");
	if (!ArrivalTag.IsNone())
	{
		URL += TEXT("#") + ArrivalTag.ToString();
	}

	return URL;
}

void AZTravelDoor::FadeInOnArrival(const APlayerController& Player)
{
	// only travel doors open a level at a tag
	const UWorld* World = Player.GetWorld();
	if (World && !World->URL.Portal.IsEmpty() && Player.IsLocalController() && Player.PlayerCameraManager)
	{
		Player.PlayerCameraManager->StartCameraFade(1.f, 0.f, FadeInTime, FLinearColor::Black);
	}
}

bool AZTravelDoor::IsHost(const APawn* Pawn) const
{
	const APlayerController* Player = Pawn ? Pawn->GetController<APlayerController>() : nullptr;
	return HasAuthority() && Player && Player->IsLocalController();
}

bool AZTravelDoor::CanInteract_Implementation(APawn* Interactor) const
{
	// the prompt also shows to players who joined ("only the host ...")
	return Interactor && !bTravelling && !DestinationLevel.IsNull();
}

FText AZTravelDoor::GetInteractionText_Implementation(APawn* Interactor) const
{
	return IsHost(Interactor) ? TravelText : LOCTEXT("HostOnly", "Only the host can open this door");
}

void AZTravelDoor::Interact_Implementation(APawn* Interactor)
{
	if (bTravelling || !IsHost(Interactor))
	{
		return;
	}

	const FString LevelPackage = UWorld::RemovePIEPrefix(DestinationLevel.GetLongPackageName());
	if (!FPackageName::DoesPackageExist(LevelPackage))
	{
		UE_LOG(LogZSurvivalGame, Warning, TEXT("Travel door '%s': its level '%s' doesn't exist"), *GetName(), *LevelPackage);
		return;
	}

	bTravelling = true;
	FadePlayers(true);
	GetWorldTimerManager().SetTimer(TravelTimer, this, &AZTravelDoor::Travel, FMath::Max(FadeOutTime, 0.01f), false);
}

void AZTravelDoor::Travel()
{
	const FString URL = MakeTravelURL(DestinationLevel.GetLongPackageName(), ArrivalTag);
	UE_LOG(LogZSurvivalGame, Log, TEXT("Travel door '%s' opens %s"), *GetName(), *URL);

	// relative: a game that friends can join stays one (?listen)
	if (!GetWorld()->ServerTravel(URL))
	{
		bTravelling = false;
		FadePlayers(false);
	}
}

void AZTravelDoor::FadePlayers(bool bOut) const
{
	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
	{
		if (APlayerController* Player = It->Get())
		{
			Player->ClientSetCameraFade(true, FColor::Black, bOut ? FVector2D(0.f, 1.f) : FVector2D(1.f, 0.f), FadeOutTime, false, bOut);
		}
	}
}

#undef LOCTEXT_NAMESPACE
