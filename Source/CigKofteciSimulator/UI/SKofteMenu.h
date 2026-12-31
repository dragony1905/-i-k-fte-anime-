#pragma once
#include "Core/KofteTypes.h"
#include "Widgets/SCompoundWidget.h"

class AKofteController;
class IInputProcessor;
class SBox;

// Ana menü, duraklatma, ayarlar ve gün özeti
class SKofteMenu : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SKofteMenu) {}
	SLATE_END_ARGS()
	virtual ~SKofteMenu() override;
	void Construct(const FArguments& A, AKofteController* InPC);

private:
	TSharedRef<SWidget> Title();
	TSharedRef<SWidget> Pause();
	TSharedRef<SWidget> Settings();
	TSharedRef<SWidget> Summary();
	TSharedRef<SWidget> Entry(FName Icon, const FText& Label, TFunction<void()> Do, bool bMain = false, TAttribute<bool> Enabled = true);
	TWeakObjectPtr<AKofteController> PC;
	void Listen(FName Id);              // bu iş için yeni tuş bekler; boş ad beklemeyi bitirir
	TSharedPtr<IInputProcessor> Catcher;
	FName Waiting;
	bool bSettings = false, bConfirmNew = false, bConfirmReset = false;
};
