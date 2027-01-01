#include "UI/SKofteRoot.h"
#include "Audio/KofteAudio.h"
#include "Core/KofteGameSubsystem.h"
#include "Core/KofteUserSettings.h"
#include "Cooking/KofteKitchen.h"
#include "Player/KofteCharacter.h"
#include "Player/KofteController.h"
#include "UI/KofteStyle.h"
#include "UI/SKofteCasino.h"
#include "UI/SKofteCook.h"
#include "UI/SKofteHud.h"
#include "UI/SKofteMenu.h"
#include "UI/SKoftePhone.h"
#include "UI/SKofteTalk.h"
#include "World/KofteDirector.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Engine/World.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SDPIScaler.h"
#include "Widgets/Layout/SSafeZone.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

namespace Ui = KofteUI;

void SKofteRoot::Construct(const FArguments&, AKofteController* InPC)
{
	PC = InPC;
	auto Show = [this](TArray<EKofteMode> Modes) { return TAttribute<EVisibility>::CreateLambda([this, Modes]() { return PC.IsValid() && Modes.Contains(PC->Mode()) ? EVisibility::SelfHitTestInvisible : EVisibility::Collapsed; }); };
	auto Pad = [this](FName Icon, TFunction<void()> Do, float Size = 24.0f, TFunction<void(bool)> Hold = nullptr, TAttribute<bool> Active = false)
	{
		Ui::FButton B;
		B.OnHold = MoveTemp(Hold);
		B.bActive = Active;
		B.bOnPress = true;
		B.IconName = Icon;
		B.Size = Size;
		B.Kind = EKofteBox::Panel;
		B.Padding = FMargin(Size * 0.75f); // başparmakla basılır: küçük telefonda da en az 7 mm
		B.Radius = Size * 1.25f;
		B.Context = PC.Get();
		return Ui::Button(B, MoveTemp(Do));
	};
	auto Buttons = [this, Pad](bool bLeft)
	{
		return SNew(SBox).Visibility_Lambda([this, bLeft]() { return PC.IsValid() && PC->bTouch && PC->Mode() == EKofteMode::Play && UKofteUserSettings::Get()->bLeftHanded == bLeft ? EVisibility::SelfHitTestInvisible : EVisibility::Collapsed; })
		[
			SNew(SDPIScaler).DPIScale_Lambda([]() { return FMath::Clamp(UKofteUserSettings::Get()->TouchSize, 0.75f, 1.5f); })
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom).Padding(0, 0, 14, 0)[Pad("goz", [this]() { PC->ToggleCamera(); }, 28)]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom).Padding(0, 0, 14, 0)
				[
					// depar: bir dokunuş açar, bir dokunuş kapatır; çevresindeki halka enerjidir
					SNew(SOverlay)
					+ SOverlay::Slot()[Pad("ayak", [this]() { PC->OnRun(); }, 34, nullptr, TAttribute<bool>::CreateLambda([this]() { return PC.IsValid() && PC->Hero() && PC->Hero()->WantsSprint(); }))]
					+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)[SNew(SBox).Visibility(EVisibility::HitTestInvisible)[SNew(SKofteRing).Size(84.0f).Value_Lambda([this]() { return PC.IsValid() && PC->Hero() ? PC->Hero()->GetEnergy().Now : 1.0f; })]]
				]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom)[Pad("yukari", [this]() { if (PC->Hero()) PC->Hero()->TryJump(); }, 42)]
			]
		];
	};
	ChildSlot
	[
		SNew(SDPIScaler).DPIScale_Lambda([this]() { return Scale; })
		[
			SNew(SOverlay)
			+ SOverlay::Slot()
			[
				SNew(SBox).Visibility_Lambda([this]() { return PC.IsValid() && (PC->Mode() == EKofteMode::Cook || PC->Mode() == EKofteMode::Photo || PC->Mode() == EKofteMode::Cine || (PC->Mode() == EKofteMode::Play && PC->bTouch)) ? EVisibility::Visible : EVisibility::Collapsed; })[SNew(SKofteTouch, InPC)]
			]
			+ SOverlay::Slot()
			[
				SNew(SSafeZone).Visibility_Lambda([this]() { return PC.IsValid() && PC->HideUi() ? EVisibility::Collapsed : EVisibility::SelfHitTestInvisible; })
				[
					SNew(SOverlay).Visibility(EVisibility::SelfHitTestInvisible)
					+ SOverlay::Slot()[SNew(SBox).Visibility(Show({EKofteMode::Play}))[SNew(SKofteHud, InPC)]]
					// dokunmatik düğmeler: solaklar için aynısı solda
					+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(34, 34)[Buttons(false)]
					+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Bottom).Padding(34, 34)[Buttons(true)]
					+ SOverlay::Slot()[SNew(SBox).Visibility(Show({EKofteMode::Cook}))[SNew(SKofteCook, InPC)]]
					+ SOverlay::Slot()[SNew(SBox).Visibility(Show({EKofteMode::Talk}))[SNew(SKofteTalk, InPC)]]
					+ SOverlay::Slot()[SNew(SBox).Visibility(Show({EKofteMode::Casino}))[Casino()]]
					+ SOverlay::Slot()[SNew(SBox).Visibility(Show({EKofteMode::Phone}))[SNew(SKoftePhone, InPC)]]
					+ SOverlay::Slot()[SNew(SBox).Visibility(Show({EKofteMode::Menu, EKofteMode::Pause, EKofteMode::Summary}))[SNew(SKofteMenu, InPC)]]
					+ SOverlay::Slot()[SNew(SBox).Visibility(Show({EKofteMode::Cine}))[Cine()]]
					+ SOverlay::Slot()[SNew(SBox).Visibility(Show({EKofteMode::Photo}))[Photo()]]
					// klavye ipuçları
					+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(28, 22)
					[
						SNew(SBox).Visibility_Lambda([this]() { return PC.IsValid() && !PC->bTouch && PC->Mode() == EKofteMode::Play && UKofteUserSettings::Get()->bShowHints ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
						[Ui::Panel(Ui::Text(TAttribute<FText>::CreateLambda([]()
						{
							const UKofteUserSettings* S = UKofteUserSettings::Get();
							return FText::FromString(FString::Printf(TEXT("%s%s%s%s koş · %s yürü · %s depar · %s zıpla · %s kullan · %s öteki seçenek · %s telefon · %s kamera"), *S->KeyText("Forward").ToString(), *S->KeyText("Left").ToString(), *S->KeyText("Backward").ToString(), *S->KeyText("Right").ToString(),
								*S->KeyText("Walk").ToString(), *S->KeyText("Run").ToString(), *S->KeyText("Jump").ToString(), *S->KeyText("Use").ToString(), *S->KeyText("UseOther").ToString(), *S->KeyText("Phone").ToString(), *S->KeyText("View").ToString()));
						}), 12.5f, 0, EKofteInk::Dim), FMargin(16, 9), 16)]
					]
					+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Top).Padding(TAttribute<FMargin>::CreateLambda([this]() { return FMargin(0, ToastTop, 0, 0); }))[SAssignNew(Toasts, SVerticalBox)]
				]
			]
		]
	];
}

