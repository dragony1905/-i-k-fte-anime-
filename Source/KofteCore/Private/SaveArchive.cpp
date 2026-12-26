#include "Kofte/SaveArchive.h"

namespace Kofte
{
uint32_t Crc32(const uint8_t* Data, size_t Size)
{
	uint32_t C = 0xFFFFFFFFu;
	for (size_t I = 0; I < Size; ++I)
	{
		C ^= Data[I];
		for (int K = 0; K < 8; ++K) C = (C >> 1) ^ (0xEDB88320u & (0u - (C & 1u)));
	}
	return ~C;
}
} // namespace Kofte
