#pragma once
#include "Kofte/Types.h"

// Oyunun sabit verileri tek yerde: denge ayarı için yalnızca Catalog.cpp değişir.
namespace Kofte
{
struct FIngredientInfo
{
	const char* Id;
	const char* NameTr;
	const char* Unit;      // "g", "ml", "adet"
	float CostPerUnit;     // yen, standart tedarikçide
	float ShelfHours;      // standart dolapta tazeliğin yarılanma süresi
	float Density;         // g/cm3: lavaşta kapladığı hacim için
	float PackSize;        // tedarikçiden en küçük paket
	bool bInSupplier0, bInSupplier1, bInSupplier2;
};
struct FProductInfo
{
	const char* Id;
	const char* NameTr;
	const char* NameJa;
	EItemKind Kind;
	FYen FairPrice;        // mahallede makul bulunan fiyat
	int32_t UnlockLevel;
	float Popularity;
	float KofteGrams;      // ana ürünlerde hedef çiğ köfte
	float ToppingScale;    // garnitür miktar çarpanı
	EIngredient Drink;     // içecekse stok karşılığı
};
struct FSupplierInfo
{
	const char* Id;
	const char* NameTr;
	float Price, Quality, Reliability, LeadHours;
	FYen Fee, FreeOver;
};
constexpr size_t NumSuppliers = 3;

enum class EUpgrade : uint8_t { Fridge, Counter, Sign, AirCon, Seats, Register, Kneader, Dishwasher, Speaker, Count };
constexpr size_t NumUpgrades = Idx(EUpgrade::Count);
struct FUpgradeInfo
{
	const char* Id;
	const char* NameTr;
	const char* DescTr;
	int32_t MaxLevel;
	std::array<FYen, 3> Cost;
	std::array<int32_t, 3> UnlockLevel;
	float KwhPerDay; // kademe başına günlük tüketim
};

enum class EDecor : uint8_t { Kilim, MosaicLamp, LuckyCat, Baglama, IznikPlates, Plants, CopperSet, Lanterns, Count };
constexpr size_t NumDecor = Idx(EDecor::Count);
struct FDecorInfo { const char* Id; const char* NameTr; FYen Cost; float Turkish, Japanese, Cozy; };

enum class ECampaign : uint8_t { Flyer, SocialMedia, StudentDiscount, RainyTea, TastingDay, Count };
constexpr size_t NumCampaigns = Idx(ECampaign::Count);
struct FCampaignInfo { const char* Id; const char* NameTr; const char* DescTr; FYen Cost; int32_t Days; int32_t UnlockLevel; };

enum class EArchetype : uint8_t { OfficeMan, OfficeWoman, StudentGirl, StudentBoy, Grandma, Grandpa, Athlete, TouristTR, Musician, Mother, Count };
constexpr size_t NumArchetypes = Idx(EArchetype::Count);
struct FArchetypeInfo
{
	const char* NameTr;
	const char* Mesh;            // RawAssets/Characters içindeki model
	bool bFemale;
	int32_t Count;               // mahalledeki sayısı
	float Patience, Pickiness, Spice, Generosity, Chatty, PriceSense; // ortalama kişilik, 0..1
	FYen Budget;
	float VisitsPerWeek;
	float Hour1, Hour2;          // dükkâna uğramaya yatkın olduğu saatler
	float DineIn;                // içeride yeme olasılığı
};

KOFTECORE_API const FIngredientInfo& Info(EIngredient V);
KOFTECORE_API const FProductInfo& Info(EProduct V);
KOFTECORE_API const FUpgradeInfo& Info(EUpgrade V);
KOFTECORE_API const FDecorInfo& Info(EDecor V);
KOFTECORE_API const FCampaignInfo& Info(ECampaign V);
KOFTECORE_API const FArchetypeInfo& Info(EArchetype V);
KOFTECORE_API const FSupplierInfo& SupplierInfo(size_t I);
KOFTECORE_API bool SupplierSells(size_t Supplier, EIngredient V);
KOFTECORE_API const char* AmountNameTr(EAmount V);
// Bir garnitürün istenen miktarının gram/ml karşılığı (I: 0 marul .. 5 turşu)
KOFTECORE_API float ToppingTarget(size_t I, EAmount Amount, float Scale);
} // namespace Kofte
