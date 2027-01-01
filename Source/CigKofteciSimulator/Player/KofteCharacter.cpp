#include "Player/KofteCharacter.h"
#include "Audio/KofteAudio.h"
#include "Core/KofteAssets.h"
#include "Core/KofteGameMode.h"
#include "Core/KofteGameSubsystem.h"
#include "Core/KofteUserSettings.h"
#include "People/KofteAnimInstance.h"
#include "World/KofteInterior.h"
#include "World/KoftePlayground.h"
#include "World/KofteShop.h"
#include "World/KofteStreet.h"
#include "World/KofteBeach.h"
#include "World/KofteRail.h"
#include "World/KofteVehicles.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"

constexpr float HalfHeight = 82.0f, EyeHeight = 143.0f;
// Çay: her yudum bir tur; bardağın yarı boyu ve ağız yarıçapı SM_TeaGlassHand'den (cm)
constexpr float SipTime = 4.4f, GlassHalf = 4.3f, GlassRim = 2.4f;
constexpr int32 SipsPerGlass = 4;

AKofteCharacter::AKofteCharacter()
{
	PrimaryActorTick.bCanEverTick = true;
	GetCapsuleComponent()->InitCapsuleSize(24.0f, HalfHeight);
	bUseControllerRotationYaw = false;

	GetMesh()->SetRelativeLocationAndRotation(FVector(0, 0, -HalfHeight), FRotator(0, -90, 0));
	GetMesh()->SetAnimInstanceClass(UKofteAnimInstance::StaticClass());
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->MaxWalkSpeed = 170.0f;
	Move->MaxAcceleration = 1500.0f;
	Move->BrakingDecelerationWalking = 1300.0f;
	Move->GroundFriction = 7.0f;
	Move->JumpZVelocity = 365.0f;
	Move->GravityScale = 1.15f;
	Move->AirControl = 0.35f;
	Move->MaxStepHeight = 32.0f;
	Move->bOrientRotationToMovement = true;
	Move->RotationRate = FRotator(0, 620, 0);
	Move->NavAgentProps.bCanCrouch = false;

	Arm = CreateDefaultSubobject<USpringArmComponent>("Arm");
	Arm->SetupAttachment(GetCapsuleComponent());
	Arm->bUsePawnControlRotation = true;
	Arm->TargetArmLength = 270.0f;
	Arm->TargetOffset = FVector(0, 0, 52);
	Arm->SocketOffset = FVector(0, 34, 8);
	Arm->ProbeSize = 9.0f;
	Arm->bEnableCameraLag = true;
	Arm->CameraLagSpeed = 14.0f;
	Camera = CreateDefaultSubobject<UCameraComponent>("Camera");
	Camera->SetupAttachment(Arm, USpringArmComponent::SocketName);
	Camera->SetFieldOfView(UKofteUserSettings::Get()->ViewAngle);

	Tray = CreateDefaultSubobject<UStaticMeshComponent>("Tray");
	Tray->SetupAttachment(GetMesh()); // model BeginPlay'de gelir, tepsi ve el o zaman kemiklere bağlanır
	// animations.json -> sockets.tray (kemik uzayı; Unreal'da Y ters)
	Tray->SetRelativeLocationAndRotation(FVector(0.0, 5.12, 33.91), FRotationMatrix::MakeFromZX(FVector(0.0, -0.9998, 0.0182), FVector(1, 0, 0)).Rotator());
	Tray->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Tray->SetVisibility(false);
	HandProp = CreateDefaultSubobject<UStaticMeshComponent>("HandProp");
	HandProp->SetupAttachment(GetMesh());
	HandProp->SetRelativeTransform(UKofteAnimInstance::PhoneInHand());
	HandProp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	HandProp->SetVisibility(false);
	Glass = CreateDefaultSubobject<UStaticMeshComponent>("Glass");
	Glass->SetupAttachment(GetMesh());
	Glass->SetRelativeLocationAndRotation(UKofteAnimInstance::GripCenter - UKofteAnimInstance::GripThumb * (GlassHalf + 0.5), FRotationMatrix::MakeFromZX(UKofteAnimInstance::GripThumb, UKofteAnimInstance::GripPalm).Rotator());
	Glass->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Glass->SetVisibility(false);
}

UKofteAnimInstance* AKofteCharacter::Anim() const { return Cast<UKofteAnimInstance>(GetMesh()->GetAnimInstance()); }

void AKofteCharacter::BeginPlay()
{
	Super::BeginPlay();
	if (UKofteAssets* Assets = UKofteAssets::Get(this))
	{
		GetMesh()->SetSkeletalMeshAsset(Assets->Character("SK_Player"));
		Tray->AttachToComponent(GetMesh(), FAttachmentTransformRules::KeepRelativeTransform, "Chest");
		HandProp->AttachToComponent(GetMesh(), FAttachmentTransformRules::KeepRelativeTransform, "RightHand");
		Glass->AttachToComponent(GetMesh(), FAttachmentTransformRules::KeepRelativeTransform, "RightHand");
		Glass->SetStaticMesh(Assets->Mesh("SM_TeaGlassHand"));
		Tray->SetStaticMesh(Assets->Mesh("SM_ServingTray"));
	}
	FaceRig.Init(GetMesh(), TEXT("Player"));
	for (int32 I = 0; I < GetMesh()->GetNumMaterials(); ++I) if (GetMesh()->GetMaterialSlotNames().IsValidIndex(I) && GetMesh()->GetMaterialSlotNames()[I].ToString().Contains(TEXT("Outfit"))) Cloth = GetMesh()->CreateDynamicMaterialInstance(I);
	SetFirstPerson(UKofteUserSettings::Get()->bFirstPerson);
}

