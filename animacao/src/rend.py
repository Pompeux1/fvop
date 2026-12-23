import numpy as np,cv2,math
from numba import njit
from model import BN,SEG,numtex
W,H=1440,1080;SS=2
def nz(v):v=np.asarray(v,float);return v/(np.linalg.norm(v)+1e-9)
class Cam:
    def __init__(s,eye,tgt,fov=40,roll=0):
        s.e=np.array(eye,float);f=nz(np.array(tgt,float)-s.e);r=nz(np.cross(f,(0,0,1)));u=np.cross(r,f);c,k=math.cos(roll),math.sin(roll)
        s.r=r*c+u*k;s.u=u*c-r*k;s.f=f;s.F=H/2/math.tan(math.radians(fov)/2);s.M=np.stack([s.r,s.u,s.f])
    def p(s,P,ss=1):
        q=(np.atleast_2d(P)-s.e)@s.M.T;z=np.maximum(q[:,2],.02);return np.stack([(W/2+s.F*q[:,0]/z)*ss,(H/2-s.F*q[:,1]/z)*ss,q[:,2]],1)
# ---------------- esqueleto
def rot(ax,d):
    a=math.radians(d);c,s=math.cos(a),math.sin(a)
    return np.array({'x':[[1,0,0],[0,c,-s],[0,s,c]],'y':[[c,0,s],[0,1,0],[-s,0,c]],'z':[[c,-s,0],[s,c,0],[0,0,1]]}[ax])
KEYS=dict(pos=(0,0,.95),yaw=0,roll=0,pitch=0,spin=0,bend=0,side=0,twist=0,hb=0,ht=0,fL=(0,0,-.85),fR=(0,0,-.85),tL=0,tR=0,hL=(.1,.18,-.46),hR=(.1,-.18,-.46),kL=(1,.12,0),kR=(1,-.12,0),eL=(-.7,.5,-.5),eR=(-.7,-.5,-.5))
def pose(**k):d={a:np.array(b,float) for a,b in KEYS.items()};d.update({a:np.array(b,float) for a,b in k.items()});return d
def mixp(a,b,x):return {k:a[k]*(1-x)+b[k]*x for k in a}
def keyed(ks,t):
    """ks: [(tempo,pose)], Catmull-Rom monotona simples"""
    T=[k[0] for k in ks]
    if t<=T[0]:return ks[0][1]
    if t>=T[-1]:return ks[-1][1]
    i=np.searchsorted(T,t,side='right')-1;h=T[i+1]-T[i];u=(t-T[i])/h;o={}
    for k in ks[0][1]:
        p0,p1=ks[i][1][k],ks[i+1][1][k];d=(p1-p0)/h
        m0=np.zeros_like(p0);m1=np.zeros_like(p0)
        if i>0:e=(p0-ks[i-1][1][k])/(T[i]-T[i-1]);m0=np.where(e*d>0,2*e*d/(e+d+1e-12*np.sign(d+1e-20)+0),0) if k!='pos' else (e+d)/2
        if i+2<len(T):e=(ks[i+2][1][k]-p1)/(T[i+2]-T[i+1]);m1=np.where(e*d>0,2*e*d/(e+d+1e-12*np.sign(d+1e-20)),0) if k!='pos' else (e+d)/2
        o[k]=(2*u**3-3*u*u+1)*p0+(u**3-2*u*u+u)*h*m0+(3*u*u-2*u**3)*p1+(u**3-u*u)*h*m1
    return o
def basis(a,p):a=nz(a);p=nz(p-a*(p@a));return np.stack([a,p,np.cross(a,p)],1)
def ik(A,B,l1,l2,pole):
    d=B-A;L=np.linalg.norm(d);n=d/(L+1e-9);L=min(max(L,abs(l1-l2)+.02),(l1+l2)*.999);x=(l1*l1-l2*l2+L*L)/(2*L);h=math.sqrt(max(l1*l1-x*x,1e-6));p=nz(pole-n*(pole@n));K=A+n*x+p*h;return K,A+n*L,p
