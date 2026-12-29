"""Pasa el mapa a Roblox: kit.glb (una malla por pieza y material, menos de 20.000 triángulos) y Mapa.luau (dónde va cada pieza)."""
import os, json, math, struct
import bpy, bmesh
from mathutils import Vector

LIM = 19500
V = lambda p: (p[0], p[2], -p[1])
N = lambda v, d=3: (("%.*f" % (d, v)).rstrip("0").rstrip(".") or "0").replace("-0", "0") if abs(v) < 10 ** -d else ("%.*f" % (d, v)).rstrip("0").rstrip(".") if d else str(round(v))
DETALLE = dict(mata=3, petalos=3, cajas=2, bandera=2)  # se pueden ocultar en móviles modestos
PRECISA = ("suelo", "pena", "frente", "lado", "monte", "flanco", "cierre", "cerro", "roca", "pista", "plaza", "grada")  # su forma real se pisa


def lua(v):
    if v is None: return "nil"
    if isinstance(v, bool): return "true" if v else "false"
    if isinstance(v, (int, float)): return N(v)
    if isinstance(v, str): return json.dumps(v, ensure_ascii=False)
    if isinstance(v, dict): return "{ " + ", ".join(f"[{json.dumps(k)}] = {lua(x)}" for k, x in v.items()) + " }"
    return "{ " + ", ".join(map(lua, v)) + " }"


def trozos(me, i):
    """Triángulos de un material, partidos por zonas si pasan del límite."""
    me.calc_loop_triangles(); t = [q for q in me.loop_triangles if q.material_index == i]; pend, sal = [t], []
    while pend:
        q = pend.pop()
        if len(q) <= LIM: sal.append(q); continue
        c = [sum((me.vertices[v].co for v in x.vertices), Vector()) / 3 for x in q]; e = max(range(3), key=lambda k: max(p[k] for p in c) - min(p[k] for p in c)); o = sorted(range(len(q)), key=lambda k: c[k][e]); m = len(o) // 2; pend += [[q[k] for k in o[:m]], [q[k] for k in o[m:]]]
    return [x for x in sal if x]


