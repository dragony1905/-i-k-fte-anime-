#pragma once
#include "Core/KofteTypes.h"
#include "UI/KofteStyle.h"
#include "Widgets/SCompoundWidget.h"

class AKofteController;
struct FKofteSaid;
class SBox;
class SScrollBox;

// Komşuyla konuşma: adı, dostluk basamağı, iki tarafın balonları (önceki konuşmalarla birlikte) ve o an söylenebilecekler (Kofte::FGameSim::TalkOptions)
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
	TSharedRef<SWidget> Bubble(const FKofteSaid& S, bool bOld) const;
	TWeakObjectPtr<AKofteController> PC;
	TSharedPtr<SBox> Choices;
	TSharedPtr<SScrollBox> Lines;
	float Follow = 0.0f; // yeni balon gelirken sona kayar
	int32 Seen = -1;
};
