"""Texturas PBR propias y repetibles (sin costuras): color, normal (OpenGL), rugosidad, metal y emisión.
Todas salen de un mapa de alturas: de él se derivan la suciedad de los huecos, el desgaste de las aristas y el relieve,
que es lo que hace que un material parezca gastado y no pintado.   python3 texturas.py --salida DIR [--tam 1024] [--solo sillar,oro] [--tema tema.json]"""
import argparse, json, os, sys, zlib
import numpy as np


class T:
    def __init__(s, n, sem):
        s.n = n; s.g = np.random.default_rng(sem); a = (np.arange(n) + .5) / n; s.u, s.v = np.meshgrid(a, a)

    def ruido(s, f, oc=6, per=.5, u=None, v=None, fy=None):
        """FBM periódico: la rejilla se repite, así la textura no tiene costura."""
        u = s.u if u is None else u; v = s.v if v is None else v; fy = fy or f; r = 0; am = 1; to = 0
        for k in range(oc):
            nx, ny = f * 2 ** k, fy * 2 ** k
            if max(nx, ny) > s.n: break
            G = s.g.uniform(0, 1, (ny, nx)); x, y = u * nx, v * ny; i, j = np.floor(x).astype(int), np.floor(y).astype(int); a, b = x - i, y - j
            a, b = a ** 3 * (a * (a * 6 - 15) + 10), b ** 3 * (b * (b * 6 - 15) + 10); i0, i1, j0, j1 = i % nx, (i + 1) % nx, j % ny, (j + 1) % ny
            r = r + am * ((G[j0, i0] * (1 - a) + G[j0, i1] * a) * (1 - b) + (G[j1, i0] * (1 - a) + G[j1, i1] * a) * b); to += am; am *= per
        return r / to

    def celdas(s, n, u=None, v=None, az=.9):
        """Voronoi periódico: distancia al centro, al borde e identidad de celda."""
        u = s.u if u is None else u; v = s.v if v is None else v; P = s.g.uniform(.5 - az / 2, .5 + az / 2, (n, n, 2)); I = s.g.uniform(0, 1, (n, n)); x, y = u * n, v * n; i, j = np.floor(x).astype(int), np.floor(y).astype(int)
        d1 = np.full(x.shape, 9.0); d2 = d1.copy(); q = np.zeros(x.shape)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                p = P[(j + b) % n, (i + a) % n]; d = np.hypot(i + a + p[..., 0] - x, j + b + p[..., 1] - y); m = d < d1
                d2 = np.where(m, d1, np.minimum(d2, d)); q = np.where(m, I[(j + b) % n, (i + a) % n], q); d1 = np.where(m, d, d1)
        return d1, d2 - d1, q

    def bloques(s, filas, col, junta=.035, desfase=.5, irr=.012, redondeo=.05):
        """Sillares o losas: altura 0-1 con canto redondeado, identidad de pieza y borde irregular."""
        u = s.u + (s.ruido(12, 4) - .5) * irr * 2; v = s.v + (s.ruido(12, 4) - .5) * irr * 2; y = v * filas; f = np.floor(y).astype(int); x = u * col + (f % 2) * desfase; c = np.floor(x).astype(int); fx, fy = x - c, y - f
        lado = min(1 / col, 1 / filas); d = np.minimum(np.minimum(fx, 1 - fx) / col, np.minimum(fy, 1 - fy) / filas) / lado
        I = s.g.uniform(0, 1, (filas, col)); q = I[f % filas, c % col]; h = np.clip((d - junta) / redondeo, 0, 1); return h * (2 - h), q, d

    def difumina(s, x, r):
        F = np.fft.rfft2(x, axes=(0, 1)); k = np.fft.fftfreq(s.n)[:, None] ** 2 + np.fft.rfftfreq(s.n)[None] ** 2; e = np.exp(-2 * (np.pi * r) ** 2 * k); return np.fft.irfft2(F * (e[..., None] if x.ndim == 3 else e), (s.n, s.n), axes=(0, 1))


C = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
def mez(a, b, k): k = np.clip(k, 0, 1)[..., None]; return a * (1 - k) + b * k
esc = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1)

