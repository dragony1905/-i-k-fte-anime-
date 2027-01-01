#pragma once
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "KofteAnimInstance.generated.h"

class UAnimSequence;

// Bir karede örneklenecek klip
struct FKofteSample
{
	const UAnimSequence* Seq = nullptr;
	double Time = 0.0;
	float Weight = 0.0f;
	bool bLoop = true;
	bool bAction = false;     // jest, oturma, çalışma: yürüyüş katmanının üstüne biner
};

// Pozu iş parçacığında hesaplar: klipleri karıştırır, başı hedefe çevirir, eli tezgâhtaki noktaya uzatır, saçı savurur.
USTRUCT()
struct FKofteAnimProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()
	FKofteAnimProxy() = default;
	explicit FKofteAnimProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

	TArray<FKofteSample, TInlineAllocator<10>> Samples;
	FVector2f Look = FVector2f::ZeroVector;           // derece: sağa/sola, yukarı/aşağı
	FVector HandTarget[2] = {FVector::ZeroVector, FVector::ZeroVector}; // 0 sağ, 1 sol (bileşen uzayı)
	float HandWeight[2] = {0.0f, 0.0f};
	FVector FootTarget[2] = {FVector::ZeroVector, FVector::ZeroVector}; // 0 sağ, 1 sol bilek (bileşen uzayı)
	float FootWeight = 0.0f;
	FVector GripThumb = FVector::ZeroVector, GripPalm = FVector::ZeroVector; // sağ el: başparmağın ve avcun baktığı yön (bileşen uzayı)
	float GripCurl = 0.0f, GripTurn = 0.0f;           // parmakların kapanması; bileğin eşyaya göre dönmesi
	static constexpr int32 HairBones = 5;
	FVector2f Sway[HairBones] = {};                   // saçın her halkasının geride kalması (derece)
	float ActionWeight = 0.0f, Legs = 0.0f;           // eylemin ağırlığı; yürürken bacakların ne kadarı yürüyüşte kalsın

protected:
	virtual bool Evaluate(FPoseContext& Output) override;
};

// AnimBlueprint gerektirmeyen animasyon denetleyicisi (oyuncu, müşteri, komşu, çalışan ortak kullanır).
UCLASS(transient, NotBlueprintable)
class CIGKOFTECISIMULATOR_API UKofteAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	virtual void NativeInitializeAnimation() override;
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

	void SetMotion(float SpeedMetersPerSecond, bool bInAir, bool bCarrying) { Speed = SpeedMetersPerSecond; bAir = bInAir; bCarry = bCarrying; }
	// Klibi yürüyüşün üstüne geçirir. bLoop değilse bitince Then'e (varsa) ya da yürüyüşe döner.
	void Play(FName Clip, bool bLoop, float Blend = 0.2f, float Rate = 1.0f, FName Then = NAME_None);
	void StopAction(float Blend = 0.25f);
	FName Action() const { return Actions.Num() ? Actions.Last().Name : FName(); }
	bool IsActing() const { return Actions.Num() > 0 && Actions.Last().Target > 0.0f; }
	float ActionTime() const { return Actions.Num() ? static_cast<float>(Actions.Last().Time) : 0.0f; }

	void LookAt(const FVector& World) { LookTarget = World; bLook = true; }
	void ClearLook() { bLook = false; }
	void Reach(int32 Hand, const FVector& World, float Weight) { ReachWorld[Hand] = World; ReachWeight[Hand] = Weight; }
	void Tread(const FVector& Right, const FVector& Left, float Weight) { TreadWorld[0] = Right; TreadWorld[1] = Left; TreadWeight = Weight; } // ayak bilekleri (pedal)
	// Sağ el eşyayı kavrar. Yön verilirse (dünya) bilek döner ve Reach'in hedefi bilek değil, avucun içi olur
	void Hold(float Curl, const FVector& Thumb = FVector::ZeroVector, const FVector& Palm = FVector::ZeroVector) { HoldCurl = Curl; HoldThumb = Thumb; HoldPalm = Palm; }
	// animations.json -> sockets.grip_r (Unreal'da Y ters): tutulan eşyanın merkezi, başparmak ve avuç yönü, el kemiği uzayında
	static inline const FVector GripCenter = FVector(2.81, -6.21, -2.92), GripThumb = FVector(-0.6, 0.0, -0.8), GripPalm = FVector(0.8, 0.0, -0.6);
	// sockets.phone_r: telefon modelinin yukarısı +Z, ekranı +Y; ekran avucun baktığı yöne bakar
	static FTransform PhoneInHand() { return FTransform(FRotationMatrix::MakeFromZY(FVector(-0.3964, -0.7507, -0.5285), GripPalm).ToQuat(), FVector(1.49, -7.88, -3.6)); }
	void SetCrowdPhase(float Seconds) { IdleTime = Seconds; }
	float MotionSpeed() const { return SmoothSpeed; }
	float LegWeight() const { return LegsNow; } // test: jest sırasında bacaklar yürüyüşte mi
	int32 Steps() const { return StepCount; } // yere basan ayak sayısı (ses için)

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FKofteAnimProxy(this); }
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override { delete InProxy; }

private:
	struct FAction { FName Name, Then; double Time = 0.0; float Rate = 1.0f, Weight = 0.0f, Target = 1.0f, Blend = 5.0f; bool bLoop = false; };
	UAnimSequence* Find(FName Clip);
	void Add(TArray<FKofteSample, TInlineAllocator<10>>& Out, FName Clip, double Time, float Weight, bool bLoop, bool bAction = false);

	UPROPERTY(Transient) TMap<FName, TObjectPtr<UAnimSequence>> Clips; // toplayıcıya karşı tutulur
	TArray<FAction, TInlineAllocator<4>> Actions;
	float Speed = 0.0f, SmoothSpeed = 0.0f, CarryBlend = 0.0f, AirBlend = 0.0f, IdleTime = 0.0f, Phase = 0.0f, LegsNow = 0.0f;
	int32 StepCount = 0;
	bool bAir = false, bCarry = false, bLook = false;
	FVector LookTarget = FVector::ZeroVector, ReachWorld[2] = {FVector::ZeroVector, FVector::ZeroVector}, LastPos = FVector::ZeroVector, LastVel = FVector::ZeroVector;
	FVector2f LookNow = FVector2f::ZeroVector, SwayNow[FKofteAnimProxy::HairBones] = {}, SwayVel[FKofteAnimProxy::HairBones] = {};
	FVector HoldThumb = FVector::ZeroVector, HoldPalm = FVector::ZeroVector, LastThumb = FVector::UpVector, LastPalm = FVector::ForwardVector;
	float HoldCurl = 0.0f, CurlNow = 0.0f, TurnNow = 0.0f;
	FVector TreadWorld[2] = {FVector::ZeroVector, FVector::ZeroVector};
	float TreadWeight = 0.0f, TreadNow = 0.0f;
	float ReachWeight[2] = {0.0f, 0.0f}, ReachNow[2] = {0.0f, 0.0f}, LastYaw = 0.0f;
};
