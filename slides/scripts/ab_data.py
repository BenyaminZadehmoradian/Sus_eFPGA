"""Data of the slides, read ONLY from the published tables of this repository (2026-11-30, k103 data).

Two ways to count the SoC energy (simulation/5_sustainability/accounting_modes.md), DRAM counted on both sides:
  A: + DRAM static and the CPU's static power (without DRAM) while the FPGA runs   (column E_soc_e2e_A_uJ)
  B: + DRAM static while the FPGA runs (CPU power-gated)                             (column E_soc_e2e_B_uJ)
CPU alone: E_cpu_e2e_total_uJ (McPAT, every component incl. DRAM)."""
import csv
import os
import statistics

SUS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
SD = SUS + '/simulation/5_sustainability'
RES = ('LUT', 'FF', 'BRAM', 'DSP')
MODES = ('A', 'B')
ALPHAS = (0.2, 0.5, 0.8)
NAME = {'gemm': 'gemm_ncubed', 'knn': 'md_knn'}
MODE_TXT = {'A': 'A: CPU stays on (its static power counted while the FPGA runs)',
            'B': 'B: CPU power-gated while the FPGA runs'}


def rows(path):
    return list(csv.DictReader(open(path)))


IMP = {(r['benchmark'], r['variant']): r for r in rows(SUS + '/simulation/3_fpga/implementation/data/implementation_results.csv')}
IFC = {(r['benchmark'], r['variant']): r for r in rows(SD + '/multi_workload/data/interface_measured.csv')}
MED = {k: statistics.median(float(r[k]) for r in IFC.values()) for k in ('LUT', 'FF', 'BRAM18', 'DSP')}


def table():
    out = []
    for r in rows(SD + '/data/single_design_ncf.csv'):
        if abs(float(r['alpha']) - 0.5) > 1e-9 or r['faster_than_cpu_e2e'] != 'yes':
            continue
        b, v = r['benchmark'], r['variant']
        i = IMP[(b, v)]
        s = float(r['s'])
        d = dict(benchmark=b, name=NAME.get(b, b), variant=v, s=s, s_res=r['s_res'], A_cpu=float(r['A_cpu_mm2']),
                 A_die=float(r['A_die_mm2']), T_soc=float(r['T_soc_e2e_us']), T_cpu=float(r['T_cpu_e2e_us']),
                 T_fpga=float(r['T_soc_us']), E_cpu=float(r['E_cpu_e2e_total_uJ']), P=float(i['P_fpga_static_W']),
                 E={m: float(r['E_soc_e2e_%s_uJ' % m]) for m in MODES}, E_pub=float(r['E_soc_e2e_total_uJ']),
                 u={k: float(i[k + '_pct']) / 100 for k in RES})
        d['emb'] = s * d['A_die'] / d['A_cpu']
        d['E_work'] = {m: d['E'][m] - s * d['P'] * d['T_soc'] for m in MODES}   # without the eFPGA's own leakage
        m_ = IFC.get((b, v))
        src = {k: float(m_[k]) if m_ else MED[k] for k in MED}
        d['i'] = {'LUT': src['LUT'] / float(i['LUT_available']), 'FF': src['FF'] / float(i['FF_available']),
                  'BRAM': src['BRAM18'] / 2 / float(i['BRAM_available']), 'DSP': src['DSP'] / float(i['DSP_available'])}
        d['ncf'] = {(m, a): a * (1 + d['emb']) + (1 - a) * d['E'][m] / d['E_cpu'] for m in MODES for a in ALPHAS}
        for m in MODES:   # same number as the published column
            assert abs(d['ncf'][(m, 0.5)] - float(r['NCF_fw_' + m])) < 2e-4, (b, v, m)
        out.append(d)
    return out


def best(D, m, a=0.5):
    bb = {}
    for d in D:
        if d['benchmark'] not in bb or d['ncf'][(m, a)] < bb[d['benchmark']]['ncf'][(m, a)]:
            bb[d['benchmark']] = d
    return bb


def fc(d, a, m):
    """smallest share of the runs on the FPGA (leaky model: the idle eFPGA leaks while the CPU runs)"""
    A_n = d['emb']; E_n = d['E'][m] / d['E_cpu']; L_n = d['s'] * d['P'] * d['T_cpu'] / d['E_cpu']
    den = (1 - a) * (1 + L_n - E_n)
    if den <= 0:
        return None
    f = (a * A_n + (1 - a) * L_n) / den
    return f if f <= 1 else None


def fc_ideal(d, a, m):
    """smallest share of the runs on the FPGA, idle eFPGA without leakage (E_idle = 0, slide 10)"""
    den = (1 - a) * (1 - d['E'][m] / d['E_cpu'])
    if den <= 0:
        return None
    f = a * d['emb'] / den
    return f if f <= 1 else None


def sets(m):
    return rows(SD + '/multi_workload/data/sets_full_%s.csv' % m)
