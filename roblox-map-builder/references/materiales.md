# Materiales y luz de los mapas

`texturas.py` parte de un **mapa de alturas** y deduce lo demás: suciedad donde el hueco es profundo, desgaste en la arista, relieve y rugosidad. Por eso color, normal y rugosidad cuentan la misma historia.

```bash
python3 S/scripts/texturas.py --salida DIR --tam 512 --solo sillar,roca --lamina
```
`_lamina.jpg` las enseña iluminadas y repetidas 2×2: busca costuras, manchas que se repitan y juntas demasiado gruesas.

Para una textura nueva añade su color en `COLOR` y su rama en `hacer`: define `al` (altura 0-1), `col` (color), `r0` (rugosidad base), `rel` (relieve), `suc` y `des` (suciedad y desgaste, 0-1). Su tamaño real en studs va en `LOSETA` (`kit.py`).

Si algo parece falso, repasa en este orden:
1. **Escala.** Una hilada de piedra, 1-1,5 studs; un tablón, algo más de 1.
2. **Rugosidad desigual** y metal solo en metales (0 o 1, sin medias tintas salvo óxido).
3. **Bisel**: sin él la arista no coge luz.
4. **Oclusión por vértice** (atributo `sombra`): viaja a Roblox en la malla.
5. **Variación grande** en coordenadas de mundo, que rompe la repetición. En Roblox no existe: súplela alternando piezas y con `Detalle`.
6. **Sombras con cuerpo.** Si está lavado, baja `relleno`; si está negro, súbelo.
7. **Niebla** del color del horizonte, no gris.

En Roblox cada textura se sube como imagen y se une en un `SurfaceAppearance` por malla (`Montador.luau` lo hace con los ids). La hoja usa transparencia y dos caras.
