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
