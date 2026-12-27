// Ícones e logo, a partir das imagens do app. Só precisa rodar se elas mudarem.
//   PACOTES=<pasta com node_modules> node gerador/icones.mjs <icone 1024.png> <logo.png>
import {createRequire} from 'module';import fs from 'fs';import path from 'path';
const sharp=createRequire(path.resolve(process.env.PACOTES||'.')+'/')('sharp');
const [icone,logo]=process.argv.slice(2),raiz=new URL('../',import.meta.url).pathname;
const png=l=>sharp(icone).resize(l,l,{kernel:'lanczos3'}).png({palette:l>48,quality:90,effort:10}).toBuffer();
fs.writeFileSync(raiz+'apple-touch-icon.png',await png(180));
for(const l of [192,512])fs.writeFileSync(`${raiz}img/icone-${l}.png`,await png(l));
// favicon.ico: cabeçalho de 6 bytes, 16 bytes por tamanho e os PNGs em seguida
const ts=[16,32,48],ps=await Promise.all(ts.map(png)),c=Buffer.alloc(6+16*ts.length);c.writeUInt16LE(1,2);c.writeUInt16LE(ts.length,4);
let pos=c.length;ps.forEach((p,i)=>{const o=6+16*i;c[o]=c[o+1]=ts[i];c.writeUInt16LE(1,o+4);c.writeUInt16LE(32,o+6);c.writeUInt32LE(p.length,o+8);c.writeUInt32LE(pos,o+12);pos+=p.length});
fs.writeFileSync(raiz+'favicon.ico',Buffer.concat([c,...ps]));
fs.writeFileSync(raiz+'img/logo.webp',await sharp(logo).resize(450,null,{kernel:'lanczos3'}).webp({nearLossless:true,quality:60,effort:6}).toBuffer());
