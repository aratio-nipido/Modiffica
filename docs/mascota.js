// Haru, la mascota de TallerAdam: guía por la página y responde preguntas ya escritas, sin inteligencia artificial.
// Para quitarla de la web basta con borrar la línea <script src="mascota.js"> de index.html.
{
const DIBUJO=`<svg aria-hidden="true" viewBox="0 0 200 236"><defs><path id="mt-cuerpo" d="M72 118C62 146 44 168 42 196C41 214 46 226 58 226H142C154 226 159 214 158 196C156 168 138 146 128 118Z"/><path id="mt-cola" d="M150 200C168 196 178 182 176 166C175 159 184 158 186 165C191 188 176 212 152 214Z"/><path id="mt-cabeza" d="M100 24C132 24 150 44 150 72C150 88 143 99 132 108C128 124 116 133 100 133C84 133 72 124 68 108C57 99 50 88 50 72C50 44 68 24 100 24Z"/><path id="mt-orejai" d="M74 30C58 24 38 34 18 58C14 63 16 67 22 69C34 73 42 80 47 90C50 95 55 94 56 88C58 72 64 52 74 30Z"/><path id="mt-orejad" d="M126 30C146 24 164 36 176 62C179 70 180 82 177 92C175 98 170 98 166 94C158 84 150 78 143 76C140 62 136 46 126 30Z"/><path id="mt-patai" d="M78 176C76 194 76 206 74 212C66 213 62 220 64 226H98C100 216 99 200 100 182"/><path id="mt-patad" d="M122 176C124 194 124 206 126 212C134 213 138 220 136 226H102C100 216 101 200 100 182"/></defs><g class="mt-borde" fill="#EEF2F0" stroke="#EEF2F0" stroke-width="11" stroke-linejoin="round"><use href="#mt-cuerpo"/><use href="#mt-cola" class="mt-cola"/><use href="#mt-patai" class="mt-pi"/><use href="#mt-patad" class="mt-pd"/><g class="mt-cab"><use href="#mt-cabeza"/><use href="#mt-orejai" class="mt-oi"/><use href="#mt-orejad" class="mt-od"/></g></g><use href="#mt-cola" class="mt-cola" fill="#fff" stroke="#1B2523" stroke-width="3.5" stroke-linejoin="round"/><clipPath id="mt-cc"><use href="#mt-cuerpo"/></clipPath><use href="#mt-cuerpo" fill="#fff"/><g clip-path="url(#mt-cc)"><path d="M126 118C120 142 128 166 144 176C156 182 170 172 170 150L150 110Z" fill="#1B2523"/><path d="M36 176C50 176 58 186 56 200C54 210 44 212 36 210Z" fill="#1B2523"/></g><g fill="none" stroke="#1B2523" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"><use href="#mt-cuerpo"/></g><g class="mt-pi"><use href="#mt-patai" fill="#fff" stroke="#1B2523" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M76 219v6M86 219v6" stroke="#1B2523" stroke-width="2.6" stroke-linecap="round"/><g fill="#1B2523"><circle cx="86" cy="196" r="2.2"/><circle cx="91" cy="206" r="1.6"/><circle cx="83" cy="207" r="1.4"/></g></g><g class="mt-pd"><use href="#mt-patad" fill="#fff" stroke="#1B2523" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M114 219v6M124 219v6" stroke="#1B2523" stroke-width="2.6" stroke-linecap="round"/><g fill="#1B2523"><circle cx="112" cy="193" r="1.7"/><circle cx="118" cy="203" r="2.3"/><circle cx="110" cy="208" r="1.4"/></g></g><path d="M66 128C84 142 116 142 134 128L137 140C128 150 114 170 100 178C86 170 72 150 63 140Z" fill="#1D5A4E" stroke="#1B2523" stroke-width="3.5" stroke-linejoin="round"/><g transform="translate(100 156) scale(.46) translate(-32 -33)"><path d="M16 50 32 13 48 50" fill="none" stroke="#EEF2F0" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M19 36H45" stroke="#E9A23B" stroke-width="7"/></g><g class="mt-cab"><g fill="#1B2523" stroke="#1B2523" stroke-width="3.5" stroke-linejoin="round"><use href="#mt-orejai" class="mt-oi"/><use href="#mt-orejad" class="mt-od"/></g><clipPath id="mt-ch"><use href="#mt-cabeza"/></clipPath><use href="#mt-cabeza" fill="#1B2523"/><g clip-path="url(#mt-ch)"><path d="M60 104C68 92 80 90 88 92L112 92C120 90 132 92 140 104L136 140H64Z" fill="#D98A4B"/><path d="M100 38C102 56 104 74 112 86C124 92 128 104 126 114C122 128 112 136 100 136C88 136 78 128 74 114C72 104 76 92 88 86C96 74 98 56 100 38Z" fill="#fff"/></g><path d="M55 91C58 98 63 104 68 108C72 124 84 133 100 133S128 124 132 108C137 104 142 98 145 91" fill="none" stroke="#1B2523" stroke-width="3.5" stroke-linecap="round"/><path d="M68 40Q56 56 53 78M132 40Q144 52 147 70" fill="none" stroke="#50605c" stroke-width="2.4" stroke-linecap="round"/><g class="mt-cejas"><ellipse cx="79" cy="54" rx="5" ry="3.6" fill="#D98A4B" transform="rotate(-18 79 54)"/><ellipse cx="121" cy="54" rx="5" ry="3.6" fill="#D98A4B" transform="rotate(18 121 54)"/></g><path class="mt-feliz" d="M68 76Q77 63 86 76M114 76Q123 63 132 76" fill="none" stroke="#fff" stroke-width="4.5" stroke-linecap="round"/><g class="mt-ojos"><circle cx="77" cy="73" r="9.5" fill="#fff"/><circle cx="123" cy="73" r="9.5" fill="#fff"/><g class="mt-pupila"><circle cx="78.5" cy="73.5" r="7.4" fill="#7A4522"/><circle cx="121.5" cy="73.5" r="7.4" fill="#7A4522"/><circle cx="78.5" cy="73.5" r="4.6" fill="#15100c"/><circle cx="121.5" cy="73.5" r="4.6" fill="#15100c"/><circle cx="81" cy="70.5" r="2.3" fill="#fff"/><circle cx="124" cy="70.5" r="2.3" fill="#fff"/></g></g><g class="mt-boca"><path d="M87 112Q100 120 113 112C113 124 108 130 100 130S87 124 87 112Z" fill="#5b1f22" stroke="#1B2523" stroke-width="3" stroke-linejoin="round"/><path d="M92 124Q100 117 108 124Q105 129 100 129T92 124Z" fill="#F08A86"/></g><g class="mt-llave" stroke="#1B2523" stroke-width="3.5" stroke-linejoin="round"><path d="M66 113H134A12 12 0 0 1 156 113L146 114V122L156 123A12 12 0 0 1 134 123H66A12 12 0 0 1 44 123L54 122V114L44 113A12 12 0 0 1 66 113Z" fill="#E9A23B"/></g><path class="mt-labio" d="M78 108C80 118 94 120 100 111C106 120 120 118 122 108L118 96H82Z" fill="#fff"/><path d="M78 109C80 119 94 121 100 111C106 121 120 119 122 109M100 111V104" fill="none" stroke="#1B2523" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/><path d="M88 95C88 89 94 87 100 87S112 89 112 95C112 101 105 106 100 106S88 101 88 95Z" fill="#1B2523"/><ellipse cx="96" cy="92" rx="3.6" ry="1.8" fill="#7d8b87"/><g fill="#1B2523"><circle cx="86" cy="108" r="1.2"/><circle cx="90" cy="112" r="1.2"/><circle cx="114" cy="108" r="1.2"/><circle cx="110" cy="112" r="1.2"/></g></g><g class="mt-bi"><path d="M-9 4C-9 -10 -9 -20 -12 -29C-15 -40 -8 -46 1 -46C10 -46 17 -40 14 -29C11 -20 10 -10 10 4" fill="#fff" stroke="#EEF2F0" stroke-width="11" stroke-linejoin="round"/><path d="M-9 4C-9 -10 -9 -20 -12 -29C-15 -40 -8 -46 1 -46C10 -46 17 -40 14 -29C11 -20 10 -10 10 4" fill="#fff" stroke="#1B2523" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/><path d="M-4 -45v7M6 -45v7" stroke="#1B2523" stroke-width="2.6" stroke-linecap="round"/><circle cx="-2" cy="-18" r="2" fill="#1B2523"/><circle cx="4" cy="-11" r="1.5" fill="#1B2523"/><circle cx="3" cy="-24" r="1.3" fill="#1B2523"/></g><g class="mt-bd"><path d="M-9 4C-9 -10 -9 -20 -12 -29C-15 -40 -8 -46 1 -46C10 -46 17 -40 14 -29C11 -20 10 -10 10 4" fill="#fff" stroke="#EEF2F0" stroke-width="11" stroke-linejoin="round"/><g class="mt-mano" transform="translate(1 -62) rotate(82) scale(.72) translate(-100 -118)" stroke="#1B2523" stroke-width="4.5" stroke-linejoin="round"><path d="M66 113H134A12 12 0 0 1 156 113L146 114V122L156 123A12 12 0 0 1 134 123H66A12 12 0 0 1 44 123L54 122V114L44 113A12 12 0 0 1 66 113Z" fill="#E9A23B"/></g><path d="M-9 4C-9 -10 -9 -20 -12 -29C-15 -40 -8 -46 1 -46C10 -46 17 -40 14 -29C11 -20 10 -10 10 4" fill="#fff" stroke="#1B2523" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/><path d="M-4 -45v7M6 -45v7" stroke="#1B2523" stroke-width="2.6" stroke-linecap="round"/><circle cx="-2" cy="-18" r="2" fill="#1B2523"/><circle cx="4" cy="-11" r="1.5" fill="#1B2523"/><circle cx="3" cy="-24" r="1.3" fill="#1B2523"/></g></svg>`;

// Cada pregunta: texto, respuesta y botones que llevan a una parte de la página (texto, selector).
const PREGUNTAS=[
["¿Qué programa necesito?","Para cambiar, firmar o juntar PDF, Modiffica. Para descargar vídeos y música, Atrapa.",[["Ver Modiffica","#modiffica"],["Ver Atrapa","#atrapa"]]],
["¿Es gratis?","Sí, los dos. No tienen anuncios ni versión de pago.",[["Conocer a Adam","#quien"]]],
["¿Por qué sale un aviso azul al instalar?","Windows avisa cuando un programa es nuevo y poca gente lo ha descargado. Con Modiffica desde Microsoft Store no sale. Si has bajado un instalador desde esta página, pulsa «Más información» y después «Ejecutar de todas formas».",[["Leer más","#confianza"]]],
["¿Modiffica sube mis PDF a Internet?","No. Tus PDF se quedan en tu ordenador.",[["Leer más","#confianza"]]],
["¿Funciona en Mac o en el móvil?","No, los dos programas son solo para Windows.",[]],
["Algo no me funciona","Escribe a Adam a afamiober@gmail.com. Cuéntale qué programa es y qué estabas haciendo.",[["Ir a Contacto","#contacto"]]]];

const PASEO=[
["#herramientas","Aquí puedes probar Modiffica. Pulsa una herramienta y verás cómo se usa."],
["#pdf24","Aquí Adam lo compara con PDF24, con lo bueno y lo malo de cada uno."],
["#pasos","Esto es Atrapa. Pulsa cada paso para ver cómo se descarga un vídeo."],
["#confianza","Lee esto antes de instalar. Explica el aviso azul de Windows."],
["#contacto","Y si algo falla, aquí tienes cómo escribir a Adam."]];

const estilo=document.createElement('style');
estilo.textContent=`
.mascota{position:fixed;z-index:20;right:max(16px,env(safe-area-inset-right));bottom:max(12px,env(safe-area-inset-bottom));display:flex;flex-direction:column;align-items:flex-end;gap:10px;pointer-events:none}
.mascota>*{pointer-events:auto}
.mascota[hidden],.mascota [hidden]{display:none}
.mascota button{font:inherit;color:inherit;cursor:pointer}
.mt-perro{width:104px;padding:0;border:0;background:none;line-height:0;transition:transform .2s}
.mt-perro:hover{transform:translateY(-3px)}
.mt-perro svg{width:100%;overflow:visible}
.mt-globo{position:relative;width:min(360px,calc(100vw - 32px));max-height:min(520px,calc(100dvh - 160px));overflow-y:auto;padding:18px;background:var(--fondo);color:var(--tinta);border:2px solid var(--tinta);border-radius:16px;font-size:16px;line-height:1.45}
.mt-globo h2{font-size:19px;letter-spacing:0;line-height:1.25;padding-right:40px}
.mt-globo h2:focus{outline:none}
.mt-globo p{margin-top:8px}
.mt-cerrar{position:absolute;top:6px;right:6px;width:44px;height:44px;border:0;background:none;display:grid;place-items:center;border-radius:10px}
.mt-cerrar:hover{background:color-mix(in srgb,var(--tinta) 10%,transparent)}
.mt-lista{display:grid;gap:6px;margin-top:14px}
.mt-lista button,.mt-fila button{min-height:44px;padding:8px 14px;border:1.5px solid var(--linea);border-radius:10px;background:none;text-align:left;font-weight:600;line-height:1.25}
.mt-lista button:hover,.mt-fila button:hover{border-color:var(--tinta)}
.mt-fila{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}
.mascota button.mt-si{background:var(--naranja);border-color:var(--naranja);color:#12352F}
.mascota button.mt-si:hover{background:#f4b75c}
.mascota button.mt-esconde{display:block;min-height:44px;margin:6px 0 -10px;padding:0;border:0;background:none;color:var(--suave);font-size:15px;text-decoration:underline;text-underline-offset:.2em}
.mt-llega{animation:mt-llega 1.8s ease-out}
@keyframes mt-llega{0%,55%{box-shadow:0 0 0 4px var(--naranja)}to{box-shadow:0 0 0 4px transparent}}
.mt-boca,.mt-mano,.mt-feliz,.mt-habla .mt-llave,.mt-golpe .mt-llave,.mt-alegre .mt-ojos{display:none}
.mt-habla .mt-boca,.mt-golpe .mt-mano,.mt-alegre .mt-feliz{display:inline}
.mt-boca{transform-origin:100px 111px}.mt-cejas{transform-origin:100px 60px}
.mt-oi{transform-origin:66px 38px}.mt-od{transform-origin:134px 38px}
.mt-pi{transform-origin:88px 180px}.mt-pd{transform-origin:112px 180px}
.mt-pupila{transform:translate(var(--mx,0px),var(--my,0px))}
/* Poses */
.mt-bi,.mt-bd,.mt-saluda .mt-pd,.mt-golpe .mt-pd,.mt-susto .mt-pd,.mt-susto .mt-pi{display:none}
.mt-saluda .mt-bd,.mt-golpe .mt-bd,.mt-susto .mt-bd,.mt-susto .mt-bi{display:inline}
.mt-bd{transform:translate(131px,166px) rotate(48deg) scale(1.15)}
.mt-bi{transform:translate(69px,166px) rotate(-48deg) scale(-1.15,1.15)}
.mt-golpe .mt-bd{transform:translate(131px,166px) rotate(28deg) scale(1.15)}
.mt-golpe.mt-da .mt-bd{transform:translate(131px,166px) rotate(82deg) scale(1.15)}
.mt-susto .mt-oi{transform:rotate(24deg)}.mt-susto .mt-od{transform:rotate(-24deg)}
.mt-susto .mt-cejas,.mt-pena .mt-cejas{transform:translateY(-6px)}
.mt-pena .mt-oi{transform:rotate(-13deg)}.mt-pena .mt-od{transform:rotate(13deg)}
.mt-pena .mt-boca{transform:scale(.5,.55)}
.mt-aire .mt-oi{transform:rotate(26deg)}.mt-aire .mt-od{transform:rotate(-26deg)}
.mt-aire .mt-pi{transform:translate(-5px,-9px) rotate(14deg)}.mt-aire .mt-pd{transform:translate(5px,-9px) rotate(-14deg)}
.mt-cola{transform-origin:150px 212px}.mt-ojos{transform-origin:100px 73px}.mt-cab{transform-origin:100px 130px}
@media(prefers-reduced-motion:no-preference){
  .mt-ojos{animation:mt-ojos 4.5s infinite}
  .mt-cab{transition:transform .35s cubic-bezier(.3,1.5,.6,1);animation:mt-respira 3.2s ease-in-out infinite alternate}
  .mt-pi,.mt-pd,.mt-oi,.mt-od,.mt-cejas{transition:transform .18s cubic-bezier(.3,1.5,.6,1)}
  .mt-bd{transition:transform .09s ease-in}
  .mt-pupila{transition:transform .2s ease-out}
  .mt-oi{animation:mt-oreja 7s 2s infinite}.mt-od{animation:mt-oreja 9s 5s infinite reverse}
  .mt-cola{animation:mt-coleo 8s 1s ease-in-out infinite}
  .mt-habla .mt-boca{animation:mt-charla .26s ease-in-out 9 alternate}
  .mt-charla .mt-boca{animation-iteration-count:infinite}
  .mt-saluda .mt-bd{animation:mt-saluda .26s ease-in-out infinite alternate}
  .mt-anda .mt-pi{animation:mt-paso .3s ease-in-out infinite}.mt-anda .mt-pd{animation:mt-paso .3s -.15s ease-in-out infinite}
  .mt-anda .mt-cab{animation:mt-vaiven .3s ease-in-out infinite alternate}
  .mt-sacude .mt-cab{animation:mt-sacude .13s linear infinite alternate}
  .mt-sacude .mt-oi,.mt-sacude .mt-od{animation:mt-aleteo .13s linear infinite alternate}
  .mt-perro:hover .mt-cab,.mt-habla .mt-cab{transform:rotate(-5deg)}
  .mt-perro:hover .mt-cola,.mt-habla .mt-cola{animation:mt-cola .32s ease-in-out 8 alternate}
}
@keyframes mt-ojos{0%,95%,to{transform:none}97.5%{transform:scaleY(.08)}}
@keyframes mt-respira{from{translate:0 0}to{translate:0 -2px}}
@keyframes mt-oreja{0%,92%,to{rotate:0deg}94%{rotate:9deg}96%{rotate:-4deg}98%{rotate:6deg}}
@keyframes mt-coleo{0%,70%,to{rotate:0deg}74%,82%,90%{rotate:11deg}78%,86%,94%{rotate:-5deg}}
@keyframes mt-charla{from{scale:1 .35}to{scale:1 1}}
@keyframes mt-saluda{from{transform:translate(131px,166px) rotate(30deg) scale(1.15)}to{transform:translate(131px,166px) rotate(66deg) scale(1.15)}}
@keyframes mt-paso{0%,50%,to{translate:0 0}25%{translate:0 -10px}}
@keyframes mt-vaiven{from{rotate:-4deg}to{rotate:4deg}}
@keyframes mt-sacude{from{rotate:-11deg}to{rotate:11deg}}
@keyframes mt-aleteo{from{rotate:-16deg}to{rotate:16deg}}
@keyframes mt-cola{from{transform:rotate(-6deg)}to{transform:rotate(12deg)}}
@media(max-width:520px){.mt-perro{width:76px}.mt-globo{padding:14px;max-height:calc(100dvh - 130px)}}
@media(prefers-reduced-motion:reduce){.mt-perro{transition:none}.mt-llega{animation:none}}
@media print{.mascota{display:none}}`;
document.head.append(estilo);

const crea=(tipo,clase,texto)=>{const e=document.createElement(tipo);if(clase)e.className=clase;if(texto)e.textContent=texto;if(tipo==='button')e.type='button';return e};
const quieto=matchMedia('(prefers-reduced-motion:reduce)');
const caja=crea('aside','mascota');caja.setAttribute('aria-label','Ayuda');
const globo=crea('div','mt-globo');globo.id='mt-globo';globo.hidden=true;
const perro=crea('button','mt-perro');perro.innerHTML=DIBUJO;
perro.setAttribute('aria-label','Preguntar a Haru');
perro.setAttribute('aria-controls','mt-globo');perro.setAttribute('aria-expanded','false');
caja.append(globo,perro);

const boton=(texto,clase,alPulsar)=>{const b=crea('button',clase,texto);b.addEventListener('click',alPulsar);return b};
function ir(sel){
  const e=document.querySelector(sel);
  e.scrollIntoView({block:'start'});
  e.classList.remove('mt-llega');void e.offsetWidth;e.classList.add('mt-llega');
}
// Cambia lo que dice el globo y lleva el foco a su título, para que también lo lea un lector de pantalla.
function di(titulo,...partes){
  const h=crea('h2','',titulo);h.tabIndex=-1;
  const x=boton('','mt-cerrar',cierra);x.setAttribute('aria-label','Cerrar');
  x.innerHTML='<svg width="18" height="18" viewBox="0 0 18 18" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M3 3l12 12M15 3 3 15"/></svg>';
  globo.replaceChildren(h,...partes,x);globo.scrollTop=0;h.focus({preventScroll:true});
}
function abre(){
  globo.hidden=false;perro.classList.add('mt-habla');perro.setAttribute('aria-expanded','true');inicio();
}
function cierra(){
  globo.hidden=true;perro.classList.remove('mt-habla');perro.setAttribute('aria-expanded','false');perro.focus({preventScroll:true});
}
function inicio(){
  const lista=crea('div','mt-lista');
  lista.append(boton('Enséñame la página','mt-si',()=>paseo(0)),...PREGUNTAS.map(p=>boton(p[0],'',()=>responde(p))));
  di('Soy Haru. ¿Te ayudo?',lista,...(quieto.matches?[]:[boton('Repetir mi entrada','mt-esconde',()=>{cierra();entrada()})]),boton('Esconder a Haru','mt-esconde',()=>esconde(true)));
}
function responde([pregunta,respuesta,sitios]){
  const fila=crea('div','mt-fila');
  fila.append(...sitios.map(([t,s])=>boton(t,'mt-si',()=>{if(innerWidth<=520)cierra();ir(s)})),boton('Otra pregunta','',inicio));
  di(pregunta,crea('p','',respuesta),fila);
}
function paseo(n){
  const fila=crea('div','mt-fila'),ultimo=n===PASEO.length-1;
  if(n)fila.append(boton('Atrás','',()=>paseo(n-1)));
  fila.append(ultimo?boton('Terminar','mt-si',cierra):boton('Siguiente','mt-si',()=>paseo(n+1)));
  di(`Parada ${n+1} de ${PASEO.length}`,crea('p','',PASEO[n][1]),fila);
  ir(PASEO[n][0]);
}

// Si la persona la esconde, se recuerda en su navegador. El pie de página permite volver a sacarla.
const CLAVE='mascota-escondida';
const guarda=v=>{try{v?localStorage.setItem(CLAVE,'1'):localStorage.removeItem(CLAVE)}catch{}};
const vuelve=crea('a','','Mostrar a Haru');vuelve.href='#';
vuelve.addEventListener('click',e=>{e.preventDefault();esconde(false);perro.focus({preventScroll:true})});
function esconde(v){if(v)cierra();caja.hidden=v;vuelve.hidden=!v;vuelve.style.display=v?'':'none';guarda(v)}
document.querySelector('footer .dentro').append(vuelve);
let escondida=false;try{escondida=localStorage.getItem(CLAVE)==='1'}catch{}
esconde(escondida);

perro.addEventListener('click',()=>globo.hidden?abre():cierra());
caja.addEventListener('keydown',e=>{if(e.key==='Escape'&&!globo.hidden)cierra()});
document.body.append(caja);
addEventListener('pointermove',e=>{
  if(quieto.matches||caja.hidden)return;
  const r=perro.getBoundingClientRect(),x=e.clientX-r.left-r.width/2,y=e.clientY-r.top-r.height/3,d=Math.hypot(x,y)||1,k=Math.min(1,d/60)*2.2;
  perro.style.setProperty('--mx',x/d*k+'px');perro.style.setProperty('--my',y/d*k+'px');
},{passive:true});
perro.addEventListener('pointerenter',e=>{if(e.pointerType==='mouse')perro.classList.add('mt-alegre')});
perro.addEventListener('pointerleave',()=>perro.classList.remove('mt-alegre'));

// Entrada de Haru: rompe la pared detrás del título, la arregla, se presenta y salta a su esquina.
// Sale sola en la primera visita. Después solo si alguien pulsa «Repetir mi entrada».
const VISTA='haru-entrada-vista';
const LLAVE='<svg viewBox="42 104 116 28"><path d="M66 113H134A12 12 0 0 1 156 113L146 114V122L156 123A12 12 0 0 1 134 123H66A12 12 0 0 1 44 123L54 122V114L44 113A12 12 0 0 1 66 113Z" fill="#E9A23B" stroke="#1B2523" stroke-width="3.5" stroke-linejoin="round"/></svg>';
const MARTILLO='<svg viewBox="0 0 60 60"><g stroke="#1B2523" stroke-width="3.5" stroke-linejoin="round"><path d="M27 20h8v36h-8z" fill="#D98A4B"/><path d="M12 6h30l8 8-8 8H12z" fill="#b3c4be"/></g></svg>';
const TUERCA='<svg viewBox="0 0 40 40"><path d="M12 4h16l9 16-9 16H12L3 20z M20 13a7 7 0 1 0 .1 0z" fill="#EEF2F0" fill-rule="evenodd" stroke="#1B2523" stroke-width="3.5" stroke-linejoin="round"/></svg>';
const PARED=`<svg viewBox="-60 -40 320 316"><defs>
<pattern id="he-lad" width="44" height="28" patternUnits="userSpaceOnUse"><path d="M0 0h44v28H0z" fill="#25594d"/><path d="M0 1h44M0 15h44M12 1v14M34 15v14" stroke="#0d2823" stroke-width="2.5"/></pattern></defs>
<g class="he-grietas" fill="none" stroke="#050f0d" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"><path pathLength="1" d="M100 110 84 76 96 52 74 20 80-14"/><path pathLength="1" d="M100 110 134 88 158 98 196 62 232 58"/><path pathLength="1" d="M100 110 128 148 120 174 156 206 152 250"/><path pathLength="1" d="M100 110 58 122 38 108-2 132-44 122"/><path pathLength="1" d="M100 110 72 150 78 184 40 214"/></g>
<g class="he-hueco"><path d="M66-8 104 2 146-10 170 16 200 22 196 60 212 98 184 124 194 160 214 176 200 226 164 246 122 238 84 250 44 238 14 236 26 190 8 160 34 124-6 92 0 50 30 34Z" fill="url(#he-lad)" stroke="#0d2823" stroke-width="3" stroke-linejoin="round"/>
<g fill="#040c0a" stroke="#040c0a" stroke-width="10" stroke-linejoin="round"><use href="#mt-cuerpo"/><use href="#mt-cola"/><use href="#mt-cabeza"/><use href="#mt-orejai"/><use href="#mt-orejad"/></g></g>
<g class="he-tablas" fill="#5f3c1b" stroke="#1B2523" stroke-width="4" stroke-linejoin="round">${[[30,-9],[92,7],[152,-5],[206,10]].map(([y,g])=>`<g transform="translate(100 ${y}) rotate(${g})"><g class="he-tabla"><path d="M-122-17 118-19 124-4 120 17-118 19-124 4Z"/><path d="M-90-4Q-20-12 40-3T100-4M-100 8Q-30 2 80 8" fill="none" stroke="#40270f" stroke-width="2.5"/><circle cx="-106" r="4" fill="#EEF2F0" stroke-width="2.5"/><circle cx="106" r="4" fill="#EEF2F0" stroke-width="2.5"/></g></g>`).join('')}</g></svg>`;
const NUBE=`<svg viewBox="0 0 300 260"><g fill="#EEF2F0" stroke="#1B2523" stroke-width="9">${[[70,90,48],[130,60,52],[200,70,50],[242,128,46],[208,192,50],[138,204,46],[68,170,52]].map(([x,y,r],i)=>`<circle class="he-bola" style="--i:${i}" cx="${x}" cy="${y}" r="${r}"/>`).join('')}</g><path d="M60 80H240V200H60z" fill="#EEF2F0"/><path d="M108 112a40 34 0 1 1 28 62M176 92a30 26 0 0 1 22 40" fill="none" stroke="#8fa39c" stroke-width="7" stroke-linecap="round"/></svg>`;

estilo.textContent+=`
.portada{isolation:isolate}
.he-pared,.he-frente,.he-frente>*{position:absolute}
.he-pared{z-index:-1;pointer-events:none}
.he-pared svg,.he-frente svg{display:block;width:100%;overflow:visible}
.he-grietas path{stroke-dasharray:1;stroke-dashoffset:1}
.he-hueco,.he-tabla{opacity:0}
.he-frente{z-index:19;left:0;top:0;width:100%;height:0;overflow-x:clip;pointer-events:none}
.he-frente>*{left:0;top:0}
.he-haru{transform-origin:50% 100%}
.he-cuerpo{transform-origin:50% 100%}
.he-mira .mt-pupila{transform:translate(2px,-1.8px)}
.he-mira .mt-cab{transform:rotate(7deg)!important}
.he-aparte{opacity:.1;transition:opacity .3s}
.he-casco{fill:#25594d;stroke:#0d2823;stroke-width:3;stroke-linejoin:round}
.he-bola{transform-box:fill-box;transform-origin:center;animation:he-bola .22s calc(var(--i)*-.06s) infinite alternate}
.he-grito{font-weight:900;font-size:clamp(30px,3.4vw,46px);line-height:1;color:var(--naranja);-webkit-text-stroke:7px #1B2523;paint-order:stroke fill;white-space:nowrap;letter-spacing:.01em}
.he-dice{padding:14px 18px;background:var(--fondo);color:var(--tinta);border:2px solid var(--tinta);border-radius:16px;font-size:17px;line-height:1.4;box-shadow:0 0 0 2px var(--fondo)}
.he-dice b{display:block;font-size:22px;line-height:1.2;margin-bottom:4px}
.he-ups{font-weight:800;font-size:20px}
.he-salta{position:fixed;z-index:21;right:max(16px,env(safe-area-inset-right));bottom:max(16px,env(safe-area-inset-bottom));min-height:44px;padding:8px 16px;font:inherit;font-size:16px;font-weight:700;border:2px solid var(--tinta);border-radius:10px;background:var(--fondo);color:var(--tinta);cursor:pointer}
@keyframes he-bola{from{transform:scale(.88)}to{transform:scale(1.1)}}
@media print{.he-pared,.he-frente,.he-salta{display:none}}`;

let enMarcha=false;
async function entrada(){
  if(enMarcha)return;
  enMarcha=true;
  try{localStorage.setItem(VISTA,'1')}catch{}
  scrollTo({top:0,behavior:'instant'});
  const cabecera=document.querySelector('.portada'),titulo=document.querySelector('.marca'),nombre=titulo.querySelector('.nombre');
  const vivas=[];let corta,cortada=false;
  const corte=new Promise((_,no)=>corta=()=>{cortada=true;no(corta)});corte.catch(()=>{});
  const espera=ms=>Promise.race([new Promise(si=>setTimeout(si,ms)),corte]);
  const mueve=(e,pasos,ms,mas={})=>{const a=e.animate(pasos,{duration:ms,fill:'forwards',easing:'ease-out',...mas});vivas.push(a);return a};

  const t=titulo.getBoundingClientRect(),n=nombre.getBoundingClientRect(),c=cabecera.getBoundingClientRect(),ancho=document.documentElement.clientWidth;
  const alto=Math.min(240,Math.max(168,ancho*.19)),lado=alto*200/236;
  const columna=titulo.parentElement.getBoundingClientRect(),y0=t.top+t.height/2+scrollY;
  const x0=Math.max((t.left+n.right)/2,n.right-lado*.55);                          // donde se abre el agujero
  // Haru se queda a la izquierda: al lado del título si hay margen y, si no, debajo. Nunca sobre la captura.
  const margen=t.left>lado+24;
  const x1=margen?t.left-lado*.55:t.left+lado*.46,y1=margen?y0+alto*.2:t.bottom+scrollY+alto/2;
  const textos=[...titulo.parentElement.children].filter(e=>e!==titulo);

  const pared=crea('div','he-pared');pared.innerHTML=PARED;pared.setAttribute('aria-hidden','true');
  Object.assign(pared.style,{width:lado*1.6+'px',left:x0-c.left-lado*.8+'px',top:y0-(c.top+scrollY)-alto/2-lado*.2+'px'});
  const frente=crea('div','he-frente');
  const pon=(clase,html,w)=>{const e=crea('div',clase);e.innerHTML=html;if(w)e.style.width=w+'px';e.setAttribute('aria-hidden','true');frente.append(e);return e};
  const en=(x,y,mas='')=>`translate(${x}px,${y}px) ${mas}`;
  const salta=boton('Saltar la entrada','he-salta',()=>corta());
  const tecla=e=>{if(e.key==='Escape')corta()},baja=()=>{if(scrollY>y1)corta()};
  addEventListener('keydown',tecla);addEventListener('scroll',baja,{passive:true});
  caja.style.visibility='hidden';
  cabecera.append(pared);document.body.append(frente,salta);

  // La copia lleva sus propios ids: si usara los recortes del dibujo de la esquina, que está oculto, perdería los colores de la cara.
  const haru=pon('he-haru','<div class="he-cuerpo">'+DIBUJO.replace(/mt-(cuerpo|cola|cabeza|orejai|orejad|patai|patad|cc|ch)(?=["\)])/g,(m,q,i,todo)=>todo.slice(i-7,i)==='class="'?m:'he-'+m)+'</div>',lado),cuerpo=haru.firstChild;haru.style.opacity=0;
  let hx=x0-lado/2,hy=y0-alto/2;
  const temblor=f=>[titulo,pared].forEach(e=>mueve(e,[0,-1,1,-.7,.6,-.3,0].map((k,i)=>({transform:`translate(${k*f}px,${(i%2?1:-1)*k*f*.6}px) rotate(${k*f*.12}deg)`})),380,{fill:'none'}));
  const grieta=(a,b)=>pared.querySelectorAll('.he-grietas path').forEach(p=>mueve(p,[{strokeDashoffset:a},{strokeDashoffset:b}],160));
  const grito=(texto,x,y,giro,ms=620)=>{const g=pon('he-grito','');g.textContent=texto;const w=g.offsetWidth;x=Math.max(8,Math.min(x-w/2,ancho-w-8));
    mueve(g,[{transform:en(x,y,`rotate(${giro}deg) scale(.3)`),opacity:1},{transform:en(x,y-10,`rotate(${giro}deg) scale(1.15)`),opacity:1,offset:.25},{transform:en(x,y-14,`rotate(${giro}deg)`),opacity:1,offset:.75},{transform:en(x,y-26,`rotate(${giro}deg)`),opacity:0}],ms)};
  const vuela=(e,x,y,dx,sube,cae,giro,ms)=>mueve(e,[{transform:en(x,y),opacity:1,easing:'cubic-bezier(.2,.7,.5,1)'},{transform:en(x+dx*.55,y-sube,`rotate(${giro*.5}deg)`),opacity:1,offset:.4,easing:'cubic-bezier(.5,0,.8,.4)'},{transform:en(x+dx,y+cae,`rotate(${giro}deg)`),opacity:0}],ms);
  const cascotes=(cuantos,fuerza)=>{for(let i=0;i<cuantos;i++){const p=pon('',`<svg viewBox="0 0 30 24"><path class="he-casco" d="${['M3 5 26 2 28 19 6 22Z','M4 4 20 3 27 14 12 21Z','M6 3 25 7 22 21 3 17Z'][i%3]}"/></svg>`,10+Math.random()*20*fuerza),a=Math.random()*2-1;
    vuela(p,x0+a*lado*.4,y0+(Math.random()-.5)*alto*.6,a*lado*(1+fuerza),alto*(.2+Math.random()*.5)*fuerza,alto*(.7+Math.random()*.5),a*700,800+Math.random()*400)}};
  // Un salto: se agacha, vuela en arco, cae y rebota.
  const brinca=(x,y,ms,sube,escala=1)=>{
    mueve(haru,[{transform:en(hx,hy)},{transform:en((hx+x)/2,Math.min(hy,y)-sube,`scale(${(1+escala)/2})`),easing:'ease-in'},{transform:en(x,y,`scale(${escala})`)}],ms);
    mueve(cuerpo,[{transform:'scale(1.12,.84)'},{transform:'scale(.92,1.1)',offset:.2},{transform:'scale(.94,1.08)',offset:.8},{transform:'scale(1.14,.82)',offset:.92},{transform:'none'}],ms*1.2,{fill:'none'});
    const antes=cuerpo.className;cuerpo.classList.add('mt-aire');hx=x;hy=y;return espera(ms*.85).then(()=>{cuerpo.className=antes;return espera(ms*.35)})};
  const pose=(...c)=>cuerpo.className=['he-cuerpo',...c].join(' ');
  // Anda hasta un sitio moviendo las patas y balanceándose.
  const anda=async(x,y,ms,...mas)=>{pose('mt-anda',...mas);mueve(haru,[{transform:en(hx,hy)},{transform:en(x,y)}],ms,{easing:'ease-in-out'});
    mueve(cuerpo,[{transform:'rotate(-4deg)'},{transform:'rotate(4deg)'}],150,{fill:'none',iterations:Math.round(ms/150),direction:'alternate'});hx=x;hy=y;await espera(ms)};
  const letra=nombre.firstElementChild;

  try{
    // Golpes desde detrás de la pared.
    temblor(5);grieta(1,.6);grito('¡Pum!',x0-lado*.5,y0-alto*.42,-10,480);cascotes(3,.4);await espera(560);
    temblor(9);grieta(.6,0);grito('¡Pum!',x0+lado*.5,y0-alto*.38,8,480);cascotes(5,.6);await espera(620);
    // La rompe, y el agujero se queda con su silueta.
    temblor(16);mueve(pared.querySelector('.he-hueco'),[{opacity:1},{opacity:1}],1);cascotes(22,1);grito('¡Cataplum!',x0,y0-alto*.5,-6,900);
    mueve(haru,[{transform:en(hx,hy,'scale(.5)'),opacity:1},{transform:en(hx,hy,'scale(1.22)'),opacity:1,offset:.45},{transform:en(hx,hy),opacity:1}],420);
    pose('mt-susto');await espera(750);
    // Se sacude el polvo.
    pose('mt-sacude');cascotes(6,.35);await espera(560);
    textos.forEach(e=>e.classList.add('he-aparte'));pose();await brinca(x1-lado/2,y1-alto/2,480,alto*.3);
    // Mira lo que ha hecho.
    await espera(120);pose('he-mira');await espera(380);pose('he-mira','mt-habla','mt-pena');
    const ups=pon('he-dice he-ups','');ups.textContent='¡Ups!';const ux=hx+lado*.95,uy=hy+alto*.12;
    mueve(ups,[{transform:en(ux,uy+12,'scale(.4)')},{transform:en(ux,uy)}],180);await espera(1050);ups.remove();
    // Se pone a arreglarlo dentro de una nube de polvo.
    await anda(x0-lado/2,y0-alto/2,620,'he-mira');pose('mt-golpe');
    const nw=Math.min(lado*1.75,ancho-16),nx=Math.max(8,Math.min(x0-nw/2,columna.right-nw)),ny=y0-nw*.43,nube=pon('',NUBE,nw);
    mueve(nube,[{transform:en(nx,ny,'scale(.2)')},{transform:en(nx,ny)}],180);await espera(180);const bx=hx,by=hy;
    const ruidos=['¡Clonc!','¡Pam!','¡Ñiiic!','¡Toc!','¡Pam!'];
    for(let i=0;i<5;i++){
      const s=i%2?1:-1;temblor(6);
      mueve(nube,[{transform:en(nx,ny)},{transform:en(nx+s*10,ny-8,`rotate(${s*4}deg) scale(1.05)`)},{transform:en(nx,ny)}],400);
      grito(ruidos[i],x0+s*nw*.42,y0-alto*(.5-.17*(i%3)),s*10,560);
      const h=pon('',[LLAVE,MARTILLO,TUERCA][i%3],[76,46,26][i%3]);vuela(h,x0-20,y0-30,-s*nw*.75,alto*.7,alto*.8,-s*560,900);
      const u=pon('',TUERCA,18);vuela(u,x0,y0-20,s*nw*.6,alto*.5,alto*.9,s*800,800);
      // A ratos asoma por un lado de la nube.
      if(i%2){const ax=Math.max(4,bx-nw*.6),ay=Math.max(4,by-alto*.2);mueve(haru,[{transform:en(bx,by)},{transform:en(ax,ay,'rotate(-16deg)'),offset:.4},{transform:en(ax,ay,'rotate(-10deg)'),offset:.65},{transform:en(bx,by)}],420)}
      cuerpo.classList.toggle('mt-da',i%2===0);
      await espera(430);
    }
    pared.querySelectorAll('.he-tabla').forEach(e=>mueve(e,[{opacity:1},{opacity:1}],1));
    mueve(letra,[{transform:'none'},{transform:'translateY(.1em) rotate(-30deg)'}],1);
    pose();hx=x1-lado/2;hy=y1-alto/2;mueve(haru,[{transform:en(hx,hy)},{transform:en(hx,hy)}],1);
    mueve(nube,[{transform:en(nx,ny),opacity:1},{transform:en(nx,ny-14,'scale(1.3)'),opacity:0}],380);await espera(700);
    // Queda una letra torcida: un toque y listo.
    pose('he-mira');await espera(450);pose('he-mira','mt-golpe');await espera(380);pose('he-mira','mt-golpe','mt-da');await espera(80);
    const l=letra.getBoundingClientRect();grito('¡Toc!',l.left+l.width/2,l.top+scrollY-34,-8,600);temblor(3);
    mueve(letra,[{transform:'translateY(.1em) rotate(-30deg)'},{transform:'rotate(14deg)',offset:.4},{transform:'rotate(-7deg)',offset:.7},{transform:'none'}],420);await espera(700);
    // Se presenta.
    pose('mt-habla','mt-charla','mt-saluda');
    const dice=pon('he-dice','<b>¡Hola! Soy Haru</b>Perdón por el agujero, ya está arreglado. Te acompaño por la página y respondo las preguntas más frecuentes.');
    dice.removeAttribute('aria-hidden');dice.setAttribute('role','status');
    const dx0=Math.max(hx+lado+6,t.left),libre=columna.right-dx0,cabe=libre>=200,dw=cabe?Math.min(340,libre):Math.min(360,ancho-32);
    dice.style.width=dw+'px';
    const dx=cabe?dx0:Math.max(16,t.left),dy=cabe?t.bottom+scrollY+12:hy+alto+10;
    mueve(dice,[{transform:en(dx,dy+14,'scale(.6)'),opacity:0},{transform:en(dx,dy),opacity:1}],240,{easing:'cubic-bezier(.3,1.5,.6,1)'});
    await espera(2600);pose('mt-habla','mt-charla');await espera(2600);pose('mt-habla','mt-alegre');await espera(1500);
    dice.remove();pose();
    mueve(pared,[{opacity:1},{opacity:0}],700);
    // Salta a su esquina.
    textos.forEach(e=>e.classList.remove('he-aparte'));
    const r=perro.getBoundingClientRect(),k=r.height/alto;
    await brinca(r.left+r.width/2-lado/2,r.bottom+scrollY-alto,750,alto*.5,k);
  }catch(e){if(e!==corta)console.error(e)}
  finally{
    vivas.forEach(a=>a.cancel());textos.forEach(e=>e.classList.remove('he-aparte'));pared.remove();frente.remove();
    const conFoco=document.activeElement===salta;salta.remove();
    removeEventListener('keydown',tecla);removeEventListener('scroll',baja);
    caja.style.visibility='';enMarcha=false;if(conFoco)perro.focus({preventScroll:true});
  }
}

let vista=false;try{vista=localStorage.getItem(VISTA)==='1'}catch{}
if(!vista&&!escondida&&!quieto.matches&&!location.hash){
  // Espera a que termine de escribirse el título. Si la persona ya ha bajado, no la interrumpe.
  caja.style.visibility='hidden';
  setTimeout(()=>{caja.style.visibility='';if(scrollY<40&&!document.hidden)entrada()},2300);
}
}
