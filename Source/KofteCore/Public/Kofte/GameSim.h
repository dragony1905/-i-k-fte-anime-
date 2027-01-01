#pragma once
#include "Kofte/Dialogue.h"
#include "Kofte/Economy.h"
#include "Kofte/Home.h"
#include "Kofte/Inventory.h"
#include "Kofte/Leisure.h"
#include "Kofte/Life.h"
#include "Kofte/Neighborhood.h"
#include "Kofte/SaveArchive.h"
#include "Kofte/Wrap.h"

namespace Kofte
{
constexpr uint32_t SaveVersion = 6; // 2: cipsli tabak, jelibon, suşi; 3: dostluk, ricalar, komşu dükkânlar; 4: çarşı, okul yolu, gizli bar; 5: oyuncunun evi; 6: komşuların anıları

enum class EVisitState : uint8_t { Entering, Reading, Queuing, Ordering, Waiting, Eating, WantsToPay, Leaving, Done };

// Dükkândaki bir müşterinin ziyareti (giriş -> menü -> sıra -> sipariş -> bekleme -> yemek -> ödeme -> çıkış -> yorum)
struct FVisit
{
	int32_t Id = 0, Resident = 0, Group = 0;
	EVisitState State = EVisitState::Entering;
	FWalker Body;             // dükkân yerel koordinatı (m)
	float Timer = 0.0f;
	float Patience = 1.0f;    // 1 dolu, 0 biter ve gider
	float Waited = 0.0f;      // sipariş verdikten sonra geçen saniye
	FOrder Order;
	bool bDineIn = true, bAngry = false, bGreeted = false, bGotTea = false;
	int32_t Seat = -1, Spot = -1;
	float ItemSum = 0.0f;
	int32_t ItemCount = 0;
	FReasons Reasons{};
	float Satisfaction = 0.0f;
	FYen Tip = 0;
	bool NeedsPlayer() const { return State == EVisitState::Ordering || State == EVisitState::WantsToPay || State == EVisitState::Waiting; }
	template <class Ar> void Serialize(Ar& A)
	{
		A & Id & Resident & Group & State & Body & Timer & Patience & Waited & Order & bDineIn & bAngry & bGreeted & bGotTea;
		A & Seat & Spot & ItemSum & ItemCount & Reasons & Satisfaction & Tip;
	}
};

enum class EStaffRole : uint8_t { Cook, Service, Cleaner };
struct FStaff
{
	std::string Name;
	EStaffRole Role = EStaffRole::Service;
	float Speed = 0.5f, Care = 0.5f, Charm = 0.5f; // 0..1
	FYen HourlyWage = 1200;
	float Morale = 0.8f;
	float Busy = 0.0f;        // sn
	int32_t Target = -1;      // ilgilendiği ziyaret
	template <class Ar> void Serialize(Ar& A) { A & Name & Role & Speed & Care & Charm & HourlyWage & Morale & Busy & Target; }
};

struct FBranch
{
	std::string Name;
	float Manager = 0.6f, Fame = 0.35f;
	int32_t DaysOpen = 0;
	FYen LastProfit = 0;
	template <class Ar> void Serialize(Ar& A) { A & Name & Manager & Fame & DaysOpen & LastProfit; }
};

struct FShopState
{
	std::array<int32_t, NumUpgrades> Upgrades{};
	std::array<bool, NumDecor> Decor{};
	std::array<FYen, NumProducts> Price{};
	std::array<bool, NumProducts> OnMenu{};
	std::array<int32_t, NumCampaigns> CampaignDays{};
	float Cleanliness = 1.0f;
	int32_t Level = 1;
	int32_t Xp = 0;
	int32_t Upgrade(EUpgrade U) const { return Upgrades[Idx(U)]; }
	bool Has(ECampaign C) const { return CampaignDays[Idx(C)] > 0; }
	template <class Ar> void Serialize(Ar& A) { A & Upgrades & Decor; A.Grown(Price, 8, 2).Grown(OnMenu, 8, 2) & CampaignDays & Cleanliness & Level & Xp; }
};

struct FStats
{
	int32_t Served = 0, Angry = 0, Perfect = 0, Drinks = 0, RainServed = 0, Regulars = 0, FiveStars = 0, Batches = 0, FriendsBrought = 0, ProfitDays = 0, Combo = 0, BestCombo = 0, Wraps = 0;
	FYen Revenue = 0;
	template <class Ar> void Serialize(Ar& A) { A & Served & Angry & Perfect & Drinks & RainServed & Regulars & FiveStars & Batches & FriendsBrought & ProfitDays & Combo & BestCombo & Wraps & Revenue; }
};

struct FQuestInfo { const char* Id; const char* TitleTr; const char* DescTr; int32_t Target; FYen Reward; int32_t Xp; int32_t Requires; };
KOFTECORE_API int32_t NumQuests();
KOFTECORE_API const FQuestInfo& QuestInfo(int32_t I);

enum class ECommand : uint8_t { Ok, NotNow, NoStock, NoMoney, Locked, Invalid, TrayFull, WrongItem };

// Oyunun tamamı. Görsel katman (UE5) yalnızca komut verir, durum okur ve olay kuyruğunu boşaltır.
class KOFTECORE_API FGameSim
{
public:
	explicit FGameSim(uint64_t Seed = 1);

