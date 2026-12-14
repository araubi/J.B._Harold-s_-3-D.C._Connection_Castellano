# -*- coding: utf-8 -*-
# Monta D.C. Connection en castellano sobre los discos FERPECT (orig/F1-F3.dsk) -> es/discos/DC_ES_{1,2,3}.dsk
# araubi con Claude, 1-12-2026.
#  - Texto: es/trad/<bloque>.txt (ID|castellano) sobre es/jp/<bloque>.txt. Sin traducir -> «[bloque ID]».
#    En el texto: ¶ = esperar tecla al final, | = salto de línea forzado.
#  - Codificación propia (ver es/motor/dc_es.asm), ajuste de línea a COLS columnas, BPE recursivo en 7Fh-FFh.
#  - Rehace los bloques (registros, guiones y «FE» intactos), los vuelve a empaquetar en su zona y corrige las
#    tablas 4156h/424Ch del programa. Fuente: SCREEN0 (theNestruo) en los huecos 0-127 de la fuente de 12x12.
import os, sys, json, subprocess, collections, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bloques import bloques, analiza, BASE
SJ = os.environ.get('SJASMPLUS', 'sjasmplus')
ES = os.path.join(BASE, 'es')
COLS, LINEAS = 69, 6
PROG_SEC, PROG_LEN, ORG = 1080, 0x7E00, 0x100
FUENTE_SEC = 990
informe = []
def log(*a):
    s = ' '.join(str(x) for x in a); informe.append(s); print(s)

# ---------- letras ----------
ESP = {'á': 3, 'é': 4, 'í': 5, 'ó': 6, 'ú': 7, 'ü': 8, 'ñ': 9, 'Ñ': 10, '¿': 11, '¡': 12, '«': 13, '»': 14, 'É': 15,
       'Á': 16, 'Í': 17, 'Ó': 18, 'Ú': 19}
S0 = {3: 0xA0, 4: 0x82, 5: 0xA1, 6: 0xA2, 7: 0xA3, 8: 0x81, 9: 0xA4, 10: 0xA5, 11: 0xA8, 12: 0xAD, 13: 0xAE, 14: 0xAF,
      15: 0x90, 16: ord('A'), 17: ord('I'), 18: ord('O'), 19: ord('U')}
CAMBIOS = {'“': '"', '”': '"', '‘': "'", '’': "'", '…': '...', '—': '-', '–': '-', '\u3000': ' '}
# En los menús la letra c va al hueco 159+c; los huecos 164-182 (c=5..23) se dejan con las cifras y letras japonesas,
# que usan el progreso y las fichas de partida (tabla de cifras en 285Fh). Las acentuadas van en 24-31.
ESP_MENU = {'á': 24, 'é': 25, 'í': 26, 'ó': 27, 'ú': 28, 'ü': 29, 'ñ': 30, '¿': 31}   # 159-182 (c=0..23) quedan como en japonés
def letra_menu(ch):
    if ch in ESP_MENU: return ESP_MENU[ch]
    o = ord(ch)
    if 0x20 <= o <= 0x7E: return o
    raise ValueError('letra de menú sin código: %r' % ch)

def letra(ch):
    if ch in ESP: return ESP[ch]
    o = ord(ch)
    if 0x20 <= o <= 0x7E: return o
    raise ValueError('letra sin código: %r' % ch)

def parte_lineas(txt):
    """Devuelve lista de líneas (cadenas) con ajuste por palabras a COLS columnas."""
    lineas = []
    for parr in txt.split('|'):
        actual = ''
        for pal in parr.split(' '):
            if not pal:
                if actual and len(actual) < COLS: actual += ' '
                continue
            prueba = (actual + ' ' + pal) if actual and not actual.endswith(' ') else actual + pal
            if len(prueba) <= COLS: actual = prueba
            else:
                lineas.append(actual.rstrip()); actual = pal
                while len(actual) > COLS: lineas.append(actual[:COLS]); actual = actual[COLS:]
        lineas.append(actual.rstrip())
    return lineas

def codifica_texto(txt):
    for a, b in CAMBIOS.items(): txt = txt.replace(a, b)
    espera = '¶' in txt
    txt = txt.replace('¶', '').strip()
    lin = parte_lineas(txt)
    cod = []
    for k, l in enumerate(lin):
        if k: cod.append(2)
        cod += [letra(c) for c in l]
    if espera: cod.append(1)
    return cod, len(lin)

# ---------- BPE ----------
LIBRES = [c for c in range(0x7F, 0x100) if c not in (0xF9, 0xFE)]
INV = {v: k for k, v in ESP.items()}
PAL_COD = list(range(0x14, 0x20))
FORZADAS = ['Para J.B., el culpable es ']        # frases fijas del bloque común 2A00 (va justo de sitio)
def elige_palabras(seqs, n=len(PAL_COD)):
    cuenta = collections.Counter()
    for s in seqs:
        t = bytes(s).split(b' ')
        for w in t:
            w = w.strip(bytes(b'.,;:!?"()') + bytes([39, 1, 2, 11, 12, 13, 14]))
            if len(w) >= 5: cuenta[w] += 1
    elegidas = [bytes(letra(c) for c in f) for f in FORZADAS]
    for w, c in sorted(cuenta.items(), key=lambda x: -x[1] * (len(x[0]) - 1)):
        if any(w in e or e in w for e in elegidas): continue
        elegidas.append(w)
        if len(elegidas) == n: break
    return [list(w) for w in elegidas]