// Gizli barın masaları: ekran yalnızca ister, kasayı ve kuralları FGameSim yürütür
TSharedRef<SWidget> SKofteRoot::Casino()
{
	using namespace Kofte;
	const TWeakObjectPtr<AKofteController> Me = PC;
	auto Sim = [Me]() -> FGameSim* { return Me.IsValid() && Me->Game() && Me->Game()->HasGame() ? &Me->Game()->Sim() : nullptr; };
	auto Ring = [Me](EBetResult R, const TCHAR* Sound) { if (R == EBetResult::Ok && Me.IsValid()) if (UKofteAudio* A = UKofteAudio::Get(Me.Get())) A->Play(Sound); return R; };
	FKofteCasinoApi Api;
	Api.Leisure = [Sim]() -> const FLeisure* { const FGameSim* S = Sim(); return S ? &S->Fun : nullptr; };
	Api.Cash = [Sim]() -> int64 { const FGameSim* S = Sim(); return S ? S->Cash : 0; };
	Api.Day = [Sim]() -> int32 { const FGameSim* S = Sim(); return S ? S->Clock.Day : 0; };
	Api.Page = [Me]() -> int32 { return Me.IsValid() ? Me->CasinoPage() : 0; };
	Api.BetRoulette = [Sim, Ring](ERouletteBet K, int32 Pick, int64 Yen) { FGameSim* S = Sim(); return S ? Ring(S->BetRoulette(K, Pick, Yen), TEXT("S_ChipPlace")) : EBetResult::Invalid; };
	Api.Undo = [Sim]() { FGameSim* S = Sim(); return S ? S->Fun.UndoRoulette() : EBetResult::Invalid; };
	Api.Clear = [Sim]() { FGameSim* S = Sim(); return S ? S->Fun.ClearRoulette() : EBetResult::Invalid; };
	Api.Repeat = [Sim, Ring]() { FGameSim* S = Sim(); return S ? Ring(S->RepeatRoulette(), TEXT("S_ChipPlace")) : EBetResult::Invalid; };
	Api.Spin = [Sim, Ring]() { FGameSim* S = Sim(); return S ? Ring(S->SpinRoulette(), TEXT("S_RouletteSpin")) : EBetResult::Invalid; };
	Api.BetRace = [Sim, Ring](int32 Mouse, int64 Yen) { FGameSim* S = Sim(); return S ? Ring(S->BetMouse(Mouse, Yen), TEXT("S_ChipPlace")) : EBetResult::Invalid; };
	Api.ClearRace = [Sim]() { FGameSim* S = Sim(); return S ? S->Fun.ClearRace() : EBetResult::Invalid; };
	Api.StartRace = [Sim, Ring]() { FGameSim* S = Sim(); return S ? Ring(S->StartMice(), TEXT("S_RaceBell")) : EBetResult::Invalid; };
	Api.NextRace = [Sim]() { FGameSim* S = Sim(); return S ? S->NextMice() : EBetResult::Invalid; };
	Api.Close = [Me]() { if (Me.IsValid()) Me->Back(); };
	Api.Context = Me.Get();
	return SNew(SKofteCasino).Api(Api);
}

