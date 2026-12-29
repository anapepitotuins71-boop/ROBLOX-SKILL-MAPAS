"""Kit de piezas de mapa. 1 unidad = 1 stud, Z arriba. Un personaje mide 5 studs.
Cada pieza lleva UV a escala real (la piedra mide lo mismo en una torre que en un muro), oclusión por vértice y cajas de choque."""
import math, random
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

rad = math.radians
# studs que ocupa una repetición de textura
LOSETA = dict(sillar=11, losa=13, marmol=18, roca=34, teja=9, oro=7, madera=7, tierra=16, hierba=11, arena=22, nieve=24, corteza=5, ladrillo=9, enlucido=20, hierro=9, lava=26, cristal=12, musgo=10, hormigon=18, asfalto=12, baldosa=10, adoquin=9, hielo=22, mosaico=10, bambu=6, hojas=1, hueco=8, agua=40, lampara=2, tela=5, matojo=1, cascada=30, bruma=1)


class Pieza:
    def __init__(s, nombre, tema):
        s.n, s.tema, s.bm, s.mats, s.choque = nombre, tema, bmesh.new(), [], []; s.uv = s.bm.loops.layers.uv.new("UVMap"); s.hechas = s.bm.faces.layers.int.new("uv_propia"); s.col = s.bm.verts.layers.float_color.new("sombra"); s.fol = None

    def m(s, papel):
        t = s.tema["papeles"].get(papel, "enlucido" if papel == "talla" else papel)
        if t not in s.mats: s.mats.append(t)
        return s.mats.index(t)

    def _cara(s, vs, i, uv=None):
        try: f = s.bm.faces.new(vs)
        except ValueError: return None
        f.material_index = i
        if uv:
            f[s.hechas] = 1
            for l, q in zip(f.loops, uv): l[s.uv].uv = q
        return f

    def caja(s, c, t, papel, bisel=.06, giro=0, M=None):
        T = (M or Matrix()) @ Matrix.Translation(c) @ Matrix.Rotation(rad(giro), 4, "Z"); antes = len(s.bm.faces); r = bmesh.ops.create_cube(s.bm, size=1, matrix=T @ Matrix.Diagonal((*t, 1))); i = s.m(papel); es = {e for v in r["verts"] for e in v.link_edges}
        for f in {f for v in r["verts"] for f in v.link_faces}: f.material_index = i
        if bisel and min(t) > bisel * 3: bmesh.ops.bevel(s.bm, geom=list(es), offset=bisel, segments=1, affect="EDGES", material=i)

    def revol(s, perfil, papel, seg=24, c=(0, 0, 0), costillas=0, cierra=True):
        i = s.m(papel); L = LOSETA[s.mats[i]]; an = []; R = max(p[0] for p in perfil); vu = max(1, round(math.tau * R / L)); arc = 0; v = []
        for k, (r, z) in enumerate(perfil):
            if k: arc += math.hypot(r - perfil[k - 1][0], z - perfil[k - 1][1])
            fila = []
            for a in range(seg):
                g = a / seg * math.tau; q = r * (1 + (.045 * abs(math.sin(g * costillas / 2)) if costillas else 0)); fila.append(s.bm.verts.new((c[0] + math.cos(g) * q, c[1] + math.sin(g) * q, c[2] + z)) if r > 1e-4 or a == 0 else fila[0])
            v.append(fila); an.append(arc / L)
        for k in range(len(v) - 1):
            for a in range(seg):
                b = (a + 1) % seg; q = [v[k][a], v[k][b], v[k + 1][b], v[k + 1][a]]; u = [(a / seg * vu, an[k]), ((a + 1) / seg * vu, an[k]), ((a + 1) / seg * vu, an[k + 1]), (a / seg * vu, an[k + 1])]; vs, us = [], []
                for x, y in zip(q, u):
                    if x not in vs: vs.append(x); us.append(y)
                if len(vs) > 2: s._cara(vs, i, us)
        if cierra and perfil[-1][0] > 1e-3: s._cara(v[-1], i)

    def tubo(s, pts, rs, papel, seg=8):
        i = s.m(papel); L = LOSETA[s.mats[i]]; F = []; arc = 0
        for k, p in enumerate(pts):
            p = Vector(p); d = (Vector(pts[min(k + 1, len(pts) - 1)]) - Vector(pts[max(k - 1, 0)])).normalized(); q = d.to_track_quat("Z", "X").to_matrix()
            if k: arc += (p - Vector(pts[k - 1])).length
            F.append(([s.bm.verts.new(p + q @ Vector((math.cos(a / seg * math.tau) * rs[k], math.sin(a / seg * math.tau) * rs[k], 0))) for a in range(seg)], arc / L))
        for (A, u), (B, w) in zip(F, F[1:]):
            for a in range(seg): b = (a + 1) % seg; s._cara([A[a], A[b], B[b], B[a]], i, [(a / seg, u), ((a + 1) / seg, u), ((a + 1) / seg, w), (a / seg, w)])
        s._cara(F[-1][0], i)

    def prisma(s, poli, y0, y1, papel, M=None):
        """Polígono convexo en XZ extruido en Y."""
        i = s.m(papel); T = M or Matrix(); a = [s.bm.verts.new(T @ Vector((x, y0, z))) for x, z in poli]; b = [s.bm.verts.new(T @ Vector((x, y1, z))) for x, z in poli]; s._cara(a, i); s._cara(b[::-1], i)
        for k in range(len(poli)): j = (k + 1) % len(poli); s._cara([a[j], a[k], b[k], b[j]], i)
        bmesh.ops.recalc_face_normals(s.bm, faces=list({f for v in a + b for f in v.link_faces}))

    def arco(s, x0, x1, z0, z1, y0, y1, ancho, imposta, papel, M=None, apuntado=1.0, marco=None):
        """Paño de muro con un hueco en arco."""
        antes = set(s.bm.faces); i = s.m(papel); T = M or Matrix(); cx = (x0 + x1) / 2; r = ancho / 2; n = 12; curva = [(cx - r, z0)] + [(cx - r * math.cos(k / n * math.pi), z0 + imposta + r * apuntado * math.sin(k / n * math.pi)) for k in range(n + 1)] + [(cx + r, z0)]
        N = len(curva); fuera = [(x0, z0)] + [(x0, z0 + (z1 - z0) * min(1, k / 3)) if k <= 3 else ((x0 + (x1 - x0) * (k - 3) / (n - 6), z1) if k < n - 3 else (x1, z1 - (z1 - z0) * (k - (n - 3)) / 3)) for k in range(n + 1)] + [(x1, z0)]
        cr = lambda P, y: [s.bm.verts.new(T @ Vector((x, y, z))) for x, z in P]; A, B, C, D = cr(curva, y0), cr(fuera, y0), cr(curva, y1), cr(fuera, y1)
        for k in range(N - 1):
            s._cara([A[k], A[k + 1], B[k + 1], B[k]][::-1], i); s._cara([C[k], C[k + 1], D[k + 1], D[k]], i); s._cara([A[k], C[k], C[k + 1], A[k + 1]][::-1], i); s._cara([B[k], D[k], D[k + 1], B[k + 1]], i)
        if marco:  # moldura que resalta el hueco
            j = s.m(marco); g = ancho * .07; e = [(cx + (x - cx) * (1 + 2 * g / ancho) if True else x, z + (g if z > z0 + imposta * .5 else 0)) for x, z in curva]
            for y, sg in ((y0 - .22, 1), (y1 + .22, -1)):
                P, Q, P2 = cr(curva, y), cr(e, y), cr(e, y + sg * .3)
                for k in range(N - 1): s._cara([P[k], P[k + 1], Q[k + 1], Q[k]][::-sg], j); s._cara([Q[k], Q[k + 1], P2[k + 1], P2[k]][::-sg], j)
        nuevas = [f for f in s.bm.faces if f not in antes]; bmesh.ops.recalc_face_normals(s.bm, faces=nuevas)

    def copas(s, pads, n, tam, rng):
        """Follaje de tarjetas con normales hacia fuera: se ilumina como un volumen esponjoso."""
        i = s.m("hojas"); s.fol = s.fol or {}
        for c, r in pads:
            c = Vector(c)
            for _ in range(n):
                d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized(); p = c + Vector((d.x * r[0], d.y * r[1], d.z * r[2])) * rng.uniform(.62, 1.0); t = tam * rng.uniform(.75, 1.25); q = (d + Vector((rng.gauss(0, .55), rng.gauss(0, .55), rng.gauss(0, .55) + .25))).to_track_quat("Z", "Y").to_matrix() @ Matrix.Rotation(rng.uniform(0, 6.28), 3, "Z")
                vs = [s.bm.verts.new(p + q @ Vector((x * t, y * t, 0))) for x, y in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))]; nn = (Vector((d.x / r[0], d.y / r[1], d.z / r[2])).normalized() * .8 + Vector((0, 0, .35))).normalized()
                for v in vs: s.fol[v] = (nn, .52 + .48 * min(1, max(0, .55 + .5 * d.z + rng.uniform(-.12, .12))))
                s._cara(vs, i, [(0, 0), (1, 0), (1, 1), (0, 1)])

    def solido(s, c, t, giro=0): s.choque.append((*c, *t, giro))

    def acaba(s, mats, ao=18, alcance=9.0, luz=.58, liso=38, suelo=True):
        bm = s.bm; bm.verts.ensure_lookup_table(); bm.normal_update()
        for f in bm.faces:
            if f[s.hechas]: continue
            L = LOSETA[s.mats[f.material_index]]; n = f.normal; ax = max(range(3), key=lambda k: abs(n[k]))
            for l in f.loops: c = l.vert.co; l[s.uv].uv = ((c.x / L, c.y / L) if ax == 2 else (c.y / L, c.z / L) if ax == 0 else (c.x / L, c.z / L))
        col = s.col; arb = BVHTree.FromBMesh(bm) if ao else None; g = random.Random(3); dirs = []
        while len(dirs) < max(1, ao):
            d = Vector((g.uniform(-1, 1), g.uniform(-1, 1), g.uniform(-1, 1)))
            if .05 < d.length < 1: dirs.append(d.normalized())
        base = min((v.co.z for v in bm.verts), default=0); fol = s.fol or {}
        for v in bm.verts:
            if v in fol: k = fol[v][1]
            elif not ao: k = 1
            else:
                n = v.normal; o = v.co + n * .08; w = tot = 0
                for d in dirs:
                    d = d if d.dot(n) > 0 else -d; c = d.dot(n); h = arb.ray_cast(o, d, alcance); tot += c
                    if h[0] is not None: w += c * (1 - h[3] / alcance) ** .6
                    elif suelo and d.z < -.05 and (o.z - base) / -d.z < alcance: w += c * .55
                k = 1 - (1 - luz) * min(1, w / max(.01, tot) * 1.7)
                if suelo: k *= .84 + .16 * min(1, (v.co.z - base) / 2.6)  # salpicado de suciedad al pie
            v[col] = (k, k, k * (.985 if k < .9 else 1), 1)
        bm.verts.index_update(); normales = {v.index: fol[v][0] for v in fol} if fol else None
        me = bpy.data.meshes.new(s.n); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.set_sharp_from_angle(angle=rad(liso))
        if normales: base_n = [c.vector.copy() for c in me.corner_normals]; me.normals_split_custom_set([normales.get(l.vertex_index, base_n[l.index]) for l in me.loops])
        for t in s.mats: me.materials.append(mats(t))
        me["choque"] = [x for c in s.choque for x in c]; me["texturas"] = ",".join(s.mats); return me


