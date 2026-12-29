// Dükkân içi müşteri akışı
#include "AutoPlayer.h"
#include "Test.h"
#include <map>
#include <set>
using namespace Kofte;

static void OpenAndWait(FGameSim& G, EVisitState S, int32_t& Id)
{
	while (G.Clock.Hour() < 10.0f) G.Tick(0.1f);
	G.OpenShop();
	Id = -1;
	for (int I = 0; I < 6000 && Id < 0; ++I)
	{
		G.Tick(0.1f);
		for (FVisit& V : G.Visits) if (V.State == S) Id = V.Id;
	}
}
// Siparişi hatasız hazırlayıp teslim eder
static bool ServePerfect(FGameSim& G, int32_t Id)
{
	FAutoPlayer P;
	P.Skill = 1.09f; // el hatası sıfıra yakın
	FVisit* V = G.FindVisit(Id);
	for (size_t L = 0; L < V->Order.Lines.size(); ++L)
	{
		P.Step = 0;
		const FOrderLine Line = V->Order.Lines[L];
		const size_t Before = G.Tray.size();
		for (int I = 0; I < 40 && G.Tray.size() == Before; ++I) if (!P.Work(G, Line)) return false;
		if (G.Deliver(Id, G.Tray.size() - 1) != ECommand::Ok) return false;
		V = G.FindVisit(Id);
	}
	return true;
}

