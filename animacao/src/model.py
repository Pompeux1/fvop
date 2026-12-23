import numpy as np,cv2
from skimage.measure import marching_cubes
rng=np.random.default_rng(4)
def smin(a,b,k):h=np.clip(.5+.5*(b-a)/k,0,1);return b*(1-h)+a*h-k*h*(1-h)
def cap(P,a,b,rs):
    a=np.array(a,float);b=np.array(b,float);d=b-a;t=np.clip(((P-a)@d)/(d@d),0,1);r=np.interp(t,np.linspace(0,1,len(rs)),rs)
    return np.linalg.norm(P-(a+t[...,None]*d),axis=-1)-r
def ell(P,c,r):q=(P-np.array(c))/np.array(r);return (np.linalg.norm(q,axis=-1)-1)*min(r)
def loft(P,zs,ax,ay,cx=None):
    z=P[...,2];A=np.interp(z,zs,ax);B=np.interp(z,zs,ay);C=np.interp(z,zs,cx) if cx else 0
    d=(np.sqrt(((P[...,0]-C)/A)**2+(P[...,1]/B)**2)-1)*np.minimum(A,B);return np.maximum(d,np.maximum(zs[0]-z,z-zs[-1]))
def mc(f,lo,hi,h):
    ax=[np.arange(l,u+h,h) for l,u in zip(lo,hi)];P=np.stack(np.meshgrid(*ax,indexing='ij'),-1);v=f(P).astype(np.float32)
    V,F,N,_=marching_cubes(v,0,spacing=(h,)*3);V=V+np.array(lo);
    e=.004;g=np.stack([f(V+e*np.eye(3)[i])-f(V-e*np.eye(3)[i]) for i in range(3)],-1);g/=np.linalg.norm(g,axis=1,keepdims=True)+1e-9
    n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])
    return V,F,g
HIPZ=.95
def arm(s):
    def f(P):
        d=cap(P,(0,s*.17,1.42),(0,s*.47,1.42),[.060,.057,.052,.038]);d=smin(d,cap(P,(0,s*.47,1.42),(0,s*.73,1.42),[.038,.045,.040,.027]),.02)
        h=ell(P,(0,s*.775,1.418),(.036,.045,.02))
        for i in range(4):
            x=.027-.018*i;h=smin(h,cap(P,(x,s*.80,1.42),(x*1.25,s*(.865-.006*abs(i-1)),1.408),[.0115,.010]),.007)
        h=smin(h,cap(P,(.025,s*.75,1.415),(.062,s*.80,1.40),[.013,.010]),.01)
        return smin(d,h,.015)
    return f
def leg(s):
    def f(P):
        y=s*.095
        d=cap(P,(0,y,.95),(0.005,y,.50),[.070,.084,.080,.066,.053]);d=smin(d,cap(P,(.005,y,.50),(-.005,y,.09),[.053,.060,.062,.052,.041,.037]),.02)
        return smin(d,ell(P,(.028,y,.505),(.035,.036,.045)),.03)
    return f
def boot(s):
    def f(P):
        y=s*.095;d=cap(P,(-.03,y,.055),(.10,y,.040),[.044,.045,.040]);d=smin(d,cap(P,(.09,y,.036),(.185,y,.032),[.044,.030]),.03);d=smin(d,cap(P,(-.005,y,.07),(0,y,.13),[.045,.043]),.03)
        d=np.maximum(d,.006-P[...,2])
        for x,o in((-.05,-.02),(-.05,.02),(.1,-.028),(.1,.028),(.15,0)):d=np.minimum(d,cap(P,(x,y+o,.012),(x,y+o,-.008),[.009,.007]))
        return d
    return f
def shirt(P):
    d=loft(P,[.83,.92,1.02,1.15,1.28,1.38,1.44,1.485,1.52],[.160,.150,.122,.118,.135,.125,.10,.075,.058],[.215,.203,.172,.175,.198,.195,.150,.092,.064],[0,0,0,.004,.008,0,-.005,-.008,-.005])
    for s in(1,-1):
        sl=cap(P,(0,s*.13,1.405),(0,s*.42,1.415),[.080,.078,.082,.088]);sl=np.maximum(sl,s*P[...,1]-.385);d=smin(d,sl,.05)
    a=np.arctan2(P[...,1],P[...,0]);z=P[...,2]
    return d+.006*np.sin(a*5+z*16)*np.clip((1.25-z)/.3,0,1)+.004*np.sin(a*9-z*30)*np.clip((1.05-z)/.2,0,1)
