// Oyuncunun evi: satın alma, yerleştirme, yol, dolap, satış, uyku, kayıt
#include "AutoPlayer.h"
#include "Test.h"
using namespace Kofte;

namespace
{
FGameSim EvliSim(uint64_t Seed = 5)
{
	FGameSim G(Seed);
	G.Cash = 2000000;
	CHECK(G.BuyHome() == ECommand::Ok);
	return G;
}
int32_t EvAl(FGameSim& G, EFurniture K)
{
	int32_t Uid = 0;
	CHECK(G.BuyFurniture(K, &Uid) == ECommand::Ok);
	return Uid;
}
int32_t EvKoy(FGameSim& G, EFurniture K, float X, float Y, int32_t Yaw = 0)
{
	const int32_t Uid = EvAl(G, K);
	const EPlaceResult R = G.Home.Place(Uid, {X, Y}, Yaw);
	CHECK_MSG(R == EPlaceResult::Ok, "%s (%.1f; %.1f) %d: %s", Info(K).Id, X, Y, Yaw, PlaceTr(R));
	return Uid;
}
void EvGece(FGameSim& G) { G.CloseShop(); CHECK(G.Phase() == EDayPhase::Night); }
void EvPut32(std::vector<uint8_t>& D, size_t At, uint32_t V) { for (int I = 0; I < 4; ++I) D[At + static_cast<size_t>(I)] = static_cast<uint8_t>(V >> (8 * I)); }
std::vector<uint8_t> EvBaytlar(FHome H) { FSaveArchive A = FSaveArchive::Writer(SaveVersion); A & H; return A.Bytes(); }
// Kaydın sonundaki ev bölümünü değiştirip başlığı yeniden imzalar
std::vector<uint8_t> EvDegistir(const std::vector<uint8_t>& Save, size_t OldHome, const std::vector<uint8_t>& NewHome, uint32_t Version)
{
	std::vector<uint8_t> Out(Save.begin(), Save.end() - static_cast<std::ptrdiff_t>(OldHome));
	Out.insert(Out.end(), NewHome.begin(), NewHome.end());
	EvPut32(Out, 4, Version);
	EvPut32(Out, 8, static_cast<uint32_t>(Out.size() - 16));
	EvPut32(Out, 12, Crc32(Out.data() + 16, Out.size() - 16));
	return Out;
}
struct FEvAlan { float X0, Y0, X1, Y1; };
FEvAlan EvAlani(const FPlaced& P)
{
	const FFurnitureInfo& I = Info(P.Kind);
	const float W = 0.05f * static_cast<float>(P.Turn % 2 ? I.D : I.W), D = 0.05f * static_cast<float>(P.Turn % 2 ? I.W : I.D);
	return {P.At().X - W, P.At().Y - D, P.At().X + W, P.At().Y + D};
}
void EvDegismezler(const FGameSim& G)
{
	const FHome& H = G.Home;
	CHECK(G.Cash >= 0);
	CHECK(H.Items.size() <= FHome::MaxItems);
	CHECK(H.WardrobeCount() <= H.WardrobeCapacity());
	for (size_t I = 0; I < NumGoods; ++I) CHECK(H.Wardrobe[I] >= 0 && G.Life.Bag[I] >= 0 && G.Life.Bag[I] <= 9);
	for (size_t I = 0; I < H.Items.size(); ++I)
	{
		const FPlaced& A = H.Items[I];
		for (size_t J = I + 1; J < H.Items.size(); ++J) CHECK(A.Uid != H.Items[J].Uid);
		if (!A.bPlaced) continue;
		const FEvAlan P = EvAlani(A);
		CHECK(P.X0 >= -3.2001f && P.X1 <= 3.2001f && P.Y0 >= -0.0001f && P.Y1 <= 5.2001f);
		CHECK(H.Check(A.Uid, A.At(), A.Yaw()) == EPlaceResult::Ok); // yol dahil her kural hâlâ tutuyor
		if (Info(A.Kind).bFlat || Info(A.Kind).bWall) continue;
		CHECK(P.X0 >= 0.5499f || P.X1 <= -0.5499f || P.Y0 >= 0.9999f);
		for (size_t J = I + 1; J < H.Items.size(); ++J)
		{
			const FPlaced& B = H.Items[J];
			if (!B.bPlaced || Info(B.Kind).bFlat || Info(B.Kind).bWall) continue;
			const FEvAlan Q = EvAlani(B);
			CHECK(!(P.X0 < Q.X1 - 0.001f && Q.X0 < P.X1 - 0.001f && P.Y0 < Q.Y1 - 0.001f && Q.Y0 < P.Y1 - 0.001f));
		}
	}
}
} // namespace

