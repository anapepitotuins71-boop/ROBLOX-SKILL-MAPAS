NOMBRE = "colibri"
COLORES = {"plumas": ("#12a184", "brillante"), "pecho": ("#eef3ea", "mate"), "cuello": ("#d22f63", "brillante"),
           "alas": ("#1b6f8f", "brillante"), "pico": ("#2a2420", "brillante"), "ojo": ("#0d0b10", "brillante"), "luz": ("#ffffff", "neon")}
SOMBRA = "suave"
ALTURA = 5


def cuerpo(p):
    bola(p, (0, .25, 0), (.72, 1.15, .72), "plumas", (-28, 0, 0))
    bola(p, (0, -.08, -.16), (.58, .8, .55), "pecho", (-28, 0, 0))
    bola(p, (0, -.72, .72), (.56, .58, .54), "plumas")
    bola(p, (0, -.98, .42), (.34, .34, .3), "cuello")
    p.tubo([(0, -1.18, .76), (0, -1.9, .72), (0, -2.75, .62)], [.11, .07, .02], "pico", 8)
    for x in (-.43, .43):
        bola(p, (x, -.98, .86), (.14, .14, .14), "ojo")
        bola(p, (x * 1.12, -1.09, .92), (.045, .045, .045), "luz", corte=2)
    for x, giro in ((-.28, 14), (0, 0), (.28, -14)):
        lamina(p, [(x - .12, 1.05), (x + .12, 1.05), (x * 2.4 + .2, 2.2), (x * 2.4, 2.45), (x * 2.4 - .2, 2.2)], -.5, .08, "alas")


def ala(s):
    def f(p):
        lamina(p, [(s * .55, -.35), (s * 1.3, -.55), (s * 2.3, -.2), (s * 2.9, .55), (s * 1.9, .55), (s * 1.1, .45), (s * .55, .15)], .3, .09, "alas")
        lamina(p, [(s * .6, -.3), (s * 1.3, -.46), (s * 1.9, -.16), (s * 1.2, .05), (s * .6, 0)], .37, .07, "plumas")
    return f


PARTES = {"cuerpo": cuerpo, "ala_d": ala(1), "ala_i": ala(-1)}
MOVIMIENTO = {"ala_d": {"tipo": "oscila", "eje": (0, 1, 0), "pivote": (.55, 0, .3), "grados": -48, "hz": 7},
              "ala_i": {"tipo": "oscila", "eje": (0, 1, 0), "pivote": (-.55, 0, .3), "grados": 48, "hz": 7},
              "*": {"tipo": "flota", "alto": .35, "hz": .8}}
