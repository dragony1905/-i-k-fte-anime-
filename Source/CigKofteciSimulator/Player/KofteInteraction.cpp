#include "Player/KofteInteraction.h"
#include "Audio/KofteAudio.h"
#include "Core/KofteGameSubsystem.h"
#include "People/KofteCrowd.h"
#include "People/KoftePerson.h"
#include "Player/KofteCharacter.h"
#include "Player/KofteController.h"
#include "World/KoftePlayground.h"
#include "World/KofteBuskers.h"
#include "World/KofteCasino.h"
#include "World/KofteFootball.h"
#include "World/KofteInterior.h"
#include "World/KofteParticles.h"
#include "World/KofteShop.h"
#include "World/KofteStreet.h"
#include "World/KofteBeach.h"
#include "World/KofteRail.h"
#include "World/KofteVehicles.h"
#include "Engine/World.h"
#include "EngineUtils.h"

using namespace Kofte;

UKofteInteraction::UKofteInteraction() { PrimaryComponentTick.bCanEverTick = true; }
AKofteController* UKofteInteraction::Owner() const { return Cast<AKofteController>(GetOwner()); }

namespace
{
template <class T> T* First(UWorld* World) { for (TActorIterator<T> It(World); It; ++It) return *It; return nullptr; }

// Tepsideki hangi ürün bu müşterinin siparişine en iyi uyuyor? Yoksa -1. Fit: isteğe uyumu, 0..1
int32 MatchTray(const FGameSim& S, const FVisit& V, float& Fit)
{
	int32 Best = -1;
	Fit = 0.0f;
	const FPersonality& P = S.Town.Residents[static_cast<size_t>(V.Resident)].P;
	for (size_t I = 0; I < S.Tray.size(); ++I)
	{
		for (const FOrderLine& L : V.Order.Lines)
		{
			if (L.bDelivered || !ItemMatches(L, S.Tray[I])) continue;
			const float F = ScoreItem(L, S.Tray[I], P).Accuracy;
			if (Best < 0 || F > Fit) { Best = static_cast<int32>(I); Fit = F; }
		}
	}
	return Best;
}
} // namespace

