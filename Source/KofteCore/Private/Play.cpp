#include "Kofte/Play.h"
#include <algorithm>
#include <cmath>

namespace Kofte
{
void FSwing::Step(float Dt, float Push)
{
	constexpr float G = 9.81f, Drag = 0.075f, Power = 1.15f;
	Push = std::clamp(Push, -1.0f, 1.0f);
	// Sabit küçük adımlar: kare hızı düşük telefonda da aynı salınım
	for (float Left = std::min(Dt, 0.25f); Left > 1.0e-5f;)
	{
		const float H = std::min(Left, 1.0f / 120.0f);
		Left -= H;
		float Acc = -G / Rope * std::sin(Angle) - Drag * Speed;
		const bool bWith = Push * Speed > 0.0f, bAtRest = std::fabs(Speed) < 0.12f && std::fabs(Angle) < 0.06f;
		if (std::fabs(Push) > 0.05f) Acc += Push * Power * (bAtRest ? 1.0f : bWith ? 0.55f * std::cos(Angle) : 0.4f);
		Speed += Acc * H;
		Angle += Speed * H;
		if (std::fabs(Angle) > MaxAngle) { Angle = std::copysign(MaxAngle, Angle); Speed = 0.0f; }
		Best = std::max(Best, std::fabs(Angle));
	}
}

float FSwing::Height() const { return Rope * (1.0f - std::cos(Angle)); }
bool FSwing::IsStill() const { return std::fabs(Angle) < 0.03f && std::fabs(Speed) < 0.08f; }

FSlideRun::FSlideRun(std::vector<FVec2> InPath) : Path(std::move(InPath))
{
	Dist.reserve(Path.size());
	for (size_t I = 0; I < Path.size(); ++I)
	{
		if (I) Total += (Path[I] - Path[I - 1]).Len();
		Dist.push_back(Total);
	}
}

FVec2 FSlideRun::Sample(float D) const
{
	if (Path.empty()) return {};
	for (size_t I = 1; I < Path.size(); ++I)
		if (D <= Dist[I] && Dist[I] > Dist[I - 1]) return Path[I - 1] + (Path[I] - Path[I - 1]) * (std::max(0.0f, D - Dist[I - 1]) / (Dist[I] - Dist[I - 1]));
	return Path.back();
}

float FSlideRun::Slope() const
{
	const FVec2 D = Sample(std::min(Total, Along + 0.22f)) - Sample(std::max(0.0f, Along - 0.22f)); // kırık çizgi yumuşar: gövde bir anda dönmez
	return std::atan2(-D.Y, std::max(0.001f, D.X));
}

bool FSlideRun::Step(float Dt)
{
	constexpr float G = 9.81f, Friction = 0.30f;
	for (float Left = std::min(Dt, 0.25f); Left > 1.0e-5f && Along < Total;)
	{
		const float H = std::min(Left, 1.0f / 120.0f), S = Slope();
		Left -= H;
		Speed = std::clamp(Speed + (std::sin(S) - Friction * std::cos(S)) * G * H, 0.55f, 6.0f); // düzlükte eliyle iter: yolda takılıp kalmaz
		Along = std::min(Total, Along + Speed * H);
	}
	return Along >= Total;
}

void FBall::Shoot(FVec3 From, const FHoop& H, float Power, float YawOff)
{
	constexpr float G = 9.81f;
	const FVec2 To = H.At - FVec2(From.X, From.Y);
	const float D = std::max(0.6f, To.Len()), Rise = FHoop::RimZ - From.Z, Up = std::clamp(1.20f - 0.045f * D, 0.92f, 1.12f); // yakından dik, uzaktan 53 derece
	const float C = std::cos(Up), Ideal = std::sqrt(G * D * D / (2.0f * C * C * std::max(0.2f, D * std::tan(Up) - Rise)));
	const float V = Ideal * (0.70f + 0.40f * std::clamp(Power, 0.0f, 1.0f)); // Sweet'te tam Ideal
	const float A = std::atan2(To.Y, To.X) + YawOff;
	Pos = From;
	Vel = {V * C * std::cos(A), V * C * std::sin(A), V * std::sin(Up)};
	bCounted = false;
}

EBallEvent FBall::Step(float Dt, const std::vector<FHoop>& Hoops, FVec2 Low, FVec2 High, float Floor)
{
	EBallEvent Out = EBallEvent::None;
	auto Note = [&Out](EBallEvent E) { if (static_cast<int>(E) > static_cast<int>(Out)) Out = E; };
	auto Reflect = [this](FVec3 N, float Keep)
	{
		const float Into = Vel.X * N.X + Vel.Y * N.Y + Vel.Z * N.Z;
		if (Into < 0.0f) Vel = Vel - N * (Into * (1.0f + Keep));
		return -Into;
	};
	for (float Left = std::min(Dt, 0.25f); Left > 1.0e-5f;)
	{
		const float H = std::min(Left, 1.0f / 240.0f); // hızlı top ince çemberin içinden atlamasın
		Left -= H;
		const float Was = Pos.Z;
		Vel.Z -= 9.81f * H * 0.5f; // yarım adım önce, yarım sonra: uzun atış da kare hızından bağımsız aynı yere düşer
		Pos = Pos + Vel * H;
		Vel.Z -= 9.81f * H * 0.5f;
		for (const FHoop& P : Hoops)
		{
			const FVec2 Off(Pos.X - P.At.X, Pos.Y - P.At.Y);
			const float R = Off.Len();
			if (R > 2.5f) continue;
			// sayı: ağırlık merkezi çemberin düzlemini içeriden aşağı geçer
			if (!bCounted && Was >= FHoop::RimZ && Pos.Z < FHoop::RimZ && R < FHoop::RimRadius - 0.05f) { bCounted = true; Vel.X *= 0.35f; Vel.Y *= 0.35f; Vel.Z *= 0.7f; Note(EBallEvent::Score); }
			// çember: topun ortasına en yakın nokta
			if (R > 0.001f)
			{
				const FVec3 Near(P.At.X + Off.X / R * FHoop::RimRadius, P.At.Y + Off.Y / R * FHoop::RimRadius, FHoop::RimZ), D = Pos - Near;
				const float L = D.Len();
				if (L < Radius && L > 0.0001f) { const FVec3 N = D * (1.0f / L); Pos = Near + N * Radius; if (Reflect(N, 0.45f) > 0.6f) Note(EBallEvent::Rim); }
			}
			// pano: Face yönüne bakan dikdörtgen
			const float Front = Off.X * P.Face.X + Off.Y * P.Face.Y + FHoop::BoardGap, Side = -Off.X * P.Face.Y + Off.Y * P.Face.X;
			if (std::fabs(Side) < FHoop::BoardHalf + 0.05f && Pos.Z > FHoop::BoardLow - 0.05f && Pos.Z < FHoop::BoardHigh + 0.05f && std::fabs(Front) < Radius)
			{
				const float S = Vel.X * P.Face.X + Vel.Y * P.Face.Y < 0.0f ? 1.0f : -1.0f; // geldiği yüzden seker
				const float Push = S * Radius - Front;
				Pos.X += P.Face.X * Push;
				Pos.Y += P.Face.Y * Push;
				if (Reflect({P.Face.X * S, P.Face.Y * S, 0.0f}, 0.55f) > 0.5f) Note(EBallEvent::Board);
			}
		}
		if (Pos.Z < Floor + Radius)
		{
			Pos.Z = Floor + Radius;
			if (Vel.Z < -0.9f) { Vel.Z *= -0.72f; Note(EBallEvent::Bounce); } else Vel.Z = 0.0f;
			const float Slow = Vel.Z == 0.0f ? std::max(0.0f, 1.0f - 0.9f * H) : 0.93f; // yerde yuvarlanır, sekince biraz yavaşlar
			Vel.X *= Slow;
			Vel.Y *= Slow;
		}
		if (Pos.X < Low.X) { Pos.X = Low.X; Vel.X = std::fabs(Vel.X) * 0.5f; }
		if (Pos.X > High.X) { Pos.X = High.X; Vel.X = -std::fabs(Vel.X) * 0.5f; }
		if (Pos.Y < Low.Y) { Pos.Y = Low.Y; Vel.Y = std::fabs(Vel.Y) * 0.5f; }
		if (Pos.Y > High.Y) { Pos.Y = High.Y; Vel.Y = -std::fabs(Vel.Y) * 0.5f; }
	}
	return Out;
}

void FKickBall::Kick(FVec2 Way, float Power)
{
	const float L = std::max(0.001f, Way.Len()), P = std::clamp(Power, 0.0f, 1.0f), V = 5.0f + 13.0f * P, Up = 0.03f + 0.34f * P * P; // tam güç üst direği aşabilir
	Vel = {Way.X / L * V * std::cos(Up), Way.Y / L * V * std::cos(Up), V * std::sin(Up)};
	InNet = -1;
}

void FKickBall::Push(FVec2 Runner, FVec2 RunnerVel, float Dt)
{
	const float Go = RunnerVel.Len();
	if (InNet >= 0 || Go < 0.3f || Pos.Z > 0.6f || Dt <= 0.0f) return;
	const FVec2 Way = RunnerVel * (1.0f / Go);
	// kare hızı düşükken koşucu bir karede topu atlayabilir: bu karede geçtiği yolun topa en yakın yeri sayılır
	const float Back = std::min(std::max(0.0f, (Runner.X - Pos.X) * Way.X + (Runner.Y - Pos.Y) * Way.Y), Go * std::min(Dt, 0.4f));
	const FVec2 Off(Pos.X - Runner.X + Way.X * Back, Pos.Y - Runner.Y + Way.Y * Back);
	const float D = Off.Len();
	if (D > 0.48f) return;
	if (D > 0.01f && Off.X * Way.X + Off.Y * Way.Y < -0.1f) return; // arkasında kalan topa değmez
	const float Out = Go * 1.28f + 0.4f;
	const FVec2 Aim = Way + (D > 0.01f ? Off * (0.25f / D) : FVec2());
	const float A = std::max(0.001f, Aim.Len());
	Vel.X = Aim.X / A * Out;
	Vel.Y = Aim.Y / A * Out;
}

EKickEvent FKickBall::Step(float Dt, const std::vector<FGoal>& Goals, FVec2 Low, FVec2 High, float Floor, int32_t KeeperIn, float KeeperAt)
{
	EKickEvent Out = EKickEvent::None;
	auto Note = [&Out](EKickEvent E) { if (static_cast<int>(E) > static_cast<int>(Out)) Out = E; };
	for (float Left = std::min(Dt, 0.25f); Left > 1.0e-5f;)
	{
		const float H = std::min(Left, 1.0f / 240.0f);
		Left -= H;
		const FVec3 Was = Pos;
		Vel.Z -= 9.81f * H * 0.5f;
		Pos = Pos + Vel * H;
		Vel.Z -= 9.81f * H * 0.5f;
		for (size_t I = 0; I < Goals.size(); ++I)
		{
			const FGoal& G = Goals[I];
			const FVec2 Right(-G.Face.Y, G.Face.X);
			auto Ahead = [&](const FVec3& P) { return (P.X - G.At.X) * G.Face.X + (P.Y - G.At.Y) * G.Face.Y; };
			const float F0 = Ahead(Was), F1 = Ahead(Pos), Side = (Pos.X - G.At.X) * Right.X + (Pos.Y - G.At.Y) * Right.Y, Z = Pos.Z - Floor;
			const float VF = Vel.X * G.Face.X + Vel.Y * G.Face.Y, VS = Vel.X * Right.X + Vel.Y * Right.Y;
			auto SetVel = [&](float NF, float NS) { Vel.X = G.Face.X * NF + Right.X * NS; Vel.Y = G.Face.Y * NF + Right.Y * NS; };
			if (InNet == static_cast<int32_t>(I)) // ağ topu tutar
			{
				float F = F1, S = Side;
				if (F < -FGoal::Deep + Radius) { F = -FGoal::Deep + Radius; SetVel(-VF * 0.12f, VS * 0.3f); }
				if (F > -Radius) { F = -Radius; SetVel(-std::fabs(VF) * 0.1f, VS); }
				if (std::fabs(S) > FGoal::Half - Radius) { S = S > 0 ? FGoal::Half - Radius : Radius - FGoal::Half; SetVel(Vel.X * G.Face.X + Vel.Y * G.Face.Y, -VS * 0.15f); }
				Pos.X = G.At.X + G.Face.X * F + Right.X * S;
				Pos.Y = G.At.Y + G.Face.Y * F + Right.Y * S;
				continue;
			}
			// kaleci: çizginin 0,35 m önünde, kolları uzandığı kadar
			constexpr float Line = 0.35f;
			if (KeeperIn == static_cast<int32_t>(I) && F0 >= Line && F1 < Line && std::fabs(Side - KeeperAt) < FKeeper::Reach + Radius && Z < FKeeper::Jump)
			{
				Pos.X += G.Face.X * (Line - F1);
				Pos.Y += G.Face.Y * (Line - F1);
				SetVel(std::fabs(VF) * 0.35f, VS * 0.3f + (Side >= KeeperAt ? 1.6f : -1.6f));
				Note(EKickEvent::Save);
				continue;
			}
			if (F0 >= 0.0f && F1 < 0.0f) // kale çizgisi
			{
				const bool bPost = std::fabs(std::fabs(Side) - FGoal::Half) < Radius && Z < FGoal::High, bBar = std::fabs(Side) < FGoal::Half && std::fabs(Z - FGoal::High) < Radius;
				if (bPost || bBar)
				{
					Pos = Was;
					SetVel(std::fabs(VF) * 0.55f, bPost ? -VS * 0.5f : VS);
					Note(EKickEvent::Post);
				}
				else if (std::fabs(Side) < FGoal::Half && Z < FGoal::High) { InNet = static_cast<int32_t>(I); Note(EKickEvent::Goal); }
			}
			else if (F1 < 0.0f && F1 > -FGoal::Deep && std::fabs(Side) < FGoal::Half + Radius && Z < FGoal::High) // arkadan ya da yandan ağın dışına çarpar
			{
				if (F0 <= -FGoal::Deep) { Pos = Was; SetVel(-std::fabs(VF) * 0.2f, VS * 0.6f); }
				else { Pos = Was; SetVel(VF * 0.6f, -VS * 0.2f); }
			}
		}
		if (Pos.Z < Floor + Radius)
		{
			Pos.Z = Floor + Radius;
			if (Vel.Z < -1.0f) { Vel.Z *= -0.55f; Note(EKickEvent::Bounce); } else Vel.Z = 0.0f;
			const float V = std::sqrt(Vel.X * Vel.X + Vel.Y * Vel.Y), Keep = V > 0.001f ? std::max(0.0f, V - (0.9f + 0.22f * V) * H) / V : 0.0f; // çim
			Vel.X *= Keep;
			Vel.Y *= Keep;
		}
		if (Pos.X < Low.X) { Pos.X = Low.X; Vel.X = std::fabs(Vel.X) * 0.45f; }
		if (Pos.X > High.X) { Pos.X = High.X; Vel.X = -std::fabs(Vel.X) * 0.45f; }
		if (Pos.Y < Low.Y) { Pos.Y = Low.Y; Vel.Y = std::fabs(Vel.Y) * 0.45f; }
		if (Pos.Y > High.Y) { Pos.Y = High.Y; Vel.Y = -std::fabs(Vel.Y) * 0.45f; }
	}
	return Out;
}

void FKeeper::Step(float Dt, const FKickBall& Ball, const FGoal& G)
{
	const FVec2 Right(-G.Face.Y, G.Face.X), Off(Ball.Pos.X - G.At.X, Ball.Pos.Y - G.At.Y);
	const float Far = Off.X * G.Face.X + Off.Y * G.Face.Y, Side = Off.X * Right.X + Off.Y * Right.Y;
	const float In = -(Ball.Vel.X * G.Face.X + Ball.Vel.Y * G.Face.Y), Slip = Ball.Vel.X * Right.X + Ball.Vel.Y * Right.Y;
	float Want = 0.0f;
	if (Far > 0.0f && Far < 14.0f)
	{
		const bool bShot = In > 4.0f;
		Saw = bShot ? Saw + Dt : 0.0f;
		// Şutta varacağı yere koşar ama önce fark etmesi gerekir; topla oynanırken açıyı kapatır
		Want = bShot ? (Saw > React ? Side + Slip * Far / In : At) : Side * std::min(1.0f, 1.0f / std::max(1.0f, Far * 0.4f));
	}
	else Saw = 0.0f;
	const float Limit = FGoal::Half - 0.25f, Step = (Saw > React ? Speed * 0.5f : Speed * 0.4f) * Dt;
	At += std::clamp(std::clamp(Want, -Limit, Limit) - At, -Step, Step);
}

void FDuck::Step(float Dt, FVec2 Middle, float RadiusX, float RadiusY, FVec2 Feared, FRng& Rng)
{
	constexpr float Deg = 57.29578f;
	Timer -= Dt;
	if (Timer <= 0.0f)
	{
		Timer = Rng.Range(1.5f, 5.0f);
		Turn = Rng.Range(-28.0f, 28.0f);
		Speed = Rng.Chance(0.25f) ? 0.04f : Rng.Range(0.18f, 0.42f);
	}
	const FVec2 In = Middle - Pos, Away = Pos - Feared;
	const float Edge = std::sqrt((In.X * In.X) / (RadiusX * RadiusX) + (In.Y * In.Y) / (RadiusY * RadiusY));
	float Want = Yaw + Turn * Dt, Go = Speed, Rate = 60.0f;
	const bool bAfraid = Away.Len() < 2.4f;
	if (Edge > 0.78f) { Want = std::atan2(In.Y, In.X) * Deg; Go = std::max(Go, 0.25f); Rate = 110.0f; }        // kıyıya gelince ortaya döner
	else if (bAfraid) { Want = std::atan2(Away.Y, Away.X) * Deg; Go = 0.9f; Rate = 200.0f; }
	float D = std::fmod(Want - Yaw + 540.0f, 360.0f) - 180.0f;
	if (D < -180.0f) D += 360.0f;
	Yaw = std::fmod(Yaw + std::clamp(D, -Rate * Dt, Rate * Dt) + 360.0f, 360.0f);
	const FVec2 Next = Pos + FVec2(std::cos(Yaw / Deg), std::sin(Yaw / Deg)) * (Go * Dt);
	const FVec2 Q = Next - Middle;
	const float Out = std::sqrt((Q.X * Q.X) / (RadiusX * RadiusX) + (Q.Y * Q.Y) / (RadiusY * RadiusY));
	Pos = Out > 1.0f ? Middle + Q * (1.0f / Out) : Next;
}
} // namespace Kofte
