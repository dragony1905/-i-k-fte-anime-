#pragma once
#include "Kofte/Clock.h"
#include "Kofte/Rng.h"
#include "Kofte/Types.h"

// Gizli barın oyunları ve sokak müzisyenleri. Yalnızca oyun içi yen: gerçek para, ödeme ya da satın alma yoktur.
namespace Kofte
{
enum class EBetResult : uint8_t { Ok, TooSmall, TooBig, DailyLimit, NoMoney, Busy, Empty, Invalid };
KOFTECORE_API const char* BetResultTr(EBetResult R); // oyuncuya gösterilecek cümle

// Günlük sınır: iki oyunun toplam bahsi. Kayıp bahsi geçemeyeceği için bir günde en çok bu kadar kaybedilir
struct KOFTECORE_API FDailyLimit
{
	static constexpr FYen Max = 20000;
	int32_t Day = 0;
	FYen Staked = 0, Paid = 0;
	FYen StakedOn(int32_t Today) const { return Today == Day ? Staked : 0; }
	FYen Left(int32_t Today) const { return std::max<FYen>(0, Max - StakedOn(Today)); }
	FYen NetOn(int32_t Today) const { return Today == Day ? Paid - Staked : 0; } // günün kazancı (artı) ya da kaybı (eksi)
	void Add(int32_t Today, FYen Stake, FYen Won);
	template <class Ar> void Serialize(Ar& A) { A & Day & Staked & Paid; }
};

// ------------------------------------------------------------------ rulet (Avrupa, tek sıfır)
enum class EPocket : uint8_t { Green, Red, Black };
enum class ERouletteBet : uint8_t { Number, Red, Black, Odd, Even, Low, High, Dozen, Column, Count };
struct FRouletteChip { ERouletteBet Kind = ERouletteBet::Number; int32_t Pick = 0; FYen Yen = 0; }; // Pick: sayı 0-36; düzine ve sütun 0-2 (sütun 0: 1, 4, 7...)

namespace Roulette
{
constexpr int32_t Pockets = 37;
constexpr float Slice = 2.0f * Pi / static_cast<float>(Pockets);
constexpr FYen MinBet = 100, MaxNumber = 2000, MaxOutside = 10000, MaxTable = 10000; // yer başına ve bir turda toplam
KOFTECORE_API int32_t NumberAt(int32_t Pocket);   // çarktaki sıra (saat yönünde) -> sayı
KOFTECORE_API int32_t PocketOf(int32_t Number);
KOFTECORE_API EPocket ColorOf(int32_t Number);
KOFTECORE_API bool IsValid(ERouletteBet K, int32_t Pick);
KOFTECORE_API bool Wins(ERouletteBet K, int32_t Pick, int32_t Number);
KOFTECORE_API int32_t Odds(ERouletteBet K);       // 35, 2 ya da 1 (bire kaç)
KOFTECORE_API FYen Limit(ERouletteBet K);
KOFTECORE_API FYen Payout(const FRouletteChip& C, int32_t Number); // kazanırsa bahis + kazanç, yoksa 0
} // namespace Roulette

// Çarkın dönüşü: sonuç önceden çekilir, bilye o göze oturur. Açılar radyan, 0 tepe, saat yönü artı.
struct KOFTECORE_API FWheelSpin
{
	static constexpr float Land = 7.0f, Rest = 9.0f;  // bilye göze oturur; çark durur (sn)
	int32_t Number = -1;                              // -1: henüz hiç dönmedi
	float Start = 0.0f, Turns = 11.0f, Time = Rest;   // Turns: bilyenin çarka göre attığı tur

	struct FFrame { float Wheel = 0.0f, Ball = 0.0f, Radius = 0.0f, WheelSpeed = 0.0f, BallSpeed = 0.0f; }; // Radius: 1 dış yol, 0 göz
	FFrame At(float T) const;
	FFrame Now() const { return At(Time); }
	bool IsBallMoving() const { return Time < Land; }
	static int32_t NumberUnder(const FFrame& F);      // bilyenin üstünde olduğu göz
};

class KOFTECORE_API FRouletteTable
{
public:
	std::vector<FRouletteChip> Chips, LastChips;      // konan fişler sırayla; LastChips: "aynısını koy" için
	std::vector<uint8_t> History;                     // en yeni sonda, en fazla 14
	FWheelSpin Wheel;
	FYen Due = 0, LastStake = 0, LastPaid = 0;        // Due: çekilmiş ama kasaya geçmemiş kazanç

