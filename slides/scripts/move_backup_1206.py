"""Owner 2026-12-06 11:55: slides 10, 15 and 31 (numbers of the 53-slide deck) go to the backup, after the last backup
page, as B3, B4, B5 (their order kept); the other numbered slides are renumbered NN/TT. Runs on the deck of
splice_owner_1206b.py, BEFORE template_1206.py (which then draws the new numbers).
  python3 slides/scripts/move_backup_1206.py <in.pptx> <out.pptx> [numbers, default 10,15,31]"""
import os
import re
import sys

from pptx import Presentation

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tpl_common import EMU, page_num, text  # noqa: E402


def number_shape(s):
    for sh in s.shapes:
        t = text(sh)
        if sh.name.endswith('!!num') or (re.fullmatch(r'\d\d/\d\d|B\d+', t) and sh.top > 4.3 * EMU):
            return sh
    return None


def set_text(sh, t):
    para = sh.text_frame.paragraphs[0]
    runs = para.runs
    runs[0].text = t
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


def main(src, dst, nums='10,15,31'):
    move = [int(x) for x in nums.split(',')]
    prs = Presentation(src)
    slides = list(prs.slides)
    ids = prs.slides._sldIdLst
    entries = list(ids)
    nb = sum(1 for s in slides if isinstance(page_num(s)[0], str) and page_num(s)[0].startswith('B'))
    moved = [k for k, s in enumerate(slides) if page_num(s)[0] in move]
    assert sorted({page_num(slides[k])[0] for k in moved}) == sorted(move), 'a number was not found'
    for k in moved:                                # to the end, in their order
        ids.remove(entries[k]); ids.append(entries[k])
    b = {}
    for k in moved:
        n = page_num(slides[k])[0]
        b.setdefault(n, 'B%d' % (nb + 1 + len(b)))
        set_text(number_shape(slides[k]), b[n])
    kept = sorted({page_num(s)[0] for k, s in enumerate(slides) if k not in moved and isinstance(page_num(s)[0], int)})
    new = {n: i + 1 for i, n in enumerate(kept)}
    tot = len(kept)
    for k, s in enumerate(slides):
        n = page_num(s)[0]
        if k not in moved and isinstance(n, int):
            set_text(number_shape(s), '%02d/%02d' % (new[n], tot))
    prs.save(dst)
    print('moved to backup:', b, '; numbered slides', tot, '; pages', len(slides))


if __name__ == '__main__':
    main(*sys.argv[1:])
