# junta: utilidades do filme 1 + cenas novas (cenas.js)
s=open('../d4/filme.js').read()
a=s.index("// ================= estudio e sala");b=s.index("// ================= textos")
s=s[:a]+s[b:]
i=s.index("// ================= CENAS");U=s[:i];R=s[i:]
def tira(ini,fim):
    x=R.index(ini);return R[x:R.index(fim,x)]
X=tira("// chute generico","const forca=")+tira("function voa(","const d11=")+tira("const SALTO=","SC[18]=")+tira("const bolaFogo=","SC[34]=")
def r(a,b,n=1):
    global U
    assert U.count(a)==n,(U.count(a),a[:80]);U=U.replace(a,b)
r("impacto,palco,","impacto,palco,loft,touro,correntes,");r("from './m4.js';","from './m4.js';\nimport {sets} from './sets.js';")
r("const IMP={","const TO=touro(sc),CO=correntes(sc),G_=sets(sc);\nconst IMP={")
r("const mundo=(b,p)=>V(...p).applyEuler(b.g.rotation).add(b.g.position);","const mundo=(b,p)=>{b.g.updateMatrixWorld(true);return b.g.localToWorld(V(...p))};")
r("ESTU.visible=false;COL.visible=false;","for(const k in G_)if(k!=='ceu')G_[k].visible=false;G_.ceu(null);TO.set([0,-99,0],0,1,'#fff',0,0);CO.set([]);lagr.visible=false;bot.visible=false;EST.userData.rede([0,1],0);sc.fog.color.set('#120b34');P.fill_&&0;for(const k in B)B[k].g.traverse(o=>{});")
# close: altura automatica
a=U.index("// ================= closes");C=U[a:];U=U[:a]
C=C.replace("return{f:(u,t,d)=>{const x=u/d","return{f:(u,t,d)=>{if(o.ini)o.ini(u,t,d);const x=u/d").replace("const a=lerp(o.a0??-.34,o.a1??-.10,e),D=lerp(o.d0??2.25,o.d1??1.75,e)","const HC=mundo(B[k],B[k].H.position.toArray()),es=B[k].g.scale.y*(B[k].hs/.8);const a=lerp(o.a0??-.34,o.a1??-.10,e),D=lerp(o.d0??2.25,o.d1??1.75,e)*es")
C=C.replace("const ty=y+(o.ty??1.545)","const ty=HC.y-.03+(o.ty||0)").replace("const tg=[ps[0]+sd[0]*off,ty,ps[2]+sd[2]*off]","const bx=HC.x,bz=HC.z,tg=[bx+sd[0]*off,ty,bz+sd[2]*off]")
C=C.replace("FG[0].set([ps[0]","if(o.fg!==0)FG[0].set([ps[0]").replace("emb(br,c,1.1,","emb(br,c,o.em??1.1,").replace("const ep=B[k].H.localToWorld(","B[k].g.updateMatrixWorld(true);const ep=B[k].H.localToWorld(").replace("pos({dof:1.3,foco:D-.2","pos({dof:o.dof??1.3,foco:D-.2")
C=C.replace("else barras(c,1)","else if(o.bar!==0)barras(c,o.bar??1)").replace("Lz([ps[0],1.5,ps[2]]","Lz([ps[0],HC.y,ps[2]]").replace("i:3.8})","i:o.i??3.8})")
C=C.replace("y+2.5,ps","HC.y+1,ps").replace("y+1.1,ps","HC.y-.45,ps")
s=U+C+"const SC={};\nconst lagr=mesh(new T.SphereGeometry(.011,12,10).scale(.8,1.35,.5),new T.MeshBasicMaterial({color:new T.Color(.62,.80,.98)}));sc.add(lagr);\n"+X.replace("const X=","const X=")+open('cenas.js').read()
F=R[R.index("const ORD="):]
F=F.replace("const[k,o,n,s,nar]of LN","const[k,o,n,s,nar,D0]of LN").replace("D=Math.max(VO[n].length/30,.9)+.1","D=D0||Math.max(VO[n].length/30,.9)+.1").replace("if(k!==47)COL.userData.j.forEach(q=>q.visible=true);","")
a=F.index("const NB=");b=F.index("window.cenaEm");F=F[:a]+F[b:]
open('filme.js','w').write(s+F)