void UKofteInteraction::Scan()
{
	Found.Reset();
	AKofteController* PC = Owner();
	AKofteCharacter* Hero = PC ? PC->Hero() : nullptr;
	UKofteGameSubsystem* Game = PC ? PC->Game() : nullptr;
	const AKoftePlayground* Yard = AKoftePlayground::Get(this);
	const AKofteVehicles* Garage = AKofteVehicles::Get(this);
	if (Hero && PC->Mode() == EKofteMode::Play && Garage && Garage->IsDriving()) // sürerken: korna; yavaşlayınca inmek
	{
		const FVector At = Hero->GetActorLocation();
		if (Garage->CanLeave()) Offer(EKofteUse::LeaveRide, 0, At, 100.0, 1.0, INVTEXT("İn"), FText::GetEmpty(), "kapi_acik");
		Offer(EKofteUse::Horn, 1, At, 100.0, 1.6, Garage->Kind() == ERide::Car ? INVTEXT("Korna") : INVTEXT("Zil"), INVTEXT("Boşluk: el freni"), "bilgi");
		Rank();
		return;
	}
	const AKofteBeach* Beach = AKofteBeach::Get(this);
	if (Hero && PC->Mode() == EKofteMode::Play && Beach && Beach->IsLounging())
	{
		Offer(EKofteUse::LoungeUp, 0, Hero->GetActorLocation(), 100.0, 1.0, INVTEXT("Kalk"), INVTEXT("Dalgaları dinle"), "yukari");
		return;
	}
	if (Hero && PC->Mode() == EKofteMode::Play && Yard && Yard->IsRiding()) // salıncakta: tek iş inmek
	{
		if (Yard->Swinging()) Offer(EKofteUse::GetOff, 0, Hero->GetActorLocation(), 100.0, 1.0, INVTEXT("Atla"), INVTEXT("Öne giderken ileri, geri giderken geri bas: yükselirsin"), "yukari");
		return;
	}
	// Elinde yalnız çay varsa oturduğu yerde de içebilir
	const bool bMyTea = Hero && Game && Game->HasGame() && PC->Mode() == EKofteMode::Play && !Hero->IsDrinkingTea() && Game->Sim().Tray.size() == 1 && Game->Sim().Tray[0].Kind == EItemKind::Drink && Game->Sim().Tray[0].Drink == EProduct::Tea;
	if (bMyTea && Hero->Stance() == EKofteStance::Seated) { Offer(EKofteUse::DrinkTea, 0, Hero->GetActorLocation(), 100.0, 1.0, INVTEXT("Çayını iç"), INVTEXT("Enerjini doldurur, elin çabuklaşır"), "cay"); return; }
	if (!Hero || !Game || !Game->HasGame() || PC->Mode() != EKofteMode::Play || Hero->Stance() != EKofteStance::Free || Hero->IsPetting()) return;
	FGameSim& S = Game->Sim();
	const FVector Me = Hero->GetActorLocation();
	const AKofteCrowd* Crowd = First<AKofteCrowd>(GetWorld());
	const AKofteShop* Shop = First<AKofteShop>(GetWorld());

	if (PC->Passing()) return;
	if (Yard && Yard->HasBall()) // elde top varken: şut ya da bırakma
	{
		if (Yard->Aiming()) Offer(EKofteUse::Shoot, 1, Me, 100.0, 1.0, INVTEXT("Bırak!"), INVTEXT("Çizgi yeşildeyken bas"), "yukari");
		else if (Yard->CanShoot()) Offer(EKofteUse::Aim, 0, Me, 100.0, 1.0, INVTEXT("Şut at"), INVTEXT("Potaya bak, güç göstergesi başlar"), "yukari");
		Offer(EKofteUse::DropBall, 2, Me, 100.0, 1.6, INVTEXT("Topu bırak"), FText::GetEmpty(), "kapat");
		Rank();
		return;
	}
	if (const AKofteInterior* In = AKofteInterior::Get(this); In && In->Inside()) { In->IsHome() ? ScanHome(*In) : ScanStore(*In); Rank(); return; }
	auto Add = [this](EKofteUse Use, int32 Id, const FVector& At, double Radius, double Bias, const FText& Title, const FText& Detail, FName Icon, int32 Extra = 0, float Yaw = 0.0f) { Offer(Use, Id, At, Radius, Bias, Title, Detail, Icon, Extra, Yaw); };

	// --- müşteriler
	const bool bAtCounter = Shop && Shop->GetLayout().Point(TEXT("register")) && FVector::Dist2D(Me, Shop->GetLayout().Point(TEXT("register"))->Stand) < 170.0;
	const double Guest = bAtCounter ? 0.5 : 1.0; // tezgâhta bekleyen müşteri telefondan, dolaptan önce gelir
	for (const FVisit& V : S.Visits)
	{
		const FResident& R = S.Town.Residents[static_cast<size_t>(V.Resident)];
		const AKoftePerson* P = Crowd ? Crowd->Find(V.Resident) : nullptr;
		const FVector At = P ? P->GetActorLocation() : KofteUE::ToUE(V.Body.Pos + FVec2(0, 5.8f), 1.0);
		const FText Name = KofteUE::Txt(R.Name);
		const double Reach = bAtCounter ? 330.0 : 215.0;
		switch (S.CanTakeOrder(V) ? EVisitState::Ordering : V.State)
		{
		case EVisitState::Ordering: Add(EKofteUse::TakeOrder, V.Id, At, Reach, 0.35 * Guest, INVTEXT("Siparişi al"), Name, "liste"); break;
		case EVisitState::WantsToPay: Add(EKofteUse::Pay, V.Id, At, Reach, 0.28 * Guest, INVTEXT("Hesabı al"), FText::Format(INVTEXT("{0} · {1}"), Name, KofteUE::YenText(V.Order.Total)), "para"); break;
		case EVisitState::Waiting:
		{
			float Fit = 0.0f;
			const int32 I = MatchTray(S, V, Fit); // elde sipariş varken önce teslim önerilir; iki kişi aynı ürünü bekliyorsa isteğine en çok uyan
			if (I >= 0) Add(EKofteUse::Deliver, V.Id, At, Reach, 0.2 * (3.0 - 2.0 * Fit), INVTEXT("Teslim et"), Name, "servis", I);
			else if (!V.bGotTea && V.Patience < 0.75f && S.Stock.Amount(EIngredient::Tea) >= 1.0f) Add(EKofteUse::OfferTea, V.Id, At, Reach, 0.9 * Guest, INVTEXT("Çay ikram et"), Name, "cay");
			break;
		}
		case EVisitState::Reading: case EVisitState::Queuing:
			if (!V.bGreeted) Add(EKofteUse::Greet, V.Id, At, Reach, 0.8 * Guest, INVTEXT("Karşıla"), Name, "el");
			break;
		default: break;
		}
	}

	if (bMyTea) Offer(EKofteUse::DrinkTea, 0, Me, 100.0, 2.2, INVTEXT("Çayını iç"), INVTEXT("Enerjini doldurur, elin çabuklaşır"), "cay"); // teslim ve tezgâh önce gelir

	// --- dükkândaki noktalar
	const bool bServing = Found.ContainsByPredicate([](const FKofteTarget& T) { return T.Use == EKofteUse::Deliver; }); // elde sahibi belli ürün varken tezgâh ikinci sıraya iner
	if (Shop)
	{
		for (const FKoftePoint& P : Shop->GetLayout().Points)
		{
			if (!KofteTagVisible(P.Tag, S.Shop)) continue;
			const double Reach = 105.0;
			const FVector& At = P.Stand;
			const float Left = S.Stock.Amount(EIngredient::CigKofte);
			if (P.Kind == TEXT("wrap")) Add(EKofteUse::Wrap, 0, At, Reach, bServing ? 1.6 : 0.7, INVTEXT("Tezgâha geç"), Left < 25.0f ? INVTEXT("Köfte tepsileri boş: önce yoğur") : FText::Format(INVTEXT("Tepsilerde {0} kg çiğ köfte"), KofteUE::Dec(Left / 1000.0f, 1)), "durum");
			else if (P.Kind == TEXT("knead")) Add(EKofteUse::Knead, 0, At, Reach, 0.95, INVTEXT("Köfte yoğur"), FText::Format(INVTEXT("Harç: {0} g"), KofteUE::Num(FMath::RoundToInt(S.Stock.Amount(EIngredient::KofteMix)))), "yogur");
			else if (P.Kind == TEXT("tea")) Add(EKofteUse::TeaPot, 0, At, Reach, 0.95, INVTEXT("Çay doldur"), S.Stock.Amount(EIngredient::Tea) >= 1.0f ? FText::Format(INVTEXT("{0} bardaklık çay var"), KofteUE::Num(FMath::FloorToInt(S.Stock.Amount(EIngredient::Tea)))) : INVTEXT("Çay kalmadı, telefondan sipariş ver"), "cay");
			else if (P.Id == TEXT("fridge_drink")) Add(EKofteUse::Drinks, 0, At, Reach, 0.8, INVTEXT("Dolaptan al"), FText::GetEmpty(), "dolap");
			else if (P.Kind == TEXT("storage") || P.Id == TEXT("fridge_food")) Add(EKofteUse::Storage, 0, At, Reach, 1.05, INVTEXT("Depoya bak"), FText::GetEmpty(), "paket");
			else if (P.Kind == TEXT("computer")) Add(EKofteUse::Office, 0, At, Reach, 0.9, INVTEXT("İşletme ekranı"), FText::GetEmpty(), "gosterge");
			else if (P.Kind == TEXT("phone")) Add(EKofteUse::Supplier, 0, At, 90.0, 1.25, INVTEXT("Tedarikçiyi ara"), FText::GetEmpty(), "kamyon");
			else if (P.Kind == TEXT("waste") && !S.Tray.empty()) Add(EKofteUse::Trash, 0, At, 95.0, 1.3, INVTEXT("Tepsidekini çöpe at"), FText::GetEmpty(), "cop");
			else if (P.Kind == TEXT("sink") && S.Shop.Cleanliness < 0.97f) Add(EKofteUse::Clean, 0, At, Reach, 0.95, INVTEXT("Temizlik yap (basılı tut)"), FText::Format(INVTEXT("Temizlik %{0}"), KofteUE::Num(FMath::RoundToInt(S.Shop.Cleanliness * 100.0f))), "supur");
			else if (P.Kind == TEXT("locker") && S.Phase() == EDayPhase::Night) Add(EKofteUse::Sleep, 0, At, Reach, 0.6, INVTEXT("Günü bitir"), INVTEXT("Eve git ve uyu"), "yatak");
		}
		const FVector Door = KofteUE::ToUE(FVec2(0.0f, 5.8f), 1.0);
		if (S.Phase() == EDayPhase::Morning)
		{
			if (S.Clock.Hour() >= 8.0f) Add(EKofteUse::OpenShop, 0, Door, 260.0, 0.3, INVTEXT("Dükkânı aç"), INVTEXT("Müşteriler gelmeye başlar"), "kapi_acik");
		}
		else if (S.Phase() == EDayPhase::Open) Add(EKofteUse::CloseShop, 0, Door, 120.0, 1.6, INVTEXT("Dükkânı kapat"), FText::GetEmpty(), "kapi_kapali");
		if (S.Phase() == EDayPhase::Night) Add(EKofteUse::Sleep, 0, Door, 220.0, 0.8, INVTEXT("Günü bitir"), INVTEXT("Kepengi indir, eve git"), "yatak");
		// boş sandalyeler
		for (int32 I = 0; I < Shop->GetLayout().Seats.Num() && I < S.SeatCount(); ++I)
		{
			bool bTaken = false;
			for (const FVisit& V : S.Visits) bTaken |= V.Seat == I;
			const FKofteSeat& Seat = Shop->GetLayout().Seats[I];
			if (!bTaken) Add(EKofteUse::Sit, I, Seat.Pos, 85.0, 1.7, INVTEXT("Otur"), FText::GetEmpty(), "koltuk", 0, Seat.Yaw);
		}
	}

	// --- sokak
	if (Crowd)
	{
		for (const AKoftePerson* P : Crowd->People())
		{
			if (!P || P->Key < 0 || P->Key >= AKofteCrowd::StaffKey) continue;
			const FResident& R = S.Town.Residents[static_cast<size_t>(P->Key)];
			if (R.State == EAgentState::InShop) continue;
			Add(EKofteUse::Talk, P->Key, P->GetActorLocation(), 190.0, 1.0, INVTEXT("Konuş"), KofteUE::Txt(R.Name), "sohbet");
		}
		FVector CatAt;
		const int32 Cat = Crowd->NearestCat(Me, 130.0f, CatAt);
		if (Cat >= 0) Add(EKofteUse::Cat, Cat, CatAt, 130.0, 0.8, INVTEXT("Kediyi sev"), FText::GetEmpty(), "kedi");
		if (Cat >= 0 && S.Life.Bag[Idx(EGood::CatFood)] > 0) Add(EKofteUse::Feed, Cat, CatAt, 130.0, 1.1, INVTEXT("Mama ver"), FText::Format(INVTEXT("Çantanda {0} kutu var"), KofteUE::Num(S.Life.Bag[Idx(EGood::CatFood)])), "kedi");
	}
	for (TActorIterator<AKofteSet> Set(GetWorld()); Set; ++Set) // mahalle ve kurulu bölgeler
	{
		if (Set->IsA<AKofteShop>()) continue;
		for (const FKofteItem& I : Set->GetLayout().Items)
		{
			const FVector At = I.Transform.GetLocation();
			if (I.Mesh == "SM_Sadirvan") // çevresindeki en yakın musluk
			{
				const FVector Way = (Me - At).GetSafeNormal2D();
				Add(EKofteUse::Wash, 0, At + Way * 215.0, 160.0, 0.9, INVTEXT("Elini yüzünü yıka"), INVTEXT("Şadırvan"), "damla");
				continue;
			}
			if (FVector::DistSquared2D(At, Me) > 22500.0) continue;
			if (I.Mesh == "SM_BenchWood" || I.Mesh == "SM_BenchPark" || I.Mesh == "SM_StationBench")
			{
				// İki kişilik: yakın olan boş yer. Komşu oturuyorsa öteki yer, ikisi de doluysa öneri yok
				const FVector Along = I.Transform.GetRotation().RotateVector(FVector::ForwardVector) * 36.0 * I.Transform.GetScale3D().X, Fore = I.Transform.GetRotation().RotateVector(FVector::RightVector);
				FVector Best = FVector::ZeroVector;
				double Near = 1.0e9;
				for (const double Side : {-1.0, 1.0})
				{
					const FVector Spot = At + Along * Side + Fore * 3.0;
					bool bTaken = false;
					if (Crowd) for (const AKoftePerson* P : Crowd->People()) bTaken |= P && P->Key >= 0 && FVector::Dist2D(P->GetActorLocation(), Spot + Fore * 37.0) < 45.0;
					const double D = FVector::DistSquared2D(Spot, Me);
					if (!bTaken && D < Near) { Near = D; Best = Spot; }
				}
				if (Near < 1.0e9) Add(EKofteUse::Sit, -1, Best, 120.0, 1.2, INVTEXT("Otur"), FText::GetEmpty(), "koltuk", 0, static_cast<float>(-I.Transform.Rotator().Yaw));
			}
			else if (I.Mesh == "SM_Simitci")
			{
				if (S.IsSnackCartOpen()) Add(EKofteUse::Snack, 0, At, 150.0, 0.8, FText::Format(INVTEXT("Simit al · {0}"), KofteUE::YenText(FGameSim::SnackPrice)), INVTEXT("Bir saat elin daha çabuk"), "ekmek");
				else Add(EKofteUse::Snack, 0, At, 150.0, 1.4, INVTEXT("Simitçi kapalı"), INVTEXT("08.00-19.00"), "ekmek");
			}
			else if (I.Mesh == "SM_DondurmaArabasi" || I.Mesh == "SM_SahilBufe") // sahil: dondurma, simitçinin kuralıyla
			{
				const FVector Desk = I.Mesh == "SM_SahilBufe" ? At + I.Transform.GetRotation().RotateVector(FVector(0, 190, 0)) : At;
				Add(EKofteUse::Snack, 1, Desk, 170.0, S.IsSnackCartOpen() ? 0.8 : 1.4, S.IsSnackCartOpen() ? FText::Format(INVTEXT("Dondurma al · {0}"), KofteUE::YenText(FGameSim::SnackPrice)) : INVTEXT("Dondurmacı kapalı"), S.IsSnackCartOpen() ? INVTEXT("Bir saat elin daha çabuk") : INVTEXT("08.00-19.00"), "kalp");
			}
			else if (I.Mesh == "SM_DrinkFountain") Add(EKofteUse::Drink, 0, At, 130.0, 0.95, INVTEXT("Su iç"), INVTEXT("Park çeşmesi"), "damla");
			else if (I.Mesh == "SM_OfferBox") Add(EKofteUse::Shrine, 0, At, 150.0, 0.7, INVTEXT("Dua et"), INVTEXT("Küçük tapınak"), "tapinak");
		}
	}
	if (Beach)
	{
		FVector At;
		if (Beach->Playing())
		{
			Add(EKofteUse::VolleyHit, 0, Me, 100.0, 1.4, INVTEXT("Vur!"), INVTEXT("İşaretli yere koş, top inerken bas"), "yukari");
			Add(EKofteUse::VolleyStop, 0, Me, 100.0, 0.3, INVTEXT("Maçı bırak"), FText::GetEmpty(), "kapat");
		}
		else if (Beach->VolleyNear(Me)) Add(EKofteUse::VolleyPlay, 0, Me, 100.0, 0.9, INVTEXT("Plaj voleybolu oyna"), INVTEXT("5 sayı alan kazanır"), "yildiz_dolu");
		if (const int32 Bed = Beach->LoungerNear(Me, At); Bed >= 0) Add(EKofteUse::Lounge, Bed, At, 170.0, 0.8, INVTEXT("Şezlonga uzan"), FText::GetEmpty(), "yatak");
		if (FSwim::CanEnter(KofteUE::FromUE(Me)) && Beach->IsReady()) Add(EKofteUse::Swim, 0, Me, 100.0, 0.85, INVTEXT("Denize gir"), INVTEXT("Shift: hızlı yüz; kıyıya yüzünce çıkarsın"), "su");
	}
	if (const AKofteFootball* Pitch = AKofteFootball::Get(this))
	{
		FVector BallAt;
		if (Pitch->Aiming()) Add(EKofteUse::Kick, 0, Me, 100.0, 1.4, INVTEXT("Vur!"), INVTEXT("Az güç yerden, çok güç üstten gider"), "yukari");
		else if (Pitch->BallNear(Me, BallAt)) Add(EKofteUse::KickAim, 0, BallAt, 180.0, 0.9, INVTEXT("Şut çek"), Pitch->Scored() > 0 ? FText::Format(INVTEXT("Toplam {0} gol"), KofteUE::Num(Pitch->Scored())) : INVTEXT("Koşarak da sürebilirsin"), "yukari");
	}
	if (Yard)
	{
		FVector BallAt;
		if (Yard->BallNear(Me, BallAt)) Add(EKofteUse::TakeBall, 0, BallAt, 150.0, 0.6, INVTEXT("Topu al"), Yard->Score() > 0 ? FText::Format(INVTEXT("Toplam sayın: {0}"), KofteUE::Num(Yard->Score())) : INVTEXT("Basketbol"), "yildiz");
		TArray<AKoftePlayground::FSpot> Toys;
		Yard->Near(Me, Toys);
		for (const AKoftePlayground::FSpot& P : Toys)
			P.bSlide ? Add(EKofteUse::Slide, P.Id, P.At, 125.0, 0.8, INVTEXT("Kaydıraktan kay"), FText::GetEmpty(), "ruzgar") : Add(EKofteUse::Swing, P.Id, P.At, 120.0, 0.85, INVTEXT("Salıncağa bin"), INVTEXT("İleri ve geri basarak hızlan"), "ruzgar");
	}
	// --- paylaşımlı otomobil ve oyuncunun bisikleti
	if (Garage)
	{
		FVector RideAt;
		const int32 Id = Garage->Near(Me, RideAt);
		if (Id >= 0 && Garage->KindOf(Id) == ERide::Car) Add(EKofteUse::Drive, Id, RideAt, 260.0, 0.8, INVTEXT("Otomobili sür"), Garage->IsPaid(S.Clock.Day) ? INVTEXT("Bugünkü kirası ödendi") : FText::Format(INVTEXT("Paylaşımlı araç · günlük {0}"), KofteUE::YenText(CarRent)), "kamyon");
		if (Id >= 0 && Garage->Dent(Id) > 0.05f) Add(EKofteUse::Mend, Id, RideAt, 260.0, 1.0, INVTEXT("Otomobili onart"), FText::Format(INVTEXT("Hasar %{0} · {1}"), KofteUE::Num(Garage->Dent(Id) * 100.0f), KofteUE::YenText(RepairPrice(Garage->Dent(Id)))), "ayar");
		else if (Id >= 0) Add(EKofteUse::Drive, Id, RideAt, 170.0, 0.85, INVTEXT("Bisiklete bin"), INVTEXT("Senin bisikletin"), "ruzgar");
	}
	// --- otobüs durağı: halka hattın iki komşu durağı
	for (int32 I = 0, N = static_cast<int32>(BusStops().size()); I < N; ++I)
	{
		const FVector At = KofteUE::ToUE(BusStops()[static_cast<size_t>(I)].At, 0.12);
		if (FVector::DistSquared2D(At, Me) > FMath::Square(260.0)) continue;
		for (int32 D = 0; D < 2; ++D)
		{
			const int32 To = (I + (D == 0 ? 1 : N - 1)) % N;
			Add(EKofteUse::Bus, To, At + FVector(D * 30.0, 0, 90.0), 230.0, 0.75 - 0.1 * D, FText::Format(INVTEXT("Otobüs: {0}"), KofteUE::Txt(BusStops()[static_cast<size_t>(To)].NameTr)), IsBusRunning(S.Clock.Hour()) ? KofteUE::YenText(BusFare) : INVTEXT("Seferler 06.00-23.00"), "kamyon");
		}
	}
	// --- peron: tren kapıdayken binilir, yoksa tarife görünür
	if (const int32 Stop = AKofteRail::PlatformAt(Me); Stop >= 0)
	{
		const FRailStop& R = RailStop(Stop);
		const FVec2 P = KofteUE::FromUE(Me);
		const FVector Side = KofteUE::ToUE(FVec2(P.X, R.TrackY - 1.6f), R.RailZ + 2.1);
		if (S.Town.TrainAt(Stop).IsBoarding(R)) Add(EKofteUse::Train, Stop, Side, 330.0, 0.5, FText::Format(INVTEXT("Trene bin: {0}"), KofteUE::Txt(RailStop(1 - Stop).NameTr)), KofteUE::YenText(TrainFare), "kapi_acik");
		else Add(EKofteUse::TrainInfo, Stop, Side, 330.0, 1.6, AKofteRail::NextTrain(S, Stop), FText::Format(INVTEXT("Yön: {0} · {1}"), KofteUE::Txt(RailStop(1 - Stop).NameTr), KofteUE::YenText(TrainFare)), "saat");
	}
	// --- sokak müzisyeni
	if (const AKofteBuskers* Band = AKofteBuskers::Get(this); Band && Band->Gig() >= 0)
	{
		const FMusicianInfo& M = FStreetMusic::Info(static_cast<size_t>(Band->Who()));
		for (int32 I = 0; I < 2; ++I) // 100 ve 500 yen; cebinde yoksa önerilmez
		{
			const FYen Yen = FStreetMusic::Tips[static_cast<size_t>(I)];
			if (S.Cash >= Yen) Add(EKofteUse::Tip, Band->Who(), Band->BoxAt(), 190.0, 0.8 + 0.2 * I, FText::Format(INVTEXT("Bahşiş ver · {0}"), KofteUE::YenText(Yen)), FText::Format(INVTEXT("{0}, {1}"), KofteUE::Txt(M.Name), KofteUE::Txt(M.InstrumentTr)), "para", static_cast<int32>(Yen));
		}
	}
	// --- oyuncunun evi: Hoşino Heights'ın kapısı
	{
		FVector At;
		float Yaw = 0.0f;
		if (AKofteInterior::HomeDoor(At, Yaw))
		{
			const FVector Knob = At + FRotator(0, Yaw, 0).Vector() * 40.0;
			if (S.Home.bOwned) Add(EKofteUse::HomeDoor, 0, Knob, 175.0, 0.85, INVTEXT("Eve gir"), INVTEXT("Senin dairen"), "ev");
			else Add(EKofteUse::HomeEdit, 0, Knob, 160.0, 1.3, INVTEXT("Satılık daire"), FText::Format(INVTEXT("Hoşino Heights · {0}"), KofteUE::YenText(FHome::Price)), "ev");
		}
	}
	// --- komşu dükkânların kapıları
	for (size_t I = 0; I < NumStores; ++I)
	{
		const EStore V = static_cast<EStore>(I);
		FVector At;
		float Yaw = 0.0f;
		if (!AKofteInterior::Door(V, At, Yaw)) continue;
		const FText Sign = FText::Format(INVTEXT("{0} · {1}"), KofteUE::Txt(Info(V).NameTr), AKofteInterior::Hours(V));
		if (V == EStore::Bar && !S.Life.bBarFound) // kapı duvarın parçası gibi durur: ancak dibine gelen fark eder
		{
			Add(EKofteUse::EnterStore, static_cast<int32>(I), At + FRotator(0, Yaw, 0).Vector() * 40.0, 130.0, 0.95, S.IsStoreOpen(V) ? INVTEXT("Duvarı it") : INVTEXT("Duvarı yokla"), S.IsStoreOpen(V) ? INVTEXT("Tahtaların arkasından müzik geliyor") : INVTEXT("Bu duvarda bir tuhaflık var"), "kilit");
			continue;
		}
		if (S.IsStoreOpen(V)) Add(EKofteUse::EnterStore, static_cast<int32>(I), At + FRotator(0, Yaw, 0).Vector() * 40.0, 175.0, 0.85, INVTEXT("İçeri gir"), Sign, "kapi_acik");
		else Add(EKofteUse::EnterStore, static_cast<int32>(I), At + FRotator(0, Yaw, 0).Vector() * 40.0, 150.0, 1.5, INVTEXT("Kapalı"), Sign, "kapi_kapali");
	}
	Rank();
}

