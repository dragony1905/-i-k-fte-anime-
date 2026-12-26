using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using EpicGames.Core;
using EpicGames.UHT.Tables;
using EpicGames.UHT.Tokenizer;
using EpicGames.UHT.Types;
using EpicGames.UHT.Utils;
using Microsoft.Extensions.Logging;

class Ini
{
	readonly Dictionary<(string, string), List<string>> _v = new();
	public void Read(string path)
	{
		if (!File.Exists(path)) return;
		string sec = "";
		foreach (string raw in File.ReadLines(path))
		{
			string l = raw.Trim();
			if (l.Length == 0 || l[0] == ';') continue;
			if (l[0] == '[') { sec = l.Trim('[', ']'); continue; }
			int e = l.IndexOf('='); if (e < 0) continue;
			string k = l[..e].Trim(), v = l[(e + 1)..].Trim(); char op = k[0];
			if ("+-.!".Contains(op)) k = k[1..];
			var key = (sec.ToLowerInvariant(), k.ToLowerInvariant());
			if (!_v.TryGetValue(key, out var list)) _v[key] = list = new();
			if (v.Length > 1 && v[0] == '"' && v[^1] == '"') v = Regex.Unescape(v[1..^1]);
			if (op == '-') list.Remove(v); else if (op == '!') list.Clear(); else { if (!"+.".Contains(op)) list.Clear(); list.Add(v); }
		}
	}
	public List<string> All(string s, string k) => _v.TryGetValue((s.ToLowerInvariant(), k.ToLowerInvariant()), out var l) ? l : new();
	public string? One(string s, string k) { var l = All(s, k); return l.Count > 0 ? l[^1] : null; }
}

class Cfg : IUhtConfig
{
	readonly Ini _i;
	readonly Dictionary<StringView, StringView> _types = new();
	readonly Dictionary<string, string> _meta = new();
	readonly HashSet<StringView> _units, _t;
	readonly List<StringView> _del;
	const string S = "UnrealHeaderTool";
	public Cfg(Ini i)
	{
		_i = i;
		foreach (string l in i.All(S, "TypeRedirects")) { var m = Regex.Match(l, "OldType=\"([^\"]*)\".*NewType=\"([^\"]*)\""); if (m.Success) _types[m.Groups[1].Value] = m.Groups[2].Value; }
		foreach (string l in i.All("CoreUObject.Metadata", "MetadataRedirects")) { var m = Regex.Match(l, "OldKey=\"?([^\",)]*)\"?.*NewKey=\"?([^\",)]*)\"?"); if (m.Success) _meta[m.Groups[1].Value] = m.Groups[2].Value; }
		_units = new(i.All(S, "Units").Select(x => new StringView(x)), StringViewComparer.OrdinalIgnoreCase);
		_t = new(i.All(S, "StructsWithTPrefix").Select(x => new StringView(x)), StringViewComparer.Ordinal);
		_del = i.All(S, "DelegateParameterCountStrings").Select(x => new StringView(x)).ToList();
		foreach (string n in new[] { "None", "Strict" }) _docs[n] = new UhtDocumentationPolicy();
	}
	UhtIssueBehavior B(string k) => Enum.TryParse(_i.One(S, k) ?? "", out UhtIssueBehavior v) ? v : UhtIssueBehavior.AllowSilently;
	readonly Dictionary<string, UhtDocumentationPolicy> _docs = new();
	public EGeneratedCodeVersion DefaultGeneratedCodeVersion => Enum.TryParse(_i.One(S, "DefaultGeneratedCodeVersion") ?? "", out EGeneratedCodeVersion v) ? v : EGeneratedCodeVersion.V1;
	public UhtIssueBehaviorSet NativePointerMemberBehavior => new(B("EngineNativePointerMemberBehavior"), B("EnginePluginNativePointerMemberBehavior"), B("NonEngineNativePointerMemberBehavior"));
	public UhtIssueBehaviorSet ObjectPtrMemberBehavior => new(B("EngineObjectPtrMemberBehavior"), B("EnginePluginObjectPtrMemberBehavior"), B("NonEngineObjectPtrMemberBehavior"));
	public UhtIssueBehaviorSet MissingGeneratedHeaderIncludeBehavior => new(B("EngineMissingGeneratedHeaderIncludeBehavior"), B("NonEngineMissingGeneratedHeaderIncludeBehavior"));
	public UhtIssueBehaviorSet EnumUnderlyingTypeNotSet => new(B("EngineEnumUnderlyingTypeNotSet"), B("NonEngineEnumUnderlyingTypeNotSet"));
	public bool ShowDeprecations => false;
	public bool AreRigVMUObjectPropertiesEnabled => (_i.One(S, "AreRigVMUObjectPropertiesEnabled") ?? "").ToLower() == "true";
	public bool AreRigVMUInterfacePropertiesEnabled => (_i.One(S, "AreRigVMUInterfacePropertiesEnabled") ?? "").ToLower() == "true";
	public IReadOnlyDictionary<string, UhtDocumentationPolicy> DocumentationPolicies => _docs;
	public string ValkyrieDevelopmentStatusKey => "Valkyrie_DevelopmentStatus";
	public string ValkyrieDevelopmentStatusValueExperimental => "Experimental";
	public string ValkyrieDeprecationStatusKey => "Valkyrie_DeprecationStatus";
	public string ValkyrieDeprecationStatusValueDeprecated => "Deprecated";
	public string DefaultDocumentationPolicy => "";
	public void RedirectTypeIdentifier(ref UhtToken t) { if (_types.TryGetValue(t.Value, out StringView r)) t.Value = r; }
	public bool RedirectMetaDataKey(string key, out string n) { if (_meta.TryGetValue(key, out string? r)) { n = r; return key != n; } n = key; return false; }
	public bool IsValidUnits(StringView u) => _units.Contains(u);
	public bool IsStructWithTPrefix(StringView n) => _t.Contains(n);
	public int FindDelegateParameterCount(StringView m) { for (int x = 0; x < _del.Count; ++x) if (m.Span.Contains(_del[x].Span, StringComparison.Ordinal)) return x; return -1; }
	public StringView GetDelegateParameterCountString(int x) => x >= 0 ? _del[x] : "";
	public bool IsExporterEnabled(string n) => (_i.One(S, n) ?? "").ToLower() == "true";
	public void Write(IMemoryWriter w) { }
}

