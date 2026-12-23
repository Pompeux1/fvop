import ncnn,numpy as np,cv2,onnxruntime as ort,time
im={3:cv2.imread('src/3.png'),1:cv2.imread('src/1.png'),2:cv2.imread('src/2.png')}
im.update({k:cv2.imread(f'src/{k}.png') for k in range(4,12)})
C={'k_gf':(4,430,48,860,452),'k_cf':(5,429,3,865,440),'k_cs':(5,869,452,1243,792),'k_cr':(5,431,452,864,792),'k_pf':(6,445,3,858,434),'k_ps':(6,890,446,1250,776),'k_pr':(6,452,446,880,776),'k_kf':(7,452,3,870,440),'k_df':(8,448,3,880,450),'k_if':(9,477,3,813,424),'k_ir':(9,477,440,872,733),'k_jr':(11,474,443,840,771),'k_mr':(10,502,430,856,733),'k_mf':(10,496,10,820,408),
'g_front':(3,417,3,881,484),'g_prof':(3,901,3,1243,484),'g_raiva':(3,417,500,806,792),'g_scream':(3,827,500,1242,794),'d_port':(1,13,10,449,570),'d_scream':(1,928,534,1210,746),'d_neutro':(1,928,50,1210,277),'d_raiva':(1,928,293,1210,517),'d_aura':(1,587,768,1222,1263),'d_body':(1,470,42,689,745),
'n_body':(2,26,2,403,1238),'n_front':(2,420,2,836,533),'n_prof':(2,849,2,1238,533),'n_raiva':(2,420,551,836,963),'n_scream':(2,849,551,1238,963)}
net=ncnn.Net();net.opt.num_threads=1;p='dl/esr/models/realesrgan-x4plus-anime';net.load_param(p+'.param');net.load_model(p+'.bin')
def up(a,T=160,P=12):
  h,w=a.shape[:2];o=np.zeros((h*4,w*4,3),np.uint8);b=cv2.copyMakeBorder(a,P,P,P,P,cv2.BORDER_REFLECT)
  for y in range(0,h,T):
    for x in range(0,w,T):
      hh=min(T,h-y);ww=min(T,w-x);t=b[y:y+hh+2*P,x:x+ww+2*P,::-1].astype(np.float32)/255
      arr=np.ascontiguousarray(t.transpose(2,0,1));mt=ncnn.Mat(arr).clone();e=net.create_extractor();e.input('data',mt);_,r=e.extract('output')
      r=(np.array(r,copy=True).transpose(1,2,0)[:,:,::-1].clip(0,1)*255).astype(np.uint8)
      o[y*4:(y+hh)*4,x*4:(x+ww)*4]=r[P*4:(P+hh)*4,P*4:(P+ww)*4]
  return o
so=ort.SessionOptions();so.intra_op_num_threads=1;s=ort.InferenceSession('dl/isnet-anime.onnx',so);n=s.get_inputs()[0].name
def mask(a):
  h,w=a.shape[:2];S=1024;k=S/max(h,w);r=cv2.resize(a,(int(w*k),int(h*k)));c=np.zeros((S,S,3),np.float32)
  oy=(S-r.shape[0])//2;ox=(S-r.shape[1])//2;c[oy:oy+r.shape[0],ox:ox+r.shape[1]]=r[:,:,::-1]/255.-np.array([.485,.456,.406])
  m=s.run(None,{n:c.transpose(2,0,1)[None].astype(np.float32)})[0][0,0]
  m=(m-m.min())/(m.max()-m.min());return (cv2.resize(m[oy:oy+r.shape[0],ox:ox+r.shape[1]],(w,h),interpolation=cv2.INTER_CUBIC).clip(0,1)*255).astype(np.uint8)
import sys
for k in sys.argv[1:]:
  i,x0,y0,x1,y1=C[k]
  t=time.time();a=up(im[i][y0:y1,x0:x1]);m=mask(a);cv2.imwrite(f'work/{k}.png',a);cv2.imwrite(f'work/{k}_m.png',m);print(k,a.shape,round(time.time()-t,1),flush=True)
