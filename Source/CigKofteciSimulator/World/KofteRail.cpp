#include "World/KofteRail.h"
#include "Audio/KofteAudio.h"
#include "Core/KofteAssets.h"
#include "Core/KofteGameSubsystem.h"
#include "People/KoftePerson.h"
#include "Player/KofteCharacter.h"
#include "Player/KofteController.h"
#include "Components/AudioComponent.h"
#include "UI/KofteStyle.h"
#include "World/KofteBoards.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/WidgetComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundWave.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

using namespace Kofte;

static constexpr float CarHalf = TrainCarHalf;
static constexpr float CarFloor = 1.135f;    // ray üstünden vagon döşemesi (props_vehicles_rail.py)
static constexpr float SeatTop = 0.45f;      // koltuğun döşemeden yüksekliği
static constexpr float FadeAhead = 6.0f;     // oyuncunun koltuğu tünel ağzına bu kadar kala ekran kararır
static constexpr float DoorMid[3] = {-5.95f, 0.0f, 5.95f}, LeafAt = 0.314f, LeafWay = 0.57f; // props_vehicles_rail.py: DOOR
static TAutoConsoleVariable<float> CVarFolk(TEXT("kofte.Yolcu"), 60.0f, TEXT("Trendeki yolcuların görüldüğü uzaklık (m); 0 kapatır"));
constexpr int32 FolkKey = 6000; // kişi anahtarı: komşularla ve sürücülerle karışmasın
// Yolcu koltukları: trenin ortasına göre yer; kuzey sırası (+) güneye, güney sırası (-) kuzeye bakar. Oyuncunun yeri (SeatIn) boştur
static const FVec2 FolkAt[6] = {{CarHalf + 2.2f, -1.05f}, {CarHalf - 2.6f, 1.05f}, {CarHalf - 4.1f, -1.05f}, {-CarHalf + 3.4f, 1.05f}, {-CarHalf + 1.6f, -1.05f}, {-CarHalf - 3.0f, 1.05f}};
static const FVec2 SeatIn(CarHalf + 3.9f, 1.05f); // trenin ortasına göre: kuzey sırası, yüzü güneye (denize) dönük, büyük pencerenin karşısı

AKofteRail::AKofteRail()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
}

AKofteRail* AKofteRail::Get(const UObject* Context)
{
	if (const UWorld* W = Context ? Context->GetWorld() : nullptr) for (TActorIterator<AKofteRail> It(W); It; ++It) return *It;
	return nullptr;
}