def shorts(P):
    d=loft(P,[.74,.85,.95,1.0],[.105,.118,.105,.098],[.165,.170,.155,.148])
    for s in(1,-1):
        l=cap(P,(0,s*.092,.90),(0,s*.108,.58),[.098,.103,.106,.109]);l=np.maximum(np.maximum(l,.615-P[...,2]),.004-s*P[...,1]);d=smin(d,l,.012)
    a=np.arctan2(np.abs(P[...,1])-.1,P[...,0]);return d+.005*np.sin(a*5+P[...,2]*20)
def cran(P):return ell(P,(-.012,0,1.715),(.108,.086,.108))
def headf(P):
    d=smin(cran(P),cap(P,(.02,0,1.66),(.062,0,1.588),[.070,.060,.026]),.045)
    d=smin(d,cap(P,(.092,0,1.675),(.112,0,1.648),[.005,.009]),.014)
    for s in(1,-1):d=smin(d,ell(P,(-.012,s*.086,1.665),(.020,.012,.031)),.008)
    return smin(d,cap(P,(-.02,0,1.45),(-.015,0,1.62),[.056,.046,.048]),.02)
def cat(L):
    V,F,N,I=[],[],[],[];o=0
    for v,f,n,i in L:V.append(v);F.append(f+o);N.append(n);I.append(np.full(len(f),i) if np.isscalar(i) else i);o+=len(v)
    return np.concatenate(V),np.concatenate(F),np.concatenate(N),np.concatenate(I)
def lock(p,dirs,L,w,idn,flat=.45):
    """mecha curva; dirs = lista de direcoes ao longo"""
    n=8;P=[np.array(p,float)]
    D=[np.array(d,float)/np.linalg.norm(d) for d in dirs]
    for i in range(n):
        u=i/(n-1)*(len(D)-1);k=min(int(u),len(D)-2);d=D[k]*(1-(u-k))+D[k+1]*(u-k);P.append(P[-1]+d/np.linalg.norm(d)*L/n)
    P=np.array(P);V=[];N=[];c=np.array([-.012,0,1.70])
    for i in range(n):
        t=P[i+1]-P[i];t/=np.linalg.norm(t);o=P[i]-c;o-=t*(o@t);o/=np.linalg.norm(o)+1e-9;s=np.cross(t,o);r=w*(min(1,.55+i/n*1.5) if i<3 else 1)*(1-(i/n)**1.7)
        for a in np.arange(6)*np.pi/3:V.append(P[i]+s*np.cos(a)*r+o*np.sin(a)*r*flat);v=s*np.cos(a)*flat+o*np.sin(a);N.append(v/np.linalg.norm(v))
    V.append(P[-1]);N.append(t);F=[]
    for i in range(n-1):
        for j in range(6):a,b=i*6+j,i*6+(j+1)%6;F+=[(a,b,a+6),(b,b+6,a+6)]
    for j in range(6):F.append(((n-1)*6+j,(n-1)*6+(j+1)%6,n*6))
    return np.array(V),np.array(F),np.array(N),idn
def scalp(u,v,k=1.0):  # u azimute (0 frente), v elevacao
    d=np.array([np.cos(v)*np.cos(u),np.cos(v)*np.sin(u),np.sin(v)]);return np.array([-.012,0,1.715])+d*np.array([.108,.086,.108])*k,d
