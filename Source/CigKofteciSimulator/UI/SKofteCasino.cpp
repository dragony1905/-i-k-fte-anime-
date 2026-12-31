#include "UI/SKofteCasino.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Core/KofteTypes.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/DrawElements.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"
#include "Styling/SlateTypes.h"
#include "UI/KofteStyle.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Layout/SWidgetSwitcher.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SLeafWidget.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

using namespace Kofte;
namespace Ui = KofteUI;

namespace
{
constexpr int64 CasinoChips[] = {100, 500, 1000, 5000};
constexpr uint32 CasinoChipColors[] = {0x3E7CB1, 0x3C9A5F, 0xD9862B, 0x8E4BB0};

FLinearColor CasinoHex(uint32 Rgb, float A = 1.0f)
{
	FLinearColor C(FColor((Rgb >> 16) & 255, (Rgb >> 8) & 255, Rgb & 255));
	C.A = A;
	return C;
}
FLinearColor CasinoPocketColor(int32 N)
{
	switch (Roulette::ColorOf(N))
	{
	case EPocket::Red: return CasinoHex(0xB5232E);
	case EPocket::Black: return CasinoHex(0x211D22);
	default: return CasinoHex(0x1F7D4B);
	}
}
uint32 CasinoChipColor(int64 Yen) { return CasinoChipColors[Yen >= 5000 ? 3 : Yen >= 1000 ? 2 : Yen >= 500 ? 1 : 0]; }

void CasinoRound(FSlateWindowElementList& Out, int32 Layer, const FGeometry& G, const FVector2f& At, const FVector2f& Size, float Radius, const FLinearColor& Fill, const FLinearColor& Line = FLinearColor::Transparent, float Width = 0.0f)
{
	const FSlateRoundedBoxBrush B(Fill, Radius, Line, Width);
	FSlateDrawElement::MakeBox(Out, Layer, G.ToPaintGeometry(Size, FSlateLayoutTransform(At)), &B, ESlateDrawEffect::None, B.TintColor.GetSpecifiedColor());
}
void CasinoDisc(FSlateWindowElementList& Out, int32 Layer, const FGeometry& G, const FVector2f& C, float R, const FLinearColor& Fill, const FLinearColor& Line = FLinearColor::Transparent, float Width = 0.0f)
{
	CasinoRound(Out, Layer, G, C - FVector2f(R, R), FVector2f(R * 2.0f, R * 2.0f), R, Fill, Line, Width);
}
void CasinoText(FSlateWindowElementList& Out, int32 Layer, const FGeometry& G, const FVector2f& C, const FString& Text, const FSlateFontInfo& Font, const FLinearColor& Color, float Angle = 0.0f)
{
	const FVector2f S = FVector2f(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Text, Font));
	FSlateDrawElement::MakeText(Out, Layer, G.ToPaintGeometry(S, FSlateLayoutTransform(C - S * 0.5f), FSlateRenderTransform(FQuat2D(Angle)), FVector2f(0.5f, 0.5f)), Text, Font, ESlateDrawEffect::None, Color);
}
FVector2f CasinoPolar(const FVector2f& C, float Angle, float R) { return C + FVector2f(FMath::Sin(Angle), -FMath::Cos(Angle)) * R; } // 0 tepe, saat yönü artı

// Fiş: küçük tutar yuvarlak, büyük tutar yazısı sığsın diye hap biçiminde
void CasinoChip(FSlateWindowElementList& Out, int32 Layer, const FGeometry& G, const FVector2f& C, float R, int64 Yen)
{
	const FVector2f Half(R * (Yen >= 10000 ? 1.95f : Yen >= 1000 ? 1.65f : 1.25f), R);
	CasinoRound(Out, Layer, G, C - Half + FVector2f(0.0f, 2.0f), Half * 2.0f, R, FLinearColor(0, 0, 0, 0.35f));
	CasinoRound(Out, Layer + 1, G, C - Half, Half * 2.0f, R, CasinoHex(CasinoChipColor(Yen)), FLinearColor(1, 1, 1, 0.9f), 2.0f);
	CasinoText(Out, Layer + 2, G, C, KofteUE::Group(Yen), Ui::Font(11.0f, 1), FLinearColor::White);
}

// Dokunulan kart: Ui::Button'ın içi serbest kardeşi
TSharedRef<SWidget> CasinoTap(TSharedRef<SWidget> Content, TAttribute<bool> bOn, TAttribute<bool> bCan, TWeakObjectPtr<const UObject> Ctx, TFunction<void()> OnTap)
{
	static const FButtonStyle Bare = FButtonStyle().SetNormal(FSlateNoResource()).SetHovered(FSlateNoResource()).SetPressed(FSlateNoResource()).SetDisabled(FSlateNoResource()).SetNormalPadding(0).SetPressedPadding(0);
	const TSharedRef<SButton> Btn = SNew(SButton).ButtonStyle(&Bare).ContentPadding(0).IsFocusable(false).IsEnabled(bCan)
		.OnClicked_Lambda([OnTap, Ctx]() { Ui::Click(Ctx.Get()); OnTap(); return FReply::Handled(); });
	const TWeakPtr<SButton> Weak = Btn;
	Btn->SetContent(SNew(SBorder).Padding(FMargin(14, 12)).BorderImage_Lambda([bOn]() { return Ui::Box(bOn.Get() ? EKofteBox::Good : EKofteBox::Field, 20.0f); })
		.BorderBackgroundColor_Lambda([Weak]()
		{
			const TSharedPtr<SButton> P = Weak.Pin();
			const float V = P && P->IsPressed() ? 0.78f : P && P->IsHovered() ? 1.18f : 1.0f;
			return FSlateColor(FLinearColor(V, V, V, 1.0f));
		})[Content]);
	return Btn;
}
Ui::FButton CasinoButton(FName Icon, const FText& Label, TWeakObjectPtr<const UObject> Ctx, EKofteBox Kind = EKofteBox::Field)
{
	Ui::FButton B;
	B.IconName = Icon;
	B.Label = Label;
	B.Size = 17;
	B.Padding = FMargin(20, 19);
	B.Radius = 24;
	B.Kind = Kind;
	B.Context = Ctx;
	return B;
}

