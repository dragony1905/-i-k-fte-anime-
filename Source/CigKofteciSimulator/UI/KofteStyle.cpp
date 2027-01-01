#include "UI/KofteStyle.h"
#include "Audio/KofteAudio.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Core/KofteUserSettings.h"
#include "Engine/Texture2D.h"
#include "Fonts/CompositeFont.h"
#include "HAL/FileManager.h"
#include "ImageCore.h"
#include "ImageUtils.h"
#include "Misc/Paths.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "Styling/SlateTypes.h"
#include "TextureResource.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBackgroundBlur.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
FLinearColor Hex(uint32 Rgb, float A = 1.0f)
{
	FLinearColor C(FColor((Rgb >> 16) & 255, (Rgb >> 8) & 255, Rgb & 255));
	C.A = A;
	return C;
}

FKoftePalette Make(const TCHAR* Name, FLinearColor Panel, FLinearColor Line, FLinearColor Field, uint32 Text, uint32 Dim, uint32 Accent, uint32 OnAccent, bool bBlur)
{
	FKoftePalette P;
	P.Name = Name;
	P.Panel = Panel; P.Line = Line; P.Field = Field;
	P.Text = Hex(Text); P.Dim = Hex(Dim); P.Accent = Hex(Accent); P.OnAccent = Hex(OnAccent);
	const bool bDark = P.Text.GetLuminance() > 0.4f;
	P.Good = Hex(bDark ? 0x8FD46B : 0x3C8B2F);
	P.Warn = Hex(bDark ? 0xFFC45C : 0xB87510);
	P.Bad = Hex(bDark ? 0xFF7A66 : 0xC03424);
	P.bBlur = bBlur;
	return P;
}
} // namespace

const FKoftePalette& KofteUI::Palette(int32 Theme)
{
	static const FKoftePalette All[] = {
		Make(TEXT("Akşam"), Hex(0x2A161A, 0.66f), Hex(0xFFE2C4, 0.20f), Hex(0xFFE9D6, 0.10f), 0xFFF3E4, 0xD9BFAE, 0xF0562C, 0xFFFFFF, true),
		Make(TEXT("Açık cam"), Hex(0xFFFFFF, 0.62f), Hex(0xFFFFFF, 0.75f), Hex(0x3A2420, 0.08f), 0x2B1B18, 0x6E5650, 0xD6402A, 0xFFFFFF, true),
		Make(TEXT("Siyah"), Hex(0x000000, 1.0f), Hex(0xFFFFFF, 0.20f), Hex(0xFFFFFF, 0.10f), 0xFFFFFF, 0xB4B4B4, 0xFF5A36, 0xFFFFFF, false),
		Make(TEXT("Beyaz"), Hex(0xFFFFFF, 1.0f), Hex(0x000000, 0.14f), Hex(0x000000, 0.06f), 0x111111, 0x5C5C5C, 0xCC3520, 0xFFFFFF, false),
		Make(TEXT("Sakura"), Hex(0xFFE6EC, 0.72f), Hex(0xFFFFFF, 0.80f), Hex(0x8A2C4E, 0.09f), 0x4A1F30, 0x85596A, 0xD5457A, 0xFFFFFF, true),
		Make(TEXT("Matcha"), Hex(0x14251A, 0.70f), Hex(0xE3F5C8, 0.20f), Hex(0xE8F6D8, 0.10f), 0xF1F7E6, 0xB9CBA9, 0x9CCB4E, 0x14251A, true)};
	return All[FMath::Clamp(Theme, 0, static_cast<int32>(UE_ARRAY_COUNT(All)) - 1)];
}
const FKoftePalette& KofteUI::Colors() { return Palette(UKofteUserSettings::Get()->Theme); }

FLinearColor KofteUI::Ink(EKofteInk I)
{
	const FKoftePalette& P = Colors();
	switch (I)
	{
	case EKofteInk::Dim: return P.Dim;
	case EKofteInk::Accent: return P.Accent;
	case EKofteInk::OnAccent: return P.OnAccent;
	case EKofteInk::Good: return P.Good;
	case EKofteInk::Warn: return P.Warn;
	case EKofteInk::Bad: return P.Bad;
	default: return P.Text;
	}
}

