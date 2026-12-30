#include "Core/KofteAssets.h"
#include "CigKofteciSimulator.h"
#include "Animation/AnimSequence.h"
#include "Dom/JsonObject.h"
#include "Engine/GameInstance.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Sound/SoundWave.h"

UKofteAssets* UKofteAssets::Get(const UObject* Context)
{
	const UGameInstance* GI = UGameplayStatics::GetGameInstance(Context);
	return GI ? GI->GetSubsystem<UKofteAssets>() : nullptr;
}

template <class T> T* UKofteAssets::Find(const TCHAR* Folder, const FString& Name, bool bQuiet)
{
	const FString Path = FString::Printf(TEXT("/Game/Kofte/%s/%s.%s"), Folder, *Name, *Name);
	if (const TObjectPtr<UObject>* Hit = Cache.Find(Path)) return Cast<T>(Hit->Get());
	T* Asset = MissingNames.Contains(Path) ? nullptr : LoadObject<T>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (Asset) Cache.Add(Path, Asset);
	else if (!MissingNames.Contains(Path))
	{
		if (!bQuiet) MissingNames.Add(Path);
		if (!bQuiet) UE_LOG(LogKofte, Warning, TEXT("Eksik varlık: %s"), *Path);
	}
	return Asset;
}

UStaticMesh* UKofteAssets::Mesh(FName Name, bool bQuiet) { return Find<UStaticMesh>(TEXT("Meshes"), Name.ToString(), bQuiet); }
USkeletalMesh* UKofteAssets::Character(FName Name) { return Find<USkeletalMesh>(TEXT("Characters"), Name.ToString()); }
UAnimSequence* UKofteAssets::Clip(FName Name) { return Find<UAnimSequence>(TEXT("Animations"), TEXT("A_") + Name.ToString()); }
USoundWave* UKofteAssets::Sound(FName Name) { return Find<USoundWave>(TEXT("Audio"), Name.ToString()); }
UMaterialInterface* UKofteAssets::Material(FName Name) { return Find<UMaterialInterface>(TEXT("Materials"), Name.ToString()); }
UTexture2D* UKofteAssets::Texture(FName Name, bool bQuiet) { return Find<UTexture2D>(TEXT("Textures"), Name.ToString(), bQuiet); }

TSharedPtr<FJsonObject> UKofteAssets::LoadJson(const FString& Name)
{
	const FString Path = FPaths::ProjectContentDir() / TEXT("Data") / Name + TEXT(".json");
	FString Text;
	TSharedPtr<FJsonObject> Root;
	if (!FFileHelper::LoadFileToString(Text, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root))
	{
		UE_LOG(LogKofte, Error, TEXT("Veri dosyası okunamadı: %s"), *Path);
		return nullptr;
	}
	return Root;
}
