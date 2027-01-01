#include "KofteImportCommandlet.h"
#include "KofteMaterials.h"
#include "Core/KofteGameMode.h"
#include "Core/KofteRoots.h"
#include "Internationalization/Regex.h"
#include "People/KofteCrowd.h"
#include "PhysicsEngine/BodySetup.h"
#include "Player/KofteCharacter.h"
#include "Player/KofteController.h"
#include "Kofte/Districts.h"
#include "World/KofteBatch.h"
#include "World/KofteShop.h"
#include "World/KofteSky.h"
#include "World/KofteStreet.h"
#include "Algo/BinarySearch.h"
#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"
#include "Async/ParallelFor.h"
#include "AssetCompilingManager.h"
#include "AssetImportTask.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Dom/JsonObject.h"
#include "Engine/Blueprint.h"
#include "Engine/BlueprintGeneratedClass.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Factories/FbxAnimSequenceImportData.h"
#include "Factories/FbxFactory.h"
#include "Factories/FbxImportUI.h"
#include "Factories/FbxSkeletalMeshImportData.h"
#include "Factories/FbxStaticMeshImportData.h"
#include "Factories/SoundFactory.h"
#include "Factories/TextureFactory.h"
#include "Factories/WorldFactory.h"
#include "GameFramework/WorldSettings.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "IMeshReductionInterfaces.h"
#include "IMeshReductionManagerModule.h"
#include "Kismet2/KismetEditorUtilities.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "OverlappingCorners.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Sound/SoundWave.h"
#include "StaticMeshAttributes.h"
#include "StaticMeshOperations.h"
#include "UObject/SavePackage.h"

DEFINE_LOG_CATEGORY_STATIC(LogKofteImport, Display, All);

UPackage* KofteImport::NewPackage(const TCHAR* Folder, const FString& Name)
{
	UPackage* P = CreatePackage(*FString::Printf(TEXT("/Game/Kofte/%s/%s"), Folder, *Name));
	P->FullyLoad();
	return P;
}

UTexture2D* KofteImport::Texture(const FString& Name) { return LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/Kofte/Textures/%s.%s"), *Name, *Name), nullptr, LOAD_NoWarn | LOAD_Quiet); }

namespace
{
int32 Errors = 0, Saved = 0;
// -Yalniz=malzeme,dizi,hacim,model,T_Ad,SM_Ad,karakter,ses,harita: yalnızca sayılanlar yenilenir (geliştirirken dakikalar kazandırır)
TSet<FString> Only;
bool Want(const TCHAR* Group, const FString& Name = FString()) { return Only.Num() == 0 || Only.Contains(Group) || (!Name.IsEmpty() && Only.Contains(Name)); }
// Kısmi aktarımda da yeni eklenen dosya atlanmaz: hiç aktarılmamış doku ya da model her zaman alınır
bool Fresh(const TCHAR* Folder, const FString& Name) { return !FPackageName::DoesPackageExist(FString::Printf(TEXT("/Game/Kofte/%s/%s"), Folder, *Name)); }

void Fail(const FString& Text) { ++Errors; UE_LOG(LogKofteImport, Error, TEXT("%s"), *Text); }

void Save(UObject* Asset, bool bMap = false)
{
	if (!Asset) return;
	UPackage* P = Asset->GetOutermost();
	P->MarkPackageDirty();
	FAssetRegistryModule::AssetCreated(Asset);
	const FString File = FPackageName::LongPackageNameToFilename(P->GetName(), bMap ? FPackageName::GetMapPackageExtension() : FPackageName::GetAssetPackageExtension());
	FSavePackageArgs Args;
	Args.TopLevelFlags = RF_Public | RF_Standalone;
	Args.SaveFlags = SAVE_NoError;
	if (UPackage::SavePackage(P, Asset, *File, Args)) ++Saved;
	else Fail(FString::Printf(TEXT("Kaydedilemedi: %s"), *File));
}

template <class T> T* Import(UFactory* Factory, const TCHAR* Folder, const FString& Name, const FString& File, UObject* Options = nullptr)
{
	UAssetImportTask* Task = NewObject<UAssetImportTask>();
	Task->bAutomated = true;
	Task->bReplaceExisting = true;
	Task->bSave = false;
	Task->Filename = File;
	Task->Options = Options;
	Factory->SetAssetImportTask(Task);
	bool bCanceled = false;
	UObject* O = Factory->ImportObject(T::StaticClass(), KofteImport::NewPackage(Folder, Name), *Name, RF_Public | RF_Standalone, File, TEXT(""), bCanceled);
	Factory->SetAssetImportTask(nullptr);
	T* Result = Cast<T>(O);
	if (!Result) Fail(FString::Printf(TEXT("İçe aktarılamadı: %s"), *File));
	return Result;
}

TArray<FString> Files(const FString& Dir, const TCHAR* Pattern)
{
	TArray<FString> Out;
	IFileManager::Get().FindFilesRecursive(Out, *Dir, Pattern, true, false);
	Out.Sort();
	return Out;
}

TSharedPtr<FJsonObject> Json(const FString& File)
{
	FString Text;
	TSharedPtr<FJsonObject> O;
	if (FFileHelper::LoadFileToString(Text, *File)) FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), O);
	return O;
}

// ------------------------------------------------------------------ dokular
void Textures(const FString& Raw)
{
	TArray<FString> List;
	for (const TCHAR* Dir : {TEXT("Textures"), TEXT("Characters/Textures")}) for (const TCHAR* Ext : {TEXT("*.jpg"), TEXT("*.png"), TEXT("*.exr")}) List.Append(Files(Raw / Dir, Ext));
	for (const FString& File : List)
	{
		const FString Name = FPaths::GetBaseFilename(File);
		if (!Name.StartsWith(TEXT("T_")) || !(Want(TEXT("doku"), Name) || Fresh(TEXT("Textures"), Name))) continue;
		UTextureFactory* F = NewObject<UTextureFactory>();
		F->SuppressImportOverwriteDialog();
		UTexture2D* T = Import<UTexture2D>(F, TEXT("Textures"), Name, File);
		if (!T) continue;
		T->PreEditChange(nullptr);
		if (Name.EndsWith(TEXT("_N"))) { T->SRGB = false; T->CompressionSettings = TC_Normalmap; T->LODGroup = TEXTUREGROUP_WorldNormalMap; T->bFlipGreenChannel = true; } // dokular OpenGL yönünde (Y+)
		else if (Name.EndsWith(TEXT("_ORM"))) { T->SRGB = false; T->CompressionSettings = TC_Masks; T->LODGroup = TEXTUREGROUP_WorldSpecular; }
		else if (Name == TEXT("T_Hdri")) { T->SRGB = false; T->CompressionSettings = TC_HDR; T->LODGroup = TEXTUREGROUP_Skybox; T->MipGenSettings = TMGS_NoMipmaps; T->NeverStream = true; T->AddressY = TA_Clamp; } // ışıma: 0..60, 16 bit
		else if (Name == TEXT("T_CloudPanorama")) { T->SRGB = false; T->CompressionSettings = TC_Default; T->LODGroup = TEXTUREGROUP_Skybox; T->AddressY = TA_Clamp; }
		else { T->SRGB = true; T->CompressionSettings = TC_Default; T->LODGroup = File.Contains(TEXT("Characters")) ? TEXTUREGROUP_Character : TEXTUREGROUP_World; }
		if (Name.Contains(TEXT("_Face_")) || Name.Contains(TEXT("_Iris_"))) T->AddressX = T->AddressY = TA_Clamp;
		if (Name.StartsWith(TEXT("T_Leaves")) && Name.EndsWith(TEXT("_BC"))) { T->bDoScaleMipsForAlphaCoverage = true; T->AlphaCoverageThresholds = FVector4(0.0, 0.0, 0.0, 0.4); } // küçülen dokuda delikler büyüyüp yaprağı yok etmesin; eşik malzemenin kesme değeri
		T->PostEditChange();
		Save(T);
	}
	UE_LOG(LogKofteImport, Display, TEXT("Dokular: %d dosya"), List.Num());
}