TEST(ev, katalog)
{
	for (size_t I = 0; I < NumFurniture; ++I)
	{
		const FFurnitureInfo& F = Info(static_cast<EFurniture>(I));
		CHECK(F.Price >= 1500 && F.Price <= 28000 && F.W > 0 && F.D > 0 && F.Comfort > 0);
		CHECK(std::string(F.Id).size() > 0 && std::string(F.NameTr).size() > 0 && F.Mesh != nullptr);
		if (!std::string(F.Mesh).empty())
		{
			const std::string Path = std::string(KOFTE_VERI) + "/../../RawAssets/manifest/" + F.Mesh + ".json";
			FILE* File = std::fopen(Path.c_str(), "rb");
			CHECK_MSG(File != nullptr, "%s yok", F.Mesh);
			if (File) std::fclose(File);
		}
	}
	for (int R = 0; R < static_cast<int>(EPlaceResult::Count); ++R) CHECK(std::string(PlaceTr(static_cast<EPlaceResult>(R))).size() > 0);
}

TEST(ev, para_yetmezse_hicbir_sey_degismez)
{
	FGameSim G(5);
	G.Cash = FHome::Price - 1;
	uint32_t H = G.StateHash();
	CHECK(G.BuyHome() == ECommand::NoMoney);
	CHECK(G.BuyFurniture(EFurniture::Bed) == ECommand::Locked);
	CHECK(G.WardrobePut(EGood::Lokum) == ECommand::Locked && G.WardrobeTake(EGood::Lokum) == ECommand::Locked);
	CHECK(G.SleepAtHome() == ECommand::Locked);
	CHECK(G.Home.Place(1, {0, 3}, 0) == EPlaceResult::NoHome && G.Home.Store(1) == EPlaceResult::NoHome);
	CHECK(G.SellFurniture(1) == EPlaceResult::NoHome);
	CHECK(G.StateHash() == H);
	G.Cash = FHome::Price + 100;
	CHECK(G.BuyHome() == ECommand::Ok && G.Cash == 100 && G.Home.bOwned);
	H = G.StateHash();
	CHECK(G.BuyHome() == ECommand::Invalid);
	CHECK(G.BuyFurniture(EFurniture::Picture) == ECommand::NoMoney);
	CHECK(G.BuyFurniture(EFurniture::Count) == ECommand::Invalid);
	CHECK(G.StateHash() == H);
}

TEST(ev, en_cok_24_esya)
{
	FGameSim G = EvliSim();
	for (size_t I = 0; I < FHome::MaxItems; ++I) EvAl(G, EFurniture::Chair);
	const FYen Cash = G.Cash;
	CHECK(G.BuyFurniture(EFurniture::Chair) == ECommand::TrayFull && G.Cash == Cash && G.Home.Items.size() == 24);
}

