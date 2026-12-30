#pragma once
#include "Kofte/Types.h"

namespace Kofte
{
enum class EDayPhase : uint8_t { Morning, Open, Closing, Night };

// Güneşin ve gökyüzünün o andaki durumu; gündüz-gece görselleri yalnızca bunu okur.
struct FSunState
{
	float AltitudeDeg = 0.0f;  // ufkun üstü pozitif
	float AzimuthDeg = 0.0f;   // 0 kuzey, 90 doğu, 180 güney
	float Daylight = 0.0f;     // 0 gece, 1 tam gündüz
	float Golden = 0.0f;       // 1: güneş ufka yakın, sıcak renk
	float R = 1.0f, G = 1.0f, B = 1.0f; // güneş rengi (doğrusal)
};

struct KOFTECORE_API FGameClock
{
	int32_t Day = 1;          // 1. gün = 1 Nisan (kiraz çiçeği zamanı)
	double Minute = 6 * 60;   // gün içi dakika
	static constexpr float NormalPace = 0.5f; // 1 gerçek saniye = 0,5 oyun dakikası: bir oyun saati 2 gerçek dakika, 14 saatlik mesai 28 dakika
	float MinutesPerSecond = NormalPace;      // gün uzunluğu ayarı bunu değiştirir
	float Scale = 1.0f;                       // o anki akış: 1 normal, 0 saat durur (tezgâh başında). Kaydedilmez

	float Rate() const { return MinutesPerSecond * Scale; } // oyun dakikası / gerçek saniye
	void Advance(float RealSeconds) { Minute += static_cast<double>(RealSeconds) * Rate(); }
	int32_t DayOfYear() const;   // 1..365
	int32_t Month() const;       // 1..12
	int32_t DayOfMonth() const;
	int32_t Weekday() const { return (Day - 1 + 2) % 7; } // 0 pazartesi; 1. gün çarşamba (1 Nisan 2026)
	bool IsWeekend() const { return Weekday() >= 5; }
	float Hour() const { return static_cast<float>(Minute / 60.0); }
	FSunState Sun() const;
	bool LampsOn() const { return Sun().AltitudeDeg < 3.0f; }
	std::string TimeText() const; // "14:05"
	std::string DateText() const; // "3 Nisan, Cuma"
	template <class Ar> void Serialize(Ar& A) { A & Day & Minute & MinutesPerSecond; }
};
} // namespace Kofte
