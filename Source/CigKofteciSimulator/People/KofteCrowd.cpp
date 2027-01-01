#include "People/KofteCrowd.h"
#include "Core/KofteAssets.h"
#include "Core/KofteGameSubsystem.h"
#include "People/KoftePerson.h"
#include "Player/KofteController.h"
#include "Animation/AnimSequence.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Engine/Texture2D.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"

static TAutoConsoleVariable<int32> CVarCrowd(TEXT("kofte.MaxPeople"), 44, TEXT("Aynı anda gösterilen en fazla kişi (cihaz profili ayarlar)"), ECVF_Scalability);

// Plan verisi: dükkânın dünyadaki kökeni (neighborhood_plan.json -> shop.origin) ve zemin yüksekliği
static const Kofte::FVec2 ShopOrigin(0.0f, 5.8f);
constexpr double ShopFloor = 0.12;
constexpr float SeatForward = 0.37f; // otururken kök, oturağın önündedir (animations.json -> contact)

AKofteCrowd::AKofteCrowd()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
}

void AKofteCrowd::BeginPlay()
{
	Super::BeginPlay();
	Game = UKofteGameSubsystem::Get(this);
	if (!Game) return;
	Game->OnBeforeStep.AddUObject(this, &AKofteCrowd::BeforeStep);
	Game->OnAfterStep.AddUObject(this, &AKofteCrowd::AfterStep);
	Game->OnReset.AddUObject(this, &AKofteCrowd::Reset);
	Game->OnEvent.AddUObject(this, &AKofteCrowd::OnEvent);
	Warm();
	Reset();
}

// Nesne havuzu: sokağın alabileceği herkes açılışta yaratılır, modelleri yüklenir. Oyun sürerken kişi yaratılmaz ve silinmez
void AKofteCrowd::Warm()
{
	const int32 Want = FMath::Max(8, CVarCrowd.GetValueOnGameThread());
	for (size_t T = 0; Pool.Num() < Want; ++T)
	{
		AKoftePerson* P = GetWorld()->SpawnActor<AKoftePerson>();
		if (!P) break;
		Pool.Add(P);
		P->Become(-1, FName(UTF8_TO_TCHAR(Kofte::Info(static_cast<Kofte::EArchetype>(T % Kofte::NumArchetypes)).Mesh)));
		P->Release();
	}
	bWarm = true;
}

void AKofteCrowd::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Game)
	{
		Game->OnBeforeStep.RemoveAll(this);
		Game->OnAfterStep.RemoveAll(this);
		Game->OnReset.RemoveAll(this);
		Game->OnEvent.RemoveAll(this);
	}
	Super::EndPlay(Reason);
}

void AKofteCrowd::Reset()
{
	Tracks.Reset();
	CatTracks.Reset();
	for (AKoftePerson* P : Pool) if (P) P->Release();
	if (Game && Game->HasGame()) { AfterStep(); BeforeStep(); }
}

void AKofteCrowd::BeforeStep()
{
	for (TPair<int32, FTrack>& T : Tracks) { T.Value.Prev = T.Value.Cur; T.Value.PrevYaw = T.Value.CurYaw; }
	for (FTrack& T : CatTracks) { T.Prev = T.Cur; T.PrevYaw = T.CurYaw; }
}

void AKofteCrowd::Move(int32 Key, const FVector& Pos, float Yaw, bool bIndoor)
{
	FTrack& T = Tracks.FindOrAdd(Key);
	if (!T.bSeen || FVector::DistSquared2D(T.Cur, Pos) > FMath::Square(150.0)) { T.Prev = Pos; T.PrevYaw = Yaw; } // yeni göründü ya da ışınlandı
	T.Cur = Pos;
	T.CurYaw = Yaw;
	T.bSeen = true;
	if (bIndoor) T.GroundZ = static_cast<float>(ShopFloor * 100.0);
	const float V = static_cast<float>(FVector::Dist2D(T.Prev, T.Cur)) / 100.0f / UKofteGameSubsystem::StepSeconds;
	T.Speed = FMath::Lerp(T.Speed, V, 0.5f);
}