TEST(ev, yerlestirme_sonuclari)
{
	FGameSim G = EvliSim();
	const int32_t Bed = EvKoy(G, EFurniture::Bed, -2.0f, 4.2f);
	const int32_t Table = EvAl(G, EFurniture::Table);
	const FHome Before = G.Home;
	CHECK(G.Home.Place(999, {0, 3}, 0) == EPlaceResult::NoItem);
	CHECK(G.Home.Place(Table, {1.05f, 3.0f}, 0) == EPlaceResult::OffGrid);
	CHECK(G.Home.Place(Table, {1.0f, 3.0f}, 45) == EPlaceResult::BadTurn);
	CHECK(G.Home.Place(Table, {3.0f, 3.0f}, 0) == EPlaceResult::OutOfRoom);
	CHECK(G.Home.Place(Table, {1.0f, 5.0f}, 0) == EPlaceResult::OutOfRoom);
	CHECK(G.Home.Place(Table, {std::nanf(""), 3.0f}, 0) == EPlaceResult::OutOfRoom);
	CHECK(G.Home.Place(Table, {1e30f, 3.0f}, 0) == EPlaceResult::OutOfRoom);
	CHECK(G.Home.Place(Table, {-2.0f, 4.0f}, 0) == EPlaceResult::Overlap);
	CHECK(G.Home.Place(Table, {0.0f, 0.5f}, 0) == EPlaceResult::BlocksDoor);
	CHECK(G.Home.Place(Table, {0.8f, 1.0f}, 0) == EPlaceResult::BlocksDoor);  // kapı alanına 10 cm girer
	CHECK(EvBaytlar(G.Home) == EvBaytlar(Before));                            // başarısız deneme bir şey değiştirmez
	CHECK(G.Home.Place(Table, {0.9f, 1.0f}, 0) == EPlaceResult::Ok);          // sınıra değmek serbest
	// yatağa bitişik (değiyor, çakışmıyor)
	const int32_t Chair = EvAl(G, EFurniture::Chair);
	CHECK(G.Home.Place(Chair, {-1.2f, 3.0f}, 0) == EPlaceResult::Ok);
	CHECK(G.Home.Find(Bed)->bPlaced);
}

TEST(ev, hali_ve_resim)
{
	FGameSim G = EvliSim();
	const int32_t Rug = EvKoy(G, EFurniture::Rug, 0.0f, 0.6f);               // halı kapı önüne serilebilir
	EvKoy(G, EFurniture::Table, 0.0f, 1.4f);                                 // ve üstüne eşya konur
	const int32_t Rug2 = EvAl(G, EFurniture::Rug);
	CHECK(G.Home.Place(Rug2, {0.2f, 0.6f}, 0) == EPlaceResult::Overlap);      // halı halıya binmez
	CHECK(G.Home.Find(Rug)->bPlaced);
	const int32_t Pic = EvAl(G, EFurniture::Picture);
	CHECK(G.Home.Place(Pic, {0.0f, 3.0f}, 0) == EPlaceResult::NeedsWall);
	CHECK(G.Home.Place(Pic, {0.0f, 4.7f}, 90) == EPlaceResult::NeedsWall);    // yanlış yöne dönük
	CHECK(G.Home.Place(Pic, {0.0f, 0.1f}, 180) == EPlaceResult::NeedsWall);   // kapının üstü duvar değil
	CHECK(G.Home.Place(Pic, {0.0f, 5.1f}, 0) == EPlaceResult::Ok);
	CHECK(G.Home.Place(Pic, {-3.1f, 2.0f}, 90) == EPlaceResult::Ok);
	CHECK(G.Home.Place(Pic, {2.0f, 0.1f}, 180) == EPlaceResult::Ok);
	CHECK(G.Home.Place(Pic, {3.1f, 2.0f}, -90) == EPlaceResult::Ok);
	CHECK(G.Home.Find(Pic)->Yaw() == 270);
	const int32_t Pic2 = EvAl(G, EFurniture::Picture);
	CHECK(G.Home.Place(Pic2, {3.1f, 2.5f}, 270) == EPlaceResult::Overlap);
	const int32_t Dolap = EvAl(G, EFurniture::Wardrobe);
	CHECK(G.Home.Place(Dolap, {2.9f, 2.0f}, 270) == EPlaceResult::Overlap); // dolap resmi kapatamaz
}

TEST(ev, dondurme)
{
	FGameSim G = EvliSim();
	const int32_t Sofa = EvKoy(G, EFurniture::Sofa, 2.4f, 3.0f);             // 1,6 x 0,8
	CHECK(G.Home.Place(Sofa, {2.8f, 3.0f}, 0) == EPlaceResult::OutOfRoom);
	CHECK(G.Home.Place(Sofa, {2.8f, 3.0f}, 90) == EPlaceResult::Ok);          // dönünce 0,8 x 1,6: sığar
	CHECK(G.Home.Find(Sofa)->Yaw() == 90 && G.Home.Find(Sofa)->At().X > 2.79f);
	CHECK(G.Home.Place(Sofa, {2.8f, 4.6f}, 90) == EPlaceResult::OutOfRoom);
	CHECK(G.Home.Place(Sofa, {2.4f, 4.6f}, 360) == EPlaceResult::Ok);
	CHECK(G.Home.Find(Sofa)->Yaw() == 0);
}