# Colores por material; un tema puede cambiarlos con {"sillar": ["#claro", "#oscuro", "#suciedad"]}
COLOR = dict(sillar=["#e9dcc3", "#cdb996", "#6d5a43"], losa=["#cbb399", "#a98c72", "#4f3f33"], marmol=["#f1ece4", "#d9d0c6", "#8d8378"], roca=["#8f8b85", "#5f5c59", "#2f2d2c"], teja=["#a8553c", "#7c3a2b", "#33201a"],
             oro=["#e0a94a", "#b97a26", "#4a2d10"], madera=["#8a623f", "#5e3f28", "#2a1a10"], tierra=["#7d6248", "#594330", "#2f2319"], hierba=["#6f8f3a", "#48682a", "#26381a"], arena=["#e3c795", "#cba870", "#8f7146"],
             nieve=["#f4f8fc", "#d6e3ef", "#93a9bf"], corteza=["#5b4535", "#38291f", "#1b130e"], ladrillo=["#a4573f", "#7a3b2c", "#c0b3a2"], enlucido=["#e8dfcf", "#d3c5ae", "#8b7860"], hierro=["#4b4d52", "#33353a", "#6e3f22"], lava=["#2b2422", "#171212", "#ff5a14"], hojas=["#f3a9bd", "#d9718f", "#8f3a55"], cristal=["#bfe4ee", "#7fb9cc", "#3f7a92"],
             musgo=["#7d9a45", "#4d6a2c", "#23331a"], hormigon=["#b9b7b2", "#96948f", "#4c4a47"], asfalto=["#55565a", "#3a3b3f", "#1d1e20"], baldosa=["#dfe7e8", "#a9c4c9", "#5b7076"], adoquin=["#9b958c", "#716c65", "#35322e"], hielo=["#dff2fb", "#a5d3ea", "#4f8fb4"], mosaico=["#2e8c94", "#e0b75c", "#e9e2d3"], bambu=["#c9b46c", "#9a8645", "#4d4220"])


