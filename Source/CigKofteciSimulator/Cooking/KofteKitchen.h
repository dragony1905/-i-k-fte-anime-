#pragma once
#include "Core/KofteTypes.h"
#include "GameFramework/Actor.h"
#include "Kofte/LavashMesh.h"
#include "KofteKitchen.generated.h"

class AKofteCharacter;
class AKofteShop;
class UCameraComponent;
class UInstancedStaticMeshComponent;
class UKofteGameSubsystem;
class UProceduralMeshComponent;
class UStaticMeshComponent;

UENUM()
enum class EKofteBoard : uint8 { None, Wrap, Plate, Knead };
UENUM()
enum class EKofteTool : uint8 { Kofte, Spread, Lettuce, Parsley, Pickle, Lemon, Pomegranate, HotSauce, Fold, Roll, Piece, Water, Isot, Knead };

// Hazırlama tezgâhı. Oyuncunun parmağı/faresi tahtanın üstündeki noktaya çevrilir ve çekirdekteki fiziksel modele
// (Kofte::FWrapBuild, FPlateBuild, FKneadBatch) aktarılır; lavaş, çiğ köfte ve garnitür o modelin geometrisiyle çizilir.
UCLASS(NotPlaceable)
class CIGKOFTECISIMULATOR_API AKofteKitchen : public AActor
{
	GENERATED_BODY()

public:
	AKofteKitchen();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;

	void Open(EKofteBoard InBoard, AKofteCharacter* Who, const AKofteShop* Shop);
	void Close();
	EKofteBoard Board() const { return BoardNow; }
	EKofteTool Tool() const { return ToolNow; }
	void SetTool(EKofteTool T);
	void Choose(EKofteTool T) { if (Tosses.Num()) ToolBefore = T; else SetTool(T); } // el malzeme taşıyorsa iş bitince seçilir

	void PointerDown(const FVector2D& Screen);
	void PointerMove(const FVector2D& Screen);
	void PointerUp();
	bool IsPressed() const { return bDown; }
	void Pour(EKofteTool T, bool bOn);                                    // yoğurma tahtasında su ya da isot düğmesi basılı tutuluyor
	bool JustPoured() const { return PourTime > 0.3f; }                   // düğme tutuldu: bırakınca araç değişmez, yoğurmaya dönülür

	// Kaba dokunma. Yerler dükkân yerleşimindeki gerçek kaplardan okunur; her dokunuş miktarı bir basamak artırır
	enum class ESpot : uint8 { Tray, Bottle, Lavash, Paper };
	struct FSpot { ESpot Kind; Kofte::EIngredient What; FVector At; FVector2D Half; bool bLabel; FVector LabelAt; }; // tahta uzayı: X ileri, Y sağ
	const TArray<FSpot>& Spots() const { return SpotList; }
	const FSpot* SpotUnder(const FVector2D& Screen) const;
	FVector SpotWorld(const FSpot& S) const { return GetActorTransform().TransformPosition(S.At); }
	bool Tap(Kofte::EIngredient What);                                    // malzemenin kabına bir dokunuş
	int32 Level(Kofte::EIngredient What) const;                           // 0..3; yolda olan tutam da sayılır
	float Grams(Kofte::EIngredient What) const;
	bool IsTossing() const { return Tosses.Num() > 0; }
	FVector BottleGrip() const { return HandAt.IsZero() ? FVector::ZeroVector : GetActorTransform().TransformPosition(HandAt); } // elin şişeyi tuttuğu yer (test)
	Kofte::EProduct Product = Kofte::EProduct::Durum;                     // miktarların hangi ürüne göre olduğu; arayüz siparişe göre yazar
	void LayLavash();
	void Pack(Kofte::EPackaging Type);
	void StartPlate();
	void AddPlateTopping(Kofte::EIngredient What, float Amount = -1.0f);
	void FinishPlate();
	void FinishKnead();
	void Discard();

	float Grip() const { return bDown && ToolNow == EKofteTool::Piece ? GripNow : 0.0f; } // porsiyon parçasını sıkma gücü
	float PullPressure() const { return RollPressure; }                                   // sararken çekme gücü
	FText Hint() const;                                                                   // sıradaki adım
	FSimpleMulticastDelegate OnFinished;                                                  // ürün tepsiye kondu

