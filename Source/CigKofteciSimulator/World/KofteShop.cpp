#include "World/KofteShop.h"
#include "World/KofteSky.h"
#include "Audio/KofteAudio.h"
#include "Core/KofteAssets.h"
#include "Core/KofteGameSubsystem.h"
#include "People/KofteCrowd.h"
#include "People/KoftePerson.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"

const Kofte::FVec3 AKofteShop::Origin(0.0f, 5.8f, 0.0f);

void AKofteShop::BeginPlay()
{
	Super::BeginPlay();
	Build(TEXT("shop_layout"), Origin);
	UKofteAssets* Assets = UKofteAssets::Get(this);
	for (const FKofteDoor& D : GetLayout().Doors)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->SetStaticMesh(Assets ? Assets->Mesh(D.Mesh) : nullptr);
		C->SetMobility(EComponentMobility::Movable);
		C->SetupAttachment(RootComponent);
		C->SetWorldTransform(D.Transform);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision); // kapı kimseyi sıkıştırmaz
		C->RegisterComponent();
		DoorParts.Add(C);
	}
	Noren = Part("SM_ShopNoren");
	BuildBoards();
	BuildTrays();
	Game = UKofteGameSubsystem::Get(this);
	if (!Game) return;
	Game->OnEvent.AddUObject(this, &AKofteShop::OnEvent);
	Game->OnReset.AddUObject(this, &AKofteShop::Refresh);
}

void AKofteShop::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Game) { Game->OnEvent.RemoveAll(this); Game->OnReset.RemoveAll(this); }
	Super::EndPlay(Reason);
}

void AKofteShop::Refresh() { RefreshTags(); Upgrades = TrayGrams = -1.0f; }
void AKofteShop::OnEvent(const Kofte::FEvent&) {}

bool AKofteShop::IsInside(const FVector& World) const
{
	const Kofte::FVec2 P = KofteUE::FromUE(World);
	const float X = P.X - Origin.X, Y = P.Y - Origin.Y;
	return X > -4.6f && X < 4.6f && Y > 0.0f && Y < 8.6f && World.Z < 330.0;
}

bool AKofteShop::LightsOn() const
{
	if (!Game || !Game->HasGame()) return true; // ana menü: dükkân ışıl ışıl
	const APawn* Me = UGameplayStatics::GetPlayerPawn(this, 0);
	if (Me && IsInside(Me->GetActorLocation())) return true; // içerideysen ışık yanar
	if (!Game->IsRunning() && Me && AKofteSky::SunAltitude() < 2.0f) return true; // gün sonu çekimi: dükkân son kez ışıldar
	const Kofte::EDayPhase P = Game->Sim().Phase();
	return P == Kofte::EDayPhase::Open || P == Kofte::EDayPhase::Closing || (P == Kofte::EDayPhase::Night && Game->Sim().Clock.Hour() < 23.9f);
}

float AKofteShop::LampLevel(const FKofteLamp& Lamp) const
{
	const float Dark = Super::LampLevel(Lamp);
	if (Lamp.Type == TEXT("interior")) return LightsOn() ? FMath::Lerp(0.45f, 1.0f, Dark) : 0.0f;
	return LightsOn() ? Dark : Dark * 0.25f; // dükkân kapalıyken tabela kısılır
}

UStaticMeshComponent* AKofteShop::Prop(int32 Index)
{
	while (Props.Num() <= Index)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->SetMobility(EComponentMobility::Movable);
		C->SetupAttachment(RootComponent);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetVisibility(false);
		C->RegisterComponent();
		Props.Add(C);
	}
	return Props[Index];
}