FSlateFontInfo KofteUI::Font(float Size, int32 Weight)
{
	static TSharedPtr<const FCompositeFont> Fonts[3];
	const int32 W = FMath::Clamp(Weight, 0, 2);
	if (!Fonts[W])
	{
		static const TCHAR* Files[3] = {TEXT("Kofte-Orta.ttf"), TEXT("Kofte-Kalin.ttf"), TEXT("Kofte-Baslik.ttf")};
		const FString Path = FPaths::ProjectContentDir() / TEXT("UI/Fonts") / Files[W];
		if (!FPaths::FileExists(Path)) return FCoreStyle::GetDefaultFontStyle(W ? "Bold" : "Regular", Size);
		Fonts[W] = MakeShared<FStandaloneCompositeFont>(NAME_None, Path, EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
	}
	return FSlateFontInfo(Fonts[W], Size);
}

const FSlateBrush* KofteUI::Box(EKofteBox Kind, float Radius)
{
	static TMap<uint32, TSharedPtr<FSlateRoundedBoxBrush>> Cache;
	const int32 Theme = UKofteUserSettings::Get()->Theme;
	const uint32 Key = static_cast<uint32>(Theme) * 100000u + static_cast<uint32>(Kind) * 1000u + static_cast<uint32>(Radius);
	if (const TSharedPtr<FSlateRoundedBoxBrush>* Hit = Cache.Find(Key)) return Hit->Get();
	const FKoftePalette& P = Colors();
	FLinearColor Fill = P.Panel, Line = P.Line;
	float Width = 1.2f;
	switch (Kind)
	{
	case EKofteBox::Field: Fill = P.Field; Line = FLinearColor(P.Line.R, P.Line.G, P.Line.B, P.Line.A * 0.45f); Width = 1.0f; break;
	case EKofteBox::Accent: Fill = P.Accent; Line = FLinearColor(1, 1, 1, 0.28f); break;
	case EKofteBox::Ghost: Fill = FLinearColor(0, 0, 0, 0); Line = FLinearColor(0, 0, 0, 0); Width = 0.0f; break;
	case EKofteBox::Good: Fill = P.Good; Fill.A = 0.28f; Line = P.Good; break;
	case EKofteBox::Bad: Fill = P.Bad; Fill.A = 0.28f; Line = P.Bad; break;
	default: break;
	}
	const TSharedPtr<FSlateRoundedBoxBrush> B = MakeShared<FSlateRoundedBoxBrush>(Fill, Radius, Line, Width);
	Cache.Add(Key, B);
	return B.Get();
}

// Simge dokusu, küçültülmüş katmanlarıyla birlikte: 96 piksellik çizim 10-20 piksele inince ince çizgileri (artı, eksi) kaybolmasın
static UTexture2D* LoadIcon(const FString& Path, bool bInk = true)
{
	FImage Full;
	if (!FImageUtils::LoadImage(*Path, Full)) return nullptr;
	Full.ChangeFormat(ERawImageFormat::BGRA8, EGammaSpace::sRGB);
	if (bInk) for (FColor& C : Full.AsBGRA8()) C.R = C.G = C.B = 255; // simgeler tek renk: saydam yerin siyahı küçültürken çizgiye karışmasın
	UTexture2D* T = UTexture2D::CreateTransient(Full.SizeX, Full.SizeY, PF_B8G8R8A8);
	if (!T) return nullptr;
	T->AddToRoot(); // oyun boyunca kalır
	T->Filter = TF_Trilinear;
	T->LODGroup = TEXTUREGROUP_UI;
	T->NeverStream = true;
	T->AddressX = T->AddressY = TA_Clamp;
	T->SRGB = true;
	auto Fill = [](FTexture2DMipMap& M, const FImage& I)
	{
		M.BulkData.Lock(LOCK_READ_WRITE);
		FMemory::Memcpy(M.BulkData.Realloc(I.RawData.Num()), I.RawData.GetData(), I.RawData.Num());
		M.BulkData.Unlock();
	};
	TIndirectArray<FTexture2DMipMap>& Mips = T->GetPlatformData()->Mips;
	Fill(Mips[0], Full);
	for (int32 K = 1; (Full.SizeX >> K) >= 6; ++K)
	{
		FImage Small;
		Small.Init(Full.SizeX >> K, Full.SizeY >> K, ERawImageFormat::BGRA8, EGammaSpace::sRGB);
		FImageCore::ResizeImage(Full, Small);
		if (bInk) for (FColor& C : Small.AsBGRA8()) C = FColor(255, 255, 255, static_cast<uint8>(FMath::Min(255, FMath::RoundToInt(static_cast<float>(C.A) * (1.0f + 0.16f * static_cast<float>(K)))))); // küçülen çizgi solmasın
		Mips.Add(new FTexture2DMipMap(static_cast<uint32>(Small.SizeX), static_cast<uint32>(Small.SizeY), 1));
		Fill(Mips.Last(), Small);
	}
	T->UpdateResource();
	return T;
}

const FSlateBrush* KofteUI::Painting(FName Name)
{
	static TMap<FName, TSharedPtr<FSlateBrush>> Cache;
	TSharedPtr<FSlateBrush>& B = Cache.FindOrAdd(Name);
	if (!B.IsValid())
	{
		B = MakeShared<FSlateBrush>();
		if (UTexture2D* T = LoadIcon(FPaths::ProjectContentDir() / TEXT("UI") / Name.ToString() + TEXT(".png"), false)) B->SetResourceObject(T);
		B->DrawAs = ESlateBrushDrawType::Image;
	}
	return B.Get();
}

const FSlateBrush* KofteUI::Icon(FName Name)
{
	static TMap<FName, TSharedPtr<FSlateBrush>> Cache;
	if (const TSharedPtr<FSlateBrush>* Hit = Cache.Find(Name)) return Hit->IsValid() ? Hit->Get() : FCoreStyle::Get().GetBrush("NoBrush");
	const FString Path = FPaths::ProjectContentDir() / TEXT("UI/Icons") / Name.ToString() + TEXT(".png");
	TSharedPtr<FSlateBrush> B;
	if (UTexture2D* T = !Name.IsNone() && FPaths::FileExists(Path) ? LoadIcon(Path) : nullptr)
	{
		B = MakeShared<FSlateBrush>();
		B->SetResourceObject(T);
		B->ImageSize = FVector2D(96, 96);
		B->DrawAs = ESlateBrushDrawType::Image;
	}
	Cache.Add(Name, B);
	return B.IsValid() ? B.Get() : FCoreStyle::Get().GetBrush("NoBrush");
}

TSharedRef<STextBlock> KofteUI::Text(TAttribute<FText> T, float Size, int32 Weight, EKofteInk I, float Wrap)
{
	return SNew(STextBlock).Text(T).Font(Font(Size, Weight)).ColorAndOpacity_Lambda([I]() { return FSlateColor(Ink(I)); }).WrapTextAt(Wrap).LineHeightPercentage(1.05f);
}

TSharedRef<SWidget> KofteUI::Picture(TAttribute<FName> Name, float Size, EKofteInk I)
{
	return SNew(SBox).WidthOverride(Size).HeightOverride(Size)
	[
		SNew(SImage).Image_Lambda([Name]() { return Icon(Name.Get()); }).ColorAndOpacity_Lambda([I]() { return FSlateColor(Ink(I)); })
	];
}

TSharedRef<SWidget> KofteUI::Panel(TSharedRef<SWidget> Content, FMargin Padding, float Radius)
{
	return SNew(SBackgroundBlur).BlurStrength_Lambda([]() { return Colors().bBlur ? 7.0f : 0.0f; }).CornerRadius(FVector4(Radius, Radius, Radius, Radius)).Padding(FMargin(0))
	[
		SNew(SBorder).BorderImage_Lambda([Radius]() { return Box(EKofteBox::Panel, Radius); }).Padding(Padding)[Content]
	];
}

TSharedRef<SWidget> KofteUI::Card(TSharedRef<SWidget> Content, FMargin Padding, float Radius)
{
	return SNew(SBorder).BorderImage_Lambda([Radius]() { return Box(EKofteBox::Field, Radius); }).Padding(Padding)[Content];
}

void KofteUI::Click(const UObject* Context) { if (UKofteAudio* A = UKofteAudio::Get(Context)) A->Play("S_UIClick"); }

TSharedRef<SWidget> KofteUI::Button(const FButton& B, TFunction<void()> OnClick)
{
	static const FButtonStyle Bare = FButtonStyle().SetNormal(FSlateNoResource()).SetHovered(FSlateNoResource()).SetPressed(FSlateNoResource()).SetDisabled(FSlateNoResource()).SetNormalPadding(0).SetPressedPadding(0);
	TSharedRef<SButton> Btn = SNew(SButton).ButtonStyle(&Bare).ContentPadding(0).IsFocusable(false).IsEnabled(B.bEnabled)
		.ClickMethod(B.bOnPress ? EButtonClickMethod::MouseDown : EButtonClickMethod::DownAndUp).TouchMethod(B.bOnPress ? EButtonTouchMethod::Down : EButtonTouchMethod::DownAndUp)
		.OnClicked_Lambda([OnClick, Ctx = B.Context]() { Click(Ctx.Get()); OnClick(); return FReply::Handled(); })
		.OnPressed_Lambda([Hold = B.OnHold]() { if (Hold) Hold(true); })
		.OnReleased_Lambda([Hold = B.OnHold]() { if (Hold) Hold(false); });
	const TWeakPtr<SButton> Weak = Btn;
	const TAttribute<bool> Active = B.bActive;
	const EKofteBox Kind = B.Kind;
	auto InkOf = [Active, Kind]() { return Active.Get() || Kind == EKofteBox::Accent ? EKofteInk::OnAccent : EKofteInk::Text; };
	auto Tint = [InkOf]() { return FSlateColor(Ink(InkOf())); };
	const float Radius = B.Radius;

	TSharedRef<SWidget> Pic = SNew(SBox).WidthOverride(B.Size * 1.45f).HeightOverride(B.Size * 1.45f)[SNew(SImage).Image_Lambda([N = B.IconName]() { return Icon(N.Get()); }).ColorAndOpacity_Lambda(Tint)];
	TSharedRef<STextBlock> Lbl = SNew(STextBlock).Text(B.Label).Font(Font(B.Size, 1)).ColorAndOpacity_Lambda(Tint).Justification(ETextJustify::Center);
	const bool bIcon = B.IconName.IsBound() || !B.IconName.Get().IsNone(), bLabel = B.Label.IsBound() || !B.Label.Get().IsEmpty();
	TSharedRef<SWidget> Inner = SNullWidget::NullWidget;
	if (B.bColumn)
	{
		Inner = SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[Pic]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, bLabel ? 4 : 0, 0, 0)[Lbl];
	}
	else
	{
		const TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox);
		if (bIcon) Row->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, bLabel ? 9 : 0, 0)[Pic];
		if (bLabel) Row->AddSlot().AutoWidth().VAlign(VAlign_Center)[Lbl];
		Inner = Row;
	}
	Btn->SetContent(
		SNew(SBorder).HAlign(HAlign_Center).VAlign(VAlign_Center).Padding(B.Padding)
		.BorderImage_Lambda([Active, Kind, Radius]() { return Box(Active.Get() ? EKofteBox::Accent : Kind, Radius); })
		.BorderBackgroundColor_Lambda([Weak]()
		{
			const TSharedPtr<SButton> P = Weak.Pin();
			const float V = !P ? 1.0f : P->IsPressed() ? 0.78f : P->IsHovered() ? 1.18f : 1.0f;
			return FSlateColor(FLinearColor(V, V, V, P && !P->IsEnabled() ? 0.45f : 1.0f));
		})
		[Inner]);
	// Basınca hafifçe küçülür
	Btn->SetRenderTransformPivot(FVector2D(0.5, 0.5));
	Btn->SetRenderTransform(TAttribute<TOptional<FSlateRenderTransform>>::CreateLambda([Weak]() -> TOptional<FSlateRenderTransform>
	{
		const TSharedPtr<SButton> P = Weak.Pin();
		return FSlateRenderTransform(P && P->IsPressed() ? 0.955f : 1.0f);
	}));
	return Btn;
}

