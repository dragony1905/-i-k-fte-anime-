#include "Kofte/Wrap.h"

namespace Kofte
{
namespace
{
constexpr float Half = static_cast<float>(FWrapBuild::N) * 0.5f;
float CellX(int32_t Ix) { return static_cast<float>(Ix) + 0.5f - Half; }
int32_t ToCell(float V) { return static_cast<int32_t>(std::floor(V + Half)); }
bool IsSprinkle(EIngredient W) { return W == EIngredient::Lettuce || W == EIngredient::Parsley || W == EIngredient::Pickle; }
} // namespace
bool IsPourable(EIngredient W) { return W == EIngredient::Lemon || W == EIngredient::Pomegranate || W == EIngredient::HotSauce; }

float FPreparedItem::Craft() const
{
	if (Kind == EItemKind::Drink) return 1.0f;
	const float Stale = SmoothStep(90.0f, 420.0f, AgeSeconds); // tezgâhta bekleyen ürün
	const float Q = 0.30f * Evenness + 0.25f * Tightness + 0.15f * Straightness + 0.30f * Integrity - 0.30f * Leak - 0.25f * Stale;
	return Clamp01(Q);
}

bool FWrapBuild::Inside(int32_t Ix, int32_t Iy)
{
	if (Ix < 0 || Iy < 0 || Ix >= N || Iy >= N) return false;
	const float X = CellX(Ix), Y = CellX(Iy);
	return X * X + Y * Y <= RadiusCm * RadiusCm;
}

void FWrapBuild::Reset() { *this = FWrapBuild(); }

ECookResult FWrapBuild::PlaceLavash(float Freshness)
{
	if (StageV != EWrapStage::Empty) return ECookResult::WrongStage;
	StageV = EWrapStage::Lavash;
	LavashFresh = Freshness;
	return ECookResult::Ok;
}

void FWrapBuild::Deposit(size_t Layer, float X, float Y, float Grams, float Radius)
{
	// Ağırlıklar önce toplanır, sonra dağıtılır: toplam kütle birebir korunur.
	const int32_t R = static_cast<int32_t>(std::ceil(Radius)) + 1;
	const int32_t Cx = ToCell(X), Cy = ToCell(Y);
	float Sum = 0.0f;
	auto Weight = [&](int32_t Ix, int32_t Iy)
	{
		const float Dx = CellX(Ix) - X, Dy = CellX(Iy) - Y;
		const float Q = 1.0f - (Dx * Dx + Dy * Dy) / (Radius * Radius);
		return Q > 0.0f ? Q * Q : 0.0f;
	};
	for (int32_t Iy = Cy - R; Iy <= Cy + R; ++Iy)
		for (int32_t Ix = Cx - R; Ix <= Cx + R; ++Ix) Sum += Weight(Ix, Iy);
	if (Sum <= 0.0f) // yarıçap bir hücreden küçükse
	{
		if (Inside(Cx, Cy)) Cells[Layer][Cell(Cx, Cy)] += Grams; else Spilled += Grams;
		return;
	}
	for (int32_t Iy = Cy - R; Iy <= Cy + R; ++Iy)
		for (int32_t Ix = Cx - R; Ix <= Cx + R; ++Ix)
		{
			const float M = Grams * Weight(Ix, Iy) / Sum;
			if (M <= 0.0f) continue;
			if (Inside(Ix, Iy)) Cells[Layer][Cell(Ix, Iy)] += M; else Spilled += M;
		}
}

ECookResult FWrapBuild::AddKofte(float X, float Y, float Grams)
{
	if (StageV != EWrapStage::Lavash || RollT > 0.0f) return ECookResult::WrongStage;
	if (X * X + Y * Y > RadiusCm * RadiusCm) return ECookResult::OffLavash;
	Deposit(0, X, Y, Grams, 2.6f);
	return ECookResult::Ok;
}

ECookResult FWrapBuild::Spread(float X0, float Y0, float X1, float Y1, float Pressure)
{
	if (StageV != EWrapStage::Lavash || RollT > 0.0f) return ECookResult::WrongStage;
	constexpr float Radius = 2.8f;
	const float P = Clamp01(Pressure);
	const float Dx = X1 - X0, Dy = Y1 - Y0;
	const float Dist = std::sqrt(Dx * Dx + Dy * Dy);
	const int32_t Steps = std::max(1, static_cast<int32_t>(Dist / 0.6f));
	auto& H = Cells[0];
	for (int32_t S = 0; S <= Steps; ++S)
	{
		const float T = static_cast<float>(S) / static_cast<float>(Steps);
		const float Px = X0 + Dx * T, Py = Y0 + Dy * T;
		const int32_t Cx = ToCell(Px), Cy = ToCell(Py);
		// 1) fırça altındaki ortalamaya doğru düzleştir
		float SumW = 0.0f, SumH = 0.0f;
		auto Weight = [&](int32_t Ix, int32_t Iy)
		{
			const float Ex = CellX(Ix) - Px, Ey = CellX(Iy) - Py;
			const float Q = 1.0f - (Ex * Ex + Ey * Ey) / (Radius * Radius);
			return Q > 0.0f ? Q : 0.0f;
		};
		for (int32_t Iy = Cy - 3; Iy <= Cy + 3; ++Iy)
			for (int32_t Ix = Cx - 3; Ix <= Cx + 3; ++Ix)
				if (Inside(Ix, Iy)) { const float W = Weight(Ix, Iy); SumW += W; SumH += W * H[Cell(Ix, Iy)]; }
		if (SumW <= 0.0f || SumH <= 0.0f) continue;
		const float Mean = SumH / SumW;
		const float K = 0.55f * P;
		for (int32_t Iy = Cy - 3; Iy <= Cy + 3; ++Iy)
			for (int32_t Ix = Cx - 3; Ix <= Cx + 3; ++Ix)
				if (Inside(Ix, Iy)) { float& C = H[Cell(Ix, Iy)]; C += K * Weight(Ix, Iy) * (Mean - C); }
		// 2) hareket yönünde it
		if (Dist > 0.01f)
		{
			const float Ux = Dx / Dist, Uy = Dy / Dist;
			const float Push = 0.22f * P;
			std::array<float, 81> Moved{};
			for (int32_t Iy = Cy - 3; Iy <= Cy + 3; ++Iy)
				for (int32_t Ix = Cx - 3; Ix <= Cx + 3; ++Ix)
					if (Inside(Ix, Iy))
					{
						float& C = H[Cell(Ix, Iy)];
						const float M = C * Push * Weight(Ix, Iy);
						C -= M;
						const float Fx = std::fabs(Ux), Fy = std::fabs(Uy), F = Fx + Fy;
						const int32_t Jx = Ix + (Ux > 0 ? 1 : -1), Jy = Iy + (Uy > 0 ? 1 : -1);
						auto Give = [&](int32_t Gx, int32_t Gy, float G)
						{
							if (Inside(Gx, Gy)) Moved[static_cast<size_t>((Gy - Cy + 4) * 9 + (Gx - Cx + 4))] += G; else Spilled += G;
						};
						Give(Jx, Iy, M * Fx / F);
						Give(Ix, Jy, M * Fy / F);
					}
			for (int32_t Gy = 0; Gy < 9; ++Gy)
				for (int32_t Gx = 0; Gx < 9; ++Gx)
				{
					const float M = Moved[static_cast<size_t>(Gy * 9 + Gx)];
					if (M > 0.0f) H[Cell(Cx - 4 + Gx, Cy - 4 + Gy)] += M;
				}
		}
	}
	return ECookResult::Ok;
}

ECookResult FWrapBuild::Sprinkle(EIngredient What, float X, float Y, float Grams, FRng& Rng)
{
	if (StageV != EWrapStage::Lavash || RollT > 0.0f || !IsSprinkle(What)) return ECookResult::WrongStage;
	const float SpreadCm = What == EIngredient::Lettuce ? 4.2f : What == EIngredient::Parsley ? 3.6f : 2.8f;
	constexpr int32_t Pieces = 10;
	for (int32_t I = 0; I < Pieces; ++I)
	{
		const float A = Rng.Range(0.0f, 2.0f * Pi), R = SpreadCm * std::sqrt(Rng.Unit());
		Deposit(Idx(What) - 1, X + R * std::cos(A) * 1.35f, Y + R * std::sin(A) * 0.75f, Grams / static_cast<float>(Pieces), 1.3f);
	}
	return ECookResult::Ok;
}

ECookResult FWrapBuild::Pour(EIngredient What, float X, float Y, float Ml)
{
	if (StageV != EWrapStage::Lavash || RollT > 0.0f || !IsPourable(What)) return ECookResult::WrongStage;
	Deposit(Idx(What) - 1, X, Y, Ml, 1.4f);
	return ECookResult::Ok;
}

ECookResult FWrapBuild::FoldSides(float Amount)
{
	if (StageV != EWrapStage::Lavash || RollT > 0.0f) return ECookResult::WrongStage;
	Fold = Clamp01(Amount);
	return ECookResult::Ok;
}

ECookResult FWrapBuild::Roll(float Progress, float Lateral, float Pressure, float Dt)
{
	if (StageV != EWrapStage::Lavash && StageV != EWrapStage::Rolling) return ECookResult::WrongStage;
	if (GramsOf(EIngredient::CigKofte) < 20.0f) return ECookResult::NeedKofte;
	if (Dt <= 0.0f) return ECookResult::Ok;
	StageV = EWrapStage::Rolling;
	const float P = Clamp01(Pressure);
	const float Move = Clamp(Progress, 0.0f, 1.0f - RollT);
	const float Speed = Move / Dt; // tam sarma / saniye
	SpeedEma = RollTime <= 0.0f ? Speed : Lerp(SpeedEma, Speed, Clamp01(Dt * 6.0f));
	Jitter += std::fabs(Speed - SpeedEma) * Dt;
	RollTime += Dt;
	RollT += Move;
	TightSum += P * Move;
	Skew += std::fabs(Lateral);
	// Lavaş fazla dolu, bayat ya da çok bastırılıyorsa yırtılır.
	const float Load = FillRatio() * (0.55f + 0.75f * P) * Lerp(1.7f, 1.0f, LavashFresh) * (1.0f + 0.20f * SmoothStep(1.2f, 3.0f, Speed));
	Damage += std::max(0.0f, Load - 1.22f) * Move * 2.6f;
	if (Damage >= 1.0f) { StageV = EWrapStage::Torn; return ECookResult::Torn; }
	if (RollT >= 0.999f) { RollT = 1.0f; StageV = EWrapStage::Rolled; }
	return ECookResult::Ok;
}

ECookResult FWrapBuild::Pack(EPackaging Type)
{
	if (StageV != EWrapStage::Rolled || Type == EPackaging::None) return ECookResult::WrongStage;
	Packing = Type;
	StageV = EWrapStage::Packed;
	return ECookResult::Ok;
}

float FWrapBuild::GramsOf(EIngredient What) const
{
	const size_t L = Idx(What) - 1;
	if (L >= NumFillings) return 0.0f;
	float S = 0.0f;
	for (float V : Cells[L]) S += V;
	return S;
}

float FWrapBuild::FillVolume() const
{
	float V = 0.0f;
	for (size_t L = 0; L < NumFillings; ++L)
	{
		const EIngredient W = FillingAt(L);
		V += GramsOf(W) / Info(W).Density * (IsPourable(W) ? 0.35f : 1.0f); // sos aralara sızar
	}
	return V;
}

float FWrapBuild::Evenness() const
{
	constexpr int32_t From = 5, To = N - 5; // iki uçtaki 5 cm boş kalabilir (katlama payı)
	std::array<float, N> S{};
	float Sum = 0.0f;
	for (int32_t Ix = From; Ix < To; ++Ix)
	{
		for (int32_t Iy = 0; Iy < N; ++Iy) S[static_cast<size_t>(Ix)] += Cells[0][Cell(Ix, Iy)];
		Sum += S[static_cast<size_t>(Ix)];
	}
	if (Sum <= 0.0f) return 0.0f;
	const float Mean = Sum / static_cast<float>(To - From);
	float Var = 0.0f;
	for (int32_t Ix = From; Ix < To; ++Ix) { const float D = S[static_cast<size_t>(Ix)] - Mean; Var += D * D; }
	const float Cv = std::sqrt(Var / static_cast<float>(To - From)) / Mean;
	return Clamp01(1.08f - 0.85f * Cv);
}

float FWrapBuild::Coverage() const
{
	int32_t Full = 0;
	for (int32_t Ix = 5; Ix < N - 5; ++Ix)
	{
		float S = 0.0f;
		for (int32_t Iy = 0; Iy < N; ++Iy) S += Cells[0][Cell(Ix, Iy)];
		if (S > 1.5f) ++Full;
	}
	return static_cast<float>(Full) / static_cast<float>(N - 10);
}

float FWrapBuild::EdgeSpill() const
{
	// Uçlara ve kapanış kenarına yakın iç malzeme sararken dışarı taşar.
	float Edge = 0.0f, All = 0.0f;
	for (size_t L = 0; L < NumFillings; ++L)
		for (int32_t Iy = 0; Iy < N; ++Iy)
			for (int32_t Ix = 0; Ix < N; ++Ix)
			{
				const float M = Cells[L][Cell(Ix, Iy)];
				if (M <= 0.0f) continue;
				All += M;
				if (std::fabs(CellX(Ix)) > 12.5f || CellX(Iy) > 9.5f) Edge += M;
			}
	return All > 0.0f ? Edge / All : 0.0f;
}

float FWrapBuild::HeightAt(float X, float Y) const
{
	const int32_t Ix = ToCell(X), Iy = ToCell(Y);
	if (!Inside(Ix, Iy)) return 0.0f;
	float H = 0.0f;
	for (size_t L = 0; L < NumFillings; ++L) H += Cells[L][Cell(Ix, Iy)] / Info(FillingAt(L)).Density;
	return H; // hücre 1 cm2 olduğu için cm3 = cm
}

FPreparedItem FWrapBuild::Finish(float Freshness, float Quality, FYen Cost) const
{
	FPreparedItem I;
	I.Kind = EItemKind::Wrap;
	I.Packaging = Packing;
	for (size_t L = 0; L < NumFillings; ++L) I.Grams[L] = GramsOf(FillingAt(L));
	I.Evenness = Evenness();
	const float MeanP = RollT > 0.0f ? TightSum / RollT : 0.0f;
	I.Tightness = Clamp01(1.0f - std::max(0.0f, std::fabs(MeanP - 0.62f) - 0.10f) / 0.42f); // 0.52..0.72 arası tam puan
	const float Steady = RollTime > 0.0f && SpeedEma > 0.0f ? Clamp01(1.0f - 0.6f * Jitter / std::max(0.05f, RollT)) : 1.0f;
	I.Straightness = Clamp01(1.0f - Skew / 9.0f) * Lerp(0.75f, 1.0f, Steady);
	I.Integrity = Clamp01(1.0f - Damage);
	const float Sauce = GramsOf(EIngredient::Pomegranate) + GramsOf(EIngredient::HotSauce) + GramsOf(EIngredient::Lemon);
	I.Leak = Clamp01(1.4f * EdgeSpill() + 0.16f * (1.0f - Fold) + 0.35f * SmoothStep(38.0f, 80.0f, Sauce) + 0.35f * (1.0f - I.Tightness) + 0.5f * Damage);
	I.Freshness = Freshness;
	I.IngredientQuality = Quality;
	I.Cost = Cost;
	return I;
}

ECookResult FPlateBuild::AddPiece(float G, float Grip)
{
	if (!bActive) return ECookResult::WrongStage;
	if (PieceCount >= 10) return ECookResult::Overfilled;
	Grams[0] += G;
	++PieceCount;
	GripSum += Clamp01(1.0f - std::max(0.0f, std::fabs(Grip - 0.6f) - 0.12f) / 0.4f);
	WeightSq += G * G;
	return ECookResult::Ok;
}

ECookResult FPlateBuild::AddTopping(EIngredient What, float Amount)
{
	const size_t L = Idx(What) - 1;
	if (!bActive || L == 0 || L >= NumFillings) return ECookResult::WrongStage;
	Grams[L] += Amount;
	return ECookResult::Ok;
}

FPreparedItem FPlateBuild::Finish(float Freshness, float Quality, FYen Cost) const
{
	FPreparedItem I;
	I.Kind = EItemKind::Plate;
	if (bChips) I.Drink = EProduct::ChipsPlate;
	I.Packaging = EPackaging::Plate;
	I.Grams = Grams;
	const float Count = static_cast<float>(std::max(1, PieceCount));
	const float Mean = Grams[0] / Count;
	const float Cv = Mean > 0.0f ? std::sqrt(std::max(0.0f, WeightSq / Count - Mean * Mean)) / Mean : 1.0f;
	I.Evenness = Clamp01(1.05f - 1.6f * Cv);      // parçalar birbirine eş mi
	I.Tightness = GripSum / Count;                // iyi sıkılmış mı
	I.Straightness = Clamp01(1.0f - std::fabs(Count - static_cast<float>(ClassicPieces)) * 0.12f);
	I.Integrity = 1.0f;
	I.Leak = 0.0f;
	I.Freshness = Freshness;
	I.IngredientQuality = Quality;
	I.Cost = Cost;
	return I;
}

void FKneadBatch::Knead(float Force, float Dt)
{
	if (!IsActive() || Dt <= 0.0f) return;
	const float F = Clamp01(Force);
	// Kuru hamur zor yoğrulur; ideal nem yaklaşık 0.55 ml/g.
	const float Wet = SmoothStep(0.15f, 0.50f, Moisture()) * (1.0f - 0.5f * SmoothStep(0.75f, 1.1f, Moisture()));
	Work += F * Wet * Dt / 22.0f;                     // yaklaşık 22 sn tam güç
	Heat += (F * F * 1.5f - (Heat - 20.0f) * 0.045f) * Dt; // avuç ısısı; ara verince soğur
}

float FKneadBatch::Quality() const
{
	if (!IsActive()) return 0.0f;
	const float W = SmoothStep(0.25f, 0.95f, Work) * (1.0f - 0.6f * SmoothStep(1.25f, 2.0f, Work));
	const float M = Clamp01(1.0f - std::max(0.0f, std::fabs(Moisture() - 0.55f) - 0.07f) / 0.35f);
	const float S = Clamp01(1.0f - std::max(0.0f, std::fabs(IsotGrams / MixGrams - 0.05f) - 0.015f) / 0.06f);
	const float T = 1.0f - 0.5f * SmoothStep(33.0f, 45.0f, Heat);
	return Clamp01(W * (0.45f + 0.35f * M + 0.20f * S) * T);
}

float PortionGrams(EIngredient What, int32_t Level, EProduct Product)
{
	const FProductInfo& P = Info(Product);
	const int32_t L = std::clamp(Level, 0, MaxPortion);
	if (What == EIngredient::CigKofte)
	{
		constexpr float Mul[4] = {0.0f, 0.65f, 1.0f, 1.4f};
		return P.KofteGrams * Mul[L];
	}
	const size_t I = Idx(What) - Idx(EIngredient::Lettuce);
	return I < NumToppings ? ToppingTarget(I, static_cast<EAmount>(L), P.ToppingScale) : 0.0f;
}

int32_t PortionLevel(EIngredient What, float Grams, EProduct Product)
{
	int32_t Best = 0;
	for (int32_t L = 1; L <= MaxPortion; ++L)
		if (std::fabs(Grams - PortionGrams(What, L, Product)) < std::fabs(Grams - PortionGrams(What, Best, Product))) Best = L;
	return Best;
}

std::vector<FPortionDrop> PortionDrops(EIngredient What, float Grams, bool bFromRight, FRng& Rng)
{
	std::vector<FPortionDrop> Out;
	if (Grams <= 0.0f) return Out;
	const bool bKofte = What == EIngredient::CigKofte, bLiquid = IsPourable(What);
	const int32_t N = bKofte ? std::max(2, static_cast<int32_t>(std::lround(Grams / 15.0f))) : bLiquid ? 14 : 6;
	const float Row = bKofte ? 9.6f : 8.4f;
	Out.reserve(static_cast<size_t>(N));
	for (int32_t I = 0; I < N; ++I)
	{
		const float T = (static_cast<float>(I) + 0.5f) / static_cast<float>(N);
		const float X = (bFromRight ? -1.0f : 1.0f) * (T * 2.0f - 1.0f) * Row + Rng.Range(-0.4f, 0.4f);
		const float Y = bLiquid ? 1.3f * std::sin(T * 14.0f) : Rng.Range(-1.1f, 1.1f); // sos ince ince gezdirilir
		Out.push_back({FVec2(X, Y), Grams / static_cast<float>(N)});
	}
	return Out;
}
} // namespace Kofte
