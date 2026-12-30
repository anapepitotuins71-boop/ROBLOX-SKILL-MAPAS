"""Modelos sueltos con movimiento (ver references/modelos.md). 1 unidad = 1 stud, Z arriba, frente a -Y.
  blender -b --python-exit-code 1 -P modelo.py -- MODELO.py --salida DIR             demo: tres imágenes
  blender -b --python-exit-code 1 -P modelo.py -- MODELO.py --salida DIR --roblox    además, datos para Roblox"""
import sys, os, math, json, base64, shutil, argparse, runpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector, Euler
import kit as K

T = math.tau
LIM = 5000                       # triángulos por malla
RBX = lambda v: (v[0], v[2], -v[1])
SOMBRAS = dict(suave=(18, .70), marcada=(24, .42), plana=(0, 1))
ROBLOX = dict(mate="SmoothPlastic", brillante="SmoothPlastic", metal="Metal", neon="Neon", contorno="SmoothPlastic")


def bola(p, centro, radios, papel, giro=(0, 0, 0), corte=3):
    M = Matrix.Translation(centro) @ Euler([math.radians(a) for a in giro]).to_matrix().to_4x4() @ Matrix.Diagonal((*radios, 1))
    i = p.m(papel); r = bmesh.ops.create_icosphere(p.bm, subdivisions=corte, radius=1, matrix=M)
    for f in {f for v in r["verts"] for f in v.link_faces}: f.material_index = i


def lamina(p, contorno, z, grosor, papel):
    i = p.m(papel)
    a = [p.bm.verts.new((x, y, z - grosor / 2)) for x, y in contorno]; b = [p.bm.verts.new((x, y, z + grosor / 2)) for x, y in contorno]
    caras = [p._cara(a, i), p._cara(b[::-1], i)] + [p._cara([a[(k + 1) % len(a)], a[k], b[k], b[(k + 1) % len(a)]], i) for k in range(len(a))]
    bmesh.ops.recalc_face_normals(p.bm, faces=[f for f in caras if f])


def lineal(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= .04 else ((x + .055) / 1.055) ** 2.4 for x in c]