void UKofteInteraction::Rank()
{
	Found.Sort([](const FKofteTarget& A, const FKofteTarget& B) { return A.Score < B.Score; });
	if (Found.Num() > 3) Found.SetNum(3);
}

void UKofteInteraction::Offer(EKofteUse Use, int32 Id, const FVector& At, double Radius, double Bias, const FText& Title, const FText& Detail, FName Icon, int32 Extra, float Yaw)
{
	const AKofteController* PC = Owner();
	const AKofteCharacter* Hero = PC->Hero();
	const FVector Me = Hero->GetActorLocation();
	const double D = FVector::Dist2D(Me, At);
	if (D > Radius) return;
	// Gövde yana dönükken bile ekranda görünen şey kullanılabilsin: gövdenin ve kameranın yönünden uygun olanı sayılır
	const FVector To = (At - Me).GetSafeNormal2D();
	const double Seen = FVector::DotProduct(To, FRotator(0, PC->GetControlRotation().Yaw, 0).Vector());
	const double Dot = Hero->IsFirstPerson() ? Seen : FMath::Max(FVector::DotProduct(To, FRotator(0, Hero->GetActorRotation().Yaw, 0).Vector()), Seen * 0.85);
	if (Dot < -0.35 && D > 90.0) return; // arkasında kalan uzak şeyler önerilmez
	FKofteTarget T;
	T.Use = Use;
	T.Id = Id;
	T.Extra = Extra;
	T.At = At;
	T.Yaw = Yaw;
	T.Title = Title;
	T.Detail = Detail;
	T.Icon = Icon;
	T.Score = (D + 40.0) * (1.45 - 0.75 * Dot) * Bias;
	Found.Add(T);
}