// y = 2,5'te odayı boydan boya kesen sıra; yatağa tek yol sağdaki aralık
TEST(ev, yol_kapanmasi)
{
	FGameSim G = EvliSim();
	EvKoy(G, EFurniture::Bed, 0.0f, 4.2f);
	EvKoy(G, EFurniture::Sofa, -2.4f, 2.5f);
	EvKoy(G, EFurniture::Sofa, -0.8f, 2.5f);
	EvKoy(G, EFurniture::Sofa, 0.8f, 2.5f);                                  // x = 1,6'da biter; duvar 3,2
	const int32_t Shelf = EvAl(G, EFurniture::Bookshelf);                    // 1,0 m
	CHECK(G.Home.Place(Shelf, {2.6f, 2.5f}, 0) == EPlaceResult::Ok);          // 1,6..2,1: tam 0,5 m
	const int32_t Plant = EvAl(G, EFurniture::Plant);                        // 0,5 x 0,4
	CHECK(G.Home.Place(Plant, {1.9f, 2.5f}, 0) == EPlaceResult::Overlap);
	CHECK(G.Home.Place(Plant, {1.9f, 3.0f}, 0) == EPlaceResult::BlocksPath); // aralığın çıkışını kapatır
	CHECK(!G.Home.Find(Plant)->bPlaced);
	CHECK(G.Home.Place(Shelf, {2.5f, 2.5f}, 0) == EPlaceResult::BlocksPath);  // 0,4 ve 0,2 m: geçilmez
	CHECK(G.Home.Find(Shelf)->At().X > 2.55f);                               // eski yerinde kaldı
	// yol kapalıyken sonradan yatak koymak da reddedilir
	FGameSim H = EvliSim();
	for (float X : {-2.4f, -0.8f, 0.8f, 2.4f}) EvKoy(H, EFurniture::Sofa, X, 2.5f);
	const int32_t Futon = EvAl(H, EFurniture::Futon);
	CHECK(H.Home.Place(Futon, {0.0f, 4.2f}, 0) == EPlaceResult::BlocksPath);
	CHECK(H.Home.Place(Futon, {-2.0f, 1.1f}, 90) == EPlaceResult::Ok);        // sıranın bu yanında yol açık
}

TEST(ev, dolap_kapasitesi)
{
	FGameSim G = EvliSim();
	G.Life.Bag[Idx(EGood::Lokum)] = 9;
	CHECK(G.WardrobePut(EGood::Lokum) == ECommand::TrayFull);                 // dolap yok
	const int32_t Dolap = EvKoy(G, EFurniture::Wardrobe, -2.0f, 4.9f);
	CHECK(G.WardrobePut(EGood::Chocolate) == ECommand::NoStock);
	CHECK(G.WardrobeTake(EGood::Lokum) == ECommand::NoStock);
	CHECK(G.WardrobePut(EGood::Count) == ECommand::Invalid);
	int In = 0;
	for (int I = 0; I < 40; ++I) { G.Life.Bag[Idx(EGood::Lokum)] = 5; In += G.WardrobePut(EGood::Lokum) == ECommand::Ok ? 1 : 0; }
	CHECK(In == 30 && G.Home.WardrobeCount() == 30 && G.Life.Bag[Idx(EGood::Lokum)] == 5);
	CHECK(G.Home.Store(Dolap) == EPlaceResult::WardrobeFull);
	const FYen Cash = G.Cash;
	CHECK(G.SellFurniture(Dolap) == EPlaceResult::WardrobeFull && G.Cash == Cash);
	CHECK(G.Home.Place(Dolap, {2.0f, 4.9f}, 0) == EPlaceResult::Ok);          // taşımak serbest
	const int32_t Dolap2 = EvKoy(G, EFurniture::Wardrobe, -2.0f, 4.9f);
	CHECK(G.Home.WardrobeCapacity() == 60);
	CHECK(G.Home.Store(Dolap) == EPlaceResult::Ok);                           // öteki dolaba sığıyor
	CHECK(G.Home.Store(Dolap2) == EPlaceResult::WardrobeFull);
	CHECK(G.SellFurniture(Dolap) == EPlaceResult::Ok);                        // depodaki boş dolap
	G.Life.Bag[Idx(EGood::Lokum)] = 9;
	CHECK(G.WardrobeTake(EGood::Lokum) == ECommand::TrayFull);
	G.Life.Bag[Idx(EGood::Lokum)] = 0;
	for (int I = 0; I < 9; ++I) CHECK(G.WardrobeTake(EGood::Lokum) == ECommand::Ok);
	CHECK(G.Home.WardrobeCount() == 21 && G.Life.Bag[Idx(EGood::Lokum)] == 9);
}

