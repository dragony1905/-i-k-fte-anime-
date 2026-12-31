#include "Audio/KofteAudio.h"
#include "Audio/KofteSynth.h"
#include "Core/KofteAssets.h"
#include "Core/KofteGameSubsystem.h"
#include "Core/KofteUserSettings.h"
#include "People/KofteCrowd.h"
#include "People/KoftePerson.h"
#include "Components/AudioComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundWave.h"
#include "TimerManager.h"

UKofteAudio* UKofteAudio::Get(const UObject* Context)
{
	const UWorld* World = Context ? Context->GetWorld() : nullptr;
	return World ? World->GetSubsystem<UKofteAudio>() : nullptr;
}

void UKofteAudio::OnWorldBeginPlay(UWorld& World)
{
	Super::OnWorldBeginPlay(World);
	if (const TSharedPtr<FJsonObject> Root = UKofteAssets::LoadJson(TEXT("audio")))
	{
		const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
		if (Root->TryGetArrayField(TEXT("sounds"), List))
		{
			for (const TSharedPtr<FJsonValue>& V : *List)
			{
				const TSharedPtr<FJsonObject> O = V->AsObject();
				if (!O) continue;
				const FName Name(*O->GetStringField(TEXT("name")));
				Gains.Add(Name, static_cast<float>(O->GetNumberField(TEXT("gain"))));
				if (O->GetStringField(TEXT("category")) == TEXT("music")) MusicNames.Add(Name);
				if (O->GetStringField(TEXT("category")).StartsWith(TEXT("amb"))) AmbientNames.Add(Name);
			}
		}
	}
	auto MakeAttenuation = [this](float Inner, float Falloff)
	{
		USoundAttenuation* A = NewObject<USoundAttenuation>(this);
		A->Attenuation.bAttenuate = true;
		A->Attenuation.bSpatialize = true;
		A->Attenuation.AttenuationShapeExtents = FVector(Inner);
		A->Attenuation.FalloffDistance = Falloff;
		return A;
	};
	Near = MakeAttenuation(160.0f, 1500.0f);
	Far = MakeAttenuation(500.0f, 5500.0f);
	Ambience = NewObject<UKofteSynthWave>(this);
	AmbiencePlayer = UGameplayStatics::CreateSound2D(this, Ambience, 1.0f, 1.0f, 0.0f, nullptr, false, false);
	if (UKofteGameSubsystem* Game = UKofteGameSubsystem::Get(this)) Game->OnEvent.AddUObject(this, &UKofteAudio::OnEvent);
}

void UKofteAudio::Deinitialize()
{
	if (GetWorld() && GetWorld()->GetGameInstance())
	{
		if (UKofteGameSubsystem* Game = GetWorld()->GetGameInstance()->GetSubsystem<UKofteGameSubsystem>()) Game->OnEvent.RemoveAll(this);
	}
	Super::Deinitialize();
}

float UKofteAudio::Volume(FName Sound) const
{
	const UKofteUserSettings* S = UKofteUserSettings::Get();
	return Gain(Sound) * S->MasterVolume * (MusicNames.Contains(Sound) ? S->MusicVolume : AmbientNames.Contains(Sound) ? S->AmbientVolume : S->SfxVolume);
}

void UKofteAudio::Play(FName Sound, float V, float Pitch)
{
	UKofteAssets* Assets = UKofteAssets::Get(this);
	USoundWave* W = Assets ? Assets->Sound(Sound) : nullptr;
	if (!W) return;
	if (W->bLooping) HushLater(UGameplayStatics::SpawnSound2D(this, W, V * Volume(Sound), Pitch), W);
	else UGameplayStatics::PlaySound2D(this, W, V * Volume(Sound), Pitch);
}

void UKofteAudio::PlayAt(FName Sound, const FVector& At, float V, bool bFar)
{
	UKofteAssets* Assets = UKofteAssets::Get(this);
	USoundWave* W = Assets ? Assets->Sound(Sound) : nullptr;
	if (!W) return;
	const float Pitch = FMath::FRandRange(0.95f, 1.05f);
	if (W->bLooping) HushLater(UGameplayStatics::SpawnSoundAtLocation(this, W, At, FRotator::ZeroRotator, V * Volume(Sound), Pitch, 0.0f, bFar ? Far : Near), W);
	else UGameplayStatics::PlaySoundAtLocation(this, W, At, FRotator::ZeroRotator, V * Volume(Sound), Pitch, 0.0f, bFar ? Far : Near);
}