// ------------------------------------------------------------------ FBX
UFbxFactory* Fbx(EFBXImportType Type, USkeleton* Skeleton)
{
	UFbxFactory* F = NewObject<UFbxFactory>();
	F->SetDetectImportTypeOnImport(false);
	UFbxImportUI* U = F->ImportUI;
	U->MeshTypeToImport = Type;
	U->OriginalImportType = Type;
	U->bAutomatedImportShouldDetectType = false;
	U->bImportMaterials = false;
	U->bImportTextures = false;
	U->bCreatePhysicsAsset = false;
	U->bImportAsSkeletal = Type != FBXIT_StaticMesh;
	U->bImportMesh = Type != FBXIT_Animation;
	U->bImportAnimations = Type == FBXIT_Animation;
	U->Skeleton = Skeleton;
	return F;
}

void AssignMaterials(UStaticMesh* Mesh, FKofteMaterials& Mats)
{
	for (int32 I = 0; I < Mesh->GetStaticMaterials().Num(); ++I)
	{
		const FString Slot = Mesh->GetStaticMaterials()[I].ImportedMaterialSlotName.ToString();
		if (UMaterialInterface* M = Mats.Find(Slot)) Mesh->SetMaterial(I, M);
		else Fail(FString::Printf(TEXT("%s: malzeme yok (%s)"), *Mesh->GetName(), *Slot));
	}
}

// Aynı adlı malzeme tek bölümde toplanır
void SameSlots(const FMeshDescription& From, FMeshDescription& To, PolygonGroupMap& Map)
{
	const TPolygonGroupAttributesConstRef<FName> A = FStaticMeshConstAttributes(From).GetPolygonGroupMaterialSlotNames();
	const TPolygonGroupAttributesRef<FName> B = FStaticMeshAttributes(To).GetPolygonGroupMaterialSlotNames();
	for (const FPolygonGroupID G : From.PolygonGroups().GetElementIDs())
	{
		FPolygonGroupID Hit(INDEX_NONE);
		for (const FPolygonGroupID H : To.PolygonGroups().GetElementIDs()) if (B[H] == A[G]) { Hit = H; break; }
		if (Hit == INDEX_NONE) { Hit = To.CreatePolygonGroup(); B[Hit] = A[G]; }
		Map.Add(G, Hit);
	}
}

bool IsLeaf(const FName& Slot) { return Slot.ToString().StartsWith(TEXT("M_Leaves")); }

// Yaprak kartı bölümlerini (bLeaf) ya da geri kalanını siler
void KeepOnly(FMeshDescription& D, bool bLeaf)
{
	const TArray<FPolygonGroupID> Groups = [&D] { TArray<FPolygonGroupID> G; for (const FPolygonGroupID I : D.PolygonGroups().GetElementIDs()) G.Add(I); return G; }();
	for (const FPolygonGroupID G : Groups)
	{
		if (IsLeaf(FStaticMeshAttributes(D).GetPolygonGroupMaterialSlotNames()[G]) == bLeaf) continue;
		const TArray<FPolygonID> Polygons(D.GetPolygonGroupPolygonIDs(G));
		if (Polygons.Num()) D.DeletePolygons(Polygons); // boşalan grubu da siler
		else D.DeletePolygonGroup(G);
	}
	FElementIDRemappings Remap;
	D.Compact(Remap);
}

// Ağaç taçları: genel sadeleştirici kartları siliyor, uzaktan yapraklar kayboluyordu. Burada kartların Share kadarı kalır,
// kalanlar kendi ortasından büyütülür: taç aynı doluluğu korur. Seçim iç içedir (uzak basamağın kartları yakındakinin alt kümesi), geçişte taç zıplamaz.
void ThinLeaves(FMeshDescription& D, float Share)
{
	TArray<int32> Root;
	Root.SetNum(D.Vertices().GetArraySize());
	for (int32 I = 0; I < Root.Num(); ++I) Root[I] = I;
	const auto Find = [&Root](int32 I) { while (Root[I] != I) I = Root[I] = Root[Root[I]]; return I; };
	for (const FTriangleID T : D.Triangles().GetElementIDs())
	{
		const TArrayView<const FVertexID> V = D.GetTriangleVertices(T);
		for (int32 K = 1; K < 3; ++K) Root[Find(V[K].GetValue())] = Find(V[0].GetValue());
	}
	TMap<int32, TArray<FVertexID>> Cards;
	for (const FVertexID V : D.Vertices().GetElementIDs()) Cards.FindOrAdd(Find(V.GetValue())).Add(V);
	const TVertexAttributesRef<FVector3f> P = FStaticMeshAttributes(D).GetVertexPositions();
	const float Grow = FMath::Min(1.0f / FMath::Sqrt(Share), 1.9f);
	TSet<int32> Gone;
	int32 Order = 0;
	for (const TPair<int32, TArray<FVertexID>>& C : Cards)
	{
		if (FMath::Frac(++Order * 0.618034f) >= Share) { Gone.Add(C.Key); continue; } // altın oran: her topaktan eşit oranda kart düşer
		FVector3f Mid(0.0f);
		for (const FVertexID V : C.Value) Mid += P[V] / static_cast<float>(C.Value.Num());
		for (const FVertexID V : C.Value) P[V] = Mid + (P[V] - Mid) * Grow;
	}
	TSet<FPolygonID> Drop;
	for (const FTriangleID T : D.Triangles().GetElementIDs()) if (Gone.Contains(Find(D.GetTriangleVertices(T)[0].GetValue()))) Drop.Add(D.GetTrianglePolygon(T));
	if (Drop.Num()) D.DeletePolygons(Drop.Array());
	FElementIDRemappings Remap;
	D.Compact(Remap);
}

