// teste vertical: Diego poe a bola, cobra; Ivar defende
let B={};
function prep(){B.a=estadio(1500,2100,1130,3);B.gol=estadio(1500,2100,1240,21,1.5,[[.12,.05],[.86,.05]]);
 const f=(src,b)=>{const o=cv(src.width,src.height),c=o.getContext('2d');c.filter=`blur(${b}px)`;c.drawImage(src,0,0);return o};B.ab=f(B.a,9);B.golb=f(B.gol,5)}
const EN=n=>u=>{const v=VO[n],i=Math.floor(u*30);return u<0||i>=v.length?0:v[i]};
function cam(c,z,x=0,y=0,r=0,sh=0,t=0){const q=rng(Math.floor(t*30)*7+3);c.translate(W/2+(q()-.5)*sh,H/2+(q()-.5)*sh);c.rotate(r);c.scale(z,z);c.translate(-W/2-x,-H/2-y)}
function sombra(c,x,y,w,a=.5){c.save();c.fillStyle=`rgba(6,8,36,${a})`;c.filter='blur(6px)';c.beginPath();c.ellipse(x,y,w,w*.17,0,0,TAU);c.fill();c.restore()}
const blink=t=>{const k=t%2.3;return k>2.15?1:0};
// s1: Diego coloca a bola
function s1(c,u){const z=lerp(1.02,1.12,ease(u/2.3));c.save();cam(c,z,lerp(-30,20,u/2.3),lerp(40,90,ease(u/1.2)));c.drawImage(B.a,-250-u*14,-100);
 const gy=1400,X=600;const hold={p:[0,-336],ln:.05,hd:.06,fN:[-34,-18],fF:[46,-18],aN:0,qN:[-.06,.12],qF:[.10,.16]},
 step={...hold,p:[22,-318],ln:.22,hd:.12,fN:[-60,-18],fF:[96,-18]},down={...hold,p:[-22,-172],ln:.94,hd:-.20,fN:[-118,-18],fF:[78,-18],aN:.55,qN:[.55,.25],qF:[.75,.25]},
 up={...hold,p:[0,-340],ln:-.02,hd:0,fN:[-50,-18],fF:[44,-18]};
 const P=keys([[0,hold],[.30,step],[.86,down],[1.16,down],[1.72,up],[2.3,{...up,p:[0,-335]}]],u);const pl=1.0,GB=[172,-46];
 // a bola guia as maos ate tocar o chao
 const bl=k=>[lerp(112,GB[0],ease(k)),lerp(-405,GB[1],ease(k))+0],BL=bl(cl((u-.22)/(pl-.22)));
 const maos=(Q,ch,sN,sF)=>{const solta=ease((u-pl-.08)/.42),g=(s,d,o)=>{const B=[BL[0]+o[0],BL[1]+o[1]],L=Math.hypot(s[0]-B[0],s[1]-B[1]);return[B[0]+(s[0]-B[0])/L*d-ch[0],B[1]+(s[1]-B[1])/L*d-ch[1]]};const a=g(sN,44,[-10,8]),b=g(sF,56,[16,-6]);Q.hN=[0,1].map(i=>lerp(a[i],Q.hN[i],solta));Q.hF=[0,1].map(i=>lerp(b[i],Q.hF[i],solta));Q.al=lerp(1.12,1,solta)};
 sombra(c,X,gy+8,170);const b0=u<pl?null:[X-GB[0],gy-46];
 if(u>pl)sombra(c,X-GB[0],gy+6,58,.55);
 if(u>1.2)chamas(c,X,gy-40,300,760,'#ff2d86',u,18,.55*cl((u-1.2)/.5));
 ator(c,l=>{l.save();l.translate(X,gy);l.scale(-1,1);corpo(l,'diego',P,{br:.75,blink:blink(u+1.2),look:[.25,u<1.4?.55:0],sway:.05*Math.sin(u*5)},{flip:1,maos,mid:q=>{if(u<pl)bola(q,BL[0],BL[1],46,.4-BL[1]*.002)}});l.restore()},{amb:'rgba(30,40,130,.20)',grad:[700,1450,'rgba(10,10,60,.45)'],rim:u>1.2?'#ffa8d2':'#a8f0ff',aura:'#ff2d86',ak:cl((u-1.1)/.5)*.9,t:u,rd:[8,7]});
 if(b0){const k=Math.max(0,1-(u-pl)/.14);bola(c,b0[0],b0[1]-k*26,46,.4);aneis(c,b0[0],b0[1]+30,(u-pl)*1.1,'#ff9ccb',2);lascas(c,b0[0],b0[1]+36,(u-pl)*1.3,12,['#2fa58c','#8af0c4','#1c6f66'],420,900,4)}
 c.restore();poeira(c,u);vinh(c,.75);
 const k=back((u-.12)/.3),x=lerp(-520,70,k);c.save();c.translate(x,215);cx(c,0,0,430,150,26,'#fffaf0',INK,9);cx(c,0,0,150,150,26,'#ffd23f',INK,9);txt(c,'!',75,80,104,'#1a1026',{lw:0});txt(c,'FALTA',178,54,52,'#1a1026',{lw:0,al:'left'});txt(c,'PRO OLIMPIA',180,104,30,'#c81a5a',{lw:0,al:'left'});c.restore();
 leg(c,'CAMISA *DEZ*|NA BOLA',1.1<u?u-1.1:-1,1.15)}
