#pragma once
#include "Core/KofteTypes.h"
#include "UI/KofteStyle.h"
#include "Widgets/SCompoundWidget.h"

class AKofteController;
class SBox;

// Komşuyla konuşma: adı, dostluk basamağı, söylediği söz ve o an söylenebilecekler (Kofte::FGameSim::TalkOptions)
class SKofteTalk : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SKofteTalk) {}
	SLATE_END_ARGS()
	void Construct(const FArguments& A, AKofteController* InPC);
	virtual void Tick(const FGeometry& G, const double Time, const float Dt) override;
	static FText Label(Kofte::ETalk T);
	static FName Icon(Kofte::ETalk T);

private:
	void Rebuild();
	TWeakObjectPtr<AKofteController> PC;
	TSharedPtr<SBox> Choices;
	int32 Seen = -1;
};
