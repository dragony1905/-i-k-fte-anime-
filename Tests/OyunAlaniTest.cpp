#include "Kofte/Play.h"
#include "Test.h"
#include <cmath>
#include <cstdio>

using namespace Kofte;

namespace
{
// Tuşu gidiş yönüyle aynı basan oyuncu
float Ride(FSwing& S, float Seconds, float Dt, bool bRight)
{
	float Top = 0.0f;
	for (float T = 0.0f; T < Seconds; T += Dt)
	{
		const float Way = S.Speed >= 0.0f ? 1.0f : -1.0f;
		S.Step(Dt, bRight ? Way : -Way);
		if (T > Seconds * 0.6f) Top = std::max(Top, std::fabs(S.Angle));
	}
	return Top;
}
}

TEST(oyunalani, salincak_dogru_itince_yukselir)
{
	FSwing Good, Bad;
	const float Up = Ride(Good, 20.0f, 1.0f / 60.0f, true);
	Bad.Angle = 0.8f;
	const float Down = Ride(Bad, 20.0f, 1.0f / 60.0f, false);
	std::printf("   20 sn doğru itiş: %.0f derece, %.2f m; ters itiş: %.0f derece\n", Up * 57.3f, FSwing::Rope * (1 - std::cos(Up)), Down * 57.3f);
	CHECK(Up > 0.7f);
	CHECK(Up <= FSwing::MaxAngle + 0.001f);
	CHECK(Down < 0.25f);
	// ileri tuşuna basılı tutmak da sallar ama tepeye çıkarmaz
	FSwing Held;
	for (int I = 0; I < 1200; ++I) Held.Step(1.0f / 60.0f, 1.0f);
	CHECK(Held.Best > 0.1f);
	CHECK(Held.Best < Up);
}

TEST(oyunalani, salincak_kare_hizindan_bagimsiz)
{
	FSwing A, B;
	A.Angle = B.Angle = 0.9f;
	for (int I = 0; I < 600; ++I) A.Step(1.0f / 60.0f, 0.0f);
	for (int I = 0; I < 200; ++I) B.Step(1.0f / 20.0f, 0.0f);
	CHECK(std::fabs(A.Angle - B.Angle) < 0.06f);
	for (int I = 0; I < 6000; ++I) A.Step(1.0f / 60.0f, 0.0f);
	CHECK(A.IsStill()); // kendi hâline bırakılınca durur
	CHECK(A.Height() < 0.01f);
}

TEST(oyunalani, kaydirak_sona_varir)
{
	// SM_Slide'ın yolu (props_park_shrine.py) ile büyük kaydırak
	for (const std::vector<FVec2>& P : {std::vector<FVec2>{{-0.76f, 1.500f}, {-0.60f, 1.475f}, {-0.42f, 1.360f}, {0.28f, 0.900f}, {1.00f, 0.425f}, {1.24f, 0.300f}, {1.46f, 0.262f}, {1.68f, 0.262f}},
		std::vector<FVec2>{{0, 2.4f}, {0.5f, 2.38f}, {2.4f, 1.3f}, {3.0f, 1.2f}, {4.6f, 0.45f}, {5.2f, 0.35f}, {5.9f, 0.34f}}})
	{
		FSlideRun S(P);
		S.Start();
		float T = 0.0f, Top = 0.0f, Low = 9.0f;
		while (T < 20.0f && !S.Step(1.0f / 30.0f)) { T += 1.0f / 30.0f; Top = std::max(Top, S.Speed); Low = std::min(Low, S.At().Y); }
		std::printf("   %.1f m yol, %.1f sn, en çok %.1f m/sn\n", S.Length(), T, Top);
		CHECK(T > 0.8f);
		CHECK(T < 6.0f);
		CHECK(Top > 1.5f);
		CHECK((S.At() - P.back()).Len() < 0.01f);
	}
}

