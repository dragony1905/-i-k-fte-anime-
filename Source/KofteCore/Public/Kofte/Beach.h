#pragma once
#include "Kofte/Rng.h"
#include "Kofte/Types.h"

namespace Kofte
{
// Sahildeki yüzme alanı (Tools/Blender/sahil.py: kıyı y = -122, su yüzü -0,25 m). Kum eğimle suya iner; iskele ve kayık engeldir.
struct KOFTECORE_API FSwim
{
	static constexpr float Shore = -122.0f, Deep = -125.2f, South = -147.0f, West = 69.6f, East = 147.4f, WaterZ = -0.25f;
	static constexpr float Cruise = 1.15f, Sprint = 1.85f;
	FVec2 Pos;
	float Yaw = 0.0f;                                     // radyan; 0 = doğu, saat yönünün tersi
	float Speed = 0.0f, Travelled = 0.0f;

	void Enter(FVec2 At);                                 // kıyıdan suya girer
	void Step(float Dt, FVec2 Wish, bool bFast);          // Wish: gidilmek istenen yön (dünya), boyu 0..1
	float Depth() const;                                  // 0 kıyıda ayakta ... 1 yüzer
	bool IsAshore() const { return Pos.Y > Shore + 0.35f; }
	static bool IsBlocked(FVec2 P);
	static bool CanEnter(FVec2 P) { return P.Y < Shore + 2.6f && P.Y > Shore - 1.0f && P.X > West && P.X < East && !IsBlocked({P.X, Shore - 0.6f}); }
	static float Ground(float Y);                         // kumun yüksekliği (m), kıyıdan sonrası düz
};

enum class EVolleyEvent : uint8_t { None, Serve, MyHit, FoeHit, MyPoint, FoePoint, Won, Lost };

// Plaj voleybolu: file x = Mid.X'te, saha 16 x 8 m. Oyuncu topun ineceği yere koşar ve zamanında vurur; servisi hep rakip atar.
struct KOFTECORE_API FVolley
{
	static constexpr float HalfLen = 8.0f, HalfWid = 4.0f, NetTop = 2.43f, Radius = 0.20f, Gravity = 5.6f, Reach = 1.45f, FoeSpeed = 3.1f, Window = 0.38f;
	static constexpr int32_t Goal = 5;
	FVec2 Mid;
	float Floor = 0.0f;
	int32_t Side = -1;                                    // oyuncunun yarısı: -1 batı, +1 doğu
	bool bOn = false;
	FVec3 Ball, Vel;
	FVec2 Land, Foe, FoeGoal;
	int32_t Mine = 0, Theirs = 0, Rally = 0, BestRally = 0;
	float FoePace = 0.0f;                                 // rakibin o anki hızı

	void Start(FVec2 InMid, float InFloor, int32_t InSide);
	void Stop() { bOn = false; }
	void Swing(float AimAcross) { if (SwingLeft <= 0.0f) { SwingLeft = Window; Aim = AimAcross; } } // -1..1: topun gideceği yan (plan y)
	EVolleyEvent Step(float Dt, FVec2 Me, FRng& Rng);
	bool Incoming() const { return bOn && Last == 1 && Pause <= 0.0f; }  // top bana geliyor
	bool CanReach(FVec2 Me) const;
	bool InCourt(FVec2 P) const { return std::fabs(P.X - Mid.X) <= HalfLen + 0.1f && std::fabs(P.Y - Mid.Y) <= HalfWid + 0.1f; }
	FVec2 FoeHome() const { return {Mid.X - static_cast<float>(Side) * 4.4f, Mid.Y}; }

private:
	void Launch(FVec2 To, float Seconds);
	EVolleyEvent Point(bool bMine);
	int32_t Last = 0;                                     // son vuran: 0 ben, 1 rakip
	float Pause = 0.0f, SwingLeft = 0.0f, Aim = 0.0f;
	bool bFoeMiss = false;
};
} // namespace Kofte