def hair_akari():
    L=[];i=10
    c=mc(lambda P:np.maximum(ell(P,(-.018,0,1.72),(.112,.095,.114)),np.minimum(1.0,(P[...,0]*.9-(P[...,2]-1.70)*.75-.02))),(-.15,-.12,1.58),(.12,.12,1.86),.006);L.append((*c,9))
    def add(p,d,l,w):
        nonlocal i;L.append(lock(p,d,l,w,i));i+=1
    # tras/lados
    for ring,(v,n,l) in enumerate(((-.1,13,.17),(.25,15,.19),(.6,13,.20),(.95,9,.19))):
        for u in np.linspace(.95,2*np.pi-.95,n):
            u=u+rng.normal(0,.08);p,d=scalp(u,v,1.0);out=d*np.array([1,1,.2]);add(p,[out*.9+[0,0,.1],out*.45+[-.12,0,-.8],out*.55+[-.15,0,-.9+rng.random()*.5]],l*rng.uniform(.65,1.0),rng.uniform(.020,.030))
    # franja
    for u,l,w in((-1.0,.20,.024),(-.78,.22,.022),(-.55,.175,.025),(-.32,.15,.026),(-.12,.165,.026),(.06,.15,.024),(.25,.17,.026),(.48,.16,.025),(.72,.21,.022),(.95,.21,.024)):
        p,d=scalp(u*.8,.95,1.02);s=np.array([.0,np.sin(u),0]);add(p,[np.array([.8,np.sin(u)*.4,.1]),np.array([.35,np.sin(u)*.5,-.9]),np.array([.02,np.sin(u)*.15,-1])],l*1.12,w)
    # brancas: laterais da frente
    global WHITE;WHITE=[]
    for u,l,w in((-.92,.25,.017),(-.62,.21,.013),(.9,.25,.017),(.60,.21,.013),(-.2,.17,.008),(1.15,.22,.014),(-1.15,.22,.014)):
        p,d=scalp(u*.8,.9,1.08);WHITE.append(i);add(p,[np.array([.8,np.sin(u)*.5,.1]),np.array([.35,np.sin(u)*.6,-.9]),np.array([.0,np.sin(u)*.25,-1])],l,w)
    # coque baguncado
    for k in range(20):
        a=rng.random()*6.28;e=rng.uniform(-.1,1.4);d=np.array([np.cos(a)*np.cos(e),np.sin(a)*np.cos(e),np.sin(e)]);add(np.array([-.065,0,1.825])+d*.012,[d+[0,0,.3],d*1+[-.2,0,0],d*.6+[-.2,0,-.8]],rng.uniform(.07,.13),.022)
    return cat(L)
def hair_spiky(lift=.35,ln=(.10,.15),fr=.155,w=(.019,.029),white=None,side=True,frz=.9,seed=7,mid=0.):
    global WHITE,rng;rng=np.random.default_rng(seed);WHITE=[];i=10
    L=[(*mc(lambda P:np.maximum(ell(P,(-.018,0,1.722),(.112,.094,.114)),np.minimum(1.0,(P[...,0]*.9-(P[...,2]-1.70)*.75-.02)) if side else 1.715-P[...,2]+np.clip(-P[...,0],0,1)*.35),(-.15,-.12,1.58),(.12,.12,1.86),.006),9)]
    def add(p,d,l,w_,u,v):
        nonlocal i
        if white is not None and white(p,u,v):WHITE.append(i)
        L.append(lock(p,d,l,w_,i));i+=1
    for v,n in(((-.42,15),(-.18,19),(.08,22)) if side else ())+((.30,24),(.55,23),(.80,20),(1.05,15),(1.28,10),(1.5,5)):
        a0=1.02 if v<.5 else .80 if v<.7 else .55 if v<1 else .0
        for u in np.linspace(a0,2*np.pi-a0,n):
            u+=rng.normal(0,.07);p,d=scalp(u,v,1.0);h=np.array([np.cos(u),np.sin(u),0]);t=np.cross([0,0,1.],h)*rng.normal(0,.55);up=np.array([0,0,1.]);o=d*.45+h*.55;f=rng.random()
            add(p,[o*.9+up*(lift+.30*max(v,0))+t*.3,o*(.42+lift*.5)-up*(.80-lift*1.4)+t*.7,o*(.05+.75*f*f+lift*.5)-up*(.95-lift*1.6-.75*f*f)+t*1.1],rng.uniform(*ln)*(1 if v>0 else .8),rng.uniform(*w),u,v)
    for lay,(vv,nn,k) in enumerate(((1.18,9,1.22),(.98,13,1.))):
        for u in np.linspace(-1.08,1.08,nn):
            u+=rng.normal(0,.05);p,d=scalp(u*.82,vv if frz>.95 or lay else vv,1.03);j=rng.normal(mid*np.sign(u+.01),.20);e=abs(u)>.8
            add(p,[np.array([.85,np.sin(u)*.45,.10+lift*.35]),np.array([.42,np.sin(u)*.36+j,-.80]),np.array([.04,np.sin(u)*.05+j*1.1,-1])],fr*k*rng.uniform(.82,1.12)*(1.3 if e and side else 1),rng.uniform(.013,.021),u,1.)
    return cat(L)
def beardf(P):
    m=ell(P,(.10,0,1.606),(.05,.027,.017));return np.maximum(np.maximum(headf(P)-.0085,P[...,2]-1.632+np.clip(.055-P[...,0],0,1)*-.9),np.maximum(-m,np.maximum(1.572-P[...,2],-.005-P[...,0])))
