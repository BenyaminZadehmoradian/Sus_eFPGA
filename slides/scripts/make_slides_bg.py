"""Slides 2, 3, 4, 6, 7, 8, 9 and 29 from the owner's earlier deck (background_src.pptx, owner 2026-12-01), with every
number and name updated to the current state of this repository:
  latency model : only the case used for every design, R-U + W-full-U-dw (cpu_alone/config/cortex-a510-FSC.cfg lines)
  top module    : 16 outstanding, 32-bit addresses, m_axi buffers in LUT RAM (soc/accelerator_wrapper/README.md,
                  soc/method/worked_example.md step 2)
  benchmark     : gemm V0 vs the selected design V3001 (soc/fpga_designs/dse/gemm_dse.csv)
  top code      : soc/accelerator_wrapper/gemm/src/gemm_top.cpp (unchanged) + the build options
Run from anywhere: python3 slides/scripts/make_slides_bg.py  (then renumber.py and merge_slides.py)"""
import copy
import csv
import os

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches as I, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
SUS = os.path.abspath(os.path.join(HERE, '..', '..'))
SL = os.path.join(SUS, 'slides')
SRC = os.path.join(HERE, 'background_src.pptx')
DARK, GREY, BLUE = RGBColor(0x1F, 0x29, 0x37), RGBColor(0x5B, 0x64, 0x72), RGBColor(0x4A, 0x86, 0xE8)

PLAN = [(0, '02_background_carbon'), (1, '03_background_ncf'), (2, '04_project'), (3, '06_latency_model'),
        (4, '07_top_module'), (6, '08_top_code'), (5, '09_benchmark_gemm'), (7, '29_git_repository')]


def single(idx, folder):
    """One-slide copy of slide idx of the source deck."""
    p = Presentation(SRC)
    lst = p.slides._sldIdLst
    for i, sid in reversed(list(enumerate(list(lst)))):
        if i != idx:
            p.part.drop_rel(sid.rId); lst.remove(sid)
    os.makedirs(os.path.join(SL, folder), exist_ok=True)
    return p, p.slides[0], os.path.join(SL, folder, 'slide.pptx')


def shp(s, sid):
    return next(x for x in s.shapes if x.name.split(';')[1:2] == [str(sid)])


def runs(sh, pi):
    return sh.text_frame.paragraphs[pi].runs


def set_para(sh, pi, parts):
    """parts = [(text, size, bold, color)]: replace the runs of paragraph pi."""
    para = sh.text_frame.paragraphs[pi]
    for r in list(para.runs):
        r._r.getparent().remove(r._r)
    for t, sz, b, c in parts:
        r = para.add_run(); r.text = t; r.font.size = Pt(sz); r.font.bold = b; r.font.color.rgb = c


def set_lines(sh, lines):
    """Replace all paragraphs: lines = [[(text, size, bold, color), ...], ...]; keeps the first paragraph's format."""
    tf = sh.text_frame
    for para in list(tf.paragraphs)[1:]:
        para._p.getparent().remove(para._p)
    proto = copy.deepcopy(tf.paragraphs[0]._p)
    for i, parts in enumerate(lines):
        if i:
            tf._txBody.append(copy.deepcopy(proto))
        set_para(sh, i, parts)


def delete(s, *ids):
    for i in ids:
        x = shp(s, i); x._element.getparent().remove(x._element)


def move(s, sid, top):
    shp(s, sid).top = I(top)


# ------------------------------------------------------------------ 2, 3, 4: background and project (no numbers)
for idx, folder in PLAN[:3]:
    p, s, f = single(idx, folder)
    if folder == '04_project':          # title on one line
        for r in runs(shp(s, 66), 0):
            r.font.size = Pt(22)
    p.save(f)

# ------------------------------------------------------------------ 6: latency model, the case used for every design
p, s, f = single(3, '06_latency_model')
runs(shp(s, 108), 0)[1].text = '   CPU config file → ns'
runs(shp(s, 117), 0)[1].text = '   coherency path (Sniper)'
delete(s, 118, 120)                                   # R-EM, W-full-EM-dw: not used any more
set_lines(shp(s, 119), [[('R-U', 9, True, BLUE), ('   read, line in no cache', 7.5, False, GREY)],
                        [('TD + DRAM read', 7.5, False, DARK)], [('= 5 + 46.28 = 51.28 ns', 8.5, True, DARK)]])
set_lines(shp(s, 121), [[('W-full-U-dw', 9, True, BLUE), ('   write, line in no cache', 7.5, False, GREY)],
                        [('TD + DRAM write (B after the write)', 7.5, False, DARK)], [('= 5 + 46.28 = 51.28 ns', 8.5, True, DARK)]])
move(s, 119, 1.9); move(s, 121, 2.75)
nb = s.shapes.add_textbox(I(4.17), I(3.6), I(2.55), I(1.2)); nb.text_frame.word_wrap = True
set_lines(nb, [[('Used for every design (worst case):', 7.5, True, DARK)],
               [('inputs and output only in DRAM, nothing in any CPU cache', 7.5, False, GREY)]])
delete(s, 129, 130, 131, 135, 136, 137)              # table rows R-EM, W-full-EM-dw
for sid, top in ((132, 2.63), (133, 2.63), (134, 2.63), (138, 2.93), (139, 2.93), (140, 2.93)):
    move(s, sid, top)
