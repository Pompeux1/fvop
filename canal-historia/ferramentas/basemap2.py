import numpy as np, math, shapefile, sys
from PIL import Image, ImageDraw, ImageFilter
S='/tmp/claude-0/s/360893055023/scratchpad'
def build(Z,xs,ys,tiledir,out,ex):
    T=256; nx=len(xs); ny=len(ys); Wg=(2**Z)*T
    elev=np.zeros((ny*T,nx*T),np.float32)
    for i,x in enumerate(xs):
        for j,y in enumerate(ys):
            a=np.asarray(Image.open(f'{tiledir}/{Z}-{x}-{y}.png').convert('RGB')).astype(np.float32)
            elev[j*T:(j+1)*T,i*T:(i+1)*T]=a[...,0]*256+a[...,1]+a[...,2]/256-32768
    ox,oy=xs[0]*T,ys[0]*T
    def proj(lon,lat):
        lat=max(min(lat,85.05),-85.05)
        return (lon+180)/360*Wg-ox,(1-math.log(math.tan(math.radians(lat))+1/math.cos(math.radians(lat)))/math.pi)/2*Wg-oy
    H,Wd=elev.shape
    mask=Image.new('L',(Wd,H),0); d=ImageDraw.Draw(mask)
    for fn,val in (('ne_50m_land',255),('ne_50m_lakes',0)):
        for sh in shapefile.Reader(f'{S}/data/ne/{fn}.shp').shapes():
            pts=sh.points; parts=list(sh.parts)+[len(pts)]
            for k in range(len(parts)-1):
                d.polygon([proj(*p) for p in pts[parts[k]:parts[k+1]]],fill=val)
    m=np.asarray(mask.filter(ImageFilter.GaussianBlur(0.8*Wd/4096+0.5))).astype(np.float32)/255
    e=np.clip(elev,0,None)
    rows=np.arange(H)+0.5+oy
    lat=np.degrees(np.arctan(np.sinh(np.pi*(1-2*rows/Wg))))
    px_m=40075016/Wg*np.cos(np.radians(lat))
    gy,gx=np.gradient(e); gx=gx/px_m[:,None]*ex; gy=gy/px_m[:,None]*ex
    az,alt=math.radians(315),math.radians(40)
    slope=np.arctan(np.hypot(gx,gy)); aspect=np.arctan2(-gx,gy)
    hs=np.clip(np.sin(alt)*np.cos(slope)+np.cos(alt)*np.sin(slope)*np.cos(az-aspect),0,1)
    land=np.clip(0.46+1.05*(hs-np.sin(alt))+0.10*np.clip(e/2500,0,1),0.08,0.95)
    L=land[...,None]*np.array([221,217,208],np.float32)
    dep=np.clip(-elev/5000,0,1)
    ocean=np.array([11,13,16],np.float32)+(1-dep)[...,None]*np.array([8,10,13],np.float32)
    img=L*m[...,None]+ocean*(1-m[...,None])
    Image.fromarray(np.clip(img,0,255).astype(np.uint8)).save(f'{S}/build/{out}.png')
    Image.fromarray((m*255).astype(np.uint8)).save(f'{S}/build/{out}_mask.png')
    print(out,Wd,H,'offset',ox,oy)
build(7,list(range(71,89)),list(range(34,48)),f'{S}/data/tiles7','detail7',ex=5.0)
