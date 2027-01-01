#include "Kofte/Drive.h"
#include "Kofte/Life.h"
#include "Kofte/Neighborhood.h"
#include "Kofte/Traffic.h"
#include "Test.h"
#include <cmath>
#include <cstdio>
#include <map>

using namespace Kofte;

namespace
{
constexpr float Dt = 1.0f / 30.0f;
const FVec2 Away{-200.0f, 200.0f};

// aracın gövdesine nokta uzaklığı
float BodyDist(const FCar& C, FVec2 P)
{
	const FCarModel& M = Info(C.Model);
	const FVec2 Q = P - C.Pos;
	const float X = Q.X * std::cos(C.Yaw) + Q.Y * std::sin(C.Yaw), Y = -Q.X * std::sin(C.Yaw) + Q.Y * std::cos(C.Yaw);
	const float Dx = std::max(0.0f, std::fabs(X) - 0.5f * M.Length), Dy = std::max(0.0f, std::fabs(Y) - 0.5f * M.Width);
	return std::sqrt(Dx * Dx + Dy * Dy);
}
bool Overlap(const FCar& A, const FCar& B)
{
	auto Box = [](const FCar& C, FVec2 (&Out)[4])
	{
		const FCarModel& M = Info(C.Model);
		const FVec2 F{std::cos(C.Yaw) * 0.5f * M.Length, std::sin(C.Yaw) * 0.5f * M.Length}, S{-std::sin(C.Yaw) * 0.5f * M.Width, std::cos(C.Yaw) * 0.5f * M.Width};
		Out[0] = C.Pos + F + S; Out[1] = C.Pos + F - S; Out[2] = C.Pos - F - S; Out[3] = C.Pos - F + S;
	};
	FVec2 Pa[4], Pb[4];
	Box(A, Pa); Box(B, Pb);
	for (const float Yaw : {A.Yaw, A.Yaw + Pi / 2, B.Yaw, B.Yaw + Pi / 2})
	{
		float A0 = 1e9f, A1 = -1e9f, B0 = 1e9f, B1 = -1e9f;
		for (int I = 0; I < 4; ++I)
		{
			const float U = Pa[I].X * std::cos(Yaw) + Pa[I].Y * std::sin(Yaw), V = Pb[I].X * std::cos(Yaw) + Pb[I].Y * std::sin(Yaw);
			A0 = std::min(A0, U); A1 = std::max(A1, U); B0 = std::min(B0, V); B1 = std::max(B1, V);
		}
		if (A1 < B0 || B1 < A0) return false;
	}
	return true;
}
// Boş yolda, verilen şeritte bir araç
FCar Place(int32_t Lane, float S, float Speed, ECarModel Model = ECarModel::KeiCar)
{
	const FRoadMap& M = FRoadMap::Get();
	FCar C;
	C.Id = 99; C.Lane = Lane; C.After = M.Lanes[static_cast<size_t>(Lane)].Next.empty() ? -1 : M.Lanes[static_cast<size_t>(Lane)].Next[0];
	C.S = S; C.Speed = Speed; C.Model = Model; C.Pos = M.Lanes[static_cast<size_t>(Lane)].At(S, &C.Yaw);
	return C;
}
}

