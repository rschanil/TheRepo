"""Procedural mesh helpers for Blender's bpy module (pip install bpy).
Every helper appends to a Part; call build_all() once at the end to make Blender objects.
Part holds per-vertex colour, per-corner UVs and a material name per face.
"""
import bpy, math, random, numpy as np
from mathutils import Vector as V, Matrix as M, noise
R=random.Random(7); pi=math.pi
def lin(h,j=0):
    h=h.lstrip('#'); k=1+R.uniform(-j,j)
    return tuple(min(1,((int(h[i:i+2],16)/255)**2.2)*k) for i in(0,2,4))+(1.0,)
def ss(a,b,x):
    t=max(0,min(1,(x-a)/(b-a))); return t*t*(3-2*t)
def nz(x,y,z=0,o=4,f=1): return noise.fractal(V((x*f,y*f,z*f)),1.0,2.0,o)
class Part:
    all=[]
    def __init__(s,name,origin=(0,0,0)): s.n=name;s.o=V(origin);s.v=[];s.c=[];s.f=[];s.uv=[];s.m=[];s.sm=[];s.mats=[];Part.all.append(s)
    def mi(s,m):
        if m not in s.mats:s.mats.append(m)
        return s.mats.index(m)
    def add(s,vs,fs,uvs,mat,col,smooth):
        b=len(s.v);k=s.mi(mat);s.v+=[V(v) for v in vs]
        s.c+=col if isinstance(col,list) else [col]*len(vs)
        for f,u in zip(fs,uvs): s.f.append([b+i for i in f]);s.uv.append(u);s.m.append(k);s.sm.append(smooth)
def frame(a,b,up=(0,0,1)):
    a,b=V(a),V(b);x=(b-a).normalized();u=V(up)
    if abs(x.dot(u))>.98:u=V((0,1,0)) if abs(x.y)<.9 else V((1,0,0))
    y=u.cross(x).normalized();z=x.cross(y)
    m=M((x,y,z)).transposed().to_4x4();m.translation=(a+b)/2;return m
def box(p,m,size,mat,col,ch=.012):
    if not isinstance(m,M): m=M.Translation(V(m))
    h=[s/2 for s in size];ch=min(ch,min(h)*.45);vs=[];idx={}
    sg=(-1,1)
    for a in sg:
        for b in sg:
            for c in sg:
                for ax in range(3):
                    q=[a*h[0],b*h[1],c*h[2]]
                    for k in range(3):
                        if k!=ax:q[k]-=(a,b,c)[k]*ch
                    idx[a,b,c,ax]=len(vs);vs.append(V(q))
    fs=[]
    for ax in range(3):
        o=[k for k in range(3) if k!=ax]
        for s in sg:
            f=[]
            for i,j in((-1,-1),(1,-1),(1,1),(-1,1)):
                t=[0,0,0];t[ax]=s;t[o[0]]=i;t[o[1]]=j;f.append(idx[tuple(t)+(ax,)])
            fs.append(f)
        # edges parallel to ax
        for i in sg:
            for j in sg:
                def q(s,k):
                    t=[0,0,0];t[ax]=s;t[o[0]]=i;t[o[1]]=j;return idx[tuple(t)+(k,)]
                fs.append([q(-1,o[0]),q(1,o[0]),q(1,o[1]),q(-1,o[1])])
    for a in sg:
        for b in sg:
            for c in sg:fs.append([idx[a,b,c,k] for k in range(3)])
    L=max(range(3),key=lambda k:size[k]);ou,ov=R.random()*9,R.random()*9;out=[];uv=[]
    for f in fs:
        n=(vs[f[1]]-vs[f[0]]).cross(vs[f[2]]-vs[f[0]]);c=sum((vs[i] for i in f),V())/len(f)
        if n.dot(c)<0:f=f[::-1]
        ax=max(range(3),key=lambda k:abs(n[k]));o=[k for k in range(3) if k!=ax]
        if L in o:o.sort(key=lambda k:k!=L)
        out.append(f);uv.append([(vs[i][o[0]]*.5+ou,vs[i][o[1]]*.5+ov) for i in f])
    p.add([m@v for v in vs],out,uv,mat,col,False)
