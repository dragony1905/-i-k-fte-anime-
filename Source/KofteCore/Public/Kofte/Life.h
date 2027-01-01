#pragma once
#include "Kofte/Neighborhood.h"

// Mahalle yaşamı: komşularla sohbet ve dostluk, komşu ricaları, komşu dükkânlar, çanta.
namespace Kofte
{
// ---------------------------------------------------------------- dükkânlar
enum class EStore : uint8_t
{
	Market, Bakery, Flower, Ramen, Electric, Laundry,
	Grocer, Pharmacy, Cafe, Eatery, Barber, Music, Fuel, Clinic, School, Bar, // çarşı, okul yolu ve gizli bar (kayıt sürümü 4)
	Count
};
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
	Bulgur, Salgam, Gazoz, Lokum,                                        // bakkal (kayıt sürümü 4)
	Vitamin, HandCream, Cologne,                                         // eczane
	Coffee, Cheesecake,                                                  // kafe
	LentilSoup, Kebab,                                                   // restoran
	Haircut,                                                             // berber
	Harmonica, Record, ShopTunes,                                        // müzik dükkânı
	Onigiri, CarScent,                                                   // benzin istasyonu
	Checkup,                                                             // hastane
	Toast, Origami,                                                      // okul kantini
	Mocktail, Nuts,                                                      // gizli bar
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
	std::string Said;      // oyuncunun sözü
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
	// Komşunun oyuncudan aklında kalanlar (kayıt sürümü 6)
	std::vector<int32_t> Heard; // oyuncuya son söyledikleri: yinelemez
	int32_t Gift = -1, GiftDay = 0;     // son hediye
	int32_t Favors = 0, FavorDay = 0;   // yerine getirilen ricalar
	int32_t Met = 0, Before = 0;        // ilk ve bugünden önceki son konuşma günü
	int32_t Last = 0;                   // en son konuşulan gün
	template <class Ar> void Serialize(Ar& A)
	{
		A & Love & Day & Chats & bGreeted & bGift & bInvited & HelpDay & Topic;
		if (A.GetVersion() >= 6) A & Heard & Gift & GiftDay & Favors & FavorDay & Met & Before & Last;
	}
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

// Otobüs: duraklar halka hattıdır; iki yöne de binilir
struct FBusStop { const char* NameTr; FVec2 At; float Yaw; }; // At: inen yolcunun yeri; Yaw: yola bakan yön (plan)
KOFTECORE_API const std::vector<FBusStop>& BusStops();
constexpr FYen BusFare = 210;
constexpr FYen TrainFare = 180;
constexpr double TrainMinutes = 8.0; // iki istasyon arası, görünmeyen bölüm
constexpr FYen CarRent = 400;  // paylaşımlı otomobil: o gün boyunca
constexpr FYen RepairPrice(float Dent) { return 200 + static_cast<FYen>(Dent * 36.0f) * 50; } // hasar 0..1
constexpr float BusMinutes = 5.0f; // bir durak arası
constexpr bool IsBusRunning(float Hour) { return Hour >= 6.0f && Hour < 23.0f; }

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
	int32_t GroomedUntil = 0, HealthyUntil = 0, TunesUntil = 0; // tıraş, muayene ve dükkândaki plak bu güne dek geçerli
	bool bBarFound = false;                    // gizli barın kapısı bulundu
	std::vector<int32_t> Around;               // mahallede son söylenenler: ayrı kişiler de aynı cümleyi art arda kurmaz. Kaydedilmez
	uint32_t Said = 0;                         // söylenen söz sayısı (kayıt sürümü 6)
	template <class Ar> void Serialize(Ar& A) 
	{
		A & Bonds & Favors;
		A.Grown(Bag, 22, 4).Grown(Bought, 6, 4).Grown(SoldToday, 6, 4) & FavorsDone & Met & FedUntil & FlowersUntil;
		if (A.GetVersion() >= 4) A & GroomedUntil & HealthyUntil & TunesUntil & bBarFound;
		if (A.GetVersion() >= 6) A & Said;
	}
};
} // namespace Kofte