def solve(q):
    P=q['pos'];Rp=rot('z',q['yaw'])@rot('x',-q['roll'])@rot('y',q['pitch'])@rot('z',q['spin']);Rc=Rp@rot('z',q['twist'])@rot('y',q['bend'])@rot('x',-q['side']);Rh=Rc@rot('z',q['ht'])@rot('y',q['hb'])
    T={};J={};cp=P+Rp@np.array([0,0,.10]);T['pel']=(Rp,np.array([0,0,.95]),P);T['che']=(Rc,np.array([0,0,1.05]),cp);hp=cp+Rc@np.array([-.01,0,.45]);T['head']=(Rh,np.array([-.01,0,1.50]),hp)
    J['pel']=P;J['che']=cp+Rc@np.array([.0,0,.27]);J['head']=hp+Rh@np.array([0,0,.2]);J['Rc']=Rc
    for s,n in((1,'L'),(-1,'R')):
        A=cp+Rc@np.array([0,s*.19,.37]);B=A+Rc@q['h'+n];K,E,p=ik(A,B,.28,.26,Rc@q['e'+n]);a=nz(K-A);b=nz(E-K)
        r0=basis(np.array([0.,s,0]),np.array([-1.,0,0]));pa=p-a*(p@a);pb=p-b*(p@b)
        Ra=basis(a,pa)@r0.T;Rb=basis(b,pb)@r0.T
        T['ua'+n]=(Ra,np.array([0,s*.19,1.42]),A);T['fa'+n]=(Rb,np.array([0,s*.47,1.42]),K);T['ha'+n]=(Rb,np.array([0,s*.73,1.42]),E);J['h'+n]=E
        A=P+Rp@np.array([0,s*.095,0]);B=A+Rp@q['f'+n];K,E,p=ik(A,B,.45,.41,Rp@q['k'+n]);a=nz(K-A);b=nz(E-K);r0=basis(np.array([0.,0,-1]),np.array([1.,0,0]));B2=basis(b,p-b*(p@b));f=math.radians(float(q['t'+n]))
        T['th'+n]=(basis(a,p-a*(p@a))@r0.T,np.array([0,s*.095,.95]),A);T['sh'+n]=(B2@r0.T,np.array([0,s*.095,.50]),K)
        aa,pp=B2[:,0],B2[:,1];F2=basis(aa*math.cos(f)-pp*math.sin(f),pp*math.cos(f)+aa*math.sin(f));T['fo'+n]=(F2@r0.T,np.array([0,s*.095,.09]),E);J['f'+n]=E;J['toe'+n]=E+F2@np.array([.05,.13,0]);J['k'+n]=K
    return T,J
_m={}
def mesh(n):
    if n not in _m:z=np.load(f'm_{n}.npz');d={k:z[k] for k in z.files};R_=d['R'];F_=d['F'];M_=d['M'];hid=((M_==1)&(np.abs(R_[F_,1]).max(1)<.372))|((M_==2)&(R_[F_,2].min(1)>.66));d.update(F=F_[~hid],M=M_[~hid],I=d['I'][~hid]);_m[n]=d
    return _m[n]
