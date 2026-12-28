// Imagens de 1200×630 que aparecem quando alguém manda o link: uma por idioma para a inicial e para cada guia.
// Usa o próprio site gerado (painel, telas, fontes e cores). Rode depois do gerar.py, com o site servido no computador:
//   PACOTES=<pasta com node_modules e Playwright> node gerador/compartilhar.mjs http://localhost:4180
// Para refazer só uma, ponha o nome no fim, como comparativo-pt.
import {createRequire} from 'module';import fs from 'fs';import path from 'path';
const pede=createRequire(path.resolve(process.env.PACOTES||'.')+'/'),{chromium}=pede('playwright'),sharp=pede('sharp');
const base=process.argv[2]||'http://localhost:4180',raiz=new URL('../',import.meta.url).pathname,saida=raiz+'img/compartilhar/';
fs.mkdirSync(saida,{recursive:true});
const ids=['pt','en','es','fr','de'],textos=Object.fromEntries(ids.map(i=>[i,JSON.parse(fs.readFileSync(`${raiz}gerador/textos/${i}.json`))]));
const guia=(g,i)=>Object.fromEntries(fs.readFileSync(`${raiz}gerador/guias/${g}.${i}.html`,'utf8').split('\n---\n')[0].split('\n').map(l=>l.split(/: (.*)/s)));
const CSS=`body{width:1200px;height:630px;overflow:hidden;margin:0;position:relative;background:radial-gradient(60% 90% at 100% 60%,color-mix(in srgb,var(--c) 42%,transparent),transparent),radial-gradient(60% 80% at 0 0,#0d4f86,transparent),radial-gradient(60% 60% at 40% 120%,#6d3c06,transparent),#04060a}
.og{position:absolute;left:64px;top:58px;bottom:54px;display:flex;flex-direction:column;z-index:2}.og>img{width:330px;height:auto}
.og h1{font-size:var(--t);line-height:1;margin:auto 0;max-width:none;text-wrap:balance}.og p{font:700 30px/1.25 Texto;color:#fff;max-width:none;margin:0}
.og h1 b{font-size:1em;margin:0;line-height:1}.palco{position:absolute;perspective:1800px}.palco .fone{width:100%}`;
const fila=ids.flatMap(i=>[['inicial',i],...['comparativo','adaptador','luz','cronometro','turbo'].filter(g=>fs.existsSync(`${raiz}gerador/guias/${g}.${i}.html`)).map(g=>[g,i])]).filter(x=>!process.argv[3]||x.join('-')===process.argv[3]);
const b=await chromium.launch({channel:'chrome'}).catch(()=>chromium.launch());
await Promise.all([1,2,3].map(async()=>{
 const c=await b.newContext({viewport:{width:1200,height:630},deviceScaleFactor:1,reducedMotion:'reduce'}),p=await c.newPage();
 for(let x;x=fila.shift();){
  const [g,i]=x,t=textos[i],d=g==='inicial'?null:guia(g,i);
  await p.goto(base+(d?'/'+d.url:i==='pt'?'/':`/${i}/`),{waitUntil:'load'});
  await p.addStyleTag({content:CSS});
  await p.evaluate(async({d,t})=>{
   const f=(d?document.querySelector('.corpo .fone'):document.querySelector('#vivo .fone')).cloneNode(true);
   // no guia, a tela que representa a página é a que está em "tela:"
   if(d){const q=[...document.querySelectorAll('.corpo .fone')].find(e=>e.innerHTML.includes(d.tela+'-'));if(q)f.replaceWith(f.innerHTML=q.innerHTML);f.querySelectorAll('source').forEach(s=>s.srcset=s.srcset.replace(/.*, (\S+-960\.avif) 960w/,'$1'));f.querySelector('img').loading='eager'}
   const palco=document.createElement('div');palco.className='palco';palco.append(f);
   palco.style.cssText=d?'right:74px;top:64px;width:330px':'right:-150px;top:210px;width:800px';
   f.style.transform=d?'rotateY(-16deg) rotate(5deg)':'rotateX(8deg) rotateY(-12deg) rotate(-3deg)';
   const o=document.createElement('div');o.className='og';
   o.innerHTML='<img src="/img/logo.webp" alt=""><h1></h1><p></p>';
   const h=o.querySelector('h1');
   if(d){h.textContent=d.curto;h.style.cssText='width:690px;--t:66px'}else{h.append(t.h1[0]);const s=document.createElement('b');s.textContent=t.h1[1];h.append(s);h.style.cssText='width:580px;--t:74px;margin:44px 0 auto'}
   o.querySelector('p').textContent=d?'obdash.com.br':t.oque;if(!d)o.querySelector('p').style.cssText='max-width:330px';
   document.body.replaceChildren(o,palco);
   await document.fonts.ready;await Promise.all([...document.images].map(m=>m.decode()));
   for(let n=parseInt(getComputedStyle(h).fontSize);n>40&&(h.scrollWidth>h.clientWidth||h.offsetHeight>330);n-=2)h.style.setProperty('--t',n+'px');
  },{d,t});
  await sharp(await p.screenshot()).jpeg({quality:84,mozjpeg:true,chromaSubsampling:'4:4:4'}).toFile(`${saida}${g}-${i}.jpg`);
 }
}));
await b.close();console.log(fs.readdirSync(saida).length,'imagens');
