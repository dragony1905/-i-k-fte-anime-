#include "People/KofteAnimInstance.h"
#include "Core/KofteAssets.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "AnimationRuntime.h"
#include "BonePose.h"
#include "Components/SkeletalMeshComponent.h"
#include "TwoBoneIK.h"

namespace
{
const FName BoneNeck("Neck"), BoneHead("Head"), Hair[FKofteAnimProxy::HairBones] = {FName("Ponytail1"), FName("Ponytail2"), FName("Ponytail3"), FName("Ponytail4"), FName("Ponytail5")};
// Bunların üstündeki her kemik (omurga, kollar, baş) jesti yürürken de oynar
const FName LegBones[10] = {FName("root"), FName("Hips"), FName("LeftUpperLeg"), FName("LeftLowerLeg"), FName("LeftFoot"), FName("LeftToes"), FName("RightUpperLeg"), FName("RightLowerLeg"), FName("RightFoot"), FName("RightToes")};
const FName Arm[2][3] = {{FName("RightUpperArm"), FName("RightLowerArm"), FName("RightHand")}, {FName("LeftUpperArm"), FName("LeftLowerArm"), FName("LeftHand")}};
const FName Leg[2][3] = {{FName("RightUpperLeg"), FName("RightLowerLeg"), FName("RightFoot")}, {FName("LeftUpperLeg"), FName("LeftLowerLeg"), FName("LeftFoot")}};
// Yürüyüş basamakları: klibin hızı (animations.json: root_speed_m_s) ve bir döngüsünün süresi. Aradaki hızlar iki komşu klibi karıştırır
struct FGait { FName Clip; float Speed, Cycle; };
const FGait Gaits[4] = {{FName("Walk"), 1.15f, 26.0f / 30.0f}, {FName("WalkBrisk"), 1.95f, 22.0f / 30.0f}, {FName("Run"), 3.4f, 20.0f / 30.0f}, {FName("Sprint"), 6.6f, 14.0f / 30.0f}};

float Damp(float Now, float Target, float Rate, float Dt) { return FMath::Lerp(Target, Now, FMath::Exp(-Rate * Dt)); }
} // namespace

