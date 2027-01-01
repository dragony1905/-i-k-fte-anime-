#include "Player/KofteController.h"
#include "Audio/KofteAudio.h"
#include "Core/KofteGameMode.h"
#include "Core/KofteGameSubsystem.h"
#include "Core/KoftePhoto.h"
#include "Core/KofteUserSettings.h"
#include "People/KofteCrowd.h"
#include "People/KoftePerson.h"
#include "Player/KofteCharacter.h"
#include "Player/KofteInteraction.h"
#include "UI/SKofteRoot.h"
#include "World/KofteDirector.h"
#include "World/KofteDistrict.h"
#include "World/KofteInterior.h"
#include "World/KofteShop.h"
#include "World/KofteSky.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "PipelineStateCache.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "HAL/PlatformMisc.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "HAL/FileManager.h"
#include "Misc/DateTime.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

using namespace Kofte;

AKofteController::AKofteController()
{
	PrimaryActorTick.bCanEverTick = true;
	Interact = CreateDefaultSubobject<UKofteInteraction>("Interaction");
	bAutoManageActiveCameraTarget = false; // kamera hedefini ekran modu belirler
}

UKofteGameSubsystem* AKofteController::Game() const { return UKofteGameSubsystem::Get(this); }
AKofteCharacter* AKofteController::Hero() const { return Cast<AKofteCharacter>(GetPawn()); }

UInputAction* AKofteController::Action(const TCHAR* Name, int32 Axes)
{
	UInputAction* A = NewObject<UInputAction>(this, Name);
	A->ValueType = Axes == 2 ? EInputActionValueType::Axis2D : Axes == 1 ? EInputActionValueType::Axis1D : EInputActionValueType::Boolean;
	Actions.Add(Name, A);
	return A;
}

void AKofteController::SetupInputComponent()
{
	Super::SetupInputComponent();
	UEnhancedInputComponent* In = Cast<UEnhancedInputComponent>(InputComponent);
	if (!In) { UE_LOG(LogKofte, Error, TEXT("Enhanced Input bileşeni yok (DefaultInput.ini)")); return; }
	Keys = NewObject<UInputMappingContext>(this, "Keys");

	UInputAction *Move = Action(TEXT("Move"), 2), *Look = Action(TEXT("Look"), 2), *Stick = Action(TEXT("Stick"), 2), *Zoom = Action(TEXT("Zoom"), 1);
	auto Button = [this](const TCHAR* Name) { return Action(Name, 0); };
	UInputAction *Jump = Button(TEXT("Jump")), *Run = Button(TEXT("Run")), *Use = Button(TEXT("Use")), *Other = Button(TEXT("UseOther")), *Phone = Button(TEXT("Phone")), *Map = Button(TEXT("Map"));
	UInputAction *View = Button(TEXT("View")), *BackKey = Button(TEXT("Back")), *Walk = Button(TEXT("Walk")), *Fast = Button(TEXT("Fast"));
	MapKeys();

	In->BindAction(Move, ETriggerEvent::Triggered, this, &AKofteController::OnMove);
	In->BindAction(Look, ETriggerEvent::Triggered, this, &AKofteController::OnLook);
	In->BindAction(Stick, ETriggerEvent::Triggered, this, &AKofteController::OnStick);
	In->BindAction(Zoom, ETriggerEvent::Triggered, this, &AKofteController::OnZoom);
	In->BindAction(Jump, ETriggerEvent::Started, this, &AKofteController::OnJump);
	In->BindAction(Run, ETriggerEvent::Started, this, &AKofteController::OnRun);
	In->BindAction(Use, ETriggerEvent::Started, this, &AKofteController::OnUse);
	In->BindAction(Use, ETriggerEvent::Completed, this, &AKofteController::OnUseEnd);
	In->BindActionValueLambda(Other, ETriggerEvent::Started, [this](const FInputActionValue&) { if (ModeNow == EKofteMode::Play) Interact->Use(1); }); // fare kamerada olduğu için ikinci öneri tuşla seçilir
	In->BindAction(Phone, ETriggerEvent::Started, this, &AKofteController::OnPhone);
	In->BindAction(Map, ETriggerEvent::Started, this, &AKofteController::OpenMap);
	In->BindAction(View, ETriggerEvent::Started, this, &AKofteController::ToggleCamera);
	In->BindAction(BackKey, ETriggerEvent::Started, this, &AKofteController::Back);
	In->BindActionValueLambda(Fast, ETriggerEvent::Started, [this](const FInputActionValue&) { bFast = true; });
	In->BindActionValueLambda(Walk, ETriggerEvent::Started, [this](const FInputActionValue&) { bWalkOnly = !bWalkOnly; });
	In->BindActionValueLambda(Fast, ETriggerEvent::Completed, [this](const FInputActionValue&) { bFast = false; });
	if (UEnhancedInputLocalPlayerSubsystem* Sub = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer())) Sub->AddMappingContext(Keys, 0);
}