# ---------- remates ----------
def cubierta(p, tipo, r, z, papel, seg=28):
    if tipo == "cebolla":
        pf = [(1.02, 0), (1.10, .10), (1.17, .30), (1.16, .52), (1.05, .78), (.86, 1.04), (.62, 1.30), (.40, 1.56), (.24, 1.82), (.13, 2.10), (.06, 2.42), (0, 2.75)]; p.revol([(a * r, z + b * r) for a, b in pf], papel, seg, costillas=14 if r > 2 else 8, cierra=False); al = z + 2.75 * r
    elif tipo == "escalonada":
        for k in range(5): q = r * (1.15 - .19 * k); p.caja((0, 0, z + r * (.18 + .36 * k)), (q * 2, q * 2, r * .36), papel, .08)
        al = z + r * 1.8
    else:
        pf = [(1.28, -.10), (1.30, 0), (1.10, .22), (.80, .85), (.48, 1.62), (.20, 2.45), (0, 3.0)]; p.revol([(a * r, z + b * r) for a, b in pf], papel, seg, cierra=False); al = z + 3.0 * r
    f = max(.12, r * .055); p.revol([(f, 0), (f * 2.6, f * 2), (f * 2.9, f * 3.4), (f * 1.2, f * 5), (f * 1.9, f * 7), (f * .8, f * 8.4), (.0, f * 17)], "remate", 10, (0, 0, al - f * 2), cierra=False)


