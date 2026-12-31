#include "Kofte/Beach.h"
#include <algorithm>
#include <cmath>

namespace Kofte
{
float FSwim::Ground(float Y) { return -0.2f * std::clamp((-96.0f - Y) / 26.0f, 0.0f, 1.0f); }

bool FSwim::IsBlocked(FVec2 P)
{
	if (P.X > 129.0f && P.X < 135.0f && P.Y > -139.6f) return true;  // iskele
	const FVec2 Boat = P - FVec2(127.6f, -128.4f), Shored = P - FVec2(115.8f, -120.5f);
	return Boat.Len() < 1.9f || Shored.Len() < 2.1f;
}

float FSwim::Depth() const { return std::clamp((Shore - 0.2f - Pos.Y) / (Shore - 0.2f - Deep), 0.0f, 1.0f); }

void FSwim::Enter(FVec2 At)
{
	Pos = {std::clamp(At.X, West, East), std::min(At.Y, Shore + 0.2f)};
	Yaw = -1.5707963f;
	Speed = Travelled = 0.0f;
}

void FSwim::Step(float Dt, FVec2 Wish, bool bFast)
{
	for (Dt = std::min(Dt, 0.5f); Dt > 0.1f; Dt -= 0.1f) Step(0.1f, Wish, bFast); // düşük karede de aynı yolu alır
	const float Want = std::min(1.0f, Wish.Len());
	if (Want > 0.05f)
	{
		float D = std::fmod(std::atan2(Wish.Y, Wish.X) - Yaw + 3.0f * Pi, 2.0f * Pi) - Pi;
		if (D < -Pi) D += 2.0f * Pi;
		Yaw += std::clamp(D, -2.6f * Dt, 2.6f * Dt);
		if (std::fabs(D) > 2.0f) Speed *= std::exp(-2.0f * Dt); // geri dönerken yavaşlar
	}
	const float Top = (bFast ? Sprint : Cruise) * Want;
	Speed += (Top - Speed) * (1.0f - std::exp(-(Top > Speed ? 1.6f : 1.1f) * Dt));
	const FVec2 Move(std::cos(Yaw) * Speed * Dt, std::sin(Yaw) * Speed * Dt);
	const FVec2 Was = Pos;
	auto Try = [this](FVec2 P)
	{
		P = {std::clamp(P.X, West, East), std::clamp(P.Y, South, Shore + 1.0f)};
		if (IsBlocked(P) && !IsBlocked(Pos)) return false;
		Pos = P;
		return true;
	};
	if (!Try(Pos + Move) && !Try({Pos.X + Move.X, Pos.Y}) && !Try({Pos.X, Pos.Y + Move.Y})) Speed = 0.0f; // engelin yanından kayar
	Travelled += (Pos - Was).Len();
}

void FVolley::Start(FVec2 InMid, float InFloor, int32_t InSide)
{
	*this = FVolley();
	Mid = InMid;
	Floor = InFloor;
	Side = InSide < 0 ? -1 : 1;
	bOn = true;
	Foe = FoeGoal = FoeHome();
	Ball = {Foe.X, Foe.Y, Floor + 1.1f};
	Land = Foe;
	Pause = 1.6f;
	Last = 0;
}

void FVolley::Launch(FVec2 To, float Seconds)
{
	const float End = Floor + Radius, Net = Floor + NetTop + Radius + 0.12f;
	for (int I = 0; I < 40; ++I) // file aşılana dek daha uzun süreli (daha yüksek) atılır
	{
		Vel = {(To.X - Ball.X) / Seconds, (To.Y - Ball.Y) / Seconds, (End - Ball.Z + 0.5f * Gravity * Seconds * Seconds) / Seconds};
		const float T = std::fabs(Vel.X) > 0.01f ? (Mid.X - Ball.X) / Vel.X : -1.0f;
		if (T <= 0.0f || T >= Seconds || Ball.Z + Vel.Z * T - 0.5f * Gravity * T * T >= Net) break;
		Seconds += 0.08f;
	}
	Land = To;
}

bool FVolley::CanReach(FVec2 Me) const
{
	const float H = Ball.Z - Floor;
	return Incoming() && (FVec2(Ball.X, Ball.Y) - Me).Len() < Reach && H > 0.25f && H < 2.35f && Vel.Z < 0.5f;
}

EVolleyEvent FVolley::Point(bool bMine)
{
	++(bMine ? Mine : Theirs);
	BestRally = std::max(BestRally, Rally);
	Rally = 0;
	Pause = 2.4f;
	Last = 0;
	SwingLeft = 0.0f;
	FoeGoal = FoeHome();
	if (Mine < Goal && Theirs < Goal) return bMine ? EVolleyEvent::MyPoint : EVolleyEvent::FoePoint;
	bOn = false;
	return bMine ? EVolleyEvent::Won : EVolleyEvent::Lost;
}

EVolleyEvent FVolley::Step(float Dt, FVec2 Me, FRng& Rng)
{
	EVolleyEvent Out = EVolleyEvent::None;
	const float S = static_cast<float>(Side);
	for (float Left = std::min(Dt, 0.25f); Left > 1.0e-5f && bOn && Out == EVolleyEvent::None;)
	{
		const float H = std::min(Left, 1.0f / 120.0f);
		Left -= H;
		const FVec2 Way = FoeGoal - Foe;
		const float Far = Way.Len(), Go = std::min(Far, FoeSpeed * H);
		if (Far > 0.02f) Foe = Foe + Way * (Go / Far);
		FoePace = Go / H;
		if (Pause > 0.0f)
		{
			Pause -= H;
			Ball = {Foe.X + S * 0.35f, Foe.Y, Floor + 1.15f}; // servisi beklerken top rakibin elinde
			if (Pause > 0.0f) continue;
			if (Far > 0.3f) { Pause = 0.05f; continue; } // servis yerine dönmesi beklenir
			Pause = 0.0f;
			Last = 1;
			Ball.Z = Floor + 1.9f;
			Launch({Mid.X + S * Rng.Range(3.2f, 5.6f), Mid.Y + Rng.Range(-1.8f, 1.8f)}, 2.3f);
			Out = EVolleyEvent::Serve;
			break;
		}
		Vel.Z -= Gravity * H;
		Ball.X += Vel.X * H;
		Ball.Y += Vel.Y * H;
		Ball.Z += Vel.Z * H;
		if (SwingLeft > 0.0f)
		{
			SwingLeft -= H;
			if (CanReach(Me))
			{
				// Topun altına ne kadar iyi girilirse o kadar derine ve yana gider
				const float Q = 1.0f - (FVec2(Ball.X, Ball.Y) - Me).Len() / Reach;
				SwingLeft = 0.0f;
				Last = 0;
				++Rally;
				Launch({Mid.X - S * (3.0f + 3.6f * Q), Mid.Y + std::clamp(Aim * (1.4f + 2.0f * Q) + Rng.Range(-0.5f, 0.5f), -3.6f, 3.6f)}, 1.95f - 0.25f * Q);
				const float Run = (Land - Foe).Len();
				bFoeMiss = Rng.Chance(std::clamp(0.05f + 0.035f * static_cast<float>(Rally) + 0.09f * std::max(0.0f, Run - 1.5f), 0.0f, 0.6f));
				FoeGoal = Land;
				Out = EVolleyEvent::MyHit;
				break;
			}
		}
		if (Last == 0 && !bFoeMiss && Vel.Z < 0.0f && Ball.Z < Floor + 1.15f && (FVec2(Ball.X, Ball.Y) - Foe).Len() < 1.0f)
		{
			Last = 1;
			const float Hard = std::min(1.0f, static_cast<float>(Rally) / 8.0f);
			Launch({Mid.X + S * Rng.Range(2.6f, 6.4f), Mid.Y + Rng.Range(-1.6f - 1.6f * Hard, 1.6f + 1.6f * Hard)}, 2.2f - 0.55f * Hard);
			FoeGoal = FoeHome();
			Out = EVolleyEvent::FoeHit;
			break;
		}
		if (Ball.Z <= Floor + Radius)
		{
			Ball.Z = Floor + Radius;
			Vel = {};
			Out = Point((Ball.X - Mid.X) * S < 0.0f);
		}
	}
	return Out;
}
} // namespace Kofte
