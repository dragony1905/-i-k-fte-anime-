#pragma once
#include "Core/KofteTypes.h"

// Yerleşim dosyalarının (Data/*_layout.json) Unreal birimlerine çevrilmiş hâli
struct FKofteItem { FName Mesh; FTransform Transform; FString Tag; int32 Seat = -1; };
struct FKofteLamp { FString Type, Tag; FVector Pos; FLinearColor Color; float Radius = 500.0f, Power = 1.0f; };
struct FKofteCable { FVector A, B; float Sag = 40.0f; };
struct FKoftePoint { FString Id, Kind, Tag; FVector Stand, Target; float Yaw = 0.0f, Radius = 70.0f; };
struct FKofteDoor { FName Mesh; FTransform Transform; FVector Slide, Trigger; float Radius = 150.0f; };
struct FKofteSeat { FVector Pos, Plate; float Yaw = 0.0f; FString Tag; };

struct CIGKOFTECISIMULATOR_API FKofteLayout
{
	TArray<FKofteItem> Items;
	TArray<FKofteLamp> Lamps;
	TArray<FKofteCable> Cables;
	TArray<FKoftePoint> Points;
	TArray<FKofteDoor> Doors;
	TArray<FKofteSeat> Seats;
	// Origin: dosya yerel koordinattaysa planda nereye oturduğu (metre)
	bool Load(const FString& Name, Kofte::FVec3 Origin);
	const FKoftePoint* Point(const TCHAR* Id) const { return Points.FindByPredicate([Id](const FKoftePoint& P) { return P.Id == Id; }); }
};

// "upgrade:sign2", "decor:kilim" etiketleri: oyundaki duruma göre görünür mü?
bool KofteTagVisible(const FString& Tag, const Kofte::FShopState& Shop);
