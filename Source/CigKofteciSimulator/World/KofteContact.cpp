#include "World/KofteContact.h"
#include "Core/KofteAssets.h"
#include "Core/KofteGameSubsystem.h"
#include "People/KofteCrowd.h"
#include "People/KoftePerson.h"
#include "Player/KofteCharacter.h"
#include "World/KofteInterior.h"
#include "World/KofteSky.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"

AKofteContact::AKofteContact()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostUpdateWork; // kemikler o karenin duruşuna geldikten sonra
	Spots = CreateDefaultSubobject<UInstancedStaticMeshComponent>("Spots");
	RootComponent = Spots;
	Spots->SetMobility(EComponentMobility::Movable);
	Spots->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Spots->SetCastShadow(false);
	Spots->SetNumCustomDataFloats(1);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Plane(TEXT("/Engine/BasicShapes/Plane.Plane"));
	if (Plane.Succeeded()) Spots->SetStaticMesh(Plane.Object);
}

void AKofteContact::BeginPlay()
{
	Super::BeginPlay();
	UKofteAssets* Assets = UKofteAssets::Get(this);
	if (UMaterialInterface* M = Assets ? Assets->Material("M_Contact") : nullptr) Spots->SetMaterial(0, M);
	else Spots->SetVisibility(false);
	TArray<FTransform> Empty;
	Empty.Init(FTransform(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector), Limit);
	Spots->AddInstances(Empty, false);
}

void AKofteContact::Spot(const FVector& At, float Yaw, double LengthCm, double WidthCm, float Dark)
{
	if (Dark < 0.02f || Where.Num() >= Limit) return;
	Where.Add(FTransform(FRotator(0.0f, Yaw, 0.0f), At, FVector(LengthCm * 0.01, WidthCm * 0.01, 1.0)));
	Darkness.Add(Dark);
}

void AKofteContact::Person(const USkeletalMeshComponent* Body, double GroundZ, float Yaw)
{
	if (!Body || !Body->GetSkeletalMeshAsset() || !Body->IsVisible()) return;
	const FVector Hips = Body->GetBoneLocation("Hips");
	if (FVector::DistSquared(Hips, Eye) > FMath::Square(2800.0)) return;
	const bool bShop = AKofteInterior::Contains(Hips) || (FMath::Abs(Hips.X) < 445.0 && Hips.Y < -575.0 && Hips.Y > -1430.0);
	const float K = bShop ? 1.0f : Open;
	// Gövde: ayakta geniş ve soluk; otururken kalça sandalyenin üstündedir, leke yere daha dağınık düşer
	const double High = Hips.Z - GroundZ;
	Spot(FVector(Hips.X, Hips.Y, GroundZ + 0.9), Yaw, 66.0, 78.0, (bNoMap ? 0.62f : 0.40f) * K * static_cast<float>(FMath::Clamp(1.9 - High / 100.0, 0.0, 1.0)));
	static const FName Feet[2][2] = {{"LeftFoot", "LeftToes"}, {"RightFoot", "RightToes"}};
	for (const FName (&F)[2] : Feet)
	{
		const FVector Heel = Body->GetBoneLocation(F[0]), Toe = Body->GetBoneLocation(F[1]);
		const float Up = static_cast<float>(FMath::Max(0.0, FMath::Min(Heel.Z - 11.0, Toe.Z - 3.0) - GroundZ)); // ayağın yerden yüksekliği
		const FVector Mid = (Heel + Toe) * 0.5;
		Spot(FVector(Mid.X, Mid.Y, GroundZ + 1.2), static_cast<float>((Toe - Heel).Rotation().Yaw), 40.0 + Up, 23.0 + Up, 0.66f * K * FMath::Clamp(1.0f - Up / 22.0f, 0.0f, 1.0f));
	}
}

void AKofteContact::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!Spots->IsVisible()) return;
	Where.Reset();
	Darkness.Reset();
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
	Eye = Cam ? Cam->GetCameraLocation() : FVector::ZeroVector;
	static const IConsoleVariable* Map = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ShadowQuality"));
	bNoMap = Map && Map->GetInt() == 0; // telefonda "Düşük" kalite: gölge haritası yok, yere basma duygusunu yalnızca leke verir
	Open = bNoMap ? 1.0f : FMath::Lerp(0.90f, 0.62f, FMath::SmoothStep(2.0f, 14.0f, AKofteSky::SunAltitude()));
	if (const AKofteCharacter* Me = Cast<AKofteCharacter>(UGameplayStatics::GetPlayerPawn(this, 0)); Me && !Me->IsHidden())
	{
		const UCharacterMovementComponent* Move = Me->GetCharacterMovement();
		const double Sole = Me->GetActorLocation().Z - Me->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		const double Gap = Move && Move->CurrentFloor.IsWalkableFloor() ? FMath::Max(0.0f, Move->CurrentFloor.GetDistanceToFloor()) : 0.0; // zıplarken leke yerde kalır
		if (!Move || Move->MovementMode != MOVE_Falling) Person(Me->GetMesh(), Sole - Gap, Me->GetActorRotation().Yaw);
	}
	for (TActorIterator<AKofteCrowd> It(GetWorld()); It; ++It)
	{
		for (const AKoftePerson* P : It->People()) if (P && P->Key >= 0 && !P->IsHidden()) Person(P->BodyMesh(), P->GetActorLocation().Z - 80.0, P->GetActorRotation().Yaw);
		for (const USkeletalMeshComponent* C : It->CatBodies())
		{
			if (!C || FVector::DistSquared(C->GetComponentLocation(), Eye) > FMath::Square(1800.0)) continue;
			Spot(C->GetComponentLocation() + FVector(0, 0, 1.0), static_cast<float>(C->GetComponentRotation().Yaw) + 90.0f, 52.0, 27.0, 0.60f * Open);
		}
		break;
	}
	if (const AKofteInterior* In = AKofteInterior::Get(this); In && In->Inside())
	{
		auto Add = [this](const AKoftePerson* P) { if (P && P->Key >= 0 && !P->IsHidden()) Person(P->BodyMesh(), P->GetActorLocation().Z - 80.0, P->GetActorRotation().Yaw); };
		Add(In->Clerk());
		if (const UKofteGameSubsystem* Game = UKofteGameSubsystem::Get(this); Game && Game->HasGame()) for (const int32 Id : Game->Sim().Shoppers(In->Store())) Add(In->Find(Id));
	}
	Shown = Where.Num();
	while (Where.Num() < Limit) { Where.Add(FTransform(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector)); Darkness.Add(0.0f); }
	for (int32 I = 0; I < Limit; ++I) Spots->SetCustomDataValue(I, 0, Darkness[I], false);
	Spots->BatchUpdateInstancesTransforms(0, Where, true, true, true);
}
