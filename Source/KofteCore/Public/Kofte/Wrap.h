#pragma once
#include "Kofte/Catalog.h"
#include "Kofte/Rng.h"

namespace Kofte
{
enum class EWrapStage : uint8_t { Empty, Lavash, Rolling, Rolled, Packed, Torn };
enum class ECookResult : uint8_t { Ok, WrongStage, NoStock, NeedKofte, OffLavash, Overfilled, Torn };

// Tepsiye/tezgâha konan bitmiş ürün
struct FPreparedItem
{
	EItemKind Kind = EItemKind::Wrap;
	EProduct Drink = EProduct::Ayran;      // Kind == Drink ise hangisi; cipsli tabakta ChipsPlate
	EPackaging Packaging = EPackaging::None;
	std::array<float, NumFillings> Grams{}; // CigKofte..Pickle
	float Evenness = 1.0f;    // çiğ köftenin dürüm boyunca eşit dağılımı
	float Tightness = 1.0f;
	float Straightness = 1.0f;
	float Integrity = 1.0f;
	float Leak = 0.0f;
	float Freshness = 1.0f;
	float IngredientQuality = 1.0f;
	float AgeSeconds = 0.0f;  // bekledikçe lavaş yumuşar
	FYen Cost = 0;

	KOFTECORE_API float Craft() const; // el işçiliği puanı 0..1
	template <class Ar> void Serialize(Ar& A)
	{
		A & Kind & Drink & Packaging & Grams & Evenness & Tightness & Straightness & Integrity & Leak & Freshness & IngredientQuality & AgeSeconds & Cost;
	}
};

// Lavaşın üstünde ne var, nerede ve ne kadar: 32x32 hücre, her hücre 1 cm2.
// x: dürümün boyu, y: sarma yönü (oyuncudan ileri). Kütle korunur; hiçbir işlem gramı yoktan var etmez.
class KOFTECORE_API FWrapBuild
{
public:
	static constexpr int32_t N = 32;
	static constexpr float RadiusCm = 16.0f;
	static constexpr float ComfortVolumeCm3 = 255.0f; // bu lavaşın rahat sardığı iç hacim

	EWrapStage Stage() const { return StageV; }
	void Reset();

	ECookResult PlaceLavash(float Freshness = 1.0f);
	// Avuçta sıkılmış bir parça çiğ köfteyi (x, y) noktasına bırakır.
	ECookResult AddKofte(float X, float Y, float Grams);
	// Parmakla/kaşıkla bastırarak yayma: hareket yönünde iter ve tümsekleri düzleştirir.
	ECookResult Spread(float X0, float Y0, float X1, float Y1, float Pressure);
	// Marul, maydanoz, turşu: avuçtan serpilir.
	ECookResult Sprinkle(EIngredient What, float X, float Y, float Grams, FRng& Rng);
	// Limon, nar ekşisi, acı sos: şişe/limon tutulduğu sürece akar.
	ECookResult Pour(EIngredient What, float X, float Y, float Ml);
	// İki yandan içeri katlama (0..1); sızmayı önler.
	ECookResult FoldSides(float Amount);
	// Sarma hareketi: Progress ilerleme, Lateral yana kayma (cm), Pressure baskı 0..1.
	ECookResult Roll(float Progress, float Lateral, float Pressure, float Dt);
	ECookResult Pack(EPackaging Type);

	float GramsOf(EIngredient What) const;       // lavaş üstündeki (masaya dökülen hariç)
	float SpilledGrams() const { return Spilled; }
	float FillVolume() const;                    // cm3
	float FillRatio() const { return FillVolume() / ComfortVolumeCm3; }
	float RollProgress() const { return RollT; }
	float SideFold() const { return Fold; }
	float Evenness() const;
	float Coverage() const;                      // çiğ köftenin kapladığı boyun oranı
	float HeightAt(float X, float Y) const;      // cm; görsel yığın yüksekliği
	float CellGrams(EIngredient What, int32_t Ix, int32_t Iy) const { return Cells[Idx(What) - 1][Cell(Ix, Iy)]; }
	FPreparedItem Finish(float Freshness, float Quality, FYen Cost) const;

	template <class Ar> void Serialize(Ar& A)
	{
		A & StageV & Cells & Spilled & Fold & RollT & TightSum & RollTime & Skew & SpeedEma & Jitter & Damage & LavashFresh & Packing;
	}

private:
	static int32_t Cell(int32_t Ix, int32_t Iy) { return Iy * N + Ix; }
	static bool Inside(int32_t Ix, int32_t Iy);
	void Deposit(size_t Layer, float X, float Y, float Grams, float Radius);
	float EdgeSpill() const;