// ------------------------------------------------------------------ dönen çark
class SCasinoWheel : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SCasinoWheel) {}
		SLATE_ARGUMENT(TFunction<const FLeisure*()>, State)
	SLATE_END_ARGS()
	void Construct(const FArguments& A) { State = A._State; }
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(400, 400); }
	virtual int32 OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const override
	{
		const FLeisure* L = State ? State() : nullptr;
		if (!L) return Layer;
		const FWheelSpin::FFrame F = L->Roulette.Wheel.Now();
		const FVector2f S = FVector2f(G.GetLocalSize()), C = S * 0.5f;
		const float R = FMath::Min(S.X, S.Y) * 0.5f - 4.0f;
		const FLinearColor Gold = CasinoHex(0xE2B96A);
		// ahşap çerçeve ve bilye yolu
		CasinoDisc(Out, Layer, G, C + FVector2f(0.0f, 4.0f), R, FLinearColor(0, 0, 0, 0.30f));
		CasinoDisc(Out, Layer + 1, G, C, R, CasinoHex(0x5A2F1D), Gold, 2.5f);
		CasinoDisc(Out, Layer + 2, G, C, R * 0.975f - 3.0f, CasinoHex(0x3A1D14), CasinoHex(0x7A4630), 2.0f);
		// 37 göz: tek üçgen ağında
		constexpr int32 Fine = 4;
		const float R0 = R * 0.61f, R1 = R * 0.885f, Slice = Roulette::Slice;
		TArray<FSlateVertex> Verts;
		TArray<SlateIndex> Tris;
		Verts.Reserve(Roulette::Pockets * (Fine + 1) * 2);
		Tris.Reserve(Roulette::Pockets * Fine * 6);
		const FSlateRenderTransform& Place = G.GetAccumulatedRenderTransform();
		for (int32 P = 0; P < Roulette::Pockets; ++P)
		{
			const FColor Paint = CasinoPocketColor(Roulette::NumberAt(P)).ToFColorSRGB();
			const SlateIndex Base = static_cast<SlateIndex>(Verts.Num());
			for (int32 K = 0; K <= Fine; ++K)
			{
				const float A = F.Wheel + (static_cast<float>(P) - 0.5f + static_cast<float>(K) / Fine) * Slice;
				Verts.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(Place, CasinoPolar(C, A, R0), FVector2f(0.5f, 0.5f), Paint));
				Verts.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(Place, CasinoPolar(C, A, R1), FVector2f(0.5f, 0.5f), Paint));
			}
			for (int32 K = 0; K < Fine; ++K)
			{
				const SlateIndex I = static_cast<SlateIndex>(Base + K * 2);
				for (const int32 D : {0, 1, 3, 0, 3, 2}) Tris.Add(static_cast<SlateIndex>(I + D));
			}
		}
		const FSlateResourceHandle White = FSlateApplication::Get().GetRenderer()->GetResourceHandle(*FCoreStyle::Get().GetBrush("WhiteBrush"));
		FSlateDrawElement::MakeCustomVerts(Out, Layer + 3, White, Verts, Tris, nullptr, 0, 0);
		// bölmeler, sayılar, altın halkalar (ağın tırtıklı kenarını da örterler)
		auto Ring = [&](float Radius, float Thick, const FLinearColor& Color, int32 At)
		{
			TArray<FVector2f> Pts;
			for (int32 I = 0; I <= 96; ++I) Pts.Add(CasinoPolar(C, static_cast<float>(I) / 96.0f * UE_TWO_PI, Radius));
			FSlateDrawElement::MakeLines(Out, At, G.ToPaintGeometry(), MoveTemp(Pts), ESlateDrawEffect::None, Color, true, Thick);
		};
		const FSlateFontInfo Digits = Ui::Font(R * 0.062f, 1);
		for (int32 P = 0; P < Roulette::Pockets; ++P)
		{
			const float A = F.Wheel + static_cast<float>(P) * Slice, Edge = A + Slice * 0.5f;
			TArray<FVector2f> Pts = {CasinoPolar(C, Edge, R0), CasinoPolar(C, Edge, R1)};
			FSlateDrawElement::MakeLines(Out, Layer + 4, G.ToPaintGeometry(), MoveTemp(Pts), ESlateDrawEffect::None, Gold.CopyWithNewOpacity(0.75f), true, 1.4f);
			CasinoText(Out, Layer + 5, G, CasinoPolar(C, A, R * 0.825f), FString::FromInt(Roulette::NumberAt(P)), Digits, FLinearColor::White, A);
		}
		Ring(R1, 3.0f, Gold, Layer + 5);
		Ring(R * 0.755f, 1.2f, Gold.CopyWithNewOpacity(0.55f), Layer + 5);
		// göbek ve dört kol
		CasinoDisc(Out, Layer + 6, G, C, R0 + 1.5f, CasinoHex(0x6B3823), Gold, 3.0f);
		CasinoDisc(Out, Layer + 7, G, C, R0 * 0.66f, CasinoHex(0x7F4A2E), CasinoHex(0x9C6340), 2.0f);
		for (int32 I = 0; I < 4; ++I)
		{
			const float A = F.Wheel + static_cast<float>(I) * UE_HALF_PI;
			TArray<FVector2f> Pts = {C, CasinoPolar(C, A, R0 * 0.52f)};
			FSlateDrawElement::MakeLines(Out, Layer + 8, G.ToPaintGeometry(), MoveTemp(Pts), ESlateDrawEffect::None, Gold, true, 6.0f);
			CasinoDisc(Out, Layer + 9, G, CasinoPolar(C, A, R0 * 0.52f), R * 0.032f, Gold);
		}
		CasinoDisc(Out, Layer + 9, G, C, R * 0.085f, Gold, CasinoHex(0xFFF0C8), 2.0f);
		if (L->Roulette.Wheel.Number >= 0)
		{
			const FVector2f Ball = CasinoPolar(C, F.Ball, R * FMath::Lerp(0.685f, 0.928f, F.Radius));
			CasinoDisc(Out, Layer + 10, G, Ball + FVector2f(1.5f, 2.5f), R * 0.036f, FLinearColor(0, 0, 0, 0.45f));
			CasinoDisc(Out, Layer + 11, G, Ball, R * 0.036f, CasinoHex(0xFBF7EF), CasinoHex(0xC9C2B4), 1.0f);
		}
		return Layer + 12;
	}