// Sade modelin aslından ne kadar saptığı (cm): iki yönde de yüzeyden alınan örneklerin ötekine uzaklığı. Yalnız köşe değil alan örneklenir:
// kapanan pencere boşluğu, kayan duvar ve yok olan parça da ölçülür
double Apart(const FMeshDescription& From, const FMeshDescription& To)
{
	struct FTri { FVector A, B, C, Mid; double R; };
	auto Read = [](const FMeshDescription& D)
	{
		TArray<FTri> Out;
		const TVertexAttributesConstRef<FVector3f> P = FStaticMeshConstAttributes(D).GetVertexPositions();
		for (const FTriangleID T : D.Triangles().GetElementIDs())
		{
			const TArrayView<const FVertexID> V = D.GetTriangleVertices(T);
			FTri X{FVector(P[V[0]]), FVector(P[V[1]]), FVector(P[V[2]]), FVector::ZeroVector, 0.0};
			X.Mid = (X.A + X.B + X.C) / 3.0;
			X.R = FMath::Sqrt(FMath::Max3(FVector::DistSquared(X.A, X.Mid), FVector::DistSquared(X.B, X.Mid), FVector::DistSquared(X.C, X.Mid)));
			Out.Add(X);
		}
		return Out;
	};
	const TArray<FTri> Mine = Read(From), Other = Read(To);
	if (!Mine.Num() || !Other.Num()) return 0.0;
	double Area = 0.0;
	TArray<double> Sum;
	for (const FTri& T : Mine) { Area += FVector::CrossProduct(T.B - T.A, T.C - T.A).Size(); Sum.Add(Area); }
	constexpr int32 Samples = 420;
	TArray<double> Gap;
	Gap.SetNum(Samples);
	ParallelFor(Samples, [&](int32 K)
	{
		FRandomStream Dice(K * 7919 + 17);
		const FTri& T = Mine[FMath::Min(Algo::LowerBound(Sum, Area * (K + 0.5) / Samples), Mine.Num() - 1)];
		double U = Dice.FRand(), V = Dice.FRand();
		if (U + V > 1.0) { U = 1.0 - U; V = 1.0 - V; }
		const FVector P = T.A + (T.B - T.A) * U + (T.C - T.A) * V;
		double Best = 1.0e9;
		for (const FTri& O : Other) if (FVector::DistSquared(P, O.Mid) < FMath::Square(Best + O.R)) Best = FMath::Min(Best, FVector::Dist(P, FMath::ClosestPointOnTriangleToPoint(P, O.A, O.B, O.C)));
		Gap[K] = Best;
	});
	Gap.Sort();
	return Gap[Samples * 97 / 100];
}

// Sapma ekranda bu kadar noktayı geçecekse sade model kullanılmaz: uzaktaki bina ve eşya eğilip bükülmez (1280 x 720, 62 derece: 1065 nokta = 1 birim açı)
constexpr double PixelsPerUnit = 1065.0, AllowedPixels = 1.6;

double LodError(UStaticMesh* M, int32 Lod)
{
	static TMap<FString, double> Known;
	const FString Key = FString::Printf(TEXT("%s:%d:%d"), *M->GetName(), Lod, M->GetNumSourceModels());
	if (const double* D = Known.Find(Key)) return *D;
	const FMeshDescription* A = M->GetMeshDescription(0);
	const FMeshDescription* B = Lod > 0 ? M->GetMeshDescription(Lod) : nullptr;
	return Known.Add(Key, A && B ? FMath::Max(Apart(*A, *B), Apart(*B, *A)) : 0.0);
}

// Uzaktan görünen sade modeller. Bölümler birleşmeden önce üretilir: sadeleştirici malzeme sınırlarını ancak o zaman korur.
void AddLods(UStaticMesh* Mesh, int32 Triangles)
{
	static const float Keep[3] = {0.5f, 0.22f, 0.08f}, Screen[3] = {0.45f, 0.20f, 0.075f}, Leaves[3] = {0.62f, 0.38f, 0.24f};
	IMeshReduction* Reduction = FModuleManager::Get().LoadModuleChecked<IMeshReductionManagerModule>("MeshReductionInterface").GetStaticMeshReductionInterface();
	if (!Reduction) { Fail(TEXT("Model sadeleştirici yok")); return; }
	FMeshDescription Base = *Mesh->GetMeshDescription(0), Leaf = Base; // kopya: kaynak model dizisi büyüyünce işaretçi değişir
	KeepOnly(Leaf, true);
	const bool bLeaf = Leaf.Triangles().Num() > 0;
	if (bLeaf) KeepOnly(Base, false);
	const int32 Solid = Base.Triangles().Num();
	FOverlappingCorners Corners;
	if (Solid) FStaticMeshOperations::FindOverlappingCorners(Corners, Base, UE_THRESH_POINTS_ARE_SAME);
	Mesh->SetAutoComputeLODScreenSize(false);
	Mesh->GetSourceModel(0).ScreenSize.Default = 1.0f;
	for (int32 I = 0; I < 3 && Triangles * Keep[I] >= 60.0f; ++I)
	{
		FMeshDescription Out;
		FStaticMeshAttributes(Out).Register();
		if (Solid * Keep[I] >= 24.0f)
		{
			FMeshReductionSettings S;
			S.PercentTriangles = Keep[I];
			float Deviation = 0.0f;
			Reduction->ReduceMeshDescription(Out, Deviation, Base, Corners, S);
		}
		else if (Solid) Out = Base;
		if (bLeaf)
		{
			FMeshDescription Thin = Leaf;
			ThinLeaves(Thin, Leaves[I]);
			FStaticMeshOperations::FAppendSettings S;
			S.PolygonGroupsDelegate = FAppendPolygonGroupsDelegate::CreateStatic(&SameSlots);
			FStaticMeshAttributes(Out).GetVertexInstanceUVs().SetNumChannels(FStaticMeshAttributes(Thin).GetVertexInstanceUVs().GetNumChannels());
			FStaticMeshOperations::AppendMeshDescription(Thin, Out, S);
		}
		if (Out.Triangles().Num() == 0) break;
		FStaticMeshSourceModel& Model = Mesh->AddSourceModel();
		Model.BuildSettings = Mesh->GetSourceModel(0).BuildSettings;
		Mesh->CreateMeshDescription(I + 1, MoveTemp(Out));
		Mesh->CommitMeshDescription(I + 1);
		// Geçiş uzaklığını modelin kendi sapması belirler; 3,07 için bkz. Chunk
		const double Far = LodError(Mesh, I + 1) * PixelsPerUnit / AllowedPixels;
		const float Least = Far > 1.0 ? static_cast<float>(3.07 * Mesh->GetBounds().SphereRadius / Far) : 1.0f;
		Mesh->GetSourceModel(I + 1).ScreenSize.Default = FMath::Min3(Screen[I], Least, Mesh->GetSourceModel(I).ScreenSize.Default * 0.9f);
	}
}

