import sys;name=sys.argv[1];sys.argv=['x']
exec(open('prep.py').read().split("import sys")[0])
U='/root/.claude/uploads/40aad0a3-68a8-5bbb-8d39-d4f9d537f40e/'
F=dict(face=('7e9797d9',[(412,697,34)]),eyes=('bf8adb01',[(230,945,85)]),run=('d639ecba',[(490,324,17)]),back=('a5f467df',[(597,187,15)]),vol=('e77384d1',[(396,386,14)]))
f,E=F[name];a=up(cv2.imread(U+f+'-image.png'));a=cv2.resize(a,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA).astype(np.float32)/255
b,g,r=cv2.split(a);mx=np.maximum(r,b);al=1-np.clip((g-mx-.12)/.62,0,1)
Y,X=np.mgrid[0:a.shape[0],0:a.shape[1]].astype(np.float32);p=np.zeros_like(g)
for x,y,q in E:p=np.maximum(p,np.clip((q*2-np.hypot(X-x*2,Y-y*2))/8,0,1))
al=al*(1-p)+p;al=np.clip((al-.06)/.88,0,1);C=a.copy();C[...,1]-=(1-al);C/=np.maximum(al,.15)[...,None];C=np.clip(C,0,1)
d=np.minimum(C[...,1],np.maximum(C[...,0],C[...,2])*1.0);C[...,1]=C[...,1]*p+d*(1-p)
cv2.imwrite(f'ak/{name}.png',np.dstack([C,al]).clip(0,1)*255);print(name,a.shape,time.time())
