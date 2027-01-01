#pragma once
#include "Kofte/Types.h"

// Oyuncunun sürdüğü araçlar. Kural burada, çarpışma taraması Unreal'da: taranan engelin yüzey yönü Bump ile bildirilir.
namespace Kofte
{
enum class ERide : uint8_t { Car, Bike, Count };
struct FRideInfo
{
	const char* NameTr;
	const char* Body;      // gövde modeli; tekerlekleri ayrı
	const char* Wheel;
	float Length, Width, Height, WheelBase, Track, WheelR;
	float Top, Back;       // en yüksek ileri ve geri hız, m/sn
	float Push, Brake, Roll; // ivme, fren, boşta yavaşlama, m/sn²
	float Steer;           // dururken en büyük direksiyon açısı, radyan
	float Grip;            // virajda en büyük yanal ivme, m/sn²
	FVec3 Seat;            // sürücünün kalçası (gövde uzayı; önü +X, solu +Y, m)
};
KOFTECORE_API const FRideInfo& Info(ERide R);
constexpr int32_t RideGears = 5;

// Sürücü yeri: kalça, direksiyonun ortası, yarıçapı ve eğimi (gövde uzayı; önü +X, solu +Y, m). Model ölçüleri: Content/Data/vehicles.json
struct FCabin { FVec3 Seat, Wheel; float Radius, Tilt; };
// Direksiyonun dönüşü A (sola +, radyan) iken bileğin yeri. bLeft: sol el. El simidi bir yere kadar izler, sonra kayar
KOFTECORE_API FVec3 WheelHand(const FCabin& C, bool bLeft, float A);
constexpr float WheelRatio = 6.0f; // ön teker 1 derece dönerken direksiyon

struct KOFTECORE_API FDrive
{
	ERide Kind = ERide::Car;
	FVec2 Pos;                  // iki dingilin ortası
	float Yaw = 0.0f;           // radyan, gidiş yönü (+X'ten saat yönünün tersine; plan)
	float Speed = 0.0f;         // ileri +, geri -
	float Steer = 0.0f;         // ön tekerin açısı; sola +
	float Spin = 0.0f;          // tekerin dönüşü, radyan
	float Pedal = 0.0f;         // bisiklet: krank açısı; yalnızca pedal çevrilirken artar
	float Lean = 0.0f;          // bisikletin yatışı ya da otomobil gövdesinin yana yatması, radyan; sola +
	float Dive = 0.0f;          // frende öne eğilme, radyan
	double Travelled = 0.0;     // m
	bool bBraking = false, bPedalling = false;
	int32_t Gear = 1;           // otomobil: -1 geri, 1..RideGears; kendi değişir
	float Rev = 0.0f;           // motorun devri, 0 rölanti .. 1 kırmızı çizgi
	float Shift = 0.0f;         // vites değişirken gücün kesildiği süre, sn
	float Slip = 0.0f;          // el freninde kuyruğun savrulması, radyan; sola +
	float Dent = 0.0f;          // hasar 0..1: çarpınca artar, en yüksek hızı düşürür
	float Cap() const { return 1.0f - 0.35f * Dent; }

	// Gas -1..1: ileri basınca hızlanır; geri basınca önce durur, durunca geri gider. Turn -1..1: sağa +
	void Step(float Dt, float Gas, float Turn, bool bHandbrake, float Surface = 1.0f); // Surface: 1 asfalt, 0,55 çim ve kum
	// N: engelin dışına bakan birim yön. Duvara doğru hız kesilir, gövde duvar boyunca kayar. Dönüş: çarpma hızı, m/sn
	float Bump(FVec2 N);
	FVec2 Heading() const { return {std::cos(Yaw), std::sin(Yaw)}; }
	bool IsStill() const { return std::abs(Speed) < 0.15f; }
};
} // namespace Kofte
