// Telefonda da akıcı kalmalı: çekirdeğin kare başına maliyeti
#include "AutoPlayer.h"
#include "Kofte/LavashMesh.h"
#include "Test.h"
#include <chrono>
using namespace Kofte;
using FClock = std::chrono::steady_clock;
static double Ms(FClock::time_point A) { return std::chrono::duration<double, std::milli>(FClock::now() - A).count(); }

TEST(performans, kare_basina_sure)
{
	FGameSim G(3);
	FAutoPlayer P;
	P.PlayDays(G, 3);
	while (G.Clock.Hour() < 12.5f) { P.Tick(G, 0.1f); G.Tick(0.1f); }
	double Worst = 0;
	const auto T0 = FClock::now();
	const int Frames = 6000; // 60 kare/sn'de 100 saniye
	for (int I = 0; I < Frames; ++I) { const auto T = FClock::now(); G.Tick(1.0f / 60.0f); Worst = std::max(Worst, Ms(T)); }
	const double Avg = Ms(T0) / Frames;
	std::printf("    öğle yoğunluğunda ortalama %.4f ms, en kötü %.3f ms / kare (60 kare bütçesi 16.6 ms)\n", Avg, Worst);
#ifndef __SANITIZE_ADDRESS__
	CHECK(Avg < 0.5);
#endif
}
TEST(performans, lavas_agi)
{
	FRng R(1);
	FWrapBuild W;
	W.PlaceLavash();
	for (int I = 0; I < 4; ++I) W.AddKofte(-8.0f + 5.0f * float(I), -2, 27);
	FMeshBuffers M, F;
	const auto T0 = FClock::now();
	for (int I = 0; I < 200; ++I) { const FLavashSurface S(float(I) / 200.0f, 1.0f, W.FillVolume(), 0.0f); BuildLavashMesh(S, M); BuildFillMesh(W, S, F); }
	const double Avg = Ms(T0) / 200;
	std::printf("    lavaş + iç ağı %.3f ms (%zu + %zu üçgen)\n", Avg, M.Indices.size() / 3, F.Indices.size() / 3);
#ifndef __SANITIZE_ADDRESS__
	CHECK(Avg < 2.0);
#endif
}
TEST(performans, kayit_hizi)
{
	FGameSim G(3);
	const auto T0 = FClock::now();
	for (int I = 0; I < 50; ++I) { const std::vector<uint8_t> S = G.Save(); FGameSim H(2); CHECK(FGameSim::Load(S, H)); }
	std::printf("    kaydet + yükle %.2f ms\n", Ms(T0) / 50);
}
