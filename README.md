# ROBLOX SKILL MAPAS

Skill para Claude Code, Codex y Antigravity que construye mapas completos para Roblox **solo con Blender**, sin servicios de pago. Funciona aunque el prompt sea pobre: decide composición, tema, luz y detalle.

![Mapa de ejemplo: cañón con cerezos](imagenes/canon_cerezos.jpg)

*Render en Blender de la composición `canon` con el tema `cerezos`.*

## Qué hace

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
- **Falta verlo dentro de Roblox Studio y en un móvil.** En Roblox se verá algo más simple que en Blender.

Para los efectos y peleas está [ROBLOX SKILL VFX](https://github.com/anapepitotuins71-boop/ROBLOX-SKILL-VFX).

## Licencia

[MIT](LICENSE): puedes usarla, cambiarla y compartirla, también en proyectos comerciales, si conservas el aviso de licencia.
