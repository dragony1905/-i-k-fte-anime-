#pragma once
// KofteCore: Unreal'a bağımlı olmayan oyun çekirdeği. UE5 modülü olarak da, tek başına (testler, WASM) da derlenir.
#ifdef __UNREAL__
#include "CoreTypes.h" // DLLEXPORT / DLLIMPORT tanımları (editörde modüller ayrı kitaplıktır)
#endif
#ifndef KOFTECORE_API
#define KOFTECORE_API
#endif

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

namespace Kofte
{
using FYen = int64_t; // para birimi: Japon yeni (küsurat yok)

constexpr float Pi = 3.14159265358979f;

template <class T> constexpr T Clamp(T V, T Lo, T Hi) { return V < Lo ? Lo : (V > Hi ? Hi : V); }
constexpr float Clamp01(float V) { return Clamp(V, 0.0f, 1.0f); }
constexpr float Lerp(float A, float B, float T) { return A + (B - A) * T; }
inline float SmoothStep(float A, float B, float X)
{
	const float T = Clamp01((X - A) / (B - A));
	return T * T * (3.0f - 2.0f * T);
}

struct FVec2
{
	float X = 0.0f, Y = 0.0f;
	FVec2() = default;
	constexpr FVec2(float InX, float InY) : X(InX), Y(InY) {}
	FVec2 operator+(FVec2 O) const { return {X + O.X, Y + O.Y}; }
	FVec2 operator-(FVec2 O) const { return {X - O.X, Y - O.Y}; }
	FVec2 operator*(float S) const { return {X * S, Y * S}; }
	float Len() const { return std::sqrt(X * X + Y * Y); }
};
struct FVec3
{
	float X = 0.0f, Y = 0.0f, Z = 0.0f;
	FVec3() = default;
	constexpr FVec3(float InX, float InY, float InZ) : X(InX), Y(InY), Z(InZ) {}
	FVec3 operator+(FVec3 O) const { return {X + O.X, Y + O.Y, Z + O.Z}; }
	FVec3 operator-(FVec3 O) const { return {X - O.X, Y - O.Y, Z - O.Z}; }
	FVec3 operator*(float S) const { return {X * S, Y * S, Z * S}; }
	float Len() const { return std::sqrt(X * X + Y * Y + Z * Z); }
};
inline FVec3 Cross(FVec3 A, FVec3 B) { return {A.Y * B.Z - A.Z * B.Y, A.Z * B.X - A.X * B.Z, A.X * B.Y - A.Y * B.X}; }

// Dizilerde enum'u güvenle indeks yapmak için
template <class E> constexpr size_t Idx(E V) { return static_cast<size_t>(V); }

enum class EIngredient : uint8_t
{
	Lavash, CigKofte, Lettuce, Parsley, Lemon, Pomegranate, HotSauce, Pickle, // dürüme/tabağa girenler
	Ayran, Salgam, Gazoz, Water, Tea,                                          // içecekler
	Paper, TakeawayBag, KofteMix,                                              // ambalaj ve yoğurma harcı
	Chips, Gummies, SushiBox,                                                  // hazır gelenler (kayıt sürümü 2)
	Count
};
constexpr size_t NumIngredients = Idx(EIngredient::Count);
constexpr size_t NumFillings = 7;  // CigKofte..Pickle: lavaşın üstüne konanlar
constexpr size_t NumToppings = 6;  // Lettuce..Pickle: müşterinin miktarını seçtiği garnitür/soslar
constexpr EIngredient ToppingAt(size_t I) { return static_cast<EIngredient>(Idx(EIngredient::Lettuce) + I); }
constexpr EIngredient FillingAt(size_t I) { return static_cast<EIngredient>(Idx(EIngredient::CigKofte) + I); }

enum class EProduct : uint8_t { Durum, DurumMega, Portion, Ayran, Salgam, Gazoz, Water, Tea, ChipsPlate, Gummies, Sushi, Count };
constexpr size_t NumProducts = Idx(EProduct::Count);
enum class EItemKind : uint8_t { Wrap, Plate, Drink }; // Drink: dolaptan hazır alınan her şey (içecek, jelibon, suşi)
enum class EAmount : uint8_t { None, Light, Normal, Extra };
enum class EPackaging : uint8_t { None, Paper, Plate, Takeaway };

// Oyundan arayüze/Unreal'a giden bildirimler
enum class EEvent : uint8_t
{
	DayStarted, ShopOpened, ShopClosing, ShopClosed, DayEnded,
	CustomerEntered, CustomerReadyToOrder, OrderTaken, ItemRejected, ItemDelivered, OrderCompleted,
	CustomerSeated, CustomerReadyToPay, Paid, CustomerLeftHappy, CustomerLeftAngry, ReviewPosted, NewRegular,
	DeliveryArrived, DeliveryLate, StockLow, StockSpoiled,
	WeatherChanged, LampsOn, LampsOff, TrainArriving,
	QuestCompleted, LevelUp, RivalCampaign, StaffJoined, StaffQuit, BranchOpened, CashNegative,
	BondGrew, FavorTaken, FavorReady, FavorDone, FavorLost,
	Count
};
struct FEvent
{
	EEvent Type = EEvent::DayStarted;
	int32_t A = 0;      // çoğunlukla ziyaret/kişi/ürün kimliği
	int32_t B = 0;
	FYen Yen = 0;
	std::string Text;   // ekranda gösterilecek hazır metin (UTF-8, Türkçe)
};
} // namespace Kofte
