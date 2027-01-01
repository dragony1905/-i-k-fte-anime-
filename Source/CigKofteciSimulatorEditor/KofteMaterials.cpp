#include "KofteMaterials.h"
#include "Dom/JsonObject.h"
#include "Engine/Texture2D.h"
#include "Engine/Texture2DArray.h"
#include "Engine/VolumeTexture.h"
#include "ImageCore.h"
#include "ImageUtils.h"
#include "MaterialEditingLibrary.h"
#include "Materials/Material.h"
#include "Materials/MaterialExpressionCollectionParameter.h"
#include "Materials/MaterialExpressionCustom.h"
#include "Materials/MaterialExpressionPerInstanceCustomData.h"
#include "Materials/MaterialExpressionPerInstanceRandom.h"
#include "Materials/MaterialExpressionPixelNormalWS.h"
#include "Materials/MaterialExpressionCameraPositionWS.h"
#include "Materials/MaterialExpressionScalarParameter.h"
#include "Materials/MaterialExpressionTextureCoordinate.h"
#include "Materials/MaterialExpressionTextureObjectParameter.h"
#include "Materials/MaterialExpressionTextureSampleParameter2D.h"
#include "Materials/MaterialExpressionTextureSampleParameter2DArray.h"
#include "Materials/MaterialExpressionTextureSampleParameterVolume.h"
#include "Materials/MaterialExpressionTime.h"
#include "Materials/MaterialExpressionVectorParameter.h"
#include "Materials/MaterialExpressionVertexColor.h"
#include "Materials/MaterialExpressionVertexNormalWS.h"
#include "Materials/MaterialExpressionWorldPosition.h"
#include "Materials/MaterialExpressionTransform.h"
#include "Materials/MaterialExpressionPreSkinnedPosition.h"
#include "Materials/MaterialInstanceConstant.h"
#include "Materials/MaterialParameterCollection.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

using ULib = UMaterialEditingLibrary;

namespace
{
struct FIn { FName Name; UMaterialExpression* From; int32 Output = 0; };
struct FOut { FName Name; ECustomMaterialOutputType Type; };

// Bir malzemeyi kısa yoldan kuran yardımcı
struct FGraph
{
	UMaterial* M;
	UMaterialParameterCollection* Mpc;
	int32 Row = 0;

	template <class T> T* Node() { return Cast<T>(ULib::CreateMaterialExpression(M, T::StaticClass(), -1200, 90 * Row++)); }

	// Dokusu eksik malzeme derlenmez ve oyunda damalı varsayılana düşer: aktarım burada durur
	static UTexture2D* Load(const TCHAR* Default)
	{
		UTexture2D* T = KofteImport::Texture(Default);
		if (!T) KofteImport::Problem(FString::Printf(TEXT("Malzemenin istediği doku yok: %s"), Default));
		return T;
	}

