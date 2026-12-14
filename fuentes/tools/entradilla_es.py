"""Entradilla de la pantalla de título («Ah! Washington...»), en castellano.
Es una imagen de 312x178 (formato de las caras, tools/caras.py) en el disco 1, sector 153 + F6Eh: el programa de la
presentación la carga en 9C70h y la hace subir. La letra pequeña es de 3 píxeles de ancho y 7 filas por renglón (cada 9).
Las letras salen de la propia imagen, cuadrando cada renglón con su texto inglés; á é í ó ú q j z se dibujan a mano.
El texto nuevo está en es/trad/entradilla.txt. La imagen nueva va en el sitio de la original y no puede ocupar más."""
import os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from caras import decodifica, codifica, pixeles, de_pixeles
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A, FIN = 153 * 512 + 0x9C70 - 0x8D01, 0x15C94     # la carga de los sectores 153-179 va a 8D01h
RENGLONES = [37, 46, 55, 64, 73, 99, 108, 117, 126, 153, 162, 171]   # fila de arriba de cada renglón del original
PASO, X0 = 9, 34
LIMITE = 272          # la ventana de la pantalla de título solo enseña hasta esta columna (el original se cortaba)
INGLES = {37: "Washington D.C., the center of the huge power which moved the world.",
          46: "The district remains silnt though it is field,",
          55: "with ugly aspiration and power struggle in rioly.",
          64: "In the corner is Arlington Cemetery where meny meny soldiers were buried,",
          73: "and J.B. Harold was standing there. The murder case has begun again.",
          99: "Walter Edwars, the cheif of police of Libertytown,",
          108: "was found shot to death in front of Kennedy's grave.",
          117: "His son Frederick was arrestedat the murderer, and",
          153: "J.B. Harold was trying to reveal the truth about",
          162: "a scandal case which involved Libertytown police.",
          171: "He was remendering the old days he spent in this town."}
T, S = 11, 13          # tinta y borde suave

def trozos(P, y0, y1):
    W = len(P[0]); cols = [x for x in range(W) if any(P[y][x] for y in range(y0, y1))]; out = []
    for x in cols:
        if out and x == out[-1][1] + 1: out[-1][1] = x
        else: out.append([x, x])
    return out

def fuente(P):
    """Glifos de 8 filas (de la fila de encima de las mayúsculas a la de los rabos), el más repetido de cada letra."""
    G = collections.defaultdict(list)
    for y0, t in INGLES.items():
        tr = trozos(P, y0, y0 + 7); ch = [c for c in t if c != ' ']
        assert len(tr) == len(ch), (y0, len(tr), len(ch))
        for c, (a, b) in zip(ch, tr):
            G[c].append(tuple(tuple(P[y][x] for x in range(a, b + 1)) for y in range(y0 - 1, y0 + 7)))
    F = {c: [list(r) for r in collections.Counter(v).most_common(1)[0][0]] for c, v in G.items()}
    def dibujo(filas): return [[{'.': 0, '#': T, '+': S}[ch] for ch in f] for f in filas]
    for v, base in (('á', 'a'), ('é', 'e'), ('ó', 'o'), ('ú', 'u'), ('í', 'i')):
        g = [r[:] for r in F[base]]; g[1] = [0, 0, T]; g[2] = [0, T, 0]; F[v] = g
    F['q'] = [r[::-1] for r in F['p']]
    F['j'] = dibujo(['...', '..#', '...', '.##', '..#', '..#', '..#', '##+'])
    F['z'] = dibujo(['...', '...', '...', '###', '..#', '.#.', '###', '...'])
    F['-'] = [[0] * 17 for _ in range(8)]; F['-'][4] = [T] * 17     # la raya «——» del original (dos guiones)
    return F

def nueva():
    d1 = open(os.path.join(BASE, 'orig', 'F1.dsk'), 'rb').read()
    w, h, dat, ln = decodifica(d1, A); P = pixeles(w, h, dat); W = len(P[0])
    F = fuente(P)
    lineas = [l for l in open(os.path.join(BASE, 'es', 'trad', 'entradilla.txt'), encoding='utf-8').read().splitlines()
              if not l.startswith('#')]
    titulo, cuerpo = lineas[0], lineas[1:]
    assert titulo == '¡Ah! Washington'
    # título: la letra grande no cambia; se añade «¡» (el «!» del original, del revés) delante de la A
    ex = trozos(P, 11, 22)[2]; xa = trozos(P, 11, 22)[0][0]; xi = xa - (ex[0] - trozos(P, 11, 22)[1][1]) - 1
    for y in range(10, 23): P[y][xi] = P[10 + 22 - y][ex[0]]
    # cuerpo: se borra y se escribe de nuevo
    for y in range(30, h):
        for x in range(W): P[y][x] = 0
    cuerpo = [l for l in cuerpo if l]
    assert len(cuerpo) == len(RENGLONES), 'hacen falta %d renglones (5 + 4 + 3, como el original)' % len(RENGLONES)
    anchos = []
    for y0, l in zip(RENGLONES, cuerpo):
        x = X0
        for c in l.replace('--', '-'):
            if c == ' ': x += 3; continue
            g = F[c]
            for dy, fila in enumerate(g):
                for dx, p in enumerate(fila):
                    if p and 0 <= y0 - 1 + dy < h: P[y0 - 1 + dy][x + dx] = p
            x += len(g[0]) + 1
        anchos.append(x - 1)
        if x - 1 > LIMITE: raise SystemExit('entradilla: «%s» no cabe (llega a %d, máximo %d)' % (l, x - 1, LIMITE))
    cab = d1[A:A + 0x1A]
    return cab, codifica(cab, de_pixeles(P)), ln, P, max(anchos)

if __name__ == '__main__':
    from PIL import Image
    cab, datos, ln, P, ancho = nueva()
    print('%d bytes (original %d, hueco %d); renglón más ancho hasta x=%d de %d' % (len(datos), ln, FIN - A, ancho, len(P[0])))
    im = Image.new('L', (len(P[0]), len(P))); im.putdata([255 if c == T else 128 if c else 0 for r in P for c in r])
    im.resize((im.width * 3, im.height * 3), Image.NEAREST).save(sys.argv[1] if len(sys.argv) > 1 else 'entradilla_es.png')