def hacer(m, n, tema):
    t = T(n, zlib.crc32(m.encode()) % 99991); c0, c1, c2 = (C(x) for x in (tema.get(m) or COLOR[m])); fi = t.ruido(24, 6, .62); gr = t.ruido(3, 7, .55); met = np.zeros((n, n)); emi = None; alfa = None; rel = 1.0; r0 = .72; suc = .75; des = .5
    if m in ("sillar", "losa", "ladrillo"):
        f, c, ju, re, irr = dict(sillar=(8, 4, .014, .075, .004), losa=(6, 3, .010, .035, .003), ladrillo=(16, 6, .07, .14, .004))[m]
        h, q, d = t.bloques(f, c, ju, .5, irr, re); d1, _, _ = t.celdas(26); pic = np.clip(1 - d1 * 3.2, 0, 1) * (t.ruido(6, 3) > .56)
        mella = np.clip(t.ruido(14, 4) - .54, 0, 1) * 5 * np.clip(1 - d * 4.5, 0, 1); veta = t.ruido(4, 6, .55, fy=22)
        al = h * (.80 + .16 * q) - mella * .35 * h - pic * .10 + (fi - .5) * .10 + (gr - .5) * .10; col = mez(c0, c1, .62 * q + .55 * (gr - .3)); col = col * (1 + (veta - .5)[..., None] * .16) * (1 + (fi - .5)[..., None] * .20)
        col = mez(col, c2 if m != "ladrillo" else c2 * .9, (1 - h) * .85); r0 = .74 if m != "losa" else .60; rel = 1.5
        if m == "losa": des = .8
    elif m in ("hormigon", "asfalto"):
        d1, bo, q = t.celdas(60 if m == "asfalto" else 34); gt = np.clip(1 - np.abs(t.ruido(3, 7, .62) - .5) * 90, 0, 1) * esc(t.ruido(3, 3), .5, .6)
        if m == "asfalto": al = .5 + q * .35 - d1 * .30 + (fi - .5) * .2; col = mez(c1, c0, q * .9 + (gr - .5)); r0 = .90; rel = 1.6; al -= gt * .3
        else: pan = np.minimum(np.abs((t.u * 2) % 1 - .5), np.abs((t.v * 2) % 1 - .5)); ju = np.clip(1 - (0.5 - np.maximum(np.abs((t.u * 2) % 1 - .5), np.abs((t.v * 2) % 1 - .5))) * 90, 0, 1); por = np.clip(1 - d1 * 4, 0, 1) * (q > .84); al = .7 + (gr - .5) * .10 - por * .22 - ju * .3 - gt * .18 + (fi - .5) * .06; col = mez(c0, c1, gr * 1.6 - .4) * (1 + (fi - .5)[..., None] * .10); col = mez(col, c2, por * .7 + ju * .8 + esc(t.ruido(14, 5, .55, fy=2), .58, .85) * .35); r0 = .80; rel = .9
        col = mez(col, c2, gt * .7)
    elif m in ("baldosa", "adoquin", "mosaico"):
        k = dict(baldosa=4, adoquin=9, mosaico=22)[m]; h, q, d = t.bloques(k, k, dict(baldosa=.018, adoquin=.07, mosaico=.07)[m], .5 if m == "adoquin" else 0, dict(baldosa=.001, adoquin=.010, mosaico=.003)[m], dict(baldosa=.03, adoquin=.20, mosaico=.10)[m]); al = h ** (1 if m != "adoquin" else .6) * (.80 + .20 * q) + (fi - .5) * (.03 if m == "baldosa" else .10)
        if m == "mosaico": R = np.hypot((t.u * 2) % 1 - .5, (t.v * 2) % 1 - .5); o = np.floor(R * 11).astype(int) % 3; col = np.where((o == 0)[..., None], c0, np.where((o == 1)[..., None], c1, c2)) * (.78 + .44 * q)[..., None]; col = mez(col, C("#4a453e"), (1 - h) * .9); r0 = .30; rel = 1.0; suc = .4
        elif m == "baldosa": da = (np.floor(t.u * 4) + np.floor(t.v * 4)) % 2; col = mez(c0, c1, da * .85 + (gr - .5) * .3); col = mez(col, c2, (1 - h) * .9); r0 = .22; rel = .7; suc = .4; des = .2
        else: col = mez(c0, c1, q * 1.1 - .05 + (gr - .5) * .6) * (1 + (fi - .5)[..., None] * .3); col = mez(col, c2, (1 - h) ** 2 * .9); col = mez(col, C("#56682f"), (1 - h) * esc(t.ruido(5, 5), .52, .7) * .8); r0 = .78; rel = 2.0
    elif m == "musgo": d1, bo, q = t.celdas(16); al = (1 - d1) * .5 + t.ruido(60, 3, .7) * .35 + gr * .2; col = mez(c2, c0, esc(al, .25, .95)); col = mez(col, c1, t.ruido(6, 5) * .8) * (1 + (fi - .5)[..., None] * .5); r0 = .92; rel = 2.2
    elif m == "hielo": d1, bo, q = t.celdas(5); d2, b2, _ = t.celdas(13); g1 = np.clip(1 - bo * 26, 0, 1) * esc(t.ruido(4, 4), .4, .6); g2 = np.clip(1 - b2 * 30, 0, 1) * esc(t.ruido(5, 4), .5, .65); bur = t.ruido(18, 4); al = .8 - g1 * .25 - g2 * .10 + (gr - .5) * .08; col = mez(c1, c0, gr * 1.4 - .3); col = mez(col, np.ones(3), g1 * .75 + g2 * .5 + esc(bur, .66, .8) * .5); col = mez(col, c2, esc(t.ruido(3, 5), .55, .8) * .5); r0 = .12; rel = .6; suc = .15; des = 0
    elif m == "bambu": k = 12; x = t.u * k; i = np.floor(x).astype(int); a = x - i; Q = t.g.uniform(0, 1, k); q = Q[i % k]; lom = np.sqrt(np.clip(1 - (a * 2 - 1) ** 2, 0, 1)); nu = np.clip(1 - np.abs(((t.v * 3 + q) % 1) - .5) * 34, 0, 1); al = lom * .8 + nu * .12 * lom; col = mez(c0, c1, q * .8 + (t.ruido(60, 3, .6, fy=3) - .5) * .8); col = mez(col, c2, np.clip(1 - lom * 1.8, 0, 1) * .9 + nu * .45); r0 = .46; rel = 1.7
    elif m == "marmol":
        w = t.ruido(3, 5); a = np.abs(np.sin((t.u * 2 + t.v * 3 + w * 2.2) * np.pi * 2)); ve = np.clip(1 - a * 7, 0, 1) * esc(t.ruido(4, 4), .35, .65); al = .8 + (gr - .5) * .06 - ve * .03; col = mez(mez(c0, c1, gr * 1.1 - .2), c2, ve * .55); r0 = .26; rel = .35; suc = .3; des = .1
    elif m == "roca":
        u, v = t.u + (t.ruido(3, 5) - .5) * .16, t.v + (t.ruido(3, 5) - .5) * .10; est = t.ruido(2, 7, .60, u, v, 11); d1, bo, q = t.celdas(4, u, (v * 2) % 1); d2, b2, _ = t.celdas(11, u, (v * 2) % 1); gri = np.clip(1 - bo * 13, 0, 1) * esc(t.ruido(5, 4), .42, .6); g2 = np.clip(1 - b2 * 9, 0, 1) * esc(t.ruido(7, 4), .45, .62)
        al = est * .95 + q * .14 + (1 - d1) * .15 - gri * .22 - g2 * .07 + (fi - .5) * .22 + .1; col = mez(c0, c1, 2.6 * (.56 - est) + .5 * (q - .3)) * (1 + (fi - .5)[..., None] * .34); col = mez(col, c2, gri * .7 + g2 * .25); r0 = .88; rel = 2.6; des = .7
        col = mez(col, C("#7a7a4e"), esc(t.ruido(5, 6), .58, .75) * .45)  # liquen
    elif m == "teja":
        f, c = 10, 10; y = t.v * f; k = np.floor(y).astype(int); x = t.u * c + (k % 2) * .5; i = np.floor(x).astype(int); a, b = x - i, y - k; Q = t.g.uniform(0, 1, (f, c)); q = Q[k % f, i % c]; lom = np.sqrt(np.clip(1 - (a * 2 - 1) ** 2, 0, 1)); al = lom * .55 + b * .40 * (lom > .15) + (fi - .5) * .08 + q * .06; col = mez(c0, c1, q * 1.1 - .1 + (gr - .5)) * (1 + (fi - .5)[..., None] * .3); col = mez(col, c2, np.clip(1 - lom * 2.2, 0, 1) * .9 + np.clip(1 - b * 9, 0, 1) * .55); r0 = .66; rel = 2.2
    elif m == "oro":
        d1, bo, q = t.celdas(13); al = .6 - d1 * .22 + (fi - .5) * .05 + (gr - .5) * .12; ray = t.ruido(3, 5, .7, fy=90); col = mez(c0, c1, gr * 1.3 - .25) * (1 + (ray - .5)[..., None] * .14); met[:] = .96; r0 = .24; rel = .55; suc = .85; des = .5
    elif m == "madera":
        k = 6; x = t.u * k; i = np.floor(x).astype(int); a = x - i; Q = t.g.uniform(0, 1, k); q = Q[i % k]; ani = t.ruido(3, 7, .62, t.u, t.v + q * .37, 2); w = np.sin((t.u * 34 + ani * 7 + q * 9) * np.pi * 2) * .5 + .5; fib = t.ruido(90, 3, .6, fy=3); h = esc(np.minimum(a, 1 - a), .015, .055); al = h * (.8 + q * .1) - w * .07 - (fib - .5) * .14; col = mez(c0, c1, .42 * w + .6 * (q - .2) + .5 * (fib - .5)); col = mez(col, c2, (1 - h) * .95); met *= 0; r0 = .68; rel = 1.4
    elif m == "corteza":
        u = t.u + (t.ruido(4, 5) - .5) * .10; d1, bo, q = t.celdas(9, (u * 2) % 1, (t.v * .5 * 2) % 1); al = np.clip(bo * 2.2, 0, 1) * .7 + (fi - .5) * .35 + t.ruido(22, 4, .6, fy=3) * .3; col = mez(c2, c0, al) * (1 + (gr - .5)[..., None] * .4); r0 = .9; rel = 2.6
    elif m in ("tierra", "arena", "nieve", "hierba"):
        d1, bo, q = t.celdas(34 if m == "tierra" else 22); pie = np.clip(1 - d1 * 2.6, 0, 1) * (q > .86)
        if m == "arena": w = t.ruido(3, 4); al = (np.sin((t.v * 14 + w * 3.2) * np.pi * 2) * .5 + .5) * .35 + (fi - .5) * .12 + gr * .4
        elif m == "nieve": al = gr * .7 + (fi - .5) * .10
        elif m == "hierba": al = t.ruido(80, 3, .7, fy=34) * .55 + t.ruido(26, 5, .6) * .4 + gr * .15
        else: al = gr * .5 + fi * .3 + pie * .45
        col = mez(c1, c0, esc(al, .25, .85) * .8 + (gr - .5) * .9); col = col * (1 + (fi - .5)[..., None] * (.34 if m != "nieve" else .06)); r0 = dict(tierra=.92, arena=.86, nieve=.55, hierba=.84)[m]; rel = dict(tierra=1.6, arena=.8, nieve=.6, hierba=1.9)[m]; suc = .55
        if m == "hierba": col = mez(col, C("#b7a45a"), esc(t.ruido(6, 5), .57, .8) * .4)
    elif m == "enlucido":
        al = .7 + (gr - .5) * .16 + (fi - .5) * .08; gt = np.clip(1 - np.abs(t.ruido(4, 6, .6) - .5) * 70, 0, 1) * esc(t.ruido(3, 3), .5, .62); al -= gt * .22; ch = t.ruido(18, 5, .55, fy=2); col = mez(c0, c1, gr * 1.4 - .35) * (1 + (fi - .5)[..., None] * .10); col = mez(col, c2, gt * .7 + esc(ch, .55, .82) * .30); r0 = .82; rel = .9
    elif m == "hierro":
        ox = esc(t.ruido(5, 7, .6), .52, .66); al = .6 + (fi - .5) * .12 + ox * .06; col = mez(mez(c0, c1, gr * 1.2 - .1), c2 * (1 + (fi - .5)[..., None] * .6), ox); met = .9 * (1 - ox); r0 = .42; rel = .9
    elif m == "lava":
        u, v = t.u + (t.ruido(4, 5) - .5) * .12, t.v + (t.ruido(4, 5) - .5) * .12; d1, bo, q = t.celdas(8, u, v); g = np.clip(1 - bo * 5.5, 0, 1) ** 1.6; al = np.clip(bo * 2.4, 0, 1) * .7 + (fi - .5) * .25 + q * .12; col = mez(c0, c1, q) * (1 + (fi - .5)[..., None] * .5); emi = mez(np.zeros(3), c2, g) + mez(np.zeros(3), C("#ffd27a"), g ** 4) * .5; emi = np.clip(emi, 0, 1); r0 = .82; rel = 2.4
    elif m == "cristal":
        d1, bo, q = t.celdas(6); al = q * .5 + d1 * .3; col = mez(c0, c1, q + (gr - .5)); r0 = .10; rel = .6; suc = .2; emi = np.clip(mez(np.zeros(3), c0, np.clip(1 - bo * 12, 0, 1) * .5), 0, 1)
    elif m == "hojas":  # racimo de hojas con transparencia, para tarjetas de follaje
        al = np.zeros((n, n)); alfa = al.copy(); col = np.ones((n, n, 3)) * c1; x0, y0 = t.u * 2 - 1, t.v * 2 - 1
        for k in range(230):
            an, ra = t.g.uniform(0, 6.283), t.g.uniform(0, 1) ** .55 * .80; cx, cy = np.cos(an) * ra, np.sin(an) * ra; g = t.g.uniform(0, 6.283); s = t.g.uniform(.075, .135); X, Y = x0 - cx, y0 - cy; a, b = (X * np.cos(g) + Y * np.sin(g)) / s, (-X * np.sin(g) + Y * np.cos(g)) / (s * .56)
            f = 1 - (a * a + b * b * (1 + .6 * np.clip(a, -1, 1))); dn = f > 0; z = k / 230; tn = mez(c1 * .8, c0, np.full((n, n), z * .85 + t.g.uniform(-.2, .25))); tn = tn * (.80 + .28 * np.clip(f, 0, 1))[..., None] * (1 - .20 * np.clip(1 - np.abs(b) * 9, 0, 1))[..., None]; col = np.where(dn[..., None], tn, col); al = np.where(dn, z * .6 + np.clip(f, 0, 1) * .4, al); alfa = np.where(dn, 1, alfa)
        r0 = .62; rel = 1.0; suc = 0; des = 0
    al = np.asarray(al, float); hue = np.clip((t.difumina(al, n * .012) - al) * 3.2, 0, 1); ari = np.clip((al - t.difumina(al, n * .006)) * 4.2, 0, 1)
    if suc: col = mez(col, col * .30 + c2 * .22, hue * suc)
    if des: col = mez(col, np.clip(c0 * 1.12 + .05, 0, 1), ari * des * esc(t.ruido(5, 4), .35, .65))
    rug = np.clip(r0 + (gr - .5) * .22 + (fi - .5) * .16 + hue * .25 - ari * .12, .04, 1)
    k = rel * n / 512 * 5.5; dx = (np.roll(al, -1, 1) - np.roll(al, 1, 1)) * k; dy = (np.roll(al, -1, 0) - np.roll(al, 1, 0)) * k; N = np.dstack([-dx, dy, np.ones_like(dx)]); N /= np.linalg.norm(N, axis=2, keepdims=True)
    return dict(color=np.dstack([np.clip(col, 0, 1), alfa]) if alfa is not None else np.clip(col, 0, 1), normal=N * .5 + .5, rugosidad=rug, **({"metal": np.clip(met, 0, 1)} if np.max(met) > 0 else {}), **({"emision": emi} if emi is not None else {}))