// Tuşlar ayarlardan okunur; oyun kolu ve fare sabittir. Yedek tuşlar (oklar, T, P) oyuncu onları başka işe vermediyse çalışır
void AKofteController::MapKeys()
{
	if (!Keys) return;
	const UKofteUserSettings* S = UKofteUserSettings::Get();
	Keys->UnmapAll();
	TSet<FKey> Taken;
	for (const FKofteBind& B : UKofteUserSettings::AllBinds()) Taken.Add(S->KeyOf(B.Id));
	UInputAction* Move = Actions.FindChecked("Move");
	auto Axis = [this, Move](const FKey& Key, bool bVertical, bool bNegative)
	{
		FEnhancedActionKeyMapping& M = Keys->MapKey(Move, Key);
		if (bVertical) { UInputModifierSwizzleAxis* Swap = NewObject<UInputModifierSwizzleAxis>(this); Swap->Order = EInputAxisSwizzle::YXZ; M.Modifiers.Add(Swap); }
		if (bNegative) M.Modifiers.Add(NewObject<UInputModifierNegate>(this));
	};
	Axis(S->KeyOf("Forward"), true, false); Axis(S->KeyOf("Backward"), true, true); Axis(S->KeyOf("Right"), false, false); Axis(S->KeyOf("Left"), false, true);
	if (!Taken.Contains(EKeys::Up)) Axis(EKeys::Up, true, false);
	if (!Taken.Contains(EKeys::Down)) Axis(EKeys::Down, true, true);
	if (!Taken.Contains(EKeys::Right)) Axis(EKeys::Right, false, false);
	if (!Taken.Contains(EKeys::Left)) Axis(EKeys::Left, false, true);
	Keys->MapKey(Move, EKeys::Gamepad_Left2D).Modifiers.Add(NewObject<UInputModifierDeadZone>(this));
	Keys->MapKey(Actions.FindChecked("Look"), EKeys::Mouse2D);
	Keys->MapKey(Actions.FindChecked("Stick"), EKeys::Gamepad_Right2D).Modifiers.Add(NewObject<UInputModifierDeadZone>(this));
	Keys->MapKey(Actions.FindChecked("Zoom"), EKeys::MouseWheelAxis);
	for (const TCHAR* Id : {TEXT("Jump"), TEXT("Run"), TEXT("Use"), TEXT("UseOther"), TEXT("Phone"), TEXT("Map"), TEXT("View"), TEXT("Walk"), TEXT("Fast")}) Keys->MapKey(Actions.FindChecked(Id), S->KeyOf(Id));
	auto Extra = [this, &Taken](const TCHAR* Id, std::initializer_list<FKey> List) { for (const FKey& K : List) if (!Taken.Contains(K)) Keys->MapKey(Actions.FindChecked(Id), K); };
	Extra(TEXT("Jump"), {EKeys::Gamepad_FaceButton_Bottom});
	Extra(TEXT("Run"), {EKeys::Gamepad_LeftThumbstick});
	Extra(TEXT("Use"), {EKeys::Gamepad_FaceButton_Left});
	Extra(TEXT("UseOther"), {EKeys::Gamepad_FaceButton_Top});
	Extra(TEXT("Phone"), {EKeys::T, EKeys::Gamepad_Special_Left});
	Extra(TEXT("Map"), {EKeys::Gamepad_DPad_Up});
	Extra(TEXT("View"), {EKeys::Gamepad_RightThumbstick});
	Extra(TEXT("Back"), {EKeys::Escape, EKeys::P, EKeys::Android_Back, EKeys::Gamepad_Special_Right, EKeys::Gamepad_FaceButton_Right});
	Extra(TEXT("Fast"), {EKeys::Gamepad_RightShoulder});
	if (UEnhancedInputLocalPlayerSubsystem* Sub = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer())) Sub->RequestRebuildControlMappings();
}

void AKofteController::BeginPlay()
{
	Super::BeginPlay();
	KitchenActor = GetWorld()->SpawnActor<AKofteKitchen>();
	Director = GetWorld()->SpawnActor<AKofteDirector>();
	bTouch = PLATFORM_ANDROID || PLATFORM_IOS || (FPlatformMisc::SupportsTouchInput() && !PLATFORM_DESKTOP);
	if (UGameViewportClient* View = GetWorld()->GetGameViewport())
	{
		SAssignNew(Root, SKofteRoot, this);
		View->AddViewportWidgetContent(Root.ToSharedRef(), 10);
	}
	if (UKofteGameSubsystem* G = Game()) G->OnEvent.AddUObject(this, &AKofteController::OnEvent);
	KitchenActor->OnFinished.AddWeakLambda(this, [this]() { Notify(INVTEXT("Tepsiye kondu"), "servis", 1); });
	SetMode(EKofteMode::Menu);
}

void AKofteController::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UKofteGameSubsystem* G = Game()) G->OnEvent.RemoveAll(this);
	if (UGameViewportClient* View = GetWorld() ? GetWorld()->GetGameViewport() : nullptr; View && Root) View->RemoveViewportWidgetContent(Root.ToSharedRef());
	Root.Reset();
	Super::EndPlay(Reason);
}

AKofteController::FTimeFlow AKofteController::TimeFlow(EKofteMode M, bool bDrinkMenu)
{
	switch (M)
	{
	case EKofteMode::Play: return bDrinkMenu ? FTimeFlow{true, 0.0f, 0.5f} : FTimeFlow{true, 1.0f, 1.0f};
	case EKofteMode::Talk: return {true, 0.0f, 0.5f}; // konuşurken saat durur, sokak yaşar
	case EKofteMode::Cook: return {true, 0.0f, 0.4f}; // saat durur, dükkân yaşamayı sürdürür, müşteri daha sabırlıdır
	case EKofteMode::Casino: return {true, 0.5f, 0.4f}; // çark dönerken gece de ilerler
	default: return {false, 0.0f, 0.0f};              // telefon, mola, menü, sinematik, fotoğraf, gün özeti: her şey durur
	}
}

void AKofteController::SetMode(EKofteMode M)
{
	if (ModeNow == EKofteMode::Cook && M != EKofteMode::Cook && M != EKofteMode::Pause) KitchenActor->Close();
	if (ModeNow == EKofteMode::Phone && M != EKofteMode::Phone && Hero()) Hero()->UsePhone(false);
	ModeBefore = ModeNow;
	ModeNow = M;
	bDrinkMenu = false;
	if (M != EKofteMode::Talk) { ChatNow.Id = -1; ChatNow.EndsAt = 0.0; }
	UKofteGameSubsystem* G = Game();
	if (G) G->SetRunning(TimeFlow(M, false).bRun);
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->SetMenu(M == EKofteMode::Menu);
	for (TActorIterator<AKofteSky> It(GetWorld()); It; ++It) M == EKofteMode::Menu ? It->Freeze(17.35f, 0.35f, 0.0f) : M == EKofteMode::Cine ? It->Freeze(6.9f, 0.3f, 0.0f) : M == EKofteMode::Summary && G->HasGame() ? It->Freeze(20.3f, G->Sim().Weather.Cloud, G->Sim().Weather.Rain) : It->Unfreeze();

	// Ekran kartı programı hazır olmayan modeli motor hiç çizmez (r.PSOPrecache.ProxyCreationStrategy 1): zayıf telefonda karakterler dakikalarca görünmeyebilirdi.
	// Menüde hazırlanmaları beklenir (ShadersLeft); oyun başladıktan sonra geç kalan olursa kısa bir takılmayla hemen çizilir
	if (M == EKofteMode::Play || M == EKofteMode::Cine) if (IConsoleVariable* Wait = IConsoleManager::Get().FindConsoleVariable(TEXT("r.PSOPrecache.ProxyCreationStrategy")); Wait && Wait->GetInt() != 0) Wait->Set(0, ECVF_SetByCode);

	const bool bDirector = M == EKofteMode::Menu || M == EKofteMode::Cine || M == EKofteMode::Summary || M == EKofteMode::Photo;
	if (M != EKofteMode::Photo) Director->EndPhoto();
	if (bDirector)
	{
		if (M != EKofteMode::Photo) Director->Play(M == EKofteMode::Cine ? EKofteReel::Intro : M == EKofteMode::Summary ? EKofteReel::DayEnd : EKofteReel::Menu);
		SetViewTargetWithBlend(Director, 0.0f);
	}
	else if (GetPawn() && GetViewTarget() == Director) SetViewTargetWithBlend(GetPawn(), ModeBefore == EKofteMode::Photo ? 0.35f : 1.4f, VTBlend_Cubic);
	if (M == EKofteMode::Phone && Hero()) Hero()->UsePhone(true);

	FreePointer(M != EKofteMode::Play);
}

