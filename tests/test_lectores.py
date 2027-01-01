"""Pruebas de los lectores con muestras reales de cada web (sin conexión)."""

import json
from pathlib import Path

from recogida.filtros import es_de_cordoba
from recogida.fuentes import biblioteca, cinecercano, conciertos_club, gala, junta, participa, taquilla, ayuntamiento, imae, uco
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


def test_cinecercano_fecha_hora_y_lugar_desde_el_texto():
    import json
    eventos = cinecercano.leer(json.loads(leer("cinecercano.json")))
    assert [e.titulo for e in eventos] == ["Lapönia", "Pioneras. Solo querían jugar"]
    laponia = eventos[0]
    assert laponia.inicio == "2026-12-20T18:00"
    assert laponia.lugar.startswith("Salón de Actos de la Facultad de Filosofía y Letras")
    assert eventos[1].inicio == "2026-11-29T19:30"


def test_unir_detecta_duplicados_con_titulo_distinto():
    a = Evento(titulo="LAS RODES", inicio="2026-12-19T22:30", entidad="Sala Impala", fuente="conciertos_club", url="a")
    b = Evento(titulo="Las Rodes en concierto", inicio="2026-12-19T22:30", entidad="Sala Impala", fuente="otra", url="b",
               descripcion="Gira de presentación")
    c = Evento(titulo="Otro grupo", inicio="2026-12-19T22:30", entidad="Sala M100", fuente="x", url="c")
    d = Evento(titulo="Las Rodes acústico", inicio="2026-12-19T22:30", entidad="Gran Teatro", fuente="y", url="d",
               lugar="Gran Teatro")
    a.lugar = "Sala Impala"
    unidos = unir([a, b, c, d])
    assert [e.titulo for e in unidos] == ["LAS RODES", "Otro grupo", "Las Rodes acústico"]
    assert unidos[0].descripcion == "Gira de presentación"


def test_gratis_e_infantil():
    assert Evento(titulo="Concierto", inicio="2027-01-01", entidad="x", fuente="x", url="u",
                  descripcion="Entrada libre hasta completar aforo").gratis is True
    assert Evento(titulo="Concierto", inicio="2027-01-01", entidad="x", fuente="x", url="u",
                  etiquetas=["Desde 22€"]).gratis is False
    assert Evento(titulo="Concierto", inicio="2027-01-01", entidad="x", fuente="x", url="u").gratis is None
    assert Evento(titulo="Títeres en la plaza", inicio="2027-01-01", entidad="x", fuente="x", url="u").infantil


def test_participa_solo_actividades_culturales():
    import json
    elegidas = participa.elegir(json.loads(leer("participa_lista.json")))
    assert [c for _, c in elegidas] == ["Familiar"]  # el curso para asociaciones queda fuera
    evento = participa.leer_ficha(leer("participa_ficha.html"), elegidas[0][0], "Familiar")
    assert evento.inicio == "2026-12-24T11:00"
    assert evento.lugar == "Zona Comercial de Paraíso Arenal"
    assert evento.infantil


def test_gala_solo_actos_en_cordoba():
    import json
    eventos = gala.leer(json.loads(leer("gala.json")))
    assert [e.titulo for e in eventos] == ["Ben Clark presenta el poemario «Semiótica nuclear» en la Fundación"]
    assert eventos[0].inicio == "2026-10-21T19:00"
    assert eventos[0].categoria == "Letras y pensamiento"


def test_calendario_ics(tmp_path):
    from recogida import calendario
    e = Evento(titulo="Concierto; con, comas", inicio="2026-12-19T22:30", entidad="Sala Impala",
               fuente="x", url="https://ejemplo.es", lugar="Sala Impala", categoria="Música",
               descripcion="Una descripción bastante larga " * 5)
    larga = Evento(titulo="Exposición", inicio="2026-10-01", fin="2027-02-01", entidad="x",
                   fuente="x", url="u", categoria="Exposiciones", es_periodo=True)
    calendario.escribir([e, larga], tmp_path)
    todo = (tmp_path / "todo.ics").read_bytes()
    assert b"DTSTART;TZID=Europe/Madrid:20261219T223000" in todo
    assert "SUMMARY:Concierto\; con\\, comas".encode() in todo
    assert b"Exposici" not in todo  # los periodos largos solo van en exposiciones.ics
    assert "Exposición".encode() in (tmp_path / "exposiciones.ics").read_bytes()
    assert all(len(linea) <= 75 for linea in todo.split(b"\r\n"))


