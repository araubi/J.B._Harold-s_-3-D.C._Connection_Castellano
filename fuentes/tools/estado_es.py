# Pantalla «State of Investigation» (Valorar pesquisa, imagen F1h de la tabla 431Eh, disco 2 sector 965+EAh)
# redibujada en castellano. Mismo formato que las pantallas de caras (tools/caras.py).
# La fuente sale de las propias etiquetas de la imagen; b, p, q, g, E y ó se dibujan a mano con el mismo trazo.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from caras import decodifica, codifica, pixeles, de_pixeles, png_pixeles, BASE

SEC, OFF, FIN = 965, 0xEA, 973 * 512 + 0x101       # la imagen original acaba justo donde empieza la F4h
TITULO = 'Estado de la pesquisa'
# (línea base, tinta, sombra, texto original, texto nuevo)
ETIQUETAS = [(44, 7, 0, 'ask around', 'lugares'), (80, 7, 0, 'human relation', 'personas'),
             (116, 7, 0, 'evidence', 'pruebas'), (152, 7, 0, 'information', 'información'),
             (187, 0, 7, 'progress', 'progreso')]
X0 = 103

A_MANO = {  # (fila de arriba respecto a la línea base, dibujo)
    'p': (-7, ['#####.', '##..##', '##..##', '##..##', '##..##', '##..##', '#####.', '##....', '##....', '##....']),
    'q': (-7, ['.#####', '##..##', '##..##', '##..##', '##..##', '##..##', '.#####', '....##', '....##', '....##']),
    'g': (-7, ['.####.', '##..##', '##..##', '##..##', '##..##', '##..##', '.#####', '....##', '....##', '.####.']),
    'b': (-10, ['###...', '###...', '##....', '#####.', '##..##', '##..##', '##..##', '##..##', '##..##', '##..##', '#####.']),
    'E': (-10, ['#######', '##.....', '##.....', '##.....', '######.', '##.....', '##.....', '##.....', '##.....', '##.....', '#######']),
}

def original():
    d = open(os.path.join(BASE, 'orig', 'F2.dsk'), 'rb').read()
    a = SEC * 512 + OFF
    w, h, datos, ln = decodifica(d, a)
    assert a + ln == FIN, hex(a + ln)
    return d[a:a + 0x1A], w, h, pixeles(w, h, datos), ln

def fuente(P):
    F = {}
    for base, tinta, _, txt, _ in ETIQUETAS[:4]:
        cols = [x for x in range(95, 320) if any(P[y][x] == 7 for y in range(base - 13, base + 4))]
        segs = []
        for x in cols:
            if segs and x == segs[-1][-1] + 1: segs[-1].append(x)
            else: segs.append([x])
        letras = txt.replace(' ', '')
        if txt == 'information':      # «fo» salen pegadas
            i = [k for k, s in enumerate(segs) if len(s) == 12][0]
            s = segs[i]; segs[i:i + 1] = [s[:6], s[7:]]
        assert len(segs) == len(letras), (txt, len(segs))
        for c, s in zip(letras, segs):
            if c in F: continue
            filas = [y for y in range(base - 13, base + 4) if any(P[y][x] == 7 for x in s)]
            F[c] = (min(filas) - base, [''.join('#' if P[y][x] == 7 else '.' for x in s) for y in range(min(filas), max(filas) + 1)])
    F.update(A_MANO)
    arriba, o = F['o']
    F['ó'] = (arriba - 3, ['...##.', '..##..', '......'] + o)
    return F

def ancho(F, txt, sep=1): return sum(7 + sep if c == ' ' else len(F[c][1][0]) + sep for c in txt) - sep

def pinta(P, F, x, base, txt, tinta, sombra, desp, sep=1):
    tinta_pos = set()
    for c in txt:
        if c == ' ': x += 7 + sep; continue
        arriba, g = F[c]
        for j, fila in enumerate(g):
            for i, ch in enumerate(fila):
                if ch == '#': tinta_pos.add((x + i, base + arriba + j))
        x += len(g[0]) + sep
    for (px, py) in tinta_pos:
        for dx, dy in desp:
            q = (px + dx, py + dy)
            if q not in tinta_pos: P[q[1]][q[0]] = sombra
    for (px, py) in tinta_pos: P[py][px] = tinta

def limpia(P, x0, x1, y0, y1, xref):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1): P[y][x] = P[y][xref + (x - xref) % 2]

def nueva():
    cab, w, h, P, ln = original()
    F = fuente(P)
    # título: banda de color 5 entre las filas 5 y 21; centrado donde estaba el inglés
    limpia(P, 110, 420, 6, 21, 450)
    an = ancho(F, TITULO, 3)      # el título original va con las letras más separadas
    pinta(P, F, 258 - an // 2, 17, TITULO, 1, 0, [(dx, dy) for dx in range(3) for dy in range(2)], 3)
    for base, tinta, sombra, _, txt in ETIQUETAS:
        limpia(P, 100, 320, base - 13, base + 3, 330)
        pinta(P, F, X0, base, txt, tinta, sombra, [(1, 0)])
    return cab, codifica(cab, de_pixeles(P)), ln, P

if __name__ == '__main__':
    cab, datos, ln, P = nueva()
    print('original %d bytes, castellano %d (hueco %d)' % (ln, len(datos), FIN - SEC * 512 - OFF))
    pal = bytes.fromhex('0000') * 0 + open(os.path.join(BASE, 'trabajo', 'paleta_selector.bin'), 'rb').read()
    png_pixeles(P, pal, os.path.join(BASE, 'trabajo', 'estado_es.png'))
