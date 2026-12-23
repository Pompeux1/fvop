import film as FM
from film import *
from film import c13 as _c13
import mot
WA=np.array([.95,.88,.92],np.float32)   # aura do irmao
# ================= JOGADA 2 (tau=0: cobranca)
K0=np.array([-40.,-5.,.13]);YK=20.
_r=lambda a:np.array([[math.cos(math.radians(a)),-math.sin(math.radians(a))],[math.sin(math.radians(a)),math.cos(math.radians(a))]])
_P0=B0[:2]-_r(42)@np.array([.46,-.12]);_P1=K0[:2]-_r(YK)@np.array([.46,.12])
def _tow(q):
    d=_r(42).T@(q['pos'][:2]-_P0);o=mir(q);o['pos'][:2]=_P1+_r(YK)@np.array([d[0],-d[1]]);o['yaw']=YK-(q['yaw']-42);return o
RUN0=-1.45
def dstand(t):
    b=math.sin(t*2.2);q=pose(pos=(0,0,.925+.006*b),yaw=0,fL=(.05,.13,-.835),fR=(-.03,-.13,-.835),hL=(.02,.27,-.44),hR=(.02,-.27,-.44),bend=-3+2*b,hb=8,eL=(-.8,.6,0),eR=(-.8,-.6,0));return q
def diego2(t):
    if t>-.52:return _tow(mot.diegoR(t))
    T=-.52-RUN0;s=min((-.52-t)/T,1);dd=8.2*T*(s-s*s/2);q=mot.diegoR(-.52);q['pos'][0]-=dd;h=q['pos'].copy()
    r=run(.93-dd/2.4,h[:2],4,lean=14*(1-s)+2,amp=.35+.65*(1-s));r['pos'][:2]=h[:2]
    o=_tow(r)
    if s>.72:
        k=ease((s-.72)/.28);st=dstand(t);st['pos'][:2]=o['pos'][:2];st['yaw']=np.array(lerp(float(o['yaw']),30.,k));o=mixp(o,st,k)
    return o
TH=2.0
HC=pose(pos=(-7.0,3.05,1.62),yaw=-28,pitch=10,bend=12,twist=10,hb=16,fL=(-.22,.05,-.72),fR=(-.34,-.05,-.58),tL=45,tR=50,hL=(-.10,.44,-.02),hR=(-.18,-.42,-.10),eL=(-.5,.5,-.3),eR=(-.5,-.5,-.3))
_T,_J2=solve(HC);HB=_J2['head']*0+_T['head'][2]+_T['head'][0]@np.array([.12+BR*.85,0,.215])
GP2=np.array([0.,2.95,1.95]);TG2=.30
def mancha(t):
    s=t-TH;P=np.array([-10.6,4.35]);yw=-20
    if s<-.86:
        d=(s+.86)*7.4;p=P+d*np.array([math.cos(math.radians(yw)),math.sin(math.radians(yw))]);return run(.02+d/2.4,p,yw)
    if s>1.05:
        return pose(pos=(-5.6,2.75,.925),yaw=10,hL=(.05,.25,-.44),hR=(.05,-.25,-.44))
    Kk=[(-.86,run(.02,P,yw)),
     (-.62,pose(pos=(-9.2,3.85,.78),yaw=-34,pitch=16,fL=(.26,.04,-.64),fR=(-.42,-.04,-.52),tR=50,hL=(-.42,.24,-.20),hR=(-.42,-.24,-.20),hb=-18)),
     (-.44,pose(pos=(-8.5,3.60,1.02),yaw=-48,pitch=2,fL=(-.12,.02,-.84),fR=(.36,-.04,-.36),tL=55,tR=30,hL=(.24,.26,.22),hR=(.24,-.26,.22),hb=-22,bend=-4)),
     (-.16,pose(pos=(-7.45,3.2,1.60),yaw=-62,pitch=-10,bend=-24,fL=(-.44,.06,-.50),fR=(-.36,-.08,-.42),tL=50,tR=50,hL=(.06,.50,.16),hR=(.06,-.50,.16),hb=6,ht=-6,eL=(-.5,.3,-.8),eR=(-.5,-.3,-.8))),
     (0,HC),
     (.10,pose(**{**HC,'pos':np.array([-6.82,2.98,1.55]),'yaw':-8,'pitch':22,'bend':26,'hb':24,'fL':(.10,.05,-.78),'fR':(-.05,-.05,-.74),'hL':(-.38,.32,-.05),'hR':(-.38,-.32,-.05)})),
     (.50,pose(pos=(-6.1,2.85,.74),yaw=0,pitch=18,fL=(.16,.08,-.60),fR=(-.10,-.08,-.62),hL=(.1,.42,-.12),hR=(.1,-.42,-.12),hb=-20)),
     (1.05,pose(pos=(-5.6,2.75,.925),yaw=10,hL=(.05,.25,-.44),hR=(.05,-.25,-.44)))]
    return keyed(Kk,s)
def ball2(t):
    if t<=0:return K0.copy(),0.
    if t<TH:
        u=t/TH;p=K0+(HB-K0)*u;p[1]-=1.5*4*u*(1-u);p[2]+=2.75*4*u*(1-u);return p,t*2.
    u=(t-TH)/TG2
    if u<1:return HB+(GP2-HB)*u,t*5
    v=t-TH-TG2;k=1-math.exp(-v*9);p=GP2+np.array([1.55*k,.05*k,-.1*k]);p[2]=max(.13,p[2]-max(v-.35,0)**2*4.9);return p,3
