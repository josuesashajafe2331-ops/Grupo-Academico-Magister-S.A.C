// Chats: se actualizan cada 3 s y conservan lo abierto y lo escrito aunque se recargue la página.
const caja = document.getElementById('chats'), aviso = document.getElementById('aviso');
const leer = k => JSON.parse(sessionStorage.getItem(k) || '{}');
const guardar = (k, v) => sessionStorage.setItem(k, JSON.stringify(v));
let ultimo = null, turno = 0;

function restaurar() {
  const abiertos = leer('abiertos'), borradores = leer('borradores');
  document.querySelectorAll('main details[id]').forEach(d => { if (d.id in abiertos) d.open = abiertos[d.id]; });
  document.querySelectorAll('[data-k]').forEach(c => { if (c.dataset.k in borradores) c.value = borradores[c.dataset.k]; });
}

async function actualizar() {
  const mio = ++turno;
  try {
    const r = await fetch('/chats?v=' + caja.dataset.vista, { cache: 'no-store' });
    if (r.status === 401) return location.assign('/login');
    const html = await r.text();
    if (!r.ok || mio !== turno || html === ultimo) return;
    ultimo = html;
    const foco = document.activeElement, clave = foco && foco.dataset.k, pos = clave ? foco.selectionStart : 0;
    caja.innerHTML = html;
    restaurar();
    if (clave) { const c = document.querySelector(`[data-k="${clave}"]`); if (c) { c.focus(); c.setSelectionRange(pos, pos); } }
    const n = document.getElementById('cuentas').dataset;
    document.querySelectorAll('[data-cuenta]').forEach(e => e.textContent = n[e.dataset.cuenta]);
  } catch (e) { /* sin conexión: se reintenta en el siguiente turno */ }
}

document.addEventListener('toggle', e => {
  if (e.target.id) guardar('abiertos', { ...leer('abiertos'), [e.target.id]: e.target.open });
}, true);
document.addEventListener('input', e => {
  if (e.target.dataset.k) guardar('borradores', { ...leer('borradores'), [e.target.dataset.k]: e.target.value });
});
document.addEventListener('click', e => {
  if (e.target.matches('[data-cerrar]')) e.target.closest('details').open = false;
});
document.addEventListener('submit', async e => {
  const f = e.target;
  if (!f.matches('[data-chat]')) return;
  e.preventDefault();
  if (f.dataset.preguntar && !confirm(f.dataset.preguntar)) return;
  const boton = f.querySelector('button'), datos = new FormData(f);
  boton.disabled = true; aviso.textContent = '';
  try {
    const r = await fetch(f.getAttribute('action'), { method: 'POST', body: datos, headers: { 'X-Requested-With': 'fetch' } });
    if (!r.ok) throw new Error();
    const b = leer('borradores');
    f.querySelectorAll('[data-k]').forEach(c => { delete b[c.dataset.k]; c.value = ''; });
    guardar('borradores', b);
    const d = f.closest('details[id^=e], #nuevo');
    if (d) d.open = false;
    ultimo = null;
    await actualizar();
  } catch (err) {
    aviso.textContent = 'No se pudo completar. Revisa tu conexión o recarga la página.';
  }
  boton.disabled = false;
});

const pedido = new URLSearchParams(location.search).get('chat');
if (pedido) {
  guardar('abiertos', { ...leer('abiertos'), ['c' + pedido]: true });
  history.replaceState(null, '', '/panel');
}
restaurar();
setInterval(() => { if (!document.hidden) actualizar(); }, 3000);
