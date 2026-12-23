import sys,json
import film2 as F2
from PIL import Image,ImageDraw,ImageFont
from film2 import *
from rend import PAL
from film2 import _r,_P0
OR=np.array([.10,.42,1.],np.float32);YE=np.array([.25,.85,1.],np.float32);RD=np.array([.12,.08,.85],np.float32);GD=np.array([.12,.66,.95],np.float32);IB=np.array([1.,.32,.20],np.float32);GN=np.array([.36,.88,.28],np.float32);SM=np.array([.62,.58,.60],np.float32)
VD=json.load(open('vo/dur.json'))
def setball(f):FM.ball=f;F2.ball2=f
def nb(t):return np.array([0,0,-9.]),0
def sc(c,t,acts,ball=None,**k):
    if ball:setball(ball)
    return scene2(c,t,acts,bt=ball is not None,**k)
A_=lambda k,q,ex=0,rim=1.1,sw=(0,0,0),**z:actor(k,q,ex,rim=rim,sway=sw,**z)
_e={}
def talk(n,u):
    if not __import__('os').path.exists(f'vo/{n}.npy'):return int(u*8)%2
    """boca aberta quando a voz tem energia"""
    if u<0 or u>VD[n]:return 0
    if n not in _e:x=np.load(f'vo/{n}.npy');k=2000;e=np.array([np.sqrt((x[i:i+k]**2).mean()) for i in range(0,len(x),k)]);_e[n]=e/e.max()
    return 1 if _e[n][min(int(u*24),len(_e[n])-1)]>.30 else 0
def strk(t,K,Y,left=False,stop=None):
    K=np.array(K,float);q=mot.diegoR(t);d=_r(42).T@(q['pos'][:2]-_P0)
    o=mir(q) if left else {k:v.copy() for k,v in q.items()};s=-1 if left else 1
    o['pos'][:2]=K[:2]-_r(Y)@np.array([.46,-.12*s])+_r(Y)@np.array([d[0],d[1]*s]);o['yaw']=np.array(Y+(q['yaw']-42)*s)
    if t<-.46:
        v=-.52-t;g=ease((t+.60)/.14);f=_r(Y)@np.array([1.,0]);r=run(.93+(t+.52)*2.5+(.5 if left else 0),o['pos'][:2]*0+(K[:2]-f*(3.65+6.4*max(v,0))-_r(Y)@np.array([0,-.12*s])),Y);return {k:r[k]*(1-g)+o[k]*g if k!='yaw' else Y+(o[k]-Y)*g for k in o}
    return o
IDLE=lambda x,y,yw,u=0,**k:pose(**{**dict(pos=(x,y,.915+.006*math.sin(u*3+x)),yaw=yw,pitch=5,fL=(.06,.13,-.82),fR=(-.06,-.13,-.82),hL=(.05,.26,-.42),hR=(.05,-.26,-.42),bend=3+2*math.sin(u*3+y),hb=0),**k})
RDY=dict(pitch=22,fL=(.12,.18,-.62),fR=(.12,-.18,-.62),hL=(.25,.30,-.18),hR=(.25,-.30,-.18),hb=-14)
CPO=dict(roll=-62,pitch=0,fL=(-.05,.14,-.80),fR=(.25,-.05,-.52),tL=45,tR=30,hL=(.24,-.05,.44),hR=(.12,-.12,.52),eL=(-.3,.6,.2),eR=(-.3,-.6,.2),hb=-24)
def dive(s,G,y0,one=False,x0=-.7):
    """mergulho; s=0 contato da mao com G"""
    G=np.array(G,float);sg=1 if G[1]>=y0 else -1;g=G*np.array([1,sg,1]);yy=y0*sg;cp=dict(CPO)
    if g[2]<1.0:cp['roll']=-80
    if one:cp['hL']=(.10,.10,.10);cp['hR']=(.16,-.10,.53);cp['bend']=-8
    q0=pose(pos=(0,0,0),yaw=186,**cp);J=solve(q0)[1];h=J['hR'] if one else (J['hL']+J['hR'])/2;v=(h-J['che']);v=v/np.linalg.norm(v);h=h+v*(.10+BR*.8);P=g-h
    P[2]=max(P[2],.22)
    K=[(-.62,pose(pos=(x0,yy,.78),yaw=182,**RDY)),(-.36,pose(pos=(x0,yy+.10,.68),yaw=184,pitch=14,roll=-14,fL=(.1,.34,-.54),fR=(.12,-.24,-.50),hL=(.3,.1,.05),hR=(.3,-.4,.15),hb=-10)),
       (-.12,pose(pos=(lerp(x0,P[0],.6),lerp(yy,P[1],.72),lerp(.8,P[2],.75)),yaw=186,**{**cp,'roll':cp['roll']*.8})),(0,pose(pos=P,yaw=186,**cp)),
       (.22,pose(pos=P+np.array([0,.55,max(-.35,.2-P[2])]),yaw=186,**{**cp,'roll':-86})),(.5,pose(pos=(P[0],P[1]+1.0,.18),yaw=186,**{**cp,'roll':-94,'hL':(.3,.1,.3),'hR':(.3,-.1,.3)}))]
    q=keyed(K,s)
    if sg<0:q=mir(q);q['pos'][1]*=-1;q['yaw']=q['yaw']+360
    return q
def fly(K,G,T0,arc=0,cur=0,after=None,g0=0.):
    K=np.array(K,float);G=np.array(G,float)
    def f(t):
        if t<=g0:return K.copy(),0.
        u=(t-g0)/T0
        if u<1:p=K+(G-K)*u;p[2]+=arc*4*u*(1-u);p[1]+=cur*4*u*(1-u);return p,t*5
        if after is None:return G.copy(),3.
        v=t-g0-T0;A=np.array(after,float);k=1-math.exp(-v*2.2);p=G+(A-G)*k;p[2]=max(.13,G[2]+(A[2]-G[2])*k+max(0,.9*v-3.*v*v));return p,3+v*2
    return f
def fire(im,c,t,col=OR,d=.16,w=1.,a=1.):
    im=screen(im,btrail(c,t,col,d*1.5,w=2.1*w,a=.8*a));im=screen(im,btrail(c,t,YE,d,w=1.1*w,a=a));q=c.p(FM.ball(t)[0])[0];r=np.hypot(XX-q[0],YY-q[1])
    return screen(im,(np.exp(-r/(80*w+20))*.75*a)[...,None]*col)
def hit(im,c,p,h,u,col,n=1.,big=False):
    """impacto do chute em p; h = tempo desde o contato"""
    if h<0:return im
    b=c.p(np.array(p,float))[0];D,dm=debris(h*.8,b[0],b[1],col,3,int(60*n),.85*n);im=over(im,D,dm);im=shock(im,b[0],b[1],h,col,2.2);im=screen(im,flare(b[0],b[1],2.3*n*math.exp(-h*6),col))
    im=over(im,np.zeros_like(im),radial(u,b[0],b[1],560,75,6)[...,None]*.8*math.exp(-h*2.6));im=ca(im,9*math.exp(-h*6));i=int(round(h*24))
    if i==0:return np.ones_like(im)
    return impact(im,b[0],b[1],i in(1,4),u) if i in((1,2,4) if big else (1,2)) else im
def eyes(im,n,cx,cy,w,E,col,u):
    for x,y,t0 in E:
        g=np.clip((u-t0)/.07,0,1)*(.32+.8*np.exp(-max(u-t0-.07,0)*4.5))
        if g>0:im=screen(im,flare(*A.loc(x,y,cx,cy,w),1.25*g,col))
    return im
def close(n,cx,cy,w0,w1,col,E=(),bright=1.15,rot=.04,line=True,dim=0):
    def f(u,d):
        w=lerp(w0,w1,ease(u/d));im=np.clip(art(n,cx,cy,w,u,rot=lerp(rot,0,u/d),pulse=.6)*bright,0,1);im=eyes(im,n,cx,cy,w,E,col,u)
        im=screen(im,embers(u,col,45,5));im=im*min(1,.3+u/.15);im[:150]=0;im[H-150:]=0;return im
    return f
# ============ 1 falta
def s1(u,d):
    x=u/d;c=Cam((-62+6*x,-24+3*x,9-1.5*x),(-38,2,1.5),50,lerp(.03,0,x));ac=[A_('guadalupe',run(u*2.6,(-47+u*5,-5),0,sw=0) if 0 else run(u*2.6,(-47+u*5,-5),0)),A_('kovac',run(u*2+.3,(-34-u*2.4,-5),180)),A_('akari',run(u*2.4+.2,(-39+u*4,6),0)),A_('diego',run(u*2.4+.6,(-46+u*4,3),0)),A_('rm',run(u*2.2,(-33+u*2.5,7),20)),A_('rm2',run(u*2.2+.4,(-30+u*2,0),180)),A_('daniel',run(u*2.1+.1,(-44+u*3,-10),30)),A_('mancha',run(u*2+.1,(-55+u*3,1),0))]
    im,_,_=sc(c,u,ac,ball=lambda t:(np.array([-46.2+t*5,-5,.13]),t),wallt=u,tuf=False,blur=1.6);im=im*min(1,u/.35)
    im=im*(1-.35*np.exp(-((YY-H*.40)/190)**2))[...,None];k=out((u-.2)/.3)
    if u>.2:im=text(im,'OLIMPIA',W/2-lerp(900,90,k),H*.40,170,stroke=8,shear=.12,anchor='rm');im=text(im,'REAL MADRID',W/2+lerp(900,90,k),H*.40,120,(.16,.52,1.),stroke=8,shear=.12,anchor='lm');im=text(im,'X',W/2,H*.40,110,(.55,.2,1.),stroke=6)
    return im
def gu(t):   # condução e drible de Guadalupe; Kovac em x=-42
    x=-46.+4.6*t;b=ease((t-.42)/.30)*(1);y=-5-1.05*b+.75*ease((t-1.0)/.5);q=run(t*2.5,(x,y),-16*math.exp(-((t-.55)/.2)**2)+8*math.exp(-((t-1.2)/.25)**2),lean=13)
    if .35<t<.8:q['roll']=np.array(-15*math.sin(math.pi*(t-.35)/.45));
    return q
