#pragma once
#include "Kofte/GameSim.h"

// Oyunu insan gibi, yalnızca oyuncunun kullanabildiği komutlarla oynayan bot.
// Skill: 0 acemi .. 1 usta. Hem denge ölçümü hem entegrasyon testi için.
struct FAutoPlayer
{
	float Skill = 0.8f;
	Kofte::FRng Rng{77, 5};
	bool bManage = true;      // stok, yükseltme, dekor kararlarını da versin
	float Busy = 0.0f;
	int32_t JobVisit = -1;
	size_t JobLine = 0;
	int Step = 0;
	int Rejected = 0;

	// Aynı çağrıda iki rastgele sayı istenmez: parametrelerin hesaplanma sırası derleyiciye göre değişir, sonuç da değişirdi
	float Hand(float Sd) { return Sd * (2.3f - 2.1f * Skill) * Rng.Gauss(); }
	float Pace() const { return Kofte::Lerp(1.9f, 0.85f, Skill); }

	void Restock(Kofte::FGameSim& G)
	{
		using namespace Kofte;
		// Son günlerin satışına göre hedef stok
		float Guests = 10.0f;
		for (size_t I = G.History.size() > 3 ? G.History.size() - 3 : 0; I < G.History.size(); ++I) Guests = std::max(Guests, static_cast<float>(G.History[I].Served) * 1.25f);
		struct FNeed { EIngredient W; float PerGuest; size_t Supplier; };
		const FNeed Needs[] = {
			{EIngredient::Lettuce, 26, 1}, {EIngredient::Parsley, 6.5f, 1}, {EIngredient::Lemon, 8, 1}, {EIngredient::Water, 0.18f, 1},
			{EIngredient::Lavash, 0.95f, 0}, {EIngredient::CigKofte, 135, 0}, {EIngredient::Pomegranate, 12, 0}, {EIngredient::HotSauce, 7, 0}, {EIngredient::Pickle, 18, 0},
			{EIngredient::Ayran, 0.35f, 0}, {EIngredient::Gazoz, 0.18f, 0}, {EIngredient::Tea, 0.3f, 0}, {EIngredient::Salgam, 0.14f, 0}, {EIngredient::Paper, 1.0f, 0}, {EIngredient::TakeawayBag, 0.6f, 0},
			{EIngredient::Chips, 0.16f, 0}, {EIngredient::Gummies, 0.16f, 0}, {EIngredient::SushiBox, 0.11f, 1}};
		std::array<std::vector<FBasketLine>, 3> B;
		for (const FNeed& N : Needs)
		{
			if (N.W == EIngredient::Salgam && G.Shop.Level < 3) continue;
			if ((N.W == EIngredient::Gazoz || N.W == EIngredient::Tea) && G.Shop.Level < 2) continue;
			float Pending = 0.0f;
			for (const FDelivery& D : G.Deliveries) for (const FBasketLine& L : D.Lines) if (L.What == N.W) Pending += L.Amount;
			const float Want = N.PerGuest * Guests * (Info(N.W).ShelfHours > 100.0f ? 2.2f : 1.15f);
			const float Need = Want - G.Stock.Amount(N.W) * G.Stock.Freshness(N.W) - Pending;
			if (Need <= 0.0f) continue;
			const float Pack = Info(N.W).PackSize;
			B[N.Supplier].push_back({N.W, std::ceil(Need / Pack) * Pack});
		}
		for (size_t S = 0; S < 3; ++S) if (!B[S].empty()) G.OrderSupplies(S, B[S]);
	}

