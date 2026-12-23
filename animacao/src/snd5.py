import numpy as np
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
S=48000;N=round(2685/24*S);L=np.zeros((N,2));r=np.random.default_rng(1)
tt=lambda d:np.arange(int(d*S))/S
def add(t,x,g=1,pan=0):
    i=int(t*S);j=max(0,-i);i=max(i,0);x=x[j:][:N-i];L[i:i+len(x),0]+=x*g*(1-max(pan,0));L[i:i+len(x),1]+=x*g*(1+min(pan,0))
def bp(x,a,b):return sosfilt(butter(2,[a,b],'band',fs=S,output='sos'),x)
def lp(x,a):return sosfilt(butter(3,a,'low',fs=S,output='sos'),x)
def noise(d):return r.normal(0,1,int(d*S))
def boom(d=1.4,f0=130,f1=34,dr=2.5):
    t=tt(d);f=f1+(f0-f1)*np.exp(-t*16);x=np.sin(2*np.pi*np.cumsum(f)/S)*np.exp(-t*3.2);n=lp(noise(d),900)*np.exp(-t*9)*1.6;c=noise(d)*np.exp(-t*90)*.5
    return np.tanh((x+n+c)*dr)*.8
def drum(f=70):t=tt(.5);return np.tanh((np.sin(2*np.pi*np.cumsum(f+90*np.exp(-t*35))/S)*np.exp(-t*8)+bp(noise(.5),200,1800)*np.exp(-t*30)*.7)*2)*.7
def whoosh(d,rev=False):
    t=tt(d);x=noise(d);o=np.zeros_like(x);n=8;e=np.sin(np.pi*t/d)**2
    for k in range(n):
        c=300*2**(k*.6);w=np.exp(-((t/d*n-k-.5)/1.2)**2);o+=bp(x,c*.7,c*1.4)*w
    return o*e*2.2
def swell(d):t=tt(d);return bp(noise(d),500,9000)*(t/d)**3*.8+np.sin(2*np.pi*np.cumsum(80+700*(t/d)**3)/S)*(t/d)**2*.25
def zap(d,dens=70):
    t=tt(d);g=(r.random(len(t))<dens/S).astype(float);k=np.exp(-tt(.03)*170);x=fftconvolve(g*r.normal(0,1,len(t)),k)[:len(t)];return np.tanh((bp(noise(d),1800,11000)*np.abs(x)*3+bp(np.sign(np.sin(2*np.pi*58*t)),900,5000)*np.minimum(np.abs(x)+.05,1)*.5)*1.4)*.6
def shing(f=2100,d=1.1):t=tt(d);return sum(np.sin(2*np.pi*f*m*t)*np.exp(-t*(3+m))/(1+i) for i,m in enumerate((1,1.51,2.03,2.74,3.9)))*.3*np.minimum(t/.004,1)
def pad(d,fs):t=tt(d);x=sum(np.sin(2*np.pi*f*dt*t+p)*0+((f*dt*t+p)%1-.5) for p,f in enumerate(fs) for dt in(1,1.006,.993));return lp(x,420)*np.minimum(t/.3,1)*np.minimum((d-t)/.2,1)*.13
def roar(d,f):   # energia, nao voz
    t=tt(d);x=((np.cumsum(f*(1+.25*np.exp(-t*6))*(1+.03*np.sin(2*np.pi*27*t)))/S)%1-.5)+.5*noise(d)
    return np.tanh((bp(x,350,900)+.7*bp(x,1000,2600))*3)*np.minimum(t/.02,1)*np.exp(-t*1.6)*.5

def crowd(d,g0,g1):
    t=tt(d);x=bp(noise(d),350,1400)+.5*bp(noise(d),900,3000);m=1+.25*np.sin(2*np.pi*.7*t)+.15*np.sin(2*np.pi*2.3*t+1);return x*m*np.interp(t,[0,d],[g0,g1])
def kick():
    t=tt(.5);return np.tanh((np.sin(2*np.pi*np.cumsum(60+170*np.exp(-t*30))/S)*np.exp(-t*12)+bp(noise(.5),600,4000)*np.exp(-t*60)*1.2)*2.5)
def st(n,p=0):   # passo na grama
    t=tt(.12);return bp(noise(.12),150,1600)*np.exp(-t*38)*.9


import film4 as F
T=lambda k,u=0:F.T[k-1]+u
def whistle(d=.55):
    t_=tt(d);return np.sin(2*np.pi*(2850*t_+3*np.sin(2*np.pi*38*t_)))*np.minimum(t_/.02,1)*np.minimum((d-t_)/.05,1)*.22+bp(noise(d),2500,3400)*.05
