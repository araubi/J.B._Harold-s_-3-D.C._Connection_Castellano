# -*- coding: utf-8 -*-
# Analiza los bloques de texto de D.C. Connection por las tablas 4156h (41) y 424Ch (35) del programa,
# en los discos 2 y 3. Bloque = registros «01 clave» + elementos acabados en «00 00»; fin = «01 00».
# Elemento = [guion F9 F9] texto  (el texto acaba en 00). Devuelve estructuras para extraer y reconstruir.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
PROG = open(os.path.join(BASE, 'orig', 'F2.dsk'), 'rb').read()[1080 * 512:1143 * 512]
def prog(a, n): return PROG[a - 0x100:a - 0x100 + n]
def tabla(dir_, n):
    t = []
    for k in range(n):
        e = prog(dir_ + 6 * k, 6)
        t.append((int.from_bytes(e[0:2], 'little') - 1, int.from_bytes(e[2:4], 'little'), int.from_bytes(e[4:6], 'little')))
    return t
TABLAS = {'A': tabla(0x4156, 41), 'B': tabla(0x424C, 35)}
def analiza(buf):
    """Devuelve (registros, fin) con registros = [(clave, [elementos])]; elemento = (guion o None, texto_bytes, extra_bytes)."""
    i = 0; regs = []
    while True:
        if buf[i] != 1: raise ValueError('se esperaba 01 en %X' % i)
        clave = buf[i + 1]; i += 2
        if clave == 0: return regs, i
        elems = []
        while buf[i] != 1 or not elems and False:
            j = buf.index(b'\x00\x00', i)
            while buf[j + 2:j + 3] == b'\x00' and False: j += 1
            it = buf[i:j]; i = j + 2
            k = it.find(b'\xf9\xf9')
            if k >= 0: elems.append((it[:k], it[k + 2:]))
            else: elems.append((None, it))
            if buf[i] == 1: break
        regs.append((clave, elems))
def bloques(disco):
    d = open(os.path.join(BASE, 'orig', disco + '.dsk'), 'rb').read()
    for nt, t in TABLAS.items():
        for k, (sec, ln, off) in enumerate(t):
            a = sec * 512 + off
            yield nt, k, sec, off, ln, d[a:a + ln]
if __name__ == '__main__':
    for disco in ('F2', 'F3'):
        for nt, k, sec, off, ln, buf in bloques(disco):
            try:
                regs, fin = analiza(buf)
                ne = sum(len(e) for c, e in regs)
                print('%s %s%02d sector %4d+%03X largo %5d: %3d registros %4d elementos, fin en %5d (sobran %d)' % (disco, nt, k, sec, off, ln, len(regs), ne, fin, ln - fin))
            except Exception as ex:
                print('%s %s%02d sector %4d+%03X: NO ES TEXTO (%s) %s' % (disco, nt, k, sec, off, ex, buf[:8].hex()))
