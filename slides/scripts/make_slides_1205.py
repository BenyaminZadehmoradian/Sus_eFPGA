"""Two new slides in the style of the owner's slides of 2026-12-05 (13.33 x 7.5 in; owner 22:09):
  1. FPGA power: how the power of the FPGA part is measured (simulation/4_soc/estimation_method_dram_case.md section 8)
  2. Reading the CSV files of the repository
Template = the owner's 'Conversion to FPGA cycles' slide (master/owner_1205/latency_model.pptx, slide 3): its frame
(side bar, logos, section footer, page number) is kept, everything else is drawn here. Numbers of the power example are
read from simulation/3_fpga/implementation/data/implementation_results.csv (aes V3301).
  python3 slides/scripts/make_slides_1205.py   ->  slides/master/owner_1205/new_slides.pptx (2 slides)
"""
import copy
import csv
import io
import os

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
SUS = os.path.abspath(os.path.join(HERE, '..', '..'))
OWN = os.path.join(SUS, 'slides', 'master', 'owner_1205')
DARK, GREY, PANEL, BLUE, LIGHT, ORANGE, TEAL = (RGBColor(0x1F, 0x29, 0x37), RGBColor(0x47, 0x55, 0x69),
                                              RGBColor(0xF4, 0xF7, 0xFC), RGBColor(0x1E, 0x64, 0xC8),
                                              RGBColor(0xA9, 0xC4, 0xF5), RGBColor(0xE8, 0x74, 0x3B),
                                              RGBColor(0x0F, 0x76, 0x6E))
FRAME = {'Shape 0', 'Text 1', 'Image 0', 'Image 1'} | {'Text %d' % i for i in range(2, 12)}

src = Presentation(os.path.join(OWN, 'latency_model.pptx'))
tmpl = src.slides[2]
ids = src.slides._sldIdLst
OLD = list(ids)                     # the owner's three slides: removed at the end (only the new ones are saved)


def new_slide(side_title, title, frame):
    """a new slide with the frame (side bar, logos, footer, page number, title) of the owner's slide 'frame'"""
    s = src.slides.add_slide(tmpl.slide_layout)
    for sh in list(s.shapes):
        sh._element.getparent().remove(sh._element)
    E = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed'
    for sh in frame.shapes:
        if sh.name in FRAME:
            el = copy.deepcopy(sh._element)
            for node in el.iter():
                rid = node.get(E)
                if rid:
                    _, new = s.part.get_or_add_image_part(io.BytesIO(frame.part.rels[rid].target_part.blob))
                    node.set(E, new)
            s.shapes._spTree.append(el)
    for sh in s.shapes:
        if sh.name == 'Text 1':
            sh.text_frame.paragraphs[0].runs[0].text = side_title
        if sh.name == 'Text 11':
            sh.text_frame.paragraphs[0].runs[0].text = title
    return s


def box(s, x, y, w, h, fill=None, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE):
    b = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        b.fill.background()
    else:
        b.fill.solid(); b.fill.fore_color.rgb = fill
    if line is None:
        b.line.fill.background()
    else:
        b.line.color.rgb = line; b.line.width = Pt(1)
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        b.adjustments[0] = 0.08
    b.shadow.inherit = False
    return b


def text(s, x, y, w, h, runs, size=13, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font='Inter'):
    """runs: list of paragraphs; a paragraph = list of (text, color, bold[, size, font])"""
    t = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = t.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.04); tf.margin_top = tf.margin_bottom = Inches(0.02)
    for i, para in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        for r in para:
            run = p.add_run(); run.text = r[0]
            run.font.color.rgb = r[1]; run.font.bold = r[2]
            run.font.size = Pt(r[3] if len(r) > 3 else size); run.font.name = r[4] if len(r) > 4 else font
    return t


# ---------- slide 1: FPGA power ----------
imp = {(r['benchmark'], r['variant']): r for r in csv.DictReader(open(os.path.join(
    SUS, 'simulation', '3_fpga', 'implementation', 'data', 'implementation_results.csv')))}
