#include "Kofte/GameSim.h"

namespace Kofte
{
namespace
{
constexpr FFurnitureInfo EvKatalog[NumFurniture] = {
	//  kimlik      ad            fiyat   en boy konfor serili duvar model
	{"yatak", "Yatak", 24000, 10, 20, 30, false, false, "SM_Bed"},
	{"futon", "Futon", 9500, 10, 19, 20, false, false, "SM_Futon"},
	{"masa", "Masa", 6500, 7, 7, 6, false, false, "SM_Table2"},
	{"sandalye", "Sandalye", 2500, 5, 5, 3, false, false, "SM_Chair"},
	{"koltuk", "Koltuk", 28000, 16, 8, 18, false, false, "SM_Sofa"},
	{"kitaplik", "Kitaplık", 7500, 10, 4, 7, false, false, "SM_BookShelfSmall"},
	{"dolap", "Dolap", 14000, 9, 5, 4, false, false, "SM_StaffLocker"},
	{"hali", "Halı", 5500, 16, 12, 8, true, false, "SM_Rug"},
	{"lamba", "Lamba", 3200, 4, 4, 5, false, false, "SM_FloorLamp"},
	{"saksi", "Saksı", 1800, 5, 4, 4, false, false, "SM_PotPlantA"},
	{"televizyon", "Televizyon", 22000, 10, 4, 14, false, false, "SM_TvStand"},
	{"resim", "Resim", 1500, 10, 2, 4, false, true, "SM_FrameSet"},
};

// Bütün geometri 5 cm'lik tam sayı birimindedir: her derleyicide aynı sonuç
constexpr int32_t EvX = 64, EvY = 104;           // oda: x -64..64, y 0..104
constexpr int32_t EvKapiX = 11, EvKapiY = 20;    // kapı önünde boş kalan 1,1 x 1,0 m
constexpr int32_t EvKanat = 19;                  // kapı yarı genişliği (0,95 m): o duvar parçasına resim asılmaz
constexpr int32_t EvYari = 5;                    // yürüyen: 0,5 x 0,5 m

struct FEvKutu
{
	int32_t X0, Y0, X1, Y1;
	bool Cakisir(const FEvKutu& O) const { return X0 < O.X1 && O.X0 < X1 && Y0 < O.Y1 && O.Y0 < Y1; }
};
FEvKutu EvKutusu(const FPlaced& P)
{
	const FFurnitureInfo& I = EvKatalog[Idx(P.Kind)];
	const int32_t HW = P.Turn % 2 ? I.D : I.W, HD = P.Turn % 2 ? I.W : I.D;
	return {2 * P.X - HW, 2 * P.Y - HD, 2 * P.X + HW, 2 * P.Y + HD};
}
bool EvDuvarda(const FPlaced& P, const FEvKutu& B)
{
	switch (P.Turn) // arka yüz hangi duvarda
	{
	case 0: return B.Y1 == EvY;
	case 1: return B.X0 == -EvX;
	case 2: return B.Y0 == 0 && (B.X1 <= -EvKanat || B.X0 >= EvKanat);
	default: return B.X1 == EvX;
	}
}
bool EvYataktir(EFurniture K) { return K == EFurniture::Bed || K == EFurniture::Futon; }

// Kapıdan her yatağın bir kenarına yarım metre genişlikte yol var mı
bool EvYolVar(const std::vector<FEvKutu>& Kati, const std::vector<FEvKutu>& Yataklar)
{
	if (Yataklar.empty()) return true;
	constexpr int32_t NX = 2 * (EvX - EvYari) + 1, NY = EvY - 2 * EvYari + 1;
	std::vector<uint8_t> Kapali(static_cast<size_t>(NX * NY), 0); // 1: dolu ya da gezildi
	auto Sira = [](int32_t I, int32_t J) { return static_cast<size_t>(J * NX + I); };
	for (const FEvKutu& B : Kati)
		for (int32_t J = std::max(0, B.Y0 - 2 * EvYari + 1); J <= std::min(NY - 1, B.Y1 - 1); ++J)
			for (int32_t I = std::max(0, B.X0 + EvX - 2 * EvYari + 1); I <= std::min(NX - 1, B.X1 + EvX - 1); ++I) Kapali[Sira(I, J)] = 1;
	std::vector<uint8_t> Varildi(Yataklar.size(), 0);
	std::vector<int32_t> Kuyruk;
	auto Gir = [&](int32_t I, int32_t J)
	{
		if (I < 0 || J < 0 || I >= NX || J >= NY || Kapali[Sira(I, J)]) return;
		Kapali[Sira(I, J)] = 1;
		Kuyruk.push_back(J * NX + I);
	};
	Gir(EvX - EvYari, 1); // kapının hemen içi
	for (size_t N = 0; N < Kuyruk.size(); ++N)
	{
		const int32_t I = Kuyruk[N] % NX, J = Kuyruk[N] / NX;
		const int32_t CX = I - EvX + EvYari, CY = J + EvYari;
		for (size_t Y = 0; Y < Yataklar.size(); ++Y)
		{
			const FEvKutu& B = Yataklar[Y];
			const int32_t GapX = std::max(B.X0 - (CX + EvYari), (CX - EvYari) - B.X1);
			const int32_t GapY = std::max(B.Y0 - (CY + EvYari), (CY - EvYari) - B.Y1);
			// kenara en çok 10 cm kala ve kenarın boyunca (köşeden değil)
			if ((CX >= B.X0 && CX <= B.X1 && GapY >= 0 && GapY <= 2) || (CY >= B.Y0 && CY <= B.Y1 && GapX >= 0 && GapX <= 2)) Varildi[Y] = 1;
		}
		Gir(I + 1, J); Gir(I - 1, J); Gir(I, J + 1); Gir(I, J - 1);
	}
	return std::find(Varildi.begin(), Varildi.end(), 0) == Varildi.end();
}

// P'nin konumu odadaki öteki eşyalarla uyuşuyor mu
EPlaceResult EvUygun(const std::vector<FPlaced>& Items, const FPlaced& P)
{
	const FFurnitureInfo& I = EvKatalog[Idx(P.Kind)];
	const FEvKutu B = EvKutusu(P);
	if (B.X0 < -EvX || B.X1 > EvX || B.Y0 < 0 || B.Y1 > EvY) return EPlaceResult::OutOfRoom;
	if (I.bWall && !EvDuvarda(P, B)) return EPlaceResult::NeedsWall;
	if (!I.bFlat && !I.bWall && B.Cakisir({-EvKapiX, 0, EvKapiX, EvKapiY})) return EPlaceResult::BlocksDoor;
	std::vector<FEvKutu> Kati, Yataklar;
	for (const FPlaced& O : Items)
	{
		if (!O.bPlaced || O.Uid == P.Uid) continue;
		const FFurnitureInfo& J = EvKatalog[Idx(O.Kind)];
		const FEvKutu C = EvKutusu(O);
		// halı halıyla, resim resimle (ve boyu duvarı kaplayan dolapla), katı eşya katı eşyayla çakışamaz
		const bool bSameLayer = I.bFlat == J.bFlat && I.bWall == J.bWall;
		const bool bHidden = (I.bWall && O.Kind == EFurniture::Wardrobe) || (J.bWall && P.Kind == EFurniture::Wardrobe);
		if ((bSameLayer || bHidden) && B.Cakisir(C)) return EPlaceResult::Overlap;
		if (J.bFlat || J.bWall) continue;
		Kati.push_back(C);
		if (EvYataktir(O.Kind)) Yataklar.push_back(C);
	}
	if (!I.bFlat && !I.bWall)
	{
		Kati.push_back(B);
		if (EvYataktir(P.Kind)) Yataklar.push_back(B);
		if (!EvYolVar(Kati, Yataklar)) return EPlaceResult::BlocksPath;
	}
	return EPlaceResult::Ok;
}
} // namespace

const FFurnitureInfo& Info(EFurniture V) { return EvKatalog[Idx(V)]; }

const char* PlaceTr(EPlaceResult R)
{
	switch (R)
	{
	case EPlaceResult::Ok: return "Yerleştirildi";
	case EPlaceResult::NoHome: return "Henüz evin yok";
	case EPlaceResult::NoItem: return "Böyle bir eşyan yok";
	case EPlaceResult::OffGrid: return "Izgaraya oturmuyor";
	case EPlaceResult::BadTurn: return "Yalnızca çeyrek dönüşlerle çevrilir";
	case EPlaceResult::OutOfRoom: return "Odanın dışına taşıyor";
	case EPlaceResult::Overlap: return "Başka bir eşyayla çakışıyor";
	case EPlaceResult::BlocksDoor: return "Kapının önü boş kalmalı";
	case EPlaceResult::NeedsWall: return "Duvara yaslanmalı";
	case EPlaceResult::BlocksPath: return "Kapıdan yatağa yol kalmıyor";
	case EPlaceResult::WardrobeFull: return "Dolabın içi dolu; önce boşalt";
	default: return "";
	}
}

// ================================================================= ev
const FPlaced* FHome::Find(int32_t Uid) const
{
	for (const FPlaced& P : Items) if (P.Uid == Uid) return &P;
	return nullptr;
}

int32_t FHome::CountPlaced(EFurniture Kind) const
{
	int32_t N = 0;
	for (const FPlaced& P : Items) N += P.bPlaced && P.Kind == Kind ? 1 : 0;
	return N;
}

float FHome::Comfort() const
{
	float Sum = 0.0f;
	for (size_t K = 0; K < NumFurniture; ++K)
	{
		float Worth = static_cast<float>(EvKatalog[K].Comfort);
		for (int32_t N = CountPlaced(static_cast<EFurniture>(K)); N > 0; --N, Worth *= 0.5f) Sum += Worth; // ikincisi yarım sayılır
	}
	return 1.0f - std::exp(-Sum / 45.0f);
}

int32_t FHome::WardrobeCount() const
{
	int32_t N = 0;
	for (int32_t V : Wardrobe) N += V;
	return N;
}

EPlaceResult FHome::Check(int32_t Uid, FVec2 At, int32_t YawDeg) const
{
	if (!bOwned) return EPlaceResult::NoHome;
	const FPlaced* Old = Find(Uid);
	if (!Old) return EPlaceResult::NoItem;
	if (YawDeg % 90 != 0) return EPlaceResult::BadTurn;
	if (!(std::fabs(At.X) <= 100.0f && std::fabs(At.Y) <= 100.0f)) return EPlaceResult::OutOfRoom; // NaN da buraya düşer
	const float Gx = At.X * 10.0f, Gy = At.Y * 10.0f;
	if (std::fabs(Gx - std::round(Gx)) > 0.01f || std::fabs(Gy - std::round(Gy)) > 0.01f) return EPlaceResult::OffGrid;
	FPlaced P = *Old;
	P.X = static_cast<int32_t>(std::lround(Gx));
	P.Y = static_cast<int32_t>(std::lround(Gy));
	P.Turn = static_cast<uint8_t>(((YawDeg / 90) % 4 + 4) % 4);
	return EvUygun(Items, P);
}

EPlaceResult FHome::Place(int32_t Uid, FVec2 At, int32_t YawDeg)
{
	const EPlaceResult R = Check(Uid, At, YawDeg);
	if (R != EPlaceResult::Ok) return R;
	for (FPlaced& P : Items)
	{
		if (P.Uid != Uid) continue;
		P.bPlaced = true;
		P.X = static_cast<int32_t>(std::lround(At.X * 10.0f));
		P.Y = static_cast<int32_t>(std::lround(At.Y * 10.0f));
		P.Turn = static_cast<uint8_t>(((YawDeg / 90) % 4 + 4) % 4);
	}
	return R;
}

bool FHome::CanLoseWardrobe(const FPlaced& P) const
{
	return !P.bPlaced || P.Kind != EFurniture::Wardrobe || WardrobeCount() <= WardrobeCapacity() - WardrobeSlots;
}

EPlaceResult FHome::Store(int32_t Uid)
{
	if (!bOwned) return EPlaceResult::NoHome;
	for (FPlaced& P : Items)
	{
		if (P.Uid != Uid) continue;
		if (!CanLoseWardrobe(P)) return EPlaceResult::WardrobeFull;
		P.bPlaced = false;
		P.X = P.Y = 0;
		P.Turn = 0;
		return EPlaceResult::Ok;
	}
	return EPlaceResult::NoItem;
}

EPlaceResult FHome::Remove(int32_t Uid)
{
	if (!bOwned) return EPlaceResult::NoHome;
	for (size_t I = 0; I < Items.size(); ++I)
	{
		if (Items[I].Uid != Uid) continue;
		if (!CanLoseWardrobe(Items[I])) return EPlaceResult::WardrobeFull;
		Items.erase(Items.begin() + static_cast<std::ptrdiff_t>(I));
		return EPlaceResult::Ok;
	}
	return EPlaceResult::NoItem;
}

void FHome::Sanitize()
{
	if (!bOwned) { *this = FHome(); return; }
	std::vector<FPlaced> Read;
	Read.swap(Items);
	NextUid = Clamp(NextUid, 1, 1000000);
	for (FPlaced P : Read)
	{
		if (Items.size() >= MaxItems || Idx(P.Kind) >= NumFurniture) continue;
		if (P.Uid <= 0 || P.Uid > 1000000 || Find(P.Uid)) P.Uid = NextUid;
		while (Find(P.Uid)) ++P.Uid;
		NextUid = std::max(NextUid, P.Uid + 1);
		const bool bFits = P.bPlaced && P.Turn < 4 && P.X >= -32 && P.X <= 32 && P.Y >= 0 && P.Y <= 52 && EvUygun(Items, P) == EPlaceResult::Ok;
		if (!bFits) { P.bPlaced = false; P.X = P.Y = 0; P.Turn = 0; }
		Items.push_back(P);
	}
	int32_t Room = WardrobeCapacity();
	for (int32_t& V : Wardrobe) { V = Clamp(V, 0, Room); Room -= V; }
	RestLevel = RestLevel >= 0.0f ? std::min(RestLevel, 1.0f) : 0.0f; // NaN da 0 olur
}

// ================================================================= oyun komutları
ECommand FGameSim::BuyHome()
{
	if (Home.bOwned) return ECommand::Invalid;
	if (Cash < FHome::Price) return ECommand::NoMoney;
	Book(ELedger::Investment, FHome::Price);
	Home.bOwned = true;
	return ECommand::Ok;
}

ECommand FGameSim::BuyFurniture(EFurniture Kind, int32_t* OutUid)
{
	if (!Home.bOwned) return ECommand::Locked;
	if (Idx(Kind) >= NumFurniture) return ECommand::Invalid;
	if (Home.Items.size() >= FHome::MaxItems) return ECommand::TrayFull;
	if (Cash < Info(Kind).Price) return ECommand::NoMoney;
	Book(ELedger::Investment, Info(Kind).Price);
	FPlaced P;
	P.Uid = Home.NextUid++;
	P.Kind = Kind;
	Home.Items.push_back(P);
	if (OutUid) *OutUid = P.Uid;
	return ECommand::Ok;
}

EPlaceResult FGameSim::SellFurniture(int32_t Uid)
{
	const FPlaced* P = Home.Find(Uid);
	const FYen Back = P ? Info(P->Kind).Price / 2 : 0;
	const EPlaceResult R = Home.Remove(Uid);
	if (R == EPlaceResult::Ok) Book(ELedger::Investment, -Back); // yatırımdan geri dönen para
	return R;
}

ECommand FGameSim::WardrobePut(EGood G)
{
	if (!Home.bOwned) return ECommand::Locked;
	if (Idx(G) >= NumGoods) return ECommand::Invalid;
	if (Life.Bag[Idx(G)] <= 0) return ECommand::NoStock;
	if (Home.WardrobeCount() >= Home.WardrobeCapacity()) return ECommand::TrayFull;
	--Life.Bag[Idx(G)];
	++Home.Wardrobe[Idx(G)];
	return ECommand::Ok;
}

ECommand FGameSim::WardrobeTake(EGood G)
{
	if (!Home.bOwned) return ECommand::Locked;
	if (Idx(G) >= NumGoods) return ECommand::Invalid;
	if (Home.Wardrobe[Idx(G)] <= 0) return ECommand::NoStock;
	if (Life.Bag[Idx(G)] >= 9) return ECommand::TrayFull; // çantanın sınırı (Buy ile aynı)
	--Home.Wardrobe[Idx(G)];
	++Life.Bag[Idx(G)];
	return ECommand::Ok;
}

ECommand FGameSim::SleepAtHome()
{
	if (!Home.bOwned) return ECommand::Locked;
	if (!Home.HasBed()) return ECommand::Invalid;
	const float Rest = Home.Comfort();
	const ECommand R = EndDay();
	if (R != ECommand::Ok) return R;
	Home.RestedDay = Clock.Day;
	Home.RestLevel = Rest;
	return R;
}
} // namespace Kofte