void AKofteCharacter::MoveInput(FVector2D Axis)
{
	if (Axis.IsNearlyZero(0.05)) return;
	if (StanceNow == EKofteStance::Seated) { if (StandLock <= 0.0f) Stand(); return; }
	if (StanceNow == EKofteStance::Riding) { RideAxis = static_cast<float>(FMath::Clamp(Axis.Y, -1.0, 1.0)); RideTurn = static_cast<float>(FMath::Clamp(Axis.X, -1.0, 1.0)); return; }
	if (StanceNow != EKofteStance::Free || StandLock > 0.0f || GlideLeft > 0.0f || PetLeft > 0.0f || !Controller) return;
	const FRotator Yaw(0, Controller->GetControlRotation().Yaw, 0);
	AddMovementInput(Yaw.RotateVector(FVector::ForwardVector), Axis.Y);
	AddMovementInput(Yaw.RotateVector(FVector::RightVector), Axis.X);
}

void AKofteCharacter::LookInput(FVector2D Degrees)
{
	if (!Controller || StanceNow == EKofteStance::Working) return;
	if (!Degrees.IsNearlyZero(0.02)) LastLook = GetWorld()->GetTimeSeconds();
	FRotator R = Controller->GetControlRotation();
	R.Yaw += Degrees.X;
	R.Pitch = FMath::Clamp(FRotator::NormalizeAxis(R.Pitch + Degrees.Y), bFirst ? -78.0 : -62.0, bFirst ? 75.0 : 42.0);
	if (bFirst && StanceNow == EKofteStance::Seated) R.Yaw = GetActorRotation().Yaw + FMath::Clamp(FMath::FindDeltaAngleDegrees(static_cast<float>(GetActorRotation().Yaw), static_cast<float>(R.Yaw)), -100.0f, 100.0f); // otururken baş bu kadar döner
	Controller->SetControlRotation(R);
}

void AKofteCharacter::TryJump()
{
	if (AKofteVehicles* Garage = AKofteVehicles::Get(this); Garage && Garage->IsDriving()) { Garage->Brake(); return; }
	if (const AKofteRail* Rail = AKofteRail::Get(this); Rail && Rail->IsRiding()) return; // giden trenden inilmez
	if (const AKofteBeach* Beach = AKofteBeach::Get(this); Beach && Beach->IsSwimming()) return;
	if (StanceNow == EKofteStance::Seated || StanceNow == EKofteStance::Riding) { Stand(); return; }
	if (StanceNow == EKofteStance::Free && StandLock <= 0.0f && GlideLeft <= 0.0f && PetLeft <= 0.0f && !Tray->IsVisible()) Jump();
}

void AKofteCharacter::Landed(const FHitResult& Hit)
{
	Super::Landed(Hit);
	if (UKofteAnimInstance* A = Anim()) A->Play("JumpLand", false, 0.06f, 1.25f);
}

void AKofteCharacter::SetFirstPerson(bool bInFirst)
{
	bFirst = bInFirst;
	Arm->SocketOffset = bFirst ? FVector::ZeroVector : FVector(0, 34, 8);
	EyeNow = FVector::ZeroVector;
	Arm->TargetOffset = FVector(0, 0, bFirst ? EyeHeight - HalfHeight : 52.0f);
	Arm->bDoCollisionTest = !bFirst;
	Arm->bEnableCameraLag = !bFirst;
	if (bFirst) Arm->TargetArmLength = 0.0f;
	Camera->SetFieldOfView(UKofteUserSettings::Get()->ViewAngle + (bFirst ? 14.0f : 0.0f));
	GetCharacterMovement()->bOrientRotationToMovement = !bFirst;
	bUseControllerRotationYaw = bFirst;
}

void AKofteCharacter::Sit(const FVector& Seat, float SeatPlanYaw)
{
	const FRotator Facing(0, KofteUE::ActorYaw(SeatPlanYaw), 0);
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();
	GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SatFrom = GetActorLocation(); // kalkınca buraya döner: masayla sandalyenin arasında sıkışmaz
	Glide(Seat + Facing.Vector() * 37.0 + FVector(0, 0, HalfHeight), 0.35f, static_cast<float>(Facing.Yaw));
	StanceNow = EKofteStance::Seated;
	bSprint = false;
	StandLock = 1.6f;
	if (UKofteAnimInstance* A = Anim()) A->Play("SitDown", false, 0.2f, 1.0f, "SitIdle");
}

void AKofteCharacter::Glide(const FVector& To, float Seconds, float Yaw)
{
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();
	GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GlideFrom = GetActorLocation();
	GlideTo = To;
	GlideYawFrom = static_cast<float>(GetActorRotation().Yaw);
	GlideYaw = Yaw;
	GlideTime = GlideLeft = Seconds;
}

