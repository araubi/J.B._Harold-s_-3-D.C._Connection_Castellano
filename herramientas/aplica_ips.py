#!/usr/bin/env python3
# Aplica un parche IPS a un disco y comprueba las sumas SHA-1. araubi con Claude, 2026. MIT.
# uso: aplica_ips.py disco_original.dsk parche.ips disco_traducido.dsk
import sys, hashlib
# SHA-1 de los discos japoneses de partida y de los traducidos (v1.0)
SUMAS = {
    '9b2919c1c7725458305f8120975d94c2f6524d19': ('disco 1', '5d0a82346cfe97ebd3aaa66479bf9fb38dbe87ac'),
    '6a6e5caaf72d3f9285bf5adc11e90ab7242f22c7': ('disco 2', 'd1c60d4f1b48562fa2a8b97261d6dd2b083f3b9c'),
    'c2bf5d6aff3b5b676fccdd010eedd67a4a2523ff': ('disco 3', 'd1c4e307b49019da7cecc3b409e20789882dc8eb'),
}

def aplica(a, p):
    assert p[:5] == b'PATCH', 'no es un parche IPS'
    b = bytearray(a); i = 5
    while p[i:i + 3] != b'EOF':
        o = int.from_bytes(p[i:i + 3], 'big'); s = int.from_bytes(p[i + 3:i + 5], 'big'); i += 5
        if s == 0:
            r = int.from_bytes(p[i:i + 2], 'big'); v = p[i + 2]; i += 3; b[o:o + r] = bytes([v]) * r
        else:
            if o + s > len(b): b.extend(bytes(o + s - len(b)))
            b[o:o + s] = p[i:i + s]; i += s
    return bytes(b)

if __name__ == '__main__':
    if len(sys.argv) != 4: sys.exit('uso: aplica_ips.py original.dsk parche.ips traducido.dsk')
    a = open(sys.argv[1], 'rb').read()
    h = hashlib.sha1(a).hexdigest()
    if h not in SUMAS: sys.exit('el disco no es ninguno de los tres originales (SHA-1 %s)' % h)
    b = aplica(a, open(sys.argv[2], 'rb').read())
    if hashlib.sha1(b).hexdigest() != SUMAS[h][1]: sys.exit('el parche no corresponde a este disco (%s)' % SUMAS[h][0])
    open(sys.argv[3], 'wb').write(b)
    print('%s traducido: %s' % (SUMAS[h][0], sys.argv[3]))
