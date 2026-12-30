---
name: roblox-map-builder
description: Construye mapas y escenarios completos para Roblox usando solo Blender (gratis, sin servicios de pago), con composición, texturas PBR propias, luz y detalles de nivel profesional aunque el prompt sea pobre, y también replica un lugar a partir de una imagen o un vídeo. Úsala siempre que se pida un mapa, escenario, mundo, isla, castillo, ciudad, pueblo, templo, arena, lobby, puente, paisaje o entorno para Roblox, o "hazme un sitio como el de esta foto", aunque no se diga la palabra mapa. También crea modelos sueltos con movimiento (un animal, un objeto, una mascota: «hazme un colibrí para Roblox»). Si el encargo es pobre, pregunta el diseño y enseña una demo antes del modelo final. Entrega renders de control, las mallas en GLB, las texturas y el módulo Luau que lo monta con colisiones e iluminación.
---

# Constructor de mapas para Roblox (solo Blender)

Un `mapa.json` se renderiza en Blender y se monta en Roblox con las mismas piezas, posiciones y luz.

`S` es la carpeta de esta skill. Hacen falta `blender` 5.x, `python3` con numpy y Pillow y, para la prueba final, `lune`.

**Carpeta de trabajo:** dentro del proyecto o del directorio personal, nunca `/tmp` (Blender en Flatpak no lo ve).

## Reglas para no perder calidad, uses el agente que uses

Valen igual para Claude, Codex y Antigravity:
- **Usa los scripts tal cual están.** No los reescribas de memoria ni hagas una «versión simplificada»: ahí es donde se pierden materiales, biseles y detalle. Si falta algo, amplíalos.
- **Lee el archivo de `references/` que toque antes de cambiar nada**, entero.
- **No sustituyas Blender** por piezas sueltas de Roblox, imágenes de internet ni generadores de pago.
- **Si tu zona protegida bloquea Blender** (en Codex sale «Sistema de ficheros de sólo lectura» u `open(O_TMPFILE)`), pide permiso para ejecutar ese comando fuera de ella. No sigas sin render.
- Haz como mínimo dos vueltas de mirar y corregir, y enseña los renders.

## 0. Encargo pobre: preguntar, demo y final

Vale para mapas y para modelos sueltos. Lee `references/preguntas.md`.

1. **Ronda 1:** pregunta el estilo, el volumen y las sombras, el movimiento o el uso, y para qué o dónde. Solo lo que no hayan dicho.
2. **Demo, sin pedir permiso:** di «Ok, te haré la demo y dime qué cambios quieres. Es una demo básica, no es el original» y hazla en el mismo turno.
3. **Ronda 2:** recoge los cambios y ofrece afinar colores, forma, animaciones y lo demás.
4. **Final:** cuando le guste, constrúyelo con todo lo que pidió.

Si dicen «decide tú» o «hazlo ya», no preguntes: decide y constrúyelo.

## Modelos sueltos con movimiento

Para un animal, objeto o mascota no uses las composiciones: escribe el archivo del modelo y usa `scripts/modelo.py`, tanto para la demo como para el final. Lee `references/modelos.md`.

## 1. Dirigir: convertir un prompt pobre en un mapa

Con las respuestas (o con «decide tú»), elige y dilo en una línea.

| Si suena a… | composicion |
|---|---|
| puente, río, cañón, palacio, aventura, vistas, fantasía | `canon` |
| cielo, flotante, islas, castillo, magia, obby | `isla` |
| pueblo, ciudad, aldea, RPG, lobby, plaza, rol | `pueblo` |
| templo, ruinas, escaleras, jefe final, misterio | `templo` |
| arena, PvP, pelea, coliseo, torneo | `arena` |
| nada claro | `canon` |

`tema`: `cerezos medieval desierto nieve volcan selva otono noche`. Cambia materiales, tejados, árboles, luz, agua y niebla. Combina con cualquier composición.

```json
{ "nombre": "valle", "composicion": "canon", "tema": "cerezos", "semilla": 7 }
```

**Niebla baja:** cada composición lleva bancos de niebla que separan los planos. `"bancos": 0` los quita y `2` los dobla.

Para retocar: `bancos`, `colores`, `papeles`, `sol`, `cielo`, `niebla`, `agua`, `exposicion`, `cubierta`, `arbol`, `anadir`, `quitar` y `vistas`. Todo está en `references/piezas.md`, junto con cómo crear una composición o una pieza nueva. Si lo pedido no encaja en ninguna (una nave, un instituto, un pueblo japonés), **escribe una composición y las piezas que falten**; no fuerces una que no pega.

