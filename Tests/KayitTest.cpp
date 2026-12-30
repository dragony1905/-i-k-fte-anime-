// Kayıt sistemi: birebir devam, bozuk dosya, sürüm
#include "AutoPlayer.h"
#include "Test.h"
using namespace Kofte;

TEST(kayit, gidis_donus_ayni)
{
	FGameSim G(17);
	FAutoPlayer P;
	P.PlayDays(G, 5);
	const std::vector<uint8_t> S = G.Save();
	FGameSim H(99);
	std::string Err;
	CHECK_MSG(FGameSim::Load(S, H, &Err), "%s", Err.c_str());
	CHECK(H.StateHash() == G.StateHash());
	CHECK(H.Save() == S);
	CHECK(H.Cash == G.Cash && H.Clock.Day == G.Clock.Day && H.Reviews.size() == G.Reviews.size());
	std::printf("    kayıt boyutu %zu bayt\n", S.size());
}
TEST(kayit, gunun_ortasinda_kaydet_devam_et)
{
	// Servisin ortasında kaydedip yüklenen oyun, kesintisiz oyunla bit bit aynı ilerlemeli.
	FGameSim A(23);
	FAutoPlayer Pa;
	while (A.Clock.Day < 3 || A.Clock.Hour() < 13.2f) { Pa.Tick(A, 0.1f); A.Tick(0.1f); }
	A.CookDiscard();
	A.CookLavash();
	A.CookKofte(0, -2, 60); // tezgâhta yarım dürüm varken
	FGameSim B(1);
	CHECK(FGameSim::Load(A.Save(), B));
	CHECK(B.Wrap.Stage() == EWrapStage::Lavash);
	CHECK_NEAR(B.Wrap.GramsOf(EIngredient::CigKofte), A.Wrap.GramsOf(EIngredient::CigKofte), 1e-4);
	FAutoPlayer Pb = Pa;
	for (int I = 0; I < 12000; ++I) { Pa.Tick(A, 0.1f); A.Tick(0.1f); Pb.Tick(B, 0.1f); B.Tick(0.1f); }
	CHECK(A.StateHash() == B.StateHash());
}
TEST(kayit, ayni_tohum_ayni_oyun)
{
	uint32_t H[2];
	for (uint32_t& X : H) { FGameSim G(77); FAutoPlayer P; P.PlayDays(G, 4); X = G.StateHash(); }
	CHECK(H[0] == H[1]);
	FGameSim G(78);
	FAutoPlayer P;
	P.PlayDays(G, 4);
	CHECK(G.StateHash() != H[0]);
}
TEST(kayit, bozuk_dosya_reddedilir)
{
	FGameSim G(17);
	const std::vector<uint8_t> S = G.Save();
	FGameSim H(5);
	const uint32_t Before = H.StateHash();
	std::string Err;
	CHECK(!FGameSim::Load({}, H, &Err) && !Err.empty());
	CHECK(!FGameSim::Load(std::vector<uint8_t>(500, 7), H));
	std::vector<uint8_t> Cut(S.begin(), S.begin() + static_cast<std::ptrdiff_t>(S.size() / 2));
	CHECK(!FGameSim::Load(Cut, H));
	std::vector<uint8_t> Newer = S;
	Newer[4] = 99;
	CHECK(!FGameSim::Load(Newer, H, &Err) && Err.find("yeni") != std::string::npos);
	FRng R(1);
	int Accepted = 0;
	for (int I = 0; I < 300; ++I) { std::vector<uint8_t> X = S; X[16 + R.Next() % (X.size() - 16)] ^= static_cast<uint8_t>(1u << R.Int(0, 7)); Accepted += FGameSim::Load(X, H); }
	CHECK(Accepted == 0);            // tek bit bozulma bile yakalanır
	CHECK(H.StateHash() == Before);  // başarısız yükleme oyunu değiştirmez
}
TEST(kayit, rastgele_icerik_cokertmez)
{
	// CRC'si doğru ama içi saçma dosya: okuyucu çökmeden ya reddetmeli ya bitirmeli
	FRng R(9);
	for (int I = 0; I < 200; ++I)
	{
		FSaveArchive W = FSaveArchive::Writer(1);
		std::vector<uint8_t> Junk(static_cast<size_t>(R.Int(10, 4000)));
		for (uint8_t& B : Junk) B = static_cast<uint8_t>(R.Next());
		FSaveArchive Rd = FSaveArchive::Reader(Junk.data(), Junk.size(), 1);
		std::vector<FResident> V;
		Rd & V;
		FInventory Inv;
		Rd & Inv;
		CHECK(V.size() <= Junk.size());
	}
}
TEST(kayit, derleyiciden_bagimsiz_kurulum)
{
	// Mahalle üretimi yalnızca tam sayı RNG ve basit aritmetik kullanır: her derleyicide aynı kişiler çıkmalı.
	FGameSim G(12345);
	std::string All;
	for (const FResident& R : G.Town.Residents) All += R.Name + char('0' + int(R.Favorite)) + char('0' + int(R.FavoriteDrink)) + char('0' + int(R.Taste[0])) + std::to_string(R.Home) + std::to_string(R.Friends.size());
	const uint32_t H = Crc32(reinterpret_cast<const uint8_t*>(All.data()), All.size());
	std::printf("    mahalle özeti %08x\n", H);
	CHECK_MSG(H == 0x44521ef6u, "%08x", H);
}

TEST(kayit, eski_surum_acilir)
{
	// Tests/Veri/kayit_v1.bin: yeni ürünler eklenmeden önceki oyunla üç gün oynanıp yazılmış gerçek kayıt
	std::vector<uint8_t> Old;
	for (const char* P : {"Tests/Veri/kayit_v1.bin", "../Tests/Veri/kayit_v1.bin", KOFTE_VERI "/kayit_v1.bin"}) if (FILE* F = std::fopen(P, "rb")) { int C; Old.clear(); while ((C = std::fgetc(F)) != EOF) Old.push_back(static_cast<uint8_t>(C)); std::fclose(F); break; }
	CHECK(Old.size() > 1000);
	FGameSim G(2);
	std::string Err;
	CHECK_MSG(FGameSim::Load(Old, G, &Err), "%s", Err.c_str());
	CHECK(G.Clock.Day == 4 && G.Stock.Amount(EIngredient::Lavash) >= 0.0f);
	CHECK(G.Shop.Price[Idx(EProduct::Gummies)] == Info(EProduct::Gummies).FairPrice && G.Shop.OnMenu[Idx(EProduct::Sushi)]);
	FAutoPlayer P;
	P.PlayDays(G, 2);
	FGameSim H(3);
	CHECK(FGameSim::Load(G.Save(), H) && H.StateHash() == G.StateHash());
}