def metal(d=2.2):t=tt(d);return sum(np.sin(2*np.pi*f*t)*np.exp(-t*k)*g for f,k,g in((410,2.2,1),(873,3,.7),(1490,4,.5),(2260,6,.35),(3300,9,.2)))*np.minimum(t/.002,1)*.5
def fire_(d):t=tt(d);x=lp(noise(d),500)*2.2+bp(noise(d),1500,7000)*.35*(r.random(len(t))<.02)*3;return x*np.minimum(t/.08,1)*np.minimum((d-t)/.25,1)*.5
def steps(t,n,dt,g=.7):
    for k in range(n):add(t+k*dt,st(0),g,.2*(-1)**k)
def shotfx(k,h,big=False,dens=130):
    add(T(k),swell(h),1.1);steps(T(k),2,.17,.8);add(T(k,h-.12),whoosh(.3),.9);L[int(T(k,h-.05)*S):int(T(k,h)*S)]*=.1
    add(T(k,h),kick(),1.6 if big else 1.3);add(T(k,h),boom(2.4 if big else 1.3,200,26,3.8),1.5 if big else .9);add(T(k,h+.05),zap(.6,dens),.5)
def savefx(k,h):add(T(k),whoosh(h+.1),.9);add(T(k,h),boom(1.,190,38,3),1.);add(T(k,h),bp(noise(.2),250,2500)*np.exp(-tt(.2)*28)*1.6,.8);w=crowd(1.6,.05,.28);add(T(k,h+.05),w*np.interp(tt(1.6),[0,.2,1.1,1.6],[.2,1,.6,0]),.9)
# torcida: some no suspense
for a,b,g0,g1 in((0,T(3),.16,.12),(T(3),T(5),.05,.05),(T(5),T(9),.14,.13),(T(9),T(10),.05,.05),(T(10),T(16),.13,.14),(T(16),T(17),.04,.04),(T(17),T(20),.14,.16),(T(20),T(21),.05,.05),(T(21),T(22,.5),.15,.18),(T(22,.55),T(24),.02,.015),(T(24),T(26),.09,.13),(T(26),T(27),.03,.03),(T(27),T(32),.13,.18),(T(32),T(36),.16,.18),(T(36),T(36,2.2),.03,.02),(T(37,.3),T(39),.30,.12),(T(39),T(40,1.),.11,.004)):add(a,crowd(b-a,g0,g1))
P=[[41.2,61.7,82.4],[43.6,65.4,87.3],[49,73.4,98],[36.7,55,73.4]]
for i,(a,b) in enumerate(((1,3),(3,5),(5,7),(7,9),(9,11),(11,13),(13,15),(15,17),(17,19),(19,21),(21,22),(24,26),(26,27),(27,29),(29,30),(30,31),(31,33),(33,34),(34,36))):add(T(a),pad(T(b)-T(a)+.25,P[i%4]),1.05)
for a,b,g,dt in((1,3,.3,.1875),(5,6,.35,.1875),(10,15,.28,.1875),(17,20,.30,.1875),(21,22,.35,.1875),(24,26,.30,.1875),(27,32,.36,.1667),(33,36,.36,.1667)):
    for j,q in enumerate(np.arange(T(a),T(b),dt)):add(q,drum(48 if j%4==0 else 64),g*(1.5 if j%4==0 else 1))