def test_reclasificacion_y_descartes():
    from recogida import clasificacion
    institucional = Evento(titulo="Presentación oficial", inicio="2026-12-16T11:00", entidad="Teatro Góngora",
                           fuente="imae", url="u", categoria="Música", etiquetas=["Acto Institucional", "Música"])
    visita = Evento(titulo="19 Diciembre: visita artística al patio de los Romero de Torres", inicio="2026-12-19",
                    entidad="Patio de Romero de Torres", fuente="junta", url="u")
    esad = Evento(titulo="En tierra extraña", inicio="2026-12-17", entidad="ESAD Córdoba", fuente="junta", url="u")
    expo = Evento(titulo="La picadura de la tarántula", inicio="2026-10-16", fin="2027-03-28", es_periodo=True,
                  entidad="C3A – Centro de Creación Contemporánea de Andalucía", fuente="junta", url="u")
    for e in (institucional, visita, esad, expo):
        clasificacion.reclasificar(e)
    assert [e.categoria for e in (institucional, visita, esad, expo)] == [
        "Otros", "Visitas y patrimonio", "Teatro y danza", "Exposiciones"]
    assert not clasificacion.es_evento(Evento(titulo="Subvenciones de la Delegación de Cultura",
                                              inicio="2026-12-01", entidad="x", fuente="x", url="u"))


def test_unir_con_y_sin_hora():
    a = Evento(titulo="EL FUEGO EN LA NIEVE. ORQUESTA DE CÓRDOBA. ABONO 6", inicio="2027-01-21T20:00",
               entidad="Gran Teatro de Córdoba", fuente="imae", url="a", lugar="Gran Teatro")
    b = Evento(titulo="El fuego en la nieve", inicio="2027-01-21", entidad="Gran Teatro de Córdoba",
               fuente="junta", url="b", lugar="Gran Teatro de Córdoba")
    assert len(unir([a, b])) == 1


def test_historico_acumula_sin_duplicar(tmp_path):
    import json
    from recogida import historico
    a = Evento(titulo="Concierto", inicio="2026-12-19T22:30", entidad="Sala Impala", fuente="x", url="u")
    b = Evento(titulo="Expo", inicio="2027-01-05", entidad="C3A", fuente="x", url="u")
    historico.actualizar([a, b], tmp_path, "2026-12-15")
    a.lugar = "Sala Impala"
    historico.actualizar([a], tmp_path, "2026-12-16")
    dic = json.loads((tmp_path / "2026-12.json").read_text())
    assert len(dic) == 1 and dic[0]["lugar"] == "Sala Impala" and dic[0]["visto"] == "2026-12-15"
    indice = json.loads((tmp_path / "indice.json").read_text())
    assert indice == {"desde": "2026-12-15", "meses": {"2026-12": 1, "2027-01": 1}}


def test_biblioteca_pdf_solo_actividades_abiertas():
    eventos = biblioteca.leer_texto(leer("biblioteca_pdf.txt"), "https://ejemplo/pdf")
    titulos = [e.titulo for e in eventos]
    # Fuera: club de lectura (grupo cerrado) y visita de grupo escolar.
    assert not any("Club" in t or "Visita guiada" in t for t in titulos)
    concierto = next(e for e in eventos if e.titulo.startswith("Concierto de cámara"))
    assert concierto.inicio == "2026-12-13T12:30" and concierto.categoria == "Música"
    assert concierto.gratis and concierto.lugar == "Biblioteca Grupo Cántico (Biblioteca infantil)"
    cuento = next(e for e in eventos if e.titulo.startswith("Cuentacuentos"))
    assert cuento.infantil and cuento.categoria == "Familiar"
    assert "Bach" in concierto.descripcion


