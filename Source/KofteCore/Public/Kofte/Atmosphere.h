#pragma once
#include "Kofte/Types.h"
#include <array>

namespace Kofte
{
struct FAirColor { float R = 0, G = 0, B = 0; };

// Gökyüzünün rengi güneşin yüksekliğinden: tek saçılma (Rayleigh: hava, Mie: pus, ozon soğurması), küresel dünya.
// Bakış yüksekliğine göre dört örnek saklanır; gölgelendirici aradakileri doldurur ve güneşe göre faz çarpanlarını uygular.
//   ışıma(yön) = Air[h] * 3/16π (1 + cos²) + Haze[h] * HenyeyGreenstein(cos)      cos: yön ile güneş arasındaki açı
struct KOFTECORE_API FAtmosphere
{
	static constexpr std::array<float, 4> Heights{0.7f, 8.0f, 28.0f, 90.0f}; // derece
	static constexpr float HazeG = 0.76f;
	std::array<FAirColor, 4> Air, Haze;
	FAirColor Sun; // havadan geçip yere ulaşan güneş ışığının rengi (0..1)

	// Pus: 1 açık hava, 4 nemli ve kapalı
	static FAtmosphere At(float SunAltitudeDeg, float Pus = 1.0f);
	// Güneş yönüyle Cos açısı yapan, Height sırasındaki yükseklikte gökyüzü ışıması
	FAirColor Radiance(size_t Height, float Cos) const;
};
} // namespace Kofte