def barandal(p, r, z, n, h=2.2, papel="zocalo"):
    """Balaustrada circular de torre."""
    p.revol([(r - .45, z), (r + .1, z), (r + .1, z + .35), (r - .45, z + .35), (r - .45, z)], papel, 32, cierra=False); p.revol([(r - .5, z + h - .4), (r + .16, z + h - .4), (r + .2, z + h), (r - .55, z + h), (r - .5, z + h - .4)], papel, 32, cierra=False)
    for k in range(n): a = k / n * math.tau; p.revol([(.13, .35), (.24, .75), (.11, 1.2), (.17, h - .4)], papel, 6, (math.cos(a) * (r - .18), math.sin(a) * (r - .18), z), cierra=False)


def torre(p, r, h, tejado="tejado", cub=None, rng=random, detalle=1.0):
    cub = cub or p.tema["cubierta"]; seg = 28 if r > 3.5 else 20; p.solido((0, 0, h / 2), (r * 1.7, r * 1.7, h))
    p.revol([(r * 1.30, 0), (r * 1.30, r * .5), (r * 1.20, r * .62), (r * 1.20, r * .95), (r * 1.06, r * 1.2)], "zocalo", seg, cierra=False)
    pisos = max(2, round(h / (r * 4.2))); pf = [(r * 1.04, r * 1.1)]
    for k in range(1, pisos):  # impostas entre pisos
        z = r * 1.1 + (h - r * 1.1) * k / pisos; q = r * (1.04 - .06 * k / pisos); pf += [(q, z - .75), (q + .32, z - .5), (q + .45, z - .15), (q + .45, z + .15), (q + .1, z + .45), (q - .01, z + .6)]
    pf.append((r * .97, h)); p.revol(pf, "muro", seg, cierra=False)
    for k in range(pisos):  # ventanas en arco con marco, hueco oscuro y alféizar
        z = r * 1.1 + (h - r * 1.1) * (k + .32) / pisos; al = min(5.2, (h - r) / pisos * .46); an = min(1.5, r * .36); n = 4 if r < 5 else 6
        for j in range(n):
            M = Matrix.Rotation(j / n * math.tau + (k % 2) * math.pi / n, 4, "Z") @ Matrix.Translation((r * .985, 0, z)) @ Matrix.Rotation(rad(90), 4, "Z"); w = an * .8
            pts = [(-an / 2, 0), (an / 2, 0), (an / 2, al - w / 2)] + [(an / 2 * math.cos(a), al - w / 2 + an / 2 * math.sin(a) * 1.25) for a in (rad(36), rad(72), rad(108), rad(144))] + [(-an / 2, al - w / 2)]
            p.prisma([(x * 1.45, zz * 1.09 - al * .03) for x, zz in pts], -.30, .1, "zocalo", M); p.prisma(pts, -.36, 0, "hueco", M); p.caja((0, -.42, -.2), (an * 1.75, .75, .32), "zocalo", .05, M=M)
    # voladizo con ménsulas, balcón y tambor con columnas
    n = max(10, round(r * 3.6)); p.revol([(r * .97, h - 1.4), (r * 1.06, h - .7), (r * 1.32, h), (r * 1.36, h + .5), (r * 1.0, h + .5)], "zocalo", seg, cierra=False)
    for k in range(n): a = k / n * math.tau; p.caja((r * 1.13, 0, h - .75), (r * .30, .42, 1.1), "zocalo", .05, M=Matrix.Rotation(a, 4, "Z"))
    barandal(p, r * 1.32, h + .5, max(12, round(r * 5 * detalle)))
    ht = r * 1.75; p.revol([(r * .66, h + .4), (r * .66, h + ht)], "muro", seg, cierra=False); nc = 8 if r < 5 else 12
    for k in range(nc):
        a = k / nc * math.tau; p.revol([(r * .11, .5), (r * .11, .8), (r * .075, 1.1), (r * .066, ht - 1), (r * .10, ht - .5), (r * .12, ht)], "zocalo", 8, (math.cos(a) * r * .88, math.sin(a) * r * .88, h), cierra=False)
        M = Matrix.Rotation(a + math.pi / nc, 4, "Z") @ Matrix.Translation((r * .665, 0, h + 1.0)) @ Matrix.Rotation(rad(90), 4, "Z"); w = r * .26; p.prisma([(-w / 2, 0), (w / 2, 0), (w / 2, ht * .55), (0, ht * .55 + w * .8), (-w / 2, ht * .55)], -.12, .05, "hueco", M)
    p.revol([(r * .80, h + ht - .1), (r * 1.06, h + ht), (r * 1.10, h + ht + .3), (r * 1.10, h + ht + .6), (r * .96, h + ht + .8)], "zocalo", seg); cubierta(p, cub, r * .92, h + ht + .7, tejado, seg)


def balaustrada(p, L=12, h=3.4, macizo=False):
    p.solido((0, 0, h / 2), (L, 1.3, h)); p.caja((0, 0, .35), (L, 1.5, .7), "talla", .08); p.caja((0, 0, h - .3), (L, 1.6, .55), "talla", .12); p.caja((0, 0, h + .05), (L, 1.2, .2), "zocalo", .05)
    n = round(L / 2.4)
    for k in range(n): x = -L / 2 + (k + .5) * L / n; p.caja((x - L / n / 2, 0, h / 2), (.95, 1.0, h - 1), "talla", .10); p.prisma([(x - .55, h - .58), (x - .72, h - 1.05), (x + .72, h - 1.05), (x + .55, h - .58)][::-1], -.35, .35, "talla")
    p.caja((L / 2 - .02, 0, h / 2), (.95, 1.0, h - 1), "talla", .10); p.caja((-L / 2, 0, h / 2 + .2), (1.5, 1.95, h + .5), "zocalo", .14); p.caja((-L / 2, 0, h + .62), (1.9, 2.3, .4), "zocalo", .1)
    if p.tema.get("pomos", True): p.revol([(.35, 0), (.62, .35), (.66, .7), (.42, 1.1), (0, 1.35)], "remate", 10, (-L / 2, 0, h + .8), cierra=False)


