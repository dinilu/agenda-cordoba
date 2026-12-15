"""Pruebas de los lectores con muestras reales de cada web (sin conexión)."""

from pathlib import Path

from recogida.filtros import es_de_cordoba
from recogida.fuentes import conciertos_club, junta, taquilla, viral_agenda, ayuntamiento, imae, uco
from recogida.modelo import Evento
from recogida.principal import unir

MUESTRAS = Path(__file__).parent / "muestras"


def leer(nombre: str) -> str:
    return (MUESTRAS / nombre).read_text(encoding="utf-8")


def test_imae_lee_eventos_y_corrige_la_hora():
    eventos = imae.leer(leer("imae.html"))
    assert len(eventos) == 2
    coro, ano_nuevo = eventos
    assert coro.titulo == "CORO BROUWER & DIRECCIÓN PROHIBIDA"
    assert coro.inicio == "2026-12-19T19:30"  # hora de reloj, sin la zona errónea
    assert coro.entidad == "Teatro Góngora (y Sala Polifemo)"
    assert coro.categoria == "Música"
    assert "Navidad" in coro.etiquetas
    assert ano_nuevo.inicio == "2027-01-01T20:00"
    assert ano_nuevo.entidad == "Gran Teatro de Córdoba"
    assert ano_nuevo.es_periodo and ano_nuevo.fin == "2027-01-02T20:00"
    assert "Últimas localidades" in ano_nuevo.etiquetas
    assert ano_nuevo.descripcion.startswith("Temporada 2026/2027")


def test_ayuntamiento_distingue_periodos_y_actos():
    eventos = ayuntamiento.leer(leer("ayuntamiento.html"))
    assert [e.titulo for e in eventos] == [
        "Cantarillo 2026",
        "Matinales y zambombas flamencas",
        "Concierto de prueba de un solo día",
    ]
    cantarillo, matinales, concierto = eventos
    assert cantarillo.es_periodo and cantarillo.inicio == "2026-12-10"
    assert cantarillo.fin == "2026-12-22"
    assert cantarillo.categoria == "Música"
    assert matinales.categoria == "Flamenco"
    assert not concierto.es_periodo and concierto.inicio == "2026-12-18T20:30"


def test_uco_tarjetas_y_ficha():
    enlaces = uco.enlaces_de_tarjetas(leer("uco_tarjetas.html"))
    assert len(enlaces) == 2
    evento = uco.leer_ficha(leer("uco_ficha.html"), enlaces[0], 371)
    assert evento is not None
    assert evento.inicio == "2026-12-16T18:00"
    assert evento.categoria == "Cine"
    assert evento.lugar == "Facultad de Filosofía y Letras (Aula Magna de la Facultad)"
    assert evento.direccion == "Plaza Cardenal Salazar"


def test_uco_descarta_actos_fuera_de_cordoba():
    assert uco.leer_ficha(leer("uco_ficha_ubeda.html"), "x", 367) is None


def test_programacion_real_del_imae():
    eventos = imae.leer(leer("imae_programacion.html"))
    assert len(eventos) == 23
    axerquia = [e for e in eventos if e.entidad == "Teatro de la Axerquía"]
    assert [e.titulo for e in axerquia] == ["FILM SYMPHONY ORCHESTRA"]
    familiares = [e for e in eventos if e.categoria == "Familiar"]
    assert {e.titulo for e in familiares} == {"IMAGINANDO EL QUIJOTE", "LA ORQUESTA ESCONDIDA"}
    # Las promociones de taquilla no se muestran como etiquetas.
    assert all("Descuento" not in " ".join(e.etiquetas) for e in eventos)


def test_agenda_real_del_ayuntamiento_sin_convocatorias():
    titulos = [e.titulo for e in ayuntamiento.leer(leer("ayuntamiento_agenda.html"))]
    assert len(titulos) == 10
    assert not any("PREMIO" in t for t in titulos)  # convocatorias de años
    assert "MANOLETE, SU LEGADO" in titulos


def test_fichas_reales_de_la_uco():
    import json
    fichas = json.loads(leer("uco_fichas.json"))
    eventos = [e for f in fichas if (e := uco.desde_jsonld(f["ld"], f["url"], f["tipo"]))]
    assert len(eventos) == 6  # el concierto de Úbeda queda fuera
    teatro = eventos[0]
    assert teatro.lugar == "Teatro Cómico Principal"  # sin «(Córdoba)» repetido
    assert teatro.categoria == "Teatro y danza"
    expo = eventos[-1]
    assert expo.es_periodo and expo.inicio == "2026-12-17" and expo.fin == "2027-01-09"