// Opak yüzeyleri tek bölümde toplar: çizim çağrısı sayısı düşer (telefonda en pahalı kalem).
// Malzeme rengi köşe rengine, malzemenin numarası köşe renginin alfasına yazılır; doku dilimi, pürüz, metal, normal gücü, ıslaklık ve vernik
// gölgelendiricideki tablodan okunur (KofteMaterials.cpp, "Yüzey tablosu"). Köşe başına veri 40 bayttan 28 bayta iner.
void MergeOpaque(UStaticMesh* Mesh, const FKofteMaterials& Mats)
{
	TArray<FStaticMaterial> Materials;
	Mesh->GetSectionInfoMap().Clear();
	Mesh->GetOriginalSectionInfoMap().Clear();
	for (int32 Lod = 0; Lod < Mesh->GetNumSourceModels(); ++Lod)
	{
		FMeshDescription* D = Mesh->GetMeshDescription(Lod);
		if (!D) { Fail(FString::Printf(TEXT("%s: %d. sade model boş"), *Mesh->GetName(), Lod)); continue; }
		FStaticMeshAttributes A(*D);
		TPolygonGroupAttributesRef<FName> Slots = A.GetPolygonGroupMaterialSlotNames();
		TVertexInstanceAttributesRef<FVector4f> Colour = A.GetVertexInstanceColors();
		A.GetVertexInstanceUVs().SetNumChannels(1);
		TArray<FPolygonGroupID> Groups;
		for (const FPolygonGroupID G : D->PolygonGroups().GetElementIDs()) Groups.Add(G);
		FPolygonGroupID Target[2] = {FPolygonGroupID(INDEX_NONE), FPolygonGroupID(INDEX_NONE)};
		TBitArray<> Done(false, D->VertexInstances().GetArraySize());
		for (const FPolygonGroupID G : Groups)
		{
			if (D->GetNumPolygonGroupTriangles(G) == 0) { D->DeletePolygonGroup(G); continue; }
			const FKofteSurface* S = Mats.Surfaces.Find(Slots[G].ToString());
			if (!S) continue;
			const FVector3f Tint(FMath::Pow(S->Base.R, 1.0f / 2.2f), FMath::Pow(S->Base.G, 1.0f / 2.2f), FMath::Pow(S->Base.B, 1.0f / 2.2f));
			for (const FTriangleID T : D->GetPolygonGroupTriangles(G)) for (const FVertexInstanceID V : D->GetTriangleVertexInstances(T))
			{
				if (Done[V.GetValue()]) continue;
				Done[V.GetValue()] = true;
				// Köşe rengi model tanımında doğrusal durur, çizim verisinde sRGB bayttır; malzeme baytı 2.2 üssüyle açar
				const FColor Old = S->bVertexColor ? FLinearColor(Colour[V]).ToFColorSRGB() : FColor::White;
				const FColor New(static_cast<uint8>(FMath::RoundToInt32(Old.R * Tint.X)), static_cast<uint8>(FMath::RoundToInt32(Old.G * Tint.Y)), static_cast<uint8>(FMath::RoundToInt32(Old.B * Tint.Z)), static_cast<uint8>(S->Id));
				Colour[V] = FVector4f(FLinearColor(New));
			}
			FPolygonGroupID& To = Target[S->bTwoSided];
			if (To == INDEX_NONE) To = G;
			else D->TransferPolygonGroup(G, To);
		}
		for (int32 K = 0; K < 2; ++K) if (Target[K] != INDEX_NONE) Slots[Target[K]] = FName(KofteImport::Merged(K == 1));
		// bölüm -> malzeme eşlemesi: sade modellerde bazı bölümler hiç kalmayabilir
		int32 Section = 0;
		for (const FPolygonGroupID G : D->PolygonGroups().GetElementIDs())
		{
			int32 Slot = Materials.IndexOfByPredicate([&](const FStaticMaterial& M) { return M.ImportedMaterialSlotName == Slots[G]; });
			if (Slot == INDEX_NONE) Slot = Materials.Emplace(Mats.Find(Slots[G].ToString()), Slots[G], Slots[G]);
			Mesh->GetSectionInfoMap().Set(Lod, Section++, FMeshSectionInfo(Slot));
		}
		Mesh->CommitMeshDescription(Lod);
	}
	Mesh->GetOriginalSectionInfoMap().CopyFrom(Mesh->GetSectionInfoMap());
	Mesh->SetStaticMaterials(Materials);
}

void Meshes(const FString& Raw, FKofteMaterials& Mats)
{
	const TArray<FString> List = Files(Raw / TEXT("Meshes"), TEXT("SM_*.fbx"));
	int64 Triangles = 0;
	int32 Before = 0, After = 0;
	for (const FString& File : List)
	{
		const FString Name = FPaths::GetBaseFilename(File);
		if (!(Want(TEXT("model"), Name) || Fresh(TEXT("Meshes"), Name))) continue;
		UFbxFactory* F = Fbx(FBXIT_StaticMesh, nullptr);
		UFbxStaticMeshImportData* D = F->ImportUI->StaticMeshImportData;
		D->bCombineMeshes = true;
		D->bAutoGenerateCollision = false;
		D->bOneConvexHullPerUCX = true;
		D->bGenerateLightmapUVs = false;
		D->bBuildNanite = false;
		D->bRemoveDegenerates = true;
		D->NormalImportMethod = FBXNIM_ImportNormals;
		D->VertexColorImportOption = EVertexColorImportOption::Replace;
		UStaticMesh* M = Import<UStaticMesh>(F, TEXT("Meshes"), Name, File, F->ImportUI);
		if (!M) continue;
		// Yeniden aktarımda eski varlığın LOD ayarı taşınır: temiz başlanır
		M->SetLODGroup(NAME_None, false);
		M->SetNumSourceModels(1);
		Before += M->GetStaticMaterials().Num();
		const int32 Tris = M->GetMeshDescription(0)->Triangles().Num();
		const bool bInside = File.Contains(TEXT("/Interior/")); // oda eşyası hep yakından görülür; küçük parça (fare, kitap) sadeleşince yok oluyordu
		if (Tris > (bInside ? 5000 : 240) && !Name.StartsWith(TEXT("SM_Ground")) && !Name.StartsWith(TEXT("SM_Backdrop")) && (!Name.StartsWith(TEXT("SM_Shop")) || Name == TEXT("SM_ShopBuilding") || Name == TEXT("SM_ShopSignMain"))) AddLods(M, Tris); // yer hep yakındır, ufuk evleri zaten en sade hâlinde (pencereleri silinmesin); dükkânın yapısı ve tabelası karşı kaldırımdan sadeleşir
		if (Name != TEXT("SM_SauceDrop") && Name != TEXT("SM_SkyDome") && Name != TEXT("SM_RainStreak")) MergeOpaque(M, Mats); // bunların malzemesini oyun değiştirir
		AssignMaterials(M, Mats);
		After += M->GetStaticMaterials().Num();
		Triangles += Tris;
		bool bOpaque = true;
		for (const FStaticMaterial& S : M->GetStaticMaterials()) bOpaque &= S.MaterialInterface && S.MaterialInterface->GetBlendMode() == BLEND_Opaque;
		// PC'de Nanite; Nanite olmayan cihazlar modelin aslını ve yukarıdaki sade modelleri kullanır
		FMeshNaniteSettings N = M->GetNaniteSettings();
		N.bEnabled = bOpaque && Tris > 400;
		N.FallbackTarget = ENaniteFallbackTarget::PercentTriangles;
		N.FallbackPercentTriangles = 1.0f;
		N.FallbackRelativeError = 0.0f;
		M->SetNaniteSettings(N);
		M->bAllowCPUAccess = false;
		M->PostEditChange();
		Save(M);
	}
	UE_LOG(LogKofteImport, Display, TEXT("Modeller: %d dosya, %lld üçgen, malzeme bölümü %d -> %d"), List.Num(), Triangles, Before, After);
}

