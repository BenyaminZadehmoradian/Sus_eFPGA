#!/usr/bin/env python3
"""Check every number written on a slide against the CSV it comes from (owner 2026-12-08: "when a CSV changes and gives a
better result we must know which slide to update").

slides/slide_numbers.csv has one row per number on a slide: slide (position in the deck, as in the address #n of
slides/html), deck_id (the slide's id in the Claude Slides deck), what (the words next to the number), shown (the number as
written on the slide), query + args (how the number is computed from the repository's CSV files, see QUERIES below) and
source (the CSV files the query reads). A row whose query is 'none' is listed but cannot be checked (its source is said in
the row).

    python3 slides/scripts/check_slide_numbers.py            # from the repository root
    -> one line per number that differs, a summary, exit 1 if any differs (0 = every slide is up to date)
The number is compared at the precision it is written with on the slide (decimals of 'shown').
"""
import csv, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D5 = os.path.join(ROOT, 'simulation/5_sustainability')
SINGLE = os.path.join(D5, 'data/single_design_ncf.csv')
SETS = os.path.join(D5, 'multi_workload/data/sets_full_%s.csv')
ALPHA = lambda a: '%.6f' % float(a)


def rows(p):
    with open(p, newline='') as f:
        return list(csv.DictReader(f))


_C = {}
def single():
    if 'single' not in _C:
        _C['single'] = rows(SINGLE)
    return _C['single']


def sets(m):
    if m not in _C:
        _C[m] = rows(SETS % m)
    return _C[m]


def faster(a):
    return [r for r in single() if r['alpha'] == ALPHA(a) and r['faster_than_cpu_e2e'] == 'yes']


def best_per_bench(mode, a, key=None):
    """lowest NCF_fw_<mode> at alpha a among the designs faster than the CPU, per benchmark"""
    key = key or ('NCF_fw_' + mode)
    out = {}
    for r in faster(a):
        if r[key] and (r['benchmark'] not in out or float(r[key]) < float(out[r['benchmark']][key])):
            out[r['benchmark']] = r
    return out


def design(bench, variant, a=0.5):
    for r in single():
        if r['benchmark'] == bench and r['variant'] == variant and r['alpha'] == ALPHA(a):
            return r
    raise KeyError('%s %s alpha %s not in %s' % (bench, variant, a, SINGLE))


# ---- queries: name -> function(*args) -> number (or text for 'variant' queries)
def q_n_sust_single(mode, a):                       # benchmarks whose best design has NCF < 1
    return sum(float(r['NCF_fw_' + mode]) < 1 for r in best_per_bench(mode, a).values())


def q_fc_min(mode, a):                              # % of runs, smallest f_c of the best designs (with an f_c)
    v = [float(r['fc_ideal_' + mode]) for r in best_per_bench(mode, a).values() if r['fc_ideal_' + mode]]
    return 100 * min(v)


def q_fc_max(mode, a):
    v = [float(r['fc_ideal_' + mode]) for r in best_per_bench(mode, a).values() if r['fc_ideal_' + mode]]
    return 100 * max(v)


def q_largest_set(scen, mode, a, policy):           # largest k with a set of NCF_fw < 1
    return max([int(r['k']) for r in sets(mode) if r['scenario'] == scen and r['policy'] == policy
                and abs(float(r['alpha']) - float(a)) < 1e-9 and float(r['NCF_fw']) < 1] or [0])


def q_n_sust_sets(scen, mode, a):                   # sustainable sets out of 511 (designs chosen together)
    return sum(1 for r in sets(mode) if r['scenario'] == scen and r['policy'] == 'min_ncf' and abs(float(r['alpha']) - float(a)) < 1e-9
               and float(r['NCF_fw']) < 1)


def q_fastest_speedup(bench):                       # fastest design faster than the CPU, end to end
    return max(float(r['T_cpu_e2e_us']) / float(r['T_soc_e2e_us']) for r in faster(0.5) if r['benchmark'] == bench)


def q_best_variant(bench, mode='B', a=0.5):         # the design the slide names for this benchmark
    return best_per_bench(mode, a)[bench]['variant']


def q_best_col(bench, col, mode='B', a=0.5):        # a column of that design
    return float(best_per_bench(mode, a)[bench][col])


def q_best_diff(bench, col, minus, mode='B', a=0.5):     # col - minus of that design
    r = best_per_bench(mode, a)[bench]
    return float(r[col]) - float(r[minus])


def q_best_speedup(bench, mode='B', a=0.5):
    r = best_per_bench(mode, a)[bench]
    return float(r['T_cpu_e2e_us']) / float(r['T_soc_e2e_us'])


def q_best_margin(bench, mode='B', a=0.5):          # CPU time - SoC time of one run
    r = best_per_bench(mode, a)[bench]
    return float(r['T_cpu_e2e_us']) - float(r['T_soc_e2e_us'])