def gb(t):
    x=-46.+4.6*t+.62+.16*math.sin(t*15);b=ease((t-.33)/.24);return np.array([x,-5.05-1.1*b+.8*ease((t-.92)/.5),.13]),x*1.3
def kv(t):
    s=t;R=pose(pos=(-42.2,-5,.80),yaw=180,pitch=14,fL=(.14,.18,-.64),fR=(-.06,-.18,-.66),hL=(.15,.4,-.15),hR=(.15,-.4,-.15),hb=-8)
    K=[(.0,R),(.34,R),(.56,pose(pos=(-42.6,-4.5,.66),yaw=172,pitch=10,roll=-12,fL=(.62,-.12,-.30),fR=(-.22,-.12,-.58),tL=-10,hL=(-.1,.5,.0),hR=(.2,-.45,.05),hb=-6)),(.95,pose(pos=(-42.7,-4.4,.70),yaw=205,pitch=18,fL=(.2,.16,-.60),fR=(-.25,-.1,-.6),tR=40,hL=(.1,.45,.05),hR=(-.1,-.45,.0),ht=40)),(1.4,pose(pos=(-42.3,-4.4,.85),yaw=330,pitch=10,fL=(.15,.1,-.75),fR=(-.2,-.1,-.72),hL=(.1,.3,-.3),hR=(.1,-.3,-.3)))]
    return keyed(K,s)
def s2(u,d):
    t=-.95+u*.62;p=gu(t)['pos'];x=u/d;c=Cam((p[0]+lerp(4.0,2.7,x),p[1]+lerp(-2.4,-1.5,x),lerp(.5,.8,x)),(p[0]+.2,p[1],1.02),42,.05)
    im,_,_=sc(c,t,[A_('guadalupe',gu(t),sw=(-.18,0,.05))],ball=gb,au=[(0,YE,.7)],wallt=u,withgoal=False,lt=(.5,-.5,.75),blur=2.8,mb=(30,.02));im=speed(im,u,-.03,.3);return card(im,u-.15,'GUADALUPE',7,'OLIMPIA',YE) if u>.15 else im
s3=close('k_kf',835,840,1300,950,IB,[(560,975,.2),(1075,945,.35)])
s4=close('k_gf',830,590,1350,1050,RD,[(563,522,.25),(1062,467,.4)],1.35)
def s5(u,d):   # drible
    t=warp(u,[(0,-.05),(.5,.34),(1.5,.66),(1.9,.98),(d,1.30)]);x=u/d;p=gu(t)['pos'];c=Cam((-42.9+lerp(-1.6,2.4,ease(x)),-5.4-lerp(3.6,3.0,x),lerp(.55,.8,x)),(lerp(-43.7,-41.9,ease(x)),-5.2,.95),46,lerp(-.07,.06,x))
    im,_,_=sc(c,t,[A_('guadalupe',gu(t),0,1.3,(-.12,.08,.05)),A_('kovac',kv(t),1 if t>.5 else 0,1.1)],ball=gb,au=[(0,YE,.95),(1,acol('kovac'),.7)],wallt=u,withgoal=False,lt=(.2,-.75,.6),blur=3)
    im=screen(im,btrail(c,t,YE,.35,w=.9));k=np.clip((u-.5)/.15,0,1)*np.clip((1.6-u)/.2,0,1)
    if k>0:im=screen(im,speed(np.zeros_like(im),u,.0,.35*k,4))
    return im
def fall(t):
    return keyed([(-.2,run(.3,(-39.9,-5.1),0)),(.0,pose(pos=(-39.1,-5.1,.93),yaw=0,pitch=22,fL=(-.5,.05,-.55),fR=(-.62,-.05,-.40),tL=40,tR=50,hL=(.2,.35,-.05),hR=(.2,-.35,-.05),hb=-14)),(.25,pose(pos=(-38.0,-5.15,.82),yaw=4,pitch=58,roll=14,fL=(-.35,.1,-.66),fR=(-.1,-.08,-.78),tL=45,tR=40,hL=(.32,.35,.18),hR=(.38,-.28,.18),hb=-34)),(.55,pose(pos=(-36.9,-5.2,.26),yaw=10,pitch=84,roll=30,fL=(-.12,.12,-.72),fR=(.1,-.06,-.70),tL=40,tR=40,hL=(.32,.25,.22),hR=(.35,-.2,.25),hb=-30)),(1.,pose(pos=(-36.3,-5.25,.20),yaw=16,pitch=88,roll=52,fL=(.05,.1,-.72),fR=(.35,-.06,-.5),hL=(.25,.2,.2),hR=(.3,-.15,.2),hb=-10))],t)
def slide(t):
    x=-40.3+5.2*t*(1-.28*t) if t>0 else -40.3+7*t;return pose(pos=(x,-4.95,.24),yaw=-4,pitch=-56,roll=10,fL=(.30,.14,-.50),fR=(.02,-.05,-.85),tR=-12,hL=(-.30,.38,-.18),hR=(-.32,-.3,-.18),hb=38,eL=(-.6,.5,.3),eR=(-.6,-.5,.3),bend=16)
def s6(u,d):   # carrinho por tras
    t=warp(u,[(0,-.30),(.36,0),(.44,0),(1.0,.22),(d,.95)]);h=u-.36;x=u/d;sh=shake(u,.05*math.exp(-h*6)) if h>0 else (0,0);p=fall(t)['pos'];c=Cam((-37.6+sh[0]+x*.6,-8.4,.42+sh[1]),(lerp(-39.2,-37.4,x),-5,.72),48,.09)
    bl=lambda t:(np.array([-38.3+4*max(t,0)+1.*min(t,0),-5.1-.8*max(t,0),.13]),t*2)
    im,_,_=sc(c,t,[A_('guadalupe',fall(t),1 if h>0 else 0,1.1,(.1,0,.1)),A_('kovac',slide(t),1,1.2,(-.2,0,.1))],ball=bl,au=[(1,acol('kovac'),1.),(0,YE,.35)],wallt=u,withgoal=False,lt=(.3,-.7,.7),blur=3)
    if h>-.001:
        q=c.p(np.array([-39.0,-5,.25]))[0];im=hit(im,c,(-39,-5,.25),h,u,RD,.8)
    return im
def carta(im,c,P,yw,u,s=1.):
    a=math.radians(yw);r=np.array([-math.sin(a),math.cos(a),0]);up=np.array([math.cos(a)*-.15,math.sin(a)*-.15,1.]);up/=np.linalg.norm(up);w,h=.055*s,.08*s;P=np.array(P)
    q=c.p(np.array([P-r*w,P+r*w,P+r*w+up*2*h,P-r*w+up*2*h]))[:,:2];m=np.zeros((H,W),np.float32);cv2.fillPoly(m,[(q*8).astype(np.int32)],1.,cv2.LINE_AA,3);im=over(im,np.ones_like(im)*np.array([.10,.85,1.],np.float32),m[...,None]);cv2.polylines(im:=np.ascontiguousarray(im),[(q*8).astype(np.int32)],True,(.05,.10,.12),max(2,int(c.F/3*.004)),cv2.LINE_AA,3)
    m2=q.mean(0);return screen(im,flare(m2[0],m2[1],.55+.9*math.exp(-u*5),np.array([.15,.85,1.],np.float32)))
def s7(u,d):   # cartao amarelo
    k=out(u/.35,3);x=u/d;q=IDLE(-37.2,-3.9,205,u,hR=(lerp(.2,.10,k),-.10,lerp(-.3,.51,k)),eR=(-.4,-1,0),hb=4,bend=-2);kq=IDLE(-38.9,-4.7,25,u,hL=(.2,.36,-.1),hR=(.2,-.36,-.1),hb=-6)
    J=solve(q)[1];c=Cam((-37.0+.15*x,-7.1+.25*x,1.35),(-37.9,-4.25,lerp(1.62,1.60,x)),43,-.05);ex=talk('n2',-1)
    im,_,_=sc(c,u,[A_('ref',q,1 if .4<u<1.2 else 0,.7),A_('kovac',kq,0,1.)],au=[(1,acol('kovac'),.5)],wallt=u,withgoal=False,lt=(-.7,-.3,.7),blur=3);im=carta(im,c,J['hR']+np.array([0,0,.09]),252,max(u-.25,0),1.25)
    if .25<u:
        im=shock(im,*c.p(J['hR'])[0][:2],u-.25,np.array([.15,.85,1.],np.float32))
    return im
def s8(u,d):   # kovac reclama com a mao na cabeca
    x=u/d;k=ease(u/.35);q=IDLE(-38.6,-4.7,20,u*1.5,hL=(.32,.36,-.02+.04*math.sin(u*9)),hR=(lerp(.2,.10,k),lerp(-.3,-.06,k),lerp(-.2,.43,k)),eR=(.1,-1,.1),hb=-6-8*k,ht=8*math.sin(u*4));c=Cam((-36.9,-5.2+.25*x,1.52),(-38.6,-4.7,1.52),lerp(38,33,x),.05)
    im,_,_=sc(c,u,[A_('kovac',q,talk('kovac2',u-.05),1.2)],au=[(0,acol('kovac'),.9)],wallt=u,withgoal=False,lt=(.5,-.6,.7),blur=3.4);return im