def hair_ivar():
    cr=lambda P:np.maximum(ell(P,(-.014,0,1.722),(.110,.088,.108))-.0045*np.abs(np.sin(P[...,1]*150+P[...,0]*8)),np.maximum(np.maximum((P[...,0]*.9-(P[...,2]-1.735)*.75-.03),1.70-P[...,2]+np.clip(-P[...,0]-.02,0,1)*.6),-1))
    L=[(*mc(cr,(-.15,-.12,1.60),(.13,.12,1.86),.0042),9)];i=10
    for s in(1,-1):
        p=np.array([-.085,s*.045,1.70])
        for k in range(13):
            r=.0235*(1-.035*k);c=p.copy();q=(.013 if k%2 else -.013);v,f,n=mc(lambda P:np.linalg.norm((P-c-[0,q*.55,0])/np.array([1.,1.05,1.0]),axis=-1)-r,c-.04,c+.04,.008);L.append((v,f,n,i));i+=1;p=p+np.array([-.010 if k<4 else .002,s*.0045,-.026])
    return cat(L)
def hoop(s):return mc(lambda P:np.hypot(np.hypot(P[...,0]+.008,P[...,2]-1.622)-.011,P[...,1]-s*.098)-.0027,(-.03,s*.098-.01,1.60),(.015,s*.098+.01,1.645),.0022)
HAIR=dict(guadalupe=lambda:hair_spiky(.12,(.085,.125),.170,(.013,.021),seed=7),
 pilat=lambda:hair_spiky(.18,(.075,.110),.150,(.013,.020),seed=12,white=lambda p,u,v:rng.random()<.11),
 kovac=lambda:hair_spiky(.52,(.070,.105),.120,(.011,.017),seed=21),
 joaquim=lambda:hair_spiky(.26,(.060,.092),.135,(.013,.020),seed=41,mid=.08),
 mario=lambda:hair_spiky(.24,(.050,.075),.108,(.012,.018),seed=52,mid=.03),
 daniel=lambda:hair_spiky(.12,(.080,.120),.165,(.013,.020),seed=33,mid=.04,white=lambda p,u,v:p[1]>.004 and (v>=.3 or p[0]>-.02)),ivar=hair_ivar)
CH=('guadalupe','pilat','kovac','daniel','cucalouca','ivar')
def hair_mario():
    L=[(*mc(lambda P:np.maximum(ell(P,(-.018,0,1.722),(.111,.092,.112)),np.minimum(1.0,(P[...,0]*.9-(P[...,2]-1.70)*.75-.03))),(-.15,-.13,1.58),(.13,.13,1.88),.006),9)]
    curls(L,10,620,1.6,(-.016,0,1.722),(.106,.088,.106),lambda p:p[2]>1.62 and p[0]*.9-(p[2]-1.70)*.75<.03,(.022,.036),(.007,.010),.2);return cat(L)
def hair_diego():
    L=[(*mc(lambda P:np.maximum(ell(P,(-.012,0,1.728),(.114,.092,.112)),1.752-P[...,2]+np.clip(-P[...,0],0,1)*.12),(-.15,-.12,1.64),(.13,.12,1.88),.006),9)]
    i=curls(L,10,640,1.30,(-.005,0,1.742),(.110,.092,.102),lambda p:p[2]>1.742+(-.03 if p[0]>.07 else 0)-max(0,-p[0])*.1,(.050,.095),(.009,.0135),.25)
    for u in np.linspace(-.85,.85,17):
        p,_=scalp(u,.66,1.10);j=rng.normal(0,.5);L.append(lock(p,[(1,u*.5+j,.25),(.4,-j*1.2,-1),(.3,j*1.3,-.7),(-.4,-j,-.6)],rng.uniform(.07,.10),.0105,i,.75));i+=1
    return cat(L)