def puente(p, L, ancho=22, flecha=46, vanos=None):
    """Tablero sobre un gran arco con pilares esbeltos, como los viaductos de piedra."""
    p.solido((0, 0, -1), (L, ancho, 2)); n = vanos or max(8, round(L / 17)); p.caja((0, 0, -.25), (L, ancho - 3.4, .5), "suelo", 0)
    for s in (-1, 1): p.caja((0, s * (ancho / 2 - .85), -.1), (L, 1.7, 1.0), "talla", .1); p.caja((0, s * (ancho / 2 - 2.0), .16), (L, .7, .3), "zocalo", .06); p.caja((0, s * (ancho / 2 - .1), -1.4), (L, .9, .7), "zocalo", .12)
    p.caja((0, 0, -1.6), (L, ancho - .8, 2.2), "muro", .1)
    zz = lambda x: -flecha * (2 * x / L) ** 2 * .93 - 5.5; q = 40
    for s in (-1, 1):  # dos nervios de arco
        y = s * (ancho / 2 - 2.6)
        for k in range(q):
            a, b = -L / 2 + L * k / q, -L / 2 + L * (k + 1) / q; ga, gb = 2.6 + 3.4 * abs(2 * a / L) ** 2, 2.6 + 3.4 * abs(2 * b / L) ** 2; p.prisma([(a, zz(a) - ga), (b, zz(b) - gb), (b, zz(b)), (a, zz(a))], y - 1.9, y + 1.9, "talla"); p.prisma([(a, zz(a) - .1), (b, zz(b) - .1), (b, zz(b) + .5), (a, zz(a) + .5)], y - 2.2, y + 2.2, "zocalo")
        for k in range(n):
            a, b = -L / 2 + L * k / n, -L / 2 + L * (k + 1) / n; top = -2.6; g = 1.15; pie = min(zz(a), top - .1)
            if k: p.caja((a, y, (top + pie) / 2), (g * 2, 3.2, top - pie), "talla", .12); p.caja((a, y, top - 1.2), (g * 2.7, 3.7, .6), "zocalo", .1)
            hueco = top - zz((a + b) / 2)
            if hueco > 4:  # arquillos bajo el tablero
                r = (b - a) / 2 - g; m = 10; c = (a + b) / 2; alto = min(r, hueco - 2)
                for j in range(m):
                    u, w = math.pi * j / m, math.pi * (j + 1) / m; p.prisma([(c - r * math.cos(u), top - r * .1 - alto + alto * math.sin(u) * .95), (c - r * math.cos(w), top - r * .1 - alto + alto * math.sin(w) * .95), (c - r * math.cos(w), top + .1), (c - r * math.cos(u), top + .1)], y - 1.4, y + 1.4, "talla")
    for k in range(1, q, 3): x = -L / 2 + L * k / q; p.caja((x, 0, zz(x) - 1.6), (1.6, ancho - 6, 1.6), "talla", .1)


def arqueria(p, n, w, h, f, pisos=1, ciega=False, cornisa=True):
    L = n * w; p.solido((0, 0, h * pisos / 2), (L, f, h * pisos))
    for k in range(pisos):
        z = k * h
        for i in range(n): x = -L / 2 + i * w; p.arco(x, x + w, z, z + h - 1.1, -f / 2, -f / 2 + 1.6, w * .60, h * .42, "muro", marco="zocalo", apuntado=1.15); p.revol([(.62, 0), (.62, .5), (.40, .9), (.36, h * .40), (.60, h * .46), (.66, h * .50)], "zocalo", 8, (x, -f / 2 - .25, z), cierra=False)
        p.caja((0, .8, z + h / 2 - .5), (L - 1.7, f - 3.4, h - 1), "hueco" if not ciega else "muro", 0); p.caja((0, f / 2 - .7, z + h / 2 - .5), (L, 1.4, h - 1), "muro", .08); p.caja((0, 0, z + h - .75), (L + .8, f + 1.0, .75), "zocalo", .12); p.caja((0, 0, z + h - .2), (L + 1.5, f + 1.7, .45), "muro", .1)
        for s in (-1, 1): p.caja((s * (L / 2 - .4), .3, z + h / 2 - .5), (.8, f - .5, h - 1), "muro", .08)
        if cornisa:
            for i in range(round(L / 1.6)): p.caja((-L / 2 + (i + .5) * 1.6, -f / 2 - .55, z + h - 1.25), (.55, .6, .5), "zocalo", 0)


def tapa(p, L, f, z=0, papel="suelo"): p.caja((0, 0, z + .3), (L + 1.5, f + 1.7, .6), papel, .08)


def acantilado(p, L, h, prof, rng, terrazas=3, res=3.2):
    """Pared de roca: estratos, repisas y grietas verticales por desplazamiento; la base se ensancha."""
    i = p.m("roca"); j = p.m("terreno"); nu, nv = max(6, round(L / res)), max(6, round(h / res)); des = Vector((rng.uniform(0, 99), rng.uniform(0, 99), 0)); G = []; T = LOSETA["roca"]; am = .6 + h / 190
    for v in range(nv + 1):
        z = v / nv; f = []
        for u in range(nu + 1):
            x = -L / 2 + L * u / nu; q = Vector((x / 34, z * h / 26, 0)) + des; esc = math.floor(z * terrazas + .35 * noise.noise(q * .8)) / terrazas
            y = (1 - z) * h * .16 - esc * h * .13 - noise.fractal(q, .9, 2.1, 6) * 7 * am - noise.noise(Vector((x / 9, z * 1.2, 5)) + des) * 3.4 * am - max(0, noise.noise(Vector((x / 46, z * .7, 11)) + des)) * 26 * am - noise.noise(Vector((x / 60, z * h / 4.2, 9)) + des) * 1.5 + abs(noise.noise(Vector((x / 15, .3 * z, 2)) + des)) * 8 * am
            borde = min(1, min(u, nu - u) / 2); f.append(p.bm.verts.new((x, -y - (1 - borde) * -2, z * h + noise.noise(q * 2) * (h * .06 if v == nv else .8))))
        G.append(f)
    for v in range(nv):
        for u in range(nu): p._cara([G[v][u], G[v][u + 1], G[v + 1][u + 1], G[v + 1][u]], i, [((G[a][b].co.x + G[a][b].co.y * .5) / T, G[a][b].co.z / T) for a, b in ((v, u), (v, u + 1), (v + 1, u + 1), (v + 1, u))])
    ar = G[-1]; at = [p.bm.verts.new((v.co.x, prof, h + rng.uniform(-1, 4))) for v in ar]; me = [p.bm.verts.new((v.co.x, prof * .4, h + 1.5 + noise.noise(v.co / 20) * 3)) for v in ar]
    for u in range(nu): p._cara([ar[u], ar[u + 1], me[u + 1], me[u]], j); p._cara([me[u], me[u + 1], at[u + 1], at[u]], j)
    p.solido((0, prof / 2 + h * .06, h / 2), (L, prof, h))


