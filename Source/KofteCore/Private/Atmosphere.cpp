#include "Kofte/Atmosphere.h"
#include <cmath>

namespace Kofte
{
namespace
{
constexpr double Ground = 6360.0, Top = 6420.0;                    // km
constexpr double AirH = 8.0, HazeH = 1.2;                          // yoğunluğun e'de bire düştüğü yükseklik
constexpr double AirK[3] = {5.8e-3, 13.5e-3, 33.1e-3};             // saçılma, 1/km (680, 550, 440 nm)
constexpr double OzoneK[3] = {0.65e-3, 1.88e-3, 0.085e-3};
constexpr double HazeK = 4.0e-3, HazeLoss = 1.11;                  // pus: her dalga boyunda aynı; bir bölümü soğurulur
constexpr double Pi4 = 3.14159265358979 * 4.0;

struct FDepth { double Air = 0, Haze = 0, Ozone = 0; };
double Exit(double R, double Mu) { return -R * Mu + std::sqrt(R * R * (Mu * Mu - 1.0) + Top * Top); }

void AddDepth(FDepth& D, double R, double Step)
{
	const double H = R - Ground;
	D.Air += std::exp(-H / AirH) * Step;
	D.Haze += std::exp(-H / HazeH) * Step;
	D.Ozone += std::max(0.0, 1.0 - std::fabs(H - 25.0) / 15.0) * Step;
}

// Noktadan atmosferin dışına kadar; dünya araya giriyorsa ışık gelmez
bool Outward(double R, double Mu, FDepth& D)
{
	if (Mu < 0.0 && R * std::sqrt(1.0 - Mu * Mu) < Ground) return false;
	constexpr int N = 16;
	const double L = Exit(R, Mu);
	double Prev = 0.0;
	for (int I = 0; I < N; ++I) // yakın kısım yoğundur: adımlar uzaklaştıkça büyür
	{
		const double Next = L * std::pow((I + 1.0) / N, 2.0), T = 0.5 * (Prev + Next);
		AddDepth(D, std::sqrt(R * R + T * T + 2.0 * R * T * Mu), Next - Prev);
		Prev = Next;
	}
	return true;
}
double Through(const FDepth& D, int C, double Pus) { return std::exp(-(AirK[C] * D.Air + HazeK * HazeLoss * Pus * D.Haze + OzoneK[C] * D.Ozone)); }
} // namespace

FAtmosphere FAtmosphere::At(float SunAltitudeDeg, float Pus)
{
	FAtmosphere Out;
	const double Rad = 3.14159265358979 / 180.0, Sa = std::sin(SunAltitudeDeg * Rad), P = Pus;
	const double R0 = Ground + 0.05;
	{
		FDepth D;
		const double Low = std::max(Sa, std::sin(-0.4 * Rad)); // ufuktaki güneşin kendisi
		if (Outward(R0, Low, D))
		{
			Out.Sun = {static_cast<float>(Through(D, 0, P)), static_cast<float>(Through(D, 1, P)), static_cast<float>(Through(D, 2, P))};
		}
	}
	for (size_t K = 0; K < Heights.size(); ++K)
	{
		const double Mu = std::sin(Heights[K] * Rad), L = Exit(R0, Mu);
		double AirSum[3] = {}, HazeSum[3] = {}, Prev = 0.0;
		FDepth View;
		constexpr int N = 28;
		for (int I = 0; I < N; ++I)
		{
			const double Next = L * std::pow((I + 1.0) / N, 1.8), Step = Next - Prev, T = 0.5 * (Prev + Next);
			Prev = Next;
			const double R = std::sqrt(R0 * R0 + T * T + 2.0 * R0 * T * Mu);
			AddDepth(View, R, Step * 0.5);
			// Güneşe dik bakış düzlemi: yerel başucuna göre güneşin yüksekliği yolda R0/R kadar değişir
			const double SunMu = std::clamp(Sa * (R0 + T * Mu) / R, -1.0, 1.0);
			FDepth D = View;
			if (Outward(R, SunMu, D))
			{
				const double H = R - Ground, A = std::exp(-H / AirH) * Step, M = std::exp(-H / HazeH) * Step;
				for (int C = 0; C < 3; ++C)
				{
					const double Tr = Through(D, C, P);
					AirSum[C] += AirK[C] * A * Tr;
					HazeSum[C] += HazeK * P * M * Tr;
				}
			}
			AddDepth(View, R, Step * 0.5);
		}
		Out.Air[K] = {static_cast<float>(AirSum[0]), static_cast<float>(AirSum[1]), static_cast<float>(AirSum[2])};
		Out.Haze[K] = {static_cast<float>(HazeSum[0]), static_cast<float>(HazeSum[1]), static_cast<float>(HazeSum[2])};
	}
	return Out;
}

FAirColor FAtmosphere::Radiance(size_t H, float Cos) const
{
	const float Ray = static_cast<float>(3.0 / (4.0 * Pi4)) * (1.0f + Cos * Cos), G = HazeG;
	const float Mie = static_cast<float>(1.0 / Pi4) * (1.0f - G * G) / std::pow(1.0f + G * G - 2.0f * G * Cos, 1.5f);
	return {Air[H].R * Ray + Haze[H].R * Mie, Air[H].G * Ray + Haze[H].G * Mie, Air[H].B * Ray + Haze[H].B * Mie};
}
} // namespace Kofte
