#include "Cooking/KofteKitchen.h"
#include "World/KofteParticles.h"
#include "Audio/KofteAudio.h"
#include "Core/KofteAssets.h"
#include "Core/KofteGameSubsystem.h"
#include "People/KofteAnimInstance.h"
#include "Player/KofteCharacter.h"
#include "Player/KofteController.h"
#include "World/KofteShop.h"
#include "Camera/CameraComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "ProceduralMeshComponent.h"

using namespace Kofte;

namespace
{
// Tahta uzayı: aktörün +X'i ileri (sarma yönü), +Y'si sağ. Çekirdekte x sağ, y ileri.
FVector Local(const FVec3& P) { return FVector(P.Y, P.X, P.Z); }
constexpr float MixGrams = 900.0f, RollTravel = 24.0f;
constexpr float PieceGrams = 24.0f; // altı parça bir porsiyonun gramını tutturur

EIngredient ToolIngredient(EKofteTool T)
{
	switch (T)
	{
	case EKofteTool::Lettuce: return EIngredient::Lettuce;
	case EKofteTool::Parsley: return EIngredient::Parsley;
	case EKofteTool::Pickle: return EIngredient::Pickle;
	case EKofteTool::Lemon: return EIngredient::Lemon;
	case EKofteTool::Pomegranate: return EIngredient::Pomegranate;
	case EKofteTool::HotSauce: return EIngredient::HotSauce;
	default: return EIngredient::CigKofte;
	}
}
EKofteTool ToolFor(EIngredient W)
{
	switch (W)
	{
	case EIngredient::Lettuce: return EKofteTool::Lettuce;
	case EIngredient::Parsley: return EKofteTool::Parsley;
	case EIngredient::Pickle: return EKofteTool::Pickle;
	case EIngredient::Lemon: return EKofteTool::Lemon;
	case EIngredient::Pomegranate: return EKofteTool::Pomegranate;
	case EIngredient::HotSauce: return EKofteTool::HotSauce;
	default: return EKofteTool::Kofte;
	}
}
// Şişelerin tezgâhtaki yeri (tahta uzayı, cm): elde değilken burada durur
const FVector BottleHome[2] = {FVector(9.0, -49.0, -2.8), FVector(9.0, -67.0, -2.8)};
const EKofteTool BottleTool[2] = {EKofteTool::Pomegranate, EKofteTool::HotSauce};
constexpr float ReachT = 0.17f, GrabT = 0.10f, CarryT = 0.19f, SweepT = 0.40f; // bir dokunuşun evreleri, sn
constexpr int32 NumDrops = 9;
// Tahtadaki parçaların boyu: modeller tepsideki tutamın boyundadır, dürüme doğranmışı girer
float BitScale(EIngredient What) { return What == EIngredient::Lettuce ? 0.50f : What == EIngredient::Parsley ? 0.34f : What == EIngredient::Pickle ? 0.64f : 1.0f; }
} // namespace

AKofteKitchen::AKofteKitchen()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
	Camera = CreateDefaultSubobject<UCameraComponent>("Camera");
	Camera->SetupAttachment(RootComponent);
	auto MakeProc = [this](const TCHAR* Name)
	{
		UProceduralMeshComponent* M = CreateDefaultSubobject<UProceduralMeshComponent>(Name);
		M->SetupAttachment(RootComponent);
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->bUseAsyncCooking = true;
		return M;
	};
	Lavash = MakeProc(TEXT("Lavash"));
	Fill = MakeProc(TEXT("Fill"));
	auto MakeStatic = [this](const TCHAR* Name)
	{
		UStaticMeshComponent* M = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		M->SetupAttachment(RootComponent);
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->SetVisibility(false);
		return M;
	};
	ToolMesh = MakeStatic(TEXT("Tool"));
	Done = MakeStatic(TEXT("Done"));
	Plate = MakeStatic(TEXT("Plate"));
	Dough = MakeStatic(TEXT("Dough"));
}

void AKofteKitchen::BeginPlay()
{
	Super::BeginPlay();
	Game = UKofteGameSubsystem::Get(this);
	UKofteAssets* Assets = UKofteAssets::Get(this);
	if (!Assets) return;
	if (Game) Game->OnReset.AddWeakLambda(this, [this]() { Bits.Reset(); Tosses.Reset(); Flying.Reset(); bAutoPour = false; if (ChipRing) ChipRing->ClearInstances(); bDirty = true; });
	static const FName Mesh[NumFillings] = {FName("SM_KoftePiece"), FName("SM_LettuceShred"), FName("SM_ParsleySprig"), FName("SM_SauceDrop"), FName("SM_SauceDrop"), FName("SM_SauceDrop"), FName("SM_PickleSlices")};
	for (size_t I = 0; I < NumFillings; ++I)
	{
		UInstancedStaticMeshComponent* P = NewObject<UInstancedStaticMeshComponent>(this);
		P->SetStaticMesh(Assets->Mesh(Mesh[I]));
		P->SetMobility(EComponentMobility::Movable);
		P->SetupAttachment(RootComponent);
		P->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		P->SetCastShadow(I == 0);
		P->RegisterComponent();
		Piles.Add(P);
	}
	Drops = NewObject<UInstancedStaticMeshComponent>(this);
	Drops->SetStaticMesh(Assets->Mesh("SM_SauceDrop"));
	Drops->SetMobility(EComponentMobility::Movable);
	Drops->SetupAttachment(RootComponent);
	Drops->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Drops->SetCastShadow(false);
	Drops->RegisterComponent();
	for (int32 I = 0; I < NumDrops; ++I) Drops->AddInstance(FTransform::Identity);
	Drops->SetVisibility(false);
	ChipRing = NewObject<UInstancedStaticMeshComponent>(this);
	ChipRing->SetStaticMesh(Assets->Mesh("SM_CornChip"));
	ChipRing->SetMobility(EComponentMobility::Movable);
	ChipRing->SetupAttachment(RootComponent);
	ChipRing->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	ChipRing->SetVisibility(false);
	ChipRing->RegisterComponent();
	for (int32 I = 0; I < 2; ++I)
	{
		Bottles[I] = NewObject<UStaticMeshComponent>(this);
		Bottles[I]->SetStaticMesh(Assets->Mesh(I == 0 ? FName("SM_BottlePomegranate") : FName("SM_BottleHot")));
		Bottles[I]->SetMobility(EComponentMobility::Movable);
		Bottles[I]->SetupAttachment(RootComponent);
		Bottles[I]->SetUsingAbsoluteLocation(true); // yoğurma tezgâhına geçince şişeler yerinde kalır
		Bottles[I]->SetUsingAbsoluteRotation(true);
		Bottles[I]->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Bottles[I]->SetVisibility(false);
		Bottles[I]->RegisterComponent();
	}
	// Sosların rengi malzemeden gelir
	Pile(EIngredient::Lemon)->SetMaterial(0, Assets->Material("M_LemonJuice"));
	Pile(EIngredient::Pomegranate)->SetMaterial(0, Assets->Material("M_SaucePomegranate"));
	Pile(EIngredient::HotSauce)->SetMaterial(0, Assets->Material("M_SauceHot"));
	Plate->SetStaticMesh(Assets->Mesh("SM_PlateOval"));
	Plate->SetRelativeRotation(FRotator(0, 90, 0)); // uzun kenarı sağa sola
	Dough->SetStaticMesh(Assets->Mesh("SM_KofteMound"));
}

