#pragma once
#include "Kofte/GameSim.h"

// Haritada gösterilen yerler ve görev işaretleri. Resim: Tools/UI/harita_uret.py
namespace Kofte
{
struct FPlace
{
	const char* NameTr;
	const char* Icon;      // Content/UI/Icons
	FVec2 At;              // kapının önü ya da yerin ortası
	bool bMajor;           // uzaklaşmış haritada da adı yazılır
};
KOFTECORE_API std::vector<FPlace> MapPlaces(const FGameSim& S); // gizli bar ancak bulununca listeye girer

struct FMapGoal { FVec2 At; bool bFavor; }; // false: görev panosundaki görev, true: komşu ricası
KOFTECORE_API int32_t ActiveQuest(const FGameSim& S);           // panoda yazan görev; kalmadıysa -1
KOFTECORE_API std::vector<FMapGoal> MapGoals(const FGameSim& S, FVec2 Me);
} // namespace Kofte