	// --- zaman
	void Tick(float RealSeconds);           // içeride sabit 0.1 sn adım
	bool OpenShop();                        // 08:00'den sonra
	void CloseShop();
	ECommand EndDay();                      // kapandıktan sonra: gün özeti, uyku, yeni gün
	EDayPhase Phase() const { return PhaseV; }
	// Zamanın tek kapısı. Clock: oyun saatinin akışı (0 durur), Calm: müşterilerin sabrı ne kadar hızlı tükensin (1 normal, 0 hiç)
	void SetTimeFlow(float Clock01, float Calm01) { Clock.Scale = Clamp(Clock01, 0.0f, 1.0f); PatienceFlow = Clamp(Calm01, 0.0f, 1.0f); }
	bool IsWaitingToOpen() const;           // ilk gün: dükkân ilk kez açılana kadar saat bekler, malzeme bayatlamaz

	// --- müşteri
	ECommand Greet(int32_t VisitId);
	bool CanTakeOrder(const FVisit& V) const;
	ECommand TakeOrder(int32_t VisitId);
	ECommand Deliver(int32_t VisitId, size_t TrayIndex);
	ECommand ServeTea(int32_t VisitId);
	ECommand TakePayment(int32_t VisitId);
	FVisit* FindVisit(int32_t Id);

	// --- hazırlama tezgâhı (stoktan düşer)
	ECookResult CookLavash();
	ECookResult CookKofte(float X, float Y, float Grams);
	ECookResult CookSprinkle(EIngredient W, float X, float Y, float Grams);
	ECookResult CookPour(EIngredient W, float X, float Y, float Ml);
	ECookResult CookPack(EPackaging Type);  // bitince tepsiye koyar
	ECookResult PlateStart();
	ECookResult PlatePiece(float Grams, float Grip);
	ECookResult PlateTopping(EIngredient W, float Amount);
	ECookResult PlateFinish();
	void CookDiscard();                     // tezgâhtakini çöpe at
	ECommand GrabDrink(EProduct Drink);
	void TrashTray(size_t Index);
	size_t TrayCapacity() const { return static_cast<size_t>(3 + Shop.Upgrade(EUpgrade::Counter)); }
	ECommand KneadStart(float MixGrams);
	ECommand KneadFinish();                 // çiğ köfte stoğa girer
	void Clean(float Effort);               // 0..1 arası temizlik emeği

	// --- işletme
	ECommand OrderSupplies(size_t Supplier, const std::vector<FBasketLine>& Lines);
	ECommand SetPrice(EProduct P, FYen Yen);
	ECommand SetOnMenu(EProduct P, bool bOn);
	ECommand StartCampaign(ECampaign C);
	ECommand BuyUpgrade(EUpgrade U);
	ECommand BuyDecor(EDecor D);
	ECommand Hire(size_t CandidateIndex);
	ECommand Fire(size_t StaffIndex);
	ECommand OpenBranch();
	FYen BranchCost() const { return 650000 + 450000 * static_cast<FYen>(Branches.size()); }
	float AmbianceNorm() const;
	int32_t SeatCount() const;
	static FVec2 SeatPos(int32_t Seat, float* OutYaw = nullptr);
	static int32_t XpForLevel(int32_t Level);
	int32_t QuestProgress(int32_t I) const;

