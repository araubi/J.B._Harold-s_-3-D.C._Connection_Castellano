#!/usr/bin/env python3
# Crea un parche IPS y comprueba que se aplica bien. araubi con Claude, 2026. MIT.
# uso: crea_ips.py disco_original.dsk disco_traducido.dsk parche.ips
import sys, hashlib
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from aplica_ips import aplica

def crea(a, b):
    assert len(b) >= len(a)
    out = bytearray(b'PATCH'); i = 0; n = len(b)
    while i < n:
        if i < len(a) and a[i] == b[i]: i += 1; continue
        j = i
        while j < n and j - i < 0xFFFF and (j >= len(a) or a[j] != b[j] or (j + 1 < n and j + 1 < len(a) and a[j + 1] != b[j + 1])): j += 1
        if i == 0x454F46: i -= 1     # «EOF» no puede ser un desplazamiento
        out += i.to_bytes(3, 'big') + (j - i).to_bytes(2, 'big') + b[i:j]; i = j
    return bytes(out + b'EOF')

if __name__ == '__main__':
    if len(sys.argv) != 4: sys.exit('uso: crea_ips.py original.dsk traducido.dsk parche.ips')
    a = open(sys.argv[1], 'rb').read(); b = open(sys.argv[2], 'rb').read()
    p = crea(a, b); assert aplica(a, p) == b
    open(sys.argv[3], 'wb').write(p)
    print(sys.argv[3], len(p), 'bytes; original', hashlib.sha1(a).hexdigest(), '-> traducido', hashlib.sha1(b).hexdigest())