private:
	TFunction<const FLeisure*()> State;
};

// ------------------------------------------------------------------ bahis masası: 14 x 5 göz, parmakla dokunulan yere fiş konur
class SCasinoTable : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SCasinoTable) {}
		SLATE_ARGUMENT(TFunction<const FLeisure*()>, State)
		SLATE_ARGUMENT(TFunction<void(ERouletteBet, int32)>, OnSpot)
	SLATE_END_ARGS()
	void Construct(const FArguments& A)
	{
		State = A._State;
		OnSpot = A._OnSpot;
		auto Add = [this](ERouletteBet K, int32 Pick, float X, float Y, float W, float H, const TCHAR* Label) { Cells.Add({K, Pick, FVector2f(X, Y), FVector2f(W, H), Label}); };
		Add(ERouletteBet::Number, 0, 0, 0, 1, 3, TEXT("0"));
		for (int32 N = 1; N <= 36; ++N) Add(ERouletteBet::Number, N, 1.0f + static_cast<float>((N - 1) / 3), 2.0f - static_cast<float>((N - 1) % 3), 1, 1, TEXT(""));
		for (int32 P = 0; P < 3; ++P) Add(ERouletteBet::Column, P, 13, 2.0f - static_cast<float>(P), 1, 1, TEXT("2:1"));
		static const TCHAR* const Dozens[3] = {TEXT("1. düzine"), TEXT("2. düzine"), TEXT("3. düzine")};
		for (int32 P = 0; P < 3; ++P) Add(ERouletteBet::Dozen, P, 1.0f + 4.0f * static_cast<float>(P), 3, 4, 1, Dozens[P]);
		struct FOuter { ERouletteBet K; const TCHAR* Label; };
		static const FOuter Outer[] = {{ERouletteBet::Low, TEXT("1-18")}, {ERouletteBet::Even, TEXT("Çift")}, {ERouletteBet::Red, TEXT("Kırmızı")}, {ERouletteBet::Black, TEXT("Siyah")}, {ERouletteBet::Odd, TEXT("Tek")}, {ERouletteBet::High, TEXT("19-36")}};
		for (int32 I = 0; I < 6; ++I) Add(Outer[I].K, 0, 1.0f + 2.0f * static_cast<float>(I), 4, 2, 1, Outer[I].Label);
	}
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(910, 340); }
	virtual FReply OnMouseButtonDown(const FGeometry& G, const FPointerEvent& E) override
	{
		if (!E.IsTouchEvent() && E.GetEffectingButton() != EKeys::LeftMouseButton) return FReply::Unhandled();
		Held = At(G, E);
		return FReply::Handled().CaptureMouse(SharedThis(this));
	}
	virtual FReply OnMouseButtonUp(const FGeometry& G, const FPointerEvent& E) override
	{
		if (!HasMouseCapture()) return FReply::Unhandled();
		const int32 Was = Held;
		Held = -1;
		if (Was >= 0 && At(G, E) == Was && OnSpot) OnSpot(Cells[Was].Kind, Cells[Was].Pick); // parmak kayarsa fiş konmaz
		return FReply::Handled().ReleaseMouseCapture();
	}
	virtual void OnMouseCaptureLost(const FCaptureLostEvent&) override { Held = -1; }
	virtual int32 OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const override
	{
		const FLeisure* L = State ? State() : nullptr;
		if (!L) return Layer;
		const FRouletteTable& T = L->Roulette;
		const FKoftePalette& P = Ui::Colors();
		const FVector2f Unit = FVector2f(G.GetLocalSize()) / FVector2f(14.0f, 5.0f);
		const bool bSpin = T.IsSpinning();
		const int32 Landed = !bSpin && T.LastStake > 0 && T.Wheel.Number >= 0 && T.Chips.empty() ? T.Wheel.Number : -1; // sonuç, yeni fiş konana dek parlar
		for (int32 I = 0; I < Cells.Num(); ++I)
		{
			const FCell& C = Cells[I];
			const bool bNumber = C.Kind == ERouletteBet::Number, bColored = bNumber || C.Kind == ERouletteBet::Red || C.Kind == ERouletteBet::Black;
			const FVector2f Low = C.At * Unit + FVector2f(2.5f, 2.5f), Size = C.Size * Unit - FVector2f(5.0f, 5.0f), Mid = Low + Size * 0.5f;
			FLinearColor Fill = bNumber ? CasinoPocketColor(C.Pick) : C.Kind == ERouletteBet::Red ? CasinoPocketColor(1) : C.Kind == ERouletteBet::Black ? CasinoPocketColor(2) : P.Field;
			FLinearColor Line = P.Line;
			float Width = 1.0f;
			if (Held == I) Fill = FMath::Lerp(Fill, FLinearColor(1, 1, 1, FMath::Max(Fill.A, 0.35f)), 0.30f);
			if (Landed >= 0 && Roulette::Wins(C.Kind, C.Pick, Landed)) { Line = CasinoHex(0xFFD36B); Width = bNumber ? 4.0f : 2.5f; }
			else if (bSpin && bColored) Fill.A *= 0.72f;
			CasinoRound(Out, Layer, G, Low, Size, 11.0f, Fill, Line, Width);
			// Dönerken fişler masada görünmeye devam eder
			int64 Yen = 0;
			for (const FRouletteChip& X : bSpin ? T.LastChips : T.Chips) if (X.Kind == C.Kind && X.Pick == C.Pick) Yen += X.Yen;
			// Fiş gözün altında durur, yazı yukarı kayar: ikisi de okunur
			const float Round = FMath::Min(14.0f, Unit.Y * 0.21f);
			const FVector2f Aside(0.0f, Yen > 0 && C.Size.Y < 2.0f ? Unit.Y * 0.21f : 0.0f);
			CasinoText(Out, Layer + 1, G, Mid - Aside, bNumber ? FString::FromInt(C.Pick) : FString(C.Label), Ui::Font(bNumber ? 20.0f : 15.0f, 1), bColored ? FLinearColor::White : P.Text);
			if (Yen > 0) CasinoChip(Out, Layer + 2, G, FVector2f(Mid.X, Low.Y + Size.Y - Round - 3.0f), Round, Yen);
		}
		return Layer + 5;
	}

