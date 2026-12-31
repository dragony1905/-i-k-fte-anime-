#include "Core/KofteGameSubsystem.h"
#include "Engine/GameInstance.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CoreDelegates.h"

static const TCHAR* SaveSlot = TEXT("CigKofteci_Kayit1");

UKofteGameSubsystem* UKofteGameSubsystem::Get(const UObject* Context)
{
	const UGameInstance* GI = UGameplayStatics::GetGameInstance(Context);
	return GI ? GI->GetSubsystem<UKofteGameSubsystem>() : nullptr;
}

void UKofteGameSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	// Telefonda uygulama arka plana atılınca süreç kapatılabilir: ilerleme o anda yazılır.
	BackgroundHandle = FCoreDelegates::ApplicationWillEnterBackgroundDelegate.AddUObject(this, &UKofteGameSubsystem::OnBackground);
}

void UKofteGameSubsystem::Deinitialize()
{
	FCoreDelegates::ApplicationWillEnterBackgroundDelegate.Remove(BackgroundHandle);
	Game.Reset();
	Super::Deinitialize();
}

UWorld* UKofteGameSubsystem::GetTickableGameObjectWorld() const { return GetGameInstance() ? GetGameInstance()->GetWorld() : nullptr; }
void UKofteGameSubsystem::OnBackground() { if (Game) SaveGame(); }

void UKofteGameSubsystem::Tick(float DeltaTime)
{
	// Uzun takılmalarda (sekme değişimi, yükleme) en fazla 0.5 sn ileri sarılır.
	if (bRunning) Accumulator += FMath::Min(DeltaTime, 0.5f) * Speed; // dururken de komutların olayları (sipariş, kampanya) dağıtılır
	if (bRunning) Game->TickPlay(DeltaTime); // rulet çarkı ve fare pisti
	while (bRunning && Accumulator >= StepSeconds)
	{
		OnBeforeStep.Broadcast();
		Game->Tick(StepSeconds);
		Accumulator -= StepSeconds;
		OnAfterStep.Broadcast();
	}
	Flush();
}

void UKofteGameSubsystem::Flush()
{
	if (!Game) return;
	for (const Kofte::FEvent& E : Game->TakeEvents())
	{
		OnEvent.Broadcast(E);
		if (E.Type == Kofte::EEvent::DayStarted) SaveGame(); // her sabah otomatik kayıt
	}
}

void UKofteGameSubsystem::NewGame(uint64 Seed)
{
	Game = MakeUnique<Kofte::FGameSim>(Seed ? Seed : static_cast<uint64>(FDateTime::UtcNow().GetTicks()));
	Accumulator = 0.0f;
	Roads.Clear();
	Game->Town.Lights = &Roads; // komşular yaya ışığına uyar
	OnReset.Broadcast();
	bRunning = true;
}

bool UKofteGameSubsystem::HasSave() const { return UGameplayStatics::DoesSaveGameExist(SaveSlot, 0); }

bool UKofteGameSubsystem::SaveGame()
{
	if (!Game) return false;
	const std::vector<uint8_t> Data = Game->Save();
	const TArray<uint8> Bytes(Data.data(), static_cast<int32>(Data.size()));
	const bool bOk = UGameplayStatics::SaveDataToSlot(Bytes, SaveSlot, 0);
	UE_CLOG(!bOk, LogKofte, Error, TEXT("Kayıt yazılamadı (%d bayt)"), Bytes.Num());
	return bOk;
}

bool UKofteGameSubsystem::LoadGame()
{
	TArray<uint8> Bytes;
	if (!UGameplayStatics::LoadDataFromSlot(Bytes, SaveSlot, 0)) return false;
	TUniquePtr<Kofte::FGameSim> Loaded = MakeUnique<Kofte::FGameSim>(1);
	std::string Error;
	if (!Kofte::FGameSim::Load(std::vector<uint8_t>(Bytes.GetData(), Bytes.GetData() + Bytes.Num()), *Loaded, &Error))
	{
		UE_LOG(LogKofte, Error, TEXT("Kayıt açılamadı: %s"), *KofteUE::Str(Error));
		return false;
	}
	Game = MoveTemp(Loaded);
	Accumulator = 0.0f;
	Roads.Clear();
	Game->Town.Lights = &Roads; // komşular yaya ışığına uyar
	OnReset.Broadcast();
	bRunning = true;
	return true;
}
