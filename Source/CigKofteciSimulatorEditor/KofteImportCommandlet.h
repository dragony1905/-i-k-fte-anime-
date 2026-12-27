#pragma once
#include "Commandlets/Commandlet.h"
#include "KofteImportCommandlet.generated.h"

// RawAssets/ altındaki her şeyi /Game/Kofte altına aktarır; elle hiçbir editör işlemi gerekmez.
// UnrealEditor-Cmd CigKofteciSimulator.uproject -run=KofteImport [-Yalniz=Textures,Materials,Meshes,Characters,Audio,Map] -unattended -nullrhi
UCLASS()
class UKofteImportCommandlet : public UCommandlet
{
	GENERATED_BODY()

public:
	UKofteImportCommandlet();
	virtual int32 Main(const FString& Params) override;
};