void AKofteCrowd::AfterStep()
{
	using namespace Kofte;
	const FGameSim& S = Game->Sim();
	TSet<int32> InShop;
	for (const FVisit& V : S.Visits)
	{
		if (V.State == EVisitState::Done) continue;
		FVec2 P = V.Body.Pos;
		const bool bSeated = V.Seat >= 0 && !V.Body.IsMoving() && (V.State == EVisitState::Waiting || V.State == EVisitState::Eating);
		// Oturağın önüne iki küçük adımda geçer: bir anda 37 cm kaymaz
		float& In = Tracks.FindOrAdd(V.Resident).SeatIn;
		In = FMath::FInterpConstantTo(In, bSeated ? 1.0f : 0.0f, UKofteGameSubsystem::StepSeconds, 2.2f);
		if (In > 0.0f)
		{
			const float R = FMath::DegreesToRadians(V.Body.Yaw);
			P = P + FVec2(FMath::Sin(R), -FMath::Cos(R)) * (SeatForward * In);
		}
		Move(V.Resident, KofteUE::ToUE(ShopOrigin + P), KofteUE::ActorYaw(V.Body.Yaw), true);
		InShop.Add(V.Resident);
	}
	for (const FResident& R : S.Town.Residents)
	{
		if (InShop.Contains(R.Id)) continue;
		if (R.State == EAgentState::Hidden || R.State == EAgentState::InShop) Tracks.Remove(R.Id);
		else Move(R.Id, KofteUE::ToUE(R.Body.Pos), KofteUE::ActorYaw(R.Body.Yaw), false);
	}
	// Çalışanlar: aşçı arka tezgâhta, servis kasada, temizlikçi salonda dolaşır
	const double Minutes = S.TotalMinutes();
	for (int32 I = 0; I < static_cast<int32>(S.Staff.size()); ++I)
	{
		const FStaff& W = S.Staff[static_cast<size_t>(I)];
		FVec2 P;
		float Yaw = 180.0f; // arka tarafa bakar
		if (S.Phase() == EDayPhase::Night || S.Phase() == EDayPhase::Morning) { Tracks.Remove(StaffKey + I); continue; }
		if (W.Role == EStaffRole::Cook) P = FVec2(-0.9f + 0.9f * static_cast<float>(I % 3), 7.35f);
		else if (W.Role == EStaffRole::Service) { P = FVec2(0.75f, 5.3f); Yaw = 0.0f; }
		else
		{
			static const FVec2 Stops[5] = {{-1.9f, 1.4f}, {-1.9f, 3.0f}, {0.6f, 2.9f}, {2.7f, 1.6f}, {0.2f, 1.0f}};
			const double Round = Minutes / 9.0;
			const int32 A = static_cast<int32>(Round) % 5, B = (A + 1) % 5;
			const float F = FMath::SmoothStep(0.72f, 1.0f, static_cast<float>(FMath::Frac(Round)));
			P = Stops[A] + (Stops[B] - Stops[A]) * F;
			const FVec2 D = Stops[B] - Stops[A];
			Yaw = FMath::RadiansToDegrees(FMath::Atan2(D.X, -D.Y));
		}
		Move(StaffKey + I, KofteUE::ToUE(ShopOrigin + P), KofteUE::ActorYaw(Yaw), true);
	}
	CatTracks.SetNum(static_cast<int32>(S.Town.Cats.size()));
	for (int32 I = 0; I < CatTracks.Num(); ++I)
	{
		const FCat& C = S.Town.Cats[static_cast<size_t>(I)];
		FTrack& T = CatTracks[I];
		const FVector Pos = KofteUE::ToUE(C.Body.Pos);
		const float Yaw = KofteUE::ActorYaw(C.Body.Yaw);
		if (!T.bSeen) { T.Prev = Pos; T.PrevYaw = Yaw; T.bSeen = true; }
		T.Cur = Pos;
		T.CurYaw = Yaw;
		T.Speed = C.Body.IsMoving() ? C.Body.Speed : 0.0f;
	}
}