bool FKofteAnimProxy::Evaluate(FPoseContext& Output)
{
	auto Mix = [this](bool bAction, FPoseContext& Into)
	{
		float Total = 0.0f;
		for (const FKofteSample& S : Samples)
		{
			if (!S.Seq || S.Weight <= 0.001f || S.bAction != bAction) continue;
			const FAnimExtractContext Extract(S.Time, false, FDeltaTimeRecord(), S.bLoop);
			if (Total <= 0.0f)
			{
				FAnimationPoseData Data(Into);
				S.Seq->GetAnimationPose(Data, Extract);
			}
			else
			{
				FPoseContext Other(Into);
				FAnimationPoseData OtherData(Other), Data(Into);
				S.Seq->GetAnimationPose(OtherData, Extract);
				FAnimationRuntime::BlendTwoPosesTogetherInPlace(Data, OtherData, Total / (Total + S.Weight));
			}
			Total += S.Weight;
		}
		return Total;
	};
	const float Ground = Mix(false, Output);
	if (Ground <= 0.0f)
	{
		if (Mix(true, Output) <= 0.0f)
		{
			Output.ResetToRefPose();
			return true;
		}
	}
	else if (ActionWeight > 0.001f)
	{
		// Jest gövdeye tam, yürürken bacaklara hiç uygulanmaz: konuşurken ya da el sallarken adımlar sürer
		FPoseContext Act(Output);
		if (Mix(true, Act) > 0.0f)
		{
			const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
			TArray<float> Weight;
			Weight.Init(ActionWeight, Output.Pose.GetNumBones());
			if (Legs > 0.001f)
				for (const FName& Name : LegBones)
				{
					const int32 I = Bones.GetPoseBoneIndexForBoneName(Name);
					if (I == INDEX_NONE) continue;
					const FCompactPoseBoneIndex C = Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(I));
					if (C.IsValid()) Weight[C.GetInt()] = ActionWeight * (1.0f - Legs);
				}
			FPoseContext Mixed(Output);
			FAnimationPoseData Walk(Output), Top(Act), Out(Mixed);
			FAnimationRuntime::BlendTwoPosesTogetherPerBone(Walk, Top, Weight, Out);
			Output.Pose = Mixed.Pose;
		}
	}

	const bool bLookOn = !Look.IsNearlyZero(0.2f), bSway = !Sway[0].IsNearlyZero(0.15f) || !Sway[HairBones - 1].IsNearlyZero(0.15f);
	if (!bLookOn && !bSway && HandWeight[0] <= 0.01f && HandWeight[1] <= 0.01f && FootWeight <= 0.01f && GripCurl <= 0.02f) return true;

	const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
	auto Index = [&Bones](FName Name)
	{
		const int32 I = Bones.GetPoseBoneIndexForBoneName(Name);
		return I == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(I));
	};
	FCSPose<FCompactPose> Pose;
	Pose.InitPose(Output.Pose);
	auto Rotate = [&Pose](FCompactPoseBoneIndex Bone, const FQuat& Q)
	{
		if (!Bone.IsValid()) return;
		FTransform T = Pose.GetComponentSpaceTransform(Bone);
		T.SetRotation((Q * T.GetRotation()).GetNormalized());
		Pose.LocalBlendCSBoneTransforms(MakeArrayView(TArray<FBoneTransform, TInlineAllocator<1>>{FBoneTransform(Bone, T)}), 1.0f);
	};
	// Model +Y'ye bakar: sağa/sola dönüş Z, yukarı/aşağı bakış X ekseni etrafında
	auto Turn = [](float YawDeg, float PitchDeg) { return FQuat(FVector::UnitZ(), FMath::DegreesToRadians(YawDeg)) * FQuat(FVector::UnitX(), FMath::DegreesToRadians(PitchDeg)); };

	if (bLookOn)
	{
		Rotate(Index(BoneNeck), Turn(Look.X * 0.4f, Look.Y * 0.35f));
		Rotate(Index(BoneHead), Turn(Look.X * 0.6f, Look.Y * 0.65f));
	}
	if (bSway)
	{
		for (int32 I = 0; I < HairBones; ++I) Rotate(Index(Hair[I]), Turn(Sway[I].X, Sway[I].Y)); // açılar birikir: uç, kökten çok savrulur
	}
	if (FootWeight > 0.01f) for (int32 F = 0; F < 2; ++F)
	{
		const FCompactPoseBoneIndex Upper = Index(Leg[F][0]), Lower = Index(Leg[F][1]), Foot = Index(Leg[F][2]);
		if (!Upper.IsValid() || !Lower.IsValid() || !Foot.IsValid()) continue;
		TArray<FBoneTransform, TInlineAllocator<3>> Chain = {
			FBoneTransform(Upper, Pose.GetComponentSpaceTransform(Upper)), FBoneTransform(Lower, Pose.GetComponentSpaceTransform(Lower)), FBoneTransform(Foot, Pose.GetComponentSpaceTransform(Foot))};
		const FVector Knee = Chain[0].Transform.GetLocation() + FVector(F == 0 ? -6.0 : 6.0, 70.0, 10.0); // diz öne bakar
		AnimationCore::SolveTwoBoneIK(Chain[0].Transform, Chain[1].Transform, Chain[2].Transform, Knee, FootTarget[F], false, 1.0, 1.0);
		Pose.LocalBlendCSBoneTransforms(Chain, FootWeight);
	}
	for (int32 H = 0; H < 2; ++H)
	{
		if (HandWeight[H] <= 0.01f) continue;
		const FCompactPoseBoneIndex Upper = Index(Arm[H][0]), Lower = Index(Arm[H][1]), Hand = Index(Arm[H][2]);
		if (!Upper.IsValid() || !Lower.IsValid() || !Hand.IsValid()) continue;
		TArray<FBoneTransform, TInlineAllocator<3>> Chain = {
			FBoneTransform(Upper, Pose.GetComponentSpaceTransform(Upper)), FBoneTransform(Lower, Pose.GetComponentSpaceTransform(Lower)), FBoneTransform(Hand, Pose.GetComponentSpaceTransform(Hand))};
		// Dirsek dışarı ve aşağı bakar
		const FVector Elbow = Chain[1].Transform.GetLocation() + FVector(H == 0 ? 20.0 : -20.0, -12.0, -18.0);
		FVector Target = HandTarget[H];
		FQuat Wrist = FQuat::Identity;
		const bool bGrip = H == 0 && GripTurn > 0.01f && !GripThumb.IsNearlyZero();
		if (bGrip)
		{
			const FVector Center = UKofteAnimInstance::GripCenter, Thumb = UKofteAnimInstance::GripThumb, Palm = UKofteAnimInstance::GripPalm;
			const FQuat Want = FRotationMatrix::MakeFromXZ(GripThumb, GripPalm).ToQuat() * FRotationMatrix::MakeFromXZ(Thumb, Palm).ToQuat().Inverse();
			Wrist = FQuat::Slerp(Chain[2].Transform.GetRotation(), Want, GripTurn).GetNormalized();
			Target -= Wrist.RotateVector(Center) * GripTurn;
		}
		AnimationCore::SolveTwoBoneIK(Chain[0].Transform, Chain[1].Transform, Chain[2].Transform, Elbow, Target, false, 1.0, 1.0);
		if (bGrip) Chain[2].Transform.SetRotation(Wrist);
		Pose.LocalBlendCSBoneTransforms(Chain, HandWeight[H]);
	}
	if (GripCurl > 0.02f) // parmaklar avuca doğru kapanır
	{
		const FCompactPoseBoneIndex Hand = Index("RightHand");
		if (Hand.IsValid())
		{
			const FQuat Turned = Pose.GetComponentSpaceTransform(Hand).GetRotation();
			const FVector Hinge = Turned.RotateVector(FVector::CrossProduct(FVector(0, -1, 0), FVector(0.8, 0.0, -0.6))).GetSafeNormal();
			static const FName Fingers[4][3] = {{"RightIndexProximal", "RightIndexIntermediate", "RightIndexDistal"}, {"RightMiddleProximal", "RightMiddleIntermediate", "RightMiddleDistal"}, {"RightRingProximal", "RightRingIntermediate", "RightRingDistal"}, {"RightLittleProximal", "RightLittleIntermediate", "RightLittleDistal"}};
			static const float Bend[3] = {46.0f, 52.0f, 30.0f};
			for (int32 F = 0; F < 4; ++F) for (int32 J = 0; J < 3; ++J) Rotate(Index(Fingers[F][J]), FQuat(Hinge, FMath::DegreesToRadians(Bend[J] * GripCurl)));
		}
	}
	FCSPose<FCompactPose>::ConvertComponentPosesToLocalPosesSafe(Pose, Output.Pose);
	return true;
}

