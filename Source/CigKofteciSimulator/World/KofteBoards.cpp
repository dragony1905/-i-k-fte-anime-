// Dükkânın canlı tabelaları: menü panosu ile kaldırımdaki ayaklı panoya ekonomideki gerçek fiyat yazılır, cephedeki levha AÇIK/KAPALI olur.
// Fiyatın yeri dokuda boştur (Tools/Textures/signs_shop.py): eski fiyat hiçbir yerde kalmaz.
#include "World/KofteBoards.h"
#include "World/KofteShop.h"
#include "Core/KofteAssets.h"
#include "Core/KofteGameSubsystem.h"
#include "UI/KofteStyle.h"
#include "Components/StaticMeshComponent.h"
#include "Components/WidgetComponent.h"
#include "Materials/MaterialInterface.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SCanvas.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
const FVector2D MenuPx(680, 420), StandPx(360, 580); // signs_shop.py bölgelerinin tasarım ölçüsü
// Tasarımdaki yazı tabanından (Base) ve hizalama noktasından Slate yuvası
void Print(const TSharedRef<SCanvas>& On, FVector2D At, float Base, EHorizontalAlignment Align, const TSharedRef<SWidget>& What)
{
	constexpr double W = 240.0, H = 90.0;
	const double Left = Align == HAlign_Right ? At.X - W : Align == HAlign_Center ? At.X - W * 0.5 : At.X;
	On->AddSlot().Position(FVector2D(Left, At.Y - Base * 0.35 - H * 0.5)).Size(FVector2D(W, H))[SNew(SBox).HAlign(Align).VAlign(VAlign_Center)[What]];
}
} // namespace

// Fiyat yazısı: satıştan kaldırılan üründe "YOK" yazar. Size: tasarım pikseli
TSharedRef<SWidget> AKofteShop::Price(Kofte::EProduct P, float Size)
{
	return SNew(STextBlock)
		.Font(KofteUI::Font(Size * 0.75f, 2))
		.ColorAndOpacity(FLinearColor(FColor(0xF0, 0xCF, 0x7E)))
		.Text_Lambda([this, P]()
		{
			if (!Game || !Game->HasGame()) return KofteUE::YenText(Kofte::Info(P).FairPrice);
			const Kofte::FShopState& Shop = Game->Sim().Shop;
			Shown[Kofte::Idx(P)] = Shop.Price[Kofte::Idx(P)];
			return Shop.OnMenu[Kofte::Idx(P)] ? KofteUE::YenText(Shop.Price[Kofte::Idx(P)]) : INVTEXT("YOK");
		});
}

UWidgetComponent* KofteUE::AddBoard(AActor* On, const FTransform& Front, FVector2D Px, double WidthCm, const TSharedRef<SWidget>& What, float FarCm)
{
	UKofteAssets* Assets = UKofteAssets::Get(On);
	UMaterialInterface* Ink = Assets ? Assets->Material("M_CanliYazi") : nullptr;
	if (!Ink) return nullptr;
	UWidgetComponent* C = NewObject<UWidgetComponent>(On);
	C->SetupAttachment(On->GetRootComponent());
	if (FarCm > 0.0f) C->SetCullDistance(FarCm);
	C->SetWidgetSpace(EWidgetSpace::World);
	C->SetBlendMode(EWidgetBlendMode::Transparent);
	C->SetMaterial(0, Ink);
	C->SetDrawSize(Px);
	C->SetManuallyRedraw(true); // yalnız fiyat değişince çizilir
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetGenerateOverlapEvents(false);
	C->SetCastShadow(false);
	C->SetWindowFocusable(false);
	C->SetWorldTransform(FTransform(Front.GetRotation(), Front.GetLocation(), FVector(WidthCm / Px.X)));
	C->RegisterComponent();
	C->SetSlateWidget(What);
	return C;
}

void AKofteShop::AddBoard(const FTransform& Front, FVector2D Px, double WidthCm, const TSharedRef<SWidget>& What)
{
	if (UWidgetComponent* C = KofteUE::AddBoard(this, Front, Px, WidthCm, What)) Boards.Add(C);
}

