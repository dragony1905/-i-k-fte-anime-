#pragma once
#include "Kofte/Rng.h"
#include "Kofte/Types.h"
#include <vector>

namespace Kofte
{
// Salıncak: ipin ucunda gerçek sarkaç. Doğru anda verilen itiş yükseltir, yanlış anda verilen yavaşlatır.
struct KOFTECORE_API FSwing
{
	static constexpr float Rope = 1.74f;      // askıdan oturağa, m (SM_Swing)
	static constexpr float MaxAngle = 1.13f;  // 65 derece: zincir hep gergin kalır
	float Angle = 0.0f, Speed = 0.0f;         // radyan; artı yön: oturanın önü
	float Best = 0.0f;                        // bu binişte ulaşılan en büyük açı

	// Push -1..1: ileri (bacakları uzat) ya da geri. Yalnızca gidiş yönüyle aynıysa enerji ekler
	void Step(float Dt, float Push);
	void Reset() { *this = FSwing(); }
	float Height() const;                     // oturağın en alt noktadan yüksekliği, m
	bool IsStill() const;
};

// Kaydırak: yolun eğimi hızlandırır, sürtünme yavaşlatır. Yol, kendi düzleminde (ileri, yukarı) noktalardır, m.
class KOFTECORE_API FSlideRun
{
public:
	explicit FSlideRun(std::vector<FVec2> InPath);
	void Start() { Along = 0.0f; Speed = 0.9f; }
	bool Step(float Dt);                      // sona varınca true
	FVec2 At() const { return Sample(Along); }
	float Slope() const;                      // radyan; artı: aşağı iner
	float Length() const { return Total; }
	float Along = 0.0f, Speed = 0.0f;

private:
	FVec2 Sample(float D) const;
	std::vector<FVec2> Path;
	std::vector<float> Dist;
	float Total = 0.0f;
};

// Parktaki ördek: havuzun içinde kendi halinde yüzer
struct KOFTECORE_API FDuck
{
	FVec2 Pos;
	float Yaw = 0.0f, Speed = 0.0f, Turn = 0.0f, Timer = 0.0f;
	void Step(float Dt, FVec2 Middle, float RadiusX, float RadiusY, FVec2 Feared, FRng& Rng); // Feared: yaklaşan oyuncudan kaçar
};
} // namespace Kofte