C=lambda *a:np.array(a,np.float32)
#            pele, camisa, faixa, calcao, meia, chuteira, cabelo, cabelo2, punho, manga, aura
PINK=(.62,.12,1.);BLUE=(1.,.42,.18)
PAL={'diego':C((.22,.30,.50),(.90,.84,.86),(.10,.07,.08),(.90,.84,.86),(.12,.08,.09),(.92,.88,.90),(.32,.07,.83),(.32,.07,.83),(.10,.07,.08),(.12,.08,.10),PINK),
'akari':C((.60,.68,.88),(.90,.84,.86),(.10,.07,.08),(.13,.09,.10),(.12,.08,.09),(.92,.88,.90),(.17,.09,.11),(.98,.88,.90),(.10,.07,.08),(.12,.08,.10),BLUE),
'mancha':C((.24,.33,.52),(.86,.80,.82),(.10,.07,.08),(.86,.80,.82),(.12,.08,.09),(.88,.84,.86),(.075,.06,.07),(.075,.06,.07),(.10,.07,.08),(.12,.08,.10),(.95,.90,.92)),
'def':C((.42,.52,.74),(.10,.30,.86),(.09,.08,.10),(.09,.08,.10),(.10,.30,.86),(.15,.13,.15),(.10,.11,.16),(0,0,0),(.09,.08,.10),(.42,.52,.74),(.3,.5,.9)),
'gk':C((.42,.52,.74),(.25,.78,.72),(.10,.10,.10),(.10,.10,.10),(.25,.78,.72),(.15,.13,.15),(.08,.09,.12),(0,0,0),(.10,.10,.10),(.25,.78,.72),(.3,.8,.8)),
'guadalupe':C((.62,.70,.88),(.90,.84,.86),(.10,.07,.08),(.13,.09,.10),(.12,.08,.09),(.92,.88,.90),(.45,.76,.90),(0,0,0),(.10,.07,.08),(.12,.08,.10),(.20,.88,1.)),
'cucalouca':C((.20,.31,.49),(.16,.13,.135),(.88,.86,.86),(.15,.12,.125),(.14,.11,.115),(.14,.11,.12),(.05,.04,.05),(.88,.86,.86),(.10,.08,.09),(.13,.10,.11),(.10,.60,.88)),
'pilat':C((.36,.47,.68),(.08,.42,.97),(.07,.05,.06),(.08,.42,.97),(.08,.42,.97),(.10,.40,.92),(.09,.07,.08),(.90,.87,.88),(.07,.05,.06),(.36,.47,.68),(.12,.45,1.)),
'kovac':C((.44,.56,.79),(.08,.42,.97),(.07,.05,.06),(.08,.42,.97),(.08,.42,.97),(.62,.80,.90),(.46,.70,.83),(0,0,0),(.07,.05,.06),(.44,.56,.79),(.10,.05,.70)),
'daniel':C((.34,.46,.67),(.08,.42,.97),(.07,.05,.06),(.08,.42,.97),(.08,.42,.97),(.20,.17,.18),(.09,.07,.08),(.90,.87,.88),(.07,.05,.06),(.34,.46,.67),(.46,.42,.44)),
'ivar':C((.23,.33,.52),(.62,.24,.09),(.92,.90,.90),(.62,.24,.09),(.62,.24,.09),(.68,.30,.12),(.075,.06,.07),(.13,.10,.11),(.30,.11,.05),(.23,.33,.52),(1.,.20,.16)),
'joaquim':C((.31,.40,.58),(.90,.84,.86),(.10,.07,.08),(.13,.09,.10),(.88,.83,.85),(.80,.76,.78),(.22,.36,.10),(0,0,0),(.10,.07,.08),(.31,.40,.58),(.36,.88,.28)),
'mario':C((.25,.34,.54),(.90,.84,.86),(.10,.07,.08),(.13,.09,.10),(.12,.08,.09),(.22,.19,.20),(.07,.055,.065),(0,0,0),(.10,.07,.08),(.25,.34,.54),(.78,.74,.75)),
'ref':C((.38,.48,.70),(.17,.14,.16),(.10,.08,.09),(.13,.11,.12),(.13,.11,.12),(.12,.10,.12),(.08,.07,.09),(0,0,0),(.60,.60,.62),(.38,.48,.70),(.7,.7,.7)),
'rm':C((.40,.50,.73),(.08,.42,.97),(.07,.05,.06),(.08,.42,.97),(.08,.42,.97),(.15,.13,.15),(.10,.10,.15),(0,0,0),(.07,.05,.06),(.40,.50,.73),(.3,.5,.9)),
'rm2':C((.24,.33,.52),(.08,.42,.97),(.07,.05,.06),(.08,.42,.97),(.08,.42,.97),(.85,.82,.84),(.06,.05,.06),(0,0,0),(.07,.05,.06),(.24,.33,.52),(.3,.5,.9)),
'anc':C((.40,.50,.73),(.20,.10,.07),(.17,.08,.06),(.13,.08,.07),(.13,.08,.07),(.10,.08,.09),(.09,.07,.09),(0,0,0),(.92,.90,.92),(.20,.10,.07),(.7,.5,.4)),
'fx':C(*[(.95,.95,.95)]*10,(.9,.6,.8))}
NUM=[numtex('10'),numtex('9'),numtex('4'),numtex('1'),numtex('5'),numtex('2'),numtex('3'),numtex('6'),numtex('8'),numtex('7'),numtex('12'),numtex('69'),np.zeros((512,512),np.uint8)]
NK={'anc':12,'kol':12,'ref':12,'rm':8,'rm2':6,'joaquim':2,'mario':11,'diego':0,'akari':1,'def':2,'gk':3,'mancha':4,'guadalupe':9,'pilat':9,'kovac':1,'daniel':0,'cucalouca':10,'ivar':3}
# 1 olimpia, 2 luvas, 4 laterais raspadas, 8 tatuagem, 16 listras nos ombros, 32 sem barra preta no calcao
FL={'anc':0,'kol':1|32,'ref':0,'rm':16,'rm2':16,'joaquim':1|32|2048,'mario':1|32|1024,'diego':1|4,'akari':1|32,'mancha':1,'def':0,'gk':2,'guadalupe':1|32,'pilat':16,'kovac':16,'daniel':16,'cucalouca':2|16|32|512,'ivar':2|8|16|32|256}
PAL['kol']=PAL['kovac'].copy()
for _i in(1,2,3,4,8):PAL['kol'][_i]=PAL['akari'][_i]
PAL['kol'][10]=(.75,.70,.72)
def actor(kind,q,expr=0,num=None,rim=.5,sway=(0,0,0)):
    m=mesh({'def':'out','gk':'out','ref':'hugo','rm':'hugo','rm2':'mancha','anc':'hugo','kol':'kovac'}.get(kind,kind));T,J=solve(q);V=m['V'];O=np.zeros((len(V),3),np.float32);N=np.zeros_like(O)
    for i,b in enumerate(BN):
        w=m['W'][:,i];k=np.nonzero(w>1e-3)[0]
        if len(k)==0:continue
        R,r,t=T[b];O[k]+=(w[k,None]*((V[k]-r)@R.T+t)).astype(np.float32);N[k]+=(w[k,None]*(m['N'][k]@R.T)).astype(np.float32)
    if any(sway):
        h=np.unique(m['F'][(m['M']>=7)]);r=m['R'][h];d=np.clip(np.linalg.norm(r-np.array([-.012,0,1.70]),axis=1)-.115,0,.3);O[h]+=(d**1.5*14)[:,None]*np.array(sway,np.float32)*(1+.25*np.sin(r[:,1]*60))[:,None]
    N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9
    nn=NK[kind] if num is None else num
    return dict(V=O,N=N,F=m['F'],M=m['M'],I=m['I'],R=m['R'],pal=PAL[kind],face=m['face%d'%expr],num=nn,J=J,rim=rim,kind=kind,fl=FL[kind])