def test_uco_tipos_ampliados_y_filtro_cultural():
    # Desplegable construido para la prueba con la misma forma que el de la portada.
    html = """<select name="type"><option value="-1">Todos los tipos</option>
      <option value="367">Eventos culturales</option><option value="500">Conferencias</option>
      <option value="501">Congresos</option><option value="502">Presentaciones de libros</option>
      <option value="503">Cursos</option><option value="504">Deportes</option></select>
      <select name="campus"><option value="7">Rabanales</option></select>"""
    assert uco.tipos_ampliados(html) == {500: "Conferencias", 502: "Presentaciones de libros"}
    assert uco.es_cultural_abierto("Conferencia «Nudos borgeanos, poesía y matemáticas»", "Cosmopoética 2026")
    assert uco.es_cultural_abierto("Paisajes y flora de Córdoba en textos históricos", "Acceso libre hasta completar aforo")
    assert not uco.es_cultural_abierto("Seminario de investigación en biología de plantas", "")
    assert not uco.es_cultural_abierto("Curso de LinkedIn para la mejora de la empleabilidad", "")
    assert not uco.es_cultural_abierto("Reunión del consejo de departamento", "")


def test_conferencias_van_a_letras():
    from recogida import clasificacion
    e = Evento(titulo="Conferencia «La danza en época romana»", inicio="2027-01-19T19:00",
               entidad="x", fuente="uco", url="u", categoria="Teatro y danza")
    clasificacion.reclasificar(e)
    assert e.categoria == "Letras y pensamiento"


def test_uco_agenda_cultural_y_en_la_ciudad():
    from datetime import date
    from recogida.fuentes import uco_agenda
    agenda = json.loads(leer("uco_agenda.json"))
    eventos = {e.titulo: e for e in uco_agenda.leer(agenda, date(2026, 12, 17))}
    # Cultural y en Córdoba, sin la fecha del principio del título.
    cine = eventos['Cinefórum "Algo para recordar" (Aula de Cine de la UCO)']
    assert cine.inicio == "2026-12-18T18:00" and cine.categoria == "Cine"
    assert cine.lugar == "Facultad de Filosofía y Letras" and cine.direccion == "Plaza Cardenal Salazar"
    assert cine.url.endswith("/agenda/eventodetalle/19879/-")
    assert any(t.startswith("Aula de Teatro de la UCO") for t in eventos)
    assert any(t.startswith("Encuentros Cienciaficcionados") for t in eventos)
    # Fuera de la ciudad (Úbeda, Lucena, Madrid), sin lugar, o académico: fuera.
    assert not any("Coro Averroes" in t or "Cátedra del Frío" in t or "Formas en Diálogo" in t for t in eventos)
    assert not any("FUNDECOR" in t or "Antibióticos" in t or "certamen" in t or "poder de la imagen" in t
                   for t in eventos)
    # Exposiciones: periodo con las fechas del título («Del 25/11/26 - 24/01/27»; «Hasta 03/01/27»).
    gerda = next(e for t, e in eventos.items() if "Gerda" in t)
    assert gerda.es_periodo and (gerda.inicio, gerda.fin) == ("2026-11-25", "2027-01-24")
    fotos = next(e for t, e in eventos.items() if "PBIFCPC" in t)
    assert fotos.es_periodo and fotos.fin == "2027-01-03" and fotos.inicio <= "2026-12-17"
    # El iCal dice 12/01 y el título 19/01/27: manda el título; «19/01/26» es errata del año.
    danza = [e for t, e in eventos.items() if "La danza en época romana" in t]
    assert {e.inicio for e in danza} == {"2027-01-19T19:00"}


def test_unir_por_titulo_entre_comillas_y_sitio():
    from recogida.principal import unir
    a = Evento(titulo='Conferencia "Vida y muerte de las mujeres en la Hispania romana”',
               inicio="2027-01-12T19:00", entidad="UCO", fuente="uco", url="u1",
               lugar="Diputación Provincial de Córdoba")
    b = Evento(titulo="Ciclo de conferencias paralelo a la muestra “Córdoba romana”: "
                     "\"Vida y muerte de las mujeres en la Hispania romana”",
               inicio="2027-01-12T19:00", entidad="UCO", fuente="uco_agenda", url="u2",
               lugar="Salón de Actos de la Diputación de Córdoba")
    c = Evento(titulo="Concierto en el Gran Teatro", inicio="2027-01-12T19:00", entidad="X",
               fuente="imae", url="u3", lugar="Teatro Góngora")
    assert [e.url for e in unir([a, b, c])] == ["u1", "u3"]


