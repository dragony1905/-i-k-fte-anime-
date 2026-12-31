#pragma once
#include "Kofte/Neighborhood.h"

// Mahalle yaşamı: komşularla sohbet ve dostluk, komşu ricaları, komşu dükkânlar, çanta.
namespace Kofte
{
// ---------------------------------------------------------------- dükkânlar
enum class EStore : uint8_t { Market, Bakery, Flower, Ramen, Electric, Laundry, Count };
constexpr size_t NumStores = Idx(EStore::Count);
struct FStoreInfo
{
	const char* Id;
	const char* NameTr;
	const char* NameJa;
	const char* Node;      // yürüme ağındaki kapı düğümü
	float Open, Close;     // saat; 0-24: hep açık
	const char* Mesh;      // o saatte işinin başında bir komşu yoksa tezgâhta duran çalışan
	const char* HelloTr;   // çalışanın karşılaması
	int32_t BuysPerDay;    // senden günde kaç çiğ köfte ürünü alır; 0: almaz
};
KOFTECORE_API const FStoreInfo& Info(EStore V);

enum class EGood : uint8_t
{
	Lettuce, Parsley, Lemon, Pickle, Ayran, Water, CatFood, Chocolate,   // market
	Lavash, Melonpan, Simit,                                             // fırın
	Bouquet, Daisy, ShopFlowers,                                         // çiçekçi
	RamenBowl, RamenBox,                                                 // ramenci
	MosaicLamp, Lanterns, LuckyCat, Flashlight,                          // elektrikçi
	ApronWash, ClothWash,                                                // çamaşırhane
	Count
};
constexpr size_t NumGoods = Idx(EGood::Count);
enum class EGoodKind : uint8_t { Stock, Gift, Food, Service, Decor };
struct FGoodInfo
{
	const char* Id;
	const char* NameTr;
	const char* DescTr;
	EStore Store;
	EGoodKind Kind;
	FYen Price;
	EIngredient Ware;      // Stock: depoya giren malzeme
	float Amount;          // Stock: miktar; Service: etki
	const char* Mesh;      // raftaki model
	const char* Icon;
};
KOFTECORE_API const FGoodInfo& Info(EGood V);

// ---------------------------------------------------------------- sohbet
enum class ETalk : uint8_t { Greet, Chat, Ask, Invite, Gift, OfferHelp, GiveFavor, AskHelp, Bye, Count };
enum class EMood : uint8_t { Neutral, Smile, Happy, Sad, Angry, Shy };
enum class EBond : uint8_t { Stranger, Known, Friend, Close, Count }; // yabancı, tanıdık, arkadaş, dost
KOFTECORE_API const char* BondTr(EBond B);
struct FTalkReply
{
	bool bOk = false;
	std::string Line;      // komşunun sözü
	EMood Mood = EMood::Neutral;
	float Love = 0.0f;     // dostluktaki değişim
	bool bEnds = false;    // konuşma bitti (gitmesi gerekiyor)
};

struct FBondState
{
	float Love = 0.0f;     // 0..100
	int32_t Day = 0;       // sayaçların ait olduğu gün
	int32_t Chats = 0;     // o gün yapılan sohbet
	bool bGreeted = false, bGift = false, bInvited = false;
	int32_t HelpDay = -10; // en son ne zaman sana yardım etti
	int32_t Topic = 0;     // sorulan son soru
	template <class Ar> void Serialize(Ar& A) { A & Love & Day & Chats & bGreeted & bGift & bInvited & HelpDay & Topic; }
};

enum class EFavor : uint8_t { BringFood, BringGood, CarryWord, PetCat, Count };
struct FFavor
{
	EFavor Kind = EFavor::BringFood;
	int32_t From = 0;      // rica eden
	int32_t What = 0;      // ürün, mal ya da kedi
	int32_t To = -1;       // selam götürülecek komşu
	int32_t LastDay = 0;   // bu günün sonuna kadar
	bool bReady = false;   // yapıldı, haber verilecek
	template <class Ar> void Serialize(Ar& A) { A & Kind & From & What & To & LastDay & bReady; }
};
constexpr size_t MaxFavors = 3;

struct FLife
{
	std::vector<FBondState> Bonds;             // sakinlerle aynı sırada
	std::vector<FFavor> Favors;
	std::array<int32_t, NumGoods> Bag{};       // hediyeler ve yanındaki eşyalar
	std::array<int32_t, NumStores> Bought{};   // toplam alışveriş
	std::array<int32_t, NumStores> SoldToday{};
	int32_t FavorsDone = 0, Met = 0;
	double FedUntil = 0.0;                     // karnı tok: tezgâhta eli çabuk
	int32_t FlowersUntil = 0;                  // vitrindeki çiçekler bu güne dek taze
	template <class Ar> void Serialize(Ar& A) { A & Bonds & Favors & Bag & Bought & SoldToday & FavorsDone & Met & FedUntil & FlowersUntil; }
};
} // namespace Kofte
