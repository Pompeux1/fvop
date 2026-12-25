const W=1920,H=1080,TAU=Math.PI*2,INK='#1a1026';
const lerp=(a,b,t)=>a+(b-a)*t,cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),ease=t=>{t=cl(t);return t*t*(3-2*t)},out=t=>1-Math.pow(1-cl(t),3),inn=t=>Math.pow(cl(t),3);
const back=t=>{t=cl(t);const c=1.9;return 1+(c+1)*Math.pow(t-1,3)+c*Math.pow(t-1,2)};
function rng(s){return()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
function cv(w,h){const c=document.createElement('canvas');c.width=w;c.height=h;return c}
// interpola quadros-chave de poses: [[t,pose,ease?],...]
function mix(a,b,t){const o={};for(const k in a){const x=a[k],y=k in b?b[k]:x;o[k]=typeof x==='number'?lerp(x,y,t):Array.isArray(x)?x.map((v,i)=>lerp(v,y[i],t)):(t<.5?x:y)}return o}
function keys(K,t){if(t<=K[0][0])return K[0][1];for(let i=1;i<K.length;i++)if(t<K[i][0]){const e=K[i][2]||ease;return mix(K[i-1][1],K[i][1],e((t-K[i-1][0])/(K[i][0]-K[i-1][0])))}return K[K.length-1][1]}
// peça: contorno + cor + sombra em 2 tons
function part(c,p,fill,o={}){const lw=o.lw??11,d=o.sh??[12,-9];
 if(lw){c.strokeStyle=o.ink||INK;c.lineWidth=lw;c.lineJoin=c.lineCap='round';c.stroke(p)}
 c.fillStyle=fill;c.fill(p);c.save();c.clip(p);
 if(o.in)o.in(c);
 if(d){const q=new Path2D();q.rect(-4e3,-4e3,8e3,8e3);q.addPath(p,new DOMMatrix().translate(d[0],d[1]));c.fillStyle=o.shc||'rgba(38,16,72,.36)';c.fill(q,'evenodd')}
 c.restore()}
function caps(a,b,ra,rb){const p=new Path2D(),dx=b[0]-a[0],dy=b[1]-a[1],L=Math.hypot(dx,dy)||1,an=Math.atan2(dy,dx),s=Math.acos(cl((ra-rb)/L,-1,1));p.arc(a[0],a[1],ra,an+s,an-s+TAU);p.arc(b[0],b[1],rb,an-s,an+s);p.closePath();return p}
const at=(a,b,t)=>[lerp(a[0],b[0],t),lerp(a[1],b[1],t)];
function ik(a,t,l1,l2,s){let dx=t[0]-a[0],dy=t[1]-a[1],d=Math.hypot(dx,dy),m=l1+l2-.5;if(d>m){dx*=m/d;dy*=m/d;d=m}d=Math.max(d,Math.abs(l1-l2)+1);const e=[a[0]+dx,a[1]+dy],k=(l1*l1-l2*l2+d*d)/(2*d),h=Math.sqrt(Math.max(0,l1*l1-k*k))*s;return[[a[0]+dx*k/d-dy*h/d,a[1]+dy*k/d+dx*h/d],e]}
function blob(P,cx=0,cy=0){const p=new Path2D(),n=P.length,m=(a,b)=>[(a[0]+b[0])/2+cx,(a[1]+b[1])/2+cy];let s=m(P[n-1],P[0]);p.moveTo(...s);for(let i=0;i<n;i++){const e=m(P[i],P[(i+1)%n]);p.quadraticCurveTo(P[i][0]+cx,P[i][1]+cy,...e)}p.closePath();return p}
function poly(P){const p=new Path2D();P.forEach((q,i)=>i?p.lineTo(...q):p.moveTo(...q));p.closePath();return p}
// ---------------------------------------------------------------- cabecas (raio ~100, origem no centro)
const CH={
 diego:{skin:'#94593d',skD:'#5f3029',hair:'#d8165c',hD:'#8f0d44',hL:'#ff6a9c',iris:['#5a1f2c','#e8486e'],aura:'#ff2d86',rim:'#ff9ccb',
  shirt:'#ece6f0',trim:'#1f1a26',short:'#ece6f0',sock:'#231d2a',boot:'#e9e4ee',sleeve:'#231d2a',glove:null,num:'10'},
 ivar:{skin:'#8f5a3e',skD:'#5b332b',hair:'#1f1822',hD:'#120d16',hL:'#4a3c54',iris:['#17406e','#63b8ff'],aura:'#2a6bff',rim:'#8fd0ff',
  shirt:'#1f4fc4',trim:'#e8ecf6',short:'#1f4fc4',sock:'#1f4fc4',boot:'#2b56b8',sleeve:null,glove:'#1b1a26',num:'1'}};
let CURL=null;
function olho(c,x,y,w,h,side,C,e,det){ // side -1 esq, 1 dir
 const an=.16*side,op=cl(1-e.blink);c.save();c.translate(x,y);c.rotate(-an*0+side*-.02);
 const s=side,p=new Path2D();const t=h*op;
 p.moveTo(-s*w,-t*.05);p.quadraticCurveTo(-s*w*.55,-t*.62+e.br*4,s*w*.45,-t*.92);p.quadraticCurveTo(s*w*1.02,-t*.75,s*w*1.0,-t*.1);p.quadraticCurveTo(s*w*.72,t*.78,-s*w*.05,t*.72);p.quadraticCurveTo(-s*w*.72,t*.55,-s*w,-t*.05);
 if(op>.15){c.fillStyle='#f3eef6';c.fill(p);c.save();c.clip(p);const ix=e.look[0]*w*.45,iy=-t*.08+e.look[1]*h*.3,r=h*.66;const g=c.createLinearGradient(0,iy-r,0,iy+r);g.addColorStop(0,C.iris[0]);g.addColorStop(.95,C.iris[1]);c.fillStyle=g;c.beginPath();c.ellipse(ix,iy,r*.86,r,0,0,TAU);c.fill();c.lineWidth=h*.12;c.strokeStyle=INK;c.stroke();c.fillStyle='#120812';c.beginPath();c.ellipse(ix,iy,r*.36,r*.46,0,0,TAU);c.fill();
  c.fillStyle='rgba(30,12,50,.42)';c.fillRect(-w*1.2,-h*1.1,w*2.4,h*.62);c.fillStyle='#fff';c.beginPath();c.ellipse(ix+r*.34,iy-r*.36,r*.24,r*.28,0,0,TAU);c.fill();c.beginPath();c.arc(ix-r*.36,iy+r*.42,r*.13,0,TAU);c.fill();c.restore()}
 c.strokeStyle=INK;c.lineCap='round';c.lineJoin='round';c.lineWidth=h*.30;c.beginPath();c.moveTo(-s*w*1.02,-t*.02);c.quadraticCurveTo(-s*w*.55,-t*.66+e.br*4,s*w*.45,-t*.95);c.quadraticCurveTo(s*w*1.04,-t*.8,s*w*1.16,-t*.38);c.stroke();
 c.lineWidth=h*.10;c.beginPath();c.moveTo(s*w*.85,t*.3);c.quadraticCurveTo(s*w*.45,t*.82,-s*w*.1,t*.76);c.stroke();c.restore()}
function sobr(c,x,y,w,side,e,col){c.save();c.translate(x,y);c.rotate(side*(-.10-.30*e.br));const s=side;c.fillStyle=col;c.beginPath();c.moveTo(-s*w*1.02,3);c.quadraticCurveTo(-s*w*.2,-12,s*w*1.1,-7);c.quadraticCurveTo(s*w*.1,4,-s*w*.95,13);c.closePath();c.strokeStyle=INK;c.lineWidth=3;c.stroke();c.fill();c.restore()}
function boca(c,x,y,w,e,C){const o=e.mouth,t=e.mt||'flat';c.strokeStyle=INK;c.lineCap='round';c.lineWidth=5;
 if(o<.12){c.beginPath();if(t==='smirk'){c.moveTo(x-w*.7,y+3);c.quadraticCurveTo(x+w*.2,y+5,x+w,y-7)}else{c.moveTo(x-w*.8,y+3);c.quadraticCurveTo(x,y-4,x+w*.8,y+3)}c.stroke();c.lineWidth=3;c.globalAlpha*=.5;c.beginPath();c.moveTo(x-w*.25,y+17);c.lineTo(x+w*.25,y+17);c.stroke();c.globalAlpha*=2;return}
 const h=8+30*o,p=new Path2D();p.moveTo(x-w,y-6);p.quadraticCurveTo(x,y-12,x+w,y-6);p.quadraticCurveTo(x+w*.8,y+h,x,y+h);p.quadraticCurveTo(x-w*.8,y+h,x-w,y-6);c.fillStyle='#4a0f24';c.fill(p);c.save();c.clip(p);c.fillStyle='#fbf6f8';c.fillRect(x-w,y-14,w*2,14+o*3);c.fillStyle='#d8506e';c.beginPath();c.ellipse(x,y+h+2,w*.6,h*.42,0,0,TAU);c.fill();c.restore();c.stroke(p)}
function cabeca(c,who,e){ // e:{turn,br,blink,look,mouth,mt}
 const C=CH[who];e=Object.assign({turn:0,br:.6,blink:0,look:[0,0],mouth:0},e);const t=e.turn,dx=x=>x+t*(30-Math.abs(x)*.10);
 const mv=e.sway||0;
 if(who==='ivar'){ // trancas caindo atras
  for(const s of(t>.4?[-1]:[-1,1]))for(const k of[0,1]){for(let i=9;i>=0;i--){const x=s*(78+k*15-i*1.5)+Math.sin(i*.35+mv*3)*mv*0+mv*i*i*.9*(1),y=-6+i*19+k*4,p=new Path2D();p.ellipse(x,y,15,14,s*.5,0,TAU);part(c,p,C.hair,{lw:7,sh:[4,-3],shc:'rgba(0,0,0,.4)',in:c=>{c.strokeStyle=C.hL;c.lineWidth=3;c.beginPath();c.arc(x-s*2,y+6,11,-2.4,-1.1);c.stroke()}})}}
 }
 // orelhas
 for(const s of[-1,1]){if(t>.4&&s>0)continue;const x=s*88+t*(s<0?24:0),p=new Path2D();p.ellipse(x,14,15,24,s*.18,0,TAU);part(c,p,C.skin,{lw:8,sh:[5,-4]});c.strokeStyle=C.skD;c.lineWidth=4;c.beginPath();c.arc(x,14,8,s<0?1.6:-1.5,s<0?4.4:1.5);c.stroke();if(who==='ivar'){c.fillStyle='#ffd75e';c.beginPath();c.arc(x,36,5,0,TAU);c.fill()}}
 // rosto
 const R=t*8,face=new Path2D();face.moveTo(-86+t*6,-40);face.bezierCurveTo(-92+t*8,0,-86+t*10,40,-62+t*16,66);face.quadraticCurveTo(-30+t*24,97,0+t*28,103);face.quadraticCurveTo(34+t*30,96,62+t*18,66);face.bezierCurveTo(86+t*2,38,92-t*4,0,86-t*2,-40);face.bezierCurveTo(70,-118,-70,-118,-86+t*6,-40);
 part(c,face,C.skin,{lw:11,sh:[17,-8],in:c=>{
  if(who==='ivar'){ // barba e cabeca trancada
   const b=new Path2D();b.moveTo(-100,8);b.quadraticCurveTo(-72+t*14,20,dx(-60),44);b.quadraticCurveTo(dx(-40),34,dx(-26),38);b.quadraticCurveTo(dx(0),28,dx(26),38);b.quadraticCurveTo(dx(40),34,dx(60),44);b.quadraticCurveTo(76,20,100,8);b.lineTo(100,130);b.lineTo(-100,130);b.closePath();c.fillStyle='#2a1c22';c.fill(b);
   const m=new Path2D();m.ellipse(dx(0),58,25,15,0,0,TAU);c.fillStyle=C.skin;c.fill(m);
   c.strokeStyle='#130b12';c.lineWidth=3.5;for(let i=-4;i<=4;i++){c.beginPath();c.moveTo(dx(i*17),78-Math.abs(i)*4);c.lineTo(dx(i*15),94-Math.abs(i)*6);c.stroke()}}
  c.fillStyle='rgba(50,14,40,.33)';c.beginPath();c.moveTo(-110,-60);c.lineTo(110,-60);c.lineTo(110,-34);c.quadraticCurveTo(0,-14,-110,-22);c.fill();
  c.fillStyle='rgba(255,190,140,.20)';c.beginPath();c.ellipse(dx(48),24,17,8,-.2,0,TAU);c.fill()}});
 const ey=2,eL=dx(-41),eR=dx(41),wL=25*(1+t*.02),wR=25*(1-t*.30);
 olho(c,eL,ey,wL,23,-1,C,e);olho(c,eR,ey,wR,23,1,C,e);
 sobr(c,eL-1,-32+e.br*9,30,-1,e,who==='diego'?'#7a1238':'#1c131c');sobr(c,eR+1,-32+e.br*9,30*(1-t*.25),1,e,who==='diego'?'#7a1238':'#1c131c');
 c.strokeStyle=C.skD;c.lineWidth=5;c.lineCap='round';c.beginPath();c.moveTo(dx(3)+t*12,22);c.lineTo(dx(7)+t*16,36);c.lineTo(dx(-3)+t*12,39);c.stroke();
 if(e.br>.7){c.lineWidth=3.5;for(const s of[-1,1]){c.beginPath();c.moveTo(dx(s*6),-22);c.lineTo(dx(s*4),-10);c.stroke()}}
 boca(c,dx(0)+t*6,62,who==='ivar'?21:20,e,C);
 // cabelo
 if(who==='diego'){
  if(!CURL){const r=rng(11);CURL=[];for(let ring=0;ring<4;ring++){const n=[17,14,10,5][ring];for(let i=0;i<n;i++){const a=Math.PI*(1.06+ .88*(i+.5*(ring%2))/(n-1))+(ring===0?0:0),k=[1.13,.92,.68,.38][ring];CURL.push([Math.cos(a)*86*k+(r()-.5)*9,-44+Math.sin(a)*92*k*1.02+(r()-.5)*8,[19,21,22,23][ring]*(.88+r()*.3),r()*6,r()])}}
   for(let i=0;i<9;i++)CURL.push([-68+i*17,-66+Math.sin(i*1.9)*7+Math.abs(i-4)*2.2,14+r()*5,r()*6,r()])}
  const fd=new Path2D();for(const s of[-1,1]){fd.moveTo(s*92,-62);fd.quadraticCurveTo(s*99,-25,s*88,2);fd.lineTo(s*79,-8);fd.quadraticCurveTo(s*80,-36,s*72,-58);fd.closePath()}c.fillStyle='#4a1626';c.fill(fd);
  c.save();c.translate(t*6,0);const w=(q,i)=>[q[0]+mv*(20+ -q[1]*.1)*.5+Math.sin(i)*mv*4,q[1]+Math.cos(i*2)*mv*3];
  c.fillStyle=INK;for(let i=0;i<CURL.length;i++){const q=w(CURL[i],i);c.beginPath();c.arc(q[0],q[1],CURL[i][2]+7,0,TAU);c.fill()}
  for(let i=0;i<CURL.length;i++){const Q=CURL[i],q=w(Q,i);c.fillStyle=C.hair;c.beginPath();c.arc(q[0],q[1],Q[2],0,TAU);c.fill()}
  const G=new Path2D();CURL.forEach((Q,i)=>{const q=w(Q,i);G.moveTo(q[0]+Q[2],q[1]);G.arc(q[0],q[1],Q[2],0,TAU)});c.save();c.clip(G);const g=c.createLinearGradient(-90,20,70,-140);g.addColorStop(0,'rgba(80,4,60,.75)');g.addColorStop(.5,'rgba(120,8,70,.18)');g.addColorStop(1,'rgba(255,120,170,.28)');c.fillStyle=g;c.fillRect(-160,-180,320,230);c.restore();
  c.lineCap='round';CURL.forEach((Q,i)=>{const q=w(Q,i),r=Q[2];c.strokeStyle=C.hD;c.lineWidth=5;c.beginPath();for(let k=0;k<=14;k++){const a=Q[3]+k*.34,rr=r*(.92-k*.055);c[k?'lineTo':'moveTo'](q[0]+Math.cos(a)*rr,q[1]+Math.sin(a)*rr)}c.stroke();c.strokeStyle=C.hL;c.lineWidth=3.6;c.beginPath();c.arc(q[0],q[1],r*.66,-1.5+Q[4]*.4,-.35+Q[4]*.5);c.stroke()});c.restore();
 }else{
  const h=new Path2D();h.moveTo(-94+t*4,4);h.bezierCurveTo(-116,-150,116,-150,94,4);h.quadraticCurveTo(88,-30,74,-48);h.quadraticCurveTo(t*20,-86,-70,-48);h.quadraticCurveTo(-86,-30,-94+t*4,4);
  part(c,h,C.hair,{lw:11,sh:[10,-8],shc:'rgba(0,0,0,.45)',in:c=>{for(let i=-4;i<=4;i++){const X=i*20+t*10;for(let k=0;k<9;k++){const y=-128+k*11,xx=X*(1-.55*Math.pow(1-k/9,1.6));c.strokeStyle=k%2?C.hL:'#352a3e';c.lineWidth=5.5;c.beginPath();c.moveTo(xx-7,y);c.quadraticCurveTo(xx,y+8,xx+7,y);c.stroke()}c.strokeStyle='#0c080f';c.lineWidth=3;c.beginPath();c.moveTo((X+10)*.45,-126);c.quadraticCurveTo((X+10)*.95,-90,X+10,-40);c.stroke()}}});
 }}
// ---------------------------------------------------------------- corpo inteiro; chao em y=0
// pose: p quadril, ln inclinacao do tronco, hd inclinacao da cabeca, tw largura, fN/fF pes, aN/aF angulos dos pes, hN/hF maos (relativas ao peito), kN/kF joelho, eN/eF cotovelo
const BASE={p:[0,-338],ln:.03,hd:0,fN:[-34,-18],fF:[46,-18],aN:0,aF:0,hN:[-62,190],hF:[74,186],kN:-1,kF:-1,eN:1,eF:1,front:0,al:1};
function perna(c,C,hip,foot,k,an,far,fr){const[kn,an_]=ik(hip,foot,166,166,k),ft=an_;const D=far?'rgba(20,8,48,.34)':null;
 const T=caps(hip,kn,43,30),S=caps(kn,ft,30,20);c.strokeStyle=INK;c.lineWidth=12;c.lineJoin='round';c.stroke(T);c.stroke(S);
 part(c,T,C.skin,{lw:0,sh:[13,-6]});part(c,S,C.skin,{lw:0,sh:[10,-5]});
 const m=at(kn,ft,.24);part(c,caps(m,ft,29,21),C.sock,{lw:7,sh:[10,-5],in:c=>{c.strokeStyle=C.trim==='#1f1a26'?'#ece6f0':'#e8ecf6';c.lineWidth=7;for(const q of[.10,.19]){const a=at(m,ft,q),n=Math.atan2(ft[1]-m[1],ft[0]-m[0])+Math.PI/2;c.beginPath();c.moveTo(a[0]-Math.cos(n)*40,a[1]-Math.sin(n)*40);c.lineTo(a[0]+Math.cos(n)*40,a[1]+Math.sin(n)*40);c.stroke()}}});
 c.save();c.translate(ft[0],ft[1]);c.rotate(an);const b=new Path2D();if(fr){b.moveTo(-23,-14);b.quadraticCurveTo(-34*1,22,-10+fr*8,24);b.lineTo(24+fr*8,24);b.quadraticCurveTo(34+fr*10,8,21,-14)}else{b.moveTo(-26,-18);b.quadraticCurveTo(-36,14,-27,22);b.lineTo(62,22);b.quadraticCurveTo(76,14,60,2);b.quadraticCurveTo(34,-6,22,-20)}b.closePath();part(c,b,C.boot,{lw:9,sh:[4,-10]});c.strokeStyle=INK;c.lineWidth=4;if(!fr){for(const x of[18,28,38]){c.beginPath();c.moveTo(x,-12+(x-18)*.45);c.lineTo(x+9,-3+(x-18)*.4);c.stroke()}c.fillStyle=INK;for(const x of[-20,0,34,52])c.fillRect(x,21,8,8)}c.restore();
 // calcao
 const e=at(hip,kn,.66);const q=caps(hip,e,54,47);part(c,q,C.short,{lw:11,sh:[14,-6],in:c=>{const n=Math.atan2(e[1]-hip[1],e[0]-hip[0]);c.save();c.translate(...e);c.rotate(n);c.fillStyle=C.trim;c.fillRect(26,-80,8,160);c.restore()}});
 if(D){c.save();c.globalCompositeOperation='source-atop';c.restore()}
 return kn}
function mao(c,C,a,b,op,inv){const an=Math.atan2(b[1]-a[1],b[0]-a[0]);c.save();c.translate(b[0],b[1]);c.rotate(an);const g=C.glove,s=g?1.42:1,col=g||C.skin;c.scale(s,inv?-s:s);
 const f=new Path2D();if(op){f.moveTo(-10,-17);f.lineTo(16,-20);for(let i=0;i<4;i++){const y=-19+i*11;f.lineTo(46-Math.abs(i-1.3)*4,y-2);f.quadraticCurveTo(54-Math.abs(i-1.3)*4,y+4,45-Math.abs(i-1.3)*4,y+8);f.lineTo(22,y+8)}f.lineTo(10,24);f.lineTo(-10,17)}else{f.moveTo(-8,-15);f.quadraticCurveTo(14,-23,28,-14);f.quadraticCurveTo(38,2,28,16);f.quadraticCurveTo(12,24,-8,15)}f.closePath();part(c,f,col,{lw:9/s,sh:[4,-5]});
 const th=caps([4,-14],[op?22:20,op?-34:-15],8,7);part(c,th,col,{lw:7/s,sh:null});if(g){part(c,caps([-12,-15],[-12,15],8,8),'#e8ecf6',{lw:7/s,sh:null});c.fillStyle='#4b86ff';c.fillRect(6,-10,16,7)}c.restore()}
function braco(c,C,sh,hd,s,op,al=1,inv=0){const[el,wr]=ik(sh,hd,108*al,104*al,s);if(window.LOG)LOG.push([sh,el,wr]);const U=caps(sh,el,31,23),L=caps(el,wr,23,16),col=C.sleeve||C.skin;c.strokeStyle=INK;c.lineWidth=12;c.lineJoin='round';c.stroke(U);c.stroke(L);part(c,U,col,{lw:0,sh:[9,-6]});part(c,L,col,{lw:0,sh:[8,-5],in:C.glove?c=>{c.strokeStyle='rgba(40,20,40,.5)';c.lineWidth=4;for(let i=0;i<5;i++){const q=at(el,wr,.1+i*.17);c.beginPath();c.arc(q[0]+(i%2?6:-6),q[1],9,i,i+3.6);c.stroke()}}:null});
 mao(c,C,el,wr,op,inv);const e=at(sh,el,.62);part(c,caps(sh,e,37,36),C.shirt,{lw:11,sh:[10,-7],in:c=>{const n=Math.atan2(e[1]-sh[1],e[0]-sh[0]);c.save();c.translate(...e);c.rotate(n);c.fillStyle=C.trim;c.fillRect(18,-60,9,120);c.restore()}})}
function corpo(c,who,P,e,opt={}){const C=CH[who];P=Object.assign({},BASE,P);const p=P.p,fr=P.front;
 const R=(x,y)=>[p[0]+x*Math.cos(P.ln)-y*Math.sin(P.ln),p[1]+x*Math.sin(P.ln)+y*Math.cos(P.ln)];
 const sw=fr?82:58,sN=R(-sw,-186),sF=R(fr?sw:sw-6,-186),ch=R(0,-190),hw=fr?36:20;
 // ---- anatomia dos bracos (vale para todo o elenco)
 // q=[ombro, cotovelo]. Lado: ombro 0=para baixo, +frente. Frente: 0=para baixo, +abrindo para fora, ~3=acima da cabeca
 const al=P.al||1,U=108*al,F=104*al,lim=fr?[[-.15,3.05],[-2.4,.75]]:[[-1.05,3.0],[.05,2.5]];
 const fk=(s,q,m)=>{const a=cl(q[0],...lim[0]),f=cl(q[1],...lim[1]);let e,h;if(fr){const t=(x,y)=>[s[0]+x*Math.cos(P.ln)-y*Math.sin(P.ln),s[1]+x*Math.sin(P.ln)+y*Math.cos(P.ln)];const ex=m*Math.sin(a)*U,ey=Math.cos(a)*U;let hx=ex+m*Math.sin(a+f)*F,hy=ey+Math.cos(a+f)*F;const lx=m*(12-sw);if(m*hx<m*lx)hx=lx;e=t(ex,ey);h=t(hx,hy)}else{e=[s[0]+Math.sin(a)*U,s[1]+Math.cos(a)*U];h=[e[0]+Math.sin(a+f)*F,e[1]+Math.cos(a+f)*F]}
  const c=(h[0]-s[0])*(e[1]-s[1])-(h[1]-s[1])*(e[0]-s[0]);return{h:[h[0]-ch[0],h[1]-ch[1]],s:c>=0?1:-1}};
 if(P.qN){const n=fk(sN,P.qN,-1),f=fk(sF,P.qF,1);P.hN=n.h;P.hF=f.h;P.eN=n.s;P.eF=f.s}else P.eN=P.eF=1;
 if(opt.maos){opt.maos(P,ch,sN,sF);P.eN=P.eF=1}
 const back=fr&&P.qN&&P.qN[0]>1.7,frenteF=fr&&!back;
 const hN=[ch[0]+P.hN[0],ch[1]+P.hN[1]],hF=[ch[0]+P.hF[0],ch[1]+P.hF[1]];
 if(back)braco(c,C,sN,hN,P.eN,P.oN,P.al,fr);if(!frenteF)braco(c,C,sF,hF,P.eF,P.oF,P.al);
 perna(c,C,[p[0]+hw,p[1]],P.fF,P.kF,P.aF,1,fr);perna(c,C,[p[0]-hw,p[1]],P.fN,P.kN,P.aN,0,fr?-1:0);
 // tronco
 const ne=caps(R(2,-196),R(6,-250),26,24);part(c,ne,C.skin,{lw:11,sh:[12,14],shc:'rgba(40,10,50,.5)'});
 const w=fr?96:80,T=new Path2D();const M=(a,b)=>R(a,b);T.moveTo(...M(-w+20,-214));T.quadraticCurveTo(...M(0,-232),...M(w-20,-214));T.quadraticCurveTo(...M(w+6,-200),...M(w-4,-150));T.quadraticCurveTo(...M(w-16,-60),...M(w-18,24));T.quadraticCurveTo(...M(0,38),...M(-w+18,24));T.quadraticCurveTo(...M(-w+16,-60),...M(-w+4,-150));T.quadraticCurveTo(...M(-w-6,-200),...M(-w+20,-214));T.closePath();
 part(c,T,C.shirt,{lw:12,sh:[20,-10],in:c=>{c.save();c.translate(p[0],p[1]);c.rotate(P.ln);
  if(who==='diego'){c.fillStyle='#1f1a26';c.fillRect(-120,-138,240,58)}else{c.strokeStyle='rgba(120,170,255,.28)';c.lineWidth=9;for(let i=-5;i<6;i++){c.beginPath();c.moveTo(i*42-60,40);c.lineTo(i*42+30,-240);c.stroke()}}
  c.fillStyle=C.trim;c.beginPath();c.moveTo(-34,-240);c.lineTo(8,-192);c.lineTo(46,-240);c.lineTo(36,-250);c.lineTo(8,-212);c.lineTo(-26,-250);c.fill();
  c.save();if(opt.flip)c.scale(-1,1);c.fillStyle='#f6f2f8';c.font='900 '+(who==='diego'?56:74)+'px Mont';c.textAlign='center';c.textBaseline='middle';c.fillText(C.num,opt.flip?-6:6,who==='diego'?-107:-96);c.restore();
  c.strokeStyle='rgba(60,40,90,.45)';c.lineWidth=5;c.lineCap='round';for(const q of[[-w+26,-20,-w+52,-44],[w-30,-30,w-58,-52],[-w+30,4,-w+62,-10]]){c.beginPath();c.moveTo(q[0],q[1]);c.lineTo(q[2],q[3]);c.stroke()}c.restore()}});
 if(opt.mid)opt.mid(c,ch);
 const hp=R(8,-322);c.save();c.translate(...hp);c.rotate(P.ln*.5+P.hd);c.scale(1.06,1.06);cabeca(c,who,Object.assign({turn:fr?0:1},e));c.restore();
 if(frenteF)braco(c,C,sF,hF,P.eF,P.oF,P.al);
 if(!back)braco(c,C,sN,hN,P.eN,P.oN,P.al,fr);if(opt.top)opt.top(c,ch,hN,hF)}
// desenha ator em camada propria: luz de contorno, tom ambiente e aura
const _L=cv(W,H),_M=cv(W,H),_G=cv(W/4,H/4);
function ator(c,fn,o={}){const l=_L.getContext('2d'),m=_M.getContext('2d');l.setTransform(1,0,0,1,0,0);l.clearRect(0,0,W,H);l.save();l.setTransform(c.getTransform());fn(l);l.restore();
 l.setTransform(1,0,0,1,0,0);
 if(o.amb){l.globalCompositeOperation='source-atop';l.fillStyle=o.amb;l.fillRect(0,0,W,H);if(o.grad){const g=l.createLinearGradient(0,o.grad[0],0,o.grad[1]);g.addColorStop(0,'rgba(10,6,40,0)');g.addColorStop(1,o.grad[2]);l.fillStyle=g;l.fillRect(0,0,W,H)}l.globalCompositeOperation='source-over'}
 const d=o.rd||[-7,6];m.globalCompositeOperation='source-over';m.clearRect(0,0,W,H);m.drawImage(_L,0,0);m.globalCompositeOperation='destination-out';m.drawImage(_L,d[0],d[1]);m.globalCompositeOperation='source-in';m.fillStyle=o.rim||'#9fe8ff';m.fillRect(0,0,W,H);m.globalCompositeOperation='source-over';m.clearRect(0,0,14,H);m.clearRect(W-14,0,14,H);m.clearRect(0,H-14,W,14);
 c.save();c.setTransform(1,0,0,1,0,0);
 if(o.aura){const g=_G.getContext('2d');g.globalCompositeOperation='source-over';g.clearRect(0,0,W/4,H/4);g.drawImage(_L,0,0,W/4,H/4);g.globalCompositeOperation='source-in';g.fillStyle=o.aura;g.fillRect(0,0,W/4,H/4);c.globalCompositeOperation='screen';const k=o.ak??1,t=o.t||0;for(const[b,a,y]of[[9,.95,0],[20,.8,-26],[34,.55,-60]]){c.filter=`blur(${b*1.0}px)`;c.globalAlpha=a*k*(.88+.12*Math.sin(t*13+b));c.drawImage(_G,0,y*(1+.15*Math.sin(t*9)),W,H)}c.filter='none';c.globalAlpha=1;c.globalCompositeOperation='source-over'}
 if(o.blur){c.filter=`blur(${o.blur}px)`}
 c.drawImage(_L,0,0);c.globalAlpha=o.ra??.85;c.drawImage(_M,0,0);c.restore()}
// energia subindo: riscos e brasas
function chamas(c,x,y,w,h,col,t,n=16,al=.5){c.save();c.globalCompositeOperation='screen';n*=2;for(let i=0;i<n;i++){const r=rng(i*77+5),q=t*(.8+r()*.8)+r(),ph=q%1,X=x+(r()-.5)*w*1.15+Math.sin(q*5)*10,Y=y-ph*h,a=Math.sin(ph*Math.PI);if(i%3){const L=(50+r()*150)*a*Math.min(1,h/800);const g=c.createLinearGradient(0,Y-L,0,Y);g.addColorStop(0,'rgba(255,255,255,0)');g.addColorStop(.6,col);g.addColorStop(1,'rgba(255,255,255,0)');c.globalAlpha=Math.min(1,al*1.5)*a;c.fillStyle=g;c.fillRect(X,Y-L,4+r()*5,L)}else{const z=(6+r()*11)*a;c.globalAlpha=Math.min(1,al*1.7);c.fillStyle=i%2?col:'#fff';c.save();c.translate(X,Y);c.rotate(q*4);c.fillRect(-z/2,-z/2,z,z);c.restore()}}c.restore()}
// ---------------------------------------------------------------- bola
const ICO=(()=>{const g=(1+Math.sqrt(5))/2,v=[];for(const a of[-1,1])for(const b of[-g,g])v.push([0,a,b],[a,b,0],[b,0,a]);return v.map(p=>{const l=Math.hypot(...p);return p.map(x=>x/l)})})();
function bola(c,x,y,r,a,b=.4){c.save();c.translate(x,y);const rot=p=>{let[X,Y,Z]=p,k=X*Math.cos(a)-Y*Math.sin(a);Y=X*Math.sin(a)+Y*Math.cos(a);X=k;const z=Z*Math.cos(b)-X*Math.sin(b);X=Z*Math.sin(b)+X*Math.cos(b);return[X,Y,z]};const B=new Path2D();B.arc(0,0,r,0,TAU);
 part(c,B,'#f4f0f7',{lw:Math.max(3,r*.2),sh:[r*.22,-r*.2],in:c=>{c.lineJoin='round';for(const v of ICO){const n=v,u0=Math.abs(n[0])<.8?[1,0,0]:[0,1,0];const cr=(p,q)=>[p[1]*q[2]-p[2]*q[1],p[2]*q[0]-p[0]*q[2],p[0]*q[1]-p[1]*q[0]],nm=p=>{const l=Math.hypot(...p);return p.map(x=>x/l)};const V=ICO.filter(q=>q!==v&&q[0]*v[0]+q[1]*v[1]+q[2]*v[2]>.3);const e1=nm(cr(n,V[0])),e2=cr(n,e1);const a0=Math.atan2(V[0][0]*e2[0]+V[0][1]*e2[1]+V[0][2]*e2[2],0);const P=[],z=rot(n)[2];if(z<-.25)continue;for(let i=0;i<5;i++){const q=a0+i*TAU/5,s=.37;P.push(rot([0,1,2].map(j=>n[j]*Math.cos(s)+(e1[j]*Math.cos(q)+e2[j]*Math.sin(q))*Math.sin(s))))}
  if(Math.min(...P.map(q=>q[2]))>-.2){c.fillStyle='#241b30';c.fill(poly(P.map(q=>[q[0]*r,q[1]*r])))}c.strokeStyle='rgba(50,40,70,.75)';c.lineWidth=Math.max(1.2,r*.05);for(const q of P)if(q[2]>0){const m=rot(n),k=1.35;c.beginPath();c.moveTo(q[0]*r,q[1]*r);c.lineTo((m[0]+(q[0]-m[0])*1.75)*r,(m[1]+(q[1]-m[1])*1.75)*r);c.stroke()}}}});c.restore()}
// ---------------------------------------------------------------- cenarios pintados
function pinc(c,x,y,w,h,a,col,al){c.save();c.translate(x,y);c.rotate(a);c.globalAlpha=al;c.fillStyle=col;c.beginPath();c.moveTo(-w/2,0);c.quadraticCurveTo(-w*.2,-h*.7,w/2,-h*.15);c.quadraticCurveTo(w*.2,h*.7,-w/2,0);c.fill();c.restore()}
function arquib(w,h,seed,close=1){ // arquibancada: pessoas em silhueta com pontos de cor
 const o=cv(w,h),c=o.getContext('2d'),r=rng(seed),g=c.createLinearGradient(0,0,0,h);g.addColorStop(0,'#0b0b26');g.addColorStop(.55,'#16204a');g.addColorStop(1,'#1f3763');c.fillStyle=g;c.fillRect(0,0,w,h);
 const step=30*close;for(let y=step;y<h+step;y+=step*.92){const f=y/h;for(let x=(y/step%2)*step*.5-step;x<w+step;x+=step*.95){const X=x+(r()-.5)*7*close,Y=y+(r()-.5)*7*close,s=step*.34*(.9+r()*.25),k=r(),L=lerp(10,30,f)+r()*11,hu=k<.07?330:k<.18?195:k<.20?45:228+r()*24,sa=k<.20?42:36;c.fillStyle=`hsl(${hu},${sa}%,${L}%)`;c.beginPath();c.ellipse(X,Y+s*1.7,s*1.45,s*1.5,0,Math.PI,TAU);c.fill();c.fillStyle=`hsl(${240+r()*30},26%,${L*.85+7}%)`;c.beginPath();c.arc(X,Y,s*.78,0,TAU);c.fill();if(r()<.12){c.strokeStyle=c.fillStyle;c.lineWidth=s*.45;c.beginPath();c.moveTo(X+s,Y+s);c.lineTo(X+s*1.5,Y-s*1.4);c.stroke()}}}
 for(let i=0;i<260;i++)pinc(c,r()*w,r()*h,90+r()*220,14+r()*30,-.06+r()*.12,r()<.5?'#0c0d2c':'#2a5a86',.05+r()*.07);
 c.globalAlpha=1;for(const x of[.2,.5,.8]){const g=c.createLinearGradient(w*x-34,0,w*x+34,0);g.addColorStop(0,'rgba(8,8,28,0)');g.addColorStop(.5,'rgba(8,8,28,.75)');g.addColorStop(1,'rgba(8,8,28,0)');c.fillStyle=g;c.fillRect(w*x-34,0,68,h)}return o}
function holofote(c,x,y,s,t=0){c.save();c.globalCompositeOperation='screen';const g=c.createRadialGradient(x,y,0,x,y,330*s);g.addColorStop(0,'rgba(190,245,255,.95)');g.addColorStop(.12,'rgba(120,220,255,.55)');g.addColorStop(.45,'rgba(60,130,230,.16)');g.addColorStop(1,'rgba(30,40,120,0)');c.fillStyle=g;c.fillRect(x-340*s,y-340*s,680*s,680*s);c.restore();c.fillStyle='#f4feff';for(let i=-2;i<=2;i++)for(let j=0;j<2;j++){c.beginPath();c.arc(x+i*25*s,y+j*24*s-12*s,9.5*s,0,TAU);c.fill()}}
function feixe(c,x,y,a,L,w,al){c.save();c.globalCompositeOperation='screen';c.translate(x,y);c.rotate(a);const g=c.createLinearGradient(0,0,0,L);g.addColorStop(0,`rgba(130,220,255,${al})`);g.addColorStop(1,'rgba(60,120,220,0)');c.fillStyle=g;c.filter='blur(10px)';c.beginPath();c.moveTo(-10,0);c.lineTo(10,0);c.lineTo(w,L);c.lineTo(-w,L);c.fill();c.restore()}
function placa(c,x,y,w,h,seed){const r=rng(seed);const N=5;for(let i=0;i<N;i++){const X=x+i*w/N,ww=w/N-6,a=i%2?['#c81a7a','#ff63b8']:['#1558c0','#48c6ff'];const g=c.createLinearGradient(X,y,X+ww,y+h);g.addColorStop(0,a[0]);g.addColorStop(1,a[1]);c.fillStyle=g;c.fillRect(X,y,ww,h);c.save();c.beginPath();c.rect(X,y,ww,h);c.clip();for(let k=0;k<4;k++){c.fillStyle=`rgba(255,255,255,${.10+r()*.18})`;const q=X+r()*ww;c.beginPath();c.moveTo(q,y+h);c.lineTo(q+40,y);c.lineTo(q+70+r()*50,y);c.lineTo(q+30+r()*50,y+h);c.fill()}c.restore();c.strokeStyle=INK;c.lineWidth=6;c.strokeRect(X,y,ww,h)}}
function grama(w,h,seed){const o=cv(w,h),c=o.getContext('2d'),r=rng(seed),g=c.createLinearGradient(0,0,0,h);g.addColorStop(0,'#2fa58c');g.addColorStop(.25,'#1f8068');g.addColorStop(1,'#0b2f3e');c.fillStyle=g;c.fillRect(0,0,w,h);
 for(let i=0;i<7;i++){const y0=h*Math.pow(i/7,1.7),y1=h*Math.pow((i+1)/7,1.7);if(i%2){c.fillStyle='rgba(6,30,60,.20)';c.fillRect(0,y0,w,y1-y0)}}
 for(let i=0;i<5200;i++){const f=Math.pow(r(),1.4),y=f*h,s=.25+f*1.5;const k=r();pinc(c,r()*w,y,(26+r()*54)*s,(4+r()*7)*s,(r()-.5)*.25,k<.4?'#0a4048':k<.75?'#35b08a':k<.93?'#1c6f66':'#8af0c4',.10+r()*.22)}
 for(let i=0;i<900;i++){const f=Math.pow(r(),1.1),y=f*h,s=.3+f*1.5,x=r()*w;c.globalAlpha=.55;c.strokeStyle=r()<.5?'#0b3a42':'#4cc79b';c.lineWidth=2.6*s;c.lineCap='round';c.beginPath();for(let k=-1;k<=1;k++){c.moveTo(x+k*5*s,y);c.quadraticCurveTo(x+k*6*s,y-10*s,x+k*12*s+(r()-.5)*6,y-20*s)}c.stroke()}c.globalAlpha=1;return o}
function estadio(w,h,hz,seed,close=1,luz=[[.18,.10],[.55,.06],[.88,.11]]){const o=cv(w,h),c=o.getContext('2d'),g=c.createLinearGradient(0,0,0,hz);g.addColorStop(0,'#07071d');g.addColorStop(.5,'#1a1c52');g.addColorStop(1,'#3a6ea0');c.fillStyle=g;c.fillRect(0,0,w,h);const r=rng(seed);
 for(let i=0;i<160;i++)pinc(c,r()*w,r()*hz*.5,200+r()*420,40+r()*90,(r()-.5)*.4,r()<.5?'#0d0b30':'#3b2f7a',.10);c.globalAlpha=1;
 for(let i=0;i<70;i++){c.fillStyle=`rgba(210,235,255,${.2+r()*.6})`;c.beginPath();c.arc(r()*w,r()*hz*.32,1+r()*2.4,0,TAU);c.fill()}
 const A=arquib(w,Math.round(hz*.66),seed+1,close);c.save();c.beginPath();const y0=hz*.36;c.moveTo(0,y0-hz*.10);c.quadraticCurveTo(w/2,y0+hz*.09,w,y0-hz*.10);c.lineTo(w,hz);c.lineTo(0,hz);c.closePath();c.clip();c.drawImage(A,0,hz-A.height);c.restore();
 // cobertura
 c.fillStyle='#0a0a22';c.strokeStyle='#3f7fb0';c.lineWidth=5;c.beginPath();c.moveTo(-20,y0-hz*.21);c.quadraticCurveTo(w/2,y0-hz*.015,w+20,y0-hz*.21);c.lineTo(w+20,y0-hz*.09);c.quadraticCurveTo(w/2,y0+hz*.10,-20,y0-hz*.09);c.closePath();c.fill();c.stroke();for(let i=0;i<=14;i++){const x=w*i/14,q=Math.pow((x/w-.5)*2,2);c.lineWidth=4;c.strokeStyle='rgba(80,140,190,.45)';c.beginPath();c.moveTo(x,y0-hz*(.113+.10*q));c.lineTo(x+30,y0+hz*(.005-.095*q));c.stroke()}
 const m=c.createLinearGradient(0,hz*.5,0,hz);m.addColorStop(0,'rgba(60,170,210,0)');m.addColorStop(1,'rgba(90,220,235,.42)');c.fillStyle=m;c.fillRect(0,hz*.5,w,hz*.5);
 placa(c,-20,hz-86*close,w+40,86*close,seed+3);c.drawImage(grama(w,h-hz,seed+4),0,hz);
 const s=c.createLinearGradient(0,hz-20,0,hz+130);s.addColorStop(0,'rgba(140,255,240,.0)');s.addColorStop(.18,'rgba(140,255,240,.45)');s.addColorStop(1,'rgba(140,255,240,0)');c.fillStyle=s;c.fillRect(0,hz-20,w,150);
 for(const[x,y]of luz){feixe(c,x*w,y*hz+hz*.12,(x-.5)*.7,hz*.95,190,.34);holofote(c,x*w,y*hz+hz*.12,1)}return o}
// ---------------------------------------------------------------- efeitos e textos
function vinh(c,k=.8){const g=c.createRadialGradient(W/2,H*.48,H*.24,W/2,H*.5,H*.66);g.addColorStop(0,'rgba(5,3,25,0)');g.addColorStop(1,`rgba(5,3,25,${k})`);c.fillStyle=g;c.fillRect(0,0,W,H)}
function poeira(c,t,n=46,col='190,245,255'){c.save();c.globalCompositeOperation='screen';for(let i=0;i<n;i++){const r=rng(i*31+9),x=(r()*W+t*(12+r()*30))%W,y=((r()*H-t*(18+r()*40))%H+H)%H,s=1.4+r()*3.6;c.fillStyle=`rgba(${col},${(.25+.35*Math.sin(t*2+i))*.8+.1})`;c.beginPath();c.arc(x,y,s,0,TAU);c.fill()}c.restore()}
function vento(c,t,n,dir=1,al=.5,y0=0,y1=H){c.save();c.lineCap='round';for(let i=0;i<n;i++){const r=rng(i*13+Math.floor(t*3+i*.37)*101),ph=(t*3+i*.37)%1,x=dir>0?lerp(-500,W+500,ph):lerp(W+500,-500,ph),y=lerp(y0,y1,r()),L=140+r()*380;c.strokeStyle=`rgba(225,250,255,${al*(.3+r()*.7)*Math.sin(ph*Math.PI)})`;c.lineWidth=2+r()*4;c.beginPath();c.moveTo(x,y);c.lineTo(x-dir*L,y);c.stroke()}c.restore()}
function radial(c,x,y,t,n,col,al,r0=260){c.save();c.translate(x,y);c.fillStyle=col;const f=Math.floor(t*15);for(let i=0;i<n;i++){const r=rng(i*7+f*113),a=r()*TAU,w=.006+r()*.020,q=r0*(1+r()*.7);c.globalAlpha=al*(.35+r()*.65);c.beginPath();c.moveTo(Math.cos(a)*q,Math.sin(a)*q);c.lineTo(Math.cos(a-w)*2300,Math.sin(a-w)*2300);c.lineTo(Math.cos(a+w)*2300,Math.sin(a+w)*2300);c.fill()}c.restore()}
function aneis(c,x,y,u,col,n=3){c.save();for(let i=0;i<n;i++){const k=cl(u*1.7-i*.16);if(k<=0||k>=1)continue;c.globalAlpha=(1-k)*.9;c.strokeStyle=col;c.lineWidth=lerp(20,2,k);c.beginPath();c.ellipse(x,y,out(k)*620,out(k)*620,0,0,TAU);c.stroke()}c.restore()}
function estrela(c,x,y,s,rot,a,b){const f=(R,q)=>{const p=new Path2D();for(let i=0;i<18;i++){const r=rng(i*5+q)(),k=i%2?R*.42:R*(.8+r*.5),an=rot+i/18*TAU;p[i?'lineTo':'moveTo'](x+Math.cos(an)*k,y+Math.sin(an)*k)}p.closePath();return p};c.lineJoin='round';const p=f(s,1);c.strokeStyle=INK;c.lineWidth=14;c.stroke(p);c.fillStyle=a;c.fill(p);c.fillStyle=b;c.fill(f(s*.62,1))}
function lascas(c,x,y,u,n,cols,sp=900,gr=1300,seed=1){if(u<0||u>1.1)return;for(let i=0;i<n;i++){const r=rng(seed*999+i*17),a=r()*TAU,v=sp*(.25+r()*.9),X=x+Math.cos(a)*v*u,Y=y+Math.sin(a)*v*u-sp*.25*u+gr*u*u*.5,s=(7+r()*15)*(1-u*.8);c.save();c.translate(X,Y);c.rotate(r()*6+u*9*(r()-.5)*2);c.globalAlpha=cl(1.6-u*1.6);const p=poly([[-s,-s*.7],[s*.8,-s],[s,s*.6],[-s*.6,s]]);c.strokeStyle=INK;c.lineWidth=5;c.stroke(p);c.fillStyle=cols[i%cols.length];c.fill(p);c.restore()}}
function txt(c,s,x,y,z,col,o={}){c.save();c.font=`900 ${z}px Mont`;c.textAlign=o.al||'center';c.textBaseline='middle';c.lineJoin='round';if(o.a!=null)c.globalAlpha=o.a;c.translate(x,y);if(o.k)c.scale(o.k,o.k);if(o.r)c.rotate(o.r);if(o.gl){c.shadowColor=o.gl;c.shadowBlur=40}c.strokeStyle=o.ink||INK;c.lineWidth=o.lw||z*.22;if(o.lw!==0)c.strokeText(s,0,0);c.shadowBlur=0;c.fillStyle=col;c.fillText(s,0,0);c.restore()}
// legenda: *palavra* em amarelo
function leg(c,s,u,d,y=1500){if(u<0||u>d)return;const a=Math.min(cl(u/.12),cl((d-u)/.10)),L=s.split('|'),z=62;c.save();c.globalAlpha=a;c.font=`900 ${z}px Mont`;c.textBaseline='middle';c.textAlign='left';c.lineJoin='round';L.forEach((ln,i)=>{const P=ln.split('*'),ws=P.map(p=>c.measureText(p).width),tot=ws.reduce((x,y)=>x+y,0);let x=W/2-tot/2,yy=y+i*76+lerp(16,0,out(u/.16));for(const q of[0,1]){let X=x;P.forEach((p,j)=>{if(q){c.fillStyle=j%2?'#ffd23f':'#fff';c.fillText(p,X,yy)}else{c.strokeStyle='#140a24';c.lineWidth=17;c.strokeText(p,X,yy)}X+=ws[j]})}});c.restore()}
function cx(c,x,y,w,h,r,fill,st,lw=6){const p=new Path2D();p.roundRect(x,y,w,h,r);if(fill){c.fillStyle=fill;c.fill(p)}if(st){c.strokeStyle=st;c.lineWidth=lw;c.stroke(p)}}
