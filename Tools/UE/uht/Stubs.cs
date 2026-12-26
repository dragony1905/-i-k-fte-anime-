using System;
using EpicGames.Core;
namespace JetBrains.Annotations
{
	[AttributeUsage(AttributeTargets.All, AllowMultiple = true)] public sealed class StringFormatMethodAttribute : Attribute { public StringFormatMethodAttribute(string n) { } }
}
namespace UnrealBuildBase
{
	public class FileItem { public DateTime LastWriteTimeUtc; public static FileItem GetItemByFileReference(FileReference f) => new FileItem { LastWriteTimeUtc = System.IO.File.GetLastWriteTimeUtc(f.FullName) }; }
	public static class Unreal
	{
		public static readonly DirectoryReference RootDirectory = new DirectoryReference(Environment.GetEnvironmentVariable("UE_ROOT")!);
		public static readonly DirectoryReference EngineDirectory = DirectoryReference.Combine(RootDirectory, "Engine");
	}
}
namespace EpicGames.Core
{
	// Yalnız yerel denetim için: gerçek derlemede motorun kendi BLAKE3 özeti kullanılır.
	public readonly struct IoHash : IEquatable<IoHash>
	{
		private readonly ulong _a, _b; private readonly uint _c;
		public IoHash(ulong a, ulong b, uint c) { _a = a; _b = b; _c = c; }
		public static readonly IoHash Zero = new(0, 0, 0);
		public static IoHash Compute(ReadOnlySpan<byte> d) { Span<byte> h = stackalloc byte[20]; System.Security.Cryptography.SHA1.HashData(d, h); return new(BitConverter.ToUInt64(h), BitConverter.ToUInt64(h[8..]), BitConverter.ToUInt32(h[16..])); }
		public static IoHash Compute(string s) => Compute(System.Text.Encoding.UTF8.GetBytes(s));
		public static IoHash Compute(ReadOnlySpan<char> s) { byte[] b = new byte[System.Text.Encoding.UTF8.GetByteCount(s)]; System.Text.Encoding.UTF8.GetBytes(s, b); return Compute(b); }
		public static IoHash Compute<T>(ReadOnlySpan<T> s) where T : unmanaged => Compute(System.Runtime.InteropServices.MemoryMarshal.AsBytes(s));
		public static IoHash Compute<T>(Span<T> s) where T : unmanaged => Compute<T>((ReadOnlySpan<T>)s);
		public static explicit operator uint(IoHash h) => h._c;
		public static IoHash Combine(IoHash x, IoHash y) => Compute(x.ToString() + y.ToString());
		public bool Equals(IoHash o) => _a == o._a && _b == o._b && _c == o._c;
		public override bool Equals(object? o) => o is IoHash h && Equals(h);
		public override int GetHashCode() => _a.GetHashCode();
		public static bool operator ==(IoHash x, IoHash y) => x.Equals(y);
		public static bool operator !=(IoHash x, IoHash y) => !x.Equals(y);
		public override string ToString() => $"{_a:x16}{_b:x16}{_c:x8}";
		public byte[] ToByteArray() { byte[] r = new byte[20]; BitConverter.TryWriteBytes(r, _a); BitConverter.TryWriteBytes(r.AsSpan(8), _b); BitConverter.TryWriteBytes(r.AsSpan(16), _c); return r; }
	}
}