def plank(p,a,b,w,t,mat='wood',col=None,up=(0,0,1),ch=.012):
    m=frame(a,b,up);box(p,m,((V(b)-V(a)).length,w,t),mat,col or wood(),ch)
WD=['#a37f58','#8f6d4a','#b08d66','#7d5e40','#9a7a5a','#a88a6a']
def wood(j=.18):return lin(R.choice(WD),j)
def tube(p,pts,r,mat='wood',col=None,n=8,cap=True,vs=.5):
    pts=[V(q) for q in pts];N=len(pts);rs=r if isinstance(r,(list,tuple)) else [r]*N
    col=col or wood();vsx=[];up=None;L=0;Ls=[]
    for i,q in enumerate(pts):
        if i:L+=(q-pts[i-1]).length
        Ls.append(L);d=(pts[min(i+1,N-1)]-pts[max(i-1,0)]).normalized()
        if up is None:up=V((0,0,1)) if abs(d.z)<.9 else V((1,0,0))
        x=up.cross(d).normalized();y=d.cross(x);up=y
        for k in range(n):
            a=2*pi*k/n;vsx.append(q+(x*math.cos(a)+y*math.sin(a))*rs[i])
    fs=[];uv=[];o=R.random()*9;w=max(1,round(2*pi*max(rs)*vs*2))*.5
    for i in range(N-1):
        for k in range(n):
            k2=(k+1)%n;fs.append([i*n+k,i*n+k2,(i+1)*n+k2,(i+1)*n+k])
            uv.append([(Ls[i]*vs+o,k/n*w),(Ls[i]*vs+o,(k+1)/n*w),(Ls[i+1]*vs+o,(k+1)/n*w),(Ls[i+1]*vs+o,k/n*w)])
    p.add(vsx,fs,uv,mat,col,True)
    if cap:
        for e,s in((0,-1),(N-1,1)):
            f=list(range(n)) if s>0 else list(range(n))[::-1]
            p.add(vsx[e*n:e*n+n],[f],[[(.5+.1*math.cos(6.28*k/n),.5+.1*math.sin(6.28*k/n)) for k in f]],mat,col,False)
def pole(p,a,b,r=.05,col=None,mat='wood',n=8,wob=.015):
    a,b=V(a),V(b);L=(b-a).length;k=max(2,int(L/.35));pts=[]
    for i in range(k+1):
        q=a.lerp(b,i/k)
        if 0<i<k:q+=V((R.uniform(-wob,wob),R.uniform(-wob,wob),R.uniform(-wob,wob)))
        pts.append(q)
    tube(p,pts,[r*R.uniform(.92,1.08) for _ in pts],mat,col,n)
def bamboo(p,a,b,r=.055):
    a,b=V(a),V(b);L=(b-a).length;k=max(1,round(L/.42));pts=[];rs=[]
    for i in range(k+1):
        for d,q in((-.02,1),(0,1.14),(.02,1)):
            t=i/k+d/L
            if -1e-6<=t<=1+1e-6:pts.append(a.lerp(b,t));rs.append(r*q)
    tube(p,pts,rs,'bamboo',lin(R.choice(['#b5965f','#a98a55','#bfa26c']),.1),10)
def rope(p,a,b,sag=.15,r=.014,n=10,col=None,mat='cloth'):
    a,b=V(a),V(b);pts=[a.lerp(b,i/n)-V((0,0,sag*4*(i/n)*(1-i/n))) for i in range(n+1)]
    tube(p,pts,r,mat,col or lin('#b59a6c'),6,False);return pts
