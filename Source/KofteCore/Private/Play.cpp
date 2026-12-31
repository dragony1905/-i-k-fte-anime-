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
