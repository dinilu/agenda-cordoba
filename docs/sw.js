/* Service worker: la web se puede instalar como app y funciona sin conexión.
   Estrategia «primero la red»: siempre se intenta descargar la versión más
   reciente (revalidando con el servidor, para no usar copias viejas de la caché
   del navegador) y solo si no hay conexión se usa la copia guardada. Así los
   cambios de la web llegan en cuanto se publican. */
const VERSION = "agenda-v12";
const BASICOS = ["./", "index.html", "otras.html", "datos.html", "calendarios.html", "aviso-legal.html",
  "privacidad.html", "cookies.html", "recursos/estilos.css", "recursos/app.js", "recursos/img/logo.svg",
  "recursos/img/cabecera.svg", "recursos/fuentes/dm-sans.woff", "recursos/fuentes/lora.woff",
  "recursos/fuentes/lora-italic.woff", "manifest.webmanifest"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(VERSION)
    .then((c) => c.addAll(BASICOS.map((u) => new Request(u, { cache: "reload" }))))
    .then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys()
    .then((claves) => Promise.all(claves.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  e.respondWith(
    fetch(e.request, { cache: "no-cache" })
      .then((r) => {
        if (r.ok) { const copia = r.clone(); caches.open(VERSION).then((c) => c.put(e.request, copia)); }
        return r;
      })
      .catch(() => caches.match(e.request, { ignoreSearch: true })
        .then((guardada) => guardada || caches.match("index.html")))
  );
});
