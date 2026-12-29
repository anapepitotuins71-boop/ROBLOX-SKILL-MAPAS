# Piezas, temas y composiciones

1 unidad = 1 stud, Z arriba, personaje de 5 studs. El frente de edificios y muros mira a **−Y**. `giro` en grados.

## Cambios desde `mapa.json`
| Campo | Ejemplo |
|---|---|
| `colores` | `{"sillar": ["#claro", "#oscuro", "#suciedad"]}`: cambia la textura entera, no la tiñe |
| `papeles` | `{"muro": "ladrillo", "remate": "hierro", "tejado": "teja", "talla": "marmol"}` |
| `cubierta` / `arbol` | `cebolla cono escalonada` / `cerezo roble palmera abeto seco` |
| `sol` | `[elevación, azimut, fuerza, [r,g,b]]`; azimut 0 = +Y, 90 = +X |
| `cielo` | `[[cenit rgb], [horizonte rgb]]` en lineal |
| `niebla` | `[[rgb], densidad]`; 0.0006 limpia, 0.0015 muy densa |
| `agua` | `[[rgb], rugosidad]`; más de 1 = lava con esa emisión |
| `pomos` | `false` quita las bolas de las barandillas |
| `relleno` | Luz del cielo en las sombras (0.62) |
| `anadir` / `quitar` | `[["torre_o", x, y, z, giro, escala]]` / `["bandera"]` |
| `vistas` | `[["entrada", [cámara], [objetivo], fov]]` |

Texturas: `sillar losa marmol roca teja oro madera tierra hierba arena nieve corteza ladrillo enlucido hierro lava cristal hojas musgo hormigon asfalto baldosa adoquin hielo mosaico bambu`. Cualquiera vale para un papel: `{"papeles": {"suelo": "adoquin"}}`.

`m.bancos(n, (x0, y0, x1, y1), z, tamaño)` añade niebla baja en una composición nueva.

## Piezas de `scripts/kit.py`
`torre(r, h)` · `puente(L, ancho, flecha)` · `balaustrada` · `arqueria(vanos, ancho, alto, fondo, pisos)` + `tapa` · `muralla(L, h)` · `portico(w, h)` · `casa(w, f, h, pisos)` · `escalera(w, n)` · `columna(h)` · `fuente(r)` · `farol` · `maceta` · `bandera` · `cajas` · `arbol(tipo, h)` · `mata` · `roca(r)` · `acantilado(L, h, prof)` · `terreno(R, fn)` · `pena(R, h)` · `cascada(w, h)`.

Las herramientas para piezas nuevas son métodos de `Pieza`: `caja` (con bisel), `revol` (torno: cúpulas, columnas, jarrones), `prisma` (perfil extruido), `arco` (muro con hueco), `tubo` (ramas, mástiles), `copas` (follaje) y `solido` (caja de choque). Reglas: bisel en todo canto visible, moldura donde cambia el plano, hueco con fondo oscuro y marco, y un `solido` por cada cosa contra la que se choca.

```python
m.pieza("pozo", lambda p: (p.revol([(3, 0), (3, 3), (2.4, 3), (2.4, .5), (0, .5)], "talla", 24, cierra=False), p.solido((0, 0, 1.5), (6, 6, 3))))
m.pon("pozo", (12, -4, 0), 30, 1.0)
```

## Composición nueva
Función `nombre(m, r, o)` en `scripts/composiciones.py`, registrada en `COMPOSICIONES`: coloca piezas con `m.pon`, define `m.jugador((x, y, z))` y devuelve cuatro vistas. Orden que funciona: recorrido del jugador → punto focal al final → masas grandes → plano medio → fondo que cierra el horizonte → detalle junto al camino → vegetación con `_esparce`. `m.salto(nombre, pared, x, ancho)` pega una cascada a un acantilado ya colocado. Usa siempre `r` como azar para que la semilla mande.

Presupuesto: menos de 1.500 piezas visibles y 700.000 triángulos en escena; para móvil, la mitad.