add(T(1),boom(1.6),.7);add(T(1,.25),whoosh(.4),.6);steps(T(2),9,.22,.6);add(T(2,.15),boom(.8),.5)
add(T(9,F.PL),boom(.8),.6);add(T(9,F.PL+.2),shing(2300),.4,-.3)
for k,p in((3,.2),(4,-.2),(16,0),(20,.1),(23,0),(26,-.1),(31,0)):add(T(k),boom(.8),.6);add(T(k,.2),shing(2300),.4,-.3);add(T(k,.35),shing(1900),.45,.3)
steps(T(5),8,.24,.7);add(T(5,.45),whoosh(.6),1.1);add(T(5,.95),whoosh(.4),.8,.3);add(T(6),bp(noise(.5),200,2500)*tt(.5)*1.2,.9);add(T(6,.36),boom(1.1,180),1.);add(T(6,.36),kick(),.8);add(T(6,1.05),bp(noise(.4),80,600)*np.exp(-tt(.4)*12)*1.3,.8);add(T(6,.85),whistle(.6),.8)
add(T(7,.25),shing(1700,1.4),.6);add(T(7,.25),boom(.8),.6);add(T(9,F.PL+.1),zap(1.6,80),.4);add(T(9,F.PL),swell(1.8),.6);add(T(9,.25),whoosh(.7),.35);add(T(9,1.),bp(noise(.18),90,900)*np.exp(-tt(.18)*30)*1.5,.9);add(T(9,1.02),boom(1.2,110,38),.6);add(T(9,1.1),fire_(1.3),.45);add(T(9,1.1),swell(1.2),.35);add(T(9,.05),st(0),.5);add(T(9,1.9),st(0),.5)
steps(T(10,.2),5,.2,.7);shot10=1.65;add(T(10,shot10-.7),swell(.7),.9);add(T(10,shot10),kick(),1.4);add(T(10,shot10),boom(1.4),1.);add(T(10,shot10+.05),zap(.5,120),.5)
savefx(11,1.02);steps(T(12),7,.2,.7);shotfx(13,.62);savefx(14,.85);add(T(15,.3),whoosh(.4),.6);add(T(15,.45),whistle(.4),.6)
shotfx(17,.62);add(T(18),whoosh(.8),.9);add(T(18,.2),zap(1.2,130),.5);add(T(18,1.35),boom(1.4,180),1.1);savefx(19,.75);add(T(20,.1),zap(1.8,120),.4);shotfx(21,.62)
add(T(22),whoosh(.55),1.);add(T(22,.5),boom(1.8,190,30,3.2),1.3);add(T(22,.5),bp(noise(.25),200,1800)*np.exp(-tt(.25)*22)*1.8,1.)
for q in(1.3,2.1):add(T(22,q),drum(40),.7)
add(T(24,.75),whoosh(.5),1.2);add(T(24,1.05),boom(1.),.8);steps(T(25),8,.23,.6);add(T(25,.5),whoosh(1.4),.7);add(T(25,.2),boom(.8),.5)
add(T(27,.55),whoosh(.3),.8);add(T(27,.75),kick(),1.);add(T(27,.75),shing(700,1.6),.6);add(T(27,.85),shing(1050,1.4),.4);steps(T(28),10,.185,.7);add(T(28),fire_(2.),.7);add(T(28,.15),boom(.9),.6)
add(T(29),boom(1.1,180),.9);add(T(29),zap(1.2,130),.5);steps(T(30),14,.21,.7);add(T(30,.4),whoosh(.9),1.2,-.3);add(T(30,1.4),whoosh(.5),.9,.3);add(T(30,1.9),whoosh(.9),1.2,.3);add(T(30),fire_(3.4),.5);add(T(32),boom(1.2,180),1.);add(T(32),fire_(1.3),.9)
shotfx(33,1.085,True,170);add(T(33),fire_(2.9),1.2);add(T(34),fire_(1.),1.4);add(T(34),whoosh(1.),1.3);add(T(35),boom(1.2,170),1.)
add(T(36),pad(2.2,[36.7,55,110]),1.4);add(T(36,.6),swell(1.6),1.)
for q in(.3,1.0,1.6):add(T(36,q),drum(42),1.);add(T(36,q+.2),drum(38),.6)
L[int(T(36,2.08)*S):int(T(36,2.2)*S)]*=.06
add(T(36,2.2),boom(1.8,200,28,3.5),1.4);add(T(36,2.2),shing(1300,1.4),.6);add(T(36,2.25),zap(.5,150),.5);add(T(37),fire_(.8),.8);add(T(37,.3),metal(),1.6);add(T(37,.3),boom(1.6,180,32,3),1.1)
x=crowd(3,1,1);add(T(37,.32),x*np.interp(tt(3),[0,.15,1.4,3],[.1,.6,.3,0]),.9)
# suspense: vento, coracao, apito, corte
w=T(43)-T(39);x=bp(noise(w),150,500)*.05*(1+.5*np.sin(2*np.pi*.35*tt(w)))*np.minimum(tt(w)/1.,1);add(T(39),x,1.);x=tt(w);add(T(39),np.sin(2*np.pi*41*x)*np.minimum(x/3,1)*.16)
def heart(t,g=1.):add(t,drum(44),g);add(t+.2,drum(38),g*.65)
for q in(1.6,2.7):heart(T(39,q),.8)
heart(T(40,1.),.8);heart(T(40,2.1),.9);heart(T(41,.6),1.);heart(T(42,.35),1.1);heart(T(42,1.35),1.25)
add(T(42,1.75),whistle(.48),1.)
SFX_END=int(T(43)*S);SFX_ON=int(T(44)*S);FIM=int(T(49,.9)*S)
# epilogo: TV liga, vinheta de plantao, sala de imprensa com flashes
def clique(d=.12):t=tt(d);return bp(noise(d),1800,9000)*np.exp(-t*75)*1.3+np.interp(t,[0,.05,.055,.12],[0,0,1,0])*bp(noise(d),2500,8000)*.5
t=tt(.6);add(T(44,.02),np.sin(2*np.pi*np.cumsum(200+9000*np.exp(-t*9)*0+1500*t)/S)*np.exp(-t*7)*.25,.6);add(T(44,.02),clique(),.8);add(T(44,.28),bp(noise(.45),1500,9000)*np.linspace(1,0,int(.45*S))**2*.35,.8)
def metalzinho(f,d=.5):t=tt(d);return np.tanh(lp(sum(((f*m*t)%1-.5) for m in(1,1.005,1.5,2)),3200)*1.6)*np.minimum(t/.01,1)*np.exp(-t*4.5)*.45
for q,f in((.35,392),(.50,392),(.65,523.3),(.80,784)):add(T(44,q),metalzinho(f),.8);add(T(44,q),drum(70),.6)
for j,q in enumerate(np.arange(T(44,1.),T(46),.25)):add(q,drum(58 if j%4 else 46),.22);add(q,metalzinho([196,196,233,262][j%4],.2),.16)
add(T(44,.9),pad(4.,[65.4,98,130.8]),.8);add(T(45),boom(1.4,180),1.);add(T(45),whoosh(.4),.7);add(T(45,.25),boom(1.1,160),.9);add(T(45,.85),whoosh(.45),.8);add(T(45,.2),pad(3.1,[73.4,110,146.8]),1.)
a=T(48)-T(46);x=bp(noise(a),250,900)*.045*(1+.4*np.sin(2*np.pi*1.7*tt(a)))*np.interp(tt(a),[0,.15,2.6,3.4,a],[0,1.,1,.35,.2]);add(T(46),x,1.)
for sd,k,n in((4,46,7.),(9,47,3.5)):
    q=np.random.default_rng(sd);z=0
    while True:
        z+=q.exponential(1/n);xx=q.random();q.uniform();q.uniform()
        if z>F.SH[k-1][1]:break
        add(T(k,z),clique(),.45,xx*1.2-.6)