TEST(trafik, seritler_uc_uca)
{
	const FRoadMap& M = FRoadMap::Get();
	int Entries = 0, Exits = 0;
	for (const FLane& L : M.Lanes)
	{
		Entries += L.bEntry; Exits += L.Next.empty();
		for (const int32_t N : L.Next)
		{
			const FLane& O = M.Lanes[static_cast<size_t>(N)];
			float A = 0, B = 0;
			const FVec2 P = L.At(L.Length, &A), Q = O.At(0.0f, &B);
			CHECK_MSG((P - Q).Len() < 0.01f, "(%.3f %.3f) (%.3f %.3f)", P.X, P.Y, Q.X, Q.Y);
			CHECK_MSG(std::fabs(std::remainder(A - B, 2 * Pi)) < 5.0f * Pi / 180, "yön farkı %.1f", std::fabs(std::remainder(A - B, 2 * Pi)) * 180 / Pi);
		}
		// şeridin içinde de kırık köşe yok, yaylar en az 3,5 m
		for (size_t I = 2; I < L.Path.size(); ++I)
		{
			const FVec2 U = L.Path[I - 1] - L.Path[I - 2], V = L.Path[I] - L.Path[I - 1];
			const float Turn = std::fabs(std::atan2(U.X * V.Y - U.Y * V.X, U.X * V.X + U.Y * V.Y));
			CHECK(Turn < 5.0f * Pi / 180);
			if (Turn > 0.01f && U.Len() < 0.5f && V.Len() < 0.5f) CHECK(0.5f * (U.Len() + V.Len()) / Turn > 3.45f);
		}
	}
	CHECK(Entries == 1 && Exits == 1);
	int Signalled = 0;
	for (const FZebra& Z : M.Zebras)
	{
		std::printf("   geçit (%.1f %.1f)-(%.1f %.1f) asfalt %.2f..%.2f ışık %s\n", Z.A.X, Z.A.Y, Z.B.X, Z.B.Y, Z.T0, Z.T1, Z.Signal < 0 ? "yok" : M.Signals[static_cast<size_t>(Z.Signal)].Id);
		CHECK(Z.T1 - Z.T0 > 5.0f);
		Signalled += Z.Signal >= 0;
	}
	CHECK(Signalled == 3);
	for (const FSignal& S : M.Signals)
	{
		CHECK_MSG(!M.OnRoad(S.At, 0.3f), "%s asfaltta", S.Id);
		CHECK_MSG(M.OnRoad(S.At, 1.1f), "%s yoldan uzakta", S.Id);
		CHECK(S.Cycle >= 40.0f && S.Cycle <= 50.0f);
	}
	// yaya yeşilken o kavşakta bütün araç ışıkları kırmızı
	for (double T = 0; T < 1000; T += 0.1)
	{
		if (M.Lamp(2, T) == ELamp::Green) CHECK(M.Lamp(0, T) == ELamp::Red && M.Lamp(1, T) == ELamp::Red);
		if (M.Lamp(5, T) == ELamp::Green) CHECK(M.Lamp(3, T) == ELamp::Red && M.Lamp(4, T) == ELamp::Red);
		CHECK(M.Lamp(0, T) == ELamp::Red || M.Lamp(1, T) == ELamp::Red);
	}
}

