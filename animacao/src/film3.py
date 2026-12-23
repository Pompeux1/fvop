import sys,os
from mg import *
B=.5
NAMEC=WH
def fog(im,t,k,col=f3(.9,.6,.45),y0=1250):
    f=np.exp(-((YY-y0)/330)**2)*sa(N3,XX*.16+t*30,YY*.3)*1.2;return screen(im,(f*k)[...,None]*col)
def ground(im,cx,cy,rx,ry,k=.7):return im*(1-k*np.exp(-(((XX-cx)/rx)**2+((YY-cy)/ry)**2)*1.6))[...,None]
def s1(u,d):   # de costas, encarando o estadio
    x=u/d;z=lerp(1.,1.13,ease(x));im=plate('goal',lerp(1.12,1.18,x),bl=5,dy=lerp(-40,-10,x),tint=.75);im=fog(im,u,.35)
    k=out((u-.5)/.35);
    if u>.5:
        im=text(im,'9',W/2-40,690,1250*1,BL,a=.14*k);im=text(im,'9',W/2-40+lerp(120,0,k),690,1250,BL*.7+.3,a=.8*k,outline=5,gl=BL)
    im=shards(im,u,BL,False,14,k=.9);P=place('back',485,800,1.10*z,W/2+20,1010+lerp(40,0,ease(x)),0,bwarp(u));c=duo(W/2-40,260);im=ground(im,W/2+20,1010+700*1.10*z,430,60)
    im=aura(im,P[...,3],c,u,lerp(.25,.95,ease((u-.4)/1.2)));im=comp(im,P,c,.9);im=screen(im,eyeglow(P,lerp(.3,2.6,ease((u-1.)/.5))));im=embers(im,u,BL,50,2);im=shards(im,u,BL,True,5)
    return im*ease(u/.35+.05)
EXY=lambda s,ox,oy,x,y,cx,cy:(ox+(x-cx)*s,oy+(y-cy)*s)
def s2(u,d):   # olhos abrem: verde, depois azul
    s=lerp(1.12,1.24,ease(u/d))+.10*math.exp(-max(u-.5,0)*7)*(u>=.5)+.10*math.exp(-max(u-1.,0)*7)*(u>=1.);sh=(6*math.sin(u*90)*math.exp(-max(u-1.,0)*6)*(u>1.),0)
    o=lerp(.0,.55,ease((u-.18)/.25))+.45*out((u-.48)/.12)
    def wf(X,Y):
        X,Y=hair(X,Y,u,530,900,330,700,9,3000);return lids(X,Y,o)
    cx,cy=532,930;ox,oy=W/2+sh[0],960;P=place('eyes',cx,cy,s,ox,oy,.02*math.sin(u),wf);im=np.zeros((H,W,3),np.float32)+f3(.05,.03,.02);im=comp(im,P,None,dark=lerp(.45,1.,ease(u/1.)))
    gg,gb=ss(.48,.56,u),ss(.98,1.05,u);m=ss(W/2-60,W/2+60,XX)[...,None];eg=eyeglow(P,1.);im=screen(im,eg*(m*(.12+gb*1.5)+(1-m)*(.12+gg*1.5)))
    for x,t0,c in((230,.5,GR),(835,1.,BL)):
        h=u-t0;p=EXY(s,ox,oy,x,945,cx,cy)
        if h>=0:
            fl=math.exp(-h*5);r=np.exp(-np.abs(YY-p[1])/(3+9*fl))*np.exp(-np.abs(XX-p[0])/(160+520*fl));im=screen(im,(r*(.35+fl))[...,None]*(c*.6+.4));im=screen(im,(np.exp(-np.hypot(XX-p[0],YY-p[1])/(60+240*fl))*(.15+.8*fl))[...,None]*c)
            sg=-1 if x<500 else 1;im=light(im,u,[(p,(W/2+sg*760,oy-250-150*sg)),(p,(W/2+sg*700,oy+420))],c,3+sg,.13,6,min(1,.45+fl),3)
    im=embers(im,u,duo(W/2),60,5,340);L=lerp(520,330,out(u/.4));
    if u>1.5:L=lerp(330,275,ease((u-1.5)/.35))
    b=(np.abs(YY-960)<960-L)[...,None];im=np.where(b,im,0);im=screen(im,(np.exp(-np.abs(np.abs(YY-960)-(960-L))/2.5)*(.8 if L>4 else 0))[...,None]*duo(W/2));return ca(im,9*math.exp(-abs(u-.5)*14)+9*math.exp(-abs(u-1.)*14))