def roca(p, r, rng):
    i = p.m("roca"); bmv = bmesh.ops.create_icosphere(p.bm, subdivisions=3, radius=1)["verts"]; d = Vector((rng.uniform(0, 99), 3, 7)); e = (rng.uniform(.8, 1.3), rng.uniform(.8, 1.2), rng.uniform(.55, .9))
    for v in bmv: n = v.co.copy(); k = 1 + noise.fractal(n * 1.3 + d, .8, 2, 4) * .42 + noise.cell(n * 2.2 + d) * .12; v.co = Vector((n.x * e[0], n.y * e[1], n.z * e[2])) * r * k
    for v in bmv: v.co.z = max(v.co.z, -r * .3) + r * .22
    for f in {f for v in bmv for f in v.link_faces}: f.material_index = i
    p.solido((0, 0, r * .4), (r * 1.4, r * 1.4, r))


def arbol(p, tipo, h, rng):
    s = lambda a: rng.uniform(-a, a)
    if tipo == "palmera":
        c = [(math.sin(k / 8 * 1.1) * h * .14, 0, h * k / 8) for k in range(9)]; p.tubo(c, [h * .042 * (1.5 - .8 * k / 8) for k in range(9)], "tronco"); t = Vector(c[-1]); i = p.m("hojas"); p.fol = p.fol or {}
        for k in range(13):
            a = k / 13 * math.tau + s(.15); L = h * rng.uniform(.42, .55); d = Vector((math.cos(a), math.sin(a), 0)); la = Vector((-d.y, d.x, 0)); ant = None
            for q in range(7):
                u = q / 6; c = t + d * L * u + Vector((0, 0, L * (.34 * u - .85 * u * u + (.1 if k % 2 else 0) * u))); w = L * .13 * math.sin(math.pi * min(1, u * .9 + .1)) + .02; f = [p.bm.verts.new(c + la * w - Vector((0, 0, w * .5))), p.bm.verts.new(c + Vector((0, 0, .06))), p.bm.verts.new(c - la * w - Vector((0, 0, w * .5)))]
                for v in f: p.fol[v] = ((d * .3 + Vector((0, 0, 1))).normalized(), .65 + .35 * u)
                if ant:
                    for z in (0, 1): p._cara([ant[z], ant[z + 1], f[z + 1], f[z]], i, [(.46 + z * .04, .46), (.5 + z * .04, .46), (.5 + z * .04, .54), (.46 + z * .04, .54)])
                ant = f
    elif tipo == "abeto":
        p.tubo([(0, 0, 0), (0, 0, h * .5), (0, 0, h)], [h * .035, h * .022, .05], "tronco")
        for k in range(8): z = h * (.18 + .80 * k / 8); r = h * .24 * (1 - k / 8.6); p.copas([((math.cos(a) * r * .55, math.sin(a) * r * .55, z - r * .10), (r * .62, r * .62, h * .045)) for a in [q / 5 * math.tau + k for q in range(5)]], 7, h * .115, rng)
    else:
        bon = tipo == "cerezo"; L = h * (.42 if bon else .46); g = rng.uniform(0, 6.28); eje = [(0, 0, 0)]
        for k in range(1, 7): u = k / 6; eje.append((math.cos(g) * math.sin(u * 3.4) * h * (.10 if bon else .03), math.sin(g) * math.sin(u * 3.4) * h * (.10 if bon else .03), L * u))
        r0 = h * .052; p.tubo(eje, [r0 * (1.75 - 1.0 * (k / 6) ** .5) for k in range(7)], "tronco", 10); pads = []; n = 7 if bon else 9
        for k in range(n):
            a = k / n * math.tau + s(.3); u = rng.uniform(.62, 1); b = Vector(eje[round(u * 6)]); R = h * rng.uniform(.26, .42) * (1 if k % 3 else .55); z = h * (rng.uniform(.52, .80) if bon else rng.uniform(.55, .95)); f = Vector((math.cos(a) * R, math.sin(a) * R, z)) + Vector((eje[-1][0], eje[-1][1], 0)); m = b.lerp(f, .5) + Vector((s(.05) * h, s(.05) * h, -h * .035)); p.tubo([b, b.lerp(m, .5) + Vector((0, 0, h * .012)), m, m.lerp(f, .6), f], [r0 * .62, r0 * .5, r0 * .36, r0 * .24, r0 * .1], "tronco", 6)
            if tipo != "seco" or k % 3 == 0: q = h * rng.uniform(.15, .21) * (1 if tipo != "seco" else .5); pads.append((f + Vector((0, 0, h * .02)), (q * 1.25, q * 1.25, q * (.48 if bon else .85))))
        if tipo != "seco": pads.append((Vector(eje[-1]) + Vector((0, 0, h * (.40 if bon else .36))), (h * .24, h * .24, h * (.10 if bon else .2))))
        p.copas(pads, 46, h * .115, rng)
    p.solido((0, 0, h * .2), (h * .1, h * .1, h * .4))


