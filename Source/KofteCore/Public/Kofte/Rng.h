#pragma once
#include "Kofte/Types.h"

namespace Kofte
{
// PCG32: her platformda aynı diziyi üretir; kayıttan devam edince oyun birebir aynı sürer.
struct FRng
{
	uint64_t State = 0;
	uint64_t Inc = 1;

	explicit FRng(uint64_t Seed = 20260401u, uint64_t Stream = 54u)
	{
		Inc = (Stream << 1u) | 1u;
		Next();
		State += Seed;
		Next();
	}
	uint32_t Next()
	{
		const uint64_t Old = State;
		State = Old * 6364136223846793005ULL + Inc;
		const uint32_t XorShifted = static_cast<uint32_t>(((Old >> 18u) ^ Old) >> 27u);
		const uint32_t Rot = static_cast<uint32_t>(Old >> 59u);
		return (XorShifted >> Rot) | (XorShifted << ((32u - Rot) & 31u));
	}
	float Unit() { return static_cast<float>(Next() >> 8) * (1.0f / 16777216.0f); } // [0,1)
	float Range(float A, float B) { return A + (B - A) * Unit(); }
	int32_t Int(int32_t A, int32_t B) { return A + static_cast<int32_t>(Next() % static_cast<uint32_t>(B - A + 1)); } // iki uç dahil
	bool Chance(float P) { return Unit() < P; }
	float Gauss() // yaklaşık N(0,1): 12 düzgün sayının toplamı; log/cos farklarından etkilenmez
	{
		float S = 0.0f;
		for (int I = 0; I < 12; ++I) S += Unit();
		return S - 6.0f;
	}
	template <class T> const T& Pick(const std::vector<T>& V) { return V[static_cast<size_t>(Int(0, static_cast<int32_t>(V.size()) - 1))]; }
	template <class Ar> void Serialize(Ar& A) { A & State & Inc; }
};
} // namespace Kofte
