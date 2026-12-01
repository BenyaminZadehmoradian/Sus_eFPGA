"""The four parts of the talk (owner 2026-12-01): number, name, colour, divider folder. A slide belongs to the last divider
folder (NN_sec_*) before it; title, contents, dividers and the git slide have no part."""
import os
from pptx.dml.color import RGBColor

SECTIONS = [('01', 'Introduction', RGBColor(0x2E, 0x7D, 0x32), 'sec_introduction'),
            ('02', 'Related Works', RGBColor(0x4A, 0x86, 0xE8), 'sec_related_works'),
            ('03', 'Methodology', RGBColor(0xE8, 0x74, 0x3B), 'sec_methodology'),
            ('04', 'Results', RGBColor(0xC6, 0x28, 0x28), 'sec_results')]
NO_PART = ('title', 'contents', 'git_repository', 'backup')


def folders(sl):
    return sorted(d for d in os.listdir(sl) if d[:2].isdigit() and os.path.isdir(os.path.join(sl, d)))


def part_of(sl):
    """{folder: index into SECTIONS or None}."""
    cur, out = None, {}
    keys = [s[3] for s in SECTIONS]
    for d in folders(sl):
        name = d[3:]
        if name in keys:
            cur = keys.index(name); out[d] = None
        elif name in NO_PART:
            out[d] = None
        else:
            out[d] = cur
    return out


def ranges(sl):
    """{index: (first slide, last slide)} of the content slides of each part."""
    r = {}
    for d, i in part_of(sl).items():
        if i is not None:
            a, b = r.get(i, (99, 0)); r[i] = (min(a, int(d[:2])), max(b, int(d[:2])))
    return r
