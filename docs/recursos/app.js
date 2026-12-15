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
  "Visitas y patrimonio": "visitas",
  "Otros": "otros",
};
// Sin ningún filtro de fecha marcado se ven los próximos 30 días, y
// «Ver 30 días más» / «Ver toda la agenda» amplían. Pulsar de nuevo un
// filtro marcado lo desmarca.
const CUANDO_INICIAL = "mes";
const CUANDO = [
  ["hoy", "Hoy"],
  ["finde", "Este finde"],
  ["semana", "7 días"],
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
function horaEnCordoba() {
  return new Intl.DateTimeFormat("es-ES", { timeZone: "Europe/Madrid", hour: "2-digit", minute: "2-digit", hour12: false }).format(new Date());
}
const minutos = (hhmm) => Number(hhmm.slice(0, 2)) * 60 + Number(hhmm.slice(3, 5));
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

function rango(cuando, hoy, ampliado = 0) {
  switch (cuando) {
    case "hoy": return [hoy, hoy];
    case "semana": return [hoy, sumarDias(hoy, 6)];
    case "mes": return [hoy, sumarDias(hoy, 29 + 30 * ampliado)];
    case "finde": {
      const d = diaSemana(hoy); // 0 domingo … 6 sábado
      if (d === 0) return [hoy, hoy];
      const viernes = d >= 5 ? hoy : sumarDias(hoy, 5 - d);
      return [viernes, sumarDias(hoy, 7 - d)];
    }
    default: return [hoy, "9999-12-31"];
  }
}

/* ---------- contador de uso (anónimo, solo si GoatCounter está activado) ---------- */
function contar(nombre) {
  try { if (window.goatcounter && window.goatcounter.count) window.goatcounter.count({ path: nombre, title: nombre, event: true }); } catch { /* nada */ }
}

// Registra (una vez por sesión) que la web se ha abierto como app instalada,
// para distinguir en las estadísticas el uso de la app del uso en el navegador.
// El contador se carga después que este script: se espera a que esté listo.
(() => {
  const comoApp = matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
  if (!comoApp) return;
  try { if (sessionStorage.getItem("agenda-cordoba:app-contada")) return; } catch { /* sin almacenamiento */ }
  let intentos = 0;
  const esperar = setInterval(() => {
    intentos += 1;
    if (window.goatcounter && window.goatcounter.count) {
      clearInterval(esperar);
      contar("abierta-como-app");
      try { sessionStorage.setItem("agenda-cordoba:app-contada", "1"); } catch { /* nada */ }
    } else if (intentos > 40) {
      clearInterval(esperar); // sin conexión o contador bloqueado
    }
  }, 250);
})();

/* ---------- favoritos (solo en este navegador) ---------- */
const FAVORITOS = "agenda-cordoba:favoritos";
function leerFavoritos() {
  try { return new Set(JSON.parse(localStorage.getItem(FAVORITOS) || "[]")); } catch { return new Set(); }
}
function guardarFavoritos(conjunto) {
  try { localStorage.setItem(FAVORITOS, JSON.stringify([...conjunto])); } catch { /* sin almacenamiento */ }
}

/* ---------- calendario (.ics) ---------- */
function textoIcs(t) {
  return String(t ?? "").replace(/\\/g, "\\\\").replace(/\n/g, "\\n").replace(/([,;])/g, "\\$1");
}
function eventoIcs(e) {
  const compacto = (d) => d.replace(/[-:]/g, "");
  const lineas = ["BEGIN:VEVENT", `UID:${e.id}@agenda-cordoba`,
    `DTSTAMP:${new Date().toISOString().replace(/[-:]/g, "").slice(0, 15)}Z`];
  if (e.inicio.length > 10) {
    const fin = new Date(`${e.inicio}:00Z`); fin.setUTCHours(fin.getUTCHours() + 2);
    lineas.push(`DTSTART;TZID=Europe/Madrid:${compacto(e.inicio)}00`,
      `DTEND;TZID=Europe/Madrid:${compacto(fin.toISOString().slice(0, 16))}00`);
  } else {
    lineas.push(`DTSTART;VALUE=DATE:${compacto(e.inicio)}`, `DTEND;VALUE=DATE:${compacto(sumarDias(finDe(e), 1))}`);
  }
  lineas.push(`SUMMARY:${textoIcs(e.titulo)}`,
    `LOCATION:${textoIcs([e.lugar, e.direccion, "Córdoba"].filter(Boolean).join(", "))}`,
    `DESCRIPTION:${textoIcs([e.descripcion, e.entidad, e.url].filter(Boolean).join("\n\n"))}`,
    `URL:${e.url}`, "END:VEVENT");
  return lineas;
}
function descargarIcs(e) {
  const texto = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Agenda Cultural de Córdoba//ES", "CALSCALE:GREGORIAN",
    ...eventoIcs(e), "END:VCALENDAR"].join("\r\n");
  const enlace = document.createElement("a");
  enlace.href = URL.createObjectURL(new Blob([texto], { type: "text/calendar;charset=utf-8" }));
  enlace.download = `${normalizar(e.titulo).replace(/[^a-z0-9]+/g, "-").slice(0, 50) || "evento"}.ics`;
  document.body.appendChild(enlace); enlace.click(); enlace.remove();
  setTimeout(() => URL.revokeObjectURL(enlace.href), 5000);
}