def maceta(p, r, rng):
    p.revol([(r * .55, 0), (r * .60, r * .12), (r * .46, r * .24), (r * .52, r * .34), (r * .86, r * .62), (r * 1.0, r * .98), (r * 1.02, r * 1.16), (r * 1.14, r * 1.20), (r * 1.14, r * 1.36), (r * .98, r * 1.36), (r * .94, r * 1.12)], "talla", 28); p.revol([(r * .95, r * 1.14), (0, r * 1.20)], "tierra", 20, cierra=False); p.solido((0, 0, r * .68), (r * 1.9, r * 1.9, r * 1.36))


def casa(p, w, f, h, rng, pisos=2):
    p.solido((0, 0, h * pisos / 2), (w, f, h * pisos)); p.caja((0, 0, .6), (w + .8, f + .8, 1.2), "roca", .15); H = h * pisos; viga = "madera"
    for k in range(pisos):
        z = k * h; v = .0 if not k else .55; p.caja((0, 0, z + h / 2 + (.5 if not k else 0)), (w + v * 2, f + v * 2, h - (1 if not k else 0)), "talla" if k else "muro", .06); W, F = w + v * 2, f + v * 2
        for sx in (-1, 1):
            for sy in (-1, 1): p.caja((sx * W / 2, sy * F / 2, z + h / 2), (.75, .75, h), viga, .07)
        for sy in (-1, 1):
            for zz in (z + .3, z + h - .3): p.caja((0, sy * F / 2, zz), (W + .6, .62, .6), viga, .06)
            n = max(2, round(w / 7))
            for i in range(n):
                x = -W / 2 + (i + .5) * W / n
                if not k and sy < 0 and i == n // 2: p.arco(x - 2.2, x + 2.2, .9, 8.4, sy * F / 2 - .35, sy * F / 2 + .1, 3.2, 4.4, "zocalo"); p.caja((x, sy * F / 2 - .08, 4.0), (3.2, .3, 6.2), viga, .05); p.revol([(.0, -.12), (.2, 0), (0, .12)], "hierro", 8, (x + 1.1, sy * F / 2 - .35, 3.9)); p.caja((x, sy * F / 2 - 1.3, .45), (5, 2.2, .9), "roca", .12); continue
                p.caja((x, sy * F / 2 + sy * .02, z + h * .55), (2.5, .5, 3.3), viga, .05); p.caja((x, sy * F / 2 + sy * .20, z + h * .55), (1.95, .22, 2.75), "cristal", 0); p.caja((x, sy * F / 2 + sy * .34, z + h * .55), (.16, .14, 2.75), viga, 0); p.caja((x, sy * F / 2 + sy * .34, z + h * .55), (1.95, .14, .16), viga, 0); p.caja((x, sy * F / 2 + sy * .5, z + h * .55 - 1.85), (3.1, .95, .3), viga, .05)
                for q in (-1, 1): p.caja((x + q * 1.85, sy * F / 2 + sy * .22, z + h * .55), (1.15, .2, 3.0), "tejado" if k else viga, .04)
        if k:
            for sx in (-1, 1):
                for sy in (-1, 1): p.caja((0, 0, 0), (.5, .5, h * 1.05), viga, .05, M=Matrix.Translation((sx * W * .40, sy * (F / 2 + .05), z + h * .5)) @ Matrix.Rotation(rad(sx * 24), 4, "Y"))
    al = (f + 3) * .55; v = 2.2; G = lambda y0, y1, e, pa: [p.prisma([(sg * 0, H + al + e), (sg * (f / 2 + v), H - v * al / (f / 2) + e), (sg * (f / 2 + v), H - v * al / (f / 2) + e - .6), (0, H + al + e - .7)][::sg], y0, y1, pa, Matrix.Rotation(rad(90), 4, "Z")) for sg in (-1, 1)]
    G(-w / 2 - 1.6, w / 2 + 1.6, .75, "tejado"); G(-w / 2 - 1.75, -w / 2 - 1.2, .95, viga); G(w / 2 + 1.2, w / 2 + 1.75, .95, viga); p.caja((0, 0, H + al + .75), (w + 3.6, .9, .7), "tejado", .15)
    for sx in (-1, 1): p.prisma([(-f / 2, H - .05), (f / 2, H - .05), (0, H + al)], sx * w / 2 - .3, sx * w / 2 + .3, "talla", Matrix.Rotation(rad(90), 4, "Z"))
    x = w * .27; p.caja((x, f * .2, H + al * .8), (2.2, 2.2, al * 1.5), "ladrillo", .1); p.caja((x, f * .2, H + al * 1.55), (2.8, 2.8, .5), "zocalo", .08)


def escalera(p, w, n, alto=.9, fondo=1.7, zancas=True):
    for k in range(n): p.caja((0, (k + .5) * fondo, (k + 1) * alto / 2), (w, fondo + .05, (k + 1) * alto), "suelo", .07); p.solido((0, (k + .5) * fondo, (k + .5) * alto), (w, fondo, alto))
    if zancas:
        for s in (-1, 1):
            x = s * (w / 2 + 1); p.prisma([(0, 0), (n * fondo, 0), (n * fondo, n * alto + 1.4), (0, 1.4)], x - 1, x + 1, "muro", Matrix.Rotation(rad(90), 4, "Z") @ Matrix.Diagonal((1, -1, 1, 1))); p.solido((x, n * fondo / 2, n * alto / 2), (2, n * fondo, n * alto + 1.4))
            for y, z in ((0, 0), (n * fondo, n * alto)): p.caja((x, y, z / 2 + 1.7), (2.9, 2.9, z + 3.4), "zocalo", .15); p.revol([(1.0, 0), (1.2, .5), (.9, 1.3), (0, 1.9)], "remate", 14, (x, y, z + 3.4), cierra=False)


def farol(p, h=9):
    p.revol([(.85, 0), (.85, .4), (.6, .6), (.45, 1.3), (.22, 1.7), (.17, h * .7), (.34, h * .73), (.2, h * .77)], "hierro", 10, cierra=False); p.caja((0, 0, h * .80), (1.5, 1.5, .18), "hierro", .03); p.caja((0, 0, h * .80 + .95), (1.05, 1.05, 1.6), "lampara", .05); p.solido((0, 0, h / 2), (.8, .8, h))
    for a in (-1, 1):
        for b in (-1, 1): p.caja((a * .62, b * .62, h * .80 + .95), (.14, .14, 1.75), "hierro", 0)
    p.revol([(1.15, 0), (1.0, .15), (.35, .7), (.12, .8), (.18, 1.0), (0, 1.25)], "hierro", 4, (0, 0, h * .80 + 1.8), cierra=False)