// Oturan müşterinin önüne teslim edilen ürünler konur
void AKofteShop::UpdateTables()
{
	using namespace Kofte;
	UKofteAssets* Assets = UKofteAssets::Get(this);
	int32 Used = 0;
	auto Put = [&](FName Mesh, const FVector& At, float Yaw)
	{
		UStaticMeshComponent* C = Prop(Used++);
		C->SetStaticMesh(Assets->Mesh(Mesh));
		C->SetWorldLocationAndRotation(At, FRotator(0, Yaw, 0));
		C->SetVisibility(true);
	};
	if (Assets && Game && Game->HasGame())
	{
		for (const FVisit& V : Game->Sim().Visits)
		{
			if (V.Seat < 0 || !GetLayout().Seats.IsValidIndex(V.Seat) || (V.State != EVisitState::Waiting && V.State != EVisitState::Eating)) continue;
			const FKofteSeat& S = GetLayout().Seats[V.Seat];
			const FVector Right = FRotator(0, KofteUE::ActorYaw(S.Yaw), 0).RotateVector(FVector::UnitY());
			int32 Drinks = 0;
			for (const FOrderLine& L : V.Order.Lines)
			{
				if (!L.bDelivered) continue;
				const FProductInfo& P = Info(L.Product);
				if (P.Kind == EItemKind::Plate) Put(L.Product == EProduct::ChipsPlate ? "SM_PlateChips" : "SM_PlatePortion", S.Plate, 0.0f);
				else if (P.Kind == EItemKind::Wrap) { if (V.State == EVisitState::Waiting) Put("SM_DurumPaper", S.Plate + FVector(0, 0, 2), KofteUE::MeshYaw(S.Yaw) + 70.0f); } // yerken elindedir
				else
				{
					static const FName Cup[8] = {FName("SM_AyranCup"), FName("SM_SalgamBottle"), FName("SM_GazozBottle"), FName("SM_WaterBottle"), FName("SM_TeaGlass"), FName("SM_PlateChips"), FName("SM_GummyBag"), FName("SM_SushiBox")};
					// suşi kutusu geniş: bardakların sırasına girmez
					Put(Cup[Idx(L.Product) - Idx(EProduct::Ayran)], S.Plate + Right * (L.Product == EProduct::Sushi ? 31.0 : 17.0 + 8.0 * Drinks++), 0.0f);
				}
			}
			if (V.bGotTea) Put("SM_TeaGlass", S.Plate - Right * 16.0, 0.0f);
		}
	}
	for (int32 I = Used; I < Props.Num(); ++I) Props[I]->SetVisibility(false);
}

void AKofteShop::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!Game || !Game->HasGame()) return;
	UpdateBoards();
	UpdateTrays(Dt);

	// yükseltme ya da dekor alındıysa görünürlüğü yenile
	float Sum = 0.0f;
	for (size_t I = 0; I < Kofte::NumUpgrades; ++I) Sum += static_cast<float>(Game->Sim().Shop.Upgrades[I]) * static_cast<float>(1 << (I + 1));
	for (size_t I = 0; I < Kofte::NumDecor; ++I) Sum += Game->Sim().Shop.Decor[I] ? static_cast<float>(4096 << I) : 0.0f;
	if (Sum != Upgrades) { Upgrades = Sum; RefreshTags(); }

	if ((TableTimer -= Dt) <= 0.0f) { TableTimer = 0.2f; UpdateTables(); }

	// Kapıdan geçen oyuncuyla kamerasının arasına giren noren çekilir, yoksa ekranı kapatır
	if (Noren)
	{
		const APlayerController* PC = GetWorld()->GetFirstPlayerController();
		const APawn* Me = PC ? PC->GetPawn() : nullptr;
		bool bBetween = false;
		if (Me && PC->PlayerCameraManager && PC->GetViewTarget() == Me)
		{
			const FVector Eye = PC->PlayerCameraManager->GetCameraLocation(), At = Me->GetActorLocation(), Cloth = Noren->Bounds.Origin;
			const double Depth = Eye.Y - At.Y, U = FMath::Abs(Depth) > 1.0 ? (Cloth.Y - At.Y) / Depth : -1.0;
			bBetween = U > 0.0 && U < 1.05 && FMath::Abs(FMath::Lerp(At.X, Eye.X, U) - Cloth.X) < Noren->Bounds.BoxExtent.X + 40.0;
		}
		if (Noren->IsVisible() == bBetween) Noren->SetVisibility(!bBetween);
	}

	// Kayan kapı: yaklaşan oyuncu ya da müşteri açar
	bool bNear = false;
	const TArray<FKofteDoor>& Doors = GetLayout().Doors;
	if (Doors.Num())
	{
		const FVector At = Doors[0].Trigger;
		const APlayerController* PC = GetWorld()->GetFirstPlayerController();
		bNear = PC && PC->GetPawn() && FVector::DistSquared2D(PC->GetPawn()->GetActorLocation(), At) < FMath::Square(Doors[0].Radius);
		for (TActorIterator<AKofteCrowd> It(GetWorld()); It && !bNear; ++It)
		{
			for (const AKoftePerson* P : It->People()) if (P && P->Key >= 0 && FVector::DistSquared2D(P->GetActorLocation(), At) < FMath::Square(Doors[0].Radius * 0.75)) { bNear = true; break; }
		}
	}
	if (bNear != bDoorWanted)
	{
		bDoorWanted = bNear;
		if (UKofteAudio* Audio = UKofteAudio::Get(this))
		{
			Audio->PlayAt(bNear ? "S_DoorSlideOpen" : "S_DoorSlideClose", Doors[0].Trigger + FVector(0, 0, 100));
		}
	}
	DoorOpen = FMath::FInterpConstantTo(DoorOpen, bNear ? 1.0f : 0.0f, Dt, 1.9f);
	const float Ease = FMath::SmoothStep(0.0f, 1.0f, DoorOpen);
	for (int32 I = 0; I < DoorParts.Num(); ++I) DoorParts[I]->SetWorldLocation(Doors[I].Transform.GetLocation() + Doors[I].Slide * Ease);
}
