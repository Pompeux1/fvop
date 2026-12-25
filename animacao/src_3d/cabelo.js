import * as T from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z),sm=(a,b,x)=>{x=Math.min(1,Math.max(0,(x-a)/(b-a)));return x*x*(3-2*x)};
// Cabelo em camadas: cada mecha nasce no couro cabeludo, acompanha a cabeca e termina em ponta fina.
export function cabelo(HR,o,r){const GA=[],c0=new T.Color(o.c),c1=new T.Color(o.c2||o.c),cr=V(o.cx||0,.88,-.42).normalize();
 const mecha=(d,L,w,q,F,e={})=>{const n=e.n||11,R=7,P=[],I=[],C=[];const lim=p=>{const z=p.z/HR,x=Math.abs(p.x)/HR;return(z>.42?o.fr+(e.df||0)+(o.vao||0)*(1-sm(0,.34,Math.abs(p.x/HR-(o.part||0)))):z>-.12?o.sd+sm(.42,-.1,z)*-.02:o.nk)*HR};
  const ph=r()*6.28,wa=(o.wave||0)*(.7+.6*r()),lf=(o.lift||.10)*(.75+.5*r())+(e.lf||0),fq=o.fq||1.4;
  const anda=(len,vis)=>{let p=d.clone().multiplyScalar(HR*1.03),dir=null,S=0;const pts=[];for(let i=0;i<=n;i++){const t=i/n,u=p.clone().normalize();let f=F(u,t);if(p.y/HR>-.05)f.addScaledVector(u,-f.dot(u));f.normalize();dir=dir?dir.lerp(f,.45).normalize():f.clone();pts.push([p.clone(),dir.clone(),u]);if(vis&&i>2&&p.y<lim(p))return S;const st=len/n;S+=st;p=p.clone().addScaledVector(dir,st);
     const h=HR*(1.045+(o.alto||0)*sm(.35,.95,u.y)+(e.base||0)+lf*Math.sin(Math.min(1,t*1.25+.08)*Math.PI*.62)+(o.tip||0)*sm(.6,1,t));const l=p.length();if(p.y/HR>-.12)p.multiplyScalar(h/l);else if(l<HR*1.05)p.multiplyScalar(HR*1.05/l)}return vis?S:pts};
  const S=anda(L,1),len=Math.max(HR*.34,Math.min(L,S*(.88+.2*r())));const pts=anda(len,0);
  for(let i=0;i<=n;i++){const t=i/n,[p,ta,u]=pts[i],sd=ta.clone().cross(u).normalize(),up=sd.clone().cross(ta).normalize(),wv=Math.sin(t*fq*6.28+ph)*wa*HR*sm(.05,.5,t);const c=p.clone().addScaledVector(sd,wv).addScaledVector(u,(o.cacho||0)*HR*Math.cos(t*fq*6.28+ph)*sm(.1,.5,t));const a=t<.32?.62+.38*sm(0,.32,t):Math.pow(1-(t-.32)/.68,.98),rr=w*a+.0006;
   for(let j=0;j<R;j++){const A=j/R*6.283,x=Math.cos(A)*rr,y=Math.sin(A)*rr*(o.esp||.34);P.push(c.x+sd.x*x+up.x*y,c.y+sd.y*x+up.y*y,c.z+sd.z*x+up.z*y);const k=(o.esc??.55)+(1-(o.esc??.55))*sm(0,.65,t)+(e.k||0),K=q?c1:c0;C.push(K.r*k,K.g*k,K.b*k);if(i<n){const a0=i*R+j,b0=i*R+(j+1)%R;I.push(a0,a0+R,b0,b0,a0+R,b0+R)}}}
  const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(P,3));g.setAttribute('color',new T.Float32BufferAttribute(C,3));g.setIndex(I);g.computeVertexNormals();GA.push(g)};
 // direcao do fio: sai do redemoinho, cai com o peso, abre na risca da frente
 const pt=o.part||0,Fx=j=>(u,t)=>{const f=u.clone().addScaledVector(cr,-u.dot(cr));if(f.lengthSq()<.01)f.set(j,0,.3);f.normalize();const fr=sm(.05,.6,u.z);f.x+=fr*(o.abre||0)*Math.sign(u.x-pt+1e-4)*sm(0,.12,Math.abs(u.x-pt))+fr*(o.lado||0)+j;f.y-=(o.peso??.5)*sm(.95,.2,u.y);f.y-=1.7*sm(.15,-.35,u.y);f.z-=o.tras?fr*o.tras:0;return f};
 const ax=V(1,0,0),qx=new T.Quaternion().setFromUnitVectors(V(0,1,0),cr);const rows=o.rows||[122,104,87,70,54,39,25,11];let id=0;
 rows.forEach((g,ri)=>{const th=g*Math.PI/180,N=Math.max(4,Math.round(Math.sin(th)*(o.dens||26)));for(let i=0;i<N;i++){const a=(i+(ri%2)*.5+(r()-.5)*.5)/N*6.283,tt=th+(r()-.5)*.16,d=V(Math.sin(tt)*Math.sin(a),Math.cos(tt),Math.sin(tt)*Math.cos(a)).applyQuaternion(qx);id++;
   if(d.z>.22&&d.y<.66-.14*Math.abs(d.x))continue;if(Math.abs(d.x)>.6&&d.z>-.32&&d.y<.26)continue;if(d.y<-.46)continue;
   const lat=sm(.55,.05,d.y);mecha(d,HR*(o.len||.95)*(.75+.5*r())*(1-(o.curtoLado||0)*lat),HR*(o.w||.115)*(.75+.5*r())*(1-(o.curtoLado||0)*.45*lat),o.mx?o.mx(d,id,r):0,Fx((r()-.5)*(o.solto||.5)),{base:.012*ri,lf:-(o.curtoLado||0)*.09*lat,k:-.10*lat+(r()-.5)*.12})}});
 // franja
 for(const f of o.franja||[]){const[x,y,L,w,q,df,j,bs]=f;mecha(V(x*.8,y,Math.sqrt(Math.max(.05,1-x*x*.64-y*y))).normalize(),HR*L,HR*w,q||0,Fx(j||0),{base:bs||.085,lf:o.topete||0,df:df||0,n:12,k:.05})}
 // coque baixo de fios soltos
 if(o.coque)for(let i=0;i<26;i++){const a=i*2.4,q=.25+r()*.6,ce=V(0,.72,-.98);const F=()=>V(Math.cos(a)*q,.55+Math.sin(a)*q*.8,-.45+.3*Math.sin(a*2));const n0=GA.length;mecha(V(ce.x+Math.cos(a)*.10,ce.y+Math.sin(a)*.10,ce.z).normalize(),HR*(.45+r()*.3),HR*.095,i%7===0?1:0,()=>V(Math.cos(a)*q,.35+Math.sin(a)*q,-.2),{lf:.20+.22*r(),base:.12})}
 return mergeGeometries(GA)}