class ConsoleLog : ILogger
{
	public IDisposable? BeginScope<T>(T s) where T : notnull => null;
	public bool IsEnabled(LogLevel l) => l >= LogLevel.Information;
	public void Log<T>(LogLevel l, EventId id, T s, Exception? e, Func<T, Exception?, string> f) { if (IsEnabled(l)) Console.WriteLine((l >= LogLevel.Error ? "HATA " : l == LogLevel.Warning ? "UYARI " : "") + f(s, e)); }
}

class P
{
	static int Main(string[] a) // uht <manifest.json> [proje dosyası]
	{
		string engine = UnrealBuildBase.Unreal.EngineDirectory.FullName;
		Ini ini = new();
		ini.Read(Path.Combine(engine, "Config/BaseEngine.ini"));
		ini.Read(Path.Combine(engine, "Programs/UnrealHeaderTool/Config/DefaultEngine.ini"));
		UhtTables tables = new();
		UhtSession s = new(new ConsoleLog())
		{
			Tables = tables, Config = new Cfg(ini), FileManager = new UhtStdFileManager(), EngineDirectory = engine,
			ProjectFile = a.Length > 1 ? a[1] : null, ProjectDirectory = a.Length > 1 ? Path.GetDirectoryName(a[1]) : null,
			ReferenceDirectory = "/tmp/uhtref", VerifyDirectory = "/tmp/uhtver", GoWide = true,
		};
		var t = System.Diagnostics.Stopwatch.StartNew();
		s.Run(a[0], new CommandLineArguments(Array.Empty<string>()));
		s.LogMessages();
		Console.WriteLine($"UHT {(s.HasErrors ? "BAŞARISIZ" : "tamam")}: {s.FilesRead.Count} dosya okundu, {s.FilesWritten.Count} dosya yazıldı, {t.Elapsed.TotalSeconds:F1} sn");
		return s.HasErrors ? 1 : 0;
	}
}