// s2: rosto do Diego
function s2(c,u){const z=lerp(1.0,1.16,ease(u/2)),g=c.createLinearGradient(0,0,0,H);g.addColorStop(0,'#2a0730');g.addColorStop(.55,'#a00f5c');g.addColorStop(1,'#3a0838');c.fillStyle=g;c.fillRect(0,0,W,H);c.save();cam(c,z,0,0,lerp(-.03,.02,u/2),u>1.15&&u<1.4?16:0,u);
 radial(c,W/2,860,u,46,'#ff7fbf',.42,430);chamas(c,W/2,1650,1250,1500,'#ff3d93',u*.8,34,.6);
 ator(c,l=>{l.save();l.translate(W/2,870);l.scale(3.55,3.55);
  const C=CH.diego,n=caps([0,70],[0,170],37,46);part(l,n,C.trim,{lw:7,sh:[14,0]});const s=new Path2D();s.moveTo(-190,330);s.quadraticCurveTo(-186,176,-120,158);s.quadraticCurveTo(-50,140,-38,128);s.quadraticCurveTo(0,176,38,128);s.quadraticCurveTo(50,140,120,158);s.quadraticCurveTo(186,176,190,330);s.closePath();part(l,s,C.shirt,{lw:7,sh:[24,-6],in:q=>{q.fillStyle=C.trim;q.fillRect(-220,232,440,60);q.strokeStyle=C.trim;q.lineWidth=11;q.beginPath();q.moveTo(-50,132);q.quadraticCurveTo(0,196,50,132);q.stroke();q.strokeStyle='rgba(60,40,90,.4)';q.lineWidth=4;for(const s of[-1,1]){q.beginPath();q.moveTo(s*120,170);q.lineTo(s*98,222);q.stroke()}}});
  l.rotate(.05*Math.sin(u*1.4)-.03);l.translate(0,2*Math.sin(u*3));cabeca(l,'diego',{br:lerp(.55,1,ease((u-1)/.2)),mouth:EN('diego1')(u-.1),mt:'smirk',look:[-.05,0],blink:u>.72&&u<.86?1:0,sway:.10*Math.sin(u*4.2)});l.restore()},{amb:'rgba(110,8,80,.10)',grad:[1000,1900,'rgba(50,0,60,.65)'],rim:'#ffb8da',rd:[-12,9],aura:'#ff2d86',ak:.8,t:u});
 if(u>1.15){const k=(u-1.15);c.save();c.globalCompositeOperation='screen';for(const s of[-1,1]){const X=W/2+s*146,Y=876,L=520*Math.exp(-k*3);const q=c.createLinearGradient(X-L,0,X+L,0);q.addColorStop(0,'rgba(255,90,170,0)');q.addColorStop(.5,`rgba(255,225,240,${Math.exp(-k*2.4)})`);q.addColorStop(1,'rgba(255,90,170,0)');c.fillStyle=q;c.fillRect(X-L,Y-5,L*2,10)}c.restore()}
 c.restore();poeira(c,u*2,60,'255,170,215');vinh(c,.7);leg(c,'ESSA *BOLA*...',u-.1,.95,1560);leg(c,'É *MINHA*',u-1.18,.8,1560)}