private:
	struct FCell { ERouletteBet Kind; int32 Pick; FVector2f At, Size; const TCHAR* Label; }; // yer ve boy: göz birimiyle
	int32 At(const FGeometry& G, const FPointerEvent& E) const
	{
		const FVector2f L = FVector2f(G.AbsoluteToLocal(E.GetScreenSpacePosition())) / FVector2f(G.GetLocalSize()) * FVector2f(14.0f, 5.0f);
		return Cells.IndexOfByPredicate([&L](const FCell& C) { return L.X >= C.At.X && L.Y >= C.At.Y && L.X < C.At.X + C.Size.X && L.Y < C.At.Y + C.Size.Y; });
	}
	TFunction<const FLeisure*()> State;
	TFunction<void(ERouletteBet, int32)> OnSpot;
	TArray<FCell> Cells;
	int32 Held = -1;
};

// ------------------------------------------------------------------ son sayılar
class SCasinoHistory : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SCasinoHistory) {}
		SLATE_ARGUMENT(TFunction<const FLeisure*()>, State)
	SLATE_END_ARGS()
	void Construct(const FArguments& A) { State = A._State; }
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(400, 40); }
	virtual int32 OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const override
	{
		const FLeisure* L = State ? State() : nullptr;
		if (!L) return Layer;
		const std::vector<uint8_t>& H = L->Roulette.History;
		const int32 Num = static_cast<int32>(H.size()), Fit = FMath::Min(Num, FMath::FloorToInt(static_cast<float>(G.GetLocalSize().X) / 40.0f));
		for (int32 I = 0; I < Fit; ++I) // en yeni solda
		{
			const int32 N = H[static_cast<size_t>(Num - 1 - I)];
			const FVector2f C(20.0f + 40.0f * static_cast<float>(I), 20.0f);
			CasinoDisc(Out, Layer, G, C, 17.0f, CasinoPocketColor(N), I == 0 ? CasinoHex(0xFFD36B) : Ui::Colors().Line, I == 0 ? 2.5f : 1.0f);
			CasinoText(Out, Layer + 1, G, C, FString::FromInt(N), Ui::Font(14.0f, 1), FLinearColor::White);
		}
		return Layer + 2;
	}

private:
	TFunction<const FLeisure*()> State;
};

// ------------------------------------------------------------------ fare: sağa koşar. Beat: ayak vuruşu
void CasinoMouse(FSlateWindowElementList& Out, int32 Layer, const FGeometry& G, const FVector2f& C, float U, const FMouseInfo& M, EMouseState State, float Beat)
{
	const FLinearColor Fur = CasinoHex(FColor(static_cast<uint8>(M.R * 255.0f), static_cast<uint8>(M.G * 255.0f), static_cast<uint8>(M.B * 255.0f)).ToPackedARGB() & 0xFFFFFF);
	const FLinearColor Shade = FLinearColor(Fur.R * 0.62f, Fur.G * 0.62f, Fur.B * 0.62f), Pink = CasinoHex(0xF3A6AE), Rim(0, 0, 0, 0.35f);
	const bool bMoves = State == EMouseState::Run || State == EMouseState::Burst;
	const float Hop = bMoves ? FMath::Abs(FMath::Sin(Beat)) * 3.0f * U : 0.0f;
	const FVector2f B = C - FVector2f(0.0f, Hop);
	CasinoRound(Out, Layer, G, C + FVector2f(-22.0f, 13.0f) * U, FVector2f(48.0f, 7.0f) * U, 3.5f * U, FLinearColor(0, 0, 0, 0.22f));
	TArray<FVector2f> Tail;
	for (int32 I = 0; I <= 8; ++I) { const float K = static_cast<float>(I) / 8.0f; Tail.Add(B + FVector2f(-20.0f - 24.0f * K, 4.0f - 9.0f * K * K + FMath::Sin(Beat * 0.7f + K * 4.0f) * 4.0f * K) * U); }
	FSlateDrawElement::MakeLines(Out, Layer + 1, G.ToPaintGeometry(), MoveTemp(Tail), ESlateDrawEffect::None, Pink, true, 3.0f * U);
	for (int32 I = 0; I < 4; ++I)
	{
		const float Swing = bMoves ? FMath::Sin(Beat * 2.0f + (I % 2 ? UE_PI : 0.0f) + (I > 1 ? 0.8f : 0.0f)) * 5.0f : 0.0f;
		CasinoDisc(Out, Layer + 1, G, C + FVector2f((I < 2 ? -13.0f : 11.0f) + static_cast<float>(I % 2) * 5.0f + Swing, 12.0f) * U, 3.6f * U, Pink);
	}
	CasinoRound(Out, Layer + 2, G, B + FVector2f(-23.0f, -11.0f) * U, FVector2f(42.0f, 24.0f) * U, 12.0f * U, Fur, Rim, 1.0f);
	CasinoDisc(Out, Layer + 3, G, B + FVector2f(11.0f, -15.0f) * U, 7.5f * U, Shade);
	CasinoDisc(Out, Layer + 4, G, B + FVector2f(20.0f, -3.0f) * U, 11.5f * U, Fur, Rim, 1.0f);
	CasinoDisc(Out, Layer + 5, G, B + FVector2f(14.0f, -14.0f) * U, 7.5f * U, Fur, Rim, 1.0f);
	CasinoDisc(Out, Layer + 6, G, B + FVector2f(14.0f, -14.0f) * U, 4.6f * U, Pink);
	CasinoDisc(Out, Layer + 6, G, B + FVector2f(31.0f, -1.0f) * U, 2.6f * U, Pink);
	CasinoDisc(Out, Layer + 6, G, B + FVector2f(24.0f, -6.0f) * U, 2.7f * U, CasinoHex(0x17110F), FLinearColor(1, 1, 1, 0.7f), 0.8f);
	if (State == EMouseState::Burst) // hız çizgileri
		for (int32 I = 0; I < 3; ++I)
		{
			const float Y = -10.0f + 9.0f * static_cast<float>(I), X = -34.0f - 6.0f * static_cast<float>(I % 2);
			TArray<FVector2f> Pts = {B + FVector2f(X, Y) * U, B + FVector2f(X - 26.0f, Y) * U};
			FSlateDrawElement::MakeLines(Out, Layer + 1, G.ToPaintGeometry(), MoveTemp(Pts), ESlateDrawEffect::None, Ui::Colors().Accent, true, 2.6f * U);
		}
	if (State == EMouseState::Trip) // durup şaşkın şaşkın koklar
	{
		CasinoDisc(Out, Layer + 7, G, B + FVector2f(38.0f, -20.0f) * U, 9.0f * U, FLinearColor::White, Rim, 1.0f);
		CasinoText(Out, Layer + 8, G, B + FVector2f(38.0f, -20.0f) * U, TEXT("?"), Ui::Font(12.0f * U, 1), CasinoHex(0x2B1B18));
	}
}

