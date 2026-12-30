#pragma once
#include "Core/KofteTypes.h"
#include "Widgets/SCompoundWidget.h"

class AKofteController;
class SWidgetSwitcher;

// Hazırlama tezgâhının araçları ve göstergeleri
class SKofteCook : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SKofteCook) {}
	SLATE_END_ARGS()
	void Construct(const FArguments& A, AKofteController* InPC);

private:
	const Kofte::FGameSim* Sim() const;
	bool OnPlate() const;
	const Kofte::FOrderLine* Wanted(int32* OutVisit = nullptr) const; // sıradaki dürüm/porsiyon siparişi
	TSharedRef<SWidget> WrapTools();
	TSharedRef<SWidget> PlateTools();
	TSharedRef<SWidget> KneadTools();
	TSharedRef<SWidget> Labels();                                      // kapların önündeki etiketler: miktar noktaları, gram, istenen
	int32 WantedLevel(Kofte::EIngredient What) const;                  // siparişin istediği basamak, 0..3
	FVector2D SpotAt(Kofte::EIngredient What) const;                   // etiketin arayüzdeki yeri
	virtual void Tick(const FGeometry& G, const double Now, const float Dt) override;
	TSharedPtr<class SCanvas> Marks;
	TWeakObjectPtr<AKofteController> PC;
};