void AKofteCharacter::StopGlide()
{
	GlideLeft = PetLeft = 0.0f;
	GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
}

void AKofteCharacter::PetCat(const FVector& Cat)
{
	if (StanceNow != EKofteStance::Free || PetLeft > 0.0f || GetCharacterMovement()->IsFalling()) return;
	const FVector Way = (Cat - GetActorLocation()).GetSafeNormal2D();
	if (Way.IsNearlyZero()) return;
	// PetCat klibinde sağ el, kökün 38 cm önünde ve 11 cm sağındaki 28 cm yükseklikte gezer: kök ona göre yerleşir
	const FVector Right(-Way.Y, Way.X, 0.0);
	FVector To = Cat - Way * 38.0 - Right * 11.0;
	To.Z = FMath::Clamp(Cat.Z - 25.0 + HalfHeight, GetActorLocation().Z - 40.0, GetActorLocation().Z + 25.0); // kedinin bastığı zemin (NearestCat 25 cm yukarısını verir): kaldırım kenarında da el sırtına değer
	SatFrom = GetActorLocation();
	Glide(To, 0.35f, static_cast<float>(Way.Rotation().Yaw));
	PetLeft = 4.15f;
	if (UKofteAnimInstance* A = Anim()) A->Play("PetCat", false, 0.25f);
}

FVector AKofteCharacter::PalmLocation() const { return GetMesh()->GetSocketTransform("RightHand").TransformPosition(FVector(2.0, -7.5, -2.0)); }

// Etek, önlük, kol ağzı ve kısa ceketin ucu: hızın tersine savrulur, durunca salınarak yerine oturur (gölgelendirici uygular: KofteMaterials, ClothCode)
void AKofteCharacter::UpdateCloth(float Dt)
{
	if (!Cloth || Dt <= KINDA_SMALL_NUMBER) return;
	const float H = FMath::Min(Dt, 0.033f);
	const FTransform& Frame = GetMesh()->GetComponentTransform();
	const FVector At = GetActorLocation(), World = ((At - BodyAt) / Dt).GetClampedToMaxSize(900.0), Vel = Frame.InverseTransformVectorNoScale(World), Acc = Frame.InverseTransformVectorNoScale((World - BodyVel) / Dt).GetClampedToMaxSize(2600.0);
	BodyVel = FMath::Lerp(BodyVel, World, 0.5);
	BodyAt = At;
	const FVector Goal = (-Vel * 0.0125 - Acc * 0.0022).GetClampedToMaxSize(9.5);
	ClothVel += ((Goal - ClothNow) * 95.0 - ClothVel * 8.0) * H;
	ClothNow += ClothVel * H;
	const float Pace01 = FMath::Clamp(static_cast<float>(World.Size2D()) / 680.0f, 0.0f, 1.0f);
	Cloth->SetVectorParameterValue("Cloth", FLinearColor(static_cast<float>(ClothNow.X), static_cast<float>(ClothNow.Y), static_cast<float>(ClothNow.Z), 0.12f + 1.5f * Pace01));
}

void AKofteCharacter::ShowHead(bool bShow)
{
	if (bShow != bHeadHidden) return;
	bHeadHidden = !bShow;
	bShow ? GetMesh()->UnHideBoneByName("Head") : GetMesh()->HideBoneByName("Head", PBO_None);
}

void AKofteCharacter::Stand()
{
	if (StanceNow == EKofteStance::Free) return;
	if (AKofteVehicles* Garage = AKofteVehicles::Get(this); Garage && Garage->IsDriving()) { Garage->GetOff(); return; }
	if (AKofteRail* Rail = AKofteRail::Get(this); Rail && Rail->IsRiding()) { Rail->Abandon(); return; }
	if (AKofteBeach* Beach = AKofteBeach::Get(this); Beach && Beach->Holds()) { Beach->Leave(); return; }
	if (StanceNow == EKofteStance::Riding) { if (AKoftePlayground* Yard = AKoftePlayground::Get(this)) Yard->GetOff(); if (StanceNow == EKofteStance::Riding) EndRide(FVector::ZeroVector); return; }
	const bool bSeated = StanceNow == EKofteStance::Seated;
	StanceNow = EKofteStance::Free;
	StandLock = bSeated ? 1.6f : 0.15f;
	ShowHead(!bFirst);
	if (!bSeated)
	{
		GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	}
	else
	{
		// Önce ayağa kalkar, sonra oturmadan önceki boş yere iki adımda çıkar; çarpışma ancak orada açılır
		const FVector Way = SatFrom - GetActorLocation();
		Glide(SatFrom, 0.75f, Way.Size2D() > 15.0 ? static_cast<float>(Way.Rotation().Yaw) : static_cast<float>(GetActorRotation().Yaw));
		GlideLeft += 0.8f; // kalkma klibi sürerken bekler
	}
	if (UKofteAnimInstance* A = Anim())
	{
		bSeated ? A->Play("StandUp", false, 0.12f) : A->StopAction(0.25f);
		A->Reach(0, FVector::ZeroVector, 0.0f);
		A->Reach(1, FVector::ZeroVector, 0.0f);
	}
}