class SCasinoTrack : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SCasinoTrack) {}
		SLATE_ARGUMENT(TFunction<const FLeisure*()>, State)
	SLATE_END_ARGS()
	void Construct(const FArguments& A) { State = A._State; }
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1330, 300); }
	virtual int32 OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const override
	{
		const FLeisure* L = State ? State() : nullptr;
		if (!L) return Layer;
		const FMouseRace& R = L->Race;
		const FKoftePalette& P = Ui::Colors();
		const FVector2f S = FVector2f(G.GetLocalSize());
		const float Lane = S.Y / static_cast<float>(FMouseRace::Num), X0 = 178.0f, X1 = S.X - 92.0f, U = FMath::Min(1.15f, Lane / 50.0f);
		const FLinearColor Sand = CasinoHex(0xC79A63), Dark = CasinoHex(0xB98B55);
		CasinoRound(Out, Layer, G, FVector2f::ZeroVector, S, 20.0f, CasinoHex(0x8A6238), P.Line, 1.2f);
		for (int32 I = 0; I < static_cast<int32>(FMouseRace::Num); ++I)
		{
			const size_t K = static_cast<size_t>(I);
			const float Top = Lane * static_cast<float>(I), Mid = Top + Lane * 0.5f;
			CasinoRound(Out, Layer + 1, G, FVector2f(5.0f, Top + 3.0f), FVector2f(S.X - 10.0f, Lane - 6.0f), 14.0f, I % 2 ? Dark : Sand);
			// ad ve o anki sıra solda, koşunun altında kalmaz
			const bool bRan = R.Phase != ERacePhase::Betting;
			CasinoDisc(Out, Layer + 2, G, FVector2f(32.0f, Mid), 16.0f, bRan && R.Place(K) == 1 ? CasinoHex(0xF2C14E) : CasinoHex(0x5A3B1E), FLinearColor(1, 1, 1, 0.5f), 1.5f);
			CasinoText(Out, Layer + 3, G, FVector2f(32.0f, Mid), FString::FromInt(bRan ? R.Place(K) : I + 1), Ui::Font(15.0f, 1), bRan && R.Place(K) == 1 ? CasinoHex(0x3A1D14) : FLinearColor::White);
			FSlateDrawElement::MakeText(Out, Layer + 3, G.ToPaintGeometry(FVector2f(110.0f, 24.0f), FSlateLayoutTransform(FVector2f(56.0f, Mid - 11.0f))), KofteUE::Str(FMouseRace::Info(K).Name), Ui::Font(16.0f, 1), ESlateDrawEffect::None, CasinoHex(0x2B1B12));
		}
		// çıkış çizgisi, damalı varış ve peynir
		CasinoRound(Out, Layer + 2, G, FVector2f(X0 + 36.0f, 6.0f), FVector2f(3.0f, S.Y - 12.0f), 1.0f, FLinearColor(1, 1, 1, 0.75f));
		constexpr float Tile = 10.0f;
		const int32 Rows = FMath::FloorToInt((S.Y - 12.0f) / Tile);
		for (int32 I = 0; I < Rows; ++I) for (int32 J = 0; J < 2; ++J)
			CasinoRound(Out, Layer + 2, G, FVector2f(X1 + 33.0f + Tile * static_cast<float>(J), 6.0f + Tile * static_cast<float>(I)), FVector2f(Tile, Tile), 0.0f, (I + J) % 2 ? CasinoHex(0x1E1A1C) : FLinearColor::White);
		const FVector2f Cheese(S.X - 21.0f, S.Y * 0.5f);
		CasinoDisc(Out, Layer + 3, G, Cheese, 15.0f, CasinoHex(0xF7C948), CasinoHex(0xD79B22), 2.0f);
		for (const FVector2f& Hole : {FVector2f(-5, -4), FVector2f(5, 1), FVector2f(-2, 6)}) CasinoDisc(Out, Layer + 4, G, Cheese + Hole, 2.8f, CasinoHex(0xD79B22));
		for (int32 I = 0; I < static_cast<int32>(FMouseRace::Num); ++I)
		{
			const size_t K = static_cast<size_t>(I);
			const FVector2f At(FMath::Lerp(X0, X1, R.Progress(K)), Lane * (static_cast<float>(I) + 0.5f) + 2.0f);
			CasinoMouse(Out, Layer + 5, G, At, U, FMouseRace::Info(K), R.State(K), R.Time * (R.State(K) == EMouseState::Burst ? 15.0f : 11.0f) + static_cast<float>(I));
		}
		return Layer + 14;
	}