void UKofteAnimInstance::NativeInitializeAnimation()
{
	Super::NativeInitializeAnimation();
	if (const USkeletalMeshComponent* Mesh = GetSkelMeshComponent())
	{
		LastPos = Mesh->GetComponentLocation();
		LastYaw = static_cast<float>(Mesh->GetComponentRotation().Yaw);
	}
}

UAnimSequence* UKofteAnimInstance::Find(FName Clip)
{
	if (const TObjectPtr<UAnimSequence>* Hit = Clips.Find(Clip)) return Hit->Get();
	UKofteAssets* Assets = UKofteAssets::Get(this);
	UAnimSequence* Seq = Assets ? Assets->Clip(Clip) : nullptr;
	Clips.Add(Clip, Seq);
	return Seq;
}

void UKofteAnimInstance::Play(FName Clip, bool bLoop, float Blend, float Rate, FName Then)
{
	if (Actions.Num() && Actions.Last().Name == Clip && Actions.Last().Target > 0.0f && bLoop) return; // zaten oynuyor
	if (!Find(Clip)) return;
	if (Actions.Num() >= 4) Actions.RemoveAt(0);
	FAction A;
	A.Name = Clip;
	A.Then = Then;
	A.Rate = Rate;
	A.bLoop = bLoop;
	A.Blend = 1.0f / FMath::Max(Blend, 0.01f);
	Actions.Add(A);
}

