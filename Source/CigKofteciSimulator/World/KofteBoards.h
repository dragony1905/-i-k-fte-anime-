#pragma once
#include "CoreMinimal.h"

class AActor;
class SWidget;
class UWidgetComponent;

// Dünyadaki canlı yazı: modelin yüzüne oturan saydam düzlem. Yalnız RequestRenderUpdate çağrılınca yeniden çizilir.
namespace KofteUE
{
UWidgetComponent* AddBoard(AActor* On, const FTransform& Front, FVector2D Px, double WidthCm, const TSharedRef<SWidget>& What, float FarCm = 0.0f);
}