// Döngü olarak kaydedilmiş bir ses (mırıltı, telefon zili) tek sefer istenirse kendi uzunluğu kadar çalınıp söndürülür; kendi hâline bırakılsa hiç susmaz
void UKofteAudio::HushLater(UAudioComponent* Player, const USoundWave* W) const
{
	if (!Player) return;
	constexpr float Fade = 0.4f;
	FTimerHandle Handle;
	GetWorld()->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateWeakLambda(Player, [Player] { Player->FadeOut(Fade, 0.0f); }), FMath::Max(0.5f, W->Duration - Fade), false);
}

void UKofteAudio::PlayAny(const TCHAR* Prefix, int32 Count, float V) { Play(FName(*FString::Printf(TEXT("%s%d"), Prefix, FMath::RandRange(1, Count))), V, FMath::FRandRange(0.94f, 1.06f)); }
void UKofteAudio::PlayAnyAt(const TCHAR* Prefix, int32 Count, const FVector& At, float V) { PlayAt(FName(*FString::Printf(TEXT("%s%d"), Prefix, FMath::RandRange(1, Count))), At, V); }

void UKofteAudio::Loop(FName Sound, float V)
{
	FLoop* L = Loops.Find(Sound);
	if (!L)
	{
		if (V <= 0.001f) return;
		UKofteAssets* Assets = UKofteAssets::Get(this);
		USoundWave* W = Assets ? Assets->Sound(Sound) : nullptr;
		if (!W) return;
		UAudioComponent* C = UGameplayStatics::CreateSound2D(this, W, 0.001f, 1.0f, 0.0f, nullptr, false, false);
		if (!C) return;
		C->bIsUISound = MusicNames.Contains(Sound); // duraklatınca müzik sürer
		Players.Add(Sound, C);
		L = &Loops.Add(Sound, {C, 0.0f, 0.0f});
	}
	L->Target = V;
}

UAudioComponent* UKofteAudio::Hang(FName Sound, bool bFar)
{
	UKofteAssets* Assets = UKofteAssets::Get(this);
	USoundWave* W = Assets ? Assets->Sound(Sound) : nullptr;
	return W ? UGameplayStatics::SpawnSoundAtLocation(this, W, FVector::ZeroVector, FRotator::ZeroRotator, 0.001f, 1.0f, 0.0f, bFar ? Far : Near, nullptr, false) : nullptr;
}

void UKofteAudio::Voice(int32 VisitId, const TCHAR* Mood)
{
	UKofteGameSubsystem* Game = UKofteGameSubsystem::Get(this);
	const Kofte::FVisit* V = Game && Game->HasGame() ? Game->Sim().FindVisit(VisitId) : nullptr;
	if (!V) return;
	const bool bFemale = Kofte::Info(Game->Sim().Town.Residents[static_cast<size_t>(V->Resident)].Type).bFemale;
	FVector At = KofteUE::ToUE(Kofte::FVec2(0, 7), 1.5);
	for (TActorIterator<AKofteCrowd> It(GetWorld()); It; ++It) if (const AKoftePerson* P = It->FindVisitor(VisitId)) At = P->HeadLocation();
	PlayAt(FName(*FString::Printf(TEXT("S_Voice%s%s"), Mood, bFemale ? TEXT("F") : TEXT("M"))), At);
}

void UKofteAudio::OnEvent(const Kofte::FEvent& E)
{
	using Kofte::EEvent;
	switch (E.Type)
	{
	case EEvent::DayStarted: Play("S_DayStart"); break;
	case EEvent::DayEnded: Play("S_DayEnd"); break;
	case EEvent::CustomerEntered: Play("S_DoorChime"); break;
	case EEvent::OrderTaken: Voice(E.A, TEXT("Neutral")); break;
	case EEvent::ItemRejected: Play("S_UIError"); break;
	case EEvent::ItemDelivered: Play("S_PlateSet"); break;
	case EEvent::OrderCompleted: Voice(E.A, TEXT("Happy")); break;
	case EEvent::Paid: Play("S_RegisterDing"); Play("S_Coins", 0.8f); break;
	case EEvent::CustomerLeftAngry: Voice(E.A, TEXT("Angry")); break;
	case EEvent::DeliveryArrived: Play("S_Bell"); break;
	case EEvent::NewRegular: Play("S_Cheer", 0.7f); break;
	case EEvent::LevelUp: Play("S_LevelUp"); break;
	case EEvent::QuestCompleted: case EEvent::StaffJoined: case EEvent::BranchOpened: Play("S_UISuccess"); break;
	case EEvent::StockSpoiled: case EEvent::CashNegative: case EEvent::StaffQuit: Play("S_UIError", 0.7f); break;
	case EEvent::TrainArriving: PlayAt("S_StationChime", KofteUE::ToUE(Kofte::FVec2(-30.0f, 38.0f), 3.0), 1.0f, true); break;
	default: break;
	}
}

