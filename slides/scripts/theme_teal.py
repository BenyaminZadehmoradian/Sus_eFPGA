"""Colour theme of the deck (owner 2026-12-01: version 'teal' of the colour proposal). Run AFTER every make_*.py and BEFORE
renumber.py: rewrites the colours of every slides/NN_*/slide.pptx in place (slide XML only, pictures untouched; chart
pictures get their colours from the make_*.py scripts themselves).
  CPU side (was grey) -> teal: fills 8C96A3 6B7280 A9B2BE B8C0CC D1D5DB 4B5563 5F6773 F2F4F7
  grey text 5B6472 / 6B7280 -> 475569; one green 2E7D32 (was also 1E8E3E, 1B7A2F); one red C62828 (was also B43030)
Idempotent: no target colour is also a source colour. Run from anywhere: python3 slides/scripts/theme_teal.py"""
import os
import re
import zipfile
from lxml import etree

SL = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
FILL = {'8C96A3': '00897B', '6B7280': '00796B', 'A9B2BE': '4DB6AC', 'B8C0CC': '80CBC4', 'D1D5DB': 'D7EFEC',
        '4B5563': '00695C', '5F6773': '00796B', 'F2F4F7': 'EFF7F6', 'B43030': 'C62828'}
FONT = {'5B6472': '475569', '6B7280': '475569', '1E8E3E': '2E7D32', '1B7A2F': '2E7D32', 'B43030': 'C62828', '1F1F1F': '1F2937',
        '8C96A3': '00897B', 'A9B2BE': '4DB6AC'}
assert not (set(FILL.values()) & set(FILL)) and not (set(FONT.values()) & set(FONT))
TEXT = (A + 'rPr', A + 'defRPr', A + 'endParaRPr')
total = 0
for d in sorted(x for x in os.listdir(SL) if x[:2].isdigit()):
    f = os.path.join(SL, d, 'slide.pptx')
    if not os.path.exists(f):
        continue
    zin = zipfile.ZipFile(f); items = [(it, zin.read(it.filename)) for it in zin.infolist()]; zin.close()
    n = 0; out = []
    for it, data in items:
        if re.match(r'ppt/slides/slide\d+\.xml$', it.filename):
            root = etree.fromstring(data)
            for c in root.iter(A + 'srgbClr'):
                v = c.get('val').upper()
                m = FONT if any(a.tag in TEXT for a in c.iterancestors()) else FILL
                if v in m:
                    c.set('val', m[v]); n += 1
            data = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
        out.append((it, data))
    if n:
        with zipfile.ZipFile(f, 'w', zipfile.ZIP_DEFLATED) as z:
            for it, data in out:
                z.writestr(it, data)
    total += n
print('theme teal: %d colours changed' % total)
