#pragma once
#include "Core/KofteTypes.h"
#include "Kofte/Energy.h"
#include "GameFramework/Character.h"
#include "People/KofteFace.h"
#include "KofteCharacter.generated.h"

class UCameraComponent;
class UKofteAnimInstance;
class USpringArmComponent;
class UStaticMeshComponent;

UENUM()
enum class EKofteStance : uint8 { Free, Seated, Working, Phone, Riding }; // Riding: salıncak ve kaydırak (World/KoftePlayground)

// Oyuncu karakteri: dükkân sahibi. Hareket, kamera (3./1. şahıs), oturma, tepsi taşıma, yüz ve bakış.
UCLASS()
class CIGKOFTECISIMULATOR_API AKofteCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	AKofteCharacter();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	struct FEyeSeen { double Up = 0.0, Ahead = 0.0, Near = 0.0, Hip = 0.0; } EyeSeen; // 1. şahıs, o karenin çizilen kamerası: ayaktan yükseklik, boynun önü, gövdeye uzaklık, kalça (cm); test okur
	int32 Rescues() const { return Rescued; } // sınırın dışından geri getirilme sayısı
	virtual void Landed(const FHitResult& Hit) override;
	virtual void CalcCamera(float Dt, FMinimalViewInfo& Out) override;

	void MoveInput(FVector2D Axis);
	void LookInput(FVector2D Degrees);
	void SetRunning(bool bInRun) { bRun = bInRun; }     // yürüme ya da koşma
	void SetSprint(bool bOn);                           // enerji yoksa açılmaz; bitince kendiliğinden kapanır
	void ToggleSprint() { SetSprint(!bSprint); }        // tuşa bir kez basınca açılır, bir daha basınca kapanır
	const Kofte::FEnergy& GetEnergy() const { return Energy; }
	void SetEnergy(float Level) { Energy.Now = FMath::Clamp(Level, 0.0f, 1.0f); } // test
	void SwimHard(bool bHard) { bEffort = bHard; }      // suda hızlı yüzüyor: o da yorar
	bool TakeExhausted() { const bool b = bGaveOut; bGaveOut = false; return b; } // enerji az önce bitti
	bool IsSprinting() const { return bSprint && StanceNow == EKofteStance::Free; }
	bool WantsSprint() const { return bSprint; }
	void TryJump();
	void Zoom(float Steps) { ArmWanted = FMath::Clamp(ArmWanted + Steps * 30.0f, 130.0f, 420.0f); }

	void SetFirstPerson(bool bInFirst);
	bool IsFirstPerson() const { return bFirst; }
	void Sit(const FVector& Seat, float PlanYaw);
	void Stand();
	void Work(const FVector& Root, float PlanYaw);  // tezgâh başına geç
	void UsePhone(bool bOn);
	// Oyun aleti: binişte gövdeyi KoftePlayground yürütür, inince verilen hızla (salıncaktan atlayınca havada) serbest kalır
	void BeginRide(FName Pose);
	void RidePose(FName Pose);
	void RideAt(const FVector& Root, const FQuat& Turn, float StepSpeed = 0.0f); // Root: ayak hizası; Turn: aktörün yönü
	void EndRide(const FVector& Velocity);
	void RideView(float Distance, float Eye) { RideArm = Distance; RideEye = Eye; } // sürerken kameranın uzaklığı ve 1. şahısta göz yüksekliği (ayaktan, cm)
	float TakeRideTurn() { const float V = RideTurn; RideTurn = 0.0f; return V; }   // sağa/sola, -1..1
	double LookedAt() const { return LastLook; }    // oyuncunun kamerayı son çevirdiği an
	float TakeRideInput() { const float V = RideAxis; RideAxis = 0.0f; return V; } // ileri/geri itiş, -1..1
	void StopGlide();                               // yarım kalan yer değiştirmeyi bırakır, çarpışmayı açar
	void PetCat(const FVector& Cat);                // kedinin yanına çömelip sırtını okşar; kedi oyuncuya yan durur
	bool IsPetting() const { return PetLeft > 0.0f; }
	FVector PalmLocation() const;                   // sağ avuç (test: el kediye değiyor mu)
	EKofteStance Stance() const { return StanceNow; }
	void DrinkTea();                                // elindeki bardaktan yudum yudum içer; yürürken ve otururken sürer, eli dolunca bekler
	bool IsDrinkingTea() const { return TeaLeft > 0.0f; }
	int32 Sips() const { return SipCount; }         // test: alınan yudum
	float GlassToMouth() const;                     // test: bardağın ağzı dudağa ne kadar yakın (cm); bardak görünmüyorsa büyük sayı

	void Gesture(FName Clip) ;                       // Interact, Serve, Bow, Wave, CashRegister...
	void Emote(EKofteFace Face, float Seconds) { FaceRig.Set(Face, Seconds); }
	void Speak(float Seconds) { FaceRig.Talk(Seconds); }
	void LookAtPoint(const FVector& World, float Seconds) { LookPoint = World; LookLeft = Seconds; }
	UKofteAnimInstance* Anim() const;
	bool bInsideShop = false;
	bool bBall = false;                             // elinde basket topu var: tepsi taşır gibi iki elle tutar
	FVector BallPlace(float Shot01) const;          // topun eldeki yeri; 0..1: şut sırasında ellerin arasında
	UCameraComponent* GetCamera() const { return Camera; }
	const UStaticMeshComponent* HandMesh() const { return HandProp; }

	// Blueprint'te (BP_Oyuncu) derlemeden değiştirilebilen ayarlar, cm ve sn
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Kofte") float WalkSpeed = 215.0f;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Kofte") float RunSpeed = 430.0f;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Kofte") float SprintSpeed = 680.0f;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Kofte") float IndoorSpeed = 215.0f;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Kofte") float CarryWalkSpeed = 165.0f;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Kofte") float CarryRunSpeed = 235.0f;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Kofte") float IndoorCameraDistance = 205.0f;

