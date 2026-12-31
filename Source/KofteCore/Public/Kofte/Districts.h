#pragma once
#include "Kofte/Scatter.h"
#include <vector>

// Şehrin bölgeleri: nerede gezilebildiği, dünyanın kenarının nereden geçtiği ve hangi bölgenin kurulu tutulacağı.
namespace Kofte
{
struct FDistrict
{
	const char* Id;
	const char* NameTr;
	const char* Layout;          // Content/Data/<Layout>.json
	FRect Bounds;                // kurulup kaldırılmasına karar veren alan (m)
	std::vector<FRect> Walk;     // gezilebilen dikdörtgenler; komşu bölgeninkiyle değiyorsa geçiş açıktır
	bool bAlways = false;        // hiç kaldırılmaz (oyuncunun mahallesi)
};

// Gezilebilen alanın dış kenarından bir parça; Out dışarıya bakar
struct FEdge { FVec2 A, B, Out; };

class KOFTECORE_API FCityMap
{
public:
	static const FCityMap& Get();
	explicit FCityMap(std::vector<FDistrict> In) : List(std::move(In)) {}
	const std::vector<FDistrict>& Districts() const { return List; }
	bool Walkable(FVec2 P, float Slack = 0.0f) const;
	int32_t At(FVec2 P) const;                                 // bulunduğu bölge; dışarıdaysa -1
	// Kurulu olması gerekenler. Load'dan yakındaki kurulur, Drop'tan uzaktaki kaldırılır, arada bir önceki hâli korunur
	std::vector<bool> Wanted(FVec2 P, const std::vector<bool>& Now, float Load = 55.0f, float Drop = 80.0f) const;
	std::vector<FEdge> Edges() const;                          // bölgelerin birleşiminin dış sınırı; iç geçişlerde duvar yoktur

private:
	std::vector<FDistrict> List;
};

KOFTECORE_API float DistanceTo(const FRect& R, FVec2 P);        // içindeyse 0
} // namespace Kofte
