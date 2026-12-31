#include "Kofte/GameSim.h"
#include <algorithm>

namespace Kofte
{
namespace
{
constexpr FStoreInfo Stores[NumStores] = {
	{"market", "Machi Mart", "まちマート", "kapi_market", 0.0f, 24.0f, "SK_Cust_StudentBoy", "Hoş geldiniz! Sepetler kapının yanında.", 4},
	{"firin", "Fırın Komugi", "ベーカリー こむぎ", "kapi_firin", 7.0f, 19.0f, "SK_Cust_Mother", "Günaydın! Fırından yeni çıktı, dikkat, sıcak.", 2},
	{"cicek", "Çiçek Limanı", "花のみなと", "kapi_cicek", 9.0f, 19.0f, "SK_Cust_OfficeWoman", "Hoş geldiniz. Bugün papatyalar çok güzel açtı.", 0},
	{"ramen", "Komorebi Ramen", "らーめん こもれび", "kapi_ramen", 11.0f, 22.0f, "SK_Cust_Musician", "Buyurun, suyumuz kaynıyor!", 3},
	{"elektrik", "Mahalle Elektrikçisi", "まちの電器 ひかり", "kapi_elektrik", 10.0f, 19.0f, "SK_Cust_Grandpa", "Hoş geldin evlat. Bozulan mı var, yakılacak lamba mı?", 0},
	{"camasir", "Çamaşırhane Şabon", "コインランドリー しゃぼん", "kapi_camasir", 6.0f, 24.0f, "SK_Cust_Grandma", "Üçüncü makine boş, hemen yıkarız.", 0},
	{"bakkal", "Bereket Bakkal", "食料品店", "kapi_bakkal", 7.0f, 22.0f, "SK_Cust_TouristTR", "Hoş geldin komşu! Bulgur dün geldi, tam köftelik.", 3},
	{"eczane", "Eczane", "薬局", "kapi_eczane", 9.0f, 20.0f, "SK_Cust_OfficeWoman", "Geçmiş olsun, nasıl yardımcı olabilirim?", 0},
	{"kafe", "Kafe Mira", "喫茶ミラ", "kapi_kafe", 8.0f, 21.0f, "SK_Cust_StudentGirl", "Hoş geldiniz! Kahvenin suyu tam kıvamında.", 2},
	{"restoran", "Hoşsofra Ocakbaşı", "トルコ料理 炭火焼", "kapi_restoran", 11.0f, 22.0f, "SK_Cust_OfficeMan", "Hoş geldiniz, köz tam kıvamında!", 4},
	{"berber", "Berber", "床屋", "kapi_berber", 9.0f, 19.0f, "SK_Cust_Grandpa", "Koltuk boş, buyurun. Saç mı, sakal mı?", 0},
	{"muzik", "Müzik Evi", "楽器店", "kapi_muzik", 10.0f, 20.0f, "SK_Cust_Musician", "Dokunabilirsin, çalgılar çalınmak için.", 0},
	{"benzin", "Hoşino Petrol", "ほし石油", "kapi_benzin", 0.0f, 24.0f, "SK_Cust_Athlete", "Hoş geldiniz! Yola çıkmadan bir onigiri?", 3},
	{"hastane", "Hoşino Hastanesi", "星野病院", "kapi_hastane", 0.0f, 24.0f, "SK_Cust_OfficeWoman", "Hoş geldiniz. Muayene için sıra yok, buyurun.", 0},
	{"okul", "Okul Kantini", "星野小学校 売店", "kapi_okul", 8.0f, 17.0f, "SK_Cust_Mother", "Zil çalmadan alın, birazdan burası dolar!", 6},
	{"bar", "Tanuki'nin Mahzeni", "たぬき穴", "kapi_gizli", 18.0f, 24.0f, "SK_Cust_Musician", "Şşş... Kapıyı bulduysan misafirimizsin.", 3},
};
using WareId = EIngredient;
using KindId = EGoodKind;
using ShopId = EStore;
constexpr FGoodInfo Goods[NumGoods] = {
	{"marul", "Marul, 300 g", "Tedarikçiyi beklemeden hemen", ShopId::Market, KindId::Stock, 420, WareId::Lettuce, 300.0f, "SM_CrateVeg", "marul"},
	{"maydanoz", "Maydanoz, 100 g", "Hemen depoya girer", ShopId::Market, KindId::Stock, 320, WareId::Parsley, 100.0f, "SM_ParsleySprig", "maydanoz"},
	{"limon", "Limon, 200 g", "Hemen depoya girer", ShopId::Market, KindId::Stock, 300, WareId::Lemon, 200.0f, "SM_LemonWedge", "limon"},
	{"tursu", "Turşu, 400 g", "Hemen depoya girer", ShopId::Market, KindId::Stock, 520, WareId::Pickle, 400.0f, "SM_GummyJar", "tursu"},
	{"ayran", "Ayran, 4 adet", "Soğuk raftan", ShopId::Market, KindId::Stock, 640, WareId::Ayran, 4.0f, "SM_AyranCup", "ayran"},
	{"su", "Su, 6 şişe", "Soğuk raftan", ShopId::Market, KindId::Stock, 480, WareId::Water, 6.0f, "SM_WaterBottle", "su"},
	{"mama", "Kedi maması", "Sokak kedisine verilir", ShopId::Market, KindId::Gift, 260, WareId::Lavash, 1.0f, "SM_CatFood", "kedi"},
	{"cikolata", "Çikolata", "Küçük bir hediye", ShopId::Market, KindId::Gift, 380, WareId::Lavash, 1.0f, "SM_ChocoBox", "kalp"},
	{"lavas", "Taze lavaş, 10 adet", "Fırından yeni çıktı: en iyi kalite", ShopId::Bakery, KindId::Stock, 1150, WareId::Lavash, 10.0f, "SM_LavashStack", "lavas"},
	{"melonpan", "Melonpan", "Şekerli çıtır ekmek; öğrenciler bayılır", ShopId::Bakery, KindId::Gift, 240, WareId::Lavash, 1.0f, "SM_Melonpan", "ekmek"},
	{"simit", "Simit", "Fırıncı tarifini senden öğrendi", ShopId::Bakery, KindId::Food, 260, WareId::Lavash, 90.0f, "SM_SimitStack", "ekmek"},
	{"buket", "Çiçek buketi", "Gönül alır", ShopId::Flower, KindId::Gift, 1400, WareId::Lavash, 1.0f, "SM_Bouquet", "cicek"},
	{"papatya", "Bir demet papatya", "Selam verirken güzel durur", ShopId::Flower, KindId::Gift, 520, WareId::Lavash, 1.0f, "SM_DaisyBunch", "cicek"},
	{"vitrin_cicek", "Vitrin çiçekleri", "Dükkânının havasını üç gün güzelleştirir", ShopId::Flower, KindId::Service, 1800, WareId::Lavash, 3.0f, "SM_FlowerStand", "cicek"},
	{"ramen", "Bir kâse ramen", "Karnın doyar: dört saat elin daha çabuk", ShopId::Ramen, KindId::Food, 880, WareId::Lavash, 240.0f, "SM_RamenBowl", "sicaklik"},
	{"ramen_paket", "Paket ramen", "Sevdiğin birine götür", ShopId::Ramen, KindId::Gift, 950, WareId::Lavash, 1.0f, "SM_TakeawayBag", "torba"},
	{"mozaik", "Mozaik lamba", "Dükkânına asılır", ShopId::Electric, KindId::Decor, 17100, WareId::Lavash, static_cast<float>(EDecor::MosaicLamp), "SM_MosaicLamp", "elektrik"},
	{"fenerler", "Kâğıt fenerler", "Dükkânına asılır", ShopId::Electric, KindId::Decor, 8100, WareId::Lavash, static_cast<float>(EDecor::Lanterns), "SM_ShopLantern", "elektrik"},
	{"sans_kedisi", "Şans kedisi", "Tezgâha konur", ShopId::Electric, KindId::Decor, 5400, WareId::Lavash, static_cast<float>(EDecor::LuckyCat), "SM_LuckyCat", "kedi"},
	{"el_feneri", "El feneri", "Dedeler pek sever", ShopId::Electric, KindId::Gift, 900, WareId::Lavash, 1.0f, "SM_Flashlight", "elektrik"},
	{"onluk", "Önlüğünü yıkat", "Tertemiz önlük: dükkân temizliği artar", ShopId::Laundry, KindId::Service, 400, WareId::Lavash, 0.25f, "SM_KilimWall", "supur"},
	{"ortu", "Örtüleri yıkat", "Masa örtüleri ve perdeler: temizlik çok artar", ShopId::Laundry, KindId::Service, 900, WareId::Lavash, 0.55f, "SM_LaundryFold", "supur"},
	{"harc", "Yoğurma harcı, 1 kg", "İnce bulgur ve isot, hemen depoya girer", ShopId::Grocer, KindId::Stock, 860, WareId::KofteMix, 1000.0f, "SM_BulgurSack", "ekmek"},
	{"salgam", "Şalgam, 4 şişe", "Adana'dan; hemen depoya girer", ShopId::Grocer, KindId::Stock, 700, WareId::Salgam, 4.0f, "SM_SalgamBottle", "su"},
	{"gazoz", "Gazoz, 4 şişe", "Hemen depoya girer", ShopId::Grocer, KindId::Stock, 500, WareId::Gazoz, 4.0f, "SM_GazozBottle", "su"},
	{"lokum", "Bir kutu lokum", "Güllü ve fıstıklı; her yaştan sevilir", ShopId::Grocer, KindId::Gift, 680, WareId::Lavash, 1.0f, "SM_LokumBox", "kalp"},
	{"vitamin", "Vitamin", "Beş saat elin daha çabuk", ShopId::Pharmacy, KindId::Food, 780, WareId::Lavash, 300.0f, "SM_VitaminBottle", "limon"},
	{"el_kremi", "El kremi", "Yuzu kokulu, ince bir hediye", ShopId::Pharmacy, KindId::Gift, 620, WareId::Lavash, 1.0f, "SM_HandCream", "cicek"},
	{"kolonya", "Limon kolonyası", "Dükkânda ikram edilir: temizlik artar", ShopId::Pharmacy, KindId::Service, 560, WareId::Lavash, 0.32f, "SM_Cologne", "limon"},
	{"kahve", "Süzme kahve", "Üç saat elin daha çabuk", ShopId::Cafe, KindId::Food, 480, WareId::Lavash, 180.0f, "SM_CoffeeCup", "sicaklik"},
	{"cheesecake", "Bir dilim cheesecake", "Kutusunda, kurdeleli", ShopId::Cafe, KindId::Gift, 560, WareId::Lavash, 1.0f, "SM_CakeSlice", "kalp"},
	{"mercimek", "Mercimek çorbası", "Karnın doyar: dört buçuk saat elin daha çabuk", ShopId::Eatery, KindId::Food, 780, WareId::Lavash, 270.0f, "SM_LentilSoup", "sicaklik"},
	{"adana", "Adana kebap", "Karnın doyar: beş buçuk saat elin daha çabuk", ShopId::Eatery, KindId::Food, 1350, WareId::Lavash, 330.0f, "SM_KebabPlate", "sicaklik"},
	{"tiras", "Saç ve sakal tıraşı", "Yedi gün: komşuların sana daha çabuk ısınır", ShopId::Barber, KindId::Service, 2200, WareId::Lavash, 7.0f, "SM_BarberKit", "kalp"},
	{"mizika", "Mızıka", "Müzisyenlerin gözü parlar", ShopId::Music, KindId::Gift, 1600, WareId::Lavash, 1.0f, "SM_Harmonica", "kalp"},
	{"plak", "Eski bir plak", "Dedelerin gençliğinden", ShopId::Music, KindId::Gift, 1200, WareId::Lavash, 1.0f, "SM_VinylRecord", "kalp"},
	{"dukkan_plagi", "Dükkâna plak kirala", "Beş gün: dükkânının havası güzelleşir", ShopId::Music, KindId::Service, 1500, WareId::Lavash, 5.0f, "SM_RecordPlayer", "elektrik"},
	{"onigiri", "Onigiri", "Yolda yenir: iki saat elin daha çabuk", ShopId::Fuel, KindId::Food, 220, WareId::Lavash, 120.0f, "SM_Onigiri", "ekmek"},
	{"oto_kokusu", "Araba kokusu", "Çam kokulu; araba sevene", ShopId::Fuel, KindId::Gift, 340, WareId::Lavash, 1.0f, "SM_CarScent", "cicek"},
	{"muayene", "Sağlık kontrolü", "On gün: yediklerin seni bir buçuk kat uzun tok tutar", ShopId::Clinic, KindId::Service, 3000, WareId::Lavash, 10.0f, "SM_CheckupKit", "kalp"},
	{"tost", "Kantin tostu", "İki buçuk saat elin daha çabuk", ShopId::School, KindId::Food, 300, WareId::Lavash, 150.0f, "SM_Toast", "ekmek"},
	{"origami", "Kâğıt turna", "Öğrenciler katladı; parası sınıf gezisine", ShopId::School, KindId::Gift, 200, WareId::Lavash, 1.0f, "SM_OrigamiCrane", "kalp"},
	{"kokteyl", "Narlı mahzen kokteyli", "Alkolsüz; üç buçuk saat elin daha çabuk", ShopId::Bar, KindId::Food, 900, WareId::Lavash, 210.0f, "SM_Mocktail", "su"},
	{"cerez", "Bir tabak çerez", "Fıstık ve leblebi: bir buçuk saat", ShopId::Bar, KindId::Food, 350, WareId::Lavash, 90.0f, "SM_NutBowl", "ekmek"},
};

bool IsYoung(EArchetype T) { return T == EArchetype::StudentGirl || T == EArchetype::StudentBoy || T == EArchetype::Musician || T == EArchetype::Athlete; }
bool IsOld(EArchetype T) { return T == EArchetype::Grandma || T == EArchetype::Grandpa; }
std::string LowerName(const char* N)
{
	std::string T(N);
	if (T == "Limon") return "limon";
	if (!T.empty() && T[0] >= 'A' && T[0] <= 'Z') T[0] = static_cast<char>(T[0] - 'A' + 'a');
	return T;
}
template <size_t N> const char* PickLine(FRng& Rng, const char* const (&Lines)[N]) { return Lines[static_cast<size_t>(Rng.Int(0, static_cast<int32_t>(N) - 1))]; }

bool IsProduct(const FPreparedItem& Item, EProduct P)
{
	FOrderLine L;
	L.Product = P;
	return ItemMatches(L, Item);
}

// Hediyenin o kişideki karşılığı, 0..1
float GiftWorth(EArchetype T, EGood G)
{
	switch (G)
	{
	case EGood::Bouquet: return T == EArchetype::Grandma || T == EArchetype::Mother || T == EArchetype::OfficeWoman ? 1.0f : 0.7f;
	case EGood::Daisy: return T == EArchetype::Grandma || T == EArchetype::StudentGirl ? 0.7f : 0.45f;
	case EGood::Chocolate: return IsYoung(T) ? 0.7f : 0.45f;
	case EGood::Melonpan: return T == EArchetype::StudentGirl || T == EArchetype::StudentBoy ? 0.8f : 0.4f;
	case EGood::RamenBox: return T == EArchetype::OfficeMan || T == EArchetype::Musician || T == EArchetype::Athlete ? 0.95f : 0.6f;
	case EGood::Flashlight: return T == EArchetype::Grandpa ? 1.0f : T == EArchetype::Musician ? 0.55f : 0.35f;
	case EGood::CatFood: return IsOld(T) ? 0.5f : 0.2f;
	case EGood::Lokum: return IsOld(T) || T == EArchetype::TouristTR ? 0.9f : 0.6f;
	case EGood::HandCream: return T == EArchetype::OfficeWoman || T == EArchetype::Mother ? 0.85f : 0.4f;
	case EGood::Cheesecake: return T == EArchetype::StudentGirl || T == EArchetype::OfficeWoman ? 0.85f : 0.5f;
	case EGood::Harmonica: return T == EArchetype::Musician ? 1.0f : IsYoung(T) ? 0.75f : 0.45f;
	case EGood::Record: return T == EArchetype::Grandpa || T == EArchetype::Musician ? 1.0f : 0.5f;
	case EGood::CarScent: return T == EArchetype::OfficeMan ? 0.6f : 0.25f;
	case EGood::Origami: return T == EArchetype::Grandma || T == EArchetype::Mother ? 0.6f : 0.35f;
	default: return 0.0f;
	}
}
} // namespace

const FStoreInfo& Info(EStore V) { return Stores[Idx(V)]; }
const FGoodInfo& Info(EGood V) { return Goods[Idx(V)]; }
const char* BondTr(EBond B)
{
	switch (B)
	{
	case EBond::Known: return "Tanıdık";
	case EBond::Friend: return "Arkadaş";
	case EBond::Close: return "Dost";
	default: return "Yabancı";
	}
}

// ================================================================= dostluk
EBond FGameSim::Bond(int32_t Resident) const
{
	const float L = Love(Resident);
	return L >= 70.0f ? EBond::Close : L >= 35.0f ? EBond::Friend : L >= 10.0f ? EBond::Known : EBond::Stranger;
}

FBondState& FGameSim::BondOf(int32_t Resident)
{
	Life.Bonds.resize(Town.Residents.size());
	FBondState& B = Life.Bonds[static_cast<size_t>(Resident)];
	if (B.Day != Clock.Day) { B.Day = Clock.Day; B.Chats = 0; B.bGreeted = B.bGift = B.bInvited = false; }
	return B;
}

void FGameSim::AddLove(int32_t Resident, float Amount, FTalkReply& Out)
{
	FBondState& B = BondOf(Resident);
	const EBond Before = Bond(Resident);
	const float Old = B.Love;
	if (Amount > 0.0f && Life.GroomedUntil >= Clock.Day) Amount *= 1.25f; // berberden yeni çıkmış
	B.Love = Clamp(B.Love + Amount, 0.0f, 100.0f);
	Out.Love += B.Love - Old;
	FResident& R = Town.Residents[static_cast<size_t>(Resident)];
	R.Awareness = Clamp01(R.Awareness + 0.02f * std::max(0.0f, Amount)); // tanıştıkça dükkânı da aklında kalır
	const EBond After = Bond(Resident);
	if (Idx(After) <= Idx(Before)) return;
	if (Before == EBond::Stranger) ++Life.Met;
	Emit(EEvent::BondGrew, Resident, static_cast<int32_t>(After), 0, R.Name);
	AddXp(After == EBond::Close ? 60 : After == EBond::Friend ? 25 : 8);
}

std::vector<ETalk> FGameSim::TalkOptions(int32_t Id) const
{
	std::vector<ETalk> Out;
	if (Id < 0 || Id >= static_cast<int32_t>(Town.Residents.size())) return Out;
	const FResident& R = Town.Residents[static_cast<size_t>(Id)];
	FBondState B = static_cast<size_t>(Id) < Life.Bonds.size() ? Life.Bonds[static_cast<size_t>(Id)] : FBondState();
	if (B.Day != Clock.Day) { B.Chats = 0; B.bGreeted = B.bGift = B.bInvited = false; }
	const FFavor* Mine = nullptr;
	for (const FFavor& F : Life.Favors) if (F.From == Id) Mine = &F;
	for (const FFavor& F : Life.Favors) if (F.Kind == EFavor::CarryWord && F.To == Id && !F.bReady) { Out.push_back(ETalk::GiveFavor); break; }
	if (Mine && Out.empty() && CanFinish(*Mine)) Out.push_back(ETalk::GiveFavor);
	if (!B.bGreeted) Out.push_back(ETalk::Greet);
	Out.push_back(ETalk::Chat);
	Out.push_back(ETalk::Ask);
	bool bGift = false;
	for (size_t G = 0; G < NumGoods; ++G) bGift |= Life.Bag[G] > 0 && Goods[G].Kind == EGoodKind::Gift;
	if (bGift && !B.bGift) Out.push_back(ETalk::Gift);
	if (!Mine && Life.Favors.size() < MaxFavors && B.Love >= 6.0f) Out.push_back(ETalk::OfferHelp);
	if (PhaseV == EDayPhase::Open && !B.bInvited && R.State != EAgentState::Hidden && !R.bGoingToPlayer && R.LastVisitDay != Clock.Day) Out.push_back(ETalk::Invite);
	if (B.Love >= 35.0f && Clock.Day - B.HelpDay >= 3) Out.push_back(ETalk::AskHelp);
	Out.push_back(ETalk::Bye);
	return Out;
}

// ================================================================= sohbet
FTalkReply FGameSim::Talk(int32_t Id, ETalk What, EGood Gift)
{
	FTalkReply Out;
	if (Id < 0 || Id >= static_cast<int32_t>(Town.Residents.size())) return Out;
	FResident& R = Town.Residents[static_cast<size_t>(Id)];
	FBondState& B = BondOf(Id);
	const EBond Level = Bond(Id);
	const float H = Clock.Hour();
	const std::string First = R.Name.substr(0, R.Name.find(' '));
	Out.bOk = true;
	Out.Mood = EMood::Smile;
	switch (What)
	{
	case ETalk::Greet:
	{
		if (B.bGreeted) { Out.Line = "Bir daha merhaba! Bugün iki kez rastlaştık."; break; }
		B.bGreeted = true;
		if (Weather.IsRaining()) Out.Line = Level == EBond::Stranger ? "Merhaba. Bu yağmurda dışarıda kalmayın." : "Merhaba! Şemsiyen yok mu, ıslanacaksın.";
		else if (H < 10.5f) Out.Line = Level == EBond::Stranger ? "Günaydın. Yeni dükkânın sahibi sizsiniz, değil mi?" : "Günaydın! Dükkândan yine güzel kokular geliyor.";
		else if (H < 17.0f) Out.Line = Level == EBond::Stranger ? "İyi günler. Mahalleye hoş geldiniz." : Level == EBond::Close ? "Ooo, tam da seni düşünüyordum!" : "Merhaba! İşler nasıl gidiyor?";
		else Out.Line = Level == EBond::Stranger ? "İyi akşamlar." : "İyi akşamlar! Bugün de çok çalıştın.";
		AddLove(Id, 2.0f + 2.0f * R.P.Chatty, Out);
		break;
	}
	case ETalk::Chat:
	{
		// İşe yetişen sabırsız kişi durmaz
		if (Level == EBond::Stranger && R.Doing == EActivity::Work && R.State != EAgentState::Hidden && R.P.Patience < 0.5f && B.Chats == 0 && Rng.Chance(0.5f))
		{
			Out.Line = "Kusura bakmayın, işe yetişmem gerek. Sonra konuşalım.";
			Out.Mood = EMood::Neutral;
			Out.bEnds = true;
			++B.Chats;
			break;
		}
		if (B.Chats >= 3)
		{
			Out.Line = Level == EBond::Close ? "Seninle konuşmaya doyamıyorum ama biraz işim var." : "Bugün epey konuştuk, artık gideyim.";
			Out.bEnds = true;
			break;
		}
		static const char* const Wet[] = {"Yağmurlu günde sıcak çay gibisi yok. Sen de yapıyormuşsun.", "Çamaşırlar yine dışarıda kaldı. Hava durumuna güvenilmiyor."};
		static const char* const Office[] = {"Bugün üç toplantı vardı, üçü de bir e-postayla biterdi.", "Öğle arası kırk beş dakika. Hızlı servis hayat kurtarıyor.", "Trende ayakta uyumayı öğrendim, gurur mu duysam bilemedim."};
		static const char* const School[] = {"Matematik sınavı var. Acı yiyince beyin daha hızlı çalışır mı?", "Kulüp sonrası hep acıkıyoruz. Beş kişi gelsek masa olur mu?", "Çiğ köfteyi okulda anlattım, çiğ et sandılar. Bulgurlu olduğunu ben söyledim!"};
		static const char* const Elder[] = {"Bu sokakta elli yıldır otururum. Senin dükkânın yeri eskiden tofucuydu.", "Tapınağa her sabah uğrarım. Dizler izin verdikçe.", "Parktaki kiraz ağacını eşimle biz dikmiştik."};
		static const char* const Turk[] = {"Vallahi memleket kokusu aldım, sokağı şaşırdım.", "Burada isot bulunca ağlayacaktım. Eline sağlık.", "Annem telefonda sordu, orada ne yiyorsun diye. Artık içi rahat."};
		static const char* const Music[] = {"Gece bir ezgi geldi aklıma, içinde darbuka var. Senin dükkân yüzünden.", "Parkta çalınca kediler geliyor. En sadık dinleyicilerim."};
		static const char* const Mum[] = {"Çocuk sebze yemiyor ama dürümün içinde olunca fark etmiyor.", "Salıncak sırası bitmek bilmiyor. Bir nefes alayım dedim."};
		static const char* const Sport[] = {"Sabah iki tur koştum. Kedi Aralığı'nda rekor kırdım.", "Protein hesabı yapıyorum. Bulgurda da varmış, öğrendim."};
		static const char* const Friendly[] = {"Seninle konuşmak iyi geliyor, biliyor musun?", "Mahalle sen geldiğinden beri daha canlı.", "Bir gün tarifini öğretir misin? Söz, kimseye söylemem."};
		if (Idx(Level) >= Idx(EBond::Friend) && Rng.Chance(0.4f)) Out.Line = PickLine(Rng, Friendly);
		else if (Weather.IsRaining() && Rng.Chance(0.4f)) Out.Line = PickLine(Rng, Wet);
		else switch (R.Type)
		{
		case EArchetype::OfficeMan: case EArchetype::OfficeWoman: Out.Line = PickLine(Rng, Office); break;
		case EArchetype::StudentGirl: case EArchetype::StudentBoy: Out.Line = PickLine(Rng, School); break;
		case EArchetype::Grandma: case EArchetype::Grandpa: Out.Line = PickLine(Rng, Elder); break;
		case EArchetype::TouristTR: Out.Line = PickLine(Rng, Turk); break;
		case EArchetype::Musician: Out.Line = PickLine(Rng, Music); break;
		case EArchetype::Athlete: Out.Line = PickLine(Rng, Sport); break;
		default: Out.Line = PickLine(Rng, Mum); break;
		}
		if (R.Visits > 0 && R.Affinity < 38.0f && B.Chats == 0) { Out.Line = "Geçen sefer pek memnun kalmamıştım. Ama böyle sorman hoşuma gitti."; Out.Mood = EMood::Neutral; R.Affinity += 3.0f; }
		else Out.Mood = R.P.Chatty > 0.6f ? EMood::Happy : EMood::Smile;
		constexpr float Worth[3] = {1.0f, 0.6f, 0.3f}; // aynı gün konuştukça etkisi azalır
		AddLove(Id, (2.0f + 3.0f * R.P.Chatty) * Worth[Clamp(B.Chats, 0, 2)], Out);
		++B.Chats;
		break;
	}
	case ETalk::Ask:
	{
		// Her soru gerçek bir bilgi verir: damak tadı, işi, arkadaşı, dükkân hakkındaki düşüncesi
		const int32_t Topic = B.Topic++ % 4;
		if (Topic == 0)
		{
			int32_t Most = -1, Never = -1;
			for (int32_t T = 0; T < static_cast<int32_t>(NumToppings); ++T)
			{
				if (R.Taste[static_cast<size_t>(T)] == EAmount::Extra) Most = T;
				if (R.Taste[static_cast<size_t>(T)] == EAmount::None) Never = T;
			}
			Out.Line = std::string("En sevdiğim ") + LowerName(Info(R.Favorite).NameTr) + ".";
			if (Most >= 0) Out.Line += " " + std::string(Info(ToppingAt(static_cast<size_t>(Most))).NameTr) + " çok olsun!";
			if (Never >= 0) Out.Line += " " + std::string(Info(ToppingAt(static_cast<size_t>(Never))).NameTr) + " hiç koyma.";
		}
		else if (Topic == 1)
		{
			const FNavGraph& G = FNavGraph::Get();
			std::string Where;
			for (const FStoreInfo& T : Stores) if (R.WorkNode >= 0 && R.WorkNode == G.Find(T.Node)) Where = T.NameTr;
			if (!Where.empty()) Out.Line = Where + "'da çalışıyorum. Yanımda uğra, sana güzel fiyat yaparım.";
			else if (R.WorkNode >= 0 && R.WorkNode == G.Find("kapi_klinik")) Out.Line = "Hoshino Kliniği'nde çalışıyorum. Umarım işin düşmez!";
			else if (R.WorkNode >= 0) Out.Line = R.Type == EArchetype::StudentGirl || R.Type == EArchetype::StudentBoy ? "Okul iki durak ötede, trenle gidiyorum." : "Şehir merkezinde çalışıyorum, her gün trenle gidip geliyorum.";
			else Out.Line = IsOld(R.Type) ? "Emekliyim ben. Sabah tapınak, sonra pazar, sonra park." : "Günüm mahallede geçer. Parkta ya da çarşıdayımdır.";
		}
		else if (Topic == 2 && !R.Friends.empty())
		{
			const FResident& O = Town.Residents[static_cast<size_t>(Rng.Pick(R.Friends))];
			Out.Line = O.Name + " iyi arkadaşımdır. " + (O.Awareness > 0.5f ? "Senin dükkânı o da biliyor." : "Senin dükkânı daha duymamış, ona söylerim.");
			Town.Residents[static_cast<size_t>(O.Id)].Awareness = Clamp01(O.Awareness + 0.10f);
		}
		else if (R.Visits == 0) Out.Line = "Dükkânına daha gelmedim ama merak ediyorum.";
		else Out.Line = R.Affinity > 72.0f ? "Senin dürümün mahallenin en iyisi, açık söyleyeyim." : R.Affinity > 45.0f ? "Fena değil. Biraz daha özen, tamamdır." : "Dürüst olayım: geçen seferki beni üzdü.";
		if (B.Topic <= 4) AddLove(Id, 1.5f, Out); // dört konunun her biri bir kez yakınlaştırır
		break;
	}
	case ETalk::Invite:
	{
		if (B.bInvited || PhaseV != EDayPhase::Open || R.State == EAgentState::Hidden || R.State == EAgentState::InShop || R.bGoingToPlayer) { Out.bOk = false; Out.Line = "Şimdi olmaz."; Out.Mood = EMood::Neutral; break; }
		B.bInvited = true;
		const float Chance = Clamp01(0.18f + 0.006f * B.Love + 0.004f * (R.Affinity - 50.0f) - (R.Doing == EActivity::Work ? 0.25f : 0.0f) - (R.LastVisitDay == Clock.Day ? 0.6f : 0.0f));
		if (Rng.Chance(Chance))
		{
			Out.Line = Level == EBond::Close ? "Sen çağır da gelmeyeyim mi? Hadi!" : "Olur, tam da acıkmıştım. Geliyorum.";
			Out.Mood = EMood::Happy;
			R.Awareness = 1.0f;
			Town.SendToPlayerShop(R, 0, Clock);
			Out.bEnds = true;
		}
		else { Out.Line = R.Doing == EActivity::Work ? "İşim var şimdi, ama aklımda." : "Şimdi tokum, başka gün mutlaka."; Out.Mood = EMood::Neutral; R.Awareness = Clamp01(R.Awareness + 0.15f); }
		break;
	}
	case ETalk::Gift:
	{
		if (B.bGift || Gift == EGood::Count || Life.Bag[Idx(Gift)] <= 0 || Info(Gift).Kind != EGoodKind::Gift) { Out.bOk = false; break; }
		--Life.Bag[Idx(Gift)];
		B.bGift = true;
		const float Worth = GiftWorth(R.Type, Gift);
		Out.Line = Worth > 0.85f ? "Bunu bana mı aldın? Tam istediğim şey, çok teşekkür ederim!" : Worth > 0.5f ? "Ne incesin! Çok teşekkür ederim." : Worth > 0.25f ? "Aa, teşekkürler. Bir işe yarar mutlaka." : "Şey... teşekkür ederim. Sanırım.";
		Out.Mood = Worth > 0.5f ? EMood::Happy : Worth > 0.25f ? EMood::Smile : EMood::Shy;
		AddLove(Id, 3.0f + 11.0f * Worth, Out);
		break;
	}
	case ETalk::OfferHelp:
	{
		if (Life.Favors.size() >= MaxFavors || !MakeFavor(R, Out)) { Out.bOk = false; Out.Line = "Sağ ol, şu an bir isteğim yok."; }
		break;
	}
	case ETalk::GiveFavor:
	{
		// Selam taşıma: sözün gideceği kişiyle konuşuluyor
		for (FFavor& F : Life.Favors)
		{
			if (F.Kind != EFavor::CarryWord || F.To != Id || F.bReady) continue;
			F.bReady = true;
			const FResident& O = Town.Residents[static_cast<size_t>(F.From)];
			Out.Line = O.Name + " mi yolladı seni? Çok sevindim, benden de selam söyle!";
			Out.Mood = EMood::Happy;
			AddLove(Id, 3.0f, Out);
			Emit(EEvent::FavorReady, F.From, 0, 0, O.Name);
			return Out;
		}
		for (size_t N = 0; N < Life.Favors.size(); ++N)
		{
			const FFavor F = Life.Favors[N];
			if (F.From != Id || !CanFinish(F)) continue;
			FYen Pay = 400;
			if (F.Kind == EFavor::BringFood)
				for (size_t T = 0; T < Tray.size(); ++T) if (IsProduct(Tray[T], static_cast<EProduct>(F.What)))
				{
					const FPreparedItem& It = Tray[T];
					const float Q = Clamp01(0.35f * It.Evenness + 0.35f * It.Integrity + 0.3f * It.Freshness);
					Pay = static_cast<FYen>(std::llround(static_cast<float>(Info(static_cast<EProduct>(F.What)).FairPrice) * (0.9f + 0.7f * Q)));
					R.Affinity = Clamp(R.Affinity + 14.0f * (Q - 0.35f), 0.0f, 100.0f);
					Tray.erase(Tray.begin() + static_cast<std::ptrdiff_t>(T));
					break;
				}
			if (F.Kind == EFavor::BringGood) { --Life.Bag[static_cast<size_t>(F.What)]; Pay = static_cast<FYen>(std::llround(1.5 * static_cast<double>(Info(static_cast<EGood>(F.What)).Price))) + 100; }
			Life.Favors.erase(Life.Favors.begin() + static_cast<std::ptrdiff_t>(N));
			++Life.FavorsDone;
			Book(ELedger::Tips, Pay);
			AddXp(25);
			Out.Line = F.Kind == EFavor::PetCat ? "Kedi iyi mi? Oh, içim rahatladı. Sağ ol!" : F.Kind == EFavor::CarryWord ? "İletmişsin, eline ayağına sağlık." : "Tam zamanında! Şunu da al, emeğinin karşılığı.";
			Out.Mood = EMood::Happy;
			AddLove(Id, 11.0f, Out);
			Emit(EEvent::FavorDone, Id, 0, Pay, R.Name);
			return Out;
		}
		Out.bOk = false;
		break;
	}
	case ETalk::AskHelp:
	{
		if (B.Love < 35.0f || Clock.Day - B.HelpDay < 3) { Out.bOk = false; Out.Line = "Daha yeni yardım ettim ya!"; break; }
		B.HelpDay = Clock.Day;
		for (int32_t F : R.Friends) { FResident& O = Town.Residents[static_cast<size_t>(F)]; O.Awareness = Clamp01(O.Awareness + 0.35f); }
		if (Level == EBond::Close)
		{
			Stock.Add(EIngredient::Parsley, 120.0f, 1.0f, 1.0f, 0.0f);
			Stock.Add(EIngredient::Lemon, 150.0f, 1.0f, 1.0f, 0.0f);
			Out.Line = "Lafı mı olur? Bahçeden maydanozla limon getirdim, arkadaşlara da haber saldım.";
		}
		else Out.Line = "Tabii! Bütün arkadaşlarıma dükkânını anlatacağım.";
		Out.Mood = EMood::Happy;
		break;
	}
	default:
		Out.Line = Level == EBond::Close ? "Kendine iyi bak, yine konuşalım!" : Level == EBond::Stranger ? "İyi günler." : "Görüşürüz!";
		Out.bEnds = true;
		break;
	}
	return Out;
}

// ================================================================= ricalar
bool FGameSim::CanFinish(const FFavor& F) const
{
	switch (F.Kind)
	{
	case EFavor::BringFood: for (const FPreparedItem& T : Tray) if (IsProduct(T, static_cast<EProduct>(F.What))) return true; return false;
	case EFavor::BringGood: return Life.Bag[static_cast<size_t>(F.What)] > 0;
	default: return F.bReady;
	}
}

std::string FGameSim::FavorText(const FFavor& F) const
{
	const std::string Who = Town.Residents[static_cast<size_t>(F.From)].Name;
	static const char* const Coats[3] = {"üç renkli", "siyah", "sarman"};
	if (F.bReady) return Who + ": haber ver";
	switch (F.Kind)
	{
	case EFavor::BringFood: return Who + ": " + LowerName(Info(static_cast<EProduct>(F.What)).NameTr) + " götür";
	case EFavor::BringGood: return Who + ": " + Info(Info(static_cast<EGood>(F.What)).Store).NameTr + " dükkânından " + LowerName(Info(static_cast<EGood>(F.What)).NameTr) + " al, götür";
	case EFavor::CarryWord: return Who + ": " + Town.Residents[static_cast<size_t>(F.To)].Name + " adlı arkadaşına selam ilet";
	default: return Who + ": " + Coats[F.What % 3] + " kediyi bul, sev";
	}
}

bool FGameSim::MakeFavor(FResident& R, FTalkReply& Out)
{
	for (const FFavor& F : Life.Favors) if (F.From == R.Id) return false;
	FFavor F;
	F.From = R.Id;
	F.LastDay = Clock.Day + 1;
	static const char* const Coats[3] = {"üç renkli", "siyah", "sarman"};
	int32_t Kind = Rng.Int(0, 3);
	if (Kind == 2 && R.Friends.empty()) Kind = 1;
	if (Kind == 0)
	{
		F.Kind = EFavor::BringFood;
		F.What = static_cast<int32_t>(Shop.OnMenu[Idx(R.Favorite)] && Shop.Level >= Info(R.Favorite).UnlockLevel ? R.Favorite : EProduct::Durum);
		Out.Line = "Bana bir " + LowerName(Info(static_cast<EProduct>(F.What)).NameTr) + " getirir misin? Bugün dükkâna uğrayamayacağım.";
	}
	else if (Kind == 1)
	{
		F.Kind = EFavor::BringGood;
		float Best = -1.0f;
		for (size_t G = 0; G < NumGoods; ++G) // en sevdiği şey, biraz rastlantıyla
		{
			if (Goods[G].Kind != EGoodKind::Gift) continue;
			const float W = GiftWorth(R.Type, static_cast<EGood>(G)) + Rng.Range(0.0f, 0.35f);
			if (W > Best) { Best = W; F.What = static_cast<int32_t>(G); }
		}
		const FGoodInfo& G = Goods[static_cast<size_t>(F.What)];
		Out.Line = std::string(Info(G.Store).NameTr) + " dükkânından bana " + LowerName(G.NameTr) + " alır mısın? Parasını fazlasıyla veririm.";
	}
	else if (Kind == 2)
	{
		F.Kind = EFavor::CarryWord;
		F.To = Rng.Pick(R.Friends);
		Out.Line = Town.Residents[static_cast<size_t>(F.To)].Name + " arkadaşımı görürsen selamımı söyler misin?";
	}
	else
	{
		F.Kind = EFavor::PetCat;
		F.What = Rng.Int(0, 2);
		Out.Line = std::string("Mahallenin ") + Coats[F.What] + " kedisini görmedim bugün. Bulup bir sever misin, iyi mi baksan?";
	}
	Out.Mood = EMood::Shy;
	Life.Favors.push_back(F);
	Emit(EEvent::FavorTaken, R.Id, static_cast<int32_t>(F.Kind), 0, FavorText(F));
	return true;
}

void FGameSim::PetCat(int32_t Cat)
{
	for (FFavor& F : Life.Favors)
	{
		if (F.Kind != EFavor::PetCat || F.bReady || F.What != Cat) continue;
		F.bReady = true;
		Emit(EEvent::FavorReady, F.From, 0, 0, Town.Residents[static_cast<size_t>(F.From)].Name);
	}
}

bool FGameSim::FeedCat(int32_t Cat)
{
	if (Life.Bag[Idx(EGood::CatFood)] <= 0 || Cat < 0 || static_cast<size_t>(Cat) >= Town.Cats.size()) return false;
	--Life.Bag[Idx(EGood::CatFood)];
	Town.HoldCat(static_cast<size_t>(Cat), 25.0f); // yerinden kalkmaz, keyif yapar
	Shop.Cleanliness = Clamp01(Shop.Cleanliness + 0.02f);
	AddXp(5);
	PetCat(Cat);
	return true;
}

// ================================================================= dükkânlar
bool FGameSim::IsStoreOpen(EStore V) const
{
	const float H = Clock.Hour() >= 24.0f ? Clock.Hour() - 24.0f : Clock.Hour();
	return H >= Info(V).Open && H < Info(V).Close;
}

int32_t FGameSim::Clerk(EStore V) const
{
	const int32_t Node = FNavGraph::Get().Find(Info(V).Node);
	for (const FResident& R : Town.Residents)
		if (R.WorkNode == Node && R.State == EAgentState::Hidden && R.Doing == EActivity::Work && R.AtNode == Node) return R.Id;
	return -1;
}

std::vector<int32_t> FGameSim::Shoppers(EStore V) const
{
	std::vector<int32_t> Out;
	const int32_t Node = FNavGraph::Get().Find(Info(V).Node);
	for (const FResident& R : Town.Residents)
		if (R.State == EAgentState::Hidden && R.AtNode == Node && (R.Doing == EActivity::Market || R.Doing == EActivity::Laundry || R.Doing == EActivity::Flower || R.Doing == EActivity::Bakery || R.Doing == EActivity::Errand)) Out.push_back(R.Id);
	return Out;
}

FYen FGameSim::GoodPrice(EGood G) const
{
	const FGoodInfo& W = Info(G);
	const int32_t C = Clerk(W.Store);
	const bool bFriend = C >= 0 && Idx(Bond(C)) >= Idx(EBond::Friend);
	return bFriend ? (W.Price * 9 + 5) / 10 : W.Price;
}

ECommand FGameSim::Buy(EGood G)
{
	const FGoodInfo& W = Info(G);
	if (!IsStoreOpen(W.Store)) return ECommand::NotNow;
	const FYen Price = GoodPrice(G);
	if (Cash < Price) return ECommand::NoMoney;
	switch (W.Kind)
	{
	case EGoodKind::Stock:
		Book(ELedger::Supplies, Price);
		Stock.Add(W.Ware, W.Amount, 1.0f, W.Store == EStore::Bakery ? 1.0f : 0.92f, static_cast<float>(Price) / W.Amount);
		break;
	case EGoodKind::Gift:
		if (Life.Bag[Idx(G)] >= 9) return ECommand::TrayFull;
		Book(ELedger::Personal, Price);
		++Life.Bag[Idx(G)];
		break;
	case EGoodKind::Food:
	{
		Book(ELedger::Personal, Price);
		const double Fit = Life.HealthyUntil >= Clock.Day ? 1.5 : 1.0;
		Life.FedUntil = std::max(Life.FedUntil, TotalMinutes()) + static_cast<double>(W.Amount) * Fit;
		Life.FedUntil = std::min(Life.FedUntil, TotalMinutes() + 360.0 * Fit);
		break;
	}
	case EGoodKind::Decor:
	{
		const size_t D = static_cast<size_t>(W.Amount);
		if (Shop.Decor[D]) return ECommand::Invalid;
		Book(ELedger::Investment, Price);
		Shop.Decor[D] = true;
		break;
	}
	default:
		if (G == EGood::ShopFlowers)
		{
			if (Life.FlowersUntil >= Clock.Day + 2) return ECommand::Invalid;
			Life.FlowersUntil = Clock.Day + static_cast<int32_t>(W.Amount) - 1;
		}
		else if (G == EGood::Haircut || G == EGood::Checkup || G == EGood::ShopTunes)
		{
			int32_t& Until = G == EGood::Haircut ? Life.GroomedUntil : G == EGood::Checkup ? Life.HealthyUntil : Life.TunesUntil;
			const int32_t Days = static_cast<int32_t>(W.Amount);
			if (Until >= Clock.Day + Days - 1) return ECommand::Invalid; // bugün zaten yapıldı
			Until = Clock.Day + Days - 1;
		}
		else
		{
			if (Shop.Cleanliness > 0.97f) return ECommand::Invalid;
			Shop.Cleanliness = Clamp01(Shop.Cleanliness + W.Amount);
		}
		Book(ELedger::Personal, Price);
		break;
	}
	++Life.Bought[Idx(W.Store)];
	const int32_t C = Clerk(W.Store);
	FTalkReply None;
	if (C >= 0) AddLove(C, 0.8f, None); // düzenli müşteriyi çalışan da tanır
	return ECommand::Ok;
}

ECommand FGameSim::DrinkTea()
{
	const auto Cup = std::find_if(Tray.begin(), Tray.end(), [](const FPreparedItem& I) { return I.Kind == EItemKind::Drink && I.Drink == EProduct::Tea; });
	if (Cup == Tray.end()) return ECommand::Invalid;
	Tray.erase(Cup); // stoktan ve hesaptan bardak doldurulurken düşmüştü
	Life.FedUntil = std::min(std::max(Life.FedUntil, TotalMinutes()) + 30.0, std::max(Life.FedUntil, TotalMinutes() + 360.0));
	return ECommand::Ok;
}

ECommand FGameSim::BuySnack()
{
	if (!IsSnackCartOpen()) return ECommand::NotNow;
	if (Cash < SnackPrice) return ECommand::NoMoney;
	Book(ELedger::Personal, SnackPrice);
	Life.FedUntil = std::min(std::max(Life.FedUntil, TotalMinutes()) + 60.0, TotalMinutes() + 360.0);
	return ECommand::Ok;
}

FYen FGameSim::OfferFor(EStore V, const FPreparedItem& Item) const
{
	if (Info(V).BuysPerDay <= 0 || Item.Kind == EItemKind::Drink) return 0;
	const FProductInfo& P = Info(Item.Kind == EItemKind::Plate ? EProduct::Portion : Item.Grams[0] > 135.0f ? EProduct::DurumMega : EProduct::Durum);
	const float Q = Clamp01(0.3f * Item.Evenness + 0.4f * Item.Integrity + 0.3f * Item.Freshness);
	return static_cast<FYen>(std::llround(static_cast<float>(P.FairPrice) * (0.45f + 0.30f * Q)));
}

ECommand FGameSim::SellTo(EStore V, size_t T, FYen* OutYen)
{
	if (T >= Tray.size()) return ECommand::NoStock;
	if (!IsStoreOpen(V)) return ECommand::NotNow;
	const FYen Offer = OfferFor(V, Tray[T]);
	if (Offer <= 0) return ECommand::WrongItem;
	if (Life.SoldToday[Idx(V)] >= Info(V).BuysPerDay) return ECommand::Locked;
	++Life.SoldToday[Idx(V)];
	Book(ELedger::Sales, Offer);
	Tray.erase(Tray.begin() + static_cast<std::ptrdiff_t>(T));
	if (OutYen) *OutYen = Offer;
	return ECommand::Ok;
}

// ================================================================= gizli bar ve müzisyenler
const std::vector<FBusStop>& BusStops()
{
	static const std::vector<FBusStop> S = {{"Büyük Cami", {60.2f, 4.6f}, 0.0f}, {"Çarşı", {135.0f, -48.9f}, 0.0f}, {"Okul ve Hastane", {153.0f, -57.0f}, 180.0f}, {"Benzinci", {81.3f, -57.1f}, 180.0f}};
	return S;
}

ECommand FGameSim::RentCar()
{
	if (Cash < CarRent) return ECommand::NoMoney;
	Book(ELedger::Personal, CarRent);
	return ECommand::Ok;
}

ECommand FGameSim::BoardTrain(int32_t Stop)
{
	FTrain& T = Town.TrainAt(Stop);
	if (Stop < 0 || Stop >= NumRailStops || !T.IsBoarding(RailStop(Stop))) return ECommand::NotNow;
	if (Cash < TrainFare) return ECommand::NoMoney;
	Book(ELedger::Personal, TrainFare);
	T.DwellLeft = 2.2f; // yolcu oturur oturmaz kapılar kapanır
	return ECommand::Ok;
}

void FGameSim::TrainTrip(int32_t To)
{
	const double Until = TotalMinutes() + TrainMinutes;
	for (int I = 0; I < 400 && TotalMinutes() < Until; ++I) Tick(0.1f);
	Town.Meet(To);
}

ECommand FGameSim::RideBus()
{
	if (!IsBusRunning(Clock.Hour())) return ECommand::NotNow;
	if (Cash < BusFare) return ECommand::NoMoney;
	Book(ELedger::Personal, BusFare);
	const double Until = TotalMinutes() + BusMinutes;
	for (int I = 0; I < 2000 && TotalMinutes() < Until; ++I) Tick(0.1f); // dünya beklemez: müşteriler, teslimat, dükkân sürer
	return ECommand::Ok;
}

void FGameSim::TickPlay(float RealSeconds)
{
	if (const FYen Won = Fun.Tick(Clamp(RealSeconds, 0.0f, 0.5f)).Yen; Won != 0) Book(ELedger::Play, -Won);
}

bool FGameSim::FindBar()
{
	if (Life.bBarFound) return false;
	Life.bBarFound = true;
	AddXp(40);
	return true;
}

EBetResult FGameSim::BetRoulette(ERouletteBet K, int32_t Pick, FYen Yen) { return IsStoreOpen(EStore::Bar) ? Fun.BetRoulette(K, Pick, Yen, Cash, Clock.Day) : EBetResult::Invalid; }
EBetResult FGameSim::RepeatRoulette() { return IsStoreOpen(EStore::Bar) ? Fun.RepeatRoulette(Cash, Clock.Day) : EBetResult::Invalid; }
EBetResult FGameSim::BetMouse(int32_t Mouse, FYen Yen) { return IsStoreOpen(EStore::Bar) && Mouse >= 0 ? Fun.BetRace(static_cast<size_t>(Mouse), Yen, Cash, Clock.Day) : EBetResult::Invalid; }
EBetResult FGameSim::NextMice() { return Fun.NextRace(Rng); }

EBetResult FGameSim::SpinRoulette()
{
	FYen Stake = 0;
	const EBetResult R = IsStoreOpen(EStore::Bar) ? Fun.Spin(Cash, Clock.Day, Rng, Stake) : EBetResult::Invalid;
	if (R == EBetResult::Ok) Book(ELedger::Play, Stake);
	return R;
}

EBetResult FGameSim::StartMice()
{
	FYen Stake = 0;
	const EBetResult R = IsStoreOpen(EStore::Bar) ? Fun.StartRace(Cash, Clock.Day, Rng, Stake) : EBetResult::Invalid;
	if (R == EBetResult::Ok) Book(ELedger::Play, Stake);
	return R;
}

FTipReply FGameSim::TipMusician(int32_t Who, FYen Yen)
{
	if (Who < 0) return {};
	const FTipReply R = Fun.Music.Tip(static_cast<size_t>(Who), Yen, Cash, Clock, Weather.Rain > 0.2f);
	if (R.Result != EBetResult::Ok) return R;
	Book(ELedger::Personal, R.Yen);
	Reputation.WeightedStars += 5.0f * R.Fame;
	Reputation.Weight += R.Fame;
	return R;
}
} // namespace Kofte
