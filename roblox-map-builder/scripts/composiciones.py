"""Composiciones: de un prompt pobre salen con punto focal, primer plano, plano medio y fondo ya resueltos.
Cada una recibe el mapa (m) y un azar, coloca piezas con m.pon y devuelve las vistas de control."""
import math
from mathutils import Vector, noise
import kit as K

T = math.tau


def _comunes(m, r):
    te = m.tema; m.pieza("torre_g", lambda p: K.torre(p, 6.5, 74, rng=r)); m.pieza("torre_m", lambda p: K.torre(p, 4.4, 58, rng=r)); m.pieza("torre_o", lambda p: K.torre(p, 5.2, 66, tejado="remate", rng=r)); m.pieza("torre_p", lambda p: K.torre(p, 3.0, 34, tejado="remate", rng=r))
    for k in range(3): m.pieza(f"roca{k}", lambda p: K.roca(p, 9, r)); m.pieza(f"arbol{k}", lambda p: K.arbol(p, te["arbol"], (13, 16, 11)[k], r))
    m.pieza("mata", lambda p: K.mata(p, r)); m.pieza("farol", lambda p: K.farol(p)); m.pieza("balaustre", lambda p: K.balaustrada(p)); m.pieza("maceta", lambda p: K.maceta(p, 2.5, r)); m.pieza("cajas", lambda p: K.cajas(p, r)); m.pieza("bandera", lambda p: K.bandera(p))


def _esparce(m, r, nombres, n, zona, altura, esc=(.7, 1.3), libre=None):
    for _ in range(n):
        for _ in range(12):
            x, y = r.uniform(zona[0], zona[2]), r.uniform(zona[1], zona[3])
            if not libre or libre(x, y): m.pon(r.choice(nombres), (x, y, altura(x, y)), r.uniform(0, 360), r.uniform(*esc)); break


