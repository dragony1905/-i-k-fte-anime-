#pragma once
#include "Kofte/Clock.h"
#include "Kofte/Order.h"

namespace Kofte
{
struct FNavNode { const char* Id; FVec2 At; const char* Kind; };

// Mahallenin yürüme ağı (neighborhood_plan.json'dan derlenir)
class KOFTECORE_API FNavGraph
{
public:
	static const FNavGraph& Get();
	int32_t Num() const { return static_cast<int32_t>(Nodes.size()); }
	const FNavNode& Node(int32_t I) const { return Nodes[static_cast<size_t>(I)]; }
	int32_t Find(const char* Id) const;                    // yoksa -1
	int32_t Nearest(FVec2 P) const;
	std::vector<int32_t> OfKind(const char* Kind) const;
	std::vector<int32_t> Path(int32_t From, int32_t To) const; // A*; iki uç dahil
	float Length(const std::vector<int32_t>& P) const;
	bool IsCrossing(int32_t A, int32_t B) const;           // yaya geçidi mi
	std::vector<int32_t> Next(int32_t I) const;            // doğrudan bağlı düğümler

private:
	FNavGraph();
	struct FLink { int32_t To; float Cost; bool bCross; };
	std::vector<FNavNode> Nodes;
	std::vector<std::vector<FLink>> Links;
};

// Bir yol boyunca yürüyen gövde (hem sokakta hem dükkân içinde kullanılır)
struct KOFTECORE_API FWalker
{
	FVec2 Pos;
	float Yaw = 0.0f;       // derece; 0 = -Y (güney), saat yönünün tersine artar
	float Speed = 1.3f;     // m/sn
	std::vector<FVec2> Path;
	int32_t At = 0;
	bool IsMoving() const { return At < static_cast<int32_t>(Path.size()); }
	void Go(std::vector<FVec2> InPath) { Path = std::move(InPath); At = 0; }
	void Stop() { Path.clear(); At = 0; }
	FVec2 Goal() const { return Path.empty() ? Pos : Path.back(); }
	bool Step(float Dt);    // hedefe bu adımda vardıysa true
	void Face(FVec2 Target, float Dt);
	template <class Ar> void Serialize(Ar& A) { A & Pos & Yaw & Speed & Path & At; }
};

enum class EActivity : uint8_t { Home, Work, Market, Laundry, Flower, Bakery, Park, Play, Shrine, Vending, Stroll, EatOut, Mosque, Errand, Count }; // yenileri sona eklenir: kayıtlar sayıyı saklar
enum class EAgentState : uint8_t { Hidden, Walking, Standing, Sitting, Chatting, InShop };

struct FPlanItem
{
	float Minute = 0.0f;
	int32_t Node = 0;
	EActivity What = EActivity::Home;
	float Stay = 0.0f; // dakika
	template <class Ar> void Serialize(Ar& A) { A & Minute & Node & What & Stay; }
};

// Mahalle sakini: hem sokaktaki NPC hem (karar verirse) müşteri. Dükkânla ilişkisi kalıcıdır.
struct FResident
{
	int32_t Id = 0;
	std::string Name;
	EArchetype Type = EArchetype::OfficeMan;
	FPersonality P;
	int32_t Home = 0, WorkNode = -1;
	std::array<EAmount, NumToppings> Taste{};
	EProduct Favorite = EProduct::Durum, FavoriteDrink = EProduct::Ayran;
	float DrinkLove = 0.6f;
	std::vector<int32_t> Friends;
	// dükkânla ilişki
	float Awareness = 0.0f;   // dükkânı ne kadar tanıyor
	float Affinity = 50.0f;   // deneyimlerinin özeti, 0..100
	int32_t Visits = 0, LastVisitDay = 0;
	bool bRegular = false;
	FYen Spent = 0;
	// sokak
	EAgentState State = EAgentState::Hidden;
	EActivity Doing = EActivity::Home;
	FWalker Body;
	int32_t AtNode = 0, GoalNode = 0;
	float Lane = 0.0f;        // kaldırımda yan kayma: insanlar üst üste yürümez
	float Timer = 0.0f;       // sn (gerçek)
	float ChatCooldown = 0.0f;
	int32_t Partner = -1;
	int32_t Scene = -1;       // komşusuyla konuştuğu konu (Dialogue.cpp) ve ne kadardır konuştuğu; kaydedilmez
	float SceneAge = 0.0f;
	bool bSecond = false;
	FVec2 TalkTo;             // Partner yokken (oyuncuyla sohbet) dönülen yer; kaydedilmez
	bool bGoingToPlayer = false;
	bool bWaiting = false;    // kaldırımda yeşil bekliyor (yürüme canlandırması durmalı); kaydedilmez
	int32_t GroupId = 0;
	std::vector<FPlanItem> Plan;
	int32_t PlanPos = 0;

