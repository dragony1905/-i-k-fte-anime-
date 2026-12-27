// Unreal modül kaydı. Testler bu dosyayı derlemez.
#include "HAL/IConsoleManager.h"
#include "Modules/ModuleManager.h"

class FKofteCoreModule : public IModuleInterface
{
	virtual void StartupModule() override
	{
		// Motorun çizim ayarları bu iki değişkeni Cascade eklentisinde arar. Oyun Cascade kullanmaz; eklenti kapalıyken
		// eksiklik "hata" sayılıp komut satırı araçlarını başarısız gösterir. Değerler motorun varsayılanıdır.
		for (const TCHAR* Name : {TEXT("fx.GPUSimulationTextureSizeX"), TEXT("fx.GPUSimulationTextureSizeY")})
		{
			if (!IConsoleManager::Get().FindConsoleVariable(Name)) IConsoleManager::Get().RegisterConsoleVariable(Name, 1024, TEXT("Cascade eklentisi kapalıyken yer tutucu"));
		}
	}
};

IMPLEMENT_MODULE(FKofteCoreModule, KofteCore);
