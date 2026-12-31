#pragma once
#include "Core/KofteTypes.h"
#include "Subsystems/WorldSubsystem.h"
#include "KofteAudio.generated.h"

class UAudioComponent;
class UKofteSynthWave;
class USoundAttenuation;
class USoundWave;

// Sesin tek kapısı: kısa sesler, konumlu sesler, ortam katmanları ve sahneye göre değişen müzik.
// Hangi sesin ne kadar çalınacağı Data/audio.json içindedir.
UCLASS()
class CIGKOFTECISIMULATOR_API UKofteAudio : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UKofteAudio* Get(const UObject* Context);
	virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override { return Type == EWorldType::Game || Type == EWorldType::PIE; }
	virtual void OnWorldBeginPlay(UWorld& World) override;
	virtual void Deinitialize() override;
	virtual void Tick(float Dt) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UKofteAudio, STATGROUP_Tickables); }

	void Play(FName Sound, float Volume = 1.0f, float Pitch = 1.0f);
	void PlayAt(FName Sound, const FVector& At, float Volume = 1.0f, bool bFar = false);
	void PlayAny(const TCHAR* Prefix, int32 Count, float Volume = 1.0f); // S_KofteSquish + 1..3
	void PlayAnyAt(const TCHAR* Prefix, int32 Count, const FVector& At, float Volume = 1.0f);
	void Loop(FName Sound, float Volume);   // hedef düzey; 0 olunca yumuşakça susar
	UAudioComponent* Hang(FName Sound, bool bFar);          // bir yerde süren ses (sokak müzisyeni); çağıran konumlar ve susturur
	float Level(FName Sound) const { return Volume(Sound); }
	void SetMenu(bool bInMenu) { bMenu = bInMenu; }
	void Water(float Volume) { Sink = Volume; } // akan musluk; çalışırken üretilir (Audio/KofteSynth)
	const UKofteSynthWave* Synth() const { return Ambience; }
	bool bInside = false;                   // oyuncu dükkânın içinde mi

private:
	struct FLoop { TObjectPtr<UAudioComponent> Player; float Now = 0.0f, Target = 0.0f; };
	void OnEvent(const Kofte::FEvent& E);
	float Gain(FName Sound) const { const float* G = Gains.Find(Sound); return G ? *G : 0.7f; }
	float Volume(FName Sound) const;
	void HushLater(UAudioComponent* Player, const USoundWave* W) const;
	void Voice(int32 VisitId, const TCHAR* Mood);

	UPROPERTY(Transient) TMap<FName, TObjectPtr<UAudioComponent>> Players; // toplayıcıya karşı
	UPROPERTY(Transient) TObjectPtr<UKofteSynthWave> Ambience;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> AmbiencePlayer;
	UPROPERTY(Transient) TObjectPtr<USoundAttenuation> Near;
	UPROPERTY(Transient) TObjectPtr<USoundAttenuation> Far;
	TMap<FName, FLoop> Loops;
	TMap<FName, float> Gains;
	TSet<FName> MusicNames, AmbientNames;
	FName Song;
	float Sink = 0.0f, Inside = 0.0f, ThunderIn = 20.0f;
	bool bMenu = true;
};