private:
	TFunction<const FLeisure*()> State;
};
} // namespace

// ================================================================= ekran
int64 SKofteCasino::Free() const
{
	const FLeisure* L = Now();
	return L ? static_cast<int64>(L->Free(Api.Cash ? Api.Cash() : 0, Api.Day ? Api.Day() : 0)) : 0;
}
int64 SKofteCasino::Chip() const { return CasinoChips[FMath::Clamp(ChipIndex, 0, static_cast<int32>(UE_ARRAY_COUNT(CasinoChips)) - 1)]; }
bool SKofteCasino::CanBetRoulette() const { const FLeisure* L = Now(); return L && !L->Roulette.IsSpinning(); }
bool SKofteCasino::CanBetRace() const { const FLeisure* L = Now(); return L && L->Race.Phase == ERacePhase::Betting; }

void SKofteCasino::Say(EBetResult R)
{
	Note = R == EBetResult::Ok ? FText() : KofteUE::Txt(BetResultTr(R));
	NoteLeft = R == EBetResult::Ok ? 0.0f : 3.0f;
}

void SKofteCasino::Tick(const FGeometry& G, const double Time, const float Dt)
{
	SCompoundWidget::Tick(G, Time, Dt);
	if (Time - LastSeen > 0.25) Page = Api.Page ? Api.Page() : Page; // ekran yeniden açıldı: önünde durulan masa
	LastSeen = Time;
	if (NoteLeft > 0.0f && (NoteLeft -= Dt) <= 0.0f) Note = FText();
}

FText SKofteCasino::RouletteLine() const
{
	const FLeisure* L = Now();
	if (!L) return FText();
	const FRouletteTable& T = L->Roulette;
	if (T.IsSpinning()) return FText::Format(INVTEXT("Çark dönüyor... bahis {0}"), KofteUE::YenText(T.LastStake));
	if (!T.Chips.empty()) return FText::Format(INVTEXT("Masada {0}. Hazırsan çevir"), KofteUE::YenText(T.OnTable()));
	if (T.LastStake <= 0 || T.History.empty()) return INVTEXT("Fişini seç, masada bir yere dokun");
	const int32 N = T.History.back();
	const FText Color = Roulette::ColorOf(N) == EPocket::Red ? INVTEXT("kırmızı") : Roulette::ColorOf(N) == EPocket::Black ? INVTEXT("siyah") : INVTEXT("sıfır");
	return T.LastPaid > 0 ? FText::Format(INVTEXT("{0} {1}: masadan {2} aldın"), KofteUE::Num(N), Color, KofteUE::YenText(T.LastPaid)) : FText::Format(INVTEXT("{0} {1}: bu sefer olmadı"), KofteUE::Num(N), Color);
}

FText SKofteCasino::RaceLine() const
{
	const FLeisure* L = Now();
	if (!L) return FText();
	const FMouseRace& R = L->Race;
	if (R.Phase == ERacePhase::Betting) return R.OnTable() > 0 ? FText::Format(INVTEXT("Toplam bahis {0}. Yarışı başlat"), KofteUE::YenText(R.OnTable())) : INVTEXT("Bir fareye dokunup fiş koy ya da yalnızca seyret");
	if (R.Phase == ERacePhase::Finished)
	{
		const FText Who = KofteUE::Txt(FMouseRace::Info(static_cast<size_t>(FMath::Max(0, R.Winner()))).Name);
		return R.LastPaid > 0 ? FText::Format(INVTEXT("{0} birinci! {1} aldın, herkese peynir"), Who, KofteUE::YenText(R.LastPaid)) : FText::Format(INVTEXT("{0} birinci! Bütün fareler peynirine kavuştu"), Who);
	}
	size_t Lead = 0;
	for (size_t I = 0; I < FMouseRace::Num; ++I)
	{
		if (R.State(I) == EMouseState::Burst) return FText::Format(INVTEXT("{0} atağa kalktı!"), KofteUE::Txt(FMouseRace::Info(I).Name));
		if (R.Place(I) == 1) Lead = I;
	}
	for (size_t I = 0; I < FMouseRace::Num; ++I) if (R.State(I) == EMouseState::Trip) return FText::Format(INVTEXT("{0} durdu, bir şey kokluyor"), KofteUE::Txt(FMouseRace::Info(I).Name));
	return FText::Format(INVTEXT("{0} önde"), KofteUE::Txt(FMouseRace::Info(Lead).Name));
}