// ------------------------------------------------------------------ bölge parçaları (World/KofteBatch.h)
void AddCollision(UBodySetup* To, const UBodySetup* From, const FTransform& T)
{
	if (!From) return;
	for (FKConvexElem C : From->AggGeom.ConvexElems)
	{
		const FTransform Full = C.GetTransform() * T;
		for (FVector& V : C.VertexData) V = Full.TransformPosition(V);
		C.SetTransform(FTransform::Identity);
		C.UpdateElemBox();
		To->AggGeom.ConvexElems.Add(C);
	}
	const float S = static_cast<float>(T.GetScale3D().X);
	for (FKBoxElem B : From->AggGeom.BoxElems)
	{
		const FTransform Full = B.GetTransform() * T;
		B.Center = Full.GetLocation();
		B.Rotation = Full.Rotator();
		B.X *= S; B.Y *= S; B.Z *= S;
		To->AggGeom.BoxElems.Add(B);
	}
	for (FKSphereElem B : From->AggGeom.SphereElems) { B.Center = T.TransformPosition(B.Center); B.Radius *= S; To->AggGeom.SphereElems.Add(B); }
	for (FKSphylElem B : From->AggGeom.SphylElems) { const FTransform Full = B.GetTransform() * T; B.Center = Full.GetLocation(); B.Rotation = Full.Rotator(); B.Radius *= S; B.Length *= S; To->AggGeom.SphylElems.Add(B); }
}

// Bir bölgedeki eşyaları tek modelde toplar. Bölgenin uzaklık basamaklarında her eşya, o uzaklıkta kendi başına kullanacağı sade modelle katılır;
// o uzaklıkta zaten çizilmeyecek kadar küçük olanlar (kaşık, saksı) katılmaz.
const TCHAR* const NoShadow = TEXT("_golgesiz");
int32 Sharper = 0; // sapması görüneceği için sadeleşmeyen eşya sayısı

void Chunk(const KofteBatch::FChunk& C, const FKofteLayout& L, FKofteMaterials& Mats, int64& Triangles, int32& Made)
{
	const bool bShop = C.Name.EndsWith(TEXT("Dukkan"));
	const double Steps[4] = {0.0, bShop ? 800.0 : 600.0, bShop ? 1700.0 : 1500.0, bShop ? 3600.0 : 3400.0};       // bölgenin kenarına bu kadar uzaktan sonra o basamak çizilir (cm)
	const double Detail[4] = {bShop ? 130.0 : 330.0, 800.0, 1800.0, 3800.0}; // o basamakta eşyaların görüldüğü uzaklık: her eşyanın sade modeli buna göre seçilir
	static const double ItemScreen[3] = {0.45, 0.20, 0.075};      // AddLods ile aynı
	FBox Box(ForceInit);
	TArray<UStaticMesh*> Source;
	for (const int32 K : C.Items)
	{
		const FKofteItem& I = L.Items[K];
		UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Kofte/Meshes/%s.%s"), *I.Mesh.ToString(), *I.Mesh.ToString()), nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!M || !M->GetMeshDescription(0)) { Fail(FString::Printf(TEXT("%s: parçaya girecek model yok (%s)"), *C.Name, *I.Mesh.ToString())); return; }
		Source.Add(M);
		Box += M->GetBoundingBox().TransformBy(I.Transform);
	}
	for (int32 Part = 0; Part < 2; ++Part) // 0 opak, 1 saydam ve kesmeli
	{
		const FString Name = C.Name + (Part ? TEXT("_ek") : TEXT(""));
		TArray<FMeshDescription> Lods;
		for (int32 Lod = 0; Lod < 4; ++Lod)
		{
			FMeshDescription Out;
			FStaticMeshAttributes OutA(Out);
			OutA.Register();
			OutA.GetVertexInstanceUVs().SetNumChannels(1);
			for (int32 K = 0; K < C.Items.Num(); ++K)
			{
				const FTransform& T = L.Items[C.Items[K]].Transform;
				UStaticMesh* M = Source[K];
				const double R = M->GetBounds().SphereRadius * T.GetScale3D().X, Far = Detail[Lod];
				if ((R < 25.0 && Far > 2500.0) || (R < 80.0 && Far > 5500.0)) continue;
				int32 Use = 0;
				while (Use + 1 < M->GetNumSourceModels() && Use < 3 && 1.66 * R / Far < ItemScreen[Use]) ++Use;
				// Üçgen bütçesi: uzak basamakta eşya en az basamak numarası kadar sadeleşir (%50, %22, %8). Cami her yerden göründüğü için ayrıntısını korur: ilk iki basamak aslı, sonrası %50
				const FString ItemName = M->GetName();
				const bool bLandmark = ItemName.StartsWith(TEXT("SM_Cami"));
				// Tabelalı, büyük düz duvarlı tek örnek yapılar: sadeleşince yazıları siliniyor, duvarları deliniyordu (%50'de bile harfler dağılıyor). Her basamakta aslı kullanılır
				bool bSigned = false;
				for (const TCHAR* P : {TEXT("Carsi"), TEXT("Okul"), TEXT("Hastane"), TEXT("Benzin"), TEXT("SahilBufe"), TEXT("SahilTak"), TEXT("Iskele")}) bSigned |= ItemName.Mid(3).StartsWith(P);
				Use = FMath::Max(Use, FMath::Min(bLandmark ? Lod / 2 : Lod, M->GetNumSourceModels() - 1));
				if (bLandmark) Use = FMath::Min(Use, 1);
				if (bSigned) Use = 0;
				while (Use > 0 && (!M->GetMeshDescription(Use) || LodError(M, Use) * T.GetScale3D().X > Far * AllowedPixels / PixelsPerUnit)) { --Use; ++Sharper; }
				FMeshDescription D = *M->GetMeshDescription(Use);
				TArray<FPolygonGroupID> Drop;
				int32 Kept = 0;
				for (const FPolygonGroupID G : D.PolygonGroups().GetElementIDs())
				{
					const UMaterialInterface* Mat = Mats.Find(FStaticMeshAttributes(D).GetPolygonGroupMaterialSlotNames()[G].ToString());
					const bool bOpaque = Mat && Mat->GetBlendMode() == BLEND_Opaque;
					if (bOpaque != (Part == 0) || D.GetNumPolygonGroupTriangles(G) == 0) Drop.Add(G); else ++Kept;
				}
				if (!Kept) continue;
				for (const FPolygonGroupID G : Drop)
				{
					const TArray<FPolygonID> Polygons(D.GetPolygonGroupPolygonIDs(G));
					if (Polygons.Num()) D.DeletePolygons(Polygons); // boşalan grubu da siler
					else D.DeletePolygonGroup(G);
				}
				FElementIDRemappings Remap;
				D.Compact(Remap);
				// Dükkânın içindeki küçük eşya güneş görmez: gölge haritasına çizilmesin diye ayrı bölüme girer
				const FVector Mid = M->GetBoundingBox().TransformBy(T).GetCenter();
				if (bShop && Part == 0 && L.Items[C.Items[K]].Mesh != "SM_ShopBuilding" && ((Mid.Y < -580.0 && R < 45.0) || (Mid.Y < -980.0 && R < 115.0)))
				{
					const TPolygonGroupAttributesRef<FName> Slot = FStaticMeshAttributes(D).GetPolygonGroupMaterialSlotNames();
					for (const FPolygonGroupID G : D.PolygonGroups().GetElementIDs()) Slot[G] = FName(Slot[G].ToString() + NoShadow);
				}
				FStaticMeshAttributes(D).GetVertexInstanceUVs().SetNumChannels(1);
				FStaticMeshOperations::FAppendSettings S;
				S.MeshTransform = T;
				S.PolygonGroupsDelegate = FAppendPolygonGroupsDelegate::CreateStatic(&SameSlots); // aynı malzeme tek bölüm
				FStaticMeshOperations::AppendMeshDescription(D, Out, S);
			}
			if (Out.Triangles().Num() == 0) break;
			if (Lod == 0) Triangles += Out.Triangles().Num();
			Lods.Add(MoveTemp(Out));
		}
		if (!Lods.Num()) continue;
		UStaticMesh* M = NewObject<UStaticMesh>(KofteImport::NewPackage(TEXT("Meshes"), Name), *Name, RF_Public | RF_Standalone);
		M->InitResources();
		M->SetLightingGuid();
		M->SetAutoComputeLODScreenSize(false);
		TArray<FStaticMaterial> Materials;
		const double Radius = Box.GetExtent().Size();
		M->SetNumSourceModels(Lods.Num());
		for (int32 Lod = 0; Lod < Lods.Num(); ++Lod)
		{
			// Motor ekran boyunu yatay ve dikey izdüşümün büyüğüyle ölçer (16:9 ve 62 derecede 2,96); telefon ayarı 1,4 ve FOV/90 ile çarpar: 2,96 / (1,4 x 0,69) = 3,07
			FStaticMeshSourceModel& Model = M->GetSourceModel(Lod);
			Model.BuildSettings = Source[0]->GetSourceModel(0).BuildSettings;
			Model.ReductionSettings = FMeshReductionSettings(); // SetNumSourceModels basamaklara %50, %25, %12 yazar; motor birleşmiş parçayı kendisi de sadeleştirip kemer ve pencereleri bozuyordu
			Model.BuildSettings.bRecomputeNormals = false;
			Model.BuildSettings.bGenerateLightmapUVs = false;
			Model.ScreenSize.Default = Lod == 0 ? 1.0f : static_cast<float>(FMath::Min(2.0, 3.07 * Radius / (Radius * 0.75 + Steps[Lod])));
			FMeshDescription* D = M->CreateMeshDescription(Lod, MoveTemp(Lods[Lod]));
			const TPolygonGroupAttributesRef<FName> Slots = FStaticMeshAttributes(*D).GetPolygonGroupMaterialSlotNames();
			int32 Section = 0;
			for (const FPolygonGroupID G : D->PolygonGroups().GetElementIDs())
			{
				int32 Slot = Materials.IndexOfByPredicate([&](const FStaticMaterial& X) { return X.ImportedMaterialSlotName == Slots[G]; });
				if (Slot == INDEX_NONE) Slot = Materials.Emplace(Mats.Find(Slots[G].ToString().Replace(NoShadow, TEXT(""))), Slots[G], Slots[G]);
				FMeshSectionInfo Part0(Slot);
				Part0.bCastShadow = !Slots[G].ToString().EndsWith(NoShadow);
				M->GetSectionInfoMap().Set(Lod, Section++, Part0);
			}
			M->CommitMeshDescription(Lod);
		}
		M->GetOriginalSectionInfoMap().CopyFrom(M->GetSectionInfoMap());
		M->SetStaticMaterials(Materials);
		M->CreateBodySetup();
		if (Part == 0) for (int32 K = 0; K < C.Items.Num(); ++K) AddCollision(M->GetBodySetup(), Source[K]->GetBodySetup(), L.Items[C.Items[K]].Transform);
		M->GetBodySetup()->CreatePhysicsMeshes();
		FMeshNaniteSettings N = M->GetNaniteSettings();
		N.bEnabled = Part == 0;
		N.FallbackTarget = ENaniteFallbackTarget::PercentTriangles;
		N.FallbackPercentTriangles = 1.0f;
		N.FallbackRelativeError = 0.0f;
		M->SetNaniteSettings(N);
		M->bAllowCPUAccess = false;
		M->PostEditChange();
		Save(M);
		++Made;
	}
}