def wrap(p,c,r,d=(0,0,1),n=3):
    c=V(c);d=V(d).normalized()
    for i in range(n):
        q=c+d*(i-(n-1)/2)*.028;tube(p,[q-d*.013,q,q+d*.013],[r,r*1.12,r],'cloth',lin('#c2a778',.1),10)
def lathe(p,m,prof,mat,col,n=16,smooth=True):
    if not isinstance(m,M):m=M.Translation(V(m))
    vs=[];N=len(prof)
    for r,z in prof:
        for k in range(n):a=2*pi*k/n;vs.append(m@V((r*math.cos(a),r*math.sin(a),z)))
    fs=[];uv=[]
    for i in range(N-1):
        for k in range(n):
            k2=(k+1)%n;f=[i*n+k,i*n+k2,(i+1)*n+k2,(i+1)*n+k];fs.append(f)
            uv.append([(prof[i][1]*.8,k/n*2),(prof[i][1]*.8,(k+1)/n*2),(prof[i+1][1]*.8,(k+1)/n*2),(prof[i+1][1]*.8,k/n*2)])
    p.add(vs,fs,uv,mat,col,smooth)
def ell(p,c,r,mat,col,rot=None,n=12,m=8):
    T=M.Translation(V(c))@(rot.to_4x4() if rot else M())@M.Diagonal((*r,1))
    lathe(p,T,[(max(.001,math.sin(pi*i/m)),-math.cos(pi*i/m)) for i in range(m+1)],mat,col,n)
def grid(p,fn,nu,nv,mat,col,uvs=(1,1),smooth=True):
    vs=[];cs=[]
    for i in range(nu+1):
        for j in range(nv+1):
            vs.append(V(fn(i/nu,j/nv)));cs.append(col(i/nu,j/nv,vs[-1]) if callable(col) else col)
    fs=[];uv=[];o=R.random()*5;w=nv+1
    for i in range(nu):
        for j in range(nv):
            fs.append([i*w+j,(i+1)*w+j,(i+1)*w+j+1,i*w+j+1])
            uv.append([(a/nu*uvs[0]+o,b/nv*uvs[1]+o) for a,b in((i,j),(i+1,j),(i+1,j+1),(i,j+1))])
    p.add(vs,fs,uv,mat,cs,smooth)
import bmesh
def rock(p,c,r,col='#8d8a82',sub=4,seed=None,moss=0,bounds=None,rough=.35):  # bounds=(half_x,half_y) flattens rocks at the block edge
    seed=R.random()*99 if seed is None else seed;bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1)
    vs=[];cs=[];b=lin(col,.08);g=lin('#6f7a3c');c=V(c);planes=[(V((R.uniform(-1,1),R.uniform(-1,1),R.uniform(-.3,1))).normalized(),R.uniform(.62,.88)) for _ in range(11)]
    for v in bm.verts:
        d=v.co.copy()
        for pn,pd in planes:
            e=d.dot(pn)-pd
            if e>0:d-=pn*e*.9
        d*=1+rough*.5*nz(*(v.co*1.3+V((seed,0,0))))+rough*.22*nz(*(v.co*5+V((seed,3,0))))
        q=c+V((d.x*r[0],d.y*r[1],d.z*r[2]))
        if bounds:q.x=max(-bounds[0],min(bounds[0],q.x));q.y=max(-bounds[1],min(bounds[1],q.y))
        vs.append(q);k=.78+.5*nz(*(q*2.2),o=4);k=max(.45,min(1.25,k))
        t=moss*ss(.45,.8,v.co.z+.4*nz(*(q*1.7)))
        cs.append(tuple((b[i]*(1-t)+g[i]*t)*k for i in range(3))+(1,))
    fs=[[v.index for v in f.verts] for f in bm.faces];uv=[]
    for f in bm.faces:
        n=f.normal;ax=max(range(3),key=lambda k:abs(n[k]));o=[k for k in range(3) if k!=ax];uv.append([(vs[i][o[0]]*.45,vs[i][o[1]]*.45) for i in f and [v.index for v in f.verts]])
    bm.free();p.add(vs,fs,uv,'rock',cs,True)