def hair_diego_old():
    L=[(*mc(lambda P:np.maximum(ell(P,(-.012,0,1.728),(.114,.092,.112)),1.752-P[...,2]+np.clip(-P[...,0],0,1)*.12),(-.15,-.12,1.64),(.13,.12,1.88),.006),9)];i=10
    base=mc(lambda P:np.linalg.norm(P,axis=-1)-1.,(-1.2,)*3,(1.2,)*3,.34)
    n=620;g=(1+5**.5)/2
    for k in range(n):
        z=1-(k+.5)/n*1.35;r=np.sqrt(max(0,1-z*z));a=k*2*np.pi/g;d=np.array([r*np.cos(a),r*np.sin(a),z])
        p=np.array([-.005,0,1.742])+d*np.array([.124,.106,.114])*rng.uniform(.94,1.07)
        if p[2]<1.742+(-.03 if p[0]>.07 else 0)-max(0,-p[0])*.1:continue
        s=rng.uniform(.011,.019);R=np.linalg.qr(rng.normal(size=(3,3)))[0]*np.array([1,.8,1.25]);L.append(((base[0]@R.T)*s+p,base[1],base[2]@R.T/np.linalg.norm(base[2]@R.T,axis=1,keepdims=True),i));i+=1
    for u in np.linspace(-.8,.8,11):   # cachos na testa
        p,_=scalp(u,.62,1.12);L.append(lock(p,[(1,u,.3),(.6,u,-1),(-.5,u*.2+rng.normal(0,.5),-.7),(.4,0,.3)],.085,.013,i,.8));i+=1
    return cat(L)
# ----------------- texturas
def curls(L,i,n,zspan,cen,rad,keep,ln,w,grav=.35):
    g=(1+5**.5)/2
    for k in range(n):
        z=1-(k+.5)/n*zspan;r=np.sqrt(max(0,1-z*z));a=k*2*np.pi/g;d=np.array([r*np.cos(a),r*np.sin(a),z]);p=np.array(cen)+d*np.array(rad)
        if not keep(p):continue
        s=np.cross(d,(.3,.2,.9));s/=np.linalg.norm(s);t=np.cross(d,s);a0=rng.random()*6.28;h=rng.choice([-1,1]);st=rng.uniform(1.0,1.7);m=5
        D=[d*(1.0-.22*j)+(s*np.cos(a0+h*j*st)+t*np.sin(a0+h*j*st))*1.05+np.array([0,0,-grav*j/3]) for j in range(m)]
        L.append(lock(p-d*.012,D,rng.uniform(*ln),rng.uniform(*w),i,.7));i+=1
    return i
def hair_mancha():
    L=[(*mc(lambda P:np.maximum(ell(P,(-.018,0,1.722),(.120,.102,.120)),np.minimum(1.0,(P[...,0]*.9-(P[...,2]-1.70)*.75-.02))),(-.15,-.13,1.58),(.13,.13,1.88),.006),9)]
    i=curls(L,10,760,1.72,(-.014,0,1.728),(.114,.098,.112),lambda p:p[2]>1.59 and not(p[0]>.03 and p[2]<1.745-(.07 if abs(p[1])>.07 else 0)),(.060,.115),(.0085,.0135),.5)
    for k,u in enumerate(np.linspace(-1.05,1.05,24)):
        p,_=scalp(u,.62,1.10);j=rng.normal(0,.5);L.append(lock(p,[(1,u*.5+j,.15),(.35,-j*1.2,-1),(.30,j*1.3,-.8),(-.2,-j*1.5,-.9),(.3,j,-.4)],rng.uniform(.095,.135),.0095,i,.75));i+=1
    return cat(L)
def hair_mancha_old():
    L=[(*mc(lambda P:np.maximum(ell(P,(-.018,0,1.722),(.118,.100,.118)),np.minimum(1.0,(P[...,0]*.9-(P[...,2]-1.70)*.75-.02))),(-.15,-.13,1.58),(.13,.13,1.88),.006),9)];i=10
    base=mc(lambda P:np.linalg.norm(P,axis=-1)-1.,(-1.2,)*3,(1.2,)*3,.34);n=900;g=(1+5**.5)/2
    for k in range(n):
        z=1-(k+.5)/n*1.75;r=np.sqrt(max(0,1-z*z));a=k*2*np.pi/g;d=np.array([r*np.cos(a),r*np.sin(a),z])
        p=np.array([-.012,0,1.735])+d*np.array([.128,.116,.118])*rng.uniform(.92,1.10)
        if p[0]>.02 and p[2]<1.735-(.05 if abs(p[1])>.075 else 0)+(p[0]-.02)*.12:continue
        if p[2]<1.60:continue
        s=rng.uniform(.011,.020);R=np.linalg.qr(rng.normal(size=(3,3)))[0]*np.array([1,.75,1.35]);L.append(((base[0]@R.T)*s+p,base[1],base[2]@R.T/np.linalg.norm(base[2]@R.T,axis=1,keepdims=True),i));i+=1
    for k,u in enumerate(np.linspace(-1.0,1.0,19)):
        p,_=scalp(u,.60,1.14);j=rng.normal(0,.6);L.append(lock(p,[(1,u*.6+j,.1),(.3,-j,-1),(.25,j,-.9),(-.5,-j*1.5,-.6)],rng.uniform(.075,.115),.011,i,.8));i+=1
    for k in range(70):
        a=rng.uniform(.9,2*np.pi-.9);v=rng.uniform(-.35,1.3);p,d=scalp(a,v,1.18);t=rng.normal(size=3);L.append(lock(p,[d+t*.4,d*.6-t*.6+[0,0,-.3],-d*.3+t*.6+[0,0,-.7]],rng.uniform(.035,.06),.008,i,.8));i+=1
    return cat(L)
