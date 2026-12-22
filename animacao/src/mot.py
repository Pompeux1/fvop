from rend import *
def cyc(K,u):
    u=u%1;T=[k[0] for k in K];V=np.array([k[1:] for k in K],float);n=len(K);T2=[T[-1]-1]+T+[1+T[0],1+T[1]];V2=np.vstack([V[-1:],V,V[:2]])
    i=max(j for j in range(n+3) if T2[j]<=u+1e-9);i=min(i,n+1);h=T2[i+1]-T2[i];x=(u-T2[i])/h;g=lambda j:V2[max(min(j,n+2),0)];tt=lambda j:T2[max(min(j,n+2),0)]
    m0=(g(i+1)-g(i-1))/(tt(i+1)-tt(i-1)+1e-9);m1=(g(i+2)-g(i))/(tt(i+2)-tt(i)+1e-9)
    return (2*x**3-3*x*x+1)*g(i)+(x**3-2*x*x+x)*h*m0+(3*x*x-2*x**3)*g(i+1)+(x**3-x*x)*h*m1
FK=[(0,.38,-.83,-12),(.15,.06,-.85,0),(.35,-.42,-.79,35),(.45,-.62,-.58,60),(.6,-.42,-.36,50),(.75,.12,-.42,20),(.88,.47,-.60,-5)]
def run(ph,pos,yaw=0,lean=14,amp=1.,**k):
    u=ph%1;R=rot('y',lean).T;o=pose(yaw=yaw,pitch=lean)
    for s,n,d in((1,'L',0),(-1,'R',.5)):
        a=cyc(FK,u+d);o['f'+n]=R@np.array([a[0]*amp,-.03*s,a[1]]);o['t'+n]=np.array(a[2]*1.)
        c=math.cos(2*math.pi*(u+d));h=np.array([-.02-.32*c,s*(.03+.10*c)-(.0),-.17-.08*c-.03]);o['h'+n]=h;o['e'+n]=np.array([-.8,s*.45,-.3])
    o['pos']=np.array([pos[0],pos[1],.925+.045*math.cos(4*math.pi*(u-.42))]);o['twist']=np.array(-16.*math.cos(2*math.pi*u)*-1*-1);o['spin']=np.array(7.*math.cos(2*math.pi*u));o['hb']=np.array(-lean*.8);o['ht']=-o['twist']*.7
    o.update({a:np.array(b,float) for a,b in k.items()});return o
# ======= jogada (tempo real tau; 0 = cruzamento)
B0=np.array([-12.5,-27.,.13]);CR=dict(yaw=42)
def mir(q):
    o={k:v.copy() for k,v in q.items()}
    for a in 'fhke':
        for s,n in(('L','R'),('R','L')):o[a+s]=q[a+n]*np.array([1,-1,1])
    o['tL'],o['tR']=q['tR'],q['tL']
    for k in('yaw','roll','spin','side','twist','ht'):o[k]=-q[k]
    return o
YC=108
def diego(t):
    # conducao pela ponta (plano 1); depois corta para dentro e cruza de perna ESQUERDA
    if t<-.63:return diegoR(t)
    q=diegoR(t);r=lambda a:np.array([[math.cos(math.radians(a)),-math.sin(math.radians(a))],[math.sin(math.radians(a)),math.cos(math.radians(a))]])
    P0=B0[:2]-r(42)@np.array([.46,-.12]);P1=B0[:2]-r(YC)@np.array([.46,.12]);d=r(42).T@(q['pos'][:2]-P0);o=mir(q);o['pos'][:2]=P1+r(YC)@np.array([d[0],-d[1]]);o['yaw']=YC-(q['yaw']-42);return o
def diegoR(t):
    y=lambda f,l:np.array([math.cos(math.radians(42))*f-math.sin(math.radians(42))*l,math.sin(math.radians(42))*f+math.cos(math.radians(42))*l])
    P0=B0[:2]-y(.46,-.12)
    def P(dx,dy,z):return (P0[0]+dx,P0[1]+dy,z)
    r0=run(.93,(P0[0]-3.4,P0[1]-.35),4)
    K=[(-.52,r0),
     (-.30,pose(pos=P(-1.45,-.35,.93),yaw=18,pitch=6,fL=(.45,0,-.62),fR=(-.42,0,-.70),tR=45,tL=-10,hL=(.15,.35,-.15),hR=(-.35,-.18,-.15),twist=-14,hb=12)),
     (-.12,pose(pos=P(-.38,-.12,.85),yaw=26,pitch=-8,roll=12,spin=-16,fL=(.42,.03,-.66),fR=(-.52,-.06,-.40),tR=50,tL=0,hL=(.12,.48,.06),hR=(-.32,-.32,-.12),twist=30,bend=-6,hb=22,kR=(.9,-.35,-.2))),
     (0,pose(pos=P(0,0,.84),yaw=42,pitch=-6,roll=14,spin=0,fL=(.10,.05,-.75),fR=(.36,.0,-.66),tR=42,hL=(-.10,.50,.02),hR=(.10,-.42,-.12),twist=8,bend=10,hb=18)),
     (.13,pose(pos=P(.16,.14,.90),yaw=54,pitch=-10,roll=10,spin=16,fL=(-.10,.04,-.80),fR=(.70,.20,-.32),tR=48,tL=20,hL=(-.30,.42,-.10),hR=(.30,-.25,.0),twist=-20,bend=18,hb=2)),
     (.30,pose(pos=P(.36,.32,.97),yaw=62,pitch=-10,roll=6,spin=22,fL=(-.22,.02,-.80),fR=(.72,.30,-.02),tR=42,tL=45,hL=(-.36,.36,-.12),hR=(.36,-.10,.05),twist=-30,bend=20,hb=-4)),
     (.62,pose(pos=P(.75,.65,.92),yaw=58,pitch=4,fL=(-.32,0,-.74),fR=(.28,0,-.78),tL=35,hL=(-.15,.25,-.35),hR=(.2,-.2,-.3),hb=-6)),
     (1.1,pose(pos=P(1.0,.9,.93),yaw=62,fL=(.05,.06,-.83),fR=(.0,-.06,-.83),hL=(.1,.2,-.4),hR=(.1,-.2,-.4)))]
    if t<-.52:
        x=(P0[0]-3.4)+(t+.52)*8.2;return run(.93+(x-(P0[0]-3.4))/2.4,(x,P0[1]-.35),4)
    return keyed(K,t)
