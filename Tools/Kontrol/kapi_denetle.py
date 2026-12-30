#!/usr/bin/env python3
"""Kapı denetimi: oyuncunun gövdesi, mahalledeki bir binanın görünen kapısının ya da duvarının içinden geçebiliyor mu?
Binaların çarpışma kutuları üstünde sokaktan yürünebilen her yer taranır; önden bakınca ilk görünen yüzeyin 35 cm'den fazla arkasına geçilebiliyorsa hata.
Kullanım: python3 Tools/Kontrol/kapi_denetle.py   (numpy, embreex)
"""
import struct,json,math,glob,os,sys,numpy as np
from collections import deque
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../'); r=.24; C=.05
n=json.load(open(R+'Content/Data/neighborhood_layout.json'))
X0,Y0,X1,Y1=-47,-18,47,41; W,H=int((X1-X0)/C),int((Y1-Y0)/C); S=np.zeros((H,W),bool); gx=X0+(np.arange(W)+.5)*C; gy=Y0+(np.arange(H)+.5)*C
B=[]
def put(b,at,yaw,size,y0):
    a=math.radians(yaw); c,s=math.cos(a),math.sin(a); cx=at[0]+c*b['at'][0]-s*b['at'][1]; cy=at[1]+s*b['at'][0]+c*b['at'][1]; z=at[2]+b['at'][2]
    if z+size[2]/2<.55 or z-size[2]/2>1.75: return
    t=a+math.radians(b.get('yaw',0)); d=math.hypot(size[0],size[1])/2+r; i0,i1=int((cx-d-X0)/C),int((cx+d-X0)/C)+1; j0,j1=int((cy-d-Y0)/C),int((cy+d-Y0)/C)+1
    i0,j0=max(i0,0),max(j0,0); x=gx[i0:i1][None]-cx; y=gy[j0:j1][:,None]-cy; u=np.abs(x*math.cos(t)+y*math.sin(t))-size[0]/2; v=np.abs(-x*math.sin(t)+y*math.cos(t))-size[1]/2
    S[j0:j1,i0:i1]|=np.hypot(np.maximum(u,0),np.maximum(v,0))<r
for i in n['instances']:
    if not i['mesh'].startswith('SM_Bld'): continue
    d=json.load(open(R+'RawAssets/manifest/'+i['mesh']+'.json')); B.append((i,d))
    for b in d['collision_boxes']: put(b,i['at'],i.get('yaw',0),b['size'],0)
seen=np.zeros_like(S); q=deque([(int((0-Y0)/C),int((0-X0)/C))]); seen[q[0]]=1
while q:
    j,i=q.popleft()
    for a,b in((j+1,i),(j-1,i),(j,i+1),(j,i-1)):
        if 0<=a<H and 0<=b<W and not S[a,b] and not seen[a,b]: seen[a,b]=1; q.append((a,b))
FILES={os.path.basename(p)[:-4]:p for p in glob.glob(R+'/RawAssets/Meshes/**/*.glb',recursive=True)}
_c={}
def load(name):
    if name in _c: return _c[name]
    b=open(FILES[name],'rb').read(); l=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+l]); d=b[28+l:]
    def acc(i):
        a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; w={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        t={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']]
        return np.frombuffer(d,t,a['count']*w,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,w)
    out=[]
    for n in j['nodes']:
        if 'mesh' not in n: continue
        for p in j['meshes'][n['mesh']]['primitives']:
            m=j['materials'][p['material']]['name']; v=acc(p['attributes']['POSITION']).astype(np.float64); v=np.stack([v[:,0],-v[:,2],v[:,1]],1)
            nn=acc(p['attributes']['NORMAL']).astype(np.float64); nn=np.stack([nn[:,0],-nn[:,2],nn[:,1]],1)
            out.append((m,v,nn,acc(p['indices'])[:,0].astype(np.int64)))
    _c[name]=out; return out
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
bad=0
for i,d in B:
    T=np.concatenate([v[ix].reshape(-1,3,3) for m,v,nn,ix in load(i['mesh'])]).astype('f4'); s=rs.EmbreeScene(); TriangleMesh(s,T); a=math.radians(i.get('yaw',0))
    w=d['dimensions_m'][0]/2; row=[]
    for lx in np.arange(-w+.3,w-.2,.2):
        o=np.array([[lx,-9,z] for z in(.6,1.2,1.6)],'f4'); h=s.run(o,np.repeat(np.array([[0,1,0]],'f4'),3,0),query='INTERSECT',output=1); y=(-9+h['tfar']).min()
        # girilen derinlik
        ly=np.arange(-6,4,.05); X=i['at'][0]+math.cos(a)*lx-math.sin(a)*ly; Y=i['at'][1]+math.sin(a)*lx+math.cos(a)*ly; J=((Y-Y0)/C).astype(int); K=((X-X0)/C).astype(int); ok=(J>=0)&(J<H)&(K>=0)&(K<W); v=np.zeros(len(ly),bool); v[ok]=seen[J[ok],K[ok]]
        # kapsülün önü: merkez + 0.2; dıştan kesintisiz
        e=np.nonzero(~v)[0]; st=np.nonzero(v)[0]; 
        if not len(st): continue
        k=st[0]
        while k+1<len(v) and v[k+1]: k+=1
        reach=ly[k]+.2
        if reach>y+.35: row.append((round(float(lx),1),round(float(y),2),round(float(reach),2)))
    if any(abs(row[q+2][0]-row[q][0])<.45 for q in range(len(row)-2)) and i['mesh']!='SM_BldStation': bad+=1; print('SORUN',i['mesh'],'kapıdan geçiliyor (x, görünen yüzey, ulaşılan):',row)
print('KAPI DENETİMİ:','temiz' if not bad else f'{bad} bina'); sys.exit(1 if bad else 0)
