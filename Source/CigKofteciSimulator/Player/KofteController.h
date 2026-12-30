#pragma once
#include "Core/KofteTypes.h"
#include "Cooking/KofteKitchen.h"
#include "GameFramework/PlayerController.h"
#include "KofteController.generated.h"

class AKofteCharacter;
class AKofteDirector;
class SKofteRoot;
class UInputAction;
class UInputMappingContext;
class UKofteInteraction;
class UKofteGameSubsystem;
struct FInputActionValue;

UENUM()
enum class EKofteMode : uint8 { Menu, Play, Cook, Phone, Pause, Summary, Cine, Photo };

struct FKofteToast { FText Text; FName Icon; int32 Tone = 0; double Until = 0.0; }; // Tone: 0 bilgi, 1 iyi, 2 uyarı, 3 kötü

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
	void StartNew(bool bIntro = true);   // bIntro: mahalleyi tanıtan kısa sinematik
	void SkipCine();
	void OpenPhoto();
	void TakePhoto();
	void Continue();
	void ToMenu();
	void EndDay();                       // dükkân kapalıyken: gün özeti
	void NextMorning();
	void OpenKitchen(EKofteBoard Board);
	void OpenPhone(int32 Tab = 0);
	void ToggleCamera();
	void Back();                         // Esc / geri tuşu: bir üst ekrana döner

	void Notify(const FText& Text, FName Icon = "bilgi", int32 Tone = 0);
	const TArray<FKofteToast>& GetToasts() const { return Toasts; }
	bool ReportCommand(Kofte::ECommand C); // Ok değilse nedenini bildirir

	// dokunmatik
	void TouchMove(FVector2D Axis) { TouchAxis = Axis; }
	void TouchLook(FVector2D Pixels);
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
	int32 PhoneTab = 0;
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
	void OnRun(const FInputActionValue& V);
	void OnUse();
	void OnUseEnd();
	void OnPhone();
	void OnZoom(const FInputActionValue& V);
	void OnEvent(const Kofte::FEvent& E);
	void Welcome();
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
	float PhotoWait = 0.0f;
};
