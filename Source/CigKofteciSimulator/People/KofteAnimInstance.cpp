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
const FName BoneNeck("Neck"), BoneHead("Head"), Hair[3] = {FName("Ponytail1"), FName("Ponytail2"), FName("Ponytail3")};
const FName Arm[2][3] = {{FName("RightUpperArm"), FName("RightLowerArm"), FName("RightHand")}, {FName("LeftUpperArm"), FName("LeftLowerArm"), FName("LeftHand")}};
constexpr float WalkSpeed = 1.15f, RunSpeed = 3.4f; // kliplerin hızı (animations.json: root_speed_m_s)
constexpr float WalkLength = 26.0f / 30.0f, RunLength = 20.0f / 30.0f;

float Damp(float Now, float Target, float Rate, float Dt) { return FMath::Lerp(Target, Now, FMath::Exp(-Rate * Dt)); }
} // namespace

bool FKofteAnimProxy::Evaluate(FPoseContext& Output)
{
	float Total = 0.0f;
	for (const FKofteSample& S : Samples)
	{
		if (!S.Seq || S.Weight <= 0.001f) continue;
		const FAnimExtractContext Extract(S.Time, false, FDeltaTimeRecord(), S.bLoop);
		if (Total <= 0.0f)
		{
			FAnimationPoseData Data(Output);
			S.Seq->GetAnimationPose(Data, Extract);
		}
		else
		{
			FPoseContext Other(Output);
			FAnimationPoseData OtherData(Other), Data(Output);
			S.Seq->GetAnimationPose(OtherData, Extract);
			FAnimationRuntime::BlendTwoPosesTogetherInPlace(Data, OtherData, Total / (Total + S.Weight));
		}
		Total += S.Weight;
	}
	if (Total <= 0.0f)
	{
		Output.ResetToRefPose();
		return true;
	}

	const bool bLookOn = !Look.IsNearlyZero(0.2f), bSway = !Sway.IsNearlyZero(0.2f);
	if (!bLookOn && !bSway && HandWeight[0] <= 0.01f && HandWeight[1] <= 0.01f) return true;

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
		for (int32 I = 0; I < 3; ++I) Rotate(Index(Hair[I]), Turn(Sway.X * (0.35f + 0.2f * I), Sway.Y * (0.35f + 0.2f * I)));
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
		AnimationCore::SolveTwoBoneIK(Chain[0].Transform, Chain[1].Transform, Chain[2].Transform, Elbow, HandTarget[H], false, 1.0, 1.0);
		Pose.LocalBlendCSBoneTransforms(Chain, HandWeight[H]);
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

void UKofteAnimInstance::Add(TArray<FKofteSample, TInlineAllocator<10>>& Out, FName Clip, double Time, float Weight, bool bLoop)
{
	const UAnimSequence* Seq = Weight > 0.001f ? Find(Clip) : nullptr;
	if (!Seq) return;
	const double Length = FMath::Max(static_cast<double>(Seq->GetPlayLength()), 0.01);
	Out.Add({Seq, bLoop ? FMath::Fmod(FMath::Max(Time, 0.0), Length) : FMath::Clamp(Time, 0.0, Length), Weight, bLoop});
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
	const float Move = FMath::Clamp(SmoothSpeed / (WalkSpeed * 0.55f), 0.0f, 1.0f);
	const float Run = FMath::Clamp((SmoothSpeed - 1.75f) / (RunSpeed * 0.85f - 1.75f), 0.0f, 1.0f) * (1.0f - 0.8f * CarryBlend);
	const float CyclesWalk = SmoothSpeed / WalkSpeed / WalkLength, CyclesRun = SmoothSpeed / RunSpeed / RunLength;
	const float NextPhase = Phase + FMath::Lerp(CyclesWalk, CyclesRun, Run) * Dt;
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
	Add(Proxy.Samples, "Idle", IdleTime, Base * (1.0f - Move) * (1.0f - CarryBlend) * (1.0f - AirBlend), true);
	Add(Proxy.Samples, "CarryIdle", IdleTime, Base * (1.0f - Move) * CarryBlend * (1.0f - AirBlend), true);
	Add(Proxy.Samples, "Walk", Phase * WalkLength, Base * Move * (1.0f - Run) * (1.0f - CarryBlend) * (1.0f - AirBlend), true);
	Add(Proxy.Samples, "CarryWalk", Phase * WalkLength, Base * Move * (1.0f - Run) * CarryBlend * (1.0f - AirBlend), true);
	Add(Proxy.Samples, "Run", Phase * RunLength, Base * Move * Run * (1.0f - AirBlend), true);
	Add(Proxy.Samples, "JumpLoop", IdleTime, Base * AirBlend, true);
	for (int32 I = Actions.Num() - 1, K = 0; I >= 0 && K < ActionWeight.Num(); --I, ++K) Add(Proxy.Samples, Actions[I].Name, Actions[I].Time, ActionWeight[K], Actions[I].bLoop);
	Actions.RemoveAll([](const FAction& A) { return A.Target <= 0.0f && A.Weight <= 0.0f; });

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

	// --- saç: hızlanınca ve dönünce geride kalır
	const FVector Pos = Mesh->GetComponentLocation();
	const float Yaw = static_cast<float>(Mesh->GetComponentRotation().Yaw);
	if (Dt > KINDA_SMALL_NUMBER)
	{
		const FVector Vel = Mesh->GetComponentTransform().InverseTransformVectorNoScale((Pos - LastPos) / Dt).GetClampedToMaxSize(600.0);
		const float TurnRate = FMath::Clamp(FMath::FindDeltaAngleDegrees(LastYaw, Yaw) / Dt, -360.0f, 360.0f);
		const FVector2f Target(FMath::Clamp(-TurnRate * 0.07f + static_cast<float>(Vel.X) * 0.05f, -26.0f, 26.0f), FMath::Clamp(-static_cast<float>(Vel.Y) * 0.055f - static_cast<float>(Vel.Z) * 0.05f, -30.0f, 24.0f));
		// yay: hafif salınımla yerine oturur
		SwayVel += (FVector(Target.X - SwayNow.X, Target.Y - SwayNow.Y, 0.0) * 90.0 - SwayVel * 11.0) * FMath::Min(Dt, 0.033f);
		SwayNow += FVector2f(static_cast<float>(SwayVel.X), static_cast<float>(SwayVel.Y)) * FMath::Min(Dt, 0.033f);
	}
	Proxy.Sway = SwayNow;
	LastPos = Pos;
	LastYaw = Yaw;
}