TEST(trafik, otuz_dakika_on_arac)
{
	const FRoadMap& M = FRoadMap::Get();
	FTraffic T;
	T.Warm(10, Away);
	CHECK(T.Cars.size() >= 8);
	int Hits = 0, Red = 0, OffRoad = 0, Born = 0, Gone = 0, BadBirth = 0, Jump = 0, BadAccel = 0;
	float Stuck = 0, MinGap = 99;
	std::map<int32_t, FCar> Was;
	for (const FCar& C : T.Cars) Was[C.Id] = C;
	for (int I = 0; I < 30 * 60 * 30; ++I)
	{
		T.Step(Dt, 10, {}, Away);
		std::map<int32_t, FCar> Now;
		for (const FCar& C : T.Cars)
		{
			Now[C.Id] = C;
			const FCarModel& Md = Info(C.Model);
			const FLane& L = M.Lanes[static_cast<size_t>(C.Lane)];
			Stuck = std::max(Stuck, C.Stuck);
			BadAccel += C.Accel > 2.5f || C.Accel < -7.0f;
			auto It = Was.find(C.Id);
			if (It == Was.end()) { ++Born; BadBirth += !L.bEntry || C.S > 4.0f; continue; }
			const FCar& P = It->second;
			Jump += (C.Pos - P.Pos).Len() > 0.45f;
			// ön tampon çizgiyi geçtiği anda ışık kırmızı olmamalı
			const FLane& Pl = M.Lanes[static_cast<size_t>(P.Lane)];
			if (Pl.Signal >= 0 && P.S + 0.5f * Md.Length <= Pl.Length && (C.Lane != P.Lane || C.S + 0.5f * Md.Length > Pl.Length))
				Red += M.Lamp(Pl.Signal, T.Seconds) == ELamp::Red;
			// tekerlekler asfaltta
			for (const float X : {-0.5f * Md.WheelBase, 0.5f * Md.WheelBase}) for (const float Y : {-0.5f * Md.Track, 0.5f * Md.Track})
			{
				const FVec2 Q = C.Pos + FVec2(std::cos(C.Yaw) * X - std::sin(C.Yaw) * Y, std::sin(C.Yaw) * X + std::cos(C.Yaw) * Y);
				if (!M.OnRoad(Q, 0.05f) && OffRoad++ == 0) std::printf("   taşma (%.2f %.2f) şerit %d model %d\n", Q.X, Q.Y, C.Lane, static_cast<int>(C.Model));
			}
		}
		for (const auto& [Id, P] : Was)
			if (!Now.count(Id)) { ++Gone; const FLane& L = M.Lanes[static_cast<size_t>(P.Lane)]; CHECK(L.Next.empty() && P.S > L.Length - Info(P.Model).Length); }
		for (size_t A = 0; A < T.Cars.size(); ++A) for (size_t B = A + 1; B < T.Cars.size(); ++B)
		{
			const FCar &P = T.Cars[A], &Q = T.Cars[B];
			if ((P.Pos - Q.Pos).Len() > 7.0f) continue;
			if (Overlap(P, Q) && Hits++ == 0) std::printf("   çakışma t=%.1f şerit %d/%d (%.1f %.1f) (%.1f %.1f)\n", T.Seconds, P.Lane, Q.Lane, P.Pos.X, P.Pos.Y, Q.Pos.X, Q.Pos.Y);
			// aynı şeritte, ikisi de dururken tampon arası
			if (P.Lane == Q.Lane && P.Speed == 0 && Q.Speed == 0) MinGap = std::min(MinGap, std::fabs(P.S - Q.S) - 0.5f * (Info(P.Model).Length + Info(Q.Model).Length));
		}
		Was = std::move(Now);
	}
	std::printf("   30 dk: %d doğdu, %d çıktı, en uzun duruş %.1f sn, duran araçlar arası en az %.2f m; çakışma %d, kırmızı %d, taşma %d\n", Born, Gone, Stuck, MinGap, Hits, Red, OffRoad);
	CHECK(Hits == 0); CHECK(Red == 0); CHECK(OffRoad == 0); CHECK(Jump == 0); CHECK(BadBirth == 0); CHECK(BadAccel == 0);
	CHECK(Stuck < 90.0f);
	CHECK(Born > 40); CHECK(Gone > 40);
	CHECK(MinGap > 1.5f && MinGap < 2.5f);
}

TEST(trafik, bakanin_dibinde_dogmaz)
{
	FTraffic T;
	for (int I = 0; I < 3000; ++I) T.Step(Dt, 5, {}, {-60.0f, -20.0f});
	CHECK(T.Cars.empty());
	for (int I = 0; I < 3000; ++I) T.Step(Dt, 5, {}, Away);
	CHECK(T.Cars.size() == 5);
	CHECK(CarsWanted(3.0f, 0.0f) == 2 && CarsWanted(8.0f, 0.0f) == 10);
	for (float H = 0; H < 30; H += 0.5f) for (const float R : {0.0f, 1.0f}) { const int N = CarsWanted(H, R); CHECK(N >= 2 && N <= 10); }
}

