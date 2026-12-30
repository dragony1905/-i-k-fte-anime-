#include "Kofte/Scatter.h"
#include "Kofte/Rng.h"
#include <cmath>

namespace Kofte
{
namespace
{
float Hash(int32_t X, int32_t Y, uint64_t S)
{
	uint64_t H = S ^ (static_cast<uint64_t>(static_cast<uint32_t>(X)) * 0x9E3779B97F4A7C15ull) ^ (static_cast<uint64_t>(static_cast<uint32_t>(Y)) * 0xC2B2AE3D27D4EB4Full);
	H = (H ^ (H >> 30)) * 0xBF58476D1CE4E5B9ull;
	H = (H ^ (H >> 27)) * 0x94D049BB133111EBull;
	return static_cast<float>((H ^ (H >> 31)) >> 40) / 16777216.0f;
}
// Değer gürültüsü 0..1: serpinti öbek öbek dursun
float Clump(FVec2 P, float Cell, uint64_t S)
{
	const float X = P.X / Cell, Y = P.Y / Cell, FX = std::floor(X), FY = std::floor(Y);
	const int32_t I = static_cast<int32_t>(FX), J = static_cast<int32_t>(FY);
	const float U = SmoothStep(0.0f, 1.0f, X - FX), V = SmoothStep(0.0f, 1.0f, Y - FY);
	return Lerp(Lerp(Hash(I, J, S), Hash(I + 1, J, S), U), Lerp(Hash(I, J + 1, S), Hash(I + 1, J + 1, S), U), V);
}
} // namespace

std::vector<FLitter> Scatter(const FScatterPlan& Plan, uint64_t Seed, int32_t Month, int32_t Budget)
{
	std::vector<FLitter> Out;
	if (Budget <= 0) return Out;
	Out.reserve(static_cast<size_t>(Budget));
	FRng R(Seed * 2654435761ull + 77ull);
	auto Free = [&Plan](FVec2 P) { if (!Plan.Area.Has(P)) return false; for (const FRect& B : Plan.Solid) if (B.Has(P, 0.04f)) return false; return true; };
	const bool bBloom = Month >= 3 && Month <= 5, bFall = Month >= 10 && Month <= 12;
	const int32_t Petals = Plan.Sakura.empty() ? 0 : Budget * (bBloom ? 55 : 8) / 100, Leaves = Plan.Green.empty() && Plan.Sakura.empty() ? 0 : Budget * (bFall ? 50 : 10) / 100;
	const int32_t Grass = Plan.Solid.empty() ? 0 : Budget * (bBloom || !bFall ? 25 : 15) / 100;

	// Yapraklar: ağacın çevresine sık, uzağa seyrek; üçte biri rüzgârla kaldırım kenarına süpürülmüş
	auto Fallen = [&](ELitter Kind, const std::vector<FVec2>& Trees, int32_t Count, float Spread, float Lo, float Hi)
	{
		for (int32_t I = 0, Try = 0; I < Count && Try < Count * 8; ++Try)
		{
			const FVec2 T = Trees[static_cast<size_t>(R.Int(0, static_cast<int32_t>(Trees.size()) - 1))];
			const float A = R.Range(0.0f, 6.2831853f), D = Spread * std::sqrt(-0.5f * std::log(std::max(1.0e-4f, R.Range(0.0f, 1.0f))));
			FVec2 P(T.X + std::cos(A) * D, T.Y + std::sin(A) * D);
			if (!Plan.Kerbs.empty() && R.Range(0.0f, 1.0f) < 0.34f)
			{
				float Best = Plan.Kerbs[0];
				for (const float K : Plan.Kerbs) if (std::fabs(K - P.Y) < std::fabs(Best - P.Y)) Best = K;
				if (std::fabs(Best - P.Y) < 3.5f) P.Y = Best + (Best > 0 ? -1.0f : 1.0f) * (0.03f + 0.22f * R.Range(0.0f, 1.0f) * R.Range(0.0f, 1.0f)); // yolun olduğu yan
			}
			if (!Free(P) || Clump(P, 0.9f, Seed) < R.Range(0.15f, 0.75f)) continue;
			Out.push_back({Kind, P, R.Range(0.0f, 360.0f), R.Range(-14.0f, 14.0f), R.Range(Lo, Hi), R.Range(0.0f, 1.0f)});
			++I;
		}
	};
	if (Petals) Fallen(ELitter::Petal, Plan.Sakura, Petals, 3.6f, 0.016f, 0.026f);
	if (Leaves) Fallen(ELitter::Leaf, Plan.Green.empty() ? Plan.Sakura : Plan.Green, Leaves, 3.2f, 0.035f, 0.065f);

	// Ot: bina diplerinde, 1-12 cm açıkta, öbekler hâlinde
	for (int32_t I = 0, Try = 0; I < Grass && Try < Grass * 10; ++Try)
	{
		const FRect& B = Plan.Solid[static_cast<size_t>(R.Int(0, static_cast<int32_t>(Plan.Solid.size()) - 1))];
		const float W = B.X1 - B.X0, H = B.Y1 - B.Y0, Gap = 0.05f + 0.07f * R.Range(0.0f, 1.0f);
		float T = R.Range(0.0f, 2.0f * (W + H));
		FVec2 P;
		if (T < W) P = FVec2(B.X0 + T, B.Y0 - Gap);
		else if ((T -= W) < W) P = FVec2(B.X0 + T, B.Y1 + Gap);
		else if ((T -= W) < H) P = FVec2(B.X0 - Gap, B.Y0 + T);
		else P = FVec2(B.X1 + Gap, B.Y0 + T - H);
		if (!Free(P) || Clump(P, 1.3f, Seed + 5) < 0.52f) continue;
		Out.push_back({ELitter::Grass, P, R.Range(0.0f, 360.0f), R.Range(-10.0f, 10.0f), R.Range(0.05f, 0.14f), R.Range(0.0f, 1.0f)});
		++I;
	}
	for (int32_t Try = 0; static_cast<int32_t>(Out.size()) < Budget && Try < Budget * 6; ++Try)
	{
		FVec2 P(R.Range(Plan.Area.X0, Plan.Area.X1), R.Range(Plan.Area.Y0, Plan.Area.Y1));
		if (!Plan.Kerbs.empty() && R.Range(0.0f, 1.0f) < 0.6f) { const float K = Plan.Kerbs[static_cast<size_t>(R.Int(0, static_cast<int32_t>(Plan.Kerbs.size()) - 1))]; P.Y = K + (K > 0 ? -1.0f : 1.0f) * R.Range(0.02f, 0.30f); }
		if (!Free(P) || Clump(P, 1.7f, Seed + 9) < 0.55f) continue;
		Out.push_back({ELitter::Pebble, P, R.Range(0.0f, 360.0f), 0.0f, R.Range(0.006f, 0.018f), R.Range(0.0f, 1.0f)});
	}
	return Out;
}
} // namespace Kofte