void AKofteCharacter::Work(const FVector& Root, float WorkPlanYaw)
{
	StopGlide();
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();
	SetActorLocationAndRotation(FVector(Root.X, Root.Y, Root.Z + HalfHeight), FRotator(0, KofteUE::ActorYaw(WorkPlanYaw), 0));
	StanceNow = EKofteStance::Working;
	if (UKofteAnimInstance* A = Anim()) A->Play("WrapIdle", true, 0.2f);
}

void AKofteCharacter::UsePhone(bool bOn)
{
	UKofteAnimInstance* A = Anim();
	if (bOn && StanceNow == EKofteStance::Free)
	{
		StanceNow = EKofteStance::Phone;
		GetCharacterMovement()->StopMovementImmediately();
		if (A) A->Play("PhoneIdle", true, 0.3f);
		if (UKofteAssets* Assets = UKofteAssets::Get(this)) HandProp->SetStaticMesh(Assets->Mesh("SM_PhoneHand"));
		HandProp->SetVisibility(true);
	}
	else if (!bOn && StanceNow == EKofteStance::Phone)
	{
		StanceNow = EKofteStance::Free;
		if (A) A->StopAction(0.25f);
		HandProp->SetVisibility(false);
	}
}

FVector AKofteCharacter::BallPlace(float Shot01) const
{
	const FVector Low = Tray->GetComponentLocation() + FVector(0, 0, 9.0);
	if (Shot01 < 0.0f) return Low;
	// Avuçların ortası: klip topu göğüsten başın üstüne çıkarır
	const FTransform R = GetMesh()->GetSocketTransform("RightHand"), L = GetMesh()->GetSocketTransform("LeftHand");
	const FVector Mid = (R.TransformPosition(FVector(2.0, -7.5, -2.0)) + L.TransformPosition(FVector(-2.0, -7.5, -2.0))) * 0.5 + GetActorForwardVector() * 4.0;
	return FMath::Lerp(Low, Mid, static_cast<double>(FMath::SmoothStep(0.0f, 0.35f, Shot01)));
}

void AKofteCharacter::BeginRide(FName Pose)
{
	StopGlide();
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();
	GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	bUseControllerRotationYaw = false;
	StanceNow = EKofteStance::Riding;
	bSprint = bEffort = false;
	RideAxis = RideTurn = RideStep = RideArm = 0.0f;
	RidePose(Pose);
}

void AKofteCharacter::RidePose(FName Pose)
{
	if (UKofteAnimInstance* A = Anim()) Pose.IsNone() ? A->StopAction(0.2f) : A->Play(Pose, true, 0.25f);
}

void AKofteCharacter::RideAt(const FVector& Root, const FQuat& Turn, float StepSpeed)
{
	RideStep = StepSpeed;
	bUseControllerRotationYaw = false; // sürerken 1. şahsa geçilmiş olabilir
	SetActorLocationAndRotation(Root + Turn.GetUpVector() * HalfHeight, Turn);
}

void AKofteCharacter::EndRide(const FVector& Velocity)
{
	if (StanceNow != EKofteStance::Riding) return;
	StanceNow = EKofteStance::Free;
	StandLock = 0.25f;
	RideStep = 0.0f;
	if (RideArm > 0.0f) { RideArm = 0.0f; SetFirstPerson(bFirst); }
	if (UKofteAnimInstance* A = Anim()) A->StopAction(0.2f);
	const FRotator Level(0, GetActorRotation().Yaw, 0);
	FVector At = GetActorLocation();
	FHitResult H;
	FCollisionQueryParams Q;
	Q.AddIgnoredActor(this);
	// Ayaklar yerin içinde kalmasın: basılan yer, inilen noktanın altındaki zemindir
	if (GetWorld()->LineTraceSingleByObjectType(H, At + FVector(0, 0, 40), At - FVector(0, 0, HalfHeight + 30.0), FCollisionObjectQueryParams(ECC_WorldStatic), Q)) At.Z = FMath::Max(At.Z, H.ImpactPoint.Z + HalfHeight + 2.0);
	SetActorLocationAndRotation(At, Level, false, nullptr, ETeleportType::ResetPhysics);
	GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	const bool bFly = Velocity.Size() > 60.0;
	GetCharacterMovement()->SetMovementMode(bFly ? MOVE_Falling : MOVE_Walking);
	GetCharacterMovement()->Velocity = bFly ? Velocity : FVector::ZeroVector;
	bUseControllerRotationYaw = bFirst;
}

void AKofteCharacter::Gesture(FName Clip)
{
	if (StanceNow != EKofteStance::Free) return;
	if (UKofteAnimInstance* A = Anim()) A->Play(Clip, false, 0.15f);
}

void AKofteCharacter::SetSprint(bool bOn)
{
	if (bOn && (!Energy.CanSprint() || StanceNow == EKofteStance::Seated || StanceNow == EKofteStance::Working || StanceNow == EKofteStance::Phone)) bOn = false;
	bSprint = bOn;
}