// ------------------------------------------------------------------ çizilen küçük bileşenler
namespace
{
void DrawRound(FSlateWindowElementList& Out, int32 Layer, const FGeometry& G, const FVector2f& At, const FVector2f& Size, const FLinearColor& C, float Radius)
{
	static TMap<int32, TSharedPtr<FSlateRoundedBoxBrush>> Cache;
	TSharedPtr<FSlateRoundedBoxBrush>& B = Cache.FindOrAdd(FMath::RoundToInt(Radius * 4.0f));
	if (!B) B = MakeShared<FSlateRoundedBoxBrush>(FLinearColor::White, Radius);
	FSlateDrawElement::MakeBox(Out, Layer, G.ToPaintGeometry(Size, FSlateLayoutTransform(At)), B.Get(), ESlateDrawEffect::None, C);
}
} // namespace

void SKofteBar::Construct(const FArguments& A)
{
	Value = A._Value; Color = A._Color; Width = A._Width; Height = A._Height; ZoneMin = A._ZoneMin; ZoneMax = A._ZoneMax; bNeedle = A._bNeedle;
}

int32 SKofteBar::OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const
{
	const FKoftePalette& P = KofteUI::Colors();
	const FVector2f S = G.GetLocalSize();
	const float R = S.Y * 0.5f, V = FMath::Clamp(Value.Get(), 0.0f, 1.0f);
	FLinearColor Back = P.Text;
	Back.A = 0.16f;
	DrawRound(Out, Layer, G, FVector2f::ZeroVector, S, Back, R);
	const float A = ZoneMin.Get(), B = FMath::Min(ZoneMax.Get(), 1.0f);
	if (A >= 0.0f && B > A)
	{
		FLinearColor Z = P.Good;
		Z.A = 0.45f;
		DrawRound(Out, Layer + 1, G, FVector2f(S.X * A, 0), FVector2f(S.X * (B - A), S.Y), Z, FMath::Min(R, 4.0f));
	}
	if (bNeedle) DrawRound(Out, Layer + 2, G, FVector2f((S.X - 5.0f) * V, -3.0f), FVector2f(5.0f, S.Y + 6.0f), Color.Get(), 2.5f);
	else if (V > 0.01f) DrawRound(Out, Layer + 2, G, FVector2f::ZeroVector, FVector2f(FMath::Max(S.Y, S.X * V), S.Y), Color.Get(), R);
	return Layer + 3;
}

