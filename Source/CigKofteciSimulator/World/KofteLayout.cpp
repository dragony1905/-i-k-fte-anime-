#include "World/KofteLayout.h"
#include "Core/KofteAssets.h"
#include "Dom/JsonObject.h"

namespace
{
using FJson = TSharedPtr<FJsonObject>;

Kofte::FVec3 Vec(const FJson& O, const TCHAR* Key, Kofte::FVec3 Default = {})
{
	const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
	if (!O->TryGetArrayField(Key, A) || A->Num() < 2) return Default;
	auto N = [A](int32 I) { return A->IsValidIndex(I) ? static_cast<float>((*A)[I]->AsNumber()) : 0.0f; };
	return {N(0), N(1), N(2)};
}
float Num(const FJson& O, const TCHAR* Key, float Default = 0.0f) { double V = Default; O->TryGetNumberField(Key, V); return static_cast<float>(V); }
FString Text(const FJson& O, const TCHAR* Key) { FString V; O->TryGetStringField(Key, V); return V; }
template <class F> void Each(const FJson& Root, const TCHAR* Key, F&& Fn)
{
	const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
	if (!Root->TryGetArrayField(Key, A)) return;
	for (const TSharedPtr<FJsonValue>& V : *A) if (const FJson O = V->AsObject()) Fn(O);
}
} // namespace

bool FKofteLayout::Load(const FString& Name, Kofte::FVec3 Origin)
{
	const FJson Root = UKofteAssets::LoadJson(Name);
	if (!Root) return false;
	auto At = [&Origin](const FJson& O, const TCHAR* Key) { return KofteUE::ToUE(Vec(O, Key) + Origin); };
	auto Place = [&At](const FJson& O) { return FTransform(FRotator(0, KofteUE::MeshYaw(Num(O, TEXT("yaw"))), 0), At(O, TEXT("at")), FVector(Num(O, TEXT("scale"), 1.0f))); };

	Each(Root, TEXT("instances"), [&](const FJson& O)
	{
		FKofteItem I;
		I.Mesh = FName(*Text(O, TEXT("mesh")));
		I.Transform = Place(O);
		I.Tag = Text(O, TEXT("tag"));
		Items.Add(MoveTemp(I));
	});
	Each(Root, TEXT("lights"), [&](const FJson& O)
	{
		Lamps.Add({Text(O, TEXT("type")), Text(O, TEXT("tag")), At(O, TEXT("at")), FLinearColor(FColor::FromHex(Text(O, TEXT("color")))), Num(O, TEXT("radius_m"), 5.0f) * 100.0f, Num(O, TEXT("power"), 1.0f)});
	});
	Each(Root, TEXT("cables"), [&](const FJson& O) { Cables.Add({At(O, TEXT("a")), At(O, TEXT("b")), Num(O, TEXT("sag"), 0.4f) * 100.0f}); });
	Each(Root, TEXT("points"), [&](const FJson& O)
	{
		Points.Add({Text(O, TEXT("id")), Text(O, TEXT("kind")), Text(O, TEXT("tag")), At(O, TEXT("stand")), At(O, TEXT("target")), Num(O, TEXT("yaw")), Num(O, TEXT("radius_m"), 0.7f) * 100.0f});
	});
	Each(Root, TEXT("doors"), [&](const FJson& O)
	{
		const Kofte::FVec3 S = Vec(O, TEXT("slide"));
		Doors.Add({FName(*Text(O, TEXT("mesh"))), Place(O), KofteUE::ToUE(S), At(O, TEXT("trigger")), Num(O, TEXT("trigger_radius_m"), 1.5f) * 100.0f});
	});
	Each(Root, TEXT("seats"), [&](const FJson& O) { Seats.Add({At(O, TEXT("at")), At(O, TEXT("plate_at")), Num(O, TEXT("yaw")), Text(O, TEXT("tag"))}); });
	UE_LOG(LogKofte, Log, TEXT("%s: %d eşya, %d ışık, %d kablo, %d nokta"), *Name, Items.Num(), Lamps.Num(), Cables.Num(), Points.Num());
	return true;
}

bool KofteTagVisible(const FString& Tag, const Kofte::FShopState& Shop)
{
	using namespace Kofte;
	FString Kind, Id;
	if (!Tag.Split(TEXT(":"), &Kind, &Id)) return true;
	if (Kind == TEXT("decor"))
	{
		for (size_t I = 0; I < NumDecor; ++I) if (Id == KofteUE::Str(Info(static_cast<EDecor>(I)).Id)) return Shop.Decor[I];
	}
	else if (Kind == TEXT("upgrade") && Id.Len() > 1)
	{
		const int32 Need = FCString::Atoi(*Id.Right(1));
		const FString Name = Id.LeftChop(1);
		for (size_t I = 0; I < NumUpgrades; ++I) if (Name == KofteUE::Str(Info(static_cast<EUpgrade>(I)).Id)) return Shop.Upgrades[I] >= Need;
	}
	return false;
}