**Lo que hace que un mapa parezca profesional** (las composiciones ya lo cumplen):
1. Un punto focal claro y un camino que lleva la vista hasta él.
2. Primer plano, plano medio y fondo, separados por niebla con el color del cielo.
3. Escala: algo del tamaño del jugador junto a algo enorme.
4. Silueta con alturas distintas. Si las cimas forman una línea recta, rómpela.
5. Repetición con variación de giro, tamaño y pieza.
6. Desgaste y detalle pequeño donde el jugador se acerca: juntas, hierba, cajas, pétalos, faroles.
7. Sol a 20-50°, nunca vertical, que deje sombras largas y con forma.

## 2. Mirar antes de dar nada por bueno

```bash
blender -b --python-exit-code 1 -P S/scripts/mapa.py -- mapa.json --salida DIR --vistas jugador,aerea --ancho 800
```

Hay cuatro vistas: `jugador`, `lateral`, `aerea` y `detalle`. **Abre las imágenes y míralas de verdad.** La del jugador manda: es la que se verá en el juego. Si no puedes ver imágenes, dilo y pide que alguien las revise.

Busca y corrige, al menos dos vueltas:
- piezas que flotan, se cruzan o quedan medio enterradas;
- algo que tapa la cámara o el camino;
- caras negras o lisas a la vista, y texturas que se repiten o están a mala escala (una piedra ronda 1-2 studs);
- zonas vacías junto al camino;
- niebla que se come el punto focal, o blancos quemados;
- luz sin sombras claras.

## 3. Partir de una imagen o un vídeo

```bash
python3 S/scripts/pegar.py --salida DIR            # lo que haya en el portapapeles
python3 S/scripts/pegar.py ARCHIVO --salida DIR    # un archivo que te ha dado
```

Lee el portapapeles **solo cuando te lo pidan**. Deja un `borrador.json` con cielo, niebla y colores medidos, y las zonas ampliadas para mirar. Elige composición y tema, y diseña encima.

### Replicar con detalle

Sigue `references/replica.md`: inventario de detalles, cámara igualada, comparación medida y otra vuelta. No prometas el 100 %: entrega la medida y lo que no coincide.

Si el lugar es obra de otro (un juego, una película, el mapa de otro creador), aprende su composición, luz y escala, y construye un sitio **original**. Dilo al principio.

## 4. Materiales

Las texturas las genera `scripts/texturas.py` sin costuras ni imágenes de terceros. Lee `references/materiales.md` antes de tocarlas o si algo «se ve de plástico».

## 5. Llevarlo a Roblox

```bash
blender -b --python-exit-code 1 -P S/scripts/mapa.py -- mapa.json --salida DIR --tex 1024 --exportar --sin_render
lune run S/scripts/probar.luau DIR
```

Salen `kit.glb` (cada malla con menos de 20.000 triángulos, UV y oclusión por vértice), `Mapa.luau` (posiciones, choques y luz) y `texturas/`. `probar.luau` lo monta entero con las clases reales de Roblox y tiene que acabar en `BIEN`.

Para que entre en el juego hay que subir recursos a la cuenta de la persona. **Son permanentes: pide permiso** diciendo cuántos archivos son y de qué cuenta. Dos caminos:
- **A mano, sin conectores:** en Studio, Import 3D → `kit.glb`, y las texturas desde el Asset Manager.
- **Con el conector de Roblox:** sigue su skill `rbx-import-asset`.

Después, una vez, en modo Edit:

```lua
require(Montador).montar(require(Mapa), {
	kit = game.ServerStorage.kit, -- lo importado; el tamaño se corrige solo
	texturas = { sillar = { color = "rbxassetid://…", normal = "…", rugosidad = "…", metal = "…" } }, -- opcional
})
```

Sin `texturas` usa los materiales de Roblox más parecidos: sirve para probar con el kit nada más.

Comprueba en Studio: que ninguna pieza esté girada o en espejo (la importación puede hacerlo), que se puede recorrer el camino entero, que las mallas del suelo y las rocas tengan `CollisionFidelity = PreciseConvexDecomposition`, y los fotogramas en móvil. Las piezas con etiqueta `Detalle` y atributo `Nivel` (2 o 3) se pueden ocultar en calidad baja.

Respeta las normas del proyecto (`AGENTS.md`, `CLAUDE.md`) sobre quién puede tocar Studio y qué carpetas.

## Al entregar

Di qué composición y tema elegiste, enseña los renders, da triángulos y número de piezas, y separa lo comprobado (Blender, prueba con Lune) de lo que no (Studio, móvil).