void AKofteController::FreePointer(bool bFree)
{
	bShowMouseCursor = bFree && !bTouch;
	if (bFree || bTouch)
	{
		FInputModeGameAndUI In;
		In.SetHideCursorDuringCapture(false);
		In.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
		SetInputMode(In);
	}
	else SetInputMode(FInputModeGameOnly());
}

void AKofteController::SetDrinkMenu(bool bOpen)
{
	if (bDrinkMenu == bOpen || (bOpen && ModeNow != EKofteMode::Play)) return;
	bDrinkMenu = bOpen;
	if (Hero()) DrinkFrom = Hero()->GetActorLocation();
	FreePointer(bOpen);
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Play(bOpen ? "S_FridgeOpen" : "S_FridgeClose");
}

EProduct AKofteController::DrinkAt(int32 I)
{
	static const EProduct All[NumDrinks] = {EProduct::Ayran, EProduct::Salgam, EProduct::Gazoz, EProduct::Water, EProduct::Gummies, EProduct::Sushi};
	return All[FMath::Clamp(I, 0, NumDrinks - 1)];
}

bool AKofteController::PickDrink(int32 I)
{
	if (!bDrinkMenu || !ReportCommand(Game()->Sim().GrabDrink(DrinkAt(I)))) return false;
	SetDrinkMenu(false);
	return true;
}

// Güne dükkânın önünde başlar; kamera karakterin arkasından kapıya ve tabelaya bakar
void AKofteController::GoHome()
{
	const FTransform T = AKofteGameMode::HomeTransform();
	PassStep = 0;
	VeilNow = 0.0f;
	PassDo = nullptr;
	if (AKofteInterior* In = AKofteInterior::Get(this)) In->Leave(nullptr);
	if (AKofteCharacter* H = Hero())
	{
		H->Stand(); // otururken ana menüye dönülmüş olabilir
		H->StopGlide();
		H->SetActorTransform(T, false, nullptr, ETeleportType::ResetPhysics);
	}
	SetControlRotation(FRotator(3.0, T.Rotator().Yaw, 0));
}

int32 AKofteController::ShadersLeft() const
{
	constexpr double Most = 75.0; // çok yavaş cihazda bile menü bundan uzun bekletmez
	return ModeNow != EKofteMode::Menu || GetWorld()->GetRealTimeSeconds() > Most ? 0 : static_cast<int32>(PipelineStateCache::NumActivePrecacheRequests());
}

void AKofteController::StartNew(bool bIntro)
{
	Game()->NewGame();
	Toasts.Reset();
	GoHome();
	SetMode(bIntro ? EKofteMode::Cine : EKofteMode::Play);
	Game()->Flush();
	if (!bIntro) Welcome();
}

void AKofteController::SkipCine()
{
	if (ModeNow != EKofteMode::Cine) return;
	SetMode(EKofteMode::Play);
	Welcome();
}

void AKofteController::Welcome()
{
	Notify(INVTEXT("Mahalleye hoş geldin! Dükkân 08.00'de açılabilir. Önce tezgâhta bir deneme dürümü sar."), "dukkan");
}

void AKofteController::Continue()
{
	if (!Game()->LoadGame()) { Notify(INVTEXT("Kayıt açılamadı"), "kaydet", 3); return; }
	Toasts.Reset();
	GoHome();
	SetMode(EKofteMode::Play);
}

void AKofteController::OpenPhoto()
{
	const APlayerCameraManager* Cam = PlayerCameraManager;
	if (!Cam) return;
	Director->BeginPhoto(Cam->GetCameraLocation(), Cam->GetCameraRotation(), Cam->GetFOVAngle());
	SetMode(EKofteMode::Photo);
}

void AKofteController::TakePhoto()
{
	if (ModeNow != EKofteMode::Photo || HideFrames > 0 || !PhotoFile.IsEmpty()) return;
	HideFrames = 6; // arayüz birkaç kare gizlenir, görüntü ortasında alınır (PlayerTick)
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Play("S_UIClick");
}

void AKofteController::ToMenu()
{
	if (Game()->HasGame()) Game()->SaveGame();
	SetMode(EKofteMode::Menu);
}

void AKofteController::EndDay(bool bAtHome)
{
	const ECommand Done = bAtHome ? Game()->Sim().SleepAtHome() : Game()->Sim().EndDay();
	if (bAtHome && Done == ECommand::NotNow) { Notify(INVTEXT("Uyumak için erken: dükkân kapanıp gün bitince gel"), "saat", 2); return; }
	if (!ReportCommand(Done)) return;
	SetMode(EKofteMode::Summary);
	Game()->Flush();
}

void AKofteController::NextMorning()
{
	const AKofteInterior* In = AKofteInterior::Get(this);
	const FGameSim& S = Game()->Sim();
	if (In && In->IsHome() && S.IsRested()) Notify(FText::Format(INVTEXT("Evinde dinlendin: bugün elin %{0} daha çabuk"), KofteUE::Num(FMath::RoundToInt((S.RestBoost() - 1.0f) * 100.0f))), "ev", 1); // evde uyanır
	else GoHome();
	SetMode(EKofteMode::Play);
}

void AKofteController::OpenKitchen(EKofteBoard Board)
{
	const AKofteShop* Shop = nullptr;
	for (TActorIterator<AKofteShop> It(GetWorld()); It; ++It) Shop = *It;
	SetMode(EKofteMode::Cook);
	KitchenActor->Open(Board, Hero(), Shop);
	if (Board != EKofteBoard::Knead) SetControlRotation(FRotator(-8, 90, 0)); // tahtadan kalkınca tezgâhın önündeki müşterileri görür
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Play("S_UIOpen", 0.6f);
}

