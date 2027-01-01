#include "UI/SKofteMap.h"
#include "Core/KofteGameSubsystem.h"
#include "Kofte/Districts.h"
#include "Kofte/Places.h"
#include "Player/KofteCharacter.h"
#include "Player/KofteController.h"
#include "UI/KofteStyle.h"
#include "World/KofteInterior.h"
#include "World/KofteVehicles.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/DrawElements.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"

using namespace Kofte;
namespace Ui = KofteUI;

// Tools/UI/harita_uret.py ile aynı alan (metre)
static constexpr float MapX0 = -104.0f, MapY1 = 62.0f, MapW = 341.0f, MapH = 213.0f;
static constexpr float MiniSpan = 42.0f, MiniSpanDriving = 75.0f; // küçük haritanın yarıçapı (m)

namespace
{
struct FPainter
{
	FSlateWindowElementList& Out;
	const FGeometry& G;

	// Köşeleri verilen dışbükey alanı resmin bir parçasıyla ya da düz renkle doldurur
	void Fill(int32 Layer, const FSlateBrush* Brush, TConstArrayView<FVector2f> P, TFunctionRef<FVector2f(FVector2f)> Uv, const FLinearColor& Tint) const
	{
		const FSlateResourceHandle Handle = FSlateApplication::Get().GetRenderer()->GetResourceHandle(*Brush);
		const FSlateShaderResourceProxy* Proxy = Handle.GetResourceProxy();
		if (!Proxy || P.Num() < 3) return;
		TArray<FSlateVertex> V;
		TArray<SlateIndex> I;
		const FColor C = Tint.ToFColor(true);
		for (const FVector2f& Q : P) V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(G.GetAccumulatedRenderTransform(), Q, Proxy->StartUV + Uv(Q) * Proxy->SizeUV, C));
		for (int32 K = 2; K < P.Num(); ++K) I.Append({static_cast<SlateIndex>(0), static_cast<SlateIndex>(K - 1), static_cast<SlateIndex>(K)});
		FSlateDrawElement::MakeCustomVerts(Out, Layer, Handle, V, I, nullptr, 0, 0);
	}
	void Shape(int32 Layer, TConstArrayView<FVector2f> P, const FLinearColor& Tint) const { Fill(Layer, FCoreStyle::Get().GetBrush("WhiteBrush"), P, [](FVector2f) { return FVector2f(0.5f, 0.5f); }, Tint); }
	static TArray<FVector2f> Circle(FVector2f C, float R, int32 N) { TArray<FVector2f> P; for (int32 K = 0; K < N; ++K) P.Add(C + FVector2f(FMath::Cos(UE_TWO_PI * K / N), FMath::Sin(UE_TWO_PI * K / N)) * R); return P; }
	void Disc(int32 Layer, FVector2f C, float R, const FLinearColor& Tint) const { Shape(Layer, Circle(C, R, R > 30.0f ? 48 : 18), Tint); }
	void Icon(int32 Layer, FName Name, FVector2f C, float Size, const FLinearColor& Tint) const { FSlateDrawElement::MakeBox(Out, Layer, G.ToPaintGeometry(FVector2f(Size, Size), FSlateLayoutTransform(C - FVector2f(Size, Size) * 0.5f)), Ui::Icon(Name), ESlateDrawEffect::None, Tint); }
	// Oyuncu oku; Turn: yukarıdan saat yönünde radyan
	void Arrow(int32 Layer, FVector2f C, float Turn, float Size, const FLinearColor& Tint) const
	{
		const float S = FMath::Sin(Turn), K = FMath::Cos(Turn);
		auto At = [&](float X, float Y) { return C + FVector2f(X * K - Y * S, X * S + Y * K) * Size; };
		Shape(Layer, {At(0, -1.35f), At(1.05f, 1.05f), At(0, 0.52f)}, FLinearColor::White);
		Shape(Layer, {At(0, -1.35f), At(0, 0.52f), At(-1.05f, 1.05f)}, FLinearColor::White);
		Shape(Layer + 1, {At(0, -1.02f), At(0.74f, 0.74f), At(0, 0.34f)}, Tint);
		Shape(Layer + 1, {At(0, -1.02f), At(0, 0.34f), At(-0.74f, 0.74f)}, Tint);
	}
	void Word(int32 Layer, const FString& T, FVector2f At, const FSlateFontInfo& F, const FLinearColor& Tint) const { FSlateDrawElement::MakeText(Out, Layer, G.ToPaintGeometry(FVector2f(400, 40), FSlateLayoutTransform(At)), T, F, ESlateDrawEffect::None, Tint); }
};
const FGameSim* Sim(const AKofteController* PC) { const UKofteGameSubsystem* G = PC ? PC->Game() : nullptr; return G && G->HasGame() ? &G->Sim() : nullptr; }
} // namespace