def s3(u,d):   # arrancada
    x=u/d;ph=u*2*math.pi*2.;s=lerp(.66,1.10,ease(x)**1.2)*(1+.015*math.sin(ph*2));bob=26*math.sin(ph*2);ro=.035*math.sin(ph);sh=(8*math.sin(u*71),7*math.sin(u*83))
    im=plate('field',1.15+.25*x,rot=3*math.sin(ph*.5),bl=3,dx=sh[0],dy=60+sh[1],tint=.8);im=zoomblur(im,W/2,820,.32,9);c=duo(W/2,300);oy=lerp(980,1010,x)+bob+sh[1];ox=W/2+30*math.sin(ph)+sh[0]
    im=ground(im,ox-20,oy+690*s,330*s,60*s)
    P=place('run',540,800,s,ox,oy,ro,rwarp(u,ph));im=aura(im,P[...,3],c,u,1.05,1.15)
    for j,(dx,ds,cc) in enumerate(((-250,.86,GR),(250,.86,BL))):      # rastros-silhueta
        G=place('run',540,800,s*ds,ox+dx*(1+.3*x),oy-40,ro*-1.4,rwarp(u-.08,ph-1.2-j));im=aura(im,G[...,3],cc,u+j,.8);im=im*(1-G[...,3:4]*.92)+G[...,3:4]*cc*.05;im=screen(im,eyeglow(G,3.5)+eyeglow(G,1.)*4)
    im=comp(im,P,c,1.);im=screen(im,eyeglow(P,2.8));p=(ox,oy)
    im=light(im,u,[(p,(ox-620,oy-500)),(p,(ox+640,oy-420)),((ox-30,oy+600*s),(ox-560,oy+640*s)),((ox-30,oy+600*s),(ox+560,oy+660*s))],c,2,.17,5,.75);im=comp(im,P,c,1.);im=screen(im,eyeglow(P,2.8))
    l=radial(u,W/2,850,620,70,2);im=screen(im,l*.55*(c*.4+.6));e=zoomblur(im,W/2,850,.07);im=over(im,e,ss(420,900,np.hypot(XX-W/2,YY-880))[...,None]);return embers(im,u,BL,50,8,500,6,0)
def panel(ims,lines,k):
    pass
def s4(u,d):   # tela dividida diagonal
    k=out(u/.22);k2=out((u-.12)/.22);a=.32;s=1.42
    bk=lambda c,sd,t:streaks(np.zeros((H,W,3),np.float32)+c*.05,t,c,sd,34,-.31,.9,1.3)
    A=bk(GR,1,u);P=place('eyes',285,960,2.25*(1+.05*u),W/2+lerp(-900,0,k),480);A=comp(A,P,GR,.7);A=screen(A,eyeglow(P,1.6));g=(A@f3(.114,.587,.299))[...,None];A=over(A,g*(GR*.85+.15),.55);A=screen(A,eyeglow(P,1.))
    C=bk(BL,2,-u+9);P=place('eyes',785,960,2.25*(1+.05*u),W/2+lerp(900,0,k),1470);C=comp(C,P,BL,.7);g=(C@f3(.114,.587,.299))[...,None];C=over(C,g*(BL*.85+.15),.55);C=screen(C,eyeglow(P,1.8))
    M=plate('field',1.3,bl=8,tint=.5);M=streaks(M,u,WH,5,30,-.31,.6,2);R=place('run',560,330,1.9*(1+.06*u),W/2+lerp(300,0,k2),1000,.0,rwarp(u,u*12));M=aura(M,R[...,3],duo(W/2,300),u,.9);M=comp(M,R,duo(W/2,200),1.);M=screen(M,eyeglow(R,2.6))
    y1=700+(XX-W/2)*-a;h=lerp(0,1,k2);yt=960-265*h-(XX-W/2)*a;yb=960+265*h-(XX-W/2)*a;im=np.where((YY<960-(XX-W/2)*a)[...,None],A,C);m=((YY>yt)&(YY<yb))[...,None];im=np.where(m,M,im)
    for yy,c in((yt,GR),(yb,BL)):q=np.abs(YY-yy);im=im*(1-np.exp(-(q/16)**4)[...,None])+0;im=screen(im,(np.exp(-(q/6)**2)+.5*np.exp(-q/28))[...,None]*(c*.35+.65)*h)
    return ca(im,14*math.exp(-u*12))
