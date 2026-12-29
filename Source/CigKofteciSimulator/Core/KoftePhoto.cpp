#include "Core/KoftePhoto.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

#if PLATFORM_ANDROID
#include "Android/AndroidApplication.h"
#include <jni.h>
#elif PLATFORM_WASM
#include <emscripten/em_asm.h>
#endif

namespace
{
#if PLATFORM_ANDROID
// Android 10 ve sonrası: MediaStore'a kendi resmini eklemek izin istemez, resim Galeri'de "Cig Kofteci" klasöründe görünür
bool ToGallery(const TArray<uint8>& Png, const FString& Name)
{
	JNIEnv* E = FAndroidApplication::GetJavaEnv();
	const jobject Activity = E ? FAndroidApplication::GetGameActivityThis() : nullptr;
	if (!Activity || E->PushLocalFrame(32) != 0) return false;
	auto Fine = [E]() { if (!E->ExceptionCheck()) return true; E->ExceptionClear(); return false; };
	bool bDone = false;
	do
	{
		const jclass Values = E->FindClass("android/content/ContentValues"), Media = Fine() ? E->FindClass("android/provider/MediaStore$Images$Media") : nullptr;
		if (!Fine() || !Values || !Media) break;
		const jobject V = E->NewObject(Values, E->GetMethodID(Values, "<init>", "()V"));
		const jmethodID Put = E->GetMethodID(Values, "put", "(Ljava/lang/String;Ljava/lang/String;)V");
		if (!Fine() || !V) break;
		E->CallVoidMethod(V, Put, E->NewStringUTF("_display_name"), E->NewStringUTF(TCHAR_TO_UTF8(*Name)));
		E->CallVoidMethod(V, Put, E->NewStringUTF("mime_type"), E->NewStringUTF("image/png"));
		E->CallVoidMethod(V, Put, E->NewStringUTF("relative_path"), E->NewStringUTF("Pictures/Cig Kofteci"));
		const jobject Resolver = E->CallObjectMethod(Activity, E->GetMethodID(E->GetObjectClass(Activity), "getContentResolver", "()Landroid/content/ContentResolver;"));
		const jobject Where = E->GetStaticObjectField(Media, E->GetStaticFieldID(Media, "EXTERNAL_CONTENT_URI", "Landroid/net/Uri;"));
		if (!Fine() || !Resolver || !Where) break;
		const jclass ResolverClass = E->GetObjectClass(Resolver);
		const jobject Uri = E->CallObjectMethod(Resolver, E->GetMethodID(ResolverClass, "insert", "(Landroid/net/Uri;Landroid/content/ContentValues;)Landroid/net/Uri;"), Where, V);
		if (!Fine() || !Uri) break;
		const jobject Out = E->CallObjectMethod(Resolver, E->GetMethodID(ResolverClass, "openOutputStream", "(Landroid/net/Uri;)Ljava/io/OutputStream;"), Uri);
		if (!Fine() || !Out) break;
		const jbyteArray Bytes = E->NewByteArray(Png.Num());
		if (!Fine() || !Bytes) break;
		E->SetByteArrayRegion(Bytes, 0, Png.Num(), reinterpret_cast<const jbyte*>(Png.GetData()));
		const jclass Stream = E->GetObjectClass(Out);
		E->CallVoidMethod(Out, E->GetMethodID(Stream, "write", "([B)V"), Bytes);
		bDone = Fine();
		E->CallVoidMethod(Out, E->GetMethodID(Stream, "close", "()V"));
		bDone &= Fine();
	} while (false);
	E->PopLocalFrame(nullptr);
	return bDone;
}
#elif PLATFORM_WASM
// Oyun iş parçacığı sayfaya dokunamaz: resim ana iş parçacığında bağlantıya çevrilip indirilir
bool ToDownloads(const TArray<uint8>& Png, const FString& Name)
{
	const FTCHARToUTF8 Utf8(*Name);
	MAIN_THREAD_EM_ASM({
		var Bytes = new Uint8Array($1);
		Bytes.set(HEAPU8.subarray($0, $0 + $1));
		var Link = document.createElement('a');
		Link.href = URL.createObjectURL(new Blob([Bytes], { type: 'image/png' }));
		Link.download = UTF8ToString($2);
		Link.click();
		setTimeout(function() { URL.revokeObjectURL(Link.href); }, 60000);
	}, static_cast<double>(reinterpret_cast<UPTRINT>(Png.GetData())), Png.Num(), static_cast<double>(reinterpret_cast<UPTRINT>(Utf8.Get())));
	return true;
}
#endif
} // namespace

FText KoftePhoto::Share(const FString& File)
{
#if PLATFORM_ANDROID || PLATFORM_WASM
	TArray<uint8> Png;
	if (FFileHelper::LoadFileToArray(Png, *File) && Png.Num() > 0)
	{
#if PLATFORM_ANDROID
		if (ToGallery(Png, FPaths::GetCleanFilename(File))) return INVTEXT("Fotoğraf galeriye kaydedildi");
#else
		if (ToDownloads(Png, FPaths::GetCleanFilename(File))) return INVTEXT("Fotoğraf indirildi");
#endif
	}
	return INVTEXT("Fotoğraf oyunun klasörüne kaydedildi");
#else
	return FText::Format(INVTEXT("Fotoğraf kaydedildi: {0}"), FText::FromString(FPaths::ConvertRelativePathToFull(File)));
#endif
}