a = imp[('aes', 'V3301')]
T = float(a['T_soc_us']); E_dyn = float(a['E_accel_dyn_uJ']); E_st = float(a['E_efpga_static_uJ'])
P_st = float(a['P_fpga_static_W']); s_pct = float(a['u_max_pct'])
assert abs(P_st * s_pct / 100 * T - E_st) < 0.0006, (P_st, s_pct, T, E_st)
parts = [(n, float(a['E_fpga_dyn_%s_uJ' % k])) for n, k in (('clocks', 'clocks'), ('signals', 'signals'),
                                                             ('logic', 'logic'), ('BRAM', 'bram'))]

s = new_slide('FPGA power', 'FPGA power: how it is measured', tmpl)
text(s, 1.11, 1.86, 11.6, 0.3, [[('Only the FPGA part (the accelerator) gets a power number; '
                                  'clock converter and adapter count with their cycles only.', GREY, False)]], 13)
steps = [('1', 'Routed design', 'Vivado place and route', 'at 100 MHz [6]'),
         ('2', 'Netlist simulation', 'routed netlist in the SoC test bench,', 'output = RTL at every clock'),
         ('3', 'One activity file', 'SAIF of the whole run: first CPU', 'command → CPU knows the end'),
         ('4', 'report_power', 'SAIF read in; typical 1.0 V,', '25 °C ambient [6]'),
         ('5', 'Energy', 'dynamic: accelerator × time', 'static: chip static × s × time')]
x0, w, gap = 1.11, 2.18, 0.17
for i, (n, t1, t2, t3) in enumerate(steps):
    x = x0 + i * (w + gap)
    box(s, x, 2.3, w, 1.6, PANEL)
    c = box(s, x + 0.15, 2.45, 0.42, 0.42, BLUE if i < 4 else ORANGE, shape=MSO_SHAPE.OVAL)
    text(s, x + 0.15, 2.5, 0.42, 0.32, [[(n, RGBColor(0xFF, 0xFF, 0xFF), True)]], 14, PP_ALIGN.CENTER)
    text(s, x + 0.65, 2.5, w - 0.7, 0.35, [[(t1, DARK, True)]], 14)
    text(s, x + 0.15, 3.0, w - 0.25, 0.8, [[(t2, GREY, False)], [(t3, GREY, False)]], 11)
    if i < 4:
        text(s, x + w - 0.02, 2.86, gap + 0.04, 0.3, [[('›', LIGHT, True)]], 18, PP_ALIGN.CENTER)

box(s, 1.11, 4.15, 7.3, 1.95, PANEL)
text(s, 1.33, 4.27, 7.0, 0.3, [[('EXAMPLE: AES V3301, ONE RUN = %.3f µs' % T, GREY, True)]], 12)
dyn_parts = ' · '.join('%s %.4f' % (n, v) for n, v in parts)
text(s, 1.33, 4.62, 7.0, 1.4, [
    [('Dynamic (accelerator)  ', BLUE, True), ('%.1f mW × %.3f µs = %.4f µJ' % (E_dyn / T * 1000, T, E_dyn), DARK, False)],
    [('    %s µJ' % dyn_parts, GREY, False, 11)],
    [('Static (eFPGA share)  ', ORANGE, True),
     ('%.1f mW × s %.2f %% (%s) × %.3f µs = %.4f µJ' % (P_st * 1000, s_pct, a['u_max_resource'], T, E_st), DARK, False)],
    [('Nets with activity from the SAIF  ', TEAL, True), ('%s %%' % a['saif_nets_annotated_pct_min'], DARK, False)]], 13)
box(s, 8.6, 4.15, 4.06, 1.95, DARK)
text(s, 8.82, 4.27, 3.7, 0.3, [[('LIMITS', LIGHT, True)]], 12)
text(s, 8.82, 4.6, 3.7, 1.45, [[('• no glitch power (functional simulation) [6]', PANEL, False)],
                               [('• nets missing in the SAIF get Vivado default rates', PANEL, False)],
                               [('• s = largest of LUT, FF, BRAM, DSP % of the routed design', PANEL, False)]], 12)

# ---------- slide 2: reading the CSV files ----------
s = new_slide('Repository', 'Reading the CSV files of the repository',
              Presentation(os.path.join(OWN, 'benchmarks.pptx')).slides[1])   # frame with 04 Results highlighted