// Depar yorar, dinlenmek ve çay toparlar. Soluğu kesilen karakter durunca ellerini dizlerine koyup soluklanır
void AKofteCharacter::TickEnergy(float Dt, float Speed2D)
{
	const bool bHard = bSprint && (StanceNow == EKofteStance::Riding ? bEffort : StanceNow == EKofteStance::Free && Speed2D > 2.25f);
	if (Energy.Step(Dt, bHard, Speed2D > 0.3f, StanceNow == EKofteStance::Seated))
	{
		bSprint = false;
		bGaveOut = true;
		FaceRig.Set(EKofteFace::Surprised, 1.2f);
	}
	UKofteAnimInstance* A = Anim();
	if (!A) return;
	const bool bWant = Energy.bSpent && StanceNow == EKofteStance::Free && Speed2D < 0.15f && !bBall && !bGlassHeld && !Tray->IsVisible() && StandLock <= 0.0f && GlideLeft <= 0.0f && PetLeft <= 0.0f && !GetCharacterMovement()->IsFalling();
	if (bWant && !A->IsActing()) A->Play("Tired", true, 0.45f);
	else if (!bWant && A->IsActing() && A->Action() == FName("Tired")) A->StopAction(0.35f);
}

void AKofteCharacter::DrinkTea()
{
	TeaLeft = SipTime * SipsPerGlass;
	SipCount = 0;
	IdleFor = 0.0f;
}

FVector AKofteCharacter::HeadPoint(const FVector& At) const
{
	const USkeletalMesh* M = GetMesh()->GetSkeletalMeshAsset();
	if (!M) return GetActorLocation();
	const FReferenceSkeleton& Ref = M->GetRefSkeleton();
	FTransform Rest = FTransform::Identity;
	for (int32 B = Ref.FindBoneIndex("Head"); B != INDEX_NONE; B = Ref.GetParentIndex(B)) Rest = Rest * Ref.GetRefBonePose()[B];
	const FTransform Head = GetMesh()->GetSocketTransform("Head"); // 1. şahısta kemik gizlidir ve ölçeği sıfırdır: yalnız yeri ve yönü kullanılır
	return Head.GetLocation() + Head.GetRotation().RotateVector(Rest.InverseTransformPosition(At));
}

// 1. şahıs: göz başın gerçek yerini izler (otururken alçalır, koşarken öne gider). Aşağı bakınca boyun eğilir gibi öne çıkar:
// yaka ve gövdenin içi kameraya girmez; göğüs, bacaklar ve ayaklar önden görünür
void AKofteCharacter::TickEye(float Dt)
{
	if (!bFirst || StanceNow == EKofteStance::Working) return;
	const FRotator View = Controller ? Controller->GetControlRotation() : GetActorRotation();
	const FVector Ahead = FRotator(0, View.Yaw, 0).Vector();
	if (RideArm > 0.0f) { Arm->TargetOffset = FVector(0, 0, RideEye - HalfHeight) + Ahead * 8.0; EyeNow = FVector::ZeroVector; return; }
	const FVector Goal = GetActorTransform().InverseTransformPosition(HeadPoint(FVector(0.0, 7.0, EyeHeight)));
	EyeNow = EyeNow.IsNearlyZero() || FVector::DistSquared(EyeNow, Goal) > FMath::Square(90.0) ? Goal : FMath::VInterpTo(EyeNow, Goal, Dt, 9.0f);
	const float Down = FMath::SmoothStep(8.0f, 70.0f, static_cast<float>(-FRotator::NormalizeAxis(View.Pitch)));
	Arm->TargetOffset = GetActorQuat().RotateVector(EyeNow) + Ahead * (3.0 + 14.0 * Down) - FVector(0, 0, 3.0 * Down);
}

void AKofteCharacter::CalcCamera(float Dt, FMinimalViewInfo& Out)
{
	Super::CalcCamera(Dt, Out);
	// Yakın kesme düzlemi: 1. şahısta kendi gövdesi kesilmesin diye çok yakın. 3. şahısta çevresi boşsa uzaklaşır: derinlik duyarlığı 2,4 kat artar,
	// telefonda uzaktaki üst üste yüzeyler (çizgi, tabela, pencere) kamera dönerken titreyip bozulmaz
	if (bFirst)
	{
		Out.PerspectiveNearClipPlane = 4.0f;
		const FTransform Me = GetActorTransform();
		const FVector E = Me.InverseTransformPosition(Out.Location);
		EyeSeen = {E.Z + HalfHeight, E.X - Me.InverseTransformPosition(GetMesh()->GetSocketLocation("Neck")).X, 1.0e9, Me.InverseTransformPosition(GetMesh()->GetSocketLocation("Hips")).Z + HalfHeight};
		for (const TCHAR* B : {TEXT("Neck"), TEXT("Chest"), TEXT("Spine"), TEXT("LeftShoulder"), TEXT("RightShoulder")}) EyeSeen.Near = FMath::Min(EyeSeen.Near, FVector::Dist(Out.Location, GetMesh()->GetSocketLocation(B)));
		return;
	}
	FCollisionQueryParams Q;
	Q.AddIgnoredActor(this);
	const bool bTight = GetWorld()->OverlapAnyTestByObjectType(Out.Location, FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(34.0f), Q);
	Out.PerspectiveNearClipPlane = bTight || FVector::Dist(Out.Location, GetActorLocation()) < 110.0 ? 10.0f : 24.0f;
}