TSharedRef<SWidget> SKofteCasino::Header()
{
	const TSharedRef<SHorizontalBox> Tabs = SNew(SHorizontalBox);
	static const TCHAR* const Names[2] = {TEXT("Rulet"), TEXT("Fare yarışı")};
	for (int32 I = 0; I < 2; ++I)
	{
		Ui::FButton B = CasinoButton(NAME_None, FText::FromString(Names[I]), Api.Context);
		B.Padding = FMargin(26, 16);
		B.Kind = EKofteBox::Ghost;
		B.bActive = TAttribute<bool>::CreateLambda([this, I]() { return Page == I; });
		Tabs->AddSlot().AutoWidth()[Ui::Button(B, [this, I]() { Page = I; Say(EBetResult::Ok); })];
	}
	Ui::FButton Close = CasinoButton("kapat", FText(), Api.Context);
	Close.Padding = FMargin(17);
	return SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Ui::Card(Tabs, FMargin(4), 28)]
		+ SHorizontalBox::Slot().FillWidth(1).HAlign(HAlign_Center).VAlign(VAlign_Center)[Ui::Text(INVTEXT("Yalnızca oyun parası"), 14, 0, EKofteInk::Dim)]
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 24, 0)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[Ui::Text(TAttribute<FText>::CreateLambda([this]()
			{
				const FLeisure* L = Now();
				return FText::Format(INVTEXT("Bugün kalan bahis {0}"), KofteUE::YenText(L ? L->Limit.Left(Api.Day ? Api.Day() : 0) : 0));
			}), 14, 0, EKofteInk::Dim)]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 6, 0, 0)
			[
				SNew(SKofteBar).Width(230).Height(8)
				.Value_Lambda([this]() { const FLeisure* L = Now(); return L ? static_cast<float>(L->Limit.Left(Api.Day ? Api.Day() : 0)) / static_cast<float>(FDailyLimit::Max) : 0.0f; })
				.Color_Lambda([this]() { const FLeisure* L = Now(); return L && L->Limit.Left(Api.Day ? Api.Day() : 0) * 4 > FDailyLimit::Max ? Ui::Colors().Good : Ui::Colors().Warn; })
			]
		]
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 8, 0)[Ui::Picture(FName("cuzdan"), 24, EKofteInk::Accent)]
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 20, 0)[Ui::Text(TAttribute<FText>::CreateLambda([this]() { return KofteUE::YenText(Api.Cash ? Api.Cash() : 0); }), 22, 2)]
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Ui::Button(Close, [this]() { if (Api.Close) Api.Close(); })];
}

TSharedRef<SWidget> SKofteCasino::ChipRow()
{
	const TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox);
	for (int32 I = 0; I < static_cast<int32>(UE_ARRAY_COUNT(CasinoChips)); ++I)
	{
		Ui::FButton B = CasinoButton(NAME_None, KofteUE::Num(static_cast<double>(CasinoChips[I])), Api.Context);
		B.Radius = 29;
		B.bActive = TAttribute<bool>::CreateLambda([this, I]() { return ChipIndex == I; });
		B.bEnabled = TAttribute<bool>::CreateLambda([this, I]() { return Free() >= CasinoChips[I]; });
		Row->AddSlot().AutoWidth().Padding(0, 0, 8, 0)[SNew(SBox).MinDesiredWidth(82)[Ui::Button(B, [this, I]() { ChipIndex = I; })]];
	}
	return Row;
}

TSharedRef<SWidget> SKofteCasino::Footer(TAttribute<FText> Line)
{
	// Uyarı varken onu, yoksa oyunun durumunu yazar; yeri hep ayrılıdır, düzen oynamaz
	return SNew(SBox).HeightOverride(34).VAlign(VAlign_Center)
	[
		SNew(SOverlay)
		+ SOverlay::Slot()[SNew(SBox).Visibility_Lambda([this]() { return Note.IsEmpty() ? EVisibility::HitTestInvisible : EVisibility::Hidden; })[Ui::Text(Line, 19, 1)]]
		+ SOverlay::Slot()[SNew(SBox).Visibility_Lambda([this]() { return Note.IsEmpty() ? EVisibility::Hidden : EVisibility::HitTestInvisible; })[Ui::Text(TAttribute<FText>::CreateLambda([this]() { return Note; }), 19, 1, EKofteInk::Warn)]]
	];
}

TSharedRef<SWidget> SKofteCasino::RouletteTab()
{
	const TFunction<const FLeisure*()> State = [this]() { return Now(); };
	const TAttribute<bool> bHasChips = TAttribute<bool>::CreateLambda([this]() { return CanBetRoulette() && !Now()->Roulette.Chips.empty(); });
	Ui::FButton Undo = CasinoButton("geri", INVTEXT("Geri al"), Api.Context), Clear = CasinoButton("cop", INVTEXT("Temizle"), Api.Context), Again = CasinoButton("arti", INVTEXT("Aynısını koy"), Api.Context), Go = CasinoButton("oynat", INVTEXT("Çevir"), Api.Context, EKofteBox::Accent);
	Undo.bEnabled = Clear.bEnabled = Go.bEnabled = bHasChips;
	Again.bEnabled = TAttribute<bool>::CreateLambda([this]() { return CanBetRoulette() && Now()->Roulette.Chips.empty() && !Now()->Roulette.LastChips.empty(); });
	return SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 26, 0)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[SNew(SBox).WidthOverride(400).HeightOverride(400)[SNew(SCasinoWheel).State(State)]]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 22, 0, 8)[Ui::Text(INVTEXT("Son sayılar"), 14, 0, EKofteInk::Dim)]
			+ SVerticalBox::Slot().AutoHeight()[SNew(SBox).WidthOverride(400).HeightOverride(40)[SNew(SCasinoHistory).State(State)]]
		]
		+ SHorizontalBox::Slot().FillWidth(1)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[Footer(TAttribute<FText>::CreateLambda([this]() { return RouletteLine(); }))]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 14, 0, 18)
			[
				SNew(SBox).HeightOverride(340)
				[
					SNew(SCasinoTable).State(State).OnSpot([this](ERouletteBet K, int32 Pick) { Ui::Click(Api.Context.Get()); if (Api.BetRoulette) Say(Api.BetRoulette(K, Pick, Chip())); })
				]
			]
			+ SVerticalBox::Slot().AutoHeight()
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[ChipRow()]
				+ SHorizontalBox::Slot().FillWidth(1).HAlign(HAlign_Right).VAlign(VAlign_Center)[Ui::Button(Go, [this]() { Ask(Api.Spin); })]
			]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 12, 0, 0)
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth()[Ui::Button(Undo, [this]() { Ask(Api.Undo); })]
				+ SHorizontalBox::Slot().AutoWidth().Padding(8, 0)[Ui::Button(Clear, [this]() { Ask(Api.Clear); })]
				+ SHorizontalBox::Slot().AutoWidth()[Ui::Button(Again, [this]() { Ask(Api.Repeat); })]
			]
		];
}

