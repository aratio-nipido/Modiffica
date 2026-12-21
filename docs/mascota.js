// Mascota de TallerAdam: guía por la página y responde preguntas ya escritas, sin inteligencia artificial.
// Para quitarla de la web basta con borrar la línea <script src="mascota.js"> de index.html.
{
const DIBUJO=`<svg aria-hidden="true" viewBox="0 0 200 236"><defs><path id="mt-cuerpo" d="M72 118C62 146 44 168 42 196C41 214 46 226 58 226H142C154 226 159 214 158 196C156 168 138 146 128 118Z"/><path id="mt-cola" d="M150 200C168 196 178 182 176 166C175 159 184 158 186 165C191 188 176 212 152 214Z"/><path id="mt-cabeza" d="M100 24C132 24 150 44 150 72C150 88 143 99 132 108C128 124 116 133 100 133C84 133 72 124 68 108C57 99 50 88 50 72C50 44 68 24 100 24Z"/><path id="mt-orejai" d="M74 30C58 24 38 34 18 58C14 63 16 67 22 69C34 73 42 80 47 90C50 95 55 94 56 88C58 72 64 52 74 30Z"/><path id="mt-orejad" d="M126 30C146 24 164 36 176 62C179 70 180 82 177 92C175 98 170 98 166 94C158 84 150 78 143 76C140 62 136 46 126 30Z"/></defs><g class="mt-borde" fill="#EEF2F0" stroke="#EEF2F0" stroke-width="11" stroke-linejoin="round"><use href="#mt-cuerpo"/><use href="#mt-cola" class="mt-cola"/><g class="mt-cab"><use href="#mt-cabeza"/><use href="#mt-orejai"/><use href="#mt-orejad"/></g></g><use href="#mt-cola" class="mt-cola" fill="#fff" stroke="#1B2523" stroke-width="3.5" stroke-linejoin="round"/><clipPath id="mt-cc"><use href="#mt-cuerpo"/></clipPath><use href="#mt-cuerpo" fill="#fff"/><g clip-path="url(#mt-cc)"><path d="M126 118C120 142 128 166 144 176C156 182 170 172 170 150L150 110Z" fill="#1B2523"/><path d="M36 176C50 176 58 186 56 200C54 210 44 212 36 210Z" fill="#1B2523"/></g><g fill="none" stroke="#1B2523" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"><use href="#mt-cuerpo"/><path d="M78 176C76 194 76 206 74 212C66 213 62 220 64 226H98C100 216 99 200 100 182C101 200 100 216 102 226H136C138 220 134 213 126 212C124 206 124 194 122 176" fill="#fff"/><path d="M76 219v6M86 219v6M114 219v6M124 219v6" stroke-width="2.6"/></g><g fill="#1B2523"><circle cx="86" cy="196" r="2.2"/><circle cx="91" cy="206" r="1.6"/><circle cx="83" cy="207" r="1.4"/><circle cx="112" cy="193" r="1.7"/><circle cx="118" cy="203" r="2.3"/><circle cx="110" cy="208" r="1.4"/></g><path d="M66 128C84 142 116 142 134 128L137 140C128 150 114 170 100 178C86 170 72 150 63 140Z" fill="#1D5A4E" stroke="#1B2523" stroke-width="3.5" stroke-linejoin="round"/><g transform="translate(100 156) scale(.46) translate(-32 -33)"><path d="M16 50 32 13 48 50" fill="none" stroke="#EEF2F0" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M19 36H45" stroke="#E9A23B" stroke-width="7"/></g><g class="mt-cab"><g fill="#1B2523" stroke="#1B2523" stroke-width="3.5" stroke-linejoin="round"><use href="#mt-orejai" class="mt-oi"/><use href="#mt-orejad" class="mt-od"/></g><clipPath id="mt-ch"><use href="#mt-cabeza"/></clipPath><use href="#mt-cabeza" fill="#1B2523"/><g clip-path="url(#mt-ch)"><path d="M60 104C68 92 80 90 88 92L112 92C120 90 132 92 140 104L136 140H64Z" fill="#D98A4B"/><path d="M100 38C102 56 104 74 112 86C124 92 128 104 126 114C122 128 112 136 100 136C88 136 78 128 74 114C72 104 76 92 88 86C96 74 98 56 100 38Z" fill="#fff"/></g><path d="M55 91C58 98 63 104 68 108C72 124 84 133 100 133S128 124 132 108C137 104 142 98 145 91" fill="none" stroke="#1B2523" stroke-width="3.5" stroke-linecap="round"/><path d="M68 40Q56 56 53 78M132 40Q144 52 147 70" fill="none" stroke="#50605c" stroke-width="2.4" stroke-linecap="round"/><ellipse cx="79" cy="54" rx="5" ry="3.6" fill="#D98A4B" transform="rotate(-18 79 54)"/><ellipse cx="121" cy="54" rx="5" ry="3.6" fill="#D98A4B" transform="rotate(18 121 54)"/><g class="mt-ojos"><circle cx="77" cy="73" r="9.5" fill="#fff"/><circle cx="123" cy="73" r="9.5" fill="#fff"/><circle cx="78.5" cy="73.5" r="7.4" fill="#7A4522"/><circle cx="121.5" cy="73.5" r="7.4" fill="#7A4522"/><circle cx="78.5" cy="73.5" r="4.6" fill="#15100c"/><circle cx="121.5" cy="73.5" r="4.6" fill="#15100c"/><circle cx="81" cy="70.5" r="2.3" fill="#fff"/><circle cx="124" cy="70.5" r="2.3" fill="#fff"/></g><g class="mt-boca"><path d="M87 112Q100 120 113 112C113 124 108 130 100 130S87 124 87 112Z" fill="#5b1f22" stroke="#1B2523" stroke-width="3" stroke-linejoin="round"/><path d="M92 124Q100 117 108 124Q105 129 100 129T92 124Z" fill="#F08A86"/></g><g class="mt-llave" stroke="#1B2523" stroke-width="3.5" stroke-linejoin="round"><path d="M66 113H134A12 12 0 0 1 156 113L146 114V122L156 123A12 12 0 0 1 134 123H66A12 12 0 0 1 44 123L54 122V114L44 113A12 12 0 0 1 66 113Z" fill="#E9A23B"/></g><path class="mt-labio" d="M78 108C80 118 94 120 100 111C106 120 120 118 122 108L118 96H82Z" fill="#fff"/><path d="M78 109C80 119 94 121 100 111C106 121 120 119 122 109M100 111V104" fill="none" stroke="#1B2523" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/><path d="M88 95C88 89 94 87 100 87S112 89 112 95C112 101 105 106 100 106S88 101 88 95Z" fill="#1B2523"/><ellipse cx="96" cy="92" rx="3.6" ry="1.8" fill="#7d8b87"/><g fill="#1B2523"><circle cx="86" cy="108" r="1.2"/><circle cx="90" cy="112" r="1.2"/><circle cx="114" cy="108" r="1.2"/><circle cx="110" cy="112" r="1.2"/></g></g></svg>`;

// Cada pregunta: texto, respuesta y botones que llevan a una parte de la página (texto, selector).
const PREGUNTAS=[
["¿Qué programa necesito?","Para cambiar, firmar o juntar PDF, Modiffica. Para descargar vídeos y música, Atrapa.",[["Ver Modiffica","#modiffica"],["Ver Atrapa","#atrapa"]]],
["¿Es gratis?","Sí, los dos. No tienen anuncios ni versión de pago.",[["Conocer a Adam","#quien"]]],
["¿Por qué sale un aviso azul al instalar?","Windows avisa cuando un programa es nuevo y poca gente lo ha descargado. Si lo has bajado desde esta página, pulsa «Más información» y después «Ejecutar de todas formas».",[["Leer más","#confianza"]]],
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
.mt-boca,.mt-habla .mt-llave{display:none}
.mt-habla .mt-boca{display:inline}
.mt-cola{transform-origin:150px 212px}.mt-ojos{transform-origin:100px 73px}.mt-cab{transform-origin:100px 130px}
@media(prefers-reduced-motion:no-preference){
  .mt-ojos{animation:mt-ojos 4.5s infinite}
  .mt-cab{transition:transform .35s cubic-bezier(.3,1.5,.6,1)}
  .mt-perro:hover .mt-cab,.mt-habla .mt-cab{transform:rotate(-5deg)}
  .mt-perro:hover .mt-cola,.mt-habla .mt-cola{animation:mt-cola .32s ease-in-out 8 alternate}
}
@keyframes mt-ojos{0%,95%,to{transform:none}97.5%{transform:scaleY(.08)}}
@keyframes mt-cola{from{transform:rotate(-6deg)}to{transform:rotate(12deg)}}
@media(max-width:520px){.mt-perro{width:76px}.mt-globo{padding:14px;max-height:calc(100dvh - 130px)}}
@media(prefers-reduced-motion:reduce){.mt-perro{transition:none}.mt-llega{animation:none}}
@media print{.mascota{display:none}}`;
document.head.append(estilo);

const crea=(tipo,clase,texto)=>{const e=document.createElement(tipo);if(clase)e.className=clase;if(texto)e.textContent=texto;if(tipo==='button')e.type='button';return e};
const caja=crea('aside','mascota');caja.setAttribute('aria-label','Ayuda');
const globo=crea('div','mt-globo');globo.id='mt-globo';globo.hidden=true;
const perro=crea('button','mt-perro');perro.innerHTML=DIBUJO;
perro.setAttribute('aria-label','Preguntar a la mascota de TallerAdam');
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
  di('¡Hola! ¿Te ayudo?',lista,boton('Esconder la mascota','mt-esconde',()=>esconde(true)));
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
const vuelve=crea('a','','Mostrar la mascota');vuelve.href='#';
vuelve.addEventListener('click',e=>{e.preventDefault();esconde(false);perro.focus({preventScroll:true})});
function esconde(v){if(v)cierra();caja.hidden=v;vuelve.hidden=!v;vuelve.style.display=v?'':'none';guarda(v)}
document.querySelector('footer .dentro').append(vuelve);
let escondida=false;try{escondida=localStorage.getItem(CLAVE)==='1'}catch{}
esconde(escondida);

perro.addEventListener('click',()=>globo.hidden?abre():cierra());
caja.addEventListener('keydown',e=>{if(e.key==='Escape'&&!globo.hidden)cierra()});
document.body.append(caja);
}
