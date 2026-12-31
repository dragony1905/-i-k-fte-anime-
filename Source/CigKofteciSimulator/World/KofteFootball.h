#pragma once
#include "GameFramework/Actor.h"
#include "Kofte/Play.h"
#include "KofteFootball.generated.h"

class AKofteCharacter;
class AKoftePerson;
class UStaticMeshComponent;

// Okul yolundaki mini futbol sahası: top sürülür, güç göstergesiyle vurulur; sahaya girince kaleye bir öğrenci geçer.
// Kaleler yerleşimden okunur (SM_MiniKale); topun ve kalecinin kuralları Kofte/Play.h içindedir.
UCLASS(NotPlaceable)
class CIGKOFTECISIMULATOR_API AKofteFootball : public AActor
{
	GENERATED_BODY()

public:
	AKofteFootball();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	static AKofteFootball* Get(const UObject* Context);
	bool IsReady() const { return Goals.size() >= 2 && BallPart; }
	bool BallNear(const FVector& Me, FVector& At) const;
	bool Aiming() const { return bAim; }
	float Power() const { return Aim01; }
	void StartAim() { bAim = true; Aim01 = 0.0f; bRise = true; }
	void Kick(AKofteCharacter* Hero);
	int32 Scored() const { return Made; }
	int32 Saved() const { return Stopped; }
	Kofte::FVec2 BallAt() const { return {Ball.Pos.X, Ball.Pos.Y}; }
	const std::vector<Kofte::FGoal>& Nets() const { return Goals; }
	bool HasKeeper() const { return KeeperIn >= 0; }

private:
	void Refresh();
	void Centre();
	std::vector<Kofte::FGoal> Goals;
	Kofte::FKickBall Ball;
	Kofte::FKeeper Keeper;
	Kofte::FVec2 Low, High, Shot;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> BallPart;
	UPROPERTY(Transient) TObjectPtr<AKoftePerson> Boy;
	TWeakObjectPtr<AKofteCharacter> Kicker;
	int32 KeeperIn = -1, Made = 0, Stopped = 0, Streak = 0;
	float Timer = 0.0f, Aim01 = 0.0f, KickIn = 0.0f, KickPower = 0.0f, Back = 0.0f, Roll = 0.0f, Joy = 0.0f;
	bool bAim = false, bRise = true, bLive = false;
};