PL=2.375   # duracao do Diego colocando a bola
def dplace(t):
    """chega com a bola nas maos, agacha, coloca no chao, levanta"""
    X,Y=K0[0]-.62,K0[1]-.02;st=dict(yaw=2.)
    hold=dict(hL=(.30,-.09,-.20),hR=(.30,.09,-.20),eL=(-.5,1,-.3),eR=(-.5,-1,-.3))
    a=pose(pos=(X-.10,Y,.90),pitch=6,fL=(.12,.13,-.80),fR=(-.12,-.13,-.80),hb=-8,**hold,**st)
    dn=pose(pos=(X,Y,.47),pitch=46,bend=24,fL=(.20,.27,-.38),fR=(-.30,-.14,-.36),tR=48,hL=(.45,-.08,-.24),hR=(.45,.08,-.24),eL=(-.3,1,0),eR=(-.3,-1,0),hb=-34,**st)
    J=solve(dn)[1];dx=K0-(J['hL']+J['hR'])/2+np.array([-.05,0,.03]);dn['pos'][:2]+=dx[:2]
    rel=pose(pos=(dn['pos'][0]-.05,Y,.50),pitch=40,bend=20,fL=(.20,.25,-.40),fR=(-.28,-.14,-.38),tR=46,hL=(.24,.10,-.38),hR=(.24,-.10,-.38),eL=(-.3,1,0),eR=(-.3,-1,0),hb=-20,**st)
    up=pose(pos=(X-.12,Y,.92),pitch=2,fL=(.08,.13,-.83),fR=(-.10,-.13,-.83),hL=(.04,.27,-.43),hR=(.04,-.27,-.43),eL=(-.8,.6,0),eR=(-.8,-.6,0),hb=-6,**st)
    return keyed([(0,a),(.25,a),(.95,dn),(1.12,dn),(1.38,rel),(2.1,up),(2.6,up)],t)
def plball(t):
    if t>=1.0:return K0.copy(),.3
    J=solve(dplace(t))[1];p=(J['hL']+J['hR'])/2+J['Rc']@np.array([.07,0,-.02]);k=ease((t-.70)/.30);return p*(1-k)+K0*k,.3
def splace(u,d):
    x=ease(u/d);c=Cam((K0[0]+lerp(2.5,1.75,x),K0[1]-lerp(1.55,1.15,x),lerp(.62,.34,x)),(K0[0]-.34,K0[1],lerp(.80,.62,ease((u-.2)/.8)) if u<1.4 else lerp(.62,.92,ease((u-1.4)/.8))),50,lerp(.05,-.02,x))
    h=u-1.0;im,_,_=sc(c,u,[A_('diego',dplace(u),0,1.2)],ball=plball,au=[(0,PINK,.25+.9*ease((u-1.0)/.9))],wallt=u,withgoal=False,lt=(.6,-.5,.7),blur=3.2)
    if h>0:
        b=c.p(K0)[0];im=shock(im,b[0],b[1],h,PINK,2.2,900,22,3.);im=screen(im,(np.exp(-np.hypot(XX-b[0],(YY-b[1])*1.6)/150)*.55*math.exp(-h*1.6))[...,None]*PINK)
    return im*min(1,.25+u/.15)
def s9(u,d):   # Diego coloca a bola; olhos, aura rosa
    return splace(u,PL) if u<PL-1e-6 else c2_(u-PL,d-PL)
_gk1=lambda t:None
G1=np.array([-.62,2.55,2.02]);T1=.92;B1=fly(K0,G1,T1,arc=.55,cur=-2.1,after=(-11.5,3.4,.13))
def s10(u,d):setball(B1);return p5(u,d)
RMs=lambda t,ex=0:[A_('rm',IDLE(-12,-3,190,t),ex),A_('rm2',IDLE(-9,4.6,170,t),ex)]
def s11(u,d):  # defesa 1
    t=warp(u,[(0,.40),(.62,.86),(1.02,.92),(1.10,.925),(d,1.75)]);h=u-1.02;x=u/d;c=Cam((lerp(-7.4,-5.2,ease(x)),lerp(-.9,.5,x),lerp(.7,1.15,x)),(-.4,lerp(.9,1.9,ease(x*1.4)),lerp(1.35,1.5,x)),50,lerp(-.08,.05,x))
    im,_,_=sc(c,t,[A_('ivar',dive(t-T1,G1,-.6),1 if t>.8 else 0,1.2,(0,-.2,.05))],ball=B1,au=[(0,acol('ivar'),1.)],wallt=u,lt=(-.7,-.3,.7),blur=1.7)
    if h<0:im=screen(im,btrail(c,t,PINK,.22,w=1.2));q=c.p(B1(t)[0])[0];im=over(im,np.zeros_like(im),radial(u,q[0],q[1],560,60,3)[...,None]*.6)
    return hit(im,c,G1,h,u,IB)
KB1=np.array([-10.6,3.1,.13]);G2=np.array([-.55,-2.75,.62]);T2=.42;Y2=math.degrees(math.atan2(G2[1]-KB1[1],G2[0]-KB1[0]))
def s12(u,d):  # Akari chega no rebote
    t=lerp(-1.35,-.50,u/d);x=u/d;q=strk(t,KB1,Y2);p=q['pos'];c=Cam((p[0]+lerp(4.1,2.9,x),p[1]+lerp(1.6,1.0,x),lerp(.45,.7,x)),(p[0]+.3,p[1],1.0),42,-.05)
    bl=lambda t:(KB1+np.array([-1.6,.6,0])*max(-t-.25,0)*0+np.array([1.4*max(-t-.3,0),.3*max(-t-.3,0),.45*abs(math.sin(t*6))*max(-t-.35,0)]),t*2)
    im,_,_=sc(c,t,[A_('akari',q,talk('akari1',u-.1),1.3,(-.3,.05,.1)),A_('rm',run(t*2.4,(p[0]-2.2,p[1]-1.3),-10))],ball=bl,au=[(0,BLUE,1.)],wallt=u,withgoal=False,lt=(.6,.4,.7),blur=2.8,mb=(40,.02));return speed(im,u,.02,.4,3)
def shot(who,K,Y,G,Tf,col,ball,left,cam,au,big=False,slow=1.):
    """plano de chute: aproximacao, camera lenta, impacto"""
    def f(u,d):
        a=.62*slow;t=warp(u,[(0,-.46),(a*.45,-.16),(a*.95,-.02),(a,0),(a+.08,0),(a+.2,.05),(a+.5,.20),(d,.20+(d-a-.5)*.5)]);h=u-a;x=min(u/a,1);e=ease(x);sh=shake(u,(.09 if big else .05)*math.exp(-h*5)) if h>=0 else (0,0);(e0,e1,t0_,t1_,fv,r0,r1)=cam;E=np.array(e0)*(1-e)+np.array(e1)*e+np.array([sh[0],0,sh[1]]);tg=np.array(t0_)*(1-e)+np.array(t1_)*e
        c=Cam(np.array([K[0],K[1],0])+E,np.array([K[0],K[1],0])+tg,fv,lerp(r0,r1,e));sq=(np.array([1,.1,.3]),1.35) if 0<=h<.1 else None;fn=lambda t:strk(t,K,Y,left)
        im,_,_=sc(c,t,[A_(who,fn(t),1 if h>-.15 else 0,1.3,(-.1,.03,.1))],ball=ball,sq=sq,au=[(0,au,.7+.6*e)],wallt=u*.6,withgoal=False,lt=(.5,.5 if cam[1][1]>0 else -.5,.75),blur=3.2)
        if t>-.14:P,Q=foottrail(fn,t,key='toeL' if left else 'toeR',ink_='kL' if left else 'kR');im=screen(im,ribbon(c,P,Q,col))
        b=c.p(np.array(K))[0]
        if h<0:
            im=screen(im,(np.exp(-np.hypot(XX-b[0],YY-b[1])/(60+90*x))*.7*x)[...,None]*col)
            if x>.4:im=screen(im,lightning(u,col,[((b[0],b[1]),(b[0]-430,b[1]-480)),((b[0],b[1]),(b[0]+470,b[1]-380))],1,.2,5,2)*min((x-.4)*3,1))
        else:im=screen(im,btrail(c,t,col,.12)) if not big else fire(im,c,t);im=hit(im,c,K,h,u,col,1.5 if big else 1.,big)
        return im
    return f
B2=fly(KB1,G2,T2,arc=.1,after=(1.6,-6.6,.13))
s13=shot('akari',KB1,Y2,G2,T2,BLUE,B2,False,((2.6,2.6,.6),(1.9,2.0,.38),(-.5,0,1.),(-.05,-.05,.85),46,-.05,.09),BLUE)
def s14(u,d):  # defesa 2, rente ao chao
    t=warp(u,[(0,.06),(.45,.38),(.85,.42),(.93,.425),(d,1.20)]);h=u-.85;x=u/d;c=Cam((lerp(-5.8,-3.9,ease(x)),lerp(-.4,-1.4,x),lerp(.35,.55,x)),(-.4,lerp(-1.4,-2.7,ease(x*1.4)),lerp(.95,.75,x)),50,lerp(.09,-.04,x))
    im,_,_=sc(c,t,[A_('ivar',dive(t-T2,G2,.2),1,1.2,(0,.2,.05))],ball=B2,au=[(0,acol('ivar'),1.)],wallt=u,lt=(-.7,.2,.7),blur=1.7)
    if h<0:im=screen(im,btrail(c,t,BLUE,.18,w=1.3));q=c.p(B2(t)[0])[0];im=over(im,np.zeros_like(im),radial(u,q[0],q[1],560,60,3)[...,None]*.6)
    return hit(im,c,G2,h,u,IB)
BOX=[('mancha',-11.5,2.5,-20),('akari',-9.2,-1.8,-15),('rm',-8.1,-1.2,190),('rm2',-10.2,3.3,170),('rm',-5.8,1.3,195),('daniel',-14,-2,200),('guadalupe',-13.5,-4.2,10)]
def s15(u,d):  # a area se arma para o escanteio
    x=ease(u/d);c=Cam((lerp(-27,-22,x),lerp(-13,-20,x),lerp(8.5,6.5,x)),(-5,lerp(1,-3,x),.8),lerp(44,40,x),lerp(-.04,.02,x));ac=[]
    for i,(k,xx,yy,yw) in enumerate(BOX):
        s=max(1-u/1.4,0);ac.append(A_(k,run(u*2.2+i*.3,(xx-3.5*s*(1 if yw<90 else -.6),yy+s*1.2*(-1)**i),yw,amp=.3+.6*s)))
    ac+=[A_('ivar',pose(pos=(-1.,0,.78),yaw=190,**RDY)),A_('diego',IDLE(-.9,-33.9,120,u))]
    im,_,_=sc(c,u,ac,ball=lambda t:(np.array([-.35,-33.6,.13]),0),au=[(7,acol('ivar'),.6)],wallt=u,tuf=False,blur=1.5);k=out((u-.3)/.25)
    return text(im,'ESCANTEIO',W/2+lerp(700,0,k),170,110,stroke=8,shear=.14) if u>.3 else im
