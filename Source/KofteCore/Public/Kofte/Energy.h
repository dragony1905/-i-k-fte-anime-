#pragma once
#include "Kofte/Types.h"

namespace Kofte
{
// Oyuncunun enerjisi: depar azaltır, dinlenme doldurur. Biterse depar atılamaz; biraz toparlanınca yeniden atılır.
struct FEnergy
{
	static constexpr float RunFor = 14.0f;    // dolu enerjiyle kaç saniye depar
	static constexpr float RestFor = 11.0f;   // ayakta dururken boştan doluya
	static constexpr float WalkFor = 19.0f;   // yürürken
	static constexpr float SitFor = 6.0f;     // otururken
	static constexpr float Delay = 0.7f;      // depar bitince dolmaya başlamadan önceki soluk
	static constexpr float Recovered = 0.30f; // tükenince deparın yeniden açıldığı eşik
	static constexpr float SipGain = 0.14f, TeaFor = 120.0f; // her yudum biraz doldurur; çayın etkisi iki dakika sürer

	float Now = 1.0f;
	float Tea = 0.0f;      // sn: bu sürede daha yavaş yorulur, daha çabuk dinlenir
	float Breath = 0.0f;
	bool bSpent = false;

	bool CanSprint() const { return !bSpent && Now > 0.0f; }
	void Sip() { Now = Clamp01(Now + SipGain); Tea = TeaFor; if (Now >= Recovered) bSpent = false; }
	// bSprinting: gerçekten hızlı gidiyor (yerinde dururken enerji gitmez). Enerji bu adımda tükendiyse true
	bool Step(float Dt, bool bSprinting, bool bMoving, bool bSeated)
	{
		const bool bTea = Tea > 0.0f;
		Tea = std::max(0.0f, Tea - Dt);
		if (bSprinting && CanSprint())
		{
			Breath = Delay;
			Now = Clamp01(Now - Dt / (RunFor * (bTea ? 1.5f : 1.0f)));
			if (Now > 0.0f) return false;
			bSpent = true;
			return true;
		}
		if ((Breath -= Dt) > 0.0f) return false;
		Breath = 0.0f;
		Now = Clamp01(Now + Dt * (bTea ? 1.5f : 1.0f) / (bSeated ? SitFor : bMoving ? WalkFor : RestFor));
		if (Now >= Recovered) bSpent = false;
		return false;
	}
};
} // namespace Kofte