// Dükkân ve şehrin bütün bölgeleri (Kofte/Districts.h)
TArray<FString> Layouts()
{
	TArray<FString> Out{TEXT("shop_layout")};
	for (const Kofte::FDistrict& D : Kofte::FCityMap::Get().Districts()) Out.Add(KofteUE::Str(D.Layout));
	return Out;
}

void Chunks(FKofteMaterials& Mats)
{
	int64 Triangles = 0;
	int32 Made = 0, Items = 0;
	for (const FString& Name : Layouts())
	{
		FKofteLayout L;
		if (!L.Load(Name, Name.StartsWith(TEXT("shop")) ? AKofteShop::Origin : Kofte::FVec3(0, 0, 0))) { Fail(TEXT("Yerleşim okunamadı: ") + Name); return; }
		for (const KofteBatch::FChunk& C : KofteBatch::Plan(L, KofteBatch::Prefix(Name))) { Items += C.Items.Num(); Chunk(C, L, Mats, Triangles, Made); }
	}
	UE_LOG(LogKofteImport, Display, TEXT("Bölge parçaları: %d eşya -> %d model, %lld üçgen; sapması görüneceği için %d kez daha ayrıntılı sürüm seçildi"), Items, Made, Triangles, Sharper);
}

// ------------------------------------------------------------------ pakete girecekler (tree shaking)
void Roots()
{
	// Kodda ve veri dosyalarında tırnak içinde geçen adlar; "SM_UmbrellaOpen%c" gibi yarım adlar önek sayılır
	TSet<FString> Names;
	auto Scan = [&Names](const FString& File)
	{
		FString Text;
		if (!FFileHelper::LoadFileToString(Text, *File)) return;
		FRegexMatcher M(FRegexPattern(TEXT("\"((?:SM|SK|S|M|T|A)_[A-Za-z][A-Za-z0-9_]+)")), Text);
		while (M.FindNext()) Names.Add(M.GetCaptureGroup(1));
	};
	for (const TCHAR* Dir : {TEXT("Source/CigKofteciSimulator"), TEXT("Source/KofteCore")}) for (const TCHAR* Ext : {TEXT("*.cpp"), TEXT("*.h")}) for (const FString& F : Files(FPaths::ProjectDir() / Dir, Ext)) Scan(F);
	for (const FString& F : Files(FPaths::ProjectContentDir() / TEXT("Data"), TEXT("*.json"))) if (!F.Contains(TEXT("_layout")) && !F.EndsWith(TEXT("audio.json"))) Scan(F);
	for (const FString& Name : Layouts()) // yerleşimde parçalara girmeyenler ve kapılar
	{
		FKofteLayout L;
		L.Load(Name, {0, 0, 0});
		TBitArray<> Merged;
		KofteBatch::Plan(L, KofteBatch::Prefix(Name), &Merged);
		for (int32 K = 0; K < L.Items.Num(); ++K) if (!Merged[K]) Names.Add(L.Items[K].Mesh.ToString());
		for (const FKofteDoor& D : L.Doors) Names.Add(D.Mesh.ToString());
	}
	TArray<FString> Prefix;
	for (const FString& N : Names) if (N.Len() >= 6) Prefix.Add(N);
	UKofteRoots* R = NewObject<UKofteRoots>(KofteImport::NewPackage(TEXT("Kok"), TEXT("Kokler")), TEXT("Kokler"), RF_Public | RF_Standalone);
	TArray<FString> Left;
	for (const FString& File : Files(FPaths::ProjectContentDir() / TEXT("Kofte"), TEXT("*.uasset")))
	{
		const FString Name = FPaths::GetBaseFilename(File), Folder = FPaths::GetCleanFilename(FPaths::GetPath(File));
		if (Folder == TEXT("Kok") || Folder == TEXT("Master")) continue;
		const bool bFace = Folder == TEXT("Textures") && (Name.Contains(TEXT("_Face")) || Name.StartsWith(TEXT("T_Cat_")));
		bool bUse = bFace || Folder == TEXT("Animations") || Folder == TEXT("Blueprints") || Names.Contains(Name);
		if (!bUse) for (const FString& P : Prefix) if (Name.StartsWith(P, ESearchCase::CaseSensitive)) { bUse = true; break; }
		if (!bUse) { Left.Add(Name); continue; }
		if (UObject* O = LoadObject<UObject>(nullptr, *FString::Printf(TEXT("/Game/Kofte/%s/%s.%s"), *Folder, *Name, *Name), nullptr, LOAD_NoWarn | LOAD_Quiet)) R->Items.Add(O);
	}
	Save(R);
	UE_LOG(LogKofteImport, Display, TEXT("Kökler: %d varlık pakete girer; adıyla istenmeyen %d varlık yalnızca bir başkası kullanıyorsa girer: %s"), R->Items.Num(), Left.Num(), *FString::Join(Left, TEXT(" ")).Left(6000));
}

