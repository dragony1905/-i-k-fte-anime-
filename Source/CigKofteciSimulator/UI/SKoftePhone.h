#pragma once
#include "Core/KofteTypes.h"
#include "Widgets/SCompoundWidget.h"

class AKofteController;
class SBox;

// Telefon: dükkânın bütün yönetimi (depo, fiyat, yükseltme, dekor, kampanya, personel, şube, yorum, defter, görev, mahalle)
class SKoftePhone : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SKoftePhone) {}
	SLATE_END_ARGS()
	void Construct(const FArguments& A, AKofteController* InPC);
	virtual void Tick(const FGeometry& G, const double Time, const float Dt) override;

private:
	Kofte::FGameSim* Sim() const;
	void Rebuild();
	void Do(Kofte::ECommand C, const FText& Done); // komut sonucu bildirir, ekranı yeniler
	TSharedRef<SWidget> Stock();
	TSharedRef<SWidget> Prices();
	TSharedRef<SWidget> Upgrades();
	TSharedRef<SWidget> Decor();
	TSharedRef<SWidget> Campaigns();
	TSharedRef<SWidget> Staff();
	TSharedRef<SWidget> Branches();
	TSharedRef<SWidget> Reviews();
	TSharedRef<SWidget> Ledger();
	TSharedRef<SWidget> Quests();
	TSharedRef<SWidget> Town();
	TSharedRef<SWidget> Home();
	void Suggest();

	TWeakObjectPtr<AKofteController> PC;
	TSharedPtr<SBox> Page;
	int32 Tab = -1, Supplier = 0;
	TArray<int32> Packs;
	uint32 Hash = 0;
	float PixelScale = 1.0f;
	float Timer = 0.0f;
};