def test_filtro_de_ciudad():
    assert es_de_cordoba("Teatro Cómico Principal, Calle de Ambrosio de Morales, Córdoba, España")
    assert es_de_cordoba("Campus Rabanales, N-IV, Córdoba, España")
    assert es_de_cordoba("C/ San Juan Bautista de la Salle, 7, 14012 Córdoba")
    assert es_de_cordoba("Sala Impala")
    assert not es_de_cordoba("Centro Cultural Hospital de Santiago, Avenida Cristo Rey, Úbeda, España")
    assert not es_de_cordoba("Teatro del Libertador, Av. Vélez Sarsfield 365, Córdoba, Argentina")
    assert not es_de_cordoba("Teatro Olimpia, 14650 Villa del Río")
    assert not es_de_cordoba("")


def test_unir_quita_duplicados_y_completa_datos():
    a = Evento(titulo="Concierto de Año Nuevo", inicio="2027-01-01T20:00",
               entidad="Gran Teatro de Córdoba", fuente="imae", url="a")
    b = Evento(titulo="CONCIERTO DE AÑO NUEVO", inicio="2027-01-01T20:00",
               entidad="Orquesta de Córdoba", fuente="otra", url="b",
               imagen="foto.jpg")
    resultado = unir([a, b])
    assert len(resultado) == 1
    assert resultado[0].fuente == "imae" and resultado[0].imagen == "foto.jpg"


def test_enlaces_del_rss():
    xml = """<rss><channel><link>https://eventos.uco.es/</link>
<item><title>A</title><link>https://eventos.uco.es/event_detail/1/detail/a.html</link></item>
<item><title>B</title><link>
https://eventos.uco.es/event_detail/2/detail/b.html</link></item></channel></rss>"""
    assert uco.enlaces_del_rss(xml) == [
        "https://eventos.uco.es/event_detail/1/detail/a.html",
        "https://eventos.uco.es/event_detail/2/detail/b.html",
    ]


def test_conciertos_club_solo_municipio():
    eventos = conciertos_club.leer(leer("conciertos_club.html"), "sala-impala")
    assert [e.titulo for e in eventos] == ["LAS RODES", "Benito Kamelas"]  # Lucena fuera
    assert eventos[0].inicio == "2026-12-19T22:30"
    assert eventos[0].entidad == "Sala Impala (y Sala 2 Impala)"
    assert "Desde 22€" in eventos[0].etiquetas


def test_viral_agenda_sin_duplicar_fuentes_directas():
    eventos = viral_agenda.leer(leer("viral_agenda.html"))
    entidades = [e.entidad for e in eventos]
    assert "Filmoteca de Andalucía (sede Córdoba)" in entidades
    assert "Palacio de Viana (Fundación Cajasur)" in entidades
    # Gran Teatro (IMAE), Sala M100 (conciertos.club) y la «provincia» se descartan.
    assert not any("Gran Teatro" in e or "M100" in e for e in entidades)
    assert not any("Zambombas" in e.titulo for e in eventos)
    peli = next(e for e in eventos if e.categoria == "Cine")
    assert peli.titulo == "CHRISTMAS EVE IN MILLER’S POINT"
    assert peli.descripcion.startswith("Tyler Taormina")


def test_taquilla_el_brillante():
    eventos = taquilla.leer(leer("taquilla.html"), "Teatro El Brillante", "x")
    assert [(e.titulo, e.inicio) for e in eventos] == [
        ("La nueva generación K-POP, Tributo", "2026-12-27"),
        ("De Simba a Kiara - Tributo al Rey León", "2027-01-10"),
    ]


def test_junta_filtra_localidad_y_permanentes():
    tarjetas = junta.leer_listado(leer("junta_listado.html"))
    assert [t["titulo"][:9] for t in tarjetas] == ["19 Diciem"]  # sin Lucena ni visitas de 4 años
    evento = junta.leer_ficha(leer("junta_ficha.html"), tarjetas[0])
    assert evento.inicio == "2026-12-19T11:00"
    assert evento.lugar == "Patio de Romero de Torres"
    assert evento.direccion == "Plaza del Potro, 1"
