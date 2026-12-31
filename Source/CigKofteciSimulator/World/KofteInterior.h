#pragma once
#include "Core/KofteTypes.h"
#include "GameFramework/Actor.h"
#include "KofteInterior.generated.h"

class AKofteCharacter;
class AKoftePerson;
class UKofteGameSubsystem;
class UPointLightComponent;
class UStaticMeshComponent;

// Komşu dükkânların içi ve oyuncunun evi. Aynı anda yalnızca girilen oda kurulur (haritanın 200 m güneyinde); çıkınca her şeyi gizlenir.
// Oda, eşyalar ve satılanların yeri Data/interiors.json'dan gelir (Tools/Blender/interiors.py).
UCLASS(NotPlaceable)
class CIGKOFTECISIMULATOR_API AKofteInterior : public AActor
{
	GENERATED_BODY()

public:
	struct FSpot { Kofte::EGood Good; FVector At; };

	AKofteInterior();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float Dt) override;

	static AKofteInterior* Get(const UObject* Context);
	static bool Contains(const FVector& World);              // odanın kurulduğu bölge
	static bool Door(Kofte::EStore S, FVector& At, float& Yaw); // sokaktaki kapının önü ve kapıya bakan yön
	static FText Hours(Kofte::EStore S);
	static bool HomeDoor(FVector& At, float& Yaw);

	bool Enter(Kofte::EStore S, AKofteCharacter* Hero);
	void Leave(AKofteCharacter* Hero);                        // Hero yoksa yalnızca oda kapanır
	bool Inside() const { return bIn; }

	// Oyuncunun evi: aynı odada, satın alınan eşyalarla kurulur; çalışanı ve müşterisi yoktur
	bool EnterHome(AKofteCharacter* Hero);
	bool IsHome() const { return bIn && bHome; }
	static FTransform FurnitureAt(Kofte::EFurniture Kind, Kofte::FVec2 At, int32 Yaw); // dünyadaki yeri
	// Yerleştirme: eşya bakılan yere, 10 cm'lik ızgaraya oturarak taşınır
	bool BeginMove(int32 Uid);
	bool PutMove(FText& Why);                                 // uymuyorsa Why nedenini söyler
	void TurnMove() { MoveTurn = (MoveTurn + 1) % 4; }
	void CancelMove() { Moving = -1; }
	int32 MovingUid() const { return Moving; }
	bool MoveFits() const { return bMoveOk; }
	FText MoveHint() const { return MoveWhy; }

	Kofte::EStore Store() const { return Now; }
	const TArray<FSpot>& Spots() const { return Goods; }
	FVector ExitAt() const;
	FVector ClerkAt() const { return ClerkSpot; }
	int32 ClerkId() const { return ClerkNow; }                // tezgâhtaki komşu; kendi çalışanıysa -1
	AKoftePerson* Clerk() const { return Staff; }
	AKoftePerson* Find(int32 Resident) const;
	int32 Shoppers() const { return ShopperNow.Num(); }
	int32 Pieces() const { return Used; }
	bool Piece(FName Mesh, FTransform& Out) const;            // kurulu odadaki eşyanın dünyadaki yeri
	FLinearColor Glow() const { return Light; }               // odanın ışık rengi

private:
	struct FPiece { FName Mesh; Kofte::FVec3 At; float Yaw = 0.0f, Scale = 1.0f; bool bSolid = true; };
	struct FStand { Kofte::FVec2 At; float Yaw = 0.0f; };
	struct FRoom { TArray<FPiece> Pieces; TArray<TPair<Kofte::EGood, Kofte::FVec3>> Goods; FStand Clerk; TArray<FStand> Guests; FLinearColor Light = FLinearColor::White; };
	void Load();
	static bool DoorAt(const char* Node, FVector& At, float& Yaw);
	void Show(const TArray<FPiece>& Pieces);                  // havuzdaki parçaları odaya dizer
	void Arrive(AKofteCharacter* Hero);                       // lambalar yanar, oyuncu kapının içine konur
	void TickHome();
	uint32 HomeHash() const;
	void Refresh();                                           // çalışan ve müşteriler
	void Reset();
	void Put(AKoftePerson* P, const FStand& S, float Dt, bool bStaff);
	FRoom Rooms[Kofte::NumStores];
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Pool;
	UPROPERTY(Transient) TArray<TObjectPtr<UPointLightComponent>> Lamps;
	UPROPERTY(Transient) TObjectPtr<AKoftePerson> Staff;
	UPROPERTY(Transient) TArray<TObjectPtr<AKoftePerson>> Guests;
	UPROPERTY(Transient) TObjectPtr<UKofteGameSubsystem> Game;
	TArray<FSpot> Goods;
	TArray<int32> ShopperNow;
	FVector ClerkSpot = FVector::ZeroVector;
	FLinearColor Light = FLinearColor::White;
	Kofte::EStore Now = Kofte::EStore::Market;
	int32 ClerkNow = -1, Used = 0;
	float RefreshIn = 0.0f;
	bool bIn = false, bHome = false;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Ghost; // taşınan eşya
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Pad;   // tabanının altındaki işaret: yeşil uyar, kırmızı uymaz
	int32 Moving = -1, MoveTurn = 0;
	Kofte::FVec2 MoveAt;
	bool bMoveOk = false;
	FText MoveWhy;
	uint32 Built = 0;
};
