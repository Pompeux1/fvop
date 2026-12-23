exec(open('snd2.py').read().split("for a,b,g0,g1 in")[0].replace("int(20*S)","int(12.4*S)"))
B=.5
def b808(f,d=.45,g0=1.):t=tt(d);x=np.sin(2*np.pi*np.cumsum(f*(1+1.6*np.exp(-t*45)))/S)*np.exp(-t*2.6);return np.tanh(x*3.2)*np.minimum((d-t)/.04,1)*.62
def kk():t=tt(.28);return np.tanh((np.sin(2*np.pi*np.cumsum(48+190*np.exp(-t*42))/S)*np.exp(-t*13)+noise(.28)*np.exp(-t*220)*.35)*3)*.75
def clap():t=tt(.3);e=sum(np.where(t>q,np.exp(-(t-q)*p),0) for q,p in((0,120),(.011,120),(.022,17)));return bp(noise(.3),900,6500)*e*.55
def hat(o=0):d=.22 if o else .05;t=tt(d);return bp(noise(d),7000,16000)*np.exp(-t*(16 if o else 75))*.32
def bell(f,d=.42):   # sineta fm original
    t=tt(d);m=np.sign(np.sin(2*np.pi*f*t))*.5+np.sign(np.sin(2*np.pi*f*1.482*t))*.42;return np.tanh(bp(m,f*.9,5200)*np.exp(-t*8.5)*2.2)*.30
E3=82.4;nt=lambda n:55*2**(n/12)
# intro (0-4)
add(0,pad(4.1,[nt(-5),nt(2),nt(7)]),1.5);add(0,boom(1.8),.6);add(.5,boom(1.2),.5)
for b in range(0,8):add(b*B,b808(41,.3),.35)
for b in np.arange(4,8,.5):add(b*B,hat(),.5)
for b in np.arange(7,8,.125):add(b*B,clap(),.12+.25*(b-7))
add(1.,shing(1900),.45);add(1.85,whoosh(.35),1.);add(2.0,boom(1),.8);add(2.5,shing(2400),.8,-.4);add(2.5,boom(1.2),.8);add(2.52,zap(.5,120),.7,-.4);add(3.,shing(2000),.8,.4);add(3.,boom(1.2),.9);add(3.02,zap(.8,140),.8,.4);add(3.1,swell(.88),1.1)
# drop (4-7), corte, volta (7.5-11.5)
mel=[7,None,7,10,None,7,5,None,3,None,3,5,None,7,2,None];bass=[-5,-5,-2,-7]
def beat(b0,b1):
    for b in np.arange(b0,b1,.25):
        i=int(round(b*4));st_=i%16
        if st_ in(0,3,6,10,11):add(b*B,kk(),.95)
        if st_ in(4,12):add(b*B,clap(),.95)
        if i%2==0:add(b*B,hat(i%8==6),.7,.2*(-1)**(i//2))
        elif i%16 in(7,13):add(b*B,hat(),.5)
        if st_ in(0,3,6,8,11,14):add(b*B,b808(nt(bass[(i//16)%4])*.75,.34),.85)
        m=mel[st_]
        if m is not None:add(b*B,bell(nt(m+36)),.85,.15);add(b*B+.125,bell(nt(m+36)),.22,-.5)
beat(8,14);beat(15.0,17.5);beat(18,23)
add(4,boom(1.6,180),1.);add(4,whoosh(1.4),.9);add(4.1,zap(1.2,80),.4);add(5.5,boom(1),.8);add(5.48,whoosh(.35),1.1,-.5);add(5.62,whoosh(.35),1.1,.5)
add(6.5,whoosh(.5),.9);add(6.55,swell(.93),1.2);add(7.28,whoosh(.26),1.5);L[int(7.42*S):int(7.495*S)]*=.05
add(7.5,kick(),1.6);add(7.5,boom(2,200,28,3.5),1.3);add(7.52,zap(.7,160),.6);add(7.9,whoosh(.65),1.3)
g=tt(.5);add(8.5,bp(noise(.5),2500,12000)*np.exp(-g*8)*.8,.9);add(8.5,boom(1.2,170),1.)
for k in range(9):add(8.52+.05*k+.02*r.random(),shing(2600+300*k,.35),.35,r.uniform(-.7,.7))
add(9,boom(2,180,30),1.2);add(9.5,whoosh(.3),.8);add(11.02,zap(.6,120),.6);add(11.02,shing(1900),.5);add(11.5,boom(1.6),1.);add(11.5,pad(.9,[nt(-5),nt(2),nt(7)]),1.2)
L=L[:int(12*S)];N=len(L);ir=noise(.9)*np.exp(-tt(.9)*6);ir=bp(ir,250,6000);ir/=np.sqrt((ir**2).sum());w=np.stack([fftconvolve(L[:,c],np.roll(ir,c*300))[:N] for c in(0,1)],1)
x=np.tanh((L+.13*w)*.95);x[-int(.4*S):]*=np.linspace(1,0,int(.4*S))[:,None];x*=.90/np.abs(x).max();wavfile.write('snd4.wav',S,(x*32767).astype(np.int16));print(np.isnan(x).any(),np.sqrt((x**2).mean()))
