import sys
from film2 import *
from rend import PAL
C9=[('diego','DIEGO GONZALEZ',10),('akari','AKARI CHIBIAKA',9),('mancha','GONZALEZ DE LA MANCHA',5),('guadalupe','GUADALUPE',7),('cucalouca','CUCALOUCA',12),('pilat','PAULO PILAT',7),('kovac','KOVAC',9),('daniel','DANIEL',10),('ivar','IVAR ERIKSSON',1),('joaquim','JOAQUIM GUTIERREZ',4),('mario','MARIO GUSTAVO',69)]
au_=acol
def st(k,j=0):
    g=k in('cucalouca','ivar')
    return pose(pos=(-20,0,.925),yaw=180,pitch=3,bend=3,twist=[8,-8,0][j%3],hb=6 if j%2 else -2,fL=(.05,.13,-.835),fR=(-.05,-.13,-.835),hL=(.06,.30 if g else .25,-.41),hR=(.06,-(.30 if g else .25),-.41),eL=(-.8,.7,0),eR=(-.8,-.7,0))
def one(i):
    k,n,num=C9[i];a=np.array([0.]);o=[]
    c=Cam((-22.5,-.95,1.28),(-20,.0,1.00),44,.03)
    im,_,_=scene2(c,-3,[actor(k,st(k,i),0,rim=1.1,sway=(.02,.05,.03))],bt=False,au=[(0,au_(k),.9)],wallt=1.3+i,withgoal=False,lt=(-.75,-.55,.6),blur=3.2,tuf=False);im=grade(CV(im)).astype(np.float32);A=im[:,300:1140]
    c=Cam((-21.05,-.36,1.66),(-20,.0,1.665),29,0)
    im,_,_=scene2(c,-3,[actor(k,st(k,i),0,rim=1.1,sway=(.02,.05,.03))],bt=False,au=[(0,au_(k),.8)],wallt=2.3+i,withgoal=False,lt=(-.75,-.55,.6),blur=3.6,tuf=False);B=grade(CV(im)).astype(np.float32)[:,180:1260]
    o=np.hstack([A,B]);cv2.imwrite(f'cast_{k}.png',np.clip(o,0,1)*255)
def line():
    o=['ivar','kovac','daniel','pilat','diego','akari','mancha','guadalupe','mario','joaquim','cucalouca'];ps=[(k,(5-j)*.80-.6,[0,.5][j%2]) for j,k in enumerate(o)];A=[];U=[]
    for j,(k,y,x) in enumerate(ps):
        q=st(k,j);q['pos'][1]=-(y+.6)*.92;q['pos'][0]-=x;A.append(actor(k,q,0,rim=1.1));U.append((j,au_(k),.6))
    c=Cam((-28.0,0,1.15),(-20,0,1.13),42,0);im,_,_=scene2(c,-3,A,bt=False,au=U,wallt=1.7,withgoal=False,lt=(-.75,-.35,.7),blur=2.6,tuf=False);cv2.imwrite('cast_line.png',np.clip(grade(CV(im)),0,1)*255)
if sys.argv[1]=='line':line()
else:
    for i in map(int,sys.argv[1:]):one(i)
