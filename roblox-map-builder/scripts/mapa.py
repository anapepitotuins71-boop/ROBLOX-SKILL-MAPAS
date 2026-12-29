"""blender -b --python-exit-code 1 -P mapa.py -- mapa.json --salida DIR [--vistas jugador,lateral] [--ancho 960] [--exportar] [--sin_render]
mapa.json: {"composicion": "canon", "tema": "cerezos", "semilla": 7, "colores": {...}, "sol": [...], "anadir": [["pieza", x, y, z, giro, escala]], "quitar": ["pieza"]}"""
import sys, os, json, math, random, time, argparse, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Matrix, Vector
import kit, temas, composiciones

a = argparse.ArgumentParser(); a.add_argument("spec"); a.add_argument("--salida", required=True); a.add_argument("--vistas"); a.add_argument("--ancho", type=int, default=960); a.add_argument("--tex", type=int, default=512); a.add_argument("--muestras", type=int, default=20); a.add_argument("--exportar", action="store_true"); a.add_argument("--sin_render", action="store_true"); a.add_argument("--camara", help="x,y,z,ox,oy,oz,fov para una vista propia (réplicas)"); a.add_argument("--proporcion", type=float, default=16 / 9)
o = a.parse_args(sys.argv[sys.argv.index("--") + 1:]); spec = json.load(open(o.spec)); t0 = time.time(); os.makedirs(o.salida, exist_ok=True)
if spec.get("tema", "cerezos") not in temas.TEMAS: raise SystemExit(f"Tema desconocido. Hay: {', '.join(temas.TEMAS)}")
if spec.get("composicion", "canon") not in composiciones.COMPOSICIONES: raise SystemExit(f"Composición desconocida. Hay: {', '.join(composiciones.COMPOSICIONES)}")
TE = temas.TEMAS[spec.get("tema", "cerezos")]; TE = {**TE, **{k: spec[k] for k in ("sol", "cielo", "niebla", "agua", "exposicion", "cubierta", "arbol", "estrellas", "pomos", "relleno") if k in spec}, "papeles": {**TE["papeles"], **spec.get("papeles", {})}, "colores": {**TE["colores"], **spec.get("colores", {})}}
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; W, H = o.ancho, round(o.ancho / o.proporcion); TEX = os.path.join(o.salida, "texturas")


def textura(m):
    """Las texturas se generan una vez por color y tamaño (reutilizables entre renders)."""
    import subprocess
    cl = hashlib.md5(json.dumps([m, o.tex, TE["colores"].get(m), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "texturas.py")).read()]).encode()).hexdigest(); ma = os.path.join(TEX, f".{m}"); os.makedirs(TEX, exist_ok=True)
    if not (os.path.exists(ma) and open(ma).read() == cl):
        import texturas
        for k, x in texturas.hacer(m, o.tex, TE["colores"]).items():
            h, w = x.shape[:2]; im = bpy.data.images.new("t", w, h, alpha=True); b = np.ones((h, w, 4), np.float32)
            if x.ndim == 2: b[..., :3] = x[..., None]
            else: b[..., :x.shape[2]] = x
            im.alpha_mode = "CHANNEL_PACKED"; im.pixels.foreach_set(np.clip(b, 0, 1)[::-1].reshape(-1)); im.filepath_raw = os.path.join(TEX, f"{m}_{k}.png"); im.file_format = "PNG"; im.save(); bpy.data.images.remove(im)
        open(ma, "w").write(cl)


def nodo(N, tipo, L=None, ent=None, **k):
    n = N.new(tipo)
    for a, v in k.items(): setattr(n, a, v)
    for i, v in (ent or {}).items():
        if hasattr(v, "links"): L.new(v, n.inputs[i])
        else: n.inputs[i].default_value = v
    return n


