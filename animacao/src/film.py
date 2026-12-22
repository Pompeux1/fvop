import sys,math,numpy as np,cv2
import anim as A
from anim import screen,flames,lightning,embers,radial,rblur,impact,debris,over,shake,ca,flare,text,sub,ramp,samp,N1,N2,N3,two,ease,out,lerp,glow,art,XX,YY,VIG,PINK,BLUE,WHITE,F,B
from mot import *
from mot import V as VPT
import mot
WHT=A.WHITE;PINK=A.PINK;BLUE=A.BLUE
@njit(cache=True)
def hsh(a,b):
    v=math.sin(a*127.1+b*311.7)*43758.5453;return v-math.floor(v)
@njit(cache=True)
def vn(x,y):
    i=math.floor(x);j=math.floor(y);u=x-i;v=y-j;u=u*u*(3-2*u);v=v*v*(3-2*v)
    return (hsh(i,j)*(1-u)+hsh(i+1,j)*u)*(1-v)+(hsh(i,j+1)*(1-u)+hsh(i+1,j+1)*u)*v
@njit(cache=True)
def ln(d,w,fw):
    return min(max((w-abs(d))/fw+.5,0.),1.)
@njit(cache=True,fastmath=True)
def bgk(out,wm,e,r,u,f,Fo,t,tint):
    H,W=wm.shape;X0,X1,Y1=-112.,9.,41.
    for y in range(H):
        for x in range(W):
            a=(x+.5-W/2)/Fo;b=-(y+.5-H/2)/Fo;dx=f[0]+a*r[0]+b*u[0];dy=f[1]+a*r[1]+b*u[1];dz=f[2]+a*r[2]+b*u[2]
            sx=((X1 if dx>0 else X0)-e[0])/(dx if abs(dx)>1e-6 else 1e-6);sy=((Y1 if dy>0 else -Y1)-e[1])/(dy if abs(dy)>1e-6 else 1e-6)
            sg=-e[2]/dz if dz<-1e-6 else 1e9;sw=min(sx,sy)
            if sg<sw:
                px=e[0]+dx*sg;py=e[1]+dy*sg;gr=-dz;fw=max(sg/Fo/max(gr,.03)*.8,.004)
                k=.5+.5*max(-1.,min(1.,math.sin(px*math.pi/5.5)*6));n=vn(px*2.3,py*2.3)*.5+vn(px*.5,py*.5)*.5
                fd=1/(1+sg*.10);bl=(vn(px*42,py*42*.6)-.5)*fd+(vn(px*13,py*13)-.5)*min(1.,fd*2)*.8
                g=.30+.075*k+.10*(n-.5)+.30*bl
                if fd>.3 and bl>.22:g+=.08
                c0=g*.42;c1=g*1.15;c2=g*.50
                L=0.
                ap=abs(py)
                if ap<34.06:L=max(L,ln(px,.06,fw));L=max(L,ln(px+52.5,.06,fw))
                if -105<px<.06:L=max(L,ln(ap-34,.06,fw))
                if ap<20.22:L=max(L,ln(px+16.5,.06,fw))
                if -16.5<px<0:L=max(L,ln(ap-20.16,.06,fw))
                if ap<9.22:L=max(L,ln(px+5.5,.06,fw))
                if -5.5<px<0:L=max(L,ln(ap-9.16,.06,fw))
                d=math.hypot(px+11,py);L=max(L,ln(d,.13,fw))
                if px<-16.5:L=max(L,ln(d-9.15,.06,fw))
                d=math.hypot(px+52.5,py);L=max(L,ln(d-9.15,.06,fw))
                L*=.85*(.85+.5*bl);c0=c0*(1-L)+.86*L;c1=c1*(1-L)+.88*L;c2=c2*(1-L)+.88*L
                v=.62+.38*math.exp(-((px+9)**2+py*py)/900)
                out[y,x,0]=c0*v+.02;out[y,x,1]=c1*v;out[y,x,2]=c2*v+.01
            else:
                z=e[2]+dz*sw;q=(e[1]+dy*sw) if sx<sy else (e[0]+dx*sw)
                wm[y,x]=1
                if z<1.05:
                    s=math.floor(q/7+t*.25);m=hsh(s,3.);w=(q/7+t*.25)-s;ed=1. if .02<w<.98 and .06<z<.98 else .2
                    ch=vn(q*2.2+s*7,z*5.5)>.55 and .25<z<.8 and .12<w<.88
                    if m<.5:c0,c1,c2=.55,.10,.80
                    else:c0,c1,c2=.80,.30,.12
                    br=.35*ed+(.75 if ch else 0);out[y,x,0]=min(c0*br+(.4 if ch else 0),1);out[y,x,1]=min(c1*br+(.4 if ch else 0),1);out[y,x,2]=min(c2*br+(.4 if ch else 0),1)
                elif z<15:
                    zz=z-1.05;rw=math.floor(zz/.62);cl=math.floor(q/.46+.5*(rw%2));fx=q/.46+.5*(rw%2)-cl-.5;h=hsh(cl,rw);jm=.10*math.sin(t*9+h*20);fz=zz/.62-rw-.5-jm
                    dk=.5+.5*(z<8.2 or z>9.4);hd=(fx*fx*1.2+(fz-.12)**2*2.6)<.06;bd=abs(fx)<.36 and fz<0
                    if hd:v=.20+.22*h;c0,c1,c2=v*.75,v*.82,v*1.05
                    elif bd:
                        v=.10+.22*hsh(cl+9,rw)
                        if h<.62:c0,c1,c2=v*1.1,v*1.0,v*1.05
                        else:c0,c1,c2=v*.6,v*.5,v*.55
                    else:c0,c1,c2=.05,.03,.04
                    if hsh(cl*3+math.floor(t*8),rw)>.9993:c0=c1=c2=1.6
                    if 8.2<z<9.4:c0,c1,c2=.07,.05,.06
                    out[y,x,0]=c0*dk*tint[0];out[y,x,1]=c1*dk*tint[1];out[y,x,2]=c2*dk*tint[2]
                else:
                    v=max(0.,.10-.004*(z-15));bm=1. if (abs((q/6+z/8)%1-.5)<.03 or abs((q/6-z/8)%1-.5)<.03) else 0.
                    out[y,x,0]=.05+v+.05*bm;out[y,x,1]=.035+v*.7+.045*bm;out[y,x,2]=.045+v*.8+.045*bm
