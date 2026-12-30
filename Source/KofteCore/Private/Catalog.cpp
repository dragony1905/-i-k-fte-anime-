#include "Kofte/Catalog.h"

namespace Kofte
{
namespace
{
constexpr FIngredientInfo Ingredients[NumIngredients] = {
	//  kimlik          ad               birim   maliyet ömür(s) yoğunluk paket  t0     t1     t2
	{"lavash", "Lavaş", "adet", 28.0f, 60.0f, 1.0f, 10.0f, true, false, true},
	{"cigkofte", "Çiğ köfte (hazır)", "g", 1.15f, 22.0f, 1.12f, 500.0f, true, false, true},
	{"lettuce", "Marul", "g", 0.45f, 40.0f, 0.34f, 250.0f, false, true, true},
	{"parsley", "Maydanoz", "g", 1.60f, 44.0f, 0.30f, 50.0f, false, true, true},
	{"lemon", "Limon", "ml", 0.90f, 170.0f, 1.0f, 120.0f, false, true, true},
	{"pomegranate", "Nar ekşisi", "ml", 1.10f, 2000.0f, 1.30f, 250.0f, true, false, true},
	{"hotsauce", "Acı sos", "ml", 0.80f, 1200.0f, 1.10f, 250.0f, true, false, true},
	{"pickle", "Turşu", "g", 0.70f, 900.0f, 0.82f, 250.0f, true, false, true},
	{"ayran", "Ayran", "adet", 95.0f, 260.0f, 1.0f, 6.0f, true, false, true},
	{"salgam", "Şalgam", "adet", 130.0f, 900.0f, 1.0f, 6.0f, true, false, false},
	{"gazoz", "Gazoz", "adet", 90.0f, 4000.0f, 1.0f, 6.0f, true, false, true},
	{"water", "Su", "adet", 45.0f, 9000.0f, 1.0f, 12.0f, false, true, true},
	{"tea", "Çay", "adet", 12.0f, 9000.0f, 1.0f, 50.0f, true, false, false},
	{"paper", "Dürüm kâğıdı", "adet", 6.0f, 1.0e9f, 1.0f, 50.0f, true, false, true},
	{"bag", "Paket poşeti", "adet", 9.0f, 1.0e9f, 1.0f, 50.0f, true, false, true},
	{"koftemix", "Yoğurma harcı", "g", 0.62f, 4000.0f, 0.8f, 1000.0f, true, false, false},
	{"chips", "Mısır cipsi", "adet", 85.0f, 2500.0f, 0.2f, 6.0f, true, false, true},
	{"gummies", "Jelibon", "adet", 70.0f, 5000.0f, 1.0f, 10.0f, true, false, true},
	{"sushi", "Suşi kutusu", "adet", 290.0f, 30.0f, 1.0f, 4.0f, false, true, true},
};

constexpr FProductInfo Products[NumProducts] = {
	{"durum", "Çiğ köfte dürüm", "チーキョフテ・ドゥルム", EItemKind::Wrap, 780, 1, 1.00f, 110.0f, 1.0f, EIngredient::Lavash},
	{"durum_mega", "Mega dürüm", "メガ・ドゥルム", EItemKind::Wrap, 1080, 4, 0.34f, 170.0f, 1.3f, EIngredient::Lavash},
	{"portion", "Porsiyon tabak", "チーキョフテ皿", EItemKind::Plate, 980, 1, 0.46f, 140.0f, 1.2f, EIngredient::Lavash},
	{"ayran", "Ayran", "アイラン", EItemKind::Drink, 250, 1, 1.00f, 0.0f, 0.0f, EIngredient::Ayran},
	{"salgam", "Şalgam", "シャルガム", EItemKind::Drink, 320, 3, 0.42f, 0.0f, 0.0f, EIngredient::Salgam},
	{"gazoz", "Gazoz", "ガゾズ", EItemKind::Drink, 280, 2, 0.60f, 0.0f, 0.0f, EIngredient::Gazoz},
	{"water", "Su", "お水", EItemKind::Drink, 130, 1, 0.35f, 0.0f, 0.0f, EIngredient::Water},
	{"tea", "Çay", "チャイ", EItemKind::Drink, 180, 2, 0.70f, 0.0f, 0.0f, EIngredient::Tea},
	{"chips_plate", "Cipsli çiğ köfte", "チーキョフテ＆チップス", EItemKind::Plate, 1180, 1, 0.55f, 120.0f, 1.0f, EIngredient::Chips},
	{"gummies", "Jelibon", "グミ", EItemKind::Drink, 200, 1, 0.45f, 0.0f, 0.0f, EIngredient::Gummies},
	{"sushi", "Suşi", "お寿司", EItemKind::Drink, 680, 1, 0.40f, 0.0f, 0.0f, EIngredient::SushiBox},
};

constexpr FSupplierInfo Suppliers[NumSuppliers] = {
	{"anadolu", "Anadolu Gıda Tokyo", 1.00f, 0.92f, 0.94f, 5.0f, 600, 12000},
	{"midori", "Midori Manav", 1.00f, 0.97f, 0.97f, 2.0f, 300, 3000},
	{"nehir", "Nehirkenarı Toptan", 0.78f, 0.66f, 0.80f, 8.0f, 900, 20000},
};

constexpr FUpgradeInfo Upgrades[NumUpgrades] = {
	{"fridge", "Soğutmalı dolap", "Malzemeler daha geç bayatlar", 2, {32000, 84000, 0}, {2, 5, 0}, 2.6f},
	{"counter", "Hazırlık tezgâhı", "Tepsi kapasitesi artar, kaplar daha büyük olur", 2, {26000, 72000, 0}, {2, 6, 0}, 0.0f},
	{"sign", "Tabela", "Sokaktan geçenler dükkânı daha çok fark eder", 2, {24000, 78000, 0}, {2, 5, 0}, 1.4f},
	{"aircon", "Klima", "Sıcakta ve soğukta müşteriler daha sabırlı olur", 1, {46000, 0, 0}, {3, 0, 0}, 7.5f},
	{"seats", "Oturma alanı", "Yeni oturma yerleri açılır", 2, {30000, 68000, 0}, {3, 6, 0}, 0.0f},
	{"register", "Dokunmatik kasa", "Müşteri kasada beklemeden öder", 1, {42000, 0, 0}, {4, 0, 0}, 0.4f},
	{"kneader", "Yoğurma makinesi", "Çiğ köfte yoğurmak kısalır, kıvam hep tutar", 1, {64000, 0, 0}, {5, 0, 0}, 1.2f},
	{"dishwasher", "Bulaşık makinesi", "Dükkân daha yavaş kirlenir", 1, {44000, 0, 0}, {4, 0, 0}, 2.8f},
	{"speaker", "Ses sistemi", "Hafif müzik: ambiyans artar", 1, {16000, 0, 0}, {2, 0, 0}, 0.3f},
};

constexpr FDecorInfo Decors[NumDecor] = {
	{"kilim", "Anadolu kilimi", 15000, 9.0f, 0.0f, 4.0f},
	{"mosaic", "Mozaik lamba", 19000, 10.0f, 1.0f, 6.0f},
	{"luckycat", "Şans kedisi", 6000, 0.0f, 8.0f, 2.0f},
	{"baglama", "Duvar bağlaması", 17000, 11.0f, 0.0f, 3.0f},
	{"iznik", "İznik tabakları", 13000, 9.0f, 1.0f, 2.0f},
	{"plants", "Saksı bitkileri", 5000, 1.0f, 3.0f, 6.0f},
	{"copper", "Bakır takımı", 11000, 8.0f, 0.0f, 3.0f},
	{"lanterns", "Kâğıt fenerler", 9000, 0.0f, 9.0f, 5.0f},
};

constexpr FCampaignInfo Campaigns[NumCampaigns] = {
	{"flyer", "El ilanı", "Mahallede tanınırlık artar", 8000, 3, 1},
	{"social", "Sosyal medya", "Özellikle gençler arasında tanınırlık artar", 15000, 5, 2},
	{"student", "Öğrenci indirimi", "Öğrencilere %15 indirim", 2000, 7, 2},
	{"rainytea", "Yağmurda çay bizden", "Yağmurlu saatlerde her siparişe bir çay", 3000, 7, 3},
	{"tasting", "Tadım günü", "Bir gün boyunca kapıda ücretsiz tadım", 12000, 1, 3},
};

constexpr FArchetypeInfo Archetypes[NumArchetypes] = {
	//  ad            model                 kadın sayı sabır titiz acı   cömert konuş fiyat  bütçe hafta saat1  saat2  içeride
	{"Ofis çalışanı", "SK_Cust_OfficeMan", false, 9, 0.42f, 0.50f, 0.45f, 0.50f, 0.35f, 0.35f, 1700, 3.2f, 12.3f, 19.2f, 0.55f},
	{"Ofis çalışanı", "SK_Cust_OfficeWoman", true, 8, 0.50f, 0.60f, 0.42f, 0.52f, 0.55f, 0.42f, 1600, 3.0f, 12.6f, 18.6f, 0.50f},
	{"Lise öğrencisi", "SK_Cust_StudentGirl", true, 8, 0.58f, 0.45f, 0.38f, 0.25f, 0.85f, 0.78f, 1050, 3.0f, 15.9f, 17.4f, 0.70f},
	{"Lise öğrencisi", "SK_Cust_StudentBoy", false, 7, 0.52f, 0.30f, 0.58f, 0.22f, 0.70f, 0.75f, 1150, 3.4f, 15.8f, 17.8f, 0.62f},
	{"Emekli nine", "SK_Cust_Grandma", true, 5, 0.86f, 0.55f, 0.18f, 0.48f, 0.80f, 0.55f, 1300, 2.2f, 11.2f, 15.0f, 0.85f},
	{"Emekli dede", "SK_Cust_Grandpa", false, 5, 0.78f, 0.45f, 0.28f, 0.50f, 0.55f, 0.50f, 1350, 2.2f, 11.5f, 16.0f, 0.82f},
	{"Sporcu", "SK_Cust_Athlete", false, 6, 0.46f, 0.55f, 0.50f, 0.40f, 0.45f, 0.45f, 1650, 3.6f, 13.5f, 19.8f, 0.30f},
	{"Gurbetçi", "SK_Cust_TouristTR", false, 5, 0.60f, 0.88f, 0.82f, 0.75f, 0.85f, 0.25f, 2300, 4.2f, 13.0f, 20.0f, 0.80f},
	{"Müzisyen", "SK_Cust_Musician", false, 5, 0.66f, 0.40f, 0.70f, 0.35f, 0.60f, 0.62f, 1300, 2.8f, 17.5f, 20.8f, 0.60f},
	{"Anne", "SK_Cust_Mother", true, 6, 0.50f, 0.62f, 0.25f, 0.50f, 0.65f, 0.52f, 1900, 2.4f, 11.8f, 17.0f, 0.45f},
};

constexpr float ToppingBase[NumToppings] = {25.0f, 6.0f, 8.0f, 12.0f, 8.0f, 18.0f}; // marul, maydanoz, limon, nar ekşisi, acı sos, turşu
} // namespace

const FIngredientInfo& Info(EIngredient V) { return Ingredients[Idx(V)]; }
const FProductInfo& Info(EProduct V) { return Products[Idx(V)]; }
const FUpgradeInfo& Info(EUpgrade V) { return Upgrades[Idx(V)]; }
const FDecorInfo& Info(EDecor V) { return Decors[Idx(V)]; }
const FCampaignInfo& Info(ECampaign V) { return Campaigns[Idx(V)]; }
const FArchetypeInfo& Info(EArchetype V) { return Archetypes[Idx(V)]; }
const FSupplierInfo& SupplierInfo(size_t I) { return Suppliers[I]; }

bool SupplierSells(size_t Supplier, EIngredient V)
{
	const FIngredientInfo& I = Info(V);
	return Supplier == 0 ? I.bInSupplier0 : Supplier == 1 ? I.bInSupplier1 : I.bInSupplier2;
}

const char* AmountNameTr(EAmount V)
{
	switch (V)
	{
	case EAmount::None: return "yok";
	case EAmount::Light: return "az";
	case EAmount::Normal: return "normal";
	default: return "bol";
	}
}

float ToppingTarget(size_t I, EAmount Amount, float Scale)
{
	constexpr float Mul[4] = {0.0f, 0.5f, 1.0f, 1.7f};
	return ToppingBase[I] * Mul[Idx(Amount)] * Scale;
}
} // namespace Kofte