def facetex(kind,who):
    S=4;W,H=1000,1200;im=np.zeros((H,W,4),np.uint8)
    px=lambda y,z:(int(W/2+y*5000),int((1.80-z)*5000))
    def poly(p,c):cv2.fillPoly(im,[np.array([px(*q) for q in p],np.int32)],(*c,255),cv2.LINE_AA)
    def line(p,c,w):
        P=np.array(p,float);cv2.polylines(im,[np.array([px(*q) for q in P],np.int32)],False,(*c,255),w,cv2.LINE_AA)
    ink=(18,10,16);yell=kind=='yell'
    irs={'diego':((70,30,120),(70,30,120)),'akari':((70,220,60),(255,150,50)),'out':((60,60,60),)*2,'joaquim':((130,190,120),)*2,'mario':((190,178,170),)*2,'mancha':((205,200,205),)*2,'guadalupe':((40,40,205),)*2,'pilat':((35,35,235),)*2,'kovac':((235,150,50),)*2,'daniel':((235,170,70),(60,190,235)),'cucalouca':((195,200,205),)*2,'ivar':((215,130,70),)*2}[who]   # BGR: [direita(-y), esquerda(+y)]
    if kind=='calm':
        bc=ink if who!='diego' else (40,10,60)
        for s in(-1,1):
            f=lambda a,b:(s*a,1.670+b)
            P=[f(.016,.000),f(.024,-.0055),f(.036,-.0085),f(.048,-.0075),f(.060,-.001)];line(P,ink,17);line([f(.057,-.004),f(.067,-.006)],ink,9);line([f(.050,-.007),f(.058,-.012)],ink,8)
            poly([f(.014,.022),f(.034,.0295),f(.060,.0245),f(.066,.019),f(.036,.0245),f(.015,.0165)],bc)
            if who=='mancha' and s<0:
                for P,wd in(([f(.036,-.014),f(.033,-.030),f(.040,-.052),f(.036,-.070)],9),([f(.046,-.012),f(.050,-.026),f(.047,-.040)],6)):line(P,(30,20,120),wd)
        line([(.004,1.640),(-.003,1.636),(-.007,1.639)],ink,5)
        poly([(-.025,1.615),(-.012,1.611),(0,1.610),(.012,1.611),(.025,1.615),(.015,1.601),(0,1.5965),(-.015,1.601)],ink);poly([(-.020,1.612),(0,1.608),(.020,1.612),(.013,1.604),(0,1.602),(-.013,1.604)],(245,245,245));line([(-.029,1.618),(-.024,1.614)],ink,6);line([(.029,1.618),(.024,1.614)],ink,6);return im
    if who=='cucalouca':
        r=np.random.default_rng(3)
        for _ in range(170):
            y=r.uniform(-.078,.078);z=r.uniform(1.567,1.640);lo=1.592
            if z<lo and not(abs(y)<.024 and z>1.590):line([(y,z),(y+r.normal(0,.0012),z-.0045)],(22,20,34),4)
        for y0 in np.linspace(-.03,.03,26):line([(y0,1.6165+r.normal(0,.001)),(y0*1.05,1.613)],(22,20,34),4)
    if who=='ivar':
        for y0 in np.linspace(-.034,.034,46):line([(y0*.8,1.6225-abs(y0)*.05),(y0*1.0,1.6170-abs(y0)*.12)],ink,6)
    if who=='pilat':
        P=[(-.052,1.652),(-.040,1.646),(-.046,1.628),(-.058,1.634)];poly(P,(225,232,238));line(P+P[:1],ink,5)
    for s,ic in((-1,irs[0]),(1,irs[1])):
        zc=1.672;f=lambda a,b:(s*a,zc+b);h=(.0125 if yell else .0095)*{'guadalupe':.80,'ivar':.78,'daniel':.86,'cucalouca':.9}.get(who,1.)
        poly([f(.017,-.004),f(.026,h*.55),f(.040,h),f(.055,h*.95),f(.063,h*.4),f(.056,-h*.75),f(.040,-h),f(.026,-h*.8)],(240,236,238))
        c=px(*f(.040,-.0005));cv2.ellipse(im,c,(40,52),0,0,360,(*ic,255),-1,cv2.LINE_AA);cv2.ellipse(im,c,(40,52),0,0,360,(*ink,255),6,cv2.LINE_AA);cv2.circle(im,c,15,(*ink,255) if who!='akari' else (255,255,255,255),-1,cv2.LINE_AA);cv2.circle(im,(c[0]-14,c[1]-20),9,(255,255,255,255),-1,cv2.LINE_AA)
        poly([f(.013,-.006),f(.024,h*.75),f(.040,h*1.25),f(.057,h*1.3),f(.070,h*1.2),f(.063,h*.45),f(.055,h*.85),f(.040,h*.65),f(.026,h*.25)],ink)
        line([f(.028,-h*.95),f(.042,-h*1.2),f(.057,-h*.8)],ink,6)
        poly([f(.010,.010),f(.030,.0175),f(.062,.034),f(.068,.031),f(.034,.0225),f(.011,.0185)],{'diego':(40,10,60),'guadalupe':(40,75,95)}.get(who,ink))
        if who in('cucalouca','ivar'):poly([f(.009,.011),f(.030,.0175),f(.064,.034),f(.070,.029),f(.034,.0255),f(.010,.0215)],ink)
        line([f(.006,.013),f(.004,.003)],ink,5)
        if who=='mancha' and s<0:
            for P,wd in(([f(.036,-.012),f(.033,-.030),f(.040,-.052),f(.036,-.070)],9),([f(.046,-.010),f(.050,-.026),f(.047,-.040)],6),([f(.041,-.030),f(.055,-.038)],4)):line(P,(30,20,120),wd)
        if who=='akari':
            line([f(.047,-.013),f(.050,-.030),f(.044,-.052)],(40,20,60),6)
            for k in(.022,.033,.043):line([f(.041,-k),f(.056,-k+.004)],(40,20,60),4)
    line([(.004,1.640),(-.003,1.636),(-.007,1.639)],ink,5)
    if yell:
        poly([(-.026,1.622),(0,1.627),(.026,1.622),(.029,1.606),(.018,1.588),(0,1.583),(-.018,1.588),(-.029,1.606)],ink)
        poly([(-.022,1.620),(0,1.624),(.022,1.620),(.020,1.614),(0,1.616),(-.020,1.614)],(245,245,245));poly([(-.014,1.594),(0,1.602),(.014,1.594),(.010,1.588),(0,1.586),(-.010,1.588)],(90,70,190))
    else:line([(-.021,1.608),(-.008,1.6115),(.006,1.611),(.020,1.6085)],ink,8);line([(-.008,1.598),(.008,1.598)],ink,4)
    return im