TEST(oyunalani, ordek_havuzdan_cikmaz)
{
	FRng Rng(5);
	FDuck D;
	D.Pos = {10.0f, 5.0f};
	float Way = 0.0f;
	for (int I = 0; I < 40000; ++I)
	{
		const FVec2 Was = D.Pos;
		D.Step(0.05f, {10.0f, 5.0f}, 6.0f, 4.0f, I % 4000 < 400 ? D.Pos + FVec2(0.5f, 0.0f) : FVec2(100.0f, 0.0f), Rng);
		const FVec2 Q = D.Pos - FVec2(10.0f, 5.0f);
		CHECK(Q.X * Q.X / 36.0f + Q.Y * Q.Y / 16.0f <= 1.001f);
		Way += (D.Pos - Was).Len();
		CHECK((D.Pos - Was).Len() < 0.06f);
	}
	CHECK(Way > 200.0f);
}

namespace
{
const std::vector<FHoop> Court = {{{0.0f, 0.0f}, {0.0f, 1.0f}}, {{0.0f, 19.0f}, {0.0f, -1.0f}}};
int Shots(float Distance, float Side, float Power, float YawOff, float Dt)
{
	FBall B;
	B.Shoot({Side, Distance, 2.0f}, Court[0], Power, YawOff);
	int Got = 0;
	for (float T = 0.0f; T < 6.0f; T += Dt)
	{
		Got += B.Step(Dt, Court, {-6.0f, -1.5f}, {6.0f, 20.5f}, 0.0f) == EBallEvent::Score;
		CHECK(B.Pos.Z >= FBall::Radius - 0.001f && B.Pos.Z < 12.0f);
		CHECK(B.Pos.X >= -6.0f && B.Pos.X <= 6.0f && B.Pos.Y >= -1.5f && B.Pos.Y <= 20.5f);
	}
	return Got;
}
}

TEST(oyunalani, basket_dogru_gucle_girer)
{
	int In = 0, Tried = 0, Weak = 0, Wide = 0;
	for (const float D : {2.0f, 3.5f, 5.0f, 6.5f, 8.0f}) for (const float X : {-2.0f, 0.0f, 1.5f}) for (const float Dt : {1.0f / 60.0f, 1.0f / 20.0f})
	{
		++Tried;
		const int Got = Shots(D, X, FBall::Sweet, 0.0f, Dt);
		CHECK(Got <= 1); // bir atıştan iki kez sayı yazılmaz
		In += Got;
		if (!Got) std::printf("   kaçtı: uzaklık %.1f yan %.1f\n", D, X);
		Weak += Shots(D, X, 0.15f, 0.0f, Dt);
		Wide += Shots(D, X, FBall::Sweet, 0.25f, Dt);
	}
	int Window = 0;
	for (int I = 0; I <= 100; ++I) Window += Shots(4.6f, 0.0f, static_cast<float>(I) / 100.0f, 0.0f, 1.0f / 60.0f);
	std::printf("   tam isabet %d/%d, zayıf atış %d, yana kaçan %d; serbest atışta göstergenin %%%d'i sayı\n", In, Tried, Weak, Wide, Window);
	CHECK(In == Tried);
	CHECK(Weak == 0);
	CHECK(Wide <= 2);
	CHECK(Window >= 6 && Window <= 45);
	CHECK(FBall::Points({0.0f, 7.0f}, Court[0]) == 3 && FBall::Points({0.0f, 4.0f}, Court[0]) == 2);
}

TEST(oyunalani, top_durur)
{
	FBall B;
	B.Pos = {1.0f, 9.0f, 1.8f};
	B.Vel = {2.0f, 1.0f, 0.0f};
	int Bounces = 0;
	float T = 0.0f;
	for (; T < 30.0f && !B.IsStill(0.0f); T += 1.0f / 60.0f) Bounces += B.Step(1.0f / 60.0f, Court, {-6.0f, -1.5f}, {6.0f, 20.5f}, 0.0f) == EBallEvent::Bounce;
	std::printf("   %d kez sekip %.1f sn'de durdu\n", Bounces, T);
	CHECK(Bounces >= 3);
	CHECK(T < 12.0f);
}