def canon(m, r, o):
    """Garganta con río, viaducto recorrible y palacio en terrazas sobre el acantilado."""
    _comunes(m, r); ag = -74; m.agua(ag); L = o.get("largo", 336)
    m.pieza("puente", lambda p: K.puente(p, L, 22, 46)); m.pon("puente", (0, 0, 0), 90)
    m.pieza("puente2", lambda p: K.puente(p, 250, 18, 40)); m.pon("puente2", (-176, 118, 4), 8); m.pieza("puente3", lambda p: K.puente(p, 200, 13, 30)); m.pon("puente3", (-92, 20, -34), 96)
    for k in range(round(L / 12)):
        y = -L / 2 + (k + .5) * 12
        for s in (-1, 1): m.pon("balaustre", (s * 10.15, y, .15), 90)
    for k in range(round(125 / 12) * 2):
        for s in (-1, 1): m.pon("balaustre", (-176 + math.cos(math.radians(8)) * (-119 + k * 12) - s * math.sin(math.radians(8)) * 8.2, 118 + math.sin(math.radians(8)) * (-119 + k * 12) + s * 8.2, 4.15), 8, .97)
    for k, y in enumerate(range(-int(L / 2) + 22, int(L / 2) - 10, 38)):
        m.pon("maceta", (-6.6, y, 0), r.uniform(0, 360)); m.pon(f"arbol{k % 3}", (-6.6, y, 2.6), r.uniform(0, 360), r.uniform(.68, .84))
        if k % 2: m.pon("maceta", (6.9, y + 17, 0), 0, .8); m.pon(f"arbol{(k + 1) % 3}", (6.9, y + 17, 2.0), r.uniform(0, 360), .56)
    m.pieza("petalos", lambda p: _petalos(p, r)); [m.pon("petalos", (r.uniform(-7, 7), r.uniform(-L / 2, L / 2), .06), r.uniform(0, 360), r.uniform(.8, 1.4)) for _ in range(46)]
    m.pieza("frente", lambda p: K.acantilado(p, 380, 206, 90, r, 4, 5.2)); m.pon("frente", (-40, 262, ag - 6), 0); m.pieza("lado", lambda p: K.acantilado(p, 420, 158, 90, r, 3, 5.4)); m.pon("lado", (196, 60, ag - 6), -90); m.pon("lado", (-356, 70, ag - 6), 90, 1.12); m.pieza("cierre", lambda p: K.acantilado(p, 300, 86, 60, r, 2, 5)); m.pon("cierre", (0, -196, ag - 6), 180); m.pon("frente", (-330, 330, ag - 6), 34, 1.05)
    m.salto("salto1", "frente", -24, 22, 6); m.salto("salto2", "frente", 84, 10, 6); m.salto("salto3", "lado", 128, 15, 6)
    for k in range(46): x = r.uniform(-190, 170); m.pon(f"arbol{k % 3}", (x, 262 + r.uniform(2, 60), ag + 200 + r.uniform(-2, 3)), r.uniform(0, 360), r.uniform(1.2, 2.2)); m.pon(f"arbol{k % 3}", (205 + r.uniform(4, 60), r.uniform(-140, 250), ag + 152 + r.uniform(-1, 4)), r.uniform(0, 360), r.uniform(1.0, 1.9))
    # palacio en terrazas: cada nivel se retrasa y sube; las torres rompen la línea horizontal
    m.pieza("arq5", lambda p: (K.arqueria(p, 5, 9, 17, 16, 2), K.tapa(p, 45, 16, 34))); m.pieza("arq3", lambda p: (K.arqueria(p, 3, 9, 17, 14, 3), K.tapa(p, 27, 14, 51))); m.pieza("arq7", lambda p: (K.arqueria(p, 7, 8, 14, 18, 1), K.tapa(p, 56, 18, 14)))
    niveles = [(64, -52), (92, -20), (120, 14), (146, 44)]
    for k, (x, z) in enumerate(niveles):
        for q, y in enumerate(range(-30, 190, 62)):
            yy = y + 18 * (k % 2) + r.uniform(-6, 6); n = r.choice(["arq5", "arq7", "arq5"]); m.pon(n, (x, yy, z), -90 + r.uniform(-7, 7)); alto = 34 if n == "arq5" else 14
            m.pon(f"roca{q % 3}", (x + 4, yy, z - 13), r.uniform(0, 360), r.uniform(2.3, 3.1))
            for j in range(4): m.pon("balaustre", (x - 7.4, yy - 18 + j * 12, z + alto + .6), 90, .9)
            for j in range(3): m.pon(f"arbol{(q + j) % 3}", (x + r.uniform(-4, 5), yy + r.uniform(-20, 20), z + alto + .6), r.uniform(0, 360), r.uniform(.62, 1.05))
            if r.random() < .8: m.pon(r.choice(["torre_m", "torre_g", "torre_o"]), (x - 6, yy + 29, z - 16), 0, r.uniform(.82, 1.12))
            if r.random() < .6: m.pon("torre_p", (x - 8, yy - 24, z + alto - 6), 0, r.uniform(.8, 1.1))
    m.pon("arq3", (166, 96, 66), -90); m.pon("torre_o", (160, 120, 60), 0, 1.35); m.pon("torre_g", (160, 66, 62), 0, 1.2)
    for x, y, z, n, e in ((30, 150, -40, "torre_o", 1.15), (-30, 176, -30, "torre_g", 1.0), (52, 40, -66, "torre_m", 1.05), (-54, 150, -60, "torre_m", 1.1), (-96, 196, -48, "torre_o", 1.2), (-150, 210, -50, "torre_g", 1.1), (-262, 100, -46, "torre_o", 1.15), (-250, 140, -40, "torre_g", .95), (-286, 60, -44, "torre_o", 1.3), (-236, 30, -62, "torre_m", 1.1), (-74, -30, -72, "torre_m", .9)): m.pon(n, (x, y, z), r.uniform(0, 60), e); m.pon(f"roca{r.randrange(3)}", (x, y, z - 10), r.uniform(0, 360), r.uniform(1.6, 2.3))
    m.pieza("portal", lambda p: K.portico(p, 26, 30, 7)); m.pon("portal", (0, L / 2 + 2, 0)); m.pon("portal", (0, -L / 2 - 2, 0)); [m.pon("torre_p", (s * 17, L / 2 + 3, -2), 0, 1.25) for s in (-1, 1)]
    _esparce(m, r, ["roca0", "roca1", "roca2"], 46, (-300, -170, 190, 230), lambda x, y: ag - 2, (.35, 1.3), lambda x, y: abs(x) > 26)
    m.bancos(30, (-300, -160, 180, 240), ag + 6, 46); m.bancos(12, (-200, 150, 140, 236), ag + 60, 52)
    m.jugador((0, -72, 0)); return [("jugador", (4.2, -96, 10.5), (-1.0, -40, 4.6), 52), ("lateral", (74, -128, 34), (-16, 40, -8), 50), ("aerea", (-150, -210, 120), (20, 60, -10), 48), ("detalle", (2.2, -84, 5.4), (-7.5, -66, 5.2), 44)]