TEST(trafik, yaya_gecerken_yaklasmaz)
{
	const FRoadMap& M = FRoadMap::Get();
	struct FPed { bool bWalk = false, bFwd = true; float T = 0, Wait = 0, Speed = 1.3f; };
	std::vector<FPed> Peds(M.Zebras.size());
	FRng Rng(11);
	FTraffic T;
	T.Warm(10, Away);
	float Closest = 99, Stuck = 0;
	int Crossed = 0;
	for (int I = 0; I < 30 * 60 * 30; ++I)
	{
		std::vector<FRoadUser> Users;
		std::vector<size_t> Who;
		for (size_t K = 0; K < Peds.size(); ++K)
		{
			const FZebra& Z = M.Zebras[K];
			FPed& P = Peds[K];
			const float Len = (Z.B - Z.A).Len();
			const FVec2 U = (Z.B - Z.A) * (1.0f / Len);
			if (!P.bWalk)
			{
				P.Wait -= Dt;
				// insan gibi: kırmızıda ve duramayacak kadar yakın aracın önüne inmez
				if (P.Wait <= 0 && M.MayWalk(Z, T.Seconds, Len / P.Speed) && !T.IsComing(Z)) { P.bWalk = true; P.T = P.bFwd ? 0.0f : Len; }
			}
			FVec2 Vel;
			if (P.bWalk)
			{
				const float Way = P.bFwd ? 1.0f : -1.0f;
				P.T += Way * P.Speed * Dt;
				Vel = U * (Way * P.Speed);
				if (P.T > Len || P.T < 0) { P.bWalk = false; P.bFwd = !P.bFwd; P.Wait = Rng.Range(1.0f, 25.0f); P.Speed = Rng.Range(0.75f, 1.5f); P.T = Clamp(P.T, 0.0f, Len); ++Crossed; }
			}
			else P.T = P.bFwd ? 0.0f : Len;
			Users.push_back({Z.A + U * P.T, P.bWalk ? Vel : FVec2(), 0.35f});
			Who.push_back(K);
		}
		T.Step(Dt, 10, Users, Away);
		for (size_t K = 0; K < Who.size(); ++K)
		{
			const FZebra& Z = M.Zebras[Who[K]];
			const float At = Peds[Who[K]].T;
			if (!Peds[Who[K]].bWalk || At < Z.T0 || At > Z.T1) continue;
			for (const FCar& C : T.Cars)
			{
				const float D = BodyDist(C, Users[K].Pos);
				if (D < 0.5f && Closest >= 0.5f) std::printf("   yakın: geçit (%.1f %.1f) t=%.1f araç şerit %d hız %.1f\n", Z.A.X, Z.A.Y, T.Seconds, C.Lane, C.Speed);
				Closest = std::min(Closest, D);
			}
		}
		for (const FCar& C : T.Cars) Stuck = std::max(Stuck, C.Stuck);
	}
	std::printf("   %d geçiş, en yakın %.2f m, en uzun duruş %.1f sn\n", Crossed, Closest, Stuck);
	CHECK(Crossed > 100);
	CHECK(Closest >= 0.5f);
	CHECK(Stuck < 90.0f);
}

TEST(trafik, yola_cikan_oyuncuya_carpmaz)
{
	const FRoadMap& M = FRoadMap::Get();
	float Closest = 99;
	int Tried = 0;
	for (size_t L = 0; L < M.Lanes.size(); ++L)
		for (const float Gap : {12.0f, 18.0f, 30.0f})
			for (const bool bBox : {false, true})
			{
				const FLane& Ln = M.Lanes[L];
				FTraffic T;
				const ECarModel Model = static_cast<ECarModel>(L % 4);
				const float Half = 0.5f * Info(Model).Length;
				T.Cars = {Place(static_cast<int32_t>(L), Half, Ln.Limit, Model)};
				// oyuncu ön tamponun Gap m ilerisinde, yol boyunca
				float S = Half + Half + Gap;
				int32_t At = static_cast<int32_t>(L);
				while (At >= 0 && S > M.Lanes[static_cast<size_t>(At)].Length) { S -= M.Lanes[static_cast<size_t>(At)].Length; At = M.Lanes[static_cast<size_t>(At)].Next.empty() ? -1 : M.Lanes[static_cast<size_t>(At)].Next[0]; }
				if (At < 0) continue;
				float Yaw = 0;
				const FVec2 P = M.Lanes[static_cast<size_t>(At)].At(S, &Yaw);
				FRoadUser U{P, {}, bBox ? 0.7f : 0.35f, Yaw + Pi / 2, bBox ? 1.7f : 0.0f};
				++Tried;
				for (int I = 0; I < 30 * 20; ++I)
				{
					T.Step(Dt, 1, {U}, Away);
					for (const FCar& C : T.Cars) Closest = std::min(Closest, BodyDist(C, P) - 0.35f);
				}
				CHECK_MSG(T.Cars.size() == 1 && T.Cars[0].Speed == 0.0f, "şerit %zu uzaklık %.0f durmadı", L, Gap);
			}
	std::printf("   %d deneme, gövdeyle oyuncu arası en az %.2f m\n", Tried, Closest);
	CHECK(Closest > 0.3f);
}

