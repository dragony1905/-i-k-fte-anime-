import re,subprocess,sys
s=open('/home/claude/oyun/Source/CigKofteciSimulatorEditor/KofteMaterials.cpp',encoding='utf-8').read()
def raw(name):
    m=re.search(r'const TCHAR\* '+name+r' = TEXT\(R"\((.*?)\)"\);',s,re.S); return m.group(1)
room,refl,street=raw('RoomCode'),raw('ReflectCode'),raw('StreetCode')
colour="float3 vc = pow(max(VC.rgb, 0.0001), 2.2);\nfloat3 c = BC.rgb * Base.rgb * lerp(float3(1,1,1), vc, UseVc);\n"
def block(title):
    i=s.index('G.Hlsl(TEXT("'+title+'")'); j=s.index('CMOT_Float3',i); return s[i:j]
def body(b):
    parts=re.findall(r'TEXT\(R"\((.*?)\)"\)|FString\((\w+)\)|\+ (StreetCode)\b',b,re.S); out=[]
    for a,f,t in parts: out.append(a if a else {'RoomCode':room,'ReflectCode':refl,'StreetCode':street}[f or t])
    return ''.join(out)
F4="VC Base Room VSky VLamp SunCol SunDr Horizon Zenith".split(); F3="BC N ORM WP RN WN Cam".split(); F1="UseVc RoughK MetalK NormalK Wet Wetness Puddle Rain T Vol LampOn Night Expo Opacity SpecK Rough_in".split()
glob="struct FP{float4x4 TangentToWorld;}; static FP Parameters;\nTexture2D Mirror; SamplerState MirrorSampler;\n#define BRANCH [branch]\ncbuffer B{"+''.join(f"float4 {n};" for n in F4)+''.join(f"float3 {n};" for n in F3)+''.join(f"float {n};" for n in F1)+"};\n"
for title,outs in (("Yüzey","out float Rough, out float Metal, out float Ao, out float3 Normal, out float3 Glow"),("Cam","out float Alpha, out float3 Glow, out float Spec")):
    code=glob+f"float3 Isle({outs})\n{{\n{colour}{body(block(title))}\n}}\n"
    names=[o.split()[-1] for o in outs.split(',')]; types=[o.split()[1] for o in outs.split(',')]
    code+="float4 main() : SV_Target\n{\n"+''.join(f"{t} o_{n};" for t,n in zip(types,names))+f"\nfloat3 r=Isle({','.join('o_'+n for n in names)});\nreturn float4(r + "+' + '.join('o_'+n for n in names)+",1);\n}\n"
    p=f"/tmp/denet_{title}.hlsl"; open(p,'w').write(code)
    r=subprocess.run(['glslangValidator','-D','-V','-S','frag','-e','main',p,'-o','/tmp/denet.spv'],capture_output=True,text=True); print(title,'rc',r.returncode, r.stdout[-900:] if r.returncode else 'tamam')