// Dokunulacak yerler dükkânın yerleşiminden okunur: sahnede hangi kap neredeyse orası
void AKofteKitchen::FindSpots(const AKofteShop* Shop)
{
	SpotList.Reset();
	const FKoftePoint* P = Shop->GetLayout().Point(TEXT("wrap"));
	if (!P) return;
	const FTransform Board(FRotator(0, KofteUE::ActorYaw(P->Yaw), 0), P->Target + FVector(0, 0, 0.18));
	static const TMap<FName, EIngredient> Trays = {{"SM_TrayKofte", EIngredient::CigKofte}, {"SM_TrayLettuce", EIngredient::Lettuce}, {"SM_TrayParsley", EIngredient::Parsley},
		{"SM_TrayLemon", EIngredient::Lemon}, {"SM_TrayPickle", EIngredient::Pickle}, {"SM_TrayChips", EIngredient::Chips}};
	for (const FKofteItem& I : Shop->GetLayout().Items)
	{
		if (!I.Tag.IsEmpty() && !KofteTagVisible(I.Tag, Game->Sim().Shop)) continue;
		const FVector At = Board.InverseTransformPosition(I.Transform.GetLocation());
		if (FMath::Abs(At.Y) > 130.0 || FMath::Abs(At.X) > 70.0) continue;
		if (const EIngredient* W = Trays.Find(I.Mesh)) SpotList.Add({ESpot::Tray, *W, At + FVector(0, 0, 9), FVector2D(17.0, 10.0), false, FVector::ZeroVector});
		else if (I.Mesh == "SM_LavashStack") SpotList.Add({ESpot::Lavash, EIngredient::Lavash, At + FVector(0, 0, 4), FVector2D(17.0, 17.0), true, At + FVector(-19, 0, 0)});
		else if (I.Mesh == "SM_PaperStack") SpotList.Add({ESpot::Paper, EIngredient::Paper, At + FVector(0, 0, 5), FVector2D(16.0, 16.0), true, At + FVector(-15, 0, 0)});
	}
	for (int32 I = 0; I < 2; ++I)
	{
		SpotList.Add({ESpot::Bottle, I == 0 ? EIngredient::Pomegranate : EIngredient::HotSauce, BottleHome[I] + FVector(0, 0, 10), FVector2D(6.5, 6.0), true, BottleHome[I] + FVector(-9, 0, 0)});
		Bottles[I]->SetWorldLocationAndRotation(Board.TransformPosition(BottleHome[I]), FRotator(0, Board.Rotator().Yaw - 90.0, 0));
		Bottles[I]->SetVisibility(true);
	}
	// Aynı malzemenin birden çok kabı varsa etiket tahtaya en yakınında (yan yanaysalar ortalarında) bir kez yazılır
	for (int32 W = 0; W <= static_cast<int32>(Idx(EIngredient::Chips)); ++W)
	{
		FSpot* Best = nullptr;
		for (FSpot& S : SpotList) if (S.Kind == ESpot::Tray && S.What == static_cast<EIngredient>(W) && (!Best || FMath::Abs(S.At.Y) < FMath::Abs(Best->At.Y) - 0.5)) Best = &S;
		if (!Best) continue;
		Best->bLabel = true;
		Best->LabelAt = FVector(Best->At.X - 11.0, Best->At.Y, -2.0);
		for (const FSpot& S : SpotList) if (&S != Best && S.What == Best->What && S.Kind == ESpot::Tray && FMath::Abs(S.At.Y - Best->At.Y) < 22.0) { Best->LabelAt.Y = (S.At.Y + Best->At.Y) * 0.5; break; }
	}
}

const AKofteKitchen::FSpot* AKofteKitchen::SpotUnder(const FVector2D& S) const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	FVector From, Dir;
	if ((BoardNow != EKofteBoard::Wrap && BoardNow != EKofteBoard::Plate) || !PC || !PC->DeprojectScreenPositionToWorld(static_cast<float>(S.X), static_cast<float>(S.Y), From, Dir)) return nullptr;
	From = GetActorTransform().InverseTransformPosition(From);
	Dir = GetActorTransform().InverseTransformVector(Dir);
	if (Dir.Z > -0.05) return nullptr;
	const FSpot* Best = nullptr;
	double Near = 1.0; // 1: kabın tam kenarı
	for (const FSpot& P : SpotList)
	{
		const FVector Hit = From + Dir * ((P.At.Z - From.Z) / Dir.Z);
		double D = FMath::Max(FMath::Abs(Hit.X - P.At.X) / P.Half.X, FMath::Abs(Hit.Y - P.At.Y) / P.Half.Y);
		if (P.Kind == ESpot::Bottle) // dik duran şişe: gövdesinin ve ağzının üstü de sayılır
			for (const double Z : {-9.0, 9.0}) { const FVector H = From + Dir * ((P.At.Z + Z - From.Z) / Dir.Z); D = FMath::Min(D, FMath::Max(FMath::Abs(H.X - P.At.X) / P.Half.X, FMath::Abs(H.Y - P.At.Y) / P.Half.Y)); }
		if (D < Near) { Near = D; Best = &P; }
	}
	return Best;
}

float AKofteKitchen::Grams(EIngredient What) const
{
	if (!Game || !Game->HasGame()) return 0.0f;
	const FGameSim& S = Game->Sim();
	return BoardNow == EKofteBoard::Plate ? S.Plate.GramsOf(What) : S.Wrap.GramsOf(What);
}

int32 AKofteKitchen::Level(EIngredient What) const
{
	for (int32 I = Tosses.Num() - 1; I >= 0; --I) if (Tosses[I].What == What) return Tosses[I].To;
	if (What == EIngredient::Chips) return Game && Game->HasGame() && Game->Sim().Plate.HasChips() ? 1 : 0;
	return PortionLevel(What, Grams(What), Product);
}

bool AKofteKitchen::Tap(EIngredient What)
{
	if (!Game || !Game->HasGame()) return false;
	const FGameSim& S = Game->Sim();
	UKofteAudio* Audio = UKofteAudio::Get(this);
	auto Say = [&](const FText& Text) { Message = Text; MessageLeft = 2.4f; if (Audio) Audio->Play("S_UIError", 0.5f); return false; };
	if (BoardNow == EKofteBoard::Wrap)
	{
		if (What == EIngredient::Chips) return Say(INVTEXT("Mısır cipsi yalnız tabağa konur"));
		if (S.Wrap.Stage() == EWrapStage::Empty) return Say(INVTEXT("Önce lavaşa dokun, tahtaya serilsin"));
		if (S.Wrap.Stage() != EWrapStage::Lavash) return Say(INVTEXT("Sarmaya başladın: artık malzeme eklenmez"));
	}
	else if (BoardNow == EKofteBoard::Plate) { if (!S.Plate.IsActive()) StartPlate(); }
	else return false;
	const int32 To = Level(What) + 1;
	if (To > (What == EIngredient::Chips ? 1 : MaxPortion)) return Say(INVTEXT("Bu malzeme zaten en çok miktarda"));
	if (S.Stock.Amount(What) <= 0.0f) { Report(ECookResult::NoStock); return false; }
	if (Tosses.Num() >= 12) return false;
	FToss T;
	T.What = What;
	T.To = To;
	double Near = 1.0e9;
	for (const FSpot& P : SpotList) if (P.What == What && FMath::Abs(P.At.Y) < Near) { Near = FMath::Abs(P.At.Y); T.From = P.At; }
	if (Tosses.Num() == 0) { ToolBefore = ToolNow == EKofteTool::Fold || ToolNow == EKofteTool::Roll ? EKofteTool::Spread : ToolNow; PointerUp(); }
	Tosses.Add(T);
	if (Audio) Audio->Play("S_UIClick", 0.4f, 0.9f + 0.12f * To); // her basamakta bir ton yukarı
	return true;
}

