import numpy as np
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
S=48000;N=int(20*S);L=np.zeros((N,2));r=np.random.default_rng(1)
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
for a,b,g0,g1 in((0,5.2,.10,.16),(5.2,10.2,.16,.24),(10.2,11.5,.10,.05),(12.2,14,.12,.30)):add(a,crowd(b-a,g0,g1))
w=crowd(6,1,1);w*=np.interp(tt(6),[0,.35,2.2,6],[.1,1,.75,.16]);add(14.02,w,.85)
for k in range(9):add(k*.19,st(0),.6,.2*(-1)**k)
for k in range(7):add(2.8+k*.205,st(0),.6,.2*(-1)**k)
for k in range(28):add(k*.1875,drum(62+(k%4==0)*-14),.22+.006*k)
add(0,pad(4.3,[55,82.4,110]),1.1);add(4.25,pad(3.3,[49,73.4,98]),1.2);add(7.5,pad(2.8,[43.6,65.4,87.3]),1.2);add(10.25,pad(1.35,[41.2,61.7,82.4]),1.4);add(12.2,pad(1.85,[55,82.4,110,164]),1.4);add(14.0,pad(5.9,[55,82.4,110,138.6]),1.5)
add(0,boom(1),.6);add(1.75,boom(.9),.7);add(2.05,shing(),.55,.2);add(2.5,whoosh(.4),.7);add(2.75,boom(.8),.6)
add(4.55,swell(.68),.8);add(5.0,whoosh(.3),.9);add(5.25,kick(),1.2);add(5.25,boom(1.2),.9);add(5.3,zap(.6,110),.5)
add(5.9,whoosh(1.5),1.1);add(6,zap(1.4,60),.35)
add(7.5,boom(.8),.6);add(7.6,shing(2400),.5,-.4);add(7.78,shing(1900),.6,.4)
for k in range(3):add(8.4+k*.2,st(0),.7)
add(9.225,kick(),1.);add(9.225,boom(1.3,90,40),.8);add(9.25,shing(700,1.2),.35)
for k in range(3):add(9.55+k*.4,drum(46),.9)
add(10.25,swell(1.27),1.2);add(10.3,whoosh(.7),.6);add(10.85,zap(.65,130),.6);add(11.33,whoosh(.26),1.2)
L[int(11.47*S):int(11.55*S)]*=.08
add(11.55,kick(),1.5);add(11.55,boom(2,200,28,3.5),1.3);add(11.6,zap(.6,150),.6)
add(12.25,boom(.9,180),.9);add(12.26,roar(.62,115),.9);add(12.875,whoosh(1.),1.3);add(12.875,zap(1.,170),.6);add(12.9,swell(1.05),.9)
add(14.015,boom(1.6,170,32,3),1.2);n=tt(.5);add(14.03,bp(noise(.5),2500,9000)*np.exp(-n*9)*.8,.7)
add(15.125,boom(1),.7);add(15.475,boom(1.8,180,30,3),1.1)
for k in range(12):add(15.475+k*.1875,drum(60),.4)
add(17.75,boom(1.4),1.);add(17.78,zap(.8),.4);add(18.1,boom(1.6),.8);add(18.1,shing(900,1.7),.5)
ir=noise(1.3)*np.exp(-tt(1.3)*4.5);ir=bp(ir,200,5000);ir/=np.sqrt((ir**2).sum())
w=np.stack([fftconvolve(L[:,c],np.roll(ir,c*400))[:N] for c in(0,1)],1);x=np.tanh((L+.2*w)*.8);x[-int(.5*S):]*=np.linspace(1,0,int(.5*S))[:,None];x*=.85/np.abs(x).max();wavfile.write('snd2.wav',S,(x*32767).astype(np.int16));print(np.isnan(x).any(),np.sqrt((x**2).mean()))
