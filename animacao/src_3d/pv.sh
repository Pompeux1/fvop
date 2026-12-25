O=$1;shift;mkdir -p $O;A=("$@");for w in 0 1 2 3;do L=();for((i=w;i<${#A[@]};i+=4));do L+=("${A[$i]}");done;[ ${#L[@]} -gt 0 ]&&(OUT=$O timeout 110 node r.js prev "${L[@]}" 2>&1|grep -v GL_|grep -v "^q ")& done;wait
python3 -c "
import cv2,numpy as np,glob
I=[cv2.putText(cv2.resize(cv2.imread(f),(640,360),interpolation=cv2.INTER_AREA),f[-8:-4],(6,20),0,.6,(0,255,255),2) for f in sorted(glob.glob('$O/*.jpg'))]
while len(I)%3:I.append(np.zeros_like(I[0]))
cv2.imwrite('A.jpg',np.vstack([np.hstack(I[k:k+3]) for k in range(0,len(I),3)]))"
