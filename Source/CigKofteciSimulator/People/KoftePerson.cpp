#include "People/KoftePerson.h"
#include "Core/KofteAssets.h"
#include "People/KofteAnimInstance.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/SkeletalMesh.h"
#include "Camera/PlayerCameraManager.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/StaticMesh.h"

// Bütün kişiler aynı iskeleti paylaşır; boy farkı Data/characters.json içindeki ölçekle verilir
static float CharacterScale(FName Mesh)
{
	static TMap<FName, float> Scales;
	if (Scales.IsEmpty())
	{
		Scales.Add(NAME_None, 1.0f);
		const TSharedPtr<FJsonObject> Root = UKofteAssets::LoadJson(TEXT("characters"));
		const TSharedPtr<FJsonObject>* List = nullptr;
		if (Root && Root->TryGetObjectField(TEXT("characters"), List)) for (const auto& C : (*List)->Values) Scales.Add(FName(*FString(C.Key)), static_cast<float>(C.Value->AsObject()->GetNumberField(TEXT("scale"))));
	}
	const float* S = Scales.Find(Mesh);
	return S ? *S : 1.0f;
}

AKoftePerson::AKoftePerson()
{
	PrimaryActorTick.bCanEverTick = false; // kalabalık yöneticisi günceller
	Capsule = CreateDefaultSubobject<UCapsuleComponent>("Capsule");
	Capsule->InitCapsuleSize(19.0f, 80.0f);
	Capsule->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Capsule->SetCollisionObjectType(ECC_Pawn);
	Capsule->SetCollisionResponseToAllChannels(ECR_Ignore);
	Capsule->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	Capsule->SetCanEverAffectNavigation(false);
	RootComponent = Capsule;

	Body = CreateDefaultSubobject<USkeletalMeshComponent>("Body");
	Body->SetupAttachment(Capsule);
	Body->SetRelativeLocationAndRotation(FVector(0, 0, -80), FRotator(0, -90, 0)); // model önü +Y, aktör önü +X
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetAnimInstanceClass(UKofteAnimInstance::StaticClass());
	Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
	Body->bEnableUpdateRateOptimizations = true; // uzaktakiler daha seyrek hesaplanır
	Body->SetGenerateOverlapEvents(false);

	Hand = CreateDefaultSubobject<UStaticMeshComponent>("Hand");
	Hand->SetupAttachment(Body); // model gelince ele bağlanır (Become)
	Hand->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Hand->SetVisibility(false);
	Umbrella = CreateDefaultSubobject<UStaticMeshComponent>("Umbrella");
	Umbrella->SetupAttachment(Body); // model gelince ele bağlanır (Become)
	Umbrella->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Umbrella->SetVisibility(false);
}