// s3: corrida e chute (perna esquerda perto da camera)
const RUN=f=>{const a=f*TAU,s=Math.sin(a),k=Math.cos(a);return{p:[0,-326-10*Math.abs(k)],ln:.26,hd:-.10,fN:[s*135-(k>0?30*k:0),-18-Math.max(0,k)*125],fF:[-s*135-(k<0?-30*k:0),-18-Math.max(0,-k)*125],aN:lerp(-.15,1.0,Math.max(0,k)),aF:lerp(-.15,1.0,Math.max(0,-k)),qN:[-s*.82-.22,1.42-s*.12],qF:[s*.82-.22,1.42+s*.12]}};
function s3(c,u){const KT=1.25;let im=u-KT;const hs=im>0&&im<.10?0:im;const pan=u<KT?u*520:KT*520+Math.max(0,im)*140,z=lerp(1.0,1.10,ease(u/KT))+(im>0?.10*Math.exp(-im*6):0);c.save();cam(c,z,0,70,0,im>0?38*Math.exp(-im*7):0,u);
 c.save();c.translate((pan*1.0)-900,0);c.drawImage(B.ab,-250,-100);c.save();c.translate(2700,0);c.scale(-1,1);c.drawImage(B.ab,0,-100);c.restore();c.restore();vento(c,u,20,1,.5,350,1350);
 const gy=1400,bx=290;const X=u<KT?lerp(1010,470,u/KT):470-Math.max(0,im)*40;const bX=lerp(-330,bx,cl(u/KT));
 const pre={p:[0,-322],ln:-.20,hd:.16,fN:[-150,-150],fF:[66,-18],aN:1.1,aF:0,qN:[-.75,.55],qF:[1.45,.45]},hit={p:[10,-330],ln:-.34,hd:.34,fN:[196,-40],fF:[26,-18],aN:-.25,aF:0,qN:[-1.15,.35],qF:[.75,.95]},fol={p:[34,-342],ln:-.42,hd:.40,fN:[262,-296],fF:[30,-22],aN:-1.0,aF:.2,qN:[-1.35,.30],qF:[.35,1.1]};
 const P=u<.86?RUN(u*2.3+.1):keys([[.86,RUN(.86*2.3+.1)],[1.05,pre,ease],[KT,hit,inn],[KT+.09,hit],[KT+.24,fol,out],[2.,fol]],u);
 sombra(c,X,gy+8,165);chamas(c,X+30,gy-60,330,820,'#ff2d86',u*1.6,18,.6);
 if(im<0)sombra(c,bX,gy+6,56,.55);
 ator(c,l=>{l.save();l.translate(X,gy);l.scale(-1,1);corpo(l,'diego',P,{br:.95,look:[.3,.2],mouth:im>0?.7:0,sway:-.22+.06*Math.sin(u*20)},{flip:1});l.restore()},{amb:'rgba(30,40,130,.18)',grad:[700,1450,'rgba(10,10,60,.4)'],rim:'#ffa8d2',aura:'#ff2d86',ak:1,t:u,rd:[8,7]});
 if(im<.09){const k=im>0?1:0;bola(c,bX,gy-46,46*(1-.12*k),bX*.02)}
 if(im>=0){if(im<.17)estrela(c,bx+24,gy-52,lerp(150,300,im/.17),u*2,'#ff5aa5','#fff6d8');aneis(c,bx+20,gy-52,im*1.5,'#fff',3);lascas(c,bx+30,gy-20,im*1.1,26,['#2fa58c','#8af0c4','#ff7ab5','#1c6f66'],1100,1500,7);if(im>.09){const v=im-.09;c.save();c.globalCompositeOperation='screen';const g=c.createLinearGradient(bx-v*3600,0,bx,0);g.addColorStop(0,'rgba(255,240,250,1)');g.addColorStop(1,'rgba(255,45,134,0)');c.fillStyle=g;c.beginPath();c.moveTo(bx,gy-60);c.lineTo(bx-v*3600,gy-110-v*260);c.lineTo(bx-v*3600,gy-30-v*260);c.fill();c.restore();bola(c,bx-v*3600,gy-70-v*260,46,v*30)}}
 c.restore();vinh(c,.7);if(im>0&&im<.06){c.fillStyle='rgba(255,255,255,.75)';c.fillRect(0,0,W,H)}
 // medidor de forca
 const f=cl((u-.15)/1.05),a=cl(u/.15),X0=W/2,Y0=215;c.save();c.globalAlpha=a;const k=im>0?1+.25*Math.exp(-im*8):1;c.translate(X0,Y0);c.scale(k,k);c.beginPath();c.arc(0,0,128,0,TAU);c.fillStyle='rgba(16,8,34,.88)';c.fill();c.lineWidth=22;c.strokeStyle='rgba(255,255,255,.16)';c.beginPath();c.arc(0,0,112,0,TAU);c.stroke();c.lineCap='round';c.strokeStyle=f>.8?'#ff3d6e':f>.5?'#ffd23f':'#5fe0c0';c.beginPath();c.arc(0,0,112,-Math.PI/2,-Math.PI/2+TAU*inn(f)*.999+.01);c.stroke();txt(c,String(Math.round(inn(f)*100)),0,-12,92,'#fff',{lw:0});txt(c,'FORÇA',0,54,30,'#ffd23f',{lw:0});c.restore();
 leg(c,'DIEGO *BATEU*',u-1.2,.6)}