void SKofteMap::Construct(const FArguments& A, AKofteController* InPC)
{
	PC = InPC;
	bFull = A._bFull;
	SetClipping(bFull ? EWidgetClipping::ClipToBoundsAlways : EWidgetClipping::Inherit);
}

bool SKofteMap::Where(const AKofteController* PC, FVec2& At, float& Yaw)
{
	const AKofteCharacter* Hero = PC ? PC->Hero() : nullptr;
	if (!Hero) return false;
	FVector P = Hero->GetActorLocation();
	Yaw = -FMath::DegreesToRadians(static_cast<float>(Hero->GetActorRotation().Yaw));
	if (const AKofteInterior* In = AKofteInterior::Get(PC); In && In->Inside()) // oda haritanın dışında kurulur
	{
		float Turn = 0.0f;
		if (In->IsHome() ? AKofteInterior::HomeDoor(P, Turn) : AKofteInterior::Door(In->Store(), P, Turn)) Yaw = -FMath::DegreesToRadians(Turn);
	}
	At = KofteUE::FromUE(P);
	return true;
}

FText SKofteMap::Caption(const AKofteController* PC)
{
	FVec2 At;
	float Yaw;
	if (!Where(PC, At, Yaw)) return FText();
	if (PC->Target.IsSet()) return FText::Format(INVTEXT("Hedef {0} m"), KofteUE::Num(FMath::RoundToInt((PC->Target.GetValue() - At).Len())));
	static int32 Last = 0;
	if (const int32 D = FCityMap::Get().At(At); D >= 0) Last = D; // eşikte ad kaybolmasın
	return KofteUE::Txt(FCityMap::Get().Districts()[static_cast<size_t>(Last)].NameTr);
}

FVector2f SKofteMap::ToScreen(FVec2 P) const
{
	const FVec2 D = P - Mid;
	const float C = FMath::Cos(Look), S = FMath::Sin(Look); // ileri (C,S), sağ (S,-C)
	return FVector2f(D.X * S - D.Y * C, -(D.X * C + D.Y * S)) * Now;
}

FVec2 SKofteMap::ToWorld(FVector2f Px) const
{
	const float C = FMath::Cos(Look), S = FMath::Sin(Look), R = Px.X / Now, F = -Px.Y / Now;
	return Mid + FVec2(C * F + S * R, S * F - C * R);
}

void SKofteMap::Clamp(FVector2f Size)
{
	Scale_ = FMath::Clamp(Scale_, FMath::Max(Size.X / MapW, Size.Y / MapH), 14.0f);
	const float HX = Size.X * 0.5f / Scale_, HY = Size.Y * 0.5f / Scale_;
	Mid.X = FMath::Clamp(Mid.X, MapX0 + HX, FMath::Max(MapX0 + HX, MapX0 + MapW - HX));
	Mid.Y = FMath::Clamp(Mid.Y, FMath::Min(MapY1 - HY, MapY1 - MapH + HY), MapY1 - HY);
}

void SKofteMap::Zoom(float By, FVector2f About)
{
	const FVector2f Size = FVector2f(GetCachedGeometry().GetLocalSize());
	Now = Scale_;
	const FVec2 Keep = ToWorld(About);
	Scale_ *= By;
	Clamp(Size);
	Now = Scale_;
	const FVec2 Drift = ToWorld(About);
	Mid = Mid + Keep - Drift;
	Clamp(Size);
}

void SKofteMap::Center()
{
	float Yaw;
	Scale_ = 5.0f;
	if (Where(PC.Get(), Mid, Yaw)) Clamp(FVector2f(1180, 737));
}

