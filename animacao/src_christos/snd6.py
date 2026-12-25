import re,json,numpy as np
src=open('../snd5.py').read()
i=json.loads(open('info.txt').read().split(' ',1)[1]);TT={int(k):v for k,v in i['TT'].items()};DD={int(k):v for k,v in i['d'].items()};NF=int(open('info.txt').read().split()[0])
a=src.index('import film4 as F');b=src.index('# torcida: some');H=src[:a].replace('N=round(2481/24*S)',f'N=round({NF}/24*S)')
exec(H);T=lambda k,u=0:TT[k]+u
exec(src[a:b].replace('import film4 as F','').replace("T=lambda k,u=0:F.T[k-1]+u",''))
SF=L;MU=np.zeros((N,2));PI2=2*np.pi
def bus(B):
    global L;L=B
hz=lambda n:440*2**((n-69)/12)
def env(d,a,rl):t=tt(d);return np.minimum(t/a,1)*np.minimum((d-t)/rl,1).clip(0)
def cordas(d,n,a=.35,rl=.5,br=1.):
    t=tt(d);f=hz(n);x=0
    for k,dt in enumerate((1,1.0045,.9958,1.009,.9915)):
        vb=1+.0035*np.sin(PI2*(5.1+.23*k)*t+k)*np.minimum(t/.8,1);x=x+((np.cumsum(f*dt*vb)/S+k*.37)%1-.5)
    return lp(x,min(9000,(900+f*2.4)*br))*env(d,a,rl)*.17
def metais(d,n,a=.05):
    t=tt(d);f=hz(n);x=sum(((np.cumsum(f*dt*np.ones_like(t))/S)%1-.5) for dt in(1,1.003,.997));e=env(d,a,.25)
    return np.tanh((lp(x,700+f*1.5)*.6+bp(x,900,3600)*.55*np.exp(-t*1.2))*1.6)*e*.30
def coro(d,n):
    t=tt(d);f=hz(n);x=sum(((np.cumsum(f*dt*(1+.005*np.sin(PI2*(4.6+k*.4)*t+k)))/S+k*.21)%1-.5) for k,dt in enumerate((1,1.006,.994,1.011)))
    return (bp(x,500,850)+.55*bp(x,950,1300)+.18*bp(x,2300,3000)+.4*lp(x,400))*env(d,.6,.8)*.42
def piano(n,d=3.2,v=1.):
    t=tt(d);f=hz(n);return sum(np.sin(PI2*f*h*np.sqrt(1+.0004*h*h)*t)*np.exp(-t*(1.0+.55*h)*(f/260)**.35)*g for h,g in((1,1),(2,.5),(3,.26),(4,.13),(5,.07),(6,.04)))*np.minimum(t/.004,1)*env(d,.001,.2)*.24*v
def lira(n,d=1.6,v=1.):   # corda beliscada (Karplus-Strong)
    f=hz(n);p=max(2,int(round(S/f)));m=int(d*S);buf=lp(r.uniform(-1,1,p),7000);o=np.empty(m);k=int(np.ceil(m/p));cur=buf
    for j in range(k):
        o[j*p:(j+1)*p]=cur[:min(p,m-j*p)] if j==k-1 else cur;cur=.996*(.5*cur+.5*np.roll(cur,1))
    t=tt(d);return bp(o,150,8000)*env(d,.001,.15)*.42*v+0*t
def timp(n=38,g=1.):t=tt(1.8);f=hz(n);return (np.sin(PI2*np.cumsum(f*(1+.25*np.exp(-t*28)))/S)+.4*np.sin(PI2*f*1.5*t)*np.exp(-t*2))*np.exp(-t*2.6)*np.minimum(t/.003,1)*.8*g+lp(noise(1.8),700)*np.exp(-t*30)*.8*g
def taiko(g=1.):t=tt(.9);return np.tanh((np.sin(PI2*np.cumsum(52+75*np.exp(-t*26))/S)*np.exp(-t*5.5)+bp(noise(.9),120,1400)*np.exp(-t*34)*1.1)*2.2)*.85*g
bus(MU)
DM,BB,FA,DO,GM,LA=[50,53,57],[46,50,53],[53,57,60],[48,52,55],[43,46,50],[45,49,52]
TEMA=[(0,62,1.5),(1.5,65,.5),(2,64,1),(3,62,1),(4,69,2.5),(6.5,67,.5),(7,65,1),(8,67,1.5),(9.5,65,.5),(10,64,1),(11,60,1),(12,62,4)]  # em tempos
def acordes(a0_,b0_,L_,g=.5,o=0,f=cordas,bx=True,**k):
    n=len(L_);d=(b0_-a0_)/n
    for i_,c in enumerate(L_):
        for j,q in enumerate(c):add(a0_+i_*d,f(d+.45,q+o,**k),g,(-.35,.0,.35)[j%3])
        if bx:add(a0_+i_*d,cordas(d+.4,c[0]-12+o),g*1.1)
