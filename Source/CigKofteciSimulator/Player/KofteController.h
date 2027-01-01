#pragma once
#include "Core/KofteTypes.h"
#include "Cooking/KofteKitchen.h"
#include "GameFramework/PlayerController.h"
#include "KofteController.generated.h"

class AKofteCharacter;
class AKofteDirector;
class AKoftePerson;
class SKofteRoot;
class UInputAction;
class UInputMappingContext;
class UKofteInteraction;
class UKofteGameSubsystem;
struct FInputActionValue;

UENUM()
enum class EKofteMode : uint8 { Menu, Play, Cook, Phone, Pause, Summary, Cine, Photo, Talk, Casino, Map };

struct FKofteToast { FText Text; FName Icon; int32 Tone = 0; double Until = 0.0; }; // Tone: 0 bilgi, 1 iyi, 2 uyarı, 3 kötü

// Sohbet penceresindeki bir balon. Note: söz değil, komşunun hâli
struct FKofteSaid { FText Text; bool bMine = false, bNote = false; Kofte::EMood Mood = Kofte::EMood::Neutral; double At = 0.0; };

// Süren konuşma. Turn her değişimde artar: ekran yalnızca o zaman yeniden kurulur
struct FKofteChat
{
	int32 Id = -1, Turn = 0;
	FText Line;
	Kofte::EMood Mood = Kofte::EMood::Neutral;
	float Gain = 0.0f;                     // son sözün dostluğa kattığı
	bool bGifts = false;                   // hediye seçiliyor
	TArray<Kofte::ETalk> Options;
	TArray<Kofte::EGood> Gifts;
	double EndsAt = 0.0;                   // sıfır değilse o anda kendiliğinden biter
	int32 Old = 0;                         // balonların bu kadarı önceki konuşmalardan
};

// Oyuncunun girdisi, ekran modu ve bildirimleri. Klavye/fare, oyun kolu ve dokunmatik aynı eylemlere bağlanır.
UCLASS()
class CIGKOFTECISIMULATOR_API AKofteController : public APlayerController
{
	GENERATED_BODY()

public:
	AKofteController();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void SetupInputComponent() override;
	virtual void PlayerTick(float Dt) override;

	EKofteMode Mode() const { return ModeNow; }
	void SetMode(EKofteMode M);
	int32 ShadersLeft() const; // menüde: hazırlanmayı bekleyen ekran kartı programı sayısı
	void StartNew(bool bIntro = true);   // bIntro: mahalleyi tanıtan kısa sinematik
	void SkipCine();
	void OpenPhoto();
	void TakePhoto();
	void Continue();
	void ToMenu();
	void EndDay(bool bAtHome = false);                       // dükkân kapalıyken: gün özeti
	void NextMorning();
	void OpenKitchen(EKofteBoard Board);
	void OpenPhone(int32 Tab = 0);
	void OpenMap();                      // büyük harita; açıksa kapatır
	TOptional<Kofte::FVec2> Target;      // haritada seçilen hedef; varınca kalkar
	void ToggleCamera();
	void OnRun();                        // depar: aç/kapa
	void Back();                         // Esc / geri tuşu: bir üst ekrana döner

	// Komşuyla konuşma
	bool StartTalk(int32 Resident);
	void TalkPick(int32 Choice);
	const FKofteChat& Chat() const { return ChatNow; }
	const TArray<FKofteSaid>& ChatLog() const { static const TArray<FKofteSaid> None; const TArray<FKofteSaid>* L = Past.Find(ChatNow.Id); return L ? *L : None; }
	AKoftePerson* Person(int32 Resident) const; // sokakta ya da girilen dükkânda görünen gövdesi

	// Komşu dükkâna giriş ve çıkış: ekran kararır, oda kurulur, aydınlanır
	bool EnterStore(Kofte::EStore S);
	void LeaveStore();
	bool EnterHome();                             // oyuncunun dairesi
	static constexpr int32 HomeTab = 11;          // telefondaki Evim sayfası
	bool RideBus(int32 To);                       // duraktan durağa
	bool OpenCasino(int32 Page);                  // gizli barın masaları: 0 rulet, 1 fare yarışı
	int32 CasinoPage() const { return CasinoTab; }
	void Pass(TFunction<void()> Do);              // ekran kararır, Do yapılır, bölge kurulunca aydınlanır
	bool Passing() const { return PassStep != 0; }
	float Veil() const { return VeilNow; }

