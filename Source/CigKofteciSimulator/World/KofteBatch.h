#pragma once
#include "World/KofteLayout.h"

// Çizimlerin bölgelere toplanması. Kuralı hem içe aktarıcı (parçaları kurar) hem oyun (yerleştirir) buradan okur.
//  - Mahallede az geçen modeller (bina, tabela, otomat...) 12 m'lik bölgelerde tek modele birleşir: bölge başına birkaç çizim çağrısı,
//    kameranın dışında ya da binanın arkasında kalan bölge hiç çizilmez.
//  - Çok tekrarlananlar (tel örgü, klima, ray) örneklenir; bellekte tek kopya durur, 48 m'lik bölgelere ayrılır.
//  - Yükseltmeye bağlı görünenler, noren, zemin ve ufuk ayrı kalır.
namespace KofteBatch
{
constexpr int32 MergeLimit = 12;
constexpr double Cell = 1200.0, Region = 4800.0; // cm

struct FChunk { FString Name; TArray<int32> Items; };

inline bool IsPlain(const FKofteItem& I) { return !I.Tag.Contains(TEXT(":")) && I.Tag != TEXT("tren"); } // ":" içermeyen etiketler yalnızca bilgi
inline bool StaysAlone(const FKofteItem& I)
{
	const FString N = I.Mesh.ToString();
	return N.StartsWith(TEXT("SM_Ground")) || N == TEXT("SM_BackdropHills") || N == TEXT("SM_ShopNoren");
}

// Bölgenin parça adlarının öneki; dükkân tek parçadır
inline FString Prefix(const FString& LayoutName)
{
	if (LayoutName.StartsWith(TEXT("shop"))) return TEXT("SM_Parca_Dukkan");
	return LayoutName.StartsWith(TEXT("neighborhood")) ? FString(TEXT("SM_Parca")) : TEXT("SM_Parca_") + LayoutName.LeftChop(7); // "_layout"
}

// Birleşecek eşyalar; Merged[i] doğruysa i. eşya parçaların içindedir
inline TArray<FChunk> Plan(const FKofteLayout& L, const FString& Name0, TBitArray<>* Merged = nullptr)
{
	const bool bShop = Name0.EndsWith(TEXT("Dukkan"));
	TMap<FName, int32> Count;
	for (const FKofteItem& I : L.Items) if (IsPlain(I)) ++Count.FindOrAdd(I.Mesh);
	if (Merged) Merged->Init(false, L.Items.Num());
	TArray<FChunk> Out;
	for (int32 K = 0; K < L.Items.Num(); ++K)
	{
		const FKofteItem& I = L.Items[K];
		if (!IsPlain(I) || StaysAlone(I) || Count[I.Mesh] > MergeLimit) continue;
		const FVector P = I.Transform.GetLocation();
		const FString Name = bShop ? Name0 : FString::Printf(TEXT("%s_%d_%d"), *Name0, FMath::FloorToInt32(P.X / Cell) + 10, FMath::FloorToInt32(P.Y / Cell) + 10);
		FChunk* C = Out.FindByPredicate([&Name](const FChunk& X) { return X.Name == Name; });
		if (!C) C = &Out.Add_GetRef({Name, {}});
		C->Items.Add(K);
		if (Merged) (*Merged)[K] = true;
	}
	return Out;
}
} // namespace KofteBatch
