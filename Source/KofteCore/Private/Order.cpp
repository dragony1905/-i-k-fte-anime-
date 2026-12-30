#include "Kofte/Order.h"

namespace Kofte
{
bool ItemMatches(const FOrderLine& Line, const FPreparedItem& Item)
{
	const FProductInfo& P = Info(Line.Product);
	if (P.Kind == EItemKind::Plate) return Item.Kind == P.Kind && (Line.Product == EProduct::ChipsPlate) == (Item.Drink == EProduct::ChipsPlate); // cipsli isteyene cipsli
	return P.Kind == Item.Kind && (P.Kind != EItemKind::Drink || Item.Drink == Line.Product);
}

FItemScore ScoreItem(const FOrderLine& Line, const FPreparedItem& Item, const FPersonality& P)
{
	FItemScore S;
	const FProductInfo& Product = Info(Line.Product);
	auto Note = [&](EReason R, float V) { S.Reasons[Idx(R)] = std::max(S.Reasons[Idx(R)], V); };
	if (!ItemMatches(Line, Item))
	{
		S.bWrongItem = true;
		Note(EReason::WrongItem, 1.0f);
		return S;
	}
	S.Taste = Clamp01(0.55f * SmoothStep(0.2f, 0.9f, Item.Freshness) + 0.45f * SmoothStep(0.35f, 0.95f, Item.IngredientQuality));
	if (Item.Freshness < 0.5f) Note(EReason::Stale, 1.0f - Item.Freshness);
	else if (S.Taste > 0.85f) Note(EReason::Fresh, S.Taste);
	S.Craft = Item.Craft();
	if (Product.Kind == EItemKind::Drink)
	{
		S.Accuracy = 1.0f;
		S.Total = 0.7f + 0.3f * S.Taste;
		return S;
	}
	const float Strict = 0.6f + 0.8f * P.Pickiness;
	float Penalty = 0.0f;
	const float Ratio = Item.Grams[0] / Product.KofteGrams;
	if (Ratio < 1.0f)
	{
		const float Miss = SmoothStep(0.10f, 0.60f, 1.0f - Ratio);
		Penalty += 0.50f * Miss * (0.7f + 0.6f * P.PriceSense);
		if (Miss > 0.15f) Note(EReason::LittleKofte, Miss);
	}
	else
	{
		Penalty += 0.22f * SmoothStep(0.25f, 1.0f, Ratio - 1.0f);
		if (Ratio > 1.08f && Ratio < 1.35f) Note(EReason::Generous, 0.5f + Ratio - 1.0f);
	}
	bool bExact = Ratio > 0.92f && Ratio < 1.25f;
	for (size_t I = 0; I < NumToppings; ++I)
	{
		const float Actual = Item.Grams[I + 1];
		const float Normal = ToppingTarget(I, EAmount::Normal, Product.ToppingScale);
		const float Target = ToppingTarget(I, Line.Toppings[I], Product.ToppingScale);
		const bool bHot = ToppingAt(I) == EIngredient::HotSauce;
		if (Line.Toppings[I] == EAmount::None)
		{
			const float Extra = Clamp01((Actual - 0.06f * Normal) / (0.5f * Normal));
			if (Extra <= 0.0f) continue;
			bExact = false;
			// Acı istemeyene acı koymak en büyük hata
			Penalty += (bHot ? 0.30f + 0.20f * (1.0f - P.Spice) : 0.16f) * Extra * Strict;
			Note(bHot ? EReason::TooSpicy : EReason::UnwantedTopping, 0.4f + 0.6f * Extra);
			continue;
		}
		const float Part = Actual / Target;
		if (Part < 0.25f)
		{
			bExact = false;
			Penalty += 0.15f * Strict;
			Note(EReason::MissingTopping, 0.75f);
			continue;
		}
		const float Err = SmoothStep(0.28f, 1.05f, std::fabs(std::log(Part)));
		if (Err > 0.25f) { bExact = false; Note(bHot && Part > 1.0f ? EReason::TooSpicy : EReason::WrongAmount, 0.25f + 0.5f * Err); }
		Penalty += 0.10f * Err * Strict;
	}
	if (Line.Packaging != Item.Packaging && !(Line.Packaging == EPackaging::Plate && Item.Kind == EItemKind::Wrap)) Penalty += 0.04f;
	S.Accuracy = Clamp01(1.0f - Penalty);
	if (bExact) Note(EReason::ExactOrder, 0.8f);
	if (S.Craft > 0.84f) Note(EReason::GreatWrap, S.Craft);
	if (Item.Leak > 0.42f) Note(EReason::Leaking, Item.Leak);
	if (Item.Kind == EItemKind::Wrap && Item.Tightness < 0.45f) Note(EReason::Loose, 1.0f - Item.Tightness);
	S.Total = Clamp01(0.46f * S.Accuracy + 0.33f * S.Craft + 0.21f * S.Taste);
	// Tek bir büyük kusur ortalamada kaybolmasın
	S.Total *= Lerp(0.45f, 1.0f, SmoothStep(0.15f, 0.70f, S.Accuracy));
	return S;
}

std::string DescribeLine(const FOrderLine& Line)
{
	const FProductInfo& P = Info(Line.Product);
	std::string T = P.NameTr;
	if (P.Kind == EItemKind::Drink) return T;
	std::string With, Without;
	for (size_t I = 0; I < NumToppings; ++I)
	{
		const char* Name = Info(ToppingAt(I)).NameTr;
		if (Line.Toppings[I] == EAmount::None) Without += (Without.empty() ? "" : ", ") + std::string(Name);
		else if (Line.Toppings[I] != EAmount::Normal) With += (With.empty() ? "" : ", ") + std::string(AmountNameTr(Line.Toppings[I])) + " " + Name;
	}
	if (!With.empty()) T += " · " + With;
	if (!Without.empty()) T += " · olmasın: " + Without;
	return T;
}

const char* ReasonTr(EReason R)
{
	switch (R)
	{
	case EReason::GreatWrap: return "Usta işi sarım";
	case EReason::Fresh: return "Taptaze malzeme";
	case EReason::ExactOrder: return "Tam istediği gibi";
	case EReason::Fast: return "Hızlı servis";
	case EReason::Cozy: return "Sıcak ortam";
	case EReason::FairPrice: return "Uygun fiyat";
	case EReason::Generous: return "Bol porsiyon";
	case EReason::MissingTopping: return "Eksik malzeme";
	case EReason::UnwantedTopping: return "İstemediği malzeme kondu";
	case EReason::LittleKofte: return "Çiğ köfte az";
	case EReason::WrongAmount: return "Malzeme miktarı tutmadı";
	case EReason::Loose: return "Gevşek sarılmış";
	case EReason::Leaking: return "Sosu akıyor";
	case EReason::Stale: return "Bayat malzeme";
	case EReason::Slow: return "Çok bekledi";
	case EReason::Expensive: return "Pahalı buldu";
	case EReason::Dirty: return "Dükkân kirli";
	case EReason::TooSpicy: return "Fazla acı";
	case EReason::WrongItem: return "Yanlış ürün";
	case EReason::Ignored: return "İlgilenilmedi";
	default: return "";
	}
}
} // namespace Kofte
