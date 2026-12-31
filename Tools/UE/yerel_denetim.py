"""Unreal'ı derlemeden, UE 5.9'un GERÇEK başlıklarına karşı denetim (ARM/Linux'ta da çalışır).

1) UHT: Epic'in EpicGames.UHT kaynağı yerel klondan derlenir ve bütün motor + oyun başlıkları işlenir.
2) clang -fsyntax-only: oyun modülleri gerçek motor başlıkları ve üretilen *.generated.h dosyalarıyla sınanır.
Bağlama (link) yapılmaz; tam derleme GitHub Actions'tadır (.github/workflows/ue5-*.yml).

Kullanım: UE_ROOT=/yol/UnrealEngine python3 Tools/UE/yerel_denetim.py [uht|derle] [dosya süzgeci]
"""
import concurrent.futures as cf, json, os, re, subprocess, sys

PROJ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
UE = os.environ.get("UE_ROOT", "/home/claude/unrealengine/unrealengine")
OUT = os.environ.get("UHT_OUT", "/home/claude/uhtout")
UHT = os.environ.get("UHT_DLL", "/home/claude/uht/bin/Release/net10.0/uht.dll")
E = UE + "/Engine"
ROOTS = [(E + "/Source/Runtime", "EngineRuntime"), (E + "/Source/Developer", "EngineDeveloper"), (E + "/Source/Editor", "EngineEditor"),
         (E + "/Plugins/EnhancedInput", "EngineRuntime"), (E + "/Plugins/Runtime/ProceduralMeshComponent", "EngineRuntime"),
         (PROJ + "/Source", "GameRuntime")]


def modules():
    r = {}
    for root, typ in ROOTS:
        for d, _, fs in os.walk(root):
            for f in fs:
                if f.endswith(".Build.cs") and f != "InputBlueprintNodes.Build.cs":
                    n = f[:-9]
                    r.setdefault(n, dict(name=n, dir=d, type="GameEditor" if n.endswith("SimulatorEditor") else typ, ns=typ.startswith("Engine")))
    return r


def headers(m, mods):
    subs = [o["dir"] + "/" for o in mods.values() if o["dir"].startswith(m["dir"] + "/")]
    r = dict(ClassesHeaders=[], PublicHeaders=[], InternalHeaders=[], PrivateHeaders=[])
    for d, _, fs in os.walk(m["dir"]):
        if any((d + "/").startswith(s) for s in subs):
            continue
        for f in sorted(fs):
            if not f.endswith(".h"):
                continue
            p = os.path.join(d, f)
            t = open(p, encoding="utf-8", errors="replace").read()
            if f'#include "{f[:-2]}.generated.h"' not in t and not re.search(r"^\s*#include\s+\S*%s\.generated\.h" % re.escape(f[:-2]), t, re.M):
                continue
            top = os.path.relpath(p, m["dir"]).split("/")[0]
            r[{"Classes": "ClassesHeaders", "Public": "PublicHeaders", "Internal": "InternalHeaders", "Private": "PrivateHeaders"}.get(top, "PublicHeaders")].append(p)
    return r


def manifest(mods):
    L = []
    for n, m in sorted(mods.items()):
        h = headers(m, mods)
        if not any(h.values()):
            continue
        o = f"{OUT}/{n}/UHT"
        os.makedirs(o, exist_ok=True)
        m["gen"] = o
        L.append(dict(Name=n, ModuleType=m["type"], OverrideModuleType="None", BaseDirectory=m["dir"], IncludePaths=[m["dir"]] + [m["dir"] + s for s in ("/Classes", "/Public", "/Internal", "/Private") if os.path.isdir(m["dir"] + s)],
                      OutputDirectory=o, **h, PublicDefines=[], ModuleDependencies=[], GeneratedCPPFilenameBase=f"{o}/{n}.gen", SaveExportedHeaders=True, AllowUETypesInNamespaces=m["ns"], MinimizeGeneratedIncludes=n == "CoreUObject", UHTGeneratedCodeVersion="None"))
    p = OUT + "/manifest.json"
    json.dump(dict(IsGameTarget=True, RootLocalPath=UE, TargetName="CigKofteciSimulatorEditor", ExternalDependenciesFile=OUT + "/deps", Modules=L, UhtPlugins=[]), open(p, "w"))
    print(len(L), "modül,", sum(len(x[k]) for x in L for k in ("ClassesHeaders", "PublicHeaders", "InternalHeaders", "PrivateHeaders")), "yansımalı başlık")
    return p


def run_uht():
    p = manifest(modules())
    return subprocess.run(["dotnet", UHT, p, PROJ + "/CigKofteciSimulator.uproject"], env=dict(os.environ, UE_ROOT=UE, DOTNET_gcServer="0")).returncode