def fuente(p, r=11):
    p.solido((0, 0, 1.2), (r * 1.8, r * 1.8, 2.4)); p.revol([(r * 1.12, 0), (r * 1.12, .6), (r, .6), (r, 2.2), (r * 1.06, 2.5), (r * 1.06, 2.9), (r * .92, 2.9), (r * .90, 1.0), (0, 1.0)], "muro", 40, cierra=False); p.revol([(r * .905, 2.1), (0, 2.1)], "agua", 40, cierra=False)
    p.revol([(r * .26, 1), (r * .26, 2.6), (r * .15, 3.2), (r * .12, 5.4), (r * .22, 5.9), (r * .52, 6.7), (r * .56, 7.2), (r * .48, 7.2), (r * .1, 6.7), (r * .08, 9.0), (r * .14, 9.3), (r * .30, 9.9), (r * .32, 10.3), (r * .25, 10.3), (.3, 10), (.25, 11.4), (.55, 11.9), (0, 12.9)], "talla", 28, cierra=False); p.revol([(r * .50, 7.08), (0, 7.08)], "agua", 28, cierra=False)
    for k in range(8): a = k / 8 * math.tau; p.caja((r * 1.03, 0, 1.6), (.9, 1.5, 3.2), "talla", .1, M=Matrix.Rotation(a, 4, "Z"))


def columna(p, h, r=1.5):
    p.solido((0, 0, h / 2), (r * 2.2, r * 2.2, h)); p.caja((0, 0, .5), (r * 3, r * 3, 1), "zocalo", .1); p.revol([(r * 1.35, 1), (r * 1.4, 1.4), (r * 1.1, 1.8), (r, 2.2), (r * 1.02, h * .4), (r * .86, h - 2.4), (r * .98, h - 2.2), (r * .9, h - 1.9), (r * 1.4, h - 1)], "muro", 20, cierra=False, costillas=16); p.caja((0, 0, h - .5), (r * 3, r * 3, 1), "zocalo", .1)


def muralla(p, L, h, f=5):
    p.solido((0, 0, h / 2), (L, f, h)); p.caja((0, 0, h / 2), (L, f, h), "muro", .1); p.caja((0, 0, 1.1), (L + .1, f + 1.4, 2.2), "zocalo", .2); p.caja((0, 0, h - .4), (L, f + 1.3, .8), "zocalo", .12); n = round(L / 4)
    for k in range(n):
        x = -L / 2 + (k + .5) * L / n
        for s in (-1, 1): p.caja((x, s * (f / 2 + .15), h + 1.2), (2.3, .95, 2.6), "muro", .12); p.caja((x, s * (f / 2 + .15), h + 2.6), (2.6, 1.2, .3), "zocalo", .06); p.caja((x, s * (f / 2 + .35), h - 1.4), (.7, .9, 1.3), "zocalo", .06)


def portico(p, w, h, f=6):
    p.arco(-w / 2, w / 2, 0, h, -f / 2, f / 2, w * .5, h * .42, "muro", marco="zocalo", apuntado=1.2); p.caja((0, 0, h + .5), (w + 2, f + 2, 1), "zocalo", .15); p.caja((0, 0, h + 1.6), (w + .6, f + .6, 1.2), "muro", .1)
    for s in (-1, 1):
        p.solido((s * w * .375, 0, h / 2), (w * .25, f, h)); p.caja((s * w * .42, 0, h / 2), (w * .10, f + 1.2, h), "zocalo", .12)
        p.revol([(1.1, 0), (1.5, .8), (1.0, 1.7), (0, 2.6)], "remate", 14, (s * w * .42, 0, h + 2.2), cierra=False)


def bandera(p, h=16):
    p.tubo([(0, 0, 0), (0, 0, h)], [.24, .14], "madera", 8); p.revol([(.2, 0), (.42, .3), (0, .9)], "remate", 8, (0, 0, h), cierra=False); p.caja((1.9, 0, h - .8), (4.2, .16, .16), "madera", 0); i = p.m("tela"); F = []
    for k in range(9): u = k / 8; F.append([p.bm.verts.new((.35 + 3.2 * q, math.sin(u * 5 + q * 2.2) * .28 * u, h - .9 - 8 * u - (1.4 * (1 - abs(2 * q - 1)) if k == 8 else 0))) for q in (0, .25, .5, .75, 1)])
    for a, b in zip(F, F[1:]):
        for q in range(4): p._cara([a[q], a[q + 1], b[q + 1], b[q]], i)


def cajas(p, rng):
    for x, y, z, t in ((0, 0, 0, 2.4), (2.6, .5, 0, 2.0), (.4, .2, 2.4, 1.8)):
        M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rng.uniform(-.3, .3), 4, "Z"); p.caja((0, 0, t / 2), (t * .94, t * .94, t * .94), "madera", .04, M=M)
        for a in (-1, 1):
            for b in (-1, 1): p.caja((a * t * .45, b * t * .45, t / 2), (t * .14, t * .14, t), "madera", .03, M=M); p.caja((0, a * t * .46, t / 2 + b * t * .43), (t * .9, t * .12, t * .13), "madera", .03, M=M)
    p.revol([(.95, 0), (1.2, .9), (1.25, 1.6), (1.15, 2.4), (.95, 3.1), (.85, 3.1), (.85, 2.95), (0, 2.95)], "madera", 14, (-2.6, .3, 0), cierra=False); p.solido((0, 0, 1.4), (6, 3, 2.8))
    for z in (.55, 1.6, 2.55): p.revol([(1.16 + .1 * (z == 1.6), z), (1.22 + .1 * (z == 1.6), z), (1.22 + .1 * (z == 1.6), z + .22), (1.16 + .1 * (z == 1.6), z + .22)], "hierro", 14, (-2.6, .3, 0), cierra=False)


