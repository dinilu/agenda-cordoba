# Agenda Cultural de Córdoba

Web que reúne en un solo sitio la programación cultural de Córdoba (España): teatro, música, flamenco, cine y exposiciones.
Cada mañana un proceso automático lee las webs de las entidades y la agenda se actualiza sola.

- **Agenda** (`index.html`): búsqueda, filtros por fecha (hoy, este finde, 7 días, 30 días), por tipo de evento y por entidad. Los filtros quedan en la dirección de la página, así que se pueden compartir.
- En cada evento: **☆ favoritos** (se guardan en el propio móvil), **📅 añadir al calendario** (.ics) y **↗ compartir** (WhatsApp o el menú del móvil, con enlace directo al evento). Filtros extra: *Gratis*, *Para niños*, *Mañana/Tarde/Noche* y *Mis favoritos*.
- **Calendarios** (`calendarios.html`): calendarios para suscribirse en Google Calendar, iPhone u Outlook (todo, o solo música, flamenco, cine, teatro, exposiciones, letras, para niños o gratis). Se regeneran en cada recogida en `docs/calendarios/`.
- Arriba del todo, **lo que queda hoy** («Esta tarde/noche en Córdoba»); las funciones de hoy que ya han pasado se ocultan (se pueden ver con un botón).
- **Modo oscuro** automático, según la configuración del móvil u ordenador.
- Se puede **instalar como app** en el móvil y funciona sin conexión.
- **Otras entidades** (`otras.html`): enlaces a las entidades cuya programación no se puede leer automáticamente (PDF, carteles, redes sociales…) y a otras agendas de la ciudad.
- **Datos recopilados** (`datos.html`): incluye **estadísticas** de la oferta cultural (por mes, tipo, entidad y día de la semana) a partir del histórico que se guarda en `docs/datos/historico/`, un fichero por mes.
- **Datos recopilados** (`datos.html`): qué entidades se revisan, cómo se recogen sus datos y cómo fue la última lectura de cada fuente.

## Fuentes

