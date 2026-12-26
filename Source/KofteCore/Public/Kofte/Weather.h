#pragma once
#include "Kofte/Clock.h"
#include "Kofte/Rng.h"

namespace Kofte
{
enum class EWeather : uint8_t { Sunny, PartlyCloudy, Cloudy, LightRain, HeavyRain, Count };

struct KOFTECORE_API FWeather
{
	EWeather State = EWeather::Sunny;
	EWeather Forecast = EWeather::Sunny; // bir sonraki durum: telefondaki hava uygulaması gösterir
	float HoursLeft = 5.0f;
	// Yumuşak geçen değerler (görsel ve oynanış bunları okur)
	float Cloud = 0.1f;      // 0..1
	float Rain = 0.0f;       // 0..1 yağış şiddeti
	float Wind = 0.2f;       // 0..1
	float Wetness = 0.0f;    // zemin ıslaklığı; yağınca dolar, güneşte kurur
	float Puddle = 0.0f;     // su birikintisi
	float TemperatureC = 14.0f;

	void Init(FRng& Rng, const FGameClock& Clock);
	// GameHours: geçen oyun süresi. Durum değiştiyse true döner.
	bool Update(float GameHours, FRng& Rng, const FGameClock& Clock);
	bool IsRaining() const { return Rain > 0.08f; }
	float FootTraffic() const;       // sokaktaki kalabalık çarpanı
	float ColdDrinkDemand() const;   // sıcakta ayran/gazoz isteği
	static const char* NameTr(EWeather W);
	template <class Ar> void Serialize(Ar& A)
	{
		A & State & Forecast & HoursLeft & Cloud & Rain & Wind & Wetness & Puddle & TemperatureC;
	}

private:
	static EWeather Roll(EWeather From, FRng& Rng, int32_t Month);
	static float Duration(EWeather W, FRng& Rng);
};
} // namespace Kofte
