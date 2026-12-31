#pragma once
#include "Core/KofteTypes.h"
#include "Kofte/Traffic.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Tickable.h"
#include "KofteGameSubsystem.generated.h"

DECLARE_MULTICAST_DELEGATE_OneParam(FOnKofteEvent, const Kofte::FEvent&);

// Oyun çekirdeğinin (Kofte::FGameSim) Unreal'daki sahibi: zamanı ilerletir, olayları dağıtır, kaydeder ve yükler.
UCLASS()
class CIGKOFTECISIMULATOR_API UKofteGameSubsystem : public UGameInstanceSubsystem, public FTickableGameObject
{
	GENERATED_BODY()

public:
	static UKofteGameSubsystem* Get(const UObject* Context);
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	virtual void Tick(float DeltaTime) override;
	virtual bool IsTickable() const override { return Game.IsValid(); }
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UKofteGameSubsystem, STATGROUP_Tickables); }
	virtual UWorld* GetTickableGameObjectWorld() const override;

	void NewGame(uint64 Seed = 0);
	bool LoadGame();
	bool SaveGame();
	bool HasSave() const;
	bool HasGame() const { return Game.IsValid(); }
	Kofte::FGameSim& Sim() { return *Game; }
	const Kofte::FGameSim& Sim() const { return *Game; }

	bool IsRunning() const { return bRunning; }
	void SetRunning(bool bInRunning) { bRunning = bInRunning && Game.IsValid(); }
	float Speed = 1.0f;                       // 1 normal, gece/sabah hızlandırma ve testler için
	// Son sabit adım ile sonraki arasındaki oran (0..1): görsel katman konumları bununla yumuşatır.
	float Alpha() const { return FMath::Clamp(Accumulator / StepSeconds, 0.0f, 1.0f); }
	static constexpr float StepSeconds = 0.1f;

	Kofte::FTraffic Roads;                    // araçlar ve ışıkların saati (World/KofteTraffic ilerletir); kaydedilmez

	FOnKofteEvent OnEvent;
	FSimpleMulticastDelegate OnBeforeStep;    // eski konumlar saklanır
	FSimpleMulticastDelegate OnAfterStep;
	FSimpleMulticastDelegate OnReset;         // yeni oyun ya da kayıt yüklendi

	void Flush();                             // bekleyen olayları hemen dağıt (komutlardan sonra)

private:
	void OnBackground();
	TUniquePtr<Kofte::FGameSim> Game;
	bool bRunning = false;
	float Accumulator = 0.0f;
	FDelegateHandle BackgroundHandle;
};