// Komşu dükkânın içi: raftaki ürünler, tezgâhtaki çalışan, içerideki komşular ve kapı
void UKofteInteraction::ScanStore(const AKofteInterior& In)
{
	const FGameSim& S = Owner()->Game()->Sim();
	const EStore V = In.Store();
	for (const AKofteInterior::FSpot& P : In.Spots())
	{
		const FGoodInfo& G = Info(P.Good);
		Offer(EKofteUse::Buy, static_cast<int32>(Idx(P.Good)), P.At, 135.0, 0.9, FText::Format(INVTEXT("{0} · {1}"), KofteUE::Txt(G.NameTr), KofteUE::YenText(S.GoodPrice(P.Good))), KofteUE::Txt(G.DescTr), FName(UTF8_TO_TCHAR(G.Icon)));
	}
	const FText Who = In.ClerkId() >= 0 ? KofteUE::Txt(S.Town.Residents[static_cast<size_t>(In.ClerkId())].Name) : KofteUE::Txt(Info(V).NameTr);
	const int32 Left = Info(V).BuysPerDay - S.Life.SoldToday[Idx(V)];
	for (size_t T = 0; T < S.Tray.size() && Left > 0; ++T)
	{
		const FYen Pay = S.OfferFor(V, S.Tray[T]);
		if (Pay <= 0) continue;
		Offer(EKofteUse::Sell, static_cast<int32>(Idx(V)), In.ClerkAt(), 215.0, 0.55, FText::Format(INVTEXT("Çiğ köfte sat · +{0}"), KofteUE::YenText(Pay)), FText::Format(INVTEXT("{0} bugün {1} tane daha alır"), Who, KofteUE::Num(Left)), "para", static_cast<int32>(T));
		break;
	}
	if (In.ClerkId() >= 0) Offer(EKofteUse::Talk, In.ClerkId(), In.ClerkAt(), 215.0, 1.0, INVTEXT("Konuş"), Who, "sohbet");
	for (const int32 Id : S.Shoppers(V)) if (const AKoftePerson* P = In.Find(Id)) Offer(EKofteUse::Talk, Id, P->GetActorLocation(), 170.0, 1.05, INVTEXT("Konuş"), KofteUE::Txt(S.Town.Residents[static_cast<size_t>(Id)].Name), "sohbet");
	if (const AKofteCasino* Play = AKofteCasino::Get(this); V == EStore::Bar && Play)
	{
		FVector At;
		if (Play->Table(0, At)) Offer(EKofteUse::Roulette, 0, At, 175.0, 0.8, INVTEXT("Rulet oyna"), INVTEXT("Yalnızca oyun parası"), "yildiz");
		if (Play->Table(1, At)) Offer(EKofteUse::Mice, 1, At, 190.0, 0.8, INVTEXT("Fare yarışı"), INVTEXT("Bahis koy ya da seyret"), "yildiz");
	}
	Offer(EKofteUse::LeaveStore, 0, In.ExitAt(), 150.0, 1.1, INVTEXT("Dışarı çık"), KofteUE::Txt(Info(V).NameTr), "kapi_acik");
}