	void Invest(Kofte::FGameSim& G)
	{
		using namespace Kofte;
		const FYen Reserve = 45000;
		if (G.Clock.Day == 2) G.StartCampaign(ECampaign::Flyer);
		if (G.Clock.Day % 9 == 0) G.StartCampaign(ECampaign::SocialMedia);
		for (size_t D = 0; D < NumDecor; ++D) if (!G.Shop.Decor[D] && G.Cash > Info(static_cast<EDecor>(D)).Cost * 3 + Reserve) { G.BuyDecor(static_cast<EDecor>(D)); break; }
		for (EUpgrade U : {EUpgrade::Fridge, EUpgrade::Sign, EUpgrade::Seats, EUpgrade::Speaker, EUpgrade::Counter, EUpgrade::Register, EUpgrade::AirCon, EUpgrade::Dishwasher})
		{
			const int32_t L = G.Shop.Upgrade(U);
			if (L < Info(U).MaxLevel && G.Cash > Info(U).Cost[static_cast<size_t>(L)] + Reserve && G.BuyUpgrade(U) == ECommand::Ok) break;
		}
		if (G.Staff.empty() && G.Shop.Level >= 3 && G.Cash > 200000 && Skill < 0.95f) G.Hire(1); // servis elemanı
	}

	// Bir satırı baştan sona hazırlar; her çağrı tek bir el hareketi, süresi Busy'ye yazılır.
	bool Work(Kofte::FGameSim& G, const Kofte::FOrderLine& L)
	{
		using namespace Kofte;
		const FProductInfo& P = Info(L.Product);
		if (P.Kind == EItemKind::Drink) { Busy = 1.6f * Pace(); return G.GrabDrink(L.Product) == ECommand::Ok; }
		if (P.Kind == EItemKind::Plate)
		{
			if (Step == 0) { if (G.PlateStart() != ECookResult::Ok) return false; Busy = 0.6f * Pace(); ++Step; return true; }
			if (Step <= 6) { const float Size = 1.0f + Hand(0.10f), Grip = 0.6f + Hand(0.12f); if (G.PlatePiece(P.KofteGrams / 6.0f * Size, Grip) != ECookResult::Ok) return false; Busy = 0.9f * Pace(); ++Step; return true; }
			const size_t K = static_cast<size_t>(Step - 7);
			if (K < NumToppings) { if (L.Toppings[K] != EAmount::None) { G.PlateTopping(ToppingAt(K), ToppingTarget(K, L.Toppings[K], P.ToppingScale) * (1.0f + Hand(0.18f))); Busy = 0.7f * Pace(); } ++Step; return true; }
			if (L.Product == EProduct::ChipsPlate && !G.Plate.HasChips()) { Busy = 0.8f * Pace(); return G.PlateTopping(EIngredient::Chips, 1.0f) == ECookResult::Ok; }
			Busy = 0.8f * Pace();
			return G.PlateFinish() == ECookResult::Ok;
		}
		if (Step == 0) { if (G.CookLavash() != ECookResult::Ok) return false; Busy = 0.9f * Pace(); ++Step; return true; }
		if (Step <= 4) // dört parça köfteyi boydan boya diz
		{
			const float X = -8.4f + 5.6f * static_cast<float>(Step - 1) + Hand(1.2f);
			const float Y = -2.0f + Hand(1.0f), Size = 1.0f + Hand(0.12f);
			if (G.CookKofte(X, Y, P.KofteGrams / 4.0f * Size) != ECookResult::Ok) return false;
			Busy = 0.6f * Pace(); ++Step; return true;
		}
		if (Step <= 7) { for (int I = 0; I < 2; ++I) { const float Y0 = Hand(0.5f), Y1 = Hand(0.5f), Push = Hand(0.1f); G.Wrap.Spread(-10.5f, -2.0f + Y0, 10.5f, -2.0f + Y1, 0.75f + Push); G.Wrap.Spread(10.5f, -2.0f, -10.5f, -2.0f, 0.75f); } Busy = 0.7f * Pace(); ++Step; return true; }
		const size_t K = static_cast<size_t>(Step - 8);
		if (K < NumToppings)
		{
			++Step;
			if (L.Toppings[K] == EAmount::None) return true;
			const EIngredient W = ToppingAt(K);
			const float Target = ToppingTarget(K, L.Toppings[K], P.ToppingScale) * (1.0f + Hand(0.20f));
			const bool bPour = W == EIngredient::Lemon || W == EIngredient::Pomegranate || W == EIngredient::HotSauce;
			for (int I = 0; I < 5; ++I)
			{
				const float X = -8.0f + 4.0f * static_cast<float>(I);
				if (bPour) G.CookPour(W, X, -1.5f + Hand(0.8f), Target / 5.0f); else G.CookSprinkle(W, X, -1.8f + Hand(0.8f), Target / 5.0f);
			}
			Busy = 0.8f * Pace();
			return true;
		}
		if (Step == 14)
		{
			G.Wrap.FoldSides(Skill > 0.35f ? 1.0f : 0.4f);
			const float Press = 0.62f + Hand(0.14f);
			ECookResult R = ECookResult::Ok;
			for (int I = 0; I < 12 && R == ECookResult::Ok && G.Wrap.Stage() != EWrapStage::Rolled; ++I) { const float Turn = 0.09f + 0.02f * Rng.Unit(), Drift = Hand(0.35f); R = G.Wrap.Roll(Turn, Drift, Press, 0.1f); }
			Busy = 1.6f * Pace();
			if (R == ECookResult::Torn) { G.CookDiscard(); Step = 0; return true; } // baştan
			++Step;
			return R == ECookResult::Ok;
		}
		Busy = 0.8f * Pace();
		return G.CookPack(L.Packaging) == ECookResult::Ok;
	}

