#pragma once
#include "CoreMinimal.h"
#include "CigKofteciSimulator.h"
#include "Kofte/GameSim.h"

// Çekirdek (metre, sağ elli, yaw 0 = güney) ile Unreal (cm, sol elli) arasındaki tek dönüşüm noktası.
namespace KofteUE
{
inline FVector ToUE(Kofte::FVec2 P, double Z = 0.0) { return FVector(P.X * 100.0, -P.Y * 100.0, Z * 100.0); }
inline FVector ToUE(const Kofte::FVec3& P) { return FVector(P.X * 100.0, -P.Y * 100.0, P.Z * 100.0); }
inline Kofte::FVec2 FromUE(const FVector& V) { return Kofte::FVec2(static_cast<float>(V.X / 100.0), static_cast<float>(-V.Y / 100.0)); }
inline float MeshYaw(float PlanYaw) { return -PlanYaw; }          // modellerin önü +Y
inline float ActorYaw(float PlanYaw) { return 90.0f - PlanYaw; }  // aktörlerin önü +X
inline float PlanYaw(float ActorYawDeg) { return 90.0f - ActorYawDeg; }

inline FString Str(const char* S) { return FString(UTF8_TO_TCHAR(S)); }
inline FString Str(const std::string& S) { return Str(S.c_str()); }
inline FText Txt(const char* S) { return FText::FromString(Str(S)); }
inline FText Txt(const std::string& S) { return FText::FromString(Str(S)); }

// Sayılar cihazın dilinden bağımsız Türkçe yazılır: 12500 -> "12.500", 3.2 -> "3,2"
inline FString Group(int64 V)
{
	FString D = FString::Printf(TEXT("%lld"), FMath::Abs(V));
	for (int32 I = D.Len() - 3; I > 0; I -= 3) D.InsertAt(I, TEXT("."));
	return (V < 0 ? TEXT("-") : TEXT("")) + D;
}
inline FText Num(double V) { return FText::FromString(Group(FMath::RoundToInt64(V))); }
inline FText Dec(double V, int32 Digits)
{
	FString S = Digits == 1 ? FString::Printf(TEXT("%.1f"), V) : FString::Printf(TEXT("%.2f"), V);
	S.ReplaceCharInline(TEXT('.'), TEXT(','));
	return FText::FromString(S);
}
inline FString Yen(int64 V) { return Group(V) + TEXT(" ¥"); }
inline FText YenText(int64 V) { return FText::FromString(Yen(V)); }
} // namespace KofteUE
