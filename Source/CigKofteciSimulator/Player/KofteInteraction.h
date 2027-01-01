#pragma once
#include "Core/KofteTypes.h"
#include "Components/ActorComponent.h"
#include "KofteInteraction.generated.h"

class AKofteController;

UENUM()
enum class EKofteUse : uint8 { None, Greet, TakeOrder, Deliver, OfferTea, Pay, OpenShop, CloseShop, Wrap, Knead, Drinks, TeaPot, Storage, Office, Supplier, Sleep, Clean, Trash, Sit, Talk, Cat, Shrine, Feed, EnterStore, LeaveStore, Buy, Sell, Snack, Wash, Swing, Slide, GetOff, Drink, TakeBall, Aim, Shoot, DropBall, Roulette, Mice, Tip, Bus, KickAim, Kick, Drive, LeaveRide, Horn, Mend, HomeDoor, HomeEdit, HomeSleep, HomeMove, HomePut, HomeTurn, HomeCancel, Train, TrainInfo, Lounge, LoungeUp, Swim, VolleyPlay, VolleyHit, VolleyStop, DrinkTea };

struct FKofteTarget
{
	EKofteUse Use = EKofteUse::None;
	int32 Id = -1, Extra = 0;
	FVector At = FVector::ZeroVector;
	float Yaw = 0.0f;
	FText Title, Detail;
	FName Icon;
	double Score = 1e9;
};

// Oyuncunun yakınında ve baktığı yönde ne yapabileceğini bulur, seçileni yapar.
UCLASS()
class CIGKOFTECISIMULATOR_API UKofteInteraction : public UActorComponent
{
	GENERATED_BODY()

public:
	UKofteInteraction();
	virtual void TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Function) override;
	const TArray<FKofteTarget>& Targets() const { return Found; }   // en uygun ilk sırada, en fazla 3
	const FKofteTarget* Best() const { return Found.Num() ? &Found[0] : nullptr; }
	bool Use(int32 Index = 0);
	void SetHold(bool bInHold) { bHold = bInHold; }                 // temizlik gibi basılı tutulan işler
	float HoldProgress() const { return Clean01; }

private:
	void Scan();
	void ScanStore(const class AKofteInterior& In);
	void ScanHome(const class AKofteInterior& In);
	void Offer(EKofteUse Use, int32 Id, const FVector& At, double Radius, double Bias, const FText& Title, const FText& Detail, FName Icon, int32 Extra = 0, float Yaw = 0.0f);
	void Rank();
	void Perform(const FKofteTarget& T);
	AKofteController* Owner() const;
	TArray<FKofteTarget> Found;
	float Timer = 0.0f, Clean01 = 0.0f;
	bool bHold = false;
	int32 LastTip = -1;
	EKofteUse LastUse = EKofteUse::None; // art arda basış aynı işi ikinci kez yapmasın
	int32 LastId = -1;
	double LastAt = -10.0;
};