	// --- komşular (Life.cpp)
	EBond Bond(int32_t Resident) const;
	float Love(int32_t Resident) const { return static_cast<size_t>(Resident) < Life.Bonds.size() ? Life.Bonds[static_cast<size_t>(Resident)].Love : 0.0f; }
	std::vector<ETalk> TalkOptions(int32_t Resident) const;      // şu an anlamlı olan seçenekler
	FTalkReply Talk(int32_t Resident, ETalk What, EGood Gift = EGood::Count);
	std::string Overheard(const FResident& R) const;             // komşusuyla sohbet ederken o an söylediği; susuyorsa boş
	bool CanFinish(const FFavor& F) const;                       // istenen elinde mi
	std::string FavorText(const FFavor& F) const;
	void PetCat(int32_t Cat);                                    // sevilen kedi, onu soran komşunun ricasını yerine getirir
	// --- komşu dükkânlar
	bool IsStoreOpen(EStore S) const;
	int32_t Clerk(EStore S) const;                               // tezgâhta çalışan komşu; yoksa -1
	std::vector<int32_t> Shoppers(EStore S) const;               // o an içeride alışveriş eden komşular
	FYen GoodPrice(EGood G) const;                               // dost çalışan yüzde on indirim yapar
	ECommand Buy(EGood G);
	ECommand SellTo(EStore S, size_t TrayIndex, FYen* OutYen = nullptr);
	FYen OfferFor(EStore S, const FPreparedItem& Item) const;    // o dükkânın bu ürüne vereceği para; 0: almaz
	bool IsFed() const { return TotalMinutes() < Life.FedUntil; }
	bool FeedCat(int32_t Cat);
	static constexpr FYen SnackPrice = 120;
	bool IsSnackCartOpen() const { return Clock.Hour() >= 8.0f && Clock.Hour() < 19.0f; }
	ECommand RepairCar(float Dent);                              // yol yardımı gelir, hasarı onarır (RepairPrice)
	ECommand RentCar();                                          // paylaşımlı otomobilin günlük kirası (CarRent)
	ECommand BoardTrain(int32_t Stop);                           // kapıdaki trene bilet; tren kalkar
	void TrainTrip(int32_t To);                                  // yol: süre işler, tren karşı istasyona girer
	ECommand RideBus();                                          // bir durak: ücret ve yolda geçen süre
	// --- gizli bar ve sokak müzisyenleri: yalnızca oyun parası
	void TickPlay(float RealSeconds);                            // çark ve pist: her karede, sabit adımdan bağımsız (akıcı görünsün)
	bool FindBar();                                              // kapıyı ilk bulduğunda true
	EBetResult BetRoulette(ERouletteBet K, int32_t Pick, FYen Yen);
	EBetResult RepeatRoulette();
	EBetResult SpinRoulette();
	EBetResult BetMouse(int32_t Mouse, FYen Yen);
	EBetResult StartMice();
	EBetResult NextMice();
	FTipReply TipMusician(int32_t Who, FYen Yen);
	ECommand DrinkTea();                                         // tepsideki çayı oyuncu içer: yarım saat eli çabuk tutar
	ECommand BuySnack();                                         // meydandaki simitçi: bir saat eli çabuk tutar

	// --- oyuncunun evi (Home.cpp). Yerleştirme: Home.Check / Home.Place / Home.Store
	ECommand BuyHome();                                          // bir kez; alınmadan eve girilmez (Home.bOwned)
	ECommand BuyFurniture(EFurniture Kind, int32_t* OutUid = nullptr); // depoya girer
	EPlaceResult SellFurniture(int32_t Uid);                     // yarı fiyat
	ECommand WardrobePut(EGood G);                               // çantadan dolaba bir adet
	ECommand WardrobeTake(EGood G);
	ECommand SleepAtHome();                                      // EndDay + ertesi gün dinlenmiş; yatak ya da futon ister
	bool IsRested() const { return Home.RestedDay == Clock.Day; }
	float RestBoost() const { return IsRested() ? 1.0f + FHome::MaxRestBonus * Home.RestLevel : 1.0f; } // el çabukluğu çarpanı