void AKofteRail::BeginPlay()
{
	Super::BeginPlay();
	Game = UKofteGameSubsystem::Get(this);
	if (Game) Game->OnReset.AddUObject(this, &AKofteRail::Abandon);
	UKofteAssets* Assets = UKofteAssets::Get(this);
	if (!Assets) return;
	for (FSet& S : Sets) // iki vagonlu kısa banliyö treni: makinist kabini dış uçlarda
	{
		for (TObjectPtr<UStaticMeshComponent>& C : S.Cars)
		{
			C = NewObject<UStaticMeshComponent>(this);
			C->SetStaticMesh(Assets->Mesh("SM_TrainCar"));
			C->SetMobility(EComponentMobility::Movable);
			C->SetupAttachment(RootComponent);
			C->SetVisibility(false);
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->RegisterComponent();
			Parts.Add(C);
		}
		for (int32 K = 0; K < 2; ++K) // kapı kanatları: vagon başına tek çizim
		{
			UInstancedStaticMeshComponent* D = NewObject<UInstancedStaticMeshComponent>(this);
			D->SetStaticMesh(Assets->Mesh("SM_TrainDoor"));
			D->SetMobility(EComponentMobility::Movable);
			D->SetupAttachment(S.Cars[K]);
			D->SetVisibility(false);
			D->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			D->RegisterComponent();
			for (int32 I = 0; I < 12; ++I) D->AddInstance(FTransform::Identity);
			S.Doors[K] = D;
			Parts.Add(D);
		}
		SetDoors(S);
		S.Sound = NewObject<UAudioComponent>(this);
		S.Sound->SetupAttachment(S.Cars[0]);
		S.Sound->bAutoActivate = false;
		S.Sound->SetSound(Assets->Sound("S_TrainPass"));
		S.Sound->bOverrideAttenuation = true;
		S.Sound->AttenuationOverrides.bSpatialize = true;
		S.Sound->AttenuationOverrides.FalloffDistance = 6500.0f;
		S.Sound->AttenuationOverrides.AttenuationShapeExtents = FVector(900.0);
		S.Sound->RegisterComponent();
		Parts.Add(S.Sound);
	}
	for (int32 I = 0; I < NumRailStops; ++I) // peronun iki yüzlü göstergesi: env_buildings.py, SM_TrainBoard
	{
		const FRailStop& R = RailStop(I);
		for (const double Way : {1.0, -1.0})
		{
			const FVector At = KofteUE::ToUE(FVec2(R.StopX - 2.2f, R.TrackY - 2.93f), R.RailZ + 3.45) + FVector(0, Way * 9.4, 0);
			const auto Row = [this, I](int32 Line, float Size) { return SNew(STextBlock).Font(KofteUI::Font(Size, 2)).ColorAndOpacity(FLinearColor(FColor(0xFF, 0xA0, 0x10))).Text_Lambda([this, I, Line]() { FString A, B; Board_[I].ToString().Split(TEXT("\n"), &A, &B); return FText::FromString(Line ? B : A); }); };
			const TSharedRef<SVerticalBox> Page = SNew(SVerticalBox)
				+ SVerticalBox::Slot().FillHeight(1.0f).HAlign(HAlign_Center).VAlign(VAlign_Center)[Row(0, 25.0f)]
				+ SVerticalBox::Slot().FillHeight(0.9f).HAlign(HAlign_Center).VAlign(VAlign_Top)[Row(1, 20.0f)];
			if (UWidgetComponent* C = KofteUE::AddBoard(this, FTransform(FRotator(0, Way * 90.0, 0), At), FVector2D(480, 110), 216.0, Page, 4500.0f)) Faces.Add(C);
		}
	}
}

// Perona bakan kapılar Open kadar açılır, öbür yandakiler kapalı durur. İkinci vagon ters durduğu için onun peron yüzü +Y'dir
void AKofteRail::SetDoors(FSet& S)
{
	for (int32 K = 0; K < 2; ++K)
	{
		TArray<FTransform> At;
		for (const int32 Side : {0, 1}) for (const float Mid : DoorMid) for (const float Leaf : {-1.0f, 1.0f})
		{
			const float X = Mid + Leaf * (LeafAt + (Side == K ? S.Open * LeafWay : 0.0f));
			At.Add(FTransform(FRotator(0, Side ? 180.0 : 0.0, 0), FVector(X * 100.0, 0, 0)));
		}
		S.Doors[K]->BatchUpdateInstancesTransforms(0, At, false, true);
	}
}