s16=close('k_if',670,690,1250,880,IB,[(470,592,.3),(855,588,.45)],1.2)
KC=np.array([-.35,-33.6,.13])
def BC_(t):
    if t<=0:return KC.copy(),0.
    if t<TH:
        u=t/TH;p=KC+(HB-KC)*u;p[2]+=4.2*4*u*(1-u);p[0]-=3.*u*(1-u);return p,t*2.5
    return BH(t-TH)
G3=np.array([-.55,1.75,2.0]);T3=.30;BH=fly(HB,G3,T3,after=(-9.2,-3.0,.13))
def flag(im,c,X,Y,u):
    a=c.p(np.array([[X,Y,0],[X,Y,1.5]]))
    if a[:,2].min()<.2:return im
    im=np.ascontiguousarray(im);w=max(2,int(c.F/a[0,2]*.028));cv2.line(im,tuple(map(int,a[0,:2])),tuple(map(int,a[1,:2])),(.10,.06,.08),w+4,cv2.LINE_AA);cv2.line(im,tuple(map(int,a[0,:2])),tuple(map(int,a[1,:2])),(.90,.88,.90),w,cv2.LINE_AA)
    n=8;T_=[];B_=[]
    for i in range(n+1):s=i/n;wv=.05*math.sin(u*5-s*5)*s;T_.append([X-.40*s,Y+wv,1.49]);B_.append([X-.40*s,Y+wv,1.49-.30])
    q=c.p(np.array(T_+B_[::-1]))[:,:2].astype(np.int32);cv2.fillPoly(im,[q],(.12,.40,.98),cv2.LINE_AA);cv2.polylines(im,[q],True,(.05,.05,.12),3,cv2.LINE_AA);return im
sC=shot('diego',KC,100,HB,TH,PINK,BC_,True,((-3.2,1.9,.6),(-2.4,2.0,.42),(.1,-.7,1.0),(-.05,-.15,.85),50,.04,-.07),PINK)
def s17(u,d):
    im=sC(u,d);return im
def s18(u,d):  # cabecada
    setball(BC_);old=F2.wall;D=F2.actor
    F2.actor=lambda k,*a,**z:D({'def':'rm','gk':'ivar'}.get(k,k),*a,**{x:y for x,y in z.items() if x!='num'})
    try:return p10(u+.35,d+.35)
    finally:F2.actor=D
def s19(u,d):  # defesa 3, camera atras do gol
    t=warp(u,[(0,.0),(.40,.26),(.75,.30),(.83,.305),(d,1.25)]);h=u-.75;x=u/d;c=Cam((lerp(3.9,3.3,x),lerp(-.6,.1,x),lerp(1.1,1.3,x)),(-.8,lerp(.7,1.0,x),1.55),54,-.05)
    im,_,_=sc(c,t,[A_('ivar',dive(t-T3,G3,.0,one=True),1,1.3,(0,-.2,.05)),A_('mancha',mancha(TH+t),1)],ball=BH,au=[(0,acol('ivar'),1.),(1,WA,.6)],wallt=u,lt=(.6,-.2,.8),blur=1.8,tuf=False)
    if h<0:im=screen(im,btrail(c,t,WA,.16,w=1.2))
    return hit(im,c,G3,h,u,IB)
s20=A.scream('n_raiva',820,900,1500,BLUE,830,1180,[],2,'')
def s20(u,d):
    w=lerp(1500,1180,ease(u/d));sh=shake(u,5);im=np.clip(art('n_raiva',820,860,w,u,rot=lerp(-.05,.02,u/d),pulse=.7,sh=sh)*1.15,0,1);im=screen(im,lightning(u,BLUE,[((-20,900),(260,120)),((W+20,900),(W-240,120))],6,.17,6,3));im=screen(im,embers(u,BLUE,60,5,up=800));im[:150]=0;im[H-150:]=0;return im
KB3=np.array([-9.2,-3.0,.13]);G4=np.array([-1.18,-.25,1.20]);T4=.40;Y4=math.degrees(math.atan2(2.75,8.2));B4a=fly(KB3,G4,T4,arc=.05)
s21=shot('akari',KB3,Y4,G4,T4,BLUE,B4a,False,((1.8,-3.2,.55),(1.3,-2.5,.40),(-.45,0,1.),(0,.1,.85),47,.06,-.10),BLUE)
def catch(s):
    b=dict(yaw=186);v=ease(max(s,0)/.5);x=-.85+.55*v
    K=[(-.35,pose(pos=(-.85,-.1,.78),yaw=182,**RDY)),(-.03,pose(pos=(-.85,-.22,.84),yaw=184,pitch=10,fL=(.18,.18,-.70),fR=(-.10,-.18,-.72),hL=(.36,.0,-.10),hR=(.36,.0,-.10),hb=-10,bend=4)),(.12,pose(pos=(-.70,-.22,.78),yaw=184,pitch=24,bend=16,fL=(.30,.20,-.60),fR=(-.12,-.20,-.66),hL=(.27,-.10,-.16),hR=(.27,.10,-.16),hb=-24)),(.7,pose(pos=(-.38,-.22,.84),yaw=184,pitch=12,bend=8,fL=(.24,.19,-.70),fR=(-.14,-.19,-.70),hL=(.26,-.09,-.17),hR=(.26,.09,-.17),hb=-14)),(1.8,pose(pos=(-.38,-.22,.91),yaw=182,pitch=3,bend=3,fL=(.08,.16,-.82),fR=(-.06,-.16,-.82),hL=(.25,-.08,-.20),hR=(.25,.08,-.20),hb=2))]
    return keyed(K,s)
def cb(t):
    if t<T4:return B4a(t)
    J=solve(catch(t-T4))[1];m=(J['hL']+J['hR'])/2;return m+J['Rc']@np.array([.05,0,-.01]),t*0
def s22(u,d):  # agarra
    t=warp(u,[(0,.05),(.42,.38),(.5,.40),(.58,.401),(1.3,.62),(d,2.2)]);h=u-.5;x=u/d;c=Cam((lerp(-5.2,-3.1,ease(x*1.2)),lerp(-1.1,-.5,x),lerp(.7,1.35,x)),(-.4,-.22,lerp(1.15,1.28,x)),lerp(46,38,x),lerp(.06,0,x));sh=shake(u,.04*math.exp(-h*6)) if h>0 else (0,0);c=Cam(c.e+np.array([0,sh[0],sh[1]]),(-.4,-.22,lerp(1.15,1.28,x)),lerp(46,38,x),lerp(.06,0,x))
    im,_,_=sc(c,t,[A_('ivar',catch(t-T4),0 if h>.25 else 1,1.2,(0,0,.1*math.exp(-max(h,0)*2)))],ball=cb,au=[(0,acol('ivar'),1.1*math.exp(-max(h-.4,0)*.6))],wallt=u,lt=(-.7,-.3,.7),blur=2.)
    if h<0:im=screen(im,btrail(c,t,BLUE,.18,w=1.4));q=c.p(cb(t)[0])[0];im=over(im,np.zeros_like(im),radial(u,q[0],q[1],520,70,3)[...,None]*.8)
    im=hit(im,c,G4,h,u,IB)
    if h>.5:g=im.mean(2,keepdims=True);k=.65*ease((h-.5)/.4);im=im*(1-k)+g*k*np.array([1.05,.95,.92],np.float32)*.85
    return im
s23=close('k_ir',790,640,1250,980,IB,[(610,570,.15),(985,565,.3)],1.2,-.05)
REL=.95
def throw(t):
    K=[(0,pose(pos=(-9.5,0,.92),yaw=188,hL=(.25,-.05,-.20),hR=(.25,.06,-.20),pitch=4)),(.45,pose(pos=(-9.6,0,.88),yaw=150,twist=-42,pitch=-6,bend=-12,fL=(.30,.10,-.74),fR=(-.30,-.10,-.66),hL=(.42,.18,.16),hR=(-.38,-.30,.10),eR=(-.4,-1,-.2),hb=0,ht=40)),(.80,pose(pos=(-10.1,0,.86),yaw=172,twist=-10,pitch=4,bend=-4,fL=(.44,.08,-.62),fR=(-.42,-.08,-.60),tR=30,hL=(.20,.34,-.16),hR=(-.10,-.24,.48),eR=(0,-1,.3),ht=14)),(REL,pose(pos=(-10.4,0,.87),yaw=188,twist=16,pitch=14,bend=10,fL=(.34,.08,-.68),fR=(-.46,-.08,-.58),tR=45,hL=(-.10,.36,-.26),hR=(.26,-.10,.44),eR=(0,-1,.2),ht=-10)),(1.25,pose(pos=(-10.8,0,.86),yaw=205,twist=34,pitch=24,bend=18,fL=(.18,.08,-.74),fR=(-.40,-.05,-.55),tR=50,hL=(-.30,.30,-.25),hR=(.30,.22,-.18),hb=-24)),(1.9,pose(pos=(-10.9,0,.92),yaw=195,pitch=8,hL=(.05,.26,-.42),hR=(.1,-.2,-.40)))]
    return keyed(K,t)
def tb(t):
    J=solve(throw(min(t,REL)))[1];p=J['hR']+J['Rc']@np.array([.06,0,.09])
    if t<REL:return p,0
    v=t-REL;return p+np.array([-30*v,2.*v,7.*v-4.9*v*v]),v*4