void UKofteInteraction::ScanHome(const AKofteInterior& In)
{
	const FHome& Home = Owner()->Game()->Sim().Home;
	const FVector Ahead = Owner()->Hero()->GetActorLocation() + FRotator(0, Owner()->GetControlRotation().Yaw, 0).Vector() * 60.0;
	if (const FPlaced* P = Home.Find(In.MovingUid())) // eşya elde: yalnızca onunla ilgili işler
	{
		Offer(EKofteUse::HomePut, P->Uid, Ahead, 500.0, 0.2, FText::Format(INVTEXT("Yerleştir: {0}"), KofteUE::Txt(Info(P->Kind).NameTr)), In.MoveHint(), In.MoveFits() ? FName("tamam") : FName("kilit"));
		if (!Info(P->Kind).bWall) Offer(EKofteUse::HomeTurn, P->Uid, Ahead, 500.0, 0.4, INVTEXT("Döndür"), FText::GetEmpty(), "sar");
		Offer(EKofteUse::HomeCancel, P->Uid, Ahead, 500.0, 0.6, INVTEXT("Vazgeç"), FText::GetEmpty(), "kapat");
		return;
	}
	for (const FPlaced& P : Home.Items)
	{
		if (!P.bPlaced) continue;
		const FTransform T = AKofteInterior::FurnitureAt(P.Kind, P.At(), P.Yaw());
		const FVector At = T.GetLocation() + FVector(0, 0, 60);
		const FFurnitureInfo& I = Info(P.Kind);
		const double Reach = 90.0 + 5.0 * FMath::Max(I.W, I.D);
		if (P.Kind == EFurniture::Bed || P.Kind == EFurniture::Futon) Offer(EKofteUse::HomeSleep, P.Uid, At, Reach + 20.0, 0.7, INVTEXT("Uyu"), INVTEXT("Günü evde bitir, sabaha dinlenmiş kalk"), "ay");
		if (P.Kind == EFurniture::Wardrobe) Offer(EKofteUse::HomeEdit, P.Uid, At, Reach, 0.7, INVTEXT("Dolabı aç"), FText::Format(INVTEXT("{0} / {1} eşya"), KofteUE::Num(Home.WardrobeCount()), KofteUE::Num(Home.WardrobeCapacity())), "dolap");
		if (P.Kind == EFurniture::Chair || P.Kind == EFurniture::Sofa) // koltukta iki yer
			for (int32 K = P.Kind == EFurniture::Sofa ? -1 : 0; K <= (P.Kind == EFurniture::Sofa ? 1 : 0); K += 2) Offer(EKofteUse::Sit, -1, T.TransformPosition(FVector(K * 31.0, 0, 0)), 130.0, 0.9, INVTEXT("Otur"), FText::GetEmpty(), "koltuk", 0, static_cast<float>(P.Yaw()));
		Offer(EKofteUse::HomeMove, P.Uid, At, Reach, 1.7, FText::Format(INVTEXT("Taşı: {0}"), KofteUE::Txt(I.NameTr)), FText::GetEmpty(), "paket");
	}
	Offer(EKofteUse::LeaveStore, 0, In.ExitAt(), 150.0, 0.9, INVTEXT("Dışarı çık"), INVTEXT("Hoşino Heights"), "kapi_acik");
	Offer(EKofteUse::HomeEdit, 0, Ahead, 500.0, 3.4, INVTEXT("Evi düzenle"), INVTEXT("Eşya al, yerleştir ya da sat"), "ev"); // hep son sırada
}