DEFS = """__UNREAL__ UNICODE _UNICODE IS_PROGRAM=0 IS_MONOLITHIC=0 UE_EDITOR=1 WITH_EDITOR=1 WITH_EDITORONLY_DATA=1 WITH_ENGINE=1 WITH_COREUOBJECT=1 WITH_APPLICATION_CORE=1
WITH_PLUGIN_SUPPORT=1 WITH_UNREAL_DEVELOPER_TOOLS=1 WITH_UNREAL_TARGET_DEVELOPER_TOOLS=1 WITH_SERVER_CODE=1 WITH_CLIENT_CODE=1 WITH_PUSH_MODEL=0 WITH_CEF3=0 WITH_LIVE_CODING=0 WITH_CPP_MODULES=0
WITH_PERFCOUNTERS=0 WITH_FIXED_TIME_STEP_SUPPORT=1 WITH_CPP_COROUTINES=0 WITH_PROCESS_PRIORITY_CONTROL=0 WITH_LOGGING_TO_MEMORY=0 WITH_VERSE_VM=0 WITH_VERSE_BPVM=1 WITH_VERSE=1 WITH_LOW_LEVEL_TESTS=0 WITH_TESTS=1
WITH_DEV_AUTOMATION_TESTS=1 WITH_PERF_AUTOMATION_TESTS=1 WITH_EXTENDED_TLS=1 WITH_HOT_RELOAD=1 WITH_ACCESSIBILITY=1 WITH_IOSTORE_IN_EDITOR=1 WITH_MULTI_VIEW_SLATE_WINDOW_SUPPORT=1 UE_BUILD_DEVELOPMENT=1 UE_BUILD_MINIMAL=0
UE_WARNINGS_AS_ERRORS=0 UE_WITH_DEBUG_INFO=1 UE_TRACE_ENABLED=1 UE_TRACE_FORCE_ENABLED=0 UE_TRACE_ASSERT_FMT=checkf UE_USE_VERSE_PATHS=1 UE_WITH_CONSTINIT_UOBJECT=0 UE_FNAME_OUTLINE_NUMBER=0 UE_MERGED_MODULES=0
UE_ALLOW_EXEC_COMMANDS_IN_SHIPPING=1 UE_ALLOW_ENGINE_STDIO_OUTPUT=1 UE_USE_COMPACT_SET_AS_DEFAULT=0 UE_USE_SPARSE_SET_STRICT_MODE=0 UE_DEFINE_FORCEINLINE_HINT_TO_INLINE=0 UE_VFS_PATHS=\\"\\"
USE_CHECKS_IN_SHIPPING=0 USE_LOGGING_IN_SHIPPING=0 USE_STATS_WITHOUT_ENGINE=0 USE_MALLOC_PROFILER=0 USE_CACHE_FREED_OS_ALLOCS=1 USE_ESTIMATED_UTCNOW=0 USE_UTF8_TCHARS=0 USE_VORBIS_FOR_STREAMING=1 USE_XMA2_FOR_STREAMING=1
ALLOW_CONSOLE_IN_SHIPPING=0 ALLOW_PROFILEGPU_IN_TEST=0 ALLOW_PROFILEGPU_IN_SHIPPING=0 ENABLE_PGO_PROFILE=0 SUPPRESS_MONOLITHIC_HEADER_WARNINGS=1 RHI_RAYTRACING=1 INT64_T_TYPES_NOT_LONG_LONG=1
LINUX=1 PLATFORM_LINUX=1 PLATFORM_UNIX=1 PLATFORM_LINUXARM64=1 UE_PLATFORM_LINUX=1 UE_PLATFORM_UNIX=1 PLATFORM_SUPPORTS_JEMALLOC=1 OVERRIDE_PLATFORM_HEADER_NAME=Linux UBT_COMPILED_PLATFORM=Linux UBT_COMPILED_TARGET=Editor
UE_APP_NAME=\\"UnrealEditor\\" UE_ENGINE_DIRECTORY=\\"../\\" UE_PROJECT_NAME=CigKofteciSimulator UE_TARGET_NAME=CigKofteciSimulatorEditor UBT_MODULE_MANIFEST=\\"a\\" UBT_MODULE_MANIFEST_DEBUGGAME=\\"a\\"
UE_IS_ENGINE_MODULE=0 UE_VALIDATE_FORMAT_STRINGS=1 UE_VALIDATE_INTERNAL_API=0 UE_VALIDATE_EXPERIMENTAL_API=0 UE_DEPRECATED_FORGAME=UE_DEPRECATED UE_DEPRECATED_FORENGINE=UE_DEPRECATED
UE_ENABLE_ICU=1 WITH_CHAOS_VISUAL_DEBUGGER=1 WITH_AUTOMATION_WORKER=1 WITH_MGPU=1 PLATFORM_MAX_NUM_TLS_SLOTS=1024 PLATFORM_MAX_NUM_THREADS_WITH_TLS_SLOTS=512 WITH_VMTUNE=0 WITH_SUPERLUMINAL_PROFILER=0 WITH_TRANSACTIONAL_MEMORY=0 USE_NETWORK_PROFILER=1 WITH_UMG_EDITOR=1 WITH_STATETREE_DEBUGGER=0""".split()
if os.uname().machine != "aarch64": DEFS = [d.replace("PLATFORM_LINUXARM64=1", "PLATFORM_LINUXARM64=0") for d in DEFS]  # denetim bulutta x86 makinede de çalışır


