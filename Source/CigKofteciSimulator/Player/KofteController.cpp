#include "Player/KofteController.h"
#include "Audio/KofteAudio.h"
#include "Core/KofteGameMode.h"
#include "Core/KofteGameSubsystem.h"
#include "Core/KoftePhoto.h"
#include "Core/KofteUserSettings.h"
#include "Player/KofteCharacter.h"
#include "Player/KofteInteraction.h"
#include "UI/SKofteRoot.h"
#include "World/KofteDirector.h"
#include "World/KofteShop.h"
#include "World/KofteSky.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EngineUtils.h"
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

	UInputAction* Move = Action(TEXT("Move"), 2);
	auto Axis = [this, Move](FKey Key, bool bVertical, bool bNegative)
	{
		FEnhancedActionKeyMapping& M = Keys->MapKey(Move, Key);
		if (bVertical) { UInputModifierSwizzleAxis* S = NewObject<UInputModifierSwizzleAxis>(this); S->Order = EInputAxisSwizzle::YXZ; M.Modifiers.Add(S); }
		if (bNegative) M.Modifiers.Add(NewObject<UInputModifierNegate>(this));
	};
	Axis(EKeys::W, true, false); Axis(EKeys::S, true, true); Axis(EKeys::D, false, false); Axis(EKeys::A, false, true);
	Axis(EKeys::Up, true, false); Axis(EKeys::Down, true, true); Axis(EKeys::Right, false, false); Axis(EKeys::Left, false, true);
	Keys->MapKey(Move, EKeys::Gamepad_Left2D).Modifiers.Add(NewObject<UInputModifierDeadZone>(this));
	UInputAction* Look = Action(TEXT("Look"), 2);
	Keys->MapKey(Look, EKeys::Mouse2D);
	UInputAction* Stick = Action(TEXT("Stick"), 2);
	Keys->MapKey(Stick, EKeys::Gamepad_Right2D).Modifiers.Add(NewObject<UInputModifierDeadZone>(this));
	UInputAction* Zoom = Action(TEXT("Zoom"), 1);
	Keys->MapKey(Zoom, EKeys::MouseWheelAxis);
	auto Button = [this](const TCHAR* Name, TArray<FKey> List) { UInputAction* A = Action(Name, 0); for (const FKey& K : List) Keys->MapKey(A, K); return A; };
	UInputAction* Jump = Button(TEXT("Jump"), {EKeys::SpaceBar, EKeys::Gamepad_FaceButton_Bottom});
	UInputAction* Run = Button(TEXT("Run"), {EKeys::LeftShift, EKeys::Gamepad_LeftThumbstick});
	UInputAction* Use = Button(TEXT("Use"), {EKeys::E, EKeys::Gamepad_FaceButton_Left});
	UInputAction* Other = Button(TEXT("UseOther"), {EKeys::R, EKeys::Gamepad_FaceButton_Top});
	UInputAction* Phone = Button(TEXT("Phone"), {EKeys::Tab, EKeys::T, EKeys::Gamepad_Special_Left});
	UInputAction* View = Button(TEXT("View"), {EKeys::V, EKeys::Gamepad_RightThumbstick});
	UInputAction* BackKey = Button(TEXT("Back"), {EKeys::Escape, EKeys::P, EKeys::Android_Back, EKeys::Gamepad_Special_Right, EKeys::Gamepad_FaceButton_Right});
	UInputAction* Walk = Button(TEXT("Walk"), {EKeys::C});
	UInputAction* Fast = Button(TEXT("Fast"), {EKeys::Z, EKeys::Gamepad_RightShoulder});

	In->BindAction(Move, ETriggerEvent::Triggered, this, &AKofteController::OnMove);
	In->BindAction(Look, ETriggerEvent::Triggered, this, &AKofteController::OnLook);
	In->BindAction(Stick, ETriggerEvent::Triggered, this, &AKofteController::OnStick);
	In->BindAction(Zoom, ETriggerEvent::Triggered, this, &AKofteController::OnZoom);
	In->BindAction(Jump, ETriggerEvent::Started, this, &AKofteController::OnJump);
	In->BindAction(Run, ETriggerEvent::Triggered, this, &AKofteController::OnRun);
	In->BindAction(Run, ETriggerEvent::Completed, this, &AKofteController::OnRun);
	In->BindAction(Use, ETriggerEvent::Started, this, &AKofteController::OnUse);
	In->BindAction(Use, ETriggerEvent::Completed, this, &AKofteController::OnUseEnd);
	In->BindActionValueLambda(Other, ETriggerEvent::Started, [this](const FInputActionValue&) { if (ModeNow == EKofteMode::Play) Interact->Use(1); }); // fare kamerada olduğu için ikinci öneri tuşla seçilir
	In->BindAction(Phone, ETriggerEvent::Started, this, &AKofteController::OnPhone);
	In->BindAction(View, ETriggerEvent::Started, this, &AKofteController::ToggleCamera);
	In->BindAction(BackKey, ETriggerEvent::Started, this, &AKofteController::Back);
	In->BindActionValueLambda(Fast, ETriggerEvent::Started, [this](const FInputActionValue&) { bFast = true; });
	In->BindActionValueLambda(Walk, ETriggerEvent::Started, [this](const FInputActionValue&) { bWalkOnly = !bWalkOnly; });
	In->BindActionValueLambda(Fast, ETriggerEvent::Completed, [this](const FInputActionValue&) { bFast = false; });
	if (UEnhancedInputLocalPlayerSubsystem* Sub = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer())) Sub->AddMappingContext(Keys, 0);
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
	case EKofteMode::Cook: return {true, 0.0f, 0.4f}; // saat durur, dükkân yaşamayı sürdürür, müşteri daha sabırlıdır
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
	UKofteGameSubsystem* G = Game();
	if (G) G->SetRunning(TimeFlow(M, false).bRun);
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->SetMenu(M == EKofteMode::Menu);
	for (TActorIterator<AKofteSky> It(GetWorld()); It; ++It) M == EKofteMode::Menu ? It->Freeze(17.35f, 0.35f, 0.0f) : M == EKofteMode::Cine ? It->Freeze(6.9f, 0.3f, 0.0f) : M == EKofteMode::Summary && G->HasGame() ? It->Freeze(20.3f, G->Sim().Weather.Cloud, G->Sim().Weather.Rain) : It->Unfreeze();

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
	if (AKofteCharacter* H = Hero())
	{
		H->Stand(); // otururken ana menüye dönülmüş olabilir
		H->StopGlide();
		H->SetActorTransform(T, false, nullptr, ETeleportType::ResetPhysics);
	}
	SetControlRotation(FRotator(3.0, T.Rotator().Yaw, 0));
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

