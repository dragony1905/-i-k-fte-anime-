#pragma once
#include "Core/KofteTypes.h"
#include "Widgets/SCompoundWidget.h"

class AKofteController;
class SBox;

// Ana menü, duraklatma, ayarlar ve gün özeti
class SKofteMenu : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SKofteMenu) {}
	SLATE_END_ARGS()
	void Construct(const FArguments& A, AKofteController* InPC);

private:
	TSharedRef<SWidget> Title();
	TSharedRef<SWidget> Pause();
	TSharedRef<SWidget> Settings();
	TSharedRef<SWidget> Summary();
	TSharedRef<SWidget> Entry(FName Icon, const FText& Label, TFunction<void()> Do, bool bMain = false, TAttribute<bool> Enabled = true);
	TWeakObjectPtr<AKofteController> PC;
	bool bSettings = false, bConfirmNew = false;
};