def blade(p,a,d,L,w,col,droop=.4,n=4,mat='leaf',tip=None,up=(0,0,1)):
    a=V(a);d=V(d).normalized();s=d.cross(V(up));s=s.normalized() if s.length>.01 else V((1,0,0));vs=[];cs=[];tip=tip or col
    for i in range(n+1):
        t=i/n;q=a+d*L*t-V((0,0,droop*L*t*t));ww=w*(1-t)**.7*(.6+.4*min(1,t*4))
        vs+=[q-s*ww/2,q+s*ww/2];c=tuple(col[k]*(1-t)+tip[k]*t for k in range(4));cs+=[c,c]
    fs=[[2*i,2*i+1,2*i+3,2*i+2] for i in range(n)]
    p.add(vs,fs,[[(0,i/n),(1,i/n),(1,(i+1)/n),(0,(i+1)/n)] for i in range(n)],mat,cs,True)
WIND=V((.72,.69,0))  # prevailing wind, baked slightly into foliage
def frond(p,o,az,el,L,col,droop=.9,n=26,lw=.05,ll=.5,rach=None,dr2=.35,wind=.13):
    o=V(o);h=V((math.cos(az),math.sin(az),0));pts=[]
    for i in range(n+1):
        t=i/n;pts.append(o+h*L*t*math.cos(el)*(1-.18*t*t)+V((0,0,L*(math.sin(el)*t-droop*t*t)))+WIND*L*wind*t*t*1.4)
    tube(p,pts[::2]+([pts[-1]] if n%2 else []),[.022*L/2*(1-.85*i/(n//2)) for i in range(len(pts[::2]+([pts[-1]] if n%2 else [])))],'stem',rach or lin('#93a04e'),5,False)
    side=h.cross(V((0,0,1)))
    for i in range(2,n+1):
        t=i/n;d=(pts[i]-pts[i-1]).normalized();l=ll*L*(math.sin(pi*(t*.86+.12))**.6)*.55
        k=R.uniform(.75,1.2);c=tuple(col[q]*k for q in range(3))+(1,);tp=tuple(min(1,x*1.35) for x in c[:3])+(1,)
        for s in(-1,1):
            blade(p,pts[i],side*s*(1.0-.35*t)+d*(.55+.6*t)+V((0,0,.12))+WIND*wind*1.6,l*R.uniform(.88,1.08),lw*L/2,c,dr2+R.uniform(-.08,.12),3,tip=tp,up=d.cross(side*s) )
def catm(pts,n=8):
    pts=[V(q) for q in pts];P=[pts[0]*2-pts[1]]+pts+[pts[-1]*2-pts[-2]];o=[]
    for i in range(1,len(P)-2):
        for k in range(n):
            t=k/n;a,b,c,d=P[i-1:i+3];o.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return o+[pts[-1]]

def build_all(material, parts=None):
    """material(name) -> bpy material that multiplies its base colour by the 'Col' attribute."""
    for p in parts or Part.all:
        me=bpy.data.meshes.new(p.n);me.from_pydata([v-p.o for v in p.v],[],p.f)
        for k in p.mats:me.materials.append(material(k))
        me.polygons.foreach_set('material_index',p.m);me.polygons.foreach_set('use_smooth',p.sm)
        u=me.uv_layers.new(name='UV');u.data.foreach_set('uv',[c for f in p.uv for q in f for c in q]);me.update()
        a=me.color_attributes.new('Col','FLOAT_COLOR','POINT');a.data.foreach_set('color',np.array(p.c,dtype=np.float32).clip(0,1).ravel());me.color_attributes.active_color=a
        ob=bpy.data.objects.new(p.n,me);ob.location=p.o;bpy.context.collection.objects.link(ob)