def _ico():
    from skimage.measure import marching_cubes
    g=np.arange(-1.2,1.21,.1);P=np.stack(np.meshgrid(g,g,g,indexing='ij'),-1);v,f,_,_=marching_cubes(np.linalg.norm(P,axis=-1)-1,0,spacing=(.1,)*3);v-=1.2;v/=np.linalg.norm(v,axis=1,keepdims=True);return v.astype(np.float32),f.astype(np.int32)
BV,BF=_ico();BR=.125
def ballm(p,spin=0,sq=None):
    R=(rot('z',spin*40)@rot('y',spin*360)).astype(np.float32);V=BV@R.T*BR
    if sq is not None:d,k=sq;d=nz(d);V=V+np.outer(V@d,d)*(k-1)
    return dict(V=(V+np.array(p)).astype(np.float32),N=BV@R.T,F=BF,M=np.full(len(BF),10,np.int32),I=np.zeros(len(BF),np.int32),R=BV,pal=PAL['fx'],face=np.zeros((2,2,4),np.uint8),num=0,J={},rim=.5,kind='ball')
def tube(a,b,r=.06):
    a=np.array(a,float);b=np.array(b,float);d=nz(b-a);s=nz(np.cross(d,(.3,.5,.8)));t=np.cross(d,s);V=[];N=[];F=[];n=10
    for i,p in enumerate((a-d*r*.8,b+d*r*.8)):
        for k in range(n):v=s*math.cos(k*6.2832/n)+t*math.sin(k*6.2832/n);V.append(p+v*r);N.append(v)
    for k in range(n):j=(k+1)%n;F+=[(k,j,n+k),(j,n+j,n+k)]
    return dict(V=np.array(V,np.float32),N=np.array(N,np.float32),F=np.array(F,np.int32),M=np.full(len(F),11,np.int32),I=np.zeros(len(F),np.int32),R=np.array(V,np.float32),pal=PAL['fx'],face=np.zeros((2,2,4),np.uint8),num=0,J={},rim=0,kind='post')