namespace
{
const std::vector<FGoal> Pitch = {{FVec2(197, -36), FVec2(1, 0)}, {FVec2(225, -36), FVec2(-1, 0)}};
EKickEvent Fire(FVec2 From, FVec2 To, float Power, bool bKeeper, float Dt = 1.0f / 60.0f)
{
	FKickBall B;
	FKeeper K;
	B.Pos = {From.X, From.Y, FKickBall::Radius};
	B.Kick(To - From, Power);
	EKickEvent Top = EKickEvent::None;
	for (float T = 0; T < 6.0f; T += Dt)
	{
		if (bKeeper) K.Step(Dt, B, Pitch[1]);
		const EKickEvent E = B.Step(Dt, Pitch, {194, -46.8f}, {228, -24.2f}, 0.0f, bKeeper ? 1 : -1, K.At);
		if (static_cast<int>(E) > static_cast<int>(Top)) Top = E;
		if (!(B.Pos.X > 193.5f && B.Pos.X < 228.5f && B.Pos.Y > -47.5f && B.Pos.Y < -23.5f && B.Pos.Z > 0.0f)) return EKickEvent::None;
	}
	return Top;
}
}

TEST(oyunalani, futbol_gol_direk_aut)
{
	CHECK(Fire({216, -36}, {225, -36}, 0.5f, false) == EKickEvent::Goal);
	CHECK(Fire({216, -36}, {225, -34.45f}, 0.5f, false) == EKickEvent::Post);
	CHECK(Fire({216, -36}, {225, -32.0f}, 0.5f, false) != EKickEvent::Goal);
	CHECK(Fire({205, -36}, {197, -36.8f}, 0.5f, false) == EKickEvent::Goal); // öteki kale
	CHECK(Fire({216, -36}, {225, -36}, 1.0f, false) != EKickEvent::Goal);     // tam güç üstten aşar
	CHECK(Fire({216, -36}, {225, -36}, 0.5f, true) == EKickEvent::Save);      // ortaya vurulan kurtarılır
	int Goals = 0, Saves = 0;
	for (int I = 0; I < 40; ++I) { const EKickEvent E = Fire({214.0f, -38.0f + 0.1f * static_cast<float>(I)}, {225, -37.3f + 0.065f * static_cast<float>(I)}, 0.55f, true); Goals += E == EKickEvent::Goal; Saves += E == EKickEvent::Save; }
	std::printf("   kaleciye karşı 40 şut: %d gol, %d kurtarış\n", Goals, Saves);
	CHECK(Goals >= 8 && Saves >= 8);                                            // köşeler gol, orta kurtarış
	for (const float Dt : {1.0f / 20.0f, 1.0f / 144.0f}) CHECK(Fire({216, -36}, {225, -35.2f}, 0.5f, false, Dt) == EKickEvent::Goal);
}

TEST(oyunalani, futbol_top_surme)
{
	FKickBall B;
	B.Pos = {205, -36, FKickBall::Radius};
	FVec2 Me(204, -36);
	for (int I = 0; I < 300; ++I) { Me.X += 3.6f / 60.0f; B.Push(Me, {3.6f, 0}, 1.0f / 60.0f); B.Step(1.0f / 60.0f, Pitch, {194, -46.8f}, {228, -24.2f}, 0.0f); }
	CHECK(B.Pos.X > Me.X && B.Pos.X - Me.X < 2.2f && std::fabs(B.Pos.Y + 36.0f) < 0.2f); // top önünde kalır
}

TEST(oyunalani, futbol_dusuk_karede_top_surme)
{
	// saniyede 3,5 kare: koşucu bir karede bir metre yol alır, yine de topu atlayıp geçmez
	FKickBall B;
	B.Pos = {200, -36, FKickBall::Radius};
	FVec2 Me(199, -36);
	const float Dt = 0.28f;
	for (int I = 0; I < 14; ++I) { Me.X += 3.6f * Dt; B.Push(Me, {3.6f, 0}, Dt); B.Step(Dt, Pitch, {194, -46.8f}, {228, -24.2f}, 0.0f); }
	CHECK(B.Pos.X > Me.X - 0.5f && B.Pos.X - Me.X < 3.0f && std::fabs(B.Pos.Y + 36.0f) < 0.2f);
}