def s24(u,d):  # lancamento
    t=warp(u,[(0,.0),(.9,.80),(1.05,REL),(d,REL+.55)]);h=u-1.05;x=u/d;c=Cam((-13.6-.8*x,3.6,.75),(-10.4-.9*x,.2,lerp(1.2,1.4,x)),lerp(36,42,x),-.07)
    im,_,_=sc(c,t,[A_('ivar',throw(t),talk('ivar3',u-.05),1.2,(.1,0,.05))],ball=tb,au=[(0,acol('ivar'),.9)],wallt=u,lt=(-.5,.6,.7),blur=2.4)
    if h>0:im=screen(im,btrail(c,t,IB,.2,w=1.1));q=c.p(tb(REL)[0])[0];im=shock(im,q[0],q[1],h,IB);im=screen(im,flare(q[0],q[1],1.5*math.exp(-h*7),IB))
    return im
# ============ contra-ataque (campo espelhado: gol do Olimpia em x=0)
DP=np.array([-50.,3.,.13]);YD=-32
def s25(u,d):  # Daniel recebe
    t=u*.72;x=u/d;px=-58+5.2*t;q=run(t*2.4,(px,3.2),0,ht=-34*(1-ease((t-.7)/.4)),hb=-12);c=Cam((px+lerp(4.2,2.9,x),3.2+lerp(2.6,1.7,x),lerp(.5,.75,x)),(px+.2,3.2,1.05),43,-.05);T_=1.35
    bl=lambda t:(np.array([lerp(px-13,px+.75,min(t/T_,1)),3.3,.35+5.2*max(1-t/T_,0)]),t*3)
    im,_,_=sc(c,t,[A_('daniel',q,0,1.2,(-.2,0,.05)),A_('joaquim',run(t*2.2+.4,(px-6,-1.5),0))],ball=bl,au=[(0,acol('daniel'),1.)],wallt=u,withgoal=False,lt=(.5,.5,.75),blur=2.8,mb=(30,.02));im=screen(im,btrail(c,t,IB,.25,w=.8));im=speed(im,u,.03,.3);return card(im,u-.2,'DANIEL',10,'REAL MADRID',SM) if u>.2 else im
s26=close('k_df',860,700,1500,900,GD,[(625,612,1.9),(1110,607,2.2)],1.2)
BP=fly(DP,(-33,-7.6,.13),1.0,arc=.25)
def s27(u,d):  # passe de primeira sem olhar
    t=warp(u,[(0,-.42),(.7,-.03),(.75,0),(.83,0),(1.2,.14),(d,.5)]);h=u-.75;x=u/d;q=strk(t,DP,YD);q['ht']=np.array(58.);q['hb']=np.array(-4.);c=Cam((DP[0]+lerp(2.8,2.2,x),DP[1]+lerp(2.6,2.0,x),lerp(.75,1.0,x)),(DP[0]-.15,DP[1]-.05,1.0),46,.05)
    im,_,_=sc(c,t,[A_('daniel',q,0,1.3,(-.05,.05,.05))],ball=BP,au=[(0,acol('daniel'),1.1)],wallt=u*.5,withgoal=False,lt=(.4,.6,.75),blur=3.4);b=c.p(DP)[0]
    if t>-.14:P,Q=foottrail(lambda s:strk(s,DP,YD),t);im=screen(im,ribbon(c,P,Q,SM))
    if h>=0:
        im=screen(im,btrail(c,t,GD,.14,w=.9))
        for k in(0,.10,.2):im=shock(im,b[0],b[1],h-k,GD if k==.1 else SM,2.4,1200,26,3.) if h>=k else im
        im=screen(im,flare(b[0],b[1],1.3*math.exp(-h*5),GD))
    return im
def pb0(t):return np.array([-33+5.6*t+.7+.15*math.sin(t*14),-7.5+.6*t,.13]),t*3
def s28(u,d):  # Pilat dispara
    t=u*.80;x=u/d;p=np.array([-33+5.6*t,-7.5+.6*t]);c=Cam((p[0]+lerp(4.4,2.7,x),p[1]+lerp(2.4,1.4,x),lerp(.42,.7,x)),(p[0]+.2,p[1]-.42,1.02),42,-.06)
    im,_,_=sc(c,t,[A_('pilat',run(t*2.7,p,6,lean=18),0,1.4,(-.32,0,.08))],ball=pb0,au=[(0,OR,1.25)],wallt=u,withgoal=False,lt=(.55,.5,.7),blur=2.8,mb=(46,.02));im=screen(im,btrail(c,t,OR,.4,w=1.));im=screen(im,embers(u,OR,60,3,up=700));im=speed(im,u,.03,.4,2);return card(im,u-.15,'PAULO PILAT',7,'REAL MADRID',OR) if u>.15 else im
def s29(u,d):  # os dois zagueiros
    k=out(u/.28);z=1-.06*u/d;sh=shake(u,12*math.exp(-u*5));a=np.clip(art('k_jr',lerp(1100,730,k),620,1500*z,u,sh=sh,pulse=.5)*1.2,0,1);b=np.clip(art('k_mr',lerp(300,700,k),590,1500*z,u+2,sh=sh,pulse=.5)*1.3,0,1)
    l=W/2+(H/2-YY)*.32;m=np.clip((XX-l)/2+.5,0,1)[...,None];im=over(np.roll(a,-330,1),np.roll(b,340,1),m);P=(W/2+H/2*.32,-20);Q=(W/2-H/2*.32,H+20);im=screen(im,(lightning(u,GN,[(P,Q)],1,.05,9)+lightning(u,WHT,[(P,Q)],2,.06,6)*.6)*max(1-u*.8,.25));im=im*(1-.85*np.clip((YY-H*.62)/(H*.22),0,1))[...,None]
    for xx,n,nm,co in((W*.24,'4','JOAQUIM GUTIERREZ',GN),(W*.76,'69','MARIO GUSTAVO',(.85,.82,.84))):im=text(im,n,xx,H-300,150,co,stroke=9,shear=.14);im=text(im,nm,xx,H-190,58,stroke=5,shear=.1)
    return screen(im,np.full_like(im,max(0,1-u*6)))
D1=np.array([-24.,-4.1]);D2=np.array([-20.6,-2.9])
_PX=[(-.6,-29.0,-5.8,18),(.35,-25.3,-4.7,14),(.62,-24.5,-5.15,-40),(.95,-23.3,-4.95,-330),(1.15,-22.5,-4.5,-338),(1.45,-21.4,-3.6,-318),(1.7,-20.6,-1.95,-335),(2.2,-18.3,-1.6,-358),(3,-14.5,-1.5,-360)]
def ppos(t):T_=[a[0] for a in _PX];return np.array([np.interp(t,T_,[a[i] for a in _PX]) for i in(1,2,3)])
def pdr(t):
    w=[-.10,-.05,0,.05,.10];x,y,yw=np.mean([ppos(t+a) for a in w],0);q=run(t*2.5,(x,y),yw,lean=15)
    if .4<t<1.05:k=math.sin(math.pi*(t-.4)/.65);q['pos'][2]-=.07*k;q['roll']=np.array(-12*k);q['hL']=q['hL']*(1-k)+np.array([.1,.52,.05])*k;q['hR']=q['hR']*(1-k)+np.array([.1,-.52,.05])*k
    if 1.35<t<1.85:k=math.sin(math.pi*(t-1.35)/.5);q['roll']=np.array(16*k);q['pos'][2]-=.05*k
    return q
def pbl(t):
    a=[ppos(t+s) for s in(.02,.08,.14)];p=np.mean(a,0);yw=math.radians(ppos(t)[2] if t<.45 or t>1.05 else -10);return np.array([p[0]+.42*math.cos(yw),p[1]+.42*math.sin(yw)+(-.35*math.sin(math.pi*min(max((t-.4)/.65,0),1))),.13]),t*3
def zag(P,t0,t,side,yw0=175):
    s=t-t0;R=pose(pos=(*P,.79),yaw=yw0,pitch=16,fL=(.14,.18,-.64),fR=(-.06,-.18,-.66),hL=(.18,.42,-.12),hR=(.18,-.42,-.12),hb=-10);S=side
    q=keyed([(-.3,R),(-.02,pose(pos=(P[0]-.45,P[1],.64),yaw=yw0,pitch=12,fL=(.60,.0,-.32),fR=(-.25,-.12,-.56),tR=30,hL=(-.05,.5,.05),hR=(.2,-.46,.1),hb=-8)),(.30,pose(pos=(P[0]-.75,P[1]+.1*S,.60),yaw=yw0+40*S,pitch=30,roll=20*S,fL=(.40,.15,-.44),fR=(-.35,-.15,-.46),tR=45,hL=(.25,.5,.15),hR=(-.15,-.52,.2),hb=-20,ht=40*S)),(.75,pose(pos=(P[0]-.8,P[1]+.15*S,.42),yaw=yw0+95*S,pitch=26,fL=(.30,.14,-.24),fR=(-.36,-.12,-.36),tR=60,hL=(.3,.3,-.22),hR=(.1,-.42,-.12),hb=-24,ht=30*S))],s);return q
def s30(u,d):  # drible duplo com camera girando
    t=warp(u,[(0,-.25),(.55,.32),(1.5,.95),(1.9,1.28),(2.6,1.72),(d,2.35)]);x=u/d;p=np.mean([ppos(t+a) for a in(-.2,-.1,0,.1,.2)],0);a=math.radians(lerp(35,-265,ease(x)));R=lerp(3.9,3.3,math.sin(math.pi*x));c=Cam((p[0]+.4+R*math.cos(a),p[1]+R*math.sin(a),lerp(.7,1.1,x)),(p[0]+.35,p[1],.95),50,.08*math.sin(x*6))
    im,_,_=sc(c,t,[A_('pilat',pdr(t),0,1.4,(-.15*math.cos(t*6),.15*math.sin(t*6),.08)),A_('joaquim',zag(D1,.55,t,1),1 if t>.5 else 0),A_('mario',zag(D2,1.55,t,-1),1 if t>1.5 else 0)],ball=pbl,au=[(0,OR,1.25),(1,acol('joaquim'),.6),(2,acol('mario'),.7)],wallt=u,lt=(-.4,-.5,.85),blur=2.6,withgoal=x>.8)
    im=screen(im,btrail(c,t,OR,.55,34,1.2));im=screen(im,embers(u,OR,50,3,up=600));k=abs(math.sin(x*6))
    return im