def goal():return [tube((0,-3.72,0),(0,-3.72,2.5)),tube((0,3.72,0),(0,3.72,2.5)),tube((0,-3.72,2.5),(0,3.72,2.5))]
# ---------------- raster
@njit(cache=True,fastmath=True)
def raster(S,F,zb,ib,bu,bv,base):
    h,w=zb.shape
    for f in range(F.shape[0]):
        a,b,c=F[f];z0,z1,z2=S[a,2],S[b,2],S[c,2]
        if z0<.05 or z1<.05 or z2<.05:continue
        x0,y0,x1,y1,x2,y2=S[a,0],S[a,1],S[b,0],S[b,1],S[c,0],S[c,1]
        A=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if abs(A)<1e-9:continue
        xa=max(int(math.ceil(min(x0,x1,x2)-.5)),0);xb=min(int(math.floor(max(x0,x1,x2)-.5)),w-1);ya=max(int(math.ceil(min(y0,y1,y2)-.5)),0);yb=min(int(math.floor(max(y0,y1,y2)-.5)),h-1)
        for y in range(ya,yb+1):
            py=y+.5
            for x in range(xa,xb+1):
                px=x+.5;u=((px-x0)*(y2-y0)-(x2-x0)*(py-y0))/A;v=((x1-x0)*(py-y0)-(px-x0)*(y1-y0))/A
                if u<-1e-5 or v<-1e-5 or u+v>1.00001:continue
                i=(1-u-v)/z0+u/z1+v/z2;z=1/i
                if z<zb[y,x]:zb[y,x]=z;ib[y,x]=base+f;bu[y,x]=u/z1*z;bv[y,x]=v/z2*z
@njit(cache=True)
def smask(S,F,m):
    h,w=m.shape
    for f in range(F.shape[0]):
        a,b,c=F[f]
        if S[a,2]<.05 or S[b,2]<.05 or S[c,2]<.05:continue
        x0,y0,x1,y1,x2,y2=S[a,0],S[a,1],S[b,0],S[b,1],S[c,0],S[c,1];A=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if abs(A)<1e-9:continue
        for y in range(max(int(min(y0,y1,y2)),0),min(int(max(y0,y1,y2)),h-1)+1):
            for x in range(max(int(min(x0,x1,x2)),0),min(int(max(x0,x1,x2)),w-1)+1):
                u=((x+.5-x0)*(y2-y0)-(x2-x0)*(y+.5-y0))/A;v=((x1-x0)*(y+.5-y0)-(x+.5-x0)*(y1-y0))/A
                if u>=-.02 and v>=-.02 and u+v<=1.02:m[y,x]=1
