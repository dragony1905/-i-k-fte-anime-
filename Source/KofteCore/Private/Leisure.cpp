#include "Kofte/Leisure.h"
#include <algorithm>
#include <cmath>

namespace Kofte
{
const char* BetResultTr(EBetResult R)
{
	switch (R)
	{
	case EBetResult::Ok: return "Tamam";
	case EBetResult::TooSmall: return "Bahis 100 yenin katı olmalı";
	case EBetResult::TooBig: return "Masanın üst sınırına geldin";
	case EBetResult::DailyLimit: return "Bugünlük bu kadar: günlük sınır doldu";
	case EBetResult::NoMoney: return "Kasada bu kadar para yok";
	case EBetResult::Busy: return "Bahisler kapandı, sonucu bekle";
	case EBetResult::Empty: return "Masada fiş yok";
	default: return "Bu bahis olmaz";
	}
}

void FDailyLimit::Add(int32_t Today, FYen Stake, FYen Won)
{
	if (Today != Day) { Day = Today; Staked = Paid = 0; }
	Staked += Stake;
	Paid += Won;
}

// ================================================================= rulet
namespace Roulette
{
int32_t NumberAt(int32_t Pocket)
{
	static constexpr std::array<uint8_t, 37> Order = {0, 32, 15, 19, 4, 21, 2, 25, 17, 34, 6, 27, 13, 36, 11, 30, 8, 23, 10, 5, 24, 16, 33, 1, 20, 14, 31, 9, 22, 18, 29, 7, 28, 12, 35, 3, 26};
	return Order[static_cast<size_t>(((Pocket % Pockets) + Pockets) % Pockets)];
}
int32_t PocketOf(int32_t Number)
{
	for (int32_t I = 0; I < Pockets; ++I) if (NumberAt(I) == Number) return I;
	return 0;
}
EPocket ColorOf(int32_t N)
{
	if (N <= 0 || N >= Pockets) return EPocket::Green;
	constexpr uint64_t Reds = 1ull << 1 | 1ull << 3 | 1ull << 5 | 1ull << 7 | 1ull << 9 | 1ull << 12 | 1ull << 14 | 1ull << 16 | 1ull << 18 | 1ull << 19 | 1ull << 21 | 1ull << 23 | 1ull << 25 | 1ull << 27 | 1ull << 30 | 1ull << 32 | 1ull << 34 | 1ull << 36;
	return (Reds >> N) & 1u ? EPocket::Red : EPocket::Black;
}
bool IsValid(ERouletteBet K, int32_t Pick)
{
	switch (K)
	{
	case ERouletteBet::Number: return Pick >= 0 && Pick < Pockets;
	case ERouletteBet::Dozen:
	case ERouletteBet::Column: return Pick >= 0 && Pick < 3;
	default: return K < ERouletteBet::Count && Pick == 0;
	}
}
bool Wins(ERouletteBet K, int32_t Pick, int32_t N)
{
	if (K == ERouletteBet::Number) return N == Pick;
	if (N < 1 || N >= Pockets) return false; // sıfır: dış bahislerin hepsi kaybeder
	switch (K)
	{
	case ERouletteBet::Red: return ColorOf(N) == EPocket::Red;
	case ERouletteBet::Black: return ColorOf(N) == EPocket::Black;
	case ERouletteBet::Odd: return N % 2 == 1;
	case ERouletteBet::Even: return N % 2 == 0;
	case ERouletteBet::Low: return N <= 18;
	case ERouletteBet::High: return N >= 19;
	case ERouletteBet::Dozen: return (N - 1) / 12 == Pick;
	case ERouletteBet::Column: return (N - 1) % 3 == Pick;
	default: return false;
	}
}
int32_t Odds(ERouletteBet K) { return K == ERouletteBet::Number ? 35 : K == ERouletteBet::Dozen || K == ERouletteBet::Column ? 2 : 1; }
FYen Limit(ERouletteBet K) { return K == ERouletteBet::Number ? MaxNumber : MaxOutside; }
FYen Payout(const FRouletteChip& C, int32_t Number) { return Wins(C.Kind, C.Pick, Number) ? C.Yen * (Odds(C.Kind) + 1) : 0; }
} // namespace Roulette

FWheelSpin::FFrame FWheelSpin::At(float T) const
{
	FFrame F;
	T = Clamp(T, 0.0f, Rest);
	constexpr float Fast = 2.6f; // çarkın ilk hızı, rad/sn
	F.WheelSpeed = Fast * (1.0f - T / Rest);
	F.Wheel = Start + Fast * (T - T * T / (2.0f * Rest));
	if (Number < 0) { F.Radius = 1.0f; return F; }
	// Bilye çarka göre ters yönde yavaşlayarak döner ve tam gözün ortasında durur; sonra çarkla birlikte gider
	const float Left = std::max(0.0f, 1.0f - T / Land), Total = Turns * 2.0f * Pi, Pocket = static_cast<float>(Roulette::PocketOf(Number)) * Roulette::Slice;
	F.Ball = F.Wheel + Pocket + Total * std::pow(Left, 2.4f);
	F.BallSpeed = F.WheelSpeed - Total * 2.4f / Land * std::pow(Left, 1.4f);
	// Dış yolda döner, son üçte birde göbeğe iner ve gözlerin üstünde iki kez hoplar
	const float Down = Clamp01((0.34f - Left) / 0.34f);
	const float Drop = SmoothStep(0.0f, 0.45f, Down), Hop = Down > 0.45f ? (1.0f - Down) / 0.55f * 0.42f * std::fabs(std::sin((Down - 0.45f) / 0.55f * 2.0f * Pi)) : 0.0f;
	F.Radius = Clamp01(1.0f - Drop + Hop);
	return F;
}

int32_t FWheelSpin::NumberUnder(const FFrame& F)
{
	return Roulette::NumberAt(static_cast<int32_t>(std::lround((F.Ball - F.Wheel) / Roulette::Slice)));
}

FYen FRouletteTable::OnTable() const
{
	FYen S = 0;
	for (const FRouletteChip& C : Chips) S += C.Yen;
	return S;
}
FYen FRouletteTable::OnSpot(ERouletteBet K, int32_t Pick) const
{
	FYen S = 0;
	for (const FRouletteChip& C : Chips) if (C.Kind == K && C.Pick == Pick) S += C.Yen;
	return S;
}

// ================================================================= fare yarışı
namespace
{
constexpr float LsrFirst = 1.5f, LsrGap = 3.0f, LsrJitter = 0.8f, LsrWindow = 2.1f; // fırsatların ortası ve süresi: hepsi en hızlı koşudan önce biter, birbirine değmez

// sin² tümseğinin [0, X] arasındaki alanı; bütünü 1
float LsrBump(float X)
{
	X = Clamp01(X / LsrWindow);
	return X - std::sin(2.0f * Pi * X) / (2.0f * Pi);
}

// Bitiş süresi T'den küçük olma olasılığı: normal dağılımların iki terimli karışımı
double LsrBefore(const FMouseInfo& M, int32_t Form, double T)
{
	const double Mean = static_cast<double>(M.Pace) - static_cast<double>(FMouseRace::FormStep) * Form, S = static_cast<double>(M.Noise) * 1.4142135623730951;
	auto Three = [](double P, int32_t K) { const double Q = 1.0 - P; return K == 0 ? Q * Q * Q : K == 1 ? 3.0 * P * Q * Q : K == 2 ? 3.0 * P * P * Q : P * P * P; };
	double Sum = 0.0;
	for (int32_t A = 0; A < 4; ++A) for (int32_t B = 0; B < 4; ++B)
		Sum += Three(static_cast<double>(M.Trip), A) * Three(static_cast<double>(M.Burst), B) * 0.5 * std::erfc(-(T - Mean - static_cast<double>(FMouseRace::TripLoss) * A + static_cast<double>(FMouseRace::BurstGain) * B) / S);
	return Sum;
}
} // namespace

const FMouseInfo& FMouseRace::Info(size_t I)
{
	static const FMouseInfo List[Num] = {
		{"Şimşek", "Ok gibi fırlar ama heyecanlanıp ayağı dolaşır", 24.35f, 0.42f, 0.40f, 0.45f, 0.98f, 0.80f, 0.36f},
		{"Fındık", "Temposu hiç bozulmaz, nadiren tökezler", 24.75f, 0.12f, 0.24f, 0.30f, 0.74f, 0.50f, 0.32f},
		{"Mochi", "Ağır başlar, peynir kokusunu alınca uçar", 25.35f, 0.16f, 0.55f, 0.42f, 0.97f, 0.95f, 0.92f},
		{"Susam", "Meraklıdır: yolda her şeyi koklar", 24.95f, 0.36f, 0.42f, 0.50f, 0.62f, 0.62f, 0.66f},
		{"Kuro", "Ne yapacağı belli olmaz, sürprizi sever", 25.10f, 0.32f, 0.46f, 0.65f, 0.25f, 0.24f, 0.30f}};
	return List[I < Num ? I : 0];
}

FMouseRace::FMouseRace()
{
	static const FMouseRace Even = [] { FMouseRace R(0); R.SetForms({}); return R; }(); // hesap bir kez: her FGameSim kopyasında yinelenmesin
	*this = Even;
}

void FMouseRace::SetForms(const std::array<int32_t, Num>& In)
{
	for (size_t I = 0; I < Num; ++I) Form[I] = Clamp(In[I], -2, 2);
	// P(i kazanır) = toplam: i bu aralıkta varır ve ötekilerin hepsi daha sonra
	constexpr double From = 18.0, Width = 0.06;
	constexpr int32_t Bins = 240;
	std::array<double, Num> Win{}, Was{};
	double Sum = 0.0;
	for (int32_t K = 1; K <= Bins; ++K)
	{
		std::array<double, Num> Now{};
		for (size_t I = 0; I < Num; ++I) Now[I] = LsrBefore(Info(I), Form[I], From + Width * K);
		for (size_t I = 0; I < Num; ++I)
		{
			double P = Now[I] - Was[I];
			for (size_t J = 0; J < Num; ++J) if (J != I) P *= 1.0 - 0.5 * (Now[J] + Was[J]);
			Win[I] += P;
			Sum += P;
		}
		Was = Now;
	}
	for (size_t I = 0; I < Num; ++I)
	{
		Chance[I] = static_cast<float>(Win[I] / Sum);
		OddsX100[I] = Clamp(static_cast<int32_t>((1.0 - static_cast<double>(HouseShare)) * Sum / std::max(Win[I], 1.0e-9) * 20.0) * 5, 105, 5000); // 0,05'in katına aşağı yuvarlanır
	}
}

void FMouseRace::NewCard(FRng& Rng)
{
	std::array<int32_t, Num> F{};
	for (int32_t& V : F) V = Rng.Int(-2, 2);
	SetForms(F);
	Phase = ERacePhase::Betting;
	Time = 0.0f;
	Bets = {};
	Lanes = {};
}

void FMouseRace::Start(FRng& Rng)
{
	for (size_t I = 0; I < Num; ++I)
	{
		const FMouseInfo& M = Info(I);
		FLane& L = Lanes[I];
		L.Cruise = M.Pace - FormStep * static_cast<float>(Form[I]) + M.Noise * Rng.Gauss();
		L.Finish = L.Cruise;
		L.Waves = Rng.Int(3, 5);
		std::array<int32_t, Slots> Kind = {-1, -1, -1, 1, 1, 1};
		for (size_t K = Slots - 1; K > 0; --K) std::swap(Kind[K], Kind[static_cast<size_t>(Rng.Int(0, static_cast<int32_t>(K)))]);
		for (size_t K = 0; K < Slots; ++K)
		{
			L.When[K] = LsrFirst + LsrGap * static_cast<float>(K) + Rng.Range(0.0f, LsrJitter);
			L.What[K] = Rng.Chance(Kind[K] < 0 ? M.Trip : M.Burst) ? Kind[K] : 0;
			L.Finish += L.What[K] < 0 ? TripLoss : L.What[K] > 0 ? -BurstGain : 0.0f;
		}
	}
	Phase = ERacePhase::Running;
	Time = 0.0f;
	++Races;
}

float FMouseRace::ProgressAt(size_t I, float T) const
{
	const FLane& L = Lanes[I];
	if (T <= 0.0f || L.Finish <= 0.0f) return 0.0f;
	if (T >= L.Finish) return 1.0f;
	// Koşulan yol (sn cinsinden): düz tempo, küçük dalgalanma, tökezlemenin kaybı, atağın kazancı
	const float Wave = std::sin(Pi * T / L.Finish * static_cast<float>(L.Waves));
	float Way = T + 0.12f * Wave * Wave;
	for (size_t K = 0; K < Slots; ++K)
		if (L.What[K]) Way += (L.What[K] < 0 ? -TripLoss : BurstGain) * LsrBump(T - L.When[K] + LsrWindow * 0.5f);
	return Clamp(Way / L.Cruise, 0.0f, 0.9999f);
}

EMouseState FMouseRace::State(size_t I) const
{
	if (Phase == ERacePhase::Betting) return EMouseState::Ready;
	const FLane& L = Lanes[I];
	if (Time >= L.Finish) return EMouseState::Done;
	for (size_t K = 0; K < Slots; ++K)
		if (L.What[K] && std::fabs(Time - L.When[K]) < LsrWindow * 0.36f) return L.What[K] < 0 ? EMouseState::Trip : EMouseState::Burst;
	return EMouseState::Run;
}

int32_t FMouseRace::Place(size_t I) const
{
	int32_t P = 1;
	const float Mine = Progress(I);
	for (size_t J = 0; J < Num; ++J)
	{
		if (J == I) continue;
		const float His = Progress(J);
		const float Gap = His >= 1.0f && Mine >= 1.0f ? Lanes[I].Finish - Lanes[J].Finish : His - Mine; // ikisi de vardıysa önce varan
		if (Gap > 0.0f || (Gap == 0.0f && J < I)) ++P; // tam eşitlikte sıra numarası: iki fare aynı sırayı almaz
	}
	return P;
}

int32_t FMouseRace::Winner() const
{
	if (Phase == ERacePhase::Betting) return -1;
	size_t Best = 0;
	for (size_t I = 1; I < Num; ++I) if (Lanes[I].Finish < Lanes[Best].Finish) Best = I;
	return static_cast<int32_t>(Best);
}

bool FMouseRace::Step(float Dt)
{
	if (Phase != ERacePhase::Running) return false;
	Time += std::max(0.0f, Dt);
	for (const FLane& L : Lanes) if (Time < L.Finish) return false;
	Phase = ERacePhase::Finished;
	return true;
}

FYen FMouseRace::OnTable() const
{
	FYen S = 0;
	for (const FYen B : Bets) S += B;
	return S;
}

// ================================================================= sokak müzisyenleri
const FMusicianInfo& FStreetMusic::Info(size_t Who)
{
	static const FMusicianInfo List[NumMusicians] = {
		{"Haru", "gitar", "yumuşak şehir ezgileri"},
		{"Elif", "keman", "hüzünlü başlayıp neşeyle biten parçalar"},
		{"Genzo Usta", "shamisen", "elli yıllık eski türküler"},
		{"Bora ile Mina", "darbuka ve flüt", "yerinde durdurmayan düğün havası"}};
	return List[Who < NumMusicians ? Who : 0];
}

const std::vector<FGig>& FStreetMusic::Program()
{
	constexpr uint8_t Week = 0x1F, End = 0x60, All = 0x7F, OddDays = 0x15, EvenDays = 0x0A; // hafta içi, hafta sonu, her gün, pzt-çar-cum, sal-per
	static const char* const Clock = "Meydan, saat kulesinin yanı";
	static const char* const Fountain = "Meydan, çeşme başı";
	static const char* const Park = "Büyük Park, giriş yolu";
	static const char* const Station = "İstasyon önü";
	constexpr FVec2 ClockAt(100.3f, -10.4f), FountainAt(113.8f, 8.8f), ParkAt(141.2f, 5.6f), StationAt(-30.6f, 31.6f);
	static const std::vector<FGig> List = {
		{0, Station, StationAt, 0.0f, 8.0f, 10.0f, Week, true},
		{0, Fountain, FountainAt, -45.0f, 18.0f, 21.0f, All, false},
		{1, Fountain, FountainAt, -45.0f, 12.0f, 14.5f, OddDays, false},
		{1, Park, ParkAt, 0.0f, 15.5f, 18.0f, EvenDays | End, false},
		{1, Station, StationAt, 0.0f, 19.0f, 21.5f, OddDays, true},
		{2, Park, ParkAt, 0.0f, 10.0f, 12.5f, All, false},
		{2, Clock, ClockAt, 180.0f, 16.0f, 18.0f, OddDays | End, false},
		{3, Clock, ClockAt, 180.0f, 18.5f, 22.5f, 0x70, false}, // cuma, cumartesi, pazar
		{3, Station, StationAt, 0.0f, 17.0f, 18.75f, EvenDays, true}};
	return List;
}

bool FStreetMusic::IsPlaying(const FGig& G, const FGameClock& Clock, bool bRain)
{
	const float H = Clock.Hour();
	return ((G.Days >> Clock.Weekday()) & 1) && H >= G.From && H < G.To && (!bRain || G.bCovered);
}

std::vector<int32_t> FStreetMusic::Playing(const FGameClock& Clock, bool bRain)
{
	std::vector<int32_t> Out;
	const std::vector<FGig>& P = Program();
	for (size_t I = 0; I < P.size(); ++I) if (IsPlaying(P[I], Clock, bRain)) Out.push_back(static_cast<int32_t>(I));
	return Out;
}

int32_t FStreetMusic::NextGig(size_t Who, const FGameClock& Clock)
{
	const std::vector<FGig>& P = Program();
	int32_t Best = -1;
	for (size_t I = 0; I < P.size(); ++I)
		if (static_cast<size_t>(P[I].Who) == Who && ((P[I].Days >> Clock.Weekday()) & 1) && Clock.Hour() < P[I].To && (Best < 0 || P[I].From < P[static_cast<size_t>(Best)].From)) Best = static_cast<int32_t>(I);
	return Best;
}

int32_t FStreetMusic::Listeners(int32_t Gig, const FGameClock& Clock, bool bRain) const
{
	if (Gig < 0 || static_cast<size_t>(Gig) >= Program().size()) return 0;
	const FGig& G = Program()[static_cast<size_t>(Gig)];
	if (!IsPlaying(G, Clock, bRain)) return 0;
	const float H = Clock.Hour();
	// Ezgi başlayınca birer birer toplanırlar, bitmeye yakın dağılırlar
	const float Crowd = SmoothStep(G.From - 0.05f, G.From + 0.5f, H) * (1.0f - SmoothStep(G.To - 0.25f, G.To + 0.05f, H));
	const float Full = 3.0f + 5.0f * Bond[static_cast<size_t>(G.Who)] / 100.0f + (Clock.IsWeekend() ? 2.0f : 0.0f) + (H >= 17.0f ? 2.0f : 0.0f) - (bRain ? 2.0f : 0.0f) + static_cast<float>((Clock.Day * 7 + Gig * 5) % 3);
	return Clamp(static_cast<int32_t>(std::lround(Full * Crowd)), 0, MaxListeners);
}

FVec2 FStreetMusic::ListenerSpot(const FGig& G, int32_t I, float* OutYaw)
{
	// Önünde iki sıra yarım halka: 5 + 9 kişi, ortadan kenarlara dolar
	I = Clamp(I, 0, MaxListeners - 1);
	const bool bBack = I >= 5;
	const int32_t K = bBack ? I - 5 : I, Side = K % 2 ? 1 : -1;
	const float Off = static_cast<float>((K + 1) / 2 * Side) * (bBack ? 15.0f : 24.0f), Deg = G.Yaw + Off, R = bBack ? 3.3f : 2.3f;
	if (OutYaw) *OutYaw = std::fmod(Deg + 540.0f, 360.0f);
	return G.At + FVec2(std::sin(Deg * Pi / 180.0f), -std::cos(Deg * Pi / 180.0f)) * R;
}

FTipReply FStreetMusic::Tip(size_t Who, FYen Yen, FYen Cash, const FGameClock& Clock, bool bRain)
{
	FTipReply Out;
	if (Who >= NumMusicians) return Out;
	bool bHere = false;
	for (const int32_t G : Playing(Clock, bRain)) bHere = bHere || static_cast<size_t>(Program()[static_cast<size_t>(G)].Who) == Who;
	if (!bHere) { Out.Line = "Şu an çalmıyor"; return Out; }
	const size_t Kind = Yen == Tips[0] ? 0u : Yen == Tips[1] ? 1u : Yen == Tips[2] ? 2u : 3u;
	if (Kind > 2) return Out;
	if (Cash < Yen) { Out.Result = EBetResult::NoMoney; Out.Line = BetResultTr(Out.Result); return Out; }
	static const char* const Thanks[NumMusicians][3] = {
		{"Sağ ol! Sıradaki parça senin için.", "Vay, telleri yenilerim artık. Teşekkürler!", "Bu kadarını beklemiyordum... Dükkânının adını şarkıya koyacağım!"},
		{"Teşekkür ederim, dinlediğin yeter.", "Ne incesin! İstediğin parçayı söyle, çalayım.", "Elim titredi şimdi! Herkese çiğ köfteni anlatacağım."},
		{"Eyvallah evlat, sağ olasın.", "Bu ihtiyarı sevindirdin. Bir türkü daha gelsin.", "Ustam olsa sana ayağa kalkardı. Var ol!"},
		{"Sağ ol! Hadi, alkışla sen de!", "Oo, tempo yükseliyor! Teşekkürler!", "Bu akşam seninle çalıyoruz! Yaşa çiğ köfteci!"}};
	if (TipDay[Who] != Clock.Day) { TipDay[Who] = Clock.Day; TipCount[Who] = 0; }
	static constexpr float Warm[3] = {1.0f, 2.5f, 4.0f}, Word[3] = {0.05f, 0.12f, 0.20f};
	const bool bFirst = TipCount[Who] == 0;
	const float Old = Bond[Who];
	Bond[Who] = Clamp(Old + Warm[Kind] * (bFirst ? 1.0f : 0.3f / static_cast<float>(TipCount[Who])), 0.0f, 100.0f); // aynı gün yinelenen bahşişin etkisi hızla azalır
	++TipCount[Who];
	Total += Yen;
	Out.Result = EBetResult::Ok;
	Out.Line = Thanks[Who][Kind];
	Out.Yen = Yen;
	Out.Bond = Bond[Who] - Old;
	Out.Fame = bFirst ? Word[Kind] : 0.0f;
	return Out;
}

// ================================================================= masa işlemleri
EBetResult FLeisure::Check(FYen Yen, FYen Cash, int32_t Day) const
{
	if (Pending() + Yen > Limit.Left(Day)) return EBetResult::DailyLimit;
	return Pending() + Yen > Cash ? EBetResult::NoMoney : EBetResult::Ok;
}

EBetResult FLeisure::BetRoulette(ERouletteBet K, int32_t Pick, FYen Yen, FYen Cash, int32_t Day)
{
	if (Roulette.IsSpinning()) return EBetResult::Busy;
	if (!Roulette::IsValid(K, Pick)) return EBetResult::Invalid;
	if (Yen < Roulette::MinBet || Yen % Roulette::MinBet) return EBetResult::TooSmall;
	if (Yen > Roulette::MaxTable || Roulette.OnSpot(K, Pick) + Yen > Roulette::Limit(K) || Roulette.OnTable() + Yen > Roulette::MaxTable) return EBetResult::TooBig;
	const EBetResult R = Check(Yen, Cash, Day);
	if (R == EBetResult::Ok) Roulette.Chips.push_back({K, Pick, Yen});
	return R;
}

EBetResult FLeisure::UndoRoulette()
{
	if (Roulette.IsSpinning()) return EBetResult::Busy;
	if (Roulette.Chips.empty()) return EBetResult::Empty;
	Roulette.Chips.pop_back();
	return EBetResult::Ok;
}

EBetResult FLeisure::ClearRoulette()
{
	if (Roulette.IsSpinning()) return EBetResult::Busy;
	Roulette.Chips.clear();
	return EBetResult::Ok;
}

EBetResult FLeisure::RepeatRoulette(FYen Cash, int32_t Day)
{
	if (Roulette.IsSpinning()) return EBetResult::Busy;
	if (Roulette.LastChips.empty()) return EBetResult::Empty;
	const std::vector<FRouletteChip> Before = Roulette.Chips, Again = Roulette.LastChips;
	for (const FRouletteChip& C : Again)
	{
		const EBetResult R = BetRoulette(C.Kind, C.Pick, C.Yen, Cash, Day);
		if (R != EBetResult::Ok) { Roulette.Chips = Before; return R; }
	}
	return EBetResult::Ok;
}

EBetResult FLeisure::Spin(FYen Cash, int32_t Day, FRng& Rng, FYen& OutStake)
{
	OutStake = 0;
	if (Roulette.IsSpinning() || Roulette.Due > 0) return EBetResult::Busy;
	const FYen Stake = Roulette.OnTable();
	if (Stake <= 0) return EBetResult::Empty;
	// Fiş konduktan sonra kasa azalmış ya da gün değişmiş olabilir
	if (const EBetResult R = Check(0, Cash, Day); R != EBetResult::Ok) return R;
	const int32_t N = Rng.Int(0, Roulette::Pockets - 1);
	FYen Won = 0;
	for (const FRouletteChip& C : Roulette.Chips) Won += Roulette::Payout(C, N);
	const float Rested = std::fmod(Roulette.Wheel.Now().Wheel, 2.0f * Pi);
	Roulette.Wheel = FWheelSpin();
	Roulette.Wheel.Number = N;
	Roulette.Wheel.Start = Rested;
	Roulette.Wheel.Turns = Rng.Range(9.0f, 12.0f);
	Roulette.Wheel.Time = 0.0f;
	Roulette.LastChips = Roulette.Chips;
	Roulette.LastStake = OutStake = Stake;
	Roulette.LastPaid = Roulette.Due = Won;
	Limit.Add(Day, Stake, Won);
	Roulette.Chips.clear();
	return EBetResult::Ok;
}

EBetResult FLeisure::BetRace(size_t Mouse, FYen Yen, FYen Cash, int32_t Day)
{
	if (Race.Phase != ERacePhase::Betting) return EBetResult::Busy;
	if (Mouse >= FMouseRace::Num) return EBetResult::Invalid;
	if (Yen < FMouseRace::MinBet || Yen % FMouseRace::MinBet) return EBetResult::TooSmall;
	if (Yen > FMouseRace::MaxMouse || Race.Bets[Mouse] + Yen > FMouseRace::MaxMouse || Race.OnTable() + Yen > FMouseRace::MaxTable) return EBetResult::TooBig;
	const EBetResult R = Check(Yen, Cash, Day);
	if (R == EBetResult::Ok) Race.Bets[Mouse] += Yen;
	return R;
}

EBetResult FLeisure::ClearRace()
{
	if (Race.Phase != ERacePhase::Betting) return EBetResult::Busy;
	Race.Bets = {};
	return EBetResult::Ok;
}

EBetResult FLeisure::StartRace(FYen Cash, int32_t Day, FRng& Rng, FYen& OutStake)
{
	OutStake = 0;
	if (Race.Phase != ERacePhase::Betting || Race.Due > 0) return EBetResult::Busy;
	const FYen Stake = Race.OnTable();
	if (Stake > 0)
		if (const EBetResult R = Check(0, Cash, Day); R != EBetResult::Ok) return R;
	Race.Start(Rng);
	const size_t W = static_cast<size_t>(Race.Winner());
	Race.LastStake = OutStake = Stake;
	Race.LastPaid = Race.Due = Race.Payout(W, Race.Bets[W]);
	if (Stake > 0) Limit.Add(Day, Stake, Race.Due);
	return EBetResult::Ok;
}

EBetResult FLeisure::NextRace(FRng& Rng)
{
	if (Race.Phase == ERacePhase::Running || (Race.Phase == ERacePhase::Betting && Race.OnTable() > 0)) return EBetResult::Busy;
	Race.NewCard(Rng);
	return EBetResult::Ok;
}

FLeisure::FPaid FLeisure::Tick(float Dt)
{
	FPaid Out;
	const bool bWas = Roulette.IsSpinning();
	Roulette.Wheel.Time = std::min(FWheelSpin::Rest, Roulette.Wheel.Time + std::max(0.0f, Dt));
	if (!Roulette.IsSpinning())
	{
		if (bWas)
		{
			Out.bRoulette = true;
			Roulette.History.push_back(static_cast<uint8_t>(Roulette.Wheel.Number));
			if (Roulette.History.size() > 14) Roulette.History.erase(Roulette.History.begin());
		}
		Out.Yen += Roulette.Due;
		Roulette.Due = 0;
	}
	Out.bRace = Race.Step(Dt);
	if (Race.Phase != ERacePhase::Running) { Out.Yen += Race.Due; Race.Due = 0; }
	return Out;
}
} // namespace Kofte
