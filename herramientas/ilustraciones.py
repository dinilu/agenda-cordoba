"""Genera las ilustraciones SVG originales de la web (docs/recursos/img).
Uso: python herramientas/ilustraciones.py"""
from pathlib import Path

DEST = Path(__file__).resolve().parent.parent / "docs" / "recursos" / "img"
DEST.mkdir(parents=True, exist_ok=True)

CREMA, TERRACOTA, AZAHAR, COBALTO, TINTA, VERDE = "#FBF3E4", "#C2502E", "#F29E38", "#1F4E9C", "#2A1E17", "#3F7D4E"


def arco(x, y, w, h, dovelas=11, c1=TERRACOTA, c2=CREMA):
    """Arco de herradura bicolor (como los de la Mezquita) con base en (x, y+h)."""
    r = w / 2
    cx, cy = x + r, y + r
    partes = []
    import math
    ext, inn = r, r * 0.62
    a0, a1 = math.radians(200), math.radians(-20)
    for i in range(dovelas):
        t0 = a0 + (a1 - a0) * i / dovelas
        t1 = a0 + (a1 - a0) * (i + 1) / dovelas
        p = [(cx + ext * math.cos(t0), cy - ext * math.sin(t0)), (cx + ext * math.cos(t1), cy - ext * math.sin(t1)),
             (cx + inn * math.cos(t1), cy - inn * math.sin(t1)), (cx + inn * math.cos(t0), cy - inn * math.sin(t0))]
        d = "M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in p) + "Z"
        partes.append(f'<path d="{d}" fill="{c1 if i % 2 == 0 else c2}"/>')
    # columnas
    yb = cy - ext * math.sin(a0)
    partes.append(f'<rect x="{cx-ext*1.0:.1f}" y="{yb:.1f}" width="{w*0.12:.1f}" height="{y+h-yb:.1f}" rx="3" fill="{TINTA}" opacity=".85"/>')
    partes.append(f'<rect x="{cx+ext*1.0-w*0.12:.1f}" y="{yb:.1f}" width="{w*0.12:.1f}" height="{y+h-yb:.1f}" rx="3" fill="{TINTA}" opacity=".85"/>')
    return "".join(partes)


def flor(x, y, r=10, c="#fff"):
    import math
    p = "".join(f'<ellipse cx="{x+r*0.9*math.cos(math.radians(a)):.1f}" cy="{y+r*0.9*math.sin(math.radians(a)):.1f}" rx="{r*0.55:.1f}" ry="{r*0.32:.1f}" transform="rotate({a} {x+r*0.9*math.cos(math.radians(a)):.1f} {y+r*0.9*math.sin(math.radians(a)):.1f})" fill="{c}"/>' for a in range(0, 360, 72))
    return p + f'<circle cx="{x}" cy="{y}" r="{r*0.3:.1f}" fill="{AZAHAR}"/>'


def guardar(nombre, w, h, cuerpo, titulo):
    (DEST / nombre).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{titulo}">'
        f"<title>{titulo}</title>{cuerpo}</svg>\n", encoding="utf-8")


# Cabecera: arquería y azahar. Se repite a lo ancho sin cortes (8 arcos de 150 = 1200)
cuerpo = ''  # fondo transparente: se ve el naranja de la portada
cuerpo += f''
for i, x in enumerate(range(-40, 1240, 150)):
    cuerpo += arco(x, 110, 150, 210, c1=TERRACOTA if i % 2 else "#A8401F")
cuerpo += f'<rect y="300" width="1200" height="20" fill="{TINTA}" opacity=".85"/>'
for x, y, r in [(140, 98, 12), (450, 96, 10), (760, 100, 12), (1150, 230, 13)]:
    cuerpo += flor(x, y, r)
guardar("cabecera.svg", 1200, 320, cuerpo, "Arquería de herradura bicolor con flores de azahar")

# Logotipo
cuerpo = f'<rect width="64" height="64" rx="16" fill="{TERRACOTA}"/>' + arco(10, 12, 44, 46, dovelas=9, c1=AZAHAR, c2=CREMA)
guardar("logo.svg", 64, 64, cuerpo, "Agenda Cultural de Córdoba")

# Ilustraciones por categoría (se usan cuando un evento no trae imagen)
def lienzo(fondo, motivo, detalle):
    return (f'<rect width="400" height="240" fill="{fondo}"/>'
            f'<g opacity=".18" fill="#fff">' + "".join(f'<circle cx="{x}" cy="{y}" r="3"/>' for x in range(20, 400, 40) for y in range(20, 240, 40)) + "</g>"
            + motivo + detalle)