def mata(p, rng, h=1.6):
    p.fol = p.fol or {}; i = p.m("matojo")
    for _ in range(26):
        a = rng.uniform(0, 6.28); d = Vector((math.cos(a), math.sin(a), 0)); b = d * rng.uniform(0, .5); la = Vector((-d.y, d.x, 0)) * .09; q = h * rng.uniform(.5, 1); vs = [p.bm.verts.new(x) for x in (b - la, b + la, b + d * q * .3 + la * .7 + Vector((0, 0, q * .65)), b + d * q * .62 + Vector((0, 0, q)), b + d * q * .3 - la * .7 + Vector((0, 0, q * .65)))]
        for v, k in zip(vs, (.5, .5, .8, 1, .8)): p.fol[v] = (Vector((d.x * .3, d.y * .3, 1)).normalized(), k)
        p._cara(vs, i)


def terreno(p, R, fn, n=72, papel="terreno", hueco=None):
    """Suelo por alturas fn(x, y); lo empinado pasa a roca."""
    a, b = p.m(papel), p.m("roca"); V = {}
    for i in range(n + 1):
        for j in range(n + 1):
            x, y = (i / n * 2 - 1) * R, (j / n * 2 - 1) * R
            if math.hypot(x, y) <= R * 1.03: V[i, j] = p.bm.verts.new((x, y, fn(x, y)))
    for i in range(n):
        for j in range(n):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if all(k in V for k in q) and not (hueco and all(hueco(V[k].co.x, V[k].co.y) for k in q)):
                vs = [V[k] for k in q]; z = [v.co.z for v in vs]; p._cara(vs, b if max(z) - min(z) > 2 * R / n * .95 else a)


def pena(p, R, h, rng, techo="terreno"):
    """Peñón flotante: meseta de terreno arriba y raíz de roca debajo."""
    i, j = p.m("roca"), p.m(techo); d = Vector((rng.uniform(0, 99), rng.uniform(0, 99), 1)); seg, an = 56, 22; F = []; T = LOSETA["roca"]
    for k in range(an + 1):
        u = k / an; f = []
        for a in range(seg):
            g = a / seg * math.tau; c, z = math.cos(g), math.sin(g); r = R * (1 - u) ** .62 * (1 + .16 * noise.noise(Vector((c * 1.6, z * 1.6, u * 2.4)) + d) + .10 * abs(noise.noise(Vector((c * 5, z * 5, u * .8)) + d))); r *= 1 + .07 * math.sin(u * 26) * (1 - u); f.append(p.bm.verts.new((c * r, z * r, -h * u ** .9 + 3 * noise.noise(Vector((c * 3, z * 3, u * 6)) + d) * min(1, u * 5))))
        F.append(f)
    for A, B in zip(F, F[1:]):
        for a in range(seg): b = (a + 1) % seg; p._cara([B[a], B[b], A[b], A[a]], i, [(x / T, v.co.z / T) for v, x in ((B[a], a / seg * R * 5), (B[b], (a + 1) / seg * R * 5), (A[b], (a + 1) / seg * R * 5), (A[a], a / seg * R * 5))])
    ant = F[0]
    for q in (.90, .72, .5, .25):
        f = [p.bm.verts.new((v.co.x * q, v.co.y * q, 1.6 * (1 - q) + noise.noise(Vector((v.co.x * q / 22, v.co.y * q / 22, 4)) + d) * 1.2 * q)) for v in F[0]]
        for a in range(seg): b = (a + 1) % seg; p._cara([ant[a], ant[b], f[b], f[a]], j)
        ant = f
    p._cara(ant, j); p.solido((0, 0, -4), (R * 1.7, R * 1.7, 8))


def cascada(p, w, h, vuelo=7, perfil=None, rng=random):
    """Cortina de agua en varias láminas irregulares. perfil = [(y, z)] pegado a la roca; si falta, cae libre."""
    i = p.m("cascada"); n = 40; ptos = perfil or [(-vuelo * math.sqrt(k / n), -h * k / n) for k in range(n + 1)]; n = len(ptos) - 1
    for capa, (an, dx, ade) in enumerate(((1.0, 0, 0), (.62, -.16, .9), (.34, .27, 1.6), (.16, -.52, .5), (.12, .56, .4))):
        F = []; fa = rng.uniform(0, 9)
        for k, (y, z) in enumerate(ptos):
            u = k / n; q = w * an * (.82 + .55 * u + .16 * math.sin(u * 9 + fa) + .10 * math.sin(u * 23 + fa)); cx = w * dx + w * .06 * math.sin(u * 7 + fa * 2); F.append([p.bm.verts.new((cx + q * (x / 10 - .5), y - ade - .7 * math.sin(x * 1.7 + fa + u * 5) * (.4 + u), z)) for x in range(11)])
        for k in range(n):
            for x in range(10): p._cara([F[k + 1][x], F[k + 1][x + 1], F[k][x + 1], F[k][x]], i, [(a / 10 + capa * 2, c / n) for a, c in ((x, k + 1), (x + 1, k + 1), (x + 1, k), (x, k))])
    y, z = ptos[-1]; j = p.m("bruma"); p.fol = p.fol or {}  # vapor en la base
    for _ in range(16):
        t = w * rng.uniform(.5, 1.15); c = Vector((rng.gauss(0, w * .42), y - rng.uniform(1, w * .5), z + t * rng.uniform(.05, .38))); vs = [p.bm.verts.new(c + Vector((a * t, rng.uniform(-1, 1), d * t * .7))) for a, d in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))]
        for v in vs: p.fol[v] = (Vector((0, -.3, 1)).normalized(), 1)
        p._cara(vs, j, [(0, 0), (1, 0), (1, 1), (0, 1)])


def perfil_pared(me, x, z0, z1, n=44):
    """Recorre la pared de roca de arriba abajo y devuelve por dónde bajaría el agua sin meterse en ella."""
    a = BVHTree.FromPolygons([v.co for v in me.vertices], [f.vertices for f in me.polygons]); y = None; out = []
    for k in range(n + 1):
        z = z0 + (z1 - z0) * k / n; hs = [a.ray_cast(Vector((x + d, -400, z)), Vector((0, 1, 0)))[0] for d in (-4, 0, 4)]; hs = [q.y for q in hs if q]
        if hs: y = min(hs) - 1.1 if y is None else min(y - .12, min(hs) - 1.1)
        out.append((y if y is not None else 0, z))
    return out
