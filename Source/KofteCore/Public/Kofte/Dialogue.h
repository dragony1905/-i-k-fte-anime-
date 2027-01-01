#pragma once
#include "Kofte/Life.h"

// Sözler: her cümlenin kime ve ne zaman uyduğu Dialogue.cpp'deki çizelgede yazar. Seçim, o kişinin son duyurduklarını dışarıda bırakır.
namespace Kofte
{
enum class ESay : uint8_t { Greet, Chat, Bye };
enum class EDayMood : uint8_t { Cheerful, Calm, Tired, Grumpy, Dreamy, Count };
enum class EHobby : uint8_t { Fishing, Photo, Baseball, Garden, Manga, Cooking, Cats, Trains, Puzzle, Music, Count };

KOFTECORE_API EDayMood MoodOf(const FResident& R, int32_t Day);   // her gün değişir; aynı gün aynı kalır
KOFTECORE_API EHobby HobbyOf(const FResident& R);                 // kişiye özgü, değişmez
KOFTECORE_API const char* HobbyTr(EHobby H);
KOFTECORE_API std::string PlayerLine(ETalk What, EBond Level, uint32_t Seed, const char* GiftTr = nullptr); // oyuncunun söylediği
KOFTECORE_API int32_t NumLines(ESay Kind);
KOFTECORE_API int32_t NumSideTalks();
KOFTECORE_API std::string SideTalk(const FResident& A, const FResident& B, int32_t Scene, bool bSecond, bool bRain, int32_t Beat); // iki komşunun aralarındaki söz; Beat 0, 1, ...
} // namespace Kofte