/* Enlace que abre Google Calendar con el evento ya relleno (sirve en el
   móvil, donde la app de Google no puede abrir ficheros .ics). */
function enlaceGoogle(e) {
  const compacto = (d) => d.replace(/[-:]/g, "");
  let fechas;
  if (e.inicio.length > 10) {
    const fin = new Date(`${e.inicio}:00Z`); fin.setUTCHours(fin.getUTCHours() + 2);
    fechas = `${compacto(e.inicio)}00/${compacto(fin.toISOString().slice(0, 16))}00`;
  } else {
    fechas = `${compacto(e.inicio)}/${compacto(sumarDias(finDe(e), 1))}`;
  }
  const q = new URLSearchParams({
    action: "TEMPLATE", text: e.titulo, dates: fechas, ctz: "Europe/Madrid",
    details: [e.descripcion, e.entidad, e.url].filter(Boolean).join("\n\n"),
    location: [e.lugar, e.direccion, "Córdoba"].filter(Boolean).join(", "),
  });
  return `https://calendar.google.com/calendar/render?${q}`;
}

function elegirCalendario(e) {
  const dialogo = $("#dialogo-calendario");
  if (!dialogo || !dialogo.showModal) { window.open(enlaceGoogle(e), "_blank", "noopener"); return; }
  $("#cal-titulo").textContent = e.titulo;
  $("#cal-google").href = enlaceGoogle(e);
  $("#cal-ics").onclick = () => { contar("calendario-ics"); descargarIcs(e); dialogo.close(); };
  $("#cal-google").onclick = () => { contar("calendario-google"); dialogo.close(); };
  dialogo.showModal();
}