g_=(1+5**.5)/2
PENT=np.array([(0,a,b*g_) for a in(-1,1) for b in(-1,1)]+[(a,b*g_,0) for a in(-1,1) for b in(-1,1)]+[(b*g_,0,a) for a in(-1,1) for b in(-1,1)],np.float32);PENT/=np.linalg.norm(PENT[0])
@njit(cache=True,fastmath=True)
def shade(ib,zb,bu,bv,F,M,I,Ch,N,R,Pal,num,fl,rims,faces,nums,L,camr,camu,camf,Foc,out,key,nbuf):
    h,w=ib.shape
    for y in range(h):
        for x in range(w):
            f=ib[y,x]
            if f<0:continue
            a,b,c=F[f];u=bu[y,x];v=bv[y,x];t=1-u-v;ch=Ch[f];m=M[f];P=Pal[ch];home=fl[ch]&1>0;fg=fl[ch]
            nx=t*N[a,0]+u*N[b,0]+v*N[c,0];ny=t*N[a,1]+u*N[b,1]+v*N[c,1];n_=t*N[a,2]+u*N[b,2]+v*N[c,2];l=math.sqrt(nx*nx+ny*ny+n_*n_)+1e-9;nx/=l;ny/=l;n_/=l
            rx=t*R[a,0]+u*R[b,0]+v*R[c,0];ry=t*R[a,1]+u*R[b,1]+v*R[c,1];rz=t*R[a,2]+u*R[b,2]+v*R[c,2]
            vx=nx*camr[0]+ny*camr[1]+n_*camr[2];vy=nx*camu[0]+ny*camu[1]+n_*camu[2];vz=-(nx*camf[0]+ny*camf[1]+n_*camf[2])
            col=0;em=0.;kk=m*10;ay=abs(ry);cr=P[0,0];cg=P[0,1];cb=P[0,2]
            if m==1:
                if ay<.725:col=9
                if fg&2 and ay>.70:col=7 if P[7,0]+P[7,1]>.05 else 1
                if fg&1024 and .655<ay<.712:col=2
                kk+=col
            elif m==2:
                if rz<.455:col=4
                if .415<rz<.435:col=2 if fg&16 else 1
                if fg&16 and .385<rz<.402:col=2
                if fg&2048 and (rz<.375 or rz>.388) and .365<rz<.455:col=2
                kk+=col
            elif m==3:
                col=1
                if home and 1.10<rz<1.215 and ay<.30:col=2
                if ay>.365 or (ay<.13 and rz>1.488):col=8
                fr=rx>0
                if fg&16 and rz>1.44 and .12<ay<.365 and math.fabs((abs(rx+.0375)%.025)-.0125)<.0055 and abs(rx)<.0375:col=2
                if ay<.17:
                    zc=1.155 if fr else 1.20;s=.17 if fr else .30
                    if fr and abs(rz-zc)<s/2:
                        U=int(((ry if not fr else ry)*(1 if fr else -1)/s+.5)*512);V=int((.5-(rz-zc)/s)*512)
                        if 0<=U<512 and 0<=V<512 and nums[num[ch],V,U]>127:col=1 if home else 2
                    if not fr and abs(rz-zc)<s/2:
                        U=int((-ry/s+.5)*512);V=int((.5-(rz-zc)/s)*512)
                        if col==2:col=1
                        if 0<=U<512 and 0<=V<512 and nums[num[ch],V,U]>127:col=2
                    elif not fr and col==2:col=1
                if fr and home:
                    d=math.hypot(ry-.085,rz-1.325)
                    if d<.036:col=8 if (d>.030 or (int((ry+1)*170)%2==0 and d<.024)) else 1
                kk+=col
            elif m==4:
                col=5
                if rz<.022:col=4
            elif m==5:
                col=3
                if rz<.635 and not fg&32 and not fg&16:col=8
                if fg&16 and ay>.155 and rx*rx<.0009:col=2
                kk+=col
            elif m==6:
                if rz<1.50:col=9 if home else 0
                if fg&4 and rz>1.70-(.02 if num[ch]==1 else 0.) and (not fg&16 or rx<.018+.62*(rz-1.68)+.0035*math.sin(rz*900)) and rx<.055 and ay>.05:col=-1
            elif m==7:col=6
            elif m==8:col=7
            if col==-1 and fg&16:cr,cg,cb=P[6,0]*.52,P[6,1]*.55,P[6,2]*.60
            elif col==-1:cr,cg,cb=P[6,0]*.35,P[6,1]*.6,P[6,2]*.28
            else:cr,cg,cb=P[col,0],P[col,1],P[col,2]
            if fg&8 and ((m==1 and col==9) or (m==6 and rz<1.552) or (m==2 and col==0)):
                if math.sin(ry*150+3*math.sin(rx*80+rz*60))*math.sin(rz*130+rx*90+2.4*math.sin(ry*75))>.10:cr*=.38;cg*=.34;cb*=.34
            if fg&768 and m==6 and rx>-.035:
                top=1.606+.75*max(.068-rx,0.)+.0022*math.sin(ry*700+rx*500)+.10*max(ay-.02,0.);jaw=1.560+.55*max(.045-rx,0.)
                if jaw<rz<min(top,1.690) and not(ay<.021 and rz>1.594 and rx>.05):
                    k=.86 if fg&256 else .34;cr=cr*(1-k)+.045*k;cg=cg*(1-k)+.035*k;cb=cb*(1-k)+.045*k
            if m==6 and rx>.03 and nx*0==0:
                U=int(500+ry*5000);V=int((1.80-rz)*5000)
                if 0<=U<1000 and 0<=V<1200:
                    A=faces[ch,V,U,3]/255.
                    if A>0:cr=cr*(1-A)+faces[ch,V,U,0]/255.*A;cg=cg*(1-A)+faces[ch,V,U,1]/255.*A;cb=cb*(1-A)+faces[ch,V,U,2]/255.*A;em=A*.75
            if m==10:
                d1=-2.;d2=-2.
                for k in range(12):
                    d=rx*PENT[k,0]+ry*PENT[k,1]+rz*PENT[k,2]
                    if d>d1:d2=d1;d1=d
                    elif d>d2:d2=d
                cr=cg=cb=.96
                if d1>.925:cr=cg=cb=.10
                elif d1-d2<.03:cr=cg=cb=.35
            if m==11:cr=cg=cb=.95
            nl=nx*L[0]+ny*L[1]+n_*L[2]
            if m in(1,2,3,5):nl+=.10*math.sin(rx*38+rz*24+2.5*math.sin(ry*17+rz*9))
            if m==6:nl=nl*.8+.12
            hair=m==7 or m==8
            if nl<.02:q0,q1,q2=.62,.44,.47
            elif nl<.10:q0,q1,q2=.80,.68,.70
            else:q0=q1=q2=1.
            if nl<-.55:q0*=.72;q1*=.66;q2*=.70
            if not hair and m<10 and em<.1:
                px=Foc/zb[y,x]
                if m==6:hc=(rz*.8+ry*.45+rx*.3)*760.
                else:hc=(rz*.75+ry*.5+rx*.4)*420.
                sp=6.283/(760. if m==6 else 420.)*px
                if sp>5.5:
                    sh=math.sin(hc+1.5*math.sin(rz*60));lim=.86-.5*min(max((.02-nl)*.9,0.),.45)
                    if -.50<nl<.05 and sh>lim:q0*=.50;q1*=.42;q2*=.45
                    elif .05<=nl<.16 and sh>.93:q0*=.70;q1*=.60;q2*=.64
            q0=q0*(1-em)+em;q1=q1*(1-em)+em;q2=q2*(1-em)+em
            cr*=q0;cg*=q1;cb*=q2
            if hair and nl>.50:
                k=.20 if nl>.78 else .09
                cr+=k*(.5+.5*P[10,0]);cg+=k*(.35+.6*P[10,1]);cb+=k*(.45+.5*P[10,2])
            if m==4 and nl>.75:cr=min(cr+.1,1)
            rm=1-max(vz,0.)
            crt=m==5 and ay<.075 and rz<.90
            if crt:
                vx=0.;vy=0.;vz=1.;k=.30 if rz<.80 and ay<.0035+max(0.,.72-rz)*.05 else 1.
                cr=P[3,0]*k;cg=P[3,1]*(k if k==1. else .42);cb=P[3,2]*(k if k==1. else .46)
            if not crt and rm>.66 and (vx*.6+vy*.8>.12 or rims[ch]>1) and m<10:
                k=min(rims[ch],1.3)*.9;cr=cr*(1-k*.8)+P[10,0]*k;cg=cg*(1-k*.8)+P[10,1]*k;cb=cb*(1-k*.8)+P[10,2]*k
            if m<10:
                gd=.80+.20*min(max(rz/1.1,0.),1.);cr*=gd+.03;cg*=gd;cb*=gd
                if not crt and rm>.72 and vx<-.35 and vy>-.6:cr=cr*.45+.42;cg=cg*.45+.24;cb=cb*.45+.34
            out[y,x,0]=cr;out[y,x,1]=cg;out[y,x,2]=cb;out[y,x,3]=1;key[y,x]=ch*100000+kk*400+((I[f]%397) if hair else 0);nbuf[y,x,0]=vx;nbuf[y,x,1]=vy;nbuf[y,x,2]=vz
