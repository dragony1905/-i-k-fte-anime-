#include "Kofte/Weather.h"

namespace Kofte
{
namespace
{
// Tokyo'nun aylık ortalama en düşük/en yüksek sıcaklığı (yaklaşık) ve yağış eğilimi
constexpr float LowC[12] = {1, 2, 5, 10, 15, 19, 23, 24, 21, 15, 9, 4};
constexpr float HighC[12] = {10, 11, 14, 19, 24, 26, 30, 31, 27, 22, 17, 12};
constexpr float RainBias[12] = {0.6f, 0.7f, 1.0f, 1.0f, 1.0f, 1.7f, 1.2f, 1.0f, 1.6f, 1.4f, 0.8f, 0.6f};

struct FTarget { float Cloud, Rain, Wind; };
FTarget TargetOf(EWeather W)
{
	switch (W)
	{
	case EWeather::Sunny: return {0.08f, 0.0f, 0.18f};
	case EWeather::PartlyCloudy: return {0.42f, 0.0f, 0.28f};
	case EWeather::Cloudy: return {0.88f, 0.0f, 0.34f};
	case EWeather::LightRain: return {0.94f, 0.40f, 0.38f};
	default: return {1.0f, 0.95f, 0.66f};
	}
}
float Approach(float V, float T, float Step) { return V < T ? std::min(V + Step, T) : std::max(V - Step, T); }
} // namespace

EWeather FWeather::Roll(EWeather From, FRng& Rng, int32_t Month)
{
	// Komşu durumlara geçiş: güneşten sağanağa bir anda atlanmaz.
	static constexpr float Base[5][5] = {
		{0.45f, 0.42f, 0.13f, 0.00f, 0.00f},
		{0.36f, 0.24f, 0.34f, 0.06f, 0.00f},
		{0.08f, 0.32f, 0.24f, 0.31f, 0.05f},
		{0.00f, 0.14f, 0.40f, 0.22f, 0.24f},
		{0.00f, 0.02f, 0.30f, 0.54f, 0.14f}};
	std::array<float, 5> W{};
	float Sum = 0.0f;
	for (size_t I = 0; I < 5; ++I)
	{
		W[I] = Base[Idx(From)][I] * (I >= 3 ? RainBias[Month - 1] : 1.0f);
		Sum += W[I];
	}
	float R = Rng.Unit() * Sum;
	for (size_t I = 0; I < 5; ++I) { R -= W[I]; if (R < 0.0f) return static_cast<EWeather>(I); }
	return EWeather::Cloudy;
}

float FWeather::Duration(EWeather W, FRng& Rng)
{
	return W == EWeather::HeavyRain ? Rng.Range(1.0f, 2.8f) : W == EWeather::LightRain ? Rng.Range(1.5f, 5.0f) : Rng.Range(2.5f, 8.0f);
}

void FWeather::Init(FRng& Rng, const FGameClock& Clock)
{
	State = EWeather::Sunny;
	Forecast = Roll(State, Rng, Clock.Month());
	HoursLeft = Rng.Range(9.0f, 13.0f); // ilk gün güneşli başlasın
	Update(0.0f, Rng, Clock);
}

bool FWeather::Update(float GameHours, FRng& Rng, const FGameClock& Clock)
{
	bool bChanged = false;
	HoursLeft -= GameHours;
	if (HoursLeft <= 0.0f)
	{
		bChanged = Forecast != State;
		State = Forecast;
		Forecast = Roll(State, Rng, Clock.Month());
		HoursLeft = Duration(State, Rng);
	}
	const FTarget T = TargetOf(State);
	Cloud = Approach(Cloud, T.Cloud, GameHours * 1.4f);
	Rain = Approach(Rain, T.Rain * SmoothStep(0.55f, 0.9f, Cloud), GameHours * 1.8f); // önce bulut toplanır
	Wind = Approach(Wind, T.Wind, GameHours * 0.8f);
	const FSunState Sun = Clock.Sun();
	const float Dry = 0.10f + 0.45f * Sun.Daylight * (1.0f - Cloud) + 0.15f * Wind;
	Wetness = Clamp01(Wetness + GameHours * (Rain > 0.02f ? 2.6f * Rain + 0.3f : -Dry));
	Puddle = Clamp01(Puddle + GameHours * (Rain > 0.05f ? 0.9f * Rain * Rain + 0.12f * Rain : -Dry * 0.6f));
	const size_t M = static_cast<size_t>(Clock.Month() - 1);
	const float DayCurve = 0.5f - 0.5f * std::cos((Clock.Hour() - 4.0f) / 24.0f * 2.0f * Pi); // en soğuk 04:00
	TemperatureC = Lerp(LowC[M], HighC[M], DayCurve) - 3.0f * Rain - 1.5f * Cloud * Sun.Daylight + 1.5f * (1.0f - Cloud) * Sun.Daylight;
	return bChanged;
}

float FWeather::FootTraffic() const { return (1.0f - 0.55f * Rain) * (1.0f - 0.10f * Cloud) * (TemperatureC > 32.0f || TemperatureC < 3.0f ? 0.85f : 1.0f); }
float FWeather::ColdDrinkDemand() const { return Lerp(0.45f, 1.6f, SmoothStep(6.0f, 31.0f, TemperatureC)); }

const char* FWeather::NameTr(EWeather W)
{
	switch (W)
	{
	case EWeather::Sunny: return "Güneşli";
	case EWeather::PartlyCloudy: return "Parçalı bulutlu";
	case EWeather::Cloudy: return "Bulutlu";
	case EWeather::LightRain: return "Hafif yağmur";
	default: return "Sağanak";
	}
}
} // namespace Kofte