set_lines(shp(s, 141), [[('cosim stall file (user_stall):', 7.5, True, GREY)],
                        [('"gmem_rd rd": "{ delay == 6; }"', 7, True, DARK)],
                        [('"gmem_wr wr": "{ delay == 6; }"', 7, True, DARK)]])
move(s, 141, 3.35)
p.save(f)

# ------------------------------------------------------------------ 7: top module, fixed interface
p, s, f = single(4, '07_top_module')
runs(shp(s, 151), 0)[1].text = 'read all  →  compute  →  write all  (sequential wrapper)'
runs(shp(s, 152), 0)[1].text = 'm1, m2, prod (32-bit addresses)  ·  ap_start → ap_done'
for sid in (153, 165):
    runs(shp(s, sid), 2)[0].text = 'burst 2 · outst. 16'
p.save(f)

# ------------------------------------------------------------------ 8: top code + build options
p, s, f = single(6, '08_top_code')
nb = s.shapes.add_textbox(I(0.92), I(3.85), I(4.0), I(0.75)); nb.text_frame.word_wrap = True
set_lines(nb, [[('built with', 7, True, GREY)],
               [('-DNUM_OUTSTANDING=16', 7, True, DARK), ('   (16 reads and 16 writes in flight)', 7, False, GREY)],
               [('config_interface -m_axi_addr64=false', 7, True, DARK), ('   (32-bit addresses)', 7, False, GREY)],
               [('config_interface -m_axi_buffer_impl lutram', 7, True, DARK), ('   (port buffers in LUT RAM)', 7, False, GREY)],
               [('config_interface -m_axi_conservative_mode=false', 7, True, DARK)]])
for r in [r for para in nb.text_frame.paragraphs for r in para.runs]:
    r.font.name = 'Courier New' if r.font.bold and r.text.strip()[:1] in '-c' else 'Arial'
p.save(f)

# ------------------------------------------------------------------ 9: benchmark, gemm V0 vs the selected design
R = {r['variant']: r for r in csv.DictReader(open(os.path.join(SUS, 'soc/fpga_designs/dse/gemm_dse.csv')))}
V, T0, T1 = 'V3001', int(R['V0']['T_compute']), int(R['V3001']['T_compute'])
assert R[V]['pragmas'] == ('set_directive_pipeline gemm/inner ; set_directive_unroll -factor 4 gemm/inner ; '
                           'set_directive_array_partition -type cyclic -factor 4 -dim 1 gemm_top a ; '
                           'set_directive_array_partition -type cyclic -factor 5 -dim 1 gemm_top b ; config_op mul -latency 3')
p, s, f = single(5, '09_benchmark_gemm')
runs(shp(s, 188), 0)[0].text = V
set_para(shp(s, 185), 1, [('compute {:,} cycles'.format(T0), 8, True, RGBColor(0x8C, 0x96, 0xA3))])
set_para(shp(s, 189), 0, [('selected design (lowest NCF of gemm)', 7.5, False, GREY)])
set_para(shp(s, 189), 1, [('compute {:,} cycles'.format(T1), 8, True, BLUE), ('  (%.2f× faster than V0)' % (T0 / T1), 8, True, DARK)])
PR = [('pipeline gemm/inner', 'start one inner iteration every cycle'),
      ('unroll -factor 4 gemm/inner', '4 multiply-adds of inner in parallel'),
      ('array_partition -type cyclic -factor 4 gemm_top a', 'a in 4 banks: a[64i + k] for 4 consecutive k hits 4 different banks'),
      ('array_partition -type cyclic -factor 5 gemm_top b', 'b in 5 banks: 5 is coprime with 64, so b[64k + j] for consecutive k hits different banks'),
      ('config_op mul -latency 3', 'every multiplier takes 3 cycles (shorter path for 100 MHz)')]
set_lines(shp(s, 190), [x for a, b in PR for x in ([(a, 7, True, DARK)], [('   → ' + b, 7, False, GREY)])])
p.save(f)

# ------------------------------------------------------------------ 29: git repository
p, s, f = single(7, '29_git_repository')
URL = 'https://github.com/BenyaminZadehmoradian/Sus_eFPGA'
tb = s.shapes.add_textbox(I(0.9), I(1.0), I(8.5), I(3.8)); tb.text_frame.word_wrap = True
ROWS = [('benchmarks/', 'the 9 MachSuite kernels (unchanged) and their full-range input data'),
        ('cpu_alone/', 'CPU-only runs: Sniper config file, Sniper simulation, McPAT energy'),
        ('soc/accelerator_wrapper/', 'top code of each benchmark (interface + read all → compute → write all)'),
        ('soc/fpga_designs/', 'DSE tables of every design tried and the selected designs'),
        ('soc/cpu_reads_result/', 'CPU reading the FPGA output from DRAM'),
        ('soc/method/', 'how every number is estimated, with a worked example'),
        ('soc/sustainability/', 'implementation results, NCF tables and figures of all scenarios'),
        ('slides/', 'this deck and the scripts that make it')]
set_lines(tb, [[('All results, code and data:', 12, True, DARK)], [(URL, 12, True, BLUE)], [(' ', 6, False, DARK)]]
          + [[(a, 9, True, BLUE), ('   ' + b, 9, False, DARK)] for a, b in ROWS])
tb.text_frame.paragraphs[1].runs[0].hyperlink.address = URL
p.save(f)
print('new slides:', [f for _, f in PLAN], 'gemm V0 %d, %s %d cycles' % (T0, V, T1))