def tema(a,bt,f,g=.6,o=0,lim=99,leg=.35,pan=0):
    for q,n,d in TEMA:
        if q*bt<lim:add(a+q*bt,f(min(d*bt+leg,lim-q*bt+.4),n+o),g,pan)
def arp(a,b,L_,dt,f,g=.5,o=12,pt=(0,1,2,1)):
    n=len(L_);d=(b-a)/n;q=0;t_=a
    while t_<b-.02:
        c=L_[min(n-1,int((t_-a)/d))];add(t_,f(c[pt[q%len(pt)]%3]+o+12*(pt[q%len(pt)]//3)),g*(1.15 if q%len(pt)==0 else .85),.25*(-1)**q);t_+=dt;q+=1
def bat(a,b,bt,p,g=.5,f=taiko):
    q=0;t_=a
    while t_<b-.02:
        c=p[q%len(p)]
        if c!='.':add(t_,f({'x':.75,'X':1.15,'o':.45}[c]),g,.12*(-1)**q)
        t_+=bt;q+=1
# 1-2 labirinto
add(0,cordas(15.9,26,2.5,1.2),1.1);add(0,cordas(15.9,33,3,1.2),.7);acordes(3.2,15.8,[DM,BB,GM,LA],.26,0,coro,False)
for t_,n in((1.4,74),(1.9,77),(2.5,76),(4.6,74),(5.2,69),(8.2,74),(8.7,77),(9.3,76),(11.4,81),(12.2,79),(13.0,77)):add(t_,lira(n,2.4),.5,.2)
add(T(1,4.2),timp(38),.8);add(T(2,4.9),timp(38),.7);add(T(3,-1.3),swell(1.3),.45)
# 3-4 final perdida
bat(T(3),T(4),.5,'X..x',.35);arp(T(3),T(4),[DM,DM,BB],.25,lambda n:cordas(.22,n,.02,.08,1.6),.55,0,(0,0,2,0));acordes(T(3,3.6),T(4,2.1),[GM],.30)
# 5 titulo
t0=T(5,1.23);add(T(5,.0),swell(1.2),.7);add(t0,timp(38,1.2),1.3);add(t0,taiko(1.2),1.1)
for n in(38,50,57,62,65,69):add(t0,metais(3.1,n),.62);add(t0,coro(3.4,n+12 if n<60 else n),.35)
for q,n in((0,74),(.9,77),(1.35,76),(1.8,74),(2.25,81)):add(t0+q,metais(.8,n-12),.8)
# 6-10 creta
a,b=T(6),T(7);arp(a+.2,b,[FA,DO,DM,BB],.29,lambda n:lira(n,1.5),.50,12,(0,2,3,2,1,2));acordes(a,b,[FA,DO,DM,BB],.30)
arp(T(7),T(8),[BB,DO],.29,lambda n:lira(n,1.2),.34,12,(0,2,1,2))
add(T(8),cordas(6.4,38,.8,.6),.5)
for t_,n in((.1,65),(2.05,64),(3.95,62),(4.9,57)):add(T(8,t_),piano(n,3.6,1.2),.9);add(T(8,t_),piano(n-12,3.6),.5);add(T(8,t_),timp(33,.6),.5)
a=T(9);acordes(a,T(11),[BB,FA,DO,DM,BB,FA,DO,DM],.40);tema(a+.3,.72,piano,1.05,0,11.6);tema(a+6.2,.72,cordas,.55,12,5.6);add(T(10,3.6),coro(2.0,62),.4);add(T(10,3.6),coro(2.0,69),.35)
# 11-14 veroes
a,b=T(11),T(15);arp(a,b,[DM,FA,DO,DM,BB,FA,DO,DM],.171,lambda n:lira(n,.7),.46,12,(0,2,3,2,1,2,4,2));bat(a,b,.171,'X..x..x.',.36);bat(a,b,.342,'.o',.28);acordes(a,b,[DM,FA,DO,DM,BB,FA,DO,DM],.22,0,cordas,True,a=.08)
for t_ in(3.15,4.17,5.15):add(T(11,t_),timp(38),.9);add(T(11,t_),metais(.8,62),.45)
# 15 por do sol
a,b=T(15),T(16);acordes(a,b,[BB,FA,DO,DM],.46);tema(a+.1,.46,cordas,.60,12,5.6)
for i_,(c) in enumerate((BB,FA,DO,DM)):add(a+i_*1.5,lira(c[0]+12,2.4),.5);add(a+.25+i_*1.5,lira(c[2]+12,2.2),.4)
# 16-18 treino
a,b=T(16),T(17);arp(a,b,[DM,DM,BB,BB,GM,LA],.27,lambda n:piano(n,1.4),.52,12,(0,1,2,1));acordes(a+1,b,[DM,BB,GM,LA],.28);bat(T(16,5.85),b,.27,'X.x.',.40)
a=T(17);acordes(a,T(18),[FA,DO,DM],.40)
for t_,n in((.1,72),(.9,69),(1.6,67),(2.4,65),(3.2,62)):add(a+t_,piano(n,2.6),.75)
a=T(18);acordes(a,a+5.0,[DM,BB,GM,LA],.42);tema(a+.05,.42,cordas,.5,0,4.7);bat(a+3.2,a+4.9,.21,'x',.34);add(a+3.6,swell(1.3),.7)
t0=T(18,5.42);add(t0,timp(38,1.2),1.2)
for n in(38,50,57,62):add(t0,metais(1.0,n),.5)
# 19 idolos
a=T(19);add(a,cordas(10,38,.6,.4),.4);arp(a+1.3,a+9.7,[DM,DM,BB,BB,GM,LA],.2,lambda n:cordas(.17,n,.01,.06,2.),.50,12,(0,2,1,2));bat(a+1.3,a+9.7,.4,'X.x.',.34);tema(a+1.35,.40,metais,.40,0,8)
a=T(19,9.75);acordes(a,a+2.7,[BB,GM],.36);add(a+2.2,swell(1.6),.6);t0=a+3.98;add(t0,timp(38,1.2),1.2)
for n in(38,50,57,62,65):add(t0,metais(1.4,n),.5);add(t0,coro(1.7,n+12 if n<60 else n),.34)
# 20-24 ofi
a=T(20);acordes(a,T(21),[BB,FA,DO,DM],.42);tema(a+.1,.5,cordas,.62,12,7.3);tema(a+.1,.5,piano,.6,0,7.3);bat(a,a+3.3,.5,'X.x.',.28)
add(T(21),cordas(4.9,39,.6,.3),.55);add(T(21),cordas(4.9,38,.6,.3),.5);add(T(21,3.45),timp(33,1.3),1.2);add(T(21,3.45),metais(1.4,33),.6);add(T(21,3.45),metais(1.4,39),.5)
acordes(T(22),T(23),[DM,LA],.36,0,coro,True);arp(T(23),T(24),[DM,BB,DO],.17,lambda n:cordas(.15,n,.01,.05,2.),.6,12,(0,2,1,2));bat(T(23),T(24),.17,'X..x..x.',.5);t0=T(23,1.1)
for n in(50,57,62,69):add(t0,metais(1.4,n),.45)
bat(T(25),T(25,2.6),.17,'X..x..x.',.46);arp(T(25),T(25,2.7),[DM,BB],.17,lambda n:cordas(.15,n,.01,.05,2.),.5,0,(0,0,2,0))
a=T(25,4.3)
for t_,n in((.2,62),(1.0,65),(1.7,64),(2.4,62),(3.4,57)):add(a+t_,piano(n,3.4),.95)
acordes(a,T(26),[DM,BB,GM],.32)
# 26-27
add(T(26),cordas(5.9,38,.5,.4),.5);add(T(26),cordas(5.9,44,1.5,.4),.24)
for t_ in(1.15,2.35,3.5):add(T(26,t_),timp(33,1.2),1.2);add(T(26,t_),metais(1.,33),.55);add(T(26,t_),metais(1.,45),.4)
a=T(27);acordes(a,T(28),[BB,FA,GM],.44);tema(a+.2,.42,cordas,.55,12,4)
# 28-30
def heart(t,g=1.):add(t,drum(44),g);add(t+.2,drum(38),g*.65)
for q in np.arange(.2,6.4,1.05):heart(T(28,q),.75)
add(T(28),cordas(6.8,38,1,.5),.45);add(T(28,4.2),cordas(2.5,68,.5,.5),.16);add(T(28,4.3),piano(74,2.4),.5);add(T(28,4.7),piano(80,2.4),.45)
acordes(T(29),T(30),[FA],.42,0,coro);a=T(30);X_=a+4.75+2.12
for q in np.arange(.1,4.6,.8):heart(a+q,.85+.06*q)
acordes(a,a+4.75,[DM,BB,GM],.36);arp(a+3.8,X_-.15,[DM,GM,LA],.17,lambda n:cordas(.15,n,.01,.05,2.2),.55,12,(0,0,2,0));bat(a+4.75,X_-.12,.17,'x',.42);add(X_-1.6,swell(1.55),1.1)
add(X_,timp(38,1.4),1.6);add(X_,taiko(1.4),1.4)
for n in(26,38,50,57,62,65,69,74):add(X_,metais(2.3,n),.52);add(X_,coro(2.4,n+12 if n<60 else n),.30)
# 32-36 virada
a,b=T(32),T(35);Q=.1667;C_=[DM,BB,FA,DO]*2+[DM,BB,GM,LA]
arp(a,b,C_,Q,lambda n:cordas(.15,n,.01,.05,2.2),.58,12,(0,2,1,2,3,2,1,2));bat(a,b,Q,'X..x..X.X..x.xx.',.58);acordes(a,b,C_,.34,0,cordas,True,a=.05);tema(a+.05,.5,metais,.62,0,8);tema(a+8.0,.5,metais,.62,0,b-a-8.2);tema(a+8.0,.5,coro,.34,12,b-a-8.2)
add(T(35),cordas(1.95,38,.2,.2),.6);add(T(35),swell(1.8),.5);add(T(35,.7),shing(1500,1.5),.5)
a,b=T(36),T(36,8.2);C_=[DM,BB,FA,DO,DM,BB,GM,LA];arp(a,b,C_,Q,lambda n:cordas(.15,n,.01,.05,2.4),.62,12,(0,2,1,2,3,2,1,2));bat(a,b,Q,'X.xX..X.X.xx.xXx',.66);acordes(a,b,C_,.36,0,metais,True);tema(a+.05,.5,metais,.66,0,8);tema(a+.05,.5,coro,.40,12,8);tema(a+.05,.5,cordas,.5,12,8)
t0=T(36,8.2);add(t0,timp(38,1.3),1.4)
for n in(38,45,50,57,62,66,69,74):add(t0,metais(2.9,n),.44);add(t0,coro(3.4,n+12 if n<60 else n),.30);add(t0,cordas(3.4,n+12 if n<57 else n),.34)
# 37 silencio
for t_,n in((.15,62),(1.0,65),(1.5,64),(2.0,62),(2.8,69)):add(T(37,t_),piano(n,3.6),1.05)
add(T(37),cordas(4.4,46,1.2,.8),.34);add(T(37),cordas(4.4,53,1.4,.8),.26);add(T(37,2),cordas(2.4,58,.8,.8),.22)
add(T(38),cordas(4.2,33,.5,.6),.8);add(T(38),coro(4.2,57),.25);add(T(38),coro(4.2,58),.18)
for t_,n in((.1,69),(.5,70),(.9,76),(3.0,68)):add(T(38,t_),piano(n,2.4),.6)
add(T(38,2.65),timp(33,1.),1.)
# 40-43
a,b=T(40,.2),T(42,2.35);acordes(a,b,[DM,BB,FA,DO,DM,BB,GM,LA],.46);acordes(a+2,b,[BB,FA,DO,DM,BB,LA],.26,12,coro,False);tema(a+.1,.74,piano,1.0,0,9);tema(a+5.9,.55,cordas,.6,12,b-a-6);bat(T(41,1),b-.4,.5,'x',.45);add(b-1.9,swell(2.2),.9)
X2=T(42,2.77);add(X2,timp(38,1.4),1.6);add(X2,taiko(1.4),1.3);C_=[DM,BB,FA];bat(X2,X2+2.8,Q,'X..x..X.X..x.xx.',.5);acordes(X2,X2+2.9,[DM,BB],.40,0,metais)
for q,n,d in((0,74,.7),(.7,77,.3),(1.0,76,.5),(1.5,74,.5),(2.0,81,.95)):add(X2+q,metais(d+.2,n-12),.7);add(X2+q,coro(d+.5,n),.40);add(X2+q,cordas(d+.4,n),.5)
t0=T(43,.55);add(t0,timp(38,1.3),1.5);add(t0,taiko(1.2),1.1)
for n in(38,50,57,62,65,69,74):add(t0,metais(2.2,n),.42);add(t0,coro(3.3,n+12 if n<60 else n),.32);add(t0,cordas(3.4,n,.05,1.8),.34)
for q,n in((1.3,81),(1.8,77),(2.3,74)):add(t0+q,lira(n,2.2),.6)
# ---------------- efeitos
bus(SF)
def tor(a,b,g0,g1):add(a,crowd(b-a,g0,g1)*np.minimum(tt(b-a)/.15,1)*np.minimum((b-a-tt(b-a))/.2,1).clip(0),1)
def vento(a,b,g=.05):w=b-a;x=tt(w);add(a,bp(noise(w),150,600)*g*(1+.5*np.sin(PI2*.3*x))*np.minimum(x/.8,1)*np.minimum((w-x)/.5,1).clip(0),1)
def mar(a,b,g=.05):w=b-a;x=tt(w);add(a,bp(noise(w),200,2600)*g*(.45+.55*np.sin(PI2*.16*x)**2)*np.minimum(x/.5,1)*np.minimum((w-x)/.4,1).clip(0),1)
def grilos(a,b,g=.03):w=b-a;x=tt(w);add(a,np.sin(PI2*4300*x)*(np.sin(PI2*21*x)>.2)*(np.sin(PI2*.9*x)>-.2)*g*np.minimum(x/.3,1)*np.minimum((w-x)/.3,1).clip(0),1,.4)
def hit(t,g=1.,big=False):add(t,boom(2.2 if big else 1.2,200,28,3.6),g);add(t,kick(),g)
def corrente(t,n=5,g=.4):
    for k in range(n):add(t+k*.07+r.random()*.05,metal(.5)*1.,g*(.5+.5*r.random()),r.random()-.5)
vento(0,T(3),.08);add(T(1,3.6),shing(500,2.4),.35);add(T(2,.2),zap(7.5,30),.16)
tor(T(3),T(6),.15,.19);add(T(3,.1),whistle(.4),.25);steps(T(3),5,.24,.25);add(T(4),whoosh(.35),.7);add(T(5),zap(4.4,60),.22);hit(T(5,1.23),.9,True)
mar(T(6),T(11),.07);steps(T(6,.6),9,.33,.35);steps(T(6),14,.26,.2)
for q in(.4,1.5,2.7,3.6,4.8):add(T(6,q),kick(),.22)
for q in(.15,2.1,4.0):add(T(8,q),boom(.9,150,40),.55)
add(T(9,.4),st(0),.4);add(T(10,3.55),shing(1300,1.6),.22);mar(T(11),T(16),.06);steps(T(11),44,.16,.35)
for q in(3.15,4.17,5.15):add(T(11,q),whoosh(.35),.8)
add(T(12,.25),whoosh(.6),.9,.3);steps(T(12),14,.17,.4);add(T(12,.1),zap(1.6,90),.22);add(T(13),whoosh(.3),.5);add(T(14),whoosh(.3),.5)
grilos(T(16),T(18,6.4),.035)
for q in np.arange(.4,5.7,.8):add(T(16,q),kick(),.45)
hit(T(16,5.85+.55),.65);hit(T(16,7.0+.65),.8);add(T(16,7.0+.72),boom(.8,240,60),.8);add(T(17,.1),bp(noise(.7),200,900)*np.sin(np.pi*tt(.7)/.7)*.3,.5)
hit(T(18,3.25+1.75),1.);add(T(18,3.25+1.75-.8),swell(.8),.7);add(T(18,5.42),boom(1.8,220,30,4),1.3);add(T(18,5.45),bp(noise(1.2),400,5000)*np.exp(-tt(1.2)*4)*(r.random(int(1.2*S))<.05)*3,.8)
w=9.8;add(T(19),bp(noise(w),3000,9000)*.018,1);tor(T(19,1.3),T(19,9.7),.07,.10);add(T(19,2.6),whoosh(.6),.7);hit(T(19,1.3+1.9),.8);steps(T(19,4.9),7,.3,.3);hit(T(19,4.8+3.2),.8);add(T(19,1.25),zap(.15,400),.4);add(T(19,9.7),zap(.12,400),.4)
tor(T(20),T(22),.13,.13);steps(T(20),9,.36,.5);add(T(20,4.2),shing(1900),.3)
corrente(T(22,.1),7,.40);corrente(T(22,1.6),5,.35);vento(T(22),T(23),.06)
tor(T(23),T(25,4.3),.16,.17);add(T(23,.7),whoosh(.4),1.);hit(T(23,1.1),1.);add(T(23,1.55),crowd(1.35,.42,.25),1.);add(T(24),whoosh(.3),.7);steps(T(25),6,.18,.6);hit(T(25,1.05),1.1);add(T(25,1.95),boom(.7,120,40),.6)
vento(T(25,4.3),T(26),.03)
for q in(.9,2.4,3.8):add(T(25,4.3+q),np.sin(PI2*1450*tt(.25))*np.exp(-tt(.25)*26)*.16,.7,.4)
for q in(1.15,2.35,3.5):add(T(26,q),boom(1.,180,34),.9)
steps(T(27),9,.45,.4);vento(T(27),T(28),.04);tor(T(28),T(29),.13,.12);tor(T(30),T(30,4.7),.07,.03);add(T(28,2.6),shing(1900),.35);add(T(29),shing(900,1.8),.35)
corrente(T(30,4.85),6,.35);corrente(T(30,5.8),9,.45);SF[int((X_-.09)*S):int(X_*S)]*=.05
add(X_,boom(2.8,220,24,4),1.7);add(X_,metal(2.4),1.3);corrente(X_+.05,22,.6);add(X_+.05,zap(1.8,150),.55);add(X_+.1,roar(2.2,82*np.ones(int(2.2*S))),.35);add(T(31),whoosh(.3),.8)
tor(T(31),T(32),.15,.15);tor(T(32),T(33),.18,.2);steps(T(32),16,.2,.7);add(T(32,.55),shing(420,1.6),.3);add(T(32,3.3),whoosh(1.1),.9);hit(T(32,3.3+1.15),1.3,True)
def gol(k,t,g=1.,fi=2.,big=False):
    add(T(k,t),boom(1.2,170,34),.7*g);add(T(k,t+.09),bp(noise(.5),1200,7000)*np.exp(-tt(.5)*9)*.8,.7*g);w=max(.6,fi);x=crowd(w,1,1);add(T(k,t+.1),x*np.interp(tt(w),[0,.22,w*.6,w],[.12,.62,.45,.1]),g)
def chu(k,t,g=1.,big=False):add(T(k,t-.8),swell(.8),.8);SF[int(T(k,t-.05)*S):int(T(k,t)*S)]*=.1;hit(T(k,t),1.2*g,big);add(T(k,t+.05),zap(.7,140),.5);add(T(k,t+.05),whoosh(.8),.8)
tor(T(33),T(35),.17,.2);steps(T(33),4,.2,.6);chu(33,1.05);gol(33,1.95+.45,1.,1.8);add(T(34,.1),whoosh(.8),.8);chu(34,1.0,.9);gol(34,1.65+.40,1.1,1.8)
tor(T(35),T(36),.05,.05);add(T(35,.7),zap(1.1,110),.45);add(T(35,.7),boom(1.2,140,30),.8)
tor(T(36),T(36,4),.2,.24);steps(T(36),18,.2,.8);add(T(36),fire_(3.9),.35);add(T(36),roar(2.4,75*np.ones(int(2.4*S))),.22);hit(T(36,1.75),1.3,True);hit(T(36,3.15),1.3,True);add(T(36,4),fire_(3.9),.6);chu(36,4+1.30,1.4,True);gol(36,6+.75,1.5,4.1,True);add(T(36,6.75),boom(2.4,220,26,4),1.3)
tor(T(37),T(38),.03,.035);tor(T(38),T(39),.04,.03);add(T(38,2.55),shing(1700,1.8),.45);add(T(38,2.6),zap(1.1,80),.25);add(T(38,.1),bp(noise(.3),1500,6000)*np.sin(np.pi*tt(.3)/.3)*.3,.35)
steps(T(40),11,.6,.8);vento(T(40),T(42),.05);tor(T(42),T(43),.16,.26);steps(T(42),5,.45,.5);add(X2,boom(2.6,210,26,4),1.4);add(X2+.05,zap(2.2,130),.45);x=crowd(3,1,1);add(X2+.05,x*np.interp(tt(3),[0,.2,2.2,3],[.1,.5,.4,0]),.9);add(T(43,.55),boom(2.2,180,28,3),1.)
# ---------------- mistura
def rev(x,d,g,k=4.):
    ir=noise(d)*np.exp(-tt(d)*k);ir=bp(ir,180,5200);ir/=np.sqrt((ir**2).sum());return x+g*np.stack([fftconvolve(x[:,c],np.roll(ir,c*431))[:N] for c in(0,1)],1)
MU=rev(MU,2.6,.34,2.3);SF=rev(SF,1.3,.18)
RM=lambda x:np.sqrt((x**2).mean());MU*=.105/RM(MU);SF=np.tanh(SF*.85);SF*=.085/RM(SF)
V=np.zeros((N,2));duck=np.zeros(N);GR={'mae':1.,'pai1':1.05,'pai2':1.05};GRITO={'tec1','tec3','tec4'};CH=set('A B C D E F G H'.split())
PAN={'ast':.1,'vir':-.1,'tha':-.12,'men':-.08,'mae':.05}
for k,o,n in i['VOZ']:
    v=np.load(f'../vc/{n}.npy').astype(float);v=sosfilt(butter(2,70 if n[0] in CH else 95,'high',fs=S,output='sos'),v);a_=np.abs(v);act=v[a_>a_.max()*.08];v*=.15/np.sqrt((act**2).mean());v=np.tanh(v*1.6)/1.6
    nar=n[0] in CH and n!='G1';we,dr=((.10,.5) if not nar else (.13,1.0))
    if n in('A1','A2','H1','H2','E2'):we,dr=.24,1.6
    if n=='eco':we,dr=.75,2.2
    if n=='pai1':we=.12
    ir=noise(dr)*np.exp(-tt(dr)*(5/dr));ir=bp(ir,250,4500);ir/=np.sqrt((ir**2).sum());m_=np.r_[v,np.zeros(int(dr*S))];w_=m_+we*fftconvolve(m_,ir)[:len(m_)]
    q=int(T(k,o)*S);w_=w_[:N-q];p=PAN.get(n,0);V[q:q+len(w_),0]+=w_*(1-max(p,0));V[q:q+len(w_),1]+=w_*(1+min(p,0));duck[max(q-3600,0):q+len(v)]=1
duck=sosfilt(butter(1,3.5,'low',fs=S,output='sos'),duck)
FU=MU*(1-.52*duck[:,None])+SF*(1-.50*duck[:,None]);VV=V*1.7
bl=int(.05*S);nb=N//bl;P2=lambda x,w:np.convolve((x[:nb*bl]**2).mean(1).reshape(nb,bl).mean(1),np.ones(w)/w,'same')
pv,pf=P2(VV,7),P2(FU,7);act=pv>(.05**2)*.5;rz=10*np.log10((pv+1e-9)/(pf+1e-9));ex=np.where(act,np.clip(10**((rz-8.5)/20),.30,1),1.);ex=np.array([ex[max(0,q-3):q+4].min() for q in range(nb)]);ex=np.convolve(np.pad(ex,4,'edge'),np.ones(9)/9,'valid')
FU*=np.interp(np.arange(N)/bl-.5,np.arange(nb),ex)[:,None]
m=np.tanh((FU+VV)*1.05);z=int(DD[39]*S);q=int(T(39)*S);g=np.ones(N);g[q:q+2400]=np.linspace(1,0,2400);g[q+2400:int(T(40)*S)]=0;g[-int(.8*S):]*=np.linspace(1,0,int(.8*S));m*=g[:,None];m*=.92/np.abs(m).max()
wavfile.write('snd6.wav',S,(m*32767).astype(np.int16));print('nan',np.isnan(m).any(),'rms',RM(m).round(3),'dur',N/S)
for k,o,n in i['VOZ']:
    q=int(T(k,o)*S);j=q+len(np.load(f'../vc/{n}.npy'));print(n,round(20*np.log10(RM(VV[q:j])/RM(FU[q:j])),1),end=' | ')