cats = {
    "musica": (COBALTO, '<g fill="#FBF3E4"><ellipse cx="160" cy="170" rx="26" ry="19" transform="rotate(-20 160 170)"/><ellipse cx="260" cy="150" rx="26" ry="19" transform="rotate(-20 260 150)"/><rect x="180" y="62" width="9" height="108"/><rect x="280" y="42" width="9" height="108"/><path d="M180 62 L289 42 L289 72 L180 92Z"/></g>', flor(330, 60, 14, AZAHAR), "Música"),
    "teatro": ("#8E3B6B", f'<g><path d="M120 70 q50 -20 100 0 v60 q-50 70 -100 0z" fill="{CREMA}"/><path d="M200 90 q50 -20 100 0 v60 q-50 70 -100 0z" fill="{AZAHAR}"/><g fill="{TINTA}"><circle cx="150" cy="100" r="7"/><circle cx="190" cy="100" r="7"/><path d="M150 135 q20 18 40 0" stroke="{TINTA}" stroke-width="6" fill="none"/><circle cx="230" cy="120" r="7"/><circle cx="270" cy="120" r="7"/><path d="M230 165 q20 -18 40 0" stroke="{TINTA}" stroke-width="6" fill="none"/></g></g>', "", "Teatro y danza"),
    "flamenco": ("#B3261E", "".join(f'<path d="M200 190 L{200+150*__import__("math").cos(__import__("math").radians(a)):.0f} {190-150*__import__("math").sin(__import__("math").radians(a)):.0f} A150 150 0 0 1 {200+150*__import__("math").cos(__import__("math").radians(a+18)):.0f} {190-150*__import__("math").sin(__import__("math").radians(a+18)):.0f}Z" fill="{CREMA if i%2==0 else AZAHAR}"/>' for i, a in enumerate(range(18, 162, 18))) + f'<circle cx="200" cy="190" r="12" fill="{TINTA}"/>', "", "Flamenco"),
    "cine": (TINTA, f'<g fill="none" stroke="{CREMA}" stroke-width="10"><circle cx="200" cy="120" r="70"/></g><g fill="{AZAHAR}">' + "".join(f'<circle cx="{200+40*__import__("math").cos(__import__("math").radians(a)):.0f}" cy="{120+40*__import__("math").sin(__import__("math").radians(a)):.0f}" r="15"/>' for a in range(0, 360, 72)) + f'</g><circle cx="200" cy="120" r="8" fill="{CREMA}"/>', "", "Cine"),
    "exposiciones": (VERDE, f'<rect x="110" y="45" width="180" height="150" rx="6" fill="{AZAHAR}"/><rect x="128" y="63" width="144" height="114" fill="{CREMA}"/><circle cx="235" cy="95" r="16" fill="{AZAHAR}"/><path d="M128 177 L180 115 L215 150 L240 130 L272 177Z" fill="{TERRACOTA}"/>', "", "Exposiciones"),
    "letras": ("#B07A1F", f'<path d="M200 70 q-50 -20 -100 0 v120 q50 -20 100 0z" fill="{CREMA}"/><path d="M200 70 q50 -20 100 0 v120 q-50 -20 -100 0z" fill="#FFF8EA"/><g stroke="#B07A1F" stroke-width="5" stroke-linecap="round" opacity=".6"><path d="M120 95 h60 M120 115 h60 M120 135 h50 M220 95 h60 M220 115 h60 M220 135 h45"/></g>', "", "Letras y pensamiento"),
    "familiar": (AZAHAR, f'<g><ellipse cx="160" cy="95" rx="38" ry="46" fill="{TERRACOTA}"/><ellipse cx="240" cy="85" rx="38" ry="46" fill="{COBALTO}"/><ellipse cx="205" cy="115" rx="34" ry="42" fill="{CREMA}"/><path d="M160 141 q10 40 45 70 M240 131 q-5 50 -35 80 M205 157 v55" stroke="{TINTA}" stroke-width="3" fill="none"/></g>', "", "Familiar"),
    "visitas": ("#2E6F73", f'<g><rect x="120" y="185" width="160" height="14" rx="3" fill="{CREMA}"/><path d="M110 80 L200 40 L290 80Z" fill="{AZAHAR}"/><rect x="118" y="80" width="164" height="10" fill="{CREMA}"/>' + "".join(f'<rect x="{x}" y="96" width="18" height="86" rx="3" fill="{CREMA}"/>' for x in (132, 172, 210, 250)) + '</g>', flor(330, 70, 14, AZAHAR), "Visitas y patrimonio"),
    "otros": (TERRACOTA, arco(130, 40, 140, 170, c1=AZAHAR, c2=CREMA), flor(320, 70, 18) + flor(80, 180, 12), "Cultura en Córdoba"),
}
for nombre, (fondo, motivo, detalle, titulo) in cats.items():
    guardar(f"cat-{nombre}.svg", 400, 240, lienzo(fondo, motivo, detalle), titulo)
print(sorted(p.name for p in DEST.iterdir()))