float AKofteCrowd::Ground(FTrack& T, const FVector& Pos, float Dt) const
{
	if ((T.GroundIn -= Dt) <= 0.0f)
	{
		T.GroundIn = FMath::FRandRange(0.12f, 0.2f);
		FHitResult Hit;
		FCollisionObjectQueryParams Objects(ECC_WorldStatic);
		if (GetWorld()->LineTraceSingleByObjectType(Hit, Pos + FVector(0, 0, 90), Pos - FVector(0, 0, 60), Objects)) T.GroundZ = static_cast<float>(Hit.ImpactPoint.Z);
	}
	return T.GroundZ;
}

// Telefona bakma zamanı: herkes kendi düzeninde, yaklaşık yarım dakikada bir eline alır ya da bırakır
bool AKofteCrowd::OnPhone(int32 Id) const { return FMath::Frac(GetWorld()->GetTimeSeconds() / 46.0 + 0.381966 * Id) < 0.45; }

FKofteActing AKofteCrowd::Describe(const Kofte::FResident& R, const Kofte::FVisit* V, const FTrack& T) const
{
	using namespace Kofte;
	FKofteActing A;
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const FVector Player = PC && PC->GetPawn() ? PC->GetPawn()->GetActorLocation() + FVector(0, 0, 60) : FVector::ZeroVector;
	if (V)
	{
		A.Face = V->bAngry || V->Patience < 0.18f ? EKofteFace::Angry : V->Patience < 0.4f ? EKofteFace::Sad : EKofteFace::Default;
		const bool bSeat = V->Seat >= 0 && !V->Body.IsMoving();
		switch (V->State)
		{
		case EVisitState::Reading: A.Act = EKofteAct::LookMenu; break;
		case EVisitState::Queuing: A.Act = V->Patience < 0.35f ? EKofteAct::Impatient : (R.Id % 3 == 0 ? EKofteAct::Phone : EKofteAct::Listen); break;
		case EVisitState::Ordering: A.Act = EKofteAct::Talk; A.bLook = true; if (!V->bAngry) A.Face = EKofteFace::Smile; break;
		case EVisitState::Waiting: A.Act = bSeat ? (OnPhone(R.Id) ? EKofteAct::SitPhone : EKofteAct::Sit) : V->Patience < 0.35f ? EKofteAct::Impatient : (R.Id % 2 ? EKofteAct::Phone : EKofteAct::Listen); break;
		case EVisitState::Eating: A.Act = bSeat ? EKofteAct::Eat : EKofteAct::Stand; A.Face = V->ItemCount && V->ItemSum / V->ItemCount > 0.72f ? EKofteFace::HappyClosed : EKofteFace::Neutral; break;
		case EVisitState::WantsToPay: A.Act = EKofteAct::Listen; A.bLook = true; A.Face = EKofteFace::Smile; break;
		case EVisitState::Leaving: A.Face = V->bAngry ? EKofteFace::Angry : V->Satisfaction > 70.0f ? EKofteFace::Smile : EKofteFace::Neutral; break;
		default: break;
		}
	}
	else
	{
		const bool bRain = Game->Sim().Weather.IsRaining();
		A.bUmbrella = bRain;
		if (R.State == EAgentState::Chatting)
		{
			A.Act = (static_cast<int32>(GetWorld()->GetTimeSeconds() / 4.0) + R.Id) % 2 ? EKofteAct::Talk : EKofteAct::Listen;
			A.Face = EKofteFace::Smile;
			if (R.Partner < 0) { A.Act = EKofteAct::Listen; A.bLook = true; A.LookAt = Player; }
			else if (const FTrack* P = Tracks.Find(R.Partner)) { A.bLook = true; A.LookAt = P->Cur + FVector(0, 0, 145); }
			return A;
		}
		// sağ el şemsiyedeyken telefon çıkarılmaz
		if (R.State == EAgentState::Sitting) A.Act = !bRain && OnPhone(R.Id) ? EKofteAct::SitPhone : EKofteAct::Sit;
		else if (R.State == EAgentState::Standing) A.Act = !bRain && (R.Doing == EActivity::Vending || R.Id % 3 == 0) ? EKofteAct::Phone : EKofteAct::Listen;
		else if (R.State == EAgentState::Walking && !bRain && R.Id % 4 == 1 && OnPhone(R.Id) && R.Body.Speed < 1.7f) A.Act = EKofteAct::Phone; // yürürken telefonuna bakan
	}
	if (const AKofteController* Me = Cast<AKofteController>(PC); Me && Me->Mode() == EKofteMode::Talk && Me->Chat().Id == R.Id) // konuşulan komşu işini bırakır
	{
		A.Act = AKoftePerson::IsSeat(A.Act) ? EKofteAct::Sit : EKofteAct::Listen;
		A.bLook = true;
	}
	// Yakındaki oyuncuya göz ucuyla bakar; müdavimler gülümser
	const double Near = FVector::Dist2D(Player, T.Cur);
	if (A.bLook || (Near < 260.0 && A.Act != EKofteAct::Eat && A.Act != EKofteAct::LookMenu && A.Act != EKofteAct::Phone && A.Act != EKofteAct::SitPhone))
	{
		A.bLook = true;
		A.LookAt = Player;
		if (R.bRegular && A.Face == EKofteFace::Default) A.Face = EKofteFace::Smile;
	}
	return A;
}

