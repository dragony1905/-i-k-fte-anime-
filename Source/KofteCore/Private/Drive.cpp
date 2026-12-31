#include "Kofte/Drive.h"

namespace Kofte
{
const FRideInfo& Info(ERide R)
{
	static const FRideInfo T[] = {
		{"Otomobil", "SM_CarBody", "SM_CarWheel", 3.36f, 1.47f, 1.55f, 2.11f, 1.304f, 0.265f, 13.0f, 4.0f, 3.2f, 7.0f, 0.9f, 0.62f, 5.0f, {-0.025f, 0.31f, 0.56f}},
		{"Bisiklet", "SM_BikeFrame", "SM_BikeWheel", 1.76f, 0.62f, 1.04f, 1.08f, 0.0f, 0.33f, 7.5f, 1.2f, 1.8f, 4.5f, 0.45f, 0.75f, 3.5f, {-0.3f, 0.0f, 0.95f}},
	};
	return T[Idx(R)];
}

void FDrive::Step(float Dt, float Gas, float Turn, bool bHandbrake, float Surface)
{
	const FRideInfo& I = Info(Kind);
	Dt = Clamp(Dt, 0.0f, 0.5f);
	Gas = Clamp(Gas, -1.0f, 1.0f);
	Turn = Clamp(Turn, -1.0f, 1.0f);
	Surface = Clamp(Surface, 0.2f, 1.0f);
	const int32_t N = 1 + static_cast<int32_t>(Dt * 60.0f);
	const float H = Dt / static_cast<float>(N);
	auto Toward = [](float V, float To, float By) { return V > To ? std::max(To, V - By) : std::min(To, V + By); };
	for (int32_t K = 0; K < N && H > 0.0f; ++K)
	{
		const float Was = Speed;
		bBraking = bHandbrake && std::abs(Speed) > 0.05f;
		bPedalling = false;
		if (bHandbrake) Speed = Toward(Speed, 0.0f, I.Brake * Surface * H);
		else if (Gas > 0.02f && Speed < -0.05f) { bBraking = true; Speed = Toward(Speed, 0.0f, I.Brake * Gas * Surface * H); }
		else if (Gas < -0.02f && Speed > 0.05f) { bBraking = true; Speed = Toward(Speed, 0.0f, -I.Brake * Gas * Surface * H); }
		else if (Gas > 0.02f)
		{
			const float Cap = I.Top * Surface * Gas;
			if (Speed < Cap) { Speed = std::min(Cap, Speed + I.Push * Gas * Surface * H); bPedalling = Kind == ERide::Bike; }
			else Speed = Toward(Speed, Cap, (I.Roll / Surface + 1.0f) * H);
		}
		else if (Gas < -0.02f)
		{
			const float Cap = -I.Back * Surface * -Gas;
			if (Speed > Cap) Speed = std::max(Cap, Speed - 0.6f * I.Push * -Gas * Surface * H);
			else Speed = Toward(Speed, Cap, (I.Roll / Surface + 1.0f) * H);
		}
		else Speed = Toward(Speed, 0.0f, I.Roll / Surface * H);

		// hız arttıkça direksiyon kısılır: yanal ivme Grip'i geçmez
		const float V2 = Speed * Speed;
		const float Max = V2 > 0.01f ? std::min(I.Steer, std::atan(I.Grip * I.WheelBase / V2)) : I.Steer;
		Steer = Clamp(Toward(Steer, -Turn * Max, 2.5f * H), -Max, Max);
		// iki dingilin ortasındaki nokta: gidiş yönü gövdeden Beta kadar sapar
		const float Beta = std::atan(0.5f * std::tan(Steer));
		const float Rate = Speed * std::cos(Beta) * std::tan(Steer) / I.WheelBase;
		const float Move = Yaw + Beta + 0.5f * Rate * H;
		Pos = Pos + FVec2(std::cos(Move), std::sin(Move)) * (Speed * H);
		Yaw += Rate * H;
		while (Yaw > Pi) Yaw -= 2.0f * Pi;
		while (Yaw < -Pi) Yaw += 2.0f * Pi;
		Travelled += static_cast<double>(std::abs(Speed) * H);
		Spin = std::fmod(Spin + Speed * H / I.WheelR, 2.0f * Pi);
		if (bPedalling) Pedal = std::fmod(Pedal + Speed * H / (I.WheelR * 2.4f), 2.0f * Pi);

		const float Lat = Speed * Rate, Ease = std::min(1.0f, 6.0f * H);
		// bisiklet virajın içine yatar (sola dönerken +), otomobil gövdesi dışa yana yatar
		const float LeanTo = Kind == ERide::Bike ? Clamp(std::atan(Lat / 9.81f), -0.6f, 0.6f) : -0.045f * Clamp(Lat / I.Grip, -1.0f, 1.0f);
		Lean += (LeanTo - Lean) * Ease;
		const float Slowing = bBraking ? std::abs(Was - Speed) / H : 0.0f;
		Dive += (0.035f * std::min(1.0f, Slowing / I.Brake) - Dive) * Ease;
	}
}

float FDrive::Bump(FVec2 N)
{
	const float Len = N.Len();
	if (Len < 1e-4f) return 0.0f;
	N = N * (1.0f / Len);
	const FVec2 V = Heading() * Speed;
	const float Into = -(V.X * N.X + V.Y * N.Y);
	if (Into <= 0.0f) return 0.0f;
	const FVec2 Slide = V + N * Into;
	const float Along = Slide.Len();
	// sığ açıda burun duvar boyunca çevrilir; dike yakın çarpışta araç durur
	if (Along > 0.5f * std::abs(Speed))
	{
		const float Sign = Speed >= 0.0f ? 1.0f : -1.0f;
		Yaw = std::atan2(Slide.Y * Sign, Slide.X * Sign);
		Speed = Along * Sign;
	}
	else Speed = 0.0f;
	Steer = 0.0f;
	return Into;
}
} // namespace Kofte
