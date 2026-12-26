// Temel yapı taşları: rastgelelik, takvim, güneş, hava
#include "Kofte/Clock.h"
#include "Kofte/Rng.h"
#include "Kofte/Weather.h"
#include "Test.h"
using namespace Kofte;

TEST(birim, rng_belirlenimli)
{
	FRng A(42), B(42), C(43);
	bool bSame = true, bDiff = false;
	for (int I = 0; I < 1000; ++I) { const uint32_t X = A.Next(); bSame &= X == B.Next(); bDiff |= X != C.Next(); }
	CHECK(bSame);
	CHECK(bDiff);
}
TEST(birim, rng_dagilim)
{
	FRng R(7);
	double S = 0, G = 0, G2 = 0;
	int Hit[6] = {};
	const int N = 60000;
	for (int I = 0; I < N; ++I)
	{
		const float U = R.Unit();
		CHECK(U >= 0.0f && U < 1.0f);
		S += static_cast<double>(U);
		const double X = static_cast<double>(R.Gauss());
		G += X; G2 += X * X;
		++Hit[R.Int(0, 5)];
	}
	CHECK_NEAR(S / N, 0.5, 0.01);
	CHECK_NEAR(G / N, 0.0, 0.02);
	CHECK_NEAR(G2 / N, 1.0, 0.03);
	for (int H : Hit) CHECK_NEAR(H / double(N), 1.0 / 6.0, 0.01);
}
TEST(birim, takvim)
{
	FGameClock C;
	CHECK(C.Month() == 4 && C.DayOfMonth() == 1);
	CHECK(C.DateText() == "1 Nisan, Çarşamba");
	C.Day = 31;
	CHECK(C.Month() == 5 && C.DayOfMonth() == 1);
	C.Day = 276; // 1 Nisan + 275 gün = 1 Ocak
	CHECK(C.Month() == 1 && C.DayOfMonth() == 1);
	C.Minute = 14 * 60 + 5;
	CHECK(C.TimeText() == "14:05");
}
TEST(birim, gunes_tokyo)
{
	FGameClock C;
	C.Minute = 11.68 * 60; // güneş öğlesi
	const FSunState Noon = C.Sun();
	CHECK_NEAR(Noon.AltitudeDeg, 90.0 - 35.7 + 4.4, 1.0); // 1 Nisan'da deklinasyon ~+4.4°
	CHECK_NEAR(Noon.AzimuthDeg, 180.0, 1.0);
	C.Minute = 0;
	CHECK(C.Sun().AltitudeDeg < -30.0f && C.Sun().Daylight == 0.0f);
	// gün doğumu Tokyo'da 1 Nisan'da ~05:28 (astronomik; kırılma hariç birkaç dakika fark)
	double Rise = 0;
	for (double M = 240; M < 480; M += 1) { C.Minute = M; if (C.Sun().AltitudeDeg > 0.0f) { Rise = M; break; } }
	CHECK_NEAR(Rise, 5 * 60 + 30, 12);
	C.Minute = 8 * 60;
	CHECK(C.Sun().AzimuthDeg > 90.0f && C.Sun().AzimuthDeg < 140.0f); // sabah güneydoğuda
	C.Minute = 17 * 60;
	CHECK(C.Sun().AzimuthDeg > 240.0f && C.Sun().AzimuthDeg < 280.0f); // akşam batıda
	C.Day = 82; // 21 Haziran
	C.Minute = 11.68 * 60;
	CHECK_NEAR(C.Sun().AltitudeDeg, 90.0 - 35.7 + 23.4, 0.6);
	CHECK(!C.LampsOn());
	C.Minute = 21 * 60;
	CHECK(C.LampsOn());
}
TEST(birim, hava_bir_yil)
{
	FRng R(11);
	FGameClock C;
	FWeather W;
	W.Init(R, C);
	CHECK(W.State == EWeather::Sunny);
	double Rainy = 0, Hours = 0;
	float LoT = 99, HiT = -99;
	for (int D = 1; D <= 365; ++D)
		for (int Q = 0; Q < 96; ++Q)
		{
			C.Day = D;
			C.Minute = Q * 15;
			W.Update(0.25f, R, C);
			Hours += 0.25;
			if (W.IsRaining()) Rainy += 0.25;
			LoT = std::min(LoT, W.TemperatureC);
			HiT = std::max(HiT, W.TemperatureC);
			CHECK(W.Rain >= 0.0f && W.Rain <= 1.0f && W.Wetness >= 0.0f && W.Wetness <= 1.0f && W.Puddle >= 0.0f && W.Puddle <= 1.0f);
		}
	const double Share = Rainy / Hours;
	CHECK_MSG(Share > 0.10 && Share < 0.34, "yağışlı saat oranı %.2f", Share);
	CHECK_MSG(LoT > -5.0f && LoT < 4.0f, "en düşük %.1f", double(LoT));
	CHECK_MSG(HiT > 29.0f && HiT < 36.0f, "en yüksek %.1f", double(HiT));
}
TEST(birim, yagmur_islatir_gunes_kurutur)
{
	FRng R(3);
	FGameClock C;
	C.Minute = 12 * 60;
	FWeather W;
	W.State = W.Forecast = EWeather::HeavyRain;
	W.HoursLeft = 3.0f;
	for (int I = 0; I < 120; ++I) W.Update(1.0f / 60.0f, R, C);
	CHECK(W.Wetness > 0.9f && W.Rain > 0.6f && W.Puddle > 0.3f);
	CHECK(W.FootTraffic() < 0.7f);
	W.State = W.Forecast = EWeather::Sunny;
	W.HoursLeft = 6.0f;
	for (int I = 0; I < 240; ++I) W.Update(1.0f / 60.0f, R, C);
	CHECK(W.Rain == 0.0f && W.Wetness < 0.1f);
}
