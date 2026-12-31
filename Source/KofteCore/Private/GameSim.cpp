#include "Kofte/GameSim.h"
#include "Generated/PlanData.h"

namespace Kofte
{
namespace
{
constexpr float FixedStep = 0.1f;
constexpr float OpenFrom = 8.0f, CloseAt = 22.0f;
constexpr int32_t SeatOrder[7] = {0, 1, 2, 3, 4, 5, 6}; // plan sırası: önce iki masa, bar tabureleri yükseltmeyle gelir
constexpr FVec2 DoorIn(0.0f, 0.45f), DoorOut(0.0f, -0.8f), Hall(0.2f, 1.45f), PaySpot(0.7f, 3.40f);
constexpr FVec2 WaitSpots[4] = {{-0.4f, 3.45f}, {-1.15f, 3.45f}, {-0.35f, 2.75f}, {-1.1f, 2.75f}};
constexpr int32_t LevelXp[10] = {0, 260, 800, 1700, 3000, 4600, 6500, 8700, 11200, 14000};
constexpr float DecayStepHours = 0.25f;

bool IsStudent(EArchetype T) { return T == EArchetype::StudentGirl || T == EArchetype::StudentBoy; }
} // namespace

// ================================================================= kurulum ve gün
FGameSim::FGameSim(uint64_t Seed) : Rng(Seed)
{
	Town.Generate(Rng);
	Weather.Init(Rng, Clock);
	for (size_t I = 0; I < NumProducts; ++I)
	{
		const FProductInfo& P = Info(static_cast<EProduct>(I));
		Shop.Price[I] = P.FairPrice;
		Shop.OnMenu[I] = P.UnlockLevel <= 1;
	}
	struct FStart { EIngredient W; float Amount; };
	constexpr FStart Start[] = {
		{EIngredient::Lavash, 24.0f}, {EIngredient::CigKofte, 2600.0f}, {EIngredient::Lettuce, 600.0f}, {EIngredient::Parsley, 150.0f}, {EIngredient::Lemon, 240.0f},
		{EIngredient::Pomegranate, 300.0f}, {EIngredient::HotSauce, 250.0f}, {EIngredient::Pickle, 500.0f}, {EIngredient::Ayran, 12.0f}, {EIngredient::Water, 12.0f},
		{EIngredient::Paper, 60.0f}, {EIngredient::TakeawayBag, 30.0f}, {EIngredient::KofteMix, 2000.0f},
		{EIngredient::Chips, 6.0f}, {EIngredient::Gummies, 10.0f}, {EIngredient::SushiBox, 4.0f}};
	for (const FStart& S : Start) Stock.Add(S.W, S.Amount, 0.97f, 0.92f, Info(S.W).CostPerUnit);
	Rivals[0] = {0, 0.72f, 1.10f, 0.75f, 0, 0, 0};
	Rivals[1] = {1, 0.66f, 1.35f, 0.62f, 0, 0, 0};
	Rivals[2] = {2, 0.60f, 0.72f, 0.60f, 0, 0, 0};
	QuestDone.assign(static_cast<size_t>(NumQuests()), false);
	MakeCandidates();
	StartDay();
}

void FGameSim::StartDay()
{
	PhaseV = EDayPhase::Morning;
	Today = FDayBook();
	Today.Day = Clock.Day;
	OpenHours = 0.0f;
	bLampState = Clock.LampsOn();
	Town.StartDay(Clock, Rng);
	Life.Bonds.resize(Town.Residents.size());
	Life.SoldToday.fill(0);
	for (size_t I = 0; I < Life.Favors.size();)
	{
		if (Life.Favors[I].LastDay >= Clock.Day) { ++I; continue; }
		const int32_t Who = Life.Favors[I].From; // söz tutulmadı
		Life.Bonds[static_cast<size_t>(Who)].Love = std::max(0.0f, Life.Bonds[static_cast<size_t>(Who)].Love - 4.0f);
		Emit(EEvent::FavorLost, Who, 0, 0, Town.Residents[static_cast<size_t>(Who)].Name);
		Life.Favors.erase(Life.Favors.begin() + static_cast<std::ptrdiff_t>(I));
	}
	for (FRival& R : Rivals) { R.GuestsYesterday = R.GuestsToday; R.GuestsToday = 0; }
	if (Shop.Has(ECampaign::Flyer)) for (FResident& R : Town.Residents) if (Rng.Chance(0.6f)) R.Awareness = Clamp01(R.Awareness + Rng.Range(0.04f, 0.14f));
	if (Shop.Has(ECampaign::SocialMedia))
		for (FResident& R : Town.Residents)
		{
			const bool bYoung = IsStudent(R.Type) || R.Type == EArchetype::Athlete || R.Type == EArchetype::Musician;
			R.Awareness = Clamp01(R.Awareness + (bYoung ? Rng.Range(0.08f, 0.20f) : Rng.Range(0.0f, 0.06f)));
		}
	if (Shop.Has(ECampaign::TastingDay)) for (FResident& R : Town.Residents) if (Rng.Chance(0.55f)) { R.Awareness = Clamp01(R.Awareness + 0.22f); if (R.Visits == 0) R.Affinity = std::min(72.0f, R.Affinity + 8.0f); }
	if ((Clock.Day - 1) % 7 == 0 && Clock.Day > 1) MakeCandidates();
	Emit(EEvent::DayStarted, Clock.Day, 0, 0, Clock.DateText());
}

bool FGameSim::OpenShop()
{
	if (PhaseV != EDayPhase::Morning || Clock.Hour() < OpenFrom || Clock.Hour() >= CloseAt - 1.0f) return false;
	PhaseV = EDayPhase::Open;
	OpenedHour = Clock.Hour();
	Emit(EEvent::ShopOpened, Clock.Day);
	return true;
}

void FGameSim::CloseShop()
{
	if (PhaseV == EDayPhase::Open)
	{
		PhaseV = EDayPhase::Closing;
		OpenHours = Clock.Hour() - OpenedHour;
		Emit(EEvent::ShopClosing);
		// Sipariş vermemiş olanlar kibarca uğurlanır
		for (FVisit& V : Visits)
			if (V.State == EVisitState::Entering || V.State == EVisitState::Reading || V.State == EVisitState::Queuing || V.State == EVisitState::Ordering) { V.State = EVisitState::Leaving; GoTo(V, DoorOut, V.Seat, -1); }
	}
	else if (PhaseV == EDayPhase::Morning) PhaseV = EDayPhase::Night; // o gün hiç açılmadı
}

ECommand FGameSim::EndDay()
{
	if (PhaseV != EDayPhase::Night) return ECommand::NotNow;
	if (Clock.Day > 1) // açılış günü ev sahibinden: kira ve faturalar ertesi gün başlar
	{
		Book(ELedger::Rent, RentPerDay);
		Book(ELedger::Electricity, Market::Electricity(Shop.Upgrades, OpenHours, Weather.TemperatureC));
		Book(ELedger::Water, Market::WaterBill(Today.Served, Shop.Upgrade(EUpgrade::Dishwasher) > 0));
	}
	const float Paid = std::max(OpenHours, 4.0f);
	for (size_t I = 0; I < Staff.size();)
	{
		FStaff& S = Staff[I];
		Book(ELedger::Wages, static_cast<FYen>(std::llround(static_cast<float>(S.HourlyWage) * Paid)));
		S.Morale = Clamp01(S.Morale + (Cash > 0 ? 0.02f : -0.25f) + (Today.AvgSatisfaction() > 70.0f ? 0.02f : -0.03f) - 0.012f * std::max(0.0f, OpenHours - 9.0f));
		S.Busy = 0.0f;
		S.Target = -1;
		if (S.Morale < 0.12f) { Emit(EEvent::StaffQuit, static_cast<int32_t>(I), 0, 0, S.Name); Staff.erase(Staff.begin() + static_cast<std::ptrdiff_t>(I)); }
		else ++I;
	}
	for (FBranch& B : Branches)
	{
		// Şube gün düzeyinde işler: müdür, markanın itibarı ve şubenin tanınırlığı belirler
		B.Fame = Clamp01(B.Fame + 0.012f * B.Manager);
		const float Guests = 60.0f * B.Fame * (0.35f + 0.9f * Reputation.Norm()) * Weather.FootTraffic() * Rng.Range(0.85f, 1.15f);
		B.LastProfit = static_cast<FYen>(std::llround(Guests * 560.0f * (0.7f + 0.5f * B.Manager) - 16500.0f));
		++B.DaysOpen;
		Book(ELedger::BranchIncome, B.LastProfit);
	}
	// Rakipler: müşteri kaybeden önce kampanya yapar, sonra kalitesini artırır
	for (FRival& R : Rivals)
	{
		if (R.CampaignDays > 0) --R.CampaignDays;
		else if (Today.Served > 14 && R.GuestsToday < 5 && Rng.Chance(0.22f))
		{
			R.CampaignDays = Rng.Int(2, 4);
			R.Quality = std::min(0.92f, R.Quality + 0.015f);
			Emit(EEvent::RivalCampaign, R.Kind, R.CampaignDays, 0, std::string(RivalNameTr(R.Kind)) + " indirim kampanyası başlattı");
		}
	}
	for (int32_t& D : Shop.CampaignDays) D = std::max(0, D - 1);
	if (Today.Profit() > 0) ++Stats.ProfitDays;
	UpdateQuests();
	Emit(EEvent::DayEnded, Clock.Day, Today.Served, Today.Profit());
	if (Cash < 0) Emit(EEvent::CashNegative, 0, 0, Cash);
	History.push_back(Today);
	if (History.size() > 120) History.erase(History.begin());
	// Gece: stok bayatlamaya devam eder
	std::vector<EIngredient> Spoiled;
	const float NightHours = static_cast<float>(30.0 - Clock.Minute / 60.0);
	const float Waste = Stats.Served == 0 ? 0.0f : Stock.Decay(std::max(0.0f, NightHours), 1.35f + 0.65f * static_cast<float>(Shop.Upgrade(EUpgrade::Fridge)), Spoiled);
	Weather.Update(std::max(0.0f, NightHours), Rng, Clock);
	Tray.clear();
	Wrap.Reset();
	Plate.Reset();
	CookMass = CookFresh = CookQuality = CookCost = 0.0f;
	++Clock.Day;
	Clock.Minute = 6 * 60;
	StartDay();
	if (Waste > 0.5f) Book(ELedger::Waste, static_cast<FYen>(std::llround(Waste)));
	for (EIngredient W : Spoiled) Emit(EEvent::StockSpoiled, static_cast<int32_t>(W), 0, 0, Info(W).NameTr);
	return ECommand::Ok;
}

// ================================================================= zaman akışı
bool FGameSim::IsWaitingToOpen() const { return Clock.Day == 1 && PhaseV == EDayPhase::Morning; }

bool FGameSim::NeedsRescue() const
{
	const float Durum = Info(EProduct::Durum).KofteGrams * 0.7f;
	auto Coming = [this](EIngredient W) { float N = 0.0f; for (const FDelivery& D : Deliveries) for (const FBasketLine& L : D.Lines) if (L.What == W) N += L.Amount; return N; };
	return Stock.Amount(EIngredient::CigKofte) + Stock.Amount(EIngredient::KofteMix) + Coming(EIngredient::CigKofte) < Durum || Stock.Amount(EIngredient::Lavash) + Coming(EIngredient::Lavash) < 1.0f;
}

void FGameSim::Tick(float RealSeconds)
{
	Accumulator += Clamp(RealSeconds, 0.0f, 5.0f);
	while (Accumulator >= FixedStep) { Accumulator -= FixedStep; Step(FixedStep); }
}

void FGameSim::Step(float Dt)
{
	const double Began = TotalMinutes();
	const bool bHeld = (PhaseV == EDayPhase::Night && Clock.Minute >= 25 * 60) || (IsWaitingToOpen() && Clock.Minute >= 11 * 60); // gece 01:00'de, ilk gün 11:00'de saat oyuncuyu bekler
	if (!bHeld) Clock.Advance(Dt);
	const float Hours = static_cast<float>((TotalMinutes() - Began) / 60.0);
	if (Weather.Update(Hours, Rng, Clock)) Emit(EEvent::WeatherChanged, static_cast<int32_t>(Weather.State), 0, 0, FWeather::NameTr(Weather.State));
	if (Clock.LampsOn() != bLampState) { bLampState = !bLampState; Emit(bLampState ? EEvent::LampsOn : EEvent::LampsOff); }
	UpdateDeliveries();

	const int64_t Quarter = static_cast<int64_t>(TotalMinutes() / 15.0), Before = static_cast<int64_t>(Began / 15.0);
	if (Quarter != Before && Stats.Served > 0) // ilk satıştan önce başlangıç stoğu bozulmaz
	{
		std::vector<EIngredient> Spoiled;
		const float Waste = Stock.Decay(DecayStepHours, 1.0f + 0.65f * static_cast<float>(Shop.Upgrade(EUpgrade::Fridge)), Spoiled);
		if (Waste > 0.5f) Book(ELedger::Waste, static_cast<FYen>(std::llround(Waste)));
		for (EIngredient W : Spoiled) Emit(EEvent::StockSpoiled, static_cast<int32_t>(W), 0, 0, Info(W).NameTr);
	}

	std::vector<int32_t> Hungry, AtDoor;
	bool bTrain = false;
	Town.Update(Dt, Clock, Weather.FootTraffic(), Weather.Rain > 0.2f, Rng, Hungry, AtDoor, bTrain);
	if (bTrain) Emit(EEvent::TrainArriving);
	for (int32_t Id : Hungry) DecideMeal(Town.Residents[static_cast<size_t>(Id)]);
	for (int32_t Id : AtDoor) EnterShop(Town.Residents[static_cast<size_t>(Id)]);
	if (Clock.Day == 1 && PhaseV == EDayPhase::Open && NextVisitId == 1 && Clock.Hour() - OpenedHour > 0.2f) InviteNeighbor();
	// Dükkânın önünden geçenler tabelayı görür
	const FVec2 Door(Plan::ShopOriginX, Plan::ShopOriginY);
	for (FResident& R : Town.Residents)
		if (R.State == EAgentState::Walking && (R.Body.Pos - Door).Len() < 9.0f)
			R.Awareness = Clamp01(R.Awareness + Dt * 0.0022f * (1.0f + 0.7f * static_cast<float>(Shop.Upgrade(EUpgrade::Sign))) * (PhaseV == EDayPhase::Open ? 1.0f : 0.35f));

	for (size_t I = 0; I < Visits.size(); ++I) UpdateVisit(Visits[I], Dt);
	for (size_t I = 0; I < Visits.size();)
	{
		if (Visits[I].State != EVisitState::Done) { ++I; continue; }
		Town.LeaveShop(Town.Residents[static_cast<size_t>(Visits[I].Resident)], Clock);
		Visits.erase(Visits.begin() + static_cast<std::ptrdiff_t>(I));
	}
	UpdateStaff(Dt);
	for (FPreparedItem& T : Tray) T.AgeSeconds += Dt;

	if (PhaseV == EDayPhase::Open && Clock.Hour() >= CloseAt) CloseShop();
	if (PhaseV == EDayPhase::Morning && Clock.Hour() >= CloseAt) PhaseV = EDayPhase::Night;
	if (PhaseV == EDayPhase::Closing && Visits.empty()) { PhaseV = EDayPhase::Night; Emit(EEvent::ShopClosed, Clock.Day); }
	UpdateQuests();
}

void FGameSim::UpdateDeliveries()
{
	const double Now = TotalMinutes();
	for (size_t I = 0; I < Deliveries.size();)
	{
		FDelivery& D = Deliveries[I];
		if (!D.bLateAnnounced && D.PromisedMinute < Now && D.DueMinute > Now + 1.0)
		{
			D.bLateAnnounced = true;
			Emit(EEvent::DeliveryLate, D.Supplier, 0, 0, std::string(SupplierInfo(static_cast<size_t>(D.Supplier)).NameTr) + " gecikiyor");
		}
		if (D.DueMinute > Now) { ++I; continue; }
		const FSupplierInfo& S = SupplierInfo(static_cast<size_t>(D.Supplier));
		for (const FBasketLine& L : D.Lines)
			Stock.Add(L.What, L.Amount, Clamp01(0.90f + 0.10f * S.Quality), Clamp01(S.Quality + Rng.Range(-0.05f, 0.05f)), Info(L.What).CostPerUnit * S.Price);
		Emit(EEvent::DeliveryArrived, D.Supplier, static_cast<int32_t>(D.Lines.size()), 0, std::string(S.NameTr) + " teslimatı geldi");
		Deliveries.erase(Deliveries.begin() + static_cast<std::ptrdiff_t>(I));
	}
}

// ================================================================= müşteri kararları
void FGameSim::DecideMeal(FResident& R)
{
	const float H = Clock.Hour();
	std::array<float, 5> W{}; // 0 oyuncu, 1-3 rakipler, 4 evde yer
	// Açılışın ilk günlerinde mahalle meraklıdır
	const float Buzz = Clock.Day <= 3 ? 0.30f - 0.08f * static_cast<float>(Clock.Day - 1) : 0.0f;
	const bool bRemembers = Rng.Chance(Clamp01(R.Awareness + Buzz));
	if (PhaseV == EDayPhase::Open && bRemembers && H < CloseAt - 0.6f)
	{
		float Ratio = 0.0f;
		int32_t N = 0;
		for (size_t I = 0; I < 3; ++I) if (Shop.OnMenu[I]) { Ratio += static_cast<float>(Shop.Price[I]) / static_cast<float>(Info(static_cast<EProduct>(I)).FairPrice); ++N; }
		Ratio = N > 0 ? Ratio / static_cast<float>(N) : 2.0f;
		if (Shop.Has(ECampaign::StudentDiscount) && IsStudent(R.Type)) Ratio *= 0.85f;
		float U = 0.80f;
		U += R.Visits > 0 ? 2.0f * (R.Affinity - 55.0f) / 45.0f : 2.2f * (Reputation.Norm() - 0.5f);
		U += 0.9f * Love(R.Id) / 100.0f; // dostunun dükkânını tercih eder
		U += (R.bRegular ? 0.8f : 0.0f) + 0.5f * AmbianceNorm() + (Shop.Has(ECampaign::TastingDay) ? 0.6f : 0.0f);
		U -= 2.4f * (0.4f + R.P.PriceSense) * (Ratio - 1.0f);
		U -= R.LastVisitDay == Clock.Day ? 3.0f : R.LastVisitDay == Clock.Day - 1 && !R.bRegular ? 0.5f : 0.0f;
		U -= 0.55f * static_cast<float>(std::max<int32_t>(0, static_cast<int32_t>(Visits.size()) - 4)); // kalabalığı görünce vazgeçer
		U -= 0.7f * Weather.Rain * (Shop.Has(ECampaign::RainyTea) ? 0.3f : 1.0f);
		W[0] = std::exp(U);
	}
	for (size_t I = 0; I < 3; ++I)
	{
		const FRival& V = Rivals[I];
		const float Open = RivalOpenFactor(V.Kind, H);
		if (Open <= 0.0f || !Rng.Chance(V.Fame)) continue;
		W[I + 1] = Open * std::exp(1.7f * (V.Quality - 0.5f) - 1.3f * R.P.PriceSense * (V.PriceIndex - 1.0f) + (V.CampaignDays > 0 ? 0.55f : 0.0f) - 0.5f * Weather.Rain);
	}
	W[4] = 0.45f + 0.6f * Weather.Rain;
	float Sum = 0.0f;
	for (float X : W) Sum += X;
	float Pick = Rng.Unit() * Sum;
	size_t C = 4;
	for (size_t I = 0; I < 5; ++I) { Pick -= W[I]; if (Pick < 0.0f) { C = I; break; } }
	if (C == 4) return;
	if (C > 0)
	{
		++Rivals[C - 1].GuestsToday;
		Town.SendTo(R, FNavGraph::Get().Find(RivalNodeId(Rivals[C - 1].Kind)), EActivity::EatOut, 35.0f, Clock);
		return;
	}
	int32_t Group = 0;
	if (Rng.Chance(0.10f + 0.34f * R.P.Chatty))
		for (int32_t F : R.Friends)
		{
			FResident& O = Town.Residents[static_cast<size_t>(F)];
			if (O.State == EAgentState::InShop || O.State == EAgentState::Chatting || O.bGoingToPlayer || O.LastVisitDay == Clock.Day || O.AtNode == FNavGraph::Get().Find("istasyon")) continue;
			Group = NextGroupId++;
			O.Awareness = std::max(O.Awareness, 0.55f);
			Town.SendToPlayerShop(O, Group, Clock);
			++Stats.FriendsBrought;
			break;
		}
	Town.SendToPlayerShop(R, Group, Clock);
}

// İlk gün ilk müşteri bekletmez: dükkân açılalı 12 dakika olduysa ve kimse yolda değilse yakındaki bir komşu merak edip uğrar
void FGameSim::InviteNeighbor()
{
	const FVec2 Door(Plan::ShopOriginX, Plan::ShopOriginY);
	FResident* Best = nullptr;
	float Near = 70.0f;
	for (FResident& R : Town.Residents)
	{
		if (R.bGoingToPlayer) return;
		if (R.State != EAgentState::Walking && R.State != EAgentState::Standing && R.State != EAgentState::Sitting) continue;
		const float D = (R.Body.Pos - Door).Len();
		if (D < Near) { Near = D; Best = &R; }
	}
	if (Best) Town.SendToPlayerShop(*Best, 0, Clock);
}

void FGameSim::EnterShop(FResident& R)
{
	int32_t Queue = 0;
	for (const FVisit& V : Visits) if (V.State == EVisitState::Queuing || V.State == EVisitState::Ordering || V.State == EVisitState::Reading) ++Queue;
	if (PhaseV != EDayPhase::Open || Queue >= 4 || Visits.size() >= 10)
	{
		++Today.TurnedAway;
		R.Affinity = std::max(0.0f, R.Affinity - (PhaseV != EDayPhase::Open ? 3.0f : 1.0f));
		Town.LeaveShop(R, Clock);
		return;
	}
	FVisit V;
	V.Id = NextVisitId++;
	V.Resident = R.Id;
	V.Group = R.GroupId;
	V.Body.Pos = DoorOut;
	V.Body.Yaw = 180.0f;
	V.Body.Speed = R.Body.Speed;
	const float Ox = Rng.Range(-0.45f, 0.35f), Oy = Rng.Range(-0.3f, 0.15f); // sıralı üretim: her derleyicide aynı
	V.Body.Go({DoorIn, Hall, FVec2(Plan::MenuLookRow.X + Ox, Plan::MenuLookRow.Y + Oy)});
	R.State = EAgentState::InShop;
	Emit(EEvent::CustomerEntered, V.Id, R.Id, 0, R.Name);
	Visits.push_back(std::move(V));
}

bool FGameSim::CanOffer(EProduct P) const
{
	const FProductInfo& I = Info(P);
	if (!Shop.OnMenu[Idx(P)] || Shop.Level < I.UnlockLevel) return false;
	if (I.Kind == EItemKind::Drink) return Stock.Amount(I.Drink) >= 1.0f;
	if (P == EProduct::ChipsPlate && Stock.Amount(EIngredient::Chips) < 1.0f) return false;
	return Stock.Amount(EIngredient::CigKofte) >= I.KofteGrams * 0.7f && (I.Kind != EItemKind::Wrap || Stock.Amount(EIngredient::Lavash) >= 1.0f);
}

bool FGameSim::Decide(FVisit& V)
{
	FResident& R = Town.Residents[static_cast<size_t>(V.Resident)];
	const FArchetypeInfo& A = Info(R.Type);
	const float Discount = Shop.Has(ECampaign::StudentDiscount) && IsStudent(R.Type) ? 0.85f : 1.0f;
	const float Rep = R.Visits > 0 ? Clamp01(R.Affinity / 100.0f) : Reputation.Norm();
	auto PriceOf = [&](EProduct P) { return static_cast<FYen>(std::llround(static_cast<float>(Shop.Price[Idx(P)]) * Discount)); };
	auto Accepts = [&](EProduct P) { return Rng.Chance(Market::AcceptChance(PriceOf(P), Info(P).FairPrice, R.P.PriceSense, Rep, AmbianceNorm())); };

	std::vector<EProduct> Mains;
	const bool bYoung = IsStudent(R.Type) || R.Type == EArchetype::Musician || R.Type == EArchetype::Athlete;
	if (CanOffer(EProduct::ChipsPlate) && Rng.Chance(bYoung ? 0.30f : 0.08f)) Mains.push_back(EProduct::ChipsPlate);
	if (CanOffer(R.Favorite) && !Rng.Chance(0.2f)) Mains.push_back(R.Favorite);
	for (EProduct P : {EProduct::Durum, EProduct::Portion, EProduct::DurumMega}) if (CanOffer(P) && std::find(Mains.begin(), Mains.end(), P) == Mains.end()) Mains.push_back(P);
	if (Mains.empty()) { V.Reasons[Idx(EReason::Ignored)] = 0.4f; return false; }
	bool bFound = false;
	FYen Total = 0;
	V.bDineIn = Rng.Chance(A.DineIn) && FreeSeat() >= 0;
	auto AddLine = [&](EProduct P)
	{
		FOrderLine L;
		L.Product = P;
		const EItemKind Kind = Info(P).Kind;
		L.Packaging = Kind == EItemKind::Plate ? EPackaging::Plate : V.bDineIn ? EPackaging::Paper : EPackaging::Takeaway;
		if (Kind != EItemKind::Drink)
			for (size_t I = 0; I < NumToppings; ++I)
			{
				L.Toppings[I] = R.Taste[I];
				if (ToppingAt(I) != EIngredient::HotSauce && Rng.Chance(0.12f)) L.Toppings[I] = static_cast<EAmount>(Rng.Int(0, 3));
				if (Stock.Amount(ToppingAt(I)) < 1.0f) L.Toppings[I] = EAmount::None; // vitrinde olmayanı istemez
			}
		V.Order.Lines.push_back(L);
		Total += PriceOf(P);
	};
	for (EProduct P : Mains) if (PriceOf(P) <= A.Budget && Accepts(P)) { AddLine(P); bFound = true; break; }
	if (!bFound) { V.Reasons[Idx(EReason::Expensive)] = 0.8f; return false; }
	const float SecondChance = R.Type == EArchetype::Mother ? 0.45f : 0.10f;
	if (Rng.Chance(SecondChance) && CanOffer(EProduct::Durum) && Total + PriceOf(EProduct::Durum) <= A.Budget) AddLine(EProduct::Durum);
	EProduct Drink = R.FavoriteDrink;
	if (!CanOffer(Drink)) for (EProduct P : {EProduct::Ayran, EProduct::Gazoz, EProduct::Water, EProduct::Tea}) if (CanOffer(P)) { Drink = P; break; }
	const float Thirst = R.DrinkLove * (Drink == EProduct::Tea ? 1.6f - 0.6f * Weather.ColdDrinkDemand() : Weather.ColdDrinkDemand());
	if (CanOffer(Drink) && Rng.Chance(Clamp01(Thirst)) && Total + PriceOf(Drink) <= A.Budget && Accepts(Drink)) AddLine(Drink);
	// Yanına: çocuklu anneler ve öğrenciler jelibon, büyükler suşi alır
	auto Side = [&](EProduct P, float Chance) { if (CanOffer(P) && Rng.Chance(Chance) && Total + PriceOf(P) <= A.Budget && Accepts(P)) AddLine(P); };
	Side(EProduct::Gummies, IsStudent(R.Type) ? 0.26f : R.Type == EArchetype::Mother ? 0.34f : 0.05f);
	Side(EProduct::Sushi, bYoung ? 0.05f : 0.13f);
	V.Order.Total = Total;
	return true;
}

// ================================================================= dükkân içi akış
FVec2 FGameSim::SeatPos(int32_t Seat, float* OutYaw)
{
	const Plan::FSeatRow& S = Plan::SeatRows[SeatOrder[Clamp(Seat, 0, 6)]];
	if (OutYaw) *OutYaw = S.Yaw;
	return {S.X, S.Y};
}

int32_t FGameSim::SeatCount() const { return 4 + (Shop.Upgrade(EUpgrade::Seats) >= 1 ? 2 : 0) + (Shop.Upgrade(EUpgrade::Seats) >= 2 ? 1 : 0); }

int32_t FGameSim::FreeSeat() const
{
	for (int32_t S = 0; S < SeatCount(); ++S)
	{
		bool bUsed = false;
		for (const FVisit& V : Visits) if (V.Seat == S) bUsed = true;
		if (!bUsed) return S;
	}
	return -1;
}

int32_t FGameSim::QueueIndex(const FVisit& V) const
{
	int32_t N = 0;
	for (const FVisit& O : Visits)
	{
		if (&O == &V) break; // Visits geliş sırasındadır
		if (O.State == EVisitState::Queuing || O.State == EVisitState::Ordering) ++N;
	}
	return N;
}

void FGameSim::GoTo(FVisit& V, FVec2 Target, int32_t SeatFrom, int32_t SeatTo)
{
	// Masaların çevresinden dolaşan ara noktalar
	auto Aisle = [](int32_t Seat, bool bLeaving, std::vector<FVec2>& Out)
	{
		const FVec2 P = SeatPos(Seat);
		std::vector<FVec2> Pts;
		if (Plan::SeatRows[SeatOrder[Seat]].bBar) Pts = {{0.7f, 1.55f}, {P.X, 1.55f}};
		else if (P.X < -3.3f) Pts = {{-1.75f, P.Y + 0.85f}, {P.X, P.Y + 0.85f}};
		else Pts = {{-1.75f, P.Y}};
		if (bLeaving) std::reverse(Pts.begin(), Pts.end());
		Out.insert(Out.end(), Pts.begin(), Pts.end());
	};
	std::vector<FVec2> Path;
	if (SeatFrom >= 0) Aisle(SeatFrom, true, Path);
	if (SeatTo >= 0) Aisle(SeatTo, false, Path);
	if (Target.Y < 0.3f) Path.push_back(DoorIn); // çıkış kapıdan
	Path.push_back(Target);
	V.Body.Go(std::move(Path));
}

void FGameSim::UpdateVisit(FVisit& V, float Dt)
{
	FResident& R = Town.Residents[static_cast<size_t>(V.Resident)];
	const bool bHarsh = Weather.TemperatureC > 29.0f || Weather.TemperatureC < 6.0f;
	const float Calm = Lerp(0.60f, 1.60f, R.P.Patience) * (1.0f + 0.30f * AmbianceNorm()) * (bHarsh && Shop.Upgrade(EUpgrade::AirCon) == 0 ? 0.82f : 1.0f) * (V.Seat >= 0 ? 1.15f : 1.0f);
	const bool bArrived = V.Body.IsMoving() ? V.Body.Step(Dt) : true;
	const float Wear = Dt * PatienceFlow; // tezgâh başında sabır yavaş tükenir
	switch (V.State)
	{
	case EVisitState::Entering:
		if (bArrived) { V.State = EVisitState::Reading; V.Timer = R.bRegular ? 1.2f : Rng.Range(3.0f, 6.5f); }
		break;
	case EVisitState::Reading:
		V.Body.Face({-0.6f, 5.05f}, Dt);
		V.Timer -= Dt;
		if (V.Timer > 0.0f) break;
		if (Decide(V)) V.State = EVisitState::Queuing;
		else
		{
			++Today.TurnedAway;
			R.Affinity = std::max(0.0f, R.Affinity - 4.0f);
			V.State = EVisitState::Leaving;
			GoTo(V, DoorOut, -1, -1);
		}
		break;
	case EVisitState::Queuing:
	{
		const int32_t Q = QueueIndex(V);
		const Plan::FPointRow& Slot = Plan::QueueRows[std::min(Q, 3)];
		const FVec2 T(Slot.X - 0.25f * static_cast<float>(std::max(0, Q - 3)), Slot.Y);
		if ((T - V.Body.Pos).Len() > 0.05f) { if (!V.Body.IsMoving() || (V.Body.Path.back() - T).Len() > 0.05f) V.Body.Go({T}); }
		else if (Q == 0) { V.State = EVisitState::Ordering; Emit(EEvent::CustomerReadyToOrder, V.Id); break; }
		V.Patience -= Wear / (120.0f * Calm);
		break;
	}
	case EVisitState::Ordering:
		V.Body.Face({1.6f, 5.3f}, Dt);
		V.Patience -= Wear / (60.0f * Calm);
		break;
	case EVisitState::Waiting:
		V.Waited += Wear;
		V.Patience -= Wear / (105.0f * Calm);
		if (bArrived && V.Seat < 0) V.Body.Face({-1.1f, 4.6f}, Dt);
		if (bArrived && V.Seat >= 0) SeatPos(V.Seat, &V.Body.Yaw);
		break;
	case EVisitState::Eating:
		if (V.Seat >= 0 && bArrived) SeatPos(V.Seat, &V.Body.Yaw);
		V.Timer -= Dt;
		if (V.Timer <= 0.0f)
		{
			V.State = EVisitState::WantsToPay;
			V.Patience = std::max(V.Patience, 0.6f);
			V.Timer = 1.2f;
			const int32_t From = V.Seat;
			V.Seat = -1;
			GoTo(V, PaySpot, From, -1);
			Emit(EEvent::CustomerReadyToPay, V.Id);
		}
		break;
	case EVisitState::WantsToPay:
		if (!bArrived) break;
		V.Body.Face({1.6f, 5.3f}, Dt);
		V.Timer -= Dt;
		if (Shop.Upgrade(EUpgrade::Register) > 0 && V.Timer <= 0.0f) { Pay(V, 0.0f); break; }
		V.Patience -= Wear / (60.0f * Calm);
		if (V.Patience <= 0.0f) { V.Reasons[Idx(EReason::Ignored)] = 0.6f; Pay(V, -2.0f); } // parayı tezgâha bırakıp çıkar
		return;
	case EVisitState::Leaving:
		if (bArrived) V.State = EVisitState::Done;
		return;
	default: return;
	}
	if (V.Patience <= 0.0f && (V.State == EVisitState::Queuing || V.State == EVisitState::Ordering || V.State == EVisitState::Waiting))
	{
		V.Reasons[Idx(V.State == EVisitState::Waiting ? EReason::Slow : EReason::Ignored)] = 1.0f;
		Finish(V, true);
	}
}

FVisit* FGameSim::FindVisit(int32_t Id)
{
	for (FVisit& V : Visits) if (V.Id == Id) return &V;
	return nullptr;
}

ECommand FGameSim::Greet(int32_t VisitId)
{
	FVisit* V = FindVisit(VisitId);
	if (!V || V->State == EVisitState::Leaving || V->State == EVisitState::Done) return ECommand::Invalid;
	if (V->bGreeted) return ECommand::NotNow;
	V->bGreeted = true;
	V->Patience = std::min(1.0f, V->Patience + 0.12f);
	return ECommand::Ok;
}

// Sıranın başındaki müşteri son adımlarını atarken de siparişini verebilir: düğme, tam yerine geçmesini beklemez
bool FGameSim::CanTakeOrder(const FVisit& V) const
{
	if (V.State == EVisitState::Ordering) return true;
	return V.State == EVisitState::Queuing && !V.Order.Lines.empty() && QueueIndex(V) == 0 && (V.Body.Pos - FVec2(Plan::QueueRows[0].X, Plan::QueueRows[0].Y)).Len() < 1.6f;
}

ECommand FGameSim::TakeOrder(int32_t VisitId)
{
	FVisit* V = FindVisit(VisitId);
	if (!V) return ECommand::Invalid;
	if (!CanTakeOrder(*V)) return ECommand::NotNow;
	V->State = EVisitState::Waiting;
	V->Patience = std::min(1.0f, V->Patience + 0.40f);
	V->Seat = V->bDineIn ? FreeSeat() : -1;
	if (V->Seat >= 0) GoTo(*V, SeatPos(V->Seat), -1, V->Seat);
	else
	{
		V->bDineIn = false;
		int32_t Spot = 0;
		for (; Spot < 3; ++Spot) { bool bUsed = false; for (const FVisit& O : Visits) if (O.Id != V->Id && O.Spot == Spot) bUsed = true; if (!bUsed) break; }
		V->Spot = Spot;
		GoTo(*V, WaitSpots[Spot], -1, -1);
	}
	if (Shop.Has(ECampaign::RainyTea) && Weather.IsRaining() && UseStock(EIngredient::Tea, 1.0f)) { V->bGotTea = true; V->Patience = std::min(1.0f, V->Patience + 0.15f); }
	std::string T;
	for (const FOrderLine& L : V->Order.Lines) T += (T.empty() ? "" : "\n") + DescribeLine(L);
	Emit(EEvent::OrderTaken, V->Id, static_cast<int32_t>(V->Order.Lines.size()), V->Order.Total, T);
	return ECommand::Ok;
}

ECommand FGameSim::ServeTea(int32_t VisitId)
{
	FVisit* V = FindVisit(VisitId);
	if (!V || (V->State != EVisitState::Waiting && V->State != EVisitState::Eating)) return ECommand::Invalid;
	if (V->bGotTea) return ECommand::NotNow;
	if (!UseStock(EIngredient::Tea, 1.0f)) return ECommand::NoStock;
	V->bGotTea = true;
	V->Patience = std::min(1.0f, V->Patience + 0.35f);
	return ECommand::Ok;
}

ECommand FGameSim::Deliver(int32_t VisitId, size_t TrayIndex)
{
	FVisit* V = FindVisit(VisitId);
	if (!V || TrayIndex >= Tray.size()) return ECommand::Invalid;
	if (V->State != EVisitState::Waiting) return ECommand::NotNow;
	for (FOrderLine& L : V->Order.Lines)
	{
		if (L.bDelivered || !ItemMatches(L, Tray[TrayIndex])) continue;
		const FPreparedItem Item = Tray[TrayIndex];
		Tray.erase(Tray.begin() + static_cast<std::ptrdiff_t>(TrayIndex));
		ApplyDelivery(*V, L, Item);
		return ECommand::Ok;
	}
	V->Patience -= 0.15f;
	V->Reasons[Idx(EReason::WrongItem)] = std::max(V->Reasons[Idx(EReason::WrongItem)], 0.55f);
	V->ItemSum -= 0.12f; // hata hatırlanır
	Stats.Combo = 0;
	Emit(EEvent::ItemRejected, V->Id, 0, 0, "Bu benim siparişim değil");
	return ECommand::WrongItem;
}

void FGameSim::ApplyDelivery(FVisit& V, FOrderLine& L, const FPreparedItem& Item)
{
	const FResident& R = Town.Residents[static_cast<size_t>(V.Resident)];
	const FItemScore S = ScoreItem(L, Item, R.P);
	L.bDelivered = true;
	V.ItemSum += S.Total;
	++V.ItemCount;
	for (size_t I = 0; I < NumReasons; ++I) V.Reasons[I] = std::max(V.Reasons[I], S.Reasons[I]);
	++Today.Items;
	++Today.Sold[Idx(L.Product)];
	if (Info(L.Product).Kind == EItemKind::Drink) { if (L.Product != EProduct::Gummies && L.Product != EProduct::Sushi) ++Stats.Drinks; } // jelibon ve suşi içecek görevine sayılmaz
	else
	{
		if (Item.Kind == EItemKind::Wrap) ++Stats.Wraps;
		if (S.Total > 0.92f) { ++Stats.Perfect; ++Stats.Combo; Stats.BestCombo = std::max(Stats.BestCombo, Stats.Combo); }
		else Stats.Combo = 0;
	}
	Emit(EEvent::ItemDelivered, V.Id, static_cast<int32_t>(S.Total * 100.0f), 0, Info(L.Product).NameTr);
	if (V.Order.AllDelivered()) Complete(V);
}

void FGameSim::Complete(FVisit& V)
{
	Emit(EEvent::OrderCompleted, V.Id);
	V.Spot = -1;
	if (V.Seat >= 0)
	{
		V.State = EVisitState::Eating;
		V.Timer = Rng.Range(14.0f, 24.0f) + 4.0f * static_cast<float>(V.Order.Lines.size());
		Emit(EEvent::CustomerSeated, V.Id, V.Seat);
		return;
	}
	V.State = EVisitState::WantsToPay;
	V.Patience = std::max(V.Patience, 0.6f);
	V.Timer = 1.2f;
	GoTo(V, PaySpot, -1, -1);
	Emit(EEvent::CustomerReadyToPay, V.Id);
}

ECommand FGameSim::TakePayment(int32_t VisitId)
{
	FVisit* V = FindVisit(VisitId);
	if (!V) return ECommand::Invalid;
	if (V->State != EVisitState::WantsToPay || V->Body.IsMoving()) return ECommand::NotNow;
	Pay(*V, 1.0f);
	return ECommand::Ok;
}

void FGameSim::Score(FVisit& V)
{
	const FResident& R = Town.Residents[static_cast<size_t>(V.Resident)];
	const float Item = V.ItemCount > 0 ? Clamp01(V.ItemSum / static_cast<float>(V.ItemCount)) : 0.0f;
	const float Limit = Lerp(45.0f, 110.0f, R.P.Patience);
	const float Wait = 1.0f - SmoothStep(0.25f * Limit, Limit, V.Waited);
	const float Env = 0.55f * Shop.Cleanliness + 0.45f * AmbianceNorm();
	FYen Fair = 0;
	for (const FOrderLine& L : V.Order.Lines) Fair += Info(L.Product).FairPrice;
	const float Value = Market::ValueFeeling(V.Order.Total, Fair, Reputation.Norm());
	const float Wi = 0.50f + 0.15f * R.P.Pickiness, Ww = 0.18f + 0.16f * (1.0f - R.P.Patience), We = 0.13f, Wp = 0.08f + 0.16f * R.P.PriceSense;
	V.Satisfaction = 100.0f * (Wi * Item + Ww * (0.6f * Wait + 0.4f * Clamp01(V.Patience)) + We * Env + Wp * Value) / (Wi + Ww + We + Wp);
	V.Satisfaction += (V.bGotTea ? 5.0f : 0.0f) + (V.bGreeted ? 2.0f : 0.0f);
	auto Note = [&](EReason E, float X) { V.Reasons[Idx(E)] = std::max(V.Reasons[Idx(E)], X); };
	if (V.Waited < 0.30f * Limit) Note(EReason::Fast, 0.65f);
	if (Wait < 0.35f) Note(EReason::Slow, 1.0f - Wait);
	if (Shop.Cleanliness < 0.45f) Note(EReason::Dirty, 1.0f - Shop.Cleanliness);
	else if (Env > 0.74f) Note(EReason::Cozy, Env * 0.85f);
	if (Value > 0.74f) Note(EReason::FairPrice, 0.6f);
	else if (Value < 0.30f) Note(EReason::Expensive, 0.9f - Value);
}

void FGameSim::Pay(FVisit& V, float Charm)
{
	const FResident& R = Town.Residents[static_cast<size_t>(V.Resident)];
	Score(V);
	V.Satisfaction = Clamp(V.Satisfaction + 4.0f * Charm, 0.0f, 100.0f);
	const float ComboBonus = std::min(0.30f, 0.05f * static_cast<float>(std::max(0, Stats.Combo - 1)));
	V.Tip = static_cast<FYen>(static_cast<float>(V.Order.Total) * 0.20f * R.P.Generosity * SmoothStep(72.0f, 97.0f, V.Satisfaction) * (1.0f + ComboBonus) / 10.0f) * 10;
	Book(ELedger::Sales, V.Order.Total);
	if (V.Tip > 0) Book(ELedger::Tips, V.Tip);
	++Today.Served;
	Today.SatisfactionSum += V.Satisfaction;
	++Stats.Served;
	Stats.Revenue += V.Order.Total + V.Tip;
	if (Weather.IsRaining()) ++Stats.RainServed;
	Emit(EEvent::Paid, V.Id, static_cast<int32_t>(V.Satisfaction), V.Order.Total + V.Tip);
	const float Base = 8.0f + 4.0f * static_cast<float>(V.Order.Lines.size());
	AddXp(static_cast<int32_t>(Base * (V.Satisfaction >= 85.0f ? 1.5f : V.Satisfaction < 50.0f ? 0.5f : 1.0f)));
	Finish(V, false);
}

void FGameSim::Finish(FVisit& V, bool bAngry)
{
	FResident& R = Town.Residents[static_cast<size_t>(V.Resident)];
	V.bAngry = bAngry;
	if (bAngry)
	{
		V.Satisfaction = 8.0f;
		++Today.Angry;
		++Stats.Angry;
		Stats.Combo = 0;
		Emit(EEvent::CustomerLeftAngry, V.Id, R.Id, 0, R.Name);
	}
	else if (V.Satisfaction >= 70.0f) Emit(EEvent::CustomerLeftHappy, V.Id, R.Id, 0, R.Name);
	R.Affinity = Lerp(R.Affinity, V.Satisfaction, R.Visits == 0 ? 0.60f : 0.34f);
	R.Awareness = std::max(R.Awareness, 0.85f);
	++R.Visits;
	R.LastVisitDay = Clock.Day;
	if (!bAngry) R.Spent += V.Order.Total;
	const bool bWas = R.bRegular;
	R.bRegular = R.bRegular ? R.Affinity > 52.0f : R.Visits >= 4 && R.Affinity >= 70.0f;
	if (R.bRegular != bWas) Stats.Regulars += R.bRegular ? 1 : -1;
	if (R.bRegular && !bWas) Emit(EEvent::NewRegular, R.Id, 0, 0, R.Name + " artık müdavimin");
	// Uç deneyimler daha çok yazılır
	const float Extreme = std::fabs(V.Satisfaction - 62.0f) / 62.0f;
	if (Rng.Chance(Clamp01(0.12f + 0.30f * R.P.Chatty + 0.45f * Extreme)))
	{
		FReview Rev;
		Rev.Day = Clock.Day;
		Rev.Resident = R.Id;
		Rev.Name = R.Name;
		Rev.Stars = V.Satisfaction >= 84.0f ? 5 : V.Satisfaction >= 70.0f ? 4 : V.Satisfaction >= 52.0f ? 3 : V.Satisfaction >= 33.0f ? 2 : 1;
		Rev.Text = Market::WriteReview(V.Reasons, Rev.Stars, R.Type, Rng);
		Reputation.Add(static_cast<float>(Rev.Stars));
		if (Rev.Stars == 5) ++Stats.FiveStars;
		Emit(EEvent::ReviewPosted, R.Id, Rev.Stars, 0, Rev.Text);
		Reviews.push_back(std::move(Rev));
		if (Reviews.size() > 60) Reviews.erase(Reviews.begin());
	}
	Shop.Cleanliness = Clamp01(Shop.Cleanliness - 0.016f * (Shop.Upgrade(EUpgrade::Dishwasher) > 0 ? 0.6f : 1.0f) * (1.0f + 0.8f * Weather.Wetness));
	const int32_t From = V.Seat;
	V.Seat = V.Spot = -1;
	V.State = EVisitState::Leaving;
	GoTo(V, DoorOut, From, -1);
}

// ================================================================= hazırlama
ECookResult FGameSim::CookLavash()
{
	if (Wrap.Stage() != EWrapStage::Empty) return ECookResult::WrongStage;
	const FTaken T = Stock.Take(EIngredient::Lavash, 1.0f);
	if (T.Amount < 1.0f) return ECookResult::NoStock;
	CookMass = 40.0f; CookFresh = 40.0f * T.Freshness; CookQuality = 40.0f * T.Quality; CookCost = T.Cost; // lavaş ~40 g sayılır
	Book(ELedger::UsedGoods, static_cast<FYen>(std::llround(T.Cost)));
	return Wrap.PlaceLavash(T.Freshness);
}

ECookResult FGameSim::CookKofte(float X, float Y, float Grams)
{
	if (Wrap.Stage() != EWrapStage::Lavash) return ECookResult::WrongStage;
	if (X * X + Y * Y > FWrapBuild::RadiusCm * FWrapBuild::RadiusCm) return ECookResult::OffLavash;
	const FTaken T = Stock.Take(EIngredient::CigKofte, Grams);
	if (T.Amount <= 0.0f) return ECookResult::NoStock;
	CookMass += T.Amount; CookFresh += T.Amount * T.Freshness; CookQuality += T.Amount * T.Quality; CookCost += T.Cost;
	Book(ELedger::UsedGoods, static_cast<FYen>(std::llround(T.Cost)));
	return Wrap.AddKofte(X, Y, T.Amount);
}

ECookResult FGameSim::CookSprinkle(EIngredient W, float X, float Y, float Grams)
{
	if (Wrap.Stage() != EWrapStage::Lavash) return ECookResult::WrongStage;
	const FTaken T = Stock.Take(W, Grams);
	if (T.Amount <= 0.0f) return ECookResult::NoStock;
	CookMass += T.Amount * 2.0f; CookFresh += T.Amount * 2.0f * T.Freshness; CookQuality += T.Amount * 2.0f * T.Quality; CookCost += T.Cost; // yeşillik tazeliği daha çok hissedilir
	Book(ELedger::UsedGoods, static_cast<FYen>(std::llround(T.Cost)));
	return Wrap.Sprinkle(W, X, Y, T.Amount, Rng);
}

ECookResult FGameSim::CookPour(EIngredient W, float X, float Y, float Ml)
{
	if (Wrap.Stage() != EWrapStage::Lavash) return ECookResult::WrongStage;
	const FTaken T = Stock.Take(W, Ml);
	if (T.Amount <= 0.0f) return ECookResult::NoStock;
	CookMass += T.Amount; CookFresh += T.Amount * T.Freshness; CookQuality += T.Amount * T.Quality; CookCost += T.Cost;
	Today.Sum[Idx(ELedger::UsedGoods)] += static_cast<FYen>(std::llround(T.Cost));
	return Wrap.Pour(W, X, Y, T.Amount);
}

ECookResult FGameSim::CookPack(EPackaging Type)
{
	if (Wrap.Stage() != EWrapStage::Rolled) return ECookResult::WrongStage;
	if (Tray.size() >= TrayCapacity()) return ECookResult::Overfilled;
	if (!UseStock(EIngredient::Paper, 1.0f)) return ECookResult::NoStock;
	if (Type == EPackaging::Takeaway && !UseStock(EIngredient::TakeawayBag, 1.0f)) Type = EPackaging::Paper;
	Wrap.Pack(Type);
	Tray.push_back(Wrap.Finish(CookFresh / std::max(1.0f, CookMass), CookQuality / std::max(1.0f, CookMass), static_cast<FYen>(std::llround(CookCost))));
	Shop.Cleanliness = Clamp01(Shop.Cleanliness - Wrap.SpilledGrams() / 2500.0f);
	Wrap.Reset();
	CookMass = CookFresh = CookQuality = CookCost = 0.0f;
	return ECookResult::Ok;
}

ECookResult FGameSim::PlateStart()
{
	if (Wrap.Stage() != EWrapStage::Empty) return ECookResult::WrongStage;
	CookMass = CookFresh = CookQuality = CookCost = 0.0f;
	return Plate.Start();
}

ECookResult FGameSim::PlatePiece(float Grams, float Grip)
{
	if (!Plate.IsActive()) return ECookResult::WrongStage;
	const FTaken T = Stock.Take(EIngredient::CigKofte, Grams);
	if (T.Amount <= 0.0f) return ECookResult::NoStock;
	CookMass += T.Amount; CookFresh += T.Amount * T.Freshness; CookQuality += T.Amount * T.Quality; CookCost += T.Cost;
	Book(ELedger::UsedGoods, static_cast<FYen>(std::llround(T.Cost)));
	return Plate.AddPiece(T.Amount, Grip);
}

ECookResult FGameSim::PlateTopping(EIngredient W, float Amount)
{
	if (!Plate.IsActive() || (W == EIngredient::Chips && Plate.HasChips())) return ECookResult::WrongStage;
	const FTaken T = Stock.Take(W, W == EIngredient::Chips ? 1.0f : Amount); // cips paketle konur
	if (T.Amount <= 0.0f) return ECookResult::NoStock;
	CookMass += T.Amount; CookFresh += T.Amount * T.Freshness; CookQuality += T.Amount * T.Quality; CookCost += T.Cost;
	Book(ELedger::UsedGoods, static_cast<FYen>(std::llround(T.Cost)));
	return W == EIngredient::Chips ? Plate.AddChips() : Plate.AddTopping(W, T.Amount);
}

ECookResult FGameSim::PlateFinish()
{
	if (!Plate.IsActive() || Plate.Pieces() == 0) return ECookResult::NeedKofte;
	if (Tray.size() >= TrayCapacity()) return ECookResult::Overfilled;
	Tray.push_back(Plate.Finish(CookFresh / std::max(1.0f, CookMass), CookQuality / std::max(1.0f, CookMass), static_cast<FYen>(std::llround(CookCost))));
	Plate.Reset();
	CookMass = CookFresh = CookQuality = CookCost = 0.0f;
	return ECookResult::Ok;
}

void FGameSim::CookDiscard()
{
	// Kullanılan malzeme zaten giderde; yalnızca tezgâhı boşalt ve ortalığı biraz kirlet
	if (Wrap.Stage() == EWrapStage::Empty && !Plate.IsActive()) return;
	Wrap.Reset();
	Plate.Reset();
	CookMass = CookFresh = CookQuality = CookCost = 0.0f;
	Shop.Cleanliness = Clamp01(Shop.Cleanliness - 0.01f);
}

ECommand FGameSim::GrabDrink(EProduct Drink)
{
	const FProductInfo& P = Info(Drink);
	if (P.Kind != EItemKind::Drink) return ECommand::Invalid;
	if (Tray.size() >= TrayCapacity()) return ECommand::TrayFull;
	const FTaken T = Stock.Take(P.Drink, 1.0f);
	if (T.Amount < 1.0f) return ECommand::NoStock;
	Book(ELedger::UsedGoods, static_cast<FYen>(std::llround(T.Cost)));
	FPreparedItem I;
	I.Kind = EItemKind::Drink;
	I.Drink = Drink;
	I.Freshness = T.Freshness;
	I.IngredientQuality = T.Quality;
	Tray.push_back(I);
	return ECommand::Ok;
}

void FGameSim::TrashTray(size_t Index) { if (Index < Tray.size()) Tray.erase(Tray.begin() + static_cast<std::ptrdiff_t>(Index)); }

ECommand FGameSim::KneadStart(float MixGrams)
{
	if (Batch.IsActive()) return ECommand::NotNow;
	const FTaken T = Stock.Take(EIngredient::KofteMix, MixGrams);
	if (T.Amount < 200.0f) { if (T.Amount > 0.0f) Stock.Add(EIngredient::KofteMix, T.Amount, T.Freshness, T.Quality, T.Cost / T.Amount); return ECommand::NoStock; }
	Batch.Start(T.Amount);
	if (Shop.Upgrade(EUpgrade::Kneader) > 0) { Batch.AddWater(T.Amount * 0.55f); Batch.AddIsot(T.Amount * 0.05f); for (int32_t I = 0; I < 260; ++I) Batch.Knead(0.8f, 0.1f); }
	return ECommand::Ok;
}

ECommand FGameSim::KneadFinish()
{
	if (!Batch.IsActive() || Batch.Development() < 0.2f) return ECommand::NotNow;
	const float Q = Batch.Quality(), Grams = Batch.YieldGrams();
	Stock.Add(EIngredient::CigKofte, Grams, 1.0f, Clamp01(0.35f + 0.65f * Q), Info(EIngredient::KofteMix).CostPerUnit * 0.62f);
	Batch = FKneadBatch();
	++Stats.Batches;
	return ECommand::Ok;
}

void FGameSim::Clean(float Effort) { Shop.Cleanliness = Clamp01(Shop.Cleanliness + 0.12f * Clamp01(Effort)); }

bool FGameSim::UseStock(EIngredient W, float Amount)
{
	if (Stock.Amount(W) + 1e-3f < Amount) return false;
	const FTaken T = Stock.Take(W, Amount);
	Book(ELedger::UsedGoods, static_cast<FYen>(std::llround(T.Cost)));
	return true;
}

// ================================================================= işletme
ECommand FGameSim::OrderSupplies(size_t Supplier, const std::vector<FBasketLine>& Lines)
{
	if (Supplier >= NumSuppliers) return ECommand::Invalid;
	FDelivery D;
	D.Supplier = static_cast<int32_t>(Supplier);
	for (const FBasketLine& L : Lines) if (L.Amount > 0.0f && SupplierSells(Supplier, L.What)) D.Lines.push_back(L);
	const FYen Price = FInventory::BasketPrice(Supplier, D.Lines);
	if (Price <= 0) return ECommand::Invalid;
	if (Price > Spendable() && !(NeedsRescue() && Price <= RescueLimit)) return ECommand::NoMoney; // borç oyuncuyu çıkmaza sokmaz
	Book(ELedger::Supplies, Price);
	const FSupplierInfo& S = SupplierInfo(Supplier);
	auto Daytime = [](double M) // teslimat 07:00-21:30 arasında olur
	{
		const double DayMin = std::fmod(M, 1440.0), DayStart = M - DayMin;
		return DayMin < 420.0 ? DayStart + 435.0 : DayMin > 1290.0 ? DayStart + 1440.0 + 435.0 : M;
	};
	D.PromisedMinute = Daytime(TotalMinutes() + static_cast<double>(S.LeadHours) * 60.0);
	D.DueMinute = Rng.Chance(S.Reliability) ? D.PromisedMinute : Daytime(D.PromisedMinute + static_cast<double>(Rng.Range(2.0f, 6.0f)) * 60.0);
	Deliveries.push_back(std::move(D));
	return ECommand::Ok;
}

ECommand FGameSim::SetPrice(EProduct P, FYen Yen)
{
	if (Yen < 10 || Yen > 20000) return ECommand::Invalid;
	Shop.Price[Idx(P)] = Yen;
	return ECommand::Ok;
}

ECommand FGameSim::SetOnMenu(EProduct P, bool bOn)
{
	if (bOn && Shop.Level < Info(P).UnlockLevel) return ECommand::Locked;
	Shop.OnMenu[Idx(P)] = bOn;
	return ECommand::Ok;
}

ECommand FGameSim::StartCampaign(ECampaign C)
{
	const FCampaignInfo& I = Info(C);
	if (Shop.Level < I.UnlockLevel) return ECommand::Locked;
	if (Shop.Has(C)) return ECommand::NotNow;
	if (Cash < I.Cost) return ECommand::NoMoney;
	Book(ELedger::Marketing, I.Cost);
	Shop.CampaignDays[Idx(C)] = I.Days;
	if (C == ECampaign::Flyer) for (FResident& R : Town.Residents) if (Rng.Chance(0.6f)) R.Awareness = Clamp01(R.Awareness + Rng.Range(0.06f, 0.18f));
	return ECommand::Ok;
}

ECommand FGameSim::BuyUpgrade(EUpgrade U)
{
	const FUpgradeInfo& I = Info(U);
	const int32_t L = Shop.Upgrade(U);
	if (L >= I.MaxLevel) return ECommand::Invalid;
	if (Shop.Level < I.UnlockLevel[static_cast<size_t>(L)]) return ECommand::Locked;
	const FYen Cost = I.Cost[static_cast<size_t>(L)];
	if (Cash < Cost) return ECommand::NoMoney;
	Book(ELedger::Investment, Cost);
	++Shop.Upgrades[Idx(U)];
	return ECommand::Ok;
}

ECommand FGameSim::BuyDecor(EDecor D)
{
	if (Shop.Decor[Idx(D)]) return ECommand::Invalid;
	if (Cash < Info(D).Cost) return ECommand::NoMoney;
	Book(ELedger::Investment, Info(D).Cost);
	Shop.Decor[Idx(D)] = true;
	return ECommand::Ok;
}

ECommand FGameSim::Hire(size_t I)
{
	if (I >= Candidates.size()) return ECommand::Invalid;
	if (Shop.Level < 2) return ECommand::Locked;
	if (Staff.size() >= 3) return ECommand::TrayFull;
	Staff.push_back(Candidates[I]);
	Candidates.erase(Candidates.begin() + static_cast<std::ptrdiff_t>(I));
	Emit(EEvent::StaffJoined, static_cast<int32_t>(Staff.size()) - 1, 0, 0, Staff.back().Name);
	return ECommand::Ok;
}

ECommand FGameSim::Fire(size_t I)
{
	if (I >= Staff.size()) return ECommand::Invalid;
	Staff.erase(Staff.begin() + static_cast<std::ptrdiff_t>(I));
	return ECommand::Ok;
}

ECommand FGameSim::OpenBranch()
{
	if (Shop.Level < 8 || Reputation.Score() < 4.0f) return ECommand::Locked;
	if (Branches.size() >= 3) return ECommand::Invalid;
	if (Cash < BranchCost()) return ECommand::NoMoney;
	Book(ELedger::Investment, BranchCost());
	static const char* const Names[3] = {"Kawagoe Şubesi", "Kamakura Şubesi", "Nagoya Şubesi"};
	FBranch B;
	B.Name = Names[Branches.size()];
	B.Manager = Rng.Range(0.5f, 0.85f);
	Branches.push_back(B);
	Emit(EEvent::BranchOpened, static_cast<int32_t>(Branches.size()) - 1, 0, 0, B.Name);
	return ECommand::Ok;
}

float FGameSim::AmbianceNorm() const
{
	float T = 0.0f, J = 0.0f, C = 0.0f;
	for (size_t I = 0; I < NumDecor; ++I) if (Shop.Decor[I]) { const FDecorInfo& D = Info(static_cast<EDecor>(I)); T += D.Turkish; J += D.Japanese; C += D.Cozy; }
	// İki kültür dengeliyse etki büyür
	const float Points = 0.5f * (T + J) + 0.7f * C + 0.6f * std::min(T, J) + (Shop.Upgrade(EUpgrade::Speaker) > 0 ? 8.0f : 0.0f) + (Life.FlowersUntil >= Clock.Day ? 6.0f : 0.0f) + (Life.TunesUntil >= Clock.Day ? 6.0f : 0.0f);
	return 0.18f + 0.82f * (1.0f - std::exp(-Points / 34.0f));
}

int32_t FGameSim::XpForLevel(int32_t Level) { return LevelXp[Clamp(Level, 1, 10) - 1]; }

void FGameSim::AddXp(int32_t Amount)
{
	Shop.Xp += Amount;
	while (Shop.Level < 10 && Shop.Xp >= XpForLevel(Shop.Level + 1))
	{
		++Shop.Level;
		for (size_t I = 0; I < NumProducts; ++I) if (Info(static_cast<EProduct>(I)).UnlockLevel == Shop.Level) Shop.OnMenu[I] = true;
		Emit(EEvent::LevelUp, Shop.Level);
	}
}

void FGameSim::Book(ELedger L, FYen Yen)
{
	Today.Sum[Idx(L)] += Yen;
	switch (L)
	{
	case ELedger::Sales:
	case ELedger::Tips:
	case ELedger::BranchIncome:
	case ELedger::QuestReward: Cash += Yen; break;
	case ELedger::UsedGoods:
	case ELedger::Waste: break;
	default: Cash -= Yen; break;
	}
}

void FGameSim::Emit(EEvent T, int32_t A, int32_t B, FYen Yen, std::string Text)
{
	if (Events.size() > 4096) Events.erase(Events.begin(), Events.begin() + 2048); // kimse okumuyorsa büyümesin
	Events.push_back({T, A, B, Yen, std::move(Text)});
}

// ================================================================= personel
void FGameSim::MakeCandidates()
{
	static const std::vector<std::string> Names = {"Hana Kisaragi", "Taro Hayase", "Elif Yıldız", "Kenta Mizuno", "Yui Amano", "Deniz Aksoy", "Sora Tachibana", "Mina Fujimori"};
	Candidates.clear();
	const int32_t Offset = Rng.Int(0, 7);
	for (int32_t I = 0; I < 3; ++I)
	{
		FStaff S;
		S.Name = Names[static_cast<size_t>((Offset + I * 3) % 8)];
		S.Role = static_cast<EStaffRole>(I);
		S.Speed = Rng.Range(0.25f, 0.95f);
		S.Care = Rng.Range(0.30f, 0.95f);
		S.Charm = Rng.Range(0.30f, 0.95f);
		S.HourlyWage = static_cast<FYen>((1020.0f + 620.0f * (0.4f * S.Speed + 0.4f * S.Care + 0.2f * S.Charm)) / 10.0f) * 10;
		Candidates.push_back(S);
	}
}

FPreparedItem FGameSim::StaffItem(const FOrderLine& L, float Care, bool& bOk)
{
	const FProductInfo& P = Info(L.Product);
	FPreparedItem I;
	I.Kind = P.Kind;
	I.Packaging = L.Packaging;
	bOk = false;
	if (P.Kind == EItemKind::Drink)
	{
		if (Stock.Amount(P.Drink) < 1.0f) return I;
		const FTaken T = Stock.Take(P.Drink, 1.0f);
		Book(ELedger::UsedGoods, static_cast<FYen>(std::llround(T.Cost)));
		I.Drink = L.Product;
		I.Freshness = T.Freshness;
		bOk = true;
		return I;
	}
	if (Stock.Amount(EIngredient::CigKofte) < P.KofteGrams * 0.6f || (P.Kind == EItemKind::Wrap && !UseStock(EIngredient::Lavash, 1.0f))) return I;
	if (L.Product == EProduct::ChipsPlate) { if (!UseStock(EIngredient::Chips, 1.0f)) return I; I.Drink = L.Product; }
	float Mass = 0.0f, Fresh = 0.0f, Qual = 0.0f, Cost = 0.0f;
	const float Err = 0.30f * (1.0f - Care);
	auto Use = [&](size_t Layer, EIngredient W, float Amount)
	{
		if (Amount <= 0.0f) return;
		const FTaken T = Stock.Take(W, Amount * std::max(0.3f, 1.0f + Err * Rng.Gauss()));
		I.Grams[Layer] = T.Amount;
		Mass += T.Amount; Fresh += T.Amount * T.Freshness; Qual += T.Amount * T.Quality; Cost += T.Cost;
	};
	Use(0, EIngredient::CigKofte, P.KofteGrams);
	for (size_t K = 0; K < NumToppings; ++K) Use(K + 1, ToppingAt(K), ToppingTarget(K, L.Toppings[K], P.ToppingScale));
	if (P.Kind == EItemKind::Wrap) UseStock(EIngredient::Paper, 1.0f);
	Book(ELedger::UsedGoods, static_cast<FYen>(std::llround(Cost)));
	auto Skill = [&](float Base) { return Clamp01(Base + 0.35f * Care + 0.08f * Rng.Gauss()); };
	I.Evenness = Skill(0.52f);
	I.Tightness = Skill(0.52f);
	I.Straightness = Skill(0.56f);
	I.Integrity = Skill(0.64f);
	I.Leak = Clamp01(0.22f - 0.18f * Care + 0.05f * Rng.Gauss());
	I.Freshness = Mass > 0.0f ? Fresh / Mass : 0.0f;
	I.IngredientQuality = Mass > 0.0f ? Qual / Mass : 0.0f;
	I.Cost = static_cast<FYen>(std::llround(Cost));
	bOk = true;
	return I;
}

void FGameSim::UpdateStaff(float Dt)
{
	if (PhaseV != EDayPhase::Open && PhaseV != EDayPhase::Closing) return;
	for (size_t Si = 0; Si < Staff.size(); ++Si)
	{
		FStaff& S = Staff[Si];
		const float Pace = Lerp(0.75f, 1.1f, S.Morale);
		if (S.Role == EStaffRole::Cleaner) { Shop.Cleanliness = Clamp01(Shop.Cleanliness + Dt * (0.0012f + 0.0030f * S.Speed) * Pace); continue; }
		if (S.Target >= 0)
		{
			S.Busy -= Dt * Pace;
			if (S.Busy > 0.0f) continue;
			FVisit* V = FindVisit(S.Target);
			S.Target = -1;
			if (!V) continue;
			if (S.Role == EStaffRole::Service)
			{
				if (V->State == EVisitState::Ordering) { if (S.Charm > 0.6f) Greet(V->Id); TakeOrder(V->Id); }
				else if (V->State == EVisitState::WantsToPay && !V->Body.IsMoving()) Pay(*V, S.Charm);
			}
			else if (V->State == EVisitState::Waiting)
				for (FOrderLine& L : V->Order.Lines)
				{
					if (L.bDelivered || !CanOffer(L.Product)) continue; // malzemesi biten satır ötekileri bekletmez
					bool bOk = false;
					const FPreparedItem I = StaffItem(L, S.Care, bOk);
					if (bOk) ApplyDelivery(*V, L, I);
					break;
				}
			continue;
		}
		for (FVisit& V : Visits)
		{
			bool bTaken = false;
			for (size_t O = 0; O < Staff.size(); ++O) if (O != Si && Staff[O].Role == S.Role && Staff[O].Target == V.Id) bTaken = true;
			if (bTaken) continue;
			if (S.Role == EStaffRole::Service && (V.State == EVisitState::Ordering || (V.State == EVisitState::WantsToPay && !V.Body.IsMoving())))
			{
				S.Target = V.Id;
				S.Busy = Lerp(4.0f, 1.6f, S.Speed);
				break;
			}
			if (S.Role == EStaffRole::Cook && V.State == EVisitState::Waiting)
			{
				for (const FOrderLine& L : V.Order.Lines)
					if (!L.bDelivered && CanOffer(L.Product)) { S.Target = V.Id; S.Busy = Info(L.Product).Kind == EItemKind::Drink ? 3.0f : Lerp(30.0f, 13.0f, S.Speed); break; }
				if (S.Target >= 0) break;
			}
		}
	}
}

// ================================================================= kayıt
template <class Ar> void FGameSim::SerializeAll(Ar& A)
{
	A & Rng & Clock & Weather & Town & Stock & Shop & Reputation & Wrap & Plate & Batch & Tray & Visits & Deliveries & Staff & Candidates & Branches & Reviews & Rivals;
	std::vector<uint8_t> Done(QuestDone.begin(), QuestDone.end());
	A & Done;
	QuestDone.assign(Done.size(), false);
	for (size_t I = 0; I < Done.size(); ++I) QuestDone[I] = Done[I] != 0;
	QuestDone.resize(static_cast<size_t>(NumQuests()), false); // yeni sürümde görev eklenirse
	A & Today & History & Stats & Cash;
	if (A.GetVersion() >= 3) A & Life;
	if (A.GetVersion() >= 4) A & Fun;
	Life.Bonds.resize(Town.Residents.size());
	A & PhaseV & Accumulator & OpenedHour & OpenHours & NextVisitId & NextGroupId & CookMass & CookFresh & CookQuality & CookCost & bLampState;
	if (A.GetVersion() >= 5) A & Home; // yeni alanlar hep sona
	if (A.IsLoading()) Home.Sanitize();
}

std::vector<uint8_t> FGameSim::Save() const
{
	FSaveArchive A = FSaveArchive::Writer(SaveVersion);
	FGameSim Copy = *this; // Serialize iki yönlü olduğu için kopya üstünde çalışır
	Copy.SerializeAll(A);
	const std::vector<uint8_t>& P = A.Bytes();
	std::vector<uint8_t> Out = {'K', 'F', 'T', 'S'};
	auto Put = [&](uint32_t V) { for (int32_t I = 0; I < 4; ++I) Out.push_back(static_cast<uint8_t>(V >> (8 * I))); };
	Put(SaveVersion);
	Put(static_cast<uint32_t>(P.size()));
	Put(Crc32(P.data(), P.size()));
	Out.insert(Out.end(), P.begin(), P.end());
	return Out;
}

bool FGameSim::Load(const std::vector<uint8_t>& Data, FGameSim& Out, std::string* Error)
{
	auto Fail = [&](const char* Why) { if (Error) *Error = Why; return false; };
	if (Data.size() < 16 || Data[0] != 'K' || Data[1] != 'F' || Data[2] != 'T' || Data[3] != 'S') return Fail("Kayıt dosyası değil");
	auto Get = [&](size_t At) { return static_cast<uint32_t>(Data[At]) | static_cast<uint32_t>(Data[At + 1]) << 8 | static_cast<uint32_t>(Data[At + 2]) << 16 | static_cast<uint32_t>(Data[At + 3]) << 24; };
	const uint32_t Version = Get(4), Size = Get(8), Crc = Get(12);
	if (Version == 0 || Version > SaveVersion) return Fail("Kayıt daha yeni bir oyun sürümünden");
	if (Size != Data.size() - 16) return Fail("Kayıt eksik ya da fazla");
	if (Crc != Crc32(Data.data() + 16, Size)) return Fail("Kayıt bozulmuş");
	FSaveArchive A = FSaveArchive::Reader(Data.data() + 16, Size, Version);
	FGameSim Fresh(1);
	Fresh.Events.clear();
	Fresh.SerializeAll(A);
	if (A.HasError() || !A.AtEnd()) return Fail("Kayıt okunamadı");
	if (Fresh.Clock.MinutesPerSecond > 1.4f) Fresh.Clock.MinutesPerSecond = FGameClock::NormalPace; // eski kayıtlar: günler üç kat hızlı geçiyordu
	Out = std::move(Fresh);
	return true;
}

uint32_t FGameSim::StateHash() const
{
	const std::vector<uint8_t> S = Save();
	return Crc32(S.data(), S.size());
}
} // namespace Kofte