// s4: a bola viaja
function s4(c,u){const d=.6,k=u/d;c.save();cam(c,lerp(1.0,1.34,inn(k)*.6+k*.4),0,0,.05*Math.sin(u*9),10,u);c.drawImage(B.golb,-210,-180);golzinho(c,590,1130,.72,u);
 radial(c,540,880,u,54,'#d8f6ff',.42,300);c.restore();
 const x=lerp(300,345,ease(k)),y=lerp(1330,1010,out(k)),r=lerp(340,120,out(k));c.save();c.globalCompositeOperation='screen';const g=c.createRadialGradient(x,y,r*.6,x,y,r*2.1);g.addColorStop(0,'rgba(255,60,150,.9)');g.addColorStop(1,'rgba(255,40,130,0)');c.fillStyle=g;c.fillRect(0,0,W,H);for(let i=1;i<9;i++){c.globalAlpha=.32*(1-i/9);c.fillStyle='#ff4f9e';c.beginPath();c.arc(lerp(x,180,i*.11),lerp(y,1900,i*.12),r*(1+i*.13),0,TAU);c.fill()}c.restore();bola(c,x,y,r,u*22,u*9);vinh(c,.7);
 const v=Math.round(lerp(60,118,out(k)));cx(c,W/2-210,250,420,150,30,'rgba(16,8,34,.88)','#ff5aa5',7);txt(c,v+' KM/H',W/2,327,72,'#fff',{lw:0});leg(c,'DIEGO *BATEU*',u+.6,1.1)}
