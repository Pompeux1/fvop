import numpy as np
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
S=48000;N=int(15*S);L=np.zeros((N,2));r=np.random.default_rng(1)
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
# clima
add(0,pad(3.2,[41.2,61.7]),1.2);add(3.1,pad(2.7,[43.6,65.4,87.3]),1.2);add(5.75,pad(1.9,[36.7,55,73.4]),1.3);add(7.6,pad(1.55,[41.2,61.7,82.4]),1.3);add(9.1,pad(3.4,[49,73.4,98]),1.5);add(12.5,pad(2.4,[36.7,55,110]),1.5)
for t in(.1,.9,1.7,2.5):add(t,drum(48),.8);add(t+.2,drum(44),.5)
add(.80,shing(),.55,.2);add(1.98,shing(2400),.5,-.4);add(2.25,shing(1900),.6,.4);add(2.75,whoosh(.45),.7)
add(3.125,boom(),.7);add(3.2,zap(1.05),.55);add(3.52,boom(.8),.5)
for t in np.arange(3.125,5.7,.1875):add(t,drum(62),.35)
for t,p in((4.25,-.2),(5.0,.2)):add(t-.12,whoosh(.3),.8,p);add(t+.16,boom(1.3),1.,p);add(t+.2,zap(.6,110),.6,p)
add(5.75,whoosh(.5),.5);add(5.75,zap(1.9,90),.5);add(5.9,swell(1.72),.9)
for k in range(10):add(5.75+k*.1875,drum(60+3*k),.3+.04*k)
add(7.62,boom(.9),.8);add(7.62,whoosh(1.0),1.);add(8.55,boom(1),.8);add(8.55,zap(.6),.6);add(8.6,swell(.52),.7)
add(9.125,boom(1.2,180),1.);add(9.14,roar(.9,150),.9,-.2);add(10,boom(1.2,170),1.);add(10.02,roar(.9,115),.9,.2)
for k in range(4):add(10.875+k*.125,drum(90),.7);add(10.875+k*.125,roar(.2,150 if k%2==0 else 115),.6)
add(11.375,boom(1),.8);add(11.375,zap(1.1,160),.7);add(11.4,swell(.9),1.1)
L[int(12.28*S):int(12.5*S)]*=np.linspace(1,0,int(.22*S)*1)[:int(12.5*S)-int(12.28*S),None]**.5 if False else .12
add(12.5,boom(2.5,200,28,3.5),1.3);add(12.5,shing(900,2.4),.6);add(12.83,boom(1.6),.9);add(13.25,drum(50),.8)
ir=noise(1.3)*np.exp(-tt(1.3)*4.5);ir=bp(ir,200,5000);ir/=np.sqrt((ir**2).sum())
w=np.stack([fftconvolve(L[:,c],np.roll(ir,c*400))[:N] for c in(0,1)],1);x=L+.22*w
x=np.tanh(x*.85);x[-int(.35*S):]*=np.linspace(1,0,int(.35*S))[:,None];x*=.89/np.abs(x).max();wavfile.write('snd.wav',S,(x*32767).astype(np.int16));print(np.isnan(x).any(),np.sqrt((x**2).mean()))