def niebla(N, L, sh):
    """Perspectiva aérea dentro del material: equivale a Atmosphere y no cuesta volumen."""
    c, d = TE["niebla"]; g = nodo(N, "ShaderNodeCameraData"); e = nodo(N, "ShaderNodeMath", L, {0: g.outputs["View Distance"], 1: -d}, operation="MULTIPLY"); x = nodo(N, "ShaderNodeMath", L, {0: math.e, 1: e.outputs[0]}, operation="POWER"); f = nodo(N, "ShaderNodeMath", L, {0: 1.0, 1: x.outputs[0]}, operation="SUBTRACT"); em = nodo(N, "ShaderNodeEmission", L, {0: (*c, 1), 1: .92}); mx = nodo(N, "ShaderNodeMixShader", L, {0: f.outputs[0], 1: sh, 2: em.outputs[0]}); return mx.outputs[0]


MATS = {}
def mat(t):
    if t in MATS: return MATS[t]
    m = bpy.data.materials.new(t); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); sal = N.new("ShaderNodeOutputMaterial"); b = N.new("ShaderNodeBsdfPrincipled"); MATS[t] = m; R = "ShaderNodeMapRange"; geo = nodo(N, "ShaderNodeNewGeometry")
    ru = lambda e, d=4, v=None, di=0: nodo(N, "ShaderNodeTexNoise", L, {"Vector": v or geo.outputs["Position"], "Scale": e, "Detail": d, "Distortion": di}).outputs[0]
    fuera = b.outputs[0]
    if t == "agua":
        c, r = TE["agua"]; esc = nodo(N, "ShaderNodeVectorMath", L, {0: geo.outputs["Position"], 1: (1, .55, 1)}, operation="MULTIPLY").outputs[0]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = min(1, r)
        n1, n2 = ru(.055, 6, esc, .6), ru(.32, 5, esc, .4); s = nodo(N, "ShaderNodeMath", L, {0: n2, 1: .35, 2: n1}, operation="MULTIPLY_ADD").outputs[0]; bp = nodo(N, "ShaderNodeBump", L, {"Height": s, "Strength": .55, "Distance": 1.6}); L.new(bp.outputs[0], b.inputs["Normal"])
        if r > 1: b.inputs["Roughness"].default_value = .8; q = nodo(N, R, L, {0: n1, 1: .42, 2: .62, 3: r, 4: .05}); L.new(q.outputs[0], b.inputs["Emission Strength"]); b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Base Color"].default_value = (.02, .015, .013, 1)
        else:  # crestas de espuma y fondo más claro en lo somero
            es = nodo(N, R, L, {0: s, 1: .735, 2: .80, 3: 0, 4: .85}).outputs[0]; cl = nodo(N, R, L, {0: n1, 1: .35, 2: .7, 3: 0, 4: .55}).outputs[0]; m1 = nodo(N, "ShaderNodeMix", L, {0: cl, 6: (*c, 1), 7: (*[min(1, x * 2.6 + .03) for x in c], 1)}, data_type="RGBA"); m2 = nodo(N, "ShaderNodeMix", L, {0: es, 6: m1.outputs[2], 7: (.86, .93, .95, 1)}, data_type="RGBA"); L.new(m2.outputs[2], b.inputs["Base Color"])
    elif t in ("cascada",):
        uv = nodo(N, "ShaderNodeUVMap"); mp = nodo(N, "ShaderNodeMapping", L, {0: uv.outputs[0], "Scale": (15, 2.2, 1)}); q = nodo(N, R, L, {0: ru(1, 8, mp.outputs[0], .5), 1: .34, 2: .66, 3: .10, 4: 1}); se = nodo(N, "ShaderNodeSeparateXYZ", L, {0: uv.outputs[0]}); fr = nodo(N, "ShaderNodeMath", L, {0: se.outputs[0], 1: 1.0}, operation="MODULO"); pp = nodo(N, "ShaderNodeMath", L, {0: fr.outputs[0], 1: .5}, operation="SUBTRACT"); ab = nodo(N, "ShaderNodeMath", L, {0: pp.outputs[0]}, operation="ABSOLUTE"); la = nodo(N, R, L, {0: ab.outputs[0], 1: .18, 2: .5, 3: 1, 4: -.35}); al = nodo(N, "ShaderNodeMath", L, {0: q.outputs[0], 1: la.outputs[0]}, operation="MULTIPLY"); b.inputs["Base Color"].default_value = (.86, .93, .97, 1); b.inputs["Roughness"].default_value = .5; b.inputs["Emission Color"].default_value = (.8, .9, 1, 1); b.inputs["Emission Strength"].default_value = .16; L.new(al.outputs[0], b.inputs["Alpha"]); m.surface_render_method = "DITHERED"
        if TE["agua"][1] > 1: b.inputs["Emission Color"].default_value = (*TE["agua"][0], 1); b.inputs["Emission Strength"].default_value = 7; b.inputs["Base Color"].default_value = (.1, .02, .01, 1)
    elif t == "banco":
        uv = nodo(N, "ShaderNodeUVMap"); d = nodo(N, "ShaderNodeVectorMath", L, {0: uv.outputs[0], 1: (.5, .5, 0)}, operation="DISTANCE"); g = nodo(N, R, L, {0: d.outputs["Value"], 1: .04, 2: .49, 3: 1, 4: 0}); oi = nodo(N, "ShaderNodeObjectInfo"); al = nodo(N, "ShaderNodeMath", L, {0: g.outputs[0], 1: nodo(N, R, L, {0: ru(.035, 7, None, .6), 1: .34, 2: .66, 3: .05, 4: .62}).outputs[0]}, operation="MULTIPLY"); al = nodo(N, "ShaderNodeMath", L, {0: al.outputs[0], 1: oi.outputs["Alpha"]}, operation="MULTIPLY"); em = nodo(N, "ShaderNodeEmission", L, {0: (*[min(1, x * 1.10 + .02) for x in TE["niebla"][0]], 1), 1: .92}); tr = nodo(N, "ShaderNodeBsdfTransparent"); mx = nodo(N, "ShaderNodeMixShader", L, {0: al.outputs[0], 1: tr.outputs[0], 2: em.outputs[0]}); L.new(mx.outputs[0], sal.inputs[0]); m.surface_render_method = "BLENDED"; return m
    elif t == "bruma":
        uv = nodo(N, "ShaderNodeUVMap"); d = nodo(N, "ShaderNodeVectorMath", L, {0: uv.outputs[0], 1: (.5, .5, 0)}, operation="DISTANCE"); g = nodo(N, R, L, {0: d.outputs["Value"], 1: .06, 2: .48, 3: .34, 4: 0}); al = nodo(N, "ShaderNodeMath", L, {0: g.outputs[0], 1: nodo(N, R, L, {0: ru(.16, 5), 1: .32, 2: .68, 3: .15, 4: 1}).outputs[0]}, operation="MULTIPLY"); b.inputs["Base Color"].default_value = (.9, .94, .97, 1); b.inputs["Emission Color"].default_value = (.85, .92, 1, 1) if TE["agua"][1] <= 1 else (*TE["agua"][0], 1); b.inputs["Emission Strength"].default_value = .22; L.new(al.outputs[0], b.inputs["Alpha"]); m.surface_render_method = "BLENDED"
    elif t == "hueco": b.inputs["Base Color"].default_value = (.022, .020, .024, 1); b.inputs["Roughness"].default_value = .9; b.inputs["Specular IOR Level"].default_value = .1
    elif t == "lampara": b.inputs["Emission Color"].default_value = (1, .46, .13, 1); b.inputs["Emission Strength"].default_value = 4.5
    elif t in ("tela", "matojo"):
        at = nodo(N, "ShaderNodeVertexColor", layer_name="sombra"); c = kit_color("hierba")[0] if t == "matojo" else (.42, .03, .045); mu = nodo(N, "ShaderNodeVectorMath", L, {0: at.outputs[0], 1: c}, operation="MULTIPLY"); L.new(mu.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .8
    else:
        textura(t); uv = nodo(N, "ShaderNodeUVMap")
        def img(k, dato=True):
            r = os.path.join(TEX, f"{t}_{k}.png")
            if not os.path.exists(r): return None
            i = bpy.data.images.load(r, check_existing=True); i.alpha_mode = "CHANNEL_PACKED"; i.colorspace_settings.name = "Non-Color" if dato else "sRGB"; return nodo(N, "ShaderNodeTexImage", L, {0: uv.outputs[0]}, image=i)
        c = img("color", False); at = nodo(N, "ShaderNodeVertexColor", layer_name="sombra"); mu = nodo(N, "ShaderNodeVectorMath", L, {0: c.outputs[0], 1: at.outputs[0]}, operation="MULTIPLY").outputs[0]
        if t != "hojas":  # variación grande en coordenadas de mundo: rompe la repetición de la loseta
            v = nodo(N, R, L, {0: ru(.045, 5), 1: .3, 2: .72, 3: .80, 4: 1.14}).outputs[0]; z = nodo(N, R, L, {0: ru(.012, 3), 1: .35, 2: .65, 3: .90, 4: 1.08}).outputs[0]; mu = nodo(N, "ShaderNodeVectorMath", L, {0: mu, "Scale": nodo(N, "ShaderNodeMath", L, {0: v, 1: z}, operation="MULTIPLY").outputs[0]}, operation="SCALE").outputs[0]
        else:
            oi = nodo(N, "ShaderNodeObjectInfo"); v = nodo(N, R, L, {0: oi.outputs["Random"], 1: 0, 2: 1, 3: .82, 4: 1.14}).outputs[0]; mu = nodo(N, "ShaderNodeVectorMath", L, {0: mu, "Scale": v}, operation="SCALE").outputs[0]; L.new(c.outputs[1], b.inputs["Alpha"]); L.new(mu, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = .10; m.surface_render_method = "DITHERED"  # la luz atraviesa la hoja
        L.new(mu, b.inputs["Base Color"]); L.new(img("rugosidad").outputs[0], b.inputs["Roughness"])
        if t != "hojas": nm = nodo(N, "ShaderNodeNormalMap", L, {"Color": img("normal").outputs[0], "Strength": 1.0}); L.new(nm.outputs[0], b.inputs["Normal"])
        me = img("metal")
        if me: L.new(me.outputs[0], b.inputs["Metallic"])
        e = img("emision", False)
        if e: L.new(e.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 5 if t == "lava" else .8
    L.new(niebla(N, L, fuera), sal.inputs[0]); m.use_backface_culling = False; return m


def kit_color(m):
    import texturas
    return [[((x / 255 + .055) / 1.055) ** 2.4 if x > 10 else x / 255 / 12.92 for x in (int(h[i:i + 2], 16) for i in (1, 3, 5))] for h in (TE["colores"].get(m) or texturas.COLOR[m])]


class Mapa:
    def bancos(s, n, zona, z, tam, libre=None):
        """Bancos de niebla baja: dan profundidad y separan los planos."""
        q = spec.get("bancos", 1.0); g = random.Random(n + int(z)); k = 0
        while k < round(n * q):
            x, y = g.uniform(zona[0], zona[2]), g.uniform(zona[1], zona[3])
            if libre and not libre(x, y) and g.random() > .02: continue
            s.niebla.append((x, y, z + g.uniform(-.2, .5) * tam * .3, tam * g.uniform(.6, 1.25), g.random())); k += 1
    def __init__(s): s.niebla = []; s.tema = TE; s.mallas = {}; s.inst = []; s.nivel_agua = None; s.pos_jugador = (0, 0, 0)
    def pieza(s, n, f):
        if n in s.mallas: return
        p = kit.Pieza(n, TE); f(p); gr = len(p.bm.verts); s.mallas[n] = p.acaba(mat, ao=0 if n in ("mata", "petalos") or n.startswith("salto") else 9 if gr > 9000 else 14, alcance=26 if gr > 4000 and n in ("frente", "lado", "monte", "flanco") else 9, luz=.5, suelo=not n.startswith(("puente", "salto", "pena", "suelo", "frente", "lado")))
    def pon(s, n, p, giro=0, e=1.0): s.inst.append((n, tuple(p), giro, e))
    def salto(s, n, pared, x, w, z1=0):
        """Cascada pegada a una pared ya colocada: usa la primera instancia de esa pieza."""
        me = s.mallas[pared]; i = next(q for q in s.inst if q[0] == pared); arriba = max(v.co.z for v in me.vertices if abs(v.co.x - x) < 8 and v.co.y < 25) - 1; s.pieza(n, lambda p: kit.cascada(p, w, 0, perfil=[(y, z) for y, z in kit.perfil_pared(me, x, arriba, z1)], rng=r)); M = Matrix.Translation(i[1]) @ Matrix.Rotation(math.radians(i[2]), 4, "Z") @ Matrix.Scale(i[3], 4); s.pon(n, M @ Vector((x, 0, 0)), i[2], i[3])
    def agua(s, z): s.nivel_agua = z
    def jugador(s, p): s.pos_jugador = p


m = Mapa(); r = random.Random(spec.get("semilla", 7)); vistas = composiciones.COMPOSICIONES[spec.get("composicion", "canon")](m, r, spec.get("opciones", {}))
m.inst = [i for i in m.inst if i[0] not in spec.get("quitar", [])] + [(i[0], tuple(i[1:4]), *(list(i[4:]) + [0, 1.0][len(i) - 4:])) for i in spec.get("anadir", [])]
for n, p, g, e in m.inst: ob = bpy.data.objects.new(n, m.mallas[n]); ob.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(math.radians(g), 4, "Z") @ Matrix.Scale(e, 4); sc.collection.objects.link(ob)
tri = {n: sum(len(f.vertices) - 2 for f in me.polygons) for n, me in m.mallas.items()}; print(f"PIEZAS {len(m.mallas)} distintas, {len(m.inst)} colocadas, {sum(tri[i[0]] for i in m.inst):,} triángulos en escena, {time.time() - t0:.0f} s")

if o.exportar:
    import exportar_mapa; exportar_mapa.exportar(m, spec, TE, o.salida, vistas)
if o.sin_render: raise SystemExit(0)

# ---------- luz, cielo y revelado ----------
if m.nivel_agua is not None:
    p = kit.Pieza("agua", TE); i = p.m("agua"); p._cara([p.bm.verts.new((x * 2500, y * 2500, m.nivel_agua)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], i); ob = bpy.data.objects.new("agua", p.acaba(mat, ao=0)); sc.collection.objects.link(ob)
el, az, en, col = TE["sol"]; l = bpy.data.lights.new("sol", "SUN"); l.energy = en; l.color = col; l.angle = math.radians(.8); ob = bpy.data.objects.new("sol", l); dsol = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el)))); ob.rotation_euler = dsol.to_track_quat("Z", "Y").to_euler(); sc.collection.objects.link(ob)
w = bpy.data.worlds.new("cielo"); sc.world = w; w.use_nodes = True; N, L = w.node_tree.nodes, w.node_tree.links; bg = next((n for n in N if n.type == "BACKGROUND"), None) or N.new("ShaderNodeBackground"); co = nodo(N, "ShaderNodeTexCoord"); se = nodo(N, "ShaderNodeSeparateXYZ", L, {0: co.outputs["Generated"]}); ce, ho = TE["cielo"]
gr = nodo(N, "ShaderNodeMapRange", L, {0: se.outputs[2], 1: -.02, 2: .50, 3: 0, 4: 1}); po = nodo(N, "ShaderNodeMath", L, {0: gr.outputs[0], 1: .62}, operation="POWER"); mx = nodo(N, "ShaderNodeMix", L, {0: po.outputs[0], 6: (*ho, 1), 7: (*ce, 1)}, data_type="RGBA")
za = nodo(N, "ShaderNodeMath", L, {0: se.outputs[2], 1: .16}, operation="ADD"); dv = nodo(N, "ShaderNodeVectorMath", L, {0: co.outputs["Generated"], "Scale": nodo(N, "ShaderNodeMath", L, {0: 1.0, 1: za.outputs[0]}, operation="DIVIDE").outputs[0]}, operation="SCALE"); nu = nodo(N, "ShaderNodeTexNoise", L, {"Vector": dv.outputs[0], "Scale": .95, "Detail": 12, "Roughness": .56, "Distortion": .35}); nb = nodo(N, "ShaderNodeMapRange", L, {0: nu.outputs[0], 1: .50, 2: .70, 3: 0, 4: .85}); ba = nodo(N, "ShaderNodeMapRange", L, {0: se.outputs[2], 1: .0, 2: .16, 3: .25, 4: 1}); fz = nodo(N, "ShaderNodeMath", L, {0: nb.outputs[0], 1: ba.outputs[0]}, operation="MULTIPLY")
blanco = [min(1, x * .55 + .45 * c) if not TE.get("estrellas") else x * 1.5 for x, c in zip(ho, col)]; m2 = nodo(N, "ShaderNodeMix", L, {0: fz.outputs[0], 6: mx.outputs[2], 7: (*blanco, 1)}, data_type="RGBA"); fin = m2.outputs[2]
if TE.get("estrellas"): vo = nodo(N, "ShaderNodeTexVoronoi", L, {"Vector": co.outputs["Generated"], "Scale": 120}); es = nodo(N, "ShaderNodeMapRange", L, {0: vo.outputs["Distance"], 1: .06, 2: 0, 3: 0, 4: 3}); ad = nodo(N, "ShaderNodeVectorMath", L, {0: fin, 1: es.outputs[0]}, operation="ADD"); fin = ad.outputs[0]
dt = nodo(N, "ShaderNodeVectorMath", L, {0: co.outputs["Generated"], 1: dsol}, operation="DOT_PRODUCT"); hs = nodo(N, "ShaderNodeMapRange", L, {0: dt.outputs["Value"], 1: .82, 2: 1, 3: 0, 4: 1}); hp = nodo(N, "ShaderNodeMath", L, {0: hs.outputs[0], 1: 3.0}, operation="POWER"); hv = nodo(N, "ShaderNodeVectorMath", L, {0: tuple(c * .7 for c in col), "Scale": hp.outputs[0]}, operation="SCALE"); ad = nodo(N, "ShaderNodeVectorMath", L, {0: fin, 1: hv.outputs[0]}, operation="ADD"); L.new(ad.outputs[0], bg.inputs[0]); lp = nodo(N, "ShaderNodeLightPath"); fu = nodo(N, "ShaderNodeMapRange", L, {0: lp.outputs["Is Camera Ray"], 1: 0, 2: 1, 3: TE.get("relleno", .62), 4: 1.0}); L.new(fu.outputs[0], bg.inputs[1])  # el cielo se ve entero pero rellena menos: sombras con cuerpo
# los faroles alumbran de verdad (los más cercanos al jugador, por coste)
fa = sorted((i for i in m.inst if i[0] == "farol"), key=lambda i: (Vector(i[1]) - Vector(m.pos_jugador)).length)[:18]
for n, p, g, e in fa: q = bpy.data.lights.new("farol", "POINT"); q.color = (1, .58, .24); q.energy = 5200 if TE["sol"][2] < 2.7 else 900; q.shadow_soft_size = .6; ob = bpy.data.objects.new("luz_farol", q); ob.location = Vector(p) + Vector((0, 0, 6.6 * e)); sc.collection.objects.link(ob)
# personaje de escala con contorno
def maniqui(p):
    me = bpy.data.materials.new("maniqui"); me.use_nodes = True; b = next(n for n in me.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (.62, .63, .67, 1); b.inputs["Roughness"].default_value = .55
    for c, t in (((0, 0, 3), (2, 1, 2)), ((-1.55, 0, 3), (1, 1, 2)), ((1.55, 0, 3), (1, 1, 2)), ((-.52, .1, 1), (.98, 1, 2)), ((.52, -.1, 1), (.98, 1, 2)), ((0, 0, 4.62), (1.2, 1.2, 1.2))):
        q = kit.Pieza("m", TE); q.caja(c, t, "hueco", .1 if t[0] != 1.2 else .3); g = q.acaba(lambda _: me, ao=0); ob = bpy.data.objects.new("maniqui", g); ob.location = p; sc.collection.objects.link(ob)
maniqui(m.pos_jugador)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.sensor_fit = "VERTICAL"; cam.data.clip_end = 5000; cam.data.clip_start = .2
sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100; sc.eevee.taa_render_samples = o.muestras; sc.eevee.use_raytracing = True; sc.eevee.ray_tracing_options.resolution_scale = "2"; sc.eevee.shadow_pool_size = "1024"; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = TE["exposicion"]; sc.render.image_settings.file_format = "PNG"


def dif(x, r):
    for e in (0, 1):
        r = max(1, int(r)); p = [(0, 0)] * 3; p[e] = (r + 1, r); c = np.cumsum(np.pad(x, p, mode="edge"), e, dtype=np.float64); n = x.shape[e]; x = ((np.take(c, range(2 * r + 1, 2 * r + 1 + n), e) - np.take(c, range(n), e)) / (2 * r + 1)).astype(np.float32)
    return x


def revelar(r):
    im = bpy.data.images.load(r, check_existing=False); b = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(b); bpy.data.images.remove(im); x = b.reshape(H, W, 4)[::-1, :, :3].copy(); k = W / 960; x += .28 * (x - dif(x, 1)); x += .20 * (x - dif(dif(x, 34 * k), 34 * k)); luz = np.clip(x - .80, 0, 1); x += dif(dif(luz, 5 * k), 5 * k) * .5 + dif(dif(luz, 26 * k), 26 * k) * .45
    y = np.clip(x @ np.array([.2126, .7152, .0722], np.float32), 0, 1)[..., None]; f = np.array(TE["cielo"][0], np.float32) + .15; f /= f.mean(); c = np.array(col, np.float32); c /= c.mean(); x = x * (1 + .10 * (f - 1) * (1 - y) ** 2 + .22 * (c - 1) * y); x = y + (x - y) * 1.14; x = np.clip(x, 0, 1); x += .24 * (x * x * (3 - 2 * x) - x); v = np.linspace(-1, 1, H)[:, None] ** 2 * .5 + np.linspace(-1, 1, W)[None] ** 2 * .5; x *= 1 - .22 * v[..., None] ** 1.4
    s = np.ones((H, W, 4), np.float32); s[..., :3] = np.clip(x, 0, 1)[::-1]; im = bpy.data.images.new("s", W, H); im.pixels.foreach_set(s.reshape(-1)); im.filepath_raw = r; im.file_format = "PNG"; im.save()


if o.camara: c = [float(x) for x in o.camara.split(",")]; vistas = [("propia", c[:3], c[3:6], c[6])]
elif "vistas" in spec: vistas = [(v[0], v[1], v[2], v[3]) for v in spec["vistas"]]
mb = mat("banco"); BA = []
for x, y, z, ta, az_ in m.niebla:
    me = bpy.data.meshes.new("banco"); me.from_pydata([(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [], [(0, 1, 2, 3)]); me.uv_layers.new(name="UVMap").data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1]); me.materials.append(mb); ob = bpy.data.objects.new("banco", me); ob.visible_shadow = False; sc.collection.objects.link(ob); BA.append((ob, Vector((x, y, z)), ta, az_))
for n, p, q, f in vistas:
    if o.vistas and n not in o.vistas.split(","): continue
    t = time.time(); cam.matrix_world = Matrix.Translation(p) @ (Vector(q) - Vector(p)).to_track_quat("-Z", "Y").to_matrix().to_4x4(); cam.data.angle = math.radians(f); [setattr(ob, "matrix_world", Matrix.Translation(c) @ cam.matrix_world.to_quaternion().to_matrix().to_4x4() @ Matrix.Diagonal((ta * 1.7, ta * .55, 1, 1))) or setattr(ob, "color", (1, 1, 1, min(1, max(0, ((c - Vector(p)).length - ta * .5) / (ta * 1.2))))) for ob, c, ta, az_ in BA]; sc.render.filepath = os.path.join(o.salida, f"{n}.png"); bpy.ops.render.render(write_still=True); revelar(sc.render.filepath); print(f"VISTA {n} {time.time() - t:.0f} s")
print("HECHO", round(time.time() - t0), "s")
