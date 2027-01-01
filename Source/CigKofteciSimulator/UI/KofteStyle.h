#pragma once
#include "CoreMinimal.h"
#include "Fonts/SlateFontInfo.h"
#include "Styling/SlateBrush.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/SLeafWidget.h"

class SImage;
class STextBlock;

// Arayüzün ortak dili: tema renkleri, yazı tipi, ikonlar ve küçük bileşenler. Hepsi kodla çizilir.
struct FKoftePalette
{
	FLinearColor Panel, Line, Field, Text, Dim, Accent, OnAccent, Good, Warn, Bad;
	bool bBlur = true;
	const TCHAR* Name = TEXT("");
};

enum class EKofteInk : uint8 { Text, Dim, Accent, OnAccent, Good, Warn, Bad };
enum class EKofteBox : uint8 { Panel, Field, Accent, Ghost, Good, Bad };

namespace KofteUI
{
const FKoftePalette& Colors();
const FKoftePalette& Palette(int32 Theme);
FLinearColor Ink(EKofteInk I);
FSlateFontInfo Font(float Size, int32 Weight = 0);         // 0 orta, 1 kalın, 2 başlık
const FSlateBrush* Box(EKofteBox Kind, float Radius);      // temaya göre yenilenen yuvarlak kutu
const FSlateBrush* Icon(FName Name);                        // Content/UI/Icons/<ad>.png
const FSlateBrush* Painting(FName Name);                    // Content/UI/<ad>.png, kendi renkleriyle

TSharedRef<STextBlock> Text(TAttribute<FText> T, float Size, int32 Weight = 0, EKofteInk I = EKofteInk::Text, float Wrap = 0.0f);
TSharedRef<SWidget> Picture(TAttribute<FName> Name, float Size, EKofteInk I = EKofteInk::Text);
TSharedRef<SWidget> Panel(TSharedRef<SWidget> Content, FMargin Padding = FMargin(18), float Radius = 24.0f);
TSharedRef<SWidget> Card(TSharedRef<SWidget> Content, FMargin Padding = FMargin(14, 11), float Radius = 16.0f);
void Click(const UObject* Context);                         // düğme sesi

struct FButton
{
	TAttribute<FName> IconName;
	TAttribute<FText> Label;
	EKofteBox Kind = EKofteBox::Field;
	float Size = 18.0f;
	FMargin Padding = FMargin(16, 10);
	float Radius = 18.0f;
	TAttribute<bool> bActive = false;   // seçili görünüm
	TAttribute<bool> bEnabled = true;
	TWeakObjectPtr<const UObject> Context;
	bool bColumn = false;               // ikon üstte, yazı altta
	bool bOnPress = false;              // parmak değdiği anda çalışır: içeriği değişen öneri düğmeleri dokunuşu kaçırmasın
	TFunction<void(bool)> OnHold;       // basılı tutulan düğme: basınca true, bırakınca false (tıklamadan önce)
};
TSharedRef<SWidget> Button(const FButton& B, TFunction<void()> OnClick);
} // namespace KofteUI

// Yatay gösterge; istenirse hedef bölgesi (yeşil) ve iğne çizer
class SKofteBar : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SKofteBar) : _Value(0.0f), _Color(FLinearColor::White), _Width(140.0f), _Height(8.0f), _ZoneMin(-1.0f), _ZoneMax(-1.0f), _bNeedle(false) {}
		SLATE_ATTRIBUTE(float, Value)
		SLATE_ATTRIBUTE(FLinearColor, Color)
		SLATE_ARGUMENT(float, Width)
		SLATE_ARGUMENT(float, Height)
		SLATE_ATTRIBUTE(float, ZoneMin)
		SLATE_ATTRIBUTE(float, ZoneMax)
		SLATE_ARGUMENT(bool, bNeedle)
	SLATE_END_ARGS()
	void Construct(const FArguments& A);
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(Width, Height); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Clip, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;

private:
	TAttribute<float> Value, ZoneMin, ZoneMax;
	TAttribute<FLinearColor> Color;
	float Width = 140.0f, Height = 8.0f;
	bool bNeedle = false;
};

// Miktar noktası: konduysa dolu, sipariş istiyorsa halkalı
class SKofteDot : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SKofteDot) : _Filled(false), _Ring(false), _Color(FLinearColor::White) {}
		SLATE_ATTRIBUTE(bool, Filled)
		SLATE_ATTRIBUTE(bool, Ring)
		SLATE_ATTRIBUTE(FLinearColor, Color)
	SLATE_END_ARGS()
	void Construct(const FArguments& A) { Filled = A._Filled; Ring = A._Ring; Color = A._Color; }
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(18, 18); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Clip, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;

private:
	TAttribute<bool> Filled, Ring;
	TAttribute<FLinearColor> Color;
};

// Sabır halkası
class SKofteRing : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SKofteRing) : _Value(1.0f), _Size(26.0f) {}
		SLATE_ATTRIBUTE(float, Value)
		SLATE_ARGUMENT(float, Size)
	SLATE_END_ARGS()
	void Construct(const FArguments& A) { Value = A._Value; Size = A._Size; }
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(Size, Size); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Clip, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;
	static void Draw(FSlateWindowElementList& Out, int32 Layer, const FGeometry& G, const FVector2f& Center, float Radius, float Value, float Thick);

private:
	TAttribute<float> Value;
	float Size = 26.0f;
};

// Sürgü (ses, kamera hızı) ve anahtar (aç/kapa)
class SKofteSlider : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SKofteSlider) : _Value(0.0f), _Width(260.0f) {}
		SLATE_ATTRIBUTE(float, Value)
		SLATE_ARGUMENT(float, Width)
		SLATE_ARGUMENT(TFunction<void(float)>, OnChanged)
	SLATE_END_ARGS()
	void Construct(const FArguments& A) { Value = A._Value; Width = A._Width; OnChanged = A._OnChanged; }
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(Width, 34); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Clip, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;
	virtual FReply OnMouseButtonDown(const FGeometry& G, const FPointerEvent& E) override;
	virtual FReply OnMouseMove(const FGeometry& G, const FPointerEvent& E) override;
	virtual FReply OnMouseButtonUp(const FGeometry& G, const FPointerEvent& E) override { return HasMouseCapture() ? FReply::Handled().ReleaseMouseCapture() : FReply::Unhandled(); }

private:
	void Set(const FGeometry& G, const FPointerEvent& E);
	TAttribute<float> Value;
	TFunction<void(float)> OnChanged;
	float Width = 260.0f;
};

class SKofteSwitch : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SKofteSwitch) : _bOn(false) {}
		SLATE_ATTRIBUTE(bool, bOn)
		SLATE_ARGUMENT(TFunction<void()>, OnToggle)
	SLATE_END_ARGS()
	void Construct(const FArguments& A);
	virtual void Tick(const FGeometry& G, const double Time, const float Dt) override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Clip, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;

private:
	TAttribute<bool> bOn;
	float Knob = 0.0f;
};
