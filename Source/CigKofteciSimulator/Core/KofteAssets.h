#pragma once
#include "Subsystems/GameInstanceSubsystem.h"
#include "KofteAssets.generated.h"

class UAnimSequence;
class UMaterialInterface;
class USkeletalMesh;
class USoundWave;
class UStaticMesh;
class UTexture2D;

// Varlıkları adıyla bulur (/Game/Kofte/<Tür>/<Ad>). Blueprint ya da elle bağlanan başvuru gerekmez;
// içe aktarma komutu aynı adları üretir. Bulunamayan her ad bir kez günlüğe yazılır.
UCLASS()
class CIGKOFTECISIMULATOR_API UKofteAssets : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	static UKofteAssets* Get(const UObject* Context);

	UStaticMesh* Mesh(FName Name, bool bQuiet = false);
	USkeletalMesh* Character(FName Name);
	UAnimSequence* Clip(FName Name);       // "Walk" -> A_Walk
	USoundWave* Sound(FName Name);         // "S_DoorChime"
	UMaterialInterface* Material(FName Name);
	UTexture2D* Texture(FName Name, bool bQuiet = false);
	void Forget(const FString& Path) { Cache.Remove(Path); } // kaldırılan bölgenin varlığı bellekte tutulmasın
	const TSet<FString>& Missing() const { return MissingNames; }

	// Data/<Ad>.json okur
	static TSharedPtr<class FJsonObject> LoadJson(const FString& Name);

private:
	template <class T> T* Find(const TCHAR* Folder, const FString& Name, bool bQuiet = false);
	UPROPERTY() TMap<FString, TObjectPtr<UObject>> Cache;
	TSet<FString> MissingNames;
};