void AKofteController::OpenPhone(int32 Tab)
{
	PhoneTab = Tab;
	SetMode(EKofteMode::Phone);
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Play("S_UIOpen");
}

void AKofteController::OpenMap()
{
	if (ModeNow == EKofteMode::Map) { Back(); return; }
	if (ModeNow != EKofteMode::Play || Passing() || !Game() || !Game()->HasGame()) return;
	SetMode(EKofteMode::Map);
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Play("S_UIOpen");
}

void AKofteController::Back()
{
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Play("S_UIClose", 0.7f);
	switch (ModeNow)
	{
	case EKofteMode::Play: if (bDrinkMenu) SetDrinkMenu(false); else SetMode(EKofteMode::Pause); break;
	case EKofteMode::Cook: case EKofteMode::Phone: case EKofteMode::Casino: case EKofteMode::Map: SetMode(EKofteMode::Play); break;
	case EKofteMode::Talk: if (ChatNow.bGifts) ListOptions(); else SetMode(EKofteMode::Play); break;
	case EKofteMode::Pause: SetMode(ModeBefore == EKofteMode::Cook ? EKofteMode::Cook : EKofteMode::Play); break;
	case EKofteMode::Summary: NextMorning(); break;
	case EKofteMode::Cine: SkipCine(); break;
	case EKofteMode::Photo: SetMode(EKofteMode::Play); break;
	default: break;
	}
}

void AKofteController::ToggleCamera()
{
	if (AKofteCharacter* H = Hero())
	{
		H->SetFirstPerson(!H->IsFirstPerson());
		UKofteUserSettings* S = UKofteUserSettings::Get();
		S->bFirstPerson = H->IsFirstPerson();
		S->Store();
	}
}

void AKofteController::OnMove(const FInputActionValue& V)
{
	if (Passing()) return;
	if (ModeNow == EKofteMode::Play && Hero()) Hero()->MoveInput(V.Get<FVector2D>());
	else if (ModeNow == EKofteMode::Photo) Director->PhotoMove(V.Get<FVector2D>(), GetWorld()->GetDeltaSeconds());
}
void AKofteController::OnLook(const FInputActionValue& V)
{
	if (ModeNow != EKofteMode::Play || !Hero() || bTouch || bDrinkMenu) return;
	const UKofteUserSettings* S = UKofteUserSettings::Get();
	const FVector2D D = V.Get<FVector2D>() * (1.35 * S->LookSpeed);
	Hero()->LookInput(FVector2D(D.X, S->bInvertY ? -D.Y : D.Y));
}
void AKofteController::OnStick(const FInputActionValue& V)
{
	if ((ModeNow != EKofteMode::Play && ModeNow != EKofteMode::Photo) || !Hero()) return;
	const UKofteUserSettings* S = UKofteUserSettings::Get();
	const FVector2D D = V.Get<FVector2D>() * (150.0 * S->StickSpeed * GetWorld()->GetDeltaSeconds());
	const FVector2D Turn(D.X, S->bInvertY ? -D.Y : D.Y);
	ModeNow == EKofteMode::Photo ? Director->PhotoLook(Turn) : Hero()->LookInput(Turn);
}
void AKofteController::TouchLook(FVector2D Pixels)
{
	if ((ModeNow != EKofteMode::Play && ModeNow != EKofteMode::Photo) || !Hero()) return;
	const UKofteUserSettings* S = UKofteUserSettings::Get();
	const FVector2D Turn = FVector2D(Pixels.X, S->bInvertY ? Pixels.Y : -Pixels.Y) * (0.16 * S->StickSpeed);
	ModeNow == EKofteMode::Photo ? Director->PhotoLook(Turn) : Hero()->LookInput(Turn);
}
void AKofteController::OnJump() { if (ModeNow == EKofteMode::Cine) SkipCine(); else if (ModeNow == EKofteMode::Photo) TakePhoto(); else if (ModeNow == EKofteMode::Play && Hero()) Hero()->TryJump(); }
void AKofteController::OnRun()
{
	AKofteCharacter* H = Hero();
	if (!H || ModeNow != EKofteMode::Play) return;
	const bool bWas = H->WantsSprint();
	H->ToggleSprint();
	if (!bWas && !H->WantsSprint() && H->GetEnergy().bSpent) Notify(INVTEXT("Soluklan, enerjin dolsun"), "elektrik", 2);
}
void AKofteController::OnUse() { Interact->SetHold(true); if (ModeNow == EKofteMode::Play && !Passing()) Interact->Use(0); }
void AKofteController::OnUseEnd() { Interact->SetHold(false); }
void AKofteController::OnPhone() { if (Passing()) return; if (ModeNow == EKofteMode::Play) OpenPhone(PhoneTab); else if (ModeNow == EKofteMode::Phone) SetMode(EKofteMode::Play); }
void AKofteController::OnZoom(const FInputActionValue& V) { if (ModeNow == EKofteMode::Play && Hero()) Hero()->Zoom(-V.Get<float>()); else if (ModeNow == EKofteMode::Photo) Director->PhotoZoom(-V.Get<float>()); }