int32 SKofteDot::OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const
{
	const FVector2f S = G.GetLocalSize();
	const float D = FMath::Min(S.X, S.Y);
	FLinearColor Faint = KofteUI::Colors().Text;
	Faint.A = 0.18f;
	if (Ring.Get()) // istenen basamak: dışta ince halka, içi oyuk
	{
		FLinearColor Hoop = KofteUI::Colors().Text;
		Hoop.A = 0.92f;
		DrawRound(Out, Layer, G, FVector2f::ZeroVector, FVector2f(D, D), Hoop, D * 0.5f);
		FLinearColor Hole = KofteUI::Colors().Panel;
		Hole.A = 1.0f;
		DrawRound(Out, Layer + 1, G, FVector2f(1.8f, 1.8f), FVector2f(D - 3.6f, D - 3.6f), Hole, D * 0.5f);
	}
	const float In = 3.2f;
	DrawRound(Out, Layer + 2, G, FVector2f(In, In), FVector2f(D - In * 2.0f, D - In * 2.0f), Filled.Get() ? Color.Get() : Faint, D * 0.5f);
	return Layer + 3;
}

void SKofteRing::Draw(FSlateWindowElementList& Out, int32 Layer, const FGeometry& G, const FVector2f& C, float Radius, float V, float Thick)
{
	const FKoftePalette& P = KofteUI::Colors();
	auto Arc = [&](float From, float To, const FLinearColor& Color)
	{
		const int32 N = FMath::Max(3, FMath::CeilToInt((To - From) * 28.0f));
		TArray<FVector2f> Pts;
		for (int32 I = 0; I <= N; ++I)
		{
			const float A = (FMath::Lerp(From, To, static_cast<float>(I) / N) - 0.25f) * UE_TWO_PI;
			Pts.Add(C + FVector2f(FMath::Cos(A), FMath::Sin(A)) * Radius);
		}
		FSlateDrawElement::MakeLines(Out, Layer, G.ToPaintGeometry(), MoveTemp(Pts), ESlateDrawEffect::None, Color, true, Thick);
	};
	FLinearColor Back = P.Text;
	Back.A = 0.2f;
	Arc(0.0f, 1.0f, Back);
	V = FMath::Clamp(V, 0.0f, 1.0f);
	if (V > 0.01f) Arc(0.0f, V, V > 0.55f ? P.Good : V > 0.28f ? P.Warn : P.Bad);
}

