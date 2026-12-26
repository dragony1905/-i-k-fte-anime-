#pragma once
#include "Kofte/Wrap.h"

namespace Kofte
{
struct FPersonality
{
	float Patience = 0.5f, Pickiness = 0.5f, Spice = 0.5f, Generosity = 0.5f, Chatty = 0.5f, PriceSense = 0.5f;
	template <class Ar> void Serialize(Ar& A) { A & Patience & Pickiness & Spice & Generosity & Chatty & PriceSense; }
};

struct FOrderLine
{
	EProduct Product = EProduct::Durum;
	std::array<EAmount, NumToppings> Toppings{}; // marul, maydanoz, limon, nar ekşisi, acı sos, turşu
	EPackaging Packaging = EPackaging::Paper;
	bool bDelivered = false;
	template <class Ar> void Serialize(Ar& A) { A & Product & Toppings & Packaging & bDelivered; }
};
struct FOrder
{
	std::vector<FOrderLine> Lines;
	FYen Total = 0;
	bool AllDelivered() const { for (const FOrderLine& L : Lines) if (!L.bDelivered) return false; return !Lines.empty(); }
	template <class Ar> void Serialize(Ar& A) { A & Lines & Total; }
};

// Memnuniyetin nedenleri: yorum metni ve arayüzdeki ipuçları bunlardan üretilir.
enum class EReason : uint8_t
{
	// olumlu
	GreatWrap, Fresh, ExactOrder, Fast, Cozy, FairPrice, Generous,
	// olumsuz
	MissingTopping, UnwantedTopping, LittleKofte, WrongAmount, Loose, Leaking, Stale, Slow, Expensive, Dirty, TooSpicy, WrongItem, Ignored,
	Count
};
constexpr size_t NumReasons = Idx(EReason::Count);
constexpr bool IsPositive(EReason R) { return Idx(R) <= Idx(EReason::Generous); }
using FReasons = std::array<float, NumReasons>;

struct FItemScore
{
	bool bWrongItem = false;
	float Accuracy = 0.0f, Craft = 0.0f, Taste = 0.0f, Total = 0.0f;
	FReasons Reasons{};
};

KOFTECORE_API bool ItemMatches(const FOrderLine& Line, const FPreparedItem& Item);
KOFTECORE_API FItemScore ScoreItem(const FOrderLine& Line, const FPreparedItem& Item, const FPersonality& P);
KOFTECORE_API std::string DescribeLine(const FOrderLine& Line);
KOFTECORE_API const char* ReasonTr(EReason R);
} // namespace Kofte
