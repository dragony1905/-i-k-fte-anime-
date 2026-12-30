/* CigKofteci.exe: paketin en üstündeki küçük başlatıcı. Asıl oyunu (CigKofteciSimulator\Binaries\Win64) aynı seçeneklerle açar. */
#define UNICODE
#define _UNICODE
#include <windows.h>
#include <wchar.h>

int WINAPI wWinMain(HINSTANCE a, HINSTANCE b, LPWSTR args, int show)
{
	static wchar_t dir[32768], cmd[65536];
	(void)a; (void)b; (void)show;
	GetModuleFileNameW(NULL, dir, 32767);
	wchar_t *cut = wcsrchr(dir, L'\\');
	if (cut) *cut = 0;
	swprintf(cmd, 65535, L"\"%ls\\CigKofteciSimulator\\Binaries\\Win64\\CigKofteciSimulator-Win64-Shipping.exe\" CigKofteciSimulator %ls", dir, args);
	STARTUPINFOW si = { sizeof si };
	PROCESS_INFORMATION pi;
	if (!CreateProcessW(NULL, cmd, NULL, NULL, FALSE, 0, NULL, dir, &si, &pi))
	{
		MessageBoxW(NULL, L"Oyun dosyaları bulunamadı. ZIP dosyasının tamamını bir klasöre çıkarıp CigKofteci.exe dosyasını oradan aç.", L"Çiğ Köfteci Simulator", MB_ICONERROR);
		return 1;
	}
	WaitForSingleObject(pi.hProcess, INFINITE);
	DWORD code = 0;
	GetExitCodeProcess(pi.hProcess, &code);
	return (int)code;
}
