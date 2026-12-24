const{chromium}=require('playwright'),fs=require('fs');const[,,mode,...a]=process.argv;
(async()=>{const b=await chromium.launch(),p=await b.newPage();p.on('pageerror',e=>console.log('ERRO',e.stack||e));p.on('console',m=>console.log(m.text()));
const font=fs.readFileSync('../dl/mont.ttf').toString('base64');await p.setContent('<canvas id=c width=1080 height=1920></canvas>');
await p.evaluate(async f=>{const x=new FontFace('Mont',`url(data:font/ttf;base64,${f})`,{weight:'100 900'});await x.load();document.fonts.add(x)},font);
await p.addScriptTag({content:'const VO='+fs.readFileSync('vo.json')+';'+fs.readFileSync('eng.js')+fs.readFileSync('filme.js')});
await p.evaluate(()=>{prep();window.C=document.getElementById('c').getContext('2d')});
const n=await p.evaluate(()=>Math.round(DUR*30));let L=mode==='prev'?a.map(x=>Math.round(+x*30)):[...Array(n).keys()].filter(i=>i%+a[1]===+a[0]);if(mode==='info'){console.log(n);L=[]}
for(const i of L){const s=await p.evaluate(i=>{quadro(C,i/30+1e-4);return document.getElementById('c').toDataURL('image/jpeg',.95)},i);fs.writeFileSync(`${process.env.OUT||(mode==='prev'?'p':'f')}/${String(i).padStart(4,'0')}.jpg`,Buffer.from(s.split(',')[1],'base64'))}
await b.close()})()