def numtex(s):
    from PIL import Image,ImageDraw,ImageFont
    o=[]
    for name,sz in(('',330),):pass
    im=Image.new('L',(512,512));d=ImageDraw.Draw(im);d.text((256,256),s,255,font=ImageFont.truetype('dl/anton.ttf',400),anchor='mm');return np.array(im)
SEG={'pel':((0,0,.95),(0,0,1.02)),'che':((0,0,1.12),(0,0,1.42)),'head':((0,0,1.56),(0,0,1.75))}
for s,n in((1,'L'),(-1,'R')):
    SEG.update({'ua'+n:((0,s*.19,1.42),(0,s*.47,1.42)),'fa'+n:((0,s*.47,1.42),(0,s*.73,1.42)),'ha'+n:((0,s*.73,1.42),(0,s*.85,1.42)),'th'+n:((0,s*.095,.95),(0,s*.095,.50)),'sh'+n:((0,s*.095,.50),(0,s*.095,.09)),'fo'+n:((0,s*.095,.07),(.15,s*.095,.03))})
BN=list(SEG)
def weights(V,bones,p=5):
    W=np.zeros((len(V),len(BN)),np.float32)
    for b in bones:a,c=map(np.array,SEG[b]);d=c-a;t=np.clip(((V-a)@d)/(d@d),0,1);W[:,BN.index(b)]=1/(np.linalg.norm(V-(a+t[:,None]*d),axis=1)+.012)**p
    return W/W.sum(1,keepdims=True)