float AKofteCharacter::GlassToMouth() const
{
	if (!Glass->IsVisible()) return 1000.0f;
	const FTransform T = Glass->GetComponentTransform();
	const FVector Top = T.TransformPosition(FVector(0, 0, 0.5 + 2.0 * GlassHalf)), Lips = Mouth();
	const FVector Across = FVector::VectorPlaneProject(Lips - Top, T.GetUnitAxis(EAxis::Z)).GetSafeNormal();
	return static_cast<float>(FVector::Dist(Top + Across * GlassRim, Lips));
}

void AKofteCharacter::TickTea(float Dt)
{
	UKofteAnimInstance* A = Anim();
	if (!A || (TeaLeft <= 0.0f && !bGlassHeld)) return;
	const bool bHandFree = TeaLeft > 0.0f && !Tray->IsVisible() && !bBall && StandLock <= 0.0f && GlideLeft <= 0.0f && PetLeft <= 0.0f && !GetCharacterMovement()->IsFalling()
		&& (StanceNow == EKofteStance::Seated || (StanceNow == EKofteStance::Free && !A->IsActing()));
	if (bHandFree != bGlassHeld)
	{
		bGlassHeld = bHandFree;
		Glass->SetVisibility(bHandFree);
		if (!bHandFree) { A->Reach(0, GetActorLocation(), 0.0f); A->Hold(0.0f); }
	}
	if (!bHandFree) return;
	IdleFor = 0.0f; // içerken çevresine bakınma klibi araya girmez
	const float Was = SipTime * SipsPerGlass - TeaLeft;
	TeaLeft = FMath::Max(0.0f, TeaLeft - Dt);
	const float Now = SipTime * SipsPerGlass - TeaLeft, In = FMath::Fmod(Now, SipTime);
	const float Lift = FMath::SmoothStep(1.3f, 2.1f, In) * (1.0f - FMath::SmoothStep(3.1f, 3.9f, In));
	if (FMath::FloorToInt((Was - 2.2f) / SipTime) != FMath::FloorToInt((Now - 2.2f) / SipTime))
	{
		++SipCount;
		Energy.Sip();
		if (UKofteAudio* Audio = UKofteAudio::Get(this)) Audio->PlayAt("S_Sip", Mouth());
	}
	// Bardak göğüs hizasında bekler, dudağa kalkarken yüze doğru yatar; çay azaldıkça daha çok
	const FVector Fwd = GetActorForwardVector(), Side = GetActorRightVector(), Up = FVector::UpVector;
	const double Tip = FMath::DegreesToRadians(Lift * (24.0 + 9.0 * SipCount)), Turn = FMath::DegreesToRadians(FMath::Lerp(20.0, 58.0, static_cast<double>(Lift)));
	const FVector Axis = Up * FMath::Cos(Tip) - Fwd * FMath::Sin(Tip), Face = -Fwd * FMath::Cos(Tip) - Up * FMath::Sin(Tip);
	const FVector Wait = GetActorLocation() + Fwd * 27.0 + Side * 12.0 + Up * (StanceNow == EKofteStance::Seated ? 30.0 : 24.0);
	const FVector Sip = Mouth() + Fwd * 0.4 - Axis * GlassHalf - Face * GlassRim;
	A->Reach(0, FMath::Lerp(Wait, Sip, static_cast<double>(Lift)), 1.0f);
	A->Hold(0.62f, Axis, (Face * FMath::Sin(Turn) - Side * FMath::Cos(Turn)).GetSafeNormal());
	if (TeaLeft <= 0.0f)
	{
		bGlassHeld = false;
		Glass->SetVisibility(false);
		A->Reach(0, GetActorLocation(), 0.0f);
		A->Hold(0.0f);
		Emote(EKofteFace::HappyClosed, 2.0f);
	}
}

// Tepside ne varsa elinde görünür
void AKofteCharacter::UpdateTray()
{
	using namespace Kofte;
	const UKofteGameSubsystem* Game = UKofteGameSubsystem::Get(this);
	UKofteAssets* Assets = UKofteAssets::Get(this);
	const bool bHas = Game && Game->HasGame() && !Game->Sim().Tray.empty();
	const bool bShow = bHas && !bBall && (StanceNow == EKofteStance::Free) && !GetCharacterMovement()->IsFalling() && !(Anim() && Anim()->IsActing());
	Tray->SetVisibility(bShow, true);
	if (!bShow || !Assets) return;
	uint32 Hash = 17;
	for (const FPreparedItem& I : Game->Sim().Tray) Hash = Hash * 31 + static_cast<uint32>(I.Kind) * 7 + static_cast<uint32>(I.Drink) + static_cast<uint32>(I.Packaging) * 97;
	if (Hash == TrayHash) return;
	TrayHash = Hash;
	const std::vector<FPreparedItem>& Items = Game->Sim().Tray;
	while (TrayItems.Num() < static_cast<int32>(Items.size()))
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->SetupAttachment(Tray);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->RegisterComponent();
		TrayItems.Add(C);
	}
	for (int32 I = 0; I < TrayItems.Num(); ++I)
	{
		if (I >= static_cast<int32>(Items.size())) { TrayItems[I]->SetStaticMesh(nullptr); continue; }
		const FPreparedItem& P = Items[static_cast<size_t>(I)];
		static const FName Cup[8] = {FName("SM_AyranCup"), FName("SM_SalgamBottle"), FName("SM_GazozBottle"), FName("SM_WaterBottle"), FName("SM_TeaGlass"), FName("SM_PlateChips"), FName("SM_GummyBag"), FName("SM_SushiBox")};
		const FName Item = P.Packaging == EPackaging::Takeaway ? FName("SM_TakeawayBag") : P.Kind == EItemKind::Wrap ? FName("SM_DurumPaper") : P.Kind == EItemKind::Plate && P.Drink != EProduct::ChipsPlate ? FName("SM_PlatePortion") : Cup[Idx(P.Drink) - Idx(EProduct::Ayran)];
		TrayItems[I]->SetStaticMesh(Assets->Mesh(Item));
		const float Scale = P.Kind == EItemKind::Plate ? 0.52f : P.Packaging == EPackaging::Takeaway ? 0.7f : 0.92f;
		TrayItems[I]->SetRelativeTransform(FTransform(FRotator(0, P.Kind == EItemKind::Wrap || P.Drink == EProduct::Sushi ? 90 : 0, 0), FVector(-12.0 + 12.0 * (I % 3), I < 3 ? -6.0 : 7.0, 1.6), FVector(Scale)));
	}
}

