# -*- coding: utf-8 -*-
# Extrae el texto de cada bloque (tablas 4156h=A y 424Ch=B) a es/jp/<bloque>.txt, una línea por elemento:
#   ID|texto japonés      ID = registro(clave hex).elemento   ;  «FE» = elemento que remite a otro (no se traduce)
# Bloques: 2Ann/2Bnn solo en el disco 2, 3Ann/3Bnn solo en el 3, CAnn/CBnn iguales en los dos.
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bloques import bloques, analiza, BASE, prog
from jis import dec
DIC = {}; i = 0x24E5
for k in range(0xA3, 0x100):
    j = prog(i, 0x400).index(0); DIC[k] = dec(prog(i, j)); i += j + 1
DIC[0xF9] = '？'; DIC[0xFE] = '〔FE〕'
def texto(t):
    return dec(t.replace(b'\x21\x73', b'\x01'), {**DIC, 0x01: '¶'})
validos = {}
for disco in ('F2', 'F3'):
    for nt, k, sec, off, ln, buf in bloques(disco):
        try: regs, fin = analiza(buf)
        except Exception: continue
        validos.setdefault((nt, k), {})[disco] = (sec, off, ln, buf[:fin], regs)
indice = {}; tot = 0
os.makedirs(os.path.join(BASE, 'es', 'jp'), exist_ok=True)
def hazlo(nombre, nt, k, sec, off, ln, raw, regs):
    global tot
    lin = []
    for r, (clave, elems) in enumerate(regs):
        for e, (g, t) in enumerate(elems):
            lin.append('%02X.%02d|%s' % (clave, e, texto(t)))
    open(os.path.join(BASE, 'es', 'jp', nombre + '.txt'), 'w', encoding='utf-8').write('\n'.join(lin) + '\n')
    indice[nombre] = dict(tabla=nt, entrada=k, sector=sec, desp=off, largo=ln, bytes=len(raw), elementos=len(lin))
    tot += len(raw)

for (nt, k), dd in sorted(validos.items()):
    if 'F2' in dd and 'F3' in dd and dd['F2'][3] == dd['F3'][3]:
        grupos = [('C%s%02d' % (nt, k), dd['F2'])]
    else:
        grupos = [('%s%s%02d' % (d[1], nt, k), v) for d, v in dd.items()]
    for nombre, (sec, off, ln, raw, regs) in grupos:
        hazlo(nombre, nt, k, sec, off, ln, raw, regs)
json.dump(indice, open(os.path.join(BASE, 'es', 'bloques.json'), 'w'), indent=1)
print(len(indice), 'bloques,', tot, 'bytes')