TEST(musteri, tam_akis)
{
	FGameSim G(21);
	int32_t Id;
	OpenAndWait(G, EVisitState::Ordering, Id);
	CHECK(Id > 0);
	FVisit* V = G.FindVisit(Id);
	const int32_t Rid = V->Resident;
	CHECK(!V->Order.Lines.empty() && V->Order.Total > 0);
	CHECK((V->Body.Pos - FVec2(1.6f, 3.45f)).Len() < 0.1f); // kasanın önünde
	const FYen Cash = G.Cash;
	CHECK(G.Deliver(Id, 0) == ECommand::Invalid);
	CHECK(G.TakePayment(Id) == ECommand::NotNow);           // önce sipariş
	CHECK(G.Greet(Id) == ECommand::Ok && G.Greet(Id) == ECommand::NotNow);
	CHECK(G.TakeOrder(Id) == ECommand::Ok);
	CHECK(G.TakeOrder(Id) == ECommand::NotNow);
	CHECK(ServePerfect(G, Id));
	std::set<EVisitState> Seen;
	for (int I = 0; I < 3000 && G.FindVisit(Id); ++I)
	{
		G.Tick(0.1f);
		if (FVisit* W = G.FindVisit(Id)) { Seen.insert(W->State); if (W->State == EVisitState::WantsToPay) G.TakePayment(Id); }
	}
	CHECK(Seen.count(EVisitState::WantsToPay) && Seen.count(EVisitState::Leaving));
	CHECK(G.FindVisit(Id) == nullptr);
	const FResident& R = G.Town.Residents[size_t(Rid)];
	CHECK_MSG(R.Affinity > 70.0f, "memnuniyet izi %.1f", double(R.Affinity));
	CHECK(R.Visits == 1 && R.LastVisitDay == 1);
	CHECK(G.Cash > Cash && G.Today.Served >= 1);
	CHECK(R.State != EAgentState::InShop); // sokağa döndü
}
TEST(musteri, ilk_gun_ilk_musteri_bekletmez)
{
	// Hangi mahalle kurulursa kurulsun, ilk gün dükkânı açan oyuncu boş dükkânda uzun süre beklemez
	double Worst = 0.0;
	for (uint64_t Seed = 1; Seed <= 60; ++Seed)
	{
		FGameSim G(Seed * 7919ull);
		while (G.Clock.Hour() < 8.0f) G.Tick(0.1f);
		CHECK(G.OpenShop());
		const double Opened = G.TotalMinutes();
		for (int I = 0; I < 3000 && G.Visits.empty(); ++I) G.Tick(0.1f);
		CHECK_MSG(!G.Visits.empty(), "tohum %d: 300 saniyede kimse gelmedi", int(Seed));
		Worst = std::max(Worst, G.TotalMinutes() - Opened);
	}
	CHECK_MSG(Worst < 75.0, "en uzun bekleme %.0f oyun dakikası", Worst);
	printf("      ilk müşteri en geç %.0f oyun dakikasında geldi\n", Worst);
}
TEST(musteri, ilgilenilmezse_kizar)
{
	FGameSim G(21);
	int32_t Id;
	OpenAndWait(G, EVisitState::Ordering, Id);
	const int32_t Rid = G.FindVisit(Id)->Resident;
	const float Before = G.Town.Residents[size_t(Rid)].Affinity;
	bool bAngry = false;
	for (int I = 0; I < 2500 && !bAngry; ++I) { G.Tick(0.1f); for (const FEvent& E : G.TakeEvents()) bAngry |= E.Type == EEvent::CustomerLeftAngry && E.A == Id; }
	CHECK(bAngry);
	CHECK(G.Town.Residents[size_t(Rid)].Affinity < Before - 15.0f);
	CHECK(G.Today.Angry >= 1);
}
TEST(musteri, sabir_kisilige_bagli)
{
	auto TimeToAngry = [](float Patience)
	{
		FGameSim G(21);
		for (FResident& R : G.Town.Residents) R.P.Patience = Patience;
		int32_t Id;
		OpenAndWait(G, EVisitState::Ordering, Id);
		float T = 0;
		while (G.FindVisit(Id) && G.FindVisit(Id)->State == EVisitState::Ordering && T < 400) { G.Tick(0.1f); T += 0.1f; }
		return T;
	};
	const float A = TimeToAngry(0.1f), B = TimeToAngry(0.9f);
	CHECK_MSG(B > A * 1.4f, "sabırsız %.0f sn, sabırlı %.0f sn", double(A), double(B));
}
TEST(musteri, yanlis_urun_reddedilir)
{
	FGameSim G(21);
	int32_t Id;
	OpenAndWait(G, EVisitState::Ordering, Id);
	G.TakeOrder(Id);
	FVisit* V = G.FindVisit(Id);
	EProduct Wrong = EProduct::Water;
	for (const FOrderLine& L : V->Order.Lines) if (L.Product == Wrong) Wrong = EProduct::Ayran;
	CHECK(G.GrabDrink(Wrong) == ECommand::Ok);
	const float P0 = V->Patience;
	CHECK(G.Deliver(Id, 0) == ECommand::WrongItem);
	CHECK(G.FindVisit(Id)->Patience < P0);
	CHECK(G.Tray.size() == 1); // ürün tepside kalır
}
TEST(musteri, sira_ve_koltuk_cakismaz)
{
	FGameSim G(5);
	FAutoPlayer P;
	P.Skill = 0.5f;
	int Clash = 0, Wall = 0;
	size_t Most = 0;
	const int32_t End = 7;
	while (G.Clock.Day < End)
	{
		P.Tick(G, 0.1f);
		G.Tick(0.1f);
		std::map<int32_t, int> Seats;
		Most = std::max(Most, G.Visits.size());
		for (const FVisit& V : G.Visits)
		{
			if (V.Seat >= 0 && ++Seats[V.Seat] > 1) ++Clash;
			if (V.Seat >= G.SeatCount()) ++Clash;
			const FVec2 Q = V.Body.Pos;
			if (Q.X < -4.4f || Q.X > 4.4f || Q.Y < -1.0f || Q.Y > 3.95f) ++Wall;              // duvar ve tezgâh içine giremez
			const bool bTable = std::fabs(Q.X + 3.3f) < 0.30f && (std::fabs(Q.Y - 1.05f) < 0.30f || std::fabs(Q.Y - 2.75f) < 0.30f);
			if (bTable) ++Wall;                                                             // masanın içinden geçemez
		}
	}
	CHECK_MSG(Clash == 0, "%d koltuk çakışması", Clash);
	CHECK_MSG(Wall == 0, "%d kez engelin içinde", Wall);
	CHECK(Most >= 4);
}
TEST(musteri, mudavim_ve_arkadas)
{
	FGameSim G(31);
	FAutoPlayer P;
	P.Skill = 0.95f;
	P.PlayDays(G, 21);
	int Regulars = 0;
	for (const FResident& R : G.Town.Residents) Regulars += R.bRegular;
	CHECK_MSG(Regulars >= 8, "%d müdavim", Regulars);
	CHECK(Regulars == G.Stats.Regulars);
	CHECK_MSG(G.Stats.FriendsBrought >= 5, "%d arkadaş", G.Stats.FriendsBrought);
	CHECK(!G.Reviews.empty());
	for (const FReview& R : G.Reviews) CHECK(!R.Text.empty() && R.Stars >= 1 && R.Stars <= 5);
	std::printf("    21 günde %d müdavim, %d arkadaş getirildi, itibar %.2f; son yorum: \"%s\" (%d yıldız)\n", Regulars, G.Stats.FriendsBrought, double(G.Reputation.Score()), G.Reviews.back().Text.c_str(), G.Reviews.back().Stars);
}
TEST(musteri, personel_tek_basina_yurutur)
{
	FGameSim G(13);
	G.Shop.Level = 5;
	G.Staff = G.Candidates; // aşçı, servis, temizlik
	for (FStaff& S : G.Staff) { S.Speed = 0.8f; S.Care = 0.8f; }
	while (G.Clock.Hour() < 10.0f) G.Tick(0.1f);
	G.OpenShop();
	while (G.Phase() != EDayPhase::Night) G.Tick(0.1f);
	CHECK_MSG(G.Today.Served >= 6, "%d servis", G.Today.Served);
	CHECK(G.Today.AvgSatisfaction() > 60.0f);
	CHECK(G.Shop.Cleanliness > 0.8f);
	const FYen Cash = G.Cash;
	G.EndDay();
	CHECK(G.History.back().Get(ELedger::Wages) > 30000 && G.Cash < Cash);
}
TEST(musteri, cay_ikrami_sabir_verir)
{
	FGameSim G(21);
	int32_t Id;
	OpenAndWait(G, EVisitState::Ordering, Id);
	G.TakeOrder(Id);
	CHECK(G.ServeTea(Id) == ECommand::NoStock);
	G.Stock.Add(EIngredient::Tea, 5, 1, 1, 12);
	G.FindVisit(Id)->Patience = 0.4f; // uzun beklemiş
	const float P0 = 0.4f;
	CHECK(G.ServeTea(Id) == ECommand::Ok);
	CHECK(G.FindVisit(Id)->Patience > P0 + 0.2f);
	CHECK(G.ServeTea(Id) == ECommand::NotNow);
}
