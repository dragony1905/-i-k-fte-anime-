// Çalışma anında üretilenler: gökyüzü rengi, sokak serpintisi, ortam sesi
#include "Kofte/Atmosphere.h"
#include "Kofte/Scatter.h"
#include "Kofte/Synth.h"
#include "Test.h"
#include <chrono>
using namespace Kofte;

TEST(teknik, ogle_gokyuzu_mavi)
{
	const FAtmosphere A = FAtmosphere::At(60.0f);
	const FAirColor Z = A.Radiance(3, 0.87f), H = A.Radiance(0, 0.0f);
	CHECK(Z.B > Z.G && Z.G > Z.R);
	CHECK_MSG(Z.B / Z.R > 3.0f, "B/R %g", static_cast<double>(Z.B / Z.R));
	CHECK(H.B / H.R < Z.B / Z.R);                                  // ufuk başucundan soluk
	CHECK(H.G > Z.G);                                              // ve parlak
	CHECK(A.Sun.R > 0.75f && A.Sun.R > A.Sun.G && A.Sun.G > A.Sun.B && A.Sun.B > 0.5f);
}
TEST(teknik, gun_batimi_kizil)
{
	const FAtmosphere A = FAtmosphere::At(1.0f), N = FAtmosphere::At(50.0f);
	const FAirColor W = A.Radiance(0, 0.99f);
	CHECK_MSG(W.R > 2.0f * W.B, "R %g B %g", static_cast<double>(W.R), static_cast<double>(W.B)); // güneşin yanı turuncu
	CHECK(A.Sun.R > 4.0f * A.Sun.B && A.Sun.R < N.Sun.R);
	CHECK(A.Radiance(3, 0.0f).B > A.Radiance(3, 0.0f).R);          // başucu hâlâ mavi
	float Last = 1.0e9f;
	for (float Alt = 40.0f; Alt > -8.0f; Alt -= 2.0f)              // güneş indikçe başucu hep kararır, sıçrama yok
	{
		const float L = FAtmosphere::At(Alt).Radiance(3, 0.0f).G;
		CHECK(L <= Last * 1.001f && std::isfinite(L) && L >= 0.0f);
		Last = L;
	}
}
TEST(teknik, pus_gunesi_soldurur)
{
	const FAtmosphere A = FAtmosphere::At(20.0f, 1.0f), B = FAtmosphere::At(20.0f, 5.0f);
	CHECK(B.Sun.G < A.Sun.G);
	const FAirColor Pa = A.Radiance(2, 0.0f), Pb = B.Radiance(2, 0.0f);
	CHECK(Pb.B / Pb.R < Pa.B / Pa.R);                              // puslu gökyüzü grileşir
}

static FScatterPlan Plan()
{
	FScatterPlan P;
	P.Sakura = {{-10, -6}, {8, -6}, {20, 6}};
	P.Green = {{0, 20}};
	P.Solid = {{-5, 6, 5, 15}, {7, 6, 14, 14}, {-20, -14, -8, -8}};
	P.Kerbs = {-2.8f, 2.8f};
	return P;
}
TEST(teknik, serpinti_tohumdan_ayni)
{
	const auto A = Scatter(Plan(), 11, 4, 900), B = Scatter(Plan(), 11, 4, 900), C = Scatter(Plan(), 12, 4, 900);
	CHECK(A.size() > 700 && A.size() <= 900 && A.size() == B.size());
	int Same = 0, Differ = 0;
	for (size_t I = 0; I < A.size() && I < B.size(); ++I) Same += A[I].At.X == B[I].At.X && A[I].Kind == B[I].Kind;
	for (size_t I = 0; I < A.size() && I < C.size(); ++I) Differ += A[I].At.X != C[I].At.X;
	CHECK(Same == static_cast<int>(A.size()));
	CHECK(Differ > static_cast<int>(A.size()) * 9 / 10);           // başka oyun, başka sokak
}
TEST(teknik, serpinti_mevsimi_ve_yeri)
{
	const FScatterPlan P = Plan();
	int Bad = 0;
	auto Count = [&](int32_t Month, ELitter K) { int N = 0; for (const FLitter& L : Scatter(P, 5, Month, 900)) { N += L.Kind == K; for (const FRect& R : P.Solid) Bad += R.Has(L.At); Bad += !P.Area.Has(L.At); } return N; };
	CHECK(Count(4, ELitter::Petal) > 4 * Count(8, ELitter::Petal)); // baharda taç yaprağı
	CHECK(Count(11, ELitter::Leaf) > 3 * Count(4, ELitter::Leaf));  // güzde kuru yaprak
	CHECK(Count(6, ELitter::Grass) > 80);
	CHECK(Bad == 0);                                               // hiçbiri binanın içinde ya da harita dışında değil
	CHECK(Scatter(P, 1, 4, 0).empty() && Scatter(FScatterPlan(), 1, 4, 50).size() <= 50);
}

static double Rms(FAmbienceSynth& S, const FAmbienceTarget& T, float Seconds, double* Peak = nullptr)
{
	std::vector<float> B(static_cast<size_t>(FAmbienceSynth::Rate * Seconds) * 2);
	S.Render(T, B.data(), static_cast<int32_t>(B.size() / 2));
	double E = 0, M = 0;
	for (const float V : B) { E += static_cast<double>(V) * V; M = std::max(M, std::fabs(static_cast<double>(V))); if (!std::isfinite(V)) return -1; }
	if (Peak) *Peak = M;
	return std::sqrt(E / static_cast<double>(B.size()));
}
TEST(teknik, ortam_sesi)
{
	FAmbienceSynth S(3);
	CHECK(Rms(S, {}, 1.0f) < 1.0e-6);                              // hedef sıfırken tam sessiz
	double Peak = 0;
	const double Light = Rms(S, {0.25f}, 4.0f), Heavy = Rms(S, {1.0f}, 4.0f, &Peak);
	CHECK_MSG(Light > 0.001 && Heavy > 2.0 * Light, "az %g cok %g", Light, Heavy);
	CHECK_MSG(Peak < 0.72, "tepe %g", Peak);                       // kırpılma yok
	Rms(S, {}, 4.0f);
	CHECK(Rms(S, {}, 0.5f) < 1.0e-4);                              // yağmur dinince susar
	for (int K = 0; K < 4; ++K) { FAmbienceSynth One(9); FAmbienceTarget T; (K == 0 ? T.Wind : K == 1 ? T.Fridge : K == 2 ? T.Room : T.Sink) = 1.0f; CHECK(Rms(One, T, 6.0f) > 0.002); }
}
TEST(teknik, ortam_sesi_hizli)
{
	FAmbienceSynth S(1);
	const auto T0 = std::chrono::steady_clock::now();
	Rms(S, {1, 1, 1, 1, 1}, 10.0f);
	const double Load = std::chrono::duration<double>(std::chrono::steady_clock::now() - T0).count() / 10.0;
	CHECK_MSG(Load < 0.25, "gercek zamanin %g'i", Load);
	std::printf("    ortam sesi: bir cekirdegin yuzde %.1f'i\n", Load * 100);
}