TSharedRef<SWidget> SKofteRoot::Cine()
{
	return SNew(SOverlay).Visibility(EVisibility::HitTestInvisible)
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(40, 0, 40, 34)
		[
			SNew(STextBlock).Text_Lambda([this]() { return PC.IsValid() && PC->GetDirector() && UKofteUserSettings::Get()->bSubtitles ? PC->GetDirector()->Caption() : FText::GetEmpty(); })
				.Font(Ui::Font(27, 1)).ColorAndOpacity(FLinearColor(1.0f, 0.96f, 0.90f)).ShadowOffset(FVector2D(0, 2)).ShadowColorAndOpacity(FLinearColor(0, 0, 0, 0.8f)).Justification(ETextJustify::Center)
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(0, 30, 36, 0)
		[
			SNew(STextBlock).Text_Lambda([this]() { return PC.IsValid() && PC->bTouch ? INVTEXT("Geçmek için dokun") : INVTEXT("Geçmek için Boşluk"); }).Font(Ui::Font(15, 1)).ColorAndOpacity(FLinearColor(1, 1, 1, 0.62f))
		];
}

TSharedRef<SWidget> SKofteRoot::Photo()
{
	auto Key = [this](FName Icon, TFunction<void()> Do, float Size, EKofteBox Kind)
	{
		Ui::FButton B;
		B.IconName = Icon;
		B.Size = Size;
		B.Kind = Kind;
		B.Padding = FMargin(Size * 0.62f);
		B.Radius = Size * 1.12f;
		B.Context = PC.Get();
		return Ui::Button(B, MoveTemp(Do));
	};
	static const FName Poses[] = {"Wave", "Cheer", "Bow", "Interact"};
	return SNew(SOverlay).Visibility(EVisibility::SelfHitTestInvisible)
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0, 0, 0, 40)
		[
			Ui::Panel(SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Key("kapat", [this]() { PC->Back(); }, 24, EKofteBox::Field)]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(12, 0, 0, 0)[Key("eksi", [this]() { PC->GetDirector()->PhotoZoom(1.5f); }, 24, EKofteBox::Field)]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(18, 0)[Key("kamera", [this]() { PC->TakePhoto(); }, 36, EKofteBox::Accent)]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 12, 0)[Key("arti", [this]() { PC->GetDirector()->PhotoZoom(-1.5f); }, 24, EKofteBox::Field)]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Key("el", [this]() { static int32 K = 0; if (PC->Hero()) PC->Hero()->Gesture(Poses[K++ % UE_ARRAY_COUNT(Poses)]); }, 24, EKofteBox::Field)], FMargin(18, 14), 40)
		]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Top).Padding(0, 34, 0, 0)
		[
			Ui::Panel(SNew(STextBlock).Text_Lambda([this]() { return PC.IsValid() && PC->bTouch ? INVTEXT("Solda gez, sağda bak") : INVTEXT("WASD gez · sürükleyip bak · tekerlek yakınlaştır · Boşluk çek"); }).Font(Ui::Font(14, 1)).ColorAndOpacity_Lambda([]() { return FSlateColor(Ui::Ink(EKofteInk::Text)); }), FMargin(18, 10), 20)
		];
}

