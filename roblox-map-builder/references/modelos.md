# Modelos sueltos con movimiento

Un archivo `.py` describe el modelo y `scripts/modelo.py` lo renderiza o lo lleva a Roblox.

```bash
blender -b --python-exit-code 1 -P S/scripts/modelo.py -- colibri.py --salida DIR            # demo
blender -b --python-exit-code 1 -P S/scripts/modelo.py -- colibri.py --salida DIR --roblox   # final
lune run S/scripts/modelo_place.luau DIR                                                     # DIR/modelo.rbxl + prueba
```

La demo deja `demo.png`, `demo_lado.png` y `demo_movimiento.png` (las partes en el extremo del gesto). Mira las tres.

## El archivo del modelo

1 unidad = 1 stud, Z arriba y **el frente mira a -Y**. Un personaje mide 5 studs.

```python
NOMBRE = "colibri"
COLORES = {"plumas": ("#139c82", "mate"), "pico": ("#2b2622", "brillante")}  # mate, brillante, metal, neon
SOMBRA = "suave"      # suave, marcada o plana
FACETADO = False      # True para low poly
CONTORNO = 0          # grosor del borde negro; 0.06 se ve bien, 0 lo quita
ALTURA = 4            # a qué altura del suelo se coloca


def cuerpo(p):
    bola(p, (0, 0, 0), (.8, 1.2, .8), "plumas")


PARTES = {"cuerpo": cuerpo}   # una entrada por cada cosa que se mueve por separado
MOVIMIENTO = {
    # "ala_d": {"tipo": "oscila", "eje": (0, 1, 0), "pivote": (.6, 0, .3), "grados": 50, "hz": 9},
    "*": {"tipo": "flota", "alto": .35, "hz": .8},   # "*" mueve el modelo entero
}
```

Formas disponibles, sin importar nada:
- `bola(p, centro, radios, papel, giro=(0,0,0), corte=3)`: elipsoide. `corte=2` para low poly.
- `lamina(p, contorno, z, grosor, papel)`: forma plana vista desde arriba (alas, hojas, aletas). `contorno` es una lista de `(x, y)`.
- Las del kit: `p.caja`, `p.tubo` (patas, pico, cola), `p.revol` (todo lo redondo alrededor de Z) y `p.prisma`.

Movimientos: `oscila` (gira de un lado a otro: `eje`, `pivote`, `grados`, `hz`), `gira` (vueltas: `eje`, `pivote`, `hz`) y `flota` (sube y baja: `alto`, `hz`). En la parte reflejada (ala izquierda) pon `grados` en negativo.

## En Roblox

No sube nada a la cuenta: el servidor monta las mallas con `EditableMesh` y un `LocalScript` las mueve. En un juego publicado hay que activar «Allow Mesh / Image APIs» en Experience Settings → Security.

Para meterlo en un juego propio, copia del lugar generado `ServerStorage/Modelo`, `ServerScriptService/Montar` y `StarterPlayerScripts/Animar`.

**Comprobado:** Blender y la prueba con Lune. **Sin comprobar en Studio**: dilo al entregar.

Interacción, partículas y sonido no salen de estos scripts: escríbelos en Luau encima, o usa `roblox-vfx-creator` para efectos.
