#pragma once
#include "Kofte/Types.h"
#include <array>
#include <cstdint>

namespace Kofte
{
// Çalışma anında üretilen ortam sesi: dosya yok, döngü yok. Hedefler oyundan gelir (0..1), geçişler örnek örnek yumuşatılır.
struct FAmbienceTarget { float Rain = 0, Wind = 0, Fridge = 0, Room = 0, Sink = 0; };

class KOFTECORE_API FAmbienceSynth
{
public:
	static constexpr int32_t Rate = 32000;
	explicit FAmbienceSynth(uint32_t Seed = 1);
	// Frames x 2 kanal, iç içe (sol, sağ), -1..1
	void Render(const FAmbienceTarget& Target, float* Out, int32_t Frames);

private:
	struct FFilter { float Low = 0, Band = 0; void Step(float In, float F, float Damp) { Low += F * Band; const float High = In - Low - Damp * Band; Band += F * High; } };
	struct FPink { float A = 0, B = 0, C = 0; float Step(float W) { A = 0.99765f * A + W * 0.0990460f; B = 0.96300f * B + W * 0.2965164f; C = 0.57000f * C + W * 1.0526913f; return (A + B + C + W * 0.1848f) * 0.22f; } };
	struct FDrop { float Phase = 0, Step = 0, Rise = 0, Amp = 0, Decay = 0, Left = 0, Right = 0; }; // damla: içine hava kabarcığı hapsolmuş su, tizleşen kısa çınlama
	float White() { Noise ^= Noise << 13; Noise ^= Noise >> 17; Noise ^= Noise << 5; return static_cast<float>(static_cast<int32_t>(Noise)) * 4.6566129e-10f; }
	float Unit() { return 0.5f + 0.5f * White(); }
	void Drop(float Amp, float LoMm, float HiMm);

	uint32_t Noise;
	FAmbienceTarget Now;
	std::array<FPink, 2> Air;
	std::array<FFilter, 2> Hiss, Body, Rumble, Gust, Whistle, Fan, Pour;
	std::array<FDrop, 40> Drops;
	size_t NextDrop = 0;
	std::array<float, 5> Hum{};
	float Breath = 0.5f, BreathTo = 0.5f, BreathIn = 0;
};
} // namespace Kofte