USkeletalMesh* Skeletal(const FString& File, USkeleton* Skeleton, FKofteMaterials& Mats)
{
	UFbxFactory* F = Fbx(FBXIT_SkeletalMesh, Skeleton);
	UFbxSkeletalMeshImportData* D = F->ImportUI->SkeletalMeshImportData;
	D->ImportContentType = FBXICT_All;
	D->bImportMorphTargets = false;
	D->bUpdateSkeletonReferencePose = false;
	D->bUseT0AsRefPose = false;
	D->NormalImportMethod = FBXNIM_ImportNormals;
	USkeletalMesh* M = Import<USkeletalMesh>(F, TEXT("Characters"), FPaths::GetBaseFilename(File), File, F->ImportUI);
	if (!M) return nullptr;
	TArray<FSkeletalMaterial> Slots = M->GetMaterials();
	for (FSkeletalMaterial& S : Slots) S.MaterialInterface = Mats.Character(S.ImportedMaterialSlotName.ToString());
	M->SetMaterials(Slots);
	M->PostEditChange();
	return M;
}

void Characters(const FString& Raw, FKofteMaterials& Mats)
{
	USkeletalMesh* Player = Skeletal(Raw / TEXT("Characters/SK_Player.fbx"), nullptr, Mats);
	USkeletalMesh* Cat = Skeletal(Raw / TEXT("Characters/SK_Cat.fbx"), nullptr, Mats);
	if (!Player || !Cat) return;
	USkeleton* Bones = Player->GetSkeleton();
	// Boyu farklı kişilerde kemik uzunluğu kendi iskeletinden gelir; kök ve kalça animasyondan
	for (int32 I = 0; I < Bones->GetReferenceSkeleton().GetNum(); ++I)
	{
		const FName Bone = Bones->GetReferenceSkeleton().GetBoneName(I);
		Bones->SetBoneTranslationRetargetingMode(I, Bone == "root" ? EBoneTranslationRetargetingMode::Animation : Bone == "Hips" ? EBoneTranslationRetargetingMode::AnimationScaled : EBoneTranslationRetargetingMode::Skeleton);
	}
	const TArray<FString> People = Files(Raw / TEXT("Characters"), TEXT("SK_Cust_*.fbx"));
	for (const FString& File : People) if (USkeletalMesh* M = Skeletal(File, Bones, Mats)) Save(M);
	Save(Bones);
	Save(Player);
	Save(Cat->GetSkeleton());
	Save(Cat);

	TMap<FString, bool> Loops;
	if (const TSharedPtr<FJsonObject> Root = Json(FPaths::ProjectContentDir() / TEXT("Data/animations.json")))
	{
		for (const TSharedPtr<FJsonValue>& V : Root->GetArrayField(TEXT("clips"))) Loops.Add(V->AsObject()->GetStringField(TEXT("name")), V->AsObject()->GetBoolField(TEXT("loop")));
	}
	const TArray<FString> Clips = Files(Raw / TEXT("Animations"), TEXT("A_*.fbx"));
	for (const FString& File : Clips)
	{
		const FString Name = FPaths::GetBaseFilename(File);
		UFbxFactory* F = Fbx(FBXIT_Animation, Name.StartsWith(TEXT("A_Cat_")) ? Cat->GetSkeleton() : Bones);
		UFbxAnimSequenceImportData* D = F->ImportUI->AnimSequenceImportData;
		D->AnimationLength = FBXALIT_ExportedTime;
		D->bUseDefaultSampleRate = false;
		D->CustomSampleRate = 30;
		D->bSnapToClosestFrameBoundary = true;
		D->bImportCustomAttribute = false;
		UAnimSequence* A = Import<UAnimSequence>(F, TEXT("Animations"), Name, File, F->ImportUI);
		if (!A) continue;
		const bool* bLoop = Loops.Find(Name.RightChop(2));
		if (!bLoop) Fail(FString::Printf(TEXT("%s animations.json içinde yok"), *Name));
		A->bLoop = bLoop && *bLoop;
		A->bEnableRootMotion = false;
		A->PostEditChange();
		Save(A);
	}
	UE_LOG(LogKofteImport, Display, TEXT("Karakterler: %d kişi + oyuncu + kedi, %d animasyon"), People.Num(), Clips.Num());
}