	FYen OnTable() const;
	FYen OnSpot(ERouletteBet K, int32_t Pick) const;
	bool IsSpinning() const { return Wheel.IsBallMoving(); }
	template <class Ar> void Serialize(Ar& A)
	{
		A & History & Due & LastStake & LastPaid;
		if (!A.IsLoading()) return;
		for (uint8_t& N : History) N = static_cast<uint8_t>(N % Roulette::Pockets);
		Chips.clear(); LastChips.clear(); Wheel = FWheelSpin(); // masadaki fişin parası alınmamıştır; dönüş yarıda kaldıysa kazancı Due'dadır
		if (!History.empty()) Wheel.Number = History.back();
	}
};

// ------------------------------------------------------------------ fare yarışı
struct FMouseInfo
{
	const char* Name; const char* TraitTr;
	float Pace;                  // tökezlemesiz, ataksız koşu (sn)
	float Trip, Burst, Noise;    // üç fırsatın her birinde tökezleme ve atak olasılığı; günden güne oynama (sn)
	float R, G, B;               // kürk rengi (sRGB)
};
enum class EMouseState : uint8_t { Ready, Run, Trip, Burst, Done };
enum class ERacePhase : uint8_t { Betting, Running, Finished };

class KOFTECORE_API FMouseRace
{
public:
	static constexpr size_t Num = 5;
	static constexpr FYen MinBet = 100, MaxMouse = 5000, MaxTable = 10000;
	static constexpr float HouseShare = 0.08f, TripLoss = 0.9f, BurstGain = 0.7f, FormStep = 0.2f;
	static const FMouseInfo& Info(size_t I);

	FMouseRace();
	void SetForms(const std::array<int32_t, Num>& In);              // -2..2; olasılıkları ve oranları hesaplar
	void NewCard(FRng& Rng);                                         // sıradaki yarış: formlar değişir, bahis açılır
	void Start(FRng& Rng);                                           // koşuyu çeker; bitiş süreleri artık bellidir
	bool Step(float Dt);                                             // son fare de varınca bir kez true
	FYen Payout(size_t Mouse, FYen Stake) const { return Stake * OddsX100[Mouse] / 100; } // bahis dahil

	float ProgressAt(size_t I, float T) const;                       // 0..1; Finish anında tam 1
	float Progress(size_t I) const { return Phase == ERacePhase::Betting ? 0.0f : ProgressAt(I, Time); }
	EMouseState State(size_t I) const;
	int32_t Place(size_t I) const;                                   // o anki sıra, 1..5
	int32_t Winner() const;                                          // en erken varan; koşu çekilmediyse -1
	float FinishTime(size_t I) const { return Lanes[I].Finish; }
	FYen OnTable() const;

	ERacePhase Phase = ERacePhase::Betting;
	float Time = 0.0f;
	std::array<int32_t, Num> Form{};
	std::array<float, Num> Chance{};                                 // gerçek kazanma olasılığı
	std::array<int32_t, Num> OddsX100{};                             // 100 yene kaç yen döner (100 = 1,00)
	std::array<FYen, Num> Bets{};
	FYen Due = 0, LastStake = 0, LastPaid = 0;
	int32_t Races = 0;