def bx(u):     # bola do voleio: chega, impacto em u=1, vem na camera
    if u<1:
        q=1-u;return 912+260*q,800-1150*q-120*q*q,78-16*q
    h=u-1;w=h/1.0;return lerp(912,W/2,ease(w*1.4)),lerp(800,900,ease(w*1.4)),78+1500*max(0,(w-.10)/.9)**3.2+60*w
def s5(u,d):   # voleio de direita
    # u real: preparo 0-1 (camera lenta), impacto 1.0
    e=ease(u/1.);h=u-1;s=lerp(.78,.92,e)+(.08*out(h/.25) if h>0 else 0);ox,oy=W/2-70,lerp(1040,930,e);sh=(0,0)
    if h>=0:sh=(26*math.exp(-h*7)*math.sin(h*95),22*math.exp(-h*7)*math.cos(h*80))
    A=lambda v:lerp(.95,.72,ease(v/.6)) if v<.72 else lerp(.72,0,ease((v-.72)/.28)) if v<1 else -.10*math.exp(-(v-1)*4)*math.sin(min((v-1)*9,1.57))-.05*out((v-1)/.5)
    ang=A(u);bl=0 if -.05<h<.05 else abs(A(u+.017)-A(u-.017))*1.5;ls=lerp(.86,1.0,ease((u-.6)/.4));rot=lerp(-.16,.02,e)+(.05*out(h/.5) if h>0 else 0);c=duo(W/2-60,280)
    im=plate('side',lerp(1.15,1.3,e),rot=lerp(-5,3,e),bl=6,dx=lerp(70,-40,e)+sh[0],dy=sh[1]-60,tint=.62);im=shards(im,u*.6,BL,False,12,9)
    if u>.72:im=zoomblur(im,W/2+300,650,.16)
    P=volley(500,700,s,ox+sh[0],oy+sh[1],-rot,u,ang,ls,bl);im=aura(im,P[...,3],c,u,lerp(.55,1.15,e),1.1);x,y,R=bx(u)
    if u<1:im=screen(im,(np.exp(-np.hypot(XX-x,YY-y)/130)*.5*e)[...,None]*BL);im=light(im,u,[((x,y),(x-420,y-330)),((x,y),(x+280,y+380)),((ox,oy),(ox-560,oy+520))],c,7,.18,5,.3+.6*e)
    # arco do chute
    if .74<u<1.55:
        a1=A(u);a0=lerp(a1+1.25*ease((u-.74)/.2),a1,out(max(h,0)/.45));T=np.linspace(0,1,26);p0=np.array([455.,735.]);v=np.array([925-455.,600-735.])
        def pt(a,r):
            c_,s_=math.cos(a),math.sin(a);q=p0+r*np.array([c_*v[0]-s_*v[1],s_*v[0]+c_*v[1]]);q=(q-[500,700])*s;cr,sr=math.cos(-rot),math.sin(-rot);return [ox+sh[0]+cr*q[0]-sr*q[1],oy+sh[1]+sr*q[0]+cr*q[1]]
        an=[lerp(a0,a1,t) for t in T];Q=np.array([pt(a,1.10) for a in an]+[pt(a,1.10-.42*t**1.5) for a,t in zip(an[::-1],T[::-1])]);m=np.zeros((H,W),np.float32);cv2.fillPoly(m,[(np.clip(Q,-3000,4000)*4).astype(np.int32)],1.,cv2.LINE_AA,2);k=1 if h<0 else math.exp(-h*4);im=screen(im,(m[...,None]*.9+glow(m,BL,(10,40),(1.,1.)))*k)
    im=comp(im,P,c,1.05);im=screen(im,eyeglow(P,3.))
    if h>=0:
        px,py=bx(1.)[:2];im=screen(im,(np.exp(-((np.hypot(XX-px,(YY-py)*1.2)-1500*out(h/.6,2.5))/50)**2)*math.exp(-h*4))[...,None]*(BL*.5+.5));im=screen(im,(np.exp(-np.hypot(XX-px,YY-py)/(420*math.exp(-h*5)+1)))[...,None]*(BL*.4+.6));im=over(im,np.zeros_like(im),radial(u,x,y,R*1.2+240,80,4)*.75*math.exp(-h*1.2))
        for j in range(4):       # rastro na profundidade
            xx,yy,RR=bx(max(1,u-.05*(j+1)));im=screen(im,(np.exp(-(np.hypot(XX-xx,YY-yy)/max(RR,1))**4)*.28*(1-j*.2))[...,None]*BL)
    im=ball(im,x,y,R,(u*9,u*6,u*3));i=int(round(h*30))
    if h>.35:im=zoomblur(im,x,y,.10*ease((h-.35)/.4))
    if i==-1 or i==0:
        im=np.zeros_like(im)+(1 if i==0 else 0);im=text(im,'',0,0,10) if 0 else im;m=P[...,3:4];im=over(im,(WH if i<0 else WH*0)+0*im,m);im=over(im,np.zeros_like(im)+(1 if i<0 else 0),(np.hypot(XX-x,YY-y)<R*1.1)[...,None]*1.);l=radial(u,x,y,190,110,6,.02);im=np.abs(im-l*(1-m)*(np.hypot(XX-x,YY-y)>R*1.3)[...,None])
    if i in(1,3):im=neg(im,.40);im=np.where(im>.5,1.,0.).astype(np.float32) if i==1 else 1-im
    return ca(im,16*math.exp(-abs(h)*10) if i>3 else 0)
