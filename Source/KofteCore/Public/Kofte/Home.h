#pragma once
#include "Kofte/Life.h"

// Oyuncunun evi (Hoşino Heights): eşya kataloğu, 0,1 m ızgarada yerleştirme, dolap, konfor ve dinlenme.
// Oda yerel koordinatı (dükkân içleriyle aynı): x -3,2..3,2; y 0 (kapı) .. 5,2 (arka duvar).
// Yaw 0 = eşyanın önü kapıya (-Y) bakar; saat yönünün tersine artar. Konum, tabanın ortasıdır.
namespace Kofte
{
enum class EFurniture : uint8_t { Bed, Futon, Table, Chair, Sofa, Bookshelf, Wardrobe, Rug, Lamp, Plant, Tv, Picture, Count }; // yenileri sona eklenir
constexpr size_t NumFurniture = Idx(EFurniture::Count);
struct FFurnitureInfo
{
	const char* Id;
	const char* NameTr;
	FYen Price;
	int32_t W, D;          // taban, desimetre (yaw 0'da x ve y)
	int32_t Comfort;
	bool bFlat;            // yere serilir: üstüne eşya konabilir, yolu kesmez
	bool bWall;            // duvara asılır: arkası duvara değer, yer kaplamaz
	const char* Mesh;      // "": uygun model henüz yok
};
KOFTECORE_API const FFurnitureInfo& Info(EFurniture V);

enum class EPlaceResult : uint8_t { Ok, NoHome, NoItem, OffGrid, BadTurn, OutOfRoom, Overlap, BlocksDoor, NeedsWall, BlocksPath, WardrobeFull, Count };
KOFTECORE_API const char* PlaceTr(EPlaceResult R);

struct FPlaced
{
	int32_t Uid = 0;                    // satışta değişmeyen kimlik
	EFurniture Kind = EFurniture::Bed;
	bool bPlaced = false;               // false: depoda
	int32_t X = 0, Y = 0;               // taban ortası, desimetre
	uint8_t Turn = 0;                   // çeyrek dönüş (0..3)
	FVec2 At() const { return {static_cast<float>(X) * 0.1f, static_cast<float>(Y) * 0.1f}; }
	int32_t Yaw() const { return Turn * 90; }
	template <class Ar> void Serialize(Ar& A) { A & Uid & Kind & bPlaced & X & Y & Turn; }
};

struct KOFTECORE_API FHome
{
	static constexpr FYen Price = 180000;
	static constexpr size_t MaxItems = 24;           // depodakilerle birlikte
	static constexpr int32_t WardrobeSlots = 30;     // yerleştirilmiş dolap başına mal adedi
	static constexpr float RoomHalfW = 3.2f, RoomD = 5.2f;
	static constexpr float MaxRestBonus = 0.08f;     // el çabukluğu artışı en çok %8

	bool bOwned = false;
	std::vector<FPlaced> Items;
	int32_t NextUid = 1;
	std::array<int32_t, NumGoods> Wardrobe{};        // dolaptaki mallar
	int32_t RestedDay = 0;                           // dinlenmiş olunan gün
	float RestLevel = 0.0f;                          // o sabahki konfor (0..1)

	const FPlaced* Find(int32_t Uid) const;
	int32_t CountPlaced(EFurniture Kind) const;
	bool HasBed() const { return CountPlaced(EFurniture::Bed) + CountPlaced(EFurniture::Futon) > 0; }
	float Comfort() const;                           // 0..1, azalan getirili
	int32_t WardrobeCount() const;
	int32_t WardrobeCapacity() const { return WardrobeSlots * CountPlaced(EFurniture::Wardrobe); }
	static float Snap(float Metres) { return std::round(Metres * 10.0f) * 0.1f; }

	// Yalnızca sorar (yerleştirme önizlemesi)
	EPlaceResult Check(int32_t Uid, FVec2 At, int32_t YawDeg) const;
	// Depodan koyar; zaten yerdeyse taşır ya da döndürür
	EPlaceResult Place(int32_t Uid, FVec2 At, int32_t YawDeg);
	EPlaceResult Store(int32_t Uid);                 // depoya kaldırır
	EPlaceResult Remove(int32_t Uid);                // eşyayı evden tümüyle çıkarır (satış)
	void Sanitize();                                 // bozuk kayıt: geçersiz yerleşim depoya döner

	// Dolaptakiler sona eklenir; yeni mal eklenirse eski kayıtta sayısı 0 kalır
	template <class Ar> void Serialize(Ar& A)
	{
		std::vector<int32_t> Kept(Wardrobe.begin(), Wardrobe.end());
		A & bOwned & Items & NextUid & Kept & RestedDay & RestLevel;
		Wardrobe.fill(0);
		for (size_t I = 0; I < std::min(Kept.size(), NumGoods); ++I) Wardrobe[I] = Kept[I];
	}

private:
	bool CanLoseWardrobe(const FPlaced& P) const;
};
} // namespace Kofte
