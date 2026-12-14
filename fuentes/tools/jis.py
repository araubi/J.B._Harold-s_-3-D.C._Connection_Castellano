# Decodificador del texto de D.C. Connection (deducido 1-12-2026)
# 21h-4Fh + byte: carácter JIS X 0208 (fila 21h-4Fh). 50h-A2h: hiragana JIS 2421h+(b-50h). A3h-FFh: códigos especiales.
def jis(a, b):
    try: return (b'\x1b$B' + bytes([a, b]) + b'\x1b(B').decode('iso2022_jp')
    except Exception: return '?'
def dec(buf, esp=None):
    i = 0; o = []
    while i < len(buf):
        b = buf[i]
        if 0x21 <= b <= 0x4F and i + 1 < len(buf): o.append(jis(b, buf[i + 1])); i += 2
        elif 0x50 <= b <= 0xA2: o.append(jis(0x24, b - 0x2F)); i += 1
        else: o.append((esp or {}).get(b, '[%02X]' % b)); i += 1
    return ''.join(o)
if __name__ == '__main__':
    import sys
    d = open(sys.argv[1], 'rb').read()
    a, n = int(sys.argv[2], 16), int(sys.argv[3], 16)
    print(dec(d[a:a + n]))