	void Notify(const FText& Text, FName Icon = "bilgi", int32 Tone = 0);
	const TArray<FKofteToast>& GetToasts() const { return Toasts; }
	bool ReportCommand(Kofte::ECommand C); // Ok değilse nedenini bildirir

	// dokunmatik
	void TouchMove(FVector2D Axis) { TouchAxis = Axis; }
	void TouchLook(FVector2D Pixels);
	void MapKeys();                         // tuş ataması değişince yeniden kurulur
	int32 SettingsTab = 0;                  // 0 görüntü, 1 ses, 2 kumanda, 3 oyun
	bool bShowSettings = false;             // ayar paneli menü dışından da açılabilsin (test çekimi)
	void SetFast(bool bInFast) { bFast = bInFast; }
	// Zaman yönetimi tek yerde: hangi ekranda dünya döner, saat işler, müşteri sabrı tükenir
	struct FTimeFlow { bool bRun; float Clock, Calm; };
	static FTimeFlow TimeFlow(EKofteMode M, bool bDrinkMenu);
	bool IsFast() const { return bFast; }
	bool bTouch = false;                 // ekranda dokunmatik kumanda gösterilsin mi
	bool HideUi() const { return HideFrames > 0; } // fotoğraf çekilirken
	AKofteDirector* GetDirector() const { return Director; }

	AKofteCharacter* Hero() const;
	AKofteKitchen* Kitchen() const { return KitchenActor; }
	UKofteInteraction* Interaction() const { return Interact; }
	UKofteGameSubsystem* Game() const;
	int32 PhoneTab = 0, CasinoTab = 0;
	bool DrinkMenu() const { return bDrinkMenu; } // içecek dolabı seçimi açık mı
	void SetDrinkMenu(bool bOpen);       // açıkken fare serbesttir, sayı tuşları da seçer
	static constexpr int32 NumDrinks = 6; // dört içecek, jelibon, suşi
	static Kofte::EProduct DrinkAt(int32 I);
	bool PickDrink(int32 I);

private:
	void OnMove(const FInputActionValue& V);
	void OnLook(const FInputActionValue& V);
	void OnStick(const FInputActionValue& V);
	void OnJump();
	void OnUse();
	void OnUseEnd();
	void OnPhone();
	void OnZoom(const FInputActionValue& V);
	void OnEvent(const Kofte::FEvent& E);
	void Welcome();
	void TickPass(float Dt);
	void TickTalk(float Dt);
	void Say(const Kofte::FTalkReply& R, Kofte::ETalk What);
	void ListOptions();
	void GoHome();
	void FreePointer(bool bFree);        // true: imleç görünür ve düğmelere basılabilir; false: fare kamerayı çevirir
	UInputAction* Action(const TCHAR* Name, int32 Axes);

	UPROPERTY(VisibleAnywhere) TObjectPtr<UKofteInteraction> Interact;
	UPROPERTY(Transient) TObjectPtr<UInputMappingContext> Keys;
	UPROPERTY(Transient) TMap<FName, TObjectPtr<UInputAction>> Actions;
	UPROPERTY(Transient) TObjectPtr<AKofteKitchen> KitchenActor;
	UPROPERTY(Transient) TObjectPtr<AKofteDirector> Director;
	TSharedPtr<SKofteRoot> Root;
	EKofteMode ModeNow = EKofteMode::Menu, ModeBefore = EKofteMode::Menu;
	TArray<FKofteToast> Toasts;
	FVector2D TouchAxis = FVector2D::ZeroVector;
	bool bFast = false, bDrinkMenu = false, bWalkOnly = false;
	FVector DrinkFrom = FVector::ZeroVector;
	int32 HideFrames = 0;
	FString PhotoFile;                   // diske yazılması beklenen fotoğraf
	int64 PhotoSize = -1;
	FKofteChat ChatNow;
	TMap<int32, TArray<FKofteSaid>> Past;  // komşu başına son balonlar; oyun açık kaldıkça durur
	void Log(const FText& Text, bool bMine, bool bNote, Kofte::EMood Mood, double Later = 0.0);
	TFunction<void()> PassDo;
	float PassWait = 0.0f;
	int32 PassStep = 0;                  // 0 yok, 1 kararıyor, 2 karanlık, 3 aydınlanıyor
	float VeilNow = 0.0f;
	float PhotoWait = 0.0f;
};
