import numpy as np
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
S=48000;N=round(12.05*S);L=np.zeros((N,2));r=np.random.default_rng(1)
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


def metal(d=2.2):t=tt(d);return sum(np.sin(2*np.pi*f*t)*np.exp(-t*k)*g for f,k,g in((410,2.2,1),(873,3,.7),(1490,4,.5)))*.4
def pop(f=520):t=tt(.16);return np.sin(2*np.pi*np.cumsum(f+500*t/.16)/S)*np.exp(-t*22)*.6
add(0,crowd(4.3,.10,.05));add(4.3,crowd(1.3,.05,.13));add(5.55,crowd(1.35,.16,.08));add(6.85,crowd(2.,.30,.10));add(8.7,crowd(3.3,.05,.03))
add(0,pad(2.4,[41.2,61.7,82.4]),1.);add(2.3,pad(2.1,[43.6,65.4,87.3]),1.1);add(8.75,pad(3.2,[36.7,55,73.4]),1.1)
add(.12,whoosh(.25),.7);add(.24,pop(),.6);add(.3,st(0),.6);add(1.0,st(0),1.);add(1.0,boom(.7,110,38),.6);add(1.12,shing(2300),.35);add(1.2,swell(1.1),.6)
add(2.3,boom(.9),.8);add(2.3,whoosh(.3),.6);add(3.45,shing(1900),.6);add(3.45,drum(45),.8)
add(4.3,whoosh(.3),.6);add(4.6,swell(.95),1.1)
for j,q in enumerate(np.arange(4.32,5.2,.2174)):add(q,st(0),1.);add(q,drum(50),.5)
add(5.3,whoosh(.28),1.);add(5.55,kick(),1.6);add(5.55,boom(1.6,200,28,3.6),1.2);add(5.58,zap(.4,120),.4)
add(6.1,whoosh(.55),1.3);add(6.5,swell(.36),.7)
add(6.87,kick(),1.3);add(6.87,boom(1.6,200,30,3.4),1.3);add(6.87,bp(noise(.2),250,2500)*np.exp(-tt(.2)*28)*1.6,.9);add(6.92,shing(1400),.4)
add(7.62,bp(noise(.3),80,700)*np.exp(-tt(.3)*14)*1.5,1.);add(7.62,drum(48),.8)
add(8.75,boom(1.1,170),1.);add(8.85,whoosh(.25),.5);add(8.97,pop(420),.5);add(10.1,drum(42),1.);add(10.15,shing(2100),.5);add(11.6,boom(.4,120),.4)
ir=noise(1.1)*np.exp(-tt(1.1)*5);ir=bp(ir,200,5000);ir/=np.sqrt((ir**2).sum())
w=np.stack([fftconvolve(L[:,c],np.roll(ir,c*400))[:N] for c in(0,1)],1);x=np.tanh((L+.18*w)*.8);x*=.62/np.abs(x).max()
V=np.zeros(N);duck=np.zeros(N);LN=[(2.4,'diego1'),(5.55,'n3'),(8.85,'ivar1')];env=[]
for a,n in LN:
    v=np.load(f'../vo/{n}.npy').astype(float);v=sosfilt(butter(2,90,'high',fs=S,output='sos'),v);q=np.abs(v);act=v[q>q.max()*.08];v*=.15/np.sqrt((act**2).mean());v=np.tanh(v*1.6)/1.6;i=int(a*S);V[i:i+len(v)]+=v;duck[max(i-2400,0):i+len(v)]=1;env.append((n,i,i+len(v)))
duck=sosfilt(butter(1,5,'low',fs=S,output='sos'),duck);b=x*(1-.74*duck[:,None]);m=np.tanh((b+V[:,None]*1.95)*1.05);m[-9600:]*=np.linspace(1,0,9600)[:,None];m*=.92/np.abs(m).max()
wavfile.write('som.wav',S,(m*32767).astype(np.int16))
for n,i,j in env:print(n,'voz/fundo dB',round(20*np.log10(np.sqrt((V[i:j]**2).mean())*1.95/np.sqrt((b[i:j]**2).mean())),1))
