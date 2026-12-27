#pragma once
#include "CoreMinimal.h"

class UMaterial;
class UMaterialInterface;
class UMaterialParameterCollection;

// Oyunun bütün malzemeleri kodla kurulur: ana malzemeler (HLSL düğümleri) ve RawAssets/materials.json içindeki örnekler.
struct FKofteMaterials
{
	bool BuildAll(const FString& RawDir);                 // MPC, ana malzemeler, M_* örnekleri, gökyüzü, yağmur
	UMaterialInterface* Character(const FString& Slot);   // "M_Player_Body", "M_Cust_OfficeMan_Face", "M_Cat_Fur"
	UMaterialInterface* Find(const FString& Name) const;
	TArray<UObject*> Made;                                // kaydedilecekler

private:
	UMaterial* Surface(const TCHAR* Name, int32 Kind);    // 0 opak, 1 yaprak, 2 ışıklı, 3 cam
	UMaterial* Skin(const TCHAR* Name, bool bFace);
	UMaterial* Sky();
	UMaterial* Rain();
	TMap<FString, UMaterial*> Masters;
	TMap<FString, UMaterialInterface*> Instances;
	UMaterialParameterCollection* Params = nullptr;
};

namespace KofteImport
{
UPackage* NewPackage(const TCHAR* Folder, const FString& Name);
class UTexture2D* Texture(const FString& Name);           // /Game/Kofte/Textures altından
}