int32 SKofteMap::OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const
{
	const FGameSim* S = Sim(PC.Get());
	FVec2 Me;
	float Yaw;
	if (!S || !Where(PC.Get(), Me, Yaw)) return Layer;
	const FKoftePalette& Ink = Ui::Colors();
	const FPainter Pen{Out, G};
	const FVector2f Size = FVector2f(G.GetLocalSize()), C = Size * 0.5f;
	const float R = FMath::Min(Size.X, Size.Y) * 0.5f - 5.0f;
	if (bFull) { Look = UE_HALF_PI; Now = Scale_; }
	else
	{
		const AKofteVehicles* Garage = AKofteVehicles::Get(PC.Get());
		Mid = Me;
		Look = -FMath::DegreesToRadians(static_cast<float>(PC->GetControlRotation().Yaw));
		Now = R / (Garage && Garage->IsDriving() ? MiniSpanDriving : MiniSpan);
	}
	auto Uv = [&](FVector2f P) { const FVec2 W = ToWorld(P - C); return FVector2f((W.X - MapX0) / MapW, (MapY1 - W.Y) / MapH); };
	// gece harita da kararır: karanlık sokakta göz almasın
	const float Dim = S->Clock.LampsOn() ? 0.55f : 0.92f;
	const FLinearColor Paper(Dim, Dim, FMath::Min(1.0f, Dim * 1.12f));
	if (bFull) Pen.Fill(Layer, Ui::Painting("Harita"), {FVector2f(0, 0), FVector2f(Size.X, 0), Size, FVector2f(0, Size.Y)}, Uv, Paper);
	else
	{
		Pen.Disc(Layer, C, R + 5.0f, Ink.Panel.CopyWithNewOpacity(0.95f));
		Pen.Disc(Layer + 1, C, R + 2.5f, Ink.Accent);
		Pen.Fill(Layer + 2, Ui::Painting("Harita"), FPainter::Circle(C, R, 48), Uv, Paper);
	}
	Layer += 3;

	// Küçük haritada uzaktaki işaret kenara yapışır
	auto Put = [&](FVec2 W, float Edge, bool bPin, FVector2f& At)
	{
		At = ToScreen(W);
		if (bFull) { const bool bIn = FMath::Abs(At.X) < C.X - Edge && FMath::Abs(At.Y) < C.Y - Edge; At += C; return bIn; }
		const bool bIn = At.Size() < R - Edge;
		if (!bIn && bPin) At *= (R - Edge) / FMath::Max(1.0f, At.Size());
		At += C;
		return bIn || bPin;
	};
	int32 Shown = 0;
	const float Badge = bFull ? 13.0f : 10.0f;
	TArray<FSlateRect> Taken;
	const std::vector<FPlace> Places = MapPlaces(*S);
	for (const bool bMajor : {true, false}) for (const FPlace& P : Places)
	{
		FVector2f At;
		if (P.bMajor != bMajor || !Put(P.At, Badge * 0.6f, false, At)) continue;
		if (!bMajor && bFull && Now < 4.0f) { Pen.Disc(Layer, At, 5.0f, FLinearColor::White); Pen.Disc(Layer + 1, At, 3.6f, Ink.Accent); ++Shown; continue; }
		++Shown;
		Pen.Disc(Layer, At, Badge, FLinearColor::White);
		Pen.Disc(Layer + 1, At, Badge - 1.5f, bMajor ? Ink.Accent : FLinearColor(0.10f, 0.13f, 0.20f));
		Pen.Icon(Layer + 2, FName(P.Icon), At, Badge * 1.25f, bMajor ? Ink.OnAccent : FLinearColor::White);
		if (!bFull) continue;
		FSlateFontInfo F = Ui::Font(bMajor ? 13.0f : 11.0f, 1);
		F.OutlineSettings = FFontOutlineSettings(2, FLinearColor(0.02f, 0.02f, 0.04f, 0.85f));
		const FString Name = KofteUE::Str(P.NameTr);
		const FVector2f W = FVector2f(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Name, F));
		for (const FVector2f& Try : {FVector2f(Badge + 4.0f, -W.Y * 0.5f), FVector2f(-Badge - 4.0f - W.X, -W.Y * 0.5f), FVector2f(-W.X * 0.5f, Badge + 1.0f)}) // ad sağa, sığmazsa sola, sonra alta
		{
			const FVector2f A = At + Try;
			const FSlateRect Box(A.X, A.Y, A.X + W.X, A.Y + W.Y);
			if (A.X < 4.0f || A.X + W.X > Size.X - 4.0f || Taken.ContainsByPredicate([&](const FSlateRect& T) { return FSlateRect::DoRectanglesIntersect(T, Box); })) continue;
			Taken.Add(Box);
			Pen.Word(Layer + 2, Name, A, F, FLinearColor::White);
			break;
		}
	}
	Layer += 3;
	for (const FMapGoal& Goal : MapGoals(*S, Me))
	{
		FVector2f At;
		Put(Goal.At, Badge, true, At);
		Pen.Disc(Layer, At, Badge + 1.0f, FLinearColor::White);
		Pen.Disc(Layer + 1, At, Badge - 0.5f, Goal.bFavor ? Ink.Bad : Ink.Warn);
		Pen.Icon(Layer + 2, Goal.bFavor ? FName("kalp_dolu") : FName("kupa"), At, Badge * 1.25f, FLinearColor::White);
	}
	if (PC->Target.IsSet())
	{
		FVector2f At;
		Put(PC->Target.GetValue(), Badge, true, At);
		const float Beat = 1.0f + 0.12f * FMath::Sin(static_cast<float>(FSlateApplication::Get().GetCurrentTime()) * 4.0f);
		Pen.Disc(Layer, At, (Badge + 2.0f) * Beat, FLinearColor::White);
		Pen.Disc(Layer + 1, At, (Badge + 0.5f) * Beat, Ink.Good);
		Pen.Icon(Layer + 2, "konum", At, Badge * 1.35f, FLinearColor::White);
	}
	Layer += 3;
	FVector2f At;
	Put(Me, 0.0f, false, At);
	Pen.Arrow(Layer, At, Look - Yaw, bFull ? 13.0f : 10.0f, Ink.Accent);
	Layer += 2;
	if (!bFull) // kuzey
	{
		const FVector2f N = C + FVector2f(-FMath::Cos(Look), -FMath::Sin(Look)) * R;
		Pen.Disc(Layer, N, 10.0f, Ink.Panel.CopyWithNewOpacity(1.0f));
		Pen.Word(Layer + 1, TEXT("K"), N + FVector2f(-4.5f, -9.0f), Ui::Font(10.5f, 2), Ink.Text);
		Layer += 2;
	}
	Drawn = Shown;
	return Layer;
}