void AKofteKitchen::StepToss(float Dt)
{
	if (Tosses.Num() == 0) return;
	FGameSim& S = Game->Sim();
	FToss& T = Tosses[0];
	if (!T.bReady)
	{
		T.bReady = true;
		float Falling = 0.0f; // önceki dokunuştan hâlâ havada olan da sayılır
		for (const FFlying& F : Flying) if (F.What == T.What) Falling += F.Grams;
		if (T.What == EIngredient::Chips) T.Drops.Add({FVec2(0, 0), 1.0f});
		else for (const FPortionDrop& D : PortionDrops(T.What, PortionGrams(T.What, T.To, Product) - Grams(T.What) - Falling, (TossSide++ % 2) != 0, S.Rng)) T.Drops.Add(D);
		SetTool(ToolFor(T.What));
	}
	T.Age += Dt * (S.IsFed() ? 1.35f : 1.0f) * S.RestBoost() * (1.0f + 0.55f * static_cast<float>(FMath::Min(4, Tosses.Num() - 1))); // art arda dokunuşta el hızlanır
	const float A = T.Age;
	auto Row = [&T](float U) { const int32 N = T.Drops.Num(); if (N == 0) return FVector::ZeroVector; const FVec2 P0 = T.Drops[0].At, P1 = T.Drops[N - 1].At; return FVector(FMath::Lerp(P0.Y, P1.Y, U), FMath::Lerp(P0.X, P1.X, U), 0.0); };
	FVector At = T.From;
	bAutoPour = false;
	if (A < ReachT) { At = FMath::Lerp(FVector(-4, 10, 0), T.From, static_cast<double>(FMath::SmoothStep(0.0f, 1.0f, A / ReachT))); TossLift = 9.0f; }
	else if (A < ReachT + GrabT) { const float U = (A - ReachT) / GrabT; TossLift = 9.0f - 8.0f * FMath::Sin(U * PI); } // avuç kaba dalar
	else if (A < ReachT + GrabT + CarryT) { const float U = (A - ReachT - GrabT) / CarryT; At = FMath::Lerp(T.From, Row(0.0f), static_cast<double>(FMath::SmoothStep(0.0f, 1.0f, U))); TossLift = 9.0f + 6.0f * FMath::Sin(U * PI); }
	else
	{
		const float U = FMath::Clamp((A - ReachT - GrabT - CarryT) / SweepT, 0.0f, 1.0f);
		At = Row(U);
		TossLift = 8.0f;
		bAutoPour = true;
		const int32 Due = FMath::Min(T.Drops.Num(), FMath::FloorToInt(U * T.Drops.Num() + 0.999f));
		for (; T.Done < Due; ++T.Done)
		{
			const FPortionDrop& D = T.Drops[T.Done];
			Flying.Add({T.What, FVector(D.At.Y + FMath::FRandRange(-1.0f, 1.0f), D.At.X + FMath::FRandRange(-1.0f, 1.0f), IsPourable(T.What) ? 5.0f : 10.0f), FVector2f(D.At.X, D.At.Y), D.Grams, 0.0f, IsPourable(T.What) ? 0.05f : 0.15f, FMath::FRandRange(0.0f, 360.0f)});
		}
		if (T.What == EIngredient::Pomegranate || T.What == EIngredient::HotSauce) { if (UKofteAudio* Audio = UKofteAudio::Get(this)) Audio->Loop("S_SaucePour", 0.9f); }
	}
	World = GetActorTransform().TransformPosition(FVector(At.X, At.Y, 0.0));
	Cm = LastCm = FVector2D(At.Y, At.X);
	if (A < ReachT + GrabT + CarryT + SweepT) return;
	if (UKofteAudio* Audio = UKofteAudio::Get(this)) Audio->Loop("S_SaucePour", 0.0f);
	bAutoPour = false;
	Tosses.RemoveAt(0);
	if (Tosses.Num() == 0)
	{
		TossLift = 0.0f;
		const bool bGoOn = bHeldBack;
		SetTool(ToolBefore);
		if (bGoOn) PointerDown(Screen_); // el işteyken tahtaya basılı tutulan parmak şimdi yaymaya başlar
	}
}

// Avuçtan bırakılan parçalar düşer; yere değdikleri anda stoktan düşülüp benzetime yazılır
void AKofteKitchen::StepFlying(float Dt)
{
	if (Flying.Num() == 0) return;
	bBitsMoved = true;
	for (int32 I = 0; I < Flying.Num();)
	{
		Flying[I].Age += Dt;
		if (Flying[I].Age < Flying[I].Time) { ++I; continue; }
		const FFlying F = Flying[I];
		Flying.RemoveAt(I);
		Land(F);
	}
}

void AKofteKitchen::Land(const FFlying& F)
{
	FGameSim& S = Game->Sim();
	UKofteAudio* Audio = UKofteAudio::Get(this);
	if (BoardNow == EKofteBoard::Plate) { AddPlateTopping(F.What, F.Grams); return; }
	if (F.What == EIngredient::CigKofte)
	{
		const ECookResult R = S.CookKofte(F.To.X, F.To.Y, F.Grams);
		Report(R);
		if (R != ECookResult::Ok) return;
		bDirty = true;
		if (Audio) Audio->PlayAny(TEXT("S_KofteSquish"), 3, 0.7f);
		return;
	}
	Drop(F.What, FVector2D(F.To.X, F.To.Y), F.Grams, 1.0f, IsPourable(F.What));
	if (Audio && SoundTimer <= 0.0f && !IsPourable(F.What)) { SoundTimer = 0.2f; Audio->Play(F.What == EIngredient::Lettuce ? "S_LettuceDrop" : F.What == EIngredient::Pickle ? "S_PickleDrop" : "S_ParsleySprinkle"); }
	else if (Audio && SoundTimer <= 0.0f && F.What == EIngredient::Lemon) { SoundTimer = 0.9f; Audio->Play("S_LemonSqueeze"); }
}

// Eldeki şişe tezgâhtaki yerinden kalkar
void AKofteKitchen::PlaceBottles()
{
	for (int32 I = 0; I < 2; ++I) if (Bottles[I] && SpotList.Num()) Bottles[I]->SetVisibility(!(ToolMesh->IsVisible() && ToolNow == BottleTool[I]));
}

UInstancedStaticMeshComponent* AKofteKitchen::Pile(EIngredient What) { return Piles[static_cast<int32>(Idx(What)) - 1]; }

void AKofteKitchen::Open(EKofteBoard InBoard, AKofteCharacter* Who, const AKofteShop* Shop)
{
	if (!Game || !Game->HasGame() || !Shop) return;
	BoardNow = InBoard;
	Chef = Who;
	if (Who) Who->GetMesh()->SetCastShadow(false); // tezgâha güneş vurmaz: 62 bin üçgen gölge haritasına boşuna çizilmesin
	bDown = bPouring = bHeldBack = false;
	Tosses.Reset();
	Flying.Reset();
	TossLift = 0.0f;
	bAutoPour = false;
	PourTime = 0.0f;
	bDirty = true;
	Sync();
	FindSpots(Shop);
	const FKoftePoint* P = Shop->GetLayout().Point(InBoard == EKofteBoard::Knead ? TEXT("knead") : TEXT("wrap"));
	if (P)
	{
		// Hedef nokta tahtanın tam üst yüzeyi: lavaş aynı düzlemde kalırsa bazı ekran kartlarında tahtayla iç içe görünüyor
		SetActorLocationAndRotation(P->Target + FVector(0, 0, 0.18), FRotator(0, KofteUE::ActorYaw(P->Yaw), 0));
		// Klipler çalışma noktasının 45,5 cm gerisinde durulduğunu varsayar (animations.json -> contact)
		const FVector Back = -FRotator(0, KofteUE::ActorYaw(P->Yaw), 0).Vector() * 45.5;
		if (Who) Who->Work(FVector(P->Target.X + Back.X, P->Target.Y + Back.Y, P->Stand.Z), P->Yaw);
	}
	SetTool(InBoard == EKofteBoard::Knead ? EKofteTool::Knead : InBoard == EKofteBoard::Plate ? EKofteTool::Piece : EKofteTool::Spread);
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController()) PC->SetViewTargetWithBlend(this, 0.4f, VTBlend_Cubic);
	if (InBoard == EKofteBoard::Knead && !Game->Sim().Batch.IsActive() && Game->Sim().KneadStart(MixGrams) != ECommand::Ok) { Message = INVTEXT("Yoğurmak için en az 200 g köfte harcı gerekir"); MessageLeft = 4.0f; }
}

void AKofteKitchen::Close()
{
	if (BoardNow == EKofteBoard::None) return;
	PointerUp();
	for (const FFlying& F : TArray<FFlying>(Flying)) Land(F); // havadaki parça yarım kalmaz
	Flying.Reset();
	Tosses.Reset();
	TossLift = 0.0f;
	bAutoPour = bHeldBack = false;
	bPouring = false;
	BoardNow = EKofteBoard::None;
	bDirty = true;
	Present(NAME_None);
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Loop("S_SaucePour", 0.0f);
	if (Chef) { Chef->GetMesh()->SetCastShadow(true); if (UKofteAnimInstance* Pose = Chef->Anim()) Pose->Hold(0.0f); Chef->Stand(); }
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController()) PC->SetViewTargetWithBlend(PC->GetPawn(), 0.35f, VTBlend_Cubic);
}

// Kamera tahtayı her ekran oranında (telefon dahil) tam gösterir
void AKofteKitchen::CalcCamera(float, FMinimalViewInfo& Out)
{
	FVector2D Size(1920, 1080);
	if (const UGameViewportClient* V = GetWorld()->GetGameViewport()) V->GetViewportSize(Size);
	const float Aspect = static_cast<float>(Size.X / FMath::Max(1.0, Size.Y));
	const bool bKnead = BoardNow == EKofteBoard::Knead;
	const FVector Eye = GetActorTransform().TransformPosition(bKnead ? FVector(-34, 0, 60) : FVector(-32, 0, 76));
	const FVector At = GetActorTransform().TransformPosition(bKnead ? FVector(3, 0, 2) : FVector(13, 0, 0));
	Out.Location = Eye;
	Out.Rotation = (At - Eye).Rotation();
	// Sarma ve tabakta bütün kaplar görünür: en dar ekranda bile yanlara 74 cm sığar
	const float HalfV = bKnead ? 21.0f : FMath::Max(24.5f, FMath::RadiansToDegrees(FMath::Atan(74.0f / 88.0f / Aspect)));
	Out.FOV = FMath::RadiansToDegrees(2.0f * FMath::Atan(FMath::Tan(FMath::DegreesToRadians(HalfV)) * Aspect));
	Out.PostProcessBlendWeight = 0.0f;
}

