rm -f p/*;time timeout 100 node r.js prev "$@"
python3 -c "
import cv2,numpy as np,glob
I=[cv2.putText(cv2.resize(cv2.imread(f),(432,768),interpolation=cv2.INTER_AREA),f[2:6],(6,26),0,.8,(0,255,255),2) for f in sorted(glob.glob('p/*.jpg'))]
while len(I)%5:I.append(np.zeros_like(I[0]))
cv2.imwrite('A.jpg',np.vstack([np.hstack(I[k:k+5]) for k in range(0,len(I),5)]))"
