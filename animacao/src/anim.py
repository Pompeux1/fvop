import numpy as np,cv2,sys,math
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1)
W,H,FPS=1440,1080,24
PINK=np.array([.62,.12,1.],np.float32);BLUE=np.array([1.,.38,.16],np.float32);WHITE=np.ones(3,np.float32)
YY,XX=np.mgrid[0:H,0:W].astype(np.float32)
_c={}
def load(n):
    if n in _c:return _c[n]
    a=cv2.imread(f'work/{n}.png')
    crop={'d_scream':(0,0,993,740),'d_neutro':(0,0,1070,795),'d_raiva':(0,0,1050,780),'d_aura':(0,150,2100,1980)}.get(n)
    if crop:x0,y0,x1,y1=crop;a=a[y0:y1,x0:x1]
    a=a.astype(np.float32)/255;b,g,r=cv2.split(a)
    if n[0]=='k':mm=cv2.resize(mask(n),(a.shape[1],a.shape[0]));e=np.clip(a.max(2)*1.2-.2,0,1)*np.clip(1-mm*1.3,0,1)*.6;_c[n]=(a,cv2.GaussianBlur(e,(0,0),a.shape[1]/130));return _c[n]
    e=np.clip(np.minimum(r,b)*1.25-g,0,1) if n[0]=='d' else np.clip(g*1.3-.12,0,1)*(lambda u,v:np.clip((np.abs(u*2-1)-.66)/.2,0,1)*np.clip((.72-v)/.12,0,1))(*np.meshgrid(np.linspace(0,1,a.shape[1],dtype=np.float32),np.linspace(0,1,a.shape[0],dtype=np.float32))) if n[0]=='g' else np.clip(b-.55*(r+g)*.9-.05,0,1)
    e=cv2.GaussianBlur(np.clip(e*2.6,0,1),(0,0),a.shape[1]/130)
    _c[n]=(a,e);return _c[n]
def mask(n):
    k=n+'_m'
    if k not in _c:
        m=cv2.imread(f'work/{n}_m.png',0).astype(np.float32)/255;_c[k]=np.clip((m-.25)/.6,0,1)
    return _c[k]
# ---------- noise
def tnoise(S=512,seed=1,oct=5):
    r=np.random.default_rng(seed);o=np.zeros((S,S),np.float32);A=1
    for k in range(oct):
        n=4*2**k;g=r.random((n,n)).astype(np.float32);g=np.pad(g,2,mode='wrap')
        z=S//n;b=cv2.resize(g,None,fx=z,fy=z,interpolation=cv2.INTER_CUBIC)[2*z:2*z+S,2*z:2*z+S];o+=A*b;A*=.55
    return (o-o.min())/(o.max()-o.min())
