// Corta as fontes para os caracteres que o site usa, nos cinco idiomas. Só precisa rodar se entrar um caractere novo:
// o gerar.py avisa quando um texto usa algo que está fora desta lista.
//   PACOTES=<pasta com node_modules> node gerador/fontes.mjs <pasta com os .ttf originais>
import {createRequire} from 'module';import fs from 'fs';import path from 'path';
const corta=createRequire(path.resolve(process.env.PACOTES||'.')+'/')('subset-font');
const origem=process.argv[2],destino=new URL('../fontes/',import.meta.url).pathname;
const letras=fs.readFileSync(new URL('caracteres.txt',import.meta.url),'utf8').replace(/\n/g,'');
for(const nome of ['Barlow-Medium','Barlow-Bold','ChakraPetch-Bold','JetBrainsMono-SemiBold']){
 const f=await corta(fs.readFileSync(path.join(origem,nome+'.ttf')),letras,{targetFormat:'woff2',noLayoutClosure:true});
 fs.writeFileSync(destino+nome+'.woff2',f);console.log(nome,f.length);
}
