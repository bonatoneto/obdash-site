// Prepara as telas do app para o site: três larguras em AVIF e uma em WebP, de reserva, em img/telas/<idioma>/.
// Só precisa rodar quando as telas mudarem. Usa o pacote "sharp", instalado fora deste repositório:
//   PACOTES=<pasta com node_modules> node gerador/imagens.mjs <pasta com as telas em português e as subpastas en, es, fr e de> [só estes nomes...]
import {createRequire} from 'module';import fs from 'fs';import path from 'path';
const sharp=createRequire(path.resolve(process.env.PACOTES||'.')+'/')('sharp');
const [origem,...so]=process.argv.slice(2),destino=new URL('../img/telas/',import.meta.url).pathname;
// nome: [larguras em AVIF, largura do WebP]. As de enfeite, atrás do painel do topo, só têm a menor.
const PE=[[320,640,960],640],TELAS={'02-cidade':[[320],320],'02-editar':PE,'04-puxada':PE,'05-falhas':PE,'05-falha-detalhe':PE,'06-telemetria':[[640,1240],1240],
 '02-boost':PE,'02-turbo':PE,'08-saude':PE,'09-viagem':PE,'10-conexao':PE,'11-preparar':PE,'12-apagar':PE};
// telas de guias que só existem em português
const SO_PT=['02-boost','02-turbo'];
const fila=[];
for(const idioma of ['pt','en','es','fr','de'])for(const [nome,[larguras,reserva]] of Object.entries(TELAS)){
 const arquivo=[idioma==='pt'?'':idioma,idioma==='pt'?'pt-BR':idioma].map(p=>path.join(origem,p,nome+'.png')).find(fs.existsSync);
 if(!arquivo||(idioma!=='pt'&&SO_PT.includes(nome))||(so.length&&!so.includes(nome)))continue;
 const pasta=destino+idioma+'/';fs.mkdirSync(pasta,{recursive:true});
 for(const l of larguras)fila.push(()=>sharp(arquivo).resize(l,null,{kernel:'lanczos3'}).avif({quality:58,effort:5,chromaSubsampling:'4:4:4'}).toFile(`${pasta}${nome}-${l}.avif`));
 fila.push(()=>sharp(arquivo).resize(reserva,null,{kernel:'lanczos3'}).webp({quality:78,effort:6}).toFile(`${pasta}${nome}-${reserva}.webp`));
}
console.log(fila.length,'arquivos');
await Promise.all([1,2,3].map(async()=>{for(let f;f=fila.shift();)await f()}));