| Fuente | Qué aporta | Cómo se lee |
|---|---|---|
| IMAE – teatrocordoba.es | Gran Teatro, Teatro Góngora, Axerquía (y Orquesta, Festival de la Guitarra) | Datos estructurados (JSON-LD) de la página de programación |
| Universidad de Córdoba – eventos.uco.es | Eventos culturales, cine y exposiciones | Filtro de tipos de la web + ficha de cada evento (JSON-LD). Se descartan los que no son en el municipio de Córdoba |
| Universidad de Córdoba – agenda del boletín diario | Cine, teatro, conciertos, exposiciones, tertulias | `data/agenda.json` del visor de boletines [befv-uco/boletin-uco](https://github.com/befv-uco/boletin-uco), que la descarga a diario de www.uco.es/servicios/actualidad/agenda. Solo lo cultural y en la ciudad; si el visor lleva más de 7 días sin actualizar, la fuente se marca como caída |
| Teatro Avanti | Comedia, teatro, música, infantil | Listado de eventos de su web (Nexudus, paginado) y el iCal de cada evento |
| Ayuntamiento – cultura.cordoba.es | Agenda municipal de cultura | Lista HTML de `/agenda-cultural`. Se descartan las convocatorias (premios con plazos de años) |
| Agenda Cultural de Andalucía (Junta) | Filmoteca, museos de la Junta, C3A, Madinat al-Zahra, Palacio de Viana… | Buscador por provincia + ficha de cada evento. Solo municipio de Córdoba; sin programas permanentes |
| conciertos.club | Salas privadas: Impala, M100, Ambigú, Hangar, Long Rock, Jazz Café, Los Califas, El Arenal, Avanti, El Brillante | Página de cada sala (microdatos schema.org) |
| taquilla.com | Teatro El Brillante | Microdatos de «Próximas sesiones» |
| CineCercano | Proyecciones de la asociación | API de WordPress de su web |
| Participa Córdoba | Actividades culturales de distritos y centros cívicos | API de WordPress + ficha (JSON-LD); solo tipos culturales |
| Fundación Antonio Gala | Presentaciones, conciertos y exposiciones | API de su calendario (The Events Calendar); solo actos en Córdoba |

Si un mismo evento llega de varias fuentes, se queda una sola vez: mismo título y día, o misma hora y lugar con títulos parecidos.

No se pueden leer automáticamente la Diputación (su web responde con error 403) ni Viral Agenda (rechaza las consultas desde GitHub); aparecen en «Otras entidades».

## Cómo ponerla en marcha en GitHub

1. **Crea el repositorio.** En GitHub pulsa *New repository*, ponle un nombre (`agenda-cordoba`), márcalo como **Public** y créalo vacío.
2. **Sube los archivos.** Descomprime el zip y sube todo su contenido, incluidas las carpetas ocultas `.github` y el fichero `docs/.nojekyll`. Con la terminal:
   ```bash
   cd agenda-cordoba
   git init -b main
   git add .
   git commit -m "Primera versión"
   git remote add origin https://github.com/dinilu/agenda-cordoba.git
   git push -u origin main
   ```
   (Desde la web de GitHub, *Add file → Upload files*, a veces no sube las carpetas que empiezan por punto; si pasa, crea a mano `.github/workflows/actualizar.yml` y pega su contenido).
3. **Permite que la tarea diaria guarde los datos.** *Settings → Actions → General → Workflow permissions* → **Read and write permissions** → *Save*.
4. **Publica la web.** *Settings → Pages* → *Source: Deploy from a branch* → rama **main**, carpeta **/docs** → *Save*. En un par de minutos estará en `https://dnietolugilde.com/agenda-cordoba/`.
5. **Lanza la primera recogida.** Pestaña *Actions* → *Actualizar agenda* → *Run workflow*. A partir de ahí se ejecuta sola cada día a las 6:17 (hora de Córdoba).

Los datos que trae el zip son una copia real de la programación del 15 de diciembre de 2026, para que la web se vea completa desde el primer momento. La primera ejecución los sustituye por los del día.

## Mantenimiento

- **Añadir o cambiar entidades:** edita `datos/entidades.csv` (se abre con Excel o LibreOffice; guárdalo como CSV UTF-8). Al subir el cambio, la tarea se ejecuta y actualiza la web.
- **Si una fuente falla** (cambia el diseño de su web, o bloquea las visitas automáticas), la recogida no se detiene: se conservan sus últimos eventos y la página *Datos recopilados* lo muestra en rojo. El detalle del error está en la pestaña *Actions*.
- **Aviso sobre cultura.cordoba.es:** la web del Ayuntamiento tiene un sistema anti-robots (Incapsula). Si bloquea los servidores de GitHub, esa fuente aparecerá como fallida; las otras dos siguen funcionando.
- **Avisos automáticos:** si una fuente falla en 3 recogidas seguidas, la tarea abre una incidencia en la pestaña *Issues* (GitHub te avisa por correo) y la cierra sola cuando vuelve a funcionar.
- GitHub desactiva las tareas programadas de repositorios sin actividad durante 60 días. Como la tarea guarda los datos cada día, el repositorio se mantiene activo; si algún día se desactivase, basta con reactivarla en *Actions*.

## Contador de visitas (opcional)

La web puede contar visitas de forma anónima, sin cookies ni datos personales, con [GoatCounter](https://www.goatcounter.com) (gratuito para proyectos sin ánimo de lucro). Para activarlo, crea una cuenta, pon su código en `GOATCOUNTER` dentro de `herramientas/paginas.py` y ejecuta `python herramientas/paginas.py`. Además de las visitas, cuenta de forma anónima qué filtros se usan, cuántas veces se comparte, se añade al calendario o se guarda un favorito.

## Estructura

```
recogida/            Lectores en Python (uno por fuente) y proceso principal
  fuentes/           imae.py, uco.py, ayuntamiento.py
  modelo.py          Formato común de evento y categorías
  filtros.py         Filtro «solo municipio de Córdoba»
  principal.py       Ejecuta los lectores y escribe docs/datos/*.json
  entidades.py       Convierte datos/entidades.csv en docs/datos/entidades.json
datos/entidades.csv  Lista de entidades (editable)
docs/                La web que publica GitHub Pages
  datos/             eventos.json, estado.json, entidades.json (los genera la tarea)
  recursos/          estilos, script e ilustraciones
tests/               Pruebas con copias reales de las webs
herramientas/        Generadores de las ilustraciones y de las páginas HTML
.github/workflows/   Tarea diaria
```

## Probar en tu ordenador

```bash
pip install -r requirements.txt
python -m pytest -q                       # comprueba los lectores
python -m recogida.principal              # recoge de las webs reales
python -m recogida.principal --muestras   # o usa las copias guardadas en tests/
python -m http.server -d docs 8000        # y abre http://localhost:8000
```

## Añadir una fuente nueva

1. Crea `recogida/fuentes/nueva.py` con una función `recoger()` que devuelva una lista de `Evento` (mira `imae.py` como ejemplo) y la constante `NOMBRE`.
2. Añádela a `LECTORES` e `IDENTIFICADOR` en `recogida/principal.py`.
3. Guarda una copia de su página en `tests/muestras/` y escribe una prueba.
4. En `datos/entidades.csv`, pon el identificador en la columna *Lector* de las entidades que cubre.

## Buenas prácticas

La recogida hace una visita al día a cada web, con pausas entre peticiones y un identificador que enlaza a este repositorio. Solo se guarda información básica (título, fecha, lugar, enlace e imagen de la ficha original) y cada evento enlaza a la web de quien lo organiza.
