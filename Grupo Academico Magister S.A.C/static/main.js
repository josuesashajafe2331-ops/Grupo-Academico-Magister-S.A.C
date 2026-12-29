// Colores y tamaños de pantalla de Tailwind.
// Los cortes son más anchos porque las letras y recuadros son más grandes.
if (window.tailwind) tailwind.config = {
  theme: {
    screens: { sm: '800px', md: '1024px', lg: '1340px', xl: '1920px' },
    extend: {
      fontFamily: { sans: ['Inter', 'sans-serif'] },
      colors: { magister: { blue: '#0F2547', dark: '#0A1931', light: '#1B3A6B', gold: '#D4A017', goldHover: '#B88A12', goldLight: '#FBF5E6' } }
    }
  }
};

document.addEventListener('DOMContentLoaded', () => {
  // ===== Menú móvil =====
  const boton = document.getElementById('mobile-menu-btn');
  const menu = document.getElementById('mobile-menu');
  if (boton) {
    boton.addEventListener('click', () => menu.classList.toggle('hidden'));
    document.querySelectorAll('.mobile-link').forEach(l => l.addEventListener('click', () => menu.classList.add('hidden')));
  }

  // ===== Preguntas frecuentes =====
  document.querySelectorAll('.accordion-btn').forEach(b =>
    b.addEventListener('click', () => b.parentElement.classList.toggle('active')));

  // ===== Carrusel del inicio =====
  if (document.querySelector('.hero-foto')) {
    // Carrusel del inicio: cambia cada 5 segundos
    const fotos = document.querySelectorAll('.hero-foto');
    const frases = document.querySelectorAll('.hero-frase');
    const extras = document.querySelectorAll('.hero-extra');
    const puntos = document.querySelectorAll('.hero-punto');
    let actual = 0, reloj;

    function mostrar(n) {
        actual = n;
        [fotos, frases, extras, puntos].forEach(lista =>
            lista.forEach((el, i) => el.classList.toggle('activa', i === n)));
        clearInterval(reloj);
        reloj = setInterval(() => mostrar((actual + 1) % fotos.length), 5000);
    }
    puntos.forEach((punto, i) => punto.addEventListener('click', () => mostrar(i)));
    mostrar(0);
  }

  // ===== Carreras =====
  if (document.querySelector('#mas-carreras')) {
    document.getElementById('mas-carreras').addEventListener('click', e => {
      document.querySelectorAll('#carreras [data-extra]').forEach(c => c.style.display = '');
      e.target.remove();
    });
  }

  // ===== Artículos de Asesoría =====
  if (document.querySelector('#mas-articulos')) {
    const tarjetas = [...document.querySelectorAll('[data-categoria]')];
    const mas = document.getElementById('mas-articulos');
    let filtro = 'Todos', todos = false;
    function pintar() {
      const lista = tarjetas.filter(c => filtro === 'Todos' || c.dataset.categoria === filtro);
      const visibles = todos ? lista : lista.slice(0, 6);
      tarjetas.forEach(c => c.style.display = visibles.includes(c) ? '' : 'none');
      mas.style.display = visibles.length < lista.length ? '' : 'none';
    }
    document.querySelectorAll('.filtro').forEach(b => b.addEventListener('click', () => {
      document.querySelectorAll('.filtro').forEach(x => x.setAttribute('aria-pressed', x === b));
      filtro = b.dataset.filtro; todos = false; pintar();
    }));
    mas.addEventListener('click', () => { todos = true; pintar(); });
    document.querySelectorAll('[data-ir]').forEach(card => card.addEventListener('click', () =>
      document.querySelector(`.filtro[data-filtro="${card.dataset.ir}"]`).click()));
    pintar();
  }

  // ===== Capítulos del Índice =====
  if (document.querySelector('[data-panel]')) {
    const paneles = [...document.querySelectorAll('[data-panel]')];
    const botones = [...document.querySelectorAll('[data-cap]')];
    let actual = 0;
    function ver(n, bajar) {
      actual = n;
      paneles.forEach((p, i) => p.hidden = i !== n);
      botones.forEach((b, i) => b.setAttribute('aria-pressed', i === n));
      document.getElementById('antes').style.visibility = n ? 'visible' : 'hidden';
      document.getElementById('despues').style.visibility = n < paneles.length - 1 ? 'visible' : 'hidden';
      if (bajar) document.getElementById('lector').scrollIntoView();
    }
    botones.forEach((b, i) => b.addEventListener('click', () => ver(i, true)));
    document.getElementById('antes').addEventListener('click', () => ver(actual - 1, true));
    document.getElementById('despues').addEventListener('click', () => ver(actual + 1, true));
    ver(0);
  }

  // ===== Tarifario =====
  if (document.querySelector('.tab-btn')) {
    // Filtros interactivos de la tabla de tarifas
    window.switchTab = function (mode) {
        const buttons = document.querySelectorAll('.tab-btn');
        const pregradoCols = document.querySelectorAll('.col-pregrado');
        const posgradoCols = document.querySelectorAll('.col-posgrado');

        buttons.forEach(btn => {
            btn.classList.remove('bg-magister-blue', 'text-white', 'shadow-sm');
            btn.classList.add('text-slate-600');
        });

        const activeBtn = document.getElementById(`tab-${mode}`);
        if (activeBtn) {
            activeBtn.classList.add('bg-magister-blue', 'text-white', 'shadow-sm');
            activeBtn.classList.remove('text-slate-600');
        }

        if (mode === 'all') {
            pregradoCols.forEach(el => el.style.display = '');
            posgradoCols.forEach(el => el.style.display = '');
        } else if (mode === 'pregrado') {
            pregradoCols.forEach(el => el.style.display = '');
            posgradoCols.forEach(el => el.style.display = 'none');
        } else if (mode === 'posgrado') {
            pregradoCols.forEach(el => el.style.display = 'none');
            posgradoCols.forEach(el => el.style.display = '');
        }
    };

    // Abre la pestaña indicada en el enlace (#pregrado o #posgrado)
    function pestanaDelEnlace() {
        const m = location.hash.slice(1);
        if (m === 'pregrado' || m === 'posgrado') switchTab(m);
    }
    addEventListener('hashchange', pestanaDelEnlace);
    pestanaDelEnlace();
  }
});
