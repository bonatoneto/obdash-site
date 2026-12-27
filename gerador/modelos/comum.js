{
/* o seletor de idioma fecha com Esc, ao clicar fora e ao sair dele com o teclado */
const d=document.querySelector('.idioma');
document.addEventListener('click',e=>{if(!d.contains(e.target))d.open=false});
d.addEventListener('keydown',e=>{if(e.key==='Escape'&&d.open){d.open=false;d.firstElementChild.focus()}});
d.addEventListener('focusout',e=>{if(e.relatedTarget&&!d.contains(e.relatedTarget))d.open=false});
}
