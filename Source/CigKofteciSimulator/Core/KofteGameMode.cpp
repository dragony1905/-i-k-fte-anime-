#include "Core/KofteGameMode.h"
#include "Core/KofteGameSubsystem.h"
#include "Core/KofteTypes.h"
#include "Core/KofteUserSettings.h"
#include "People/KofteCrowd.h"
#include "Player/KofteCharacter.h"
#include "Player/KofteController.h"
#include "Test/KofteSmoke.h"
#include "Misc/Paths.h"
#include "World/KofteContact.h"
#include "World/KofteDistrict.h"
#include "World/KoftePlayground.h"
#include "World/KofteBuskers.h"
#include "World/KofteCasino.h"
#include "World/KofteFootball.h"
#include "World/KofteInterior.h"
#include "World/KofteParticles.h"
#include "World/KofteShop.h"
#include "World/KofteSky.h"
#include "World/KofteStreet.h"
#include "World/KofteTraffic.h"
#include "World/KofteBeach.h"
#include "World/KofteRail.h"
#include "World/KofteVehicles.h"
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
	SkyClass = AKofteSky::StaticClass();
	StreetClass = AKofteStreet::StaticClass();
	ShopClass = AKofteShop::StaticClass();
	CrowdClass = AKofteCrowd::StaticClass();
}

FTransform AKofteGameMode::HomeTransform()
{
	return FTransform(FRotator(0, -90, 0), KofteUE::ToUE(Kofte::FVec2(0.1f, 3.6f), 1.1)); // kaldırımda, kapının tam karşısında: ilk gördüğü şey dükkânı, düz yürüyünce içeri girer
}

void AKofteGameMode::StartPlay()
{
	UWorld* W = GetWorld();
	W->SpawnActor<AKofteSky>(SkyClass);
	W->SpawnActor<AKofteStreet>(StreetClass);
	W->SpawnActor<AKofteCity>();
	W->SpawnActor<AKoftePlayground>();
	W->SpawnActor<AKofteShop>(ShopClass);
	W->SpawnActor<AKofteCrowd>(CrowdClass);
	W->SpawnActor<AKofteInterior>();
	W->SpawnActor<AKofteCasino>();
	W->SpawnActor<AKofteBuskers>();
	W->SpawnActor<AKofteFootball>();
	W->SpawnActor<AKofteVehicles>();
	W->SpawnActor<AKofteRail>();
	W->SpawnActor<AKofteBeach>();
	W->SpawnActor<AKofteTraffic>();
	W->SpawnActor<AKofteContact>();
	W->SpawnActor<AKofteParticles>();
	if (UKofteGameSubsystem* G = UKofteGameSubsystem::Get(this)) G->OnEvent.AddUObject(this, &AKofteGameMode::Forward);
	if (AKofteSmoke::Asked()) W->SpawnActor<AKofteSmoke>(); // kendi kendini oynayan test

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
	Settings->ApplyRayTracing();
	int32 Forced = -1; // -KofteKalite=0..3 (otomatik testler ve sorun giderme)
	if (FParse::Value(FCommandLine::Get(), TEXT("KofteKalite="), Forced)) Settings->ApplyQuality(Forced);
	Super::StartPlay();
}

void AKofteGameMode::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UKofteGameSubsystem* G = UKofteGameSubsystem::Get(this)) G->OnEvent.RemoveAll(this);
	Super::EndPlay(Reason);
}

void AKofteGameMode::Forward(const Kofte::FEvent& E)
{
	switch (E.Type)
	{
	case Kofte::EEvent::DayStarted: OnDayStarted(); break;
	case Kofte::EEvent::ShopOpened: OnShopOpened(); break;
	case Kofte::EEvent::ShopClosed: OnShopClosed(); break;
	case Kofte::EEvent::Paid: OnSale(static_cast<int32>(E.Yen), E.B); break;
	case Kofte::EEvent::LevelUp: OnLevelUp(E.A); break;
	default: break;
	}
}

void AKofteGameMode::RestartPlayer(AController* NewPlayer)
{
	if (NewPlayer) RestartPlayerAtTransform(NewPlayer, HomeTransform());
}