bool AKofteKitchen::ToBoard(const FVector2D& S, FVector2D& OutCm, FVector& OutWorld) const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	FVector From, Dir;
	if (!PC || !PC->DeprojectScreenPositionToWorld(static_cast<float>(S.X), static_cast<float>(S.Y), From, Dir) || Dir.Z > -0.05) return false;
	OutWorld = From + Dir * ((GetActorLocation().Z - From.Z) / Dir.Z);
	const FVector L = GetActorTransform().InverseTransformPosition(OutWorld);
	OutCm = FVector2D(L.Y, L.X);
	return true;
}

void AKofteKitchen::SetTool(EKofteTool T)
{
	PointerUp();
	ToolNow = T;
	UKofteAssets* Assets = UKofteAssets::Get(this);
	FName Mesh;
	switch (T)
	{
	case EKofteTool::Lemon: Mesh = "SM_LemonWedge"; break;
	case EKofteTool::Pomegranate: Mesh = "SM_BottlePomegranate"; break;
	case EKofteTool::HotSauce: Mesh = "SM_BottleHot"; break;
	case EKofteTool::Lettuce: Mesh = "SM_LettuceLeaf"; break;
	case EKofteTool::Parsley: Mesh = "SM_ParsleySprig"; break;
	case EKofteTool::Pickle: Mesh = "SM_PickleSlices"; break;
	case EKofteTool::Water: Mesh = "SM_WaterBottle"; break;
	default: break;
	}
	ToolMesh->SetStaticMesh(Mesh.IsNone() || !Assets ? nullptr : Assets->Mesh(Mesh));
	ToolMesh->SetRelativeScale3D(FVector(T == EKofteTool::Lettuce ? 0.36 : T == EKofteTool::Pickle ? 0.6 : T == EKofteTool::Water ? 1.3 : 1.0)); // avuçtaki tutam: tahtayı kapatmaz
	ToolTilt = 0.0f;
	const FName Liquid = T == EKofteTool::Water ? FName("M_Glass") : T == EKofteTool::Lemon ? FName("M_LemonJuice") : T == EKofteTool::Pomegranate ? FName("M_SaucePomegranate") : FName("M_SauceHot");
	if (Drops && Assets) { Drops->SetVisibility(false); Drops->SetMaterial(0, Assets->Material(Liquid)); }
	if (!Game || !Game->HasGame()) return;
	RollLead = 0.0f;
}

void AKofteKitchen::PointerDown(const FVector2D& S)
{
	PourTime = 0.0f;
	if (BoardNow == EKofteBoard::None || !ToBoard(S, Cm, World)) return;
	Screen_ = S;
	if (const FSpot* Spot = SpotUnder(S))
	{
		const bool bPress = BoardNow == EKofteBoard::Plate && Spot->What == EIngredient::CigKofte; // tabakta köfte avuçta sıkılır: basılı tutulur
		if (!bPress)
		{
			if (Spot->Kind == ESpot::Lavash) { if (BoardNow == EKofteBoard::Wrap) { if (Game->Sim().Wrap.Stage() == EWrapStage::Empty) LayLavash(); } }
			else if (Spot->Kind == ESpot::Paper) { if (BoardNow == EKofteBoard::Wrap && Game->Sim().Wrap.Stage() == EWrapStage::Rolled) Pack(EPackaging::Paper); }
			else Tap(Spot->What);
			return;
		}
	}
	if (Tosses.Num()) { bHeldBack = true; return; } // el malzeme taşıyor: bitince parmak hâlâ basılıysa sürer
	if (BoardNow == EKofteBoard::Wrap && Game->Sim().Wrap.Stage() == EWrapStage::Empty) { if (Cm.Size() < 24.0) LayLavash(); return; }
	LastCm = StartCm = Cm;
	bDown = true;
	DropTimer = SoundTimer = 0.0f;
	GripNow = 0.0f;
	BitDebt = 0.0f;
	FoldStart = Game->Sim().Wrap.SideFold();
	if (ToolNow == EKofteTool::Piece && Game->Sim().Plate.IsActive() == false) StartPlate();
}

// Su ve isot iki yolla eklenir: düğmenin kendisine basılı tutarak ya da aracı seçip hamurun üstünde basılı tutarak
void AKofteKitchen::Pour(EKofteTool T, bool bOn)
{
	bPouring = bOn && BoardNow == EKofteBoard::Knead && Game && Game->Sim().Batch.IsActive();
	if (bPouring)
	{
		if (ToolNow != T) SetTool(T);
		PourTime = SoundTimer = 0.0f;
		return;
	}
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Loop("S_SaucePour", 0.0f);
	if (JustPoured()) SetTool(EKofteTool::Knead);
}

void AKofteKitchen::Season(float Dt)
{
	FKneadBatch& B = Game->Sim().Batch;
	UKofteAudio* Audio = UKofteAudio::Get(this);
	if (ToolNow == EKofteTool::Water) { B.AddWater(170.0f * Dt); if (Audio) Audio->Loop("S_SaucePour", 1.0f); }
	else if (ToolNow == EKofteTool::Isot)
	{
		B.AddIsot(16.0f * Dt);
		if (SoundTimer <= 0.0f && Audio) { SoundTimer = 0.5f; Audio->Play("S_ParsleySprinkle"); }
	}
}

void AKofteKitchen::PointerMove(const FVector2D& S) { Screen_ = S; if (Tosses.Num() == 0) ToBoard(S, Cm, World); }

void AKofteKitchen::PointerUp()
{
	bHeldBack = false;
	if (!bDown) return;
	bDown = false;
	RollLead = RollPressure = 0.0f;
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Loop("S_SaucePour", 0.0f);
	// Avuçta sıkılan parça bırakılınca tabağa konur
	if (BoardNow == EKofteBoard::Plate && ToolNow == EKofteTool::Piece && GripNow > 0.08f)
	{
		const ECookResult R = Game->Sim().PlatePiece(PieceGrams, FMath::Min(GripNow, 1.0f));
		Report(R);
		if (R == ECookResult::Ok)
		{
			LayPiece(Game->Sim().Plate.Pieces() - 1, GripNow);
			bDirty = true;
			if (UKofteAudio* A = UKofteAudio::Get(this)) A->PlayAny(TEXT("S_KofteSquish"), 3);
		}
	}
	GripNow = 0.0f;
}

void AKofteKitchen::Report(ECookResult R)
{
	switch (R)
	{
	case ECookResult::NoStock: Message = INVTEXT("Bu malzeme bitti. Telefondan sipariş ver."); break;
	case ECookResult::NeedKofte: Message = INVTEXT("Önce lavaşa çiğ köfte koy"); break;
	case ECookResult::OffLavash: Message = INVTEXT("Lavaşın dışına döküldü"); break;
	case ECookResult::Overfilled: Message = INVTEXT("Daha fazlası sığmaz"); break;
	case ECookResult::Torn: Message = INVTEXT("Lavaş yırtıldı! Çöpe atıp yeniden başla."); if (Chef) Chef->Emote(EKofteFace::Surprised, 2.0f); break;
	default: return;
	}
	MessageLeft = 2.6f;
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Play("S_UIError", 0.6f);
}

void AKofteKitchen::LayLavash()
{
	const ECookResult R = Game->Sim().CookLavash();
	Report(R);
	if (R != ECookResult::Ok) return;
	Bits.Reset();
	Present(NAME_None);
	LavashIn = 0.0f;
	bDirty = true;
	SetTool(EKofteTool::Spread);
	if (UKofteAnimInstance* A = Chef ? Chef->Anim() : nullptr) A->Play("WrapLay", false, 0.12f, 1.9f, "WrapIdle");
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Play("S_LavashPlace");
}

void AKofteKitchen::Pack(EPackaging Type)
{
	const ECookResult R = Game->Sim().CookPack(Type);
	Report(R);
	if (R != ECookResult::Ok) return;
	Bits.Reset();
	bDirty = true;
	Present(Type == EPackaging::Paper ? "SM_DurumPaper" : "SM_TakeawayBag");
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Play("S_PaperWrap");
	if (Chef) Chef->Emote(EKofteFace::Smile, 1.6f);
	Game->Flush();
	OnFinished.Broadcast();
}

