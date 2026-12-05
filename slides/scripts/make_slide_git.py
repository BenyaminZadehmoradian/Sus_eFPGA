"""Slide 32: the GIT repository, with the folder structure the owner chose on 2026-12-01 (numbered in the order of the
work, every folder README.md + data/ + scripts/ + figures/, plus 6_paper/). Applied to the repository on 2026-12-05 with
one change (owner 20:58): folders 1-5 are inside simulation/, next to paper/ and slides/. The slide itself is not
rebuilt yet (owner: slides untouched for now). Run from anywhere: python3 slides/scripts/make_slide_git.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_ab_slides as MS  # noqa: E402
from slide_shapes import rect, MSO_SHAPE, MSO_ANCHOR, LB, PANEL, DARK, BLUE, C  # noqa: E402

GRN = C(0x2E, 0x7D, 0x32)
URL = 'https://github.com/BenyaminZadehmoradian/Sus_eFPGA'
TREE = [('Sus_eFPGA/', None, DARK),
        ('  README.md', 'start here: question, method, main results, how to rebuild', DARK),
        ('  1_benchmarks/', 'the 9 MachSuite kernels, what we changed, input data, golden output', BLUE),
        ('  2_cpu_alone/', 'CPU-only runs: Sniper config, harness, time and energy', BLUE),
        ('  3_fpga/', None, BLUE),
        ('    interface/', 'the top code, the same for every benchmark', BLUE),
        ('    design_space/', 'every design tried: pragmas, cycles, resources', BLUE),
        ('    implementation/', 'routed designs: timing, resources, power, output checks', BLUE),
        ('  4_soc/', 'SoC model: latency, energy, CPU reads the result', BLUE),
        ('  5_sustainability/', 'NCF: one benchmark, intermittent, co-resident, reprogramming', BLUE),
        ('  6_paper/', 'the paper: text, its figures and tables (made from the folders above)', BLUE),
        ('  7_slides/', 'this deck and the scripts that make it', BLUE)]

f, p, s = MS.fresh('37_git_repository', '32', 'GIT Repository')
t = MS.text(s, 0.8, 0.85, 8.8, 0.45, [('All results, code and data:  ', 12, True), (URL.replace('https://', ''), 12, True)])
rect(s, 0.8, 1.3, 8.8, 2.55, PANEL, [[(a.ljust(22), 9, True, col, 'm')] + ([(b, 8, False, DARK)] if b else []) for a, b, col in TREE],
     shape=MSO_SHAPE.ROUNDED_RECTANGLE, anchor=MSO_ANCHOR.MIDDLE)
rect(s, 0.8, 3.95, 8.8, 0.55, LB, [[('Every folder has the same four parts:  ', 9, True, DARK), ('README.md', 9, True, GRN, 'm'),
                                    ('  what and why   ', 8, False, DARK), ('data/', 9, True, GRN, 'm'), ('  csv   ', 8, False, DARK),
                                    ('scripts/', 9, True, GRN, 'm'), ('  how it was made   ', 8, False, DARK),
                                    ('figures/', 9, True, GRN, 'm'), ('  pictures', 8, False, DARK)]],
     shape=MSO_SHAPE.ROUNDED_RECTANGLE, anchor=MSO_ANCHOR.MIDDLE)
for sh in s.shapes:   # the link is clickable
    if sh.has_text_frame:
        for para in sh.text_frame.paragraphs:
            for r in para.runs:
                if r.text == URL.replace('https://', ''):
                    r.hyperlink.address = URL
p.save(f)
print('slide 32: git repository, %d tree lines' % len(TREE))