	void Tick(Kofte::FGameSim& G, float Dt)
	{
		using namespace Kofte;
		if (G.Phase() == EDayPhase::Morning)
		{
			if (G.Clock.Hour() >= 9.8f) G.OpenShop();
			return;
		}
		if (G.Phase() == EDayPhase::Night)
		{
			if (bManage) { Restock(G); Invest(G); }
			G.Clean(1.0f); G.Clean(1.0f); G.Clean(1.0f);
			G.EndDay();
			JobVisit = -1; Step = 0; Busy = 0.0f;
			return;
		}
		Busy -= Dt;
		if (Busy > 0.0f) return;
		// 1) elimdeki işi bitir
		if (JobVisit >= 0)
		{
			FVisit* V = G.FindVisit(JobVisit);
			if (!V || V->State != EVisitState::Waiting || JobLine >= V->Order.Lines.size() || V->Order.Lines[JobLine].bDelivered) { G.CookDiscard(); JobVisit = -1; Step = 0; return; }
			const size_t Before = G.Tray.size();
			const FOrderLine Line = V->Order.Lines[JobLine];
			if (!Work(G, Line)) { G.CookDiscard(); JobVisit = -1; Step = 0; Busy = 1.0f; return; }
			if (G.Tray.size() > Before)
			{
				if (G.Deliver(JobVisit, G.Tray.size() - 1) != ECommand::Ok) ++Rejected;
				Busy += 1.4f * Pace(); // yürüyüp teslim
				JobVisit = -1; Step = 0;
			}
			return;
		}
		// 2) kasada bekleyen
		for (FVisit& V : G.Visits)
			if (V.State == EVisitState::Ordering) { if (Skill > 0.5f) G.Greet(V.Id); G.TakeOrder(V.Id); Busy = 2.0f * Pace(); return; }
		for (FVisit& V : G.Visits)
			if (V.State == EVisitState::WantsToPay && G.TakePayment(V.Id) == ECommand::Ok) { Busy = 1.6f * Pace(); return; }
		// 3) en eski bekleyen siparişe başla
		for (FVisit& V : G.Visits)
			if (V.State == EVisitState::Waiting)
				for (size_t I = 0; I < V.Order.Lines.size(); ++I)
					if (!V.Order.Lines[I].bDelivered) { JobVisit = V.Id; JobLine = I; Step = 0; Busy = 0.4f; return; }
		if (G.Shop.Cleanliness < 0.75f) { G.Clean(0.5f + 0.5f * Skill); Busy = 3.0f * Pace(); }
	}

	void PlayDays(Kofte::FGameSim& G, int Days, float Dt = 0.1f)
	{
		const int32_t End = G.Clock.Day + Days;
		for (int Guard = 0; G.Clock.Day < End && Guard < 4000000; ++Guard) { Tick(G, Dt); G.Tick(Dt); }
	}
};
