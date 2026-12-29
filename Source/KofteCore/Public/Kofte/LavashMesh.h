#pragma once
#include "Kofte/Wrap.h"

namespace Kofte
{
struct FMeshBuffers
{
	std::vector<FVec3> Positions; // cm; lavaş XY düzleminde, Z yukarı
	std::vector<FVec3> Normals;
	std::vector<FVec2> UVs;
	std::vector<uint32_t> Indices;
	void Clear() { Positions.clear(); Normals.clear(); UVs.clear(); Indices.clear(); }
};

// Lavaşın geometrisi: düz disk -> yan katlama -> Arşimet spirali şeklinde rulo.
// Kâğıt gibi davranır (boyu uzamaz); UE5, test ve önizleme aynı fonksiyonu kullanır.
class KOFTECORE_API FLavashSurface
{
public:
	FLavashSurface(float Roll01, float Fold01, float FillVolumeCm3, float SkewCm);
	explicit FLavashSurface(const FWrapBuild& B, float SkewCm = 0.0f)
		: FLavashSurface(B.RollProgress(), B.SideFold(), B.FillVolume(), SkewCm) {}
	// (X, Y): düz lavaştaki nokta, Height: lavaşın üstündeki yükseklik (iç malzeme için)
	FVec3 Map(float X, float Y, float Height = 0.0f) const;
	float OuterRadius() const { return Outer; }
	float FrontY() const { return Front; } // rulonun masaya değdiği çizgi
	bool IsRolled(float Y) const { return Roll > 0.0f && Y < Front; } // düz lavaştaki bu çizgi ruloya girdi mi

private:
	float Theta(float S) const;
	float Roll, Fold, Skew, Inner, Front, Total, Outer, ThetaEnd;
};

KOFTECORE_API void BuildLavashMesh(const FLavashSurface& S, FMeshBuffers& Out, int32_t Nu = 28, int32_t Nv = 56);
// Çiğ köfte yayıntısı: yükseklik alanından yumuşatılmış ağ (ruloya girince birlikte kıvrılır)
KOFTECORE_API void BuildFillMesh(const FWrapBuild& B, const FLavashSurface& S, FMeshBuffers& Out);
} // namespace Kofte