text(s, 1.11, 1.86, 11.6, 0.55, [[('One row per item, a header row, the unit in the column name: ', GREY, False),
                                  ('_us', BLUE, True), (' µs · ', GREY, False), ('_uJ', BLUE, True), (' µJ · ', GREY, False),
                                  ('_W', BLUE, True), (' W · ', GREY, False), ('_pct', BLUE, True), (' % · ', GREY, False),
                                  ('_ns', BLUE, True), (' ns.  Every column is explained in ', GREY, False),
                                  ('csv_columns.md', BLUE, True), (' next to the file.', GREY, False)]], 13)
rows = [('simulation/2_cpu_alone/data/cpu_dram_case_end_to_end.csv', 'benchmark', 'end_to_end_time_us, end_to_end_E_cpu_total_uJ'),
        ('simulation/3_fpga/design_space/data/dse/<b>/all_columns.csv', 'design tried', 'pragma_summary, T_compute, LUT_pct, eligible, vivado_rejected'),
        ('simulation/3_fpga/design_space/data/selected_variants.csv', 'selected design', 'rules, soc_end_to_end_us_predicted, WNS_100MHz_ns'),
        ('simulation/3_fpga/implementation/data/implementation_results.csv', 'routed design', 'status_*, WNS_100MHz_ns, u_max_pct, E_accel_dyn_uJ'),
        ('simulation/4_soc/data/cpu_reads_result.csv', 'benchmark × compiler level', 'time_us, E_cpu_total_uJ (CPU reads the result)'),
        ('simulation/5_sustainability/data/single_design_ncf.csv', 'design × α', 's, T_soc_e2e_us, E_soc_e2e_total_uJ, NCF_fw'),
        ('simulation/5_sustainability/data/multi_design_ncf.csv', 'set × scenario × α × policy', 'k, variants, s_set, NCF_fw')]
for f, _, _ in rows:
    assert os.path.exists(os.path.join(SUS, f.replace('<b>', 'aes'))), f
gt = s.shapes.add_table(len(rows) + 1, 3, Inches(1.11), Inches(2.5), Inches(11.55), Inches(3.0))
tb = gt.table
for j, wd in enumerate((5.6, 2.2, 3.75)):
    tb.columns[j].width = Inches(wd)
for i, r in enumerate([('file', 'one row per', 'read first')] + rows):
    for j, v in enumerate(r):
        c = tb.cell(i, j); c.text = v
        c.fill.solid(); c.fill.fore_color.rgb = BLUE if i == 0 else (PANEL if i % 2 else RGBColor(0xFF, 0xFF, 0xFF))
        c.margin_top = c.margin_bottom = Inches(0.03)
        for p in c.text_frame.paragraphs:
            for run in p.runs:
                run.font.size = Pt(12 if i == 0 else 11); run.font.bold = i == 0
                run.font.name = 'JetBrains Mono' if (i and j != 1) else 'Inter'
                run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF) if i == 0 else (DARK if j != 2 else GREY)
best = min((r for r in csv.DictReader(open(os.path.join(SUS, 'simulation', '5_sustainability', 'data', 'single_design_ncf.csv')))
            if r['benchmark'] == 'aes' and r['alpha'].startswith('0.5') and r['faster_than_cpu_e2e'] == 'yes'),
           key=lambda r: float(r['NCF_fw']))
box(s, 1.11, 5.75, 11.55, 0.55, PANEL)
text(s, 1.3, 5.83, 11.2, 0.4, [[('Example  ', ORANGE, True), ('best aes design: single_design_ncf.csv, benchmark = aes, alpha = 0.5, '
                                 'faster_than_cpu_e2e = yes, smallest NCF_fw  →  ', DARK, False),
                                ('%s (%.3f)' % (best['variant'], float(best['NCF_fw'])), BLUE, True)]], 12)

for sid in OLD:
    src.part.drop_rel(sid.rId); ids.remove(sid)
out = os.path.join(OWN, 'new_slides.pptx')
src.save(out)
print('written', out, 'aes V3301: T %.3f us, E_dyn %.4f uJ, static %.4f uJ; best aes %s' % (T, E_dyn, E_st, best['variant']))