s31=close('k_mf',650,610,1250,1000,WHT,[],1.35,-.07)
def scr(n,cx,cy,w,col,mx,my,sd,line):
    f=A.scream(n,cx,cy,w,col,mx,my,[],sd,line);return f
s32=scr('k_ps',790,640,1430,OR,1010,680,3,'QUEIMA TUDO!!!')
KP=np.array([-17.5,-1.4,.13]);G5=np.array([-.80,-3.12,2.12]);T5=.62;YP=math.degrees(math.atan2(G5[1]-KP[1],G5[0]-KP[0]))
PT=np.array([-.17,-3.80,2.02])
def B5(t):
    if t<=0:return KP.copy(),0.
    u=t/T5
    if u<1:p=KP+(G5-KP)*u;p[2]+=.10*4*u*(1-u);p[1]+=.9*4*u*(1-u);return p,t*5
    v=t-T5
    if v<.05:return G5+(PT-G5)*v/.05,t*5
    v-=.05;k=1-math.exp(-v*2.4);p=PT+np.array([3.2*k,-5.4*k,0]);p[2]=max(.13,PT[2]+1.6*v-4.9*v*v);return p,t*2
_sP=shot('pilat',KP,YP,G5,T5,OR,B5,False,((3.1,2.7,.6),(2.1,1.9,.30),(-.7,0,1.05),(-.05,0,.86),48,-.05,.11),OR,True,1.75)
def s33(u,d):
    im=_sP(u,d);h=u-1.085
    if h<0:im=screen(im,flames(u,OR,.35+.45*ease(u/1.05))*.75);im=screen(im,embers(u,OR,90,4,up=900,sz=7))
    elif h>.17:im=screen(im,flames(u,OR,1.1*math.exp(-h*.8))*.8*math.exp(-h*.7))
    return im
def cuc(t,ex=1):return A_('cucalouca',dive(t-T5,G5,.4,one=True),ex,1.35)
def s34(u,d):  # perseguindo a bola
    t=warp(u,[(0,.03),(d,.50)]);p,_=B5(t);x=u/d;v=B5(t+.02)[0]-p;v/=np.linalg.norm(v);c=Cam(p-v*lerp(1.9,2.6,x)+np.array([0,lerp(.5,.3,x),lerp(.25,.45,x)]),p+v*4+np.array([0,.3,-.1]),lerp(62,50,x),lerp(-.18,.10,x))
    im,_,_=sc(c,t,[cuc(t)],ball=B5,au=[(0,acol('cucalouca'),1.)],wallt=u,blur=2.,tuf=False);im=rblur(im,W/2,H/2,.09);im=fire(im,c,t,OR,.10,.9);im=screen(im,flames(u*1.6,OR,.55)*.55);return over(im,np.zeros_like(im),radial(u,W/2,H/2,650,90,3)[...,None]*.7)
s35=scr('k_cs',790,640,1470,GD,1010,690,5,'AQUI NÃO ENTRA!!!')
def s36(u,d):  # ponta dos dedos, camera lentissima
    t=T5+warp(u,[(0,-.26),(.7,-.09),(2.1,-.004),(2.2,0),(2.3,.001),(d,.045)]);h=u-2.2;x=min(u/2.2,1);e=ease(x);c=Cam(G5+np.array([lerp(-3.6,-1.35,e),lerp(2.3,1.55,e),lerp(-.9,-.25,e)]),G5+np.array([.12,lerp(.75,.28,e),lerp(-.45,-.16,e)]),lerp(48,40,e),lerp(.12,-.06,e))
    im,_,_=sc(c,t,[cuc(t)],ball=B5,au=[(0,acol('cucalouca'),1.1)],wallt=u*.25,lt=(-.7,.35,.65),blur=2.8,sq=(np.array([.2,1,0]),.86) if 0<=h<.15 else None,tuf=False)
    im=fire(im,c,t,OR,.07,1.3);b=c.p(B5(t)[0])[0];im=im*(1-.35*e*np.clip((np.hypot(XX-b[0],YY-b[1])-200)/600,0,1))[...,None]
    if h<0:return over(im,np.zeros_like(im),radial(u*.5,b[0],b[1],620,70,3)[...,None]*.6*e)
    q=c.p(G5)[0];im=shock(im,q[0],q[1],h,GD);im=screen(im,flare(q[0],q[1],2.4*math.exp(-h*4),GD));im=screen(im,lightning(u,GD,[((q[0],q[1]),(q[0]-600,q[1]-300)),((q[0],q[1]),(q[0]+560,q[1]+260))],8,.2,7,3)*math.exp(-h*3));i=int(round(h*24));return np.ones_like(im) if i==0 else impact(im,q[0],q[1],i==1,u) if i<3 else im
def s37(u,d):  # trave
    t=T5+.05+warp(u,[(0,-.045),(.30,0),(.40,.004),(.9,.12),(d,.75)]);h=u-.30;sh=shake(u,.05*math.exp(-h*6)) if h>0 else (0,0);x=u/d;c=Cam((-2.6+sh[0],-6.3+.4*x,1.25+sh[1]),(-.1,-3.7,lerp(1.95,1.6,x)),48,.08)
    im,_,_=sc(c,t,[cuc(T5+.05+max(h,0)*.55)],ball=B5,au=[(0,acol('cucalouca'),.8)],wallt=u,lt=(-.6,-.5,.7),blur=2.2,tuf=False);im=fire(im,c,t,OR,.10,1.,math.exp(-max(h,0)*1.6));im=hit(im,c,PT+np.array([.12,.1,0]),h,u,YE,.9,True)
    if h>.2:s=lerp(2.4,1,out((h-.2)/.15));k=shake(u,10*math.exp(-(h-.2)*4)+1);im=text(im,'NA TRAVE!',W*.40+k[0],230+k[1],170*s,stroke=12,shear=.14)
    return im
def s38(u,d):  # goleiro no chao, bola fora
    x=u/d;c=Cam((-5.6+.8*x,-6.4+.3*x,.55+.5*x),(-.7,-3.45,.78),33,lerp(.05,0,x));q=pose(pos=(-.7,-3.7,.44),yaw=195,pitch=34,fL=(-.34,.10,-.22),fR=(.18,-.14,-.36),tL=70,hL=(.32,.16,-.28),hR=(.34,-.16,-.28),hb=lerp(-10,-30,ease((u-.8)/.5)),kL=(.7,.2,-1),bend=8+3*math.sin(u*6))
    pi=IDLE(-10,-1.5,-6,u,hL=(.12,.10,.40),hR=(.12,-.10,.40),eL=(0,1,0),eR=(0,-1,0),hb=-10);bl=lambda t:(np.array([1.2+1.6*u-.2*u*u,-6.4-1.1*u+.12*u*u,.13]),u*2)
    im,_,_=sc(c,u,[A_('cucalouca',q,1 if math.sin(u*6)>0 else 0,1.3),A_('pilat',pi,0,1.),A_('joaquim',run(u*2,(-6.5+u*2,1.5),-20)),A_('mario',run(u*2+.4,(-8+u*2,.2),-20))],ball=bl,au=[(0,acol('cucalouca'),.9),(1,OR,.4)],wallt=u,lt=(-.6,-.5,.7),blur=2.);h=u-3.3
    if h>0:
        s=lerp(2.4,1,out(h/.15));k=shake(u,9*math.exp(-h*5)+.6);im=im*(1-.35*min(h/.2,1));im=text(im,'FIM DE JOGO',W/2+k[0],H*.30+k[1],180*s,stroke=12,shear=.14)
    return im*min(1,max(0,(d-u)/.22))
# ============ suspense
def beat(u,ts):return sum(math.exp(-((u-t)/.07)**2)+.6*math.exp(-((u-t-.2)/.07)**2) for t in ts)
def corner(u,d,z0,z1,amb,ts,feet=False):
    x=ease(u/d);K=np.array([-.45,-33.55,.13]);c=Cam((K[0]-lerp(z0,z1,x),K[1]+lerp(z0,z1,x)*.62,lerp(.55,.24,x)),(K[0],K[1],lerp(.42,.20,x)),40,0);ac=[]
    if feet:ac=[A_('pilat',pose(pos=(K[0]+.55,K[1]-1.15,.92),yaw=118,fL=(.03,.12,-.83),fR=(lerp(-.25,.0,ease(u/.6)),-.12,-.83)),0,1.)]
    im,_,_=sc(c,0,ac,ball=lambda t:(K,.3),au=[(0,OR,.35)] if feet else None,wallt=u*.12,withgoal=False,lt=(-.6,.5,.7),blur=4.6,haze=.6);im=flag(im,c,.02,-34.02,u*.5);b=beat(u,ts);im=im*amb*(1+.16*b);g=im.mean(2,keepdims=True);im=im*.55+g*.45
    r=np.hypot((XX-W/2)/W,(YY-H/2)/H);return im*(1-(.75+.2*b)*np.clip((r-.22)/.42,0,1)**1.2)[...,None]
def s39(u,d):return corner(u,d,4.8,2.9,lerp(1.,.62,u/d),(1.6,2.7))*min(1,u/.5)
s40=close('k_pr',760,640,900,640,RD,[(597,765,.5),(992,664,.7)],1.15,.03)
s41=close('k_cf',760,810,900,700,WHT,[(597,767,.35),(1030,720,.5)],1.2,-.03)
def s42(u,d):return corner(u,d,2.2,1.3,.60,(.35,1.35),True)
def s43(u,d):return np.zeros((H,W,3),np.float32)
# ============ epilogo: plantao e coletiva
def quad(im,c,P,col,edge=None,a=1.):
    q=c.p(np.array(P,float))
    if q[:,2].min()<.05:return im
    m=np.zeros((H,W),np.float32);k=(q[:,:2]*8).astype(np.int32);cv2.fillPoly(m,[k],1.,cv2.LINE_AA,3);im=over(im,np.ones_like(im)*np.array(col,np.float32),m[...,None]*a)
    if edge is not None:im=np.ascontiguousarray(im.astype(np.float32));cv2.polylines(im,[k],True,tuple(float(z) for z in edge),4,cv2.LINE_AA,3)
    return im