// Biten ürün tahtada belirir, bir an görünür, sonra sağdaki tepsiye kayar. Boş ad: hemen gizle
void AKofteKitchen::Present(FName Mesh)
{
	UKofteAssets* Assets = UKofteAssets::Get(this);
	DoneAge = Mesh.IsNone() || !Assets ? -1.0f : 0.0f;
	Done->SetVisibility(DoneAge >= 0.0f);
	if (DoneAge < 0.0f) return;
	Done->SetStaticMesh(Assets->Mesh(Mesh));
	// Kamera tepeden bakar: paket çantası ön yüzü yukarı gelecek şekilde yatar, dürüm hafif çapraz durur
	const bool bBag = Mesh == "SM_TakeawayBag", bRoll = Mesh == "SM_DurumPaper";
	DoneTurn = bBag ? FRotationMatrix::MakeFromXZ(FVector::UnitY(), FVector::UnitX()).Rotator() : FRotator(0, bRoll ? 104 : 90, 0);
	DoneAt = bBag ? FVector(-15, 0, 6.0) : FVector(0, 0, bRoll ? 2.8 : 0.2);
	Done->SetRelativeTransform(FTransform(DoneTurn, DoneAt, FVector(0.6)));
}

void AKofteKitchen::StartPlate()
{
	const ECookResult R = Game->Sim().PlateStart();
	Report(R);
	if (R == ECookResult::Ok) { Bits.Reset(); Present(NAME_None); bDirty = true; if (UKofteAudio* A = UKofteAudio::Get(this)) A->Play("S_PlateSet"); }
}

void AKofteKitchen::BuildChipRing()
{
	TArray<FTransform> Ring;
	for (int32 I = 0; I < 14; ++I)
	{
		const float A = UE_TWO_PI * static_cast<float>(I) / 14.0f;
		const FVector At(FMath::Sin(A) * 7.8, FMath::Cos(A) * 11.8, 2.6 + 0.4 * (I % 2));
		Ring.Add(FTransform(FRotator(FMath::FRandRange(38.0f, 60.0f), static_cast<float>(FVector(At.X, At.Y, 0).Rotation().Yaw) + FMath::FRandRange(-14.0f, 14.0f), 0.0f), At));
	}
	ChipRing->ClearInstances();
	ChipRing->AddInstances(Ring, false);
}

// Bitmiş tabaktaki dizilişin aynısı: altta dört parça yan yana, üstüne iki; fazlası öne ve arkaya
void AKofteKitchen::LayPiece(int32 Index, float Grip)
{
	static const float Row[10][4] = {{-7.8f, -0.4f, 8.0f, 0.7f}, {-3.4f, -1.2f, 2.0f, 0.7f}, {1.0f, -1.4f, -2.0f, 0.7f}, {5.4f, -0.8f, -8.0f, 0.7f}, {-5.0f, 0.4f, 84.0f, 3.5f},
		{2.6f, -0.2f, 98.0f, 3.5f}, {-1.2f, 0.2f, 90.0f, 6.2f}, {-3.0f, 5.6f, 88.0f, 0.9f}, {5.4f, 5.2f, 94.0f, 0.9f}, {1.0f, -6.6f, 90.0f, 0.9f}};
	const float* At = Row[FMath::Clamp(Index, 0, 9)];
	Bits.Add({EIngredient::CigKofte, FVector2f(At[0], At[1]), At[3], At[2] + FMath::FRandRange(-5.0f, 5.0f), FMath::Lerp(1.08f, 0.9f, Grip)});
}

// Tahtadaki görüntü benzetimle aynı olsun: gün bitince ya da yeni oyunda eskisi kalmaz, yüklenen kayıtta yarım tabak yeniden dizilir
void AKofteKitchen::Sync()
{
	if (!Game || !Game->HasGame()) { Bits.Reset(); return; }
	const FGameSim& S = Game->Sim();
	if (S.Wrap.Stage() == EWrapStage::Empty && !S.Plate.IsActive()) Bits.Reset();
	if (!S.Plate.IsActive()) return;
	int32 Laid = 0;
	for (const FBit& B : Bits) Laid += B.What == EIngredient::CigKofte ? 1 : 0;
	for (; Laid < S.Plate.Pieces(); ++Laid) LayPiece(Laid, 0.6f);
	if (S.Plate.HasChips() && ChipRing->GetInstanceCount() == 0) BuildChipRing();
}

void AKofteKitchen::AddPlateTopping(EIngredient What, float Given)
{
	if (What == EIngredient::Chips) // paketiyle konur: tabağın çevresine dizilir
	{
		const ECookResult C = Game->Sim().PlateTopping(What, 1.0f);
		Report(C);
		if (C != ECookResult::Ok) return;
		BuildChipRing();
		ChipRing->SetVisibility(true);
		if (UKofteAudio* A = UKofteAudio::Get(this)) A->Play("S_PaperWrap", 0.7f, 1.5f);
		if (AKofteParticles* Motes = AKofteParticles::Get(this)) Motes->Burst(EKofteMote::Speck, GetActorLocation() + FVector(0, 0, 4), 12, 9.0f, 0.8f);
		return;
	}
	const float Amount = Given > 0.0f ? Given : ToppingTarget(Idx(What) - Idx(EIngredient::Lettuce), EAmount::Light, Info(EProduct::Portion).ToppingScale);
	const ECookResult R = Game->Sim().PlateTopping(What, Amount);
	Report(R);
	if (R != ECookResult::Ok) return;
	const bool bSauce = What == EIngredient::Lemon || What == EIngredient::Pomegranate || What == EIngredient::HotSauce;
	TArray<FBit> Pieces = Bits.FilterByPredicate([](const FBit& B) { return B.What == EIngredient::CigKofte; });
	const float Part = Given > 0.0f ? Given / FMath::Max(0.1f, ToppingTarget(Idx(What) - Idx(EIngredient::Lettuce), EAmount::Light, Info(EProduct::Portion).ToppingScale)) : 1.0f; // tutamın küçüğü az parça bırakır
	const int32 N = FMath::Max(1, FMath::RoundToInt((What == EIngredient::Pickle ? 2.0f : What == EIngredient::Lettuce ? 7.0f : 6.0f) * Part));
	const float Side = FMath::FRandRange(0.0f, UE_TWO_PI); // her tutam tabağın bir yanına düşer
	for (int32 I = 0; I < N; ++I)
	{
		if (bSauce && Pieces.Num()) // sos parçaların üstüne gezdirilir
		{
			const FBit& P = Pieces[FMath::RandRange(FMath::Max(0, Pieces.Num() - 4), Pieces.Num() - 1)];
			const float Along = FMath::FRandRange(-2.4f, 2.4f), Yaw = FMath::DegreesToRadians(P.Yaw);
			Bits.Add({What, P.At + FVector2f(FMath::Sin(Yaw), FMath::Cos(Yaw)) * Along, P.Height + 3.3f * P.Scale, FMath::FRandRange(0.0f, 360.0f), FMath::FRandRange(0.7f, 1.0f)});
			continue;
		}
		const float Ang = Side + FMath::FRandRange(-0.9f, 0.9f), Rad = FMath::FRandRange(0.66f, 0.80f); // yeşillik kenarda, köftenin çevresinde
		Bits.Add({What, FVector2f(FMath::Cos(Ang) * Rad * 15.0f, FMath::Sin(Ang) * Rad * 10.2f), FMath::FRandRange(1.0f, 1.9f), FMath::FRandRange(0.0f, 360.0f), FMath::FRandRange(0.85f, 1.1f)});
	}
	bDirty = true;
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Play(What == EIngredient::Lettuce ? "S_LettuceDrop" : What == EIngredient::Pickle ? "S_PickleDrop" : What == EIngredient::Parsley ? "S_ParsleySprinkle" : "S_LemonSqueeze");
}

void AKofteKitchen::FinishPlate()
{
	const ECookResult R = Game->Sim().PlateFinish();
	Report(R);
	if (R != ECookResult::Ok) return;
	Bits.Reset();
	bDirty = true;
	Present(Game->Sim().Tray.back().Drink == EProduct::ChipsPlate ? "SM_PlateChips" : "SM_PlatePortion");
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Play("S_PlateSet");
	Game->Flush();
	OnFinished.Broadcast();
}

void AKofteKitchen::FinishKnead()
{
	if (Game->Sim().KneadFinish() != ECommand::Ok) { Message = INVTEXT("Hamur henüz çiğ: yoğurmaya devam et"); MessageLeft = 2.5f; return; }
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Play("S_UISuccess");
	if (Chef) Chef->Emote(EKofteFace::HappyClosed, 2.0f);
	OnFinished.Broadcast();
}

