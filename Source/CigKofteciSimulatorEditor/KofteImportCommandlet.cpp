#include "KofteImportCommandlet.h"
#include "KofteMaterials.h"
#include "Core/KofteGameMode.h"
#include "People/KofteCrowd.h"
#include "Player/KofteCharacter.h"
#include "Player/KofteController.h"
#include "World/KofteShop.h"
#include "World/KofteSky.h"
#include "World/KofteStreet.h"
#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"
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

// Uzaktan görünen sade modeller. Bölümler birleşmeden önce üretilir: sadeleştirici malzeme sınırlarını ancak o zaman korur.
void AddLods(UStaticMesh* Mesh, int32 Triangles)
{
	static const float Keep[3] = {0.5f, 0.22f, 0.08f}, Screen[3] = {0.45f, 0.20f, 0.075f};
	IMeshReduction* Reduction = FModuleManager::Get().LoadModuleChecked<IMeshReductionManagerModule>("MeshReductionInterface").GetStaticMeshReductionInterface();
	if (!Reduction) { Fail(TEXT("Model sadeleştirici yok")); return; }
	const FMeshDescription Base = *Mesh->GetMeshDescription(0); // kopya: kaynak model dizisi büyüyünce işaretçi değişir
	FOverlappingCorners Corners;
	FStaticMeshOperations::FindOverlappingCorners(Corners, Base, UE_THRESH_POINTS_ARE_SAME);
	Mesh->SetAutoComputeLODScreenSize(false);
	Mesh->GetSourceModel(0).ScreenSize.Default = 1.0f;
	for (int32 I = 0; I < 3 && Triangles * Keep[I] >= 150.0f; ++I)
	{
		FMeshDescription Out;
		FStaticMeshAttributes(Out).Register();
		FMeshReductionSettings S;
		S.PercentTriangles = Keep[I];
		float Deviation = 0.0f;
		Reduction->ReduceMeshDescription(Out, Deviation, Base, Corners, S);
		if (Out.Triangles().Num() == 0) break;
		FStaticMeshSourceModel& Model = Mesh->AddSourceModel();
		Model.BuildSettings = Mesh->GetSourceModel(0).BuildSettings;
		Model.ScreenSize.Default = Screen[I];
		Mesh->CreateMeshDescription(I + 1, MoveTemp(Out));
		Mesh->CommitMeshDescription(I + 1);
	}
}

// Opak yüzeyleri tek bölümde toplar: çizim çağrısı sayısı düşer (telefonda en pahalı kalem).
// Malzeme rengi köşe rengine; doku dilimi, pürüz, metal, normal gücü ve ıslaklık 1-3. UV kanallarına yazılır.
void MergeOpaque(UStaticMesh* Mesh, const FKofteMaterials& Mats)
{
	int32 Count[2] = {0, 0};
	{
		const FMeshDescription* D = Mesh->GetMeshDescription(0);
		FStaticMeshConstAttributes A(*D);
		for (const FPolygonGroupID G : D->PolygonGroups().GetElementIDs()) if (const FKofteSurface* S = Mats.Surfaces.Find(A.GetPolygonGroupMaterialSlotNames()[G].ToString())) ++Count[S->bTwoSided];
	}
	TArray<FStaticMaterial> Materials;
	Mesh->GetSectionInfoMap().Clear();
	Mesh->GetOriginalSectionInfoMap().Clear();
	for (int32 Lod = 0; Lod < Mesh->GetNumSourceModels(); ++Lod)
	{
		FMeshDescription* D = Mesh->GetMeshDescription(Lod);
		if (!D) { Fail(FString::Printf(TEXT("%s: %d. sade model boş"), *Mesh->GetName(), Lod)); continue; }
		FStaticMeshAttributes A(*D);
		TPolygonGroupAttributesRef<FName> Slots = A.GetPolygonGroupMaterialSlotNames();
		TVertexInstanceAttributesRef<FVector2f> Uv = A.GetVertexInstanceUVs();
		TVertexInstanceAttributesRef<FVector4f> Colour = A.GetVertexInstanceColors();
		if (Count[0] > 1 || Count[1] > 1) Uv.SetNumChannels(4);
		TArray<FPolygonGroupID> Groups;
		for (const FPolygonGroupID G : D->PolygonGroups().GetElementIDs()) Groups.Add(G);
		FPolygonGroupID Target[2] = {FPolygonGroupID(INDEX_NONE), FPolygonGroupID(INDEX_NONE)};
		TBitArray<> Done(false, D->VertexInstances().GetArraySize());
		for (const FPolygonGroupID G : Groups)
		{
			if (D->GetNumPolygonGroupTriangles(G) == 0) { D->DeletePolygonGroup(G); continue; }
			const FKofteSurface* S = Mats.Surfaces.Find(Slots[G].ToString());
			if (!S || Count[S->bTwoSided] < 2) continue;
			const FVector3f Tint(FMath::Pow(S->Base.R, 1.0f / 2.2f), FMath::Pow(S->Base.G, 1.0f / 2.2f), FMath::Pow(S->Base.B, 1.0f / 2.2f));
			for (const FTriangleID T : D->GetPolygonGroupTriangles(G)) for (const FVertexInstanceID V : D->GetTriangleVertexInstances(T))
			{
				if (Done[V.GetValue()]) continue;
				Done[V.GetValue()] = true;
				Uv.Set(V, 1, FVector2f(static_cast<float>(S->Slice), S->Rough));
				Uv.Set(V, 2, FVector2f(S->Metal, S->Normal));
				Uv.Set(V, 3, FVector2f(S->Wet, 0.0f));
				// Köşe rengi model tanımında doğrusal durur, çizim verisinde sRGB bayttır; malzeme baytı 2.2 üssüyle açar
				const FColor Old = S->bVertexColor ? FLinearColor(Colour[V]).ToFColorSRGB() : FColor::White;
				const FColor New(static_cast<uint8>(FMath::RoundToInt32(Old.R * Tint.X)), static_cast<uint8>(FMath::RoundToInt32(Old.G * Tint.Y)), static_cast<uint8>(FMath::RoundToInt32(Old.B * Tint.Z)), 255);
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
		if (Tris > 600 && !Name.StartsWith(TEXT("SM_Ground")) && !Name.StartsWith(TEXT("SM_Shop"))) AddLods(M, Tris); // yer ve dükkân hep yakındır
		MergeOpaque(M, Mats);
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
	if (Want(TEXT("karakter"))) Characters(Raw, Mats);
	else if (Want(TEXT("malzeme"))) for (const TCHAR* Dir : {TEXT("Characters")}) CharacterMaterials(Raw / Dir, Mats);
	if (Want(TEXT("ses"))) Sounds(Raw);
	if (Want(TEXT("harita"))) Map();
	FAssetCompilingManager::Get().FinishAllCompilation();
	for (UObject* O : Mats.Made) Save(O);
	UE_LOG(LogKofteImport, Display, TEXT("KOFTE AKTARIM: %d varlık kaydedildi, %d hata, %.0f sn"), Saved, Errors, FPlatformTime::Seconds() - Start);
	return Errors ? 1 : 0;
}
