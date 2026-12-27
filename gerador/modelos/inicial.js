{
const $=i=>document.getElementById(i);

/* link da loja: ?de=nome vira a campanha nos relatórios da App Store Connect, depois de preencher PT com o "provider token" */
const PT='';
if(PT){
const de=(new URLSearchParams(location.search).get('de')||'site').replace(/[^\w-]/g,'').slice(0,30)||'site';
document.querySelectorAll('[data-loja]').forEach(a=>a.href+=`?pt=${PT}&ct=${de}&mt=8`);
}

/* adaptador: o CSS já mostra a resposta certa; trocar o texto faz o leitor de tela anunciar */
const R=Object.fromEntries([...$('resp').children].map(r=>[r.className.slice(2),r]));
const responde=()=>$('resp').replaceChildren(R[document.querySelector('[name=tipo]:checked').value]);
document.querySelectorAll('[name=tipo]').forEach(i=>i.addEventListener('change',responde));
if(!$('t-ble').checked)responde();

/* painel ao vivo: uma aceleração de exemplo, em laço. 20 quadros por segundo bastam, e só muda na tela o que mudou de valor */
const L=[...document.querySelectorAll('.luz i')],K=[0,118,65,46,34],F=[0,1,2].map(c=>new Intl.NumberFormat(document.documentElement.lang,{minimumFractionDigits:c,maximumFractionDigits:c}));
const antes={},muda=(n,v,f)=>{if(antes[n]!==v){antes[n]=v;f(v)}},texto=(i,x,c=0)=>muda(i,F[c].format(x).replace('-','−'),v=>$(i).firstChild.data=v);
const e={v:72,m:2,b:1.18,p:100,g:.38,ar:35,cat:526,sobe:true,troca:0};
function desenha(){
const rpm=Math.max(850,e.v*K[e.m]);
texto('rpm',Math.round(rpm/10)*10);texto('vel',e.v);texto('marcha',e.m);texto('boost',e.b,2);texto('pedal',e.p);texto('g',Math.abs(e.g),2);
texto('ar',e.ar);texto('cat',e.cat);texto('rail',60+Math.max(0,e.b)*119);
const x=(e.b+1)/2.6*100,a=Math.min(38.5,x),z=Math.max(38.5,x);
muda('arco',`0 ${a.toFixed(1)} ${(z-a).toFixed(1)} 200`,v=>$('arco').setAttribute('stroke-dasharray',v));
muda('cor',e.b<0?'#8c9aab':'#0695f2',v=>$('arco').setAttribute('stroke',v));
muda('mist',e.p<=60,v=>$('mist').classList.toggle('leve',v));
muda('luz',Math.round(rpm/500),n=>L.forEach((l,i)=>l.classList.toggle('on',i<n)));
}
function passo(d){
const alvo=e.sobe&&e.troca<=0;e.troca-=d;
e.p+=((alvo?100:e.sobe?20:0)-e.p)*Math.min(1,d*9);
const ac=alvo?[0,21,15,10.5,7][e.m]:e.sobe?0:-13;e.v+=ac*d;e.g+=(ac/35.3-e.g)*Math.min(1,d*6);
e.b+=((alvo?1.24:e.sobe?.55:-.62)-e.b)*Math.min(1,d*(alvo?3.2:5));
e.ar+=((alvo?41:34)-e.ar)*d*.12;e.cat+=((alvo?610:520)-e.cat)*d*.1;
const r=e.v*K[e.m];
if(e.sobe&&r>6350&&e.m<4){e.m++;e.troca=.28}
if(e.sobe&&e.v>134)e.sobe=false;
if(!e.sobe&&e.m>1&&r<1900)e.m--;
if(!e.sobe&&e.v<24){e.sobe=true;e.m=1}
}
const botao=$('pausa'),pausar=botao.textContent;
let ligado=!matchMedia('(prefers-reduced-motion:reduce)').matches,visivel=false,ult=0,quadro=0;
const roda=t=>{if(!ligado||!visivel){quadro=0;return}if(t-ult>=48){passo(Math.min(.06,(t-ult)/1000));ult=t;desenha()}quadro=requestAnimationFrame(roda)};
const vai=()=>{if(ligado&&visivel&&!quadro){ult=performance.now();quadro=requestAnimationFrame(roda)}botao.textContent=ligado?pausar:botao.dataset.mover};
botao.addEventListener('click',()=>{ligado=!ligado;vai()});
vai();botao.style.visibility='visible';
/* começa depois que a página carregou, para não disputar com o que aparece primeiro */
const olha=()=>new IntersectionObserver(([x])=>{visivel=x.isIntersecting;vai()}).observe($('vivo'));
document.readyState==='complete'?olha():addEventListener('load',olha);
}
