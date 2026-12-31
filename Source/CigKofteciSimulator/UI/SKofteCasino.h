#pragma once
#include "CoreMinimal.h"
#include "Kofte/Leisure.h"
#include "Widgets/SCompoundWidget.h"

// Gizli bar ekranının dışarıyla tek bağı: durumu okur, işlemi ister. Kasayı ve zamanı ana oyun yürütür (Kofte::FLeisure::Tick orada çağrılır).
struct FKofteCasinoApi
{
	using EResult = Kofte::EBetResult;
	TFunction<const Kofte::FLeisure*()> Leisure;                       // oyun yoksa nullptr
	TFunction<int64()> Cash;
	TFunction<int32()> Day;
	TFunction<int32()> Page;                                           // açılışta gösterilecek masa: 0 rulet, 1 fare yarışı
	TFunction<EResult(Kofte::ERouletteBet, int32, int64)> BetRoulette; // tür, seçim, yen
	TFunction<EResult()> Undo, Clear, Repeat, Spin;
	TFunction<EResult(int32, int64)> BetRace;                          // fare, yen
	TFunction<EResult()> ClearRace, StartRace, NextRace;
	TFunction<void()> Close;
	TWeakObjectPtr<const UObject> Context;                             // düğme sesi için
};

// Rulet ve fare yarışı. Yalnızca oyun içi parayla; ekranda da yazar.
class SKofteCasino : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SKofteCasino) {}
		SLATE_ARGUMENT(FKofteCasinoApi, Api)
	SLATE_END_ARGS()
	void Construct(const FArguments& A);
	virtual void Tick(const FGeometry& G, const double Time, const float Dt) override;

private:
	const Kofte::FLeisure* Now() const { return Api.Leisure ? Api.Leisure() : nullptr; }
	int64 Free() const;
	int64 Chip() const;
	void Say(Kofte::EBetResult R);                                     // olmadıysa nedenini alt satırda gösterir
	void Ask(const TFunction<Kofte::EBetResult()>& Do) { if (Do) Say(Do()); }
	bool CanBetRoulette() const;
	bool CanBetRace() const;
	FText RouletteLine() const;
	FText RaceLine() const;
	TSharedRef<SWidget> Header();
	TSharedRef<SWidget> ChipRow();
	TSharedRef<SWidget> RouletteTab();
	TSharedRef<SWidget> RaceTab();
	TSharedRef<SWidget> MouseCard(int32 I);
	TSharedRef<SWidget> Footer(TAttribute<FText> Line);

	FKofteCasinoApi Api;
	double LastSeen = -1.0;
	int32 Page = 0, ChipIndex = 0;
	FText Note;
	float NoteLeft = 0.0f;
};