TEST(ev, satis_yari_fiyat)
{
	FGameSim G = EvliSim();
	const int32_t Sofa = EvKoy(G, EFurniture::Sofa, 2.0f, 3.0f);
	const int32_t Chair = EvAl(G, EFurniture::Chair);
	FYen Cash = G.Cash;
	CHECK(G.SellFurniture(Sofa) == EPlaceResult::Ok && G.Cash == Cash + 14000);
	Cash = G.Cash;
	CHECK(G.SellFurniture(Chair) == EPlaceResult::Ok && G.Cash == Cash + 1250);
	CHECK(G.SellFurniture(Chair) == EPlaceResult::NoItem && G.Cash == Cash + 1250);
	CHECK(G.Home.Items.empty());
	CHECK(EvAl(G, EFurniture::Chair) != Chair); // kimlik yeniden kullanılmaz
}

TEST(ev, uyku_etkisi_ve_bitisi)
{
	FGameSim G = EvliSim();
	CHECK(G.SleepAtHome() == ECommand::Invalid);                              // yatak yok
	const int32_t Bed = EvAl(G, EFurniture::Bed);
	CHECK(G.SleepAtHome() == ECommand::Invalid);                              // depodaki yatak sayılmaz
	CHECK(G.Home.Place(Bed, {-2.0f, 4.2f}, 0) == EPlaceResult::Ok);
	CHECK(G.SleepAtHome() == ECommand::NotNow && !G.IsRested() && G.RestBoost() == 1.0f); // daha sabah
	EvGece(G);
	const int32_t Day = G.Clock.Day;
	CHECK(G.SleepAtHome() == ECommand::Ok);
	CHECK(G.Clock.Day == Day + 1 && G.IsRested());
	const float Lone = G.RestBoost();
	CHECK(Lone > 1.0f && Lone <= 1.08f);
	EvKoy(G, EFurniture::Sofa, 2.0f, 3.0f);
	EvKoy(G, EFurniture::Tv, 2.0f, 1.6f);
	EvKoy(G, EFurniture::Rug, 0.0f, 2.6f);
	CHECK(G.RestBoost() == Lone);                                             // etki uykudaki konforla belirlenir
	EvGece(G);
	CHECK(G.SleepAtHome() == ECommand::Ok);
	CHECK(G.RestBoost() > Lone && G.RestBoost() <= 1.08f);
	EvGece(G);
	CHECK(G.EndDay() == ECommand::Ok);                                        // dükkânda uyudu
	CHECK(!G.IsRested() && G.RestBoost() == 1.0f);
}

TEST(ev, konfor_azalan_getirili)
{
	FGameSim G = EvliSim();
	CHECK(G.Home.Comfort() == 0.0f);
	float Last = 0.0f, Gain = 1.0f;
	for (int I = 0; I < 3; ++I)
	{
		EvKoy(G, EFurniture::Plant, -2.8f + 0.6f * static_cast<float>(I), 4.8f);
		const float C = G.Home.Comfort();
		CHECK(C > Last && C - Last < Gain && C <= 1.0f);
		Gain = C - Last;
		Last = C;
	}
}