TC=1.7;TV=TC+.66;V=np.array([-5.75,.30,.88])
def _ch(p):
    T,J=solve(p);return J['che']+J['Rc']@np.array([.135+BR*.8,0,-.01])
CP=pose(pos=(-8.95,.55,1.10),yaw=-52,pitch=-14,bend=-20,fL=(-.12,.02,-.72),fR=(.22,0,-.70),tL=45,tR=35,hL=(-.20,.46,.14),hR=(-.20,-.46,.12),hb=26,eL=(-.4,.3,-.9),eR=(-.4,-.3,-.9))
BC=_ch(CP)
VP=dict(yaw=-22,roll=66,pitch=8,spin=22,twist=-34,bend=14,fR=(.80,.04,-.10),tR=46,fL=(-.26,.02,-.56),tL=50,hL=(.05,.46,.20),hR=(-.42,-.30,-.05),hb=8,ht=0,kR=(.4,-1,.2))
_,_J=solve(pose(pos=(0,0,0),**VP));VO=(_J['fR']*.55+_J['toeR']*.45);VPOS=V-VO-np.array([BR*.75,0,0])
def akari(t):
    s=t-TC;r=lambda x,y:np.array([x,y])
    if s<-.42:
        d=(s+.42)*7.6;yw=-14;p=np.array([-10.85,1.05])+d*np.array([math.cos(math.radians(yw)),math.sin(math.radians(yw))]);return run(.02+d/2.4,p,yw)
    q=run(.02,(-10.85,1.05),-14);D=VPOS
    K=[(-.42,q),
     (-.20,pose(pos=(-9.75,.75,.94),yaw=-34,pitch=2,fL=(-.36,0,-.76),fR=(.34,0,-.42),tL=50,tR=20,hL=(.2,.34,.0),hR=(-.1,-.40,-.02),hb=-16,bend=-4)),
     (0,CP),
     (.10,pose(**{**CP,'pos':np.array([-8.72,.52,1.12]),'yaw':-40,'pitch':0,'bend':10,'twist':26,'hL':(-.32,.40,.05),'hR':(-.10,-.48,.05),'hb':8})),
     (.26,pose(pos=(-8.30,.50,.90),yaw=-20,pitch=12,fL=(.20,.04,-.76),fR=(-.30,-.04,-.62),tR=45,hL=(-.15,.42,-.15),hR=(.15,-.34,-.15),twist=10,bend=8,hb=-6)),
     (.42,pose(pos=(D[0]-1.18,D[1]+.12,.86),yaw=-40,pitch=6,roll=26,spin=-18,fL=(-.22,.02,-.72),fR=(-.52,-.16,-.42),tL=40,tR=45,hL=(.28,.42,.10),hR=(-.34,-.38,.08),twist=26,bend=2,hb=-10,kR=(.8,-.6,0))),
     (.55,pose(pos=D+np.array([-.52,.05,.02]),yaw=-34,pitch=14,roll=54,spin=-14,fL=(-.10,.02,-.70),fR=(-.42,-.30,-.30),tL=50,tR=48,hL=(.24,.46,.20),hR=(-.30,-.46,.05),twist=20,bend=4,hb=-4,kR=(.8,-1,.1))),
     (.66,pose(pos=D,**VP)),
     (.78,pose(pos=D+np.array([.22,.02,-.02]),yaw=2,roll=74,pitch=10,spin=48,twist=-46,bend=22,fR=(.66,.40,-.12),tR=44,fL=(-.40,.0,-.44),tL=50,hL=(.0,.44,.24),hR=(-.42,-.22,.05),hb=4,kR=(.4,-1,.2))),
     (1.05,pose(pos=(D[0]+.62,D[1]+.12,.42),yaw=10,roll=80,pitch=16,spin=40,twist=-20,bend=14,fR=(.50,.10,-.55),tR=35,fL=(-.10,0,-.70),tL=45,hL=(.32,.34,.10),hR=(.25,-.25,-.1),hb=-6)),
     (1.35,pose(pos=(D[0]+1.15,D[1]+.2,.17),yaw=12,roll=84,pitch=10,spin=10,fR=(.25,0,-.72),fL=(.05,0,-.80),tR=40,tL=45,hL=(.30,.30,.10),hR=(.3,-.15,-.15),hb=-14,ht=-10)),
     (1.8,pose(pos=(D[0]+1.35,D[1]+.25,.16),yaw=12,roll=82,pitch=8,fR=(.25,0,-.72),fL=(.05,0,-.80),tR=40,tL=45,hL=(.30,.30,.10),hR=(.3,-.15,-.15),hb=-20,ht=-10))]
    return keyed(K,s)
