#include "Kofte/Districts.h"
#include <algorithm>
#include <cmath>

namespace Kofte
{
float DistanceTo(const FRect& R, FVec2 P)
{
	const float X = std::max({R.X0 - P.X, 0.0f, P.X - R.X1}), Y = std::max({R.Y0 - P.Y, 0.0f, P.Y - R.Y1});
	return std::sqrt(X * X + Y * Y);
}

const FCityMap& FCityMap::Get()
{
	static const FCityMap Map({
		{"hoshino", "Hoshinodai", "neighborhood_layout", {-46.0f, -17.0f, 46.0f, 44.0f}, {{-45.3f, -15.4f, 45.3f, 34.35f}, {-41.8f, 34.0f, -26.2f, 37.3f}}, true},
		// Caddenin doğusu: büyük cami, avlusu ve şehir meydanı (Tools/Blender/meydan.py)
		{"meydan", "Hoşino Meydanı", "meydan_layout", {46.0f, -22.0f, 124.0f, 33.0f}, {{45.0f, -5.6f, 92.6f, 5.6f}, {46.4f, 5.4f, 92.6f, 32.8f}, {92.4f, -21.4f, 123.0f, 32.4f}}, false},
		// Meydanın doğusu: büyük park (Tools/Blender/park.py); giriş çitin 0-6 m arasındaki açıklığı
		{"park", "Büyük Park", "park_layout", {124.0f, -22.0f, 190.0f, 33.0f}, {{122.8f, 0.45f, 125.4f, 5.55f}, {125.2f, -21.0f, 189.0f, 32.0f}}, false},
	});
	return Map;
}

bool FCityMap::Walkable(FVec2 P, float Slack) const
{
	for (const FDistrict& D : List) for (const FRect& R : D.Walk) if (R.Has(P, Slack)) return true;
	return false;
}

int32_t FCityMap::At(FVec2 P) const
{
	for (size_t I = 0; I < List.size(); ++I) for (const FRect& R : List[I].Walk) if (R.Has(P, 0.0f)) return static_cast<int32_t>(I);
	return -1;
}

std::vector<bool> FCityMap::Wanted(FVec2 P, const std::vector<bool>& Now, float Load, float Drop) const
{
	std::vector<bool> Out(List.size(), false);
	for (size_t I = 0; I < List.size(); ++I)
	{
		const float D = DistanceTo(List[I].Bounds, P);
		Out[I] = List[I].bAlways || D < Load || (I < Now.size() && Now[I] && D < Drop);
	}
	return Out;
}

std::vector<FEdge> FCityMap::Edges() const
{
	std::vector<FRect> All;
	for (const FDistrict& D : List) All.insert(All.end(), D.Walk.begin(), D.Walk.end());
	std::vector<FEdge> Out;
	constexpr float Eps = 0.02f;
	auto Inside = [&All](FVec2 P) { for (const FRect& R : All) if (R.Has(P, 0.0f)) return true; return false; };
	for (const FRect& R : All)
	{
		for (int32_t Side = 0; Side < 4; ++Side)
		{
			const bool bAlongX = Side < 2;
			const float Fixed = Side == 0 ? R.Y0 : Side == 1 ? R.Y1 : Side == 2 ? R.X0 : R.X1, Dir = Side % 2 ? 1.0f : -1.0f;
			const float From = bAlongX ? R.X0 : R.Y0, To = bAlongX ? R.X1 : R.Y1;
			// Kenar, öteki dikdörtgenlerin köşelerinde bölünür; dışı da gezilebilen parça duvar olmaz
			std::vector<float> Cuts{From, To};
			for (const FRect& O : All) for (const float C : {bAlongX ? O.X0 : O.Y0, bAlongX ? O.X1 : O.Y1}) if (C > From && C < To) Cuts.push_back(C);
			std::sort(Cuts.begin(), Cuts.end());
			float Start = From;
			bool bOpen = false;
			auto Flush = [&](float End) { if (bOpen && End - Start > Eps) Out.push_back(bAlongX ? FEdge{{Start, Fixed}, {End, Fixed}, {0.0f, Dir}} : FEdge{{Fixed, Start}, {Fixed, End}, {Dir, 0.0f}}); bOpen = false; };
			for (size_t K = 0; K + 1 < Cuts.size(); ++K)
			{
				if (Cuts[K + 1] - Cuts[K] < Eps) continue;
				const float Mid = (Cuts[K] + Cuts[K + 1]) * 0.5f, Beyond = Fixed + Dir * Eps;
				const bool bWall = !Inside(bAlongX ? FVec2(Mid, Beyond) : FVec2(Beyond, Mid));
				if (bWall && !bOpen) { bOpen = true; Start = Cuts[K]; }
				else if (!bWall) Flush(Cuts[K]);
			}
			Flush(To);
		}
	}
	return Out;
}
} // namespace Kofte