// Yakındaki trenin koltuklarında yolcular oturur; her seferin yolcuları başkadır
void AKofteRail::Fill(int32 Stop, float Dt)
{
	static const TCHAR* const Who[] = {TEXT("SK_Cust_OfficeMan"), TEXT("SK_Cust_Mother"), TEXT("SK_Cust_Grandpa"), TEXT("SK_Cust_OfficeWoman"), TEXT("SK_Cust_TouristTR"), TEXT("SK_Cust_Musician"), TEXT("SK_Cust_Athlete"), TEXT("SK_Cust_Rider")};
	FSet& S = Sets[Stop];
	const FRailStop& R = RailStop(Stop);
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const FVector Eye = Cam ? Cam->GetCameraLocation() : FVector::ZeroVector;
	for (int32 I = 0; I < 6; ++I)
	{
		AKoftePerson* P = S.Folk[I].Get();
		const int32 Key = FolkKey + Stop * 1000 + (S.Load % 50) * 10 + I;
		const FVector Seat = KofteUE::ToUE(FVec2(S.X + FolkAt[I].X, R.TrackY + FolkAt[I].Y), R.RailZ + CarFloor + SeatTop + 0.055f);
		const bool bFull = (S.Load * 7 + I * 5) % 11 > 2; // koltukların dörtte üçü dolu
		if (!S.bOn || !bFull || !S.Cars[I < 3 ? 0 : 1]->IsVisible() || FVector::Dist(Eye, Seat) > CVarFolk.GetValueOnGameThread() * (P && P->Key >= 0 ? 110.0 : 100.0))
		{
			if (P && P->Key >= 0) P->Release();
			continue;
		}
		if (!P)
		{
			FActorSpawnParameters How;
			How.Owner = this;
			How.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			P = GetWorld()->SpawnActor<AKoftePerson>(FVector::ZeroVector, FRotator::ZeroRotator, How);
			S.Folk[I] = P;
			if (!P) return;
		}
		if (P->Key != Key) { P->Become(Key, Who[(S.Load * 3 + I) % UE_ARRAY_COUNT(Who)]); P->SetActorEnableCollision(false); }
		const double Size = P->SizeScale(), South = FolkAt[I].Y > 0.0f ? 1.0 : -1.0; // SitIdle: kök kalçanın 37 cm önünde, 50,5 cm altında (AKoftePerson::Sit)
		FKofteActing A;
		A.Pos = Seat + FVector(0, South * 37.0 * Size, -50.5 * Size);
		A.Yaw = static_cast<float>(South * 90.0);
		A.Act = (S.Load + I) % 3 == 0 ? EKofteAct::SitPhone : EKofteAct::Sit;
		P->Act(A, Dt);
	}
}

int32 AKofteRail::NumPassengers(int32 Stop, float& WorstSeat) const
{
	const FSet& S = Sets[Stop];
	const FRailStop& R = RailStop(Stop);
	int32 N = 0;
	WorstSeat = 0.0f;
	for (int32 I = 0; I < 6; ++I)
	{
		const AKoftePerson* P = S.Folk[I].Get();
		if (!P || P->Key < 0 || P->IsHidden()) continue;
		++N;
		if (!P->BodyMesh()->WasRecentlyRendered(0.1f)) continue;
		const FVector Seat = KofteUE::ToUE(FVec2(S.X + FolkAt[I].X, R.TrackY + FolkAt[I].Y), R.RailZ + CarFloor + SeatTop + 0.055f);
		WorstSeat = FMath::Max(WorstSeat, static_cast<float>(FVector::Dist(P->BodyMesh()->GetSocketLocation("Hips"), Seat)));
	}
	return N;
}

// İlk satır yön, ikinci satır saat ya da durum
void AKofteRail::UpdateBoard(int32 Stop)
{
	const FTrain& T = Game->Sim().Town.TrainAt(Stop);
	const FText State = T.IsBoarding(RailStop(Stop)) ? INVTEXT("Tren peronda") : T.IsLeaving() ? INVTEXT("Tren kalkıyor") : NextTrain(Game->Sim(), Stop);
	const FText Now = FText::Format(INVTEXT("{0} yönü\n{1}"), KofteUE::Txt(RailStop(1 - Stop).NameTr), State);
	if (Now.EqualTo(Board_[Stop])) return;
	Board_[Stop] = Now;
	for (int32 K = 0; K < 2; ++K) if (Faces.IsValidIndex(Stop * 2 + K)) Faces[Stop * 2 + K]->RequestRenderUpdate();
}

void AKofteRail::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Game) Game->OnReset.RemoveAll(this);
	Super::EndPlay(Reason);
}

FVector AKofteRail::CarAt(int32 Stop) const { return KofteUE::ToUE(FVec2(Sets[Stop].X, RailStop(Stop).TrackY), RailStop(Stop).RailZ); }

int32 AKofteRail::PlatformAt(const FVector& Me)
{
	const FVec2 P = KofteUE::FromUE(Me);
	for (int32 I = 0; I < NumRailStops; ++I)
	{
		const FRailStop& S = RailStop(I);
		if (FMath::Abs(P.X - S.StopX) < 19.5f && P.Y > S.TrackY - 4.2f && P.Y < S.TrackY && Me.Z > (S.RailZ + TrainPlatformH) * 100.0) return I;
	}
	return -1;
}