// Karakterler yeniden aktarılmadan yalnızca malzemeleri yenilenir (yuva adları var olan modellerden okunur)
void CharacterMaterials(const FString& Dir, FKofteMaterials& Mats)
{
	for (const FString& File : Files(Dir, TEXT("SK_*.fbx")))
	{
		const FString Name = FPaths::GetBaseFilename(File);
		const USkeletalMesh* M = LoadObject<USkeletalMesh>(nullptr, *FString::Printf(TEXT("/Game/Kofte/Characters/%s.%s"), *Name, *Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!M) { Fail(FString::Printf(TEXT("%s yok: önce tam aktarım gerekir"), *Name)); continue; }
		for (const FSkeletalMaterial& S : M->GetMaterials()) Mats.Character(S.ImportedMaterialSlotName.ToString());
	}
}

// ------------------------------------------------------------------ sesler
void Sounds(const FString& Raw)
{
	const TSharedPtr<FJsonObject> Root = Json(FPaths::ProjectContentDir() / TEXT("Data/audio.json"));
	if (!Root) { Fail(TEXT("Data/audio.json okunamadı")); return; }
	int32 Count = 0;
	for (const TSharedPtr<FJsonValue>& V : Root->GetArrayField(TEXT("sounds")))
	{
		const TSharedPtr<FJsonObject> O = V->AsObject();
		const FString Name = O->GetStringField(TEXT("name")), File = Raw / TEXT("Audio") / FPaths::GetCleanFilename(O->GetStringField(TEXT("file")));
		USoundFactory* F = NewObject<USoundFactory>();
		F->SuppressImportDialogs();
		USoundWave* W = Import<USoundWave>(F, TEXT("Audio"), Name, File);
		if (!W) continue;
		W->bLooping = O->GetBoolField(TEXT("loop"));
		W->PostEditChange();
		Save(W);
		++Count;
	}
	UE_LOG(LogKofteImport, Display, TEXT("Sesler: %d"), Count);
}

// Gerçek Blueprint sınıfları: C++ sınıflarından türer, oyun bunları kullanır; ayarları derlemeden değiştirilebilir
UBlueprint* Blueprint(UClass* Parent, const TCHAR* Name)
{
	UPackage* P = KofteImport::NewPackage(TEXT("Blueprints"), Name);
	UBlueprint* B = FindObject<UBlueprint>(P, Name);
	if (!B) B = FKismetEditorUtilities::CreateBlueprint(Parent, P, Name, BPTYPE_Normal, UBlueprint::StaticClass(), UBlueprintGeneratedClass::StaticClass());
	if (!B) { Fail(FString::Printf(TEXT("Blueprint oluşturulamadı: %s"), Name)); return nullptr; }
	FKismetEditorUtilities::CompileBlueprint(B);
	if (B->Status == BS_Error || !B->GeneratedClass) Fail(FString::Printf(TEXT("Blueprint derlenmedi: %s"), Name));
	return B;
}

UClass* Blueprints()
{
	UBlueprint* Mode = Blueprint(AKofteGameMode::StaticClass(), TEXT("BP_OyunModu"));
	UBlueprint* Hero = Blueprint(AKofteCharacter::StaticClass(), TEXT("BP_Oyuncu"));
	UBlueprint* Input = Blueprint(AKofteController::StaticClass(), TEXT("BP_Kumanda"));
	UBlueprint* Sky = Blueprint(AKofteSky::StaticClass(), TEXT("BP_Gokyuzu"));
	UBlueprint* Street = Blueprint(AKofteStreet::StaticClass(), TEXT("BP_Mahalle"));
	UBlueprint* Shop = Blueprint(AKofteShop::StaticClass(), TEXT("BP_Dukkan"));
	UBlueprint* Crowd = Blueprint(AKofteCrowd::StaticClass(), TEXT("BP_Kalabalik"));
	if (Errors || !Mode) return nullptr;
	AKofteGameMode* D = CastChecked<AKofteGameMode>(Mode->GeneratedClass->GetDefaultObject());
	D->DefaultPawnClass = Hero->GeneratedClass;
	D->PlayerControllerClass = Input->GeneratedClass;
	D->SkyClass = Sky->GeneratedClass;
	D->StreetClass = Street->GeneratedClass;
	D->ShopClass = Shop->GeneratedClass;
	D->CrowdClass = Crowd->GeneratedClass;
	D->MarkPackageDirty();
	for (UBlueprint* B : {Hero, Input, Sky, Street, Shop, Crowd, Mode}) Save(B);
	UE_LOG(LogKofteImport, Display, TEXT("Blueprint: 7 sınıf"));
	return Mode->GeneratedClass;
}

// Boş dünya: her şeyi oyun modu kurar
void Map()
{
	UPackage* P = KofteImport::NewPackage(TEXT("Maps"), TEXT("Mahalle"));
	P->ThisContainsMap();
	UWorld* W = FindObject<UWorld>(P, TEXT("Mahalle")); // yeniden aktarımda var olan harita güncellenir
	if (!W)
	{
		UWorldFactory* F = NewObject<UWorldFactory>();
		F->WorldType = EWorldType::Inactive;
		W = Cast<UWorld>(F->FactoryCreateNew(UWorld::StaticClass(), P, "Mahalle", RF_Public | RF_Standalone, nullptr, GWarn));
	}
	if (!W) { Fail(TEXT("Harita oluşturulamadı")); return; }
	AWorldSettings* S = W->GetWorldSettings();
	UClass* Mode = Blueprints();
	S->DefaultGameMode = Mode ? Mode : AKofteGameMode::StaticClass();
	S->bForceNoPrecomputedLighting = true;
	S->bEnableWorldBoundsChecks = false;
	Save(W, true);
	UE_LOG(LogKofteImport, Display, TEXT("Harita: /Game/Kofte/Maps/Mahalle"));
}
} // namespace

void KofteImport::Problem(const FString& Text) { Fail(Text); }

UKofteImportCommandlet::UKofteImportCommandlet()
{
	IsClient = false;
	IsEditor = true;
	IsServer = false;
	LogToConsole = true;
	UseCommandletResultAsExitCode = true;
}

int32 UKofteImportCommandlet::Main(const FString& Params)
{
	const double Start = FPlatformTime::Seconds();
	FString Raw = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir() / TEXT("RawAssets"));
	FParse::Value(*Params, TEXT("Kaynak="), Raw);
	FString List;
	TArray<FString> Parts;
	if (FParse::Value(*Params, TEXT("Yalniz="), List, false)) List.ParseIntoArray(Parts, TEXT(","));
	Only.Append(Parts);
	// Yeni içe aktarıcı (Interchange) komut satırında eşzamansız çalışır; burada klasik, eşzamanlı yol kullanılır
	if (IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(TEXT("Interchange.FeatureFlags.Import.FBX"))) V->Set(0);

	Textures(Raw);
	FAssetCompilingManager::Get().FinishAllCompilation();
	FKofteMaterials Mats;
	if (!Mats.Load(Raw)) Fail(TEXT("materials.json okunamadı"));
	else if (Want(TEXT("malzeme"))) Mats.BuildAll(Raw, Want(TEXT("dizi")), Want(TEXT("hacim")));
	Meshes(Raw, Mats);
	if (!Errors) Chunks(Mats);
	if (Want(TEXT("karakter"))) Characters(Raw, Mats);
	else if (Want(TEXT("malzeme"))) for (const TCHAR* Dir : {TEXT("Characters")}) CharacterMaterials(Raw / Dir, Mats);
	if (Want(TEXT("ses"))) Sounds(Raw);
	if (Want(TEXT("harita"))) Map();
	FAssetCompilingManager::Get().FinishAllCompilation();
	for (UObject* O : Mats.Made) Save(O);
	if (!Errors) Roots();
	UE_LOG(LogKofteImport, Display, TEXT("KOFTE AKTARIM: %d varlık kaydedildi, %d hata, %.0f sn"), Saved, Errors, FPlatformTime::Seconds() - Start);
	return Errors ? 1 : 0;
}
