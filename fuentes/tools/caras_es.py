# Redibuja en castellano los rótulos de las 5 pantallas de caras (título grande y etiquetas de la ficha).
# Fuente: glifos sacados de las propias imágenes (es/caras/glifos.json) más las letras que faltaban dibujadas a mano.
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from caras import *
TITULOS = {0xEA: ['¿QUIÉN', 'MATÓ A', 'EDWARDS?'], 0xEB: ['¿QUIÉN', 'MATÓ A', 'HENDERSON?'], 0xEC: ['¿QUIÉN', 'MATÓ A', 'NELSON?'],
           0xEE: ['¿A QUIÉN', 'HAY QUE', 'INVESTIGAR?'], 0xED: ['¿A QUIÉN', 'HAY QUE', 'SEGUIR?']}
# (x, y, ancho a borrar, texto): etiquetas de la ficha (NAME, AGE, SEX, OFFICE, ADDRESS)
FICHA = [(342, 3, 'NOMBRE'), (342, 21, 'EDAD'), (414, 21, 'SEXO'), (342, 39, 'CARGO'), (342, 57, 'DIRECCIÓN')]
ACENTOS = {'É': 'E', 'Ó': 'O', 'Í': 'I', 'Á': 'A', 'Ú': 'U'}
G = json.load(open(os.path.join(BASE, 'es', 'caras', 'glifos.json'), encoding='utf-8'))

def pinta(P, x, y, txt, fuente, tinta, sep, acento):
    for c in txt:
        base = ACENTOS.get(c, c)
        g = G[fuente][base]; w = len(g[0])
        for j, fila in enumerate(g):
            for i, ch in enumerate(fila):
                if ch == '#': P[y + j][x + i] = tinta
        if c in ACENTOS:
            cx = x + w // 2
            for j, fila in enumerate(acento):
                for i, ch in enumerate(fila):
                    if ch == '#': P[y - len(acento) + j][cx + i - len(fila) // 2] = tinta
        x += w + sep
    return x

def redibuja(cod, P):
    # título: tres bandas de 11 líneas (16, 30, 44) entre las rayas punteadas (13, 27, 41, 55)
    for k in range(3):
        for y in range(14 + 14 * k, 27 + 14 * k):
            for x in range(24, 206): P[y][x] = 5
    for k, t in enumerate(TITULOS[cod]):
        fin = pinta(P, 33, 16 + 14 * k, t, 'grande', 0, 2, ['..###', '.###.'])
        assert fin < 206, (hex(cod), t, fin)
    for x, y, t in FICHA:
        for yy in range(y - 2, y + 5):
            for xx in range(x - 1, x + 58 if x < 400 else x + 40): P[yy][xx] = 4
        pinta(P, x, y, t, 'peq', 0, 1, ['..#', '.#.'])
    return P

def todas():
    """{cod: (disco, cabecera+datos codificados)}"""
    out = {}
    for cod, (disco, sec, off) in IMAGENES.items():
        d = open(os.path.join(BASE, 'orig', 'F%d.dsk' % disco), 'rb').read()
        a = sec * 512 + off
        w, h, datos, ln = decodifica(d, a)
        P = redibuja(cod, pixeles(w, h, datos))
        out[cod] = (disco, codifica(d[a:a + 0x1A], de_pixeles(P)), ln, P)
    return out

if __name__ == '__main__':
    from PIL import Image
    pal = open(os.path.join(BASE, 'trabajo', 'paleta_selector.bin'), 'rb').read()
    ims = []
    for cod, (disco, nuevo, ln, P) in todas().items():
        print('%02X disco %d: original %d bytes, castellano %d' % (cod, disco, ln, len(nuevo)))
        ims.append(png_pixeles(P, pal, os.path.join(BASE, 'trabajo', 'caras_es_%02X.png' % cod)).convert('RGB'))
    m = Image.new('RGB', (496, 85 * 5), (255, 0, 255))
    for i, im in enumerate(ims): m.paste(im.crop((0, 0, 496, 80)), (0, i * 85))
    m.resize((992, 850), Image.NEAREST).save(os.path.join(BASE, 'trabajo', 'caras_es_todas.png'))