	template <class Ar> void Serialize(Ar& A)
	{
		A & Form & Due & LastStake & LastPaid & Races;
		if (!A.IsLoading()) return;
		Bets = {}; Lanes = {}; Phase = ERacePhase::Betting; Time = 0.0f;
		SetForms(std::array<int32_t, Num>(Form));
	}

private:
	explicit FMouseRace(int) {}                                      // oranları hesaplanmamış
	static constexpr size_t Slots = 6;                               // üçü tökezleme, üçü atak fırsatı
	struct FLane { float Finish = 0.0f, Cruise = 1.0f; int32_t Waves = 3; std::array<float, Slots> When{}; std::array<int32_t, Slots> What{}; }; // What: -1 tökezler, 1 atak, 0 yok
	std::array<FLane, Num> Lanes{};
};

// ------------------------------------------------------------------ sokak müzisyenleri
struct FMusicianInfo { const char* Name; const char* InstrumentTr; const char* StyleTr; };
struct FGig
{
	int32_t Who; const char* PlaceTr;
	FVec2 At; float Yaw;         // yaw 0: yüzü güneye; dinleyiciler önünde toplanır
	float From, To;              // saat
	uint8_t Days;                // bit 0 pazartesi .. bit 6 pazar
	bool bCovered;               // saçak altı: yağmurda da çalar
};
struct FTipReply
{
	EBetResult Result = EBetResult::Invalid;
	std::string Line;            // müzisyenin sözü (ya da neden olmadığı)
	FYen Yen = 0;                // kasadan düşülecek
	float Bond = 0.0f;           // dostluk artışı (0..100 üzerinden)
	float Fame = 0.0f;           // itibara eklenecek 5 yıldızlı ağırlık: günün ilk bahşişinde küçük bir pay
};

class KOFTECORE_API FStreetMusic
{
public:
	static constexpr size_t NumMusicians = 4;
	static constexpr std::array<FYen, 3> Tips = {100, 500, 1000};
	static const FMusicianInfo& Info(size_t Who);
	static const std::vector<FGig>& Program();                       // haftalık program
	static bool IsPlaying(const FGig& G, const FGameClock& Clock, bool bRain);
	static std::vector<int32_t> Playing(const FGameClock& Clock, bool bRain);
	static int32_t NextGig(size_t Who, const FGameClock& Clock);     // bugün sıradaki ya da süren; yoksa -1
	int32_t Listeners(int32_t Gig, const FGameClock& Clock, bool bRain) const; // 0..MaxListeners
	static FVec2 ListenerSpot(const FGig& G, int32_t I, float* OutYaw = nullptr);
	static constexpr int32_t MaxListeners = 14;
	FTipReply Tip(size_t Who, FYen Yen, FYen Cash, const FGameClock& Clock, bool bRain);

	std::array<float, NumMusicians> Bond{};                          // 0..100
	std::array<int32_t, NumMusicians> TipDay{}, TipCount{};          // son bahşişin günü, o günkü sayısı
	FYen Total = 0;
	template <class Ar> void Serialize(Ar& A) { A & Bond & TipDay & TipCount & Total; }
};

// ------------------------------------------------------------------ hepsi. Kasayı FGameSim tutar: burası yalnızca ne alınıp ne verileceğini söyler
struct KOFTECORE_API FLeisure
{
	FDailyLimit Limit;
	FRouletteTable Roulette;
	FMouseRace Race;
	FStreetMusic Music;

	FYen Pending() const { return Roulette.OnTable() + (Race.Phase == ERacePhase::Betting ? Race.OnTable() : 0); } // masada duran, henüz kasadan alınmamış
	FYen Free(FYen Cash, int32_t Day) const { return std::max<FYen>(0, std::min(Cash, Limit.Left(Day)) - Pending()); } // daha konabilecek

	EBetResult BetRoulette(ERouletteBet K, int32_t Pick, FYen Yen, FYen Cash, int32_t Day);
	EBetResult UndoRoulette();
	EBetResult ClearRoulette();
	EBetResult RepeatRoulette(FYen Cash, int32_t Day);               // ya hepsi ya hiçbiri
	EBetResult Spin(FYen Cash, int32_t Day, FRng& Rng, FYen& OutStake); // Ok ise OutStake hemen kasadan düşülür

	EBetResult BetRace(size_t Mouse, FYen Yen, FYen Cash, int32_t Day);
	EBetResult ClearRace();
	EBetResult StartRace(FYen Cash, int32_t Day, FRng& Rng, FYen& OutStake); // bahissiz de başlar: seyretmek serbest
	EBetResult NextRace(FRng& Rng);

	struct FPaid { FYen Yen = 0; bool bRoulette = false, bRace = false; };  // bRoulette/bRace: o oyun bu adımda sonuçlandı
	FPaid Tick(float Dt);                                            // gerçek zaman; Yen hemen kasaya eklenir. Kayıttan dönünce bekleyen kazancı da verir
	template <class Ar> void Serialize(Ar& A) { A & Limit & Roulette & Race & Music; }

private:
	EBetResult Check(FYen Yen, FYen Cash, int32_t Day) const;
};
} // namespace Kofte
