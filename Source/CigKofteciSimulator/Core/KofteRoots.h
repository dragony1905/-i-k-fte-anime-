#pragma once
#include "UObject/Object.h"
#include "KofteRoots.generated.h"

// Pakete girecek varlıkların kökü (tree shaking): oyunun adıyla yüklediği varlıklar içe aktarırken buraya yazılır, paketleyici yalnızca
// bunları ve bunların kullandıklarını alır. Listede olmayan (parçalara birleşmiş ya da hiç kullanılmayan) varlık pakete girmez.
UCLASS()
class CIGKOFTECISIMULATOR_API UKofteRoots : public UObject
{
	GENERATED_BODY()

public:
	UPROPERTY() TArray<TObjectPtr<UObject>> Items;
};
