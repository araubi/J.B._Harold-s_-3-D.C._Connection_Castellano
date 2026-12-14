# -*- coding: utf-8 -*-
# Etiquetas de menú de D.C. Connection (programa 66ABh-70AAh -> VRAM 1DC00h). Fuente de 12x12 transcrita.
import os, sys
KANJI = ('捜査出行電話休憩再開犯人推理酒注文部屋移動場立去相手様子見聞事件'
         '写真間関係考尾頼調情報者証拠品他呼何誰室内索続問突迫殺目的実段階'
         '評価結果地区墓無名戦士記念堂公園本前駅大学病院弁護務所社議員会館'
         '家魚市警察署長密誘惑消像雑誌射器裁判録帳鍵麻薬秘書類破札害死体残'
         '状況撃建捕紛失交友婚生活族仕財産恋父親取引争計画統領祖国中心知')
RESTO = ('。・？ーー0123478ABCDFIJKMRSTあいえかきくぐけさしすせぜそたちっつてでとどなにぬのはばぶべまみむめもるれを'
         'ァアィイウェエォオカキクグケゲコサシジスズセソタダチッツテデトドナニヌネノハバパビピフブプヘベホボポマ'
         'ミムメモャヤュユョヨラリルレロワンヴN569男女亡')
FONT = list(KANJI) + list(RESTO)
assert FONT[159] == '。' and FONT[289] == 'ヴ', (FONT[159], FONT[289])
def slot(s): return FONT[s] if s < len(FONT) else '〔%d〕' % s
def decodifica(e):
    """e = bytes de una etiqueta (sin FF). Devuelve el texto."""
    if not e: return ''
    flags = e[0]; out = []
    for i, c in enumerate(e[1:]):
        if i < 8:
            f = (flags >> (7 - i)) & 1
            out.append(slot(c) if f else slot(159 + c))
        else:
            out.append(slot(c - 0x80) if c >= 0x84 else slot(159 + c))
    return ''.join(out)
def etiquetas(prog_bytes):
    """prog_bytes = programa desde 0100h. Devuelve lista de (dirección, bytes) del bloque 66ABh-70AAh."""
    a = 0x66AB; fin = a + 0xA00; out = []
    while a < fin:
        j = prog_bytes.index(b'\xff', a - 0x100) + 0x100
        out.append((a, prog_bytes[a - 0x100:j - 0x100])); a = j + 1
    return out
if __name__ == '__main__':
    d = open(os.path.join(os.path.dirname(__file__), '..', 'orig', 'F2.dsk'), 'rb').read()[1080 * 512:1143 * 512]
    for k, (a, e) in enumerate(etiquetas(d)):
        print('%04X %3d %-20s %s' % (a, k, decodifica(e), e.hex()))