	virtual void CalcCamera(float DeltaTime, struct FMinimalViewInfo& OutResult) override;

private:
	struct FBit { Kofte::EIngredient What; FVector2f At; float Height, Yaw, Scale; };
	// Bir dokunuşun yolculuğu: el kaba gider, avuçlar, tahtanın üstüne taşır, bırakarak geçer
	struct FToss { Kofte::EIngredient What; FVector From; int32 To = 1; float Age = 0.0f; TArray<Kofte::FPortionDrop> Drops; int32 Done = 0; bool bReady = false; };
	struct FFlying { Kofte::EIngredient What; FVector From; FVector2f To; float Grams, Age, Time, Yaw; };
	void FindSpots(const AKofteShop* Shop);
	void StepToss(float Dt);
	void StepFlying(float Dt);
	void Land(const FFlying& F);
	void PlaceBottles();
	TArray<FSpot> SpotList;
	TArray<FToss> Tosses;
	TArray<FFlying> Flying;
	EKofteTool ToolBefore = EKofteTool::Spread;
	float TossLift = 0.0f;
	int32 TossSide = 0;
	bool bAutoPour = false, bBitsMoved = false, bHeldBack = false;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Bottles[2];
	bool ToBoard(const FVector2D& Screen, FVector2D& OutCm, FVector& OutWorld) const; // OutCm: X sağ, Y ileri
	void Apply(float Dt);
	void Season(float Dt);
	void PlaceTool(float Dt);
	void Drop(Kofte::EIngredient What, const FVector2D& At, float Rate, float Dt, bool bLiquid);
	void Rebuild();
	void PlaceBits();
	void BuildChipRing();
	void LayPiece(int32 Index, float Grip);
	void Sync();
	void Report(Kofte::ECookResult R);
	void Present(FName Mesh);
	void Upload(UProceduralMeshComponent* Mesh, const Kofte::FMeshBuffers& B, bool& bCreated) const;
	UInstancedStaticMeshComponent* Pile(Kofte::EIngredient What);

	UPROPERTY(VisibleAnywhere) TObjectPtr<UCameraComponent> Camera;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UProceduralMeshComponent> Lavash;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UProceduralMeshComponent> Fill;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> ToolMesh;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Plate;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Dough;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Done;
	UPROPERTY(Transient) TArray<TObjectPtr<UInstancedStaticMeshComponent>> Piles;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> ChipRing; // cipsli tabakta çevreye dizilen cipsler
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Drops; // şişenin ağzından düşen damlalar
	UPROPERTY(Transient) TObjectPtr<UKofteGameSubsystem> Game;
	UPROPERTY(Transient) TObjectPtr<AKofteCharacter> Chef;

	EKofteBoard BoardNow = EKofteBoard::None;
	EKofteTool ToolNow = EKofteTool::Kofte;
	TArray<FBit> Bits;
	Kofte::FMeshBuffers Buffers;
	bool bDown = false, bDirty = true, bLavashMade = false, bPouring = false;
	FVector2D Screen_ = FVector2D::ZeroVector, Cm = FVector2D::ZeroVector, LastCm = FVector2D::ZeroVector, StartCm = FVector2D::ZeroVector;
	FVector World = FVector::ZeroVector;
	float DropTimer = 0.0f, SoundTimer = 0.0f, GripNow = 0.0f, RollPressure = 0.0f, RollLead = 0.0f, FoldStart = 0.0f, LavashIn = 0.0f, DoughSpin = 0.0f, DoughSquash = 0.0f, BitDebt = 0.0f;
	double LastTouched = 0.0;
	float PourTime = 0.0f, ToolTilt = 0.0f; // 0 şişe elde dik, 1 ağzı aşağıda
	FVector GripUp = FVector::UpVector;     // eldeki şişenin dibinden ağzına yönü (tahtaya göre)
	FVector HandAt = FVector::ZeroVector;   // sağ elin tuttuğu yer (tahtaya göre); sıfırsa el imleci izler
	float DoneAge = -1.0f;
	FRotator DoneTurn = FRotator::ZeroRotator;
	FVector DoneAt = FVector::ZeroVector;
	FText Message;
	float MessageLeft = 0.0f;
};
