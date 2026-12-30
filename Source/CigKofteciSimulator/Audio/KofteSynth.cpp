#include "Audio/KofteSynth.h"

UKofteSynthWave::UKofteSynthWave(const FObjectInitializer& Init) : Super(Init)
{
	SetSampleRate(Kofte::FAmbienceSynth::Rate);
	NumChannels = 2;
	Duration = INDEFINITELY_LOOPING_DURATION;
	SoundGroup = SOUNDGROUP_Default;
	bLooping = false;
}

void UKofteSynthWave::Set(const Kofte::FAmbienceTarget& T, float Gain)
{
	const float V[6] = {T.Rain, T.Wind, T.Fridge, T.Room, T.Sink, Gain};
	for (int32 I = 0; I < 6; ++I) Level[I].store(V[I], std::memory_order_relaxed);
}

int32 UKofteSynthWave::OnGeneratePCMAudio(TArray<uint8>& OutAudio, int32 NumSamples)
{
	const int32 Frames = NumSamples / 2;
	if (Frames <= 0) return 0;
	auto V = [this](int32 I) { return Level[I].load(std::memory_order_relaxed); };
	Mix.SetNumUninitialized(Frames * 2, EAllowShrinking::No);
	Synth.Render({V(0), V(1), V(2), V(3), V(4)}, Mix.GetData(), Frames);
	const int32 At = OutAudio.AddUninitialized(Frames * 2 * static_cast<int32>(sizeof(int16)));
	int16* Out = reinterpret_cast<int16*>(OutAudio.GetData() + At);
	const float Gain = V(5) * 32767.0f;
	for (int32 I = 0; I < Frames * 2; ++I) Out[I] = static_cast<int16>(FMath::Clamp(Mix[I] * Gain, -32767.0f, 32767.0f));
	Made.fetch_add(Frames, std::memory_order_relaxed);
	return OutAudio.Num() / static_cast<int32>(sizeof(int16));
}
