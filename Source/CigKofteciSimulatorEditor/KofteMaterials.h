#pragma once
#include "CoreMinimal.h"

class FJsonObject;
class UMaterial;
class UMaterialInterface;
class UMaterialParameterCollection;
class UTexture2DArray;
class UVolumeTexture;

// materials.json içindeki opak bir malzemenin köşe verisine yazılabilen özeti
struct FKofteSurface
{
	FLinearColor Base = FLinearColor::White;
	int32 Slice = 0; // doku dizisindeki dilim; 0 dokusuz
	float Rough = 1.0f, Metal = 0.0f, Normal = 1.0f, Wet = 0.0f, Coat = 0.0f; // Coat: üst vernik
	int32 Id = 0; // köşe renginin alfasına yazılan numara
	bool bVertexColor = false, bTwoSided = false;
};

// Oyunun bütün malzemeleri kodla kurulur: ana malzemeler (HLSL düğümleri) ve RawAssets/materials.json içindeki örnekler.
struct FKofteMaterials
{
	bool Load(const FString& RawDir);                     // materials.json: Surfaces tablosu
	void BuildAll(const FString& RawDir, bool bArrays, bool bVolumes); // MPC, doku dizileri, ışık hacmi, ana malzemeler, M_* örnekleri, gökyüzü, yağmur
	UMaterialInterface* Character(const FString& Slot);   // "M_Player_Body", "M_Cust_OfficeMan_Face", "M_Cat_Fur"
	UMaterialInterface* Find(const FString& Name) const;
	TArray<UObject*> Made;                                // kaydedilecekler
	TMap<FString, FKofteSurface> Surfaces;                // tek malzemede birleşebilenler (adları M_*)

private:
	UMaterial* Surface(const TCHAR* Name, int32 Kind);    // 0 opak, 1 yaprak, 2 ışıklı, 3 cam, 4 birleşik opak
	UMaterial* Skin(const TCHAR* Name, bool bFace, bool bCloth = false);
	UMaterial* Sky();
	UMaterial* Rain();
	UMaterial* Mote();
	UMaterial* LiveText();                                // tabelaya oyunun yazdığı fiyat
	UMaterial* Contact();                                 // ayak altındaki temas gölgesi
	void BuildArrays(const FString& RawDir);
	UVolumeTexture* Volume(const FString& RawDir, const TCHAR* Name, bool bSRGB, bool bRebuild);
	TSharedPtr<FJsonObject> Root;
	TArray<FString> Sets;                                 // dizi dilimleri, 1'den başlar
	TMap<FString, UMaterial*> Masters;
	TMap<FString, UMaterialInterface*> Instances;
	UMaterialParameterCollection* Params = nullptr;
	UTexture2DArray *ArrayBc = nullptr, *ArrayN = nullptr, *ArrayOrm = nullptr;
	UVolumeTexture *VolSky = nullptr, *VolLamp = nullptr, *VolShop = nullptr;
};

namespace KofteImport
{
UPackage* NewPackage(const TCHAR* Folder, const FString& Name);
class UTexture2D* Texture(const FString& Name);           // /Game/Kofte/Textures altından
void Problem(const FString& Text);                        // aktarım hatalı sayılır, sonuç yayına çıkmaz
inline const TCHAR* Merged(bool bTwoSided) { return bTwoSided ? TEXT("M_Birlesik_Iki") : TEXT("M_Birlesik"); }
}