def exportar(m, spec, TE, d, vistas):
    esc = bpy.data.scenes.new("export"); piezas = {}; total = 0
    for n, me in m.mallas.items():
        uv, col, nor = me.uv_layers[0].data, me.color_attributes["sombra"].data, [tuple(c.vector) for c in me.corner_normals]; partes = []
        for i, t in enumerate(me["texturas"].split(",")):
            for k, tr in enumerate(trozos(me, i)):
                ids = {}; vs, fs, us, cs, ns = [], [], [], [], []
                for q in tr:
                    f = []
                    for v, l in zip(q.vertices, q.loops):
                        c = (v, *(round(x, 5) for x in uv[l].uv), *(round(x, 3) for x in nor[l]))
                        if c not in ids: ids[c] = len(vs); vs.append(tuple(me.vertices[v].co)); us.append(tuple(uv[l].uv)); cs.append(tuple(col[v].color)); ns.append(nor[l])
                        f.append(ids[c])
                    if len(set(f)) == 3: fs.append(f)
                lo, hi = [min(v[e] for v in vs) for e in range(3)], [max(v[e] for v in vs) for e in range(3)]; ce = [(a + b) / 2 for a, b in zip(lo, hi)]; g = bpy.data.meshes.new("x"); g.from_pydata([[a - b for a, b in zip(v, ce)] for v in vs], [], fs); L = g.uv_layers.new(name="UVMap"); C = g.color_attributes.new("sombra", "BYTE_COLOR", "POINT")
                for l in g.loops: L.data[l.index].uv = us[l.vertex_index]
                for j, c in enumerate(cs): C.data[j].color_srgb = (*c[:3], 1)  # Roblox multiplica el color tal cual
                g.shade_smooth(); g.normals_split_custom_set_from_vertices(ns); nom = f"{n}__{t}__{k}"; ob = bpy.data.objects.new(nom, g); g.name = nom; esc.collection.objects.link(ob); total += len(fs)
                partes.append([nom, t, *V(ce), *(max(.05, abs(x)) for x in V([b - a for a, b in zip(lo, hi)])), len(fs)])
        ch = list(me["choque"]); piezas[n] = dict(partes=partes, choque=[[*V(ch[k:k + 3]), ch[k + 3], ch[k + 5], ch[k + 4], ch[k + 6]] for k in range(0, len(ch), 7)])
    r = os.path.join(d, "kit.glb"); bpy.context.window.scene = esc if bpy.context.window else None; pr = bpy.ops.export_scene.gltf.get_rna_type().properties; op = dict(filepath=r, export_format="GLB", use_active_scene=True, export_materials="NONE", export_yup=True, export_apply=False, export_animations=False)
    if "export_vertex_color" in pr: op["export_vertex_color"] = "ACTIVE" if "NAME" not in [e.identifier for e in pr["export_vertex_color"].enum_items] else "NAME"
    if "export_vertex_color_name" in pr: op["export_vertex_color_name"] = "sombra"
    with bpy.context.temp_override(scene=esc, view_layer=esc.view_layers[0]): bpy.ops.export_scene.gltf(**{k: v for k, v in op.items() if k in pr})
    b = open(r, "rb").read(); j = json.loads(b[20:20 + struct.unpack("<I", b[12:16])[0]]); at = [p["attributes"] for q in j["meshes"] for p in q["primitives"]]; nm = sum(len(p["partes"]) for p in piezas.values())
    if len(j["meshes"]) != nm: raise SystemExit(f"El GLB tiene {len(j['meshes'])} mallas y se esperaban {nm}")
    for a in ("TEXCOORD_0", "COLOR_0", "NORMAL"):
        f = sum(a not in x for x in at)
        if f: raise SystemExit(f"Faltan datos {a} en {f} mallas del GLB")
    usadas = {i[0] for i in m.inst}; tex = sorted({p[1] for n in usadas for p in piezas[n]["partes"]}); el, az = TE["sol"][0], TE["sol"][1]; s = lambda c: [min(1, x) if x < 0 else (12.92 * x if x <= .0031308 else 1.055 * min(1, x) ** (1 / 2.4) - .055) for x in c]
    dsol = V((math.sin(math.radians(az)) * math.cos(math.radians(el)), math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
    L = ["-- Generado por la skill roblox-map-builder. No editar a mano: cambia mapa.json y vuelve a exportar.", "return {", f"\tnombre = {lua(spec.get('nombre', spec.get('composicion', 'canon') + '_' + spec.get('tema', 'cerezos')))},", f"\tluz = {{ sol = {lua(list(dsol))}, colorSol = {lua(s(TE['sol'][3]))}, fuerzaSol = {N(TE['sol'][2])}, cielo = {lua(s(TE['cielo'][0]))}, horizonte = {lua(s(TE['cielo'][1]))}, niebla = {lua(s(TE['niebla'][0]))}, densidad = {N(TE['niebla'][1], 5)}, exposicion = {N(TE['exposicion'])}, noche = {lua(bool(TE.get('estrellas')))} }},",
         f"\tagua = {lua(dict(nivel=m.nivel_agua, color=s(TE['agua'][0]), lava=TE['agua'][1] > 1) if m.nivel_agua is not None else False)},", f"\tinicio = {lua(V(m.pos_jugador))},", f"\tbancos = {lua([[*V(b[:3]), b[3]] for b in m.niebla])},", f"\ttexturas = {lua(tex)},", f"\tvistas = {lua([[v[0], *V(v[1]), *V(v[2]), v[3]] for v in vistas])},", "\t-- partes: malla, textura, centro x y z, tamaño x y z, triángulos · choque: centro, tamaño, giro", "\tpiezas = {"]
    for n in sorted(usadas): q = piezas[n]; L.append(f"\t\t{n} = {{ detalle = {DETALLE.get(n, 0)}, precisa = {lua(n.startswith(PRECISA))}, partes = {lua(q['partes'])}, choque = {lua(q['choque'])} }},")
    L += ["\t},", "\t-- pieza, x, y, z, giro, escala", "\tcolocadas = {"] + [f"\t\t{{ {lua(n)}, {', '.join(N(x) for x in V(p))}, {N(g % 360, 2)}, {N(e)} }}," for n, p, g, e in m.inst] + ["\t},", "}"]; t = "\n".join(L) + "\n"; open(os.path.join(d, "Mapa.luau"), "w").write(t)
    print(f"EXPORTADO kit.glb {len(b) / 1e6:.1f} MB, {nm} mallas, {total:,} triángulos únicos; Mapa.luau {len(t):,} caracteres; texturas: {', '.join(tex)}")
    if len(t) > 199000: print("AVISO: Mapa.luau pasa de 199.000 caracteres")
    bpy.data.scenes.remove(esc)