private:
	FVector Safe = FVector::ZeroVector;
	int32 Rescued = 0;
	float SafeIn = 0.0f;
	void UpdateTray();
	void TickTea(float Dt);
	FVector HeadPoint(const FVector& Rest) const;     // duruş pozundaki nokta (model uzayı) baş kemiğiyle taşınır
	FVector Mouth() const { return HeadPoint(FVector(0.0, 9.2, 137.9)); } // char_clips.py: önde 9,2 cm, yerden 137,9 cm
	void TickEye(float Dt);
	FVector EyeNow = FVector::ZeroVector;             // gözün aktöre göre yeri, yumuşatılmış
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Glass;
	float TeaLeft = 0.0f;
	int32 SipCount = 0;
	bool bGlassHeld = false;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USpringArmComponent> Arm;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UCameraComponent> Camera;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Tray;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> HandProp;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> TrayItems;
	UPROPERTY(Transient) FKofteFaceRig FaceRig;
	void ShowHead(bool bShow);
	EKofteStance StanceNow = EKofteStance::Free;
	void Glide(const FVector& To, float Seconds, float Yaw); // çarpışma kapalıyken yumuşakça yerine geçer
	void UpdateCloth(float Dt);
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Cloth;
	FVector ClothNow = FVector::ZeroVector, ClothVel = FVector::ZeroVector, BodyVel = FVector::ZeroVector, BodyAt = FVector::ZeroVector;
	FVector GlideFrom = FVector::ZeroVector, GlideTo = FVector::ZeroVector, SatFrom = FVector::ZeroVector;
	float GlideLeft = 0.0f, GlideTime = 0.0f, GlideYawFrom = 0.0f, GlideYaw = 0.0f, PetLeft = 0.0f, Pace = 215.0f;
	Kofte::FEnergy Energy;
	bool bEffort = false, bGaveOut = false;
	void TickEnergy(float Dt, float Speed2D);
	bool bFirst = false, bRun = false, bSprint = false, bHeadHidden = false;
	float RideAxis = 0.0f, RideTurn = 0.0f, RideStep = 0.0f, RideArm = 0.0f, RideEye = 0.0f;
	double LastLook = -100.0;
	float ArmWanted = 270.0f, LookLeft = 0.0f, TrayTimer = 0.0f, StandLock = 0.0f, IdleFor = 0.0f;
	int32 LastSteps = 0;
	uint32 TrayHash = 0;
	FVector LookPoint = FVector::ZeroVector;
};