TEST(trafik, korna)
{
	FTraffic T;
	T.Cars = {Place(2, 20.0f, 8.0f)};
	const FRoadUser Me{{-40.0f, -1.4f}, {}, 0.35f};
	std::vector<double> Honks;
	double Stopped = -1;
	for (int I = 0; I < 30 * 60; ++I)
	{
		T.Step(Dt, 1, {Me}, Away);
		if (Stopped < 0 && T.Cars[0].Speed < 0.3f) Stopped = T.Seconds;
		if (T.Cars[0].bHonk) Honks.push_back(T.Seconds);
	}
	CHECK(Honks.size() >= 3);
	if (Honks.empty()) return;
	std::printf("   durdu %.1f, ilk korna +%.1f sn, %zu korna\n", Stopped, Honks[0] - Stopped, Honks.size());
	CHECK_NEAR(Honks[0] - Stopped, 6.0, 0.6);
	for (size_t I = 1; I < Honks.size(); ++I) CHECK(Honks[I] - Honks[I - 1] >= 7.99);
	// kaldırımdakine durmaz
	FTraffic S;
	S.Cars = {Place(2, 20.0f, 8.0f)};
	float Slow = 99;
	for (int I = 0; I < 30 * 4; ++I) { S.Step(Dt, 1, {{{-40.0f, -3.6f}, {}, 0.35f}}, Away); Slow = std::min(Slow, S.Cars[0].Speed); }
	CHECK(Slow > 7.5f);
}

TEST(trafik, npc_kirmizida_bekler)
{
	const FRoadMap& M = FRoadMap::Get();
	int Waited = 0, Crossings = 0;
	for (const FZebra& Z : M.Zebras)
	{
		if (Z.Signal < 0) continue;
		const float Len = (Z.B - Z.A).Len();
		const FVec2 U = (Z.B - Z.A) * (1.0f / Len);
		for (const bool bFwd : {true, false})
			for (double Start = 0; Start < 48; Start += 3.7)
			{
				FNeighborhood N;
				FTraffic T;
				T.Seconds = Start;
				N.Lights = &T;
				FResident R;
				R.State = EAgentState::Walking;
				R.Doing = EActivity::Stroll;
				R.Body.Speed = bFwd ? 1.3f : 0.8f;
				R.Body.Pos = bFwd ? Z.A - U * 1.5f : Z.B + U * 1.5f;
				const FVec2 Goal = bFwd ? Z.B : Z.A;
				R.Body.Go({bFwd ? Z.A : Z.B, Goal});
				N.Residents.push_back(R);
				FGameClock Clock;
				FRng Rng(3);
				std::vector<int32_t> H, D;
				bool bTrain = false, bOn = false, bWaited = false;
				for (int I = 0; I < 30 * 90 && (N.Residents[0].Body.Pos - Goal).Len() > 0.05f; ++I)
				{
					T.Seconds += Dt;
					N.Update(Dt, Clock, 1.0f, false, Rng, H, D, bTrain);
					const FVec2 Q = N.Residents[0].Body.Pos - Z.A;
					const float At = Q.X * U.X + Q.Y * U.Y;
					const bool bRoad = At > Z.T0 && At < Z.T1;
					if (bRoad && !bOn) CHECK_MSG(M.Lamp(Z.Signal, T.Seconds) == ELamp::Green, "kırmızıda indi: (%.1f %.1f) t=%.1f", Z.A.X, Z.A.Y, T.Seconds);
					bOn = bRoad;
					if (N.Residents[0].bWaiting) { bWaited = true; CHECK(!bRoad); }
				}
				CHECK((N.Residents[0].Body.Pos - Goal).Len() <= 0.05f);
				Waited += bWaited; ++Crossings;
			}
	}
	std::printf("   %d geçişin %d tanesinde yeşil beklendi\n", Crossings, Waited);
	CHECK(Waited > Crossings / 2);
}