// Sinematik kararma ve geniş ekran şeridi: bütün arayüzün altında, oyun görüntüsünün üstünde
int32 SKofteRoot::OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Clip, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const
{
	if (PC.IsValid() && PC->GetDirector())
	{
		const EKofteMode M = PC->Mode();
		const FSlateBrush* White = FCoreStyle::Get().GetBrush("WhiteBrush");
		const FVector2f S = FVector2f(G.GetLocalSize());
		auto Fill = [&](FVector2f At, FVector2f Size, float Alpha) { FSlateDrawElement::MakeBox(Out, Layer, G.ToPaintGeometry(Size, FSlateLayoutTransform(At)), White, ESlateDrawEffect::None, FLinearColor(0.0f, 0.0f, 0.0f, Alpha)); };
		if (PC->Veil() > 0.003f) { Fill(FVector2f::ZeroVector, S, FMath::SmoothStep(0.0f, 1.0f, PC->Veil())); ++Layer; }
		if (M == EKofteMode::Menu || M == EKofteMode::Cine || M == EKofteMode::Summary)
		{
			if (const float Dark = PC->GetDirector()->Fade(); Dark > 0.003f) { Fill(FVector2f::ZeroVector, S, Dark); ++Layer; }
		}
		if (M == EKofteMode::Menu) // yazının altına soldan sağa incelen koyu perde: arkadaki tabelalarla karışmasın; çentikli ekranda da kenara kadar uzanır
		{
			const FLinearColor Shade(0.030f, 0.008f, 0.010f);
			TArray<FSlateGradientStop> Stops;
			for (const TPair<float, float>& K : {TPair<float, float>(0.0f, 0.78f), TPair<float, float>(0.24f, 0.58f), TPair<float, float>(0.44f, 0.20f), TPair<float, float>(0.60f, 0.0f)}) Stops.Add(FSlateGradientStop(FVector2D(S.X * K.Key, 0.0), Shade.CopyWithNewOpacity(K.Value)));
			FSlateDrawElement::MakeGradient(Out, Layer++, G.ToPaintGeometry(FVector2f(S.X * 0.60f, S.Y), FSlateLayoutTransform()), Stops, Orient_Vertical);
		}
		if (M == EKofteMode::Cine)
		{
			const float Bar = S.Y * 0.105f;
			Fill(FVector2f::ZeroVector, FVector2f(S.X, Bar), 1.0f);
			Fill(FVector2f(0.0f, S.Y - Bar), FVector2f(S.X, Bar), 1.0f);
			++Layer;
		}
	}
	return SCompoundWidget::OnPaint(Args, G, Clip, Out, Layer, Style, bEnabled);
}