void AKoftePerson::Become(int32 InKey, FName CharacterMesh)
{
	Key = InKey;
	Worn = CharacterMesh;
	Current = EKofteAct::Stand;
	Doing = NAME_None;
	OneShotLeft = 0.0f;
	UKofteAssets* Assets = UKofteAssets::Get(this);
	USkeletalMesh* Mesh = Assets ? Assets->Character(CharacterMesh) : nullptr;
	if (!Mesh && Assets) Mesh = Assets->Character("SK_Player"); // müşteri modeli yoksa oyun yine çalışır
	if (Body->GetSkeletalMeshAsset() != Mesh)
	{
		Body->EmptyOverrideMaterials(); // önceki kişinin yüzü ve kumaşı kalmasın
		Body->SetSkeletalMeshAsset(Mesh);
		Hand->AttachToComponent(Body, FAttachmentTransformRules::KeepRelativeTransform, "RightHand");
		Umbrella->AttachToComponent(Body, FAttachmentTransformRules::KeepRelativeTransform, "RightHand");
		Umbrella->SetRelativeLocationAndRotation(UKofteAnimInstance::GripCenter, FRotationMatrix::MakeFromZX(UKofteAnimInstance::GripThumb, UKofteAnimInstance::GripPalm).Rotator()); // sapın ortası avucun içinde, çubuk başparmak yönünde
		FString Short = CharacterMesh.ToString();
		Short.RemoveFromStart(TEXT("SK_"));
		Face_.Init(Body, Mesh && Mesh->GetFName() == "SK_Player" ? TEXT("Player") : Short);
		const float Scale = CharacterScale(CharacterMesh);
		Body->SetRelativeScale3D(FVector(Scale));
		if (Mesh) HeightCm = FMath::Clamp(static_cast<float>(Mesh->GetImportedBounds().GetBox().GetSize().Z), 90.0f, 200.0f) * Scale;
	}
	// Kumaş tonu kişiye göre: aynı model farklı renk giyer
	for (int32 I = 0; Mesh && I < Mesh->GetMaterials().Num(); ++I)
	{
		if (!Mesh->GetMaterials()[I].MaterialSlotName.ToString().EndsWith(TEXT("_Body"))) continue;
		if (UMaterialInstanceDynamic* Cloth = Body->CreateDynamicMaterialInstance(I)) Cloth->SetScalarParameterValue("Hue", InKey % 4 == 0 ? 0.0f : 0.38f * FMath::Sin(static_cast<float>(InKey) * 2.4f));
	}
	Anim = Cast<UKofteAnimInstance>(Body->GetAnimInstance());
	if (Anim)
	{
		Anim->StopAction(0.0f);
		Anim->Reach(0, FVector::ZeroVector, 0.0f);
		Anim->Hold(0.0f);
		Anim->SetCrowdPhase(static_cast<float>(InKey % 17) * 0.61f); // herkes aynı anda nefes almasın
	}
	if (Assets) Umbrella->SetStaticMesh(Assets->Mesh(FName(*FString::Printf(TEXT("SM_UmbrellaOpen%c"), TCHAR('A' + FMath::Max(InKey, 0) % 3)))));
	Umbrella->SetVisibility(false);
	Body->SetCastShadow(true);
	Hand->SetCastShadow(true);
	Umbrella->SetCastShadow(true);
	Hold(NAME_None);
	Face_.Set(EKofteFace::Default);
	SetActorHiddenInGame(false);
	SetActorEnableCollision(true);
}

void AKoftePerson::Release()
{
	Key = -1;
	SetActorHiddenInGame(true);
	SetActorEnableCollision(false);
}

void AKoftePerson::Hold(FName MeshName)
{
	if (HeldName == MeshName) return;
	HeldName = MeshName;
	UKofteAssets* Assets = UKofteAssets::Get(this);
	UStaticMesh* Mesh = MeshName.IsNone() || !Assets ? nullptr : Assets->Mesh(MeshName);
	Hand->SetStaticMesh(Mesh);
	Hand->SetVisibility(Mesh != nullptr);
	if (MeshName == FName("SM_PhoneHand")) Hand->SetRelativeTransform(UKofteAnimInstance::PhoneInHand());
	else Hand->SetRelativeLocationAndRotation(UKofteAnimInstance::GripCenter, FRotationMatrix::MakeFromZ(UKofteAnimInstance::GripThumb).Rotator());
}

// SitIdle klibinde kök, oturağın 37 cm önünde ve 45 cm altında; kalça oturağın 5,5 cm üstünde (KofteVehicles ile aynı)
void AKoftePerson::Sit(const FTransform& Car, const FVector& Hip, const FVector& HandR, const FVector& HandL, float Turn)
{
	const double Scale = CharacterScale(Worn);
	if (Current != EKofteAct::Sit)
	{
		Current = EKofteAct::Sit;
		if (Anim) Anim->Play("SitIdle", true, 0.0f);
		SetActorEnableCollision(false);
		for (UPrimitiveComponent* C : {static_cast<UPrimitiveComponent*>(Body), static_cast<UPrimitiveComponent*>(Hand), static_cast<UPrimitiveComponent*>(Umbrella)}) C->SetCastShadow(false); // gövdenin gölgesi içinde kalır
	}
	const FQuat Way = Car.GetRotation() * FQuat(FVector::UpVector, UE_HALF_PI); // aracın önü +Y, aktörün önü +X
	SetActorLocationAndRotation(Car.TransformPosition(Hip + FVector(0.0, 37.0 * Scale, 80.0 - 50.5 * Scale)), Way);
	if (!Anim) return;
	Anim->SetMotion(0.0f, false, false);
	Anim->Reach(0, Car.TransformPosition(HandR), 1.0f);
	Anim->Reach(1, Car.TransformPosition(HandL), 1.0f);
	Anim->LookAt(Car.TransformPosition(Hip + FVector(FMath::Clamp(Turn, -1.2f, 1.2f) * 500.0, 1000.0, 62.0))); // döneceği yere bakar
}