# Paketlenen oyun (Shipping, düzenleyicisiz): yalnızca düzenleyicide var olan üyelerin kullanımı burada yakalanır
GAME = dict(IS_MONOLITHIC=1, UE_EDITOR=0, WITH_EDITOR=0, WITH_EDITORONLY_DATA=0, WITH_UNREAL_DEVELOPER_TOOLS=0, WITH_UNREAL_TARGET_DEVELOPER_TOOLS=0, WITH_TESTS=0, WITH_DEV_AUTOMATION_TESTS=0, WITH_PERF_AUTOMATION_TESTS=0,
            WITH_HOT_RELOAD=0, WITH_IOSTORE_IN_EDITOR=0, UE_BUILD_DEVELOPMENT=0, UE_BUILD_SHIPPING=1, UE_TRACE_ENABLED=0, UBT_COMPILED_TARGET="Game", UE_TARGET_NAME="CigKofteciSimulator", WITH_CHAOS_VISUAL_DEBUGGER=0, WITH_AUTOMATION_WORKER=0, WITH_UMG_EDITOR=0)


def rsp(mods, name, game=False):
    editor = name.endswith("Editor")
    inc, api = [], []
    for n, m in sorted(mods.items()):
        api += [f"-D{n.upper()}_API=" + ("" if game or "/Engine/" in m["dir"] else "DLLEXPORT" if n == name else "DLLIMPORT"), f"-D{n.upper()}_NON_ATTRIBUTED_API="]
        dev = "/Source/Developer" in m["dir"] or "/Source/Editor" in m["dir"]
        if dev and not editor and n not in ("TargetPlatform", "TextureBuildUtilities", "DerivedDataCache", "DesktopPlatform", "DeveloperToolSettings", "AssetTools", "AnimationDataController", "MeshBuilder", "ToolMenus", "ToolWidgets", "UnrealEd", "EditorSubsystem"):
            continue
        inc += [m["dir"] + s for s in ("/Public", "/Classes", "/Internal") if os.path.isdir(m["dir"] + s)]
        g = f"{OUT}/{n}/UHT"
        if os.path.isdir(g):
            inc.append(g)
    inc += [mods[name]["dir"], mods[name]["dir"] + "/Private", E + "/Source/Runtime", E + "/Source", E + "/Source/Runtime/Launch/Resources", E + "/Shaders/Shared", E + "/Shaders/Public"]
    tp = E + "/Source/ThirdParty"
    inc += [d for d in (tp + "/AtomicQueue", tp + "/GuidelinesSupportLibrary/GSL-1144/include", tp + "/Eigen") if os.path.isdir(d)]
    if editor:
        inc.append(mods["CigKofteciSimulator"]["dir"])
        inc += [E + "/Source/Editor", E + "/Source/Developer"]
    f = f"{OUT}/{name}{'.oyun' if game else ''}.rsp"
    defs = DEFS if not game else [d for d in DEFS if d.split("=")[0] not in GAME] + [f"{k}={v}" for k, v in GAME.items()]
    flags = ["-std=c++20", "-fsyntax-only", "-fno-rtti", "-fno-exceptions", "-fms-extensions", "-fsigned-char", "-fno-delete-null-pointer-checks", "-Wall", "-Wno-everything" if False else "-Wshadow",
             "-Wno-unused-local-typedef", "-Wno-switch", "-Wno-unknown-pragmas", "-Wno-unknown-warning-option", "-Wno-invalid-offsetof", "-Wno-gnu-string-literal-operator-template", "-Wno-inconsistent-missing-override",
             "-Wno-undefined-bool-conversion", "-Wno-tautological-compare", "-Wno-deprecated-declarations", "-Wno-unused-function", "-Wno-unused-variable", "-ferror-limit=60", "-fno-caret-diagnostics" if False else "-fdiagnostics-color=never",
             "-DIMPLEMENT_ENCRYPTION_KEY_REGISTRATION()=", "-DIMPLEMENT_SIGNING_KEY_REGISTRATION()=", f'-DUE_MODULE_NAME=\\"{name}\\"', '-DUE_PLUGIN_NAME=\\"\\"']
    # motor başlıklarındaki uyarılar bizi ilgilendirmez: -isystem
    text = "\n".join(flags + ["-D" + d for d in defs] + api + [f"-isystem {i}" if i.startswith(UE) or i.startswith(OUT) else f"-I{i}" for i in inc])
    if game:
        open(f, "w").write(text); return f
    old = open(f).read() if os.path.exists(f) else ""
    if old != text or not os.path.exists(f"{OUT}/{name}.stamp"):
        open(f, "w").write(text)
        open(f"{OUT}/{name}.pchrsp", "w").write(text.replace("-fsyntax-only\n", ""))
        open(f"{OUT}/{name}.stamp", "w").write("x")
    return f