function golzinho(c,x,y,s,u){c.save();c.translate(x,y);c.scale(s,s);gol(c,0);ator(c,l=>{l.save();l.scale(.62,.62);corpo(l,'ivar',GUARDA(u),{br:.9,look:[0,.1]});l.restore()},{amb:'rgba(20,40,140,.25)',rim:'#8fd0ff',rd:[4,4]});c.restore()}
const GUARDA=u=>({front:1,p:[0,-268+8*Math.sin(u*9)],ln:0,hd:0,fN:[-112,-22],fF:[112,-22],kN:1,kF:-1,qN:[1.0+.05*Math.sin(u*9),-.55],qF:[1.0+.05*Math.sin(u*9),-.55],al:1,oN:1,oF:1});
function gol(c,off=0,w=920,h=640,seg=1){const a=-w/2-(-off)*0;c.save();c.translate(off,0);const x0=-w/2,x1=w/2,y0=-h;c.lineCap='round';
 // rede com fundo
 const bx=(f)=>lerp(x0*.86,x1*.86,f),by=f=>lerp(y0*.80,-26,f);c.strokeStyle='rgba(225,240,255,.40)';c.lineWidth=3.2;for(let i=0;i<=22;i++){c.beginPath();c.moveTo(lerp(x0,x1,i/22),y0);c.quadraticCurveTo(bx(i/22),y0*.86,bx(i/22),y0*.80);c.lineTo(bx(i/22),-26);c.stroke()}for(let j=0;j<=14;j++){c.beginPath();c.moveTo(x0,lerp(y0,0,j/14));c.lineTo(bx(0),by(j/14));c.lineTo(bx(1),by(j/14));c.lineTo(x1,lerp(y0,0,j/14));c.stroke()}
 for(const[p,q]of[[[x0,0],[x0,y0]],[[x1,0],[x1,y0]],[[x0,y0],[x1,y0]]]){c.strokeStyle=INK;c.lineWidth=38;c.beginPath();c.moveTo(...p);c.lineTo(...q);c.stroke()}for(const[p,q]of[[[x0,0],[x0,y0]],[[x1,0],[x1,y0]],[[x0,y0],[x1,y0]]]){c.strokeStyle='#f3f0f8';c.lineWidth=26;c.beginPath();c.moveTo(...p);c.lineTo(...q);c.stroke();c.strokeStyle='rgba(110,120,190,.55)';c.lineWidth=8;c.beginPath();c.moveTo(p[0]-8,p[1]+(p[1]===q[1]?9:0));c.lineTo(q[0]-8,q[1]+(p[1]===q[1]?9:0));c.stroke()}c.restore()}