void AKofteController::PlayerTick(float Dt)
{
	Super::PlayerTick(Dt);
	if (ModeNow == EKofteMode::Cine && Director->Finished()) SkipCine();
	if (ModeNow == EKofteMode::Play && Target.IsSet() && Hero() && (KofteUE::FromUE(Hero()->GetActorLocation()) - Target.GetValue()).Len() < 4.0f)
	{
		Target.Reset();
		Notify(INVTEXT("Hedefe vardın"), "konum", 1);
	}
	if (ModeNow == EKofteMode::Photo && !TouchAxis.IsNearlyZero(0.05)) Director->PhotoMove(TouchAxis, Dt);
	if (HideFrames > 0 && --HideFrames == 3)
	{
		const FString File = FPaths::ProjectSavedDir() / TEXT("Fotograflar") / FDateTime::Now().ToString(TEXT("Hoshinodai_%Y%m%d_%H%M%S")) + TEXT(".png");
		FScreenshotRequest::RequestScreenshot(File, false, false);
		PhotoFile = File;
		PhotoSize = -1;
		PhotoWait = 0.0f;
	}
	// Görüntü arka planda yazılır; dosya tamamlanınca (iki karede aynı boy) oyuncunun bulacağı yere konur
	if (!PhotoFile.IsEmpty())
	{
		const int64 Size = IFileManager::Get().FileSize(*PhotoFile);
		PhotoWait += Dt;
		if (Size > 1000 && Size == PhotoSize) { Notify(KoftePhoto::Share(PhotoFile), "kamera", 1); PhotoFile.Reset(); }
		else if (PhotoWait > 30.0f) { Notify(INVTEXT("Fotoğraf kaydedilemedi"), "kamera", 3); PhotoFile.Reset(); }
		PhotoSize = Size;
	}
	if (Hero() && !bTouch) Hero()->SetRunning(!bWalkOnly); // klavyede normal gidiş koşu; C yürümeye geçirir
	if (Hero() && Hero()->TakeExhausted()) Notify(INVTEXT("Nefesin kesildi! Dinlen ya da çay iç"), "elektrik", 2);
	TickPass(Dt);
	TickTalk(Dt);
	if (const AKofteInterior* In = AKofteInterior::Get(this); In && In->Inside() && !In->IsHome() && ModeNow == EKofteMode::Play && !Passing() && !Game()->Sim().IsStoreOpen(In->Store()))
	{
		Notify(FText::Format(INVTEXT("{0} kapanıyor, iyi akşamlar!"), KofteUE::Txt(Info(In->Store()).NameTr)), "kapi_kapali", 2);
		LeaveStore();
	}
	if (ModeNow == EKofteMode::Play && !Passing() && !TouchAxis.IsNearlyZero(0.05) && Hero())
	{
		Hero()->SetRunning(TouchAxis.Size() > 0.92);
		Hero()->MoveInput(TouchAxis);
	}
	if (UKofteGameSubsystem* G = Game(); G && G->HasGame())
	{
		// Boş dükkânda (sabah ve gece) zaman hızlandırılabilir
		const bool bIdle = G->Sim().Visits.empty();
		G->Speed = ModeNow == EKofteMode::Play && bFast && bIdle ? 8.0f : 1.0f;
		const FTimeFlow Flow = TimeFlow(ModeNow, bDrinkMenu);
		G->Sim().Clock.MinutesPerSecond = UKofteUserSettings::Get()->DayPace();
		G->Sim().SetTimeFlow(Flow.Clock, Flow.Calm);
	}
	const double Now = GetWorld()->GetRealTimeSeconds();
	Toasts.RemoveAll([Now](const FKofteToast& T) { return T.Until < Now; });

	// Dolap açıkken sayı tuşları ya da oyun kolunun yön tuşları içecek seçer; uzaklaşınca dolap kapanır
	if (bDrinkMenu)
	{
		static const FKey Pick[NumDrinks][2] = {{EKeys::One, EKeys::Gamepad_DPad_Left}, {EKeys::Two, EKeys::Gamepad_DPad_Up}, {EKeys::Three, EKeys::Gamepad_DPad_Right}, {EKeys::Four, EKeys::Gamepad_DPad_Down}, {EKeys::Five, EKeys::Gamepad_LeftShoulder}, {EKeys::Six, EKeys::Gamepad_RightShoulder}};
		for (int32 I = 0; I < NumDrinks && bDrinkMenu; ++I) if (WasInputKeyJustPressed(Pick[I][0]) || WasInputKeyJustPressed(Pick[I][1])) PickDrink(I);
		if (bDrinkMenu && Hero() && FVector::Dist2D(Hero()->GetActorLocation(), DrinkFrom) > 120.0) SetDrinkMenu(false);
	}

	// Tezgâhta 1-7 malzemenin kabına bir dokunuştur, 8 katla, 9 sar
	if (ModeNow == EKofteMode::Cook)
	{
		static const FKey Digits[9] = {EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine};
		if (KitchenActor->Board() == EKofteBoard::Wrap || KitchenActor->Board() == EKofteBoard::Plate)
			for (int32 I = KitchenActor->Board() == EKofteBoard::Plate ? 1 : 0; I < static_cast<int32>(Kofte::NumFillings); ++I) if (WasInputKeyJustPressed(Digits[I])) KitchenActor->Tap(Kofte::FillingAt(static_cast<size_t>(I)));
		if (KitchenActor->Board() == EKofteBoard::Wrap)
		{
			if (WasInputKeyJustPressed(Digits[7])) KitchenActor->Choose(EKofteTool::Fold);
			if (WasInputKeyJustPressed(Digits[8])) KitchenActor->Choose(EKofteTool::Roll);
			if (WasInputKeyJustPressed(EKeys::L)) KitchenActor->LayLavash();
		}
	}
}

void AKofteController::Notify(const FText& Text, FName Icon, int32 Tone)
{
	const double Now = GetWorld()->GetRealTimeSeconds();
	for (FKofteToast& T : Toasts) if (T.Text.EqualTo(Text)) { T.Until = Now + 3.5; return; }
	if (Toasts.Num() >= 4) Toasts.RemoveAt(0);
	Toasts.Add({Text, Icon, Tone, Now + 3.2 + 0.035 * Text.ToString().Len()});
}

bool AKofteController::ReportCommand(ECommand C)
{
	switch (C)
	{
	case ECommand::Ok: return true;
	case ECommand::NotNow: Notify(INVTEXT("Şu an yapılamaz"), "saat", 2); break;
	case ECommand::NoStock: Notify(INVTEXT("Stokta yok. Telefondan sipariş ver."), "paket", 2); break;
	case ECommand::NoMoney: Notify(INVTEXT("Kasada yeterli para yok"), "cuzdan", 3); break;
	case ECommand::Locked: Notify(INVTEXT("Bunun için dükkân seviyesi yetmiyor"), "kilit", 2); break;
	case ECommand::TrayFull: Notify(INVTEXT("Tepsi dolu"), "servis", 2); break;
	case ECommand::WrongItem: Notify(INVTEXT("Bu siparişte böyle bir ürün yok"), "liste", 3); break;
	default: Notify(INVTEXT("Geçersiz işlem"), "bilgi", 2); break;
	}
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Play("S_UIError", 0.7f);
	return false;
}

