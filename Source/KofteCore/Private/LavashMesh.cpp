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
	constexpr int32_t N = FWrapBuild::N, F = 2 * N; // görüntü ızgarası çekirdekten iki kat ince
	auto CellH = [&](int32_t Ix, int32_t Iy) -> float
	{
		if (Ix < 0 || Iy < 0 || Ix >= N || Iy >= N) return 0.0f;
		return B.CellGrams(EIngredient::CigKofte, Ix, Iy) / Info(EIngredient::CigKofte).Density;
	};
	// Hücre ortalarından yumuşak yüzey: köşeli hücre sınırı görünmez
	auto Corner = [&](int32_t X, int32_t Y) { return 0.25f * (CellH(X - 1, Y - 1) + CellH(X, Y - 1) + CellH(X - 1, Y) + CellH(X, Y)); };
	constexpr size_t Side = static_cast<size_t>(F + 1);
	std::vector<float> Raw(Side * Side), H(Side * Side);
	for (int32_t Y = 0; Y <= F; ++Y)
		for (int32_t X = 0; X <= F; ++X)
		{
			const int32_t Cx = X / 2, Cy = Y / 2, Dx = X & 1, Dy = Y & 1;
			Raw[static_cast<size_t>(Y) * Side + static_cast<size_t>(X)] = 0.25f * (Corner(Cx, Cy) + Corner(Cx + Dx, Cy) + Corner(Cx, Cy + Dy) + Corner(Cx + Dx, Cy + Dy));
		}
	auto At = [&](int32_t X, int32_t Y) { return X < 0 || Y < 0 || X > F || Y > F ? 0.0f : Raw[static_cast<size_t>(Y) * Side + static_cast<size_t>(X)]; };
	float Peak = 0.0f;
	for (int32_t Y = 0; Y <= F; ++Y)
		for (int32_t X = 0; X <= F; ++X)
		{
			const float V = 0.25f * At(X, Y) + 0.125f * (At(X - 1, Y) + At(X + 1, Y) + At(X, Y - 1) + At(X, Y + 1)) + 0.0625f * (At(X - 1, Y - 1) + At(X + 1, Y - 1) + At(X - 1, Y + 1) + At(X + 1, Y + 1));
			H[static_cast<size_t>(Y) * Side + static_cast<size_t>(X)] = V;
			Peak = std::max(Peak, V);
		}
	if (Peak < 0.05f) return;
	const float Edge = std::min(0.12f, Peak * 0.35f); // kenar çizgisi: bu yükseklikten kesilir
	auto Push = [&](float X, float Y, float V) -> uint32_t
	{
		const float Px = X * 0.5f - static_cast<float>(N / 2), Py = Y * 0.5f - static_cast<float>(N / 2);
		// yüzeyde parmak izi gibi küçük, düzenli dalga; kenarda lavaşa yuvarlanarak iner
		const float Bump = 1.0f + 0.10f * std::sin(Px * 1.9f) * std::sin(Py * 2.3f + Px), T = Clamp((V - Edge) / (Edge + 0.10f), 0.0f, 1.0f);
		M.Positions.push_back(S.Map(Px, Py, V * Bump * std::sqrt(T * (2.0f - T)) + 0.05f));
		M.UVs.push_back({Px / 12.0f, Py / 12.0f});
		// eğimden yüzey yönü
		const int32_t Ix = static_cast<int32_t>(X), Iy = static_cast<int32_t>(Y);
		const auto Hs = [&](int32_t A, int32_t C) { return A < 0 || C < 0 || A > F || C > F ? 0.0f : H[static_cast<size_t>(C) * Side + static_cast<size_t>(A)]; };
		const FVec3 O = S.Map(Px, Py, 0.0f), U = S.Map(Px + 0.05f, Py, 0.0f) - O, W = S.Map(Px, Py + 0.05f, 0.0f) - O;
		FVec3 Up{U.Y * W.Z - U.Z * W.Y, U.Z * W.X - U.X * W.Z, U.X * W.Y - U.Y * W.X};
		const float L = std::sqrt(Up.X * Up.X + Up.Y * Up.Y + Up.Z * Up.Z) + 1e-9f, Gx = Hs(Ix + 1, Iy) - Hs(Ix - 1, Iy), Gy = Hs(Ix, Iy + 1) - Hs(Ix, Iy - 1), K = 1.0f + 2.0f * (1.0f - T);
		FVec3 Nn = Up * (1.0f / L) - U * (20.0f * Gx * K) - W * (20.0f * Gy * K);
		const float Q = std::sqrt(Nn.X * Nn.X + Nn.Y * Nn.Y + Nn.Z * Nn.Z) + 1e-9f;
		M.Normals.push_back(Nn * (1.0f / Q));
		return static_cast<uint32_t>(M.Positions.size() - 1);
	};
	constexpr uint32_t None = 0xffffffffu;
	std::vector<uint32_t> Vert(Side * Side, None), EdgeX(Side * Side, None), EdgeY(Side * Side, None), EdgeD(Side * Side, None);
	auto Index = [](int32_t X, int32_t Y) { return static_cast<size_t>(Y) * Side + static_cast<size_t>(X); };
	auto Point = [&](int32_t X, int32_t Y) { uint32_t& V = Vert[Index(X, Y)]; if (V == None) V = Push(static_cast<float>(X), static_cast<float>(Y), H[Index(X, Y)]); return V; };
	// A ile B arasında yüksekliğin eşiği kestiği nokta; komşu üçgenler aynı noktayı paylaşır
	auto Cut = [&](int32_t Ax, int32_t Ay, int32_t Bx, int32_t By)
	{
		if (Bx < Ax || (Bx == Ax && By < Ay)) { std::swap(Ax, Bx); std::swap(Ay, By); }
		uint32_t& V = (By == Ay ? EdgeX : Bx == Ax ? EdgeY : EdgeD)[Index(Ax, Ay)];
		if (V == None)
		{
			const float Ha = H[Index(Ax, Ay)], Hb = H[Index(Bx, By)], T = Clamp((Edge - Ha) / (Hb - Ha), 0.02f, 0.98f);
			V = Push(static_cast<float>(Ax) + static_cast<float>(Bx - Ax) * T, static_cast<float>(Ay) + static_cast<float>(By - Ay) * T, Edge);
		}
		return V;
	};
	for (int32_t Y = 0; Y < F; ++Y)
		for (int32_t X = 0; X < F; ++X)
		{
			const int32_t Tri[2][3][2] = {{{X, Y}, {X + 1, Y}, {X + 1, Y + 1}}, {{X, Y}, {X + 1, Y + 1}, {X, Y + 1}}};
			for (const auto& P : Tri)
			{
				uint32_t Poly[4];
				int32_t Count = 0;
				for (int32_t K = 0; K < 3; ++K)
				{
					const auto &A = P[K], &C = P[(K + 1) % 3];
					const bool InA = H[Index(A[0], A[1])] >= Edge, InC = H[Index(C[0], C[1])] >= Edge;
					if (InA) Poly[Count++] = Point(A[0], A[1]);
					if (InA != InC) Poly[Count++] = Cut(A[0], A[1], C[0], C[1]);
				}
				for (int32_t K = 2; K < Count; ++K) for (uint32_t I : {Poly[0], Poly[K - 1], Poly[K]}) M.Indices.push_back(I);
			}
		}
}
} // namespace Kofte