def pon_palabras(s, palabras):
    b = bytes(s)
    for k, w in enumerate(palabras): b = b.replace(bytes(w), bytes([PAL_COD[k]]))
    return list(b)
def aprende_bpe(seqs, libres=None):
    seqs = [list(s) for s in seqs]
    prof = collections.defaultdict(int)
    reglas = []
    for cod in (libres or LIBRES):
        c = collections.Counter()
        for s in seqs:
            for a, b in zip(s, s[1:]): c[(a, b)] += 1
        mejor = None
        for (a, b), n in c.most_common(50):
            if max(prof[a], prof[b]) + 1 <= 14: mejor = (a, b, n); break
        if not mejor or mejor[2] < 4: break
        a, b, n = mejor
        prof[cod] = max(prof[a], prof[b]) + 1
        reglas.append((a, b, cod))
        for i, s in enumerate(seqs): seqs[i] = sustituye(s, a, b, cod)
    return reglas
def sustituye(s, a, b, cod):
    o = []; i = 0; n = len(s)
    while i < n:
        if i + 1 < n and s[i] == a and s[i + 1] == b: o.append(cod); i += 2
        else: o.append(s[i]); i += 1
    return o
def aplica_bpe(s, reglas):
    for a, b, cod in reglas: s = sustituye(s, a, b, cod)
    return s

