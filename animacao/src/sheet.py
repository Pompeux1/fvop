import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
R=[]
D=[('guadalupe','GUADALUPE  7','OLIMPIA'),('cucalouca','CUCALOUCA  12','OLIMPIA'),('pilat','PAULO PILAT  7','REAL MADRID'),('kovac','KOVAC  9','REAL MADRID'),('daniel','DANIEL  10','REAL MADRID'),('ivar','IVAR ERIKSSON  1','REAL MADRID'),('joaquim','JOAQUIM GUTIERREZ  4','OLIMPIA'),('mario','MARIO GUSTAVO  69','OLIMPIA')]
for k,n,t in D:
    a=cv2.resize(cv2.imread(f'cast_{k}.png'),(1280,720),interpolation=cv2.INTER_AREA);p=Image.fromarray(a[...,::-1]);d=ImageDraw.Draw(p);d.rectangle((0,615,1280,720),fill=(10,8,12));d.text((28,667),n,(255,255,255),font=ImageFont.truetype('dl/anton.ttf',56),anchor='lm');d.text((1252,667),t,(255,140,60) if t[0]=='R' else (210,205,215),font=ImageFont.truetype('dl/barlow.ttf',38),anchor='rm');R.append(np.array(p)[...,::-1])
cv2.imwrite('elenco_novos.png',np.vstack([np.hstack(R[i:i+2]) for i in(0,2,4,6)]))