AKoftePerson* AKofteCrowd::Find(int32 Key) const
{
	for (AKoftePerson* P : Pool) if (P && P->Key == Key) return P;
	return nullptr;
}

AKoftePerson* AKofteCrowd::FindVisitor(int32 VisitId) const
{
	Kofte::FVisit* V = Game && Game->HasGame() ? Game->Sim().FindVisit(VisitId) : nullptr;
	return V ? Find(V->Resident) : nullptr;
}

AKoftePerson* AKofteCrowd::Acquire(int32 Key, FName Mesh)
{
	if (AKoftePerson* P = Find(Key)) return P;
	// Boşta duran biri: önce aynı modeli taşıyan (dokusu, malzemesi ve iskeleti hazırdır), yoksa herhangi biri
	for (const bool bSame : {true, false}) for (AKoftePerson* P : Pool)
	{
		if (P && P->Key < 0 && (!bSame || P->Wears(Mesh))) { bSame ? ++Reused : ++Changed; P->Become(Key, Mesh); return P; }
	}
	if (bWarm) ++Late;
	AKoftePerson* P = GetWorld()->SpawnActor<AKoftePerson>();
	if (!P) return nullptr;
	Pool.Add(P);
	P->Become(Key, Mesh);
	return P;
}

void AKofteCrowd::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!Game || !Game->HasGame()) return;
	const Kofte::FGameSim& S = Game->Sim();
	Budget = FMath::Max(8, CVarCrowd.GetValueOnGameThread());
	if (Pool.Num() < Budget) Warm(); // kalite yükseltildi: havuz o anda büyür, sokakta yürürken değil
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const FVector Eye = Cam ? Cam->GetCameraLocation() : FVector::ZeroVector;

	struct FCandidate { int32 Key; double Score; };
	TArray<FCandidate, TInlineAllocator<96>> List;
	TMap<int32, const Kofte::FVisit*> Visiting;
	for (const Kofte::FVisit& V : S.Visits) if (V.State != Kofte::EVisitState::Done) Visiting.Add(V.Resident, &V);
	for (const TPair<int32, FTrack>& T : Tracks)
	{
		double Score = FVector::Dist(T.Value.Cur, Eye);
		if (Visiting.Contains(T.Key) || T.Key >= StaffKey) Score *= 0.05; // dükkândakiler her zaman görünür
		else if (Find(T.Key)) Score *= 0.85;                              // sınırda gidip gelmeyi önler
		if (Score < 9000.0) List.Add({T.Key, Score});
	}
	List.Sort([](const FCandidate& A, const FCandidate& B) { return A.Score < B.Score; });
	// Aynı modelden iki kişi yan yana belirmesin: yeni görünecek olan, yakında ikizi varsa bekler
	auto Model = [&S](int32 Key) { return Key >= StaffKey ? -1 : static_cast<int32>(S.Town.Residents[static_cast<size_t>(Key)].Type); };
	TArray<TPair<int32, FVector>, TInlineAllocator<64>> Chosen;
	List.RemoveAll([&](const FCandidate& C)
	{
		const int32 M = Model(C.Key);
		const FVector P = Tracks[C.Key].Cur;
		if (M >= 0 && !Visiting.Contains(C.Key) && !Find(C.Key))
		{
			int32 Twins = 0;
			for (const TPair<int32, FVector>& O : Chosen) if (O.Key == M) { if (FVector::Dist2D(O.Value, P) < 1400.0) return true; ++Twins; }
			if (Twins >= 3) return true;
		}
		Chosen.Emplace(M, P);
		return false;
	});
	if (List.Num() > Budget) List.SetNum(Budget);
	TSet<int32> Keep;
	for (const FCandidate& C : List) Keep.Add(C.Key);
	for (AKoftePerson* P : Pool) if (P && P->Key >= 0 && !Keep.Contains(P->Key)) P->Release();

	const AKofteController* Chat = Cast<AKofteController>(GetWorld()->GetFirstPlayerController());
	const bool bTalking = Chat && Chat->Mode() == EKofteMode::Talk; // konuşurken araya giren geçici kişiler görüntüyü kapatmasın
	const int32 Talker = bTalking ? Chat->Chat().Id : -1;
	const float Alpha = Game->Alpha();
	// Yürüyenler birbirinin ve oyuncunun içinden geçmez: yalnızca görüntü, hafifçe yana kayar
	const APawn* Me = UGameplayStatics::GetPlayerPawn(this, 0);
	for (const FCandidate& C : List)
	{
		FTrack& T = Tracks[C.Key];
		FVector2D Want = FVector2D::ZeroVector;
		const bool bToSeat = C.Key < StaffKey && S.Town.Residents[static_cast<size_t>(C.Key)].Doing == Kofte::EActivity::Park && S.Town.Residents[static_cast<size_t>(C.Key)].Body.Path.size() == 1; // banka geçerken yana itilmez
		if (T.Speed > 0.15f && !bToSeat)
		{
			const FVector2D P(FMath::Lerp(T.Prev, T.Cur, static_cast<double>(Alpha)));
			auto Avoid = [&Want, &P, &T](const FVector2D& Other, double Room, double Share)
			{
				FVector2D D = P - Other;
				double L = D.Size();
				if (L > Room) return;
				if (L < 4.0) { D = FVector2D(-FMath::Sin(FMath::DegreesToRadians(T.CurYaw)), FMath::Cos(FMath::DegreesToRadians(T.CurYaw))); L = 1.0; } // tam üst üste: sağına
				Want += D / L * (Room - FMath::Min(L, Room)) * Share;
			};
			for (const FCandidate& O : List) if (O.Key != C.Key) { const FTrack& U = Tracks[O.Key]; Avoid(FVector2D(FMath::Lerp(U.Prev, U.Cur, static_cast<double>(Alpha))), 62.0, U.Speed > 0.15f ? 0.55 : 1.0); }
			if (Me) Avoid(FVector2D(Me->GetActorLocation()), 66.0, 1.0);
			Want = Want.GetClampedToMaxSize(60.0);
		}
		T.Push = FMath::Vector2DInterpTo(T.Push, Want, Dt, 5.0f);
	}
	for (const FCandidate& C : List)
	{
		FTrack& T = Tracks[C.Key];
		FKofteActing A;
		FName Mesh;
		if (C.Key >= StaffKey)
		{
			const Kofte::FStaff& W = S.Staff[static_cast<size_t>(C.Key - StaffKey)];
			static const FName StaffMesh[4] = {FName("SK_Cust_Musician"), FName("SK_Cust_OfficeWoman"), FName("SK_Cust_TouristTR"), FName("SK_Cust_StudentGirl")};
			Mesh = StaffMesh[static_cast<uint32>(C.Key) % 4];
			A.Act = W.Role == Kofte::EStaffRole::Cook ? EKofteAct::Cook : W.Role == Kofte::EStaffRole::Service && W.Busy > 0.0f ? EKofteAct::Register : EKofteAct::Listen;
			A.Face = W.Morale > 0.6f ? EKofteFace::Smile : W.Morale < 0.3f ? EKofteFace::Sad : EKofteFace::Default;
		}
		else
		{
			const Kofte::FResident& R = S.Town.Residents[static_cast<size_t>(C.Key)];
			const Kofte::FVisit* const* V = Visiting.Find(C.Key);
			Mesh = FName(UTF8_TO_TCHAR(Kofte::Info(R.Type).Mesh));
			A = Describe(R, V ? *V : nullptr, T);
			if (!V && Kofte::FNeighborhood::InDoorway(R.Body.Pos)) { if (T.GroundZ == 0.0f) T.GroundZ = static_cast<float>(ShopFloor * 100.0); } // eşiğin gerisi binanın içi: ölçüm çatıya ya da duvara çarpardı
			else if (!V) T.GroundZ = Ground(T, R.State == Kofte::EAgentState::Sitting ? T.Cur + FRotator(0, T.CurYaw, 0).Vector() * 22.0 : T.Cur, Dt); // oturanın zemini önünden ölçülür: bank ölçülürse üstüne çıkardı
		}
		AKoftePerson* P = Acquire(C.Key, Mesh);
		if (!P) continue;
		A.Pos = FMath::Lerp(T.Prev, T.Cur, static_cast<double>(Alpha));
		A.Pos += FVector(T.Push, 0.0);
		const double OldZ = P->GetActorLocation().Z - 80.0;
		A.Pos.Z = FMath::Abs(OldZ - T.GroundZ) > 60.0 ? T.GroundZ : FMath::FInterpTo(OldZ, static_cast<double>(T.GroundZ), static_cast<double>(Dt), 14.0);
		A.Yaw = T.PrevYaw + FMath::FindDeltaAngleDegrees(T.PrevYaw, T.CurYaw) * Alpha;
		A.Speed = T.Speed;
		P->Act(A, Dt);
		// Kameranın içinden geçen kişi o an çizilmez: ekranı ceketinin içi kapatmasın
		const bool bInEye = FVector::Dist2D(Eye, A.Pos) < (bTalking && C.Key != Talker ? 150.0 : 55.0) && Eye.Z > A.Pos.Z && Eye.Z < A.Pos.Z + 190.0;
		if (P->IsHidden() != bInEye) P->SetActorHiddenInGame(bInEye);
	}
	TickCats(Dt);
}

