/* Agenda Cultural de Córdoba — lógica de las tres páginas.
   Lee los JSON que genera cada día la recogida (docs/datos/). Sin dependencias. */
"use strict";

const CATEGORIAS = {
  "Música": "musica",
  "Teatro y danza": "teatro",
  "Flamenco": "flamenco",
  "Cine": "cine",
  "Exposiciones": "exposiciones",
  "Letras y pensamiento": "letras",
  "Familiar": "familiar",
  "Otros": "otros",
};
const CUANDO = [
  ["todo", "Todo"],
  ["hoy", "Hoy"],
  ["finde", "Este finde"],
  ["semana", "7 días"],
  ["mes", "30 días"],
];
const IMG = "recursos/img/";

/* ---------- utilidades ---------- */
const $ = (sel, raiz = document) => raiz.querySelector(sel);
const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const normalizar = (t) => String(t ?? "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
const claveCat = (c) => CATEGORIAS[c] || "otros";

async function cargar(nombre) {
  const r = await fetch(`datos/${nombre}.json`, { cache: "no-cache" });
  if (!r.ok) throw new Error(`No se pudo leer ${nombre}.json (${r.status})`);
  return r.json();
}

// Fechas como texto "AAAA-MM-DD" en la hora de Córdoba: así no hay sorpresas de zona horaria.
function hoyEnCordoba() {
  return new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Madrid" }).format(new Date());
}
function sumarDias(dia, n) {
  const d = new Date(`${dia}T12:00:00Z`);
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}
function diaSemana(dia) { return new Date(`${dia}T12:00:00Z`).getUTCDay(); }
const fmt = (opciones) => new Intl.DateTimeFormat("es-ES", { timeZone: "UTC", ...opciones });
const fmtLargo = fmt({ weekday: "long", day: "numeric", month: "long" });
const fmtCorto = fmt({ day: "numeric", month: "short" });
const fechaLarga = (dia) => fmtLargo.format(new Date(`${dia}T12:00:00Z`));
const fechaCorta = (dia) => fmtCorto.format(new Date(`${dia}T12:00:00Z`)).replace(".", "");
const hora = (inicio) => (inicio.length > 10 ? inicio.slice(11, 16) : "");
const finDe = (e) => (e.fin || e.inicio).slice(0, 10);

function fechaHora(iso) {
  if (!iso) return "—";
  const [dia, h] = iso.split("T");
  return `${fechaCorta(dia)}${h ? ` · ${h.slice(0, 5)}` : ""}`;
}

function rango(cuando, hoy) {
  switch (cuando) {
    case "hoy": return [hoy, hoy];
    case "semana": return [hoy, sumarDias(hoy, 6)];
    case "mes": return [hoy, sumarDias(hoy, 29)];
    case "finde": {
      const d = diaSemana(hoy); // 0 domingo … 6 sábado
      if (d === 0) return [hoy, hoy];
      const viernes = d >= 5 ? hoy : sumarDias(hoy, 5 - d);
      return [viernes, sumarDias(hoy, 7 - d)];
    }
    default: return [hoy, "9999-12-31"];
  }
}

/* ---------- pie común ---------- */
function rellenarPie(generado) {
  const el = $("#actualizado");
  if (el && generado) {
    const [dia, h] = generado.split("T");
    el.textContent = `${fechaLarga(dia)}${h ? `, a las ${h.slice(0, 5)}` : ""}`;
  }
  // Enlace al repositorio cuando la web está en GitHub Pages (usuario.github.io/repositorio).
  const repo = $("#repo");
  if (repo && location.hostname.endsWith(".github.io")) {
    const usuario = location.hostname.split(".")[0];
    const nombre = location.pathname.split("/").filter(Boolean)[0];
    if (nombre) repo.href = `https://github.com/${usuario}/${nombre}`;
  }
}

function imagenEvento(e) {
  const reserva = `${IMG}cat-${claveCat(e.categoria)}.svg`;
  const src = e.imagen || reserva;
  return `<img src="${esc(src)}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.onerror=null;this.src='${reserva}'">`;
}

/* =====================================================================
   Página: Agenda
   ===================================================================== */
async function paginaAgenda() {
  const zona = $("#resultados");
  let datos;
  try {
    datos = await cargar("eventos");
  } catch (err) {
    zona.innerHTML = `<div class="vacio"><h3>No se ha podido cargar la agenda</h3><p>${esc(err.message)}</p></div>`;
    return;
  }
  rellenarPie(datos.generado);
  const hoy = hoyEnCordoba();
  const eventos = datos.eventos
    .filter((e) => finDe(e) >= hoy)
    .map((e) => ({ ...e, _texto: normalizar([e.titulo, e.lugar, e.entidad, e.descripcion, (e.etiquetas || []).join(" "), e.categoria].join(" ")) }));

  // Estado inicial desde la URL, para poder compartir búsquedas.
  const p = new URLSearchParams(location.search);
  const estado = {
    q: p.get("q") || "",
    cat: p.get("cat") || "",
    cuando: p.get("cuando") || "todo",
    entidad: p.get("entidad") || "",
  };

  // Fichas de categoría (solo las que tienen eventos) y fechas.
  const cuenta = {};
  eventos.forEach((e) => { cuenta[e.categoria] = (cuenta[e.categoria] || 0) + 1; });
  $("#fichas-cat").insertAdjacentHTML("beforeend",
    `<button class="ficha" data-cat="" type="button">Todas</button>` +
    Object.keys(CATEGORIAS).filter((c) => cuenta[c]).map((c) =>
      `<button class="ficha" data-cat="${esc(c)}" type="button" style="--c:var(--c-${claveCat(c)})"><span class="punto"></span>${esc(c)} <span class="num">${cuenta[c]}</span></button>`).join(""));
  $("#fichas-cuando").insertAdjacentHTML("beforeend",
    CUANDO.map(([v, t]) => `<button class="ficha" data-cuando="${v}" type="button">${t}</button>`).join(""));

  const entidades = [...new Set(eventos.map((e) => e.entidad))].sort((a, b) => a.localeCompare(b, "es"));
  const selector = $("#entidad");
  selector.insertAdjacentHTML("beforeend", entidades.map((n) => `<option>${esc(n)}</option>`).join(""));

  const buscador = $("#q");
  buscador.value = estado.q;
  selector.value = entidades.includes(estado.entidad) ? estado.entidad : "";

  function guardarEnUrl() {
    const q = new URLSearchParams();
    if (estado.q) q.set("q", estado.q);
    if (estado.cat) q.set("cat", estado.cat);
    if (estado.cuando !== "todo") q.set("cuando", estado.cuando);
    if (estado.entidad) q.set("entidad", estado.entidad);
    const s = q.toString();
    try { history.replaceState(null, "", s ? `?${s}` : location.pathname); } catch { /* vista previa sin URL propia */ }
  }

  function pintar() {
    document.querySelectorAll("[data-cat]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.cat === estado.cat)));
    document.querySelectorAll("[data-cuando]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.cuando === estado.cuando)));

    const [desde, hasta] = rango(estado.cuando, hoy);
    const palabras = normalizar(estado.q).split(/\s+/).filter(Boolean);
    const visibles = eventos.filter((e) =>
      (!estado.cat || e.categoria === estado.cat) &&
      (!estado.entidad || e.entidad === estado.entidad) &&
      palabras.every((w) => e._texto.includes(w)) &&
      e.inicio.slice(0, 10) <= hasta && finDe(e) >= desde &&
      (e.es_periodo || e.inicio.slice(0, 10) >= desde));

    const periodos = visibles.filter((e) => e.es_periodo).sort((a, b) => finDe(a).localeCompare(finDe(b)));
    const puntuales = visibles.filter((e) => !e.es_periodo).sort((a, b) => a.inicio.localeCompare(b.inicio));

    const filtrado = estado.q || estado.cat || estado.entidad || estado.cuando !== "todo";
    $("#resumen").innerHTML =
      `<p><strong>${visibles.length}</strong> ${visibles.length === 1 ? "plan" : "planes"}${filtrado ? " con estos filtros" : " en la agenda"}</p>` +
      (filtrado ? `<button type="button" id="limpiar">Quitar filtros</button>` : "");
    const limpiar = $("#limpiar");
    if (limpiar) limpiar.onclick = () => { Object.assign(estado, { q: "", cat: "", cuando: "todo", entidad: "" }); buscador.value = ""; selector.value = ""; actualizar(); };

    if (!visibles.length) {
      zona.innerHTML = `<div class="vacio"><img src="${IMG}cat-otros.svg" alt=""><h3>Nada por aquí… de momento</h3><p>Prueba con otras fechas o quita algún filtro.</p></div>`;
      return;
    }

    let html = "";
    if (periodos.length) {
      html += `<h2 class="seccion-titulo" id="en-cartel">En cartel varios días</h2>
        <p class="seccion-sub">Exposiciones, ciclos y programas que duran más de un día.</p>
        <div class="carril">${periodos.map((e) => tarjeta(e, true)).join("")}</div>`;
    }
    const porDia = new Map();
    puntuales.forEach((e) => {
      const d = e.inicio.slice(0, 10);
      if (!porDia.has(d)) porDia.set(d, []);
      porDia.get(d).push(e);
    });
    // «Hoy» aparece siempre que el filtro de fechas lo incluya, aunque no
    // haya actos con hora, para que quede claro qué se puede hacer hoy.
    const incluyeHoy = desde <= hoy && hasta >= hoy;
    if (incluyeHoy && !porDia.has(hoy)) {
      const enCartelHoy = periodos.filter((e) => e.inicio.slice(0, 10) <= hoy).length;
      html += `<h2 class="seccion-titulo">Día a día</h2>
        <section class="dia" aria-label="Hoy"><div class="dia-cab"><h3>${esc(fechaLarga(hoy))}</h3><span class="etiqueta-dia">Hoy</span></div>
        <p class="hoy-vacio">Hoy no hay ninguna función con hora concreta en estas fuentes${enCartelHoy ? `, pero puedes ir a <a href="#en-cartel">${enCartelHoy} ${enCartelHoy === 1 ? "exposición o programa que está" : "exposiciones y programas que están"} en cartel</a>` : ""}.</p></section>`;
    } else if (porDia.size) html += `<h2 class="seccion-titulo">Día a día</h2>`;
    for (const [dia, lista] of porDia) {
      const marca = dia === hoy ? "Hoy" : dia === sumarDias(hoy, 1) ? "Mañana" : "";
      html += `<section class="dia" aria-label="${esc(fechaLarga(dia))}">
        <div class="dia-cab"><h3>${esc(fechaLarga(dia))}</h3>${marca ? `<span class="etiqueta-dia">${marca}</span>` : ""}
        <span class="cuenta">${lista.length} ${lista.length === 1 ? "plan" : "planes"}</span></div>
        <div class="rejilla">${lista.map((e) => tarjeta(e, false)).join("")}</div></section>`;
    }
    zona.innerHTML = html;
  }

  function tarjeta(e, periodo) {
    const h = hora(e.inicio);
    const ini = e.inicio.slice(0, 10);
    let fechas = "";
    if (periodo) {
      fechas = ini > hoy ? `Del ${fechaCorta(ini)} al ${fechaCorta(finDe(e))}` : `Hasta el ${fechaCorta(finDe(e))}`;
    }
    const etiquetas = (e.etiquetas || []).slice(0, 3).map((t) =>
      `<span class="${/últimas|agotad|pocas/i.test(t) ? "aviso" : ""}">${esc(t)}</span>`).join("");
    return `<article class="tarjeta cat-${claveCat(e.categoria)}">
      <div class="imagen">${imagenEvento(e)}<span class="cat">${esc(e.categoria)}</span>${!periodo && h ? `<span class="hora">${h}</span>` : ""}</div>
      <div class="cuerpo">
        ${fechas ? `<span class="fechas">${esc(fechas)}</span>` : ""}
        <h4><a href="${esc(e.url)}" target="_blank" rel="noopener">${esc(e.titulo)}</a></h4>
        ${e.lugar ? `<span class="lugar">${esc(e.lugar)}</span>` : ""}
        ${e.descripcion ? `<p class="desc">${esc(e.descripcion)}</p>` : ""}
        <div class="pie"><span>${esc(e.entidad)}</span>${etiquetas}${!h && !periodo ? `<span>Consulta el horario</span>` : ""}</div>
      </div></article>`;
  }

  function actualizar() { guardarEnUrl(); pintar(); }

  let pausa;
  buscador.addEventListener("input", () => { clearTimeout(pausa); pausa = setTimeout(() => { estado.q = buscador.value.trim(); actualizar(); }, 150); });
  selector.addEventListener("change", () => { estado.entidad = selector.value; actualizar(); });
  document.addEventListener("click", (ev) => {
    const b = ev.target.closest("[data-cat],[data-cuando]");
    if (!b) return;
    if ("cat" in b.dataset) estado.cat = b.dataset.cat;
    if ("cuando" in b.dataset) estado.cuando = b.dataset.cuando;
    actualizar();
  });
  pintar();
}

/* =====================================================================
   Página: Otras entidades y agendas
   ===================================================================== */
async function paginaOtras() {
  const [{ entidades }, ev] = await Promise.all([cargar("entidades"), cargar("eventos").catch(() => ({}))]);
  rellenarPie(ev.generado);
  const caja = (e) => `<article class="caja">
      <h3>${esc(e.nombre)}</h3>
      <span class="meta">${esc([...new Set([e.categoria, e.titularidad].filter(Boolean))].join(" · "))}</span>
      ${e.direccion && e.direccion !== "Varios" ? `<span class="meta">📍 ${esc(e.direccion)}</span>` : ""}
      ${e.motivo ? `<p class="motivo">${esc(e.motivo)}</p>` : ""}
      ${e.web ? `<a class="boton" href="${esc(e.web)}" target="_blank" rel="noopener">Ver su programación ↗</a>` : `<span class="sin-web">Sin web propia localizada</span>`}
    </article>`;
  $("#no-incorporadas").innerHTML = entidades.filter((e) => e.seccion === "Enlace: otras entidades").map(caja).join("");
  $("#otras-agendas").innerHTML = entidades.filter((e) => e.seccion === "Enlace: otras agendas").map(caja).join("");
}

/* =====================================================================
   Página: Datos recopilados
   ===================================================================== */
async function paginaDatos() {
  const [{ entidades }, ev, est] = await Promise.all([
    cargar("entidades"), cargar("eventos").catch(() => ({ eventos: [] })), cargar("estado").catch(() => ({ fuentes: {} })),
  ]);
  rellenarPie(ev.generado);
  const hoy = hoyEnCordoba();
  const vigentes = (ev.eventos || []).filter((e) => finDe(e) >= hoy);
  const numEventos = (nombre) => vigentes.filter((e) => e.entidad === nombre || (e.etiquetas || []).includes(nombre)).length;

  // Estado de cada lector en la última recogida.
  $("#fuentes").innerHTML = Object.entries(est.fuentes || {}).map(([, f]) => `<article class="caja">
      <span class="estado ${f.ok ? "activa" : "error"}">${f.ok ? "● Funciona" : "● Fallo en la última lectura"}</span>
      <h3>${esc(f.nombre)}</h3>
      <span class="cifra">${f.eventos}</span><span class="meta">eventos leídos</span>
      <span class="meta">Última lectura correcta: ${esc(fechaHora(f.actualizado))}</span>
      ${f.ok ? "" : `<span class="meta">La web no respondió en la última recogida. Se siguen mostrando sus eventos de la última lectura correcta; se volverá a intentar en la próxima.</span>`}
      ${f.error ? `<details class="meta"><summary>Detalle técnico</summary>${esc(f.error)}</details>` : ""}
    </article>`).join("") || `<p>Todavía no hay datos de la recogida.</p>`;

  const enApp = (e) => {
    if (!e.incorporada) return `<span class="estado enlace">Solo enlace</span>`;
    if (e.lector) return `<span class="estado activa">Activa</span>`;
    return `<span class="estado prevista">Prevista</span>`;
  };
  const fila = (e) => {
    const n = e.incorporada && e.lector ? numEventos(e.nombre) : null;
    return `<tr data-texto="${esc(normalizar(Object.values(e).join(" ")))}">
      <td class="nombre">${e.web ? `<a href="${esc(e.web)}" target="_blank" rel="noopener">${esc(e.nombre)}</a>` : esc(e.nombre)}</td>
      <td>${esc(e.categoria)}</td><td>${esc(e.titularidad)}</td><td>${esc(e.direccion)}</td>
      <td>${enApp(e)}</td><td>${n === null ? "—" : n}</td>
      <td>${esc(e.motivo)}</td><td>${esc(e.formato)}</td></tr>`;
  };
  const principales = entidades.filter((e) => !["Solo fuente de datos", "Enlace: otras agendas"].includes(e.seccion));
  const intermedias = entidades.filter((e) => ["Solo fuente de datos", "Enlace: otras agendas"].includes(e.seccion));
  $("#tabla-entidades tbody").innerHTML = principales.map(fila).join("");
  $("#tabla-fuentes tbody").innerHTML = intermedias.map(fila).join("");

  const activas = principales.filter((e) => e.incorporada && e.lector).length;
  const previstas = principales.filter((e) => e.incorporada && !e.lector).length;
  const enlaces = principales.filter((e) => !e.incorporada).length;
  $("#cifras").innerHTML = [
    [principales.length, "entidades revisadas"], [activas, "ya en la agenda"], [previstas, "previstas"], [enlaces, "solo con enlace"], [vigentes.length, "eventos vigentes"],
  ].map(([n, t]) => `<div class="caja"><span class="cifra">${n}</span><span class="meta">${t}</span></div>`).join("");

  $("#filtro-tabla").addEventListener("input", (ev2) => {
    const w = normalizar(ev2.target.value).split(/\s+/).filter(Boolean);
    document.querySelectorAll("tbody tr").forEach((tr) => { tr.hidden = !w.every((x) => tr.dataset.texto.includes(x)); });
  });
}

/* ---------- instalar como app ---------- */
function prepararInstalacion() {
  if ("serviceWorker" in navigator && location.protocol === "https:") {
    navigator.serviceWorker.register("sw.js").catch(() => {});
  }
  const boton = $("#instalar");
  const dialogo = $("#dialogo-instalar");
  const instalada = matchMedia("(display-mode: standalone)").matches || navigator.standalone;
  let aviso = null; // evento del navegador para instalar con un toque (Chrome, Edge, Android)
  const mostrarAyuda = () => { if (dialogo && dialogo.showModal) dialogo.showModal(); };
  const instalar = async (ev) => {
    if (ev) ev.preventDefault();
    if (aviso) {
      aviso.prompt();
      await aviso.userChoice.catch(() => null);
      aviso = null;
    } else {
      mostrarAyuda();
    }
  };
  window.addEventListener("beforeinstallprompt", (ev) => {
    ev.preventDefault();
    aviso = ev;
    if (boton && !instalada) boton.hidden = false;
  });
  // En móviles sin ese evento (iPhone), el botón abre las instrucciones.
  if (boton && !instalada && /iphone|ipad|ipod|android/i.test(navigator.userAgent)) boton.hidden = false;
  window.addEventListener("appinstalled", () => { if (boton) boton.hidden = true; });
  if (boton) boton.addEventListener("click", instalar);
  document.querySelectorAll("[data-instalar]").forEach((a) => a.addEventListener("click", instalar));
}
prepararInstalacion();

/* ---------- arranque ---------- */
const PAGINAS = { agenda: paginaAgenda, otras: paginaOtras, datos: paginaDatos };
(PAGINAS[document.body.dataset.pagina] || (() => {}))().catch((err) => {
  console.error(err);
  const z = $("main");
  if (z) z.insertAdjacentHTML("beforeend", `<div class="vacio"><h3>Algo ha fallado al cargar los datos</h3><p>${esc(err.message)}</p></div>`);
});