void SKofteRoot::Tick(const FGeometry& G, const double Time, const float Dt)
{
	SCompoundWidget::Tick(G, Time, Dt);
	if (!PC.IsValid()) return;
	// Tasarım 1080 satır üzerinden; telefonda parmak için büyütülür
	const float H = FMath::Max(1.0f, static_cast<float>(G.GetLocalSize().Y));
	Scale = FMath::Clamp(H / 1080.0f, 0.4f, 3.0f) * (PC->bTouch ? 1.28f : 1.0f) * UKofteUserSettings::Get()->UiScale;

	// Dar ekranda ya da büyütülmüş arayüzde ortadaki bildirim soldaki görev kartının üstüne binmesin: kartın altına iner
	const float Wide = static_cast<float>(G.GetLocalSize().X) / Scale, Wrap = FMath::Clamp(Wide - 130.0f, 240.0f, 620.0f);
	ToastTop = Wide * 0.5f - (Wrap + 75.0f) * 0.5f < 410.0f ? 236.0f : 118.0f;

	uint32 Hash = static_cast<uint32>(FMath::RoundToInt(Wrap));
	for (const FKofteToast& T : PC->GetToasts()) Hash = HashCombine(Hash, GetTypeHash(T.Text.ToString()));
	if (Hash == ToastHash) return;
	ToastHash = Hash;
	Toasts->ClearChildren();
	for (const FKofteToast& T : PC->GetToasts())
	{
		const EKofteInk Ink = T.Tone == 1 ? EKofteInk::Good : T.Tone == 2 ? EKofteInk::Warn : T.Tone == 3 ? EKofteInk::Bad : EKofteInk::Accent;
		Toasts->AddSlot().AutoHeight().HAlign(HAlign_Center).Padding(0, 0, 0, 8)
		[
			Ui::Panel(SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 11, 0)[Ui::Picture(T.Icon, 22, Ink)]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Ui::Text(T.Text, 15, 1, EKofteInk::Text, Wrap)], FMargin(18, 11), 22)
		];
	}
	Toasts->SlatePrepass(G.Scale * Scale);
}

// ------------------------------------------------------------------ dokunma katmanı
bool SKofteTouch::Cooking() const { return PC.IsValid() && PC->Mode() == EKofteMode::Cook && PC->Kitchen(); }

FVector2D SKofteTouch::Pixels(const FGeometry& G, const FPointerEvent& E) const
{
	int32 X = 1, Y = 1;
	if (PC.IsValid()) PC->GetViewportSize(X, Y);
	const FVector2D L = G.AbsoluteToLocal(E.GetScreenSpacePosition()), S = G.GetLocalSize();
	return FVector2D(L.X / FMath::Max(1.0, S.X) * X, L.Y / FMath::Max(1.0, S.Y) * Y);
}

FReply SKofteTouch::OnMouseButtonDown(const FGeometry& G, const FPointerEvent& E)
{
	if (PC.IsValid() && PC->Mode() == EKofteMode::Cine) { PC->SkipCine(); return FReply::Handled(); }
	if (PC.IsValid() && PC->Mode() == EKofteMode::Photo) { bDrag = true; LookLast = Pixels(G, E); return FReply::Handled().CaptureMouse(SharedThis(this)); }
	if (!Cooking() || E.GetEffectingButton() != EKeys::LeftMouseButton) return FReply::Unhandled();
	PC->Kitchen()->PointerDown(Pixels(G, E));
	return FReply::Handled().CaptureMouse(SharedThis(this));
}
FReply SKofteTouch::OnMouseMove(const FGeometry& G, const FPointerEvent& E)
{
	// Slate, arayüz değişince imlecin eski yerini bildiren sahte bir olay üretir. Telefonda bu, basılı tutulan parmağın altındaki
	// şişeyi ekranın köşesine götürüyordu: dokunma kipinde yalnızca düğmesi basılı gerçek bir farenin hareketi sayılır.
	if (E.GetCursorDelta().IsNearlyZero() || LookFinger >= 0) return FReply::Unhandled();
	if (PC.IsValid() && PC->bTouch && !E.IsMouseButtonDown(EKeys::LeftMouseButton)) return FReply::Unhandled();
	if (bDrag && PC.IsValid())
	{
		const FVector2D Now = Pixels(G, E);
		PC->TouchLook(Now - LookLast);
		LookLast = Now;
		return FReply::Handled();
	}
	if (!Cooking()) return FReply::Unhandled();
	PC->Kitchen()->PointerMove(Pixels(G, E));
	return FReply::Handled();
}
FReply SKofteTouch::OnMouseButtonUp(const FGeometry& G, const FPointerEvent& E)
{
	if (bDrag) { bDrag = false; return FReply::Handled().ReleaseMouseCapture(); }
	if (!Cooking()) return FReply::Unhandled();
	PC->Kitchen()->PointerUp();
	return FReply::Handled().ReleaseMouseCapture();
}

