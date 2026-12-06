"""Owner's deck of 2026-12-02 with the data of 2026-12-03 (all designs again with the generic names, md_knn = fixed point).

    python3 slides/scripts/refresh_master_data.py      ->  slides/master/owner_2026-12-02_data_2026-12-03.pptx
    python3 slides/scripts/rework_1202.py slides/master/owner_2026-12-02_data_2026-12-03.pptx

Only DATA changes; the owner's layout stays as it is:
  * every chart picture of the master is replaced by the same picture made again from the current tables
    (make_ab_slides.py, make_ratio_slides.py, make_slide_acct.py, make_slide09.py; same pixel size, checked);
    MEDIA = which master picture is which generated file (matched by sha1 when the master was made, 2026-12-02);
  * the numbers written as text in the master (benchmark table, comparing-scenario NCF, co-resident table) are
    computed here from the same tables and written into the same shapes.
The message texts are written by rework_1202.py (checked there against ab_data.py)."""
import csv
import os
import shutil
import sys
import zipfile

from PIL import Image
from pptx import Presentation

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ab_data as AB  # noqa: E402

SL = os.path.join(AB.SUS, 'slides')
SRC = os.path.join(SL, 'master', 'owner_2026-12-02.pptx')
OUT = os.path.join(SL, 'master', 'owner_2026-12-02_data_2026-12-03.pptx')
MEDIA = {'image8.png': '18_soc_accounting/example_aes.png', 'image9.png': '22_one_benchmark/ncf_one_benchmark.png',
         'image12.png': '23_one_benchmark_smax/alpha_smax.png', 'image14.png': '24_critical_power/pc.png',
         'image19.png': '26_intermittent/fc_new.png', 'image30.png': '28_reprogramming/reprogram_new.png',
         'image31.png': '29_reprogram_ncf/reprogram_ncf_bars.png', 'image33.png': '30_reprogram_smax/smax_rp.png',
         'image36.png': '32_coresident/coresident_new.png', 'image37.png': '33_coresident_ncf/coresident_ncf_bars.png',
         'image39.png': '34_coresident_smax/smax_co.png', 'image40.png': '39_reprogram_ratio/ratio_ab.png',
         'image41.png': '40_coresident_ratio/ratio_ab.png'}

# ---- 1. pictures
tmp = OUT + '.tmp'
with zipfile.ZipFile(SRC) as zi, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        data = zi.read(it.filename)
        base = os.path.basename(it.filename)
        if it.filename.startswith('ppt/media/') and base in MEDIA:
            new = os.path.join(SL, MEDIA[base])
            import io
            assert Image.open(io.BytesIO(data)).size == Image.open(new).size, (base, new)
            data = open(new, 'rb').read()
        zo.writestr(it, data)

# ---- 2. numbers written as text
p = Presentation(tmp)


def put(slide_no, name, text):
    sh = [x for x in p.slides[slide_no - 1].shapes if x.name == name]
    assert len(sh) == 1, (slide_no, name)
    runs = [r for para in sh[0].text_frame.paragraphs for r in para.runs]
    runs[0].text = text
    for r in runs[1:]:
        r.text = ''


# slide 36 (deck 21): faster benchmarks, same rule as make_slide05.py (lowest NCF_fw_A at alpha 0.5, faster designs only)
best = {}
for r in csv.DictReader(open(AB.SD + '/data/single_design_ncf.csv')):
    if float(r['alpha']) == 0.5 and r['faster_than_cpu_e2e'] == 'yes' and (
            r['benchmark'] not in best or float(r['NCF_fw_A']) < float(best[r['benchmark']]['NCF_fw_A'])):
        best[r['benchmark']] = r
NDSE = {b: sum(1 for _ in csv.DictReader(open(AB.SUS + '/simulation/3_fpga/design_space/data/dse/%s/all_columns.csv' % b))) for b in best}
fast = sorted(((b, r['variant'], float(r['T_cpu_e2e_us']), float(r['T_soc_e2e_us'])) for b, r in best.items()),
              key=lambda x: -x[2] / x[3])
assert len(fast) == 9
for i, (b, v, c, t) in enumerate(fast):
    n0 = 2005562358 + 6 * i
    for k, txt in enumerate((AB.NAME.get(b, b), str(NDSE[b]), v, '%.1f' % c, '%.1f' % t, '%.2f×' % (c / t))):
        put(36, 'Rectangle %d' % (n0 + k), txt)
    print('slide 36', AB.NAME.get(b, b), NDSE[b], v, '%.1f %.1f %.2f' % (c, t, c / t))