LG=[(9,y,17) for y in range(-36,37,12)]+[(x,s*41,17) for x in range(-100,5,13) for s in(-1,1)]
def bg(c,t,blur=2.2,tint=(1.1,.95,1.)):
    o=np.zeros((H,W,3),np.float32);m=np.zeros((H,W),np.float32);bgk(o,m,c.e,c.r,c.u,c.f,c.F,t,np.array(tint,float))
    if blur:
        k=1.5*blur*c.F/1400;b=cv2.GaussianBlur(o,(0,0),max(k,.6));mb=cv2.GaussianBlur(m,(0,0),1.)[...,None];o=o*(1-mb)+b*mb
    l=np.zeros((H//4,W//4),np.float32);q=c.p(np.array(LG,float));f=0
    for x,y,z in q:
        if z>1 and -300<x<W+300 and -300<y<H+300:
            s=c.F/z
            for i in(-1,0,1):cv2.circle(l,(int((x+i*s*1.1)/4),int(y/4)),max(1,int(s*.42/4)),1.,-1,cv2.LINE_AA)
    g=cv2.resize(l+cv2.GaussianBlur(l,(0,0),5)*1.2+cv2.GaussianBlur(l,(0,0),28)*3.2,(W,H));return screen(o,g[...,None]*np.array([1,.93,.95],np.float32))
def aura(im,mk,col,t,k=1.,up=46,sz=34):
    """chamas em volta da silhueta (mk 0/1)"""
    w,h=W//2,H//2;m=cv2.resize(mk.astype(np.float32),(w,h),interpolation=cv2.INTER_AREA);x,y=XX[::2,::2],YY[::2,::2];q=two(t);sz=max(sz/2,2);up=up/2
    b=0
    for i,(s,d) in enumerate(((.5,.25),(1.,.9),(1.7,2.0))):
        g=cv2.GaussianBlur(m,(0,0),sz*s);j=(samp(N2,x*.5/ (sz/14)**.5,y*.35+q*300)-.5)*sz*2.2;b=np.maximum(b,cv2.remap(g,(x/2+j*d).astype(np.float32),(y/2+up*d).astype(np.float32),cv2.INTER_LINEAR)*(1.5-.3*i))
    n=samp(N1,x*1.0/(sz/14)**.5,y*.42/(sz/14)**.5+q*520);v=np.clip((b*1.5+n*.8-.92)*2.6*k,0,1);v=.5*np.round(v*4)/4+.5*v
    return screen(im,cv2.resize(ramp(v*.86,col,.80),(W,H))*min(k,1)*.8+cv2.resize(cv2.GaussianBlur(m,(0,0),sz*2.2),(W,H))[...,None]*col*.35*k)
def ribbon(c,P,Q,col,a=1.):
    """rastro entre curvas P (externa) e Q (interna), mais novo no fim"""
    p=c.p(np.array(P));q=c.p(np.array(Q));l=np.zeros((H,W),np.float32);n=len(p)
    for i in range(n-1):
        if min(p[i,2],p[i+1,2],q[i,2])<.1:continue
        k=((i+1)/n)**1.5;t0=1-((i)/n)**.8;m=lambda j,f:p[j,:2]*(1-f)+q[j,:2]*f
        for f0,f1,v in((0,.25,1.),(.25,.6,.6),(.6,1,.25)):cv2.fillPoly(l,[np.array([m(i,f0),m(i+1,f0),m(i+1,f1),m(i,f1)],np.int32)],float(k*v),cv2.LINE_AA)
    return glow(np.clip(l*a,0,1),col,.8)
def btrail(c,t,col,d=.35,n=26,w=1.,a=1.,z=None):
    l=np.zeros((H,W),np.float32);l2=l.copy();P=c.p(np.array([ball(t-d*(1-i/n))[0] for i in range(n+1)]))
    for i in range(n):
        if P[i,2]<.3 or P[i+1,2]<.3:continue
        k=(i+1)/n;cv2.line(l,tuple(map(int,P[i,:2])),tuple(map(int,P[i+1,:2])),float(k*k),max(1,int(c.F/P[i+1,2]*BR*1.5*k*w)),cv2.LINE_AA);cv2.line(l2,tuple(map(int,P[i,:2])),tuple(map(int,P[i+1,:2])),float(k**3),max(1,int(c.F/P[i+1,2]*BR*.5*k*w)),cv2.LINE_AA)
    b=P[-1];R=c.F/b[2]*BR;hole=np.clip((np.hypot(XX-b[0],YY-b[1])-R*.92)/3,.0,1)[...,None]
    return (l[...,None]*col*.85*a+glow(np.clip(l2*a,0,1),col,.7))*hole
def net(im,c,z,t0,hit=True):
    s=max(t0,0);amp=1.25*math.exp(-s*1.6)*(1-math.exp(-s*14))*(1+.35*math.sin(s*16)*math.exp(-s*4)) if hit and t0>0 else 0
    def d(P):
        P=P.copy();r=np.exp(-((P[:,1]-3.0)**2+(P[:,2]-1.9)**2)/.9);P[:,0]+=amp*r*np.clip(P[:,0]/1.6,0,1);P[:,0]+=.05*np.sin(P[:,1]*3+t0*7)*np.clip(t0*4,0,1)*np.exp(-s);return P
    S=[];ys=np.arange(-3.66,3.67,.183);zs=np.arange(0,2.45,.163);xs=np.arange(0,1.65,.16);g=lambda A:S.append(d(np.array(A,float)))
    for y in ys:g([(1.6+.4*(1-z_/2.44),y,z_) for z_ in zs]);g([(x,y,2.44) for x in xs])
    for z_ in zs:g([(1.6+.4*(1-z_/2.44),y,z_) for y in ys]);[g([(x*(1+.25*(1-z_/2.44)),y,z_) for x in xs]) for y in(-3.66,3.66)]
    for x in xs:g([(x,y,2.44) for y in ys]);[g([(x,y,z_) for z_ in zs]) for y in(-3.66,3.66)]
    l=np.zeros((H,W),np.float32)
    for P in S:
        q=c.p(P)
        for a,b in zip(q,q[1:]):
            if a[2]<.15 or b[2]<.15:continue
            X=int((a[0]+b[0])/2);Y=int((a[1]+b[1])/2)
            if 0<=X<W and 0<=Y<H and z[Y,X]<(a[2]+b[2])/2:continue
            if abs(a[0])>9e3 or abs(b[0])>9e3 or abs(a[1])>9e3 or abs(b[1])>9e3:continue
            w=c.F/((a[2]+b[2])/2)*.016;cv2.line(l,(int(a[0]*8),int(a[1]*8)),(int(b[0]*8),int(b[1]*8)),min(.85,.35+w*.25),max(1,int(round(w))),cv2.LINE_AA,3)
    return im*(1-l[...,None]*.9)+l[...,None]*np.array([.93,.90,.92],np.float32)*.9
def scene(c,t,acts,bt=None,col=None,au=None,sq=None,wallt=0,blur=2.2,lt=(-.4,-.5,.85),withgoal=True,netT=None,lw=1.):
    p,s=ball(t);ac=list(acts)+([ballm(p,s,sq)] if bt!=False else []);gi=len(ac)
    if withgoal:ac+=goal()
    im=bg(c,wallt,blur);im=im*(1-.62*shadow(c,ac)[...,None]);r,z,ids=render(c,ac,lt,lw)
    if withgoal and netT is not None:pass
    if au:
        for i,cl,k in au:
            J=ac[i]['J'];d=np.linalg.norm(J['che']-c.e);im=aura(im,ids==i,cl,wallt+i,k,up=c.F/d*.16,sz=c.F/d*.085)
    im=comp(im,r)
    if withgoal:im=net(im,c,z,-1 if netT is None else netT,netT is not None)
    return im,ids,z
def bars(im,k):h=int(120*k);im[:h]=0;im[H-h:]=0;return im
def card(im,u,name,num,role,col):
    k=out(u/.25);x=lerp(-700,70,k);y=H-290
    P=np.array([[x-90,y],[x+640,y],[x+600,y+150],[x-130,y+150]],np.int32);m=np.zeros((H,W),np.float32);cv2.fillPoly(m,[P],1.,cv2.LINE_AA);im=over(im,np.full_like(im,.03),m[...,None]*.85)
    m[:]=0;cv2.fillPoly(m,[np.array([[x-90,y+150],[x+600,y+150],[x+597,y+160],[x-90,y+160]],np.int32)],1.,cv2.LINE_AA);im=over(im,np.ones_like(im)*col,m[...,None])
    im=text(im,str(num),x+85,y+76,140,col,anchor='mm',shear=.12);im=text(im,name,x+185,y+55,66,font=F,anchor='lm',shear=.12);return text(im,role,x+178,y+115,42,(.85,.8,.82),font=B,anchor='lm')
def speed(im,t,ang,a=.5,seed=0,n=34):
    r=np.random.default_rng(int(t*12)+seed);l=np.zeros((H,W),np.float32);c,s=math.cos(ang),math.sin(ang)
    for i in range(n):
        x,y=r.random()*W,r.random()*H;L=r.uniform(200,800)
        if abs(y-H/2)<H*.22 and r.random()<.8:continue
        cv2.line(l,(int(x-c*L),int(y-s*L)),(int(x+c*L),int(y+s*L)),float(r.uniform(.3,1)),int(r.integers(1,5)),cv2.LINE_AA)
    return screen(im,(l*a)[...,None]*WHT)
# ================= PLANOS
def c1(u,d):
    t=-2.35+u*.98;p=diego(t)['pos'];x=u/d;c=Cam((p[0]+lerp(4.6,3.1,x),p[1]+lerp(3.6,2.5,x),lerp(.55,.85,x)),(p[0]+.35,p[1]+.1,.92),42,-.05)
    im,ids,_=scene(c,t,[actor('diego',diego(t),rim=.9,sway=(-.2,0,.05)),actor('def',defender(3,t))],au=[(0,PINK,.55)],wallt=u)
    im=speed(im,u,.03,.35);return card(im,u-.25,'DIEGO GONZALEZ',10,'MEIO-CAMPISTA',PINK) if u>.25 else im
def c2(u,d):
    w=lerp(1000,800,ease(u/d));cx,cy=985,1215;im=art('d_port',cx,cy,w,u,rot=lerp(-.04,0,u/d),pulse=.5);g=np.clip((u-.3)/.1,0,1)*np.exp(-max(u-.4,0)*2.5)
    if g>0:im=screen(im,flare(*A.loc(1190,1065,cx,cy,w),1.5*g,PINK))
    im=screen(im,embers(u,PINK,45,3));im[:150]=0;im[H-150:]=0;return sub(im,'Vai, Akari!') if u>.25 else im
def c3(u,d):
    t=.05+u*.72;p=akari(t)['pos'];x=u/d;c=Cam((p[0]+lerp(5.2,3.4,x),p[1]-lerp(2.6,1.5,x),lerp(.5,.8,x)),(p[0]+.2,p[1],.98),40,.05)
    im,_,_=scene(c,t,[actor('akari',akari(t),rim=.9,sway=(-.35,.05,.1)),actor('def',defender(0,t)),actor('def',{**defender(0,t+.21),'pos':defender(0,t+.21)['pos']+np.array([-1.6,-2.9,0])},num=3)],au=[(0,BLUE,.6)],bt=False,wallt=u+3)
    im=speed(im,u,-.03,.35,3);return card(im,u-.2,'AKARI CHIBIAKA',9,'ATACANTE',BLUE) if u>.2 else im
def warp(u,K):return float(np.interp(u,[k[0] for k in K],[k[1] for k in K]))
def foottrail(who,t,n=14,d=.16,key='toeR',ink_='kR'):
    P,Q=[],[]
    for i in range(n+1):
        J=solve(who(t-d*(1-i/n)))[1];P.append(J[key]);Q.append(J[key]*.55+J[ink_]*.45)
    return P,Q
def c4(u,d):
    t=warp(u,[(0,-.62),(.35,-.26),(.95,-.035),(1.0,0),(1.08,.0),(1.2,.06),(1.45,.24),(1.75,.42)]);x=u/d;h=u-1.0;sh=shake(u,.05*math.exp(-h*6)) if h>0 else (0,0)
    c=Cam((-15.0+sh[0]-.2*x,-25.45+.2*x+sh[1],lerp(.35,.55,x)),(-12.6,-27.05+.25*x,lerp(.78,.9,x)),46,-.07);sq=(np.array([.05,1,.4]),1.35) if 0<=h<.1 else None
    im,ids,_=scene(c,t,[actor('diego',diego(t),1 if h>-.1 else 0,rim=1.1)],au=[(0,PINK,.65+.5*ease(u/.95))],sq=sq,wallt=u,withgoal=False,lt=(-.6,.5,.8))
    if t>-.14:P,Q=foottrail(diego,t,key='toeL',ink_='kL');im=screen(im,ribbon(c,P,Q,PINK))
    bx,by,_=c.p(B0)[0]
    if .3<u<1:im=screen(im,(np.exp(-np.hypot(XX-bx,YY-by)/(60+90*u))*.7*u)[...,None]*PINK);im=screen(im,lightning(u,PINK,[((bx,by),(bx-420,by-500)),((bx,by),(bx+480,by-350))],1,.2,4,2)*(u>.6))
    if h>=-.001:
        D,dm=debris(h*.8,bx,by,PINK,3,50,.8);im=over(im,D,dm);r=np.hypot(XX-bx,(YY-by)*2.6);im=screen(im,(np.exp(-((r-1900*out(h/.5,2.5))/55)**2)*math.exp(-h*3.5))[...,None]*(PINK*.7+.3))
        im=screen(im,flare(bx,by,2.2*math.exp(-h*7),PINK));im=screen(im,btrail(c,t,PINK,.12,w=1.));im=ca(im,8*math.exp(-h*7));i=int(round(h*24))
        if i==0:im=np.ones_like(im)
        if i in(1,2):im=impact(im,bx,by,i==1,u)
    return im
def c5(u,d):
    t=warp(u,[(0,.20),(d,1.50)]);p,_=ball(t);x=u/d;v=ball(t+.02)[0]-p;v/=np.linalg.norm(v)
    c=Cam(p-v*lerp(2.3,3.0,x)+np.array([lerp(-.5,-.9,x),0,lerp(.25,.75,x)]),p+v*3+np.array([0,0,lerp(.3,-.9,x)]),lerp(52,44,x),lerp(-.12,.08,x))
    im,_,_=scene(c,t,[actor('akari',akari(t),rim=1.),actor('def',defender(0,t)),actor('def',defender(1,t)),actor('def',defender(2,t)),actor('gk',keeper(t))],au=[(0,BLUE,.8)],wallt=u,blur=2.8)
    q=c.p(p)[0];im=screen(im,btrail(c,t,PINK,.22,w=.8));l=np.exp(-np.hypot(XX-q[0],YY-q[1])/60);im=screen(im,(l*.5)[...,None]*PINK);im=screen(im,lightning(u,PINK,[((q[0],q[1]),(q[0]-160,q[1]+130)),((q[0],q[1]),(q[0]+170,q[1]+90))],4,.25,3,1))
    im=rblur(im,W/2,H/2,.05);r=radial(u,W/2,H/2,760,60,3)[...,None];return screen(im,r*.35*WHT)
def c6(u,d):
    w=lerp(1050,860,ease(u/d));cx,cy=865,880;im=art('n_front',cx,cy,w,u+3,rot=lerp(.05,0,u/d),pulse=.6)
    for x,c,t0 in((605,A.GR,.10),(1126,BLUE,.28)):
        g=np.clip((u-t0)/.06,0,1)*(.45+.75*np.exp(-max(u-t0-.06,0)*5))
        if g>0:im=screen(im,flare(*A.loc(x,862,cx,cy,w),1.4*g,c))
    im=screen(im,embers(u,BLUE,45,5));im[:150]=0;im[H-150:]=0;return sub(im,'Essa é minha.') if u>.2 else im
def c7(u,d):
    t=TC+warp(u,[(0,-.42),(.5,-.10),(.85,0),(1.0,.02),(1.35,.12),(1.9,.32)]);h=u-.85;x=u/d
    c=Cam((lerp(-7.6,-6.4,x),lerp(-2.9,-2.7,x),lerp(1.0,1.1,x)),(lerp(-9.0,-7.75,x),.4,lerp(1.2,1.22,x)),43,-.04)
    im,ids,_=scene(c,t,[actor('akari',akari(t),1 if h>.3 else 0,rim=1.,sway=(-.15,.05,.12)),actor('def',defender(0,t)),actor('def',defender(2,t))],au=[(0,BLUE,.75)],wallt=u*.6,lt=(.35,-.7,.75))
    im=screen(im,btrail(c,t,PINK,.16,w=.8,a=.9)) if h<0 else im
    if h>=0:
        q=c.p(BC)[0]
        for k in(0,.12):
            r=np.hypot(XX-q[0],YY-q[1]);R=900*out((h-k)/.6,2.2);im=screen(im,(np.exp(-((r-R)/(16+10*k))**2)*math.exp(-(h-k)*4)*(h>=k))[...,None]*(BLUE*.6+.4))
        im=screen(im,flare(q[0],q[1],1.4*math.exp(-h*8),BLUE));i=int(round(h*24))
        if i==0:im=impact(im,q[0],q[1],False,u,.12)
        im=ca(im,6*math.exp(-h*8))
    return im
def c8(u,d):
    t=TC+warp(u,[(0,.30),(.35,.44),(1.05,.585),(1.25,.655),(1.3,.66),(1.40,.665),(1.62,.76),(2.0,.95)]);h=u-1.3;x=min(u/1.3,1);e=ease(x);sh=shake(u,.05*math.exp(-h*5)) if h>0 else shake(u,.006*x);ang=lerp(-1.1,-1.47,e);R=lerp(3.9,2.75,e);T=mot.VPOS+np.array([lerp(-.35,.32,e),lerp(.1,.18,e),0])
    c=Cam((T[0]+R*math.cos(ang),T[1]+R*math.sin(ang)+sh[0],lerp(1.0,.42,e)+sh[1]),(T[0],T[1],lerp(1.15,1.0,e)),46,lerp(-.05,.12,e));sq=(np.array([1,.2,.1]),.72) if 0<=h<.1 else None
    im,ids,_=scene(c,t,[actor('akari',akari(t),1,rim=1.25,sway=(-.12,.10,.12*x))],au=[(0,BLUE,.7+.6*e)],sq=sq,wallt=u*.5,withgoal=False,lt=(.7,-.35,.65),blur=3.5)
    im=im if h>0 else im*lerp(1,.82,e)+0;q=c.p(ball(t)[0])[0];b=c.p(VPT)[0]
    if t>TC+.52:P,Q=foottrail(akari,t,18,.15);im=screen(im,ribbon(c,P,Q,BLUE,1.1))
    if h<0:
        im=screen(im,(np.exp(-np.hypot(XX-q[0],YY-q[1])/(70+60*e))*.3*e)[...,None]*BLUE)
        if .45<x<.93:im=screen(im,lightning(u,BLUE,[((q[0],q[1]),(q[0]-500,q[1]-380)),((q[0],q[1]),(q[0]+520,q[1]-300)),((q[0],q[1]),(q[0]+260,q[1]+430))],2,.2,5,2));im=over(im,np.zeros_like(im),radial(u,W/2,H/2,700,70,3)[...,None]*(x-.45)*1.5)
    else:
        rr=np.hypot(XX-b[0],YY-b[1]);im=screen(im,(np.exp(-((rr-1700*out(h/.5,2.4))/50)**2)*math.exp(-h*3.5))[...,None]*(BLUE*.6+.4));im=screen(im,flare(b[0],b[1],2.6*math.exp(-h*6),BLUE));D,dm=debris(h*.7,b[0],b[1]+160,BLUE,5,50,.7);im=over(im,D,dm)
        im=screen(im,btrail(c,t,BLUE,.05,w=1.1));im=over(im,np.zeros_like(im),radial(u,b[0],b[1],520,90,6)[...,None]*.85*math.exp(-h*2));im=ca(im,10*math.exp(-h*6));i=int(round(h*24))
        if i==0:im=np.ones_like(im)
        if i in(1,2,4):im=impact(im,b[0],b[1],i!=2,u)
    return im
def c9(u,d):return A.nS(u,d)
def c10(u,d):
    t=TV+warp(u,[(0,.0),(d,.285)]);x=u/d;p,_=ball(t);c=Cam((lerp(-7.6,-4.6,x),lerp(-1.6,-.7,x),lerp(.75,1.0,x)),(0,lerp(.9,1.7,x),lerp(1.1,1.45,x)),50,lerp(.10,-.05,x))
    im,_,_=scene(c,t,[actor('gk',keeper(t),1),actor('def',defender(2,t),num=3)],wallt=u,sq=(GP-VPT,1.35),blur=1.5,lt=(-.7,-.3,.7))
    im=screen(im,btrail(c,t,BLUE,.22,30,1.25));q=c.p(p)[0];r=np.hypot(XX-q[0],YY-q[1]);im=screen(im,(np.exp(-r/(90))*.45)[...,None]*(BLUE*.7+.3));im=screen(im,lightning(u,BLUE,[((q[0],q[1]),(q[0]-330,q[1]+260)),((q[0],q[1]),(q[0]+300,q[1]+200)),((q[0],q[1]),(q[0]-60,q[1]-330))],3,.22,5,2))
    b=rblur(im,q[0],q[1],.10);k=np.clip((r-160)/300,0,1)[...,None];im=over(im,b,k);return over(im,np.zeros_like(im),radial(u,q[0],q[1],520,80,3)[...,None]*.8)
def c11(u,d):
    t=TV+TG+warp(u,[(0,-.045),(.14,0),(.45,.09),(d,.75)]);h=t-TV-TG;sh=shake(u,.05*math.exp(-h*6)) if h>0 else (0,0);c=Cam((4.6,.2+sh[0],1.0+sh[1]),(.2,1.75,1.45),50,-.06);s=t-TV-TG
    ak=akari(TV+.35+max(h,0)*.6);im,_,_=scene(c,t,[actor('gk',keeper(TV+.30+h*.6),1),actor('akari',ak,1,rim=.8)],wallt=u,netT=s,lt=(.6,-.2,.8),au=[(1,BLUE,.5)])
    if h<.2:im=screen(im,btrail(c,min(t,TV+TG+.05),BLUE,.10,20,1.1,a=min(1,1-max(h,0)*5)))
    if h>=0:
        q=c.p(ball(t)[0])[0];r=np.hypot(XX-q[0],YY-q[1]);im=screen(im,flare(q[0],q[1],2.*math.exp(-h*14),BLUE));im=screen(im,(np.exp(-((r-1500*out(h/.35,2.3))/45)**2)*math.exp(-h*8))[...,None]*(BLUE*.6+.4));i=int(round((u-.14)*24))
        if i in(0,1):im=impact(im,q[0],q[1],i==0,u)
        im=ca(im,8*math.exp(-h*12))
    return im
def cele(t):
    x=-2.2*math.exp(-t*2.4);a=math.exp(-t*3);w=.04*math.sin(t*22)*math.exp(-t);return pose(pos=(-9+x,4+x*.3,.50+.12*a),yaw=17,pitch=-10+18*a,bend=-14,fL=(-.40,.10,-.40),fR=(-.40,-.10,-.40),tL=70,tR=70,kL=(.6,.45,-1),kR=(.6,-.45,-1),hL=(.02+w,.40,.30),hR=(.02-w,-.40,.30),eL=(-.3,.7,-.7),eR=(-.3,-.7,-.7),hb=-16)
def c12(u,d):
    x=u/d;q=cele(u);p=q['pos'];c=Cam((p[0]+lerp(3.7,2.35,ease(x)),p[1]+lerp(.2,-.6,x),lerp(.35,.45,x)),(p[0],p[1],lerp(.95,1.0,x)),44,lerp(-.08,.05,x));dg=run(u*2.6,(-16.5+u*3.0,5.6+u*.1),0);dg['hL']=np.array([.05,.22,.42]);dg['hR']=np.array([.05,-.22,.42])
    im,_,_=scene(c,-3,[actor('akari',q,1,rim=1.2,sway=(-.15,0,.25)),actor('diego',dg,1,rim=.8)],bt=False,au=[(1,PINK,.6),(0,BLUE,1.2)],wallt=u*2,withgoal=False,lt=(.7,-.4,.7),blur=3)
    im=screen(im,embers(u,BLUE,90,6,up=900,sz=7));D,dm=debris(u*.7,W/2,H*.92,BLUE,9,40,.6);im=over(im,D,dm);im=screen(im,lightning(u,BLUE,[((W/2,H),(60,H*.45)),((W/2,H),(W-60,H*.4))],7,.16,6,2)*(u<1.2))
    if u>.35:
        s=lerp(2.6,1,out((u-.35)/.15));k=shake(u,12*math.exp(-(u-.35)*4)+2);im=text(im,'GOOOOOOL!!!',W/2+k[0],H-150+k[1],210*s,stroke=13,shear=.14)
    i=int(round(u*24));return impact(im,W/2,H/2,i==0,u) if i<2 else im
def c13(u,d):
    k=out(u/.28);z=1-.06*u/d;sh=shake(u,14*math.exp(-u*5));a=np.clip(art('d_raiva',lerp(1000,590,k),410,880*z,u,sh=sh,pulse=.5)*1.15,0,1);b=art('n_raiva',lerp(100,900,k),810,1500*z,u+2,sh=sh,pulse=.5)
    l=W/2+(H/2-YY)*.32;m=np.clip((XX-l)/2+.5,0,1)[...,None];im=over(np.roll(a,-300,1),np.roll(b,330,1),m);P=(W/2+H/2*.32,-20);Q=(W/2-H/2*.32,H+20)
    if u<1.0:im=screen(im,(lightning(u,PINK,[(P,Q)],1,.05,9)+lightning(u,BLUE,[(P,Q)],2,.06,7))*(1-u))
    im=screen(im,embers(u,PINK,40,8)*(1-m)+embers(u,BLUE,40,9)*m);im=im*(1-.85*np.clip((YY-H*.62)/(H*.22),0,1))[...,None]
    if u>.35:
        s=lerp(2.2,1,out((u-.35)/.15))
        for x,n,nm,rl,c in((W*.25,'10','DIEGO GONZALEZ','ASSISTÊNCIA',PINK),(W*.75,'9','AKARI CHIBIAKA','GOL',BLUE)):im=text(im,n,x,H-265,200*s,c,stroke=10,shear=.14);im=text(im,nm,x,H-135,62,stroke=5,shear=.1);im=text(im,rl,x,H-70,46,(.85,.8,.82),font=B,stroke=3)
    return screen(im,np.full_like(im,max(0,1-u*5)))*min(1,(d-u)/.35)
SH=[(c1,1.75),(c2,1.0),(c3,1.5),(c4,1.75),(c5,1.5),(c6,.875),(c7,1.875),(c8,2.0),(c9,.625),(c10,1.0),(c11,1.25),(c12,2.625),(c13,2.25)]
A.SH=SH;A.T=[0]
for _,d_ in SH:A.T.append(A.T[-1]+d_)
NF=round(A.T[-1]*24)
if __name__=='__main__':
    a=sys.argv
    if a[1]=='info':print(A.T,NF)
    elif a[1]=='prev':
        for i in map(int,a[2:]):cv2.imwrite(f'fr2/p{i:04d}.jpg',cv2.resize(A.frame(i),(576,432),interpolation=cv2.INTER_AREA))
    else:
        import os,time
        # reserva de quadros por arquivo (balanceia a carga)
        for i in range(int(a[2]),int(a[3])):
            o=f'fr2/f{i:04d}.jpg'
            try:os.close(os.open(o+'.lk',os.O_CREAT|os.O_EXCL))
            except FileExistsError:continue
            cv2.imwrite(o,A.frame(i),[1,95])