// Çekirdekten gelen olayların ekrandaki karşılığı
void AKofteController::OnEvent(const Kofte::FEvent& E)
{
	const FText T = KofteUE::Txt(E.Text);
	switch (E.Type)
	{
	case EEvent::DayStarted: Notify(T, "gunes"); break;
	case EEvent::ShopClosing: Notify(INVTEXT("Kapanış saati: içeridekiler bitince dükkân kapanacak"), "kapi_kapali"); break;
	case EEvent::ShopClosed: Notify(INVTEXT("Dükkân kapandı. Stoklara bak, siparişini ver, sonra günü bitir."), "ay"); break;
	case EEvent::ItemRejected: Notify(FText::Format(INVTEXT("“{0}”"), T), "liste", 3); break;
	case EEvent::Paid: Notify(FText::Format(INVTEXT("+{0} · memnuniyet %{1}"), KofteUE::YenText(E.Yen), KofteUE::Num(E.B)), "para", E.B >= 55 ? 1 : 2); break;
	case EEvent::CustomerLeftAngry: Notify(FText::Format(INVTEXT("{0} sinirle ayrıldı"), T), "kizgin", 3); break;
	case EEvent::NewRegular: Notify(T, "kalp_dolu", 1); break;
	case EEvent::ReviewPosted: Notify(FText::Format(INVTEXT("Yeni yorum, {0} yıldız: “{1}”"), KofteUE::Num(E.B), T), "yildiz_dolu", E.B >= 4 ? 1 : E.B <= 2 ? 3 : 0); break;
	case EEvent::DeliveryArrived: Notify(T, "kamyon", 1); break;
	case EEvent::DeliveryLate: Notify(T, "kamyon", 2); break;
	case EEvent::StockSpoiled: Notify(FText::Format(INVTEXT("{0} bayatladı ve atıldı"), T), "cop", 3); break;
	case EEvent::WeatherChanged: Notify(FText::Format(INVTEXT("Hava değişiyor: {0}"), T), E.A >= 3 ? "yagmur" : E.A == 0 ? "gunes" : "parcali"); break;
	case EEvent::QuestCompleted: Notify(FText::Format(INVTEXT("Görev tamamlandı: {0}"), T), "kupa", 1); break;
	case EEvent::LevelUp: Notify(FText::Format(INVTEXT("Dükkân seviyesi {0} oldu! Yeni yükseltmeler açıldı."), KofteUE::Num(E.A)), "yukselis", 1); if (Hero()) Hero()->Gesture("Cheer"); break;
	case EEvent::RivalCampaign: Notify(T, "megafon", 2); break;
	case EEvent::StaffJoined: Notify(FText::Format(INVTEXT("{0} ekibe katıldı"), T), "kisi_ekle", 1); break;
	case EEvent::StaffQuit: Notify(FText::Format(INVTEXT("{0} işten ayrıldı"), T), "kisi", 3); break;
	case EEvent::BranchOpened: Notify(FText::Format(INVTEXT("Yeni şube açıldı: {0}"), T), "sube", 1); break;
	case EEvent::BondGrew: Notify(FText::Format(INVTEXT("{0} ile artık {1} oldunuz"), T, FText::FromString(KofteUE::Str(BondTr(static_cast<EBond>(E.B))).ToLower())), "kalp_dolu", 1); break;
	case EEvent::FavorTaken: Notify(FText::Format(INVTEXT("Yeni rica · {0}"), T), "liste"); break;
	case EEvent::FavorReady: Notify(FText::Format(INVTEXT("{0} adlı komşunun ricası tamam, haber ver"), T), "tamam", 1); break;
	case EEvent::FavorDone: Notify(FText::Format(INVTEXT("Rica yerine geldi · {0} · +{1}"), T, KofteUE::YenText(E.Yen)), "kalp_dolu", 1); break;
	case EEvent::FavorLost: Notify(FText::Format(INVTEXT("{0} ricasını bekledi, yetişmedi"), T), "uzgun", 2); break;
	case EEvent::CashNegative: Notify(INVTEXT("Kasa eksiye düştü. Giderleri azalt ya da fiyatlara bak."), "cuzdan", 3); break;
	default: break;
	}
}

// ------------------------------------------------------------------ komşuyla konuşma
AKoftePerson* AKofteController::Person(int32 Resident) const
{
	if (const AKofteInterior* In = AKofteInterior::Get(this)) if (AKoftePerson* P = In->Find(Resident)) return P;
	for (TActorIterator<AKofteCrowd> It(GetWorld()); It; ++It) return It->Find(Resident);
	return nullptr;
}

bool AKofteController::StartTalk(int32 Resident)
{
	FGameSim& S = Game()->Sim();
	if (ModeNow != EKofteMode::Play || Passing() || !Hero() || Resident < 0 || Resident >= static_cast<int32>(S.Town.Residents.size()) || !Person(Resident)) return false;
	const FResident& R = S.Town.Residents[static_cast<size_t>(Resident)];
	S.Town.HoldTalk(Resident, KofteUE::FromUE(Hero()->GetActorLocation()), 3.0f);
	SetMode(EKofteMode::Talk);
	ChatNow = FKofteChat{Resident, ChatNow.Turn};
	const AKofteInterior* In = AKofteInterior::Get(this);
	const bool bStaff = In && In->Inside() && In->ClerkId() == Resident;
	switch (S.Bond(Resident)) // ilk bakış: söz değil, hâli
	{
	case EBond::Stranger: ChatNow.Line = bStaff ? KofteUE::Txt(Info(In->Store()).HelloTr) : R.State == EAgentState::Sitting ? INVTEXT("(Başını kaldırıp sana baktı.)") : INVTEXT("(Durup merakla sana baktı.)"); break;
	case EBond::Known: ChatNow.Line = INVTEXT("(Seni tanıdı, başıyla selam verdi.)"); break;
	case EBond::Friend: ChatNow.Line = INVTEXT("(Seni görünce gülümsedi.)"); break;
	default: ChatNow.Line = INVTEXT("(Seni görünce yüzü aydınlandı.)"); break;
	}
	ChatNow.Old = ChatLog().Num();
	Log(ChatNow.Line, false, !bStaff || S.Bond(Resident) != EBond::Stranger, EMood::Neutral);
	ListOptions();
	Hero()->GetCharacterMovement()->StopMovementImmediately();
	return true;
}

void AKofteController::Log(const FText& Text, bool bMine, bool bNote, EMood Mood, double Later)
{
	if (Text.IsEmpty()) return;
	TArray<FKofteSaid>& L = Past.FindOrAdd(ChatNow.Id);
	L.Add({Text, bMine, bNote, Mood, GetWorld()->GetTimeSeconds() + Later});
	if (L.Num() > 40) { L.RemoveAt(0); ChatNow.Old = FMath::Max(0, ChatNow.Old - 1); }
}