# slide 34 (deck 19): NCF of aes V3301, A and B
d = [x for x in AB.table() if (x['benchmark'], x['variant']) == ('aes', 'V3301')][0]
for m, first in (('A', 2005562411), ('B', 2005562415)):
    for k, a in enumerate(AB.ALPHAS):
        put(34, 'Rounded Rectangle %d' % (first + k), '%.3f' % d['ncf'][(m, a)])
print('slide 34', {(m, a): round(d['ncf'][(m, a)], 3) for m in AB.MODES for a in AB.ALPHAS})

# slides 49 / 56 (deck 31 / 36): largest sustainable set, own vs joint, A and B
for slide_no, scen in ((49, 'reprogram'), (56, 'coresident')):
    tbl = [x for x in p.slides[slide_no - 1].shapes if getattr(x, 'has_table', False) and x.has_table][0].table
    for ri, a in enumerate(('0.2', '0.5', '0.8'), start=1):
        vals = []
        for m in AB.MODES:
            R = [r for r in AB.sets(m) if r['scenario'] == scen and r['alpha'].startswith(a) and float(r['NCF_fw']) < 1]
            for pol in ('own', 'min_ncf'):
                vals.append(max([int(r['k']) for r in R if r['policy'] == pol], default=0))
        for ci, v in enumerate(vals, start=1):
            cell = tbl.cell(ri, ci)
            runs = [r for para in cell.text_frame.paragraphs for r in para.runs]
            runs[0].text = str(v)
            for r in runs[1:]:
                r.text = ''
        print('slide', slide_no, scen, a, vals)

# slide 22 (deck 11): knn is the fixed-point kernel since 2026-12-03
put(22, 'Rounded Rectangle 2005562355', 'Fixed point (int32)')
sh = [x for x in p.slides[21].shapes if x.name == 'Rounded Rectangle 2005562356'][0]
paras = sh.text_frame.paragraphs
assert ''.join(r.text for r in paras[0].runs) == 'knn', [x.text for x in paras]
rr = paras[1].runs; rr[0].text = 'double → int32 fixed point (positions 18, forces 26 fraction bits), 1.0/x → 2^62/x, skip distance 0'
for r in rr[1:]:
    r.text = ''

# slide 30 (deck 16): output-check counts, same rules as make_slide_output_check.py; knn box (fixed point now)
import glob  # noqa: E402
dse = [r for f in sorted(glob.glob(AB.SUS + '/simulation/3_fpga/design_space/data/dse/*/all_columns.csv')) for r in csv.DictReader(open(f))]
imp = AB.rows(AB.SUS + '/simulation/3_fpga/implementation/data/implementation_results.csv'); assert all(r['status_acp'] == 'OK' for r in imp)
pw = [r for r in imp if r['status_power'] == 'OK']; assert all(r['netlist_output_vs_RTL'] == 'PASS' for r in pw)
put(30, 'Rectangle 2005562360', 'every design of the DSE (%s); a design that fails is dropped' % format(len(dse), ','))
put(30, 'Rectangle 2005562361', 'every implemented design (%d)' % len(imp))
put(30, 'Rectangle 2005562362', 'every design with power (%d)' % len(pw))
knn = [r for r in pw if r['benchmark'] == 'knn']
sh = [x for x in p.slides[29].shapes if x.name == 'Rounded Rectangle 2005562365'][0]
rr = sh.text_frame.paragraphs[1].runs
rr[0].text = ('fixed point since 2026-12-03, output not 0: golden = our fixed-point C kernel, at most 6.3e-7 from the '
              'double MachSuite kernel; %d knn designs PASS' % len(knn))
for r in rr[1:]:
    r.text = ''
sh = [x for x in p.slides[29].shapes if x.name == 'Rounded Rectangle 2005562363'][0]
rr = sh.text_frame.paragraphs[1].runs
rr[0].text = 'the published designs (earlier runs, same cycles) again on extra data sets: 217 cosims and 92 whole flows, all PASS'
for r in rr[1:]:
    r.text = ''
print('slide 30', len(dse), len(imp), len(pw), 'knn', len(knn))

p.save(OUT)
os.remove(tmp)
print('written', OUT)
