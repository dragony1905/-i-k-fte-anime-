#include "Test.h"
#include <chrono>
#include <cstring>

int GFailures = 0;
int GChecks = 0;
std::vector<FTestCase>& AllTests() { static std::vector<FTestCase> V; return V; }

int main(int Argc, char** Argv)
{
	const char* Filter = Argc > 1 ? Argv[1] : nullptr;
	int Ran = 0, Bad = 0;
	for (const FTestCase& T : AllTests())
	{
		if (Filter && std::strcmp(Filter, T.Group) != 0) continue;
		const int Before = GFailures;
		const auto T0 = std::chrono::steady_clock::now();
		T.Fn();
		const double Ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - T0).count();
		++Ran;
		const bool bOk = GFailures == Before;
		Bad += bOk ? 0 : 1;
		std::printf("%s %-12s %-44s %8.1f ms\n", bOk ? "[ GEÇTİ ]" : "[ KALDI ]", T.Group, T.Name, Ms);
	}
	std::printf("\n%d test, %d denetim, %d başarısız test\n", Ran, GChecks, Bad);
	if (Ran == 0) { std::printf("Bu adla test yok\n"); return 2; }
	return Bad == 0 ? 0 : 1;
}