void AKofteKitchen::Discard()
{
	Tosses.Reset();
	Flying.Reset();
	bAutoPour = false;
	TossLift = 0.0f;
	if (BoardNow != EKofteBoard::Knead) SetTool(BoardNow == EKofteBoard::Plate ? EKofteTool::Piece : EKofteTool::Spread);
	Game->Sim().CookDiscard();
	Bits.Reset();
	bDirty = true;
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Play("S_PaperWrap", 0.6f, 0.8f);
}

void AKofteKitchen::Drop(EIngredient What, const FVector2D& At, float Rate, float Dt, bool bLiquid)
{
	FGameSim& S = Game->Sim();
	const float Amount = Rate * Dt, X = static_cast<float>(At.X), Y = static_cast<float>(At.Y);
	const ECookResult R = bLiquid ? S.CookPour(What, X, Y, Amount) : S.CookSprinkle(What, X, Y, Amount);
	if (R != ECookResult::Ok) { if (MessageLeft <= 0.0f) Report(R); return; }
	// Görünen parça sayısı gramla orantılıdır
	BitDebt += Amount * (What == EIngredient::Lettuce ? 0.75f : What == EIngredient::Parsley ? 2.6f : What == EIngredient::Pickle ? 0.16f : 4.5f);
	while (BitDebt >= 1.0f && Bits.Num() < 420)
	{
		BitDebt -= 1.0f;
		const float Spread = bLiquid ? 0.35f : 2.4f;
		const FVector2f P(X + FMath::FRandRange(-Spread, Spread), Y + FMath::FRandRange(-Spread, Spread));
		if (P.Size() > FWrapBuild::RadiusCm) continue;
		// Sonradan eklenen üstte görünsün: altında kalan yeşilliğin kalınlığı eklenir
		float Leaves = 0.0f;
		for (const FBit& B : Bits)
		{
			if (B.What != EIngredient::Lettuce && B.What != EIngredient::Parsley) continue;
			if (FVector2f::DistSquared(B.At, P) < 9.0f) Leaves += B.What == EIngredient::Lettuce ? 0.24f : 0.12f;
		}
		Leaves = FMath::Min(Leaves, What == EIngredient::Lettuce ? 0.5f : What == EIngredient::Parsley ? 1.1f : 1.9f);
		if (!bLiquid) if (AKofteParticles* Motes = AKofteParticles::Get(this)) Motes->Burst(EKofteMote::Speck, GetActorTransform().TransformPosition(FVector(P.Y, P.X, 2.5)), 1, 1.0f, What == EIngredient::Lettuce || What == EIngredient::Parsley ? 0.3f : 0.7f);
		Bits.Add({What, P, S.Wrap.HeightAt(P.X, P.Y) * 0.55f + Leaves + (bLiquid ? 0.12f : 0.3f), FMath::FRandRange(0.0f, 360.0f), FMath::FRandRange(0.8f, 1.15f)});
	}
	bDirty = true;
}

void AKofteKitchen::Apply(float Dt)
{
	FGameSim& S = Game->Sim();
	UKofteAudio* Audio = UKofteAudio::Get(this);
	const FVector2D Delta = Cm - LastCm;
	const float X = static_cast<float>(Cm.X), Y = static_cast<float>(Cm.Y);
	const float Speed = static_cast<float>(Delta.Size()) / FMath::Max(Dt, 0.001f); // cm/sn
	DropTimer -= Dt;
	SoundTimer -= Dt;
	auto Sound = [&](FName Name, float Every) { if (SoundTimer <= 0.0f && Audio) { SoundTimer = Every; Audio->Play(Name); } };

	if (BoardNow == EKofteBoard::Wrap)
	{
		switch (ToolNow)
		{
		case EKofteTool::Spread:
			if (Delta.SizeSquared() > 0.01)
			{
				S.Wrap.Spread(static_cast<float>(LastCm.X), static_cast<float>(LastCm.Y), X, Y, 0.62f);
				bDirty = true;
				Sound("S_KofteSpread", 0.5f);
			}
			break;
		case EKofteTool::Fold:
			if (S.Wrap.FoldSides(FoldStart + static_cast<float>(FMath::Abs(Cm.X - StartCm.X)) / 13.0f) == ECookResult::Ok) { bDirty = true; if (Speed > 4.0f) Sound("S_LavashPlace", 0.6f); }
			break;
		case EKofteTool::Roll:
		{
			// Parmak rulonun önünden çeker: aradaki mesafe hem hızı hem sıkılığı verir
			if (S.Wrap.Stage() != EWrapStage::Lavash && S.Wrap.Stage() != EWrapStage::Rolling) break;
			RollLead = FMath::Clamp(RollLead + static_cast<float>(Delta.Y), 0.0f, 9.0f);
			RollPressure = FMath::Clamp(RollLead / 6.5f, 0.0f, 1.0f);
			const float Step = FMath::Min(RollLead, RollLead * 5.0f * Dt + 0.0f);
			RollLead -= Step;
			if (Step > 0.0005f)
			{
				const ECookResult R = S.Wrap.Roll(Step / RollTravel, static_cast<float>(Delta.X) * 0.22f, RollPressure, Dt);
				Report(R);
				bDirty = true;
				Sound("S_WrapRoll", 0.9f);
			}
			break;
		}
		default: break;
		}
	}
	else if (BoardNow == EKofteBoard::Plate && ToolNow == EKofteTool::Piece)
	{
		GripNow = FMath::Min(1.15f, GripNow + Dt / 1.15f); // 0.6 civarı ideal: parmak izi çıkar ama ezilmez
	}
	else if (BoardNow == EKofteBoard::Knead && S.Batch.IsActive())
	{
		if (ToolNow == EKofteTool::Water || ToolNow == EKofteTool::Isot) Season(Dt);
		else if (Speed > 3.0f)
		{
			S.Batch.Knead(FMath::Clamp(Speed / 70.0f, 0.15f, 1.0f), Dt);
			DoughSpin += static_cast<float>(Delta.X * LastCm.Y - Delta.Y * LastCm.X) * -1.1f;
			DoughSquash = FMath::Min(1.0f, DoughSquash + Speed * Dt * 0.06f);
			if (SoundTimer <= 0.0f && Audio) { SoundTimer = 0.42f; Audio->PlayAny(TEXT("S_KofteSquish"), 3, 0.8f); }
		}
	}
}

void AKofteKitchen::Upload(UProceduralMeshComponent* Mesh, const FMeshBuffers& B, bool& bCreated) const
{
	const int32 N = static_cast<int32>(B.Positions.size());
	if (N < 3) { Mesh->ClearAllMeshSections(); bCreated = false; return; }
	TArray<FVector> V, Nm;
	TArray<FVector2D> UV;
	V.SetNumUninitialized(N);
	Nm.SetNumUninitialized(N);
	UV.SetNumUninitialized(N);
	for (int32 I = 0; I < N; ++I)
	{
		const size_t K = static_cast<size_t>(I);
		V[I] = Local(B.Positions[K]);
		Nm[I] = Local(B.Normals[K]);
		UV[I] = FVector2D(B.UVs[K].X, B.UVs[K].Y);
	}
	const FProcMeshSection* Old = bCreated ? Mesh->GetProcMeshSection(0) : nullptr;
	if (Old && Old->ProcVertexBuffer.Num() == N && Old->ProcIndexBuffer.Num() == static_cast<int32>(B.Indices.size()))
	{
		Mesh->UpdateMeshSection_LinearColor(0, V, Nm, UV, TArray<FLinearColor>(), TArray<FProcMeshTangent>());
		return;
	}
	TArray<int32> T;
	T.SetNumUninitialized(static_cast<int32>(B.Indices.size()));
	for (int32 I = 0; I < T.Num(); ++I) T[I] = static_cast<int32>(B.Indices[static_cast<size_t>(I)]);
	// Eksen değişimi üçgen yönünü çevirmiş olabilir: ilk geçerli üçgeni köşe normaliyle karşılaştır
	for (int32 I = 0; I + 2 < T.Num(); I += 3)
	{
		const FVector G = FVector::CrossProduct(V[T[I + 1]] - V[T[I + 2]], V[T[I]] - V[T[I + 2]]);
		if (G.SizeSquared() < 1e-6) continue;
		if (FVector::DotProduct(G, Nm[T[I]]) < 0.0) for (int32 K = 0; K + 2 < T.Num(); K += 3) Swap(T[K + 1], T[K + 2]);
		break;
	}
	TArray<FLinearColor> White;
	White.Init(FLinearColor::White, N);
	Mesh->CreateMeshSection_LinearColor(0, V, T, Nm, UV, White, TArray<FProcMeshTangent>(), false);
	bCreated = true;
}