int32 SKofteRing::OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const
{
	const FVector2f S = G.GetLocalSize();
	Draw(Out, Layer, G, S * 0.5f, FMath::Min(S.X, S.Y) * 0.5f - 2.0f, Value.Get(), 3.2f);
	return Layer + 1;
}

int32 SKofteSlider::OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const
{
	const FKoftePalette& P = KofteUI::Colors();
	const FVector2f S = G.GetLocalSize();
	const float V = FMath::Clamp(Value.Get(), 0.0f, 1.0f), Y = S.Y * 0.5f, X = 13.0f + (S.X - 26.0f) * V;
	FLinearColor Back = P.Text;
	Back.A = 0.18f;
	DrawRound(Out, Layer, G, FVector2f(0, Y - 3), FVector2f(S.X, 6), Back, 3);
	DrawRound(Out, Layer + 1, G, FVector2f(0, Y - 3), FVector2f(X, 6), P.Accent, 3);
	DrawRound(Out, Layer + 2, G, FVector2f(X - 13, Y - 13), FVector2f(26, 26), FLinearColor(0, 0, 0, 0.18f), 13);
	DrawRound(Out, Layer + 3, G, FVector2f(X - 12, Y - 12), FVector2f(24, 24), FLinearColor::White, 12);
	return Layer + 4;
}
void SKofteSlider::Set(const FGeometry& G, const FPointerEvent& E)
{
	const float X = static_cast<float>(G.AbsoluteToLocal(E.GetScreenSpacePosition()).X);
	if (OnChanged) OnChanged(FMath::Clamp((X - 13.0f) / FMath::Max(1.0f, static_cast<float>(G.GetLocalSize().X) - 26.0f), 0.0f, 1.0f));
}
FReply SKofteSlider::OnMouseButtonDown(const FGeometry& G, const FPointerEvent& E) { Set(G, E); return FReply::Handled().CaptureMouse(SharedThis(this)); }
FReply SKofteSlider::OnMouseMove(const FGeometry& G, const FPointerEvent& E) { if (!HasMouseCapture()) return FReply::Unhandled(); Set(G, E); return FReply::Handled(); }