void UKofteAudio::Tick(float Dt)
{
	Super::Tick(Dt);
	using namespace Kofte;
	const UKofteGameSubsystem* Game = UKofteGameSubsystem::Get(this);
	const bool bGame = Game && Game->HasGame() && !bMenu;
	FName Want("S_MusicMenu");
	float MusicLevel = 1.0f;
	Kofte::FAmbienceTarget Made; // dosyadan değil, o an üretilen sesler
	Inside = FMath::FInterpTo(Inside, bInside ? 1.0f : 0.0f, Dt, 3.0f);
	if (bGame)
	{
		const FGameSim& S = Game->Sim();
		const float Hour = S.Clock.Hour(), Out = 1.0f - 0.68f * Inside, Day = S.Clock.Sun().Daylight;
		const int32 Guests = static_cast<int32>(S.Visits.size());
		if (S.Phase() == EDayPhase::Night) Want = "S_MusicDayEnd";
		else if (Guests >= 5) Want = "S_MusicBusy";
		else if (S.Weather.IsRaining()) Want = "S_MusicRain";
		else Want = Hour >= 18.0f ? FName("S_MusicEvening") : FName("S_MusicDay");
		MusicLevel = FMath::Lerp(0.55f, 1.0f, Inside);

		Loop("S_AmbStreetDay", Day * Out);
		Loop("S_AmbStreetNight", (1.0f - Day) * Out);
		Loop("S_Birds", Day * Out * FMath::Clamp(1.0f - S.Weather.Rain * 3.0f, 0.0f, 1.0f) * (Hour < 11.0f ? 1.0f : 0.45f));
		const int32 Month = S.Clock.Month();
		Loop("S_Cicadas", Month >= 7 && Month <= 9 && Hour > 9.0f && Hour < 19.5f ? Out * (1.0f - S.Weather.Rain) : 0.0f);
		Made.Rain = S.Weather.Rain * Out * Out;
		Made.Wind = FMath::Clamp((S.Weather.Wind - 0.25f) * 1.3f, 0.0f, 1.0f) * Out;
		Made.Room = Inside;
		Made.Fridge = Inside * 0.6f;
		Made.Sink = Sink;
		Loop("S_CustomersMurmur", Inside * FMath::Clamp((Guests - 1) / 6.0f, 0.0f, 1.0f));
		Loop("S_KitchenBusy", Inside * (S.Staff.empty() || S.Phase() != EDayPhase::Open ? 0.0f : 0.5f));
		if (S.Weather.State == EWeather::HeavyRain && (ThunderIn -= Dt) <= 0.0f)
		{
			ThunderIn = FMath::FRandRange(18.0f, 55.0f);
			PlayAny(TEXT("S_Thunder"), 2, FMath::FRandRange(0.45f, 1.0f) * Out);
		}
	}
	else
	{
		if (!bMenu) MusicLevel = 0.0f;
		for (TPair<FName, FLoop>& L : Loops) if (!MusicNames.Contains(L.Key)) L.Value.Target = 0.0f; // ana menüye dönünce dükkânın, yağmurun ve sokağın sesi arkada kalmaz
	}
	if (Song != Want)
	{
		if (!Song.IsNone()) Loop(Song, 0.0f);
		Song = Want;
	}
	Loop(Song, MusicLevel);
	if (Ambience && AmbiencePlayer)
	{
		const UKofteUserSettings* Set = UKofteUserSettings::Get();
		Ambience->Set(Made, Set->MasterVolume * Set->AmbientVolume);
		if (!AmbiencePlayer->IsPlaying()) AmbiencePlayer->Play();
	}

	for (TPair<FName, FLoop>& L : Loops)
	{
		FLoop& P = L.Value;
		if (!P.Player) continue;
		const float Rate = MusicNames.Contains(L.Key) ? 0.45f : 1.2f;
		P.Now = FMath::FInterpConstantTo(P.Now, P.Target, Dt, Rate);
		if (P.Now > 0.002f)
		{
			if (!P.Player->IsPlaying()) P.Player->Play();
			P.Player->SetVolumeMultiplier(P.Now * Volume(L.Key));
		}
		else if (P.Player->IsPlaying()) P.Player->Stop();
	}
}
