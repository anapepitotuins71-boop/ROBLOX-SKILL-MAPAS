# ROBLOX SKILL MAPAS

Skill para Claude Code, Codex y Antigravity que construye mapas completos para Roblox **solo con Blender**, sin servicios de pago. También hace modelos sueltos con movimiento. Si el encargo es pobre, pregunta el diseño, enseña una demo y después construye el original.

![Mapa de ejemplo: cañón con cerezos](imagenes/canon_cerezos.jpg)

*Render en Blender de la composición `canon` con el tema `cerezos`.*

## Cómo trabaja con un encargo corto

1. Pides «hazme un colibrí para Roblox».
2. Pregunta estilo, volumen y sombras, movimiento y para qué lo quieres.
3. Te avisa de que va a hacer una demo, no el original, y la hace.
4. Recoge tus cambios y, cuando te gusta, construye el final.

![Colibrí de demo: en reposo y con las alas arriba](imagenes/colibri.jpg)

*El ejemplo [`ejemplos/colibri.py`](ejemplos/colibri.py), renderizado en Blender.*

## Qué hace

- **Modelos con movimiento** (oscilar, girar, flotar), con sombras suaves, marcadas, planas o con contorno. Se montan en Roblox sin subir nada a tu cuenta.

- **Cinco composiciones**: `canon`, `isla`, `pueblo`, `templo` y `arena`.
- **Ocho temas**: `cerezos`, `medieval`, `desierto`, `nieve`, `volcan`, `selva`, `otono` y `noche`.
- **Texturas propias** generadas con código, sin imágenes de terceros.
- **Luz, niebla, agua y colisiones**.
- **Entrega** las mallas en GLB, las texturas y el módulo Luau que monta el mapa en Roblox.
- **Parte de una imagen o un vídeo** para replicar un lugar.

## Instalar

```bash
git clone https://github.com/anapepitotuins71-boop/ROBLOX-SKILL-MAPAS.git
cd ROBLOX-SKILL-MAPAS
./instalar.sh
```

Enlaza la skill en Claude Code (`~/.claude/skills`), Codex (`~/.agents/skills`) y Antigravity (`~/.gemini/config/skills`). Si ya hay una carpeta con ese nombre, no la toca y avisa.

Hace falta Blender 5.x, Python 3 con `numpy` y `Pillow` y, para probar el código de Roblox, [`lune`](https://lune-org.github.io/docs).

## Usar

Pídelo con tus palabras: «hazme un castillo flotante», «un pueblo japonés de noche», «una arena de PvP en el desierto». En Codex, nombra la skill; si su zona protegida bloquea Blender, dale permiso cuando lo pida.

## Qué está comprobado

- Los renders, en Blender 5.3.
- El código Luau, fuera de Studio, con las clases reales de Roblox (`probar.luau`).
- Los modelos con movimiento, con una prueba simulada en Lune (`modelo_place.luau`).
- **Falta verlo dentro de Roblox Studio y en un móvil.** En Roblox se verá algo más simple que en Blender.

Para los efectos y peleas está [ROBLOX SKILL VFX](https://github.com/anapepitotuins71-boop/ROBLOX-SKILL-VFX).

## Licencia

[MIT](LICENSE): puedes usarla, cambiarla y compartirla, también en proyectos comerciales, si conservas el aviso de licencia.