TEST(trafik, npc_gelen_aracin_onune_inmez)
{
	const FRoadMap& M = FRoadMap::Get();
	const FZebra* Z = M.ZebraOn({-26.3f, 4.1f}, {-26.3f, -4.1f});
	CHECK(Z != nullptr);
	if (!Z) return;
	FNeighborhood N;
	FTraffic T;
	T.Cars = {Place(16, 46.4f + 26.3f - 8.0f, 8.0f)}; // geçide birkaç metre kala
	T.Cars[0].Pos = M.Lanes[16].At(T.Cars[0].S);
	N.Lights = &T;
	FResident R;
	R.State = EAgentState::Walking;
	R.Doing = EActivity::Stroll;
	R.Body.Pos = {-26.3f, 4.1f};
	R.Body.Go({{-26.3f, -4.1f}});
	N.Residents.push_back(R);
	FGameClock Clock;
	FRng Rng(3);
	std::vector<int32_t> H, D;
	bool bTrain = false, bWaited = false;
	float Closest = 99;
	for (int I = 0; I < 30 * 30; ++I)
	{
		const FVec2 Was = N.Residents[0].Body.Pos;
		N.Update(Dt, Clock, 1.0f, false, Rng, H, D, bTrain);
		const FVec2 Now = N.Residents[0].Body.Pos;
		T.Step(Dt, 1, {{Now, (Now - Was) * (1.0f / Dt), 0.35f}}, Away);
		bWaited = bWaited || N.Residents[0].bWaiting;
		for (const FCar& C : T.Cars) Closest = std::min(Closest, BodyDist(C, N.Residents[0].Body.Pos));
	}
	CHECK(bWaited);
	CHECK(Closest >= 0.5f);
	CHECK((N.Residents[0].Body.Pos - FVec2(-26.3f, -4.1f)).Len() < 0.05f);
}

TEST(trafik, surus_hizlari_ve_fren)
{
	for (const ERide K : {ERide::Car, ERide::Bike})
	{
		const FRideInfo& R = Info(K);
		FDrive D;
		D.Kind = K;
		for (int I = 0; I < 600; ++I) D.Step(Dt, 1.0f, 0.0f, false);
		CHECK_NEAR(D.Speed, R.Top, 0.01);
		const float X = D.Pos.X;
		int N = 0;
		while (D.Speed > 0.0f && N < 600) { D.Step(Dt, -1.0f, 0.0f, false); ++N; CHECK(D.bBraking || D.Speed < 0.3f); }
		std::printf("   %s: en çok %.1f m/sn, fren %.1f m\n", R.NameTr, R.Top, D.Pos.X - X);
		CHECK_NEAR(D.Pos.X - X, R.Top * R.Top / (2 * R.Brake), 0.6);
		for (int I = 0; I < 600; ++I) D.Step(Dt, -1.0f, 0.0f, false);
		CHECK_NEAR(D.Speed, -R.Back, 0.01);
		CHECK(!D.bPedalling);
		FDrive G;
		G.Kind = K;
		for (int I = 0; I < 600; ++I) G.Step(Dt, 1.0f, 0.0f, false, 0.55f);
		CHECK_NEAR(G.Speed, R.Top * 0.55f, 0.01);
	}
	CHECK_NEAR(Info(ERide::Car).Top, 13, 0.001); CHECK_NEAR(Info(ERide::Car).Back, 4, 0.001);
	CHECK_NEAR(Info(ERide::Bike).Top, 7.5, 0.001); CHECK_NEAR(Info(ERide::Bike).Back, 1.2, 0.001);
}