	// --- kayıt
	std::vector<uint8_t> Save() const;
	static bool Load(const std::vector<uint8_t>& Data, FGameSim& Out, std::string* Error = nullptr);
	uint32_t StateHash() const;             // belirlenimlilik testi için

	std::vector<FEvent> TakeEvents() { std::vector<FEvent> E; E.swap(Events); return E; }
	double TotalMinutes() const { return static_cast<double>(Clock.Day - 1) * 1440.0 + Clock.Minute; }

	// Okunabilir durum (arayüz ve görsel katman)
	FRng Rng;
	FGameClock Clock;
	FWeather Weather;
	FNeighborhood Town;
	FInventory Stock;
	FShopState Shop;
	FReputation Reputation;
	FWrapBuild Wrap;
	FPlateBuild Plate;
	FKneadBatch Batch;
	std::vector<FPreparedItem> Tray;
	std::vector<FVisit> Visits;
	std::vector<FDelivery> Deliveries;
	std::vector<FStaff> Staff, Candidates;
	std::vector<FBranch> Branches;
	std::vector<FReview> Reviews;           // en yeni sonda, en fazla 60
	std::array<FRival, 3> Rivals;
	std::vector<bool> QuestDone;
	FDayBook Today;
	std::vector<FDayBook> History;
	FStats Stats;
	FLife Life;
	FLeisure Fun;
	FHome Home;
	FYen Cash = 120000;
	static constexpr FYen RentPerDay = 6500;
	static constexpr FYen CreditLimit = 20000; // tedarikçi, kasa bu kadar eksiye düşene dek veresiye verir
	FYen Spendable() const { return Cash + CreditLimit; } // malzeme alımında kullanılabilecek para
	bool NeedsRescue() const;               // kasada para yok, eldekiyle tek dürüm bile yapılamıyor: tedarikçi küçük bir siparişi geri çevirmez
	static constexpr FYen RescueLimit = 12000;

private:
	void Step(float Dt);
	void StartDay();
	void UpdateVisit(FVisit& V, float Dt);
	void UpdateStaff(float Dt);
	void UpdateDeliveries();
	void UpdateQuests();
	FBondState& BondOf(int32_t Resident);
	FTalkReply Reply(int32_t Id, ETalk What, EGood Gift);
	void AddLove(int32_t Resident, float Amount, FTalkReply& Out);
	std::string PickSaying(const FResident& R, FBondState& B, ESay Kind); // Dialogue.cpp
	bool MakeFavor(FResident& R, FTalkReply& Out);
	void DecideMeal(FResident& R);
	void InviteNeighbor();
	void EnterShop(FResident& R);
	bool Decide(FVisit& V);                 // menüye bakınca: siparişi kurar ya da vazgeçer
	void GoTo(FVisit& V, FVec2 Target, int32_t SeatFrom, int32_t SeatTo);
	void Finish(FVisit& V, bool bAngry);
	void Score(FVisit& V);
	void ApplyDelivery(FVisit& V, FOrderLine& L, const FPreparedItem& Item);
	void Complete(FVisit& V);
	void Pay(FVisit& V, float Charm);
	void AddXp(int32_t Amount);
	void Book(ELedger L, FYen Yen);
	void Emit(EEvent T, int32_t A = 0, int32_t B = 0, FYen Yen = 0, std::string Text = {});
	bool UseStock(EIngredient W, float Amount);
	FPreparedItem StaffItem(const FOrderLine& L, float Care, bool& bOk);
	void MakeCandidates();
	int32_t QueueIndex(const FVisit& V) const;
	int32_t FreeSeat() const;
	bool CanOffer(EProduct P) const;
	template <class Ar> void SerializeAll(Ar& A);

	EDayPhase PhaseV = EDayPhase::Morning;
	float Accumulator = 0.0f;
	float OpenedHour = 0.0f, OpenHours = 0.0f;
	int32_t NextVisitId = 1, NextGroupId = 1;
	// tezgâhtaki ürünün ağırlıklı tazelik/kalite/maliyet toplamı
	float CookMass = 0.0f, CookFresh = 0.0f, CookQuality = 0.0f, CookCost = 0.0f;
	bool bLampState = false;
	float PatienceFlow = 1.0f;
	std::vector<FEvent> Events;
};
} // namespace Kofte
