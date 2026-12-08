# Builds a Web-Mercator world basemap (z4 = 4096x4096) with hillshade, dark ocean.
import numpy as np, math, shapefile
from PIL import Image, ImageDraw, ImageFilter
S='/tmp/claude-0/s/360893055023/scratchpad'
Z=4; N=2**Z; T=256; W=N*T
import os
if os.path.exists(f'{S}/build/elev.npy'):
    elev=np.load(f'{S}/build/elev.npy'); N=0
else:
    elev=np.zeros((W,W),np.float32)
for x in range(N):
    for y in range(N):
        a=np.asarray(Image.open(f'{S}/data/tiles/{Z}-{x}-{y}.png').convert('RGB')).astype(np.float32)
        elev[y*T:(y+1)*T,x*T:(x+1)*T]=a[...,0]*256+a[...,1]+a[...,2]/256-32768
np.save(f'{S}/build/elev.npy',elev)
def proj(lon,lat):
    lat=max(min(lat,85.05),-85.05)
    x=(lon+180)/360*W
    y=(1-math.log(math.tan(math.radians(lat))+1/math.cos(math.radians(lat)))/math.pi)/2*W
    return x,y
# land mask from Natural Earth
mask=Image.new('L',(W,W),0); d=ImageDraw.Draw(mask)
sf=shapefile.Reader(f'{S}/data/ne/ne_50m_land.shp')
for sh in sf.shapes():
    pts=sh.points; parts=list(sh.parts)+[len(pts)]
    for i in range(len(parts)-1):
        d.polygon([proj(*p) for p in pts[parts[i]:parts[i+1]]],fill=255)
lk=shapefile.Reader(f'{S}/data/ne/ne_50m_lakes.shp')
for sh in lk.shapes():
    pts=sh.points; parts=list(sh.parts)+[len(pts)]
    for i in range(len(parts)-1):
        d.polygon([proj(*p) for p in pts[parts[i]:parts[i+1]]],fill=0)
m=np.asarray(mask.filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32)/255
# hillshade: account for mercator scale (pixel size shrinks with latitude)
e=np.clip(elev,0,None)
rows=np.arange(W)+0.5
lat=np.degrees(np.arctan(np.sinh(np.pi*(1-2*rows/W))))
px_m=40075016/W*np.cos(np.radians(lat))  # meters per pixel
gy,gx=np.gradient(e)
gx=gx/px_m[:,None]; gy=gy/px_m[:,None]
ex=22.0  # vertical exaggeration
gx*=ex; gy*=ex
az,alt=math.radians(315),math.radians(40)
slope=np.arctan(np.hypot(gx,gy)); aspect=np.arctan2(-gx,gy)
hs=np.sin(alt)*np.cos(slope)+np.cos(alt)*np.sin(slope)*np.cos(az-aspect)
hs=np.clip(hs,0,1)
flat=np.sin(alt)
land=np.clip(0.46+1.05*(hs-flat)+0.10*np.clip(e/2500,0,1),0.08,0.95)
land=land*np.array([0.86,0.855,0.84]).reshape(1,1,3).transpose(2,0,1)[:, :, :].reshape(3,1,1) if False else land
L=land[...,None]*np.array([221,217,208],np.float32)/255*255
ocean=np.zeros_like(L); ocean[...]=np.array([11,13,16],np.float32)
# subtle bathymetry glow near coasts
dep=np.clip(-elev/5000,0,1)
ocean=ocean+ (1-dep)[...,None]*np.array([8,10,13],np.float32)
img=L*m[...,None]+ocean*(1-m[...,None])
Image.fromarray(np.clip(img,0,255).astype(np.uint8)).save(f'{S}/build/basemap.png')
Image.fromarray((m*255).astype(np.uint8)).save(f'{S}/build/landmask.png')
print('done',W)
