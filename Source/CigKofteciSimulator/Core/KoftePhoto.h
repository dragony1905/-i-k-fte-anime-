#pragma once
#include "CoreMinimal.h"

namespace KoftePhoto
{
// Çekilen fotoğrafı oyuncunun bulabileceği yere koyar: telefonda galeri, tarayıcıda indirilenler, bilgisayarda klasörün kendisi.
// Dönen yazı oyuncuya gösterilir.
CIGKOFTECISIMULATOR_API FText Share(const FString& File);
}
