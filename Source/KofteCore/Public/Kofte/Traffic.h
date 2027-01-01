#pragma once
#include "Kofte/Drive.h"
#include "Kofte/Rng.h"
#include "Kofte/Types.h"
#include <vector>

// Trafik: şeritler, ışıklar ve kendi giden araçlar. Sağdan akar. Yalnızca görüntü ve oynanış içindir, kaydedilmez.
namespace Kofte
{
struct FLaneZebra { int32_t Zebra = 0; float S = 0.0f; }; // şeridin yaya geçidini kestiği yer
// Şerit: tek yönlü yol parçası. Uçları komşu şeridin ucuyla aynı noktadadır
struct KOFTECORE_API FLane
{
	std::vector<FVec2> Path;            // m, plan
	std::vector<float> Dist;            // Path noktalarının başa uzaklığı
	float Length = 0.0f, Limit = 8.0f;  // m, m/sn
	std::vector<int32_t> Next;          // boşsa çıkış kapısı: araç burada kaybolur
	int32_t Signal = -1;                // sonunda durulan ışık (FRoadMap::Signals), yoksa -1
	bool bEntry = false;                // araçlar bu şeridin başında doğar
	int32_t Turn = 0;                   // sinyal: -1 sol, 1 sağ
	int32_t Junction = -1;              // kavşak içi dönüş şeridi: aynı kavşağın öteki dönüşü doluyken girilmez
	std::vector<FLaneZebra> Zebras;
	FVec2 At(float S, float* OutYaw = nullptr) const; // OutYaw: radyan, gidiş yönü (+X'ten saat yönünün tersine)
};
struct FZebra { FVec2 A, B; float Half = 1.4f; int32_t Signal = -1; float T0 = 0.0f, T1 = 0.0f; }; // T0-T1: A'dan itibaren asfaltın başı ve sonu (m); A-B yayanın yürüdüğü çizgi; Half: genişliğin yarısı
enum class ELamp : uint8_t { Green, Yellow, Red };
struct FSignal
{
	const char* Id;
	FVec2 At;
	float Yaw;                          // direğin yeri ve baktığı yön, derece (modelin önü -Y)
	float Cycle, Green, Yellow, Offset; // sn; yeşil bitince sarı, sonra kırmızı
	bool bPed;                          // yaya ışığı: araçların hepsi kırmızıyken yeşil
};

class KOFTECORE_API FRoadMap
{
public:
	static const FRoadMap& Get();
	std::vector<FLane> Lanes;
	std::vector<FZebra> Zebras;
	std::vector<FSignal> Signals;
	ELamp Lamp(int32_t Signal, double Seconds) const;
	bool MayWalk(const FZebra& Z, double Seconds, float Need) const; // ışıksızsa hep true; Need: karşıya geçme süresi
	const FZebra* ZebraOn(FVec2 A, FVec2 B) const;                   // A-B yolunun geçtiği yaya geçidi
	bool OnRoad(FVec2 P, float Slack = 0.0f) const;                  // asfaltın üstünde mi (şerit ortasına uzaklık); Slack: kenardan taşma payı

private:
	FRoadMap();
};

enum class ECarModel : uint8_t { KeiCar, KeiVan, Taxi, Minibus, Count };
struct FCarModel { const char* Mesh; const char* Wheel; float Length, Width, WheelBase, Track, WheelR; float Weight; }; // Weight: ne sıklıkta
KOFTECORE_API const FCarModel& Info(ECarModel M);
KOFTECORE_API const FCabin& Cabin(ECarModel M);

struct FCar
{
	int32_t Id = 0, Lane = 0, After = -1; // After: sıradaki şerit
	ECarModel Model = ECarModel::KeiCar;
	int32_t Paint = 0;                    // 0..7
	float S = 0.0f, Speed = 0.0f, Accel = 0.0f; // S: aracın ortasının şeritteki yeri
	FVec2 Pos;
	float Yaw = 0.0f, Steer = 0.0f;       // radyan
	float Stuck = 0.0f;                   // duran araç kaç saniyedir bekliyor
	int32_t Blink = 0;                    // -1 sol, 1 sağ
	bool bBrake = false, bHonk = false;   // bHonk: bu adımda kornaya bastı
	int32_t Prev = -1;                    // geride bıraktığı şerit (arka dingil hâlâ orada olabilir)
	int32_t Committed = -1;               // sarıda duramayacağı için çizgisini geçtiği şerit
	float Waited = 0.0f, HonkIn = 0.0f;   // yoldaki biri yüzünden bekleme ve sıradaki korna, sn
};
struct FRoadUser { FVec2 Pos, Vel; float Radius = 0.35f; float Yaw = 0.0f, HalfLong = 0.0f; }; // yaya; HalfLong > 0: oyuncunun aracı (kutu)

class KOFTECORE_API FTraffic
{
public:
	// Want: istenen araç sayısı; Viewer: bakanın yeri (araçlar yalnızca giriş şeridinin başında doğar, Viewer'a 40 m'den yakınsa doğmaz)
	void Step(float Dt, int32_t Want, const std::vector<FRoadUser>& Users, FVec2 Viewer);
	void Warm(int32_t Want, FVec2 Viewer);   // oyun açılırken: yollar boş başlamasın diye araçlar şeritlere aralıklı dizilir
	void Clear() { Cars.clear(); }
	bool IsComing(const FZebra& Z) const;    // geçidin üstünde araç var ya da duramayacak kadar yakını geliyor: kaldırımdaki beklesin
	double Seconds = 0.0;                    // ışıkların saati
	std::vector<FCar> Cars;

private:
	FRng Rng{4242};
	int32_t NextId = 1;
	float SpawnIn = 0.0f;
	void Drive(float Dt, const std::vector<FRoadUser>& Users);
};
KOFTECORE_API int32_t CarsWanted(float Hour, float Rain); // günün saatine göre 2..10
} // namespace Kofte
