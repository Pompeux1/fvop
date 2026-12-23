import cv2,numpy as np,math
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1)
import os;AK=os.environ.get('AK','ak')
W,H,FPS=1080,1920,30
YY,XX=np.mgrid[0:H,0:W].astype(np.float32);Yq,Xq=np.mgrid[0:H//4,0:W//4].astype(np.float32)
f3=lambda *a:np.array(a,np.float32)
BL=f3(1.,.46,.10);GR=f3(.35,1.,.30);WH=f3(1,1,1)
def tn(S=512,seed=1,oct=5):
    r=np.random.default_rng(seed);o=np.zeros((S,S),np.float32);A=1
    for k in range(oct):
        n=4*2**k;g=np.pad(r.random((n,n)).astype(np.float32),2,mode='wrap');z=S//n;o+=A*cv2.resize(g,None,fx=z,fy=z,interpolation=cv2.INTER_CUBIC)[2*z:2*z+S,2*z:2*z+S];A*=.55
    return (o-o.min())/(o.max()-o.min())
N1,N2,N3=[tn(seed=s) for s in(1,2,3)]
sa=lambda N,x,y:cv2.remap(N,(x%511).astype(np.float32),(y%511).astype(np.float32),1,borderMode=cv2.BORDER_WRAP)
lerp=lambda a,b,x:a+(b-a)*x
def ease(x):x=min(max(x,0),1);return x*x*(3-2*x)
def out(x,p=4):return 1-(1-min(max(x,0),1))**p
def ss(a,b,x):x=np.clip((x-a)/(b-a),0,1);return x*x*(3-2*x)
def screen(a,b):return 1-(1-np.clip(a,0,1))*(1-np.clip(b,0,1))
def over(a,c,m):return a*(1-m)+c*m
def blur(a,s):
    if s<.4:return a
    k=1
    while s/k>5 and k<16:k*=2
    if k==1:return cv2.GaussianBlur(a,(0,0),s)
    b=cv2.GaussianBlur(cv2.resize(a,(a.shape[1]//k,a.shape[0]//k),interpolation=cv2.INTER_AREA),(0,0),s/k);return cv2.resize(b,(a.shape[1],a.shape[0]))
# ---------- arte
IR=dict(face=[(412,697,30),(612,697,30)],eyes=[(230,945,80),(835,945,80)],run=[(490,324,15),(590,323,15)],back=[(597,187,13),(627,210,9)],vol=[(396,386,13),(462,388,13)])
_c={}
def art(n):
    if n in _c:return _c[n]
    a=cv2.imread(f'{AK}/{n}.png',-1).astype(np.float32)/255;al=a[...,3:];C=a[...,:3];h,w=al.shape[:2]
    if n=='face':al[3000:]=0;al=np.where(np.arange(h)[:,None,None]>2980,0,al).astype(np.float32)
    Y,X=np.mgrid[0:h,0:w].astype(np.float32);m=np.zeros((h,w),np.float32)
    for x,y,q in IR[n]:m=np.maximum(m,np.clip((q*2-np.hypot(X-2*x,Y-2*y))/6,0,1))
    sat=(C.max(2)-C.min(2))/(C.max(2)+.05);m*=ss(.38,.6,sat)*ss(.12,.3,C.max(2))*(np.argmax(C,2)!=2)
    g=(C@f3(.114,.587,.299))[...,None];D=over(g*f3(1.05,.99,.99),C,.42)            # personagem dessaturado
    D=np.clip((D-.03)*1.06,0,1);D=over(D,C,m[...,None]);E=C*m[...,None]
    P=np.dstack([D*al,al,E]).astype(np.float32);_c[n]=[P,cv2.resize(P,(w//2,h//2),interpolation=cv2.INTER_AREA)];return _c[n]
def smp(P,X,Y):
    X=X.astype(np.float32);Y=Y.astype(np.float32);return np.dstack([cv2.remap(P[...,:4],X,Y,1,borderMode=0),cv2.remap(P[...,4:],X,Y,1,borderMode=0)])
def place(n,cx,cy,s,ox=W/2,oy=H/2,rot=0,warp=None,src=None):
    """(cx,cy) da arte (1024x1536) no ponto (ox,oy) da tela; s = px de tela por px de arte"""
    c,k=math.cos(rot)/s,math.sin(rot)/s;dx=XX-ox;dy=YY-oy;X=cx+c*dx+k*dy;Y=cy-k*dx+c*dy
    if warp:X,Y=warp(X,Y)
    P=src or art(n);i=0 if s>1.05 else 1;q=2-i;return smp(P[i],X*q,Y*q)
# ---------- deformacoes (tela->arte)
def hair(X,Y,t,cx,cy,r0,r1,A,ymax):
    d=np.hypot(X-cx,(Y-cy)*.9);w=ss(r0,r1,d)*(1-ss(ymax-120,ymax,Y));return X+A*w*(np.sin(t*2.6+Y*.011+d*.012)+.45*np.sin(t*5.3+Y*.023)),Y+A*.6*w*np.sin(t*3.1+X*.012)
UPx=[60,150,250,330,390,445];UPy=[893,904,915,938,972,992];LOy=[904,980,995,996,994,993]
def lids(X,Y,o,k=1.,x0=0,y0=0):
    """o: abertura; coordenadas do close, com escala k e origem"""
    if o>=.999:return X,Y
    x=(X-x0)/k;y=(Y-y0)/k
    for m in(0,1):
        q=1065-x if m else x;xx=np.clip(q,40,470);u=np.interp(xx,UPx,UPy).astype(np.float32);l=np.interp(xx,UPx,LOy).astype(np.float32)+4;w=ss(20,75,q)*(1-ss(430,475,q))
        lid=lerp(u,l-(l-u)*o,w);top=u-115;s=top+(y-top)*(u-top)/np.maximum(lid-top,1);y=np.where((y>top)&(y<lid)&(w>0),s,y)
    return X,(y*k+y0).astype(np.float32)
def fwarp(t,yaw=0,pit=0,o=1,br=1.):
    def f(X,Y):
        w=1-ss(860,1060,Y);r=np.clip(1-((X-512)/330)**2-((Y-600)/480)**2,0,1);z=np.sqrt(r);Xn=X+yaw*w*(z*46-10);Yn=Y+pit*w*(z*30-6)+br*6*math.sin(t*2.1)*ss(900,1300,Y)+br*3*math.sin(t*2.1-.5)*w
        Xn=Xn+(X-512)*.012*br*math.sin(t*2.1)*ss(950,1300,Y);Xn,Yn=hair(Xn,Yn,t,512,680,235,420,13,1010);return lids(Xn,Yn,o,.3306,412-230*.3306,697-945*.3306)
    return f
def rotw(X,Y,px,py,a,w):
    c,s=np.cos(a*w),np.sin(a*w);dx=X-px;dy=Y-py;return px+c*dx+s*dy,py-s*dx+c*dy
def rwarp(t,ph):
    def f(X,Y):
        X,Y=rotw(X,Y,745,250,.20*math.sin(ph),ss(745,870,X)*(1-ss(600,680,Y)));X,Y=rotw(X,Y,365,940,-.12*math.sin(ph+.6),ss(940,1090,Y)*(1-ss(385,422,X))*(1-ss(1290,1330,Y)))
        g=.10*math.sin(ph)*ss(700,1300,Y)*ss(330,440,X);X=X+(X-490)*g;Y=Y+(Y-700)*g*.6
        return hair(X,Y,t*2,540,270,90,220,11,480)
    return f
def bwarp(t):
    def f(X,Y):
        Y=Y+4*math.sin(t*2.)*(1-ss(500,900,Y));X=X+(X-480)*.012*math.sin(t*2.)*np.exp(-((Y-420)/200)**2);X,Y=rotw(X,Y,520,250,.055*math.sin(t*.9+.6),1-ss(215,300,Y));return hair(X,Y,t,570,190,55,170,8,330)
    return f
LEG=np.array([(503,636),(446,690),(418,752),(417,842),(520,822),(588,768),(660,772),(770,730),(850,716),(905,716),(1023,625),(1023,480),(900,486),(800,556),(720,606),(590,620)],float)
def legsplit():
    if 'lb' in _c:return
    P=art('vol')[0];h,w=P.shape[:2];m=np.zeros((h,w),np.uint8);cv2.fillPoly(m,[np.round(LEG*2).astype(np.int32)],255);m=cv2.GaussianBlur(m.astype(np.float32)/255,(0,0),1.2)[...,None]
    L=P*m;B=P*(1-m);Y,X=np.mgrid[0:h,0:w].astype(np.float32);d=(np.clip((95-np.hypot(X/2-468,Y/2-728))/4,0,1))[...,None]*m;fill=np.dstack([np.full((h,w,3),.085,np.float32),np.ones((h,w,1),np.float32),np.zeros((h,w,3),np.float32)]);B=B+fill*d*(1-B[...,3:4])
    hf=lambda a:[a.astype(np.float32),cv2.resize(a,(w//2,h//2),interpolation=cv2.INTER_AREA).astype(np.float32)];_c['lb']=hf(B);_c['ll']=hf(L)
def volley(cx,cy,s,ox,oy,rot,t,ang,ls=1.,blr=0.,only=None):
    legsplit();hw=lambda X,Y:hair(X,Y,t*1.4,420,330,70,190,10,470)
    B=place('vol',cx,cy,s,ox,oy,rot,hw,_c['lb'])
    def lw(a):
        def f(X,Y):
            c,k=math.cos(a)/ls,math.sin(a)/ls;dx=X-455;dy=Y-735;return 455+c*dx+k*dy,735-k*dx+c*dy
        return f
    n=5 if blr>.02 else 1;L=sum(place('vol',cx,cy,s,ox,oy,rot,lw(ang+(blr*(j/(n-1)-.5) if n>1 else 0)),_c['ll']) for j in range(n))/n
    return L+B*(1-L[...,3:4])
# ---------- efeitos
def glow(m,cols,s=(6,22,70),g=(.9,.7,.5)):return sum(blur(m,a)[...,None]*b for a,b in zip(s,g))*cols
def eyeglow(P,k):
    E=P[...,4:7];return screen(blur(E,5)*1.4*k+blur(E,16)*3.2*k+blur(E,60)*7*k,E*.35*k)
def split(P0,cxs):return ss(cxs-160,cxs+160,XX)[...,None]
def duo(x0,wid=170.):m=ss(x0-wid,x0+wid,XX)[...,None];return GR*(1-m)+BL*m
def aura(im,a,col,t,k=1.,up=1.):
    m=cv2.resize(a,(W//4,H//4),interpolation=cv2.INTER_AREA);q=math.floor(t*15)/15;b=0
    g=cv2.GaussianBlur(m,(0,0),5)
    for j in range(9):
        n=(sa(N2,Xq*1.5+j*5,Yq*1.1+q*230)-.5)*(8+j*4.6);b=np.maximum(b,cv2.remap(g,Xq+n,Yq+j*8.5*up,1)*(1-j*.085))
    n=sa(N1,Xq*2.4,Yq*.95+q*430)*.7+sa(N3,Xq*4,Yq*1.6+q*600)*.3;v=np.clip((b*1.45+n*.95-1.02)*3*k,0,1);b=0;v=.6*np.round(v*4)/4+.4*v;v=cv2.GaussianBlur(v.astype(np.float32),(0,0),.8);v=cv2.resize(v.astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC);v=np.clip(v,0,1)[...,None]
    im=screen(im,blur(cv2.resize(m,(W,H)),70)[...,None]*col*.42*k);fl=cv2.resize(sa(N1,Xq*1.6+40,Yq*.8+q*380),(W,H))[...,None];h=np.clip((v-.80)/.2,0,1)*np.clip((fl-.50)/.16,0,1);return screen(im,np.clip(v*1.4,0,1)*col*(.30+.45*v+.35*fl*v)+h*(1-col)*.55)
def comp(im,P,rim=None,rk=1.,dark=1.):
    a=P[...,3:4];c=P[...,:3]*dark
    if rim is not None:
        e=np.clip(1-blur(P[...,3],7),0,1)*P[...,3];e2=np.clip(1-blur(P[...,3],26),0,1)*P[...,3];c=screen(c,(np.clip(e*2.2-.35,0,1)*1.0+e2*.55)[...,None]*rim*rk)
    return im*(1-a)+c
def bolt(l,p,q,r,amp,w,d=7):
    P=[np.array(p,float),np.array(q,float)]
    for i in range(d):
        Q=[]
        for a,b in zip(P[:-1],P[1:]):v=b-a;Q+=[a,(a+b)/2+np.array([-v[1],v[0]])*r.normal(0,amp)]
        P=Q+[P[-1]];amp*=.92
    n=len(P)
    for i in range(n-1):cv2.line(l,tuple(int(v*4) for v in P[i]),tuple(int(v*4) for v in P[i+1]),1.,max(1,int(w*(1-.75*i/n))),cv2.LINE_AA,2)
    return P
def light(im,t,segs,col,seed=0,amp=.16,w=5,k=1.,br=3):
    r=np.random.default_rng(seed*977+int(t*15));l=np.zeros((H,W),np.float32)
    for p,q in segs:
        P=bolt(l,p,q,r,amp,w)
        for _ in range(br):i=r.integers(len(P)//6,len(P)-2);v=(np.array(q)-p);a=r.uniform(-1.1,1.1);v=np.array([v[0]*math.cos(a)-v[1]*math.sin(a),v[0]*math.sin(a)+v[1]*math.cos(a)])*r.uniform(.15,.4);bolt(l,P[i],P[i]+v,r,amp,max(1,w*.5),5)
    return screen(im,(l[...,None]*(.6+.4*col)+glow(l,col,(5,18,55),(1.5,1.6,1.5)))*k)
def embers(im,t,col,n=60,seed=1,up=260,sz=5,wind=60,k=1.):
    l=np.zeros((H,W),np.float32)
    for x,y,s,p,z in np.random.default_rng(seed).random((n,5)):
        X=(x*W*1.2+wind*t*(1+z)+50*math.sin(t*2+p*9))%(W*1.2)-W*.1;Y=(y*H-t*up*(.5+s))%H;v=np.array([wind*(1+z)+100*math.cos(t*2+p*9),-up*(.5+s)])*.03;q=(X+v[0],Y+v[1]);cv2.line(l,(int(X*4),int(Y*4)),(int(q[0]*4),int(q[1]*4)),float((.5+.5*s)*(.6+.4*math.sin(t*11+p*30))),max(1,int(1+s*s*sz)),cv2.LINE_AA,2)
    return screen(im,(l[...,None]*(.5+.5*col)+glow(l,col,(4,16),(1.2,1.4)))*k)
def shards(im,t,col,front,n=16,seed=4,k=1.,c=None):
    """estilhacos de vidro girando; front: desfocados e grandes"""
    r=np.random.default_rng(seed+front*50);l=np.zeros((H,W,3),np.float32);m=np.zeros((H,W),np.float32);e=np.zeros((H,W),np.float32)
    for _ in range(n):
        x,y,s,p,z=r.random(5);A=r.uniform(.55,1.,5);ax=r.uniform(-1,1,3)
        if front:x=.02+.14*x if p<.5 else .84+.16*x
        S=(150+130*s) if front else 22+62*s*s;X=x*W+28*math.sin(t*.8+p*9)*(1+front);Y=(y*1.2-.1)*H+34*math.sin(t*.9+z*9)*(1+front)-t*(24+front*40);Y=(Y+200)%(H+400)-200
        if c is not None:X=c[0]+(X-c[0])*c[2];Y=c[1]+(Y-c[1])*c[2]
        a=t*(.5+z)*(1 if p<.5 else -1)+p*9;q=np.array([[math.cos(i*1.2566+.4*A[i]),math.sin(i*1.2566+.4*A[i])] for i in range(5)])*A[:,None]*S*np.array([1,.62]);b=math.cos(t*.9*ax[0]+z*7);q[:,1]*=.25+.75*abs(b);R=np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]]);q=(q@R.T+[X,Y])
        sh=.05+.30*max(b,0)**3;cv2.fillPoly(l,[(q*4).astype(np.int32)],(sh*1.2,sh*1.05,sh),cv2.LINE_AA,2);cv2.fillPoly(m,[(q*4).astype(np.int32)],1.,cv2.LINE_AA,2);cv2.polylines(e,[(q*4).astype(np.int32)],True,.95,5 if front else 2,cv2.LINE_AA,2)
    B=15 if front else 1.;m=blur(m,B)[...,None]*k;l=blur(l,B);im=im*(1-m*.93)+l*k;return screen(im,(blur(e,B)[...,None]*(1.3 if front else .9)+glow(e,WH,(10,),(.5,)))*col*k)
def radial(t,cx,cy,r0,n=80,seed=1,w=.012,L=2400):
    r=np.random.default_rng(seed*31+int(t*20));l=np.zeros((H//2,W//2),np.float32)
    for a,b,c,d in r.random((n,4)):
        a*=6.283;q=r0*(1+.8*b);w_=w*(.3+c);P=np.array([[cx+q*math.cos(a),cy+q*math.sin(a)],[cx+L*math.cos(a-w_),cy+L*math.sin(a-w_)],[cx+L*math.cos(a+w_),cy+L*math.sin(a+w_)]])/2;cv2.fillPoly(l,[(P*8).astype(np.int32)],float(.5+.5*d),cv2.LINE_AA,3)
    return cv2.resize(l,(W,H))[...,None]
def streaks(im,t,col,seed=1,n=26,ang=0.,k=1.,sp=1.):
    r=np.random.default_rng(seed);l=np.zeros((H//2,W//2),np.float32);c,s=math.cos(ang),math.sin(ang)
    for a,b,d,e,f in r.random((n,5)):
        L=500+1100*b;u=((a*3000-t*sp*(2600+2600*d))%3400)-1100;v=(e-.5)*2300;p=np.array([W/2+(u-W/2)*c-v*s,H/2+(u-W/2)*s+v*c]);q=p+np.array([c,s])*L;cv2.line(l,tuple((p/2).astype(int)),tuple((q/2).astype(int)),float(.35+.65*f),max(1,int(1+f*f*7)),cv2.LINE_AA)
    l=cv2.resize(l,(W,H));return screen(im,(l[...,None]*(.45+.55*col)+glow(l,col,(9,),(.9,)))*k)
def zoomblur(im,cx,cy,a,n=7):
    if a<.004:return im
    o=0
    for i in range(n):
        z=1+a*i/(n-1);o=o+cv2.warpAffine(im,np.float32([[z,0,cx*(1-z)],[0,z,cy*(1-z)]]),(W,H),borderMode=cv2.BORDER_REPLICATE)
    return o/n
def dirblur(im,L,ang=0.):
    n=int(L)|1
    if n<3:return im
    k=np.zeros((n,n),np.float32);c=n//2;cv2.line(k,(int(c-c*math.cos(ang)),int(c-c*math.sin(ang))),(int(c+c*math.cos(ang)),int(c+c*math.sin(ang))),1.);k/=k.sum()
    s=cv2.resize(im,(W//2,H//2),interpolation=cv2.INTER_AREA);n2=max(3,(n//2)|1);k2=cv2.resize(k,(n2,n2),interpolation=cv2.INTER_AREA);k2/=k2.sum();return cv2.resize(cv2.filter2D(s,-1,k2),(W,H))
def ca(im,d):
    d=int(round(d))
    if d<1:return im
    o=im.copy();o[...,2]=np.roll(im[...,2],d,1);o[...,0]=np.roll(im[...,0],-d,1);return o
def glitch(im,t,k,seed=0):
    """pixel sorting / rasgo horizontal"""
    if k<=.01:return im
    r=np.random.default_rng(seed+int(t*30));n=np.zeros(H,np.float32)
    for sz,a in((160,1.),(34,.7),(5,.5)):
        n+=np.repeat(r.normal(0,1,H//sz+1),sz)[:H].astype(np.float32)*a
    b=dirblur(im,260*k);o=cv2.remap(b,XX+n[:,None]*210*k,YY,1,borderMode=cv2.BORDER_REFLECT);o=np.abs(o-1)*.0+o;return over(im,ca(o,16*k),min(1,k*2.2))
def neg(im,th=.42):
    g=blur(im@f3(.114,.587,.299),1.2);return np.repeat((1-ss(th-.05,th+.05,g))[...,None],3,2)
_F={}
def text(im,s,x,y,sz,col=WH,font='dl/anton.ttf',a=1.,outline=0,gl=None,sp=0,anchor='mm',shear=0.):
    k=(s,sz,font,outline,sp)
    if k not in _F:
        f=ImageFont.truetype(font,int(sz));wd=sum(f.getlength(c)+sp for c in s)-sp;p=int(sz*.35)+outline;I=Image.new('L',(int(wd)+2*p,int(sz*1.5)+2*p));d=ImageDraw.Draw(I);X=p
        for c in s:
            if outline:d.text((X,p),c,font=f,fill=0,stroke_width=outline,stroke_fill=255)
            else:d.text((X,p),c,font=f,fill=255)
            X+=f.getlength(c)+sp
        q=np.array(I).astype(np.float32)/255;ys=np.where(q.max(1)>0)[0];_F[k]=(q,(ys[0]+ys[-1])/2)
    q,yc=_F[k];h,w=q.shape;M=np.float32([[1,-shear,x-(w/2 if anchor=='mm' else 0)+shear*yc],[0,1,y-yc]]);m=cv2.warpAffine(q,M,(W,H))
    if gl is not None:im=screen(im,glow(m,gl,(10,34),(.9,.8))*a)
    m=m[...,None]*a;return im*(1-m)+col*m
# ---------- bola
ph=(1+5**.5)/2;IC=np.array([(0,a,b*ph) for a in(-1,1) for b in(-1,1)]+[(a,b*ph,0) for a in(-1,1) for b in(-1,1)]+[(b*ph,0,a) for a in(-1,1) for b in(-1,1)],np.float32);IC/=np.linalg.norm(IC[0])
DO=np.array([(a,b,c) for a in(-1,1) for b in(-1,1) for c in(-1,1)]+[(0,a/ph,b*ph) for a in(-1,1) for b in(-1,1)]+[(a/ph,b*ph,0) for a in(-1,1) for b in(-1,1)]+[(b*ph,0,a/ph) for a in(-1,1) for b in(-1,1)],np.float32);DO/=3**.5
def RM(a,b,c):
    A=np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]]);B=np.array([[math.cos(b),0,math.sin(b)],[0,1,0],[-math.sin(b),0,math.cos(b)]]);C=np.array([[math.cos(c),-math.sin(c),0],[math.sin(c),math.cos(c),0],[0,0,1]]);return (A@B@C).astype(np.float32)
def ball(im,cx,cy,R,rot,rim=BL,mb=0):
    x0,x1,y0,y1=int(max(cx-R-3,0)),int(min(cx+R+4,W)),int(max(cy-R-3,0)),int(min(cy+R+4,H))
    if x1<=x0 or y1<=y0:return im
    X=(XX[y0:y1,x0:x1]-cx)/R;Y=(YY[y0:y1,x0:x1]-cy)/R;r=np.hypot(X,Y);z=np.sqrt(np.clip(1-r*r,0,1));N=np.dstack([X,Y,z])@RM(*rot)
    a=(N@IC.T).max(2);d=N@DO.T;d=np.sort(d,2)[...,-2:];px=1.6/R;pent=ss(.915-px*.6,.915+px*.6,a+.035*(d[...,1]-.80));seam=1-ss(.012,.012+px*2+.006,np.minimum(d[...,1]-d[...,0],1));seam*=1-pent
    c=np.repeat((.93*(1-pent)+.07*pent)[...,None],3,2)*(1-.85*seam[...,None]);nl=X*-.45+Y*-.62+z*.64;c*=np.where(nl>.12,1.,np.where(nl>-.25,.62,.36))[...,None]
    f=np.clip((r-.80)/.2,0,1)[...,None]*np.clip(X*.7+Y*.5+.35,0,1)[...,None];c=screen(c,f*rim*1.2);c*=(1-ss(.955,.985,r)[...,None]*.9);m=(1-ss(1-2.2/R,1.,r))[...,None];im=im.copy();im[y0:y1,x0:x1]=im[y0:y1,x0:x1]*(1-m)+c*m;return im
_p={}
def plate(n,z=1.,dx=0,dy=0,rot=0.,bl=0,tint=1.,sat=.55):
    if n not in _p:
        a=cv2.imread(f'{AK}/p_{n}.png').astype(np.float32)/255;g=(a@f3(.114,.587,.299))[...,None];_p[n]=over(g,a,sat)
    a=_p[n];s=.78*z;M=cv2.getRotationMatrix2D((810,1080),rot,s);M[:,2]+=[W/2-810+dx,H/2-1080+dy];o=cv2.warpAffine(a,M.astype(np.float32),(W,H),flags=1,borderMode=cv2.BORDER_REFLECT);return blur(o,bl)*tint
vg=np.clip(1-.62*np.clip(np.hypot((XX-W/2)/W*1.25,(YY-H/2)/H*1.25)-.32,0,1)**1.25*1.9,0,1)[...,None]
def grade(im,i):
    s=cv2.resize(im,(W//4,H//4),interpolation=cv2.INTER_AREA);b=cv2.GaussianBlur(np.clip(s-.68,0,1),(0,0),6)+cv2.GaussianBlur(np.clip(s-.75,0,1),(0,0),26)*f3(1.3,.8,.7);im=screen(im,cv2.resize(b,(W,H))*.8);im=np.clip(im,0,1);im=.72*im+.28*im*im*(3-2*im)
    im=im+(1-im)**3*f3(.030,.010,.012);im*=vg;return im+np.random.default_rng(i).normal(0,.016,(H,W,1)).astype(np.float32)