def material(nombre, COL, MATS):
    if nombre in MATS: return MATS[nombre]
    m = MATS[nombre] = bpy.data.materials.new(nombre); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links; b = N["Principled BSDF"]
    color, acabado = COL[nombre]
    at = N.new("ShaderNodeVertexColor"); at.layer_name = "sombra"
    mu = N.new("ShaderNodeVectorMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = lineal(color); L.new(at.outputs[0], mu.inputs[0]); L.new(mu.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = dict(mate=.75, brillante=.22, metal=.32, neon=.5, contorno=1)[acabado]
    b.inputs["Metallic"].default_value = 1.0 if acabado == "metal" else 0.0
    if acabado == "neon": b.inputs["Emission Color"].default_value = (*lineal(color), 1); b.inputs["Emission Strength"].default_value = 3
    if acabado == "contorno": b.inputs["Specular IOR Level"].default_value = 0; m.use_backface_culling = True
    return m


def construye(D):
    """Devuelve {parte: [mallas]}."""
    COL = dict(D["COLORES"]); COL["contorno"] = ("#0b0a0e", "contorno"); MATS = {}
    for n in COL: K.LOSETA.setdefault(n, 4)
    rayos, luz = SOMBRAS[D.get("SOMBRA", "suave")]; liso = 1 if D.get("FACETADO") else 55
    tema = {"papeles": {}}; partes = {}
    for nombre, f in D["PARTES"].items():
        p = K.Pieza(nombre, tema); f(p)
        faltan = [t for t in p.mats if t not in COL]
        if faltan: raise SystemExit(f"Faltan colores en COLORES: {faltan}")
        borde = None
        if D.get("CONTORNO"):
            b = K.Pieza(nombre + "_borde", tema); me = bpy.data.meshes.new("tmp"); p.bm.to_mesh(me); b.bm.from_mesh(me); bpy.data.meshes.remove(me)
            b.bm.normal_update()
            for v, n in [(v, v.normal.copy()) for v in b.bm.verts]: v.co += n * D["CONTORNO"]
            i = b.m("contorno")
            for face in b.bm.faces: face.material_index = i
            bmesh.ops.reverse_faces(b.bm, faces=b.bm.faces[:])
            borde = b.acaba(lambda t: material(t, COL, MATS), ao=0, liso=liso, suelo=False)
        partes[nombre] = [p.acaba(lambda t: material(t, COL, MATS), ao=rayos, alcance=2.5, luz=luz, liso=liso, suelo=False)] + ([borde] if borde else [])
    return partes, COL


def mueve(mov, fase):
    """Matriz de un movimiento; fase en vueltas (0.25 = extremo)."""
    if not mov: return Matrix()
    if mov["tipo"] == "flota": return Matrix.Translation((0, 0, mov["alto"] * math.sin(fase * T)))
    piv = Vector(mov.get("pivote", (0, 0, 0)))
    ang = fase * T if mov["tipo"] == "gira" else math.radians(mov["grados"]) * math.sin(fase * T)
    return Matrix.Translation(piv) @ Matrix.Rotation(ang, 4, Vector(mov["eje"]).normalized()) @ Matrix.Translation(-piv)


def renders(D, partes, salida):
    esc = bpy.context.scene; objs = {}
    for n, mallas in partes.items():
        objs[n] = [bpy.data.objects.new(f"{n}{k}", me) for k, me in enumerate(mallas)]
        for o in objs[n]: esc.collection.objects.link(o)
    P = [Vector(v.co) for mallas in partes.values() for me in mallas for v in me.vertices]
    lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)]); c = (lo + hi) / 2; R = max((p - c).length for p in P)
    mundo = bpy.data.worlds.new("w"); esc.world = mundo; mundo.use_nodes = True; f = mundo.node_tree.nodes["Background"]; f.inputs[0].default_value = (.22, .27, .36, 1); f.inputs[1].default_value = 1.0
    for energia, rot in ((3.2, (48, 0, -35)), (.8, (70, 0, 120))):
        s = bpy.data.lights.new("sol", "SUN"); s.energy = energia; s.angle = math.radians(8); o = bpy.data.objects.new("sol", s); o.rotation_euler = [math.radians(a) for a in rot]; esc.collection.objects.link(o)
    bpy.ops.mesh.primitive_plane_add(size=R * 40, location=(c.x, c.y, lo.z - R * .5)); suelo = bpy.data.materials.new("suelo"); suelo.use_nodes = True; suelo.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.16, .18, .22, 1); bpy.context.object.data.materials.append(suelo)
    cam = bpy.data.cameras.new("c"); cam.lens = 65; co = bpy.data.objects.new("c", cam); esc.collection.objects.link(co); esc.camera = co
    esc.render.engine = "BLENDER_EEVEE"; esc.render.resolution_x, esc.render.resolution_y = 900, 700; esc.eevee.taa_render_samples = 32; esc.view_settings.view_transform = "Standard"
    mov = D.get("MOVIMIENTO", {})
    for archivo, direccion, fase in (("demo", (.6, -1, .4), 0), ("demo_lado", (1, -.05, .12), 0), ("demo_movimiento", (.6, -1, .4), .25)):
        for n, lista in objs.items():
            M = mueve(mov.get(n), fase)
            for o in lista: o.matrix_world = M
        d = Vector(direccion).normalized(); co.location = c + d * R * 4.6; co.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        esc.render.filepath = os.path.join(salida, archivo + ".png"); bpy.ops.render.render(write_still=True)


def lua(v):
    if isinstance(v, bool): return "true" if v else "false"
    if isinstance(v, str): return json.dumps(v)
    if isinstance(v, (int, float, np.floating, np.integer)): return f"{float(v):.4f}".rstrip("0").rstrip(".")
    if isinstance(v, dict): return "{" + ",".join(f"[{json.dumps(k)}]={lua(x)}" for k, x in v.items()) + "}"
    return "{" + ",".join(lua(x) for x in v) + "}"