TEST(trafik, surus_donus_ve_yatis)
{
	for (const ERide K : {ERide::Car, ERide::Bike})
	{
		const FRideInfo& R = Info(K);
		FDrive D;
		D.Kind = K;
		float Lat = 0;
		for (int I = 0; I < 900; ++I)
		{
			const float Was = D.Yaw;
			D.Step(Dt, 1.0f, -1.0f, false); // sola
			Lat = std::max(Lat, D.Speed * std::fabs(std::remainder(D.Yaw - Was, 2 * Pi)) / Dt);
		}
		CHECK_MSG(Lat <= R.Grip * 1.02f, "yanal %.2f", Lat);
		CHECK(D.Steer > 0.0f);
		if (K == ERide::Bike) CHECK(D.Lean > 0.2f); else CHECK(D.Lean < 0.0f);
		// yavaşken en küçük dönüş çapı
		FDrive S;
		S.Kind = K;
		float Lo = 1e9f, Hi = -1e9f;
		for (int I = 0; I < 1800; ++I) { S.Step(Dt, S.Speed < 2.0f ? 0.6f : 0.0f, 1.0f, false); Lo = std::min(Lo, S.Pos.Y); Hi = std::max(Hi, S.Pos.Y); }
		const float Radius = 0.5f * (Hi - Lo), Want = R.WheelBase / std::tan(R.Steer);
		std::printf("   %s: yanal %.1f m/sn², dönüş yarıçapı %.1f m\n", R.NameTr, Lat, Radius);
		CHECK(Radius > Want * 0.9f && Radius < Want * 1.25f);
	}
}

TEST(trafik, surus_duvar)
{
	for (const float Deg : {5.0f, 25.0f, 55.0f, 75.0f, 80.0f})
		for (const float Gas : {1.0f, -1.0f})
		{
			FDrive D;
			D.Yaw = Deg * Pi / 180 + (Gas < 0 ? Pi : 0.0f); // duvar x = 6, normali -X
			float Deep = 0, Hit = 0;
			for (int I = 0; I < 600; ++I)
			{
				D.Step(Dt, Gas, 0.0f, false);
				if (D.Pos.X > 6.0f) { Deep = std::max(Deep, D.Pos.X - 6.0f); D.Pos.X = 6.0f; Hit = std::max(Hit, D.Bump({-1.0f, 0.0f})); }
			}
			CHECK(Deep < 0.3f);
			CHECK(Hit > 0.0f);
			if (Deg > 40) CHECK_MSG(D.Pos.Y > 8.0f, "%.0f derece: duvar boyunca kaymadı (y %.1f)", Deg, D.Pos.Y);
		}
	FDrive D;
	CHECK(D.Bump({1.0f, 0.0f}) == 0.0f);
}

TEST(trafik, surus_vites_ve_devir)
{
	FDrive D;
	int Top = 1, Changes = 0, Was = 1;
	float High = 0;
	for (int I = 0; I < 900; ++I)
	{
		D.Step(Dt, 1.0f, 0.0f, false);
		CHECK(D.Gear >= Was || D.Gear >= 1);
		if (D.Gear != Was) { ++Changes; CHECK(D.Gear == Was + 1); CHECK(D.Shift > 0.0f); Was = D.Gear; }
		Top = std::max(Top, D.Gear);
		High = std::max(High, D.Rev);
		CHECK(D.Rev >= 0.0f && D.Rev <= 1.0f);
	}
	CHECK(Top == RideGears && Changes == RideGears - 1); // sabit gazda vitesler birer kez, sırayla büyür
	CHECK(High > 0.9f);
	for (int I = 0; I < 900 && D.Speed > 0.0f; ++I) D.Step(Dt, -1.0f, 0.0f, false);
	CHECK(D.Gear <= 2);
	for (int I = 0; I < 90; ++I) D.Step(Dt, -1.0f, 0.0f, false);
	CHECK(D.Gear == -1 && D.Speed < 0.0f);
	for (int I = 0; I < 240; ++I) D.Step(Dt, 1.0f, 0.0f, false);
	CHECK(D.Gear >= 1 && D.Speed > 0.0f);
}