@njit(cache=True,fastmath=True)
def ink(key,zb,nb,out,Foc,lw):
    h,w=key.shape;src=out.copy()
    for y in range(h):
        for x in range(w):
            k=key[y,x];z=zb[y,x];zz=z
            if k<0:
                continue
            r=max(1,min(int(lw*Foc/zz*.0032+.6),6));e=0.
            for dx,dy in((r,0),(-r,0),(0,r),(0,-r)):
                X=x+dx;Y=y+dy
                if X<0 or Y<0 or X>=w or Y>=h:continue
                k2=key[Y,X]
                if k2!=k:
                    same=(k2>=0 and k2//100000==k//100000)
                    e=max(e,.9 if not same or abs(zb[Y,X]-z)>.03 else (.75 if (k//400)!=(k2//400) else .6))
                else:
                    if abs(zb[Y,X]-z)>.035+.012*z*.3:e=max(e,.9)
                    elif nb[y,x,0]*nb[Y,X,0]+nb[y,x,1]*nb[Y,X,1]+nb[y,x,2]*nb[Y,X,2]<.45:e=max(e,.65)
            if e>0:
                out[y,x,0]=src[y,x,0]*(1-e)+.07*e*.8;out[y,x,1]=src[y,x,1]*(1-e)+.03*e;out[y,x,2]=src[y,x,2]*(1-e)+.05*e
KEYL=nz((-.45,-.45,.9))
def render(cam,actors,light=None,lw=1.):
    """RGBA premultiplicado 1x, z 1x, id do ator 1x"""
    h,w=H*SS,W*SS;zb=np.full((h,w),1e6,np.float32);ib=np.full((h,w),-1,np.int32);bu=np.zeros((h,w),np.float32);bv=np.zeros_like(bu)
    Fs,Ms,Is,Cs,Ns,Rs=[],[],[],[],[],[];o=0;fo=0
    for i,a in enumerate(actors):
        S=cam.p(a['V'],SS).astype(np.float32);raster(S,a['F'],zb,ib,bu,bv,fo);Fs.append(a['F']+o);Ms.append(a['M']);Is.append(a['I']);Cs.append(np.full(len(a['F']),i,np.int32));Ns.append(a['N']);Rs.append(a['R']);o+=len(a['V']);fo+=len(a['F'])
    out=np.zeros((h,w,4),np.float32);key=np.full((h,w),-1,np.int32);nb=np.zeros((h,w,3),np.float32)
    faces=np.zeros((len(actors),1200,1000,4),np.uint8)
    for i,a in enumerate(actors):
        if a['face'].shape[0]>2:faces[i]=a['face']
    shade(ib,zb,bu,bv,np.concatenate(Fs),np.concatenate(Ms),np.concatenate(Is),np.concatenate(Cs),np.concatenate(Ns).astype(np.float32),np.concatenate(Rs).astype(np.float32),np.stack([a['pal'] for a in actors]).astype(np.float32),np.array([a['num'] for a in actors]),np.array([a.get('fl',0) for a in actors]),np.array([a['rim'] for a in actors],float),faces,np.stack(NUM),KEYL if light is None else nz(light),cam.r,cam.u,cam.f,cam.F*SS,out,key,nb)
    ink(key,zb,nb,out,cam.F*SS,lw)
    return cv2.resize(out,(W,H),interpolation=cv2.INTER_AREA),zb[::SS,::SS],np.where(key>=0,key//100000,-1)[::SS,::SS]
def comp(bg,rgba):return bg*(1-rgba[...,3:])+rgba[...,:3]
def shadow(cam,actors,l=(.35,.25,1.)):
    m=np.zeros((H//2,W//2),np.uint8)
    for a in actors:
        if a['kind']=='post':continue
        V=a['V'];z=np.maximum(V[:,2:3],0);Q=V-z*np.array([[-l[0],-l[1],1.]]);Q[:,2]=0;smask(cam.p(Q,.5).astype(np.float32),a['F'],m)
    return cv2.GaussianBlur(cv2.resize(m.astype(np.float32),(W,H)),(0,0),1.5)
