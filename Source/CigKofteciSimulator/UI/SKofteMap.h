#pragma once
#include "Core/KofteTypes.h"
#include "Widgets/SLeafWidget.h"

class AKofteController;

// Şehrin haritası. Küçük: ekranın köşesinde, oyuncunun baktığı yön yukarıda; dokununca büyüğü açılır.
// Büyük (bFull): kuzey yukarıda, kaydırılır ve yakınlaştırılır; dokunulan yere hedef konur.
class SKofteMap : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SKofteMap) : _bFull(false) {}
		SLATE_ARGUMENT(bool, bFull)
	SLATE_END_ARGS()
	void Construct(const FArguments& A, AKofteController* InPC);
	virtual FVector2D ComputeDesiredSize(float) const override { return bFull ? FVector2D(1180, 737) : FVector2D(196, 196); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Clip, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;
	virtual FReply OnMouseButtonDown(const FGeometry& G, const FPointerEvent& E) override;
	virtual FReply OnMouseMove(const FGeometry& G, const FPointerEvent& E) override;
	virtual FReply OnMouseButtonUp(const FGeometry& G, const FPointerEvent& E) override;
	virtual FReply OnMouseWheel(const FGeometry& G, const FPointerEvent& E) override;
	void Zoom(float By, FVector2f About);                  // büyük harita; About: bileşenin ortasına göre
	void Center();                                         // oyuncuyu ortalar

	static bool Where(const AKofteController* PC, Kofte::FVec2& At, float& Yaw); // oyuncunun haritadaki yeri; oda içindeyken kapısı. Yaw: plan açısı, doğu 0
	static FText Caption(const AKofteController* PC);      // bölgenin adı ya da hedefe uzaklık
	static inline int32 Drawn = 0;                         // test: son çizimde görünen yer sayısı

private:
	FVector2f ToScreen(Kofte::FVec2 P) const;              // bileşenin ortasına göre
	Kofte::FVec2 ToWorld(FVector2f Px) const;
	void Clamp(FVector2f Size);
	TWeakObjectPtr<AKofteController> PC;
	bool bFull = false, bPress = false, bMoved = false;
	float Scale_ = 3.46f;                                  // piksel / metre
	mutable Kofte::FVec2 Mid;                              // görünen yerin ortası
	mutable float Look = 0.0f;                             // yukarı gelen yön (radyan)
	mutable float Now = 3.46f;
	FVector2f From = FVector2f::ZeroVector;
};