FReply SKofteMap::OnMouseButtonDown(const FGeometry& G, const FPointerEvent& E)
{
	if (!PC.IsValid()) return FReply::Unhandled();
	if (!bFull) { PC->OpenMap(); return FReply::Handled(); }
	bPress = true;
	bMoved = false;
	From = FVector2f(G.AbsoluteToLocal(E.GetScreenSpacePosition()));
	return FReply::Handled().CaptureMouse(SharedThis(this));
}

FReply SKofteMap::OnMouseMove(const FGeometry& G, const FPointerEvent& E)
{
	if (!bFull || !bPress) return FReply::Unhandled();
	const FVector2f At = FVector2f(G.AbsoluteToLocal(E.GetScreenSpacePosition())), D = At - From;
	if (!bMoved && D.Size() < 9.0f) return FReply::Handled(); // parmağın titremesi kaydırma sayılmaz
	bMoved = true;
	From = At;
	Mid = Mid + FVec2(-D.X / Scale_, D.Y / Scale_);
	Clamp(FVector2f(G.GetLocalSize()));
	return FReply::Handled();
}

FReply SKofteMap::OnMouseButtonUp(const FGeometry& G, const FPointerEvent& E)
{
	if (!bFull || !bPress) return FReply::Unhandled();
	bPress = false;
	if (!bMoved && PC.IsValid()) // dokunulan yere hedef; hedefin üstüne dokununca kalkar
	{
		const FVec2 W = ToWorld(FVector2f(G.AbsoluteToLocal(E.GetScreenSpacePosition())) - FVector2f(G.GetLocalSize()) * 0.5f);
		if (PC->Target.IsSet() && (PC->Target.GetValue() - W).Len() * Scale_ < 22.0f) PC->Target.Reset();
		else PC->Target = W;
		Ui::Click(PC.Get());
	}
	return FReply::Handled().ReleaseMouseCapture();
}

FReply SKofteMap::OnMouseWheel(const FGeometry& G, const FPointerEvent& E)
{
	if (!bFull) return FReply::Unhandled();
	Zoom(E.GetWheelDelta() > 0.0f ? 1.25f : 0.8f, FVector2f(G.AbsoluteToLocal(E.GetScreenSpacePosition())) - FVector2f(G.GetLocalSize()) * 0.5f);
	return FReply::Handled();
}