void SKofteSwitch::Construct(const FArguments& A)
{
	bOn = A._bOn;
	Knob = bOn.Get() ? 1.0f : 0.0f;
	static const FButtonStyle Bare = FButtonStyle().SetNormal(FSlateNoResource()).SetHovered(FSlateNoResource()).SetPressed(FSlateNoResource()).SetNormalPadding(0).SetPressedPadding(0);
	ChildSlot
	[
		SNew(SButton).ButtonStyle(&Bare).ContentPadding(0).IsFocusable(false).OnClicked_Lambda([Toggle = A._OnToggle]() { if (Toggle) Toggle(); return FReply::Handled(); })
		[
			SNew(SBox).WidthOverride(60).HeightOverride(34)
		]
	];
}
void SKofteSwitch::Tick(const FGeometry&, const double, const float Dt) { Knob = FMath::FInterpTo(Knob, bOn.Get() ? 1.0f : 0.0f, Dt, 16.0f); }

// Kapalıyken de belirgin: yazı renginden koyu oluk ve beyaz topuz (açık temalarda alan rengi zeminden ayırt edilmiyordu)
int32 SKofteSwitch::OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Clip, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const
{
	const FKoftePalette& P = KofteUI::Colors();
	const FVector2f S = G.GetLocalSize();
	const float Y = S.Y * 0.5f, X = 17.0f + (S.X - 34.0f) * Knob;
	FLinearColor Off = P.Text;
	Off.A = 0.42f;
	DrawRound(Out, Layer, G, FVector2f(0, Y - 17), FVector2f(S.X, 34), FMath::Lerp(Off, P.Accent, Knob), 17);
	DrawRound(Out, Layer + 1, G, FVector2f(X - 14, Y - 13), FVector2f(28, 28), FLinearColor(0, 0, 0, 0.20f), 14);
	DrawRound(Out, Layer + 2, G, FVector2f(X - 13, Y - 13), FVector2f(26, 26), FLinearColor::White, 13);
	return SCompoundWidget::OnPaint(Args, G, Clip, Out, Layer + 3, Style, bEnabled);
}