void AKofteController::EndDay()
{
	if (!ReportCommand(Game()->Sim().EndDay())) return;
	SetMode(EKofteMode::Summary);
	Game()->Flush();
}

void AKofteController::NextMorning()
{
	GoHome();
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

void AKofteController::Back()
{
	if (UKofteAudio* A = UKofteAudio::Get(this)) A->Play("S_UIClose", 0.7f);
	switch (ModeNow)
	{
	case EKofteMode::Play: if (bDrinkMenu) SetDrinkMenu(false); else SetMode(EKofteMode::Pause); break;
	case EKofteMode::Cook: case EKofteMode::Phone: SetMode(EKofteMode::Play); break;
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
	const FVector2D D = V.Get<FVector2D>() * (150.0 * S->LookSpeed * GetWorld()->GetDeltaSeconds());
	const FVector2D Turn(D.X, S->bInvertY ? -D.Y : D.Y);
	ModeNow == EKofteMode::Photo ? Director->PhotoLook(Turn) : Hero()->LookInput(Turn);
}
void AKofteController::TouchLook(FVector2D Pixels)
{
	if ((ModeNow != EKofteMode::Play && ModeNow != EKofteMode::Photo) || !Hero()) return;
	const UKofteUserSettings* S = UKofteUserSettings::Get();
	const FVector2D Turn = FVector2D(Pixels.X, S->bInvertY ? Pixels.Y : -Pixels.Y) * (0.16 * S->LookSpeed);
	ModeNow == EKofteMode::Photo ? Director->PhotoLook(Turn) : Hero()->LookInput(Turn);
}
void AKofteController::OnJump() { if (ModeNow == EKofteMode::Cine) SkipCine(); else if (ModeNow == EKofteMode::Photo) TakePhoto(); else if (ModeNow == EKofteMode::Play && Hero()) Hero()->TryJump(); }
void AKofteController::OnRun(const FInputActionValue& V) { if (Hero()) Hero()->SetSprint(V.Get<bool>()); }
void AKofteController::OnUse() { Interact->SetHold(true); if (ModeNow == EKofteMode::Play) Interact->Use(0); }
void AKofteController::OnUseEnd() { Interact->SetHold(false); }
void AKofteController::OnPhone() { if (ModeNow == EKofteMode::Play) OpenPhone(PhoneTab); else if (ModeNow == EKofteMode::Phone) SetMode(EKofteMode::Play); }
void AKofteController::OnZoom(const FInputActionValue& V) { if (ModeNow == EKofteMode::Play && Hero()) Hero()->Zoom(-V.Get<float>()); else if (ModeNow == EKofteMode::Photo) Director->PhotoZoom(-V.Get<float>()); }

void AKofteController::PlayerTick(float Dt)
{
	Super::PlayerTick(Dt);
	if (ModeNow == EKofteMode::Cine && Director->Finished()) SkipCine();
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
	if (ModeNow == EKofteMode::Play && !TouchAxis.IsNearlyZero(0.05) && Hero())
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
	case EEvent::CashNegative: Notify(INVTEXT("Kasa eksiye düştü. Giderleri azalt ya da fiyatlara bak."), "cuzdan", 3); break;
	default: break;
	}
}
