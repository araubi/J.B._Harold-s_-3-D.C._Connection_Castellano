"""Rótulos de la presentación (disco 1, sectores 102-104) en castellano.
Son imágenes comprimidas con el formato de las caras (tools/caras.py): una tinta (8) sobre fondo 0, 15-16 filas.
  CD0Fh «J.B. . . . . . .»                 (se queda igual)
  CE20h «I Love You . . . . . Forever . . .»  -> «Te amo . . . . Eternamente . . .»
  D18Ah «But . . . . . .»                  -> «Pero . . .» (el juego solo copia unos 120 píxeles de este rótulo)
Los rótulos nuevos están en es/presenta/*.png (dibujados una vez con Candara de Windows: py -3 tools/presenta_es.py dibuja).
Cada imagen nueva va en el sitio de la original y no puede ocupar más."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from caras import decodifica, codifica, pixeles, de_pixeles
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(BASE, 'es', 'presenta')
ROTULOS = ((0xCE20, 0xD18A, 'te_amo.png', 'Te amo|....|Eternamente|...'),
           (0xD18A, 0xD29B, 'pero.png', 'Pero|...'))

PASO_PUNTO = 17       # puntos suspensivos como en el original: «##»/«###» de SCREEN 7 a media altura, cada 17 (el original, 18)
GROSOR = 0.6          # umbral de la fuente (más alto, trazo más fino)

def dibuja(d1):
    """Texto: trozos separados por «|»; los trozos de «.» son puntos sueltos, el resto se escribe con la fuente."""
    from PIL import Image, ImageDraw, ImageFont
    for a, fin, png, txt in ROTULOS:
        w, h, dat, ln = decodifica(d1, a); W = len(pixeles(w, h, dat)[0]); ss = 8
        f = ImageFont.truetype('C:/Windows/Fonts/Candara.ttf', 20 * ss)
        big = Image.new('L', (W * ss, h * ss)); dr = ImageDraw.Draw(big); x = 0; base = (h - 1) * ss; puntos = []
        for trozo in txt.split('|'):
            if set(trozo) == {'.'}:
                x += 2 * ss
                for _ in trozo: puntos.append(x // ss * 2); x += PASO_PUNTO // 2 * ss
                x += 3 * ss
            else:
                dr.text((x, base), trozo, font=f, fill=255, anchor='ls'); x += int(f.getlength(trozo))
        assert max(big.getbbox()[2] // ss * 2, puntos[-1] + 3) < W, (txt, 'no cabe', big.getbbox()[2] // ss * 2, puntos[-1], W)
        big = big.crop((0, 0, W // 2 * ss, h * ss))
        sm = big.resize((W // 2, h), Image.BOX).point(lambda v: 255 if v > GROSOR * 255 else 0).resize((W, h), Image.NEAREST)
        for p in puntos:
            for dx, dy in ((0, -5), (1, -5), (0, -4), (1, -4), (2, -4)): sm.putpixel((p + dx, h - 1 + dy), 255)
        sm.convert('1').save(os.path.join(DIR, png))

def nuevos(d1):
    from PIL import Image
    out = []
    for a, fin, png, txt in ROTULOS:
        w, h, dat, ln = decodifica(d1, a); P0 = pixeles(w, h, dat)
        im = Image.open(os.path.join(DIR, png)).convert('L')
        assert im.size == (len(P0[0]), h), png
        P = [[8 if im.getpixel((x, y)) else 0 for x in range(im.width)] for y in range(h)]
        cab = d1[a:a + 0x1A]
        out.append((a, fin, cab, codifica(cab, de_pixeles(P)), ln))
    return out

if __name__ == '__main__':
    d1 = open(os.path.join(BASE, 'orig', 'F1.dsk'), 'rb').read()
    if sys.argv[1:] == ['dibuja']: dibuja(d1)
    for a, fin, cab, datos, ln in nuevos(d1): print('%X: %d bytes (original %d, hueco %d)' % (a, len(datos), ln, fin - a))