void AKofteController::ListOptions()
{
	ChatNow.bGifts = false;
	ChatNow.Options.Reset();
	if (ChatNow.EndsAt <= 0.0) for (const ETalk T : Game()->Sim().TalkOptions(ChatNow.Id)) ChatNow.Options.Add(T);
	++ChatNow.Turn;
}

// Söz, yüz ve beden birlikte: iki taraf da söylenene göre davranır
void AKofteController::Say(const FTalkReply& R, ETalk What)
{
	AKoftePerson* P = Person(ChatNow.Id);
	Log(KofteUE::Txt(R.Said), true, false, EMood::Smile);
	if (!R.Line.empty()) { ChatNow.Line = KofteUE::Txt(R.Line); Log(ChatNow.Line, false, false, R.Mood, 0.45); } // yanıt bir solukluk sonra gelir
	ChatNow.Mood = R.Mood;
	ChatNow.Gain = R.Love;
	const float Long = FMath::Clamp(0.055f * static_cast<float>(ChatNow.Line.ToString().Len()), 1.2f, 5.0f);
	if (AKofteCharacter* H = Hero())
	{
		H->Gesture(What == ETalk::Greet ? FName("Wave") : What == ETalk::Gift || What == ETalk::GiveFavor ? FName("Serve") : What == ETalk::Bye || What == ETalk::AskHelp ? FName("Bow") : FName("Talk1"));
		H->Emote(What == ETalk::Greet || What == ETalk::Gift ? EKofteFace::HappyClosed : EKofteFace::Smile, 2.0f);
		H->Speak(0.9f);
	}
	if (P)
	{
		static const EKofteFace Faces[] = {EKofteFace::Neutral, EKofteFace::Smile, EKofteFace::HappyClosed, EKofteFace::Sad, EKofteFace::Angry, EKofteFace::Surprised};
		P->Emote(Faces[Idx(R.Mood)], Long + 1.0f);
		P->Speak(Long);
		P->OneShot(R.Mood == EMood::Happy ? FName("Happy") : R.Mood == EMood::Angry ? FName("Angry") : R.Mood == EMood::Shy ? FName("Bow") : What == ETalk::Greet ? FName("Wave") : What == ETalk::Bye ? FName("Bow") : ChatNow.Turn % 2 ? FName("Talk1") : FName("Talk2"));
	}
	if (UKofteAudio* A = UKofteAudio::Get(this))
	{
		const EArchetype T = Game()->Sim().Town.Residents[static_cast<size_t>(ChatNow.Id)].Type;
		const bool bWoman = T == EArchetype::OfficeWoman || T == EArchetype::StudentGirl || T == EArchetype::Grandma || T == EArchetype::Mother;
		A->Play(R.Mood == EMood::Angry ? (bWoman ? "S_VoiceAngryF" : "S_VoiceAngryM") : R.Mood == EMood::Happy ? (bWoman ? "S_VoiceHappyF" : "S_VoiceHappyM") : (bWoman ? "S_VoiceNeutralF" : "S_VoiceNeutralM"), 0.6f);
	}
	if (R.bEnds) ChatNow.EndsAt = GetWorld()->GetTimeSeconds() + FMath::Clamp(Long, 1.4f, 3.2f);
	Game()->Flush();
	ListOptions();
}

void AKofteController::TalkPick(int32 Choice)
{
	if (ModeNow != EKofteMode::Talk || ChatNow.Id < 0 || Choice < 0) return;
	if (ChatNow.EndsAt > 0.0) { SetMode(EKofteMode::Play); return; }
	FGameSim& S = Game()->Sim();
	if (ChatNow.bGifts)
	{
		if (!ChatNow.Gifts.IsValidIndex(Choice)) { ListOptions(); return; }
		Say(S.Talk(ChatNow.Id, ETalk::Gift, ChatNow.Gifts[Choice]), ETalk::Gift);
		return;
	}
	if (!ChatNow.Options.IsValidIndex(Choice)) return;
	const ETalk What = ChatNow.Options[Choice];
	if (What == ETalk::Gift)
	{
		ChatNow.Gifts.Reset();
		for (size_t G = 0; G < NumGoods; ++G) if (S.Life.Bag[G] > 0 && Info(static_cast<EGood>(G)).Kind == EGoodKind::Gift) ChatNow.Gifts.Add(static_cast<EGood>(G));
		ChatNow.bGifts = true;
		++ChatNow.Turn;
		return;
	}
	Say(S.Talk(ChatNow.Id, What), What);
}

void AKofteController::TickTalk(float Dt)
{
	if (ModeNow != EKofteMode::Talk || !Hero()) return;
	FGameSim& S = Game()->Sim();
	const AKoftePerson* P = Person(ChatNow.Id);
	if (!P || (ChatNow.EndsAt > 0.0 && GetWorld()->GetTimeSeconds() > ChatNow.EndsAt)) { SetMode(EKofteMode::Play); return; }
	S.Town.HoldTalk(ChatNow.Id, KofteUE::FromUE(Hero()->GetActorLocation()), 1.5f);
	// İkisi birbirine döner, kamera omuz üstüne geçer
	const FVector Way = P->GetActorLocation() - Hero()->GetActorLocation();
	const float Yaw = static_cast<float>(Way.Rotation().Yaw);
	Hero()->SetActorRotation(FMath::RInterpTo(Hero()->GetActorRotation(), FRotator(0, Yaw, 0), Dt, 7.0f));
	Hero()->LookAtPoint(P->HeadLocation() - FVector(0, 0, 22), 0.5f);
	SetControlRotation(FMath::RInterpTo(GetControlRotation(), FRotator(-7, Yaw + (Hero()->IsFirstPerson() ? 0.0f : 33.0f), 0), Dt, 4.0f));
	static const FKey Pick[9][2] = {{EKeys::One, EKeys::Gamepad_DPad_Left}, {EKeys::Two, EKeys::Gamepad_DPad_Up}, {EKeys::Three, EKeys::Gamepad_DPad_Right}, {EKeys::Four, EKeys::Gamepad_DPad_Down}, {EKeys::Five, EKeys::Gamepad_LeftShoulder},
		{EKeys::Six, EKeys::Gamepad_RightShoulder}, {EKeys::Seven, EKeys::Gamepad_LeftTrigger}, {EKeys::Eight, EKeys::Gamepad_RightTrigger}, {EKeys::Nine, EKeys::Gamepad_LeftThumbstick}};
	for (int32 I = 0; I < 9 && ModeNow == EKofteMode::Talk; ++I) if (WasInputKeyJustPressed(Pick[I][0]) || WasInputKeyJustPressed(Pick[I][1])) { TalkPick(I); break; }
}