def escribir(d, n=1024, solo=None, tema=None):
    from PIL import Image
    os.makedirs(d, exist_ok=True)
    for m in solo or COLOR:
        for k, x in hacer(m, n, tema or {}).items(): Image.fromarray((np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(d, f"{m}_{k}.png"))


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--salida", required=True); a.add_argument("--tam", type=int, default=1024); a.add_argument("--solo"); a.add_argument("--tema"); a.add_argument("--lamina", action="store_true"); o = a.parse_args()
    solo = o.solo.split(",") if o.solo else None; escribir(o.salida, o.tam, solo, json.load(open(o.tema)) if o.tema else None)
    if o.lamina:  # vista rápida iluminada, repetida 2x2 para ver costuras
        from PIL import Image, ImageDraw
        L = solo or list(COLOR); ims = []
        for m in L:
            r = lambda k: np.asarray(Image.open(os.path.join(o.salida, f"{m}_{k}.png")), np.float32) / 255; c = r("color")[..., :3] ** 2.2; N = r("normal") * 2 - 1; ru = r("rugosidad"); l = np.array([-.5, .55, .67]); l /= np.linalg.norm(l); h = l + [0, 0, 1]; h /= np.linalg.norm(h); mt = r("metal")[..., None] if os.path.exists(os.path.join(o.salida, f"{m}_metal.png")) else 0
            e = np.clip(N @ h, 0, 1) ** (2 / np.maximum(ru, .12) ** 3.2) * (1.1 - ru); x = c * (np.clip(N @ l, 0, 1) * 1.05 + .16)[..., None] * (1 - .55 * mt) + e[..., None] * (.35 + (c * 2.4 - .35) * mt)
            if os.path.exists(os.path.join(o.salida, f"{m}_emision.png")): x += (r("emision") ** 2.2) * 1.4
            i = Image.fromarray((np.clip(np.tile(x, (2, 2, 1)), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).resize((330, 330), Image.LANCZOS); ImageDraw.Draw(i).text((6, 5), m, fill="white", stroke_width=2, stroke_fill="black"); ims.append(i)
        S = Image.new("RGB", (330 * 6, 330 * -(-len(ims) // 6)))
        for k, i in enumerate(ims): S.paste(i, (k % 6 * 330, k // 6 * 330))
        S.save(os.path.join(o.salida, "_lamina.jpg"), quality=90)
