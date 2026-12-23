import numpy as np
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
S=48000;N=int(26.25*S);L=np.zeros((N,2));r=np.random.default_rng(1)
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

for a,b,g0,g1 in((0,5,.12,.10),(5,7.6,.10,.05),(7.7,12,.16,.24),(12,14.6,.22,.05),(15.4,17.0,.12,.30)):add(a,crowd(b-a,g0,g1))
w=crowd(9,1,1);w*=np.interp(tt(9),[0,.35,2.2,5,9],[.1,1,.7,.30,.10]);add(17.02,w,.85)
add(0,pad(4.1,[41.2,61.7,82.4]),1.1);add(4,pad(2.1,[36.7,55,73.4]),1.1);add(6,pad(2.5,[43.6,65.4,87.3]),1.1);add(8.4,pad(3.7,[49,73.4,98]),1.2);add(12,pad(2.8,[41.2,61.7,82.4]),1.4);add(15.3,pad(1.8,[55,82.4,110,164]),1.4)
add(.05,boom(1.6),.7);add(2.25,boom(1),.7);add(2.35,zap(1.2,50),.35)
for q in(.3,1.2,2.3,3.2,4.1,5.1):add(q,drum(46),.7);add(q+.2,drum(42),.45)
def whistle(d=.55):
    t_=tt(d);return np.sin(2*np.pi*(2850*t_+3*np.sin(2*np.pi*38*t_)))*np.minimum(t_/.02,1)*np.minimum((d-t_)/.05,1)*.22+bp(noise(d),2500,3400)*.05
add(5.75,whistle(),.8)
add(4,boom(.8),.6);add(4.3,shing(),.55,.2);add(5,boom(.8),.6);add(5.12,shing(2400),.5,-.4);add(5.28,shing(1900),.6,.4)
for k,q in enumerate((6.08,6.27,6.45,6.62,6.80,7.0,7.25)):add(q,st(0),.8,.2*(-1)**k)
add(6.4,swell(1.22),.8);add(7.2,whoosh(.45),.9);add(7.65,kick(),1.3);add(7.65,boom(1.4),1.);add(7.7,zap(.6,120),.5)
add(8.45,whoosh(1.3),1.2);add(8.8,bp(noise(.3),120,600)*np.exp(-tt(.3)*14)*1.2,.7);add(8.4,zap(1.2,60),.35)
add(9.75,boom(.8),.6);add(9.8,whoosh(1.),.8)
add(10.875,boom(1.,180),.9);add(10.9,zap(1.,110),.5)
for k in range(6):add(10.9+k*.17,st(0),.9);add(10.875+k*.1875,drum(66),.45)
add(12,whoosh(1.),1.1);add(12,zap(.9,70),.35)
add(13.0,swell(1.62),1.2);add(13.42,st(0),1.3);add(13.45,whoosh(.7),1.);add(13.6,zap(1.0,130),.55)
for k in range(3):add(13.5+k*.38,drum(46),.9)
L[int(14.60*S):int(14.70*S)]*=.07
add(14.70,kick(),1.4);add(14.70,boom(2,190,28,3.5),1.3);add(14.75,zap(.7,160),.6)
add(15.375,boom(.9,180),.9);add(15.385,roar(.62,120),.9);add(16,whoosh(.95),1.3);add(16,zap(.9,170),.6);add(16.02,swell(.95),.9)
add(17.015,boom(1.6,170,32,3),1.2);n=tt(.5);add(17.03,bp(noise(.5),2500,9000)*np.exp(-n*9)*.8,.7);add(17.325,boom(1.8,180,30,3),1.)
# tema do abraco: acordes maiores e notas de "piano"
def note(f,d=2.4):
    t_=tt(d);return sum(np.sin(2*np.pi*f*m*t_)*np.exp(-t_*(1.6+.9*m))/m**1.5 for m in(1,2,3,4))*np.minimum(t_/.005,1)*.30
for q,ch in((17.6,[65.4,98,130.8,164.8]),(19.5,[87.3,130.8,174.6,220]),(21.6,[98,146.8,196,246.9]),(23.8,[65.4,98,130.8,196,261.6])):add(q,pad(2.5,ch),1.7)
for q,f in((18.4,392),(18.75,523.3),(19.5,698.5),(19.5,349.2),(19.9,880),(20.3,1046.5),(20.8,880),(21.6,784),(21.6,392),(22.0,987.8),(22.4,1174.7),(22.9,987.8),(23.875,1046.5),(23.875,523.3),(24.0,1318.5),(24.15,1568)):add(q,note(f),.85,.25*np.sin(f))
for k,q in enumerate((18.42,18.6,18.78,18.96,19.14,19.3)):add(q,st(0),.7,.3*(-1)**k)
add(19.5,boom(1.6,90,38),.8);add(19.48,bp(noise(.25),150,900)*np.exp(-tt(.25)*20),.8)
add(23.875,boom(1.6),1.);add(23.9,zap(.8),.35);add(24.24,boom(1.8),.8)
ir=noise(1.3)*np.exp(-tt(1.3)*4.5);ir=bp(ir,200,5000);ir/=np.sqrt((ir**2).sum())
w=np.stack([fftconvolve(L[:,c],np.roll(ir,c*400))[:N] for c in(0,1)],1);x=np.tanh((L+.2*w)*.8);x[-int(.5*S):]*=np.linspace(1,0,int(.5*S))[:,None];x*=.85/np.abs(x).max();wavfile.write('snd3.wav',S,(x*32767).astype(np.int16));print(np.isnan(x).any(),np.sqrt((x**2).mean()))
