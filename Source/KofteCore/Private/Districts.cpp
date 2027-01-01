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
		{"hoshino", "Hoshinodai", "neighborhood_layout", {-46.0f, -17.0f, 46.0f, 44.0f}, {{-45.3f, -15.4f, 45.3f, 34.35f}, {-41.8f, 34.0f, -26.2f, 37.35f}, {-45.7f, 37.2f, -8.3f, 39.15f}, {-20.35f, 35.05f, -13.65f, 37.4f}}, true},
		// Caddenin doğusu: büyük cami, avlusu ve şehir meydanı (Tools/Blender/meydan.py)
		{"meydan", "Hoşino Meydanı", "meydan_layout", {46.0f, -22.0f, 124.0f, 33.0f}, {{45.0f, -5.6f, 92.6f, 5.6f}, {46.4f, 5.4f, 92.6f, 32.8f}, {92.4f, -21.4f, 123.0f, 32.4f}, {45.6f, -22.4f, 55.7f, -5.4f}}, false},
		// Meydanın doğusu: büyük park (Tools/Blender/park.py); giriş çitin 0-6 m arasındaki açıklığı
		{"park", "Büyük Park", "park_layout", {124.0f, -22.0f, 190.0f, 33.0f}, {{122.8f, 0.47f, 125.4f, 5.43f}, {125.2f, -21.0f, 189.0f, 32.0f}}, false},
		// Meydanın güneyi: çarşı (Tools/Blender/carsi.py), onun doğusu: okul ve hastane (Tools/Blender/okul.py)
		{"carsi", "Çarşı", "carsi_layout", {66.0f, -84.0f, 150.0f, -22.0f}, {{104.4f, -22.6f, 109.6f, -21.2f}, {92.6f, -25.9f, 123.4f, -22.4f}, {101.3f, -48.0f, 112.7f, -25.7f}, {66.9f, -58.7f, 150.2f, -47.3f}, {68.0f, -47.5f, 91.2f, -36.2f}, {112.5f, -35.1f, 115.5f, -28.1f}, {112.5f, -37.9f, 122.9f, -35.5f}, {119.2f, -38.45f, 120.6f, -37.7f}, {77.0f, -61.4f, 84.5f, -58.5f}, {119.15f, -84.6f, 123.45f, -58.5f}, {131.6f, -47.5f, 138.4f, -45.4f}}, false},
		{"okul", "Okul Yolu", "okul_layout", {150.0f, -84.0f, 232.0f, -22.0f}, {{149.0f, -58.35f, 228.3f, -47.65f}, {151.9f, -48.0f, 192.8f, -32.9f}, {192.6f, -48.0f, 228.8f, -23.7f}, {151.0f, -69.6f, 186.4f, -58.2f}, {151.0f, -82.8f, 157.8f, -58.2f}, {190.2f, -59.7f, 205.6f, -58.2f}, {205.9f, -63.0f, 220.1f, -58.2f}, {221.6f, -59.7f, 230.8f, -58.2f}}, false},
		// Çarşının güneyi: istasyon, kordon, kumsal ve iskele (Tools/Blender/sahil.py). Alan batıda hattı da kapsar: trenle gelirken kurulu olur
		{"sahil", "Sahil", "sahil_layout", {-70.0f, -150.0f, 150.0f, -80.0f}, {{26.4f, -95.65f, 66.9f, -90.3f}, {28.2f, -90.65f, 43.8f, -87.35f}, {24.3f, -87.45f, 61.7f, -85.5f}, {49.65f, -89.6f, 56.35f, -87.25f}, {119.15f, -85.2f, 123.45f, -84.0f}, {66.6f, -95.65f, 149.4f, -84.6f}, {96.2f, -97.9f, 101.8f, -95.4f}, {119.0f, -97.9f, 123.6f, -95.4f}, {67.8f, -121.6f, 148.3f, -97.4f}, {130.95f, -135.0f, 133.05f, -113.0f}, {129.65f, -138.7f, 134.35f, -134.7f}}, false},
		// Caddeyi çarşıya bağlayan yol (Tools/Blender/baglanti.py); araçla da gidilir
		{"baglanti", "Bağlantı Yolu", "baglanti_layout", {38.0f, -64.0f, 66.0f, -22.0f}, {{45.6f, -46.0f, 55.7f, -22.0f}, {46.4f, -52.0f, 57.0f, -45.0f}, {48.6f, -56.4f, 62.0f, -50.0f}, {54.0f, -58.1f, 67.4f, -47.8f}}, false},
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
