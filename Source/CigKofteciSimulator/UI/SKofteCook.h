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
	TSharedRef<SWidget> Scale();
	TWeakObjectPtr<AKofteController> PC;
};
