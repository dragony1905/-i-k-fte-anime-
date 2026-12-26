#include "Kofte/LavashMesh.h"

namespace Kofte
{
namespace
{
constexpr float R0 = FWrapBuild::RadiusCm;
constexpr float Layer = 0.24f;    // üst üste binen katların etkin kalınlığı (cm)
constexpr float FoldLine = 11.0f; // yan katlama çizgisi

void GridNormals(FMeshBuffers& M, int32_t Nu, int32_t Nv)
{
	M.Normals.assign(M.Positions.size(), FVec3());
	auto At = [&](int32_t U, int32_t V) { return M.Positions[static_cast<size_t>(Clamp(V, 0, Nv) * (Nu + 1) + Clamp(U, 0, Nu))]; };
	for (int32_t V = 0; V <= Nv; ++V)
		for (int32_t U = 0; U <= Nu; ++U)
		{
			const FVec3 Normal = Cross(At(U + 1, V) - At(U - 1, V), At(U, V + 1) - At(U, V - 1));
			const float L = Normal.Len();
			M.Normals[static_cast<size_t>(V * (Nu + 1) + U)] = L > 1e-6f ? Normal * (1.0f / L) : FVec3(0, 0, 1);
		}
}
} // namespace

FLavashSurface::FLavashSurface(float Roll01, float Fold01, float FillVolumeCm3, float SkewCm)
	: Roll(Clamp01(Roll01)), Fold(Clamp01(Fold01)), Skew(SkewCm)
{
	const float Length = 2.0f * FoldLine;
	Inner = std::max(1.0f, std::sqrt(std::max(0.0f, FillVolumeCm3) / (Pi * Length)));
	Total = 2.0f * R0 * Roll;
	Front = -R0 + Total;
	ThetaEnd = Theta(Total);
	Outer = Inner + Layer * ThetaEnd / (2.0f * Pi);
}

// Yay uzunluğu S olan spiral noktasının açısı: S = Inner*θ + Layer*θ²/(4π)
float FLavashSurface::Theta(float S) const
{
	return (std::sqrt(Inner * Inner + Layer * S / Pi) - Inner) * 2.0f * Pi / Layer;
}

FVec3 FLavashSurface::Map(float X, float Y, float Height) const
{
	float Z = Height;
	const float Side = std::fabs(X) - FoldLine;
	if (Side > 0.0f && Fold > 0.0f)
	{
		const float A = Pi * 0.97f * Fold;
		X = (X > 0.0f ? 1.0f : -1.0f) * (FoldLine + Side * std::cos(A));
		Z = Side * std::sin(A) + 0.12f * Fold + Height * std::cos(A);
	}
	const float S = Y + R0;
	if (S >= Total || Roll <= 0.0f) return {X, Y, std::max(0.0f, Z)};
	const float T = Theta(S);
	const float Phi = ThetaEnd - T;
	const float Rad = std::max(0.05f, Inner + Layer * T / (2.0f * Pi) - Z); // sayfanın üstü rulonun içine bakar
	return {X + Skew * (S / (2.0f * R0)), Front - Rad * std::sin(Phi), Outer - Rad * std::cos(Phi)};
}

void BuildLavashMesh(const FLavashSurface& S, FMeshBuffers& M, int32_t Nu, int32_t Nv)
{
	M.Clear();
	const size_t Count = static_cast<size_t>((Nu + 1) * (Nv + 1));
	M.Positions.reserve(Count);
	M.UVs.reserve(Count);
	M.Indices.reserve(static_cast<size_t>(Nu * Nv * 6));
	for (int32_t V = 0; V <= Nv; ++V)
	{
		const float Y = R0 * 0.998f * (2.0f * static_cast<float>(V) / static_cast<float>(Nv) - 1.0f);
		const float W = std::sqrt(std::max(0.0f, R0 * R0 - Y * Y));
		for (int32_t U = 0; U <= Nu; ++U)
		{
			const float X = W * (2.0f * static_cast<float>(U) / static_cast<float>(Nu) - 1.0f);
			M.Positions.push_back(S.Map(X, Y));
			M.UVs.push_back({X / (2.0f * R0) + 0.5f, 0.5f - Y / (2.0f * R0)});
		}
	}
	for (int32_t V = 0; V < Nv; ++V)
		for (int32_t U = 0; U < Nu; ++U)
		{
			const uint32_t A = static_cast<uint32_t>(V * (Nu + 1) + U), B = A + 1, C = A + static_cast<uint32_t>(Nu + 1), D = C + 1;
			for (uint32_t I : {A, B, D, A, D, C}) M.Indices.push_back(I);
		}
	GridNormals(M, Nu, Nv);
}

void BuildFillMesh(const FWrapBuild& B, const FLavashSurface& S, FMeshBuffers& M)
{
	M.Clear();
	constexpr int32_t N = FWrapBuild::N;
	auto CellH = [&](int32_t Ix, int32_t Iy) -> float
	{
		if (Ix < 0 || Iy < 0 || Ix >= N || Iy >= N) return 0.0f;
		return B.CellGrams(EIngredient::CigKofte, Ix, Iy) / Info(EIngredient::CigKofte).Density;
	};
	std::vector<float> H(static_cast<size_t>((N + 1) * (N + 1)));
	for (int32_t Y = 0; Y <= N; ++Y)
		for (int32_t X = 0; X <= N; ++X)
		{
			const float Mean = 0.25f * (CellH(X - 1, Y - 1) + CellH(X, Y - 1) + CellH(X - 1, Y) + CellH(X, Y));
			// yüzeyde parmak izi gibi küçük, düzenli dalga
			const float Bump = 1.0f + 0.10f * std::sin(static_cast<float>(X) * 1.9f) * std::sin(static_cast<float>(Y) * 2.3f + static_cast<float>(X));
			H[static_cast<size_t>(Y * (N + 1) + X)] = Mean * Bump;
			const float Px = static_cast<float>(X - N / 2), Py = static_cast<float>(Y - N / 2);
			M.Positions.push_back(S.Map(Px, Py, Mean * Bump + 0.05f));
			M.UVs.push_back({Px / 12.0f, Py / 12.0f});
		}
	for (int32_t Y = 0; Y < N; ++Y)
		for (int32_t X = 0; X < N; ++X)
		{
			const uint32_t A = static_cast<uint32_t>(Y * (N + 1) + X), Bi = A + 1, C = A + static_cast<uint32_t>(N + 1), D = C + 1;
			if (std::max({H[A], H[Bi], H[C], H[D]}) < 0.06f) continue;
			for (uint32_t I : {A, Bi, D, A, D, C}) M.Indices.push_back(I);
		}
	GridNormals(M, N, N);
}
} // namespace Kofte