// s5: a defesa
function s5(c,u){const CT=.42,im=u-CT,slow=im>0?im:0;c.save();cam(c,lerp(1.02,1.10,ease(u/2))+(im>0?.12*Math.exp(-im*5):0),lerp(60,0,ease(u/.5)),0,lerp(0,-.03,ease(u/.5)),im>0?44*Math.exp(-im*6):0,u);
 c.drawImage(B.gol,-210,-60);const gy=1330;c.save();c.translate(600,gy-60);gol(c,0,1130,850);c.restore();if(im<.5)vento(c,u,12,-1,.35,500,1300);
 const T=[165,735]; // contato
 const k=out(cl(u/CT)),fall=im>0?ease((im-.22)/.62):0;const gx=lerp(740,640,k)+lerp(0,75,fall),gY=lerp(gy-300,gy-288,k)+lerp(0,232,fall),rot=lerp(0,-1.0,k)+lerp(0,-.52,fall);
 const fly={front:1,p:[0,-330],ln:-.10,hd:.30,fN:[-60,-60],fF:[120,-20],kN:-1,kF:-1,aN:.4,aF:.5,qN:[2.93,.56],qF:[2.95,.54],al:1.42,oN:1,oF:1};
 const P=keys([[0,GUARDA(0)],[.10,{...GUARDA(0),p:[-20,-220]},ease],[CT,fly,out],[2.5,{...fly,fN:[-40,-90],fF:[90,-60],qN:[2.88,.36],qF:[2.80,.30]}]],u);
 sombra(c,gx-120*k,gy+14,190,.5);chamas(c,gx-60,gy-60,420,800,'#2a7bff',u*1.4,18,.6);
 const B0=[330,1750],bk=cl(u/CT);
 ator(c,l=>{l.save();l.translate(gx,gY);l.rotate(rot);l.scale(1.12,1.12);l.translate(-P.p[0],-P.p[1]);corpo(l,'ivar',P,{br:1,look:[-.5,-.25],mouth:im>-.1&&im<.9?1:.15,sway:-.18*k*(1-fall)},{back:im>-.24});l.restore()},{amb:'rgba(20,40,150,.12)',grad:[900,1450,'rgba(8,10,60,.35)'],rim:'#a4dcff',aura:'#2a6bff',ak:1,t:u,rd:[-8,7]});
 if(im<0){const x=lerp(B0[0],T[0],out(bk)),y=lerp(B0[1],T[1],bk)-120*Math.sin(bk*Math.PI);for(let i=7;i>0;i--){const q=cl(bk-i*.045);c.globalAlpha=.30*(1-i/8);c.fillStyle='#ff5aa5';c.beginPath();c.arc(lerp(B0[0],T[0],out(q)),lerp(B0[1],T[1],q)-120*Math.sin(q*Math.PI),lerp(150,62,q),0,TAU);c.fill()}c.globalAlpha=1;bola(c,x,y,lerp(150,62,bk),u*20)}
 else{const v=Math.max(0,im-.10);if(im<.20)estrela(c,T[0],T[1],lerp(190,350,im/.2),u*3,'#4aa8ff','#ffffff');aneis(c,T[0],T[1],im*1.2,'#d8f2ff',3);lascas(c,T[0],T[1],im*.9,30,['#4aa8ff','#d8f2ff','#ff7ab5'],1300,1100,5);bola(c,T[0]-v*560,T[1]-v*1500+v*v*900,62+v*60,u*20)}
 if(fall>.75)lascas(c,gx-60,gy,(im-.70)*1.1,16,['#2fa58c','#8af0c4','#1c6f66'],600,1300,8);
 c.restore();vinh(c,.65);if(im>0&&im<.05){c.fillStyle='rgba(235,248,255,.7)';c.fillRect(0,0,W,H)}
 if(im>0)txt(c,'DEFENDEU!',W/2,330,lerp(122,130,cl(im)),'#5cc4ff',{k:lerp(2.2,1,back(im/.22)),lw:34,r:-.05,gl:'#2a6bff'});
 leg(c,'DIEGO *BATEU*',u+1.2,1.5);leg(c,'*IVAR* ERIKSSON',u-.78,1.2,1560)}
