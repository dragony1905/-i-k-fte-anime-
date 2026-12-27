#pragma once
#include "Core/KofteTypes.h"
#include "UI/KofteStyle.h"
#include "Widgets/SCompoundWidget.h"

class AKofteController;
class SHorizontalBox;
class SVerticalBox;

// Oyun ekranı: saat, para, siparişler, görev, tepsi, etkileşim ipucu
class SKofteHud : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SKofteHud) {}
	SLATE_END_ARGS()
	void Construct(const FArguments& A, AKofteController* InPC);
	virtual void Tick(const FGeometry& G, const double Time, const float Dt) override;
	static FName DrinkIcon(Kofte::EProduct P);

private:
	const Kofte::FGameSim* Sim() const;
	void RebuildTickets();
	void RebuildTray();
	TSharedRef<SWidget> TopLeft();
	TSharedRef<SWidget> TopRight();
	TSharedRef<SWidget> Bottom();
	TWeakObjectPtr<AKofteController> PC;
	TSharedPtr<SVerticalBox> Tickets;
	TSharedPtr<SHorizontalBox> Tray;
	uint32 TicketHash = 0, TrayHash = 1;
	float Timer = 0.0f;
};

// Kişilerin başı üstündeki işaretler (sipariş, ödeme, sabır)
class SKofteBubbles : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SKofteBubbles) {}
	SLATE_END_ARGS()
	void Construct(const FArguments& A, AKofteController* InPC) { PC = InPC; SetVisibility(EVisibility::HitTestInvisible); }
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1, 1); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Clip, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;

private:
	TWeakObjectPtr<AKofteController> PC;
};
