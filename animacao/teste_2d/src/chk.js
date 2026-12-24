const{chromium}=require('playwright'),fs=require('fs');const[,,mode,...a]=process.argv;
(async()=>{const b=await chromium.launch(),p=await b.newPage();p.on('pageerror',e=>console.log('ERRO',e.stack||e));p.on('console',m=>console.log(m.text()));
const font=fs.readFileSync('../dl/mont.ttf').toString('base64');await p.setContent('<canvas id=c width=1080 height=1920></canvas>');
await p.evaluate(async f=>{const x=new FontFace('Mont',`url(data:font/ttf;base64,${f})`,{weight:'100 900'});await x.load();document.fonts.add(x)},font);
await p.addScriptTag({content:'const VO='+fs.readFileSync('vo.json')+';'+fs.readFileSync('eng.js')+fs.readFileSync('filme.js')});
await p.evaluate(()=>{prep();window.C=document.getElementById('c').getContext('2d')});
const n=await p.evaluate(()=>Math.round(DUR*30));let L=mode==='prev'?a.map(x=>Math.round(+x*30)):[...Array(n).keys()].filter(i=>i%+a[1]===+a[0]);if(mode==='info'){console.log(n);L=[]}
console.log(await p.evaluate(()=>{const X=(a,b,c,d)=>{const o=(p,q,r)=>(q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]);return o(a,b,c)*o(a,b,d)<0&&o(c,d,a)*o(c,d,b)<0};const c0=corpo;let cruz=0,n=0,mx=0,prev=null;
corpo=(c,w,P,e,o)=>{window.LOG=[];c0(c,w,P,e,o);if(w==='ivar'){const[a,b]=LOG;n++;for(const i of[0,1])for(const j of[0,1])if(X(a[i],a[i+1],b[j],b[j+1]))cruz++}};
for(let i=175;i<264;i++)quadro(C,i/30+1e-4);return 'corpos do goleiro '+n+' | bracos cruzados '+cruz}));L=[];for(const i of L){const s=await p.evaluate(i=>{quadro(C,i/30+1e-4);return document.getElementById('c').toDataURL('image/jpeg',.95)},i);fs.writeFileSync(`${process.env.OUT||(mode==='prev'?'p':'f')}/${String(i).padStart(4,'0')}.jpg`,Buffer.from(s.split(',')[1],'base64'))}
await b.close()})()
