import cv2,numpy as np,math
from film import *
from film2 import bg2
def pl(n,e,t,fov,blur=1.2,g=False,seed=1.):
    c=Cam(e,t,fov,math.pi/2);im=bg(c,seed,blur)
    if g:
        im=comp(im,render(c,goal())[0])
    im=np.rot90(im,1) if ROT>0 else np.rot90(im,-1);cv2.imwrite(f'ak/p_{n}.png',cv2.resize(np.clip(im,0,1),(1620,2160),interpolation=cv2.INTER_CUBIC)*255)
ROT=1
pl('goal',(-24,-1,1.5),(0,-.5,3.4),62,1.0,True);pl('field',(-6,2,1.0),(-60,-6,6.),64,1.4);pl('side',(-14,-14,.8),(-8,41,9.),66,1.4)