// ------------------------------------------------------------------ komşu dükkânlar
void AKofteController::Pass(TFunction<void()> Do)
{
	PassDo = MoveTemp(Do);
	PassStep = 1;
	if (Hero()) Hero()->GetCharacterMovement()->StopMovementImmediately();
}

void AKofteController::TickPass(float Dt)
{
	if (PassStep == 0) return;
	if (PassStep == 1)
	{
		VeilNow = FMath::Min(1.0f, VeilNow + Dt / 0.22f);
		if (VeilNow >= 1.0f) { if (TFunction<void()> Do = MoveTemp(PassDo)) Do(); PassStep = 2; }
	}
	else if (PassStep == 2) // kamera yeni yerinde bir kare çizilsin; otobüsle gidilen bölge kurulana dek perde kapalı kalır, oyuncu boşlukta düşmez
	{
		PassWait += Dt;
		AKofteCharacter* H = Hero();
		const bool bReady = !H || AKofteCity::ReadyAt(this, H->GetActorLocation()) || PassWait > 20.0f;
		if (H && H->Stance() != EKofteStance::Riding) H->GetCharacterMovement()->SetMovementMode(bReady ? MOVE_Walking : MOVE_None);
		if (bReady) { PassStep = 3; PassWait = 0.0f; }
	}
	else if ((VeilNow = FMath::Max(0.0f, VeilNow - FMath::Min(Dt, 0.05f) / 0.35f)) <= 0.0f) PassStep = 0;
}

bool AKofteController::RideBus(int32 To)
{
	const std::vector<FBusStop>& Stops = BusStops();
	if (!Game() || !Game()->HasGame() || !Hero() || Passing() || ModeNow != EKofteMode::Play || To < 0 || To >= static_cast<int32>(Stops.size())) return false;
	const FGameSim& S = Game()->Sim();
	if (!IsBusRunning(S.Clock.Hour())) { Notify(INVTEXT("Otobüsler 06.00 ile 23.00 arasında çalışır"), "saat", 2); return false; }
	if (S.Cash < BusFare) { Notify(INVTEXT("Otobüs için paran yetmiyor"), "para", 2); return false; }
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Play("S_DoorSlideOpen", 0.7f);
	Pass([this, To]()
	{
		if (!Hero() || Game()->Sim().RideBus() != ECommand::Ok) return;
		const FBusStop& B = BusStops()[static_cast<size_t>(To)];
		const float Yaw = KofteUE::ActorYaw(B.Yaw);
		Hero()->TeleportTo(KofteUE::ToUE(B.At, 0.12) + FVector(0, 0, 92.0), FRotator(0, Yaw, 0), false, true);
		SetControlRotation(FRotator(-8, Yaw, 0));
		Notify(FText::Format(INVTEXT("{0} durağı"), KofteUE::Txt(B.NameTr)), "konum", 1);
	});
	return true;
}

bool AKofteController::OpenCasino(int32 Page)
{
	const AKofteInterior* In = AKofteInterior::Get(this);
	if (!In || !In->Inside() || In->Store() != EStore::Bar || Passing() || ModeNow != EKofteMode::Play) return false;
	if (Hero()) Hero()->GetCharacterMovement()->StopMovementImmediately();
	CasinoTab = FMath::Clamp(Page, 0, 1);
	SetMode(EKofteMode::Casino);
	return true;
}

bool AKofteController::EnterStore(EStore S)
{
	AKofteInterior* In = AKofteInterior::Get(this);
	if (!In || In->Inside() || Passing() || ModeNow != EKofteMode::Play) return false;
	if (S == EStore::Bar && !Game()->Sim().Life.bBarFound && !Game()->Sim().IsStoreOpen(S))
	{
		Notify(INVTEXT("Tık tık... İçeriden ses yok. Belki akşam."), "kilit");
		return false;
	}
	if (!Game()->Sim().IsStoreOpen(S))
	{
		Notify(FText::Format(INVTEXT("{0} kapalı · {1}"), KofteUE::Txt(Info(S).NameTr), AKofteInterior::Hours(S)), "kapi_kapali", 2);
		return false;
	}
	if (UKofteAudio* A = UKofteAudio::Get(this)) { A->Play("S_DoorSlideOpen", 0.8f); }
	Pass([this, In, S]()
	{
		if (!In->Enter(S, Hero())) return;
		if (S == EStore::Bar)
		{
			Game()->Sim().NextMice(); // her gelişte yeni yarış kartı
			if (Game()->Sim().FindBar()) Notify(INVTEXT("Gizli bir mahzen buldun!"), "yildiz", 1);
		}
		if (UKofteAudio* A = UKofteAudio::Get(this)) A->Play("S_DoorChime", 0.7f);
		if (AKoftePerson* C = In->Clerk()) { C->Speak(2.0f); C->Emote(EKofteFace::Smile, 4.0f); C->OneShot("Bow"); }
		Notify(FText::Format(INVTEXT("{0}: “{1}”"), KofteUE::Txt(Info(S).NameTr), KofteUE::Txt(Info(S).HelloTr)), "dukkan");
	});
	return true;
}

bool AKofteController::EnterHome()
{
	AKofteInterior* In = AKofteInterior::Get(this);
	if (!In || In->Inside() || Passing() || ModeNow != EKofteMode::Play || !Game()->Sim().Home.bOwned) return false;
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Play("S_DoorSlideOpen", 0.8f);
	Pass([this, In]()
	{
		if (In->EnterHome(Hero()) && !Game()->Sim().Home.HasBed()) Notify(INVTEXT("Evine hoş geldin! “Evi düzenle” ile yatak ve eşya alabilirsin."), "ev", 1);
	});
	return true;
}

void AKofteController::LeaveStore()
{
	AKofteInterior* In = AKofteInterior::Get(this);
	if (!In || !In->Inside() || Passing()) return;
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Play("S_DoorSlideOpen", 0.8f);
	Pass([this, In]() { In->Leave(Hero()); });
}