void AKoftePerson::OneShot(FName Clip, float Blend)
{
	if (!Anim) return;
	if (IsSeat(Current)) return; // otururken ayakta oynanan klipler kullanılmaz
	Anim->Play(Clip, false, Blend);
	OneShotLeft = 1.8f;
}

void AKoftePerson::Hang(UStaticMeshComponent* C, FName Bone, const FTransform& At, const FVector& Root) const
{
	const USkeletalMesh* M = Body->GetSkeletalMeshAsset();
	if (!C || !M) return;
	const FReferenceSkeleton& Ref = M->GetRefSkeleton();
	FQuat Turn = FQuat::Identity;
	for (int32 I = Ref.FindBoneIndex(Bone); I != INDEX_NONE; I = Ref.GetParentIndex(I)) Turn = Ref.GetRefBonePose()[I].GetRotation() * Turn;
	const FQuat Back = Turn.Inverse(); // kemiğin dinlenme duruşu; konum ortak iskeletinki (Root), boy farkı kemikle gelir
	C->AttachToComponent(Body, FAttachmentTransformRules::KeepRelativeTransform, Bone);
	C->SetRelativeTransform(FTransform(Back * At.GetRotation(), Back.RotateVector(At.GetLocation() - Root)));
}

void AKoftePerson::Perform(FName Clip)
{
	if (!Anim || Doing == Clip) return;
	Doing = Clip;
	Clip.IsNone() ? Anim->StopAction(0.4f) : Anim->Play(Clip, true, 0.4f);
}

void AKoftePerson::Enter(EKofteAct Next)
{
	const bool bWasSeated = IsSeat(Current), bSeat = IsSeat(Next);
	Current = Next;
	if (!Anim) return;
	if (bWasSeated && !bSeat) { Anim->Play("StandUp", false, 0.15f); return; }
	switch (Next)
	{
	case EKofteAct::LookMenu: Anim->Play("LookMenu", true, 0.35f); break;
	case EKofteAct::Talk: Anim->Play(Key % 2 ? "Talk1" : "Talk2", true, 0.3f); break;
	case EKofteAct::Listen: Anim->Play("IdleLook", true, 0.4f); break;
	case EKofteAct::Sit: bWasSeated ? Anim->Play("SitIdle", true, 0.3f) : Anim->Play("SitDown", false, 0.2f, 1.0f, "SitIdle"); break;
	case EKofteAct::Eat: bWasSeated ? Anim->Play("SitEat", true, 0.3f) : Anim->Play("SitDown", false, 0.2f, 1.0f, "SitEat"); break;
	case EKofteAct::SitPhone: bWasSeated ? Anim->Play("SitPhone", true, 0.4f) : Anim->Play("SitDown", false, 0.2f, 1.0f, "SitPhone"); break;
	case EKofteAct::Phone: Anim->Play("PhoneIdle", true, 0.4f); break;
	case EKofteAct::Impatient: Anim->Play("WaitImpatient", true, 0.3f); break;
	case EKofteAct::Cook: Anim->Play("WrapSpread", true, 0.3f); break;
	case EKofteAct::Register: Anim->Play("CashRegister", true, 0.3f); break;
	default: Anim->StopAction(0.3f); break;
	}
}

