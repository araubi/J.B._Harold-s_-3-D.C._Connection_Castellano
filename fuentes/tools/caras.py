# Imágenes de las pantallas de caras (selector de personas, 4AE7h) de D.C. Connection.
# Formato (descompresor 1B05h, bandera 20h apagada): cabecera de 1Ah bytes (ancho/4, alto, ...),
# luego bytes de control: cada bit 1 = byte máscara con 8 bits (1 = byte literal, 0 = byte 00); bit 0 = 8 bytes 00.
import os, sys
BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
# (código de fichero, disco, sector, desplazamiento) de la tabla 431Eh
IMAGENES = {0xEA: (2, 949, 0x17B), 0xEB: (2, 953, 0x149), 0xEC: (2, 957, 0x143), 0xEE: (2, 961, 0xCE), 0xED: (3, 1263, 0xA3)}

def decodifica(d, a):
    w, h = d[a] * 4, d[a + 1]
    i = a + 0x1A; out = bytearray()
    while len(out) < w * h:
        c = d[i]; i += 1
        for k in range(8):
            if c & (0x80 >> k):
                m = d[i]; i += 1
                for j in range(8):
                    if m & (0x80 >> j): out.append(d[i]); i += 1
                    else: out.append(0)
            else: out += bytes(8)
            if len(out) >= w * h: break
    return w, h, bytes(out[:w * h]), i - a

def codifica(cab, datos):
    out = bytearray(cab)
    grupos = [datos[k:k + 8] for k in range(0, len(datos), 8)]
    for k in range(0, len(grupos), 8):
        c = 0; cuerpo = bytearray()
        for j, g in enumerate(grupos[k:k + 8]):
            g = g + bytes(8 - len(g))
            if any(g):
                c |= 0x80 >> j
                m = 0
                for t, x in enumerate(g):
                    if x: m |= 0x80 >> t; cuerpo.append(x)
                cuerpo[0:0] = b''   # (orden: máscara antes de sus literales)
                cuerpo2 = bytes([m]) + bytes(x for x in g if x)
                cuerpo = cuerpo[:-sum(1 for x in g if x)] + cuerpo2
        out.append(c); out += cuerpo
    return bytes(out)

def a_png(w, h, datos, pal, nombre):
    from PIL import Image
    p = []
    for i in range(16):
        a, b = pal[2 * i], pal[2 * i + 1]
        p += [((a >> 4) & 7) * 255 // 7, (b & 7) * 255 // 7, (a & 7) * 255 // 7]
    im = Image.new('P', (w * 2, h)); im.putpalette(p)
    im.putdata([(datos[y * w + x // 2] >> (4 if x % 2 == 0 else 0)) & 15 for y in range(h) for x in range(w * 2)])
    im.save(nombre)
    return im

if __name__ == '__main__':
    pal = open(os.path.join(BASE, 'trabajo', 'paleta_selector.bin'), 'rb').read()
    for cod, (disco, sec, off) in IMAGENES.items():
        d = open(os.path.join(BASE, 'orig', 'A%d.dsk' % disco), 'rb').read()
        a = sec * 512 + off
        w, h, datos, ln = decodifica(d, a)
        re = codifica(d[a:a + 0x1A], datos)
        print('%02X' % cod, w, h, 'bytes', ln, 'recodificado', len(re), re == d[a:a + ln])
        a_png(w, h, datos, pal, os.path.join(BASE, 'trabajo', 'caras_%02X.png' % cod))

def pixeles(w, h, datos):
    """Deshace el delta XOR que el juego hace con dos órdenes LMMM (1C93h): cada punto ^= el de 2 a su izquierda; cada línea ^= la de encima."""
    P = [[(datos[y * w + x // 2] >> (4 if x % 2 == 0 else 0)) & 15 for x in range(w * 2)] for y in range(h)]
    for y in range(h):
        r = P[y]
        for x in range(2, w * 2): r[x] ^= r[x - 2]
    for y in range(1, h):
        for x in range(w * 2): P[y][x] ^= P[y - 1][x]
    return P

def de_pixeles(P):
    h = len(P); w2 = len(P[0])
    Q = [r[:] for r in P]
    for y in range(h - 1, 0, -1):
        for x in range(w2): Q[y][x] ^= P[y - 1][x]
    for y in range(h):
        r = Q[y]; o = r[:]
        for x in range(2, w2): r[x] = o[x] ^ o[x - 2]
    return bytes((Q[y][x] << 4) | Q[y][x + 1] for y in range(h) for x in range(0, w2, 2))

def png_pixeles(P, pal, nombre):
    from PIL import Image
    p = []
    for i in range(16):
        a, b = pal[2 * i], pal[2 * i + 1]
        p += [((a >> 4) & 7) * 255 // 7, (b & 7) * 255 // 7, (a & 7) * 255 // 7]
    im = Image.new('P', (len(P[0]), len(P))); im.putpalette(p)
    im.putdata([v for r in P for v in r]); im.save(nombre); return im