void AKofteCrowd::TickCats(float Dt)
{
	UKofteAssets* Assets = UKofteAssets::Get(this);
	if (!Assets) return;
	while (Cats.Num() < CatTracks.Num())
	{
		const int32 I = Cats.Num();
		USkeletalMeshComponent* C = NewObject<USkeletalMeshComponent>(this);
		C->SetupAttachment(RootComponent);
		C->RegisterComponent();
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
		C->SetSkeletalMeshAsset(Assets->Character("SK_Cat"));
		Cats.Add(C);
		CatAct.Add(255);
		CatHappy.Add(0.0f);
		CatTurn.Add(0.0f);
		CatTurnGoal.Add(0.0f);
	}
	for (int32 I = 0; I < Cats.Num() && I < CatTracks.Num(); ++I)
	{
		FTrack& T = CatTracks[I];
		FVector Pos = FMath::Lerp(T.Prev, T.Cur, static_cast<double>(Game->Alpha()));
		Pos.Z = Ground(T, T.Cur, Dt);
		const float Yaw = T.PrevYaw + FMath::FindDeltaAngleDegrees(T.PrevYaw, T.CurYaw) * Game->Alpha();
		CatHappy[I] = FMath::Max(0.0f, CatHappy[I] - Dt);
		CatTurn[I] = FMath::FInterpTo(CatTurn[I], CatHappy[I] > 0.0f ? CatTurnGoal[I] : 0.0f, Dt, 7.0f);
		// Okşanırken ele doğru yaslanır ve hafifçe sürtünür
		const float Glad = FMath::Clamp(CatHappy[I] * 2.0f, 0.0f, 1.0f) * FMath::Clamp((4.2f - CatHappy[I]) - 0.8f, 0.0f, 1.0f), Beat = static_cast<float>(GetWorld()->GetTimeSeconds());
		Cats[I]->SetWorldLocationAndRotation(Pos, FRotator(2.5f * Glad * FMath::Sin(Beat * 4.2f), Yaw + CatTurn[I] - 90.0f + 4.0f * Glad * FMath::Sin(Beat * 2.1f), 3.0f * Glad * FMath::Sin(Beat * 3.1f)));
		const Kofte::ECatState State = Game->Sim().Town.Cats[static_cast<size_t>(I)].State;
		const uint8 Act = CatHappy[I] > 0.0f ? 9 : static_cast<uint8>(State);
		if (Act == CatAct[I]) continue;
		CatAct[I] = Act;
		// kürk: üç kedi, uyurken gözleri kapalı doku
		static const TCHAR* Coat[3] = {TEXT("Orange"), TEXT("Tuxedo"), TEXT("Calico")};
		if (UMaterialInstanceDynamic* Fur = Cats[I]->CreateDynamicMaterialInstance(0))
		{
			const FString Name = FString::Printf(TEXT("T_Cat_%s%s_BC"), Coat[Game->Sim().Town.Cats[static_cast<size_t>(I)].Coat % 3], State == Kofte::ECatState::Sleep || Act == 9 ? TEXT("_Sleep") : TEXT(""));
			if (UTexture2D* Coating = Assets->Texture(FName(*Name))) Fur->SetTextureParameterValue("BC", Coating);
		}
		const FName Clip = Act == 9 ? "Cat_Idle" : State == Kofte::ECatState::Walk ? "Cat_Walk" : State == Kofte::ECatState::Sleep ? "Cat_Sleep" : State == Kofte::ECatState::Groom ? "Cat_Groom" : "Cat_Sit";
		if (UAnimSequence* Seq = Assets->Clip(Clip)) Cats[I]->PlayAnimation(Seq, true);
		else if (UAnimSequence* Idle = Assets->Clip("Cat_Idle")) Cats[I]->PlayAnimation(Idle, true);
	}
}