def s6(u,d):   # bola engole a tela e estilhaca
    x=u/d;im=np.zeros((H,W,3),np.float32)
    im=ball(im,W/2,900,1650+500*x,(18+u*2,12+u*2,6),BL);im=zoomblur(im,W/2,900,.15);r=np.random.default_rng(5);l=np.zeros((H,W),np.float32)
    for a in np.linspace(0,6.28,15)[:-1]:bolt(l,(W/2,900),(W/2+1500*math.cos(a+r.normal(0,.12)),900+1500*math.sin(a+r.normal(0,.12))),r,.07,9,6)
    for q in(180,400,700):
        P=np.array([[W/2+q*(1+.25*r.normal())*math.cos(a),900+q*(1+.25*r.normal())*math.sin(a)] for a in np.linspace(0,6.28,15)]);cv2.polylines(l,[P.astype(np.int32)],False,.8,3,cv2.LINE_AA)
    m=np.hypot(XX-W/2,YY-900)<2600*out(u/.12,2);im=screen(im,(l*m)[...,None]+glow(l*m,BL,(14,),(1.,)));return screen(im,WH*max(0,(x-.55)/.45)**1.5)
def s7(u,d):   # retrato vivo
    x=u/d;yaw=math.sin(u*1.15-.7);o=1.
    for b in(1.55,):o=min(o,1-math.sin(math.pi*min(max((u-b)/.22,0),1)))
    im=plate('goal',1.35+.05*x,bl=16,dx=-yaw*46,dy=-60,tint=.62);im=fog(im,u,.35);z=1.13+.05*out(u/.4)+.03*x
    q=np.hypot(XX-W/2+yaw*20,YY-760);im=screen(im,(np.exp(-((q-430)/7)**2)*.9+np.exp(-np.abs(q-430)/38)*.5)[...,None]*duo(W/2,200)*out((u-.1)/.4));im=shards(im,u,BL,False,20,11);c=duo(W/2,170)
    P=place('face',512,760,z*1.02,W/2+yaw*8,880,.012*math.sin(u*1.3),fwarp(u,yaw,.5*math.sin(u*.9),o));im=aura(im,P[...,3],c,u,.8);im=comp(im,P,c,.95);pw=.8+.35*math.sin(u*5)+2.2*math.exp(-u*4)+1.6*math.exp(-max(u-2.02,0)*5)*(u>2.02);im=screen(im,eyeglow(P,pw*(o>.3)))
    for sg,t0,cl in((-1,0,GR),(1,.0,BL)):
        p=(W/2+yaw*-34+sg*100*z*1.02,880-63*z);k=.45*(.5+.5*math.sin(u*7+sg))+.9*math.exp(-max(u-2.02,0)*4)*(u>2.02);im=light(im,u,[(p,(p[0]+sg*330,p[1]-60-60*math.sin(int(u*15))))],cl,20+sg,.15,4,k,2)
    im=im*(1-.86*ss(1250,1800,YY)[...,None]);k=out((u-.5)/.3)
    if u>.5:
        im=text(im,'AKARI',W/2+lerp(-300,0,k),1475,215,WH,a=k,gl=BL*.45,shear=.12);im=text(im,'CHIBIAKA',W/2+lerp(300,0,k),1668,132,WH,a=k,outline=3,sp=10,shear=.12)
        im=im*(1-0);w=int(420*out((u-.7)/.4));l=np.zeros((H,W),np.float32);l[1755:1759,W//2-w:W//2+w]=1;im=screen(im,l[...,None]*duo(W/2,200)+glow(l,duo(W/2,200),(8,),(1.5,)));im=text(im,'ATACANTE  •  9',W/2,1805,50,f3(.9,.9,.9),'dl/barlow.ttf',out((u-.8)/.4),sp=6)
    im=embers(im,u,BL,55,12,200);im=shards(im,u,BL,True,6,13);return im*min(1,(d-u)/.3)
SH=[(s1,2.),(s2,2.),(s3,1.5),(s4,1.),(s5,2.),(s6,.5),(s7,3.)];T=[0]
for _,d in SH:T.append(T[-1]+d)
NF=round(T[-1]*30);CUT=[(2.,.10),(4.,.16),(5.5,.06),(6.5,.13),(9.,.0)]
def frame(i):
    t=i/30;k=max(j for j in range(len(SH)) if T[j]<=t+1e-6);im=np.clip(SH[k][0](t-T[k],SH[k][1]),0,1).astype(np.float32)
    for c,w in CUT:
        if w and abs(t-c+.001)<w:
            q=(1-abs(t-c)/w);im=glitch(im,t,q*.9,int(c*10))
            if 0<=t-c<.03:im=1-im*.9
    if k in(2,3,4):   # pulso na batida
        im=screen(im,WH*.10*math.exp(-((t%.5)*14)))
    if k==6:im=screen(im,WH*math.exp(-(t-T[6])*9))
    if not(k==4 and -1<=round((t-T[4]-1)*30)<=3):im=grade(im,i)
    return (np.clip(np.nan_to_num(im),0,1)*255).astype(np.uint8)
if __name__=='__main__':
    a=sys.argv;os.makedirs('fr4',exist_ok=True)
    if a[1]=='prev':
        for s in a[2:]:k,u=s.split(':');i=round((T[int(k)-1]+float(u))*30);cv2.imwrite(f'fr4/p{i:04d}.jpg',cv2.resize(frame(i),(540,960),interpolation=cv2.INTER_AREA))
    else:
        for i in range(NF):
            o=f'fr4/f{i:04d}.jpg'
            try:os.close(os.open(o+'.lk',os.O_CREAT|os.O_EXCL))
            except FileExistsError:continue
            cv2.imwrite(o,frame(i),[1,96])