def screen0():
    """Fuente SCREEN0 de theNestruo (github.com/theNestruo/msxbios-tools, charset/custom/SCREEN0.png): 256 letras de 8x8,
    32 por fila; punto claro = 1. Si no está el .bin, se saca del .png."""
    f = os.path.join(ES, 'fuente', 'SCREEN0.bin')
    if os.path.exists(f): return open(f, 'rb').read()
    from PIL import Image
    im = Image.open(os.path.join(ES, 'fuente', 'SCREEN0.png')).convert('L'); o = bytearray()
    for c in range(256):
        for y in range(8):
            o.append(sum(0x80 >> x for x in range(8) if im.getpixel(((c % 32) * 8 + x, (c // 32) * 8 + y)) >= 128))
    return bytes(o)

# ---------- textos ----------
def carga_trad(nombre):
    jp = [l.split('|', 1) for l in open(os.path.join(ES, 'jp', nombre + '.txt'), encoding='utf-8').read().splitlines() if l]
    f = os.path.join(ES, 'trad', nombre + '.txt'); tr = {}
    if os.path.exists(f):
        for l in open(f, encoding='utf-8').read().splitlines():
            if '|' in l and not l.startswith('#'):
                i, t = l.split('|', 1); tr[i.strip()] = t
    return jp, tr

def main():
    discos = {n: bytearray(open(os.path.join(BASE, 'orig', 'F%d.dsk' % n), 'rb').read()) for n in (1, 2, 3)}
    prog = bytearray(discos[2][PROG_SEC * 512:PROG_SEC * 512 + PROG_LEN])
    def P(a): return a - ORG
    # bloques válidos por disco
    val = {}
    for disco in ('F2', 'F3'):
        for nt, k, sec, off, ln, buf in bloques(disco):
            try: regs, fin = analiza(buf)
            except Exception: continue
            val.setdefault((nt, k), {})[int(disco[1])] = dict(sec=sec, off=off, ln=ln, raw=buf[:fin], regs=regs)
    nombres = {}
    for (nt, k), dd in val.items():
        if 2 in dd and 3 in dd and dd[2]['raw'] == dd[3]['raw']: nombres[(nt, k)] = {'C%s%02d' % (nt, k): (2, 3)}
        else: nombres[(nt, k)] = {'%d%s%02d' % (d, nt, k): (d,) for d in dd}
    # 1) textos en códigos
    cod = {}; total = trad = 0; largas = []; de_verdad = set()
    for (nt, k), nn in nombres.items():
        for nombre in nn:
            jp, tr = carga_trad(nombre)
            for ide, t in jp:
                if t == '〔FE〕' or t == '': continue
                total += 1
                if ide in tr: es = tr[ide]; trad += 1; de_verdad.add((nombre, ide))
                else: es = '[%s %s]' % (nombre, ide)
                c, nl = codifica_texto(es)
                if nl > LINEAS: largas.append('%s %s: %d líneas' % (nombre, ide, nl))
                cod[(nombre, ide)] = c
    log('frases: %d, traducidas %d' % (total, trad))
    for x in largas: log('  DEMASIADO LARGA', x)
    etq = etiquetas_es()
    palabras = elige_palabras([v for k, v in cod.items() if k in de_verdad])
    for k in cod: cod[k] = pon_palabras(cod[k], palabras)
    log('palabras: ' + ', '.join(''.join(INV.get(c, chr(c)) for c in w) for w in palabras))
    reglas = aprende_bpe([v for k, v in cod.items() if k in de_verdad] or list(cod.values()))
    reglas2 = aprende_bpe(list(etq.values()), [c for c in range(0x7F, 0xFF)])
    log('BPE de menús: %d códigos' % len(reglas2))
    log('BPE: %d códigos' % len(reglas))
    enc = {k: bytes(aplica_bpe(v, reglas)) for k, v in cod.items()}
    for k, v in enc.items(): assert 0 not in v and 0xF9 not in v and 0xFE not in v, k
    # 2) rehace bloques
    nuevos = {}
    for (nt, k), nn in nombres.items():
        for nombre, ds in nn.items():
            b = val[(nt, k)][ds[0]]
            out = bytearray(); r = 0
            for clave, elems in b['regs']:
                out += bytes([1, clave])
                for e, (g, t) in enumerate(elems):
                    ide = '%02X.%02d' % (clave, e)
                    if g is not None: out += g + b'\xf9\xf9'
                    if (nombre, ide) in enc: out += enc[(nombre, ide)]
                    else: out += t
                    out += b'\x00\x00'
            out += b'\x01\x00'
            nuevos[(nt, k, ds)] = (nombre, bytes(out))
            if any(n == nombre for n, i in de_verdad):
                log('bloque %s: japonés %d bytes, castellano %d (%.0f %%)' % (nombre, len(b['raw']), len(out), 100 * len(out) / len(b['raw'])))
    # 3) empaqueta por zonas de cada disco
    ent = {}       # (nt,k) -> (sec, ln, off) nuevo
    huecos = {2: [], 3: []}   # restos libres de cada zona tras empaquetar (para las pantallas de caras)
    for d in (2, 3):
        lista = sorted([(val[(nt, k)][d]['sec'] * 512 + val[(nt, k)][d]['off'], nt, k, ds) for (nt, k, ds) in nuevos if d in ds])
        # zonas contiguas originales
        zonas = []
        for a, nt, k, ds in lista:
            fin = a + len(val[(nt, k)][d]['raw'])
            if zonas and a <= zonas[-1][1]: zonas[-1][1] = max(zonas[-1][1], fin); zonas[-1][2].append((a, nt, k, ds))
            else: zonas.append([a, fin, [(a, nt, k, ds)]])
        for ini, fin, miembros in zonas:
            cur = ini; hechos = {}
            for a, nt, k, ds in miembros:
                nombre, datos = nuevos[(nt, k, ds)]
                if datos in hechos: ent[(nt, k, d)] = hechos[datos]; continue      # 3A00 = 3B00
                ln0 = val[(nt, k)][d]['ln']
                lim = 0x10FF if (nt, k) == ('A', 0) else None
                if lim and len(datos) > lim: log('  BLOQUE %s pasa de %X bytes (%d)' % (nombre, lim, len(datos)))
                def necesita(c): return ((c % 512) + len(datos) + 511) // 512 * 512
                if necesita(cur) > ln0: cur = (cur + 511) // 512 * 512
                ln = max(necesita(cur), 512)
                if ln > max(ln0, 512): log('  BLOQUE %s necesita leer %X > %X' % (nombre, ln, ln0))
                discos[d][cur:cur + len(datos)] = datos
                ent[(nt, k, d)] = (cur // 512, ln, cur % 512); hechos[datos] = ent[(nt, k, d)]
                cur += len(datos)
            if cur > fin: log('  ZONA disco %d %X-%X DESBORDA en %d bytes' % (d, ini, fin, cur - fin))
            else: log('zona disco %d %X-%X: libre %d bytes' % (d, ini, fin, fin - cur)); huecos[d].append([cur, fin])
            # el hueco que queda: relleno con 00 (como estaba no importa: nadie lo lee)
            discos[d][cur:fin] = bytes(fin - cur)
    final = {}
    for (nt, k, d), (sec, ln, off) in ent.items():
        if (nt, k) in final:
            s2, l2, o2 = final[(nt, k)]
            if (s2, o2) != (sec, off): log('  ERROR: la entrada %s%02d queda en sitios distintos en los discos 2 y 3' % (nt, k))
            ln = max(ln, l2)
        final[(nt, k)] = (sec, ln, off)
    for (nt, k), (sec, ln, off) in final.items():
        base = {'A': 0x4156, 'B': 0x424C}[nt] + 6 * k
        prog[P(base):P(base) + 6] = (sec + 1).to_bytes(2, 'little') + ln.to_bytes(2, 'little') + off.to_bytes(2, 'little')
    # 4) motor
    r = subprocess.run([SJ, '--nologo', '--msg=war', '--sym=dc_es.sym', 'dc_es.asm'], cwd=os.path.join(ES, 'motor'), capture_output=True, text=True)
    if r.returncode: print(r.stdout, r.stderr); raise SystemExit('fallo al ensamblar')
    sim = {m.group(1): int(m.group(2), 16) for m in re.finditer(r'^(\w+): EQU 0x([0-9A-F]+)', open(os.path.join(ES, 'motor', 'dc_es.sym')).read(), re.M)}
    mot = bytearray(open(os.path.join(ES, 'motor', 'dc_es.bin'), 'rb').read())
    mot2 = bytearray(open(os.path.join(ES, 'motor', 'dc_es2.bin'), 'rb').read())
    pal = b''.join(bytes(w) + bytes([0]) for w in palabras)
    o = sim['PALABRAS'] - 0x24E4
    if o + len(pal) > len(mot): raise SystemExit('las palabras no caben: %d de %d' % (len(pal), len(mot) - o))
    mot[o:o + len(pal)] = pal
    for a, b, c in reglas:
        o = sim['TABLA'] - 0x24E4 + 2 * (c - 0x7F); mot[o] = a; mot[o + 1] = b
    for a, b, c in reglas2:
        o = sim['TABLA2'] - 0x52D1 + 2 * (c - 0x7F); mot2[o] = a; mot2[o + 1] = b
    prog[P(0x24E4):P(0x24E4) + len(mot)] = mot
    prog[P(0x52D1):P(0x52D1) + len(mot2)] = mot2
    assert prog[P(0x52CE):P(0x52CE) + 3] == bytes.fromhex('7efef9')
    prog[P(0x52CE):P(0x52CE) + 3] = bytes([0xC3, 0xE4, 0x24])
    menus(prog, reglas2, etq, sim)
    # Teclas del proyecto: cursores + espacio y M de segundo botón (antes X: fila 5 bit 5 -> M: fila 4 bit 2)
    assert prog[0x57F9 - ORG:0x57F9 - ORG + 7] == bytes.fromhex('3e05cd4101e620')
    prog[0x57FA - ORG] = 4; prog[0x57FF - ORG] = 4
    sistema(prog, reglas, palabras)
    fichas(discos, prog, huecos)
    caras(discos, prog, huecos)
    presentacion(discos)
    entradilla(discos)
    estado(discos)
    discos[2][PROG_SEC * 512:PROG_SEC * 512 + PROG_LEN] = prog
    log('motor: %d bytes en 24E4h (palabras %d de %d) y %d en 52D1h' % (len(mot), len(pal), len(mot) - (sim['PALABRAS'] - 0x24E4), len(mot2)))
    # 5) fuente: huecos 0-127 de la fuente de 12x12 (disco 2, sectores 990-1002)
    s0 = screen0()
    f = bytearray(discos[2][FUENTE_SEC * 512:FUENTE_SEC * 512 + 0x1A00])
    for c in range(128):
        g = S0.get(c, c if 0x20 <= c <= 0x7E else None)
        filas = [0] * 12
        if g is not None:
            for y in range(8): filas[y + 2] = s0[g * 8 + y] & 0xFC
        f[c * 18:c * 18 + 18] = slot12(filas)
        if 0x20 <= c <= 0x7E: f[(159 + c) * 18:(159 + c) * 18 + 18] = slot12(filas)     # menús (bandera 0)
    for ch, mc in ESP_MENU.items():
        g = S0[ESP[ch]]; filas = [0] * 12
        for y in range(8): filas[y + 2] = s0[g * 8 + y] & 0xFC
        f[(159 + mc) * 18:(159 + mc) * 18 + 18] = slot12(filas)
    discos[2][FUENTE_SEC * 512:FUENTE_SEC * 512 + 0x1A00] = f
    cargador(discos)
    # Control por defecto: teclado o joystick (byte 21h del arranque del disco 1 -> F889h; 1 = ratón, 2 = teclado)
    assert discos[1][0x21] == 1
    discos[1][0x21] = 2
    for n in (1, 2, 3):          # plantillas de fichas de partida (cargador y datos del juego)
        b, k = FICHA_RE.subn(ficha_es, bytes(discos[n]))
        if k: discos[n][:] = b; log('fichas de partida: disco %d, %d plantillas' % (n, k))
    final_juego(discos)
    os.makedirs(os.path.join(ES, 'discos'), exist_ok=True)
    for n in (1, 2, 3):
        open(os.path.join(ES, 'discos', 'DC_ES_%d.dsk' % n), 'wb').write(discos[n])
    open(os.path.join(ES, 'informe_montaje.txt'), 'w', encoding='utf-8').write('\n'.join(informe) + '\n')

def fichas(discos, prog, huecos):
    """Fichas de las personas (bloque A01, sector 18+3 en los discos 2 y 3): cadenas en formato de etiqueta de menú
    (byte de banderas 00 + letras, que van al hueco 159+c de la fuente) separadas por FFh, 5 por persona desde la 25h
    (L492D: nombre, edad, sexo, cargo, dirección). No caben en su sitio: van al hueco común de la zona 288Bh de los dos discos."""
    datos = bytearray()
    lineas = [l for l in open(os.path.join(ES, 'trad', 'fichas.txt'), encoding='utf-8').read().splitlines() if l and not l.startswith('#')]
    for k, l in enumerate(lineas):
        c = l.split('|')
        assert int(c[0], 16) == 0x25 + k and len(c) == 6, l
        for n, t in enumerate(c[1:]):
            assert len(t) <= (6 if n == 2 else 24), t
            if t: datos += bytes([0]) + bytes(letra_menu(ch) for ch in t)
            datos.append(0xFF)
    datos.append(0)
    comun = [z for z in huecos[2] if any(z == y for y in huecos[3])]
    z2 = max(comun, key=lambda z: z[1] - z[0]); z3 = next(y for y in huecos[3] if y == z2)
    cur = (z2[0] + 511) // 512 * 512
    if cur + len(datos) > z2[1]: raise SystemExit('las fichas no caben (%d bytes)' % len(datos))
    for d, z in ((2, z2), (3, z3)):
        discos[d][cur:cur + len(datos)] = datos; z[0] = cur + len(datos)
    t = 0x4156 + 6 - ORG
    prog[t:t + 6] = (cur // 512 + 1).to_bytes(2, 'little') + ((len(datos) + 511) // 512 * 512).to_bytes(2, 'little') + (0).to_bytes(2, 'little')
    # el sexo se copiaba con 12 bytes de ancho (24 puntos, 2 kanji): «Hombre» necesita 36
    assert prog[0x495F - ORG:0x495F - ORG + 3] == bytes([0x01, 0x0C, 0x0C])
    prog[0x4960 - ORG] = 0x12
    log('fichas: %d personas, %d bytes en sector %d de los discos 2 y 3' % (len(lineas), len(datos), cur // 512))

def caras(discos, prog, huecos):
    """Pantallas de caras (WHO KILLED...?, WHO WILL BE INVESTIGATED?...) redibujadas en castellano (tools/caras_es.py).
    Ocupan más que las originales: van primero en su propia zona y lo que no cabe, en los huecos que deja el texto.
    Cada una se lee con 5 sectores (tabla 431Eh: sector+1, 0A00h, desplazamiento) a partir de B400h."""
    from caras_es import todas
    from caras import IMAGENES
    nuevas = todas()
    zonas = {2: [[949 * 512 + 0x17B, 965 * 512 + 0xEA]], 3: [[1263 * 512 + 0xA3, 1267 * 512 + 0x87]]}
    for d in (2, 3):
        for z in zonas[d]: discos[d][z[0]:z[1]] = bytes(z[1] - z[0])
        sitios = zonas[d] + sorted(huecos[d], key=lambda z: z[0] - z[1])
        for cod in sorted(c for c in nuevas if nuevas[c][0] == d):
            datos = nuevas[cod][1]
            for z in sitios:
                cur = z[0]
                if (cur % 512) + len(datos) > 0xA00: cur = (cur + 511) // 512 * 512
                if cur + len(datos) <= z[1]: break
            else: raise SystemExit('no cabe la pantalla de caras %02X' % cod)
            discos[d][cur:cur + len(datos)] = datos; z[0] = cur + len(datos)
            t = 0x431E + 6 * cod - ORG
            prog[t:t + 6] = (cur // 512 + 1).to_bytes(2, 'little') + (0x0A00).to_bytes(2, 'little') + (cur % 512).to_bytes(2, 'little')
            log('pantalla de caras %02X: %d bytes en disco %d sector %d + %X' % (cod, len(datos), d, cur // 512, cur % 512))

def estado(discos):
    """Pantalla «State of Investigation» (Valorar pesquisa, imagen F1h, disco 2) en castellano (tools/estado_es.py).
    Ocupa menos que la original: va en su mismo sitio y la tabla 431Eh no cambia."""
    from estado_es import nueva, SEC, OFF, FIN
    cab, datos, ln, P = nueva()
    a = SEC * 512 + OFF
    assert discos[2][a:a + 0x1A] == cab and len(datos) <= FIN - a
    discos[2][a:FIN] = datos + bytes(FIN - a - len(datos))
    log('estado de la pesquisa: %d bytes (original %d) en disco 2 sector %d + %X' % (len(datos), ln, SEC, OFF))

def presentacion(discos):
    """Rótulos «I Love You... Forever...» y «But...» de la presentación (disco 1, sectores 103-104), en castellano
    (tools/presenta_es.py, dibujos en es/presenta). Ocupan menos que los originales y van en su mismo sitio."""
    from presenta_es import nuevos
    for a, fin, cab, datos, ln in nuevos(bytes(discos[1])):
        assert discos[1][a:a + 0x1A] == cab and len(datos) <= fin - a
        discos[1][a:fin] = datos + bytes(fin - a - len(datos))
        log('presentación: rótulo %X, %d bytes (original %d)' % (a, len(datos), ln))

def entradilla(discos):
    """Entradilla de la pantalla de título («¡Ah! Washington...», disco 1, sector 153 + F6Eh) en castellano
    (tools/entradilla_es.py, texto en es/trad/entradilla.txt). Ocupa menos que la original y va en su mismo sitio."""
    from entradilla_es import nueva, A, FIN
    cab, datos, ln, P, ancho = nueva()
    assert discos[1][A:A + 0x1A] == cab and len(datos) <= FIN - A
    discos[1][A:FIN] = datos + bytes(FIN - A - len(datos))
    log('entradilla: %d bytes (original %d)' % (len(datos), ln))

def etiquetas_es():
    """Traducciones de es/trad/menus.txt -> {índice: [códigos de letra]}"""
    tr = {}
    for l in open(os.path.join(ES, 'trad', 'menus.txt'), encoding='utf-8').read().splitlines():
        if '|' in l and not l.startswith('#'):
            i, t = l.split('|', 1)
            for x, y in CAMBIOS.items(): t = t.replace(x, y)
            tr[int(i)] = [letra_menu(c) for c in t]
    return tr

# Fichas de partida (etiquetas 202-205, cabecera del sector 1260 de los discos y plantilla del cargador): 12 bytes,
# banderas, modo (0Ch/04h), 3 cifras del porcentaje (las escribe 0F97h con la tabla 285Fh; 8Ah = hueco), 00h,
# «ファイル» y el número (06h-09h). Pasan a ASCII: «A  0% F. 1». ETIQUETA copia tal cual el byte de banderas (80h).
FICHA_RE = re.compile(rb'\x0c\x8a\x8a\x05\x00\x68\x3e\x41\x7d([\x06-\x09])')
def ficha_es(m): return b'   0% F. ' + bytes([m.group(1)[0] + 0x2B])
def menus(prog, reglas, etq, sim):
    """Etiquetas de menú y listas (66ABh-70AAh, se copian a VRAM 1DC00h-1E5FFh). Letra c -> hueco 159+c (bandera 0).
    Van comprimidas con la misma tabla BPE (sin el código FFh); las deshace ETIQUETA al leerlas (gancho en 4A8Dh).
    Las 202-205 (ficheros de partida) se quedan como están: el juego las reescribe en VRAM (140Fh) con 48 bytes."""
    from menus import etiquetas
    sin_ff = reglas
    viejas = etiquetas(bytes(prog))[:206]
    nuevo = bytearray(); dirs = {}
    for k, (a, e) in enumerate(viejas):
        dirs[k] = 0xDC00 + len(nuevo)
        if k in etq and k < 202:
            nuevo += bytes([0]) + bytes(aplica_bpe(etq[k], sin_ff)) + bytes([0xFF])
        else:
            nuevo += FICHA_RE.sub(ficha_es, bytes(e)) + bytes([0xFF])
    log('menús: %d etiquetas traducidas, %d bytes de %d' % (len(etq), len(nuevo), 0xA00))
    if len(nuevo) > 0xA00: raise SystemExit('MENÚS DESBORDAN en %d bytes' % (len(nuevo) - 0xA00))
    blob = nuevo + bytes(0xA00 - len(nuevo))
    prog[0x66AB - ORG:0x66AB - ORG + 0xA00] = blob
    for a, k in ((0x4D7F, 56), (0x4E84, 56), (0x140F, 202)):
        viejo = {56: 0xDDD5, 202: 0xE3AD}[k]
        assert prog[a - ORG:a - ORG + 3] == bytes([0x21]) + viejo.to_bytes(2, 'little'), hex(a)
        prog[a + 1 - ORG:a + 3 - ORG] = dirs[k].to_bytes(2, 'little')
    # Cifras de las fichas de partida y del progreso (tabla 285Fh, hueco 8Ah en 0FB0h): ASCII, que la letra castellana tiene
    assert prog[0x285F - ORG:0x285F - ORG + 10] == bytes.fromhex('050607080984850a0b86') and prog[0x0FB0 - ORG:0x0FB2 - ORG] == bytes.fromhex('0e8a')
    prog[0x285F - ORG:0x285F - ORG + 10] = bytes(range(0x30, 0x3A)); prog[0x0FB1 - ORG] = 0x20
    # Modo de la ficha (1251h/1259h): sin deducción 80h,0Ch (kanji, hueco 12 con bandera 80h) -> espacio;
    # con deducción 00h,04h (hueco 159+4) -> «D» (hueco 159+44h, letra castellana)
    assert prog[0x1251 - ORG:0x1253 - ORG] == bytes([0x36, 0x0C]) and prog[0x1259 - ORG:0x125B - ORG] == bytes([0x36, 0x04])
    prog[0x1252 - ORG] = 0x20; prog[0x125A - ORG] = ord('D')
    assert prog[0x54BD - ORG:0x54BD - ORG + 3] == bytes([1, 6, 0])
    prog[0x54BD - ORG + 1] = 3                                                    # avance de 6 puntos
    # Cada glifo pintaba 12 puntos (fondo incluido): la última letra de una etiqueta de 18 se comía el borde derecho
    # del cuadro. Se quitan los 4 puntos de la derecha (EXPANDE_4 y EXPANDE_BAJO) y EXPANDE_8 (solo la usa GLIFO12)
    # saca 3 bytes en vez de 4: el glifo pinta 6 puntos, justo lo que ocupa la letra con su separación.
    for a, dest in ((0x549C, 0x54CF), (0x54AB, 0x54C8)):
        assert prog[a - ORG:a - ORG + 3] == bytes([0xCD]) + dest.to_bytes(2, 'little'), hex(a)
        prog[a - ORG:a - ORG + 3] = bytes(3)
    assert prog[0x54D3 - ORG:0x54D3 - ORG + 2] == bytes([0x06, 0x04])
    prog[0x54D3 - ORG + 1] = 3
    # Rótulo de las listas con cabecera (mapa de barrios, etc.): la cabecera es rayada y el texto en japonés dejaba
    # rayas a los lados; con 20 letras solo asomaban por la izquierda, como una «E». Se centra (CENTRA).
    assert prog[0x4DCE - ORG:0x4DCE - ORG + 3] == bytes([0xCD, 0x37, 0x54])
    prog[0x4DCF - ORG:0x4DCF - ORG + 2] = sim['CENTRA'].to_bytes(2, 'little')
    assert prog[0x4A8D - ORG:0x4A8D - ORG + 7] == bytes.fromhex('ed7877233c20f9')
    prog[0x4A8D - ORG:0x4A8D - ORG + 7] = bytes([0xCD]) + sim['ETIQUETA'].to_bytes(2, 'little') + bytes(4)

def sistema(prog, reglas, palabras):
    """Mensajes del sistema (22FEh-24E3h): 00 y luego cadenas acabadas en 00, codificadas como el diálogo."""
    tr = {}
    for l in open(os.path.join(ES, 'trad', 'sistema.txt'), encoding='utf-8').read().splitlines():
        if '|' in l and not l.startswith('#'):
            i, t = l.split('|', 1); tr[int(i)] = t
    out = bytearray([0])
    for k in sorted(tr):
        c, nl = codifica_texto(tr[k])
        out += bytes(aplica_bpe(pon_palabras(c, palabras), reglas)) + bytes([0])
    lim = 0x24E4 - 0x22FE
    if len(out) > lim: raise SystemExit('mensajes del sistema: %d bytes de %d' % (len(out), lim))
    prog[0x22FE - ORG:0x22FE - ORG + lim] = out + bytes(lim - len(out))
    log('mensajes del sistema: %d de %d bytes' % (len(out), lim))

JIS_P = {' ': 0x2121, ',': 0x2124, '.': 0x2125, ':': 0x2127, '?': 0x2129, '!': 0x212A, '/': 0x213F, '(': 0x214A,
         ')': 0x214B, '[': 0x214E, ']': 0x214F, '-': 0x215D, '#': 0x2174}
def a_jis(t):
    import unicodedata
    t = ''.join(c for c in unicodedata.normalize('NFD', t) if unicodedata.category(c) != 'Mn')
    out = bytearray()
    for c in t:
        if c.isdigit(): v = 0x2330 + int(c)
        elif 'A' <= c <= 'Z': v = 0x2341 + ord(c) - 65
        elif 'a' <= c <= 'z': v = 0x2361 + ord(c) - 97
        else: v = JIS_P[c]
        out += bytes([v >> 8, v & 0xFF])
    return out

def cargador(discos):
    """Mensajes del cargador (disco 1) y de los arranques de los discos 2 y 3. El original los dibujaba con KNJPRT
    (SUBROM 01BDh, ROM de kanji): sin ella (MSX2 europeos) salían barras. Ahora la rutina de cada letra es
    LD A,C / CALL GRPPRT (BIOS 008Dh) y cada letra va como el par 01h, ASCII (el bucle lee dos bytes y acaba en 00h)."""
    viejo_r = bytes.fromhex('afdd21bd01cd5f01c9'); nuevo_r = bytes.fromhex('79cd8d00c900000000')
    for d, a in ((1, 0x617), (2, 0x62F), (3, 0x29E)):
        assert discos[d][a:a + 9] == viejo_r, (d, hex(a))
        discos[d][a:a + 9] = nuevo_r
        # el color iba a ATRBYT (F3F2h), que usa KNJPRT; GRPPRT usa FORCLR (F3E9h)
        c = discos[d].find(bytes.fromhex('32f2f37c32b9fc'), a - 0x40, a)
        assert c > 0, d
        discos[d][c + 1] = 0xE9
    n = 0
    for l in open(os.path.join(ES, 'trad', 'cargador.txt'), encoding='utf-8').read().splitlines():
        if '|' not in l or l.startswith('#'): continue
        ide, t = l.split('|', 1); d, off = ide.split(':'); d = int(d[1]); off = int(off, 16)
        viejo = discos[d][off:discos[d].index(0, off)]
        assert all(0x20 <= ord(c) < 0x7F for c in t), ide
        nuevo = b''.join(bytes([1, ord(c)]) for c in t)
        if len(nuevo) > len(viejo): raise SystemExit('cargador %s: «%s» no cabe (%d > %d letras)' % (ide, t, len(nuevo) // 2, len(viejo) // 2))
        nuevo += bytes([1, 0x20]) * ((len(viejo) - len(nuevo)) // 2)
        discos[d][off:off + len(viejo)] = nuevo; n += 1
    log('cargador: %d mensajes' % n)

# ---------- final del juego (disco 1) ----------
FIN_PROG, FIN_DLG, FIN_DLG_MAX, FIN_EPI, FIN_EPI_MAX, FIN_COLS = 1296, 225 * 512, 8 * 512 + 0x1D3, 730 * 512 + 0x73, 0x600 - 0x73, 56
def final_juego(discos):
    """Final ante la tumba de Kennedy y epílogo: programa propio del disco 1 (sectores 1296-1331, en 0100h).
    Texto: diálogo (entrada 0 de la tabla 0999h, sectores 225-233 hasta 233:1D3h, donde empieza la entrada 1)
    y epílogo (entrada 23h, sector 730 + 73h). Rutina nueva es/motor/dc_fin.asm: C500h desde los sectores 1361-1364."""
    d1 = discos[1]
    r = subprocess.run([SJ, '--nologo', '--msg=war', '--sym=dc_fin.sym', 'dc_fin.asm'], cwd=os.path.join(ES, 'motor'), capture_output=True, text=True)
    if r.returncode: raise SystemExit('dc_fin.asm: ' + r.stdout + r.stderr)
    sim = {}
    for l in open(os.path.join(ES, 'motor', 'dc_fin.sym'), encoding='utf-8'):
        if ': EQU ' in l: k, v = l.split(': EQU '); sim[k.strip()] = int(v.strip(), 16)
    tr = {}
    for l in open(os.path.join(ES, 'trad', 'F1FIN.txt'), encoding='utf-8').read().splitlines():
        if '|' in l and not l.startswith('#'): i, t = l.split('|', 1); tr[i.strip()] = t
    def cod(t):
        for a, b in CAMBIOS.items(): t = t.replace(a, b)
        return [0x1A if c == '·' else letra(c) for c in t]
    def lineas(t):
        out, act = [], ''
        for w in t.split(' '):
            p = (act + ' ' + w) if act else w
            if len(p) <= FIN_COLS: act = p
            else: out.append(act); act = w
        return out + [act]
    dlg = []
    for k in range(1, 47):
        ls = lineas(tr['FD.%02d' % k]); s = []
        for j, l in enumerate(ls):
            if j: s.append(2)
            s += cod(l)
        dlg.append(s)
    epi = []
    for k in range(1, 105):
        t = tr.get('FE.%03d' % k, '')
        if len(t) > 44: raise SystemExit('epílogo FE.%03d demasiado largo' % k)     # ventana del epílogo: columnas 10-54
        epi.append(cod(' ' * (32 - len(t) // 2) + t) if t else [0x20])
    reglas = aprende_bpe(dlg + epi, list(range(0x7F, 0x100)))
    def bloque(seqs):
        b = bytearray()
        for s in seqs:
            s = aplica_bpe(s, reglas); assert 0 not in s; b += bytes(s) + b'\0\0'
        return b
    bd, be = bloque(dlg), bloque(epi)
    if len(bd) > FIN_DLG_MAX or len(be) > FIN_EPI_MAX: raise SystemExit('final: no cabe (%d/%d, %d/%d)' % (len(bd), FIN_DLG_MAX, len(be), FIN_EPI_MAX))
    d1[FIN_DLG:FIN_DLG + FIN_DLG_MAX] = bd + bytes(FIN_DLG_MAX - len(bd))
    d1[FIN_EPI:FIN_EPI + FIN_EPI_MAX] = be + bytes(FIN_EPI_MAX - len(be))
    # C500h: rutina + tabla BPE + fuente
    c = bytearray(open(os.path.join(ES, 'motor', 'dc_fin_c.bin'), 'rb').read())
    for a, b, k in reglas: o = sim['TABLA'] - 0xC500 + 2 * (k - 0x7F); c[o:o + 2] = bytes([a, b])
    s0 = screen0()
    for k in range(3, 0x7F):
        g = 0x07 if k == 0x1A else S0.get(k, k if 0x20 <= k <= 0x7E else 0x20)
        o = sim['FUENTE'] - 0xC500 + 8 * (k - 3)
        c[o:o + 8] = bytes(x & 0xFC for x in s0[g * 8:g * 8 + 8])
    assert len(c) <= 4 * 512 and set(d1[1361 * 512:1365 * 512]) == {0xE5}
    d1[1361 * 512:1361 * 512 + len(c)] = c
    # parches del programa del final
    def P(a): return FIN_PROG * 512 + a - 0x100
    a = open(os.path.join(ES, 'motor', 'dc_fin_a.bin'), 'rb').read()
    assert d1[P(0x121):P(0x130)] == bytes.fromhex('AFCDB80A21008511692A010012EDB0') and d1[P(0x121A):P(0x121D)] == bytes.fromhex('7EFEF9')
    assert d1[P(0x13E0)] == 0 and d1[P(0x175C)] == 0 and sim['FIN_ARRANQUE'] <= 0x175C
    d1[P(0x121):P(0x126)] = bytes([0xCD, 0xE0, 0x13, 0x18, 0x0A])
    d1[P(0x121A):P(0x121D)] = bytes([0xC3, sim['IMPRIME'] & 0xFF, sim['IMPRIME'] >> 8])
    d1[P(0x13E0):P(0x13E0) + len(a)] = a
    log('final: diálogo %d de %d bytes, epílogo %d de %d, %d pares BPE, rutina %d bytes en C500h' % (len(bd), FIN_DLG_MAX, len(be), FIN_EPI_MAX, len(reglas), len(c)))

ORD = [7, 3, 6, 2, 5, 1, 4, 0]
def slot12(filas):
    """filas: 12 enteros de 8 bits (bit 7 = punto 0, 6 puntos usados). Devuelve 18 bytes (puntos = 0)."""
    def px(f, i): return (f >> (7 - i)) & 1 if i < 8 else 0
    out = bytearray()
    for k in range(6):
        f1, f2 = filas[2 * k], filas[2 * k + 1]
        a = b = c = 0
        for i in range(8):
            a |= px(f1, i) << ORD[i]
            c |= px(f2, i) << ORD[i]
        for i in range(4):
            b |= px(f1, 8 + i) << ORD[i]
            b |= px(f2, 8 + i) << ORD[4 + i]
        out += bytes([a ^ 0xFF, b ^ 0xFF, c ^ 0xFF])
    return out

if __name__ == '__main__':
    main()
