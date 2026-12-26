#include "Kofte/Clock.h"
#include <cstdio>

namespace Kofte
{
namespace
{
constexpr int32_t MonthDays[12] = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};
constexpr int32_t FirstDayOfYear = 91; // 1 Nisan

void MonthAndDay(int32_t Doy, int32_t& Month, int32_t& Day)
{
	Month = 1;
	Day = Doy;
	while (Day > MonthDays[Month - 1]) { Day -= MonthDays[Month - 1]; ++Month; }
}
} // namespace

int32_t FGameClock::DayOfYear() const { return (FirstDayOfYear - 1 + Day - 1) % 365 + 1; }
int32_t FGameClock::Month() const { int32_t M, D; MonthAndDay(DayOfYear(), M, D); return M; }
int32_t FGameClock::DayOfMonth() const { int32_t M, D; MonthAndDay(DayOfYear(), M, D); return D; }

FSunState FGameClock::Sun() const
{
	// Tokyo çevresi: 35.7° K; güneş öğlesi yaklaşık 11:41.
	constexpr float Lat = 35.7f * Pi / 180.0f;
	const float Decl = 23.44f * Pi / 180.0f * std::sin(2.0f * Pi * static_cast<float>(284 + DayOfYear()) / 365.0f);
	const float H = (Hour() - 11.68f) * 15.0f * Pi / 180.0f;
	const float SinAlt = std::sin(Lat) * std::sin(Decl) + std::cos(Lat) * std::cos(Decl) * std::cos(H);
	const float Alt = std::asin(Clamp(SinAlt, -1.0f, 1.0f));
	// güneyden batıya ölçülen açı -> kuzeyden saat yönünde
	const float Az = std::atan2(std::sin(H), std::cos(H) * std::sin(Lat) - std::tan(Decl) * std::cos(Lat));
	FSunState S;
	S.AltitudeDeg = Alt * 180.0f / Pi;
	S.AzimuthDeg = std::fmod(Az * 180.0f / Pi + 180.0f + 360.0f, 360.0f);
	S.Daylight = SmoothStep(-6.0f, 8.0f, S.AltitudeDeg);
	S.Golden = SmoothStep(-4.0f, 1.0f, S.AltitudeDeg) * (1.0f - SmoothStep(6.0f, 22.0f, S.AltitudeDeg));
	const float High = SmoothStep(0.0f, 30.0f, S.AltitudeDeg);
	S.R = 1.0f;
	S.G = Lerp(0.42f, 0.93f, High);
	S.B = Lerp(0.16f, 0.82f, High);
	return S;
}

std::string FGameClock::TimeText() const
{
	const int32_t M = static_cast<int32_t>(Minute) % 1440;
	char Buf[16];
	std::snprintf(Buf, sizeof(Buf), "%02d:%02d", static_cast<int>(M / 60), static_cast<int>(M % 60));
	return Buf;
}

std::string FGameClock::DateText() const
{
	static const char* const Months[12] = {"Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"};
	static const char* const Days[7] = {"Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"};
	return std::to_string(DayOfMonth()) + " " + Months[Month() - 1] + ", " + Days[Weekday()];
}
} // namespace Kofte