	EWrapStage StageV = EWrapStage::Empty;
	std::array<std::array<float, N * N>, NumFillings> Cells{};
	float Spilled = 0.0f;
	float Fold = 0.0f;
	float RollT = 0.0f, TightSum = 0.0f, RollTime = 0.0f, Skew = 0.0f, SpeedEma = 0.0f, Jitter = 0.0f, Damage = 0.0f;
	float LavashFresh = 1.0f;
	EPackaging Packing = EPackaging::None;
};

// Tezgâhtaki kaba dokunarak ekleme: 1 dokunuş az, 2 orta, 3 çok. Basamak ayrıca tutulmaz, lavaştaki gramdan okunur:
// dökülen ya da stokta yetmeyen eksik kalır, kayıttan dönünce de doğrudur.
constexpr int32_t MaxPortion = 3;
KOFTECORE_API bool IsPourable(EIngredient What); // sos: şişeden ya da limondan akar
KOFTECORE_API float PortionGrams(EIngredient What, int32_t Level, EProduct Product); // basamağın toplam gramı
KOFTECORE_API int32_t PortionLevel(EIngredient What, float Grams, EProduct Product);  // grama en yakın basamak, 0..3
struct FPortionDrop { FVec2 At; float Grams = 0.0f; };
// Elin lavaş boyunca bıraktığı tutamlar; Grams'ın tamamı dağıtılır. Side: bir sonraki dokunuş öteki uçtan başlar
KOFTECORE_API std::vector<FPortionDrop> PortionDrops(EIngredient What, float Grams, bool bFromRight, FRng& Rng);

// Porsiyon tabağı: avuçta sıkılan parçalar + garnitür.
class KOFTECORE_API FPlateBuild
{
public:
	bool IsActive() const { return bActive; }
	void Reset() { *this = FPlateBuild(); }
	ECookResult Start() { if (bActive) return ECookResult::WrongStage; bActive = true; return ECookResult::Ok; }
	// Grip: sıkma gücü 0..1 (0.6 civarı ideal: parmak izi çıkar ama ezilmez)
	ECookResult AddPiece(float Grams, float Grip);
	ECookResult AddTopping(EIngredient What, float Amount);
	ECookResult AddChips() { if (!bActive || bChips) return ECookResult::WrongStage; bChips = true; return ECookResult::Ok; }
	bool HasChips() const { return bChips; }
	int32_t Pieces() const { return PieceCount; }
	static constexpr int32_t ClassicPieces = 6;  // klasik porsiyon
	float GramsOf(EIngredient What) const { const size_t L = Idx(What) - 1; return L < NumFillings ? Grams[L] : 0.0f; }
	float GripMean() const { return PieceCount ? GripSum / static_cast<float>(PieceCount) : 0.0f; } // parçalar ne kadar iyi sıkılmış, 0..1
	FPreparedItem Finish(float Freshness, float Quality, FYen Cost) const;
	template <class Ar> void Serialize(Ar& A) { A & bActive & PieceCount & Grams & GripSum & WeightSq; if (A.GetVersion() >= 2) A & bChips; }

private:
	bool bActive = false;
	int32_t PieceCount = 0;
	std::array<float, NumFillings> Grams{};
	float GripSum = 0.0f, WeightSq = 0.0f;
	bool bChips = false;
};

// Çiğ köfte yoğurma: kuru harç + su + isot; ne az ne çok yoğurmak gerekir.
class KOFTECORE_API FKneadBatch
{
public:
	void Start(float InMixGrams) { *this = FKneadBatch(); MixGrams = InMixGrams; }
	bool IsActive() const { return MixGrams > 0.0f; }
	void AddWater(float Ml) { WaterMl += std::max(0.0f, Ml); }
	void AddIsot(float Grams) { IsotGrams += std::max(0.0f, Grams); }
	// Bir yoğurma hareketi. Hızlı ve sert yoğurmak hamuru ısıtır.
	void Knead(float Force, float Dt);
	float Development() const { return Work; }  // 0 çiğ bulgur .. 1 tam kıvam .. >1 aşırı
	float Moisture() const { return MixGrams > 0 ? WaterMl / MixGrams : 0.0f; }
	float HeatC() const { return Heat; }
	float Quality() const;                      // 0..1
	float YieldGrams() const { return MixGrams + WaterMl * 0.92f + IsotGrams; }
	template <class Ar> void Serialize(Ar& A) { A & MixGrams & WaterMl & IsotGrams & Work & Heat; }

private:
	float MixGrams = 0.0f, WaterMl = 0.0f, IsotGrams = 0.0f, Work = 0.0f, Heat = 20.0f;
};
} // namespace Kofte
