document.addEventListener("DOMContentLoaded", () => {
  const CLAVE = "cookies-magister";
  const leer = () => { try { return localStorage.getItem(CLAVE); } catch (e) { return null; } };
  const mapa = () => {
    if (leer() === "todas") document.querySelectorAll("iframe[data-src]").forEach(f => { f.src = f.dataset.src; f.hidden = false; });
  };
  const aviso = () => {
    if (document.getElementById("aviso-cookies")) return;
    const d = document.createElement("div");
    d.id = "aviso-cookies";
    d.setAttribute("role", "region");
    d.setAttribute("aria-label", "Aviso de cookies");
    d.className = "fixed inset-x-3 bottom-3 z-[70] max-w-3xl mx-auto bg-white border-2 border-magister-gold rounded-2xl shadow-2xl p-4 flex flex-wrap items-center gap-3 text-sm text-slate-700";
    d.innerHTML = '<p class="flex-1 min-w-[14rem]">Usamos una cookie necesaria para tu sesión. El mapa de Google usa cookies opcionales. <a href="/cookies" class="underline">Ver política</a></p>' +
      '<button data-v="necesarias" class="border-2 border-magister-blue text-magister-blue font-bold px-4 py-2 rounded-xl">Solo necesarias</button>' +
      '<button data-v="todas" class="border-2 border-magister-blue bg-magister-blue text-white font-bold px-4 py-2 rounded-xl">Aceptar todas</button>';
    d.addEventListener("click", e => {
      const v = e.target.dataset.v;
      if (!v) return;
      const antes = leer();
      try { localStorage.setItem(CLAVE, v); } catch (err) {}
      d.remove();
      if (antes === "todas" && v !== "todas") location.reload(); else mapa();
    });
    document.body.appendChild(d);
  };
  document.querySelectorAll("[data-cookies]").forEach(b => b.addEventListener("click", aviso));
  if (leer()) mapa(); else aviso();
});