void AKofteCharacter::Tick(float Dt)
{
	Super::Tick(Dt);
	// Son güvenlik: görünmez duvarları bir şekilde aşan ya da haritadan düşen oyuncu, bastığı son sağlam yere döner
	if (AKofteStreet::InPlay(GetActorLocation()) || AKofteInterior::Contains(GetActorLocation()))
	{
		if ((SafeIn -= Dt) <= 0.0f && StanceNow == EKofteStance::Free && GlideLeft <= 0.0f && PetLeft <= 0.0f && !GetCharacterMovement()->IsFalling()) { SafeIn = 0.5f; Safe = GetActorLocation(); }
	}
	else if (StanceNow != EKofteStance::Riding)
	{
		SetActorLocation(Safe.IsZero() ? AKofteGameMode::HomeTransform().GetLocation() : Safe, false, nullptr, ETeleportType::ResetPhysics);
		GetCharacterMovement()->StopMovementImmediately();
		++Rescued;
	}
	StandLock = FMath::Max(0.0f, StandLock - Dt);
	float GlideSpeed = 0.0f;
	if (GlideLeft > 0.0f)
	{
		GlideLeft = FMath::Max(0.0f, GlideLeft - Dt);
		const float U = FMath::Clamp(1.0f - GlideLeft / GlideTime, 0.0f, 1.0f), Ease = FMath::SmoothStep(0.0f, 1.0f, U);
		if (U > 0.0f)
		{
			const FVector Was = GetActorLocation();
			SetActorLocationAndRotation(FMath::Lerp(GlideFrom, GlideTo, static_cast<double>(Ease)), FRotator(0, GlideYawFrom + FMath::FindDeltaAngleDegrees(GlideYawFrom, GlideYaw) * FMath::Min(1.0f, U * 2.5f), 0));
			GlideSpeed = static_cast<float>(FVector::Dist2D(Was, GetActorLocation())) / FMath::Max(Dt, 0.001f) / 100.0f; // ayaklar gerçekten adım atar
		}
		if (GlideLeft <= 0.0f && StanceNow == EKofteStance::Free && PetLeft <= 0.0f)
		{
			GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
			GetCharacterMovement()->SetMovementMode(MOVE_Walking);
		}
	}
	if (PetLeft > 0.0f && (PetLeft -= Dt) <= 0.0f)
	{
		PetLeft = 0.0f;
		GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	}
	bool bShopNow = false;
	for (TActorIterator<AKofteShop> It(GetWorld()); It; ++It) bShopNow = It->IsInside(GetActorLocation()) || AKofteInterior::Contains(GetActorLocation());
	bInsideShop = bShopNow;
	UKofteAudio* Audio = UKofteAudio::Get(this);
	if (Audio) Audio->bInside = bInsideShop;

	if ((TrayTimer -= Dt) <= 0.0f) { TrayTimer = 0.1f; UpdateTray(); }
	TickTea(Dt);
	const bool bCarry = Tray->IsVisible() || bBall;
	const float Speed2D = StanceNow == EKofteStance::Riding ? RideStep : FMath::Max(GlideSpeed, static_cast<float>(GetVelocity().Size2D()) / 100.0f);
	TickEnergy(Dt, Speed2D);
	// Dükkânın içi dar: orada yürünür, depar düğmesi yalnızca koşturur. Hız bir anda değil, ivmeyle değişir
	const float WantPace = bCarry ? (bSprint || (bRun && !bInsideShop) ? CarryRunSpeed : CarryWalkSpeed) : bInsideShop ? (bSprint ? 340.0f : IndoorSpeed) : bSprint ? SprintSpeed : bRun ? RunSpeed : WalkSpeed;
	Pace = FMath::FInterpConstantTo(Pace, WantPace, Dt, WantPace > Pace ? 700.0f : 1100.0f);
	GetCharacterMovement()->MaxWalkSpeed = Pace;

	// kamera: içeride yaklaşır, koşarken hafif açılır
	if (!bFirst)
	{
		const float Goal = (bInsideShop ? FMath::Min(ArmWanted, IndoorCameraDistance) : ArmWanted) + 25.0f * FMath::Clamp((Speed2D - 2.2f) / 2.0f, 0.0f, 1.0f) + 30.0f * FMath::Clamp((Speed2D - 4.6f) / 2.0f, 0.0f, 1.0f);
		Arm->TargetArmLength = FMath::FInterpTo(Arm->TargetArmLength, RideArm > 0.0f ? RideArm + (ArmWanted - 270.0f) : Goal, Dt, 4.0f);
	}
	else TickEye(Dt);
	// Otururken, iş başında ve aletlerde gövde bakışla birlikte dönmez
	if (StanceNow != EKofteStance::Riding) bUseControllerRotationYaw = bFirst && GlideLeft <= 0.0f && PetLeft <= 0.0f && (StanceNow == EKofteStance::Free || StanceNow == EKofteStance::Phone);
	if (bFirst && StanceNow == EKofteStance::Seated && StandLock > 0.0f && Controller) // otururken bakış da oturulan yöne döner
	{
		FRotator R = Controller->GetControlRotation();
		R.Yaw += FMath::FindDeltaAngleDegrees(static_cast<float>(R.Yaw), GlideYaw) * (1.0f - FMath::Exp(-4.0f * Dt));
		Controller->SetControlRotation(R);
	}
	// Deparda görüş açısı genişler: hız hissi
	Camera->SetFieldOfView(FMath::FInterpTo(Camera->FieldOfView, (UKofteUserSettings::Get()->ViewAngle + (bFirst ? 14.0f : 0.0f)) + 9.0f * FMath::Clamp((Speed2D - 4.5f) / 2.1f, 0.0f, 1.0f), Dt, 5.0f));
	UpdateCloth(Dt);
	ShowHead(!bFirst && StanceNow != EKofteStance::Working); // birinci şahısta ve tezgâhta kendi kafası görünmez
	// Dar yerde kamera duvara dayanıp ensesine girerse karakter kendi oyuncusuna görünmez olur: ekranı saçı kapatmaz, tezgâhın önü görünür
	const double Near = FVector::Dist(Camera->GetComponentLocation(), GetActorLocation() + FVector(0, 0, EyeHeight - HalfHeight));
	const bool bSqueezed = !bFirst && StanceNow != EKofteStance::Working && Near < (GetMesh()->bOwnerNoSee ? 105.0 : 85.0);
	if (bSqueezed != static_cast<bool>(GetMesh()->bOwnerNoSee)) GetMesh()->SetOwnerNoSee(bSqueezed);

	UKofteAnimInstance* A = Anim();
	if (A)
	{
		A->SetMotion(Speed2D, GetCharacterMovement()->IsFalling(), bCarry);
		LookLeft = FMath::Max(0.0f, LookLeft - Dt);
		if (LookLeft > 0.0f) A->LookAt(LookPoint);
		else if (!bFirst && StanceNow == EKofteStance::Free && Controller) A->LookAt(GetActorLocation() + FVector(0, 0, 60) + Controller->GetControlRotation().Vector() * 400.0); // kameranın baktığı yere bakar
		else A->ClearLook();

		// uzun süre durursa çevresine bakınır
		IdleFor = Speed2D > 0.1f || StanceNow != EKofteStance::Free || bCarry ? 0.0f : IdleFor + Dt;
		if (IdleFor > 9.0f) { IdleFor = -6.0f; A->Play("IdleLook", false, 0.35f); }
		// Konuşma ve el sallama yürürken de sürer (bacaklar yürüyüşte kalır); bütün gövdeyi isteyen işler yürüyünce biter
		static const TSet<FName> OnTheMove = {FName("Talk1"), FName("Talk2"), FName("Wave"), FName("Cheer")};
		if (Speed2D > 0.4f && A->IsActing() && StanceNow == EKofteStance::Free && PetLeft <= 0.0f && GlideLeft <= 0.0f && StandLock <= 0.0f && A->ActionTime() > 0.35f && !OnTheMove.Contains(A->Action())) A->StopAction(0.2f);

		if (A->Steps() != LastSteps)
		{
			LastSteps = A->Steps();
			const UKofteGameSubsystem* Game = UKofteGameSubsystem::Get(this);
			const bool bWet = Game && Game->HasGame() && Game->Sim().Weather.Wetness > 0.35f;
			if (Audio) Audio->PlayAnyAt(bInsideShop ? TEXT("S_StepWood") : bWet ? TEXT("S_StepWet") : TEXT("S_StepConcrete"), 4, GetActorLocation() - FVector(0, 0, HalfHeight), Speed2D > 2.6f ? 1.0f : 0.7f);
		}
	}
	const FVector Local = GetActorTransform().InverseTransformPosition(LookPoint);
	FaceRig.Gaze(LookLeft > 0.0f ? FVector2f(FMath::Clamp(static_cast<float>(-Local.Y / FMath::Max(80.0, Local.X)), -1.0f, 1.0f), 0.0f) : FVector2f::ZeroVector);
	FaceRig.Tick(Dt);
}