def build(who):
    parts=[]
    def add(m,mat,bones,ids=None,p=5):V,F,N=m[:3];parts.append((V,F,N,np.full(len(F),mat),np.zeros(len(F),int) if ids is None else ids,weights(V,bones,p)))
    for s,n in((1,'L'),(-1,'R')):
        y=sorted((s*.10,s*.90));add(mc(arm(s),(-.09,y[0],1.33),(.09,y[1],1.50),.0065),1,['che','ua'+n,'fa'+n,'ha'+n],p=7)
        y=sorted((s*-.01,s*.20));add(mc(leg(s),(-.11,y[0],.07),(.11,y[1],1.0),.008),2,['pel','th'+n,'sh'+n],p=7)
        add(mc(boot(s),(-.1,y[0],-.02),(.23,y[1],.18),.0055),4,['sh'+n,'fo'+n],p=6)
    add(mc(shirt,(-.18,-.42,.81),(.18,.42,1.54),.009),3,['pel','che','uaL','uaR'],p=4)
    add(mc(shorts,(-.18,-.28,.56),(.18,.28,1.02),.009),5,['pel','thL','thR'],p=6)
    add(mc(headf,(-.15,-.12,1.44),(.14,.12,1.84),.0055),6,['che','head'],p=5)
    h=None if who=='cucalouca' else HAIR[who]() if who in HAIR else {'diego':hair_diego,'mancha':hair_mancha}.get(who,hair_akari)()
    if who=='out':
        h=mc(lambda P:np.maximum(ell(P,(-.018,0,1.725),(.114,.095,.114)),np.minimum(1.,(P[...,0]*.9-(P[...,2]-1.70)*.8-.015))),(-.15,-.12,1.58),(.12,.12,1.86),.006);h=(*h,None)
    if h is not None:V,F,N=h[:3];W=np.zeros((len(V),len(BN)),np.float32);W[:,BN.index('head')]=1;parts.append((V,F,N,np.full(len(F),7),np.full(len(F),9) if h[3] is None else h[3],W))
    if who=='daniel':
        for s in(1,-1):V,F,N=hoop(s);W=np.zeros((len(V),len(BN)),np.float32);W[:,BN.index('head')]=1;parts.append((V,F,N,np.full(len(F),8),np.full(len(F),390),W))
    bulk={'cucalouca':.021,'ivar':.012,'mario':.013,'joaquim':.010,'kovac':.003}.get(who,0)
    nk={'cucalouca':1.24,'mario':1.13,'joaquim':1.10,'ivar':1.12}.get(who,1.)
    if nk>1:parts=[(v*np.array([1,1,1.])+(v-np.array([-.018,0,0]))*np.array([1,1,0])*((nk-1)*np.clip((1.585-v[:,2:3])/.05,0,1)) if m[0]==6 else v,f,n,m,i,w) for v,f,n,m,i,w in parts]
    if bulk:parts=[(v+n*(bulk if m[0] in(1,3) else bulk*.6 if m[0] in(2,5) else 0),f,n,m,i,w) for v,f,n,m,i,w in parts]
    V,F,N,M,I,W=[],[],[],[],[],[];o=0
    for v,f,n,m,i,w in parts:V.append(v);F.append(f+o);N.append(n);M.append(m);I.append(i);W.append(w);o+=len(v)
    V,F,N,M,I,W=map(np.concatenate,(V,F,N,M,I,W));rest=V.copy()
    # cabeca maior (proporcao anime)
    k=W[:,BN.index('head')][:,None]*.17;V=V+(V-np.array([-.01,0,1.54]))*k
    if who in('akari','pilat','daniel'):
        wh=np.isin(I,WHITE)&(M==7);M=np.where(wh,8,M)
    np.savez(f'm_{who}.npz',V=V.astype(np.float32),F=F.astype(np.int32),N=N.astype(np.float32),M=M.astype(np.int32),I=I.astype(np.int32),W=W,R=rest.astype(np.float32),
        face0=facetex('set',who),face1=facetex('yell',who),face2=facetex('calm',who));print(who,len(V),len(F))
if __name__=='__main__':
    import sys
    for w in sys.argv[1:]:build(w)