void UKofteInteraction::TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Function)
{
	Super::TickComponent(Dt, Type, Function);
	if ((Timer -= Dt) <= 0.0f) { Timer = 0.08f; Scan(); }
	// Temizlik: basılı tutulan süre kadar emek
	AKofteController* PC = Owner();
	const FKofteTarget* T = Best();
	const bool bCleaning = bHold && PC && T && T->Use == EKofteUse::Clean && PC->Game() && PC->Game()->HasGame();
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Water(bCleaning ? 0.6f : 0.0f); // su, elin işte olduğu sürece akar
	if (bCleaning)
	{
		Clean01 += Dt / 1.4f;
		if (AKofteCharacter* Hero = PC->Hero()) Hero->Gesture("WrapSpread");
		if (Clean01 >= 1.0f)
		{
			Clean01 = 0.0f;
			PC->Game()->Sim().Clean(1.0f);
		}
	}
	else Clean01 = 0.0f;
}

bool UKofteInteraction::Use(int32 Index)
{
	if (!Found.IsValidIndex(Index)) return false;
	const FKofteTarget T = Found[Index]; // Perform listeyi değiştirebilir
	// Aynı işe çift dokunuş yok sayılır; bir işin hemen ardından yerine geçen başka iş de yanlışlıkla başlamaz
	const double Now = GetWorld()->GetRealTimeSeconds();
	if (Now - LastAt < (T.Use == LastUse && T.Id == LastId ? 0.6 : 0.2)) return false;
	LastUse = T.Use;
	LastId = T.Id;
	LastAt = Now;
	Perform(T);
	Timer = 0.0f;
	return true;
}

