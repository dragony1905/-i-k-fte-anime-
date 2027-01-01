#pragma once
#include "Core/KofteTypes.h"
#include "GameFramework/Actor.h"
#include "People/KofteFace.h"
#include "KoftePerson.generated.h"

class UCapsuleComponent;
class UKofteAnimInstance;
class USkeletalMeshComponent;
class UStaticMeshComponent;

UENUM()
enum class EKofteAct : uint8 { Stand, LookMenu, Talk, Listen, Sit, Eat, SitPhone, Phone, Impatient, Carry, Cook, Register, Sweep };

// Kalabalık yöneticisinin her kare kişiye verdiği durum
struct FKofteActing
{
	FVector Pos = FVector::ZeroVector;
	float Yaw = 0.0f;           // aktör yaw'ı (önü +X)
	float Speed = 0.0f;         // m/sn
	EKofteAct Act = EKofteAct::Stand;
	EKofteFace Face = EKofteFace::Default;
	bool bLook = false, bUmbrella = false;
	FVector LookAt = FVector::ZeroVector;
};

// Müşteri, komşu ya da çalışan: karakter modeli + animasyon + yüz + elindeki eşya
UCLASS(NotPlaceable)
class CIGKOFTECISIMULATOR_API AKoftePerson : public AActor
{
	GENERATED_BODY()

public:
	AKoftePerson();
	void Become(int32 InKey, FName CharacterMesh);
	void Release();
	bool Wears(FName CharacterMesh) const { return Worn == CharacterMesh; }
	void Act(const FKofteActing& S, float Dt);
	void OneShot(FName Clip, float Blend = 0.18f);            // Bow, Happy, Angry, Wave...
	void Emote(EKofteFace Face, float Seconds) { Face_.Set(Face, Seconds); }
	void Speak(float Seconds) { Face_.Talk(Seconds); }
	void Sit(const FTransform& Car, const FVector& Hip, const FVector& HandR, const FVector& HandL, float Turn); // sürücü: gövdenin uzayında kalça ve bilekler; Turn: direksiyon, sola +
	void Hang(class UStaticMeshComponent* C, FName Bone, const FTransform& At, const FVector& Root) const; // çalgı: iskeletin dinlenme uzayındaki yeri kemiğe bağlanır
	void Perform(FName Clip);                                 // çalgı çalma, alkış: başka duruma geçene dek döner
	void Hold(FName MeshName);                                // sağ ele eşya; boş ad bırakır

	int32 Key = -1;
	EKofteAct Current = EKofteAct::Stand;
	FVector HeadLocation() const;
	float SizeScale() const;                                  // modelin boy çarpanı (characters.json)
	const USkeletalMeshComponent* BodyMesh() const { return Body; }
	float HeightCm = 165.0f;
	static bool IsSeat(EKofteAct A) { return A == EKofteAct::Sit || A == EKofteAct::Eat || A == EKofteAct::SitPhone; }
	const UStaticMeshComponent* HandMesh() const { return Hand; }
	const UStaticMeshComponent* UmbrellaMesh() const { return Umbrella; }
	uint32 LastUsedFrame = 0;

private:
	void Enter(EKofteAct Next);
	UPROPERTY(VisibleAnywhere) TObjectPtr<UCapsuleComponent> Capsule;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USkeletalMeshComponent> Body;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Hand;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Umbrella;
	UPROPERTY(Transient) FKofteFaceRig Face_;
	UPROPERTY(Transient) TObjectPtr<UKofteAnimInstance> Anim;
	FName HeldName, Worn, Doing;
	float OneShotLeft = 0.0f;
};