TEST(ev, evsiz_oyun_degismez)
{
	// Başarısız ev komutları rastgele sayı tüketmez, hiçbir alanı değiştirmez
	uint32_t H[2];
	for (int K = 0; K < 2; ++K)
	{
		FGameSim G(41);
		FAutoPlayer P;
		if (K == 1) { G.Cash = 0; G.BuyHome(); G.BuyFurniture(EFurniture::Bed); G.SleepAtHome(); G.WardrobePut(EGood::Lokum); G.Cash = 120000; }
		P.PlayDays(G, 3);
		CHECK(!G.Home.bOwned && !G.IsRested() && G.RestBoost() == 1.0f);
		H[K] = G.StateHash();
	}
	CHECK(H[0] == H[1]);
}

TEST(ev, kayit_gidis_donus)
{
	FGameSim G = EvliSim();
	EvKoy(G, EFurniture::Bed, -2.0f, 4.2f);
	EvKoy(G, EFurniture::Wardrobe, 2.0f, 4.9f);
	EvKoy(G, EFurniture::Picture, -3.1f, 2.0f, 90);
	EvAl(G, EFurniture::Lamp);
	G.Life.Bag[Idx(EGood::Lokum)] = 3;
	CHECK(G.WardrobePut(EGood::Lokum) == ECommand::Ok);
	EvGece(G);
	CHECK(G.SleepAtHome() == ECommand::Ok);
	const std::vector<uint8_t> S = G.Save();
	FGameSim H(9);
	std::string Err;
	CHECK_MSG(FGameSim::Load(S, H, &Err), "%s", Err.c_str());
	CHECK(H.Save() == S && H.StateHash() == G.StateHash());
	CHECK(H.Home.bOwned && H.Home.Items.size() == 4 && H.Home.Wardrobe[Idx(EGood::Lokum)] == 1 && H.IsRested() && H.RestBoost() == G.RestBoost());
}

TEST(ev, eski_surum_kayitlari_acilir)
{
	// Tests/Veri/kayit_v5.bin: komşu anılarından önceki oyunla üç gün oynanıp yazılmış gerçek kayıt
	std::vector<uint8_t> Five;
	if (FILE* F = std::fopen(KOFTE_VERI "/kayit_v5.bin", "rb")) { int C; while ((C = std::fgetc(F)) != EOF) Five.push_back(static_cast<uint8_t>(C)); std::fclose(F); }
	CHECK(Five.size() > 1000);
	FGameSim G(3);
	std::string Err;
	CHECK_MSG(FGameSim::Load(Five, G, &Err), "%s", Err.c_str());
	CHECK(G.Clock.Day == 4 && G.Love(5) > 3.0f && G.Life.Bonds[5].Gift == -1 && G.Life.Bonds[5].Heard.empty());
	FGameSim Again(8);
	CHECK(FGameSim::Load(G.Save(), Again) && Again.StateHash() == G.StateHash()); // yeni sürümle yeniden yazılır
	// Sürüm 5 yalnızca sona ev bölümünü ekledi: onu atıp 4 diye imzalanan kayıt, sürüm 4 kaydının aynısıdır
	const std::vector<uint8_t> Old = EvDegistir(Five, EvBaytlar(FHome()).size(), {}, 4);
	FGameSim H = EvliSim();
	CHECK_MSG(FGameSim::Load(Old, H, &Err), "%s", Err.c_str());
	CHECK(!H.Home.bOwned && H.Home.Items.empty() && H.Home.WardrobeCount() == 0);
	CHECK(H.Cash == G.Cash && H.Clock.Day == G.Clock.Day && H.StateHash() == G.StateHash());
}