FM.ball=ball2;ball=ball2
def wall(i,t):
    j=max(0,.50*(1-((t-.56-.03*i)/.30)**2));c=1-min(max(-t/.25,0),1) if t<0 else 1;cr=.09*max(0,1-abs(t-.18)/.12)
    up=min(j/.25,1);b=pose(pos=(-30.9,-5.35+.56*i,.925+j-cr),yaw=183+i*2,fL=(0,.03,-.84+.12*up+cr),fR=(-.10*up,-.03,-.84+.05*up+cr),tL=45*up,tR=45*up,hL=(.24,-.13,-.40),hR=(.24,.13,-.40),hb=6-22*up,bend=4-8*up)
    b['pos'][2]+=.008*math.sin(t*3+i*2);return b
def keeper2(t):
    s=t-TH;c=dict(pitch=22,fL=(.12,.18,-.62),fR=(.12,-.18,-.62),hL=(.25,.30,-.18),hR=(.25,-.30,-.18),hb=-14)
    y=lerp(.2,-1.95,ease((t-.35)/1.25))
    if s<.02:
        st=math.sin(min(max((t-.35)/1.25,0),1)*math.pi*4)*.10;q=pose(pos=(-.7,y,.78),yaw=182,**c);q['fL'][1]+=st;q['fR'][1]+=st*-1;return q
    K=[(.02,pose(pos=(-.7,-1.95,.78),yaw=182,**c)),(.14,pose(pos=(-.7,-1.85,.70),yaw=184,pitch=14,roll=-10,fL=(.1,.34,-.56),fR=(.12,-.24,-.52),hL=(.3,.1,.05),hR=(.3,-.4,.15),hb=-10)),
     (.36,pose(pos=(-.6,-.95,.95),yaw=186,roll=-58,fL=(-.05,.14,-.80),fR=(.25,-.05,-.52),tL=45,tR=30,hL=(.24,-.05,.44),hR=(.12,-.12,.52),eL=(-.3,.6,.2),eR=(-.3,-.6,.2),hb=-24)),
     (.70,pose(pos=(-.5,.0,.42),yaw=186,roll=-86,fL=(-.12,.1,-.80),fR=(.2,0,-.6),tL=45,tR=30,hL=(.24,.0,.45),hR=(.15,-.1,.5),eL=(-.3,.6,.2),eR=(-.3,-.6,.2),hb=-24)),
     (.95,pose(pos=(-.45,.25,.18),yaw=186,roll=-94,fL=(-.05,.1,-.8),fR=(.2,0,-.65),hL=(.3,.1,.3),hR=(.3,-.1,.3)))]
    return keyed(K,s)
def marker(i,t):
    s=t-TH
    if i==0:x,y,yw,h0,d0=-8.55,2.95,185,.30,.02
    if i==1:x,y,yw,h0,d0=-6.3,4.25,215,.28,.05
    if i==2:x,y,yw,h0,d0=-12.0,.2,178,0,0
    if i==3:x,y,yw,h0,d0=-10.5,-3.4,172,0,0
    j=max(0,h0*(1-((s-d0)/.30)**2)) if h0 else 0;u=min(j/.2,1);w=.03*math.sin(t*5+i)
    return pose(pos=(x,y+w,.90+j),yaw=yw,pitch=8-8*u,fL=(.12-.2*u,.08,-.78+.08*u),fR=(-.12,-.08,-.78+.12*u),tL=45*u,tR=45*u,hL=(.12,.38,-.20+.42*u),hR=(.12,-.38,-.20+.40*u),hb=-12-12*u)