FReply SKofteTouch::OnTouchStarted(const FGeometry& G, const FPointerEvent& E)
{
	if (!PC.IsValid()) return FReply::Unhandled();
	PC->bTouch = true;
	if (PC->Mode() == EKofteMode::Cine) { PC->SkipCine(); return FReply::Handled(); }
	const int32 Finger = static_cast<int32>(E.GetPointerIndex());
	if (Cooking())
	{
		if (LookFinger >= 0) return FReply::Handled();
		LookFinger = Finger;
		PC->Kitchen()->PointerDown(Pixels(G, E));
		return FReply::Handled().CaptureMouse(SharedThis(this));
	}
	const FVector2f L = FVector2f(G.AbsoluteToLocal(E.GetScreenSpacePosition()));
	const bool bStickSide = UKofteUserSettings::Get()->bLeftHanded ? L.X > G.GetLocalSize().X * 0.58f : L.X < G.GetLocalSize().X * 0.42f;
	if (bStickSide && StickFinger < 0) { StickFinger = Finger; StickAt = StickNow = L; }
	else if (LookFinger < 0) { LookFinger = Finger; LookLast = Pixels(G, E); }
	return FReply::Handled().CaptureMouse(SharedThis(this));
}

FReply SKofteTouch::OnTouchMoved(const FGeometry& G, const FPointerEvent& E)
{
	const int32 Finger = static_cast<int32>(E.GetPointerIndex());
	if (Cooking())
	{
		if (Finger == LookFinger) PC->Kitchen()->PointerMove(Pixels(G, E));
		return FReply::Handled();
	}
	if (Finger == StickFinger)
	{
		constexpr float Radius = 78.0f;
		StickNow = FVector2f(G.AbsoluteToLocal(E.GetScreenSpacePosition()));
		FVector2f D = (StickNow - StickAt) / Radius;
		if (D.Size() > 1.0f) { D.Normalize(); StickNow = StickAt + D * Radius; }
		if (PC.IsValid()) PC->TouchMove(FVector2D(D.X, -D.Y));
	}
	else if (Finger == LookFinger)
	{
		const FVector2D Now = Pixels(G, E);
		if (PC.IsValid()) PC->TouchLook(Now - LookLast);
		LookLast = Now;
	}
	return FReply::Handled();
}

FReply SKofteTouch::OnTouchEnded(const FGeometry&, const FPointerEvent& E)
{
	const int32 Finger = static_cast<int32>(E.GetPointerIndex());
	if (Finger == StickFinger) { StickFinger = -1; if (PC.IsValid()) PC->TouchMove(FVector2D::ZeroVector); }
	if (Finger == LookFinger) { LookFinger = -1; if (Cooking()) PC->Kitchen()->PointerUp(); }
	return FReply::Handled();
}

int32 SKofteTouch::OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const
{
	if (!PC.IsValid() || !PC->bTouch || PC->HideUi() || (PC->Mode() != EKofteMode::Play && PC->Mode() != EKofteMode::Photo)) return Layer;
	// Buğulu cam halka ve topuz: basılıyken belirginleşir, koşu sınırında vurgu rengine döner
	const bool bHeld = StickFinger >= 0;
	const FVector2f Home = bHeld ? StickAt : FVector2f(UKofteUserSettings::Get()->bLeftHanded ? static_cast<float>(G.GetLocalSize().X) - 180.0f : 180.0f, static_cast<float>(G.GetLocalSize().Y) - 180.0f), At = bHeld ? StickNow : Home;
	const FKoftePalette& P = KofteUI::Colors();
	auto Disc = [&](const FVector2f& C, float R, const FLinearColor& Fill, const FLinearColor& Line, float Width, int32 L)
	{
		const FSlateRoundedBoxBrush B(Fill, R, Line, Width);
		FSlateDrawElement::MakeBox(Out, L, G.ToPaintGeometry(FVector2f(R * 2, R * 2), FSlateLayoutTransform(C - FVector2f(R, R))), &B, ESlateDrawEffect::None, B.TintColor.GetSpecifiedColor());
	};
	FLinearColor Glass = P.Panel, Rim = P.Text, Top = P.Text;
	Glass.A = bHeld ? 0.42f : 0.26f;
	Rim.A = bHeld ? 0.55f : 0.32f;
	Top.A = bHeld ? 0.85f : 0.60f;
	if (bHeld && (At - Home).Size() > 70.0f) { Top = P.Accent; Top.A = 0.95f; }
	Disc(Home, 92.0f, Glass, Rim, 2.0f, Layer);
	Disc(At, 40.0f, Top, FLinearColor(1, 1, 1, 0.35f), 1.5f, Layer + 1);
	return Layer + 2;
}