N1,N2,N3=[tnoise(seed=s) for s in(1,2,3)]
def samp(N,x,y):return cv2.remap(N,(x%511).astype(np.float32),(y%511).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
def two(t):return math.floor(t*12)/12
def ease(x):x=min(max(x,0),1);return x*x*(3-2*x)
def out(x,p=4):x=min(max(x,0),1);return 1-(1-x)**p
def lerp(a,b,x):return a+(b-a)*x
# ---------- art: living aura + camera
def art(n,cx,cy,w,t,rot=0,live=1.,sh=(0,0),alpha=False,pulse=.25):
    a,e=load(n);h0,w0=a.shape[:2];s=W/w;c,si=math.cos(rot)/s,math.sin(rot)/s
    dx=XX-W/2-sh[0];dy=YY-H/2-sh[1];X=cx+c*dx-si*dy;Y=cy+si*dx+c*dy;X=X.astype(np.float32);Y=Y.astype(np.float32)
    q=two(t);e2=cv2.remap(e,X,Y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    k=w0/1500.*max(live,.01)
    nx=samp(N1,X*.28,Y*.28+q*230)-.5;ny=samp(N2,X*.28+90,Y*.28+q*260)-.5
    X2=X+nx*70*k*e2+np.sin(Y*.012/k+q*7)*5*k*e2 if live else X;Y2=Y+ny*95*k*e2 if live else Y
    im=cv2.remap(a,X2.astype(np.float32),Y2.astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
    fl=samp(N3,X*.2/k,Y*.2/k+q*300)
    im=im*(1+pulse*e2*(2.2*fl-.8+.3*math.sin(q*20)))[...,None]
    if alpha:
        m=cv2.remap(mask(n),X,Y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT);return np.clip(im,0,1),m
    return np.clip(im,0,2)
def screen(a,b):return 1-(1-np.clip(a,0,1))*(1-np.clip(b,0,1))
def ramp(v,col,hot=.75):
    v=np.clip(v,0,1)[...,None];return np.clip(v*1.5,0,1)*col*(.35+.65*v)+np.clip((v-hot)/(1-hot),0,1)*(WHITE-col)*.95
# flames rising from height field; hard anime steps
def flames(t,col,base=1.,x0=None,wid=1e9,sc=1.,speed=1.):
    q=two(t)*speed;wx=(samp(N2,XX*.16/sc,YY*.16/sc+q*190)-.5)*120*sc
    n=samp(N1,(XX+wx)*.42/sc,YY*.17/sc+q*420)*.65+samp(N3,(XX+wx)*.8/sc+77,YY*.3/sc+q*620)*.35
    g=(YY/H);f=n*1.35+(g-1)*1.15/base+.12
    if x0 is not None:f=f-np.abs(XX-x0)/wid*.9
    v=np.clip((f-.42)*3.2,0,1);v=.55*np.round(v*4)/4+.45*v;n2=samp(N2,XX*.5/sc,YY*.22/sc+q*520);v=v*np.clip(.30+1.0*n2,0,1)
    return ramp(v,col,.70)
def bolt(d,p,q,rng,amp,w,dep=6):
    pts=[np.array(p,float),np.array(q,float)]
    for i in range(dep):
        o=[pts[0]]
        for a,b in zip(pts,pts[1:]):
            v=b-a;m=(a+b)/2+np.array([-v[1],v[0]])*rng.normal(0,amp);o+=[m,b]
        pts=o
    P=np.array(pts,np.int32)
    n=len(P)
    for i in range(n-1):cv2.line(d,tuple(map(int,P[i])),tuple(map(int,P[i+1])),1.,max(1,int(w*(1-.6*i/n))),cv2.LINE_AA)
    return P
def glow(l,col,s=1.):
    sm=cv2.resize(l,(W//4,H//4),interpolation=cv2.INTER_AREA)
    g=cv2.resize(cv2.GaussianBlur(sm,(0,0),3)*1.6+cv2.GaussianBlur(sm,(0,0),12)*2.4,(W,H))
    return np.clip(g,0,1.3)[...,None]*col*s+l[...,None]*WHITE
def lightning(t,col,segs,seed=0,amp=.16,w=6,branch=3):
    rng=np.random.default_rng(int(t*12)*31+seed);l=np.zeros((H,W),np.float32)
    for p,q in segs:
        P=bolt(l,p,q,rng,amp,w)
        for _ in range(branch):
            i=rng.integers(5,len(P)-5);v=P[min(i+8,len(P)-1)]-P[i];a=rng.normal(0,.9);L=rng.uniform(3,8)
            e=P[i]+L*np.array([v[0]*math.cos(a)-v[1]*math.sin(a),v[0]*math.sin(a)+v[1]*math.cos(a)]);bolt(l,P[i],e,rng,.2,max(2,w//2),4)
    return glow(l,col)
def embers(t,col,n=70,seed=0,up=420,sz=5):
    r=np.random.default_rng(seed);l=np.zeros((H,W),np.float32)
    for i in range(n):
        x,y,s,ph,z=r.random(5);v=up*(.4+s);yy=(y*1300-t*v)%1300-100;xx=(x*1600-80+60*math.sin(t*3+ph*9)+t*90*(z-.5));k=1+sz*z*z
        cv2.line(l,(int(xx),int(yy)),(int(xx+8*(z-.5)),int(yy+k*3.2)),float(.5+.5*s),max(1,int(k)),cv2.LINE_AA)
    return glow(l,col,.9)-l[...,None]*(WHITE-col)*.55
def radial(t,cx,cy,r0,n=110,seed=0,th=.017):
    r=np.random.default_rng(int(t*12)*7+seed);l=np.zeros((H,W),np.float32);R=2200
    for i in range(n):
        a=r.random()*6.283;d=th*(.2+r.random()**2);rr=r0*(.8+.9*r.random())
        cv2.fillPoly(l,[np.array([[cx+rr*math.cos(a),cy+rr*.8*math.sin(a)],[cx+R*math.cos(a-d),cy+R*math.sin(a-d)],[cx+R*math.cos(a+d),cy+R*math.sin(a+d)]],np.int32)],1.,cv2.LINE_AA)
    return l
def rblur(im,cx,cy,s):
    o=im.copy()
    for i in range(1,7):
        k=1+s*i/6;M=np.float32([[k,0,cx*(1-k)],[0,k,cy*(1-k)]]);o+=cv2.warpAffine(im,M,(W,H),borderMode=cv2.BORDER_REPLICATE)
    return o/7
def impact(im,cx,cy,inv,t,s=.28):
    g=cv2.cvtColor(np.clip(im,0,1).astype(np.float32),cv2.COLOR_BGR2GRAY);g=cv2.GaussianBlur(g,(0,0),2)
    loc=cv2.GaussianBlur(cv2.resize(g,(W//4,H//4)),(0,0),14);loc=cv2.resize(loc,(W,H))
    e=np.clip((g-loc)*5+.5,0,1);st=rblur(np.repeat(e[...,None],3,2),cx,cy,s)[...,0]
    v=.55*e+.45*st;b=np.clip((v-.5)*14+.5,0,1)
    l=radial(t,cx,cy,330,90,5,.02);b=np.maximum(b*(1-l),0)
    if inv:b=1-b
    return np.repeat(b[...,None],3,2)
def debris(t,cx,cy,col,seed=0,n=60,pw=1.):
    r=np.random.default_rng(seed);im=np.zeros((H,W,3),np.float32);m=np.zeros((H,W),np.float32)
    for i in range(n):
        a=-math.pi*(.04+.92*r.random());v=(500+1500*r.random())*pw;s=5+34*r.random()**3;p0=r.random()*6;sp=r.normal(0,9);gr=r.random()<.35
        x=cx+(r.random()-.5)*500+v*math.cos(a)*t;y=cy+v*math.sin(a)*t+1500*t*t
        k=r.integers(4,7);an=np.sort(r.random(k))*6.283+p0+sp*t;rad=s*(.6+.5*r.random(k))
        P=np.stack([x+rad*np.cos(an),y+rad*np.sin(an)*(.35 if gr else 1)],1).astype(np.int32)
        c=(.12,.33,.16) if gr else (.13,.10,.12);cv2.fillPoly(im,[P],c,cv2.LINE_AA);cv2.fillPoly(m,[P],1.,cv2.LINE_AA);cv2.polylines(im,[P],True,[float(z) for z in col],2,cv2.LINE_AA)
    return im,m[...,None]
def over(a,b,m):return a*(1-m)+b*m
def shake(t,a,seed=0):r=np.random.default_rng(int(t*24)+seed*999);return tuple(r.normal(0,1,2)*a)
def ca(im,s):
    if s<1:return im
    M=lambda k:np.float32([[1,0,k],[0,1,0]]);b,g,r=cv2.split(im);f=lambda z,k:cv2.warpAffine(z,M(k),(W,H),borderMode=cv2.BORDER_REPLICATE)
    return cv2.merge([f(b,-s),g,f(r,s)])
def flare(x,y,s,col):
    d=np.exp(-np.abs(YY-y)/(3+3*s))*np.exp(-np.abs(XX-x)/(260*s+1))+.8*np.exp(-((XX-x)**2+(YY-y)**2)/(2*(45*s+1)**2))
    return d[...,None]*(col*.75+.25)*min(s,1.6)
VIG=(1-.55*np.clip((np.hypot((XX-W/2)/W,(YY-H/2)/H)-.3)/.45,0,1)**1.5)[...,None]
# ---------- text
F='dl/anton.ttf';B='dl/barlow.ttf'
def text(im,s,x,y,size,col=(1,1,1),font=F,anchor='mm',stroke=0,a=1.,shear=0,track=0):
    p=Image.new('L',(W,H));d=ImageDraw.Draw(p);f=ImageFont.truetype(font,int(size))
    o=Image.new('L',(W,H));d2=ImageDraw.Draw(o);d.text((x,y),s,255,font=f,anchor=anchor);d2.text((x,y),s,255,font=f,anchor=anchor,stroke_width=stroke)
    A=np.array(p,np.float32)/255;O=np.array(o,np.float32)/255
    if shear:
        M=np.float32([[1,-shear,shear*y],[0,1,0]]);A=cv2.warpAffine(A,M,(W,H));O=cv2.warpAffine(O,M,(W,H))
    im=im*(1-O[...,None]*a);return im+A[...,None]*a*np.array(col,np.float32)-0
def sub(im,s,a=1):return text(im,s,W/2,H-95,58,font=B,stroke=5,a=a)
def ball(R,t):
    p=(1+5**.5)/2;V=[]
    for a in(-1,1):
        for b in(-p,p):V+=[(0,a,b),(a,b,0),(b,0,a)]
    V=np.array(V);V/=np.linalg.norm(V[0]);S=int(R*2);y,x=np.mgrid[0:S,0:S].astype(np.float32);x=(x-R)/R;y=(y-R)/R;r2=x*x+y*y;z=np.sqrt(np.clip(1-r2,0,1))
    a,b=t*9,t*5;Rm=np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]])@np.array([[1,0,0],[0,math.cos(b),-math.sin(b)],[0,math.sin(b),math.cos(b)]])
    D=np.stack([x,y,z],-1)@Rm@V.T;s=np.sort(D,-1);d1,d2=s[...,-1],s[...,-2]
    pent=np.clip((d1-.925)*60,0,1);seam=np.clip(1-np.abs(d1-d2)*45,0,1)*(1-pent)
    sh=np.clip(.45+.75*(-.4*x-.6*y+.6*z),0,1);sh=np.round(sh*4)/4*.6+sh*.4;c=(1-pent*.93)*(1-seam*.8)*sh
    m=np.clip((1-np.sqrt(r2))*R/1.5,0,1);c=c*np.clip((1-np.sqrt(r2))*R/7,0,1);return c.astype(np.float32),m.astype(np.float32)
def put(im,c,m,cx,cy):
    S=c.shape[0];x=int(cx-S/2);y=int(cy-S/2);x0,y0,x1,y1=max(x,0),max(y,0),min(x+S,W),min(y+S,H)
    if x1<=x0 or y1<=y0:return im
    mm=m[y0-y:y1-y,x0-x:x1-x,None];im[y0:y1,x0:x1]=im[y0:y1,x0:x1]*(1-mm)+c[y0-y:y1-y,x0-x:x1-x,None]*mm;return im
def loc(px,py,cx,cy,w):s=W/w;return (px-cx)*s+W/2,(py-cy)*s+H/2
# ---------- shots (u = local time, d = dur)
def s_eyeD(u,d):
    w=lerp(1000,760,ease(u/d));cx,cy=985,1215
    im=art('d_port',cx,cy,w,u,rot=lerp(-.05,.0,u/d),pulse=.5);k=ease(u/.5)
    im=im*lerp(.15,1,k);im=im*(1-.0*u)
    g=np.clip((u-.75)/.12,0,1)*np.exp(-max(u-.87,0)*2.2)
    if g>0:im=screen(im,flare(*loc(1190,1065,cx,cy,w),1.5*g,PINK))
    im=screen(im,embers(u,PINK,45,3));bar=lerp(H/2,150,out(u/.45))
    im[:int(bar)]=0;im[H-int(bar):]=0;return sub(im,'Só existe uma camisa 9.') if u>.35 else im
def s_eyeN(u,d):
    w=lerp(1050,820,ease(u/d));cx,cy=865,880
    im=art('n_front',cx,cy,w,u+3,rot=lerp(.05,0,u/d),pulse=.6)*lerp(.4,1,ease(u/.3))
    for x,c,t0 in((605,np.array([.35,1,.3],np.float32),.35),(1126,BLUE,.62)):
        g=np.clip((u-t0)/.08,0,1)*(.45+.75*np.exp(-max(u-t0-.08,0)*5))
        if g>0:im=screen(im,flare(*loc(x,862,cx,cy,w),1.4*g,c))
    im=screen(im,embers(u,BLUE,45,5));im[:150]=0;im[H-150:]=0;return sub(im,'E ela é minha.') if u>.3 else im
def s_split(u,d):
    k=out(u/.28);z=1-.06*u/d;sh=shake(u,14*math.exp(-u*5))
    a=art('d_raiva',lerp(1000,590,k),410,880*z,u,sh=sh,pulse=.5);b=art('n_raiva',lerp(100,900,k),810,1500*z,u+2,sh=sh,pulse=.5)
    a=np.clip(a*1.15,0,1)
    ln=W/2+(H/2-YY)*.32;m=np.clip((XX-ln)/2+.5,0,1)[...,None]
    a=np.roll(a,-300,1);b=np.roll(b,330,1);im=over(a,b,m)
    p=(W/2+H/2*.32,-20);q=(W/2-H/2*.32,H+20)
    if u>.12:
        im=im*(1-np.exp(-np.abs(XX-ln)/40)[...,None]*.6)
        im=screen(im,lightning(u,PINK,[(p,q)],1,.05,9));im=screen(im,lightning(u,BLUE,[(p,q)],2,.06,7))
    im=screen(im,embers(u,PINK,30,8)*(1-m)+embers(u,BLUE,30,9)*m)
    if u>.4:
        s=lerp(2.2,1,out((u-.4)/.15));im=text(im,'9',120,H-130,200*s,PINK,stroke=10,shear=.15);im=text(im,'9',W-120,H-130,200*s,BLUE,stroke=10,shear=.15)
    return im
def stage(t,col):
    # dark stadium: floor + floodlights
    hz=H*.70;im=np.zeros((H,W,3),np.float32);sky=np.clip(YY/hz,0,1)[...,None];im+=np.array([.10,.06,.08],np.float32)*sky
    for i in range(7):
        x=120+i*200;im+=(np.exp(-((XX-x)**2+(YY-200-30*abs(i-3))**2)/900)*.9+np.exp(-np.hypot(XX-x,YY-200-30*abs(i-3))/110)*.25)[...,None]
    fl=YY>hz;dep=np.clip((YY-hz)/(H-hz),.02,1);st=(np.floor((XX-W/2)/dep/260)%2)*.05
    n=samp(N3,(XX-W/2)/dep*.25,40/dep*3);g=(.10+st+.22*n*dep)[...,None]*np.array([.45,1,.5],np.float32);g=g*(.5+col*.7);return np.where(fl[...,None],g,im)
def stomp(n,cy,w0,cx,col,sd):
    def f(u,d):
        hit=.16;p=min(u/hit,1);lift=(1-p**3)*620;v=max(u-hit,0);on=u>=hit
        sh=shake(u,34*math.exp(-v*7) if on else 0,sd);bg=stage(u,col)
        if on:bg=screen(bg,flames(u+sd,col,out(v/.3)*.95))
        im,m=art(n,cx,cy,w0*(1-.10*u/d),u,alpha=True,rot=.06*(1 if sd%2 else -1),sh=(sh[0],sh[1]-lift),live=0)
        im=np.clip(im*1.25+.02,0,1);rim=np.clip(cv2.GaussianBlur(m,(0,0),9)-m*.95,0,1)[...,None]
        im=over(bg,im,m[...,None]);im=screen(im,rim*col*1.6)
        if on:
            gy=H*.86;r=np.hypot((XX-W/2),(YY-gy)*3.6);R=2300*out(v/.5,2.5);im=screen(im,(np.exp(-((r-R)/60)**2)*math.exp(-v*3)*1.2)[...,None]*(col*.7+.3))
            D,dm=debris(v,W/2,gy,col,sd,75);im=over(im,D,dm);im=screen(im,lightning(u,col,[((W/2,gy),(-50,gy-260)),((W/2,gy),(W+50,gy-330)),((W/2,gy),(W*.3,-30))],sd,.17,7))
            im=over(im,np.zeros_like(im),radial(u,W/2,gy-150,620,60,sd)[...,None]*.8*math.exp(-v*3))
            if v<1/24:im=np.ones_like(im)
            elif v<2/24:im=impact(im,W/2,gy,True,u)
            elif v<3/24:im=impact(im,W/2,gy,False,u)
        else:im=cv2.blur(im,(1,int(20+90*p)))
        return im if on and v<3/24 else ca(im,8*math.exp(-v*8) if on else 0)
    return f
def s_aura(u,d):
    x=ease(u/d);w=lerp(2050,1480,x**1.6);cx=lerp(1050,1080,x);cy=lerp(790,700,x);sh=shake(u,2+13*x*x)
    im=art('d_aura',cx,cy,w,u,sh=sh,pulse=.5+.6*x,live=.55)
    ox,oy=loc(965,1147,cx,cy,w);r=np.hypot(XX-ox,YY-oy);R=(1-(u*2.2)%1)*900
    im=screen(im,(np.exp(-((r-R)/24)**2)*.5*x)[...,None]*PINK);im=screen(im,(np.exp(-(r/(120+140*x+25*math.sin(u*50)))**2)*(.35+.75*x))[...,None]*(PINK*.75+.25))
    rg=np.random.default_rng(int(u*12));S=[((ox,oy),(ox+math.cos(a)*L,oy+math.sin(a)*L)) for a,L in zip(rg.random(5)*6.28,350+600*x*rg.random(5))]
    im=screen(im,lightning(u,PINK,S,3,.2,5,2));im=screen(im,embers(u,PINK,110,4,up=800,sz=8))
    if x>.45:im=over(im,np.zeros_like(im),radial(u,ox,oy-150,700,80,2)[...,None]*(x-.45)*1.5)
    im=im*(1+.6*max(x-.85,0)/.15);return sub(im,'Então vem tirar de mim!') if u>.35 else im
def s_blue(u,d):
    x=ease(u/(d*.62));cy=lerp(4300,820,x);w=lerp(1500,1120,ease(u/d));sh=shake(u,3+8*(u/d))
    bg=np.zeros((H,W,3),np.float32)+np.array([.10,.03,.02],np.float32);bg=screen(bg,flames(u+4,BLUE,1.7,sc=1.4));sp=math.sin(math.pi*min(u/(d*.62),1))
    im,m=art('n_body',740,cy,w,u,alpha=True,live=0,sh=sh);im=np.clip(im*1.2,0,1)
    rim=np.clip(cv2.GaussianBlur(m,(0,0),14)-m*.92,0,1)[...,None];o=screen(over(bg,im,m[...,None]),rim*BLUE*1.7)
    fr=flames(u+9,BLUE,.62,sc=1.1);o=screen(o,fr*.8)
    if sp>.15:
        k=int(90*sp)|1;o=cv2.blur(o,(1,k))
    o=screen(o,embers(u,BLUE,100,6,up=1000,sz=8));v=u-d*.62
    if v>0:
        for ex,c in((655,np.array([.35,1,.3],np.float32)),(835,BLUE)):pass
        o=screen(o,lightning(u,BLUE,[((120,H+20),(330,-20)),((W-120,H+20),(W-300,-20))],7,.13,8))
        o=over(o,np.zeros_like(o),radial(u,W/2,H*.42,640,70,3)[...,None]*.75)
    return o
def scream(n,cx,cy,w0,col,mx,my,eyes,sd,line):
    def f(u,d,force=None):
        k=out(u/.22);w=lerp(w0*1.0,w0*.91,k)-w0*.05*u/d;ccx=lerp(cx,lerp(cx,mx,.45),k);ccy=lerp(cy,lerp(cy,my,.3),k);sh=shake(u,16+8*math.exp(-u*5),sd)
        im=art(n,ccx,ccy,w,u+sd,sh=sh,rot=.03*math.sin(u*9),live=.8,pulse=.9);X,Y=loc(mx,my,ccx,ccy,w)
        im=np.clip((im-.02)*1.12,0,1);bl=rblur(im,X,Y,.22);r=np.clip((np.hypot(XX-X,(YY-Y)*1.1)-430)/420,0,1)[...,None];im=over(im,bl,r)
        im=screen(im,(r[...,0]*radial(u,X,Y,560,70,sd+1,.012))[...,None]*(col*.7+.3)*.9);im=over(im,np.zeros_like(im),radial(u,X,Y,600,90,sd)[...,None]*.92)
        for ex,ey,c in eyes:im=screen(im,flare(*loc(ex,ey,ccx,ccy,w),.75+.2*math.sin(u*60),c))
        rr=np.hypot(XX-X,YY-Y);R=640+1000*((u*2.6)%1);im=screen(im,(np.exp(-((rr-R)/35)**2)*.35)[...,None]*(col*.6+.4))
        im=screen(im,embers(u,col,60,sd,up=1300,sz=9));i=int(round(u*24));im=ca(im,10*math.exp(-u*3))
        if i in(0,1,3):im=impact(im,X,Y,i==1,u)
        if force is not None:im=impact(im,X,Y,force,u)
        return text(im,line,W/2+shake(u,5)[0],H-110,120,font=F,stroke=9,shear=.12)
    return f
GR=np.array([.35,1,.3],np.float32)
dS=scream('d_scream',500,370,985,PINK,535,500,[],1,'AAAAAAAAH!!!')
nS=scream('n_scream',778,640,1530,BLUE,1000,900,[(1125,577,BLUE)],2,'É MEEEEU!!!')
def s_alt(u,d):
    i=int(round(u*24));a=dS if (i//3)%2==0 else nS;return a(.3+u,1,((i//3)%2==0) if i%3==0 else None)
def s_clash(u,d):
    x=u/d;sh=shake(u,8+30*x);bx,by=W/2+sh[0],H*.5+sh[1];im=stage(u,PINK*.5+BLUE*.5)*.7;j=(samp(N1,XX*.5,YY*.2+two(u)*600)-.5)
    for s,c in((-1,PINK),(1,BLUE)):
        k=out(u/.2);half=(XX-bx)*s;y=np.abs(YY-by+j*110+(samp(N2,XX*.15+two(u)*s*900,YY*.1)-.5)*140);L=np.where(half>0,1,0)*(half>(1-k)*W/2)
        th=95+75*x+np.maximum(half,0)*.16;v=np.clip(1.25-y/th,0,1)*L;im=screen(im,ramp(v,c,.55)*1.1);im=screen(im,(np.exp(-y/(th*1.5))*L*.6)[...,None]*c)
    im=screen(im,lightning(u,PINK,[((bx,by),(80,80)),((bx,by),(150,H-50))],1,.17,8));im=screen(im,lightning(u,BLUE,[((bx,by),(W-80,70)),((bx,by),(W-130,H-70))],2,.17,8))
    r=np.hypot(XX-bx,YY-by);im=screen(im,(np.exp(-(r/(260+260*x))**2)*1.1)[...,None]*WHITE)
    sq=1-.22*x;c,m=ball(170+30*x,u);c=cv2.resize(c,None,fx=sq,fy=1);m=cv2.resize(m,None,fx=sq,fy=1);S=c.shape[0];p=(S-c.shape[1])//2;pw=((0,0),(p,S-c.shape[1]-p));im=put(im,np.pad(c,pw),np.pad(m,pw),bx,by)
    D,dm=debris(u*.6,W/2,H*.8,(1,1,1),4,60);im=over(im,D,dm);im=over(im,np.zeros_like(im),radial(u,bx,by,520,90,8)[...,None]*.85);i=int(round((d-u)*24));im=ca(im,6+10*x)
    if i in(5,4):im=impact(im,bx,by,False,u)
    if i in(3,2):im=impact(im,bx,by,True,u)
    if i<=1:im=np.ones_like(im)
    return im
def s_end(u,d):
    bg=np.zeros((H,W,3),np.float32);m=np.clip((XX-W/2-(H/2-YY)*.25)/160+.5,0,1)[...,None]
    bg=flames(u,PINK,2.6,sc=1.3)*(1-m)+flames(u+5,BLUE,2.6,sc=1.3)*m;im=bg*.8;k=out(u/.35)
    for n,cx,cy,w,c,s in(('d_body',438,620,1500,PINK,-1),('n_body',745,1100,2560,BLUE,1)):
        px=s*(395+(1-k)*500);a,mm=art(n,cx,cy,w*(1-.04*u/d),u,alpha=True,live=0,sh=(px,30));fade=np.clip((H-YY)/330,0,1);mm=mm*fade
        rim=np.clip(cv2.GaussianBlur(mm,(0,0),12)-mm*.95,0,1)[...,None];im=over(im,np.clip(a*1.2,0,1),mm[...,None]);im=screen(im,rim*c*1.5)
    im=screen(im,embers(u,PINK,50,1)*(1-m)+embers(u,BLUE,50,2)*m);im=im*(1-.75*np.clip((YY-H*.66)/(H*.2),0,1))[...,None]
    im=screen(im,lightning(u,WHITE*.8,[((W/2+135,-20),(W/2-135,H*.72))],5,.07,6,2)*max(0,1-u*1.1))
    if u>.3:
        s=lerp(3,1,out((u-.3)/.14));sx,sy=shake(u,12*math.exp(-(u-.3)*8));im=text(im,'9 VS 9',W/2+sx,H-235+sy,230*s,stroke=12,shear=.14)
    if u>.75:im=text(im,'SÓ UM FICA COM A CAMISA',W/2,H-75,64,font=B,stroke=4,a=min(1,(u-.75)/.15))
    f=min(1,(d-u)/.35);im=screen(im,np.full_like(im,max(0,1-u*4)));return im*f
SH=[(s_eyeD,1.625),(s_eyeN,1.5),(s_split,1.125),(stomp('d_body',2450,900,438,PINK,1),.75),(stomp('n_body',4420,1560,745,BLUE,2),.75),(s_aura,1.875),(s_blue,1.5),(dS,.875),(nS,.875),(s_alt,.5),(s_clash,1.125),(s_end,2.5)]
T=[0]
for _,d in SH:T.append(T[-1]+d)
NF=round(T[-1]*FPS)
def frame(i):
    t=i/FPS;k=max(j for j in range(len(SH)) if T[j]<=t+1e-6);u=t-T[k];im=np.clip(SH[k][0](u,SH[k][1]),0,1).astype(np.float32)
    bw=(np.abs(im[...,0]-im[...,2]).max()<.01)
    if not bw:
        s=cv2.resize(im,(W//4,H//4),interpolation=cv2.INTER_AREA);b=cv2.GaussianBlur(np.clip(s-.55,0,1),(0,0),9);im=screen(im,cv2.resize(b,(W,H))*.7)*VIG
        im=im+np.random.default_rng(i).normal(0,.012,(H,W,1)).astype(np.float32)
    return (np.clip(im,0,1)*255).astype(np.uint8)
if __name__=='__main__':
    a=sys.argv
    if a[1]=='info':print(T,NF)
    elif a[1]=='prev':
        for i in map(int,a[2:]):cv2.imwrite(f'fr/p{i:04d}.jpg',cv2.resize(frame(i),(480,360),interpolation=cv2.INTER_AREA))
    else:
        w,n=int(a[2]),int(a[3])
        for i in range(w,NF,n):cv2.imwrite(f'fr/f{i:04d}.jpg',frame(i),[1,96])