def warpq(im,c,tex,P,a=1.):
    q=c.p(np.array(P,float))[:,:2].astype(np.float32);h,w=tex.shape[:2];M=cv2.getPerspectiveTransform(np.float32([[0,0],[w,0],[w,h],[0,h]]),q)
    t=cv2.warpPerspective(tex.astype(np.float32),M,(W,H),flags=cv2.INTER_AREA);m=cv2.warpPerspective(np.ones((h,w),np.float32),M,(W,H));return over(im,t,m[...,None]*a)
_tx={}
def letra(im,s,x,y,z,col,font=F,anchor='mm'):
    p=Image.fromarray((np.clip(im,0,1)*255).astype(np.uint8));ImageDraw.Draw(p).text((x,y),s,tuple(int(v*255) for v in col),font=ImageFont.truetype(font,z),anchor=anchor);return np.array(p,np.float32)/255
def painel():   # fundo da coletiva: listras e nome do clube, sem patrocinio
    if 'p' not in _tx:
        t=np.zeros((900,1600,3),np.float32)+np.array([.13,.10,.11],np.float32)
        for y in range(6):
            for x in range(-1,6):
                cx=x*340+(y%2)*170+90;cy=80+y*150;t=letra(t,'OLIMPIA',cx,cy,58,(.86,.83,.85) if (x+y)%2 else (.45,.42,.44))
        _tx['p']=cv2.GaussianBlur(t,(0,0),2.2)
    return _tx['p']
def telao(u):   # telao do estudio
    t=np.zeros((560,1000,3),np.float32);g=np.linspace(0,1,1000,dtype=np.float32)[None,:,None];t+=np.array([.30,.09,.05],np.float32)*(1-g)+np.array([.08,.05,.28],np.float32)*g
    yy,xx=np.mgrid[0:560,0:1000].astype(np.float32);t+=(np.sin((xx+yy*.6)*.045-u*3)>.75)[...,None]*.035
    t=letra(t,'PLANTÃO',500,215,190,(1,1,1));t[330:338,170:830]=(.15,.2,1.);return letra(t,'ESPORTIVO',500,425,120,(.40,.80,1.))
def tarja(im,u,a,b,tag='URGENTE'):
    k=out(u/.35);x=lerp(-W,0,k);y=H-318
    if u<0:return im
    im=im.copy();x1=int(max(0,min(W,W+x-70)))
    if x1>70:im[y:y+104,70:x1]=np.array([.96,.95,.96],np.float32);im[y+104:y+158,70:x1]=np.array([.14,.08,.09],np.float32);im[y-46:y,70:min(330,x1)]=np.array([.12,.10,.86],np.float32)
    if k>.92:
        if int(u*2.4)%2==0 or u<.9:im=text(im,tag,200,y-23,38,font=F)
        im=text(im,a,96,y+54,66,(.08,.05,.06),font=F,anchor='lm');im=text(im,b,96,y+131,38,(1,1,1),font=B,anchor='lm')
    im=text(im,'AO VIVO',W-120,72,36,font=F);cv2.circle(im:=np.ascontiguousarray(im.astype(np.float32)),(W-208,72),11,(.12,.1,.95),-1,cv2.LINE_AA);return im