void UKofteInteraction::Perform(const FKofteTarget& T)
{
	AKofteController* PC = Owner();
	AKofteCharacter* Hero = PC->Hero();
	UKofteGameSubsystem* Game = PC->Game();
	UKofteAudio* Audio = UKofteAudio::Get(this);
	if (!Hero || !Game) return;
	FGameSim& S = Game->Sim();
	if (T.Use != EKofteUse::Aim && T.Use != EKofteUse::KickAim && T.Use != EKofteUse::Kick && T.Use != EKofteUse::Shoot && T.Use != EKofteUse::DropBall && T.Use != EKofteUse::GetOff && T.Use != EKofteUse::Swing && T.Use != EKofteUse::Slide && T.Use != EKofteUse::Drive && T.Use != EKofteUse::LeaveRide && T.Use != EKofteUse::Horn && T.Use != EKofteUse::HomeTurn && T.Use != EKofteUse::HomeCancel) Hero->LookAtPoint(T.At + FVector(0, 0, T.Use == EKofteUse::Cat ? 0 : 60), 2.0f);
	switch (T.Use)
	{
	case EKofteUse::Greet: if (S.Greet(T.Id) == ECommand::Ok) { Hero->Gesture("Wave"); Hero->Emote(EKofteFace::Smile, 2.5f); Hero->Speak(1.0f); } break;
	case EKofteUse::TakeOrder: if (const FVisit* V = S.FindVisit(T.Id); V && S.CanTakeOrder(*V) && PC->ReportCommand(S.TakeOrder(T.Id))) { Hero->Emote(EKofteFace::Smile, 2.0f); Hero->Speak(0.8f); } break;
	case EKofteUse::Deliver: if (PC->ReportCommand(S.Deliver(T.Id, static_cast<size_t>(T.Extra)))) { Hero->Gesture("Serve"); Hero->Emote(EKofteFace::HappyClosed, 1.8f); } break;
	case EKofteUse::OfferTea: if (PC->ReportCommand(S.ServeTea(T.Id))) { Hero->Gesture("Serve"); if (Audio) Audio->Play("S_TeaStir"); } break;
	case EKofteUse::Pay: if (PC->ReportCommand(S.TakePayment(T.Id))) { Hero->Gesture("CashRegister"); Hero->Emote(EKofteFace::Smile, 2.5f); if (Audio) Audio->Play("S_CashDrawer"); } break;
	case EKofteUse::OpenShop: if (S.OpenShop()) { Hero->Gesture("Cheer"); PC->Notify(INVTEXT("Dükkân açık! İlk müşteriler yolda."), "kapi_acik", 1); } else PC->Notify(INVTEXT("Dükkân 08.00'den sonra açılır"), "saat", 2); break;
	case EKofteUse::CloseShop: S.CloseShop(); PC->Notify(INVTEXT("Yeni müşteri alınmıyor. İçeridekiler bitince kapanacak."), "kapi_kapali"); break;
	case EKofteUse::Wrap:
	{
		// Sıradaki sipariş porsiyonsa tabak tahtası açılır
		bool bPlate = S.Plate.IsActive();
		if (S.Wrap.Stage() == EWrapStage::Empty && !bPlate)
		{
			for (const FVisit& V : S.Visits)
			{
				if (V.State != EVisitState::Waiting) continue;
				const FOrderLine* Next = nullptr;
				for (const FOrderLine& L : V.Order.Lines) if (!L.bDelivered && Info(L.Product).Kind != EItemKind::Drink) { Next = &L; break; }
				if (Next) { bPlate = Info(Next->Product).Kind == EItemKind::Plate; break; }
			}
		}
		PC->OpenKitchen(bPlate ? EKofteBoard::Plate : EKofteBoard::Wrap);
		break;
	}
	case EKofteUse::Knead: PC->OpenKitchen(EKofteBoard::Knead); break;
	case EKofteUse::Drinks: PC->SetDrinkMenu(!PC->DrinkMenu()); break;
	case EKofteUse::DrinkTea:
		if (!PC->ReportCommand(S.DrinkTea())) break;
		Hero->DrinkTea();
		PC->Notify(INVTEXT("Afiyet olsun! Tavşan kanı çay."), "cay", 1);
		if (Audio) Audio->Play("S_TeaStir", 0.8f);
		break;
	case EKofteUse::TeaPot: if (PC->ReportCommand(S.GrabDrink(EProduct::Tea))) { Hero->Gesture("Interact"); if (Audio) Audio->Play("S_PourDrink"); } break;
	case EKofteUse::Storage: PC->OpenPhone(0); break;
	case EKofteUse::Supplier: PC->OpenPhone(0); if (Audio) Audio->Play("S_PhoneRing", 0.5f); break;
	case EKofteUse::Office: PC->OpenPhone(8); break;
	case EKofteUse::Trash: S.TrashTray(0); if (Audio) Audio->Play("S_PaperWrap", 0.7f, 0.8f); break;
	case EKofteUse::Sleep: PC->EndDay(); break;
	case EKofteUse::Sit: Hero->Sit(FVector(T.At.X, T.At.Y, Hero->GetActorLocation().Z - 82.0), T.Yaw); break;
	case EKofteUse::Talk: PC->StartTalk(T.Id); break;
	case EKofteUse::EnterStore: PC->EnterStore(static_cast<EStore>(T.Id)); break;
	case EKofteUse::LeaveStore: PC->LeaveStore(); break;
	case EKofteUse::Lounge: if (AKofteBeach* B = AKofteBeach::Get(this)) B->Lie(T.Id, Hero); break;
	case EKofteUse::LoungeUp: if (AKofteBeach* B = AKofteBeach::Get(this)) B->Leave(); break;
	case EKofteUse::Swim: if (AKofteBeach* B = AKofteBeach::Get(this)) B->Dive(Hero); break;
	case EKofteUse::VolleyPlay: if (AKofteBeach* B = AKofteBeach::Get(this)) B->StartMatch(Hero); break;
	case EKofteUse::VolleyHit: if (AKofteBeach* B = AKofteBeach::Get(this)) B->Swing(Hero); break;
	case EKofteUse::VolleyStop: if (AKofteBeach* B = AKofteBeach::Get(this)) B->StopMatch(); break;
	case EKofteUse::Train: if (AKofteRail* Rail = AKofteRail::Get(this)) Rail->Board(T.Id, Hero); break;
	case EKofteUse::TrainInfo: PC->Notify(INVTEXT("Tren her istasyona 20 dakikada bir gelir. Kapılar açılınca bin."), "saat"); break;
	case EKofteUse::HomeDoor: PC->EnterHome(); break;
	case EKofteUse::HomeEdit: PC->OpenPhone(AKofteController::HomeTab); break;
	case EKofteUse::HomeSleep: PC->EndDay(true); break;
	case EKofteUse::HomeMove: if (AKofteInterior* In = AKofteInterior::Get(this); In && In->BeginMove(T.Id)) { if (Audio) Audio->Play("S_UIClick"); } break;
	case EKofteUse::HomeTurn: if (AKofteInterior* In = AKofteInterior::Get(this)) { In->TurnMove(); if (Audio) Audio->Play("S_UIClick", 0.7f); } break;
	case EKofteUse::HomeCancel: if (AKofteInterior* In = AKofteInterior::Get(this)) In->CancelMove(); break;
	case EKofteUse::HomePut:
	{
		FText Why;
		AKofteInterior* In = AKofteInterior::Get(this);
		if (!In) break;
		if (In->PutMove(Why)) { Hero->Gesture("Interact"); if (Audio) Audio->Play("S_UISuccess", 0.6f); }
		else { PC->Notify(Why, "kilit", 2); if (Audio) Audio->Play("S_UIError", 0.7f); }
		break;
	}
	case EKofteUse::Buy:
	{
		const EGood G = static_cast<EGood>(T.Id);
		const FGoodInfo& W = Info(G);
		const FYen Price = S.GoodPrice(G);
		const ECommand C = S.Buy(G);
		if (C == ECommand::Invalid) PC->Notify(W.Kind == EGoodKind::Decor ? INVTEXT("Bundan dükkânında zaten var") : G == EGood::ShopFlowers ? INVTEXT("Vitrindeki çiçekler daha taze") : G == EGood::Haircut ? INVTEXT("Tıraşın daha taze, bir iki gün sonra gel") : G == EGood::Checkup ? INVTEXT("Sağlığın yerinde, on gün sonra gel") : G == EGood::ShopTunes ? INVTEXT("Dükkânında zaten kiralık plak çalıyor") : INVTEXT("Dükkân zaten tertemiz"), "bilgi", 2);
		else if (C == ECommand::TrayFull) PC->Notify(INVTEXT("Çantanda bundan yeterince var"), "canta", 2);
		else if (PC->ReportCommand(C))
		{
			Hero->Gesture("Interact");
			const FText Where = W.Kind == EGoodKind::Stock ? INVTEXT("dükkânın deposuna gönderildi") : W.Kind == EGoodKind::Gift ? INVTEXT("çantana kondu") : W.Kind == EGoodKind::Food ? INVTEXT("afiyet olsun, elin çabuklaştı") : W.Kind == EGoodKind::Decor ? INVTEXT("dükkânına yerleştirildi") : INVTEXT("hazır");
			PC->Notify(FText::Format(INVTEXT("{0}: {1} · −{2}"), KofteUE::Txt(W.NameTr), Where, KofteUE::YenText(Price)), FName(UTF8_TO_TCHAR(W.Icon)), 1);
			if (Audio) { Audio->Play("S_RegisterDing", 0.6f); if (W.Kind == EGoodKind::Food) Audio->Play("S_Eat1"); }
			if (const AKofteInterior* In = AKofteInterior::Get(this)) if (AKoftePerson* P = In->Clerk()) { P->Speak(1.2f); P->Emote(EKofteFace::HappyClosed, 2.0f); P->OneShot("Bow"); }
		}
		break;
	}
	case EKofteUse::Sell:
	{
		FYen Got = 0;
		if (!PC->ReportCommand(S.SellTo(static_cast<EStore>(T.Id), static_cast<size_t>(T.Extra), &Got))) break;
		Hero->Gesture("Serve");
		Hero->Emote(EKofteFace::HappyClosed, 1.8f);
		PC->Notify(FText::Format(INVTEXT("{0} çiğ köfteni aldı · +{1}"), KofteUE::Txt(Info(static_cast<EStore>(T.Id)).NameTr), KofteUE::YenText(Got)), "para", 1);
		if (Audio) Audio->Play("S_Coins");
		if (const AKofteInterior* In = AKofteInterior::Get(this)) if (AKoftePerson* P = In->Clerk()) { P->Speak(1.4f); P->Emote(EKofteFace::HappyClosed, 2.5f); P->OneShot("Happy"); }
		break;
	}
	case EKofteUse::Bus: PC->RideBus(T.Id); break;
	case EKofteUse::Roulette:
	case EKofteUse::Mice: PC->OpenCasino(T.Id); break;
	case EKofteUse::Tip:
	{
		const FTipReply R = S.TipMusician(T.Id, T.Extra);
		if (R.Result != EBetResult::Ok) { PC->Notify(KofteUE::Txt(R.Line.empty() ? std::string(BetResultTr(R.Result)) : R.Line), "para", 2); break; }
		Hero->Gesture("Serve");
		Hero->Emote(EKofteFace::HappyClosed, 2.5f);
		PC->Notify(FText::Format(INVTEXT("{0}: “{1}” · −{2}"), KofteUE::Txt(FStreetMusic::Info(static_cast<size_t>(T.Id)).Name), KofteUE::Txt(R.Line), KofteUE::YenText(R.Yen)), "para", 1);
		if (Audio) Audio->PlayAt("S_Coins", T.At);
		if (AKofteBuskers* Band = AKofteBuskers::Get(this)) Band->Thank(T.Extra >= 500);
		break;
	}
	case EKofteUse::Snack:
		if (!S.IsSnackCartOpen()) { PC->Notify(T.Id == 1 ? INVTEXT("Dondurmacı 08.00-19.00 arasında burada") : INVTEXT("Simitçi 08.00-19.00 arasında burada"), "ekmek", 2); break; }
		if (!PC->ReportCommand(S.BuySnack())) break;
		Hero->Gesture("Interact");
		Hero->Emote(EKofteFace::HappyClosed, 2.5f);
		PC->Notify(FText::Format(T.Id == 1 ? INVTEXT("Buz gibi dondurma · −{0}") : INVTEXT("Sıcacık simit · −{0}"), KofteUE::YenText(FGameSim::SnackPrice)), "ekmek", 1);
		if (Audio) { Audio->Play("S_Coins", 0.7f); Audio->Play("S_Eat1"); }
		break;
	case EKofteUse::Wash:
		Hero->Gesture("Interact");
		Hero->Emote(EKofteFace::HappyClosed, 2.0f);
		if (Audio) Audio->Play("S_PourDrink", 0.8f);
		if (AKofteParticles* Motes = AKofteParticles::Get(this)) Motes->Burst(EKofteMote::Speck, T.At + FVector(0, 0, -2), 10, 6.0f, 0.0f);
		PC->Notify(INVTEXT("Buz gibi su, içini serinletti"), "damla");
		break;
	case EKofteUse::Drink:
		Hero->Gesture("Interact");
		Hero->Emote(EKofteFace::HappyClosed, 2.0f);
		if (Audio) Audio->Play("S_PourDrink", 0.7f, 1.2f);
		PC->Notify(INVTEXT("Buz gibi! Ağzının suyunu sil"), "damla");
		break;
	case EKofteUse::TakeBall: if (AKoftePlayground* Yard = AKoftePlayground::Get(this); Yard && Yard->TakeBall(Hero)) Hero->Emote(EKofteFace::Smile, 2.0f); break;
	case EKofteUse::KickAim: if (AKofteFootball* Pitch = AKofteFootball::Get(this)) Pitch->StartAim(); break;
	case EKofteUse::Kick: if (AKofteFootball* Pitch = AKofteFootball::Get(this)) Pitch->Kick(Hero); break;
	case EKofteUse::Aim: if (AKoftePlayground* Yard = AKoftePlayground::Get(this)) Yard->StartAim(); break;
	case EKofteUse::Shoot: if (AKoftePlayground* Yard = AKoftePlayground::Get(this)) Yard->Release(); break;
	case EKofteUse::DropBall: if (AKoftePlayground* Yard = AKoftePlayground::Get(this)) Yard->DropBall(); break;
	case EKofteUse::Drive:
		if (AKofteVehicles* Garage = AKofteVehicles::Get(this))
		{
			if (Garage->KindOf(T.Id) == ERide::Car && !Garage->IsPaid(S.Clock.Day))
			{
				if (!PC->ReportCommand(S.RentCar())) break;
				Garage->SetPaid(S.Clock.Day);
				PC->Notify(FText::Format(INVTEXT("Otomobil bugün senin · −{0}"), KofteUE::YenText(CarRent)), "para", 1);
				if (Audio) Audio->Play("S_Coins", 0.6f);
			}
			if (Garage->Ride(T.Id, Hero)) Hero->Emote(EKofteFace::Smile, 4.0f);
		}
		break;
	case EKofteUse::Mend:
		if (AKofteVehicles* Garage = AKofteVehicles::Get(this))
		{
			const FYen Price = RepairPrice(Garage->Dent(T.Id));
			if (!PC->ReportCommand(S.RepairCar(Garage->Dent(T.Id)))) break;
			Garage->SetDent(T.Id, 0.0f);
			PC->Notify(FText::Format(INVTEXT("Otomobil onarıldı · −{0}"), KofteUE::YenText(Price)), "para", 1);
			if (Audio) Audio->Play("S_Coins", 0.6f);
		}
		break;
	case EKofteUse::LeaveRide: if (AKofteVehicles* Garage = AKofteVehicles::Get(this)) Garage->GetOff(); break;
	case EKofteUse::Horn: if (AKofteVehicles* Garage = AKofteVehicles::Get(this)) Garage->Honk(); break;
	case EKofteUse::Swing:
	case EKofteUse::Slide:
		if (AKoftePlayground* Yard = AKoftePlayground::Get(this); Yard && Yard->Ride(T.Id, Hero)) Hero->Emote(EKofteFace::Smile, 6.0f);
		break;
	case EKofteUse::GetOff:
		if (AKoftePlayground* Yard = AKoftePlayground::Get(this))
		{
			const FSwing* On = Yard->Swinging();
			const int32 Top = On ? FMath::RoundToInt(FSwing::Rope * (1.0f - FMath::Cos(On->Best)) * 100.0f) : 0;
			Yard->GetOff();
			if (Top >= 15) PC->Notify(FText::Format(INVTEXT("En yüksek salınışın: {0} cm"), KofteUE::Num(Top)), "yildiz", Top >= 70 ? 1 : 0);
		}
		break;
	case EKofteUse::Feed:
		if (!S.FeedCat(T.Id)) break;
		Hero->Gesture("Interact");
		Hero->Emote(EKofteFace::HappyClosed, 3.0f);
		if (AKofteCrowd* Crowd = First<AKofteCrowd>(GetWorld())) Crowd->PetCat(T.Id, static_cast<float>((T.At - Hero->GetActorLocation()).Rotation().Yaw));
		PC->Notify(INVTEXT("Kedi mamasını yiyor, keyfi yerinde"), "kedi", 1);
		if (Audio) { Audio->PlayAnyAt(TEXT("S_CatMeow"), 3, T.At); Audio->PlayAt("S_CatPurr", T.At); }
		break;
	case EKofteUse::Cat:
		if (Hero->IsPetting()) break;
		Hero->Emote(EKofteFace::HappyClosed, 4.0f);
		if (static_cast<size_t>(T.Id) < S.Town.Cats.size())
		{
			// Kedi, öneri göründüğünden beri yürümüş olabilir: önce durdurulur, sonra durduğu yere uzanılır
			S.Town.HoldCat(static_cast<size_t>(T.Id), 5.0f);
			FVector At = KofteUE::ToUE(S.Town.Cats[static_cast<size_t>(T.Id)].Body.Pos);
			At.Z = T.At.Z;
			if (AKofteCrowd* Crowd = First<AKofteCrowd>(GetWorld())) Crowd->PetCat(T.Id, static_cast<float>((At - Hero->GetActorLocation()).Rotation().Yaw));
			Hero->PetCat(At);
			S.PetCat(T.Id);
		}
		if (Audio) { Audio->PlayAnyAt(TEXT("S_CatMeow"), 3, T.At); Audio->PlayAt("S_CatPurr", T.At); }
		break;
	case EKofteUse::Shrine:
	{
		Hero->Gesture("Bow");
		static const TCHAR* Tips[7] = {
			TEXT("Lavaşı tazeyken kullan: bayat lavaş sararken yırtılır."), TEXT("Köfteyi boyunca eşit yayarsan her ısırık aynı olur."),
			TEXT("Yağmurlu günde sıcak çay ikramı sabırsız müşteriyi yumuşatır."), TEXT("Müdavimler arkadaşlarını getirir. Adlarını unutma."),
			TEXT("Fiyatı ani artırma: mahalle bunu konuşur."), TEXT("Kenarları katlamadan sararsan sos sızar."), TEXT("Yeşillik çabuk solar, az al sık al.")};
		int32 I = FMath::RandRange(0, 6);
		if (I == LastTip) I = (I + 1) % 7;
		LastTip = I;
		PC->Notify(FText::FromString(Tips[I]), "tapinak");
		if (Audio) Audio->Play("S_Bell");
		break;
	}
	default: break;
	}
	Game->Flush();
}