# ================= VISUAL
_cr=np.random.default_rng(11);BK=[(x,sg*(40.8+0),z,h) for x,sg,z,h in zip(_cr.uniform(-110,8,420),_cr.choice([-1,1],420),_cr.uniform(2,14.5,420),_cr.random(420))]+[(8.8,y,z,h) for y,z,h in zip(_cr.uniform(-40,40,170),_cr.uniform(2,14.5,170),_cr.random(170))]
BKP=np.array([b[:3] for b in BK]);BKH=np.array([b[3] for b in BK])
def bg2(c,t,blur=2.2,mb=None,haze=1.):
    im=bg(c,t,blur)
    if mb:   # borrao direcional de travelling
        L,a=mb;n=int(L);k=np.zeros((n,n),np.float32);cv2.line(k,(int(n/2-n/2*math.cos(a)),int(n/2-n/2*math.sin(a))),(int(n/2+n/2*math.cos(a)),int(n/2+n/2*math.sin(a))),1.);k/=k.sum();im=cv2.filter2D(im,-1,k)
    # bokeh da torcida
    q=c.p(BKP);l=np.zeros((H//2,W//2,3),np.float32);R=max(2,c.F*blur/2.2*.0052)
    for (x,y,z),h in zip(q,BKH):
        if z<2 or not(-40<x<W+40 and -40<y<H+40):continue
        tw=.5+.5*math.sin(t*(3+5*h)+h*40);v=(.10+.55*tw**6)*(.5+h*.5);col=(np.array([1.,.8,.75]) if h<.5 else np.array([.75,.45,1.]) if h<.78 else np.array([.65,.85,1.]))
        cv2.circle(l,(int(x/2),int(y/2)),max(1,int(R*(.5+.7*h)/2)),tuple(float(a*v) for a in col),-1,cv2.LINE_AA)
    im=screen(im,cv2.resize(cv2.GaussianBlur(l,(0,0),.8),(W,H)))
    # feixes volumetricos
    b=np.zeros((H//4,W//4),np.float32);q=c.p(np.array(LG,float));vz=None
    for i,(x,y,z) in enumerate(q):
        if z<6 or not(-900<x<W+900 and -1500<y<H):continue
        g=np.array(LG[i],float);tg=np.array([lerp(g[0],-20,.45),g[1]*.35,0.]);e=c.p(tg)[0]
        if e[2]<2:continue
        d=np.array([e[0]-x,e[1]-y]);L=np.linalg.norm(d)+1e-6;d/=L;n=np.array([-d[1],d[0]]);w0=c.F/z*1.2;w1=c.F/max(e[2],8)*7.;m=np.zeros_like(b);P=np.array([np.array([x,y])+n*w0,np.array([x,y])-n*w0,np.array([x,y])+d*L-n*w1,np.array([x,y])+d*L+n*w1])/4
        if np.abs(P).max()>2e4:continue
        cv2.fillPoly(m,[P.astype(np.int32)],1.);dist=np.hypot(XX[::4,::4]-x,YY[::4,::4]-y);b+=m*np.exp(-dist/(L*.55))*.15
    b=cv2.GaussianBlur(np.minimum(b,.6),(0,0),7);dst=samp(N1,XX[::4,::4]*.25+t*14,YY[::4,::4]*.3+t*5);b=b*(.65+.7*dst);im=screen(im,cv2.resize(b,(W,H))[...,None]*np.array([1.,.80,.88],np.float32)*haze)
    # nevoa no horizonte
    hz=H/2+c.F*(c.f[2]/max(math.hypot(c.f[0],c.f[1]),.1));fog=np.exp(-((YY-hz)/(H*.13))**2)*(.6+.6*samp(N3,XX*.18+t*22,YY*.35));return screen(im,(fog*.17*haze)[...,None]*np.array([.95,.55,.78],np.float32))
_g=np.random.default_rng(5).random((90,5))
def tufts(im,c,t):
    """grama desfocada em primeiro plano, para cameras baixas"""
    k=min(max((.95-c.e[2])/.5,0),1)
    if k<=0:return im
    l=np.zeros((H//2,W//2,3),np.float32);m=np.zeros((H//2,W//2),np.float32);off=(c.e[0]*c.r[0]+c.e[1]*c.r[1])*-420
    for a,b,s,d,e in _g:
        x=((a*1900+off*(1+.5*d))%1900-230)/2;h=(60+150*b*s)*k/2;w=(9+10*d)/2;y0=H/2+6;sw=(math.sin(t*2+a*20)*10+(e-.5)*70)/2;P=np.array([[x-w,y0],[x-w*.4+sw*.5,y0-h*.6],[x+sw,y0-h],[x+w*.4+sw*.5,y0-h*.55],[x+w,y0]],np.int32);cv=(.04+.06*e,.20+.22*e,.05+.05*e);cv2.fillPoly(l,[P],cv);cv2.fillPoly(m,[P],1.)
    l=cv2.GaussianBlur(l,(0,0),3.5);m=cv2.GaussianBlur(m,(0,0),3.5);return im*(1-cv2.resize(m,(W,H))[...,None])+cv2.resize(l,(W,H))
def dust(im,t,col=(1.,.85,.92),n=46,seed=3):
    r=np.random.default_rng(seed);l=np.zeros((H//2,W//2),np.float32)
    for x,y,s,p,z in r.random((n,5)):
        X=(x*W+40*math.sin(t*.7+p*9)+t*30*(z-.3))%W;Y=(y*H-t*(14+34*s))%H;cv2.circle(l,(int(X/2),int(Y/2)),max(1,int(1+z**4*9)),float((.18+.3*s)*(1 if z<.8 else .4)*(.6+.4*math.sin(t*3+p*20))),-1,cv2.LINE_AA)
    return screen(im,cv2.resize(cv2.GaussianBlur(l,(0,0),1.1),(W,H))[...,None]*np.array(col,np.float32))
DARK=dict(kovac=.62,daniel=.86,mario=1.,joaquim=.6,ivar=.45,cucalouca=.5)
def acol(k):c=np.array(PAL[k][10],np.float32);return np.append(c,np.float32(DARK[k])) if k in DARK else c
def aura2(im,mk,col,t,k,up,sz):
    if len(col)>3:   # aura escura: apaga o fundo e deixa so veios de luz
        v=np.clip(aura(np.zeros_like(im),mk,np.ones(3,np.float32),t,k,up,sz)[...,:1]*1.35,0,1);im=im*(1-v*col[3]);e=np.clip(1-np.abs(v-.45)/.16,0,1)*(1 if col[3]>.95 else .55)
        return screen(im,e*col[:3]*.9+v*col[:3]*(1-col[3]))
    im=aura(im,mk,col,t,k,up,sz);return im
def scene2(c,t,acts,bt=True,au=None,sq=None,wallt=0,blur=2.2,lt=(-.4,-.5,.85),withgoal=True,netT=None,mb=None,haze=1.,tuf=True,lw=1.):
    p,s=ball2(t);ac=list(acts)+([ballm(p,s,sq)] if bt else [])
    if withgoal:ac+=goal()
    im=bg2(c,wallt,blur,mb,haze);sh=shadow(c,ac);im=im*(1-sh[...,None]*np.array([.52,.70,.62],np.float32));r,z,ids=render(c,ac,lt,lw)
    for i,cl,k in(au or []):
        J=ac[i]['J'];d=np.linalg.norm(J['che']-c.e);im=aura2(im,ids==i,cl,wallt+i,k,c.F/d*.16,c.F/d*.085)
    # luz de contorno que vaza (halo)
    a=r[...,3];hl=np.clip(cv2.GaussianBlur(cv2.resize(a,(W//2,H//2)),(0,0),7),0,1);im=screen(im,cv2.resize(hl,(W,H))[...,None]*np.array([.20,.12,.17],np.float32));im=comp(im,r)
    if withgoal:im=net(im,c,z,-1 if netT is None else netT,netT is not None)
    im=dust(im,wallt);return (tufts(im,c,wallt) if tuf else im),ids,z
CV=lambda x:np.clip(x,0,1)
def grade(im):
    s=cv2.resize(im,(W//4,H//4),interpolation=cv2.INTER_AREA);b=cv2.GaussianBlur(np.clip(s-.60,0,1),(0,0),7)+cv2.GaussianBlur(np.clip(s-.72,0,1),(0,0),26)*np.array([.9,.6,1.2],np.float32);im=screen(im,cv2.resize(b,(W,H))*.75)
    l=(im@np.array([.114,.587,.299],np.float32))[...,None];im=CV(l+(im-l)*1.16);im=im*.80+.20*im*im*(3-2*im)*1.12
    im=im+(1-l)**2*np.array([.050,.014,.030],np.float32)+l*l*np.array([-.030,.000,.030],np.float32);return CV(im)*(1-(1-VIG)*.72)
def frame(i):
    t=i/24;k=max(j for j in range(len(SH)) if T[j]<=t+1e-6);u=t-T[k];im=np.clip(SH[k][0](u,SH[k][1]),0,1).astype(np.float32)
    if np.abs(im[...,0]-im[...,2]).max()>=.01:im=grade(im)+np.random.default_rng(i).normal(0,.010,(H,W,1)).astype(np.float32)
    return (np.clip(np.nan_to_num(im),0,1)*255).astype(np.uint8)
def shock(im,x,y,h,col,ky=1.,R=1800,w=50,dec=3.5):
    r=np.hypot(XX-x,(YY-y)*ky);return screen(im,(np.exp(-((r-R*out(h/.5,2.4))/w)**2)*math.exp(-h*dec))[...,None]*(col*.65+.35))
D2=lambda t,ex=0,rim=1.:actor('diego',diego2(t),ex,rim=rim,sway=(-.12,0,.05))
M2=lambda t,ex=0,rim=1.:actor('mancha',mancha(t),ex,rim=rim,sway=(-.12,.02,.10))
def card2(im,u,name,num,role,col):return card(im,u,name,num,role,col)
# ================= PLANOS
def p1(u,d):   # abertura: Diego, bola, barreira, gol ao fundo
    x=ease(u/d);dg=diego2(RUN0-.6);dg['pos'][2]+=.004*math.sin(u*2.4);dg['bend']=np.array(-3+2.5*math.sin(u*2.4));p=dg['pos'];c=Cam((p[0]-lerp(3.6,2.5,x),p[1]-lerp(1.0,.55,x),lerp(2.5,1.25,x)),(-31,-3.9,lerp(.9,1.25,x)),46,lerp(.05,0,x))
    im,_,_=scene2(c,-1,[actor('diego',dg,rim=1.1,sway=(.1,.05,.03))]+[actor('def',wall(i,-1+u*.3)) for i in range(5)]+[actor('gk',keeper2(-1)),actor('mancha',run(0.1,(-17.5,6.2),-20,lean=2,amp=.2)),actor('def',marker(2,u)),actor('def',marker(3,u))],au=[(0,PINK,.55+.2*x)],wallt=u,lt=(-.5,-.4,.8),tuf=False)
    im=im*min(1,u/.3);return card(im,u-.55,'DIEGO GONZALEZ',10,'MEIO-CAMPISTA',PINK) if u>.55 else im
def p2(u,d):   # irmao entre os zagueiros
    x=u/d;q=pose(pos=(-16.5,5.6,.915),yaw=lerp(150,172,ease(u/.8)),pitch=5,fL=(.10,.10,-.82),fR=(-.10,-.10,-.82),hL=(.03,.28,-.42),hR=(.03,-.28,-.42),hb=lerp(24,4,ease(u/.8)),bend=3+2*math.sin(u*3))
    c=Cam((-16.5-lerp(2.9,2.0,x),5.6-lerp(1.15,.7,x),lerp(.75,1.25,x)),(-16.5,5.6+.05,lerp(1.15,1.38,x)),40,.05);a=pose(pos=(-15.1,7.0,.92),yaw=200,hL=(.05,.25,-.42),hR=(.05,-.25,-.42));b=pose(pos=(-14.4,4.3,.92),yaw=165,hL=(.05,.25,-.42),hR=(.05,-.25,-.42))
    im,_,_=scene2(c,-1,[actor('mancha',q,rim=1.2,sway=(.10,.10,.04)),actor('def',a),actor('def',b)],bt=False,au=[(0,WA,.75)],wallt=u+4,withgoal=False,lt=(-.7,-.5,.6),blur=3.2);h=c.p(q['pos'])[0]
    im=screen(im,lightning(u,WA,[((h[0]-60,H+20),(h[0]-420,120)),((h[0]+60,H+20),(h[0]+430,200))],3,.15,4,3)*.8);return card(im,u-.3,'G. DE LA MANCHA',5,'ZAGUEIRO',WA) if u>.3 else im
def p3(u,d):
    im=c2_(u,d);return sub(im,'Irmão...') if u>.2 else im
def c2_(u,d):
    w=lerp(1000,800,ease(u/d));cx,cy=985,1215;im=art('d_port',cx,cy,w,u,rot=lerp(-.04,0,u/d),pulse=.5);g=np.clip((u-.3)/.1,0,1)*np.exp(-max(u-.4,0)*2.5)
    if g>0:im=screen(im,flare(*A.loc(1190,1065,cx,cy,w),1.5*g,PINK))
    im=screen(im,embers(u,PINK,45,3));im[:150]=0;im[H-150:]=0;return im
def p4(u,d):
    w=lerp(1180,960,ease(u/d));cx,cy=925,925;im=art('g_front',cx,cy,w,u,rot=lerp(.04,0,u/d),pulse=.7);im=np.clip(im*1.18,0,1)
    for x,t0 in((640,.12),(1190,.28)):
        g=np.clip((u-t0)/.06,0,1)*(.35+.75*np.exp(-max(u-t0-.06,0)*4.5))
        if g>0:im=screen(im,flare(*A.loc(x,922,cx,cy,w),1.2*g,WA))
    im=screen(im,lightning(u,WA,[((-20,900),(260,150)),((W+20,900),(W-240,150))],6,.17,5,3)*.8);im=screen(im,embers(u,WA,45,5));im[:150]=0;im[H-150:]=0;return sub(im,'Já sei.') if u>.25 else im
def p5(u,d):   # corrida e cobranca de esquerda
    t=warp(u,[(0,-1.25),(.75,-.40),(1.05,-.20),(1.6,-.03),(1.65,0),(1.73,0),(1.85,.06),(2.1,.24),(2.4,.42)]);h=u-1.65;x=min(u/1.65,1);e=ease(x);sh=shake(u,.05*math.exp(-h*6)) if h>0 else (0,0)
    a=math.radians(lerp(78,54,e));R=lerp(3.7,2.75,e);c=Cam((K0[0]+R*math.cos(a)+sh[0],K0[1]+R*math.sin(a),lerp(.65,.42,e)+sh[1]),(lerp(-41.0,-40.15,e),lerp(-6.1,-5.1,e),lerp(.95,.86,e)),46,lerp(.03,-.08,e));sq=(np.array([1,.1,.35]),1.35) if 0<=h<.1 else None
    im,ids,_=scene2(c,t,[D2(t,1 if h>-.12 else 0,1.2)],au=[(0,PINK,.6+.6*e)],sq=sq,wallt=u,withgoal=False,lt=(.5,.5,.75),blur=3)
    if t>-.14:P,Q=foottrail(diego2,t,key='toeL',ink_='kL');im=screen(im,ribbon(c,P,Q,PINK))
    bx,by,_=c.p(K0)[0]
    if h<0:
        im=screen(im,(np.exp(-np.hypot(XX-bx,YY-by)/(60+90*x))*.7*x)[...,None]*PINK)
        if .5<x<.97:im=screen(im,lightning(u,PINK,[((bx,by),(bx-430,by-520)),((bx,by),(bx+470,by-380))],1,.2,4,2))
    else:
        D,dm=debris(h*.8,bx,by,PINK,3,60,.85);im=over(im,D,dm);im=shock(im,bx,by,h,PINK,2.6);im=screen(im,flare(bx,by,2.2*math.exp(-h*7),PINK));im=screen(im,btrail(c,t,PINK,.12));im=over(im,np.zeros_like(im),radial(u,bx,by,640,60,6)[...,None]*.7*math.exp(-h*3));im=ca(im,8*math.exp(-h*7));i=int(round(h*24))
        if i==0:im=np.ones_like(im)
        if i in(1,2):im=impact(im,bx,by,i==1,u)
    return im
def p6(u,d):   # barreira salta, bola passa por cima
    t=warp(u,[(0,.30),(.45,.47),(1.0,.585),(d,.74)]);x=u/d;c=Cam((lerp(-26.4,-26.9,x),lerp(-6.6,-5.9,x),lerp(.75,.95,x)),(-31.2,-4.2,lerp(1.75,2.15,x)),50,lerp(-.10,-.04,x))
    im,_,_=scene2(c,t,[actor('def',wall(i,t),1 if i in(1,3) else 0,num=5+i) for i in range(5)]+[D2(min(t,.62))],au=[(5,PINK,.6)],wallt=u*.6,withgoal=False,lt=(.6,-.3,.8),blur=2.6)
    q=c.p(ball2(t)[0])[0];im=screen(im,btrail(c,t,PINK,.16,w=1.));im=screen(im,(np.exp(-np.hypot(XX-q[0],YY-q[1])/80)*.6)[...,None]*PINK);im=screen(im,lightning(u,PINK,[((q[0],q[1]),(q[0]-200,q[1]+130)),((q[0],q[1]),(q[0]+210,q[1]+90))],4,.25,3,1));return over(im,np.zeros_like(im),radial(u,q[0],q[1],760,55,3)[...,None]*.6)
def p7(u,d):   # goleiro acredita no chute
    t=warp(u,[(0,.62),(d,1.22)]);x=u/d;c=Cam((lerp(1.9,1.5,x),lerp(.9,-.2,x),lerp(1.55,1.7,x)),(-14,-2.6,lerp(1.6,2.1,x)),54,.04)
    im,_,_=scene2(c,t,[actor('gk',keeper2(t+.15),1),actor('def',marker(2,t)),actor('def',marker(3,t)),M2(t-.0,0,1.)]+[actor('def',wall(i,t)) for i in range(5)],au=[(3,WA,.35)],wallt=u,blur=2.0,lt=(.5,.2,.85),netT=-.5,tuf=False)
    q=c.p(ball2(t)[0])[0];im=screen(im,btrail(c,t,PINK,.3,w=1.3));im=screen(im,flare(q[0],q[1],.7,PINK));return sub(im,'Vai direto pro gol!') if u>.15 else im
def p8(u,d):   # o irmao dispara
    t=warp(u,[(0,.70),(d,1.20)]);p=mancha(t)['pos'];x=u/d;c=Cam((p[0]+lerp(3.6,2.7,x),p[1]-lerp(2.3,1.4,x),lerp(.45,.62,x)),(p[0]+.15,p[1],1.0),42,.06)
    im,_,_=scene2(c,t,[M2(t,0,1.3),actor('def',marker(1,t)),actor('def',marker(2,t))],bt=False,au=[(0,WA,.95)],wallt=u+2,blur=2.8,mb=(46,.03),lt=(.6,-.5,.7));h=c.p(p)[0]
    im=screen(im,lightning(u,WA,[((h[0],h[1]),(h[0]-520,h[1]-330)),((h[0],h[1]),(h[0]-560,h[1]+190))],3,.18,5,3)*.8);im=speed(im,u,-.03,.5,3);return sub(im,'Não... é um PASSE!') if u>.12 else im
def p9(u,d):   # bola desvia do gol para ele
    t=warp(u,[(0,1.0),(d,1.72)]);p,_=ball2(t);x=u/d;v=ball2(t+.02)[0]-p;v/=np.linalg.norm(v);c=Cam(p-v*lerp(2.4,3.0,x)+np.array([0,lerp(-.7,-.5,x),lerp(.3,.7,x)]),p+v*4+np.array([0,.2,lerp(-.5,-.75,x)]),lerp(54,46,x),lerp(.14,-.06,x))
    im,_,_=scene2(c,t,[M2(t,0,1.1)]+[actor('def',marker(i,t)) for i in range(4)]+[actor('gk',keeper2(t))],au=[(0,WA,.9)],wallt=u,blur=2.4,tuf=False)
    q=c.p(p)[0];im=screen(im,btrail(c,t,PINK,.2,w=.8));im=screen(im,(np.exp(-np.hypot(XX-q[0],YY-q[1])/60)*.5)[...,None]*PINK);im=rblur(im,W/2,H/2,.05);return screen(im,(radial(u,W/2,H/2,760,60,3)*.35)[...,None]*WHT)
def p10(u,d):  # salto e cabecada
    t=TH+warp(u,[(0,-.66),(.45,-.42),(1.45,-.07),(1.65,-.005),(1.7,0),(1.79,.004),(2.0,.09),(2.4,.24)]);h=u-1.7;x=min(u/1.7,1);e=ease(x);sh=shake(u,.05*math.exp(-h*5)) if h>0 else shake(u,.005*x)
    pz=float(mancha(t)['pos'][2]);px=mancha(t)['pos'];a=lerp(-1.05,-.62,e);R=lerp(4.0,2.55,e);c=Cam((lerp(px[0],-6.7,e)+R*math.cos(a),lerp(px[1],2.8,e)+R*math.sin(a)+sh[0],lerp(.55,1.15,e)+sh[1]),(lerp(px[0],-6.75,e),lerp(px[1],2.95,e),lerp(1.05,1.98,e)),46,lerp(-.05,.10,e));sq=(np.array([1,0,-.1]),.70) if 0<=h<.1 else None
    im,_,_=scene2(c,t,[M2(t,1 if x>.55 else 0,1.3),actor('def',marker(0,t),1),actor('def',marker(1,t),1,num=6)],au=[(0,WA,.75+.55*e)],sq=sq,wallt=u*.5,withgoal=False,lt=(.65,-.45,.65),blur=3.4)
    b=c.p(HB)[0];q=c.p(ball2(t)[0])[0]
    if h<0:
        im=screen(im,btrail(c,t,PINK,.14,w=.9));m=c.p(px)[0]
        if x>.3:im=screen(im,lightning(u,WA,[((m[0],m[1]),(m[0]-520,m[1]-420)),((m[0],m[1]),(m[0]+500,m[1]-330)),((m[0],m[1]),(m[0]-150,m[1]+560))],2,.2,5,3)*min((x-.3)*3,1))
        if x>.5:im=over(im,np.zeros_like(im),radial(u,W/2,H*.42,700,70,3)[...,None]*(x-.5)*1.5)
    else:
        im=shock(im,b[0],b[1],h,WA);im=screen(im,flare(b[0],b[1],2.6*math.exp(-h*6),WA));D,dm=debris(h*.7,b[0],b[1]+120,WA,5,45,.7);im=over(im,D,dm);im=screen(im,btrail(c,t,WA,.05,w=1.1));im=screen(im,lightning(u,WA,[((b[0],b[1]),(b[0]-600,b[1]-300)),((b[0],b[1]),(b[0]+560,b[1]-260)),((b[0],b[1]),(b[0]+300,b[1]+480))],8,.2,7,3)*math.exp(-h*4));im=over(im,np.zeros_like(im),radial(u,b[0],b[1],520,90,6)[...,None]*.85*math.exp(-h*2));im=ca(im,10*math.exp(-h*6));i=int(round(h*24))
        if i==0:im=np.ones_like(im)
        if i in(1,2,4):im=impact(im,b[0],b[1],i!=2,u)
    return im
gS=A.scream('g_scream',800,570,1540,WA,1000,600,[(932,228,WA)],2,'RAAAAAAH!!!')
def p11(u,d):return gS(u,d)
def p12(u,d):  # goleiro no contrape
    t=TH+warp(u,[(0,.02),(d,.285)]);x=u/d;p,_=ball2(t);c=Cam((lerp(-7.4,-4.9,x),lerp(-.6,-.1,x),lerp(.8,1.0,x)),(0,lerp(-.1,.8,x),lerp(1.2,1.35,x)),62,lerp(-.10,.05,x))
    im,_,_=scene2(c,t,[actor('gk',keeper2(t+.05),1)],wallt=u,sq=(GP2-HB,1.35),blur=1.5,lt=(-.7,-.3,.7));im=screen(im,btrail(c,t,WA,.22,30,1.25));q=c.p(p)[0];r=np.hypot(XX-q[0],YY-q[1])
    im=screen(im,(np.exp(-r/90)*.45)[...,None]*WA);im=screen(im,lightning(u,WA,[((q[0],q[1]),(q[0]-330,q[1]+260)),((q[0],q[1]),(q[0]+300,q[1]+200)),((q[0],q[1]),(q[0]-60,q[1]-330))],3,.22,5,2));b=rblur(im,q[0],q[1],.045);im=over(im,b,np.clip((r-200)/400,0,1)[...,None]);return over(im,np.zeros_like(im),radial(u,q[0],q[1],520,60,3)[...,None]*.7)
def p13(u,d):
    t=TH+TG2+warp(u,[(0,-.045),(.14,0),(.45,.09),(d,.72)]);h=t-TH-TG2;sh=shake(u,.05*math.exp(-h*6)) if h>0 else (0,0);c=Cam((4.6,.4+sh[0],1.0+sh[1]),(.2,1.55,1.45),50,-.06)
    im,_,_=scene2(c,t,[actor('gk',keeper2(TH+.30+h*.6),1),M2(TH+.25+max(h,0)*.7,1)],wallt=u,netT=h,lt=(.6,-.2,.8),au=[(1,WA,.7)],tuf=False)
    if h<.2:im=screen(im,btrail(c,min(t,TH+TG2+.05),WA,.10,20,1.1,a=min(1,1-max(h,0)*5)))
    if h>=0:
        q=c.p(ball2(t)[0])[0];im=screen(im,flare(q[0],q[1],2.*math.exp(-h*14),WA));im=shock(im,q[0],q[1],h,WA,1.,1500,45,8);i=int(round((u-.14)*24))
        if i in(0,1):im=impact(im,q[0],q[1],i==0,u)
        im=ca(im,8*math.exp(-h*12))
    if u>.45:
        s=lerp(2.6,1,out((u-.45)/.15));k=shake(u,12*math.exp(-(u-.45)*4)+2);im=text(im,'GOOOOOOL!!!',W/2+k[0],H-150+k[1],210*s,stroke=13,shear=.14)
    return im
# ---- abraco
HX,HY=-13.,4.
def hugp(who,u):
    sg=-1 if who=='d' else 1;yw=0 if who=='d' else 180;Tm=1.15;s=max(1-u/Tm,0);dist=.175+3.7*Tm*(s*.6+s*s*.3)
    k=ease((u-.55)/.55);lat=(.065 if who=='d' else -.065);pos=(HX+sg*dist,HY+lat*k)
    r=run((.1 if who=='d' else .6)-dist/2.3,pos,yw,lean=12)
    sq=.05*math.exp(-max(u-Tm,0)*4)*math.sin(max(u-Tm,0)*16);b=.012*math.sin(u*2.6);sw=1.5*math.sin(u*1.7)
    if who=='d':h=pose(pos=(pos[0]-sq*.5,pos[1],.925+b*.4),yaw=yw+sw,pitch=4,bend=5,side=13,hb=10+b*60,ht=20,fL=(-.06,.05,-.835),fR=(-.20,-.05,-.80),tR=30,hL=(.45,-.24,.02),hR=(.43,.03,-.10),eL=(.0,1,.1),eR=(.0,-1,-.1))
    else:h=pose(pos=(pos[0]+sq*.5,pos[1],.935+b*.4),yaw=yw+sw,pitch=4,bend=5,side=13,hb=12+b*60,ht=20,fL=(-.18,.05,-.80),fR=(-.04,-.05,-.835),tL=30,hL=(.42,-.24,-.22),hR=(.40,.03,-.28),eL=(.0,1,-.2),eR=(.0,-1,-.3))
    op=mixp(r,pose(**{**{a:r[a] for a in KEYS},'hL':(.30,.40,.06),'hR':(.30,-.40,.06)}),ease((u-.25)/.4));return mixp(op,h,ease((u-.88)/.32))
def confete(im,u):
    r=np.random.default_rng(2);im=np.ascontiguousarray(im)
    for px,py,s,p,q in r.random((80,5)):
        X=px*W+50*math.sin(u*2+p*9);Y=(py*1.6*H-.6*H+u*(140+170*s))%(1.25*H)-60;an=u*6*(q-.5)*4+p*6;L=5+11*s;w_=max(1.5,L*.5*abs(math.sin(u*5+q*20)));v=np.array([math.cos(an),math.sin(an)]);n=np.array([-v[1],v[0]]);P=np.array([X,Y])+np.array([v*L+n*w_,v*L-n*w_,-v*L-n*w_,-v*L+n*w_]);cv2.fillPoly(im,[P.astype(np.int32)],[(.75,.25,.98),(.95,.92,.95),(.35,.72,.95)][int(p*3)],cv2.LINE_AA)
    return im
def hugshot(u,c,lt,ex):
    im,_,_=scene2(c,-3,[actor('diego',hugp('d',u),ex,rim=1.1,sway=(-.12*(u<1.1),0,.04)),actor('mancha',hugp('m',u),ex,rim=1.1,sway=(.12*(u<1.1),0,.04))],bt=False,au=[(0,PINK,.85),(1,WA,.65)],wallt=u,withgoal=False,lt=lt,blur=3.6,haze=1.3)
    m=c.p(np.array([HX,HY,1.25]))[0];h=u-1.12
    if h>0:im=shock(im,m[0],m[1],h,(PINK+WA)/2,1.,1700,60,2.6);im=screen(im,(np.exp(-np.hypot(XX-m[0],YY-m[1])/420)*(.13+.5*math.exp(-h*5)))[...,None]*((PINK+WA)/2))
    return confete(screen(im,embers(u,PINK,60,6,up=300,sz=7)+embers(u,WA,60,9,up=260,sz=7)),u)
def p14(u,d):
    x=u/d;a=math.radians(lerp(104,34,ease((u-.3)/(d-.4))));z=ease((u-.55)/1.3);R=lerp(8.0,2.15,z);c=Cam((HX+R*math.cos(a),HY+R*math.sin(a),lerp(.6,1.55,z)),(HX,HY+.03,lerp(1.05,1.36,z)),42,lerp(.05,0,z))
    return hugshot(u,c,(.5,.65,.7),1 if u<1.02 else 2)
def p14b(u,d):
    x=u/d;a=math.radians(lerp(206,222,x));R=lerp(2.2,1.9,x);c=Cam((HX+R*math.cos(a),HY+R*math.sin(a),1.52),(HX,HY-.03,1.38),42,-.02);im=hugshot(u+3.2,c,(-.6,-.6,.7),2)
    return sub(im,'Irmãos. Dentro e fora de campo.') if u>.25 else im
def p15(u,d):
    k=out(u/.28);z=1-.06*u/d;sh=shake(u,14*math.exp(-u*5));a=np.clip(art('d_raiva',lerp(1000,590,k),410,880*z,u,sh=sh,pulse=.5)*1.15,0,1);b=np.clip(art('g_raiva',lerp(100,850,k),615,1500*z,u+2,sh=sh,pulse=.5)*1.2,0,1)
    l=W/2+(H/2-YY)*.32;m=np.clip((XX-l)/2+.5,0,1)[...,None];im=over(np.roll(a,-300,1),np.roll(b,330,1),m);P=(W/2+H/2*.32,-20);Q=(W/2-H/2*.32,H+20)
    if u<1.:im=screen(im,(lightning(u,PINK,[(P,Q)],1,.05,9)+lightning(u,WA,[(P,Q)],2,.06,7))*(1-u))
    im=screen(im,embers(u,PINK,40,8)*(1-m)+embers(u,WA,40,9)*m);im=im*(1-.85*np.clip((YY-H*.62)/(H*.22),0,1))[...,None]
    if u>.35:
        s=lerp(2.2,1,out((u-.35)/.15))
        for x,n,nm,rl,c in((W*.24,'10','DIEGO GONZALEZ','ASSISTÊNCIA',PINK),(W*.74,'5','GONZALEZ DE LA MANCHA','GOL',WA)):im=text(im,n,x,H-265,200*s,c,stroke=10,shear=.14);im=text(im,nm,x,H-135,60,stroke=5,shear=.1);im=text(im,rl,x,H-70,46,(.85,.8,.82),font=B,stroke=3)
    return screen(im,np.full_like(im,max(0,1-u*5)))*min(1,(d-u)/.35)
SH=[(p1,2.25),(p2,1.75),(p3,1.),(p4,1.),(p5,2.375),(p6,1.375),(p7,1.125),(p8,1.125),(p9,1.),(p10,2.375),(p11,.625),(p12,.875),(p13,1.5),(p14,3.25),(p14b,2.25),(p15,2.375)]
T=[0]
for _,d_ in SH:T.append(T[-1]+d_)
NF=round(T[-1]*24)
if __name__=='__main__':
    a=sys.argv
    if a[1]=='info':print(T,NF,HB)
    elif a[1]=='prev':
        import os
        for s in a[2:]:
            k,u=s.split(':');i=round((T[int(k)-1]+float(u))*24);cv2.imwrite(f'fr3/p{i:04d}.jpg',cv2.resize(frame(i),(720,540),interpolation=cv2.INTER_AREA))
    else:
        import os
        for i in range(int(a[2]),int(a[3])):
            o=f'fr3/f{i:04d}.jpg'
            try:os.close(os.open(o+'.lk',os.O_CREAT|os.O_EXCL))
            except FileExistsError:continue
            cv2.imwrite(o,frame(i),[1,95])