add(T(47),pad(4.9,[49,73.4,98]),1.);add(T(47,2.35),drum(42),.8);add(T(48),boom(1.2,170),1.);add(T(48,.45),shing(2300),.5);add(T(48,.2),swell(1.12),1.1);add(T(48,F.SH[47][1]-.30),clique(),1.6);add(T(48,F.SH[47][1]-.28),boom(1.8,190,28,3.3),1.3)
ir=noise(1.3)*np.exp(-tt(1.3)*4.5);ir=bp(ir,200,5000);ir/=np.sqrt((ir**2).sum())
w=np.stack([fftconvolve(L[:,c],np.roll(ir,c*400))[:N] for c in(0,1)],1);x=np.tanh((L+.2*w)*.8);x*=.62/np.abs(x).max()
# falas: niveladas, com a trilha abaixando
V=np.zeros((N,2));duck=np.zeros(N);PAN={'kovac1':.12,'guada':-.12,'joaquim':-.15,'mario':.12}
for k,o,n,s_,nar in F.LN:
    v=np.load(f'vo/{n}.npy').astype(float);v=sosfilt(butter(2,90,'high',fs=S,output='sos'),v);a=np.abs(v);act=v[a>a.max()*.08];v*=(.135 if nar else .15)/np.sqrt((act**2).mean());v=np.tanh(v*1.6)/1.6
    e=fftconvolve(v,np.r_[np.zeros(int(.09*S)),1])[:len(v)]*(.10 if not nar else .16);v=v+e;i=int(T(k,o)*S);v=v[:N-i];p=PAN.get(n,0);V[i:i+len(v),0]+=v*(1-max(p,0));V[i:i+len(v),1]+=v*(1+min(p,0));duck[max(i-2400,0):i+len(v)]=1
duck=sosfilt(butter(1,5,'low',fs=S,output='sos'),duck)
m=x*(1-.62*duck[:,None])+V*1.75;m=np.tanh(m*1.05);m[SFX_END-240:SFX_END]*=np.linspace(1,0,240)[:,None];m[SFX_END:SFX_ON]=0;m[FIM-24000:FIM]*=np.linspace(1,0,24000)[:,None];m[FIM:]=0;m*=.92/np.abs(m).max()
wavfile.write('snd5.wav',S,(m*32767).astype(np.int16));print('nan',np.isnan(m).any(),'rms',np.sqrt((m**2).mean()).round(3))
for k,o,n,s_,nar in F.LN:
    i=int(T(k,o)*S);j=i+int(F.VD[n]*S);a=np.sqrt((V[i:j]**2).mean())*1.75;b=np.sqrt(((x*(1-.62*duck[:,None]))[i:j]**2).mean());print(n,'voz/fundo dB',round(20*np.log10(a/b),1),end=' | ')
