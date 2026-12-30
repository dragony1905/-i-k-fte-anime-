#pragma once
#include "Kofte/Synth.h"
#include "Sound/SoundWaveProcedural.h"
#include <atomic>
#include "KofteSynth.generated.h"

// Çekirdekteki ortam sentezini (yağmur, rüzgâr, buzdolabı, salon, musluk) motorun ses akışına bağlar. Örnekler ses iş parçacığında üretilir;
// oyun yalnızca hedef düzeyleri yazar.
UCLASS()
class CIGKOFTECISIMULATOR_API UKofteSynthWave : public USoundWaveProcedural
{
	GENERATED_BODY()

public:
	UKofteSynthWave(const FObjectInitializer& Init);
	virtual int32 OnGeneratePCMAudio(TArray<uint8>& OutAudio, int32 NumSamples) override;
	void Set(const Kofte::FAmbienceTarget& T, float Gain);
	int64 Generated() const { return Made.load(std::memory_order_relaxed); }

private:
	std::atomic<float> Level[6]{};
	std::atomic<int64> Made{0};
	Kofte::FAmbienceSynth Synth{20261230u};
	TArray<float> Mix;
};