def compile_all(flt=""):
    mods = modules()
    jobs = []
    for n in ("KofteCore", "CigKofteciSimulator", "CigKofteciSimulatorEditor"):
        r = rsp(mods, n)
        for d, _, fs in os.walk(mods[n]["dir"]):
            jobs += [(n, r, os.path.join(d, f)) for f in sorted(fs) if f.endswith(".cpp") and any(x in os.path.join(d, f) for x in flt.split("|"))]

    # Motorun ortak ön derlenmiş başlığı (UBT de oyun modüllerinde bunu kullanır)
    pch = {}
    for n, h in (("CigKofteciSimulator", "Runtime/Engine/Public/EngineSharedPCH.h"), ("CigKofteciSimulatorEditor", "Editor/UnrealEd/Public/UnrealEdSharedPCH.h")):
        if any(j[0] == n for j in jobs):
            pch[n] = f"{OUT}/{n}.pch"
            src = f"{E}/Source/{h}"
            if not os.path.exists(pch[n]) or os.path.getmtime(pch[n]) < os.path.getmtime(f"{OUT}/{n}.stamp"):
                p = subprocess.run(["clang++", f"@{OUT}/{n}.pchrsp", "-x", "c++-header", src, "-o", pch[n]], capture_output=True, text=True)
                if p.returncode:
                    print("PCH", n, "\n".join(l for l in p.stderr.split("\n") if "error" in l)[:5000])
                    return 1

    def one(j):
        p = subprocess.run(["clang++", "@" + j[1]] + (["-include-pch", pch[j[0]]] if j[0] in pch else []) + [j[2]], capture_output=True, text=True)
        return j, p.returncode, p.stderr
    bad = 0
    with cf.ThreadPoolExecutor(int(os.environ.get("JOBS", "2"))) as ex:
        for j, rc, err in ex.map(one, jobs):
            bad += rc != 0
            print("GEÇTİ" if rc == 0 else "KALDI", os.path.relpath(j[2], PROJ))
            if err.strip():
                print(err[:6000])
    print(f"{len(jobs)} dosya, {bad} hatalı (UE 5.9 gerçek başlıklarına karşı sözdizimi/tür denetimi)")
    return bad


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else "uht"
    if a == "uht":
        sys.exit(run_uht())
    if a == "tek":  # Unreal'ın "unity" derlemesi gibi: modülün bütün .cpp dosyaları tek birimde (ad çakışması yakalar)
        rc = run_uht(); mods = modules()
        for n in ("CigKofteciSimulator", "CigKofteciSimulatorEditor"):
            fs = sorted(os.path.join(d, f) for d, _, x in os.walk(mods[n]["dir"]) for f in x if f.endswith(".cpp"))
            t = f"{OUT}/{n}.tek.cpp"; open(t, "w").write("".join(f'#include "{f}"\n' for f in fs))
            r = rsp(mods, n); pch = ["-include-pch", f"{OUT}/{n}.pch"] if os.path.exists(f"{OUT}/{n}.pch") else []
            p = subprocess.run(["clang++", "@" + r] + pch + [t], capture_output=True, text=True)
            print("GEÇTİ" if p.returncode == 0 else "KALDI", n, f"{len(fs)} dosya tek birimde"); print(p.stderr[:9000]); rc |= p.returncode
        r = rsp(mods, "CigKofteciSimulator", game=True)
        p = subprocess.run(["clang++", "@" + r, "-include", f"{E}/Source/Runtime/Engine/Public/EngineSharedPCH.h", f"{OUT}/CigKofteciSimulator.tek.cpp"], capture_output=True, text=True)
        print("GEÇTİ" if p.returncode == 0 else "KALDI", "CigKofteciSimulator (paketlenen oyun, Shipping)"); print("\n".join(l for l in p.stderr.split("\n") if "error" in l)[:6000]); rc |= p.returncode
        sys.exit(1 if rc else 0)
    if a == "derle":
        rc = run_uht()
        sys.exit(rc or (1 if compile_all(sys.argv[2] if len(sys.argv) > 2 else "") else 0))