void UKofteAnimInstance::StopAction(float Blend)
{
	for (FAction& A : Actions)
	{
		A.Target = 0.0f;
		A.Blend = 1.0f / FMath::Max(Blend, 0.01f);
	}
}

void UKofteAnimInstance::Add(TArray<FKofteSample, TInlineAllocator<10>>& Out, FName Clip, double Time, float Weight, bool bLoop, bool bAction)
{
	const UAnimSequence* Seq = Weight > 0.001f ? Find(Clip) : nullptr;
	if (!Seq) return;
	const double Length = FMath::Max(static_cast<double>(Seq->GetPlayLength()), 0.01);
	Out.Add({Seq, bLoop ? FMath::Fmod(FMath::Max(Time, 0.0), Length) : FMath::Clamp(Time, 0.0, Length), Weight, bLoop, bAction});
}

void UKofteAnimInstance::NativeUpdateAnimation(float Dt)
{
	Super::NativeUpdateAnimation(Dt);
	const USkeletalMeshComponent* Mesh = GetSkelMeshComponent();
	if (!Mesh) return;
	FKofteAnimProxy& Proxy = GetProxyOnGameThread<FKofteAnimProxy>();
	Proxy.Samples.Reset();

	// --- yürüyüş: Idle/Walk/Run hız oranıyla karışır, adımlar aynı evrede kalır
	SmoothSpeed = Damp(SmoothSpeed, Speed, 10.0f, Dt);
	CarryBlend = Damp(CarryBlend, bCarry ? 1.0f : 0.0f, 8.0f, Dt);
	AirBlend = Damp(AirBlend, bAir ? 1.0f : 0.0f, bAir ? 14.0f : 18.0f, Dt);
	const float Move = FMath::Clamp(SmoothSpeed / (Gaits[0].Speed * 0.55f), 0.0f, 1.0f);
	int32 G = 0;
	while (G < 2 && SmoothSpeed > Gaits[G + 1].Speed) ++G;
	const float Upper = FMath::Clamp((SmoothSpeed - Gaits[G].Speed) / (Gaits[G + 1].Speed - Gaits[G].Speed), 0.0f, 1.0f);
	// Ayak yere kaymadan bassın: döngü hızı = gidilen yol / karışımın bir döngüde aldığı yol
	const float StrideFree = FMath::Lerp(Gaits[G].Speed * Gaits[G].Cycle, Gaits[G + 1].Speed * Gaits[G + 1].Cycle, Upper), StrideCarry = Gaits[0].Speed * Gaits[0].Cycle;
	const float NextPhase = Phase + SmoothSpeed / FMath::Lerp(StrideFree, StrideCarry, CarryBlend) * Dt;
	if (SmoothSpeed > 0.3f && !bAir) StepCount += FMath::FloorToInt(NextPhase * 2.0f - 0.08f) - FMath::FloorToInt(Phase * 2.0f - 0.08f);
	Phase = FMath::Frac(NextPhase);
	IdleTime += Dt;

	float Base = 1.0f; // üstteki eylemlerden kalan ağırlık
	TArray<float, TInlineAllocator<4>> ActionWeight;
	for (int32 I = Actions.Num() - 1; I >= 0; --I)
	{
		FAction& A = Actions[I];
		const UAnimSequence* Seq = Find(A.Name);
		const double Length = Seq ? Seq->GetPlayLength() : 0.0;
		A.Time += Dt * A.Rate;
		if (!A.bLoop && A.Target > 0.0f && A.Time >= Length - (A.Then.IsNone() ? 0.22 : 0.0))
		{
			if (!A.Then.IsNone() && I == Actions.Num() - 1)
			{
				const FName Next = A.Then;
				A.Then = NAME_None;
				Play(Next, true, 0.12f);
				ActionWeight.Reset(); // liste değişti: bu karede eski ağırlıklarla devam
				Base = 1.0f;
				I = Actions.Num();
				continue;
			}
			if (I == Actions.Num() - 1) { A.Target = 0.0f; A.Blend = 1.0f / 0.22f; }
		}
		A.Weight = FMath::FInterpConstantTo(A.Weight, A.Target, Dt, A.Blend);
		const float W = FMath::SmoothStep(0.0f, 1.0f, A.Weight) * Base;
		ActionWeight.Add(W);
		Base -= W;
	}
	Proxy.ActionWeight = 1.0f - Base;
	LegsNow = Proxy.ActionWeight > 0.001f ? Move * (1.0f - AirBlend) : 0.0f;
	Proxy.Legs = LegsNow;
	if (Base > 0.001f || LegsNow > 0.001f) // eylem bütün gövdeyi kaplıyorsa yürüyüş klipleri hiç okunmaz
	{
		const float Free = (1.0f - CarryBlend) * (1.0f - AirBlend), Carry = CarryBlend * (1.0f - AirBlend);
		Add(Proxy.Samples, "Idle", IdleTime, (1.0f - Move) * Free, true);
		Add(Proxy.Samples, "CarryIdle", IdleTime, (1.0f - Move) * Carry, true);
		Add(Proxy.Samples, Gaits[G].Clip, Phase * Gaits[G].Cycle, Move * (1.0f - Upper) * Free, true);
		Add(Proxy.Samples, Gaits[G + 1].Clip, Phase * Gaits[G + 1].Cycle, Move * Upper * Free, true);
		Add(Proxy.Samples, "CarryWalk", Phase * Gaits[0].Cycle, Move * Carry, true);
		Add(Proxy.Samples, "JumpLoop", IdleTime, AirBlend, true);
	}
	for (int32 I = Actions.Num() - 1, K = 0; I >= 0 && K < ActionWeight.Num(); --I, ++K) Add(Proxy.Samples, Actions[I].Name, Actions[I].Time, ActionWeight[K], Actions[I].bLoop, true);
	Actions.RemoveAll([](const FAction& A) { return A.Target <= 0.0f && A.Weight <= 0.0f; });
	// Dönen klip ya da ayağa kalkış bütün gövdeyi kaplayınca altında kalanlar biter: yoksa kalkma klibi sönerken altındaki oturma yeniden görünür, kişi havada otururdu
	for (int32 I = Actions.Num() - 1; I > 0; --I)
	{
		if (Actions[I].Weight < 1.0f || (!Actions[I].bLoop && Actions[I].Name != FName("StandUp"))) continue;
		Actions.RemoveAt(0, I);
		break;
	}

	// --- bakış: hedef yönü bileşen uzayında (model +Y'ye bakar)
	FVector2f Want = FVector2f::ZeroVector;
	if (bLook)
	{
		const FVector Local = Mesh->GetComponentTransform().InverseTransformPosition(LookTarget) - FVector(0, 0, 145);
		const float YawDeg = FMath::RadiansToDegrees(FMath::Atan2(static_cast<float>(-Local.X), static_cast<float>(Local.Y)));
		const float PitchDeg = FMath::RadiansToDegrees(FMath::Atan2(static_cast<float>(Local.Z), static_cast<float>(Local.Size2D())));
		if (FMath::Abs(YawDeg) < 110.0f) Want = FVector2f(FMath::Clamp(YawDeg, -62.0f, 62.0f), FMath::Clamp(PitchDeg, -32.0f, 28.0f));
	}
	LookNow.X = Damp(LookNow.X, Want.X, 6.0f, Dt);
	LookNow.Y = Damp(LookNow.Y, Want.Y, 6.0f, Dt);
	Proxy.Look = LookNow;

	// --- el hedefi (tezgâhta parmağı izler)
	for (int32 H = 0; H < 2; ++H)
	{
		ReachNow[H] = Damp(ReachNow[H], ReachWeight[H], 12.0f, Dt);
		Proxy.HandWeight[H] = ReachNow[H];
		Proxy.HandTarget[H] = Mesh->GetComponentTransform().InverseTransformPosition(ReachWorld[H]);
	}

	TreadNow = Damp(TreadNow, TreadWeight, 12.0f, Dt);
	Proxy.FootWeight = TreadNow;
	for (int32 F = 0; F < 2; ++F) Proxy.FootTarget[F] = Mesh->GetComponentTransform().InverseTransformPosition(TreadWorld[F]);

	if (!HoldThumb.IsNearlyZero()) { LastThumb = HoldThumb; LastPalm = HoldPalm; }
	CurlNow = Damp(CurlNow, HoldCurl, 16.0f, Dt);
	TurnNow = Damp(TurnNow, HoldThumb.IsNearlyZero() ? 0.0f : 1.0f, 14.0f, Dt);
	Proxy.GripCurl = CurlNow;
	Proxy.GripTurn = TurnNow;
	Proxy.GripThumb = Mesh->GetComponentTransform().InverseTransformVectorNoScale(LastThumb).GetSafeNormal();
	Proxy.GripPalm = Mesh->GetComponentTransform().InverseTransformVectorNoScale(LastPalm).GetSafeNormal();

	// --- saç: beş halkalı yay zinciri. Hızlanma, dönüş ve adım sarsıntısı kökten girer, her halka bir öncekini gecikmeyle izler
	const FVector Pos = Mesh->GetComponentLocation();
	const float Yaw = static_cast<float>(Mesh->GetComponentRotation().Yaw);
	if (Dt > KINDA_SMALL_NUMBER)
	{
		const float H = FMath::Min(Dt, 0.033f);
		const FTransform& Frame = Mesh->GetComponentTransform();
		const FVector World = ((Pos - LastPos) / Dt).GetClampedToMaxSize(900.0);
		const FVector Vel = Frame.InverseTransformVectorNoScale(World), Acc = Frame.InverseTransformVectorNoScale((World - LastVel) / Dt).GetClampedToMaxSize(2600.0);
		LastVel = FMath::Lerp(LastVel, World, 0.5);
		const float TurnRate = FMath::Clamp(FMath::FindDeltaAngleDegrees(LastYaw, Yaw) / Dt, -540.0f, 540.0f);
		const float Step = SmoothSpeed > 0.4f && !bAir ? FMath::Min(SmoothSpeed, 6.6f) : 0.0f;
		FVector2f Pull(FMath::Clamp(-TurnRate * 0.055f + static_cast<float>(Vel.X) * 0.03f + static_cast<float>(Acc.X) * 0.006f + Step * 0.9f * FMath::Sin(UE_TWO_PI * Phase), -30.0f, 30.0f),
			FMath::Clamp(-static_cast<float>(Vel.Y) * 0.036f - static_cast<float>(Acc.Y) * 0.008f - static_cast<float>(Vel.Z) * 0.05f + Step * 0.8f * FMath::Sin(2.0f * UE_TWO_PI * Phase), -34.0f, 26.0f));
		// Gövde öne yatınca (yüzme) saç tepede dik durmaz: dünyanın aşağısına doğru sarkar. Ayakta bu pay sıfırdır
		Pull.Y += 30.0f * static_cast<float>(Frame.InverseTransformVectorNoScale(FVector::DownVector).Y);
		for (int32 I = 0; I < FKofteAnimProxy::HairBones; ++I)
		{
			const float Stiff = 120.0f - 16.0f * I, Drag = 11.0f - 1.3f * I; // uca doğru gevşer: durunca birkaç kez salınıp söner
			const FVector2f Goal = Pull * (I == 0 ? 0.42f : 0.40f);
			SwayVel[I] += ((Goal - SwayNow[I]) * Stiff - SwayVel[I] * Drag) * H;
			SwayNow[I] += SwayVel[I] * H;
			SwayNow[I] = FVector2f(FMath::Clamp(SwayNow[I].X, -22.0f, 22.0f), FMath::Clamp(SwayNow[I].Y, -22.0f, 18.0f));
			Pull = FMath::Lerp(Pull, SwayNow[I] / 0.41f, 0.65f); // sonraki halka bunu izler
		}
	}
	for (int32 I = 0; I < FKofteAnimProxy::HairBones; ++I) Proxy.Sway[I] = SwayNow[I];
	LastPos = Pos;
	LastYaw = Yaw;
}
