#pragma once
#include "Kofte/Types.h"
#include <bit>
#include <cstring>
#include <type_traits>

namespace Kofte
{
static_assert(std::endian::native == std::endian::little, "Kayıt biçimi küçük uçlu sıralama varsayar");

KOFTECORE_API uint32_t Crc32(const uint8_t* Data, size_t Size);

// Okuma ve yazma aynı Serialize fonksiyonunu kullanır; alan sırası iki yönde birbirinden kayamaz.
class FSaveArchive
{
public:
	static FSaveArchive Writer(uint32_t InVersion) { FSaveArchive A; A.Version = InVersion; return A; }
	static FSaveArchive Reader(const uint8_t* Data, size_t Size, uint32_t InVersion)
	{
		FSaveArchive A;
		A.bLoading = true;
		A.Version = InVersion;
		A.Buffer.assign(Data, Data + Size);
		return A;
	}
	bool IsLoading() const { return bLoading; }
	bool HasError() const { return bError; }
	bool AtEnd() const { return Pos == Buffer.size(); }
	uint32_t GetVersion() const { return Version; }
	const std::vector<uint8_t>& Bytes() const { return Buffer; }

	template <class T> FSaveArchive& operator&(T& V)
	{
		if constexpr (std::is_same_v<T, bool>)
		{
			uint8_t B = V ? 1 : 0;
			Raw(&B, 1);
			V = B != 0;
		}
		else if constexpr (std::is_arithmetic_v<T> || std::is_enum_v<T>) Raw(&V, sizeof(T));
		else V.Serialize(*this);
		return *this;
	}
	FSaveArchive& operator&(std::string& V)
	{
		uint32_t N = static_cast<uint32_t>(V.size());
		*this & N;
		if (!CanRead(N, 1)) return *this;
		if (bLoading) V.resize(N);
		if (N) Raw(V.data(), N);
		return *this;
	}
	template <class T> FSaveArchive& operator&(std::vector<T>& V)
	{
		uint32_t N = static_cast<uint32_t>(V.size());
		*this & N;
		if (!CanRead(N, 1)) return *this; // bozuk dosyada dev boyut ayırma
		if (bLoading) { V.clear(); V.resize(N); }
		for (T& E : V) { *this & E; if (bError) break; }
		return *this;
	}
	template <class T, size_t N> FSaveArchive& operator&(std::array<T, N>& V)
	{
		for (T& E : V) *this & E;
		return *this;
	}
	// Sonradan büyüyen dizi: eski kayıtta yalnızca ilk OldN öğe vardır, kalanlar yeni oyundaki değerinde kalır
	template <class T, size_t N> FSaveArchive& Grown(std::array<T, N>& V, size_t OldN, uint32_t Since)
	{
		const size_t Count = bLoading && Version < Since ? OldN : N;
		for (size_t I = 0; I < Count; ++I) *this & V[I];
		return *this;
	}
	FSaveArchive& operator&(FVec2& V) { return *this & V.X & V.Y; }

private:
	void Raw(void* P, size_t N)
	{
		if (bLoading)
		{
			if (bError || N > Buffer.size() - Pos) { bError = true; std::memset(P, 0, N); return; }
			std::memcpy(P, Buffer.data() + Pos, N);
			Pos += N;
		}
		else
		{
			const uint8_t* B = static_cast<const uint8_t*>(P);
			Buffer.insert(Buffer.end(), B, B + N);
		}
	}
	bool CanRead(uint32_t Count, size_t MinElemSize)
	{
		if (bLoading && (bError || Count * MinElemSize > Buffer.size() - Pos)) { bError = true; return false; }
		return true;
	}
	std::vector<uint8_t> Buffer;
	size_t Pos = 0;
	uint32_t Version = 0;
	bool bLoading = false;
	bool bError = false;
};
} // namespace Kofte