void AKofteShop::BuildBoards()
{
	using namespace Kofte;
	const TArray<FKofteItem>& Items = GetLayout().Items;
	const FQuat Out(FRotator(0, 90, 0)); // pencere öğesinin önü +X, modellerin önü +Y
	if (const FKofteItem* Menu = Items.FindByPredicate([](const FKofteItem& I) { return I.Mesh == "SM_MenuBoard"; }))
	{
		// shop_furniture.py: 3,60 m pano, 4,8 cm çerçeve, merkezi tavandan 55 cm aşağıda
		constexpr double Frame = 4.8, Panel = (360.0 - 4.0 * Frame) / 3.0;
		struct FRow { EProduct P; int32 Panel; float X, Base, Size; };
		// menu_panel(): satır y = 98 + (h - 128) / 2n + (sık panelde 10, yoksa 3), aralık (h - 132) / n, yazı tabanı +4
		static const FRow Rows[] = {
			{EProduct::Durum, 0, 456, 153.7f, 37}, {EProduct::Durum, 0, 456, 249.7f, 37}, {EProduct::DurumMega, 0, 456, 345.7f, 37},
			{EProduct::Portion, 1, 47, 272, 48},
			{EProduct::Ayran, 2, 470, 141.2f, 37}, {EProduct::Salgam, 2, 470, 198.8f, 37}, {EProduct::Gazoz, 2, 470, 256.4f, 37}, {EProduct::Tea, 2, 470, 314.0f, 37}, {EProduct::Water, 2, 470, 371.6f, 37}};
		for (int32 I = 0; I < 3; ++I)
		{
			const TSharedRef<SCanvas> Page = SNew(SCanvas);
			for (const FRow& R : Rows) if (R.Panel == I) Print(Page, FVector2D(R.X, R.Base), R.Size, I == 1 ? HAlign_Left : HAlign_Right, Price(R.P, R.Size));
			AddBoard(FTransform(Out, FVector(-180.0 + Frame + Panel * 0.5 + I * (Panel + Frame), 2.2 + 0.4, -55.0)) * Menu->Transform, MenuPx, Panel, Page);
		}
	}
	if (const FKofteItem* Stand = Items.FindByPredicate([](const FKofteItem& I) { return I.Mesh == "SM_ShopSandwichBoard"; }))
	{
		// shop_furniture.py: 50 cm baskı, 13 derece geriye yatık iki yüz; baskının ortası yüzün dibinden Mid yukarıda
		constexpr double Width = 50.0, Tilt = 13.0;
		const double Mid = Width * StandPx.Y / StandPx.X * 0.5 + 9.5;
		const FQuat Lean(FRotator(Tilt, 0, 0)); // öne bakan yüz yukarı döner
		const FVector Normal = Lean.RotateVector(FVector::ForwardVector), Rise = Lean.RotateVector(FVector::UpVector);
		const FTransform Face(Lean, FVector(21.5, 0, 0.8) + Rise * Mid + Normal * 1.6);
		for (const double Yaw : {90.0, -90.0})
		{
			const TSharedRef<SCanvas> Page = SNew(SCanvas);
			Print(Page, FVector2D(StandPx.X * 0.5, 506), 58, HAlign_Center, Price(EProduct::Durum, 58));
			AddBoard(Face * FTransform(FRotator(0, Yaw, 0)) * Stand->Transform, StandPx, Width, Page);
		}
	}

	StateSign = NewObject<UStaticMeshComponent>(this);
	StateSign->SetMobility(EComponentMobility::Movable);
	StateSign->SetupAttachment(RootComponent);
	StateSign->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	StateSign->SetWorldLocation(KofteUE::ToUE(FVec2(Origin.X + 2.65f, Origin.Y - 0.10f), 2.32));
	StateSign->RegisterComponent();
	bSaysOpen = true; // ana menüde dükkân açık görünür
	if (UKofteAssets* Assets = UKofteAssets::Get(this)) StateSign->SetStaticMesh(Assets->Mesh("SM_ShopStateOpen"));
}

void AKofteShop::UpdateBoards()
{
	const Kofte::FGameSim& S = Game->Sim();
	const bool bOpen = S.Phase() == Kofte::EDayPhase::Open; // kapanış başlayınca yeni müşteri alınmaz: levha hemen döner
	if (bOpen != bSaysOpen)
	{
		bSaysOpen = bOpen;
		if (UKofteAssets* Assets = UKofteAssets::Get(this)) StateSign->SetStaticMesh(Assets->Mesh(bOpen ? FName("SM_ShopStateOpen") : FName("SM_ShopStateClosed")));
	}
	uint32 Hash = 17;
	for (size_t I = 0; I < Kofte::NumProducts; ++I) Hash = HashCombineFast(Hash, GetTypeHash(static_cast<int64>(S.Shop.Price[I]) * 2 + (S.Shop.OnMenu[I] ? 1 : 0)));
	if (Hash == PriceHash) return;
	PriceHash = Hash;
	for (UWidgetComponent* C : Boards) C->RequestRenderUpdate();
}
