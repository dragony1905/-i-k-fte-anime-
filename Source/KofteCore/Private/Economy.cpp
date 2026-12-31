#include "Kofte/Economy.h"

namespace Kofte
{
const char* LedgerNameTr(ELedger L)
{
	switch (L)
	{
	case ELedger::Sales: return "Satış";
	case ELedger::Tips: return "Bahşiş";
	case ELedger::BranchIncome: return "Şube geliri";
	case ELedger::QuestReward: return "Görev ödülü";
	case ELedger::Personal: return "Çarşı ve hediye";
	case ELedger::Play: return "Mahzen oyunları";
	case ELedger::Supplies: return "Malzeme alımı";
	case ELedger::Rent: return "Kira";
	case ELedger::Electricity: return "Elektrik";
	case ELedger::Water: return "Su";
	case ELedger::Wages: return "Maaşlar";
	case ELedger::Marketing: return "Kampanya";
	case ELedger::Investment: return "Yatırım";
	case ELedger::Refund: return "İade";
	case ELedger::UsedGoods: return "Kullanılan malzeme";
	case ELedger::Waste: return "Çöpe giden";
	default: return "";
	}
}

const char* RivalNameTr(int32_t Kind)
{
	static const char* const N[3] = {"Komorebi Ramen", "İzakaya Hotarubi", "Fırın Komugi"};
	return N[Clamp(Kind, 0, 2)];
}
const char* RivalNodeId(int32_t Kind)
{
	static const char* const N[3] = {"kapi_ramen", "kapi_izakaya", "kapi_firin"};
	return N[Clamp(Kind, 0, 2)];
}
float RivalOpenFactor(int32_t Kind, float H)
{
	switch (Kind)
	{
	case 0: return H > 11.0f && H < 22.0f ? 1.0f : 0.0f;
	case 1: return SmoothStep(16.5f, 18.5f, H) * (H < 24.0f ? 1.0f : 0.0f);
	default: return H > 7.0f && H < 18.0f ? 1.0f - 0.45f * SmoothStep(13.0f, 17.0f, H) : 0.0f;
	}
}

namespace Market
{
float AcceptChance(FYen Price, FYen Fair, float PriceSense, float ReputationNorm, float AmbianceNorm)
{
	const float Perceived = static_cast<float>(Fair) * (0.84f + 0.32f * ReputationNorm + 0.10f * AmbianceNorm);
	const float Ratio = static_cast<float>(Price) / std::max(1.0f, Perceived);
	const float K = Lerp(5.0f, 13.0f, PriceSense);
	return 1.0f / (1.0f + std::exp(K * (Ratio - 1.16f)));
}

float ValueFeeling(FYen Price, FYen Fair, float ReputationNorm)
{
	const float Ratio = static_cast<float>(Price) / (static_cast<float>(Fair) * (0.90f + 0.20f * ReputationNorm));
	return Clamp01(1.0f - (Ratio - 0.75f) / 0.90f); // %75'i: 1, tam fiyat: ~0.72, 1.65 katı: 0
}

FYen Electricity(const std::array<int32_t, NumUpgrades>& Upgrades, float OpenHours, float TemperatureC)
{
	float Kwh = 9.0f + 0.9f * OpenHours; // temel dolap, aydınlatma, ocak
	for (size_t I = 0; I < NumUpgrades; ++I)
	{
		const FUpgradeInfo& U = Info(static_cast<EUpgrade>(I));
		float K = U.KwhPerDay * static_cast<float>(Upgrades[I]);
		if (static_cast<EUpgrade>(I) == EUpgrade::AirCon) K *= 0.4f + 0.08f * std::fabs(TemperatureC - 21.0f); // sıcakta ve soğukta çok çalışır
		Kwh += K;
	}
	return static_cast<FYen>(std::llround(Kwh * 31.0f));
}

FYen WaterBill(int32_t Served, bool bDishwasher)
{
	return 180 + static_cast<FYen>(std::llround(static_cast<float>(Served) * (bDishwasher ? 5.0f : 9.0f)));
}

namespace
{
using FLines = std::vector<const char*>;
const FLines& Praise(EReason R)
{
	static const FLines Wrap = {"Lavaş sımsıkı, tek damla akmadı.", "Bu sarımı yapan usta gerçekten işini biliyor.", "Son lokmaya kadar dağılmayan dürüm."};
	static const FLines Fresh = {"Yeşillikler çıtır çıtır, her şey taptaze.", "Malzemenin tazeliği ilk ısırıkta belli.", "Marul sanki yeni koparılmış."};
	static const FLines Exact = {"Tam söylediğim gibi hazırladılar.", "Acısı da ekşisi de tam kararında.", "Siparişim eksiksiz geldi."};
	static const FLines Fast = {"Göz açıp kapayana kadar hazırdı.", "Öğle arasında bile hızlılar.", "Hiç bekletmediler."};
	static const FLines Cozy = {"İçerisi sıcacık, insan kalkmak istemiyor.", "Kilimler ve lambalar çok hoş.", "Mahallenin en huzurlu köşesi."};
	static const FLines Price = {"Bu lezzete bu fiyat çok iyi.", "Cebimi hiç yakmadı.", "Fiyatı gayet makul."};
	static const FLines Big = {"Porsiyon bol, tıka basa doydum.", "Çiğ köftede eli hiç cimri değil."};
	switch (R)
	{
	case EReason::GreatWrap: return Wrap;
	case EReason::Fresh: return Fresh;
	case EReason::ExactOrder: return Exact;
	case EReason::Fast: return Fast;
	case EReason::Cozy: return Cozy;
	case EReason::FairPrice: return Price;
	default: return Big;
	}
}
const FLines& Complaint(EReason R)
{
	static const FLines Missing = {"İstediğim malzeme eksikti.", "Söylediğim garnitürü unutmuşlar."};
	static const FLines Unwanted = {"İstemediğimi açıkça söylediğim şey içindeydi.", "Olmasın dediğim malzemeyi koymuşlar."};
	static const FLines Little = {"Çiğ köfte neredeyse yoktu.", "İçi boş bir lavaş yedim."};
	static const FLines Amount = {"Malzemelerin dengesi tutmamış.", "Biri çok, biri az; ayarı kaçmış."};
	static const FLines Loose = {"Dürüm elimde dağıldı.", "Gevşek sarılmış, yemesi zor."};
	static const FLines Leak = {"Sosu üstüme aktı.", "Peçete yetmedi, her yerinden damlıyordu."};
	static const FLines Stale = {"Yeşillikler solmuştu.", "Malzeme taze değildi."};
	static const FLines Slow = {"Beklemekten acıktığımı unuttum.", "Servis çok yavaş."};
	static const FLines Pricey = {"Lezzete göre pahalı.", "Bu fiyata iki kez düşünürüm."};
	static const FLines Dirty = {"Masalar silinmemişti.", "Dükkânın temizliğe ihtiyacı var."};
	static const FLines Spicy = {"Ağzım yandı, acısı fazlaydı!", "Acı istemedim ama alev aldım."};
	static const FLines Wrong = {"Siparişimi karıştırdılar.", "Önce yanlış ürün geldi."};
	static const FLines Ignored = {"Kasada durdum, kimse ilgilenmedi.", "Sipariş veremeden çıktım."};
	switch (R)
	{
	case EReason::MissingTopping: return Missing;
	case EReason::UnwantedTopping: return Unwanted;
	case EReason::LittleKofte: return Little;
	case EReason::WrongAmount: return Amount;
	case EReason::Loose: return Loose;
	case EReason::Leaking: return Leak;
	case EReason::Stale: return Stale;
	case EReason::Slow: return Slow;
	case EReason::Expensive: return Pricey;
	case EReason::Dirty: return Dirty;
	case EReason::TooSpicy: return Spicy;
	case EReason::WrongItem: return Wrong;
	default: return Ignored;
	}
}
} // namespace

std::string WriteReview(const FReasons& Reasons, int32_t Stars, EArchetype Who, FRng& Rng)
{
	size_t Best = NumReasons, Worst = NumReasons;
	for (size_t I = 0; I < NumReasons; ++I)
	{
		if (Reasons[I] <= 0.05f) continue;
		size_t& Slot = IsPositive(static_cast<EReason>(I)) ? Best : Worst;
		if (Slot == NumReasons || Reasons[I] > Reasons[Slot]) Slot = I;
	}
	std::string T;
	if (Stars >= 5) T = Who == EArchetype::TouristTR ? "Memleket havası! " : Rng.Chance(0.4f) ? "おいしい！ " : "";
	const std::string Good = Best < NumReasons ? Rng.Pick(Praise(static_cast<EReason>(Best))) : "";
	const std::string Bad = Worst < NumReasons ? Rng.Pick(Complaint(static_cast<EReason>(Worst))) : "";
	if (Stars >= 4) T += Good.empty() ? "Güzel bir yer, yine gelirim." : Good;
	else if (Stars == 3) T += Good.empty() ? (Bad.empty() ? "Fena değil." : Bad) : (Bad.empty() ? Good : Good + " Ama " + Bad);
	else T += Bad.empty() ? "Beklediğimi bulamadım." : Bad;
	return T;
}
} // namespace Market
} // namespace Kofte