FText AKofteRail::NextTrain(const FGameSim& S, int32 Stop)
{
	const FTrain& T = S.Town.TrainAt(Stop);
	const double At = FMath::Max(T.NextMinute, S.Clock.Minute);
	if (T.bVisible && T.DwellLeft > 0.0f) return INVTEXT("Tren geliyor");
	if (At > 24.0 * 60.0) return INVTEXT("Bugünkü seferler bitti");
	const int32 M = FMath::CeilToInt(FMath::Max(At, static_cast<double>(FTrain::First)));
	return FText::FromString(FString::Printf(TEXT("Sonraki tren %02d.%02d"), (M / 60) % 24, M % 60));
}

bool AKofteRail::Board(int32 Stop, AKofteCharacter* Hero)
{
	AKofteController* PC = Hero ? Cast<AKofteController>(Hero->Controller) : nullptr;
	if (IsRiding() || !PC || PC->Passing() || !Game || !Game->HasGame() || Hero->Stance() != EKofteStance::Free) return false;
	if (Sets[Stop].Open < 0.5f) { PC->Notify(INVTEXT("Kapılar kapalı"), "saat"); return false; }
	if (!PC->ReportCommand(Game->Sim().BoardTrain(Stop))) return false;
	From = Stop;
	To = 1 - Stop;
	Phase = 1;
	Rider = Hero;
	bWasFirst = Hero->IsFirstPerson();
	Hero->BeginRide("SitIdle");
	Hero->SetFirstPerson(true); // vagonun içi dar: yolculuk koltuktan izlenir
	Seat();
	PC->SetControlRotation(FRotator(-4, 90, 0)); // karşı pencere
	return true;
}

void AKofteRail::Seat()
{
	AKofteCharacter* Hero = Rider.Get();
	if (!Hero) return;
	const int32 Stop = Phase == 2 ? To : From;
	const FRailStop& S = RailStop(Stop);
	// SitIdle'da kalça, kökün 37 cm gerisinde ve 45 cm yukarısındadır (AKofteCharacter::Sit); koltuk da döşemeden 45 cm yüksektedir
	const FVector Root = KofteUE::ToUE(FVec2(Sets[Stop].X + SeatIn.X, S.TrackY + SeatIn.Y - 0.37f), S.RailZ + CarFloor);
	Hero->RideAt(Root, FQuat(FVector::UpVector, UE_HALF_PI));
	Hero->RideView(200.0f, 114.0f);
}

void AKofteRail::Arrive()
{
	AKofteCharacter* Hero = Rider.Get();
	Phase = 0;
	Rider = nullptr;
	if (!Hero || Hero->Stance() != EKofteStance::Riding) return;
	const FRailStop& S = RailStop(To);
	FTrain& T = Game->Sim().Town.TrainAt(To);
	T.DwellLeft = FMath::Max(T.DwellLeft, 6.0f);
	Hero->EndRide(FVector::ZeroVector);
	Hero->SetFirstPerson(bWasFirst);
	Hero->SetActorLocationAndRotation(KofteUE::ToUE(S.Stand, S.RailZ + TrainPlatformH) + FVector(0, 0, 90.0), FRotator(0, 90, 0), false, nullptr, ETeleportType::ResetPhysics);
	if (AKofteController* PC = Cast<AKofteController>(Hero->Controller))
	{
		PC->SetControlRotation(FRotator(-8, 90, 0));
		PC->Notify(FText::Format(INVTEXT("{0} istasyonu"), KofteUE::Txt(S.NameTr)), "konum", 1);
	}
	++Done;
}

void AKofteRail::Abandon()
{
	if (!IsRiding()) return;
	Phase = 0;
	if (AKofteCharacter* Hero = Rider.Get(); Hero && Hero->Stance() == EKofteStance::Riding) { Hero->EndRide(FVector::ZeroVector); Hero->SetFirstPerson(bWasFirst); }
	Rider = nullptr;
}