TSharedRef<SWidget> SKofteCasino::MouseCard(int32 I)
{
	const size_t K = static_cast<size_t>(I);
	const FMouseInfo& M = FMouseRace::Info(K);
	static const TCHAR* const Forms[5] = {TEXT("Çok yorgun"), TEXT("Biraz yorgun"), TEXT("Formu normal"), TEXT("Formda"), TEXT("Çok formda")};
	const TSharedRef<SWidget> Inside = SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)[Ui::Text(KofteUE::Txt(M.Name), 19, 1)]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Ui::Text(TAttribute<FText>::CreateLambda([this, K]() { const FLeisure* L = Now(); return L ? KofteUE::Dec(L->Race.OddsX100[K] / 100.0, 2) : FText(); }), 21, 2, EKofteInk::Accent)]
		]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 4, 0, 0)[SNew(SBox).HeightOverride(46)[Ui::Text(KofteUE::Txt(M.TraitTr), 13, 0, EKofteInk::Dim, 218)]]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 5, 0, 0)[Ui::Text(TAttribute<FText>::CreateLambda([this, K]() { const FLeisure* L = Now(); return FText::FromString(Forms[L ? FMath::Clamp(L->Race.Form[K] + 2, 0, 4) : 2]); }), 14, 1)]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 5, 0, 0)[Ui::Text(TAttribute<FText>::CreateLambda([this, K]()
		{
			const FLeisure* L = Now();
			const FYen Bet = L ? L->Race.Bets[K] : 0;
			return Bet > 0 ? FText::Format(INVTEXT("{0}, kazanırsa {1}"), KofteUE::YenText(Bet), KofteUE::YenText(L->Race.Payout(K, Bet))) : INVTEXT("Bahis yok");
		}), 14, 0, EKofteInk::Text)];
	return SNew(SBox).WidthOverride(256)
	[
		CasinoTap(Inside, TAttribute<bool>::CreateLambda([this, K]() { const FLeisure* L = Now(); return L && L->Race.Bets[K] > 0; }), TAttribute<bool>::CreateLambda([this]() { return CanBetRace(); }), Api.Context,
			[this, I]() { if (Api.BetRace) Say(Api.BetRace(I, Chip())); })
	];
}

TSharedRef<SWidget> SKofteCasino::RaceTab()
{
	const TFunction<const FLeisure*()> State = [this]() { return Now(); };
	const TSharedRef<SHorizontalBox> Cards = SNew(SHorizontalBox);
	for (int32 I = 0; I < static_cast<int32>(FMouseRace::Num); ++I) Cards->AddSlot().FillWidth(1).HAlign(HAlign_Center)[MouseCard(I)];
	Ui::FButton Clear = CasinoButton("cop", INVTEXT("Bahsi geri al"), Api.Context), Go = CasinoButton("oynat", FText(), Api.Context, EKofteBox::Accent);
	Clear.bEnabled = TAttribute<bool>::CreateLambda([this]() { return CanBetRace() && Now()->Race.OnTable() > 0; });
	Go.bEnabled = TAttribute<bool>::CreateLambda([this]() { const FLeisure* L = Now(); return L && L->Race.Phase != ERacePhase::Running; });
	Go.Label = TAttribute<FText>::CreateLambda([this]()
	{
		const FLeisure* L = Now();
		if (!L || L->Race.Phase == ERacePhase::Running) return INVTEXT("Koşuyorlar");
		return L->Race.Phase == ERacePhase::Finished ? INVTEXT("Sıradaki yarış") : INVTEXT("Yarışı başlat");
	});
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()[Footer(TAttribute<FText>::CreateLambda([this]() { return RaceLine(); }))]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 12, 0, 16)[SNew(SBox).HeightOverride(300)[SNew(SCasinoTrack).State(State)]]
		+ SVerticalBox::Slot().AutoHeight()[Cards]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 16, 0, 0)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[ChipRow()]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(12, 0, 0, 0)[Ui::Button(Clear, [this]() { Ask(Api.ClearRace); })]
			+ SHorizontalBox::Slot().FillWidth(1).HAlign(HAlign_Right).VAlign(VAlign_Center)[Ui::Button(Go, [this]()
			{
				const FLeisure* L = Now();
				if (L) Ask(L->Race.Phase == ERacePhase::Finished ? Api.NextRace : Api.StartRace);
			})]
		];
}

void SKofteCasino::Construct(const FArguments& A)
{
	Api = A._Api;
	// Sabit tasarım boyu; dar ekranda (tablet, küçük tarayıcı penceresi) bütünüyle küçülür, hiçbir şey taşmaz
	ChildSlot.HAlign(HAlign_Fill).VAlign(VAlign_Fill).Padding(16)
	[
		SNew(SScaleBox).Stretch(EStretch::ScaleToFit).StretchDirection(EStretchDirection::DownOnly).HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(SBox).WidthOverride(1400).HeightOverride(760)
			[
				Ui::Panel(SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 18)[Header()]
					+ SVerticalBox::Slot().FillHeight(1)
					[
						SNew(SWidgetSwitcher).WidgetIndex_Lambda([this]() { return Page; })
						+ SWidgetSwitcher::Slot()[RouletteTab()]
						+ SWidgetSwitcher::Slot()[RaceTab()]
					], FMargin(30, 22, 30, 24), 34)
			]
		]
	];
}