def test_titulos_en_mayusculas():
    from recogida import mayusculas
    def ev(titulo, descripcion=None):
        return Evento(titulo=titulo, inicio="2027-01-10", entidad="X", fuente="imae", url=titulo,
                      descripcion=descripcion)
    eventos = [
        ev("JORNADAS SOBRE CARLOS VILLARÍAS", "Homenaje al pintor Carlos Villarías en su centenario."),
        ev("EL MATRIMONIO DE MARÍA BRAUN", "Ciclo de cine de la Filmoteca con María y otros personajes."),
        ev("A CIELO ABIERTO. ORQUESTA DE CÓRDOBA. ABONO 5"),
        ev("III GALA DE NAVIDAD + SFDK"),
        ev("HANNA Y LAS NAVIDADES OLVIDADAS"),
        ev("Trinidad Montero «La Trini». Indómita"),
    ]
    assert mayusculas.arreglar_titulos(eventos) == 5
    assert [e.titulo for e in eventos] == [
        "Jornadas sobre Carlos Villarías",
        "El matrimonio de María Braun",
        "A cielo abierto. Orquesta de Córdoba. Abono 5",
        "III Gala de Navidad + SFDK",
        "Hanna y las Navidades olvidadas",
        "Trinidad Montero «La Trini». Indómita",
    ]


def test_avanti_listado_e_ical():
    from recogida.fuentes import avanti
    fichas = avanti.ids_del_listado(leer("avanti_listado.html"))
    assert list(fichas) == ["1415657821", "1415697314"]
    assert fichas["1415697314"].startswith("https://www.teatroavanti.com/en/events/view/1415697314/")
    e = avanti.leer_ical(leer("avanti.ics"), "1415657821", fichas["1415657821"])
    assert e.titulo == "DIVORCIARSE A LOS 40 CON DIEGO ARJONA"
    assert e.inicio == "2027-01-15T20:30" and e.lugar == "Teatro Avanti"
    assert e.categoria == "Teatro y danza" and not e.infantil and "Público adulto" in e.etiquetas
    assert "divorcio en la madurez, con monólogo" in e.descripcion and "hechos reales" in e.descripcion
    assert e.imagen.endswith("getsmallimage?id=1415657821&h=400&w=400")
    familiar = avanti.leer_ical(
        "BEGIN:VEVENT\nSUMMARY:LOS TRES CERDITOS - JABETÍN TEATRO - Domingo 24 Enero (12:00 h) Público Familiar\n"
        "DTSTART:20270124T110000Z\nEND:VEVENT\n", "1415697314", fichas["1415697314"])
    assert familiar.titulo == "LOS TRES CERDITOS - JABETÍN TEATRO"
    assert familiar.inicio == "2027-01-24T12:00" and familiar.infantil


def test_mayusculas_en_un_trozo_y_misma_obra():
    from recogida import mayusculas
    from recogida.principal import unir
    e = Evento(titulo="ANIMAL DE COMPAÑÍA - Jorge Bolaños", inicio="2027-01-17T18:00", entidad="X",
               fuente="avanti", url="a", lugar="Teatro Avanti")
    mayusculas.arreglar_titulos([e])
    assert e.titulo == "Animal de compañía - Jorge Bolaños"
    a = Evento(titulo="ALADDÍN: UN VIAJE MÁGICO - Compañía Amateur Danza Avanti", inicio="2027-03-14T18:00",
               entidad="X", fuente="avanti", url="a", lugar="Teatro Avanti")
    b = Evento(titulo="Aladdin. El musical", inicio="2027-03-14T18:00", entidad="Y",
               fuente="conciertos_club", url="b", lugar="Teatro Avanti")
    c = Evento(titulo="Aladdin para peques", inicio="2027-03-14T12:00", entidad="Y",
               fuente="conciertos_club", url="c", lugar="Teatro Avanti")
    assert [x.url for x in unir([a, b, c])] == ["a", "c"]
