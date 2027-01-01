#pragma once
#include "Core/KofteTypes.h"
#include "Cooking/KofteKitchen.h"
#include "GameFramework/Actor.h"
#include "Player/KofteInteraction.h"
#include "KofteSmoke.generated.h"

class AKofteController;
class USceneCaptureComponent2D;
class UTextureRenderTarget2D;

// -KofteSmoke ile açılan otomatik oyun testi: gerçek UE5 oyununda bir günü oyuncu komutlarıyla oynar,
// her adımı denetler, ekran görüntüsü alır ve sonucu günlüğe + Saved/KofteSmoke.json dosyasına yazar.
UCLASS(NotPlaceable)
class CIGKOFTECISIMULATOR_API AKofteSmoke : public AActor
{
	GENERATED_BODY()

public:
	AKofteSmoke();
	static bool Asked();                // bilgisayarda -KofteSmoke, telefonda (komut satırı yok) Folder()/KofteSmoke.txt dosyası
	static FString Folder();            // sonuçların yazıldığı yer
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;

private:
	void Check(const TCHAR* Name, bool bOk, const FString& Detail = FString());
	void Settle();
	void Probe(const TCHAR* Name); // görüntüde geçersiz (NaN/sonsuz) piksel var mı, varsa hangi nesnede
	void Shoot(const TCHAR* Name);
	bool RunLight();                    // HDRI ve gölge haritası gerçekten çiziliyor mu: aynı kare açık/kapalı ölçülür; sürüyorsa true
	void Finish();
	int32 CountPhotos() const;
	bool Serve(); // bekleyen müşterinin ürününü gerçek tezgâh sınıfıyla hazırlar
	// Günlük işlerin ilk örnekleri gerçek tuş basışıyla yapılır: öneri doğru mu, tuş onu yapıyor mu
	enum class ETry : uint8 { Drink, Order, Give, Pay, Count };
	bool RunTry();                      // deneme sürüyorsa true
	bool RunSide();                     // sabah: kediyi sev, komşuyla konuş, otur ve kalk, temizlik yap; sürüyorsa true
	bool RunTaps();                     // yeni tezgâh: kaplara dokunma; sürüyorsa true
	bool Click(AKofteKitchen::ESpot Kind, Kofte::EIngredient What);
	int32 TapAge = 0;
	double StockBefore = 0.0;
	bool RunTea();                      // canlı tabelalar ve çay içme; sürüyorsa true
	int32 TeaAge = 0, SignOpen = 0, SignLate = 0;
	double TeaBegan = 0.0;
	int64 TeaPrice[2] = {};
	float TeaNear = 1000.0f, TeaStock = 0.0f;
	bool bTeaShot = false;
	FString TeaSeen;
	bool RunMove();                     // depar, konuşarak yürüme, banka oturma; sürüyorsa true
	void Press(const FKey& Key, bool bDown);
	void ShootFrom(const FVector& From, const FVector& At, float Fov, const TCHAR* Name);
	bool RunCity();                     // meydan: kurulma, kaldırılma, gezilebilirlik, simitçi, şadırvan; sürüyorsa true
	FString RideSeen;                   // salıncak ve kaydırak
	float RideTop = 0.0f;
	TArray<TWeakObjectPtr<AActor>> Parted; // bisiklet sürülürken çarpışması kapatılan komşular
	int32 TalkSlips = 0; // tuşun yoldan geçen komşuya gittiği kez
	double RideOff = 0.0;
	bool bRideShot = false;
	int32 City = 0, CityAge = 0;
	double CityBegan = 0.0;
	FVector Faraway = FVector::ZeroVector;
	bool RunLife();                     // sohbet, dostluk, hediye, rica; altı komşu dükkâna giriş, alışveriş, satış, çıkış; sürüyorsa true
	int32 Life = 0, LifeAge = 0, LifeStore = 0, LifeId = -1;
	double LifeBegan = 0.0;
	int64 CashBefore = 0;
	TArray<FString> LifeBad;
	FString LifeSeen;
	int32 Move = 0, MoveAge = 0, TalkFrames = 0;
	double MoveBegan = 0.0, TopPace = 0.0, LegLeast = 1.0, PetNear = 1.0e9;
	FVector StoodAt = FVector::ZeroVector;
	int32 SeenCar = -1, SeenFor = 0;    // trafikte sürücüsü izlenen araç; otomobilde direksiyon ve dokunma denemesinin karesi
	void Finger(int32 Id, int32 Phase, FVector2f At); // ekrana gerçek dokunuş: 0 başlar, 1 sürer, 2 biter
	TArray<int32> Sitters;
	int32 PhoneSeen = 0;
	double PhoneSince[2] = {0.0, 0.0};
	TArray<FString> PhoneBad;
	bool bPetShot2 = false, bSatSeen = false;
	TArray<FString> CamBad;
	int32 CamTried = 0;
	bool bPetted = false, bPetShot = false, bPetJoy = false;
	FString PetGap;
	void Tap(const FKey& Key);          // basar, iki kare sonra bırakır
	int32 Step = 0, Passed = 0, Failed = 0, Served = 0, Wait = 0;
	bool ShotServe = false, bShort = false, bBrief = false; // bBrief: yavaş aygıtta iki çekim + tam gün, kısa beklemeler
	bool bTried[static_cast<int32>(ETry::Count)] = {};
	ETry Trying = ETry::Count;
	double HeldMinute = 0.0;
	int32 TryVisit = -1, TryAge = 0, TryQueue = 0, TryTray = 0, HeldFrames = 0;
	bool bTryRight = false, bSat = false, bRising = false;
	bool RunParts();                    // görüntü tekniklerinin her biri kapatılıp etkisi ölçülür
	bool RunLoad();                     // çizim çağrısı ve üçgen, örtme elemesi açık/kapalı
	void CheckWalls();                  // harita sınırı ve komşu kapılar
	int32 Part = 0, Load = 0, LoadOn[3] = {}, LoadTri[3] = {};
	bool bLoadGain = false;
	FString LoadText;
	int32 Side = 0, SideAge = 0, SideId = -1;
	TArray<int32> SideTried;            // sohbet denemesinde yanına gidilen ama bir karede uzaklaşan komşular
	double SideBegan = 0.0;
	FString TrySeen;
	FKey Held;
	double Began = 0.0, StepBegan = 0.0;
	FString Report;
	TArray<FString> Shots;
	int32 BadPixels = 0, PhotosBefore = 0, Light = 0;
	TArray<float> Cells, CellsOn;       // son ölçülen karenin 96 x 54 parlaklık ızgarası; ikisi de açıkkenki
	UPROPERTY(Transient) TObjectPtr<USceneCaptureComponent2D> Eye;
	UPROPERTY(Transient) TObjectPtr<UTextureRenderTarget2D> EyeTarget;
};
