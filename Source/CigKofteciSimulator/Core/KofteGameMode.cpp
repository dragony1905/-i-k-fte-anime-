#include "Core/KofteGameMode.h"
#include "Core/KofteTypes.h"
#include "Core/KofteUserSettings.h"
#include "People/KofteCrowd.h"
#include "Player/KofteCharacter.h"
#include "Player/KofteController.h"
#include "Test/KofteSmoke.h"
#include "Misc/Paths.h"
#include "World/KofteShop.h"
#include "World/KofteSky.h"
#include "World/KofteStreet.h"
#include "Engine/World.h"
#include "HAL/PlatformMisc.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

AKofteGameMode::AKofteGameMode()
{
	DefaultPawnClass = AKofteCharacter::StaticClass();
	PlayerControllerClass = AKofteController::StaticClass();
	HUDClass = nullptr; // arayüz Slate ile çizilir (UI/)
	bUseSeamlessTravel = false;
}

FTransform AKofteGameMode::HomeTransform()
{
	return FTransform(FRotator(0, KofteUE::ActorYaw(0.0f), 0), KofteUE::ToUE(Kofte::FVec2(1.6f, 4.2f), 1.1)); // dükkân kapısının önü, sokağa bakar
}

void AKofteGameMode::StartPlay()
{
	UWorld* W = GetWorld();
	W->SpawnActor<AKofteSky>();
	W->SpawnActor<AKofteStreet>();
	W->SpawnActor<AKofteShop>();
	W->SpawnActor<AKofteCrowd>();
	// Kendi kendini oynayan test: bilgisayarda -KofteSmoke, telefonda (komut satırı yok) Saved/KofteSmoke.txt dosyası
	if (FParse::Param(FCommandLine::Get(), TEXT("KofteSmoke")) || FPaths::FileExists(FPaths::ProjectSavedDir() / TEXT("KofteSmoke.txt"))) W->SpawnActor<AKofteSmoke>();

	// İlk açılışta cihaza göre kalite seçilir
	UKofteUserSettings* Settings = UKofteUserSettings::Get();
	if (Settings->Quality < 0)
	{
#if PLATFORM_ANDROID || PLATFORM_IOS
		Settings->ApplyQuality(FPlatformMisc::NumberOfCoresIncludingHyperthreads() >= 8 ? 1 : 0);
#else
		Settings->ApplyQuality(2);
#endif
	}
	int32 Forced = -1; // -KofteKalite=0..3 (otomatik testler ve sorun giderme)
	if (FParse::Value(FCommandLine::Get(), TEXT("KofteKalite="), Forced)) Settings->ApplyQuality(Forced);
	Super::StartPlay();
}

void AKofteGameMode::RestartPlayer(AController* NewPlayer)
{
	if (NewPlayer) RestartPlayerAtTransform(NewPlayer, HomeTransform());
}