def _petalos(p, r):
    i = p.m("hojas"); p.fol = p.fol or {}
    for _ in range(26):
        x, y, a, t = r.gauss(0, 1.8), r.gauss(0, 1.8), r.uniform(0, T), r.uniform(.10, .2); vs = [p.bm.verts.new((x + math.cos(a + q) * t, y + math.sin(a + q) * t, r.uniform(0, .03))) for q in (0, T / 4, T / 2, 3 * T / 4)]
        for v in vs: p.fol[v] = (Vector((0, 0, 1)), 1)
        p._cara(vs, i, [(.47, .47), (.53, .47), (.53, .53), (.47, .53)])


def isla(m, r, o):
    """Archipiélago flotante con castillo, puentes entre peñones y cascadas al vacío."""
    _comunes(m, r); m.pieza("pena_g", lambda p: K.pena(p, 92, 120, r)); m.pieza("pena_m", lambda p: K.pena(p, 40, 62, r)); m.pieza("pena_p", lambda p: K.pena(p, 17, 30, r)); m.pon("pena_g", (0, 0, 0)); m.pon("pena_m", (-4, -176, -6)); m.pon("pena_m", (172, -30, 22), 70, .9); m.pon("pena_m", (-190, 60, 34), 160, 1.1)
    for a in range(11): g = a / 11 * T + r.uniform(-.2, .2); R = r.uniform(170, 300); m.pon("pena_p", (math.cos(g) * R, math.sin(g) * R + 40, r.uniform(-60, 90)), r.uniform(0, 360), r.uniform(.6, 2.1))
    m.pieza("puente", lambda p: K.puente(p, 64, 14, 14)); m.pon("puente", (-2, -114, -1.0), 90); [m.pon("balaustre", (-2 + s * 6.2, -140 + k * 11.6, -.85), 90, .97) for k in range(5) for s in (-1, 1)]
    m.pieza("muralla", lambda p: K.muralla(p, 34, 17)); m.pieza("portal", lambda p: K.portico(p, 22, 24, 7)); R = 56
    for k in range(10):
        a = -T / 4 + (k + .5) / 10 * T; x, y = math.cos(a) * R, math.sin(a) * R + 6; g = math.degrees(a) + 90; m.pon("torre_p", (math.cos(a - T / 20) * R * 1.04, math.sin(a - T / 20) * R * 1.04 + 6, .5), 0, 1.0); m.pon("muralla", (x, y, .5), g)
    m.pon("portal", (0, -52, .4)); m.pieza("cuerpo", lambda p: (K.arqueria(p, 5, 9, 17, 30, 2), K.tapa(p, 45, 30, 34))); m.pieza("alto", lambda p: (K.arqueria(p, 3, 9, 15, 20, 2), K.tapa(p, 27, 20, 30))); m.pon("cuerpo", (0, 24, 1)); m.pon("alto", (0, 28, 35.6))
    for x, y, z, n, e in ((-25, 12, 0, "torre_g", 1.0), (25, 12, 0, "torre_g", 1.0), (-24, 40, 0, "torre_o", 1.25), (24, 40, 0, "torre_m", 1.35), (0, 34, 60, "torre_o", .95), (-13, 20, 30, "torre_p", 1.2), (13, 20, 30, "torre_p", 1.2)): m.pon(n, (x, y, z), 0, e)
    m.pieza("camino", lambda p: K.terreno(p, 1, lambda x, y: 0, 1)) if False else None; m.pieza("losas", lambda p: _camino(p, 12, 46)); m.pon("losas", (0, -29, 1.9)); m.pon("losas", (0, -76, .75), 0, .95); m.pieza("fuente", lambda p: K.fuente(p, 8)); m.pon("fuente", (0, -22, 1.9))
    m.pieza("salto", lambda p: K.cascada(p, 13, 170, 16, rng=r)); m.pon("salto", (70, -58, .6), 50); m.pon("salto", (-206, 22, 34), -20, .7); lib = lambda x, y: R + 9 < math.hypot(x, y - 6) < 84 and abs(x) > 11
    _esparce(m, r, ["arbol0", "arbol1", "arbol2"], 40, (-88, -88, 88, 88), lambda x, y: .6, (.7, 1.25), lib); _esparce(m, r, ["mata"], 240, (-86, -86, 86, 86), lambda x, y: .8, (.8, 1.6), lambda x, y: math.hypot(x, y) < 85 and abs(x) > 7 and not (abs(x) < 32 and 2 < y < 60)); _esparce(m, r, ["roca0", "roca1", "roca2"], 16, (-88, -88, 88, 88), lambda x, y: -.6, (.15, .5), lib)
    _esparce(m, r, ["arbol0", "arbol1"], 14, (-30, -204, 24, -150), lambda x, y: -5.3, (.7, 1.1), lambda x, y: abs(x) > 9 and math.hypot(x + 4, y + 176) < 33); m.pon("losas", (-2, -166, -5.0), 0, .92)
    for y in (-150, -84, -66): [m.pon("farol", (s * 8.6 - 2 * (y < -100), y, -5 if y < -100 else .8)) for s in (-1, 1)]
    m.pon("torre_o", (176, -26, 22), 0, 1.0); m.pon("torre_m", (-190, 62, 34), 0, 1.1); m.pon("torre_p", (-176, 50, 34)); [m.pon(f"arbol{k % 3}", (-190 + math.cos(k) * 24, 60 + math.sin(k) * 24, 35), k * 50) for k in range(6)]
    m.bancos(34, (-320, -260, 320, 300), -78, 80)
    m.jugador((-2, -132, 0)); return [("jugador", (5, -158, 9), (-2, -96, 13), 56), ("lateral", (150, -210, 48), (0, 0, 20), 50), ("aerea", (-170, -190, 170), (0, 0, 4), 50), ("detalle", (9, -46, 9), (-8, 10, 13), 54)]