/* ---------- compartir ---------- */
function enlaceEvento(e) {
  return `${location.origin}${location.pathname}#e-${e.id}`;
}
async function compartir(e) {
  contar("compartir");
  const cuando = e.inicio.length > 10 ? `${fechaLarga(e.inicio.slice(0, 10))}, ${hora(e.inicio)}` : fechaLarga(e.inicio.slice(0, 10));
  const texto = `${e.titulo} — ${cuando}${e.lugar ? `, ${e.lugar}` : ""}`;
  const url = enlaceEvento(e);
  if (navigator.share) {
    try { await navigator.share({ title: e.titulo, text: texto, url }); return; } catch (err) { if (err && err.name === "AbortError") return; }
  }
  window.open(`https://wa.me/?text=${encodeURIComponent(`${texto}\n${url}`)}`, "_blank", "noopener");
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
    cuando: p.get("cuando") || CUANDO_INICIAL,
    entidad: p.get("entidad") || "",
    con: new Set((p.get("con") || "").split(",").filter(Boolean)),
  };
  const favoritos = leerFavoritos();
  let verPasados = false;
  let ampliado = 0; // tramos de 30 días añadidos con «Ver 30 días más»
  const EXTRAS = [
    ["gratis", "Gratis", (e) => e.gratis === true],
    ["ninos", "Para niños", (e) => !!e.infantil],
    ["manana", "Mañana", (e) => franja(e) === "manana"],
    ["tarde", "Tarde", (e) => franja(e) === "tarde"],
    ["noche", "Noche", (e) => franja(e) === "noche"],
    ["favoritos", "★ Mis favoritos", (e) => favoritos.has(e.id)],
  ];
  // Mañana: antes de las 14 h; tarde: hasta las 20 h; noche: desde las 20 h.
  function franja(e) {
    const h = hora(e.inicio);
    if (!h || e.es_periodo) return "";
    const n = Number(h.slice(0, 2));
    return n < 14 ? "manana" : n < 20 ? "tarde" : "noche";
  }

  // Fichas de categoría (solo las que tienen eventos) y fechas.
  const cuenta = {};
  eventos.forEach((e) => { cuenta[e.categoria] = (cuenta[e.categoria] || 0) + 1; });
  $("#fichas-cat").insertAdjacentHTML("beforeend",
    Object.keys(CATEGORIAS).filter((c) => cuenta[c]).map((c) =>
      `<button class="ficha" data-cat="${esc(c)}" type="button" style="--c:var(--c-${claveCat(c)})"><span class="punto"></span>${esc(c)} <span class="num">${cuenta[c]}</span></button>`).join(""));
  $("#fichas-cuando").insertAdjacentHTML("beforeend",
    CUANDO.map(([v, t]) => `<button class="ficha" data-cuando="${v}" type="button">${t}</button>`).join(""));
  $("#fichas-extra").insertAdjacentHTML("beforeend",
    EXTRAS.map(([v, t]) => `<button class="ficha" data-con="${v}" type="button">${t}</button>`).join(""));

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
    if (estado.cuando !== CUANDO_INICIAL) q.set("cuando", estado.cuando);
    if (estado.entidad) q.set("entidad", estado.entidad);
    if (estado.con.size) q.set("con", [...estado.con].join(","));
    const s = q.toString();
    try { history.replaceState(null, "", s ? `?${s}` : location.pathname); } catch { /* vista previa sin URL propia */ }
  }

  function pintar() {
    document.querySelectorAll("[data-cat]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.cat === estado.cat)));
    document.querySelectorAll("[data-cuando]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.cuando === estado.cuando)));
    document.querySelectorAll("[data-con]").forEach((b) => b.setAttribute("aria-pressed", String(estado.con.has(b.dataset.con))));
    const franjas = ["manana", "tarde", "noche"].filter((f) => estado.con.has(f));
    const otros = EXTRAS.filter(([v]) => estado.con.has(v) && !franjas.includes(v)).map(([, , f]) => f);

    const [desde, hasta] = rango(estado.cuando, hoy, ampliado);
    const palabras = normalizar(estado.q).split(/\s+/).filter(Boolean);
    const cumple = (e) =>
      (!estado.cat || e.categoria === estado.cat) &&
      (!estado.entidad || e.entidad === estado.entidad) &&
      palabras.every((w) => e._texto.includes(w)) &&
      otros.every((f) => f(e)) &&
      (!franjas.length || franjas.includes(franja(e)));
    const candidatos = eventos.filter(cumple);
    const visibles = candidatos.filter((e) =>
      e.inicio.slice(0, 10) <= hasta && finDe(e) >= desde &&
      (e.es_periodo || e.inicio.slice(0, 10) >= desde));
    // Lo que queda fuera por fecha (para el botón «Ver 30 días más»).
    const masAdelante = estado.cuando === "mes" ? candidatos.filter((e) => e.inicio.slice(0, 10) > hasta) : [];
    const siguienteTramo = masAdelante.filter((e) => e.inicio.slice(0, 10) <= sumarDias(hasta, 30)).length;
    function botonesMas() {
      if (!masAdelante.length) return "";
      return `<div class="ver-mas">
        <button type="button" class="boton" id="ver-mas">Ver 30 días más${siguienteTramo ? ` (${siguienteTramo} ${siguienteTramo === 1 ? "plan" : "planes"})` : ""}</button>
        <button type="button" class="boton secundario" data-cuando="todo">Ver toda la agenda (${masAdelante.length} más)</button></div>`;
    }
    function activarVerMas() {
      const verMas = $("#ver-mas");
      if (verMas) verMas.onclick = () => { ampliado += 1; contar("ver-mas"); pintar(); };
    }

    const periodos = visibles.filter((e) => e.es_periodo).sort((a, b) => finDe(a).localeCompare(finDe(b)));
    const puntuales = visibles.filter((e) => !e.es_periodo).sort((a, b) => a.inicio.localeCompare(b.inicio));

    const filtrado = estado.q || estado.cat || estado.entidad || estado.cuando !== CUANDO_INICIAL || estado.con.size;
    $("#resumen").innerHTML =
      `<p><strong>${visibles.length}</strong> ${visibles.length === 1 ? "plan" : "planes"}${estado.cuando === "mes" ? ` hasta el ${fechaCorta(hasta)}` : estado.cuando === "todo" ? " en toda la agenda" : ""}${filtrado ? " con estos filtros" : ""}</p>` +
      (filtrado ? `<button type="button" id="limpiar">Quitar filtros</button>` : "");
    const limpiar = $("#limpiar");
    if (limpiar) limpiar.onclick = () => { Object.assign(estado, { q: "", cat: "", cuando: CUANDO_INICIAL, entidad: "", con: new Set() }); buscador.value = ""; selector.value = ""; actualizar(); };

    if (!visibles.length) {
      const sinFavs = estado.con.has("favoritos") && !favoritos.size;
      zona.innerHTML = `<div class="vacio"><img src="${IMG}cat-otros.svg" alt=""><h3>${sinFavs ? "Aún no tienes favoritos" : "Nada por aquí… de momento"}</h3><p>${sinFavs ? "Pulsa la ☆ de cualquier evento para guardarlo aquí. Se guardan en este dispositivo." : "Prueba con otras fechas o quita algún filtro."}</p></div>${botonesMas()}`;
      activarVerMas();
      return;
    }

    // Hora actual en Córdoba, para separar lo que queda hoy de lo que ya pasó.
    const ahora = minutos(horaEnCordoba());
    const pasado = (e) => e.inicio.slice(0, 10) === hoy && hora(e.inicio) && minutos(hora(e.inicio)) + 90 < ahora;
    const porDia = new Map();
    puntuales.forEach((e) => {
      const d = e.inicio.slice(0, 10);
      if (!porDia.has(d)) porDia.set(d, []);
      porDia.get(d).push(e);
    });
    const deHoy = porDia.get(hoy) || [];
    porDia.delete(hoy);
    const yaPasados = deHoy.filter(pasado);
    const quedan = deHoy.filter((e) => !pasado(e));

    let html = "";
    // 1) Lo que queda hoy, arriba del todo.
    const incluyeHoy = desde <= hoy && hasta >= hoy;
    if (incluyeHoy) {
      const momento = ahora < 14 * 60 ? "Hoy" : ahora < 20 * 60 ? "Esta tarde" : "Esta noche";
      const enCartelHoy = periodos.filter((e) => e.inicio.slice(0, 10) <= hoy).length;
      html += `<section class="dia hoy" aria-label="Lo que queda hoy">
        <div class="dia-cab"><h2 class="seccion-titulo">${momento} en Córdoba</h2><span class="etiqueta-dia">Lo que queda hoy</span>
        <span class="cuenta">${esc(fechaLarga(hoy))}</span></div>`;
      if (quedan.length) {
        html += `<div class="rejilla">${quedan.map((e) => tarjeta(e, false)).join("")}</div>`;
      } else {
        html += `<p class="hoy-vacio">${deHoy.length ? "Ya no quedan más funciones con hora concreta hoy" : "Hoy no hay ninguna función con hora concreta en estas fuentes"}${enCartelHoy ? `, pero puedes ir a <a href="#en-cartel">${enCartelHoy} ${enCartelHoy === 1 ? "exposición o programa que está" : "exposiciones y programas que están"} en cartel</a>` : ""}.</p>`;
      }
      if (yaPasados.length) {
        html += verPasados
          ? `<div class="rejilla pasados">${yaPasados.map((e) => tarjeta(e, false)).join("")}</div>`
          : `<button type="button" class="ver-pasados" id="ver-pasados">Ver ${yaPasados.length === 1 ? "la función" : `las ${yaPasados.length} funciones`} de hoy que ya ${yaPasados.length === 1 ? "ha pasado" : "han pasado"}</button>`;
      }
      html += `</section>`;
    }
    // 2) Exposiciones y programas de varios días.
    if (periodos.length) {
      html += `<h2 class="seccion-titulo" id="en-cartel">En cartel varios días</h2>
        <p class="seccion-sub">Exposiciones, ciclos y programas que duran más de un día.</p>
        <div class="carril">${periodos.map((e) => tarjeta(e, true)).join("")}</div>`;
    }
    // 3) Los próximos días.
    if (porDia.size) html += `<h2 class="seccion-titulo">${incluyeHoy ? "Próximos días" : "Día a día"}</h2>`;
    for (const [dia, lista] of porDia) {
      const marca = dia === sumarDias(hoy, 1) ? "Mañana" : "";
      html += `<section class="dia" aria-label="${esc(fechaLarga(dia))}">
        <div class="dia-cab"><h3>${esc(fechaLarga(dia))}</h3>${marca ? `<span class="etiqueta-dia">${marca}</span>` : ""}
        <span class="cuenta">${lista.length} ${lista.length === 1 ? "plan" : "planes"}</span></div>
        <div class="rejilla">${lista.map((e) => tarjeta(e, false)).join("")}</div></section>`;
    }
    html += botonesMas();
    zona.innerHTML = html;
    activarVerMas();
    const boton = $("#ver-pasados");
    if (boton) boton.onclick = () => { verPasados = true; pintar(); };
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
    const fav = favoritos.has(e.id);
    const ahoraMin = minutos(horaEnCordoba());
    const esHoy = ini === hoy && h;
    const empezado = esHoy && minutos(h) <= ahoraMin;
    const terminado = esHoy && minutos(h) + 90 < ahoraMin;
    const marcas = `${e.gratis ? `<span class="gratis">Gratis</span>` : ""}${e.infantil && e.categoria !== "Familiar" ? `<span>Para niños</span>` : ""}`;
    return `<article class="tarjeta cat-${claveCat(e.categoria)}${terminado ? " pasado" : ""}" id="e-${esc(e.id)}">
      <div class="imagen">${imagenEvento(e)}<span class="cat">${esc(e.categoria)}</span>${!periodo && h ? `<span class="hora">${h}</span>` : ""}${terminado ? `<span class="ya">Ya ha pasado</span>` : empezado ? `<span class="ya">Ha empezado</span>` : ""}</div>
      <div class="cuerpo">
        ${fechas ? `<span class="fechas">${esc(fechas)}</span>` : ""}
        <h4><a href="${esc(e.url)}" target="_blank" rel="noopener">${esc(e.titulo)}</a></h4>
        ${e.lugar ? `<span class="lugar">${esc(e.lugar)}</span>` : ""}
        ${e.descripcion ? `<p class="desc">${esc(e.descripcion)}</p>` : ""}
        <div class="pie"><span>${esc(e.entidad)}</span>${marcas}${etiquetas}${!h && !periodo ? `<span>Consulta el horario</span>` : ""}</div>
        <div class="acciones">
          <button type="button" data-accion="fav" data-id="${esc(e.id)}" aria-pressed="${fav}" title="${fav ? "Quitar de favoritos" : "Guardar en favoritos"}">${fav ? "★" : "☆"}<span class="oculto"> Favorito</span></button>
          <button type="button" data-accion="ics" data-id="${esc(e.id)}" title="Añadir a mi calendario">📅<span class="texto"> Calendario</span></button>
          <button type="button" data-accion="compartir" data-id="${esc(e.id)}" title="Compartir">↗<span class="texto"> Compartir</span></button>
        </div>
      </div></article>`;
  }

  function actualizar() { guardarEnUrl(); pintar(); }

  let pausa;
  buscador.addEventListener("input", () => { clearTimeout(pausa); pausa = setTimeout(() => { estado.q = buscador.value.trim(); actualizar(); }, 150); });
  selector.addEventListener("change", () => { estado.entidad = selector.value; actualizar(); });
  const porId = new Map(eventos.map((e) => [e.id, e]));
  document.addEventListener("click", (ev) => {
    const accion = ev.target.closest("[data-accion]");
    if (accion) {
      const e = porId.get(accion.dataset.id);
      if (!e) return;
      if (accion.dataset.accion === "fav") {
        if (favoritos.has(e.id)) favoritos.delete(e.id); else { favoritos.add(e.id); contar("favorito"); }
        guardarFavoritos(favoritos);
        const fav = favoritos.has(e.id);
        accion.setAttribute("aria-pressed", String(fav));
        accion.firstChild.textContent = fav ? "★" : "☆";
        accion.title = fav ? "Quitar de favoritos" : "Guardar en favoritos";
        if (estado.con.has("favoritos")) pintar();
      } else if (accion.dataset.accion === "ics") {
        elegirCalendario(e);
      } else {
        compartir(e);
      }
      return;
    }
    const b = ev.target.closest("[data-cat],[data-cuando],[data-con]");
    if (!b) return;
    if ("cat" in b.dataset) estado.cat = estado.cat === b.dataset.cat ? "" : b.dataset.cat;
    if ("cuando" in b.dataset) {
      estado.cuando = estado.cuando === b.dataset.cuando && b.dataset.cuando !== "todo" ? CUANDO_INICIAL : b.dataset.cuando;
      ampliado = 0;
    }
    contar(`filtro/${b.dataset.cat ?? b.dataset.cuando ?? b.dataset.con ?? ""}`);
    if ("con" in b.dataset) {
      if (estado.con.has(b.dataset.con)) estado.con.delete(b.dataset.con); else estado.con.add(b.dataset.con);
    }
    actualizar();
  });
  pintar();

  // Enlace compartido a un evento (#e-<id>): se muestra resaltado aunque
  // la URL traiga otros filtros.
  function irAEvento() {
    const m = location.hash.match(/^#e-([\w-]+)$/);
    if (!m) return;
    if (!document.getElementById(`e-${m[1]}`)) {
      verPasados = true;
      Object.assign(estado, { q: "", cat: "", cuando: "todo", entidad: "", con: new Set() });
      buscador.value = ""; selector.value = ""; pintar();
    }
    const tarjetaEl = document.getElementById(`e-${m[1]}`);
    if (!tarjetaEl) return;
    tarjetaEl.classList.add("destacada");
    tarjetaEl.scrollIntoView({ behavior: "smooth", block: "center" });
  }
  irAEvento();
  window.addEventListener("hashchange", irAEvento);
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

  estadisticas().catch((err) => { $("#est-desde").textContent = `No se han podido cargar las estadísticas (${err.message}).`; });

  $("#filtro-tabla").addEventListener("input", (ev2) => {
    const w = normalizar(ev2.target.value).split(/\s+/).filter(Boolean);
    document.querySelectorAll("tbody tr").forEach((tr) => { tr.hidden = !w.every((x) => tr.dataset.texto.includes(x)); });
  });
}

/* ---------- instalar como app ---------- */
function prepararInstalacion() {
  if ("serviceWorker" in navigator && location.protocol === "https:") {
    // Si se publica una versión nueva de la web mientras está abierta, se
    // recarga una vez para usarla (no en la primera instalación).
    const habiaVersion = !!navigator.serviceWorker.controller;
    let recargada = false;
    navigator.serviceWorker.addEventListener("controllerchange", () => {
      if (habiaVersion && !recargada) { recargada = true; location.reload(); }
    });
    navigator.serviceWorker.register("sw.js").then((reg) => reg.update()).catch(() => {});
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
  window.addEventListener("appinstalled", () => { contar("app-instalada"); if (boton) boton.hidden = true; });
  if (boton) boton.addEventListener("click", instalar);
  document.querySelectorAll("[data-instalar]").forEach((a) => a.addEventListener("click", instalar));
}
prepararInstalacion();

/* ---------- estadísticas (a partir del histórico) ---------- */
function barras(destino, filas, conColor) {
  const max = Math.max(1, ...filas.map(([, n]) => n));
  $(destino).innerHTML = filas.map(([nombre, n, clase]) => `<div class="grafico-fila ${clase || ""}">
      <span class="nombre">${esc(nombre)}</span>
      <span class="pista"><span class="relleno" style="width:${(100 * n / max).toFixed(1)}%"></span></span>
      <span class="valor">${n}</span></div>`).join("") || `<p class="meta">Sin datos todavía.</p>`;
}
async function estadisticas() {
  const indice = await cargar("historico/indice");
  const meses = Object.keys(indice.meses).sort();
  const lotes = await Promise.all(meses.map((m) => cargar(`historico/${m}`).catch(() => [])));
  const todos = lotes.flat();
  const hoy = hoyEnCordoba();
  const celebrados = todos.filter((e) => finDe(e) < hoy).length;
  $("#est-desde").textContent = `Todo lo que ha pasado por la agenda desde el ${fechaLarga(indice.desde)}, también lo que ya se ha celebrado. Cada evento cuenta una vez, en el mes en que empieza.`;
  const pct = (n) => todos.length ? `${Math.round((100 * n) / todos.length)} %` : "—";
  const gratis = todos.filter((e) => e.gratis === true).length;
  const ninos = todos.filter((e) => e.infantil).length;
  $("#est-cifras").innerHTML = [
    [todos.length, "eventos registrados"], [celebrados, "ya celebrados"],
    [pct(gratis), "son gratis"], [pct(ninos), "para niños y familias"],
    [new Set(todos.map((e) => e.entidad)).size, "entidades con actividad"],
  ].map(([n, t]) => `<div class="caja"><span class="cifra">${n}</span><span class="meta">${t}</span></div>`).join("");
  const fmtMes = fmt({ month: "short", year: "numeric" });
  barras("#est-meses", meses.map((m) => [fmtMes.format(new Date(`${m}-15T12:00:00Z`)).replace(".", ""), indice.meses[m]]));
  const contar = (clave) => {
    const c = new Map();
    todos.forEach((e) => c.set(clave(e), (c.get(clave(e)) || 0) + 1));
    return [...c.entries()].sort((a, b) => b[1] - a[1]);
  };
  barras("#est-categorias", contar((e) => e.categoria).map(([c, n]) => [c, n, `cat-${claveCat(c)}`]));
  barras("#est-entidades", contar((e) => e.entidad).slice(0, 10));
  const DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"];
  const porDia = contar((e) => (diaSemana(e.inicio.slice(0, 10)) + 6) % 7);
  barras("#est-dias", DIAS.map((d, i) => [d, (porDia.find(([k]) => k === i) || [0, 0])[1]]));
}

/* =====================================================================
   Página: Calendarios para suscribirse
   ===================================================================== */
const CALENDARIOS = [
  ["todo", "Toda la agenda", "Todo lo que recoge la app.", "otros"],
  ["musica", "Música", "Conciertos de salas, teatros, orquesta y ciclos.", "musica"],
  ["flamenco", "Flamenco", "Recitales, peñas, zambombas y festivales.", "flamenco"],
  ["teatro", "Teatro y danza", "Teatro, danza, monólogos y circo.", "teatro"],
  ["cine", "Cine", "Filmoteca, cinefórum y ciclos.", "cine"],
  ["exposiciones", "Exposiciones", "Exposiciones y programas largos (todo el día).", "exposiciones"],
  ["letras", "Letras y pensamiento", "Presentaciones de libros, conferencias y poesía.", "letras"],
  ["visitas", "Visitas y patrimonio", "Visitas guiadas, rutas, monumentos y yacimientos.", "visitas"],
  ["familiar", "Para niños y familias", "Actividades pensadas para los más pequeños.", "familiar"],
  ["gratis", "Planes gratis", "Lo que anuncia entrada libre o gratuita.", "otros"],
];
async function paginaCalendarios() {
  const ev = await cargar("eventos").catch(() => ({}));
  rellenarPie(ev.generado);
  const carpeta = new URL("calendarios/", location.href).href;
  $("#calendarios").innerHTML = CALENDARIOS.map(([clave, nombre, texto, cat]) => {
    const https = `${carpeta}${clave}.ics`;
    const webcal = https.replace(/^https?:/, "webcal:");
    const google = `https://calendar.google.com/calendar/r?cid=${encodeURIComponent(webcal)}`;
    return `<article class="caja cal cat-${cat}">
      <h3><span class="punto-cal"></span>${esc(nombre)}</h3>
      <p class="motivo">${esc(texto)}</p>
      <div class="botones">
        <a class="boton" href="${esc(webcal)}">Suscribirme</a>
        <a class="boton secundario" href="${esc(google)}" target="_blank" rel="noopener">Google Calendar</a>
        <button class="boton secundario" type="button" data-copiar="${esc(https)}">Copiar enlace</button>
      </div></article>`;
  }).join("");
  document.addEventListener("click", async (e) => {
    const b = e.target.closest("[data-copiar]");
    if (!b) return;
    try { await navigator.clipboard.writeText(b.dataset.copiar); b.textContent = "¡Copiado!"; }
    catch { prompt("Copia este enlace:", b.dataset.copiar); }
  });
}

/* ---------- arranque ---------- */
// En el móvil el menú se desliza en horizontal: se deja visible la sección actual.
(() => {
  const menu = $(".menu"), actual = $(".menu [aria-current]");
  if (menu && actual && menu.scrollWidth > menu.clientWidth) menu.scrollLeft = actual.offsetLeft - menu.offsetLeft - 16;
})();
const PAGINAS = { agenda: paginaAgenda, otras: paginaOtras, datos: paginaDatos, calendarios: paginaCalendarios };
(PAGINAS[document.body.dataset.pagina] || (async () => rellenarPie((await cargar("eventos").catch(() => ({}))).generado)))().catch((err) => {
  console.error(err);
  const z = $("main");
  if (z) z.insertAdjacentHTML("beforeend", `<div class="vacio"><h3>Algo ha fallado al cargar los datos</h3><p>${esc(err.message)}</p></div>`);
});