void AKofteRail::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!Game || !Game->HasGame() || !Sets[0].Cars[0]) return;
	FNeighborhood& Town = Game->Sim().Town;
	AKofteCharacter* Hero = Rider.Get();
	AKofteController* PC = Hero ? Cast<AKofteController>(Hero->Controller) : nullptr;
	if (Phase == 2 && PC && PC->Veil() > 0.97f) Town.TrainAt(To).X = RailStop(To).In; // perde kapalıyken bölge kuruluyor: tren bekler
	for (int32 I = 0; I < NumRailStops; ++I)
	{
		const FTrain& T = Town.TrainAt(I);
		const FRailStop& Stop = RailStop(I);
		FSet& S = Sets[I];
		if (T.bVisible != S.bOn)
		{
			S.bOn = T.bVisible;
			S.X = T.X;
			if (!S.bOn) for (UStaticMeshComponent* C : S.Cars) C->SetVisibility(false, true);
			S.Open = 0.0f;
			SetDoors(S);
			++S.Load;
			if (S.bOn) S.Sound->Play();
			else S.Sound->FadeOut(1.5f, 0.0f);
		}
		UpdateBoard(I);
		if (!S.bOn) { Fill(I, Dt); continue; }
		S.X = FMath::Abs(S.X - T.X) > 12.0f ? T.X : FMath::FInterpTo(S.X, T.X, Dt, 9.0f); // 0.1 sn'lik adımları yumuşatır
		const FVector Center = KofteUE::ToUE(FVec2(S.X, Stop.TrackY), Stop.RailZ);
		S.Cars[0]->SetWorldLocationAndRotation(Center + FVector(CarHalf * 100.0, 0, 0), FRotator::ZeroRotator);
		S.Cars[1]->SetWorldLocationAndRotation(Center - FVector(CarHalf * 100.0, 0, 0), FRotator(0, 180, 0));
		for (int32 K = 0; K < 2; ++K) // tünele bütünüyle giren vagon çizilmez
		{
			const bool bSeen = !InTunnel(Stop, S.X + (K ? -CarHalf : CarHalf), CarHalf);
			if (S.Cars[K]->IsVisible() != bSeen) S.Cars[K]->SetVisibility(bSeen, true);
		}
		const bool bOpen = T.IsOpen(Stop);
		if (const float Next = FMath::FInterpConstantTo(S.Open, bOpen ? 1.0f : 0.0f, Dt, 1.1f); Next != S.Open)
		{
			if (S.Open == (bOpen ? 0.0f : 1.0f)) if (UKofteAudio* A = UKofteAudio::Get(this)) A->PlayAt(bOpen ? FName("S_DoorSlideOpen") : FName("S_DoorSlideClose"), Center + FVector(0, 140, 200), 1.0f, true);
			S.Open = Next;
			SetDoors(S);
		}
		Fill(I, Dt);
	}
	if (!IsRiding()) return;
	if (!Hero || !PC || Hero->Stance() != EKofteStance::Riding) { Phase = 0; Rider = nullptr; return; }
	const FTrain& Mine = Town.TrainAt(Phase == 2 ? To : From);
	if (Phase == 1 && !PC->Passing() && (!Mine.bVisible || (Mine.IsLeaving() && -Mine.X - SeatIn.X > -RailStop(From).Out - TrainInTunnel - FadeAhead)))
	{
		PC->Pass([this]()
		{
			if (Phase != 1 || !Game || !Game->HasGame()) return;
			Game->Sim().TrainTrip(To);
			Phase = 2;
			Sets[To].X = RailStop(To).In;
			Sets[To].Load = Sets[From].Load - (Sets[To].bOn ? 0 : 1); // aynı tren: yolcular da aynıdır
			Seat();
		});
	}
	else if (Phase == 2 && !PC->Passing() && Mine.IsBoarding(RailStop(To)) && Sets[To].Open > 0.95f) { Arrive(); return; }
	if (IsRiding()) Seat();
}
