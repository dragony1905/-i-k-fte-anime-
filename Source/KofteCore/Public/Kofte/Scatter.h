#pragma once
#include "Kofte/Types.h"
#include <cstdint>
#include <vector>

namespace Kofte
{
// Tohumdan üretilen sokak serpintisi: ağaçların altına ve rüzgârla kaldırım kenarına toplanan yapraklar, duvar diplerinde ot, çakıl.
// Aynı tohum ve ay hep aynı sokağı verir; her yeni oyun farklıdır.
enum class ELitter : uint8_t { Petal, Leaf, Grass, Pebble };
struct FLitter { ELitter Kind; FVec2 At; float Yaw = 0, Tilt = 0, Size = 0, Tone = 0; }; // Size: metre, Tone: 0..1 renk oynaması
struct FRect { float X0, Y0, X1, Y1; bool Has(FVec2 P, float Pad = 0) const { return P.X > X0 - Pad && P.X < X1 + Pad && P.Y > Y0 - Pad && P.Y < Y1 + Pad; } };
struct FScatterPlan
{
	std::vector<FVec2> Sakura, Green;  // ağaç gövdeleri
	std::vector<FRect> Solid;          // binalar: içine düşmez, dibinde ot biter
	std::vector<float> Kerbs;          // caddeye paralel kaldırım kenarları (Y)
	FRect Area{-44, -16, 44, 30};
};
KOFTECORE_API std::vector<FLitter> Scatter(const FScatterPlan& Plan, uint64_t Seed, int32_t Month, int32_t Budget);
} // namespace Kofte