def q_design_col(bench, variant, col, a=0.5):
    return float(design(bench, variant, a)[col])


def q_design_ratio(bench, variant, num, den, a=0.5):
    r = design(bench, variant, a)
    return float(r[num]) / float(r[den])


def set_row(scen, mode, a, policy, subset):     # one row of sets_full_<mode>.csv; subset with '+' for spaces
    sub = subset.replace('+', ' ')
    for r in sets(mode):
        if r['scenario'] == scen and r['policy'] == policy and r['subset'] == sub and abs(float(r['alpha']) - float(a)) < 1e-9:
            return r
    raise KeyError('%s %s %s %s %s not in %s' % (scen, mode, a, policy, subset, SETS % mode))


def q_set_col(scen, mode, a, policy, subset, col, scale=1):   # a column of that set (x scale)
    return float(set_row(scen, mode, a, policy, subset)[col]) * float(scale)


def q_set_op(scen, mode, a, policy, subset):        # E_SoC / E_CPU of that set
    r = set_row(scen, mode, a, policy, subset)
    return float(r['E_soc_e2e_total_uJ']) / float(r['E_cpu_e2e_total_uJ'])


def q_die_cpu(scen, mode, a, policy, subset):       # A_die / A_cpu, from embodied = a (1 + s_set A_die / A_cpu)
    r = set_row(scen, mode, a, policy, subset)
    return (float(r['embodied']) / float(a) - 1) / float(r['s_set'])


def q_set_ceiling(scen, mode, a, policy, subset):   # % : NCF < 1 <=> s_set < (1-a)(1-op) / (a A_die/A_cpu)
    a_ = float(a)
    return 100 * (1 - a_) * (1 - q_set_op(scen, mode, a, policy, subset)) / (a_ * q_die_cpu(scen, mode, a, policy, subset))


def q_set_text(scen, mode, a, policy, subset, col):   # a text column of that set (e.g. variants, with '+' for spaces)
    return set_row(scen, mode, a, policy, subset)[col].replace(' ', '+')


def q_gap_stat(scen, mode, a, policy, stat):        # over all sets of the scenario: gap_pct median | max | below1 | zero | n
    g = sorted(float(r['gap_pct']) for r in sets(mode) if r['scenario'] == scen and r['policy'] == policy
               and abs(float(r['alpha']) - float(a)) < 1e-9 and r['gap_pct'])
    return {'median': lambda: (g[(len(g) - 1) // 2] + g[len(g) // 2]) / 2, 'max': lambda: g[-1],
            'below1': lambda: sum(x < 1 for x in g), 'zero': lambda: sum(x < 1e-9 for x in g), 'n': lambda: len(g)}[stat]()


def q_design_pct(bench, variant, col='s'):          # % of one design (share of the chip), alpha-independent column
    return 100 * float(design(bench, variant)[col])


def best_an(mode, a, which):                        # smallest / largest A_n = s A_die / A_cpu among the best designs
    v = [(float(r['s']) * float(r['A_die_mm2']) / float(r['A_cpu_mm2']), r) for r in best_per_bench(mode, a).values()]
    return (min if which == 'min' else max)(v, key=lambda t: t[0])


def q_best_an(mode, a, which):
    return best_an(mode, a, which)[0]


def q_best_an_bench(mode, a, which):
    return best_an(mode, a, which)[1]['benchmark']


QUERIES = {k[2:]: v for k, v in globals().items() if k.startswith('q_')}


def decimals(s):
    m = re.search(r'\.(\d+)', s)
    return len(m.group(1)) if m else 0


def number(s):
    return float(re.sub(r'[^0-9.\-]', '', s))


def main():
    path = os.path.join(ROOT, 'slides/slide_numbers.csv')
    bad, ok, skip = [], 0, 0
    for r in rows(path):
        if r['query'] == 'none':
            skip += 1
            continue
        args = [a for a in r['args'].split() if a]
        try:
            v = QUERIES[r['query']](*args)
        except Exception as e:      # a missing design or column is a difference too
            bad.append('slide %-3s %-5s %s: shown %s, cannot compute (%s)' % (r['slide'], r['deck_id'], r['what'], r['shown'], e))
            continue
        if isinstance(v, str):
            same = v == r['shown'].strip()
            now = v
        else:
            d = decimals(r['shown'])
            now = '%.*f' % (d, v)
            same = abs(round(v, d) - number(r['shown'])) < 0.5 * 10 ** -d + 1e-12
        if same:
            ok += 1
        else:
            bad.append('slide %-3s %-5s %s: shown %s, data now %s' % (r['slide'], r['deck_id'], r['what'], r['shown'], now))
    for b in bad:
        print(b)
    print('%d numbers match, %d differ, %d not checkable (query none)' % (ok, len(bad), skip))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