TEST(ev, bozuk_yerlesim_temizlenir)
{
	FGameSim G = EvliSim();
	EvKoy(G, EFurniture::Bed, -2.0f, 4.2f);
	EvAl(G, EFurniture::Table);
	EvAl(G, EFurniture::Chair);
	const size_t Old = EvBaytlar(G.Home).size();
	FHome Bad = G.Home;
	Bad.Items[1] = Bad.Items[0];                     // aynı kimlik, yatağın üstünde
	Bad.Items[1].Kind = EFurniture::Table;
	Bad.Items[2].bPlaced = true;
	Bad.Items[2].X = 2000000000;
	Bad.Items[2].Turn = 200;
	FPlaced Junk;
	Junk.Kind = static_cast<EFurniture>(99);
	Bad.Items.push_back(Junk);
	for (int I = 0; I < 40; ++I) Bad.Items.push_back(Bad.Items[2]);
	Bad.Wardrobe[Idx(EGood::Lokum)] = 500;           // dolap yok
	Bad.Wardrobe[0] = -7;
	Bad.RestLevel = std::nanf("");
	Bad.NextUid = -5;
	FGameSim H(9);
	CHECK(FGameSim::Load(EvDegistir(G.Save(), Old, EvBaytlar(Bad), SaveVersion), H));
	CHECK(H.Home.bOwned && H.Home.Items.size() == FHome::MaxItems && H.Home.Items[0].bPlaced && !H.Home.Items[1].bPlaced && !H.Home.Items[2].bPlaced);
	CHECK(H.Home.WardrobeCount() == 0 && H.Home.RestLevel == 0.0f);
	EvDegismezler(H);
	// rastgele çöp ev bölümü: ya reddedilir ya temizlenmiş açılır
	FRng R(3);
	const std::vector<uint8_t> S = G.Save();
	for (int I = 0; I < 300; ++I)
	{
		std::vector<uint8_t> Junked = EvBaytlar(G.Home);
		for (int K = 0; K < 6; ++K) Junked[R.Next() % Junked.size()] = static_cast<uint8_t>(R.Next());
		FGameSim L(9);
		if (FGameSim::Load(EvDegistir(S, Old, Junked, SaveVersion), L)) EvDegismezler(L);
	}
}

TEST(ev, rastgele_islemler)
{
	FRng R(2024);
	FGameSim G(8);
	G.Cash = 600000;
	std::array<int, static_cast<size_t>(EPlaceResult::Count)> Seen{};
	for (int I = 0; I < 2000; ++I)
	{
		const int Op = R.Int(0, 9);
		const int32_t Uid = G.Home.Items.empty() ? 0 : G.Home.Items[static_cast<size_t>(R.Int(0, static_cast<int32_t>(G.Home.Items.size()) - 1))].Uid;
		const EGood Good = static_cast<EGood>(R.Int(0, 3));
		if (I == 20) G.BuyHome();
		else if (Op <= 1) G.BuyFurniture(static_cast<EFurniture>(R.Int(0, static_cast<int32_t>(NumFurniture) - 1)));
		else if (Op <= 4)
		{
			const float X = 0.1f * static_cast<float>(R.Int(-32, 32)), Y = 0.1f * static_cast<float>(R.Int(0, 52));
			const int32_t Yaw = 90 * R.Int(0, 3);
			FVec2 At(X, Y);
			const FPlaced* P = G.Home.Find(Uid);
			if (P && Info(P->Kind).bWall) At = Yaw == 0 ? FVec2(X, 5.1f) : Yaw == 180 ? FVec2(X, 0.1f) : Yaw == 90 ? FVec2(-3.1f, Y) : FVec2(3.1f, Y);
			++Seen[static_cast<size_t>(G.Home.Place(Uid, At, Yaw))];
		}
		else if (Op == 5) G.Home.Store(Uid);
		else if (Op == 6) { if (R.Int(0, 2) == 0) G.SellFurniture(Uid); }
		else if (Op == 7) { G.Life.Bag[Idx(Good)] = R.Int(0, 9); G.WardrobePut(Good); }
		else if (Op == 8) G.WardrobeTake(Good);
		else G.WardrobePut(Good);
		EvDegismezler(G);
	}
	CHECK(G.Home.bOwned);
	CHECK(Seen[Idx(EPlaceResult::Ok)] > 50 && Seen[Idx(EPlaceResult::Overlap)] > 0 && Seen[Idx(EPlaceResult::BlocksDoor)] > 0 && Seen[Idx(EPlaceResult::OutOfRoom)] > 0);
	FGameSim H(1);
	CHECK(FGameSim::Load(G.Save(), H) && H.Save() == G.Save());                // geçerli yerleşim temizlikte bozulmaz
	std::printf("    koyma: %d başarılı, %d çakışma, %d yol; evde %zu eşya\n", Seen[0], Seen[Idx(EPlaceResult::Overlap)], Seen[Idx(EPlaceResult::BlocksPath)], G.Home.Items.size());
}