// s6: rosto do Ivar
function s6(c,u){const d=3.3,z=lerp(1.0,1.14,ease(u/d)),g=c.createLinearGradient(0,0,0,H);g.addColorStop(0,'#060a2e');g.addColorStop(.55,'#1446b4');g.addColorStop(1,'#070c36');c.fillStyle=g;c.fillRect(0,0,W,H);c.save();cam(c,z,0,0,lerp(.025,-.02,u/d),u>1.42&&u<1.65?14:0,u);
 c.save();c.globalAlpha=.35;c.drawImage(B.golb,-210,-160);c.restore();radial(c,W/2,860,u,40,'#8fd4ff',.34,450);chamas(c,W/2,1700,1250,1500,'#2f7dff',u*.7,34,.6);
 ator(c,l=>{l.save();l.translate(W/2,880);l.scale(3.45,3.45);const C=CH.ivar;part(l,caps([0,70],[0,165],41,52),C.skin,{lw:7,sh:[14,24],shc:'rgba(30,6,50,.5)',in:q=>{q.strokeStyle='rgba(40,20,45,.6)';q.lineWidth=4;for(let i=0;i<5;i++){q.beginPath();q.arc(-34+i*17,140+(i%2)*10,9,i,i+4);q.stroke()}}});
  const s=new Path2D();s.moveTo(-206,330);s.quadraticCurveTo(-200,180,-128,160);s.quadraticCurveTo(-56,146,-48,134);s.quadraticCurveTo(0,178,48,134);s.quadraticCurveTo(56,146,128,160);s.quadraticCurveTo(200,180,206,330);s.closePath();part(l,s,C.shirt,{lw:7,sh:[24,-6],in:q=>{q.strokeStyle='rgba(120,170,255,.28)';q.lineWidth=10;for(let i=-6;i<7;i++){q.beginPath();q.moveTo(i*46-40,340);q.lineTo(i*46+30,120);q.stroke()}q.strokeStyle=C.trim;q.lineWidth=9;q.beginPath();q.moveTo(-60,136);q.quadraticCurveTo(0,200,60,136);q.stroke();q.lineWidth=6;for(const s of[-1,1])for(let i=0;i<3;i++){q.beginPath();q.moveTo(s*(96+i*12),146);q.lineTo(s*(180+i*10),190);q.stroke()}}});
  l.save();l.rotate(-.04*Math.sin(u*1.2)+.02);l.translate(0,2*Math.sin(u*2.6));cabeca(l,'ivar',{br:lerp(.6,1,ease((u-1.3)/.2)),mouth:EN('ivar1')(u-.1),look:[0,0],blink:u>1.05&&u<1.2?1:0,sway:.05*Math.sin(u*3)});l.restore();
  l.restore()},{amb:'rgba(10,40,150,.10)',grad:[1050,1900,'rgba(0,6,60,.7)'],rim:'#a8e0ff',rd:[-12,9],aura:'#2a6bff',ak:.8,t:u});c.restore();poeira(c,u*2,60,'160,210,255');vinh(c,.7);
 const k=back((u-.1)/.3),Y=lerp(-220,190,k);cx(c,W/2-380,Y,760,168,34,'rgba(10,12,40,.92)','#5cc4ff',7);c.save();c.beginPath();c.arc(W/2-290,Y+84,58,0,TAU);c.fillStyle='#1f4fc4';c.fill();c.strokeStyle='#e8ecf6';c.lineWidth=7;c.stroke();txt(c,'1',W/2-290,Y+88,72,'#fff',{lw:0});c.restore();txt(c,'IVAR ERIKSSON',W/2-205,Y+52,42,'#5cc4ff',{lw:0,al:'left'});
 const e=EN('ivar1');for(let i=0;i<34;i++){const h=8+56*e(u-.1-i*.018)*(.5+.5*Math.abs(Math.sin(i*2.3)));c.fillStyle=i%5?'#e8f4ff':'#5cc4ff';c.beginPath();c.roundRect(W/2-203+i*16,Y+112-h/2,9,h,4);c.fill()}
 leg(c,'*NINGUÉM*...',u-.15,1.2,1560);leg(c,'PASSA POR *MIM*',u-1.45,1.4,1560);if(u>d-.25){c.fillStyle=`rgba(4,3,18,${cl((u-d+.25)/.22)})`;c.fillRect(0,0,W,H)}}
const SH=[[s1,2.3],[s2,2.0],[s3,1.85],[s4,.55],[s5,2.05],[s6,3.3]];
const DUR=SH.reduce((a,s)=>a+s[1],0);
function quadro(c,t){let a=0;for(const[f,d]of SH){if(t<a+d-1e-6||f===s6){c.setTransform(1,0,0,1,0,0);c.globalAlpha=1;c.filter='none';c.fillStyle='#050318';c.fillRect(0,0,W,H);c.save();f(c,t-a);c.restore();return}a+=d}}