def _camino(p, w, L): p.caja((0, 0, .12), (w, L, .3), "suelo", .06); [p.caja((s * (w / 2 + .35), 0, .25), (.9, L, .6), "zocalo", .1) for s in (-1, 1)]


def pueblo(m, r, o):
    """Pueblo amurallado: plaza con fuente, calles curvas, huerta de detalles y castillo al fondo."""
    _comunes(m, r); al = lambda x, y: (lambda d: 0 if d < 118 else (d - 118) ** 1.35 * .13 * (1 + .6 * noise.noise(Vector((x / 70, y / 70, 2)))) + 5 * noise.noise(Vector((x / 26, y / 26, 7))) * min(1, (d - 118) / 40))(math.hypot(x, y))
    m.pieza("suelo", lambda p: K.terreno(p, 420, al, 110)); m.pon("suelo", (0, 0, 0)); m.pieza("plaza", lambda p: (p.revol([(40, -.2), (40, .35), (0, .42)], "suelo", 56, cierra=False), p.revol([(41.2, -.2), (41.2, .6), (39.8, .6), (39.8, .2)], "zocalo", 56, cierra=False))); m.pon("plaza", (0, 0, 0)); m.pieza("fuente", lambda p: K.fuente(p)); m.pon("fuente", (0, 0, .35))
    for k, (w, f, h, n) in enumerate(((19, 17, 11, 2), (15, 16, 10.5, 3), (23, 18, 11, 2), (17, 15, 10, 2))): m.pieza(f"casa{k}", lambda p: K.casa(p, w, f, h, r, n))
    m.pieza("calle", lambda p: _camino(p, 13, 74)); calles = [0, 90, 180, 270]
    for a in calles: g = math.radians(a); m.pon("calle", (math.sin(g) * 77, -math.cos(g) * 77, .02), a)
    def fila(R, n, des):
        for k in range(n):
            a = (k + des) / n * T; x, y = math.cos(a) * R, math.sin(a) * R
            if min(abs(x), abs(y)) < 17: continue
            m.pon(f"casa{r.randrange(4)}", (x, y, 0), math.degrees(a) - 90 + r.uniform(-5, 5), r.uniform(.94, 1.08))
    fila(58, 12, .5); fila(90, 18, .5); m.pieza("muralla", lambda p: K.muralla(p, 38, 20)); m.pieza("portal", lambda p: K.portico(p, 24, 28, 8)); R = 121
    for k in range(20):
        a = (k + .5) / 20 * T; x, y = math.cos(a) * R, math.sin(a) * R; m.pon("muralla", (x, y, -.5), math.degrees(a) + 90)
        if k % 2: m.pon("torre_p", (math.cos(k / 20 * T) * R, math.sin(k / 20 * T) * R, -1), 0, 1.15)
    for a in (0, 180): g = math.radians(a); m.pon("portal", (math.sin(g) * 119, -math.cos(g) * 119, 0), a)
    m.pieza("cuerpo", lambda p: (K.arqueria(p, 5, 9, 17, 26, 2), K.tapa(p, 45, 26, 34))); hz = al(0, 190); m.pieza("cerro", lambda p: K.acantilado(p, 130, 44, 70, r, 2, 4)); m.pon("cerro", (0, 168, -2)); m.pon("cuerpo", (0, 196, 42), 0, 1.2); [m.pon(n, (x, y, 40), 0, e) for x, y, n, e in ((-34, 188, "torre_g", 1.1), (34, 188, "torre_g", 1.1), (-18, 208, "torre_o", 1.45), (20, 212, "torre_m", 1.6))]
    for k in range(12): a = (k + .5) / 12 * T; m.pon("farol", (math.cos(a) * 36.5, math.sin(a) * 36.5, .3)); 
    for k in range(8): a = k / 8 * T + .2; m.pon("maceta", (math.cos(a) * 26, math.sin(a) * 26, .3), 0, .9); m.pon(f"arbol{k % 3}", (math.cos(a) * 26, math.sin(a) * 26, 2.7), k * 77, .62)
    for a in calles:
        for d in (46, 64, 82, 100):
            g = math.radians(a)
            for s in (-1, 1): x, y = math.sin(g) * d + math.cos(g) * s * 8.2, -math.cos(g) * d + math.sin(g) * s * 8.2; m.pon(["farol", "bandera", "cajas", "farol"][(d // 18 + (s > 0)) % 4], (x, y, .1), a + 90 * s)
    _esparce(m, r, ["cajas"], 14, (-104, -104, 104, 104), lambda x, y: 0, (.8, 1.1), lambda x, y: 44 < math.hypot(x, y) < 48 or 71 < math.hypot(x, y) < 76); _esparce(m, r, ["mata"], 420, (-112, -112, 112, 112), lambda x, y: 0, (.8, 1.7), lambda x, y: 43 < math.hypot(x, y) < 114 and min(abs(x), abs(y)) > 8)
    _esparce(m, r, ["arbol0", "arbol1", "arbol2"], 170, (-300, -300, 300, 300), lambda x, y: al(x, y) - .4, (1.0, 1.9), lambda x, y: 134 < math.hypot(x, y) < 300 and not (abs(x) < 60 and y > 0) and abs(x) > 12); _esparce(m, r, ["roca0", "roca1", "roca2"], 40, (-300, -300, 300, 300), lambda x, y: al(x, y) - 1, (.3, 1.1), lambda x, y: math.hypot(x, y) > 136 and abs(x) > 14)
    m.bancos(20, (-280, -240, 280, 260), 12, 46, lambda x, y: math.hypot(x, y) > 140)
    m.jugador((0, -52, .3)); return [("jugador", (5.5, -78, 9.5), (-1, -10, 12), 56), ("lateral", (-62, -40, 26), (8, 14, 6), 58), ("aerea", (-130, -190, 120), (0, 10, 4), 50), ("detalle", (12, -38, 6.2), (-20, -52, 8), 52)]


def templo(m, r, o):
    """Eje ceremonial: escalinata, columnata y gran cúpula contra la montaña."""
    _comunes(m, r); m.pieza("suelo", lambda p: K.terreno(p, 330, lambda x, y: 3 * noise.noise(Vector((x / 40, y / 40, 3))) * min(1, max(0, abs(x) - 30) / 30) + max(0, abs(x) - 110) ** 1.3 * .10, 80)); m.pon("suelo", (0, 0, -.4))
    m.pieza("via", lambda p: _camino(p, 30, 150)); m.pon("via", (0, -112, -.1)); alt = 0; y = -38; m.pieza("esc", lambda p: K.escalera(p, 34, 18, .95, 1.7)); m.pieza("arq9", lambda p: (K.arqueria(p, 7, 8, 16.2, 24, 1), K.tapa(p, 56, 24, 16.2))); m.pieza("col", lambda p: K.columna(p, 24)); m.pieza("dintel", lambda p: (p.caja((0, 0, 1), (13, 4.4, 2), "zocalo", .12), p.caja((0, 0, 2.6), (13, 5.4, 1.2), "muro", .1)))
    for k in range(3):
        w = 170 - 38 * k; m.pieza(f"terraza{k}", lambda p: (p.caja((0, 0, 8.5), (w, 74, 17.1), "muro", .2), p.caja((0, 0, 17.0), (w + 2, 76, .7), "suelo", .1), p.caja((0, 0, .8), (w + 2.4, 76.4, 1.6), "zocalo", .2), p.solido((0, 0, 8.5), (w, 74, 17)))); yc = y + 31 + 37 + 38 * 0; m.pon("esc", (0, y, alt)); m.pon(f"terraza{k}", (0, yc, alt))
        for s in (-1, 1):
            n = int((w / 2 - 20) / 12)
            for j in range(n): m.pon("balaustre", (s * (20 + 6 + j * 12), y + 32, alt + 17.3))
            for j in range(3): m.pon("maceta", (s * (25 + j * 17), y + 38, alt + 17.3), 0, 1.1); m.pon(f"arbol{j}", (s * (25 + j * 17), y + 38, alt + 20.2), r.uniform(0, 360), .8)
            m.pon("torre_p", (s * (w / 2 - 6), y + 40, alt + 17), 0, 1.2); m.pon("bandera", (s * 21, y + 34, alt + 17.3), 90 - 90 * s)
        y += 42; alt += 17.1
    y0, z0 = y + 26, alt; m.pieza("nave", lambda p: (K.arqueria(p, 7, 10, 26, 44, 1), K.tapa(p, 70, 44, 26))); m.pon("nave", (0, y0 + 26, z0))
    for j in range(8): x = -38.5 + j * 11; m.pon("col", (x, y0 - 4, z0)); m.pon("col", (x, y0 - 14, z0)) if j not in (3, 4) else None
    for j in range(7): m.pon("dintel", (-33 + j * 11, y0 - 4, z0 + 24))
    m.pieza("cupula", lambda p: K.torre(p, 15, 24, tejado="remate", rng=r)); m.pon("cupula", (0, y0 + 26, z0 + 26)); [m.pon("torre_o", (s * 40, y0 + 12, z0), 0, 1.05) or m.pon("torre_g", (s * 52, y0 + 40, z0 - 16), 0, 1.35) for s in (-1, 1)]
    m.pieza("monte", lambda p: K.acantilado(p, 420, 230, 90, r, 4, 5.6)); m.pon("monte", (0, y0 + 96, -8)); m.pieza("flanco", lambda p: K.acantilado(p, 300, 150, 80, r, 3, 5.6)); m.pon("flanco", (188, 20, -8), -72); m.pon("flanco", (-188, 20, -8), 72); m.salto("salto1", "monte", 96, 18, 4); m.salto("salto2", "monte", -96, 18, 4)
    for k in range(7):
        for s in (-1, 1): m.pon("col", (s * 21, -174 + k * 21, 0), 0, .62); m.pon("farol", (s * 21, -163.5 + k * 21, 0))
    _esparce(m, r, ["arbol0", "arbol1", "arbol2"], 90, (-130, -190, 130, 10), lambda x, y: -.6, (.9, 1.7), lambda x, y: abs(x) > 30); _esparce(m, r, ["mata"], 320, (-90, -190, 90, -36), lambda x, y: -.3, (.8, 1.7), lambda x, y: abs(x) > 18); _esparce(m, r, ["roca0", "roca1", "roca2"], 22, (-130, -190, 130, 0), lambda x, y: -1, (.2, .7), lambda x, y: abs(x) > 34)
    m.bancos(26, (-150, -170, 150, 40), 5, 34, lambda x, y: abs(x) > 36); m.bancos(10, (-130, 60, 130, 150), 60, 44, lambda x, y: abs(x) > 40)
    m.jugador((0, -118, .1)); return [("jugador", (4.5, -146, 9.5), (0, -40, 27), 60), ("lateral", (-104, -132, 44), (10, 60, 40), 54), ("aerea", (120, -190, 130), (0, 60, 34), 50), ("detalle", (-10, 56, 63), (16, 100, 72), 58)]


def arena(m, r, o):
    """Coliseo recorrible: arena central, gradas, doble arquería y estandartes."""
    _comunes(m, r); m.pieza("suelo", lambda p: K.terreno(p, 420, lambda x, y: (lambda d: 0 if d < 130 else (d - 130) ** 1.3 * .09 * (1 + .7 * noise.noise(Vector((x / 60, y / 60, 1)))))(math.hypot(x, y)), 90, hueco=lambda x, y: math.hypot(x, y) < 44)); m.pon("suelo", (0, 0, -.3)); m.pieza("pista", lambda p: (p.revol([(56, 0), (0, .15)], "arena", 64, cierra=False), p.revol([(18, .16), (18, .32), (15.5, .32), (15.5, .16)], "zocalo", 56, cierra=False), p.solido((0, 0, -2), (112, 112, 4)))); m.pon("pista", (0, 0, 0)); N = 20; hueco = {4, 5, 14, 15}
    ang = T / N; m.pieza("grada", lambda p: _grada(p, 50, 88, 9, ang)); m.pieza("fachada", lambda p: (K.arqueria(p, 3, 9.35, 17, 6, 2), K.tapa(p, 28, 6, 34))); m.pieza("portal", lambda p: K.portico(p, 30, 38, 8)); R = 91
    for k in range(N):
        a = -T / 4 + (k + .5) * ang; g = math.degrees(a) + 90; x, y = math.cos(a), math.sin(a)
        if k in (0, N - 1, N // 2 - 1, N // 2): pass
        else: m.pon("grada", (0, 0, 0), math.degrees(a))
        m.pon("fachada", (x * R, y * R, 0), g)
        if k % 2 == 0 and abs(math.cos(a - ang / 2)) > .25: b = a - ang / 2; m.pon("bandera", (math.cos(b) * 51, math.sin(b) * 51, 5.4), math.degrees(b) + 90); m.pon("torre_p", (math.cos(b) * 95, math.sin(b) * 95, 0), 0, 1.3)
    for s in (-1, 1):
        m.pon("portal", (0, s * 97, 0), 0 if s < 0 else 180); m.pieza("rampa", lambda p: _camino(p, 24, 46)); m.pon("rampa", (0, s * 72, .05)); [m.pon("farol", (q * 13, s * d, .1)) for q in (-1, 1) for d in (56, 70, 84)]; [m.pon("torre_o", (q * 24, s * 100, -2), 0, .82) for q in (-1, 1)]
        for q in (-1, 1): m.pieza("murete", lambda p: K.muralla(p, 40, 9, 2.4)); m.pon("murete", (q * 15.4, s * 70, 0), 90)
    for k in range(6): a = k / 6 * T + .3; m.pon("col" if False else "maceta", (math.cos(a) * 44, math.sin(a) * 44, .1), 0, 1.0); m.pon(f"arbol{k % 3}", (math.cos(a) * 44, math.sin(a) * 44, 2.7), k * 60, .6)
    m.pieza("col", lambda p: K.columna(p, 17)); [m.pon("col", (math.cos(k / 8 * T + .39) * 30, math.sin(k / 8 * T + .39) * 30, .1), 0, 1 if k % 3 else .5) for k in range(8)]
    _esparce(m, r, ["arbol0", "arbol1", "arbol2"], 120, (-290, -290, 290, 290), lambda x, y: (lambda d: 0 if d < 130 else (d - 130) ** 1.3 * .07)(math.hypot(x, y)) - .5, (1, 1.8), lambda x, y: 122 < math.hypot(x, y) < 290 and abs(x) > 18); m.pieza("monte", lambda p: K.acantilado(p, 380, 170, 90, r, 3, 5.8)); m.pon("monte", (0, 330, -8)); m.pon("monte", (-300, 160, -8), 62); m.pon("monte", (300, 160, -8), -62)
    m.jugador((0, -40, .2)); return [("jugador", (4.5, -64, 9.5), (0, 10, 15), 60), ("lateral", (-74, -20, 30), (30, 10, 6), 62), ("aerea", (-110, -190, 125), (0, 0, 6), 50), ("detalle", (-26, -34, 6), (-48, 6, 14), 54)]


def _grada(p, r0, r1, n, ang):
    q = 5; sc = lambda r, a, z: p.bm.verts.new((math.cos(a) * r, math.sin(a) * r, z)); i, j = p.m("suelo"), p.m("muro"); z = 5; dr = (r1 - r0) / n; ant = None
    p.solido(((r0 + r1) / 2, 0, 8), (r1 - r0, r0 * ang, 16))
    for k in range(n):
        a = [-ang / 2 + ang * t / q for t in range(q + 1)]; A = [sc(r0 + dr * k, x, 0 if not k else z - 2.6) for x in a]; B = [sc(r0 + dr * k, x, z) for x in a]; C = [sc(r0 + dr * (k + 1), x, z) for x in a]
        for t in range(q): p._cara([A[t + 1], A[t], B[t], B[t + 1]], j); p._cara([B[t], C[t], C[t + 1], B[t + 1]], i)
        z += 2.6
    for s in (-1, 1): p.caja(((r0 + r1) / 2, 0, 2.5 + 2.6 * n / 2 + .2), (math.hypot(r1 - r0, 2.6 * n), .9, 1.0), "zocalo", .1, M=__import__("mathutils").Matrix.Rotation(s * ang / 2, 4, "Z") @ __import__("mathutils").Matrix.Translation(((r0 + r1) / 2, 0, 5 + 2.6 * (n - 1) / 2 + .4)) @ __import__("mathutils").Matrix.Rotation(-math.atan2(2.6 * (n - 1), r1 - r0), 4, "Y") @ __import__("mathutils").Matrix.Translation((-(r0 + r1) / 2, 0, -(2.5 + 2.6 * n / 2 + .2))))


COMPOSICIONES = dict(canon=canon, isla=isla, pueblo=pueblo, templo=templo, arena=arena)