int32 AKofteCrowd::NearestCat(const FVector& From, float MaxCm, FVector& OutPos) const
{
	int32 Best = INDEX_NONE;
	double Near = MaxCm;
	for (int32 I = 0; I < CatTracks.Num(); ++I)
	{
		const double D = FVector::Dist2D(CatTracks[I].Cur, From);
		if (D < Near) { Near = D; Best = I; OutPos = CatTracks[I].Cur + FVector(0, 0, CatTracks[I].GroundZ + 25.0); }
	}
	return Best;
}

void AKofteCrowd::PetCat(int32 Index, float HeroYaw)
{
	if (!CatHappy.IsValidIndex(Index) || !Cats.IsValidIndex(Index)) return;
	CatHappy[Index] = 4.2f;
	// Başı oyuncunun soluna gelecek biçimde yan durur: el, boynundan kuyruğuna doğru gider
	CatTurnGoal[Index] = FMath::FindDeltaAngleDegrees(CatTracks[Index].CurYaw, HeroYaw - 90.0f);
}

FVector AKofteCrowd::CatBack(int32 Index) const { return Cats.IsValidIndex(Index) && Cats[Index] ? Cats[Index]->GetSocketLocation("Spine") + FVector(0, 0, 5.5) : FVector::ZeroVector; }

void AKofteCrowd::OnEvent(const Kofte::FEvent& E)
{
	using Kofte::EEvent;
	switch (E.Type)
	{
	case EEvent::CustomerEntered: if (AKoftePerson* P = FindVisitor(E.A)) P->Emote(EKofteFace::Smile, 2.5f); break;
	case EEvent::OrderTaken: if (AKoftePerson* P = FindVisitor(E.A)) { P->Speak(1.6f); P->Emote(EKofteFace::Smile, 2.0f); } break;
	case EEvent::OrderCompleted: if (AKoftePerson* P = FindVisitor(E.A)) { P->OneShot("Bow"); P->Emote(EKofteFace::Smile, 3.0f); } break;
	case EEvent::ItemRejected: if (AKoftePerson* P = FindVisitor(E.A)) P->Emote(EKofteFace::Surprised, 2.5f); break;
	case EEvent::Paid: if (AKoftePerson* P = FindVisitor(E.A)) P->OneShot(E.B >= 70 ? "Happy" : "Bow"); break;
	case EEvent::CustomerLeftAngry: if (AKoftePerson* P = FindVisitor(E.A)) { P->OneShot("Angry"); P->Emote(EKofteFace::Angry, 5.0f); } break;
	default: break;
	}
}
