#include "Kofte/Traffic.h"
#include "Kofte/Neighborhood.h"
#include <cstring>

namespace Kofte
{
namespace
{
// ---------------------------------------------------------------- ölçüler (m): shared/tasks/S6-01
constexpr float TrfHalfRoad = 2.75f;          // asfalt yarısı
constexpr float TrfLane = 1.4f;               // şerit ortası
constexpr float TrfK1X = 50.6f, TrfK2X = 107.0f, TrfRoadY = -53.0f;
constexpr float TrfTurnR = 3.85f;             // K1 sağa dönüşü: bordür yayı (2,5) ile aynı merkez
constexpr float TrfWideR = TrfHalfRoad + 2.5f + 0.35f; // K1 sola dönüşü
// Araç takibi (IDM)
constexpr float TrfAccel = 1.8f, TrfComfort = 2.5f, TrfHead = 1.2f, TrfGap = 2.0f;
constexpr float TrfMaxAccel = 2.5f, TrfMaxBrake = 7.0f;

float TrfDot(FVec2 A, FVec2 B) { return A.X * B.X + A.Y * B.Y; }
float TrfWrap(float R) { while (R > Pi) R -= 2.0f * Pi; while (R < -Pi) R += 2.0f * Pi; return R; }

void TrfLine(FLane& L, FVec2 To) { L.Path.push_back(To); }
// merkez C, yarıçap R, From'dan To'ya derece (büyüyorsa sola döner)
void TrfArc(FLane& L, FVec2 C, float R, float From, float To)
{
	const int32_t N = 1 + static_cast<int32_t>(std::abs(To - From) / 4.0f);
	for (int32_t I = 0; I <= N; ++I)
	{
		const float A = (From + (To - From) * static_cast<float>(I) / static_cast<float>(N)) * Pi / 180.0f;
		const FVec2 P{C.X + R * std::cos(A), C.Y + R * std::sin(A)};
		if (L.Path.empty() || (P - L.Path.back()).Len() > 0.005f) L.Path.push_back(P);
	}
}
// uçların ötesine düz uzatılmış şerit noktası
FVec2 TrfExt(const FLane& L, float S)
{
	float Yaw = 0.0f;
	if (S >= 0.0f && S <= L.Length) return L.At(S);
	const float End = S < 0.0f ? 0.0f : L.Length;
	const FVec2 P = L.At(End, &Yaw);
	return P + FVec2(std::cos(Yaw), std::sin(Yaw)) * (S - End);
}
// aracın dingilleri: önce kendi şeridi, taşarsa sonraki ya da önceki
FVec2 TrfAlong(const FRoadMap& M, const FCar& C, float S)
{
	const FLane& L = M.Lanes[static_cast<size_t>(C.Lane)];
	if (S > L.Length && C.After >= 0) return TrfExt(M.Lanes[static_cast<size_t>(C.After)], S - L.Length);
	if (S < 0.0f && C.Prev >= 0) { const FLane& P = M.Lanes[static_cast<size_t>(C.Prev)]; return TrfExt(P, P.Length + S); }
	return TrfExt(L, S);
}
void TrfPose(const FRoadMap& M, FCar& C)
{
	const float Half = 0.5f * Info(C.Model).WheelBase;
	const FVec2 F = TrfAlong(M, C, C.S + Half), B = TrfAlong(M, C, C.S - Half);
	C.Pos = (F + B) * 0.5f;
	C.Yaw = std::atan2(F.Y - B.Y, F.X - B.X);
	const FVec2 F2 = TrfAlong(M, C, C.S + Half + 0.4f);
	C.Steer = TrfWrap(std::atan2(F2.Y - F.Y, F2.X - F.X) - C.Yaw);
}

// Engele yaklaşırken ivme: IDM, artı durmaya yetecek kinematik fren
float TrfFollow(float V, float Gap, float LeadV, float Stand)
{
	const float Dv = V - LeadV;
	const float Want = Stand + std::max(0.0f, V * (LeadV > 0.1f ? TrfHead : 0.4f) + V * Dv / (2.0f * std::sqrt(TrfAccel * TrfComfort)));
	const float Q = Want / std::max(0.05f, Gap);
	float A = TrfAccel * (1.0f - Q * Q);
	if (Dv > 0.0f)
	{
		const float Need = Dv * Dv / (2.0f * std::max(0.05f, Gap - Stand));
		if (Need > 1.5f) A = std::min(A, -Need);
	}
	return A;
}
} // namespace

FVec2 FLane::At(float S, float* OutYaw) const
{
	size_t I = 1;
	while (I + 1 < Path.size() && Dist[I] < S) ++I;
	const FVec2 A = Path[I - 1], D = Path[I] - A;
	if (OutYaw) *OutYaw = std::atan2(D.Y, D.X);
	const float Seg = Dist[I] - Dist[I - 1];
	return A + D * (Seg > 0.0f ? Clamp01((S - Dist[I - 1]) / Seg) : 0.0f);
}

const FRoadMap& FRoadMap::Get() { static const FRoadMap M; return M; }

FRoadMap::FRoadMap()
{
	auto Start = [](FVec2 P, float Limit) { FLane L; L.Limit = Limit; L.Path.push_back(P); return L; };
	auto Add = [&](FLane L)
	{
		L.Dist.assign(L.Path.size(), 0.0f);
		for (size_t I = 1; I < L.Path.size(); ++I) L.Dist[I] = L.Dist[I - 1] + (L.Path[I] - L.Path[I - 1]).Len();
		L.Length = L.Dist.back();
		Lanes.push_back(std::move(L));
	};
	constexpr float E = -TrfLane, W = TrfLane;                           // cadde
	constexpr float South = TrfK1X - TrfLane, North = TrfK1X + TrfLane;  // bağlantı
	constexpr float Out = TrfRoadY - TrfLane, Home = TrfRoadY + TrfLane; // çarşı: doğuya, batıya
	const FVec2 Gate{-72.5f, -7.0f}, Bend{58.6f, -45.0f}, K1R{South - TrfTurnR, E - TrfTurnR}, K1L{North - TrfWideR, W - TrfWideR};
	const float StopW = 97.2f, StopE = 116.8f;                              // K2 çizgileri (carsi.py'de boyalı)
	const float LinkStop = -4.1f - 1.4f - 0.8f;                            // K1 bağlantı çizgisi

	// 0: batı kapısından giriş, 1: batı köşesi, 2: caddede doğuya
	{ FLane L = Start({-79.5f + TrfLane, -38.0f}, 8.3f); TrfLine(L, {-79.5f + TrfLane, -7.0f}); L.bEntry = true; Add(L); }
	{ FLane L; L.Limit = 4.0f; TrfArc(L, Gate, 7.0f - TrfLane, 180.0f, 90.0f); Add(L); }
	{ FLane L = Start({-72.5f, E}, 8.3f); TrfLine(L, {K1R.X, E}); L.Signal = 0; Add(L); }
	// 3: K1 sağa, 4: bağlantıda güneye, 5: köşe
	{ FLane L; L.Limit = 3.5f; TrfArc(L, K1R, TrfTurnR, 90.0f, 0.0f); L.Turn = 1; L.Junction = 0; Add(L); }
	{ FLane L = Start({South, K1R.Y}, 7.0f); TrfLine(L, {South, Bend.Y}); Add(L); }
	{ FLane L; L.Limit = 4.0f; TrfArc(L, Bend, 8.0f + TrfLane, 180.0f, 270.0f); Add(L); }
	// 6: K2'ye kadar, 7: K2 içi, 8: okul yolu, 9: dönüş cebi
	{ FLane L = Start({Bend.X, Out}, 7.0f); TrfLine(L, {StopW, Out}); L.Signal = 3; Add(L); }
	{ FLane L = Start({StopW, Out}, 7.0f); TrfLine(L, {StopE, Out}); Add(L); }
	{ FLane L = Start({StopE, Out}, 7.0f); TrfLine(L, {206.4f, Out}); Add(L); }
	{
		// sağa açılıp (iki yay) sola U dönüşü; hepsinde yarıçap 3,6
		constexpr float R = 3.6f, Low = -58.8f;
		const float Th = std::acos(1.0f - (Out - Low) / (2.0f * R)), Deg = Th * 180.0f / Pi;
		const float Cx = 206.4f + 2.0f * R * std::sin(Th);
		FLane L; L.Limit = 2.5f; L.Turn = -1;
		TrfArc(L, {206.4f, Out - R}, R, 90.0f, 90.0f - Deg);
		TrfArc(L, {Cx, Low + R}, R, 270.0f - Deg, 270.0f);
		TrfArc(L, {Cx, Low + R}, R, 270.0f, 450.0f);
		TrfLine(L, {206.4f, Home});
		Add(L);
	}
	// 10: batıya K2'ye kadar, 11: K2 içi, 12: köşeye, 13: köşe, 14: bağlantıda kuzeye
	{ FLane L = Start({206.4f, Home}, 7.0f); TrfLine(L, {StopE, Home}); L.Signal = 4; Add(L); }
	{ FLane L = Start({StopE, Home}, 7.0f); TrfLine(L, {StopW, Home}); Add(L); }
	{ FLane L = Start({StopW, Home}, 7.0f); TrfLine(L, {Bend.X, Home}); Add(L); }
	{ FLane L; L.Limit = 4.0f; TrfArc(L, Bend, 8.0f - TrfLane, 270.0f, 180.0f); Add(L); }
	{ FLane L = Start({North, Bend.Y}, 7.0f); TrfLine(L, {North, LinkStop}); L.Signal = 1; Add(L); }
	// 15: K1 sola, 16: caddede batıya, 17: batı köşesi, 18: çıkış
	{ FLane L = Start({North, LinkStop}, 4.0f); TrfArc(L, K1L, TrfWideR, 0.0f, 90.0f); L.Turn = -1; L.Junction = 0; Add(L); }
	{ FLane L = Start({K1L.X, W}, 8.3f); TrfLine(L, {-72.5f, W}); Add(L); }
	{ FLane L; L.Limit = 4.0f; TrfArc(L, Gate, 7.0f + TrfLane, 90.0f, 180.0f); Add(L); }
	{ FLane L = Start({-79.5f - TrfLane, -7.0f}, 8.3f); TrfLine(L, {-79.5f - TrfLane, -38.0f}); Add(L); }
	for (size_t I = 0; I + 1 < Lanes.size(); ++I) Lanes[I].Next = {static_cast<int32_t>(I) + 1};

	// Işıklar. K1: cadde, bağlantı, yaya (48 sn); K2: araç, yaya (42 sn). Direk yerleri vehicles.json "signals" ile aynı
	Signals = {
		{"k1_cadde", {46.25f, -3.4f}, 270.0f, 48.0f, 18.0f, 3.0f, 0.0f, false},
		{"k1_baglanti", {53.95f, -6.4f}, 0.0f, 48.0f, 10.0f, 3.0f, 23.0f, false},
		{"k1_yaya_b", {46.85f, -5.45f}, 90.0f, 48.0f, 10.0f, 0.0f, 37.0f, true},
		{"k2_dogu", {97.95f, -56.3f}, 270.0f, 42.0f, 25.0f, 3.0f, 0.0f, false},
		{"k2_bati", {116.75f, -49.7f}, 90.0f, 42.0f, 25.0f, 3.0f, 0.0f, false},
		{"k2_yaya_b_k", {101.45f, -49.7f}, 0.0f, 42.0f, 11.0f, 0.0f, 29.0f, true},
		{"k1_yaya_d", {54.1f, -5.45f}, 270.0f, 48.0f, 10.0f, 0.0f, 37.0f, true},
		{"k2_yaya_b_g", {101.45f, -56.3f}, 180.0f, 42.0f, 11.0f, 0.0f, 29.0f, true},
		{"k2_yaya_d_k", {112.55f, -49.7f}, 0.0f, 42.0f, 11.0f, 0.0f, 29.0f, true},
		{"k2_yaya_d_g", {112.55f, -56.3f}, 180.0f, 42.0f, 11.0f, 0.0f, 29.0f, true},
	};

	// Yaya geçitleri: yürüme ağındaki geçit kenarlarından bir araç şeridini kesenler
	auto AddZebra = [this](FVec2 A, FVec2 B)
	{
		FZebra Z; Z.A = A; Z.B = B;
		const FVec2 AB = B - A;
		bool bCuts = false;
		for (size_t Li = 0; Li < Lanes.size(); ++Li)
		{
			FLane& L = Lanes[Li];
			for (size_t I = 1; I < L.Path.size(); ++I)
			{
				const FVec2 P = L.Path[I - 1], D = L.Path[I] - P, Q = P - A;
				const float Den = AB.X * D.Y - AB.Y * D.X;
				if (std::abs(Den) < 1e-6f) continue;
				const float T = (Q.X * D.Y - Q.Y * D.X) / Den, U = (Q.X * AB.Y - Q.Y * AB.X) / Den;
				if (T < 0.0f || T > 1.0f || U < 0.0f || U > 1.0f) continue;
				L.Zebras.push_back({static_cast<int32_t>(Zebras.size()), L.Dist[I - 1] + U * D.Len()});
				bCuts = true;
				break;
			}
		}
		if (!bCuts) return;
		const float Len = AB.Len();
		bool bAny = false;
		for (float T = 0.0f; T <= Len; T += 0.05f)
			if (OnRoad(A + AB * (T / Len))) { if (!bAny) Z.T0 = T; Z.T1 = T; bAny = true; }
		const FVec2 Mid = A + AB * 0.5f;
		if ((Mid - FVec2(TrfK1X, -4.1f)).Len() < 10.0f) Z.Signal = 2;
		if (std::abs(Mid.X - TrfK2X) < 10.0f && std::abs(Mid.Y - TrfRoadY) < 4.0f) Z.Signal = 5;
		Zebras.push_back(Z);
	};
	const FNavGraph& G = FNavGraph::Get();
	for (int32_t I = 0; I < G.Num(); ++I)
		for (int32_t J = I + 1; J < G.Num(); ++J)
			if (G.IsCrossing(I, J)) AddZebra(G.Node(I).At, G.Node(J).At);
	// bağlantının ağzı: yürüme ağında henüz yoksa burada eklenir
	bool bMouth = false;
	for (const FZebra& Z : Zebras) bMouth = bMouth || ((Z.A + Z.B) * 0.5f - FVec2(TrfK1X, -4.1f)).Len() < 3.0f;
	if (!bMouth) AddZebra({47.2f, -4.1f}, {54.0f, -4.1f});
}

ELamp FRoadMap::Lamp(int32_t Signal, double Seconds) const
{
	const FSignal& S = Signals[static_cast<size_t>(Signal)];
	double T = std::fmod(Seconds - static_cast<double>(S.Offset), static_cast<double>(S.Cycle));
	if (T < 0.0) T += static_cast<double>(S.Cycle);
	const float F = static_cast<float>(T);
	return F < S.Green ? ELamp::Green : F < S.Green + S.Yellow ? ELamp::Yellow : ELamp::Red;
}

bool FRoadMap::MayWalk(const FZebra& Z, double Seconds, float Need) const
{
	if (Z.Signal < 0) return true;
	if (Lamp(Z.Signal, Seconds) != ELamp::Green) return false;
	const FSignal& S = Signals[static_cast<size_t>(Z.Signal)];
	double T = std::fmod(Seconds - static_cast<double>(S.Offset), static_cast<double>(S.Cycle));
	if (T < 0.0) T += static_cast<double>(S.Cycle);
	// yavaş yürüyen de yeşilin ilk iki saniyesinde yola çıkabilir
	return S.Green - static_cast<float>(T) >= std::min(Need, S.Green - 2.0f);
}

const FZebra* FRoadMap::ZebraOn(FVec2 A, FVec2 B) const
{
	for (const FZebra& Z : Zebras)
	{
		const FVec2 AB = Z.B - Z.A, D = B - A;
		const float Len = AB.Len(), Way = D.Len();
		if (Way < 0.01f) continue;
		const FVec2 U = AB * (1.0f / Len);
		if (std::abs(TrfDot(D, U)) < 0.7f * Way) continue;
		const float Ta = TrfDot(A - Z.A, U), Tb = TrfDot(B - Z.A, U);
		const float Lo = std::max(std::min(Ta, Tb), Z.T0), Hi = std::min(std::max(Ta, Tb), Z.T1);
		if (Lo > Hi) continue;
		const float K = std::abs(Tb - Ta) > 1e-4f ? (0.5f * (Lo + Hi) - Ta) / (Tb - Ta) : 0.0f;
		const FVec2 Q = A + D * K - Z.A;
		if (std::abs(Q.X * U.Y - Q.Y * U.X) <= Z.Half + 0.3f) return &Z;
	}
	return nullptr;
}

bool FRoadMap::OnRoad(FVec2 P, float Slack) const
{
	auto Box = [&](float X0, float X1, float Y0, float Y1) { return P.X >= X0 - Slack && P.X <= X1 + Slack && P.Y >= Y0 - Slack && P.Y <= Y1 + Slack; };
	auto Ring = [&](FVec2 C, float R, bool bUp)
	{
		if (P.X > C.X || (bUp ? P.Y < C.Y : P.Y > C.Y)) return false;
		return std::abs((P - C).Len() - R) <= TrfHalfRoad + Slack;
	};
	// K1 ağzının yuvarlak bordür köşeleri (yarıçap 2,5)
	auto Fillet = [&](float X0, float X1, float Cx) { return P.X >= X0 && P.X <= X1 && P.Y >= -5.25f && P.Y <= -TrfHalfRoad && (P - FVec2(Cx, -5.25f)).Len() >= 2.5f - Slack; };
	const float H = TrfHalfRoad;
	return Box(-72.5f, 92.0f, -H, H) || Ring({-72.5f, -7.0f}, 7.0f, true) || Box(-79.5f - H, -79.5f + H, -38.0f, -7.0f)
		|| Box(TrfK1X - H, TrfK1X + H, -45.0f, 0.0f) || Ring({58.6f, -45.0f}, 8.0f, false) || Box(58.6f, 208.0f, TrfRoadY - H, TrfRoadY + H)
		|| Box(TrfK2X - H, TrfK2X + H, TrfRoadY, -26.0f) || Box(208.0f, 218.0f, -60.0f, TrfRoadY + H)
		|| Fillet(TrfK1X - H - 2.5f, TrfK1X - H, TrfK1X - H - 2.5f) || Fillet(TrfK1X + H, TrfK1X + H + 2.5f, TrfK1X + H + 2.5f);
}

const FCabin& Cabin(ECarModel M)
{
	// Tools/Blender/props_vehicles_rail.py CABIN ile aynı
	constexpr float Deg = Pi / 180.0f;
	static const FCabin T[] = {
		{{-0.025f, 0.31f, 0.56f}, {0.455f, 0.31f, 0.90f}, 0.165f, 22.0f * Deg},
		{{0.455f, 0.31f, 0.74f}, {0.935f, 0.31f, 1.08f}, 0.165f, 26.0f * Deg},
		{{-0.06f, 0.37f, 0.56f}, {0.43f, 0.37f, 0.90f}, 0.170f, 22.0f * Deg},
		{{2.02f, 0.52f, 1.10f}, {2.50f, 0.52f, 1.43f}, 0.200f, 38.0f * Deg},
	};
	return T[Idx(M)];
}

const FCarModel& Info(ECarModel M)
{
	// Content/Data/vehicles.json ölçüleri
	static const FCarModel T[] = {
		{"SM_CarBody", "SM_CarWheel", 3.36f, 1.47f, 2.11f, 1.304f, 0.265f, 4.0f},
		{"SM_VanBody", "SM_CarWheel", 3.41f, 1.47f, 2.15f, 1.304f, 0.270f, 3.0f},
		{"SM_TaxiBody", "SM_CarWheel", 4.22f, 1.68f, 2.58f, 1.45f, 0.300f, 2.0f},
		{"SM_MinibusBody", "SM_CarWheel", 6.20f, 2.10f, 3.80f, 1.82f, 0.360f, 1.0f},
	};
	return T[Idx(M)];
}

int32_t CarsWanted(float Hour, float Rain)
{
	const float H = std::fmod(Hour, 24.0f);
	int32_t N = H < 5.0f ? 2 : H < 7.0f ? 4 : H < 9.5f ? 10 : H < 16.0f ? 6 : H < 19.5f ? 9 : H < 22.0f ? 5 : 3;
	if (Rain > 0.4f) N -= 2;
	return Clamp<int32_t>(N, 2, 10);
}

namespace
{
ECarModel TrfModel(FRng& Rng)
{
	float Sum = 0.0f;
	for (size_t I = 0; I < Idx(ECarModel::Count); ++I) Sum += Info(static_cast<ECarModel>(I)).Weight;
	float R = Rng.Unit() * Sum;
	for (size_t I = 0; I < Idx(ECarModel::Count); ++I)
	{
		R -= Info(static_cast<ECarModel>(I)).Weight;
		if (R < 0.0f) return static_cast<ECarModel>(I);
	}
	return ECarModel::KeiCar;
}
}

void FTraffic::Step(float Dt, int32_t Want, const std::vector<FRoadUser>& Users, FVec2 Viewer)
{
	for (FCar& C : Cars) C.bHonk = false;
	Dt = Clamp(Dt, 0.0f, 0.5f);
	if (Dt <= 0.0f) return;
	const int32_t N = 1 + static_cast<int32_t>(Dt / 0.05f);
	const float H = Dt / static_cast<float>(N);
	const FRoadMap& M = FRoadMap::Get();
	for (int32_t K = 0; K < N; ++K)
	{
		Seconds += static_cast<double>(H);
		Drive(H, Users);
		SpawnIn = std::max(0.0f, SpawnIn - H);
		if (SpawnIn > 0.0f || static_cast<int32_t>(Cars.size()) >= Want) continue;
		for (size_t Li = 0; Li < M.Lanes.size(); ++Li)
		{
			const FLane& L = M.Lanes[Li];
			if (!L.bEntry) continue;
			const FVec2 At = L.Path.front();
			if ((At - Viewer).Len() < 40.0f) continue;
			bool bFree = true;
			for (const FCar& C : Cars) bFree = bFree && !(C.Lane == static_cast<int32_t>(Li) && C.S < 22.0f);
			for (const FRoadUser& U : Users) bFree = bFree && (U.Pos - At).Len() > 12.0f;
			if (!bFree) continue;
			FCar C;
			C.Id = NextId++;
			C.Lane = static_cast<int32_t>(Li);
			C.After = L.Next.empty() ? -1 : L.Next[0];
			C.Model = TrfModel(Rng);
			C.Paint = Rng.Int(0, 7);
			C.S = 0.5f * Info(C.Model).Length;
			C.Speed = 5.0f;
			TrfPose(M, C);
			Cars.push_back(C);
			SpawnIn = Rng.Range(2.5f, 7.0f);
			break;
		}
	}
}

void FTraffic::Warm(int32_t Want, FVec2 Viewer)
{
	const FRoadMap& M = FRoadMap::Get();
	Cars.clear();
	// giriş şeridinden çıkışa bütün yol
	std::vector<int32_t> Route;
	float Total = 0.0f;
	for (int32_t L = 0; L >= 0; L = M.Lanes[static_cast<size_t>(L)].Next.empty() ? -1 : M.Lanes[static_cast<size_t>(L)].Next[0])
	{
		Route.push_back(L);
		Total += M.Lanes[static_cast<size_t>(L)].Length;
	}
	if (Want <= 0) return;
	const float Space = Total / static_cast<float>(Want);
	float Next = Rng.Range(2.0f, Space), Base = 0.0f, Last = -100.0f;
	for (const int32_t Li : Route)
	{
		const FLane& L = M.Lanes[static_cast<size_t>(Li)];
		if (L.Junction < 0 && L.Turn == 0)
			for (float S = std::max(0.0f, Next - Base); S < L.Length && static_cast<int32_t>(Cars.size()) < Want; S += 1.0f)
			{
				if (Base + S < Next || Base + S - Last < 12.0f) continue;
				FCar C;
				C.Lane = Li;
				C.After = L.Next.empty() ? -1 : L.Next[0];
				C.Model = TrfModel(Rng);
				const float Half = 0.5f * Info(C.Model).Length;
				C.S = S;
				bool bOk = S > Half + 0.5f && S < L.Length - Half - 1.0f && (L.At(S) - Viewer).Len() > 15.0f;
				for (const FLaneZebra& Z : L.Zebras) bOk = bOk && std::abs(Z.S - S) > Half + 3.0f;
				if (!bOk) continue;
				C.Id = NextId++;
				C.Paint = Rng.Int(0, 7);
				TrfPose(M, C);
				Cars.push_back(C);
				Last = Base + S;
				Next += Space;
			}
		Base += L.Length;
	}
}

bool FTraffic::IsComing(const FZebra& Z) const
{
	const FRoadMap& M = FRoadMap::Get();
	const int32_t Index = static_cast<int32_t>(&Z - M.Zebras.data());
	for (const FCar& C : Cars)
	{
		const float Half = 0.5f * Info(C.Model).Length;
		const float Own = M.Lanes[static_cast<size_t>(C.Lane)].Length;
		// (şerit, başının aracın şeridinin başına uzaklığı)
		const std::array<std::pair<int32_t, float>, 3> Near = {{{C.Prev, C.Prev >= 0 ? -M.Lanes[static_cast<size_t>(C.Prev)].Length : 0.0f}, {C.Lane, 0.0f}, {C.After, Own}}};
		for (const auto& [Lane, At] : Near)
		{
			if (Lane < 0) continue;
			for (const FLaneZebra& Lz : M.Lanes[static_cast<size_t>(Lane)].Zebras)
			{
				if (Lz.Zebra != Index) continue;
				const float Gap = At + Lz.S - Z.Half - (C.S + Half); // ön tampondan geçide
				const bool bPast = C.S - Half > At + Lz.S + Z.Half;
				if (!bPast && (Gap <= 0.0f || (C.Speed > 0.5f && Gap < C.Speed * C.Speed / 8.0f + 1.5f))) return true;
			}
		}
	}
	return false;
}

void FTraffic::Drive(float Dt, const std::vector<FRoadUser>& Users)
{
	const FRoadMap& M = FRoadMap::Get();
	for (FCar& C : Cars)
	{
		const FLane& Lane = M.Lanes[static_cast<size_t>(C.Lane)];
		const FCarModel& Md = Info(C.Model);
		const float Half = 0.5f * Md.Length, Front = C.S + Half, V = C.Speed;
		const float Look = std::max(16.0f, V * V / 4.0f + 12.0f);

		// Önümdeki şeritler: (şerit, başının benim şeridimin başına uzaklığı)
		struct FAhead { int32_t Lane; float At; };
		std::array<FAhead, 8> Chain{};
		size_t NumChain = 0;
		float Off = 0.0f;
		for (int32_t L = C.Lane; L >= 0 && NumChain < Chain.size() && Off - C.S < Look + 20.0f;)
		{
			Chain[NumChain++] = {L, Off};
			const FLane& Q = M.Lanes[static_cast<size_t>(L)];
			Off += Q.Length;
			L = Q.Next.empty() ? -1 : Q.Next[0];
		}

		// hız sınırı: öndeki dönüşe yavaşlayarak girilir
		float V0 = Lane.Limit;
		for (size_t I = 1; I < NumChain; ++I)
		{
			const float Lim = M.Lanes[static_cast<size_t>(Chain[I].Lane)].Limit;
			V0 = std::min(V0, std::sqrt(Lim * Lim + 4.0f * std::max(0.0f, Chain[I].At - C.S)));
		}

		float Acc = 1e9f;
		// öndeki araç
		for (const FCar& O : Cars)
		{
			if (&O == &C) continue;
			for (size_t I = 0; I < NumChain; ++I)
			{
				if (O.Lane != Chain[I].Lane) continue;
				const float D = Chain[I].At + O.S - C.S;
				if (D <= 0.0f) continue;
				Acc = std::min(Acc, TrfFollow(V, D - Half - 0.5f * Info(O.Model).Length, O.Speed, TrfGap));
				break;
			}
		}
		bool bPerson = false;
		auto Block = [&](float Gap, float Stand, bool bByPerson)
		{
			const float A = TrfFollow(V, Gap, 0.0f, Stand);
			if (bByPerson && Gap < Stand + 2.5f) bPerson = true;
			Acc = std::min(Acc, A);
		};

		// ışık ve kavşak: çizgiye uzaklık
		if (Lane.Signal >= 0 && C.Committed != C.Lane)
		{
			const float D = Lane.Length - Front;
			if (D > -0.3f)
			{
				const ELamp Lamp = M.Lamp(Lane.Signal, Seconds);
				bool bStop = false;
				if (Lamp != ELamp::Green)
				{
					if (V * V / (2.0f * (Lamp == ELamp::Yellow ? 3.5f : 0.97f * TrfMaxBrake)) > D + 0.05f && V > 1.0f) C.Committed = C.Lane;
					else bStop = true;
				}
				// kesişen dönüş doluysa ya da çıkışta yer yoksa kavşağa girilmez
				if (!bStop && D < 10.0f && NumChain > 2 && V * V / 8.0f < D + 0.3f)
				{
					const int32_t In = Chain[1].Lane;
					const FLane& Inner = M.Lanes[static_cast<size_t>(In)];
					for (const FCar& O : Cars)
					{
						if (&O == &C) continue;
						const float OHalf = 0.5f * Info(O.Model).Length;
						if (Inner.Junction >= 0)
						{
							const bool bIn = O.Lane != In && M.Lanes[static_cast<size_t>(O.Lane)].Junction == Inner.Junction;
							const bool bTail = O.Prev >= 0 && O.Prev != In && M.Lanes[static_cast<size_t>(O.Prev)].Junction == Inner.Junction && O.S < OHalf;
							bStop = bStop || bIn || bTail;
						}
						bStop = bStop || (O.Lane == Chain[2].Lane && O.Speed < 1.0f && O.S - OHalf < Md.Length + 1.0f);
					}
				}
				if (bStop) Block(D, 0.4f, false);
			}
		}

		// yaya geçitleri
		for (size_t I = 0; I < NumChain; ++I)
			for (const FLaneZebra& Lz : M.Lanes[static_cast<size_t>(Chain[I].Lane)].Zebras)
			{
				const FZebra& Z = M.Zebras[static_cast<size_t>(Lz.Zebra)];
				const float D = Chain[I].At + Lz.S - Z.Half - 0.6f - Front;
				if (D < -0.7f || D > Look) continue;
				const FVec2 AB = Z.B - Z.A, Dir = AB * (1.0f / AB.Len());
				bool bBusy = false, bNear = false;
				for (const FRoadUser& U : Users)
				{
					if (U.HalfLong > 0.0f) continue;
					const FVec2 Q = U.Pos - Z.A;
					const float T = TrfDot(Q, Dir), W = std::abs(Q.X * Dir.Y - Q.Y * Dir.X);
					const float Out = std::max(Z.T0 - T, T - Z.T1); // asfalta uzaklık
					if (W > Z.Half + 1.2f || Out > 3.0f) continue;
					const float Toward = TrfDot(U.Vel, Dir) * (T < 0.5f * (Z.T0 + Z.T1) ? 1.0f : -1.0f);
					if ((Out <= 0.0f && W <= Z.Half + 0.4f) || (Out <= 1.2f && Toward > 0.2f)) bBusy = true;
					if (U.Vel.Len() > 0.2f || (Z.Signal < 0 && Out <= 1.5f)) bNear = true;
				}
				// duramayacak kadar yakınsa geçer
				if (bBusy && V * V / (2.0f * TrfMaxBrake) <= D + 0.6f) Block(std::max(0.05f, D), 0.3f, D < 3.0f);
				else if (bNear) V0 = std::min(V0, std::sqrt(3.5f * 3.5f + 4.0f * std::max(0.0f, D)));
			}

		// yoldaki herkes: yaya, oyuncu, oyuncunun aracı
		for (const FRoadUser& U : Users)
		{
			if ((U.Pos - C.Pos).Len() > Look + 6.0f) continue;
			const bool bBox = U.HalfLong > 0.0f;
			const FVec2 Axis{std::cos(U.Yaw), std::sin(U.Yaw)};
			float Best = 1e9f;
			for (int32_t K = bBox ? -1 : 0; K <= (bBox ? 1 : 0); ++K)
			{
				const FVec2 P = U.Pos + Axis * (static_cast<float>(K) * std::max(0.0f, U.HalfLong - U.Radius));
				if (!M.OnRoad(P, 0.1f)) continue;
				const float Reach = 0.5f * Md.Width + U.Radius + 0.35f;
				for (float D = 0.0f; D <= Look; D += 0.4f)
				{
					const float S = C.S + D;
					size_t I = 0;
					while (I + 1 < NumChain && S > Chain[I + 1].At) ++I;
					const FVec2 Q = TrfExt(M.Lanes[static_cast<size_t>(Chain[I].Lane)], S - Chain[I].At);
					if ((Q - P).Len() > Reach) continue;
					// aracın yarısından gerideki (yanındaki) engellemez
					if (D > 0.5f * Half) Best = std::min(Best, D);
					break;
				}
			}
			if (Best < 1e8f) Block(std::max(0.05f, Best - Half), 1.2f + U.Radius, true);
		}

		const float Free = V > V0 ? -std::min(3.0f, (V - V0) * 2.0f) : TrfAccel * (1.0f - (V / std::max(0.1f, V0)) * (V / std::max(0.1f, V0)));
		C.Accel = Clamp(std::min(Free, Acc), -TrfMaxBrake, TrfMaxAccel);
		C.Waited = bPerson && V < 0.3f ? C.Waited + Dt : 0.0f;
		C.HonkIn = std::max(0.0f, C.HonkIn - Dt);
		if (C.Waited >= 6.0f && C.HonkIn <= 0.0f) { C.bHonk = true; C.HonkIn = 8.0f + Rng.Range(0.0f, 4.0f); }
	}
	for (FCar& C : Cars)
	{
		const float Was = C.Speed;
		C.Speed = std::max(0.0f, C.Speed + C.Accel * Dt);
		if (C.Speed < 0.05f && C.Accel <= 0.0f) C.Speed = 0.0f;
		C.S += 0.5f * (Was + C.Speed) * Dt;
		C.Stuck = C.Speed < 0.2f ? C.Stuck + Dt : 0.0f;
		C.bBrake = C.Accel < -0.8f || C.Speed < 0.2f;
		while (C.After >= 0 && C.S > M.Lanes[static_cast<size_t>(C.Lane)].Length)
		{
			C.S -= M.Lanes[static_cast<size_t>(C.Lane)].Length;
			C.Prev = C.Lane;
			C.Lane = C.After;
			const FLane& L = M.Lanes[static_cast<size_t>(C.Lane)];
			C.After = L.Next.empty() ? -1 : L.Next[0];
			C.Committed = -1;
		}
		const FLane& L = M.Lanes[static_cast<size_t>(C.Lane)];
		C.Blink = L.Turn;
		if (!C.Blink && C.After >= 0 && L.Length - C.S < 15.0f) C.Blink = M.Lanes[static_cast<size_t>(C.After)].Turn;
		TrfPose(M, C);
	}
	// yalnızca çıkış şeridinin sonunda (ön dingil yolun ucuna varınca) kaybolur
	Cars.erase(std::remove_if(Cars.begin(), Cars.end(), [&](const FCar& C) { return C.After < 0 && C.S + 0.5f * Info(C.Model).WheelBase >= M.Lanes[static_cast<size_t>(C.Lane)].Length; }), Cars.end());
}
} // namespace Kofte
