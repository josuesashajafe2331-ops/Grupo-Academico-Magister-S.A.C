// Chats: se actualizan cada 1,5 s y conservan lo abierto y lo escrito aunque se recargue la página.
const caja = document.getElementById('chats'), aviso = document.getElementById('aviso');
const leer = k => JSON.parse(sessionStorage.getItem(k) || '{}');
const guardar = (k, v) => sessionStorage.setItem(k, JSON.stringify(v));
let ultimo = null, turno = 0, enviando = 0, cola = Promise.resolve();

function restaurar() {
  const abiertos = leer('abiertos'), borradores = leer('borradores');
  document.querySelectorAll('main details[id]').forEach(d => { if (d.id in abiertos) d.open = abiertos[d.id]; });
  document.querySelectorAll('[data-k]').forEach(c => { if (c.dataset.k in borradores) c.value = borradores[c.dataset.k]; });
}

function pintar(html) {
  if (html === ultimo) return;
  ultimo = html;
  const foco = document.activeElement, clave = foco && foco.dataset.k, pos = clave ? foco.selectionStart : 0;
  caja.innerHTML = html;
  restaurar();
  if (clave) { const c = document.querySelector(`[data-k="${clave}"]`); if (c) { c.focus(); c.setSelectionRange(pos, pos); } }
  const n = document.getElementById('cuentas').dataset;
  document.querySelectorAll('[data-cuenta]').forEach(e => e.textContent = n[e.dataset.cuenta]);
}

async function actualizar() {
  const mio = ++turno;
  try {
    const r = await fetch('/chats?v=' + caja.dataset.vista, { cache: 'no-store', signal: AbortSignal.timeout(10000) });
    if (r.status === 401) return location.assign('/login');
    const html = await r.text();
    // Mientras hay un envío en camino no se repinta, para no quitar el mensaje que se está enviando.
    if (r.ok && mio === turno && !enviando) pintar(html);
  } catch (e) { /* sin conexión: se reintenta en el siguiente turno */ }
}

document.addEventListener('toggle', e => {
  if (e.target.id) guardar('abiertos', { ...leer('abiertos'), [e.target.id]: e.target.open });
}, true);
document.addEventListener('input', e => {
  if (e.target.dataset.k) guardar('borradores', { ...leer('borradores'), [e.target.dataset.k]: e.target.value });
});
document.addEventListener('click', e => {
  if (!e.target.matches('[data-cerrar]')) return;
  const d = e.target.closest('details'), c = d.querySelector('[data-k]');
  if (d.classList.contains('editor')) { // Cancelar la edición descarta lo escrito
    const b = leer('borradores');
    delete b[c.dataset.k];
    guardar('borradores', b);
    c.value = c.defaultValue;
  }
  d.open = false;
});

// ===== Envío: el mensaje aparece al instante y se manda en orden =====
document.addEventListener('submit', e => {
  const f = e.target;
  if (!f.matches('[data-chat]')) return;
  e.preventDefault();
  if (f.dataset.preguntar && !confirm(f.dataset.preguntar)) return;
  const datos = new FormData(f), campos = [...f.querySelectorAll('[data-k]')];
  const responder = f.getAttribute('action') === '/chat/responder';
  const boton = f.querySelector('button');
  let burbuja = null;
  aviso.textContent = '';
  if (responder) {
    const texto = datos.get('texto').trim();
    if (!texto) return;
    burbuja = document.createElement('div');
    burbuja.className = 'rounded-xl p-3 opacity-60 ' + (f.dataset.yo === 'Administración' ? 'bg-emerald-50' : 'bg-slate-100');
    const p = document.createElement('p'), autor = document.createElement('b'), estado = document.createElement('span');
    p.className = 'whitespace-pre-line';
    autor.textContent = f.dataset.yo + ':';
    estado.className = 'text-xs text-slate-500';
    estado.textContent = ' Enviando…';
    p.append(autor, ' ' + texto, estado);
    burbuja.append(p);
    (f.previousElementSibling || f).before(burbuja);
    const b = leer('borradores');
    campos.forEach(c => { delete b[c.dataset.k]; c.value = ''; });
    guardar('borradores', b);
  } else boton.disabled = true;
  enviando++;
  cola = cola.then(() => enviar(f, datos, campos, burbuja, boton));
});

