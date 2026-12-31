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

// Basketbol potası: çemberin ortası (z = 3,05) ve sahaya bakan yön
struct FHoop
{
	static constexpr float RimZ = 3.05f, RimRadius = 0.225f, BoardGap = 0.375f, BoardHalf = 0.90f, BoardLow = 2.90f, BoardHigh = 3.95f; // tahta, çember ortasının BoardGap gerisinde
	FVec2 At, Face;
};

enum class EBallEvent : uint8_t { None, Bounce, Rim, Board, Score };

// Basket topu: uçar, seker, çembere ve panyaya çarpar; çemberin içinden aşağı geçerse sayı olur
struct KOFTECORE_API FBall
{
	static constexpr float Radius = 0.12f, Sweet = 0.75f; // Sweet: güç göstergesinde tam isabet
	FVec3 Pos, Vel;
	bool bCounted = false;                                // bu atıştan sayı yazıldı mı

	EBallEvent Step(float Dt, const std::vector<FHoop>& Hoops, FVec2 Low, FVec2 High, float Floor); // Low/High: topun çıkamadığı alan
	// Güç 0..1; YawOff: nişanın çemberden sapması (radyan)
	void Shoot(FVec3 From, const FHoop& H, float Power, float YawOff);
	bool IsStill(float Floor) const { return Vel.Len() < 0.15f && Pos.Z < Floor + Radius + 0.03f; }
	static int32_t Points(FVec2 From, const FHoop& H) { return (From - H.At).Len() > 5.8f ? 3 : 2; }
};

// Mini futbol: kaleler, yerde yuvarlanan top ve çizgide gidip gelen kaleci
struct FGoal { static constexpr float Half = 1.5f, High = 2.0f, Deep = 0.85f; FVec2 At, Face; }; // Face: sahaya bakan yön
enum class EKickEvent : uint8_t { None, Bounce, Post, Save, Goal };

struct KOFTECORE_API FKickBall
{
	static constexpr float Radius = 0.11f;
	FVec3 Pos, Vel;
	int32_t InNet = -1;                                   // gol olduktan sonra içinde kaldığı kale

	// KeeperIn: kalecinin durduğu kale (-1 yok); KeeperAt: kale ortasından sağa sola kayması (m)
	EKickEvent Step(float Dt, const std::vector<FGoal>& Goals, FVec2 Low, FVec2 High, float Floor, int32_t KeeperIn = -1, float KeeperAt = 0.0f);
	void Kick(FVec2 Way, float Power);                    // Power 0..1: yerden pas ... üstten aşan sert vuruş
	void Push(FVec2 Runner, FVec2 RunnerVel, float Dt);   // ayağa değen top oyuncunun önünde gider (sürme)
	bool IsStill(float Floor) const { return Vel.Len() < 0.12f && Pos.Z < Floor + Radius + 0.02f; }
};

struct KOFTECORE_API FKeeper
{
	static constexpr float Reach = 0.36f, Speed = 1.9f, React = 0.36f, Jump = 1.95f;
	float At = 0.0f, Saw = 0.0f;                          // Saw: şutu fark edeli geçen süre
	void Step(float Dt, const FKickBall& Ball, const FGoal& G);
};

// Parktaki ördek: havuzun içinde kendi halinde yüzer
struct KOFTECORE_API FDuck
{
	FVec2 Pos;
	float Yaw = 0.0f, Speed = 0.0f, Turn = 0.0f, Timer = 0.0f;
	void Step(float Dt, FVec2 Middle, float RadiusX, float RadiusY, FVec2 Feared, FRng& Rng); // Feared: yaklaşan oyuncudan kaçar
};
} // namespace Kofte