void AKoftePerson::Act(const FKofteActing& S, float Dt)
{
	const FVector Now = GetActorLocation(), Goal = S.Pos + FVector(0, 0, 80);
	const bool bJump = FVector::DistSquared2D(Now, Goal) > FMath::Square(250.0);
	const float YawNow = static_cast<float>(GetActorRotation().Yaw);
	const float Turn = bJump ? S.Yaw : YawNow + FMath::FindDeltaAngleDegrees(YawNow, S.Yaw) * (1.0f - FMath::Exp(-9.0f * Dt));
	SetActorLocationAndRotation(Goal, FRotator(0, Turn, 0));

	OneShotLeft -= Dt;
	const bool bWalking = S.Speed > 0.12f;
	const EKofteAct Want = bWalking && S.Act != EKofteAct::Carry && S.Act != EKofteAct::Phone ? EKofteAct::Stand : S.Act;
	if (Want != Current && (OneShotLeft <= 0.0f || bWalking)) Enter(Want);
	if (Anim)
	{
		Anim->SetMotion(S.Speed, false, S.Act == EKofteAct::Carry);
		S.bLook ? Anim->LookAt(S.LookAt) : Anim->ClearLook();
	}
	const FVector Local = GetActorTransform().InverseTransformPosition(S.LookAt);
	Face_.Gaze(S.bLook ? FVector2f(FMath::Clamp(static_cast<float>(-Local.Y / FMath::Max(80.0, Local.X)), -1.0f, 1.0f), 0.0f) : FVector2f::ZeroVector);
	if (S.Act == EKofteAct::Talk) Face_.Talk(0.2f);
	Face_.Set(S.Face);
	Face_.Tick(Dt);

	if (S.Act == EKofteAct::Eat) Hold("SM_DurumPaper");
	else if (Current == EKofteAct::Phone || (Current == EKofteAct::SitPhone && Anim && Anim->Action() == FName("SitPhone"))) Hold("SM_PhoneHand");
	else Hold(NAME_None);
	// uzaktaki kişinin gölgesi haritaya girmez; ayağının altındaki temas lekesi kalır. Arada pay var: sınırda yanıp sönmesin
	if (const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0))
	{
		const double Far = FVector::Dist2D(Cam->GetCameraLocation(), Goal);
		const bool bCasts = Body->CastShadow ? Far < 2800.0 : Far < 2400.0;
		if (bCasts != static_cast<bool>(Body->CastShadow)) for (UPrimitiveComponent* C : {static_cast<UPrimitiveComponent*>(Body), static_cast<UPrimitiveComponent*>(Hand), static_cast<UPrimitiveComponent*>(Umbrella)}) C->SetCastShadow(bCasts);
	}
	if (Umbrella->IsVisible() != S.bUmbrella)
	{
		Umbrella->SetVisibility(S.bUmbrella);
		if (!S.bUmbrella && Anim) { Anim->Reach(0, GetActorLocation(), 0.0f); Anim->Hold(0.0f); }
	}
	if (S.bUmbrella && Anim) // sapı sağ el göğüs hizasında kavrar; çubuk başın üstüne doğru hafif yatar, adımla ve rüzgârla oynar
	{
		const float Size = HeightCm / 165.0f, Time = static_cast<float>(GetWorld()->GetTimeSeconds()) + static_cast<float>(Key % 13), Gait = FMath::Clamp(S.Speed, 0.0f, 2.0f);
		const float Low = IsSeat(Current) ? 38.0f : 0.0f;
		const FTransform& Me = GetActorTransform();
		const FVector Grip(21.0, 15.0, 107.0 * Size - 80.0 - Low + 0.6 * Gait * FMath::Sin(Time * 11.0f));
		const FVector Shaft = FVector(-0.16 + 0.02 * FMath::Sin(Time * 1.3f) + 0.012 * Gait * FMath::Sin(Time * 5.5f), -0.10 + 0.025 * FMath::Sin(Time * 0.9f), 1.0).GetSafeNormal();
		Anim->Reach(0, Me.TransformPosition(Grip), 1.0f);
		Anim->Hold(0.9f, Me.TransformVectorNoScale(Shaft), Me.TransformVectorNoScale(FVector(-0.25, -1.0, 0.0).GetSafeNormal())); // avuç içe, bedene bakar
	}
}

float AKoftePerson::SizeScale() const { return CharacterScale(Worn); }

FVector AKoftePerson::HeadLocation() const
{
	const bool bSeated = IsSeat(Current);
	return GetActorLocation() + FVector(0, 0, HeightCm - 80.0f + 14.0f - (bSeated ? 38.0f : 0.0f));
}
