#pragma once
#include "World/KofteSet.h"
#include "KofteShop.generated.h"

class UInstancedStaticMeshComponent;
class UKofteGameSubsystem;
class UStaticMeshComponent;
class UWidgetComponent;
class SWidget;

// Dükkân: yükseltmeyle değişen eşyalar, kayan kapı, masalardaki servisler, açıkken yanan ışıklar
UCLASS(NotPlaceable)
class CIGKOFTECISIMULATOR_API AKofteShop : public AKofteSet
{
	GENERATED_BODY()

public:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float Dt) override;
	static const Kofte::FVec3 Origin; // metre, kaldırım kotu
	bool IsInside(const FVector& World) const;
	bool LightsOn() const;
	bool SaysOpen() const { return bSaysOpen; }        // cephedeki levha: AÇIK mı KAPALI mı
	Kofte::FYen ShownPrice(Kofte::EProduct P) const { return Shown[Kofte::Idx(P)]; } // tabelaya en son yazılan fiyat (0: henüz çizilmedi)
	int32 TrayPieces(int32 Tray) const;                // servis tepsisindeki sıkım sayısı; 0. tepsi tahtaya en yakın olan
	int32 NumTrays() const { return TrayAt.Num(); }
	static constexpr float PieceGrams = 25.0f;         // bir sıkım

protected:
	virtual float LampLevel(const FKofteLamp& Lamp) const override;

private:
	void OnEvent(const Kofte::FEvent& E);
	void Refresh();
	void UpdateTables();
	void BuildTrays();                                   // KofteTrays.cpp
	void UpdateTrays(float Dt);
	TArray<FTransform> TrayAt;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Pieces;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Garnish;
	float TrayGrams = -1.0f;
	UStaticMeshComponent* Prop(int32 Index);
	void BuildBoards();                                  // KofteBoards.cpp
	void UpdateBoards();
	void AddBoard(const FTransform& Front, FVector2D Px, double WidthCm, const TSharedRef<SWidget>& What);
	TSharedRef<SWidget> Price(Kofte::EProduct P, float Size);
	UPROPERTY(Transient) TArray<TObjectPtr<UWidgetComponent>> Boards;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> StateSign;
	Kofte::FYen Shown[Kofte::NumProducts] = {};
	uint32 PriceHash = 0;
	bool bSaysOpen = false;
	UPROPERTY(Transient) TObjectPtr<UKofteGameSubsystem> Game;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> DoorParts;
	UPROPERTY(Transient) TObjectPtr<UPrimitiveComponent> Noren;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Props;
	float DoorOpen = 0.0f, TableTimer = 0.0f, Upgrades = -1.0f;
	bool bDoorWanted = false;
};
