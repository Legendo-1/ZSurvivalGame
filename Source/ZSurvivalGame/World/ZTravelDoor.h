// Copyright Epic Games, Inc. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/ZInteractable.h"
#include "ZTravelDoor.generated.h"

class APlayerController;
class UArrowComponent;
class UBoxComponent;

/**
 *  A way into another level, e.g. the great door between the cloister of the Highland Citadel and the throne hall
 *  Using it fades the screen out and opens the other level, where everyone arrives at the Player Start with the Arrival Tag. What players carry
 *  comes along through their save (see SAVING.md). The whole party travels, so in co-op only the host can use it (see MULTIPLAYER.md)
 *  The door you see is its own mesh: put this actor right in front of it, on the players' side, with the arrow pointing at them
 *  (the interaction range and the line of sight are measured to the actor's location)
 */
UCLASS()
class AZTravelDoor : public AActor, public IZInteractable
{
	GENERATED_BODY()

protected:

	UPROPERTY(VisibleAnywhere, Category = "Components")
	TObjectPtr<USceneComponent> Root;

	/** Found by the players' interaction trace (blocks only the Interaction channel) */
	UPROPERTY(VisibleAnywhere, Category = "Components")
	TObjectPtr<UBoxComponent> InteractionBox;

#if WITH_EDITORONLY_DATA
	/** Editor only: points to where the players stand */
	UPROPERTY()
	TObjectPtr<UArrowComponent> PlayerSideArrow;
#endif

public:

	AZTravelDoor();

	const TSoftObjectPtr<UWorld>& GetDestinationLevel() const { return DestinationLevel; }
	FName GetArrivalTag() const { return ArrivalTag; }

	/** The address that opens a level at one of its Player Starts, e.g. /Game/Maps/Hub_ThroneHall?NoSeamlessTravel#Cloister */
	static FString MakeTravelURL(const FString& LevelPackage, FName ArrivalTag);

	/** Fades the screen in for a player who came through a travel door (does nothing after any other start of a level) */
	static void FadeInOnArrival(const APlayerController& Player);

	/** IZInteractable */
	virtual bool CanInteract_Implementation(APawn* Interactor) const override;
	virtual FText GetInteractionText_Implementation(APawn* Interactor) const override;
	virtual void Interact_Implementation(APawn* Interactor) override;

protected:

	/** The level it leads to */
	UPROPERTY(EditAnywhere, Category = "Travel")
	TSoftObjectPtr<UWorld> DestinationLevel;

	/** Where players arrive there: the Player Start with this Player Start Tag (empty: any Player Start) */
	UPROPERTY(EditAnywhere, Category = "Travel")
	FName ArrivalTag;

	/** What using it does, e.g. "Enter the Throne Hall" */
	UPROPERTY(EditAnywhere, Category = "Travel")
	FText TravelText;

	/** Seconds the screen takes to go black before the other level opens */
	UPROPERTY(EditAnywhere, Category = "Travel", meta = (ClampMin = "0", Units = "s"))
	float FadeOutTime = 0.6f;

private:

	/** True on the host's machine, for the host's own character: a level is the whole party's */
	bool IsHost(const APawn* Pawn) const;

	/** Server, once the screen is black */
	void Travel();

	/** Server: fades every player's screen out, or back in if the other level couldn't be opened */
	void FadePlayers(bool bOut) const;

	FTimerHandle TravelTimer;

	bool bTravelling = false;
};
