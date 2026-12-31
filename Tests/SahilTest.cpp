#include "Kofte/Beach.h"
#include "Test.h"
#include <cmath>
#include <cstdio>
using namespace Kofte;

TEST(sahil, yuzme_engel_ve_kiyi)
{
	FSwim W;
	CHECK(FSwim::CanEnter({100.0f, -121.0f}) && !FSwim::CanEnter({100.0f, -110.0f}) && !FSwim::CanEnter({132.0f, -121.5f}));
	W.Enter({100.0f, -120.8f});
	CHECK(W.Depth() < 0.05f);
	for (int I = 0; I < 1200; ++I) W.Step(1.0f / 60.0f, {0.0f, -1.0f}, false);
	CHECK(W.Depth() > 0.99f && W.Pos.Y < -138.0f && W.Speed <= FSwim::Cruise + 0.01f);
	for (int I = 0; I < 3000; ++I) W.Step(1.0f / 60.0f, {0.0f, -1.0f}, true);
	CHECK(W.Pos.Y >= FSwim::South - 0.01f);                                  // açığa çıkılmaz
	W.Pos = {124.0f, -134.0f};
	float Most = 0.0f;
	for (int I = 0; I < 1800; ++I) { W.Step(1.0f / 60.0f, {1.0f, 0.0f}, true); Most = std::fmax(Most, W.Pos.X); CHECK(!FSwim::IsBlocked(W.Pos)); }
	CHECK(Most <= 129.01f);                                                   // iskelenin içinden geçilmez
	W.Pos = {100.0f, -130.0f};
	int N = 0;
	while (!W.IsAshore() && N < 3000) { W.Step(1.0f / 60.0f, {0.0f, 1.0f}, false); ++N; }
	CHECK_MSG(N < 1200, "kiyiya %d adimda cikildi", N);
	W.Enter({80.0f, -121.0f});
	for (int I = 0; I < 120; ++I) W.Step(1.0f / 60.0f, {0.0f, 0.0f}, false);
	CHECK(W.Speed < 0.01f && W.Travelled < 0.01f);                            // tuş yokken gitmez
}

namespace
{
struct FTally { int Mine = 0, Theirs = 0, Won = 0, Best = 0; float Clear = 9.0f; };
FTally Matches(float Skill, float Dt, int Count)
{
	FTally T;
	FRng Rng(77);
	for (int M = 0; M < Count; ++M)
	{
		FVolley V;
		V.Start({80.0f, -114.8f}, -0.145f, M % 2 ? 1 : -1);
		FVec2 Me(80.0f + 4.4f * static_cast<float>(V.Side), -114.8f);
		float Before = V.Ball.X;
		for (float T0 = 0.0f; T0 < 400.0f && V.bOn; T0 += Dt)
		{
			const FVec2 To = (V.Incoming() ? V.Land : FVec2(80.0f + 4.4f * static_cast<float>(V.Side), -114.8f)) - Me;
			if (To.Len() > 0.1f) Me = Me + To * (std::fmin(To.Len(), 4.3f * Dt * Skill) / To.Len());
			if (V.CanReach(Me) && V.Ball.Z - V.Floor < 1.2f && Rng.Chance(Skill)) V.Swing(Rng.Range(-1.0f, 1.0f));
			V.Step(Dt, Me, Rng);
			if ((Before - 80.0f) * (V.Ball.X - 80.0f) < 0.0f && std::fabs(V.Ball.X - Before) < 1.0f) T.Clear = std::fmin(T.Clear, V.Ball.Z - V.Floor);
			Before = V.Ball.X;
		}
		CHECK(!V.bOn && (V.Mine == FVolley::Goal || V.Theirs == FVolley::Goal));
		T.Mine += V.Mine; T.Theirs += V.Theirs; T.Won += V.Mine > V.Theirs; T.Best = std::max(T.Best, V.BestRally);
	}
	return T;
}
}

TEST(sahil, voleybol_maci)
{
	const FTally Good = Matches(1.0f, 1.0f / 60.0f, 40), Slow = Matches(1.0f, 1.0f / 15.0f, 40), None = Matches(0.0f, 1.0f / 60.0f, 6);
	std::printf("   iyi oyuncu 40 macta %d galibiyet (%d-%d), en uzun ralli %d; 15 kare/sn: %d; filenin en az %.2f m ustunden\n", Good.Won, Good.Mine, Good.Theirs, Good.Best, Slow.Won, Good.Clear);
	CHECK(Good.Won >= 30 && Slow.Won >= 28);
	CHECK(Good.Best >= 4 && Good.Best < 60);
	CHECK(Good.Clear > FVolley::NetTop);
	CHECK(None.Won == 0 && None.Mine == 0);                                    // hiç vurmayan sayı alamaz
}

TEST(sahil, voleybol_zamanlama)
{
	FRng Rng(5);
	FVolley V;
	V.Start({80.0f, -114.8f}, 0.0f, -1);
	int Wait = 0;
	while (V.Step(1.0f / 60.0f, {75.6f, -114.8f}, Rng) != EVolleyEvent::Serve && Wait < 600) ++Wait;
	CHECK(Wait < 200);
	CHECK(V.Land.X < 80.0f && V.InCourt(V.Land));
	V.Swing(0.0f);                                                             // top daha karşıdayken sallamak işe yaramaz
	bool bHit = false;
	EVolleyEvent E = EVolleyEvent::None;
	for (int I = 0; I < 600 && (E == EVolleyEvent::None || E == EVolleyEvent::MyHit); ++I) { E = V.Step(1.0f / 60.0f, V.Land, Rng); bHit |= E == EVolleyEvent::MyHit; }
	CHECK(!bHit && E == EVolleyEvent::FoePoint && V.Theirs == 1);
}

TEST(sahil, yuzme_dusuk_karede_ayni_yol)
{
	FSwim A, B;
	A.Enter({120.0f, -108.0f});
	B.Enter({120.0f, -108.0f});
	for (int I = 0; I < 30; ++I) A.Step(0.1f, {0.0f, -1.0f}, false);
	for (int I = 0; I < 10; ++I) B.Step(0.3f, {0.0f, -1.0f}, false);
	CHECK(std::fabs(A.Travelled - B.Travelled) < 0.05f && A.Travelled > 1.0f);
}