void AKofteKitchen::PlaceBits()
{
	const FGameSim& S = Game->Sim();
	const bool bPlate = BoardNow == EKofteBoard::Plate;
	const FLavashSurface Surface(S.Wrap);
	TArray<FTransform> T[NumFillings];
	const bool bPacked = !bPlate && (S.Wrap.Stage() == EWrapStage::Empty || S.Wrap.Stage() == EWrapStage::Packed);
	if (!bPacked)
	{
		for (const FBit& B : Bits)
		{
			// Ruloya giren yeşillik lavaşın içinde kalır; yalnızca katlanmamış uçlardan biraz taşar
			const bool bInRoll = !bPlate && Surface.IsRolled(B.At.Y);
			if (bInRoll && (FMath::Abs(B.At.X) < 8.0f || S.Wrap.SideFold() > 0.45f)) continue;
			const FVec3 P = bPlate ? FVec3(B.At.X, B.At.Y, B.Height) : Surface.Map(B.At.X, B.At.Y, bInRoll ? 1.0f : B.Height);
			const float Scale = B.Scale * BitScale(B.What) * (bInRoll ? 0.5f : 1.0f);
			const bool bDrop = B.What == EIngredient::Lemon || B.What == EIngredient::Pomegranate || B.What == EIngredient::HotSauce;
			const bool bFlat = bDrop || (bPlate && B.What == EIngredient::CigKofte);
			T[Idx(B.What) - 1].Add(FTransform(FRotator(bFlat ? 0 : (B.Yaw * 7.0f - FMath::FloorToFloat(B.Yaw * 7.0f / 24.0f) * 24.0f) - 12.0f, B.Yaw, 0), Local(P), FVector(Scale)));
		}
	}
	for (const FFlying& F : Flying)
	{
		if (F.What == EIngredient::Chips || IsPourable(F.What)) continue; // sosun damlalarını şişe çizer
		const float U = F.Age / F.Time;
		const float Land0 = bPlate ? 2.0f : S.Wrap.HeightAt(F.To.X, F.To.Y);
		const int32 N = F.What == EIngredient::CigKofte ? 1 : 4;
		for (int32 K = 0; K < N; ++K)
		{
			const FVector Side = N == 1 ? FVector::ZeroVector : FVector(FMath::Sin(K * 2.4 + F.Yaw), FMath::Cos(K * 2.4 + F.Yaw), 0.0) * 1.6 + FVector(0, 0, K * 0.9);
			const FVector P(FMath::Lerp(F.From.X, static_cast<double>(F.To.Y), static_cast<double>(U)) + Side.X, FMath::Lerp(F.From.Y, static_cast<double>(F.To.X), static_cast<double>(U)) + Side.Y, FMath::Lerp(F.From.Z + Side.Z, static_cast<double>(Land0), static_cast<double>(U * U)));
			T[Idx(F.What) - 1].Add(FTransform(FRotator(40.0f * U * (K + 1), F.Yaw + 70.0f * U + 80.0f * K, 0), P, FVector(F.What == EIngredient::CigKofte ? 0.8f : BitScale(F.What))));
		}
	}
	for (size_t I = 0; I < NumFillings; ++I)
	{
		UInstancedStaticMeshComponent* P = Piles[static_cast<int32>(I)];
		if (P->GetInstanceCount() == T[I].Num() && T[I].Num()) P->BatchUpdateInstancesTransforms(0, T[I], false, true, true);
		else { P->ClearInstances(); if (T[I].Num()) P->AddInstances(T[I], false); }
	}
}

void AKofteKitchen::Rebuild()
{
	const FGameSim& S = Game->Sim();
	const EWrapStage Stage = S.Wrap.Stage();
	const bool bShow = Stage != EWrapStage::Empty && Stage != EWrapStage::Packed && BoardNow != EKofteBoard::Plate;
	Lavash->SetVisibility(bShow);
	Fill->SetVisibility(bShow);
	if (bShow)
	{
		if (UKofteAssets* Assets = UKofteAssets::Get(this); Assets && !Lavash->GetMaterial(0))
		{
			Lavash->SetMaterial(0, Assets->Material("M_Lavash"));
			Fill->SetMaterial(0, Assets->Material("M_CigKofte"));
		}
		const FLavashSurface Surface(S.Wrap);
		Buffers.Clear();
		BuildLavashMesh(Surface, Buffers);
		Upload(Lavash, Buffers, bLavashMade);
		Buffers.Clear();
		BuildFillMesh(S.Wrap, Surface, Buffers);
		bool bFill = false; // iç malzemenin topolojisi değişir: her seferinde yeniden kurulur
		Upload(Fill, Buffers, bFill);
	}
	Plate->SetVisibility(BoardNow == EKofteBoard::Plate && S.Plate.IsActive());
	ChipRing->SetVisibility(BoardNow == EKofteBoard::Plate && S.Plate.IsActive() && S.Plate.HasChips());
	PlaceBits();
}

// Elindeki malzeme imlecin (parmağın) olduğu yere gider. Şişenin ağzı döküldüğü noktanın tam üstündedir, gövdesi sağ elde kalır ve
// noktayı kapatmaz; basılı tutunca eğilir, damlalar ağzından düşer.
void AKofteKitchen::PlaceTool(float Dt)
{
	const FGameSim& S = Game->Sim();
	const AKofteController* PC = Cast<AKofteController>(GetWorld()->GetFirstPlayerController());
	const bool bToss = Tosses.Num() > 0, bGrabbed = bToss && Tosses[0].Age > ReachT + GrabT * 0.5f;
	const bool bPress = bToss ? bAutoPour : bDown || bPouring, bHeld = bToss ? bGrabbed : bPress || !(PC && PC->bTouch); // parmak kalkınca eldeki de kaybolur; farede imleci izler
	const bool bDough = BoardNow == EKofteBoard::Knead && S.Batch.IsActive();
	const bool bShow = bHeld && ToolMesh->GetStaticMesh() && ((bDough && ToolNow == EKofteTool::Water) || bToss);
	const bool bBottle = ToolNow == EKofteTool::Water || ToolNow == EKofteTool::Pomegranate || ToolNow == EKofteTool::HotSauce;
	const FVector At = bPouring ? FVector(3, 0, 0) : GetActorTransform().InverseTransformPosition(World); // X ileri, Y sağ
	const double Ground = bDough ? 9.0 : 0.8;
	const FVector Lift(0, 0, bToss ? TossLift : 0.0f);
	FVector Mouth = At + FVector(0, 0, Ground + 13.0); // şişe yoksa (isot) avuçtan serpilir
	HandAt = FVector::ZeroVector;
	ToolMesh->SetVisibility(bShow);
	if (!bShow) ToolTilt = 0.0f;
	else if (bBottle)
	{
		ToolTilt = FMath::FInterpTo(ToolTilt, bPress ? 1.0f : 0.0f, Dt, 12.0f);
		const double Turn = FMath::DegreesToRadians(FMath::Lerp(22.0, 126.0, static_cast<double>(ToolTilt)));
		const double Long = ToolMesh->GetStaticMesh()->GetBounds().BoxExtent.Z * 2.0 * ToolMesh->GetRelativeScale3D().Z;
		const FVector Up = FVector(0.30, -0.954, 0.0) * FMath::Sin(Turn) + FVector(0, 0, FMath::Cos(Turn)); // dibinden ağzına
		Mouth = At + FMath::Lerp(FVector(0, 2.5, 21.0), FVector(0, 0, 5.0), static_cast<double>(ToolTilt)) + FVector(0, 0, Ground) + (bPress ? FVector::ZeroVector : Lift * 0.5);
		ToolMesh->SetRelativeLocationAndRotation(Mouth - Up * Long, FRotationMatrix::MakeFromZX(Up, FVector::ForwardVector).Rotator());
		HandAt = Mouth - Up * (Long * 0.60); // gövdenin ortası avucun içinde
		GripUp = Up;
	}
	else
	{
		ToolMesh->SetRelativeRotation(FMath::RInterpTo(ToolMesh->GetRelativeRotation(), FRotator(bPress ? -20 : 0, 30, 0), Dt, 14.0f));
		ToolMesh->SetRelativeLocation(At + FVector(1, 2, bToss ? TossLift - 2.0f : bPress ? 5.0f : 7.0f));
		Mouth = At + FVector(0, 0, 5.0);
	}

	const bool bFlow = bPress && ((bShow && (bBottle ? ToolTilt > 0.7f : ToolNow == EKofteTool::Lemon)) || (bDough && ToolNow == EKofteTool::Isot));
	Drops->SetVisibility(bFlow);
	if (!bFlow) return;
	const double Now = GetWorld()->GetTimeSeconds();
	const bool bFlakes = ToolNow == EKofteTool::Isot;
	TArray<FTransform> Fall;
	Fall.Reserve(NumDrops);
	for (int32 I = 0; I < NumDrops; ++I)
	{
		const double F = FMath::Frac(Now * (bFlakes ? 1.7 : 2.8) + static_cast<double>(I) / NumDrops); // 0 ağızda, 1 tahtada; hızlanarak düşer
		const double Wide = bFlakes ? 3.0 : 0.12;
		const FVector P(Mouth.X + FMath::Sin(I * 2.4) * Wide, Mouth.Y + FMath::Cos(I * 3.7) * Wide, FMath::Lerp(Mouth.Z, Ground, F * F));
		Fall.Add(FTransform(FRotator(0, I * 47.0, 0), P, bFlakes ? FVector(0.35) : ToolNow == EKofteTool::Water ? FVector(0.9, 1.1, 9.0) : FVector(0.55, 0.65, 5.0 + 3.0 * F))); // düşerken uzar
	}
	Drops->BatchUpdateInstancesTransforms(0, Fall, false, true, true);
}

