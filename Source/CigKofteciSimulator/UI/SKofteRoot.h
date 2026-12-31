#pragma once
#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/SLeafWidget.h"

class AKofteController;
class SVerticalBox;

// Ekranın tamamı: dokunma katmanı, oyun göstergeleri, tezgâh araçları, telefon, menüler, bildirimler.
class SKofteRoot : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SKofteRoot) {}
	SLATE_END_ARGS()
	void Construct(const FArguments& A, AKofteController* InPC);
	virtual void Tick(const FGeometry& G, const double Time, const float Dt) override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Clip, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;

private:
	TSharedRef<SWidget> Casino();
	TSharedRef<SWidget> Cine();    // sinematikte alt yazı ve geçme ipucu
	TSharedRef<SWidget> Photo();   // fotoğraf modunun düğmeleri
	TWeakObjectPtr<AKofteController> PC;
	TSharedPtr<SVerticalBox> Toasts;
	uint32 ToastHash = 0;
	float ToastTop = 118.0f;
	float Scale = 1.0f;
};

// En alttaki görünmez katman: tezgâhta parmağı/fareyi, yürürken sol yarıda çubuğu ve sağ yarıda bakışı okur.
class SKofteTouch : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SKofteTouch) {}
	SLATE_END_ARGS()
	void Construct(const FArguments& A, AKofteController* InPC) { PC = InPC; }
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1, 1); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Clip, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;
	virtual FReply OnMouseButtonDown(const FGeometry& G, const FPointerEvent& E) override;
	virtual FReply OnMouseMove(const FGeometry& G, const FPointerEvent& E) override;
	virtual FReply OnMouseButtonUp(const FGeometry& G, const FPointerEvent& E) override;
	virtual FReply OnTouchStarted(const FGeometry& G, const FPointerEvent& E) override;
	virtual FReply OnTouchMoved(const FGeometry& G, const FPointerEvent& E) override;
	virtual FReply OnTouchEnded(const FGeometry& G, const FPointerEvent& E) override;

private:
	bool Cooking() const;
	bool bDrag = false;            // fotoğraf modunda fareyle sürükleyip bakma
	FVector2D Pixels(const FGeometry& G, const FPointerEvent& E) const;
	TWeakObjectPtr<AKofteController> PC;
	int32 StickFinger = -1, LookFinger = -1;
	FVector2f StickAt = FVector2f::ZeroVector, StickNow = FVector2f::ZeroVector;
	FVector2D LookLast = FVector2D::ZeroVector;
};