GP=np.array([.0,2.85,2.02]);TG=.30
def ball(t):
    if t<0:
        if t<-.63:
            f=(t+.45)%.75/.75;d=diego(t)['pos'];x=d[0]+.75+.9*math.sin(math.pi*f);return np.array([x,B0[1]-.28,.13]),x*1.2
        k=.95*(-t/.45);return np.array([B0[0]-k*.10,B0[1]-k,.13]),-k*1.2
    if t<TC:
        u=t/TC;p=B0+(BC-B0)*u;p[2]+=4.9*TC*TC*u*(1-u)*.62;p[0]-=3.2*u*(1-u);return p,t*2.5
    if t<TV:
        s=t-TC;h=TV-TC;u=s/h;p=BC+(V-BC)*u;vz=(V[2]-BC[2]+2.6*h*h)/h;p[2]=BC[2]+vz*s-2.6*s*s;return p,t*1.2
    u=(t-TV)/TG
    if u<1:p=V+(GP-V)*u;p[1]+=.5*4*u*(1-u)*-.35;return p,t*5
    v=t-TV-TG;k=1-math.exp(-v*9);p=GP+np.array([1.55*k,.25*k,-.1*k]);p[2]=max(.13,p[2]-max(v-.35,0)**2*4.9);return p,3
def keeper(t):
    s=t-TV;b=pose(pos=(-.7,.25,.78),yaw=180,pitch=22,fL=(.12,.18,-.62),fR=(.12,-.18,-.62),hL=(.25,.28,-.20),hR=(.25,-.28,-.20),hb=-14)
    K=[(-.1,b),(.06,pose(pos=(-.7,.5,.74),yaw=186,pitch=18,roll=-20,fL=(.05,.32,-.60),fR=(.14,-.10,-.56),hL=(.3,.2,.1),hR=(.3,-.3,.1),hb=-10)),
     (.32,pose(pos=(-.55,1.45,1.18),yaw=186,pitch=0,roll=-62,fL=(-.05,.12,-.80),fR=(.25,-.05,-.55),tL=45,tR=30,hL=(.22,-.02,.46),hR=(.10,-.10,.52),eL=(-.3,.6,.2),eR=(-.3,-.6,.2),hb=-24)),
     (.62,pose(pos=(-.45,2.2,.75),yaw=186,roll=-88,fL=(-.12,.1,-.80),fR=(.2,0,-.6),tL=45,tR=30,hL=(.24,.0,.45),hR=(.15,-.1,.5),eL=(-.3,.6,.2),eR=(-.3,-.6,.2),hb=-24)),
     (.95,pose(pos=(-.4,2.5,.2),yaw=186,roll=-94,fL=(-.05,.1,-.8),fR=(.2,0,-.65),hL=(.3,.1,.3),hR=(.3,-.1,.3)))]
    return keyed(K,s)
def defender(i,t):
    if i==0:   # perseguindo Akari
        d=akari(t);s=min(t,TC-.2);p=(d['pos'][0] if t<TC-.2 else akari(TC-.2)['pos'][0]+(t-TC+.2)*3.2)-1.5;return run(.4+p/2.4,(p,1.9-.02*p),-8)
    if i==1:   # salta tentando cortar
        s=t-1.45;h=max(0,.5-7*(s*s))if abs(s)<.27 else 0
        return pose(pos=(-9.6,-3.4,.93+max(0,.55*(1-(s/.35)**2))),yaw=-95,bend=-8,fL=(-.2,0,-.70),fR=(-.05,0,-.62),tL=40,tR=40,hL=(.1,.35,.2),hR=(.1,-.35,.2),hb=-28)
    if i==2:   # marca no segundo pau
        x=-4.6+max(0,t-1.5)*.4;return pose(pos=(x,2.9,.88),yaw=200,pitch=10,fL=(.18,.08,-.76),fR=(-.15,-.08,-.76),hL=(.1,.42,-.2),hR=(.1,-.42,-.2),hb=-8)
    if i==3:   # atras de Diego
        d=diego(min(t,-.1))['pos'];return run(.2+d[0]/2.4,(d[0]-1.7,d[1]+.95),-4)