TEST(trafik, surus_hasar)
{
	FDrive Soft;
	Soft.Speed = 2.0f;
	Soft.Bump({-1.0f, 0.0f});
	CHECK(Soft.Dent == 0.0f); // sürtünmek hasar yapmaz
	FDrive D;
	for (int I = 0; I < 900; ++I) D.Step(Dt, 1.0f, 0.0f, false);
	D.Bump({-1.0f, 0.0f});
	CHECK(D.Dent > 0.25f && D.Dent < 0.45f);
	CHECK(D.Speed < 0.0f && D.Speed > -2.0f); // geri teper
	for (int I = 0; I < 20; ++I) { D.Speed = 13.0f; D.Bump({-1.0f, 0.0f}); }
	CHECK_NEAR(D.Dent, 1.0f, 0.001);
	for (int I = 0; I < 1200; ++I) D.Step(Dt, 1.0f, 0.0f, false);
	CHECK_NEAR(D.Speed, 13.0f * 0.65f, 0.05); // hurda da yürür, yolda bırakmaz
	CHECK(RepairPrice(0.1f) >= 200 && RepairPrice(1.0f) == 2000);
}

TEST(trafik, surus_el_freni_savurur)
{
	FDrive D, F;
	for (int I = 0; I < 900; ++I) { D.Step(Dt, 1.0f, 0.0f, false); F.Step(Dt, 1.0f, 0.0f, false); }
	const float A = D.Yaw, B = F.Yaw;
	float Slip = 0;
	for (int I = 0; I < 25; ++I) { D.Step(Dt, 0.0f, -1.0f, true); F.Step(Dt, 0.0f, -1.0f, false); Slip = std::max(Slip, D.Slip); }
	CHECK(Slip > 0.12f);              // sola kırınca kuyruk savrulur
	CHECK(D.Yaw - A > 1.2f * (F.Yaw - B));
	for (int I = 0; I < 240; ++I) D.Step(Dt, 0.0f, 0.0f, false);
	CHECK(std::fabs(D.Slip) < 0.01f);
}

TEST(trafik, surucu_eli_direksiyonda)
{
	for (size_t M = 0; M < Idx(ECarModel::Count); ++M)
	{
		const FCabin& C = Cabin(static_cast<ECarModel>(M));
		const FCarModel& B = Info(static_cast<ECarModel>(M));
		CHECK(C.Seat.Y > 0.2f && C.Seat.Y < 0.5f * B.Width - 0.2f); // solda ve gövdenin içinde
		CHECK(C.Wheel.X - C.Seat.X > 0.4f && C.Wheel.X < 0.5f * B.Length);
		for (float A = -4.0f; A <= 4.0f; A += 0.25f)
		{
			const FVec3 L = WheelHand(C, true, A), R = WheelHand(C, false, A);
			for (const FVec3& P : {L, R}) { const FVec3 D = P - C.Wheel; CHECK_NEAR(std::sqrt(D.X * D.X + D.Y * D.Y + D.Z * D.Z), C.Radius, 0.001); }
			CHECK(L.Y > R.Y + 0.1f); // kollar çaprazlanmaz
		}
		CHECK(WheelHand(C, true, 1.0f).Z < WheelHand(C, true, 0.0f).Z); // sola dönerken sol el iner, sağ el çıkar
		CHECK(WheelHand(C, false, 1.0f).Z > WheelHand(C, false, 0.0f).Z);
	}
}
