#pragma once
#include "Core/KofteTypes.h"
#include "GameFramework/Character.h"
#include "People/KofteFace.h"
#include "KofteCharacter.generated.h"

class UCameraComponent;
class UKofteAnimInstance;
class USpringArmComponent;
class UStaticMeshComponent;

UENUM()
enum class EKofteStance : uint8 { Free, Seated, Working, Phone };

// Oyuncu karakteri: dükkân sahibi. Hareket, kamera (3./1. şahıs), oturma, tepsi taşıma, yüz ve bakış.
UCLASS()
class CIGKOFTECISIMULATOR_API AKofteCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	AKofteCharacter();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	int32 Rescues() const { return Rescued; } // sınırın dışından geri getirilme sayısı
	virtual void Landed(const FHitResult& Hit) override;

	void MoveInput(FVector2D Axis);
	void LookInput(FVector2D Degrees);
	void SetRunning(bool bInRun) { bRun = bInRun; }
	void TryJump();
	void Zoom(float Steps) { ArmWanted = FMath::Clamp(ArmWanted + Steps * 30.0f, 130.0f, 420.0f); }

	void SetFirstPerson(bool bInFirst);
	bool IsFirstPerson() const { return bFirst; }
	void Sit(const FVector& Seat, float PlanYaw);
	void Stand();
	void Work(const FVector& Root, float PlanYaw);  // tezgâh başına geç
	void UsePhone(bool bOn);
	EKofteStance Stance() const { return StanceNow; }

	void Gesture(FName Clip) ;                       // Interact, Serve, Bow, Wave, CashRegister...
	void Emote(EKofteFace Face, float Seconds) { FaceRig.Set(Face, Seconds); }
	void Speak(float Seconds) { FaceRig.Talk(Seconds); }
	void LookAtPoint(const FVector& World, float Seconds) { LookPoint = World; LookLeft = Seconds; }
	UKofteAnimInstance* Anim() const;
	bool bInsideShop = false;
	UCameraComponent* GetCamera() const { return Camera; }

	// Blueprint'te (BP_Oyuncu) derlemeden değiştirilebilen ayarlar, cm ve sn
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Kofte") float WalkSpeed = 175.0f;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Kofte") float RunSpeed = 420.0f;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Kofte") float CarryWalkSpeed = 165.0f;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Kofte") float CarryRunSpeed = 235.0f;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Kofte") float IndoorCameraDistance = 205.0f;

private:
	FVector Safe = FVector::ZeroVector;
	int32 Rescued = 0;
	float SafeIn = 0.0f;
	void UpdateTray();
	UPROPERTY(VisibleAnywhere) TObjectPtr<USpringArmComponent> Arm;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UCameraComponent> Camera;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Tray;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> HandProp;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> TrayItems;
	UPROPERTY(Transient) FKofteFaceRig FaceRig;
	void ShowHead(bool bShow);
	EKofteStance StanceNow = EKofteStance::Free;
	bool bFirst = false, bRun = false, bHeadHidden = false;
	float ArmWanted = 270.0f, LookLeft = 0.0f, TrayTimer = 0.0f, StandLock = 0.0f, IdleFor = 0.0f;
	int32 LastSteps = 0;
	uint32 TrayHash = 0;
	FVector LookPoint = FVector::ZeroVector;
};
