#include "UI/SKofteRoot.h"
#include "Core/KofteUserSettings.h"
#include "Cooking/KofteKitchen.h"
#include "Player/KofteCharacter.h"
#include "Player/KofteController.h"
#include "UI/KofteStyle.h"
#include "UI/SKofteCook.h"
#include "UI/SKofteHud.h"
#include "UI/SKofteMenu.h"
#include "UI/SKoftePhone.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Engine/World.h"
#include "Rendering/DrawElements.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SDPIScaler.h"
#include "Widgets/Layout/SSafeZone.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"

namespace Ui = KofteUI;

void SKofteRoot::Construct(const FArguments&, AKofteController* InPC)
{
	PC = InPC;
	auto Show = [this](TArray<EKofteMode> Modes) { return TAttribute<EVisibility>::CreateLambda([this, Modes]() { return PC.IsValid() && Modes.Contains(PC->Mode()) ? EVisibility::SelfHitTestInvisible : EVisibility::Collapsed; }); };
	auto Pad = [this](FName Icon, TFunction<void()> Do, float Size = 24.0f)
	{
		Ui::FButton B;
		B.IconName = Icon;
		B.Size = Size;
		B.Kind = EKofteBox::Panel;
		B.Padding = FMargin(Size * 0.75f); // başparmakla basılır: küçük telefonda da en az 7 mm
		B.Radius = Size * 1.25f;
		B.Context = PC.Get();
		return Ui::Button(B, MoveTemp(Do));
	};
	ChildSlot
	[
		SNew(SDPIScaler).DPIScale_Lambda([this]() { return Scale; })
		[
			SNew(SOverlay)
			+ SOverlay::Slot()
			[
				SNew(SBox).Visibility_Lambda([this]() { return PC.IsValid() && (PC->Mode() == EKofteMode::Cook || (PC->Mode() == EKofteMode::Play && PC->bTouch)) ? EVisibility::Visible : EVisibility::Collapsed; })[SNew(SKofteTouch, InPC)]
			]
			+ SOverlay::Slot()
			[
				SNew(SSafeZone).Visibility(EVisibility::SelfHitTestInvisible)
				[
					SNew(SOverlay).Visibility(EVisibility::SelfHitTestInvisible)
					+ SOverlay::Slot()[SNew(SBox).Visibility(Show({EKofteMode::Play}))[SNew(SKofteHud, InPC)]]
					// dokunmatik düğmeler
					+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(34, 34)
					[
						SNew(SBox).Visibility_Lambda([this]() { return PC.IsValid() && PC->bTouch && PC->Mode() == EKofteMode::Play ? EVisibility::SelfHitTestInvisible : EVisibility::Collapsed; })
						[
							SNew(SHorizontalBox)
							+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom).Padding(0, 0, 14, 0)[Pad("goz", [this]() { PC->ToggleCamera(); }, 28)]
							+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom)[Pad("yukari", [this]() { if (PC->Hero()) PC->Hero()->TryJump(); }, 42)]
						]
					]
					+ SOverlay::Slot()[SNew(SBox).Visibility(Show({EKofteMode::Cook}))[SNew(SKofteCook, InPC)]]
					+ SOverlay::Slot()[SNew(SBox).Visibility(Show({EKofteMode::Phone}))[SNew(SKoftePhone, InPC)]]
					+ SOverlay::Slot()[SNew(SBox).Visibility(Show({EKofteMode::Menu, EKofteMode::Pause, EKofteMode::Summary}))[SNew(SKofteMenu, InPC)]]
					// klavye ipuçları
					+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(28, 22)
					[
						SNew(SBox).Visibility_Lambda([this]() { return PC.IsValid() && !PC->bTouch && PC->Mode() == EKofteMode::Play && UKofteUserSettings::Get()->bShowHints ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
						[Ui::Panel(Ui::Text(INVTEXT("WASD yürü · Shift koş · Boşluk zıpla · E kullan · Tab telefon · V kamera"), 12.5f, 0, EKofteInk::Dim), FMargin(16, 9), 16)]
					]
					+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Top).Padding(0, 118, 0, 0)[SAssignNew(Toasts, SVerticalBox)]
				]
			]
		]
	];
}

void SKofteRoot::Tick(const FGeometry& G, const double Time, const float Dt)
{
	SCompoundWidget::Tick(G, Time, Dt);
	if (!PC.IsValid()) return;
	// Tasarım 1080 satır üzerinden; telefonda parmak için büyütülür
	const float H = FMath::Max(1.0f, static_cast<float>(G.GetLocalSize().Y));
	Scale = FMath::Clamp(H / 1080.0f, 0.4f, 3.0f) * (PC->bTouch ? 1.28f : 1.0f) * UKofteUserSettings::Get()->UiScale;

	uint32 Hash = 1;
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
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Ui::Text(T.Text, 15, 1, EKofteInk::Text, 620)], FMargin(18, 11), 22)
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
	if (!Cooking() || E.GetEffectingButton() != EKeys::LeftMouseButton) return FReply::Unhandled();
	PC->Kitchen()->PointerDown(Pixels(G, E));
	return FReply::Handled().CaptureMouse(SharedThis(this));
}
FReply SKofteTouch::OnMouseMove(const FGeometry& G, const FPointerEvent& E)
{
	if (!Cooking()) return FReply::Unhandled();
	PC->Kitchen()->PointerMove(Pixels(G, E));
	return FReply::Handled();
}
FReply SKofteTouch::OnMouseButtonUp(const FGeometry& G, const FPointerEvent& E)
{
	if (!Cooking()) return FReply::Unhandled();
	PC->Kitchen()->PointerUp();
	return FReply::Handled().ReleaseMouseCapture();
}

FReply SKofteTouch::OnTouchStarted(const FGeometry& G, const FPointerEvent& E)
{
	if (!PC.IsValid()) return FReply::Unhandled();
	PC->bTouch = true;
	const int32 Finger = static_cast<int32>(E.GetPointerIndex());
	if (Cooking())
	{
		if (LookFinger >= 0) return FReply::Handled();
		LookFinger = Finger;
		PC->Kitchen()->PointerDown(Pixels(G, E));
		return FReply::Handled().CaptureMouse(SharedThis(this));
	}
	const FVector2f L = FVector2f(G.AbsoluteToLocal(E.GetScreenSpacePosition()));
	if (L.X < G.GetLocalSize().X * 0.42f && StickFinger < 0) { StickFinger = Finger; StickAt = StickNow = L; }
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
	if (!PC.IsValid() || !PC->bTouch || PC->Mode() != EKofteMode::Play) return Layer;
	// Buğulu cam halka ve topuz: basılıyken belirginleşir, koşu sınırında vurgu rengine döner
	const bool bHeld = StickFinger >= 0;
	const FVector2f Home = bHeld ? StickAt : FVector2f(180.0f, static_cast<float>(G.GetLocalSize().Y) - 180.0f), At = bHeld ? StickNow : Home;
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