def mov_rbx(m):
    out = dict(m)
    for k in ("eje", "pivote"):
        if k in out: out[k] = list(RBX(out[k]))
    return out


def exporta(D, partes, COL, salida):
    lista, plano_partes = [], {}
    for nombre, mallas in partes.items():
        claves = []
        for j, me in enumerate(mallas):
            me.calc_loop_triangles()
            sombra = me.color_attributes["sombra"].data; normales = [tuple(c.vector) for c in me.corner_normals]; co = np.array([v.co[:] for v in me.vertices])
            for i, tex in enumerate(me["texturas"].split(",")):
                tris = [t for t in me.loop_triangles if t.material_index == i]
                color, acabado = COL[tex]; rgb = np.array([int(color[k:k + 2], 16) / 255 for k in (1, 3, 5)])
                for k0 in range(0, len(tris), LIM):
                    ids, vs, F = {}, [], []
                    for t in tris[k0:k0 + LIM]:
                        f = []
                        for v, l in zip(t.vertices, t.loops):
                            c = (v, *(round(x * 5) for x in normales[l]))
                            if c not in ids: ids[c] = len(vs); vs.append(v)
                            f.append(ids[c])
                        if len(set(f)) == 3: F.append(f)
                    if not F: continue
                    R = np.array([RBX(p) for p in co[vs]]); lo, hi = R.min(0), R.max(0); tam = np.maximum(hi - lo, .05)
                    k = np.array([1.0 if acabado == "neon" else sombra[v].color[0] ** .6 for v in vs])
                    b = np.empty((len(vs), 9), np.uint8); b[:, :6] = np.round((R - lo) / tam * 65535).astype("<u2").view(np.uint8).reshape(-1, 6); b[:, 6:] = np.round(np.clip(rgb * k[:, None], 0, 1) * 255)
                    clave = f"{nombre}__{j}_{tex}_{k0 // LIM}"; claves.append(clave)
                    lista.append(dict(k=clave, mat=ROBLOX[acabado], brillo=.25 if acabado == "brillante" else 0, lo=lo, tam=tam, nv=len(vs), nt=len(F),
                                      v=base64.b64encode(b.tobytes()).decode(), t=base64.b64encode(np.array(F, "<u2").tobytes()).decode()))
        mov = D.get("MOVIMIENTO", {}).get(nombre)
        plano_partes[nombre] = dict(mallas=claves, **({"mov": mov_rbx(mov)} if mov else {}))
    d = os.path.join(salida, "roblox"); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    grupo, largo, n = [], 0, 0
    for q in lista + [None]:
        t = lua(q) if q else None
        if grupo and (q is None or largo + len(t) > 185000):
            n += 1; open(os.path.join(d, f"Mallas{n:02d}.luau"), "w").write("return {\n" + ",\n".join(grupo) + "\n}\n"); grupo, largo = [], 0
        if q: grupo.append(t); largo += len(t)
    todo = D.get("MOVIMIENTO", {}).get("*")
    plano = dict(nombre=D["NOMBRE"], altura=D.get("ALTURA", 4), partes=plano_partes, mallas=len(lista), **({"todo": mov_rbx(todo)} if todo else {}))
    open(os.path.join(d, "Plano.luau"), "w").write("return " + lua(plano) + "\n")
    print(f"ROBLOX {len(lista)} mallas, {sum(q['nt'] for q in lista):,} triángulos, {len(partes)} partes")


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("modelo"); a.add_argument("--salida", required=True); a.add_argument("--roblox", action="store_true")
    o = a.parse_args(sys.argv[sys.argv.index("--") + 1:])
    salida = os.path.abspath(o.salida); os.makedirs(salida, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    D = runpy.run_path(os.path.abspath(o.modelo), init_globals=dict(bola=bola, lamina=lamina, math=math))
    partes, COL = construye(D)
    renders(D, partes, salida)
    if o.roblox: exporta(D, partes, COL, salida)
    print("HECHO", salida)
