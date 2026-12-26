#include "World/KofteStreet.h"
#include "Core/KofteAssets.h"
#include "Core/KofteGameSubsystem.h"
#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Sound/SoundWave.h"

constexpr float TrackY = 41.2f, RailTop = 0.35f; // neighborhood_plan.json -> railway

void AKofteStreet::BeginPlay()
{
	Super::BeginPlay();
	Build(TEXT("neighborhood_layout"), {0, 0, 0});

	// Üç vagonlu kısa banliyö treni: uçlarda makinist kabinli vagon
	UKofteAssets* Assets = UKofteAssets::Get(this);
	if (!Assets) return;
	static const FName Names[3] = {FName("SM_TrainCab"), FName("SM_TrainCar"), FName("SM_TrainCab")};
	for (int32 I = 0; I < 3; ++I)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->SetStaticMesh(Assets->Mesh(Names[I]));
		C->SetMobility(EComponentMobility::Movable);
		C->SetupAttachment(RootComponent);
		C->SetVisibility(false);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->RegisterComponent();
		Cars.Add(C);
	}
	TrainSound = NewObject<UAudioComponent>(this);
	TrainSound->SetupAttachment(Cars[1]);
	TrainSound->bAutoActivate = false;
	TrainSound->SetSound(Assets->Sound("S_TrainPass"));
	TrainSound->bOverrideAttenuation = true;
	TrainSound->AttenuationOverrides.bSpatialize = true;
	TrainSound->AttenuationOverrides.FalloffDistance = 6500.0f;
	TrainSound->AttenuationOverrides.AttenuationShapeExtents = FVector(900.0);
	TrainSound->RegisterComponent();
}

void AKofteStreet::Tick(float Dt)
{
	Super::Tick(Dt);
	const UKofteGameSubsystem* Game = UKofteGameSubsystem::Get(this);
	if (!Game || !Game->HasGame() || Cars.Num() < 3) return;
	const Kofte::FTrain& T = Game->Sim().Town.Train;
	if (T.bVisible != bTrainOn)
	{
		bTrainOn = T.bVisible;
		TrainX = T.X;
		for (UStaticMeshComponent* C : Cars) C->SetVisibility(bTrainOn);
		if (bTrainOn) TrainSound->Play();
		else TrainSound->FadeOut(1.5f, 0.0f);
	}
	if (!bTrainOn) return;
	TrainX = FMath::Abs(TrainX - T.X) > 12.0f ? T.X : FMath::FInterpTo(TrainX, T.X, Dt, 9.0f); // 0.1 sn'lik adımları yumuşatır
	const UStaticMesh* Mesh = Cars[1]->GetStaticMesh();
	const float Length = Mesh ? static_cast<float>(FMath::Max(Mesh->GetBounds().BoxExtent.X, Mesh->GetBounds().BoxExtent.Y)) * 2.0f + 45.0f : 1600.0f;
	const FVector Center = KofteUE::ToUE(Kofte::FVec2(TrainX, TrackY), RailTop);
	// Modelin uzunluğu X boyuncadır; kabinli vagonun burnu +X'e bakar
	Cars[0]->SetWorldLocationAndRotation(Center + FVector(Length, 0, 0), FRotator::ZeroRotator);
	Cars[1]->SetWorldLocationAndRotation(Center, FRotator::ZeroRotator);
	Cars[2]->SetWorldLocationAndRotation(Center - FVector(Length, 0, 0), FRotator(0, 180, 0));
}
