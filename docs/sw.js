/* Service worker: la web funciona como app instalable y sin conexión.
   - Datos (datos/*.json): primero la red, para tener siempre la agenda del día;
     si no hay conexión, la última copia guardada.
   - Resto (páginas, estilos, ilustraciones): primero la copia guardada y se
     actualiza en segundo plano. */
const VERSION = "agenda-v10";
const BASICOS = ["./", "index.html", "otras.html", "datos.html", "calendarios.html", "aviso-legal.html", "privacidad.html", "cookies.html", "recursos/estilos.css", "recursos/app.js",
  "recursos/img/logo.svg", "recursos/fuentes/dm-sans.woff", "recursos/fuentes/lora.woff", "recursos/fuentes/lora-italic.woff", "recursos/img/cabecera.svg", "manifest.webmanifest"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(VERSION).then((c) => c.addAll(BASICOS)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys()
    .then((claves) => Promise.all(claves.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  if (url.pathname.includes("/datos/") || url.pathname.endsWith(".ics")) {
    e.respondWith(fetch(e.request).then((r) => {
      const copia = r.clone();
      caches.open(VERSION).then((c) => c.put(e.request, copia));
      return r;
    }).catch(() => caches.match(e.request)));
    return;
  }
  e.respondWith(caches.match(e.request, { ignoreSearch: true }).then((guardada) => {
    const red = fetch(e.request).then((r) => {
      if (r.ok) { const copia = r.clone(); caches.open(VERSION).then((c) => c.put(e.request, copia)); }
      return r;
    }).catch(() => guardada);
    return guardada || red;
  }));
});
