#include "Kofte/Synth.h"
#include <cmath>

namespace Kofte
{
namespace
{
constexpr float Tau = 6.2831853f;
float Coef(float Hz) { return 2.0f * std::sin(0.5f * Tau * Hz / static_cast<float>(FAmbienceSynth::Rate)); }
} // namespace

FAmbienceSynth::FAmbienceSynth(uint32_t Seed) : Noise(Seed * 2654435761u | 1u) {}

void FAmbienceSynth::Drop(float Amp, float LoMm, float HiMm)
{
	FDrop& D = Drops[NextDrop];
	NextDrop = (NextDrop + 1) % Drops.size();
	// Minnaert: kabarcığın titreşimi yaklaşık 3,26 / yarıçap(m) Hz; büyük damla pes, küçük damla tiz
	const float Near = std::pow(Unit(), 3.0f), Hz = 3260.0f / Lerp(LoMm, HiMm, Unit()), Pan = Unit();
	D = {0.0f, Tau * Hz / Rate, 1.0f + (0.3f + 1.2f * Unit()) / Rate * 6.0f, Amp * (0.06f + Near), std::exp(-(0.13f * Hz * 0.12f + 26.0f) / Rate), std::sqrt(1.0f - Pan), std::sqrt(Pan)};
}

void FAmbienceSynth::Render(const FAmbienceTarget& Target, float* Out, int32_t Frames)
{
	const float Ease = 1.0f - std::exp(-1.0f / (0.35f * Rate)); // 0,35 sn'de yerine oturur
	static const float FridgeHz[5] = {50.0f, 100.0f, 150.0f, 200.0f, 300.0f}, FridgeAmp[5] = {0.20f, 1.0f, 0.20f, 0.50f, 0.22f};
	const float HissF = Coef(3600.0f), RumbleF = Coef(170.0f), FanF = Coef(230.0f), PourF = Coef(1700.0f);
	for (int32_t I = 0; I < Frames; ++I)
	{
		auto Glide = [Ease](float& V, float To) { V += (Clamp(To, 0.0f, 1.0f) - V) * Ease; };
		Glide(Now.Rain, Target.Rain); Glide(Now.Wind, Target.Wind); Glide(Now.Fridge, Target.Fridge); Glide(Now.Room, Target.Room); Glide(Now.Sink, Target.Sink);
		// Esinti: birkaç saniyede bir yeni hedefe yavaşça gider
		if ((BreathIn -= 1.0f / Rate) <= 0.0f) { BreathIn = 1.2f + 3.6f * Unit(); BreathTo = Unit(); }
		Breath += (BreathTo - Breath) * (1.0f / (1.1f * Rate));
		const float G = std::pow(Clamp(0.15f + Breath, 0.0f, 1.0f), 1.6f), Wind = Now.Wind * (0.25f + 0.75f * G), Heavy = Clamp((Now.Rain - 0.35f) * 1.6f, 0.0f, 1.0f);
		const float GustF = Coef(190.0f + 560.0f * G), WhistleF = Coef(560.0f + 330.0f * Breath);
		float L[2] = {0.0f, 0.0f};
		// Damlalar: yağmurun şiddetiyle sıklaşır; lavaboda sık ve pes
		if (Now.Rain > 0.01f && Unit() < (60.0f + 520.0f * Now.Rain) / Rate) Drop(0.055f * Now.Rain + 0.012f, 0.5f, 2.1f + 0.8f * Heavy);
		if (Now.Sink > 0.01f && Unit() < 190.0f / Rate) Drop(0.085f * Now.Sink, 0.9f, 3.4f);
		for (size_t C = 0; C < 2; ++C)
		{
			const float W = White(), P = Air[C].Step(W);
			Hiss[C].Step(W, HissF, 1.1f);
			Body[C].Step(P, Coef(620.0f + 500.0f * Heavy), 1.0f);
			Rumble[C].Step(P, RumbleF, 1.2f);
			Gust[C].Step(P, GustF, 0.9f);
			Whistle[C].Step(P, WhistleF, 0.10f);
			Fan[C].Step(P, FanF, 0.9f);
			Pour[C].Step(W, PourF, 0.8f);
			L[C] += std::sqrt(Now.Rain) * (0.040f * Hiss[C].Band * (0.75f + 0.15f * Heavy) + (0.03f + 0.045f * Heavy) * Body[C].Band + 0.030f * Heavy * Rumble[C].Low);
			L[C] += Wind * (0.16f * Gust[C].Band + 0.08f * Rumble[C].Low + 0.005f * G * Whistle[C].Band);
			L[C] += Now.Room * (0.075f * Fan[C].Band + 0.012f * P);
			L[C] += Now.Sink * 0.13f * Pour[C].Band;
		}
		for (FDrop& D : Drops)
		{
			if (D.Amp < 1.0e-4f) continue;
			const float S = std::sin(D.Phase) * D.Amp;
			D.Phase += D.Step;
			if (D.Phase > Tau) D.Phase -= Tau;
			D.Step = std::min(D.Step * D.Rise, 2.6f); // kabarcık yüzeye çıkarken tizleşir
			D.Amp *= D.Decay;
			L[0] += S * D.Left;
			L[1] += S * D.Right;
		}
		if (Now.Fridge > 0.001f)
		{
			float H = 0.0f;
			for (size_t K = 0; K < Hum.size(); ++K)
			{
				Hum[K] += Tau * FridgeHz[K] / Rate;
				if (Hum[K] > Tau) Hum[K] -= Tau;
				H += std::sin(Hum[K]) * FridgeAmp[K];
			}
			H *= 0.024f * Now.Fridge;
			L[0] += H;
			L[1] += H * 0.8f;
		}
		for (size_t C = 0; C < 2; ++C) Out[2 * I + static_cast<int32_t>(C)] = std::tanh(L[C] * 1.4f) / 1.4f;
	}
}
} // namespace Kofte