	template <class Ar> void Serialize(Ar& A)
	{
		A & Id & Name & Type & P & Home & WorkNode & Taste & Favorite & FavoriteDrink & DrinkLove & Friends;
		A & Awareness & Affinity & Visits & LastVisitDay & bRegular & Spent;
		A & State & Doing & Body & AtNode & GoalNode & Lane & Timer & ChatCooldown & Partner & bGoingToPlayer & GroupId & Plan & PlanPos;
	}
};

enum class ECatState : uint8_t { Sit, Walk, Sleep, Groom };
struct FCat
{
	FWalker Body;
	ECatState State = ECatState::Sit;
	int32_t Coat = 0, AtNode = 0;
	float Timer = 5.0f;
	template <class Ar> void Serialize(Ar& A) { A & Body & State & Coat & AtNode & Timer; }
};

struct FBenchSeat { const char* Node; FVec2 At; float Yaw; };

// Trenin durduğu iki istasyon. İkisinde de peron hattın güneyindedir; sahil hattın son durağıdır, tren geldiği yöne döner.
struct FRailStop
{
	const char* NameTr;
	FVec2 Stand;               // inilen yer (peron)
	float TrackY, StopX;       // hattın ekseni ve trenin orta noktasının durduğu yer
	float In, Out;             // trenin göründüğü ve gözden kaybolduğu x
	float RailZ;               // ray üstünün dünyadaki yüksekliği (m)
	float Offset;              // tarife: her 20 dakikada bir, bu kadar kaydırılır
};
constexpr int32_t NumRailStops = 2;
constexpr float TrainPlatformH = 1.10f;
constexpr float TrainCarHalf = 9.1f;   // vagon 18 m, aralık 18,2 m; tren iki vagondur
constexpr float TrainInTunnel = 18.9f; // tren ortası, tünel ağzından bu kadar içerideyken bütünüyle görünmez (Tools/Blender/props_vehicles_rail.py: TUNNEL)
KOFTECORE_API const FRailStop& RailStop(int32_t I); // 0 Hoshinodai, 1 Sahil
KOFTECORE_API bool InTunnel(const FRailStop& S, float X, float Half); // ortası X'te, yarı boyu Half olan şey bütünüyle tünelde mi

struct FTrain
{
	static constexpr float Cruise = 16.0f, Brake = 1.6f, DwellFor = 9.0f;
	static constexpr float First = 5.5f * 60.0f;  // günün ilk treni
	bool bVisible = false;
	float X = 0.0f;            // tren ortasının x'i (m)
	float DwellLeft = 0.0f;
	double NextMinute = 0.0;   // gün içi dakika
	bool bAnnounced = false;
	float Idle = 0.0f;         // görünmediği gerçek süre; kaydedilmez
	// Tren görünür, yavaşlar, bekler, hızlanıp gider. O karede geliyorsa true döner
	KOFTECORE_API bool Step(const FRailStop& S, float Dt, double Minute);
	bool IsBoarding(const FRailStop& S) const { return bVisible && DwellLeft > 0.0f && std::fabs(X - S.StopX) < 0.06f; }
	bool IsOpen(const FRailStop& S) const { return IsBoarding(S) && DwellLeft > 1.3f; } // kapılar kalkıştan önce kapanır
	bool IsLeaving() const { return bVisible && DwellLeft <= 0.0f; }
	template <class Ar> void Serialize(Ar& A) { A & bVisible & X & DwellLeft & NextMinute & bAnnounced; }
};

class FTraffic;

class KOFTECORE_API FNeighborhood
{
public:
	void Generate(FRng& Rng);
	void StartDay(const FGameClock& Clock, FRng& Rng);
	// Dt gerçek saniye. "Yemeğe çıkma" zamanı gelen sakinler OutHungry'ye, oyuncunun kapısına varanlar OutAtDoor'a yazılır.
	void Update(float Dt, const FGameClock& Clock, float FootTraffic, bool bRain, FRng& Rng,
		std::vector<int32_t>& OutHungry, std::vector<int32_t>& OutAtDoor, bool& bOutTrainArriving);
	void SendTo(FResident& R, int32_t Node, EActivity What, float StayMinutes, const FGameClock& Clock);
	void SendToPlayerShop(FResident& R, int32_t Group, const FGameClock& Clock);
	void HoldTalk(int32_t Id, FVec2 Player, float Seconds); // oyuncu konuşunca yürüyen komşu durur, ona döner, sonra yoluna devam eder
	static const std::vector<FBenchSeat>& BenchSeats();
	static const FBenchSeat* SeatAt(FVec2 Pos);
	bool IsSeatTaken(const FBenchSeat& S, int32_t But = -1) const;
	// Kapının içi: buradan çıkılır, buraya girilir; yoksa false (istasyon ve harita kenarı)
	static bool DoorInside(int32_t Node, FVec2& Out);
	static bool InDoorway(FVec2 Pos);         // kapı eşiğinin gerisinde, binanın içinde
	void HoldCat(size_t Index, float Seconds); // sevilirken yerinden kalkıp gitmesin
	void LeaveShop(FResident& R, const FGameClock& Clock); // dükkândan çıkınca rutine döner
	int32_t VisibleCount() const;

	// Işık saati (kaydedilmez). Verilirse yayalar kırmızıda ve gelen aracın önünde kaldırımda bekler ve asfaltta sohbet etmez
	const FTraffic* Lights = nullptr;
	std::vector<FResident> Residents;
	std::vector<FCat> Cats;
	FTrain Train;
	FTrain Beach;              // sahil istasyonundaki tren; kaydedilmez, tarifeden yeniden kurulur
	void Meet(int32_t Stop) { FTrain& T = TrainAt(Stop); T = FTrain(); T.bVisible = true; T.X = RailStop(Stop).In; T.DwellLeft = FTrain::DwellFor; T.NextMinute = 0.0; } // yolcunun treni durağa giriyor
	FTrain& TrainAt(int32_t Stop) { return Stop == 0 ? Train : Beach; }
	const FTrain& TrainAt(int32_t Stop) const { return Stop == 0 ? Train : Beach; }
	template <class Ar> void Serialize(Ar& A) { A & Residents & Cats & Train & ChatTick; }

private:
	void BuildPlan(FResident& R, const FGameClock& Clock, FRng& Rng);
	void Arrive(FResident& R, const FGameClock& Clock);
	void UpdateChats(float Dt, FRng& Rng);
	void UpdateTrain(float Dt, const FGameClock& Clock, bool& bOutArriving);
	float ChatTick = 0.0f;
	int32_t Scenes = 0;        // açılan sohbet sayısı; kaydedilmez
};
} // namespace Kofte