async function enviar(f, datos, campos, burbuja, boton) {
  let html = null;
  try {
    const r = await fetch(f.getAttribute('action'), { method: 'POST', body: datos, headers: { 'X-Requested-With': 'fetch' }, signal: AbortSignal.timeout(60000) });
    if (!r.ok) throw new Error();
    html = await r.text();
    if (!burbuja) {
      const b = leer('borradores');
      campos.forEach(c => { delete b[c.dataset.k]; c.value = ''; });
      guardar('borradores', b);
      const d = f.closest('details.editor, #nuevo') || document.getElementById('e' + (f.getAttribute('id') || '').slice(1));
      if (d) { d.open = false; guardar('abiertos', { ...leer('abiertos'), [d.id]: false }); }
    }
  } catch (err) {
    aviso.textContent = 'No se pudo completar. Revisa tu conexión o recarga la página.';
    if (burbuja) { // Se devuelve el texto a la caja para reintentar
      burbuja.remove();
      const c = campos[0];
      c.value = [datos.get('texto'), c.value].filter(Boolean).join(' ');
      guardar('borradores', { ...leer('borradores'), [c.dataset.k]: c.value });
    }
  }
  boton.disabled = false;
  if (--enviando === 0) {
    turno++; // descarta consultas anteriores que aún no respondieron
    if (html !== null) { ultimo = null; pintar(html); } else { ultimo = null; actualizar(); }
  }
}

// ===== Menú de cada mensaje: clic derecho o mantener presionado =====
const menu = document.createElement('div');
menu.className = 'menu-msg';
menu.setAttribute('role', 'menu');
menu.hidden = true;
menu.innerHTML = ['Editar', 'Copiar', 'Borrar'].map(n => `<button type="button" role="menuitem">${n}</button>`).join('');
document.body.append(menu);
let elegido = null, reloj = null, largo = false, inicio = null;

function abrirMenu(mensaje, x, y) {
  elegido = mensaje.dataset.menu;
  menu.hidden = false;
  menu.style.left = Math.max(8, Math.min(x, innerWidth - menu.offsetWidth - 8)) + 'px';
  menu.style.top = Math.max(8, Math.min(y, innerHeight - menu.offsetHeight - 8)) + 'px';
  menu.querySelector('button').focus({ preventScroll: true });
}
const cerrarMenu = () => { menu.hidden = true; };
const mensajeDe = t => t.closest('input, textarea, button') ? null : t.closest('[data-menu]');

document.addEventListener('contextmenu', e => {
  const m = mensajeDe(e.target);
  if (!m) return cerrarMenu();
  e.preventDefault();
  clearTimeout(reloj);
  const caja = m.getBoundingClientRect(); // con el teclado no hay posición del puntero
  abrirMenu(m, e.clientX || caja.left + 16, e.clientY || caja.top + 16);
});
document.addEventListener('touchstart', e => {
  clearTimeout(reloj);
  largo = false;
  const m = mensajeDe(e.target);
  if (!m || e.touches.length > 1) return;
  inicio = e.touches[0];
  reloj = setTimeout(() => { largo = true; abrirMenu(m, inicio.clientX, inicio.clientY); }, 500);
}, { passive: true });
document.addEventListener('touchmove', e => {
  const t = e.touches[0];
  if (inicio && Math.hypot(t.clientX - inicio.clientX, t.clientY - inicio.clientY) > 10) clearTimeout(reloj);
}, { passive: true });
document.addEventListener('touchend', e => {
  clearTimeout(reloj);
  if (largo) e.preventDefault(); // que al soltar no se haga clic en otra cosa
  largo = false;
}, { passive: false });
document.addEventListener('touchcancel', () => clearTimeout(reloj));
document.addEventListener('pointerdown', e => { if (!menu.contains(e.target)) cerrarMenu(); });
document.addEventListener('keydown', e => { if (e.key === 'Escape') cerrarMenu(); });
addEventListener('scroll', cerrarMenu, { passive: true });

menu.addEventListener('click', e => {
  const opcion = e.target.textContent, editor = document.getElementById('e' + elegido);
  cerrarMenu();
  if (!editor) return; // el mensaje o el chat ya no existe
  if (opcion === 'Editar') {
    editor.open = true;
    editor.querySelector('input').focus();
  } else if (opcion === 'Copiar') {
    navigator.clipboard?.writeText(editor.closest('[data-menu]').querySelector('[data-texto]').textContent);
  } else document.getElementById('b' + elegido).requestSubmit();
});

const pedido = new URLSearchParams(location.search).get('chat');
if (pedido) {
  guardar('abiertos', { ...leer('abiertos'), ['c' + pedido]: true });
  history.replaceState(null, '', '/panel');
}
restaurar();
// Se espera a que termine una consulta antes de programar la siguiente.
(async function ciclo() {
  if (!document.hidden && !enviando) await actualizar();
  setTimeout(ciclo, 1500);
})();
document.addEventListener('visibilitychange', () => { if (!document.hidden) actualizar(); });