void AKofteKitchen::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!Game || !Game->HasGame()) return;
	MessageLeft = FMath::Max(0.0f, MessageLeft - Dt);
	if (BoardNow != EKofteBoard::None) { SoundTimer -= Tosses.Num() + Flying.Num() ? Dt : 0.0f; StepToss(Dt); StepFlying(Dt); }
	if (BoardNow != EKofteBoard::None && bDown && Tosses.Num() == 0) { ToBoard(Screen_, Cm, World); Apply(Dt); }
	if (bPouring && BoardNow == EKofteBoard::Knead && Game->Sim().Batch.IsActive()) { PourTime += Dt; SoundTimer -= Dt; Season(Dt); }
	LastCm = Cm;
	if (bDirty) { bDirty = bBitsMoved = false; Rebuild(); }
	else if (bBitsMoved) { bBitsMoved = false; PlaceBits(); }

	// serilen lavaş yumuşakça yerine oturur
	if (LavashIn < 1.0f)
	{
		LavashIn = FMath::Min(1.0f, LavashIn + Dt * 2.8f);
		const float E = 1.0f - FMath::Pow(1.0f - LavashIn, 3.0f);
		Lavash->SetRelativeScale3D(FVector(FMath::Lerp(0.72, 1.0, static_cast<double>(E))));
		Lavash->SetRelativeLocation(FVector(0, 0, 5.0 * (1.0 - E)));
	}

	if (DoneAge >= 0.0f)
	{
		DoneAge += Dt;
		const float In = FMath::Clamp(DoneAge / 0.28f, 0.0f, 1.0f), Pop = 1.0f + 2.7f * FMath::Pow(In - 1.0f, 3.0f) + 1.7f * FMath::Square(In - 1.0f); // yumuşak taşma
		const float Out = FMath::SmoothStep(0.0f, 1.0f, FMath::Clamp((DoneAge - 1.35f) / 0.4f, 0.0f, 1.0f));
		Done->SetRelativeTransform(FTransform(DoneTurn, DoneAt + FVector(4.0, 52.0, 6.0) * Out, FVector(FMath::Lerp(0.6f, 1.0f, Pop))));
		if (Out >= 1.0f) Present(NAME_None);
	}

	const FGameSim& S = Game->Sim();
	const bool bKnead = BoardNow == EKofteBoard::Knead && S.Batch.IsActive();
	Dough->SetVisibility(bKnead);
	if (bKnead)
	{
		DoughSquash = FMath::Max(0.0f, DoughSquash - Dt * 1.6f);
		const float Grow = FMath::Pow(S.Batch.YieldGrams() / 1400.0f, 1.0f / 3.0f);
		Dough->SetRelativeTransform(FTransform(FRotator(0, DoughSpin * 6.0f, 0), FVector::ZeroVector, FVector(Grow * (1.0f + 0.12f * DoughSquash), Grow * (1.0f + 0.12f * DoughSquash), Grow * (1.0f - 0.2f * DoughSquash))));
		// renk: kuru bulgurdan isotlu, parlak kırmızıya
		Dough->SetCustomPrimitiveDataFloat(0, FMath::Clamp(S.Batch.Development(), 0.0f, 1.0f));
	}

	PlaceTool(Dt);
	PlaceBottles();

	// Elleri: sağ el parmağı izler, sararken iki el birlikte çalışır
	if (UKofteAnimInstance* A = Chef && BoardNow != EKofteBoard::None ? Chef->Anim() : nullptr)
	{
		const bool bBoth = ToolNow == EKofteTool::Roll || ToolNow == EKofteTool::Fold || BoardNow == EKofteBoard::Knead;
		const FVector Right = GetActorRightVector();
		const bool bToss = Tosses.Num() > 0;
		const float On = bToss ? 1.0f : A->Action() == "WrapLay" ? 0.0f : bDown ? 1.0f : 0.35f;
		const FVector Palm = World + FVector(0, 0, bToss ? TossLift + 1.5f : bDown ? 5.5f : 10.0f);
		if (!HandAt.IsZero() && !bBoth) // sağ el şişeyi kavrar: dikken yandan, eğikken üstten; başparmak ağza bakar
		{
			const FVector Side = FMath::Lerp(FVector(0.25, -1.0, 0.0), FVector(0.0, 0.0, -1.0), static_cast<double>(ToolTilt));
			A->Reach(0, GetActorTransform().TransformPosition(HandAt), 1.0f);
			A->Hold(0.85f, GetActorTransform().TransformVectorNoScale(GripUp), GetActorTransform().TransformVectorNoScale((Side - GripUp * (Side | GripUp)).GetSafeNormal()));
		}
		else A->Hold(bToss && !bAutoPour && Tosses[0].Age > ReachT + GrabT * 0.4f ? 0.7f : 0.0f); // kaptan alınan tutam avuçta, bırakırken el açılır
		if (HandAt.IsZero() || bBoth) A->Reach(0, Palm + Right * (bBoth ? 8.0 : 1.5), On);
		A->Reach(1, Palm - Right * 8.0, bBoth ? On : 0.0f);
		if (A->Action() != "WrapLay" || bToss) A->Play("WrapIdle", true, 0.25f);
	}
}

FText AKofteKitchen::Hint() const
{
	if (MessageLeft > 0.0f) return Message;
	if (!Game || !Game->HasGame()) return FText::GetEmpty();
	const FGameSim& S = Game->Sim();
	if (BoardNow == EKofteBoard::Knead)
	{
		if (!S.Batch.IsActive()) return INVTEXT("Köfte harcı yok");
		if (S.Batch.Moisture() < 0.42f) return INVTEXT("Su ekle: harç hâlâ kuru");
		if (S.Batch.HeatC() > 34.0f) return INVTEXT("Hamur ısındı: biraz yavaşla");
		return S.Batch.Development() < 0.95f ? INVTEXT("Dairesel hareketle yoğur") : INVTEXT("Kıvamı tam: bitir");
	}
	if (BoardNow == EKofteBoard::Plate) return S.Plate.Pieces() == 0 ? INVTEXT("Basılı tut, avucunda sık; yeşil bölgede bırak") : INVTEXT("Parça ekle, kaplara dokunup garnitür koy, tabağı bitir");
	switch (S.Wrap.Stage())
	{
	case EWrapStage::Empty: return INVTEXT("Lavaşa ya da tahtaya dokun: lavaş serilsin");
	case EWrapStage::Rolling: return INVTEXT("Yukarı doğru çekerek sar; yeşil bölge ideal sıkılık");
	case EWrapStage::Rolled: return INVTEXT("Kâğıda dokunup sar ya da paket yap");
	case EWrapStage::Torn: return INVTEXT("Lavaş yırtıldı: çöpe at");
	default: break;
	}
	if (S.Wrap.GramsOf(EIngredient::CigKofte) < 20.0f) return INVTEXT("Çiğ köfte kabına dokun: 1 az, 2 orta, 3 çok");
	if (S.Wrap.Coverage() < 0.62f || S.Wrap.Evenness() < 0.55f) return INVTEXT("Parmağını lavaşta gezdir, köfteyi yay");
	return INVTEXT("Kaplara dokunup malzeme ekle, sonra katla ve sar");
}
