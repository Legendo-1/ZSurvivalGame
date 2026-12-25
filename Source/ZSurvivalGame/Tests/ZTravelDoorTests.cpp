// Copyright Epic Games, Inc. All Rights Reserved.

#include "Misc/AutomationTest.h"
#include "Engine/EngineBaseTypes.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "HAL/PlatformTime.h"
#include "Interaction/ZInteractionComponent.h"
#include "Tests/AutomationCommon.h"
#include "World/ZTravelDoor.h"

#if WITH_DEV_AUTOMATION_TESTS

/**
 *  The address a travel door opens (AZTravelDoor::MakeTravelURL), without a world: run with
 *  UnrealEditor-Cmd.exe <project> -ExecCmds="Automation RunTests ZSurvivalGame.Travel.URL; Quit" -unattended -nullrhi
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FZTravelURLTest, "ZSurvivalGame.Travel.URL", EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)

bool FZTravelURLTest::RunTest(const FString& Parameters)
{
	FURL Hosted(nullptr, TEXT("/Game/Maps/Biome1_HighlandCitadel/HighCitadel_Biome1?listen"), TRAVEL_Absolute);

	const FString ToHub = AZTravelDoor::MakeTravelURL(TEXT("/Game/Maps/Hub_ThroneHall"), TEXT("Cloister"));
	const FURL Hub(&Hosted, *ToHub, TRAVEL_Relative);
	TestEqual(TEXT("It opens the level"), Hub.Map, FString(TEXT("/Game/Maps/Hub_ThroneHall")));
	TestEqual(TEXT("At the Player Start with the tag"), Hub.Portal, FString(TEXT("Cloister")));
	TestTrue(TEXT("A game that friends can join stays one"), Hub.HasOption(TEXT("listen")));
	TestTrue(TEXT("The engine takes everything before the first ? for the level's name"), ToHub.Left(ToHub.Find(TEXT("?"))) == TEXT("/Game/Maps/Hub_ThroneHall"));

	const FURL Biome(nullptr, *AZTravelDoor::MakeTravelURL(TEXT("/Game/Maps/Biome1_HighlandCitadel/UEDPIE_0_HighCitadel_Biome1"), TEXT("ThroneHall")), TRAVEL_Absolute);
	TestEqual(TEXT("While playing in the editor, levels have a prefix that has to go"), Biome.Map, FString(TEXT("/Game/Maps/Biome1_HighlandCitadel/HighCitadel_Biome1")));

	const FURL AnyStart(nullptr, *AZTravelDoor::MakeTravelURL(TEXT("/Game/Maps/Hub_ThroneHall"), NAME_None), TRAVEL_Absolute);
	TestTrue(TEXT("Without a tag, any Player Start will do"), AnyStart.Portal.IsEmpty());

	return true;
}

namespace
{
	constexpr double LevelTimeout = 240.0;
	constexpr double DoorTimeout = 10.0;

	/** Walks up to the door that leads from one level to another, uses it with the interact key, and checks where the player arrives */
	class FUseTravelDoor : public IAutomationLatentCommand
	{
	public:

		FUseTravelDoor(FAutomationTestBase& InTest, const TCHAR* InFrom, const TCHAR* InTo) : Test(InTest), From(InFrom), To(InTo) {}

		virtual bool Update() override
		{
			const double Now = FPlatformTime::Seconds();
			if (StepStart == 0.0)
			{
				StepStart = Now;
			}

			UWorld* World = AutomationCommon::GetAnyGameWorld();
			APlayerController* Player = World ? World->GetFirstPlayerController() : nullptr;
			APawn* Pawn = Player ? Player->GetPawn() : nullptr;
			const FString Level = World ? UWorld::RemovePIEPrefix(World->GetPackage()->GetName()) : FString();

			switch (Step)
			{
			case EStep::Start:
				if (Pawn && Level == From && World->GetTimeSeconds() > 2.f)
				{
					for (TActorIterator<AZTravelDoor> It(World); It; ++It)
					{
						if (UWorld::RemovePIEPrefix(It->GetDestinationLevel().GetLongPackageName()) == To)
						{
							Door = *It;
							ArrivalTag = It->GetArrivalTag();
						}
					}

					if (!Door.IsValid())
					{
						return Fail(FString::Printf(TEXT("%s has no travel door to %s"), *From, *To));
					}

					// a step away from the door, looking at it
					const FVector Spot = Door->GetActorLocation() + Door->GetActorForwardVector() * 130.f;
					const FRotator Facing((-Door->GetActorForwardVector()).Rotation());
					if (!Pawn->TeleportTo(FVector(Spot.X, Spot.Y, Spot.Z), Facing))
					{
						return Fail(FString::Printf(TEXT("No room for the player in front of %s"), *Door->GetName()));
					}

					Player->SetControlRotation(Facing);
					Next(EStep::Use, Now);
				}
				return Now - StepStart > LevelTimeout && Fail(FString::Printf(TEXT("No player in %s after %.0f s"), *From, LevelTimeout));

			case EStep::Use:
				if (UZInteractionComponent* Interaction = Pawn ? Pawn->FindComponentByClass<UZInteractionComponent>() : nullptr; Interaction && Door.IsValid() && Interaction->GetFocusedActor() == Door.Get() && Now - StepStart > 1.0)
				{
					Test.AddInfo(FString::Printf(TEXT("%s: [E] %s"), *Level, *Interaction->GetFocusedText().ToString()));
					Interaction->StartInteraction();
					Next(EStep::Arrive, Now);
				}
				return Now - StepStart > DoorTimeout && Fail(FString::Printf(TEXT("The door to %s can't be used from in front of it"), *To));

			case EStep::Arrive:
				if (Pawn && Level == To && World->GetTimeSeconds() > 2.f)
				{
					const APlayerStart* Start = nullptr;
					for (TActorIterator<APlayerStart> It(World); It; ++It)
					{
						if (It->PlayerStartTag == ArrivalTag)
						{
							Start = *It;
						}
					}

					if (Test.TestNotNull(TEXT("The Player Start with the door's Arrival Tag"), Start))
					{
						const FVector Offset = Pawn->GetActorLocation() - Start->GetActorLocation();
						Test.AddInfo(FString::Printf(TEXT("%s: arrived %.0f cm from %s, %.0f cm above it"), *Level, Offset.Size2D(), *Start->GetName(), Offset.Z));
						Test.TestTrue(TEXT("The player arrives at that Player Start"), Offset.Size2D() < 100.f && FMath::Abs(Offset.Z) < 60.f);
						Test.TestTrue(TEXT("And stands on the floor"), FMath::Abs(Pawn->GetVelocity().Z) < 1.f);
					}
					return true;
				}
				return Now - StepStart > LevelTimeout && Fail(FString::Printf(TEXT("%s didn't open within %.0f s"), *To, LevelTimeout));
			}

			return true;
		}

	private:

		enum class EStep : uint8 { Start, Use, Arrive };

		void Next(EStep NewStep, double Now)
		{
			Step = NewStep;
			StepStart = Now;
		}

		bool Fail(const FString& Error)
		{
			Test.AddError(Error);
			return true;
		}

		FAutomationTestBase& Test;
		FString From;
		FString To;
		FName ArrivalTag;
		TWeakObjectPtr<AZTravelDoor> Door;
		EStep Step = EStep::Start;
		double StepStart = 0.0;
	};
}

/**
 *  Through the great door of the Highland Citadel and back, in the real levels: run with
 *  UnrealEditor-Cmd.exe <project> /Game/Maps/Biome1_HighlandCitadel/HighCitadel_Biome1 -game -ExecCmds="Automation RunTests ZSurvivalGame.Travel.HighlandCitadel; Quit" -unattended -nullrhi -UserDir=<a folder for its saves>
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FZTravelHighlandCitadelTest, "ZSurvivalGame.Travel.HighlandCitadel", EAutomationTestFlags::ClientContext | EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FZTravelHighlandCitadelTest::RunTest(const FString& Parameters)
{
	const TCHAR* Biome = TEXT("/Game/Maps/Biome1_HighlandCitadel/HighCitadel_Biome1");
	const TCHAR* Hub = TEXT("/Game/Maps/Hub_ThroneHall");

	AutomationOpenMap(Biome);
	ADD_LATENT_AUTOMATION_COMMAND(FUseTravelDoor(*this, Biome, Hub));
	ADD_LATENT_AUTOMATION_COMMAND(FUseTravelDoor(*this, Hub, Biome));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