def tvliga(im,u):   # tela apagada que acende como TV
    if u<.10:h_=3;w_=int(W/2*ease(u/.10))
    elif u<.28:h_=int(H/2*ease((u-.10)/.18))+3;w_=W//2
    else:w_=None
    if w_ is not None:
        o=np.zeros_like(im);y0,y1,x0,x1=max(H//2-h_,0),H//2+h_,W//2-w_,W//2+w_;o[y0:y1,x0:x1]=im[y0:y1,x0:x1]*.4+.75*(1-u/.4);return o
    n=max(0,1-(u-.28)/.35)
    if n>0:r=np.random.default_rng(int(u*24));g=cv2.resize(r.random((H//4,W//4)).astype(np.float32),(W,H),interpolation=cv2.INTER_NEAREST);im=over(im,np.repeat(g[...,None],3,2),n*.6)
    return im*(1-.10*n*(YY%6<3))[...,None]
def senta(x,y,yw,u,**k):return pose(**{**dict(pos=(x,y,.50+.004*math.sin(u*2.6)),yaw=yw,pitch=5,bend=3+1.2*math.sin(u*2.6),fL=(.42,.14,-.40),fR=(.42,-.14,-.40),hL=(.40,.13,-.13),hR=(.40,-.13,-.13),eL=(-.4,1,-.5),eR=(-.4,-1,-.5),hb=-3+1.6*math.sin(u*3.1),ht=3*math.sin(u*1.3)),**k})
def cena(im,c,acts,lt=(.5,-.45,.8)):
    r,z,_=render(c,acts,lt,1.);a=r[...,3];hl=np.clip(cv2.GaussianBlur(cv2.resize(a,(W//2,H//2)),(0,0),7),0,1);im=screen(im,cv2.resize(hl,(W,H))[...,None]*np.array([.16,.12,.14],np.float32));return comp(im,r)
def s44(u,d):   # estudio
    x=ease(u/d);c=Cam((lerp(3.5,2.9,x),lerp(.35,.15,x),1.30),(0,lerp(.42,.36,x),1.10),36,0);g=np.clip(YY/H,0,1)[...,None];im=np.array([.20,.08,.07],np.float32)*(1.1-g)+np.array([.10,.05,.10],np.float32)*g
    for k in range(7):yy=-4.2+k*1.4;im=quad(im,c,[(-2.6,yy,0),(-2.6,yy+.05,0),(-2.6,yy+.05,3.4),(-2.6,yy,3.4)],(.75,.35,.22),a=.55)
    im=cv2.GaussianBlur(im,(0,0),5);im=warpq(im,c,telao(u),[(-1.9,.20,2.05),(-1.9,2.45,2.05),(-1.9,2.45,.85),(-1.9,.20,.85)])
    q=senta(0,-.12,4,u,ht=5*math.sin(u*1.7),hR=(.40,-.12,-.10+.05*max(0,math.sin(u*3.))));J=solve(q)[1];im=cena(im,c,[actor('anc',q,talk('ancora1',u-.75),rim=.9)]);P=lambda f,l,z:J['che']+J['Rc']@np.array([f,l,z])
    im=quad(im,c,[P(.125,-.052,.115),P(.125,.052,.115),P(.150,0,-.10)],(.95,.93,.95),(.06,.04,.05));im=quad(im,c,[P(.140,-.016,.100),P(.140,.016,.100),P(.158,.024,-.08),P(.160,0,-.12),P(.158,-.024,-.08)],(.12,.10,.80),(.06,.04,.05))
    im=quad(im,c,[(.32,-2.6,.79),(.32,2.6,.79),(.95,2.6,.76),(.95,-2.6,.76)],(.46,.30,.26),(.08,.05,.06));im=quad(im,c,[(.95,-2.6,.76),(.95,2.6,.76),(.95,2.6,-.2),(.95,-2.6,-.2)],(.20,.10,.09));im=quad(im,c,[(.955,-2.6,.73),(.955,2.6,.73),(.955,2.6,.70),(.955,-2.6,.70)],(1.,.65,.35))
    return tvliga(tarja(im,u-.9,'REAL MADRID ELIMINADO','Derrota tira o time da competição'),u)
def s45(u,d):   # arte da transferencia
    w=lerp(1480,1330,ease(u/d));im=np.clip(art('k_kf',lerp(800,835,u/d),1070,w,u,pulse=.4,rot=lerp(.03,0,u/d))*1.12,0,1);k=np.clip((W*.52-XX)/(W*.34)+.15,0,1)[...,None]
    im=im*(1-.86*k*0);im=im*(1-.75*np.clip((YY-H*.50)/(H*.2),0,1))[...,None];s=lerp(2.6,1,out((u-.25)/.16))
    if u>.25:sh=shake(u,14*math.exp(-(u-.25)*7));im=text(im,'TRANSFERIDO',W/2+sh[0],H*.60+sh[1],170*s,(.35,.85,1.),stroke=11,shear=.12)
    if u>.85:
        k=out((u-.85)/.3);im=text(im,'REAL MADRID',W*.44-lerp(500,0,k),H*.735,70,(.16,.52,1.),stroke=6,shear=.1,anchor='rm');im=text(im,'OLIMPIA',W*.60+lerp(500,0,k),H*.735,92,(1,1,1),stroke=7,shear=.1,anchor='lm')
        im=np.ascontiguousarray(im.astype(np.float32));y=int(H*.735);xx=int(W*.47);L=int(120*k);cv2.arrowedLine(im,(xx,y),(xx+L,y),(.05,.04,.05),22,cv2.LINE_AA,tipLength=.38);cv2.arrowedLine(im,(xx,y),(xx+L,y),(.35,.85,1.),11,cv2.LINE_AA,tipLength=.38)
    im=text(im,'LUKA KOVAC',W/2,150,120,stroke=8,shear=.12) if u>.1 else im
    return screen(im,np.full_like(im,max(0,1-u*7)))
def clarao(im,u,sd,n=5.5,big=1.):   # flashes dos fotografos
    r=np.random.default_rng(sd);t=0
    while t<8:
        t+=r.exponential(1/n);x,y,k=r.random()*W,r.uniform(.66,.86)*H,u-t;s=r.uniform(.5,1.2)*big
        if 0<=k<.30:e=math.exp(-k*10);im=screen(im,flare(x,y,1.5*s*e,np.array([1.,.95,.92],np.float32)));im=im*(1+.16*s*e)
    return im
def sala(c):
    im=np.zeros((H,W,3),np.float32)+np.array([.06,.05,.055],np.float32);return warpq(im,c,painel(),[(-1.0,-3.3,3.1),(-1.0,3.3,3.1),(-1.0,3.3,-.6),(-1.0,-3.3,-.6)])
def mesa(im,c,u):
    im=quad(im,c,[(.33,-2.2,.79),(.33,2.2,.79),(.92,2.2,.76),(.92,-2.2,.76)],(.90,.88,.90),(.08,.05,.06));im=quad(im,c,[(.92,-2.2,.76),(.92,2.2,.76),(.92,2.2,-.4),(.92,-2.2,-.4)],(.11,.08,.09));im=quad(im,c,[(.925,-2.2,.60),(.925,2.2,.60),(.925,2.2,.42),(.925,-2.2,.42)],(.90,.88,.90))
    im=np.ascontiguousarray(im.astype(np.float32))
    for y,z,cl in((-.27,1.00,(.12,.10,.80)),(-.13,.97,(.80,.35,.10)),(.02,1.0,(.12,.62,.95)),(.17,.97,(.25,.65,.25)),(.30,1.01,(.55,.52,.54))):
        a=c.p(np.array([[.62,y*1.25,.78],[.50,y,z]]));s=c.F/a[1,2];p=[tuple(map(int,q[:2])) for q in a];cv2.line(im,p[0],p[1],(.05,.04,.05),max(3,int(s*.018)),cv2.LINE_AA);cv2.circle(im,p[1],int(s*.034),(.04,.03,.04),-1,cv2.LINE_AA);cv2.circle(im,p[1],int(s*.026),(.28,.25,.27),-1,cv2.LINE_AA)
        o=c.p(np.array([[.53,y,z-.055]]))[0];h=int(s*.026);cv2.rectangle(im,(int(o[0])-h,int(o[1])-h),(int(o[0])+h,int(o[1])+h),cl,-1,cv2.LINE_AA);cv2.rectangle(im,(int(o[0])-h,int(o[1])-h),(int(o[0])+h,int(o[1])+h),(.04,.03,.04),3,cv2.LINE_AA)
    return im
def plateia(im,u,sd=3):   # jornalistas em silhueta
    r=np.random.default_rng(sd);m=np.zeros((H,W),np.float32)
    for i in range(7):
        x=int(W*(i+.5)/7+r.normal(0,30));y=int(H*.93+r.uniform(-45,40)+5*math.sin(u*2+i));cv2.ellipse(m,(x,y),(66,84),0,0,360,1.,-1,cv2.LINE_AA);cv2.ellipse(m,(x,y+205),(150,140),0,0,360,1.,-1,cv2.LINE_AA)
        if i%3==1:cv2.rectangle(m,(x+40,y-120),(x+170,y-35),1.,-1);cv2.circle(m,(x+105,y-78),46,1.,-1)
    m=cv2.GaussianBlur(m,(0,0),6)[...,None];return over(im,np.zeros_like(im)+np.array([.045,.03,.04],np.float32),m*.97)
KS=lambda u,**k:senta(0,0,2,u,**k)
def s46(u,d):   # coletiva, plano aberto
    x=ease(u/d);c=Cam((lerp(4.7,4.0,x),lerp(-.9,-.5,x),1.50),(0,0,1.02),30,0);im=sala(c);im=cena(im,c,[actor('kol',KS(u,ht=-8+6*ease((u-.4)/.5)),0,rim=.9)]);im=mesa(im,c,u);im=plateia(im,u);im=clarao(im,u,4,7.);return tarja_(im,u) if 0 else im
def s47(u,d):   # Kovac responde
    x=ease(u/d);c=Cam((lerp(2.35,1.85,x),lerp(.42,.22,x),1.18),(0,0,lerp(1.16,1.20,x)),36,lerp(.03,0,x));im=sala(c);im=cv2.GaussianBlur(im.astype(np.float32),(0,0),4);v=u-.12
    q=KS(u,hb=-4-5*ease((u-2.)/.6),ht=4-6*ease((u-1.7)/.5));im=cena(im,c,[actor('kol',q,talk('kovac3',v),rim=1.1)]);im=mesa(im,c,u);im=clarao(im,u,9,3.5,.8)
    k=out((u-.25)/.3)
    if u>.25:x0=int(640*k);im=im.copy();im[H-322:H-172,0:x0]=im[H-322:H-172,0:x0]*.08+.03;im[H-172:H-164,0:x0]=np.array([.35,.85,1.],np.float32);im=text(im,'LUKA KOVAC',70-lerp(700,0,k),H-268,74,font=F,anchor='lm',stroke=6,shear=.1);im=text(im,'NOVO REFORÇO DO OLIMPIA',72-lerp(700,0,k),H-205,42,(.35,.85,1.),font=B,anchor='lm',stroke=4)
    return im
def s48(u,d):   # olhos: flash final
    w=lerp(900,720,ease(u/d));cx,cy=815,960;im=np.clip(art('k_kf',cx,cy,w,u,rot=lerp(-.02,.0,u/d),pulse=.6)*1.1,0,1);im=eyes(im,'k_kf',cx,cy,w,[(560,975,.45),(1075,945,.55)],IB,u);im=screen(im,embers(u,WHT,40,5));im=im*min(1,.3+u/.15);im[:150]=0;im[H-150:]=0
    h=u-(d-.30)
    return screen(im,np.full_like(im,min(1,h/.12))) if h>0 else im
def s49(u,d):return np.full((H,W,3),max(0,1-u/.18)**2,np.float32)
SH=[(s1,1.75),(s2,2.125),(s3,1.875),(s4,2.125),(s5,2.25),(s6,1.625),(s7,2.375),(s8,2.25),(s9,1.875+PL),(s10,2.25),(s11,2.125),(s12,1.375),(s13,1.375),(s14,1.875),(s15,2.125),(s16,2.75),(s17,1.375),(s18,2.),(s19,2.5),(s20,2.125),(s21,1.375),(s22,2.875),(s23,1.75),(s24,1.875),(s25,2.),(s26,4.125),(s27,1.75),(s28,2.),(s29,1.875),(s30,3.5),(s31,1.625),(s32,1.25),(s33,2.875),(s34,1.),(s35,1.875),(s36,3.),(s37,1.875),(s38,4.625),(s39,0),(s40,0),(s41,0),(s42,0),(s43,1.25),(s44,4.75),(s45,3.125),(s46,2.875),(s47,4.75),(s48,1.625),(s49,1.25)]
T=[0]
for _,d_ in SH:T.append(T[-1]+d_)
NF=round(T[-1]*24)
# fala: plano, atraso, arquivo, legenda, narrador?
LN=[(1,.35,'n1','Olimpia contra Real Madrid! Kovac encara Guadalupe!',1),(3,.08,'kovac1','Daqui você não passa!',0),(4,.08,'guada','Você já ficou pra trás.',0),(6,1.35,'n2','Falta dura! Cartão AMARELO pro Kovac!',1),(8,.05,'kovac2','O quê?! Eu nem encostei!',0),(9,PL+.08,'diego1','Essa bola... é minha.',0),(10,1.70,'n3','Diego bateu! DEFENDEU Ivar Eriksson!',1),(12,.10,'akari1','Sobrou pra mim!',0),(14,.55,'n4','De novo ele! Que defesa! Escanteio!',1),(16,.10,'ivar1','Ninguém... passa por mim.',0),(17,-.02,'diego2','Sobe, irmão!',0),(18,.55,'mancha','É MINHA!',0),(19,.45,'n5','Impossível! Ele pega TUDO!',1),(20,.45,'akari2','Agora... ENTRA!',0),(23,.08,'ivar2','Acabou pra vocês.',0),(24,.05,'ivar3','Daniel! Contra-ataque!',0),(26,.15,'daniel','O futebol é arte. E eu sou o artista.',0),(29,.12,'joaquim','Mario, fecha nele!',0),(31,.06,'mario','Pra onde ele foi?!',0),(32,.03,'pilat1','',0),(35,.03,'cuca1','',0),(37,.40,'n6','NA TRAVE! Por um triz! Cucalouca salva o Olimpia!',1),(44,.75,'ancora1','Plantão esportivo! Após a derrota e a eliminação do Real Madrid...',1),(45,.05,'ancora2','Luka Kovac é transferido para o Olimpia!',1),(46,.35,'rep1','Kovac! Por que o Olimpia?',1),(47,.12,'kovac3','Porque eu odeio perder. Então vim jogar com quem me venceu.',0)]
def cap_(im,t):
    for k,o,n,s,nar in LN:
        a=T[k-1]+o
        if s and a-.02<=t<a+max(VD[n],.9)+.1:return text(im,s,W/2,H-75,50 if nar else 58,(.55,.90,1.) if nar else (1,1,1),font=B,stroke=5)
    return im
def frame(i):
    t=i/24;k=max(j for j in range(len(SH)) if T[j]<=t+1e-6);u=t-T[k];im=np.clip(SH[k][0](u,SH[k][1]),0,1).astype(np.float32)
    if im.shape!=(H,W,3):raise ValueError(im.shape)
    if np.abs(im[...,0]-im[...,2]).max()>=.01:im=grade(im)+np.random.default_rng(i).normal(0,.010,(H,W,1)).astype(np.float32)
    im=np.clip(cap_(np.nan_to_num(im).astype(np.float32),t),0,1);return (im*255).astype(np.uint8)
if __name__=='__main__':
    import os;a=sys.argv;os.makedirs('fr6',exist_ok=True)
    if a[1]=='info':
        print(T[-1],NF)
        for j in range(len(LN)-1):
            e=T[LN[j][0]-1]+LN[j][1]+VD[LN[j][2]];n=T[LN[j+1][0]-1]+LN[j+1][1]
            if e>n+.05:print('sobrepoe',LN[j][2],LN[j+1][2],round(e-n,2))
    elif a[1]=='prev':
        for s in a[2:]:
            k,u=s.split(':');i=round((T[int(k)-1]+float(u))*24)
            try:cv2.imwrite(f'fr6/p{int(k):02d}_{i:04d}.jpg',cv2.resize(frame(i),(720,540),interpolation=cv2.INTER_AREA))
            except Exception as e:import traceback;print(s);traceback.print_exc(limit=-3)
    else:
        for i in range(int(a[2]),int(a[3])):
            o=f'fr6/f{i:04d}.jpg'
            try:os.close(os.open(o+'.lk',os.O_CREAT|os.O_EXCL))
            except FileExistsError:continue
            cv2.imwrite(o,frame(i),[1,95])