	UMaterialExpressionTextureSampleParameter2D* Tex(const TCHAR* Name, const TCHAR* Default, UMaterialExpression* Uv = nullptr)
	{
		auto* E = Node<UMaterialExpressionTextureSampleParameter2D>();
		E->ParameterName = Name;
		E->Texture = Load(Default);
		E->AutoSetSampleType(); // örnekleyici türü dokunun sıkıştırmasına uyar
		if (Uv) E->Coordinates.Connect(0, Uv);
		return E;
	}
	UMaterialExpression* Object(const TCHAR* Name, const TCHAR* Default) // özel düğümün kendisi örnekler
	{
		auto* E = Node<UMaterialExpressionTextureObjectParameter>();
		E->ParameterName = Name;
		E->Texture = Load(Default);
		E->AutoSetSampleType();
		return E;
	}
	UMaterialExpression* Scalar(const TCHAR* Name, float V)
	{
		auto* E = Node<UMaterialExpressionScalarParameter>();
		E->ParameterName = Name;
		E->DefaultValue = V;
		return E;
	}
	UMaterialExpression* Vector(const TCHAR* Name, const FLinearColor& V)
	{
		auto* E = Node<UMaterialExpressionVectorParameter>();
		E->ParameterName = Name;
		E->DefaultValue = V;
		return E;
	}
	UMaterialExpression* World(const TCHAR* Name) // MPC_Kofte değeri
	{
		auto* E = Node<UMaterialExpressionCollectionParameter>();
		E->Collection = Mpc;
		E->ParameterName = Name;
		E->ParameterId = Mpc->GetParameterId(Name);
		return E;
	}
	UMaterialExpressionCustom* Hlsl(const TCHAR* Title, const FString& Code, ECustomMaterialOutputType Type, const TArray<FIn>& In, const TArray<FOut>& Extra = {})
	{
		auto* E = Cast<UMaterialExpressionCustom>(ULib::CreateMaterialExpression(M, UMaterialExpressionCustom::StaticClass(), -400, 120 * Row));
		E->Description = Title;
		E->Code = Code;
		E->OutputType = Type;
		E->Inputs.Reset();
		for (const FIn& I : In)
		{
			FCustomInput& C = E->Inputs.AddDefaulted_GetRef();
			C.InputName = I.Name;
			C.Input.Connect(I.Output, I.From);
		}
		for (const FOut& O : Extra)
		{
			FCustomOutput& C = E->AdditionalOutputs.AddDefaulted_GetRef();
			C.OutputName = O.Name;
			C.OutputType = O.Type;
		}
		E->RebuildOutputs();
		return E;
	}
	void To(UMaterialExpression* E, const TCHAR* Output, EMaterialProperty P)
	{
		// Boş ad ilk çıkıştır; özel düğümün "return" çıkışı her zaman ilk sıradadır
		if (!ULib::ConnectMaterialProperty(E, FCString::Strcmp(Output, TEXT("return")) == 0 ? TEXT("") : Output, P)) UE_LOG(LogTemp, Error, TEXT("KofteImport: %s -> özellik %d bağlanamadı (%s)"), Output, static_cast<int32>(P), *M->GetName());
	}
};

// Boş yuva dokuları (RawAssets/Textures/T_White_*.png): her biri kendi yuvasının sıkıştırma türünde
const TCHAR* White = TEXT("T_White_BC");
const TCHAR* WhiteOrm = TEXT("T_White_ORM");
const TCHAR* FlatNormal = TEXT("T_White_N");

// Gölgelendiricinin ortak ışık bölümü. Çıktı: raw_ (dükkânın içi 0..1), sky_ gökyüzü payı, fill_ eklenecek ışık.
//  - Işık hacmi (Tools/Isik/isik_hacmi.py): V_Sky gökyüzü açıklığı (yön + açıklık), V_Lamp gece lambaları (A: gündüz de yanan dükkân içleri).
//    Vol ve LampOn, World/KofteSky.cpp'den gelir; Lumen açıkken sıfırdır (Room.a ise 0,6).
//  - Dükkânın iç hacmi (x ±4,4 m, y -5,8..-14,2 m, 3,3 m altı): gökyüzü kısılır, tavan lambalarının dolgu ışığı (Room) eklenir.
const TCHAR* RoomCode = TEXT(R"(
float3 rp_ = WP + RN * 26.0; // yüzeyin baktığı tarafa göre: iç duvar içeride, dış duvar dışarıda sayılır
float raw_ = saturate(-max(max(abs(rp_.x) - 440.0, abs(rp_.y + 1000.0) - 420.0), rp_.z - 330.0) / 22.0);
float in_ = raw_ * Room.a;
float rin_ = raw_ * saturate(Room.a * 4.0 - 3.0); // telefon ve tarayıcı çizicisinde 1; Lumen'de 0: gökyüzünün kesilmesini ve yansımayı Lumen hesaplar, Room yalnızca dolgu ışığı kalır
float deep_ = saturate((-580.0 - WP.y) / 520.0);
bool south_ = WP.y > 2200.0 && WP.x > 6600.0; // çarşı ve okul yolu
float2 side_ = south_ ? min(WP.xy - float2(6600.0, 2000.0), float2(23200.0, 8400.0) - WP.xy) : min(WP.xy - float2(-4600.0, WP.x > 4600.0 ? -3300.0 : -4400.0), float2(19000.0, WP.x > 6600.0 ? 2500.0 : WP.x > 4600.0 ? 2200.0 : 1700.0) - WP.xy); // mahalle, doğusundaki meydan ve büyük park
float edge_ = saturate(min(min(side_.x, side_.y), 790.0 - WP.z) / 140.0);
float open_ = pow(saturate(VSky.a + dot(VSky.rgb - 0.5, RN * float3(1.0, -1.0, 1.0))) + 0.0005, 0.80);
float sky_ = lerp(lerp(1.0, open_, edge_ * Vol), lerp(0.62, 0.20, deep_), rin_);
// Dükkânın içi 10 cm'lik hücrelerde pişirilmiştir: lamba altı aydınlık, masa altı ve köşe loş; gökyüzü yalnızca camların gösterdiği kadar
float3 bake_ = lerp(float3(1.0, 1.0, 1.0), VShop.rgb * 4.0, rin_ * 0.80);
sky_ = lerp(sky_, 0.45 * sky_ + 0.55 * saturate(0.10 + 0.62 * VShop.a * VShop.a), rin_);
float3 fill_ = Room.rgb * bake_ * in_ * (0.80 + 0.20 * RN.z) + (VLamp.rgb * LampOn + VLamp.a * VLamp.a * float3(1.0, 0.92, 0.80) * ((1.0 - LampOn) * Vol)) * (1.20 * edge_ * (1.0 - raw_) * (0.72 + 0.28 * RN.z));
// Güneşli zeminden seken ışık: gölgedeki duvarlar sıcak kalır (SunDr.a = 1 iken ay)
fill_ += SunCol.rgb * (0.12 * VSky.a * edge_ * Vol * (1.0 - raw_) * (1.0 - 0.96 * SunDr.a) * (0.65 - 0.35 * RN.z));
// Komşu dükkânların odası (World/KofteInterior, haritanın 200 m güneyinde; o an yalnızca biri kurulu): dört tavan lambası burada hesaplanır
BRANCH
if (abs(WP.y - 20000.0) < 3000.0 && abs(WP.x) < 1500.0 && WP.z < 2500.0) // güneydeki uzak dağlar da bu hizada: yalnız odanın kendisi
{
	float3 at_ = WP - float3(0.0, 20000.0, 0.0);
	float3 off_ = at_ + RN * 26.0;
	float lit_ = 0.0;
	for (int sl_ = 0; sl_ < 4; ++sl_)
	{
		float3 to_ = (float3(sl_ % 2 ? 160.0 : -160.0, sl_ > 1 ? -375.0 : -135.0, 266.0) - at_) * 0.01;
		float d2_ = max(dot(to_, to_), 0.12);
		lit_ += saturate(dot(RN, to_) / sqrt(d2_) * 0.62 + 0.38) / (0.75 + d2_);
	}
	float near_ = min(min(320.0 - abs(off_.x), min(-off_.y, 520.0 + off_.y)), min(off_.z, 275.0 - off_.z)); // köşeler ve eşya altları loş
	float dark_ = 0.70 + 0.30 * saturate(near_ / 26.0);
	fill_ = Store.rgb * ((0.33 + 1.42 * lit_) * dark_ * Store.a);
	sky_ = lerp(sky_, 0.14, saturate(Store.a * 4.0 - 3.0));
	raw_ = 1.0; // içeride ıslaklık ve kar olmaz
}
)");

// Fiziksel tabanlı yansıma. Telefon ve tarayıcı çizicisinde içeride yansıtılacak ortam yoktur (yalnızca gökyüzü küpü), metal ve çini mat kalır.
// Burada dükkânın odası çözümsel ortam olarak kurulur: kutuya paralaks düzeltmeli vuruş (lambri, sıva, zemin, tavan, gündüz camlar) ve
// lambaların pürüzlülüğe göre yayılan parlaması. Sonuç ortam BRDF'iyle çarpılır (bölünmüş toplam). Lumen açıkken rin_ sıfırdır, bu bölüm çalışmaz.
// Girdi: nw_ dünya normali, ro_ pürüzlülük, f0_ dik yansıtma, rin_ oda payı. Çıktı: refl_
const TCHAR* ReflectCode = TEXT(R"(
float3 refl_ = 0.0;
float3 view_ = normalize(Cam - WP);
float nov_ = saturate(abs(dot(nw_, view_)) + 0.0001);
float3 ray_ = reflect(-view_, nw_);
// Ortam BRDF yaklaşımı (Karis, mobil)
float4 br_ = ro_ * float4(-1.0, -0.0275, -0.572, 0.022) + float4(1.0, 0.0425, 1.04, -0.04);
float ab_ = min(br_.x * br_.x, exp2(-9.28 * nov_)) * br_.x + br_.y;
float3 brdf_ = f0_ * (br_.z - 1.04 * ab_) + saturate(50.0 * f0_.g) * (br_.w + 1.04 * ab_);
BRANCH
if (rin_ > 0.01)
{
	float3 safe_ = float3(abs(ray_.x) < 0.001 ? 0.001 : ray_.x, abs(ray_.y) < 0.001 ? 0.001 : ray_.y, abs(ray_.z) < 0.001 ? 0.001 : ray_.z);
	float3 far_ = max((float3(-440.0, -1420.0, 0.0) - WP) / safe_, (float3(440.0, -580.0, 330.0) - WP) / safe_);
	float dist_ = clamp(min(far_.x, min(far_.y, far_.z)), 0.0, 1400.0);
	float3 hit_ = WP + ray_ * dist_;
	float soft_ = 6.0 + ro_ * (40.0 + 0.55 * dist_); // koni genişliği
	float3 env_ = lerp(float3(0.26, 0.135, 0.055), float3(0.64, 0.57, 0.45), smoothstep(112.0 - soft_, 112.0 + soft_, hit_.z));
	env_ = lerp(float3(0.115, 0.050, 0.036), env_, smoothstep(-soft_ * 0.5, soft_ * 0.7, hit_.z));
	env_ = lerp(float3(0.34, 0.30, 0.255), env_, smoothstep(-soft_ * 0.5, soft_ * 0.7, 330.0 - hit_.z)) * Room.rgb * lerp(float3(1.0, 1.0, 1.0), bake_, 0.5);
	// sokağa bakan camlar: gündüz parlak, gece koyu
	float glass_ = smoothstep(-582.0 - soft_ * 1.6, -581.0, hit_.y) * smoothstep(72.0 - soft_, 72.0 + soft_, hit_.z) * smoothstep(-soft_, soft_, 252.0 - hit_.z);
	glass_ *= lerp(step(0.10, frac(hit_.x / 88.0 + 0.5)), 0.90, saturate(ro_ * 4.0));
	env_ = lerp(env_, Horizon.rgb * 1.25 + SunCol.rgb * 0.18, glass_ * 0.92);
	float al_ = max(ro_ * ro_, 0.004);
	const float3 lamp_[7] = { float3(-330.0, -685.0, 222.0), float3(-330.0, -855.0, 222.0), float3(300.0, -646.0, 222.0), float3(210.0, -1000.0, 222.0), float3(-60.0, -1050.0, 272.0), float3(-60.0, -1215.0, 292.0), float3(290.0, -1215.0, 292.0) };
	float glint_ = 0.0;
	for (int li_ = 0; li_ < 7; ++li_)
	{
		float3 to_ = (lamp_[li_] - WP) * 0.01;
		float d2_ = max(dot(to_, to_), 0.09);
		float sharp_ = 1.0 / (2.2 * al_ * al_ + 0.006 / d2_); // yansıma lobu + lambanın kendi boyu
		float cos_ = dot(ray_, to_) / sqrt(d2_) - 1.0;
		glint_ += (sharp_ * exp(sharp_ * cos_) + 1.5 * exp(4.0 * cos_)) / d2_; // lambanın kendisi + aydınlattığı tavan
	}
	refl_ = (env_ + dot(Room.rgb, 0.3333) * float3(1.10, 1.0, 0.86) * min(glint_ * 0.72, 18.0)) * brdf_ * rin_;
}
if (abs(WP.y - 20000.0) < 3000.0 && abs(WP.x) < 1500.0 && WP.z < 2500.0) refl_ += Store.rgb * lerp(float3(0.16, 0.13, 0.10), float3(0.66, 0.64, 0.61), smoothstep(-0.30, 0.90, ray_.z)) * brdf_ * saturate(Store.a * 4.0 - 3.0); // komşu dükkânın odası
)");

// Caddedeki parlak yüzeyler (vitrin camı, su birikintisi, ıslak asfalt, araba boyası) karşı kaldırımı yansıtır. Telefon ve tarayıcı çizicisinin
// yansıma küpünde yalnızca gökyüzü var; caddenin iki yüzü önceden çizilmiş bir şeritten (Tools/Isik/cephe.py) kutu izdüşümüyle okunur.
// Girdi: ray_, brdf_, ro_, rin_. Çıktı: far_col_ eklenecek yansıma, hide_ gökyüzü yansımasının ne kadarını binaların kapattığı, amb_ ortam ışığı
const TCHAR* StreetCode = TEXT(R"(
float3 far_col_ = 0.0;
float hide_ = 0.0;
float3 amb_ = (Horizon.rgb * 0.55 + Zenith.rgb * 0.45) * float3(1.30, 1.17, 1.01);
float slick_ = (1.0 - smoothstep(0.30, 0.54, ro_)) * Vol * (1.0 - rin_) * saturate((640.0 - abs(WP.y)) / 40.0) * saturate((4700.0 - abs(WP.x)) / 100.0);
BRANCH
if (slick_ > 0.01)
{
	float turn_ = abs(ray_.y) < 0.002 ? 0.002 : ray_.y;
	float side_ = turn_ > 0.0 ? 1.0 : -1.0;                     // +1 güney yüzü, -1 dükkânın olduğu kuzey yüzü
	float wall_ = clamp((side_ * 580.0 - WP.y) / turn_, 0.0, 500000.0);
	float road_ = ray_.z < -0.001 ? max(WP.z, 0.0) / -ray_.z : 1000000.0; // yukarı giden ışın yola hiç çarpmaz
	float trip_ = min(wall_, road_);
	float2 at_ = float2(WP.x + ray_.x * trip_, WP.z + ray_.z * trip_);
	float cone_ = ro_ * 0.55 * trip_ + 0.0018 * (length(Cam - WP) + trip_); // pürüzlülük ve uzaklık bulanıklaştırır (cm)
	float mip_ = clamp(log2(max(cone_ / 4.5, 1.0)), 0.0, 5.0);
	float pad_ = 0.5 * exp2(mip_) / 256.0;
	float2 uv_ = float2((at_.x + 4600.0) / 9200.0, (clamp(1.0 - at_.y / 1150.0, pad_, 1.0 - pad_) + (side_ > 0.0 ? 1.0 : 0.0)) * 0.25);
	float4 day_ = Mirror.SampleLevel(MirrorSampler, uv_, mip_);
	float3 nite_ = Mirror.SampleLevel(MirrorSampler, uv_ + float2(0.0, 0.5), mip_).rgb * 3.0;
	float in_strip_ = step(abs(at_.x), 4600.0) * step(at_.y, 1150.0);
	float sun_ = 0.85 * (1.0 - 0.95 * SunDr.a);                  // güneş gücü / pi, sokağın kendi gölgesi düşülmüş
	float3 look_ = day_.rgb * (amb_ + SunCol.rgb * (sun_ * saturate(-side_ * SunDr.y))) + nite_ * (Night * Expo * 0.62);
	float3 ground_ = float3(0.115, 0.115, 0.120) * (amb_ + SunCol.rgb * (sun_ * saturate(SunDr.z)));
	bool bRoad_ = road_ < wall_;
	hide_ = (bRoad_ ? 1.0 : day_.a * in_strip_) * slick_;
	far_col_ = (bRoad_ ? ground_ : look_ * in_strip_) * brdf_ * slick_;
}
)");

// Gerçek HDRI (Tools/Isik/hdri_hazirla.py): alt alta beş gökyüzü (gece, alacakaranlık, akşam, gündüz, kapalı hava). Güneşin yönüne döndürülür;
// ağırlıkları ve renk tonu saate ve havaya göre World/KofteSky.cpp verir. Girdi: hd_ yön. Çıktı: hdri_ ışıma, hw_ 0..1 (0: HDRI kapalı).
const TCHAR* HdriCode = TEXT(R"(
float hw_ = saturate(dot(HdriW, float4(1.0, 1.0, 1.0, 1.0)) + HdriTint.w);
float3 hdri_ = 0.0;
BRANCH
if (hw_ > 0.001)
{
	float2 huv_ = float2(frac((atan2(hd_.y, hd_.x) - atan2(SunDr.y, SunDr.x)) * 0.1591549 + 0.5), clamp(acos(clamp(hd_.z, -1.0, 1.0)) * 0.3183099, 0.003, 0.997) * 0.2);
	hdri_ += HdriW.x * Hdri.SampleLevel(HdriSampler, huv_, 0.0).rgb;
	hdri_ += HdriW.y * Hdri.SampleLevel(HdriSampler, huv_ + float2(0.0, 0.2), 0.0).rgb;
	hdri_ += HdriW.z * Hdri.SampleLevel(HdriSampler, huv_ + float2(0.0, 0.4), 0.0).rgb;
	hdri_ += HdriW.w * Hdri.SampleLevel(HdriSampler, huv_ + float2(0.0, 0.6), 0.0).rgb;
	hdri_ += HdriTint.w * Hdri.SampleLevel(HdriSampler, huv_ + float2(0.0, 0.8), 0.0).rgb;
	hdri_ = min(hdri_, 24.0) * HdriTint.rgb;
}
)");

TArray<FIn> RoomInputs(FGraph& G, UVolumeTexture* Sky, UVolumeTexture* Lamp, UVolumeTexture* Shop, UMaterialExpression* Wp, UMaterialExpression* Normal)
{
	auto* Uvw = G.Hlsl(TEXT("Hacim"), TEXT(R"(
float3 at_ = WP + VN * 24.0;
// Dokunun üstünde mahalle (25 cm hücre), altında meydan bölgesi (50 cm hücre) durur: Tools/Isik/isik_hacmi.py
float2 a_ = clamp((at_.xy - float2(-4600.0, -4400.0)) / 25.0, 0.5, float2(367.5, 243.5));
float2 b_ = clamp((at_.xy - float2(4600.0, -3300.0)) / 50.0, 0.5, float2(155.5, 109.5)) + float2(0.0, 246.0);
float2 c_ = clamp((at_.xy - float2(12400.0, -3300.0)) / 50.0, 0.5, float2(131.5, 109.5)) + float2(158.0, 246.0); // büyük park, meydanın sağında
float2 d_ = clamp((at_.xy - float2(6600.0, 2200.0)) / 50.0, 0.5, float2(167.5, 123.5)) + float2(0.0, 358.0);     // çarşı
float2 e_ = clamp((at_.xy - float2(15000.0, 2200.0)) / 50.0, 0.5, float2(163.5, 123.5)) + float2(170.0, 358.0);  // okul yolu
float2 s_ = WP.x > 15000.0 ? e_ : d_;
return float3((WP.y > 2200.0 && WP.x > 6600.0 ? s_ : WP.x > 12400.0 ? c_ : WP.x > 4600.0 ? b_ : a_) / float2(368.0, 482.0), at_.z / 800.0);)"), CMOT_Float3, {{"WP", Wp}, {"VN", G.Node<UMaterialExpressionVertexNormalWS>()}});
	auto* UvwShop = G.Hlsl(TEXT("Dükkân hacmi"), TEXT("return (WP + VN * 9.0 - float3(-460.0, -1440.0, 0.0)) / float3(920.0, 880.0, 340.0);"), CMOT_Float3, {{"WP", Wp}, {"VN", G.Node<UMaterialExpressionVertexNormalWS>()}});
	auto Volume = [&](const TCHAR* Name, UVolumeTexture* T, UMaterialExpression* At)
	{
		auto* E = G.Node<UMaterialExpressionTextureSampleParameterVolume>();
		E->ParameterName = Name;
		E->Texture = T;
		E->AutoSetSampleType();
		E->Coordinates.Connect(0, At);
		return E;
	};
	return {{"WP", Wp}, {"RN", Normal}, {"Room", G.World(TEXT("Room"))}, {"Store", G.World(TEXT("Store"))}, {"VSky", Volume(TEXT("VolSky"), Sky, Uvw), 5}, {"VLamp", Volume(TEXT("VolLamp"), Lamp, Uvw), 5}, {"VShop", Volume(TEXT("VolShop"), Shop, UvwShop), 5}, {"Vol", G.World(TEXT("Vol"))}, {"LampOn", G.World(TEXT("LampOn"))}, {"SunCol", G.World(TEXT("SunColor"))}, {"SunDr", G.World(TEXT("SunDir"))}};
}

UMaterial* NewMaterial(const TCHAR* Name, TArray<UObject*>& Made)
{
	UMaterial* M = NewObject<UMaterial>(KofteImport::NewPackage(TEXT("Materials/Master"), Name), Name, RF_Public | RF_Standalone);
	M->FloatPrecisionMode = MFPM_Full_MaterialExpressionOnly; // telefonda yarım duyarlık döşeme UV'sini ve zamanı bozar
	Made.Add(M);
	return M;
}

void Finish(UMaterial* M)
{
	M->PreEditChange(nullptr);
	M->PostEditChange();
}
} // namespace

// Döşenen yüzeyler. Islaklık ve su birikintisi yalnızca yukarı bakan ve "wet" değeri yüksek malzemelerde görünür.
UMaterial* FKofteMaterials::Surface(const TCHAR* Name, int32 Kind)
{
	UMaterial* M = NewMaterial(Name, Made);
	FGraph G{M, Params};
	ULib::SetBaseMaterialUsage(M, MATUSAGE_InstancedStaticMeshes, true);
	if (Kind == 0 || Kind == 2) ULib::SetBaseMaterialUsage(M, MATUSAGE_Nanite, true);

	const bool bMerged = Kind == 4; // bütün opak yüzeyler tek malzemede: doku dizisi + köşe verisindeki parametreler
	if (bMerged) { Kind = 0; ULib::SetBaseMaterialUsage(M, MATUSAGE_Nanite, true); }
	UMaterialExpression *U1 = nullptr, *U2 = nullptr, *U3 = nullptr, *ArrayUv = nullptr;
	if (bMerged)
	{
		auto Uv = [&G](int32 I) { auto* E = G.Node<UMaterialExpressionTextureCoordinate>(); E->CoordinateIndex = I; return E; };
		// Köşe verisi küçük kalsın: malzemenin numarası köşe renginin alfasındadır; değerleri köşe gölgelendiricisinde bu tablodan okunur
		FString Table = FString::Printf(TEXT("static const float4 A_[%d] = {"), Surfaces.Num()), Rest = FString::Printf(TEXT("static const float2 B_[%d] = {"), Surfaces.Num());
		for (const auto& S : Surfaces) // kayıt sırası = numara
		{
			Table += FString::Printf(TEXT("float4(%d.0, %.4f, %.4f, %.4f),"), S.Value.Slice, S.Value.Rough, S.Value.Metal, S.Value.Normal);
			Rest += FString::Printf(TEXT("float2(%.4f, %.4f),"), S.Value.Wet, S.Value.Coat);
		}
		Table.LeftChopInline(1);
		Rest.LeftChopInline(1);
		auto* Look = G.Hlsl(TEXT("Yüzey tablosu"), Table + TEXT("};\n") + Rest + FString::Printf(TEXT("};\nint k_ = clamp((int)(Id * 255.0 + 0.5), 0, %d);\nBu = A_[k_].zw;\nCu = B_[k_];\nreturn A_[k_].xy;"), Surfaces.Num() - 1), CMOT_Float2,
			{{"Id", G.Node<UMaterialExpressionVertexColor>(), 4}}, {{"Bu", CMOT_Float2}, {"Cu", CMOT_Float2}});
		M->NumCustomizedUVs = 4;
		G.To(Look, TEXT("return"), MP_CustomizedUVs1);
		G.To(Look, TEXT("Bu"), MP_CustomizedUVs2);
		G.To(Look, TEXT("Cu"), MP_CustomizedUVs3);
		U1 = Uv(1); U2 = Uv(2); U3 = Uv(3);
		ArrayUv = G.Hlsl(TEXT("Dilim"), TEXT("return float3(Uv, floor(U1.x + 0.5));"), CMOT_Float3, {{"Uv", Uv(0)}, {"U1", U1}});
	}
	auto Layer = [&](const TCHAR* Param, const TCHAR* Default, UTexture2DArray* Array) -> UMaterialExpression*
	{
		if (!bMerged) return G.Tex(Param, Default);
		auto* E = G.Node<UMaterialExpressionTextureSampleParameter2DArray>();
		E->ParameterName = Param;
		E->Texture = Array;
		E->AutoSetSampleType();
		E->Coordinates.Connect(0, ArrayUv);
		return E;
	};
	UMaterialExpression* Bc = Layer(TEXT("BC"), White, ArrayBc);
	UMaterialExpression* Vc = G.Node<UMaterialExpressionVertexColor>();
	UMaterialExpression* Base = G.Vector(TEXT("Base"), FLinearColor::White);
	UMaterialExpression* UseVc = G.Scalar(TEXT("VertexColor"), 1.0f);
	UMaterialExpression* Rough = G.Scalar(TEXT("Rough"), 1.0f);
	UMaterialExpression* Wp = G.Node<UMaterialExpressionWorldPosition>();
	const FString Colour = TEXT("float3 vc = pow(max(VC.rgb, 0.0001), 2.2);\nfloat3 c = BC.rgb * Base.rgb * lerp(float3(1,1,1), vc, UseVc);\n");

	if (Kind == 0)
	{
		UMaterialExpression* N = Layer(TEXT("N"), FlatNormal, ArrayN);
		UMaterialExpression* Orm = Layer(TEXT("ORM"), WhiteOrm, ArrayOrm);
		auto Pick = [&](const TCHAR* Param, float Default, UMaterialExpression* From, const TCHAR* Code) -> UMaterialExpression*
		{
			return bMerged ? static_cast<UMaterialExpression*>(G.Hlsl(Param, Code, CMOT_Float1, {{"U", From}})) : G.Scalar(Param, Default);
		};
		if (bMerged) Rough = Pick(TEXT("Rough"), 1.0f, U1, TEXT("return U.y;"));
		auto* Wn = G.Node<UMaterialExpressionVertexNormalWS>();
		TArray<FIn> In = RoomInputs(G, VolSky, VolLamp, VolShop, Wp, Wn);
		In.Append({{"BC", Bc}, {"VC", Vc}, {"Base", Base}, {"UseVc", UseVc}, {"N", N}, {"ORM", Orm}, {"RoughK", Rough}, {"MetalK", Pick(TEXT("Metal"), 1.0f, U2, TEXT("return U.x;"))}, {"NormalK", Pick(TEXT("NormalStrength"), 1.0f, U2, TEXT("return U.y;"))},
			{"Wet", Pick(TEXT("Wet"), 0.5f, U3, TEXT("return U.x;"))}, {"Coat", Pick(TEXT("Coat"), 0.0f, U3, TEXT("return U.y;"))}, {"Uv0", G.Node<UMaterialExpressionTextureCoordinate>()}, {"Micro", G.World(TEXT("Micro"))}, {"NormalOn", G.World(TEXT("NormalOn"))}, {"ReflOn", G.World(TEXT("ReflOn"))}, {"WN", Wn}, {"Wetness", G.World(TEXT("Wetness"))}, {"Puddle", G.World(TEXT("Puddle"))}, {"Rain", G.World(TEXT("Rain"))}, {"T", G.Node<UMaterialExpressionTime>()},
			{"Cam", G.Node<UMaterialExpressionCameraPositionWS>()}, {"Horizon", G.World(TEXT("Horizon"))}, {"Zenith", G.World(TEXT("Zenith"))}, {"Night", G.World(TEXT("Night"))}, {"Expo", G.World(TEXT("Expo"))}, {"Mirror", G.Object(TEXT("Mirror"), TEXT("T_StreetMirror"))}});
		auto* E = G.Hlsl(TEXT("Yüzey"), Colour + FString(RoomCode) + TEXT(R"(
// Büyük ölçekli hafif renk oynaması döşeme tekrarını gizler
float3 w = WP * 0.0042;
c *= 1.0 + 0.055 * saturate(2.0 - length(Cam - WP) / 9000.0) * sin(w.x * 1.7 + sin(w.y * 1.3)) * sin(w.y * 1.9 + sin(w.z * 2.1 + w.x));
Rough = ORM.g * RoughK;
Metal = ORM.b * MetalK;
Ao = lerp(1.0, ORM.r, 0.85);
float3 n = float3(N.xy * (NormalK * NormalOn), max(N.z, 0.05));
// Yakın plan ayrıntısı (kodla üretilen doku): 3,5 m'den yakında, dokunun çözünürlüğünün yetmediği yerde ince pütür. İki kat değer gürültüsü ve türevi
float near_ = Micro * saturate(1.0 - length(Cam - WP) / 350.0) * (1.0 - 0.7 * Coat);
BRANCH
if (near_ > 0.01)
{
	float3 fine_ = 0.0;
	float2 mq_ = Uv0 * 150.0;
	float ma_ = 1.0;
	for (int mi_ = 0; mi_ < 2; ++mi_)
	{
		float2 mc_ = floor(mq_), mf_ = frac(mq_);
		float2 mu_ = mf_ * mf_ * (3.0 - 2.0 * mf_), md_ = 6.0 * mf_ * (1.0 - mf_);
		float4 mh_ = frac(sin(float4(dot(mc_, float2(12.9898, 78.233)), dot(mc_ + float2(1.0, 0.0), float2(12.9898, 78.233)), dot(mc_ + float2(0.0, 1.0), float2(12.9898, 78.233)), dot(mc_ + 1.0, float2(12.9898, 78.233)))) * 43758.5453);
		float mk_ = mh_.x - mh_.y - mh_.z + mh_.w;
		fine_ += ma_ * float3(lerp(lerp(mh_.x, mh_.y, mu_.x), lerp(mh_.z, mh_.w, mu_.x), mu_.y) - 0.5, md_ * (mh_.yz - mh_.x + mk_ * mu_.yx));
		mq_ = mq_ * 2.7 + 17.3;
		ma_ *= 0.55;
	}
	n.xy += clamp(fine_.yz, -1.0, 1.0) * (0.085 * near_ * NormalK);
	Rough = saturate(Rough + 0.07 * near_ * fine_.x);
	c *= 1.0 + 0.045 * near_ * fine_.x;
}
float up = saturate(WN.z * 1.6 - 0.35);
float open_ground = step(0.7, Wet) * up * (1.0 - raw_);
// Tekerlek izleri: iki şeridin tekerlek hatlarında asfalt aşınıp parlar, çizgiler solar
float track = smoothstep(27.0, 7.0, abs(abs(abs(WP.y) - 140.0) - 72.0)) * step(abs(WP.y), 272.0) * step(WP.z, 14.0) * open_ground * (0.60 + 0.40 * sin(WP.x * 0.0031 + 2.0 * sin(WP.x * 0.0013)));
c *= 1.0 - 0.11 * track;
Rough -= 0.10 * track * (1.0 - Metal);
float wet = Wetness * Wet * (0.35 + 0.65 * up) * (1.0 - raw_);
// Su, geniş çukurlarda toplanır; kenarını zeminin kendi pütürü ve derzi belirler
float blob = 0.5 + 0.27 * sin(WP.x * 0.011 + sin(WP.y * 0.017) * 1.7) + 0.21 * sin(WP.y * 0.013 + sin(WP.x * 0.009) * 2.1)
	+ 0.09 * sin(WP.x * 0.041 + 1.3 * sin(WP.y * 0.053)) * sin(WP.y * 0.047 + 1.7) - 0.30 * (ORM.r - 0.98) + clamp(1.6 * (ORM.g - 0.81), -0.10, 0.10) + 0.05 * track;
float puddle = Puddle * open_ground * smoothstep(0.60, 0.67, blob);
c *= lerp(1.0, 0.60, wet);
Rough = lerp(lerp(Rough, 0.24, wet * 0.8), 0.045, puddle);
// Damla halkaları
float2 q = WP.xy * 0.045;
float2 id = floor(q), f = frac(q) - 0.5;
float h = frac(sin(dot(id, float2(12.9898, 78.233))) * 43758.5453);
float t = frac(T * 1.25 + h);
float2 o = f + (h - 0.5) * 0.35;
float d = length(o) + 0.0001;
float ring = sin((d - t * 0.48) * 58.0) * smoothstep(0.09, 0.0, abs(d - t * 0.48)) * (1.0 - t);
n.xy = lerp(n.xy, o / d * ring * 0.55 * Rain, puddle);
Normal = normalize(n);
c = min(c, 1.0);
// Metalde yayınık ışık olmaz, yalnızca yansıtır: odanın içinde dolgu ışığının yerini yansıma alır
Glow = c * fill_ * lerp(1.0, ORM.r, 0.6) * (1.0 - lerp(0.30, 0.94, in_) * Metal);
Ao *= sky_ * (1.0 - 0.80 * rin_ * Metal);
float3 nw_ = normalize(mul(Normal, (float3x3)Parameters.TangentToWorld));
float ro_ = Rough;
float3 f0_ = lerp(float3(0.04, 0.04, 0.04), c, Metal);
)") + FString(ReflectCode) + StreetCode + TEXT(R"(
Glow += (refl_ + far_col_) * (ReflOn * lerp(1.0, ORM.r, 0.7));
// Vernik (clear coat): rengin üstünde ikinci, pürüzsüz ve renksiz katman. Alttaki pütürden bağımsız, yüzeyin kendi eğimiyle yansıtır
float coat_ = Coat * lerp(1.0, ORM.r, 0.5);
BRANCH
if (coat_ > 0.01)
{
	float3 cw_ = normalize(WN);
	float cv_ = saturate(abs(dot(cw_, view_)));
	float3 cr_ = reflect(-view_, cw_);
	float cf_ = (0.04 + 0.96 * pow(1.0 - cv_, 5.0)) * coat_;
	float3 up_ = lerp(Horizon.rgb, Zenith.rgb, pow(saturate(cr_.z), 0.52)) * sky_;
	float3 out_ = lerp(float3(0.10, 0.10, 0.105) * amb_, up_, smoothstep(-0.08, 0.10, cr_.z));
	float3 inn_ = Room.rgb * bake_ * lerp(0.22, 0.95, smoothstep(-0.2, 0.8, cr_.z));
	Glow += cf_ * lerp(out_, inn_, rin_) + SunCol.rgb * (coat_ * 4.0 * pow(saturate(dot(cr_, SunDr.xyz)), 900.0) * sky_ * sky_ * (1.0 - rin_) * (1.0 - 0.9 * SunDr.a));
	c *= 1.0 - 0.5 * cf_;
}
// Binaların kapattığı yönde gökyüzü yansımaz (AO motorun gökyüzü yansımasını kısar); yayınık payı geri eklenir
Glow += c * (1.0 - Metal) * amb_ * (hide_ * 0.9 * Ao * saturate(0.55 + 0.45 * RN.z));
Ao *= 1.0 - 0.9 * hide_;
return c;)"), CMOT_Float3,
			In,
			{{"Rough", CMOT_Float1}, {"Metal", CMOT_Float1}, {"Ao", CMOT_Float1}, {"Normal", CMOT_Float3}, {"Glow", CMOT_Float3}});
		G.To(E, TEXT("Glow"), MP_EmissiveColor);
		G.To(E, TEXT("return"), MP_BaseColor);
		G.To(E, TEXT("Rough"), MP_Roughness);
		G.To(E, TEXT("Metal"), MP_Metallic);
		G.To(E, TEXT("Ao"), MP_AmbientOcclusion);
		G.To(E, TEXT("Normal"), MP_Normal);
	}
	else if (Kind == 1)
	{
		M->BlendMode = BLEND_Masked;
		M->TwoSided = true;
		M->OpacityMaskClipValue = 0.4f;
		M->SetShadingModel(MSM_TwoSidedFoliage);
		TArray<FIn> In = RoomInputs(G, VolSky, VolLamp, VolShop, Wp, G.Node<UMaterialExpressionVertexNormalWS>());
		In.Append({{"BC", Bc, 5}, {"VC", Vc}, {"Base", Base}, {"UseVc", UseVc}});
		auto* E = G.Hlsl(TEXT("Yaprak"), Colour + FString(RoomCode) + TEXT(R"(
Mask = BC.a;
Through = c * float3(0.75, 0.85, 0.45) * sky_;
Glow = c * fill_;
Ao = sky_;
return c;)"), CMOT_Float3, In,
			{{"Mask", CMOT_Float1}, {"Through", CMOT_Float3}, {"Glow", CMOT_Float3}, {"Ao", CMOT_Float1}});
		G.To(E, TEXT("Glow"), MP_EmissiveColor);
		G.To(E, TEXT("Ao"), MP_AmbientOcclusion);
		G.To(E, TEXT("return"), MP_BaseColor);
		G.To(E, TEXT("Mask"), MP_OpacityMask);
		G.To(E, TEXT("Through"), MP_SubsurfaceColor);
		G.To(Rough, TEXT(""), MP_Roughness);
		auto* Sway = G.Hlsl(TEXT("Rüzgâr"), TEXT(R"(
float high = saturate((WP.z - 60.0) / 500.0);
float a = T * (1.1 + Wind * 2.2) + WP.x * 0.006 + WP.y * 0.008;
return float3(sin(a) + 0.4 * sin(a * 2.7 + WP.z * 0.02), cos(a * 0.8), 0.25 * sin(a * 1.9)) * (1.2 + Wind * 9.0) * high;)"),
			CMOT_Float3, {{"WP", Wp}, {"T", G.Node<UMaterialExpressionTime>()}, {"Wind", G.World(TEXT("Wind"))}});
		G.To(Sway, TEXT("return"), MP_WorldPositionOffset);
	}
	else if (Kind == 2)
	{
		// Kind 2: tabela, lamba, fener ve pencere. "Lit" gündüz payı; "Windows" 1 ise ev pencereleri rastgele yanar.
		auto* E = G.Hlsl(TEXT("Işık"), Colour + TEXT(R"(
float3 cell = floor(WP / float3(270.0, 270.0, 285.0));
float h = frac(sin(dot(cell, float3(12.9898, 78.233, 37.719))) * 43758.5453);
float on = lerp(1.0, step(0.38, h) * (0.55 + 0.45 * frac(h * 7.0)), Windows);
float level = lerp(Lit, 1.0, Night) * on;
Glow = c * Emissive * 0.62 * level * Expo * GlowOn;
return c * lerp(1.0, 0.25, Windows);)"), CMOT_Float3,
			{{"BC", Bc}, {"VC", Vc}, {"Base", Base}, {"UseVc", UseVc}, {"WP", Wp}, {"GlowOn", G.World(TEXT("GlowOn"))}, {"Windows", G.Scalar(TEXT("Windows"), 0.0f)}, {"Night", G.World(TEXT("Night"))}, {"Expo", G.World(TEXT("Expo"))}, {"Lit", G.Scalar(TEXT("Lit"), 0.3f)}, {"Emissive", G.Scalar(TEXT("Emissive"), 3.0f)}},
			{{"Glow", CMOT_Float3}});
		G.To(E, TEXT("return"), MP_BaseColor);
		G.To(E, TEXT("Glow"), MP_EmissiveColor);
		G.To(Rough, TEXT(""), MP_Roughness);
	}
	else
	{
		// Önceden çarpılmış saydamlık: yansıma camın arkasındakine eklenir, saydamlıkla sönmez (gerçek camda olduğu gibi)
		M->BlendMode = BLEND_AlphaComposite;
		M->TranslucencyLightingMode = TLM_SurfacePerPixelLighting;
		auto* E = G.Hlsl(TEXT("Cam"), Colour + TEXT(R"(
float3 v = normalize(Cam - WP);
float f = pow(1.0 - saturate(abs(dot(v, WN))), 4.0);
float3 nw_ = dot(v, WN) < 0.0 ? -WN : WN; // cam iki yüzünden de bakana göre yansıtır
float3 rp_ = WP + nw_ * 26.0;
float rin_ = saturate(-max(max(abs(rp_.x) - 440.0, abs(rp_.y + 1000.0) - 420.0), rp_.z - 330.0) / 22.0) * saturate(Room.a * 4.0 - 3.0);
nw_ = normalize(nw_ + float3(sin(WP.z * 0.021 + WP.x * 0.013), sin(WP.z * 0.017 + WP.y * 0.011), sin(WP.x * 0.017 + WP.z * 0.009)) * (0.006 * (1.0 - rin_))); // pencere camının hafif dalgası
float ro_ = 0.05;
float3 f0_ = float3(0.04, 0.04, 0.04);
float3 bake_ = float3(1.0, 1.0, 1.0);
)") + FString(ReflectCode) + StreetCode + TEXT("float3 hd_ = ray_;") + HdriCode + TEXT(R"(
float veil_ = saturate(Opacity + f * 0.55 * rin_);              // camın kendi rengi
// Dışarıda cam, gökyüzünü ve karşı kaldırımı yansıtır. Dükkânın içi oyunda gerçekte olduğundan aydınlık; yansıma da o oranda güçlü tutulur ki
// karşıdan bakınca camın orada olduğu görülsün. Güneş camda parlar.
float gain_ = lerp(4.4, 1.5, saturate(brdf_.g * 3.0));
float3 above_ = lerp(lerp(Horizon.rgb, Zenith.rgb, pow(saturate(ray_.z), 0.52)), hdri_, hw_) * saturate(slick_ - hide_) * brdf_;
float3 spark_ = SunCol.rgb * (pow(saturate(dot(ray_, SunDr.xyz)), 700.0) * 5.0 * slick_ * (1.0 - 0.9 * SunDr.a));
Glow = min(refl_ * 0.55, 0.30) + (far_col_ + above_) * gain_ + spark_;  // lamba camda bembeyaz bir top gibi durmasın
Spec = SpecK * (1.0 - slick_);
Alpha = saturate(1.0 - (1.0 - veil_) * (1.0 - saturate(brdf_.g * lerp(1.0, gain_, slick_))));
return c * veil_;)"), CMOT_Float3, {{"Hdri", G.Object(TEXT("Hdri"), TEXT("T_Hdri"))}, {"HdriW", G.World(TEXT("HdriW"))}, {"HdriTint", G.World(TEXT("HdriTint"))}, {"Zenith", G.World(TEXT("Zenith"))}, {"Night", G.World(TEXT("Night"))}, {"Expo", G.World(TEXT("Expo"))}, {"Vol", G.World(TEXT("Vol"))}, {"SunDr", G.World(TEXT("SunDir"))}, {"SpecK", G.Scalar(TEXT("Specular"), 0.8f)}, {"Mirror", G.Object(TEXT("Mirror"), TEXT("T_StreetMirror"))}, {"BC", Bc}, {"VC", Vc}, {"Base", Base}, {"UseVc", UseVc}, {"WP", Wp}, {"Cam", G.Node<UMaterialExpressionCameraPositionWS>()}, {"WN", G.Node<UMaterialExpressionVertexNormalWS>()}, {"Opacity", G.Scalar(TEXT("Opacity"), 0.16f)}, {"Room", G.World(TEXT("Room"))}, {"Store", G.World(TEXT("Store"))}, {"Horizon", G.World(TEXT("Horizon"))}, {"SunCol", G.World(TEXT("SunColor"))}},
			{{"Alpha", CMOT_Float1}, {"Glow", CMOT_Float3}, {"Spec", CMOT_Float1}});
		G.To(E, TEXT("Glow"), MP_EmissiveColor);
		G.To(E, TEXT("return"), MP_BaseColor);
		G.To(E, TEXT("Alpha"), MP_Opacity);
		G.To(Rough, TEXT(""), MP_Roughness);
		G.To(E, TEXT("Spec"), MP_Specular);
	}
	Finish(M);
	return M;
}

// Karakterler: yumuşak dolgu ışığı ve kenar parlaması ile çizgi film gölgesi; yüzde ifade + göz bebeği
UMaterial* FKofteMaterials::Skin(const TCHAR* Name, bool bFace, bool bCloth)
{
	UMaterial* M = NewMaterial(Name, Made);
	FGraph G{M, Params};
	ULib::SetBaseMaterialUsage(M, MATUSAGE_SkeletalMesh, true);
	UMaterialExpression* Uv = G.Node<UMaterialExpressionTextureCoordinate>();
	UMaterialExpression* Wp = G.Node<UMaterialExpressionWorldPosition>();
	const FString Soft = FString(RoomCode) + TEXT(R"(
c *= Tone.rgb;
float amb_ = dot(Horizon.rgb, 0.3333);
float3 v = normalize(Cam - WP);
float rim = pow(1.0 - saturate(dot(v, WN)), 3.2);
Glow = c * (float3(1.0, 0.92, 0.86) * amb_ * 0.30 * (Fill + DarkFill * saturate(1.0 - 2.4 * dot(c, float3(0.2126, 0.7152, 0.0722)))) * lerp(sky_, 1.0, 0.25 * (1.0 - rin_)) + fill_ * 0.9 + 0.012) + (Horizon.rgb * 0.10 * sky_ + fill_ * 0.18 + SunC.rgb * 0.10 * saturate(dot(WN, SunD.xyz) + 0.35) * sky_) * rim;
Ao = sky_;
return c;)");
	UMaterialExpression* Pn = G.Node<UMaterialExpressionPixelNormalWS>();
	TArray<FIn> In = RoomInputs(G, VolSky, VolLamp, VolShop, Wp, Pn);
	In.Append({{"Cam", G.Node<UMaterialExpressionCameraPositionWS>()}, {"WN", Pn}, {"Tone", G.Vector(TEXT("Tone"), FLinearColor(0.84f, 0.80f, 0.78f))}, {"Horizon", G.World(TEXT("Horizon"))}, {"SunC", G.World(TEXT("SunColor"))}, {"SunD", G.World(TEXT("SunDir"))}, {"Fill", G.Scalar(TEXT("Fill"), 1.0f)}, {"DarkFill", G.Scalar(TEXT("DarkFill"), 0.0f)}});
	UMaterialExpression* E;
	if (bFace)
	{
		// Doku düzeni: V (yukarıdan) > 0.741 ağız; göz açıklığı NoIris dokusunun alfasında; bakış göz bebeğini kaydırır
		UMaterialExpression* Gaze = G.Vector(TEXT("Gaze"), FLinearColor(0, 0, 0, 0));
		auto* IrisUv = G.Hlsl(TEXT("Bakış"), TEXT("return Uv - float2(Gaze.x, -Gaze.y);"), CMOT_Float2, {{"Uv", Uv}, {"Gaze", Gaze}});
		In.Append({{"Eyes", G.Tex(TEXT("Eyes"), White, Uv), 5}, {"Mouth", G.Tex(TEXT("Mouth"), White, Uv), 5}, {"Iris", G.Tex(TEXT("Iris"), White, IrisUv), 5}, {"Uv", Uv}, {"IrisOn", G.Scalar(TEXT("IrisOn"), 0.0f)}});
		E = G.Hlsl(TEXT("Yüz"), TEXT(R"(
float3 shade = lerp(float3(1,1,1), float3(0.145, 0.037, 0.037), 0.276 * step(Uv.y, 0.4917));
float3 c = Uv.y > 0.741 ? Mouth.rgb : lerp(Eyes.rgb, Iris.rgb * shade, Iris.a * Eyes.a * IrisOn);)") + Soft, CMOT_Float3, In, {{"Glow", CMOT_Float3}, {"Ao", CMOT_Float1}});
	}
	else
	{
		auto* Bc = G.Tex(TEXT("BC"), White, Uv);
		In.Append({{"BC", Bc}, {"Base", G.Vector(TEXT("Base"), FLinearColor::White)}, {"Hue", G.Scalar(TEXT("Hue"), 0.0f)}});
		E = G.Hlsl(TEXT("Karakter"), TEXT(R"(
float3 c = BC.rgb * Base.rgb;
// Ten rengi dışındaki kumaşların tonu kayar (Hue: radyan); böylece aynı model sokakta ikiz gibi durmaz
float ten_ = saturate((c.r - c.g) * 14.0) * saturate((c.g - c.b) * 14.0) * step(0.30, c.r) * step(c.r - c.b, 0.62);
float cs_ = cos(Hue), sn_ = sin(Hue);
float3 k_ = float3(0.57735, 0.57735, 0.57735);
float3 h_ = c * cs_ + cross(k_, c) * sn_ + k_ * dot(k_, c) * (1.0 - cs_);
c = lerp(saturate(h_), c, ten_);
)") + Soft, CMOT_Float3, In, {{"Glow", CMOT_Float3}, {"Ao", CMOT_Float1}});
		G.To(G.Tex(TEXT("N"), FlatNormal, Uv), TEXT("RGB"), MP_Normal);
		auto* Orm = G.Tex(TEXT("ORM"), WhiteOrm, Uv);
		auto* R = G.Hlsl(TEXT("Pürüz"), TEXT("Metal = O.b * MetalK; return O.g * RoughK;"), CMOT_Float1, {{"O", Orm}, {"RoughK", G.Scalar(TEXT("Rough"), 1.0f)}, {"MetalK", G.Scalar(TEXT("Metal"), 1.0f)}}, {{"Metal", CMOT_Float1}});
		G.To(R, TEXT("return"), MP_Roughness);
		G.To(R, TEXT("Metal"), MP_Metallic);
	}
	G.To(E, TEXT("return"), MP_BaseColor);
	G.To(E, TEXT("Glow"), MP_EmissiveColor);
	G.To(E, TEXT("Ao"), MP_AmbientOcclusion);
	if (bFace) G.To(G.Scalar(TEXT("Rough"), 0.62f), TEXT(""), MP_Roughness);
	G.To(G.Scalar(TEXT("Spec"), bFace ? 0.35f : 0.42f), TEXT(""), MP_Specular);
	if (bCloth)
	{
		// Ana karakterin kıyafeti: etek (75-89 cm), ceketin ucu (88-103 cm) ve kol ağızları serbesttir. Savrulma AKofteCharacter::UpdateCloth'tan
		// gelir (bileşen uzayı, cm; W dalgalanma). Kumaş bedenden dışarı açılır, içeri doğru neredeyse hiç itilmez: bacağın içinden geçmez
		auto* Flow = G.Hlsl(TEXT("Kumaş"), TEXT(R"(
float skirt = saturate((89.0 - P.z) / 13.0);
float side = saturate((abs(P.x) - 21.0) / 8.0) * saturate((112.0 - P.z) / 10.0);
float hem = 0.35 * saturate((103.0 - P.z) / 10.0) * step(88.0, P.z) * (1.0 - saturate((abs(P.x) - 18.0) / 4.0));
float m = max(skirt * skirt * 0.6 + skirt * 0.4, max(side * 0.75, hem));
float2 r = normalize(P.xy + float2(0.001, 0.002));
float push = dot(Cloth.xy, r);
float open = push > 0.0 ? 1.0 : 0.10;
float wave = sin(T * 10.5 + atan2(r.y, r.x) * 4.0 + P.z * 0.30) * Cloth.w;
return float3(Cloth.xy * open + r * (max(wave, -0.25) + Cloth.w * 0.35), max(push, 0.0) * 0.30 + Cloth.z * 0.6) * m;)"),
			CMOT_Float3, {{"P", G.Node<UMaterialExpressionPreSkinnedPosition>()}, {"Cloth", G.Vector(TEXT("Cloth"), FLinearColor(0, 0, 0, 0)), 5}, {"T", G.Node<UMaterialExpressionTime>()}});
		auto* ToWorld = G.Node<UMaterialExpressionTransform>();
		ToWorld->TransformSourceType = TRANSFORMSOURCE_Local;
		ToWorld->TransformType = TRANSFORM_World;
		ToWorld->Input.Connect(0, Flow);
		G.To(ToWorld, TEXT(""), MP_WorldPositionOffset);
	}
	Finish(M);
	return M;
}

UMaterial* FKofteMaterials::Sky()
{
	UMaterial* M = NewMaterial(TEXT("M_Sky"), Made);
	FGraph G{M, Params};
	M->SetShadingModel(MSM_Unlit);
	M->TwoSided = true;
	M->bIsSky = true;
	UMaterialExpression* Wp = G.Node<UMaterialExpressionWorldPosition>();
	UMaterialExpression* Cam = G.Node<UMaterialExpressionCameraPositionWS>();
	UMaterialExpression* T = G.Node<UMaterialExpressionTime>();
	// Bulut dokusu gökyüzünü saran panorama: R yoğunluk, G ışık alan yüz, B kenar
	auto* Uv = G.Hlsl(TEXT("Panorama"), TEXT(R"(
float3 d = normalize(WP - Cam);
float a = asin(saturate(abs(d.z))) / 1.5708;
return float2(atan2(d.y, d.x) / 6.28318 + T * 0.00035 * (1.0 + Wind * 2.0), 1.0 - saturate(a * 1.35));)"), CMOT_Float2, {{"WP", Wp}, {"Cam", Cam}, {"T", T}, {"Wind", G.World(TEXT("Wind"))}});
	auto* Clouds = G.Tex(TEXT("Clouds"), TEXT("T_CloudPanorama"), Uv);
	auto* E = G.Hlsl(TEXT("Gökyüzü"), TEXT(R"(
float3 d = normalize(WP - Cam);
float up = saturate(d.z);
float3 sky = lerp(Horizon.rgb, Zenith.rgb, pow(up, 0.52));
sky = lerp(sky, Horizon.rgb * 1.04, exp(-up * 9.0) * 0.55);
float sd = dot(d, SunDir.xyz), moon = SunDir.w;
// güneş çevresinde sıcak ışıma
float3 glow_ = SunColor.rgb * (pow(saturate(sd), 6.0) * 0.16 + pow(saturate(sd), 48.0) * 0.35) * (1.0 - moon * 0.85);
// Hava saçılması (Kofte/Atmosphere.h): bakış yüksekliğine göre dört örnek arası, güneşle açıya göre Rayleigh ve Henyey-Greenstein fazı
float hx_ = sqrt(up);
float s0_ = saturate((hx_ - 0.110) / 0.263), s1_ = saturate((hx_ - 0.373) / 0.312), s2_ = saturate((hx_ - 0.685) / 0.315);
float3 ray_ = lerp(lerp(lerp(Air0.rgb, Air1.rgb, s0_), Air2.rgb, s1_), Air3.rgb, s2_) * (0.0596831 * (1.0 + sd * sd));
float3 mie_ = lerp(lerp(lerp(Haze0.rgb, Haze1.rgb, s0_), Haze2.rgb, s1_), Haze3.rgb, s2_) * (0.0336129 / pow(max(1.5776 - 1.52 * min(sd, 0.985), 0.01), 1.5));
sky = lerp(sky + glow_, ray_ + min(mie_, 1.6), Air0.a);
// yıldızlar
float3 g = d * 210.0;
float3 cell = floor(g);
float h = frac(sin(dot(cell, float3(12.9898, 78.233, 37.719))) * 43758.5453);
float star = step(0.9962, h) * smoothstep(0.5, 0.12, length(frac(g) - 0.5)) * (0.55 + 0.45 * sin(T * (1.0 + h * 4.0) + h * 90.0));
sky += star * Night * smoothstep(0.02, 0.25, up) * float3(0.85, 0.92, 1.0) * 0.9;
// güneş ve ay yuvarlağı
float disc = lerp(smoothstep(0.99962, 0.99978, sd) * 9.0, smoothstep(0.99930, 0.99942, sd) * 1.35, moon);
sky += SunColor.rgb * disc;
// bulutlar: kapalılık arttıkça eşik düşer
float cut = 1.0 - Cloud * 1.05;
float a = smoothstep(cut, cut + 0.30, C.r + 0.02);
float3 cloud = lerp(CloudShade.rgb, CloudLit.rgb, C.g);
cloud += SunColor.rgb * pow(saturate(sd), 10.0) * C.b * 0.5;
a *= smoothstep(-0.02, 0.05, d.z) * lerp(0.94, 1.0, Cloud);
sky = lerp(sky, cloud, a);
float grey = saturate(Cloud * 1.6 - 0.85);
sky = lerp(sky, lerp(CloudShade.rgb, CloudLit.rgb, 0.45 + 0.35 * up), grey * 0.75);
// Gökyüzü ışığının (yansıma küpü ve ortam ışığı) çekiminde çizim yerine gerçek HDRI görünür; ekranda gökyüzü çizim kalır
BRANCH
if (View.RenderingReflectionCaptureMask > 0.0)
{
	float3 hd_ = d;
	)") + FString(HdriCode) + TEXT(R"(
	sky = lerp(sky, hdri_, hw_);
}
return max(sky, 0.0);)"), CMOT_Float3,
		{{"Hdri", G.Object(TEXT("Hdri"), TEXT("T_Hdri"))}, {"HdriW", G.World(TEXT("HdriW"))}, {"HdriTint", G.World(TEXT("HdriTint"))}, {"SunDr", G.World(TEXT("SunDir"))}, {"WP", Wp}, {"Cam", Cam}, {"T", T}, {"C", Clouds}, {"Zenith", G.World(TEXT("Zenith"))}, {"Horizon", G.World(TEXT("Horizon"))}, {"SunDir", G.World(TEXT("SunDir")), 0}, {"SunColor", G.World(TEXT("SunColor"))},
			{"Air0", G.World(TEXT("Air0"))}, {"Air1", G.World(TEXT("Air1"))}, {"Air2", G.World(TEXT("Air2"))}, {"Air3", G.World(TEXT("Air3"))}, {"Haze0", G.World(TEXT("Haze0"))}, {"Haze1", G.World(TEXT("Haze1"))}, {"Haze2", G.World(TEXT("Haze2"))}, {"Haze3", G.World(TEXT("Haze3"))},
			{"CloudLit", G.World(TEXT("CloudLit"))}, {"CloudShade", G.World(TEXT("CloudShade"))}, {"Cloud", G.World(TEXT("Cloud"))}, {"Night", G.World(TEXT("Night"))}});
	G.To(E, TEXT("return"), MP_EmissiveColor);
	Finish(M);
	return M;
}

UMaterial* FKofteMaterials::Rain()
{
	UMaterial* M = NewMaterial(TEXT("M_Rain"), Made);
	FGraph G{M, Params};
	M->SetShadingModel(MSM_Unlit);
	M->BlendMode = BLEND_Translucent;
	M->TwoSided = true;
	ULib::SetBaseMaterialUsage(M, MATUSAGE_InstancedStaticMeshes, true);
	UMaterialExpression* Wp = G.Node<UMaterialExpressionWorldPosition>();
	UMaterialExpression* R = G.Node<UMaterialExpressionPerInstanceRandom>();
	auto* Fall = G.Hlsl(TEXT("Düşüş"), TEXT("float k = frac(T * (0.95 + R * 0.35) + R * 7.31); return float3(Wind * 60.0 * k, 0.0, 480.0 - 980.0 * k);"), CMOT_Float3,
		{{"T", G.Node<UMaterialExpressionTime>()}, {"R", R}, {"Wind", G.World(TEXT("Wind"))}});
	G.To(Fall, TEXT("return"), MP_WorldPositionOffset);
	// Dükkânın içine yağmaz (dükkân kutusu: x ±4.4 m, y -5.7..-14.4 m, 3.3 m altı)
	auto* A = G.Hlsl(TEXT("Damla"), TEXT(R"(
float inside = step(abs(WP.x), 445.0) * step(WP.y, -570.0) * step(-1445.0, WP.y) * step(WP.z, 335.0);
float fade = smoothstep(180.0, 560.0, length(WP - Cam)); // yakındaki çizgi ekranda sopa gibi kalın görünür
Alpha = saturate(Rain * 1.3) * 0.30 * fade * (1.0 - inside) * step(R, 0.25 + Rain * 0.9);
return lerp(Horizon.rgb, float3(1,1,1), 0.25) * 0.9;)"), CMOT_Float3,
		{{"WP", Wp}, {"Cam", G.Node<UMaterialExpressionCameraPositionWS>()}, {"R", R}, {"Rain", G.World(TEXT("Rain"))}, {"Horizon", G.World(TEXT("Horizon"))}}, {{"Alpha", CMOT_Float1}});
	G.To(A, TEXT("return"), MP_EmissiveColor);
	G.To(A, TEXT("Alpha"), MP_Opacity);
	Finish(M);
	return M;
}

// Temas gölgesi (World/KofteContact.cpp): kenarı yumuşak koyu elips; koyuluğu örnek verisinden gelir
UMaterial* FKofteMaterials::Contact()
{
	UMaterial* M = NewMaterial(TEXT("M_Contact"), Made);
	FGraph G{M, Params};
	M->SetShadingModel(MSM_Unlit);
	M->BlendMode = BLEND_Translucent;
	M->bUseTranslucencyVertexFog = false;
	ULib::SetBaseMaterialUsage(M, MATUSAGE_InstancedStaticMeshes, true);
	auto* K = G.Node<UMaterialExpressionPerInstanceCustomData>();
	K->DataIndex = 0;
	K->ConstDefaultValue = 0.0f;
	auto* E = G.Hlsl(TEXT("Leke"), TEXT(R"(
float s = saturate(1.0 - length(Uv * 2.0 - 1.0));
Alpha = s * s * (3.0 - 2.0 * s) * K;
return float3(0.020, 0.012, 0.014) * Expo;)"), CMOT_Float3, {{"Uv", G.Node<UMaterialExpressionTextureCoordinate>()}, {"K", K}, {"Expo", G.World(TEXT("Expo"))}}, {{"Alpha", CMOT_Float1}});
	G.To(E, TEXT("return"), MP_EmissiveColor);
	G.To(E, TEXT("Alpha"), MP_Opacity);
	Finish(M);
	return M;
}

// Parçacıkların hepsi tek malzeme: biçimi (buhar, taç yaprağı, su halkası, kırıntı) örneğin kendi verisi seçer, doku yoktur
UMaterial* FKofteMaterials::Mote()
{
	UMaterial* M = NewMaterial(TEXT("M_Parcacik"), Made);
	FGraph G{M, Params};
	M->SetShadingModel(MSM_Unlit);
	M->BlendMode = BLEND_Translucent;
	M->TwoSided = true;
	ULib::SetBaseMaterialUsage(M, MATUSAGE_InstancedStaticMeshes, true);
	auto Data = [&G](int32 I) { auto* K = G.Node<UMaterialExpressionPerInstanceCustomData>(); K->DataIndex = I; K->ConstDefaultValue = 0.0f; return K; };
	auto* E = G.Hlsl(TEXT("Parçacık"), TEXT(R"(
float2 p = Uv * 2.0 - 1.0;
float r = length(p);
float in_ = saturate(-max(max(abs(WP.x) - 440.0, abs(WP.y + 1000.0) - 420.0), WP.z - 330.0) / 22.0) * saturate(Room.a * 4.0 - 3.0);
float3 light = lerp(Horizon.rgb * 0.62 + Zenith.rgb * 0.38 + SunCol.rgb * 0.35 * (1.0 - SunDr.a), Room.rgb * 1.1, in_);
float3 c = 1.0;
float a = 0.0;
if (Kind < 0.5)       // buhar: ortası dolgun, kenarı dağılan küme
{
	float n = sin(p.x * 5.0 + Age * 4.0 + Tone * 9.0) * sin(p.y * 6.0 - Age * 3.0) * 0.25;
	a = saturate(1.0 - r + n * (1.0 - r));
	a = a * a * 0.22;
	c = lerp(float3(1.0, 0.98, 0.95), float3(0.98, 0.93, 0.82), Tone);
}
else if (Kind < 1.5)  // taç yaprağı: ucu çentikli damla
{
	float w = 0.62 * sqrt(saturate(1.0 - p.x * p.x)) * (0.75 + 0.25 * p.x);
	float notch = saturate((p.x - 0.78 + abs(p.y) * 1.6) * 6.0) * step(0.7, p.x);
	a = smoothstep(0.0, 0.10, w - abs(p.y)) * (1.0 - notch * step(abs(p.y), 0.14));
	c = Tone < 0.5 ? lerp(float3(0.96, 0.66, 0.76), float3(1.0, 0.86, 0.91), saturate(p.x * 0.5 + 0.5)) : lerp(float3(0.42, 0.13, 0.03), float3(0.72, 0.38, 0.06), Tone * 2.0 - 1.0);
}
else if (Kind < 2.5)  // su halkası: açılırken incelir
{
	float ring = exp(-pow((r - 0.80) * lerp(7.0, 16.0, Age), 2.0));
	a = ring * 0.55 * (1.0 - Age);
	c = float3(0.95, 0.98, 1.0) * 1.15;
}
else                  // kırıntı
{
	a = step(r, 0.72);
	c = Tone < 0.5 ? float3(0.18, 0.36, 0.06) : float3(0.62, 0.34, 0.16);
}
Alpha = saturate(a * Fade);
return c * light;)"), CMOT_Float3, {{"Uv", G.Node<UMaterialExpressionTextureCoordinate>()}, {"WP", G.Node<UMaterialExpressionWorldPosition>()}, {"Kind", Data(0)}, {"Fade", Data(1)}, {"Tone", Data(2)}, {"Age", Data(3)},
		{"Room", G.World(TEXT("Room"))}, {"Horizon", G.World(TEXT("Horizon"))}, {"Zenith", G.World(TEXT("Zenith"))}, {"SunCol", G.World(TEXT("SunColor"))}, {"SunDr", G.World(TEXT("SunDir"))}}, {{"Alpha", CMOT_Float1}});
	G.To(E, TEXT("return"), MP_EmissiveColor);
	G.To(E, TEXT("Alpha"), MP_Opacity);
	Finish(M);
	return M;
}

// Tabelaların üstüne oyunun yazdığı metin (World/KofteBoards.cpp): Slate'in çizdiği doku önceden çarpılmış saydamlıkla gelir,
// ışığı parçacıklarla aynı kuraldan alır. Doku parametresinin adını UWidgetComponent belirler.
UMaterial* FKofteMaterials::LiveText()
{
	UMaterial* M = NewMaterial(TEXT("M_CanliYazi"), Made);
	FGraph G{M, Params};
	M->SetShadingModel(MSM_Unlit);
	M->BlendMode = BLEND_AlphaComposite;
	M->bUseTranslucencyVertexFog = false;
	auto* E = G.Hlsl(TEXT("Yazı"), TEXT(R"(
float in_ = saturate(-max(max(abs(WP.x) - 440.0, abs(WP.y + 1000.0) - 420.0), WP.z - 330.0) / 22.0) * saturate(Room.a * 4.0 - 3.0);
float3 light = lerp(Horizon.rgb * 0.62 + Zenith.rgb * 0.38 + SunCol.rgb * 0.35 * (1.0 - SunDr.a), Room.rgb * 1.1, in_);
Alpha = T.a;
float led = step(T.b, T.r * 0.05) * step(0.02, T.r); // mavisi olmayan kehribar yazı: istasyonun ışıklı göstergesi, gece de parlar
return T.rgb * lerp(light, max(light, 1.7), led);)"), CMOT_Float3, {{"T", G.Tex(TEXT("SlateUI"), TEXT("T_SignsShop_BC")), 5}, {"WP", G.Node<UMaterialExpressionWorldPosition>()}, {"Room", G.World(TEXT("Room"))}, {"Horizon", G.World(TEXT("Horizon"))}, {"Zenith", G.World(TEXT("Zenith"))}, {"SunCol", G.World(TEXT("SunColor"))}, {"SunDr", G.World(TEXT("SunDir"))}}, {{"Alpha", CMOT_Float1}});
	G.To(E, TEXT("return"), MP_EmissiveColor);
	G.To(E, TEXT("Alpha"), MP_Opacity);
	Finish(M);
	return M;
}

// Döşenen doku takımlarını üç doku dizisinde toplar (renk, normal, ORM). 0. dilim dokusuz malzemeler içindir.
void FKofteMaterials::BuildArrays(const FString& RawDir)
{
	constexpr int32 Size = 1024;
	auto Make = [&](const TCHAR* Name, const TCHAR* Suffix, FColor Empty, TextureCompressionSettings Compression, bool bSRGB)
	{
		UTexture2DArray* A = NewObject<UTexture2DArray>(KofteImport::NewPackage(TEXT("Textures"), Name), Name, RF_Public | RF_Standalone);
		TArray64<uint8> Data;
		Data.SetNumUninitialized(static_cast<int64>(Size) * Size * 4 * (Sets.Num() + 1));
		FColor* Out = reinterpret_cast<FColor*>(Data.GetData());
		for (int32 I = 0; I < Size * Size; ++I) Out[I] = Empty;
		for (int32 K = 0; K < Sets.Num(); ++K)
		{
			FColor* Slice = Out + static_cast<int64>(Size) * Size * (K + 1);
			const FString File = RawDir / TEXT("Textures/T_") + Sets[K] + Suffix;
			FImage Src, Fit;
			if (!FImageUtils::LoadImage(*(File + TEXT(".jpg")), Src) && !FImageUtils::LoadImage(*(File + TEXT(".png")), Src))
			{
				UE_LOG(LogTemp, Warning, TEXT("KofteImport: dizi dokusu yok: %s"), *File);
				for (int32 I = 0; I < Size * Size; ++I) Slice[I] = Empty;
				continue;
			}
			const EGammaSpace Space = bSRGB ? EGammaSpace::sRGB : EGammaSpace::Linear;
			Src.GammaSpace = Space;
			FImageCore::ResizeImageAllocDest(Src, Fit, Size, Size, ERawImageFormat::BGRA8, Space);
			FMemory::Memcpy(Slice, Fit.RawData.GetData(), static_cast<int64>(Size) * Size * 4);
		}
		A->PreEditChange(nullptr);
		A->Source.Init(Size, Size, Sets.Num() + 1, 1, TSF_BGRA8, Data.GetData());
		A->SRGB = bSRGB;
		A->CompressionSettings = Compression;
		A->LODGroup = Compression == TC_Normalmap ? TEXTUREGROUP_WorldNormalMap : Compression == TC_Masks ? TEXTUREGROUP_WorldSpecular : TEXTUREGROUP_World;
		A->MipGenSettings = TMGS_FromTextureGroup;
		A->AddressX = A->AddressY = TA_Wrap;
		A->bFlipGreenChannel = Compression == TC_Normalmap; // kaynak dokular OpenGL yönünde
		A->PostEditChange();
		Made.Add(A);
		return A;
	};
	ArrayBc = Make(TEXT("TA_Yuzey_BC"), TEXT("_BC"), FColor(255, 255, 255, 255), TC_Default, true);
	ArrayN = Make(TEXT("TA_Yuzey_N"), TEXT("_N"), FColor(128, 128, 255, 255), TC_Normalmap, false);
	ArrayOrm = Make(TEXT("TA_Yuzey_ORM"), TEXT("_ORM"), FColor(255, 255, 255, 255), TC_Masks, false);
}

UMaterialInterface* FKofteMaterials::Find(const FString& Name) const
{
	if (UMaterialInterface* const* Hit = Instances.Find(Name)) return *Hit;
	// Kısmi aktarım: malzemeler yeniden kurulmadıysa diskteki kullanılır
	return Masters.Num() ? nullptr : LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Kofte/Materials/%s.%s"), *Name, *Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
}

static UMaterialInstanceConstant* NewInstance(const FString& Name, UMaterialInterface* Parent, TArray<UObject*>& Made)
{
	UMaterialInstanceConstant* I = NewObject<UMaterialInstanceConstant>(KofteImport::NewPackage(TEXT("Materials"), Name), *Name, RF_Public | RF_Standalone);
	ULib::SetMaterialInstanceParent(I, Parent);
	Made.Add(I);
	return I;
}

UMaterialInterface* FKofteMaterials::Character(const FString& Slot)
{
	if (UMaterialInterface* Hit = Find(Slot)) return Hit;
	FString Short = Slot; // M_Cust_OfficeMan_Body -> Cust_OfficeMan_Body
	Short.RemoveFromStart(TEXT("M_"));
	const bool bFace = Short.EndsWith(TEXT("_Face"));
	UMaterialInstanceConstant* I = NewInstance(Slot, bFace ? Masters[TEXT("Face")] : Short == TEXT("Player_Outfit") ? Masters[TEXT("Cloth")] : Masters[TEXT("Skin")], Made);
	const bool bHero = Short.StartsWith(TEXT("Player_")), bHair = Short.Contains(TEXT("Hair"));
	if (bHair) ULib::SetMaterialInstanceScalarParameterValue(I, "Spec", 0.06f); // gökyüzü tepede gri leke gibi yansımasın; saçın parıltısı dokuda çizili
	if (bHair) ULib::SetMaterialInstanceScalarParameterValue(I, "DarkFill", 2.2f); // gölgede koyu saç simsiyah kalmasın; açık saç etkilenmez
	else if (bHero) ULib::SetMaterialInstanceScalarParameterValue(I, "Fill", 1.5f);
	if (bHero) ULib::SetMaterialInstanceVectorParameterValue(I, "Tone", FLinearColor(0.93f, 0.90f, 0.89f)); // ana karakterin renkleri tasarımından ölçüldü
	auto Set = [I](const TCHAR* Param, const FString& Tex) { if (UTexture2D* T = KofteImport::Texture(Tex)) { ULib::SetMaterialInstanceTextureParameterValue(I, Param, T); return true; } return false; };
	if (bFace)
	{
		const FString Who = Short.LeftChop(5);
		if (Set(TEXT("Eyes"), FString::Printf(TEXT("T_%s_Face_NoIris_BC"), *Who))) ULib::SetMaterialInstanceScalarParameterValue(I, "IrisOn", 1.0f);
		Set(TEXT("Mouth"), FString::Printf(TEXT("T_%s_Face_BC"), *Who));
		Set(TEXT("Iris"), FString::Printf(TEXT("T_%s_Iris_BC"), *Who));
	}
	else
	{
		if (Slot == TEXT("M_Cat_Fur")) Short = TEXT("Cat_Orange");
		if (!Set(TEXT("BC"), FString::Printf(TEXT("T_%s_BC"), *Short))) UE_LOG(LogTemp, Warning, TEXT("KofteImport: %s için renk dokusu yok"), *Slot);
		Set(TEXT("N"), FString::Printf(TEXT("T_%s_N"), *Short));
		const bool bOrm = Set(TEXT("ORM"), FString::Printf(TEXT("T_%s_ORM"), *Short));
		if (!bOrm) { ULib::SetMaterialInstanceScalarParameterValue(I, "Metal", 0.0f); ULib::SetMaterialInstanceScalarParameterValue(I, "Rough", Slot.Contains(TEXT("Hair")) ? 0.42f : 0.85f); }
	}
	ULib::UpdateMaterialInstance(I);
	Instances.Add(Slot, I);
	return I;
}

// Dilimleri alt alta duran PNG -> 3B doku (sıkıştırılmaz: telefonlarda 3B ASTC yok). Boyutlar Tools/Isik/isik_hacmi.py ile aynı.
UVolumeTexture* FKofteMaterials::Volume(const FString& RawDir, const TCHAR* Name, bool bSRGB, bool bRebuild)
{
	if (UVolumeTexture* Old = bRebuild ? nullptr : LoadObject<UVolumeTexture>(nullptr, *FString::Printf(TEXT("/Game/Kofte/Textures/%s.%s"), Name, Name), nullptr, LOAD_NoWarn | LOAD_Quiet)) return Old;
	const bool bShop = FCString::Strcmp(Name, TEXT("V_Dukkan")) == 0;
	const int32 X = bShop ? 92 : 368, Y = bShop ? 88 : 482, Z = bShop ? 34 : 20;
	FImage I;
	if (!FImageUtils::LoadImage(*(RawDir / TEXT("Textures") / Name + TEXT(".png")), I) || I.SizeX != X || I.SizeY != Y * Z)
	{
		UE_LOG(LogTemp, Error, TEXT("KofteImport: ışık hacmi okunamadı: %s"), Name);
		return nullptr;
	}
	const EGammaSpace Space = bSRGB ? EGammaSpace::sRGB : EGammaSpace::Linear;
	I.GammaSpace = Space; // bayt değerleri olduğu gibi kalsın
	I.ChangeFormat(ERawImageFormat::BGRA8, Space);
	UVolumeTexture* V = NewObject<UVolumeTexture>(KofteImport::NewPackage(TEXT("Textures"), Name), Name, RF_Public | RF_Standalone);
	V->PreEditChange(nullptr);
	V->Source.Init(X, Y, Z, 1, TSF_BGRA8, I.RawData.GetData());
	V->SRGB = bSRGB;
	V->CompressionSettings = TC_Default;
	V->CompressionNone = true;
	V->MipGenSettings = TMGS_NoMipmaps;
	V->NeverStream = true;
	V->AddressMode = TA_Clamp;
	V->PostEditChange();
	Made.Add(V);
	return V;
}

bool FKofteMaterials::Load(const FString& RawDir)
{
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *(RawDir / TEXT("materials.json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root)) return false;
	// Birleştirilebilecek opak malzemeler: 2048'lik tabela atlasları ayrı kalır
	for (const auto& Pair : Root->GetObjectField(TEXT("materials"))->Values)
	{
		const TSharedPtr<FJsonObject> O = Pair.Value->AsObject();
		FString Tex;
		O->TryGetStringField(TEXT("tex"), Tex);
		if (O->GetStringField(TEXT("ue_parent")) != TEXT("M_Master_Opaque") || Tex.StartsWith(TEXT("Signs"))) continue;
		const TArray<TSharedPtr<FJsonValue>>& B = O->GetArrayField(TEXT("base"));
		FKofteSurface F;
		F.Base = FLinearColor(static_cast<float>(B[0]->AsNumber()), static_cast<float>(B[1]->AsNumber()), static_cast<float>(B[2]->AsNumber()));
		F.Slice = Tex.IsEmpty() ? 0 : Sets.AddUnique(Tex) + 1;
		F.Rough = static_cast<float>(O->GetNumberField(TEXT("rough")));
		F.Metal = static_cast<float>(O->GetNumberField(TEXT("metal")));
		F.Normal = static_cast<float>(O->GetNumberField(TEXT("normal")));
		F.Wet = static_cast<float>(O->GetNumberField(TEXT("wet")));
		double Coat = 0.0;
		O->TryGetNumberField(TEXT("coat"), Coat);
		F.Coat = static_cast<float>(Coat);
		F.Id = Surfaces.Num();
		F.bVertexColor = O->GetBoolField(TEXT("vcol"));
		F.bTwoSided = O->GetBoolField(TEXT("two_sided"));
		Surfaces.Add(FString(Pair.Key), F);
	}
	return true;
}

void FKofteMaterials::BuildAll(const FString& RawDir, bool bArrays, bool bVolumes)
{
	// Oyunun her kare yazdığı ortak değerler (World/KofteSky.cpp)
	Params = NewObject<UMaterialParameterCollection>(KofteImport::NewPackage(TEXT("Materials"), TEXT("MPC_Kofte")), TEXT("MPC_Kofte"), RF_Public | RF_Standalone);
	auto S = [this](const TCHAR* N, float V) { FCollectionScalarParameter P; P.ParameterName = N; P.DefaultValue = V; Params->ScalarParameters.Add(P); };
	auto V = [this](const TCHAR* N, const FLinearColor& C) { FCollectionVectorParameter P; P.ParameterName = N; P.DefaultValue = C; Params->VectorParameters.Add(P); };
	S(TEXT("Night"), 0); S(TEXT("Wetness"), 0); S(TEXT("Puddle"), 0); S(TEXT("Rain"), 0); S(TEXT("Wind"), 0.25f); S(TEXT("Cloud"), 0.35f); S(TEXT("Expo"), 1.0f); S(TEXT("Vol"), 1.0f); S(TEXT("LampOn"), 0.0f); S(TEXT("Micro"), 1.0f); S(TEXT("NormalOn"), 1.0f); S(TEXT("GlowOn"), 1.0f); S(TEXT("ReflOn"), 1.0f);
	V(TEXT("Zenith"), FLinearColor(0.075f, 0.235f, 0.62f)); V(TEXT("Horizon"), FLinearColor(0.47f, 0.70f, 0.93f)); V(TEXT("SunDir"), FLinearColor(0.4f, 0.5f, 0.77f, 0)); V(TEXT("SunColor"), FLinearColor(1, 0.95f, 0.85f));
	for (int32 I = 0; I < 4; ++I) { V(*FString::Printf(TEXT("Air%d"), I), FLinearColor(0, 0, 0, 0)); V(*FString::Printf(TEXT("Haze%d"), I), FLinearColor(0, 0, 0, 1)); } // hava saçılması, dört bakış yüksekliği
	V(TEXT("Room"), FLinearColor(0.5f, 0.42f, 0.34f, 1.0f));
	V(TEXT("Store"), FLinearColor(0.6f, 0.58f, 0.54f, 1.0f));
	V(TEXT("HdriW"), FLinearColor(0, 0, 0, 1)); V(TEXT("HdriTint"), FLinearColor(0.55f, 0.58f, 0.62f, 0)); // gece, alacakaranlık, akşam, gündüz; renk tonu + kapalı hava
	V(TEXT("CloudLit"), FLinearColor::White); V(TEXT("CloudShade"), FLinearColor(0.5f, 0.6f, 0.78f));
	Params->PostEditChange();
	Made.Add(Params);

	auto Old = [](const TCHAR* N) { return LoadObject<UTexture2DArray>(nullptr, *FString::Printf(TEXT("/Game/Kofte/Textures/%s.%s"), N, N), nullptr, LOAD_NoWarn | LOAD_Quiet); };
	if (!bArrays) { ArrayBc = Old(TEXT("TA_Yuzey_BC")); ArrayN = Old(TEXT("TA_Yuzey_N")); ArrayOrm = Old(TEXT("TA_Yuzey_ORM")); }
	if (!ArrayBc || !ArrayN || !ArrayOrm) BuildArrays(RawDir);
	VolSky = Volume(RawDir, TEXT("V_Sky"), false, bVolumes);
	VolLamp = Volume(RawDir, TEXT("V_Lamp"), true, bVolumes);
	VolShop = Volume(RawDir, TEXT("V_Dukkan"), true, bVolumes);

	Masters.Add(TEXT("M_Master_Opaque"), Surface(TEXT("M_Master_Opaque"), 0));
	Masters.Add(TEXT("M_Master_Merged"), Surface(TEXT("M_Master_Merged"), 4));
	Masters.Add(TEXT("M_Master_Masked"), Surface(TEXT("M_Master_Masked"), 1));
	Masters.Add(TEXT("M_Master_Emissive"), Surface(TEXT("M_Master_Emissive"), 2));
	Masters.Add(TEXT("M_Master_Glass"), Surface(TEXT("M_Master_Glass"), 3));
	Masters.Add(TEXT("Skin"), Skin(TEXT("M_Master_Character"), false));
	Masters.Add(TEXT("Face"), Skin(TEXT("M_Master_Face"), true));
	Masters.Add(TEXT("Cloth"), Skin(TEXT("M_Master_Cloth"), false, true));
	UMaterial* SkyMaster = Sky();
	UMaterial* RainMaster = Rain();
	UMaterialInstanceConstant* SkyI = NewInstance(TEXT("M_Sky"), SkyMaster, Made);
	if (UTexture2D* C = KofteImport::Texture(TEXT("T_CloudPanorama"))) ULib::SetMaterialInstanceTextureParameterValue(SkyI, "Clouds", C);
	Instances.Add(TEXT("M_Sky"), SkyI);
	Instances.Add(TEXT("M_Rain"), NewInstance(TEXT("M_Rain"), RainMaster, Made));
	Instances.Add(TEXT("M_Parcacik"), NewInstance(TEXT("M_Parcacik"), Mote(), Made));
	Instances.Add(TEXT("M_CanliYazi"), NewInstance(TEXT("M_CanliYazi"), LiveText(), Made));
	Instances.Add(TEXT("M_Contact"), NewInstance(TEXT("M_Contact"), Contact(), Made));
	for (const bool bTwo : {false, true})
	{
		UMaterialInstanceConstant* I = NewInstance(KofteImport::Merged(bTwo), Masters[TEXT("M_Master_Merged")], Made);
		I->BasePropertyOverrides.bOverride_TwoSided = bTwo;
		I->BasePropertyOverrides.TwoSided = bTwo;
		ULib::UpdateMaterialInstance(I);
		Instances.Add(KofteImport::Merged(bTwo), I);
	}

	for (const auto& Pair : Root->GetObjectField(TEXT("materials"))->Values)
	{
		const FString Name = FString(Pair.Key);
		const TSharedPtr<FJsonObject> O = Pair.Value->AsObject();
		UMaterial* const* Parent = Masters.Find(O->GetStringField(TEXT("ue_parent")));
		if (!Parent) { UE_LOG(LogTemp, Error, TEXT("KofteImport: %s bilinmeyen ana malzeme"), *Name); continue; }
		UMaterialInstanceConstant* I = NewInstance(Name, *Parent, Made);
		const TArray<TSharedPtr<FJsonValue>>& B = O->GetArrayField(TEXT("base"));
		ULib::SetMaterialInstanceVectorParameterValue(I, "Base", FLinearColor(static_cast<float>(B[0]->AsNumber()), static_cast<float>(B[1]->AsNumber()), static_cast<float>(B[2]->AsNumber())));
		auto Num = [&](const TCHAR* Key, const TCHAR* Param) { ULib::SetMaterialInstanceScalarParameterValue(I, Param, static_cast<float>(O->GetNumberField(Key))); };
		Num(TEXT("rough"), TEXT("Rough"));
		ULib::SetMaterialInstanceScalarParameterValue(I, "VertexColor", O->GetBoolField(TEXT("vcol")) ? 1.0f : 0.0f);
		FString Tex;
		const bool bTex = O->TryGetStringField(TEXT("tex"), Tex) && !Tex.IsEmpty();
		auto Set = [&](const TCHAR* Param, const TCHAR* Suffix) { if (UTexture2D* T = KofteImport::Texture(TEXT("T_") + Tex + Suffix)) ULib::SetMaterialInstanceTextureParameterValue(I, Param, T); else UE_LOG(LogTemp, Warning, TEXT("KofteImport: %s dokusu yok: T_%s%s"), *Name, *Tex, Suffix); };
		if (bTex) Set(TEXT("BC"), TEXT("_BC"));
		if (*Parent == Masters[TEXT("M_Master_Opaque")])
		{
			Num(TEXT("metal"), TEXT("Metal"));
			Num(TEXT("normal"), TEXT("NormalStrength"));
			Num(TEXT("wet"), TEXT("Wet"));
			if (O->HasField(TEXT("coat"))) Num(TEXT("coat"), TEXT("Coat"));
			if (bTex) { Set(TEXT("N"), TEXT("_N")); Set(TEXT("ORM"), TEXT("_ORM")); }
		}
		else if (*Parent == Masters[TEXT("M_Master_Emissive")])
		{
			Num(TEXT("emissive"), TEXT("Emissive"));
			const bool bWindow = Name == TEXT("M_WindowGlow");
			ULib::SetMaterialInstanceScalarParameterValue(I, "Windows", bWindow ? 1.0f : 0.0f);
			ULib::SetMaterialInstanceScalarParameterValue(I, "Lit", bWindow ? 0.0f : Name == TEXT("M_Emissive") ? 0.35f : Name == TEXT("M_PaperGlow") ? 0.05f : 0.22f);
			if (bWindow) ULib::SetMaterialInstanceScalarParameterValue(I, "Rough", 0.08f);
		}
		else if (*Parent == Masters[TEXT("M_Master_Glass")])
		{
			ULib::SetMaterialInstanceScalarParameterValue(I, "Opacity", Name == TEXT("M_Water") ? 0.85f : Name == TEXT("M_Tea") ? 0.82f : Name == TEXT("M_GlassTint") ? 0.55f : 0.13f);
		}
		if (O->GetBoolField(TEXT("two_sided")) && !(*Parent)->IsTwoSided())
		{
			I->BasePropertyOverrides.bOverride_TwoSided = true;
			I->BasePropertyOverrides.TwoSided = true;
		}
		ULib::UpdateMaterialInstance(I);
		Instances.Add(Name, I);
	}
}
