#!/usr/bin/env python3
"""Every formula of the multi_workload md files as a small picture (figures/formulas/<id>.png), so it reads the same on a
phone as on a desktop (plain-text formulas mix with the right-to-left Persian text).

  python3 scripts/make_formula_images.py      (from the multi_workload folder)

The md files link figures/formulas/<id>.png; the numeric examples under the formulas stay as text. Deterministic.
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # the multi_workload folder
DATA = os.path.join(HERE, "data")
OUT = os.path.join(HERE, "figures", "formulas")
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"mathtext.fontset": "cm", "figure.dpi": 100})

R = r"\mathrm"
EQ = {
    # README
    "ncf_def": [r"$\mathrm{NCF} = \mathrm{embodied} + \mathrm{operational}$",
                r"$\mathrm{embodied} = \alpha\,\dfrac{A_\mathrm{cpu} + A_\mathrm{fpga}}{A_\mathrm{cpu}}$"],
    "op_fw": [r"$\mathrm{operational} = (1-\alpha)\,\dfrac{E_\mathrm{soc}}{E_\mathrm{cpu}}$"],
    "op_ft": [r"$\mathrm{operational} = (1-\alpha)\,\dfrac{P_\mathrm{soc}}{P_\mathrm{cpu}}, \quad P = E/T$"],
    "emb_lin": [r"$\mathrm{embodied} = \alpha + \alpha\, s\, \dfrac{A_\mathrm{die}}{A_\mathrm{cpu}}$",
                r"$\qquad\quad\; = \alpha + 6.807\,\alpha\, s$"],
    "s_ceiling": [r"$\alpha\,(1 + 6.807\, s) + (1-\alpha)\,\mathrm{op} < 1$",
                  r"$\Leftrightarrow\; s < \dfrac{(1-\alpha)(1-\mathrm{op})}{6.807\,\alpha}$"],
    # 01 co-resident
    "co_sset": [r"$s_\mathrm{set} = \max_r \left[\, \sum_b \left( u_b(r) - i_b(r) \right) + \max_b i_b(r) \,\right]$",
                r"$A_\mathrm{fpga} = s_\mathrm{set} \times A_\mathrm{die}$"],
    "co_ineq": [r"$s_\mathrm{set} \;\leq\; \max_r \sum_b u_b(r) \;\leq\; \sum_b \max_r u_b(r) = \sum_b s_b$"],
    "co_time": [r"$T_\mathrm{set} = \sum_b T_b$"],
    "co_work": [r"$E_{\mathrm{work},b} = E_{\mathrm{fpga\_dyn},b} + E_{\mathrm{mem},b}$"],
    "co_pbar": [r"$\bar P_\mathrm{st} = \mathrm{mean}_b\; P_{\mathrm{st},b}$"],
    "co_esoc": [r"$E_\mathrm{soc} = \sum_b E_{\mathrm{work},b} + s_\mathrm{set}\, \bar P_\mathrm{st}\, T_\mathrm{set}$"],
    "co_cpu": [r"$E_\mathrm{cpu} = \sum_b E_{\mathrm{cpu},b}, \quad T_\mathrm{cpu} = \sum_b T_{\mathrm{cpu},b}$"],
    "co_ncf": [r"$\mathrm{NCF} = \alpha\,\dfrac{A_\mathrm{cpu} + s_\mathrm{set} A_\mathrm{die}}{A_\mathrm{cpu}}"
               r" + (1-\alpha)\,\dfrac{E_\mathrm{soc}}{E_\mathrm{cpu}}$"],
    "co_ceiling": [r"$\mathrm{NCF} < 1 \;\Leftrightarrow\; s_\mathrm{set} < \dfrac{(1-\alpha)(1-\mathrm{op})}{6.807\,\alpha}$"],
    "co_area_ceiling": [r"$\alpha\,(1 + A/A_\mathrm{cpu}) + (1-\alpha)\,\mathrm{op} < 1$",
                        r"$\alpha\, A/A_\mathrm{cpu} < (1-\alpha)(1-\mathrm{op})$",
                        r"$A < A_\mathrm{cpu}\,(1-\alpha)(1-\mathrm{op})\,/\,\alpha$"],
    # 02 reprogram
    "rp_sset": [r"$s_\mathrm{set} = \max_b s_b$"],
    "rp_cfg": [r"$T_\mathrm{cfg} = T_\mathrm{setup} + \dfrac{\mathrm{bits}}{\mathrm{bus} \times f_\mathrm{CCLK}}$",
               r"$P_\mathrm{cfg} = s_\mathrm{set}\, \bar P_\mathrm{st} + P_\mathrm{over}$",
               r"$E_\mathrm{cfg} = T_\mathrm{cfg} \times P_\mathrm{cfg}$"],
    "rp_round": [r"$E_\mathrm{soc}(R) = E_\mathrm{conf} + R\, e_1, \quad E_\mathrm{cpu}(R) = R\, e_{c1}$",
                 r"$E_\mathrm{conf} = k\, E_\mathrm{cfg}$",
                 r"$e_1 = \sum_b \left( E_{\mathrm{work},b} + s_\mathrm{set}\, P_{\mathrm{st},b}\, T_b \right)$",
                 r"$e_{c1} = \sum_b E_{\mathrm{cpu},b}$"],
    "rp_ncf": [r"$\mathrm{op}(R) = \dfrac{E_\mathrm{conf}}{R\, e_{c1}} + \dfrac{e_1}{e_{c1}}$",
               r"$\mathrm{NCF}(R) = \mathrm{emb} + (1-\alpha)\,\mathrm{op}(R)$",
               r"$\mathrm{emb} = \alpha\,\dfrac{A_\mathrm{cpu} + s_\mathrm{set} A_\mathrm{die}}{A_\mathrm{cpu}}$"],
    "rp_rstar": [r"$B = \dfrac{1 - \mathrm{emb}}{1-\alpha}$",
                 r"$\dfrac{E_\mathrm{conf}}{R\, e_{c1}} + \dfrac{e_1}{e_{c1}} < B \;\Leftrightarrow\;"
                 r" R > \dfrac{E_\mathrm{conf}}{B\, e_{c1} - e_1}$",
                 r"$R^* = \left\lfloor \dfrac{E_\mathrm{conf}}{B\, e_{c1} - e_1} \right\rfloor + 1$"],
    # 03 intermittent
    "in_ncf": [r"$\mathrm{NCF} = \alpha\,(1 + A_n) + (1-\alpha)\left[\, f E_n + (1-f) \,\right]$",
               r"$A_n = A_\mathrm{fpga}/A_\mathrm{cpu}, \quad E_n = E_\mathrm{soc}/E_\mathrm{cpu}$"],
    "in_fc": [r"$\alpha + \alpha A_n + (1-\alpha)(1 - f + f E_n) < 1$",
              r"$\alpha A_n - (1-\alpha)\, f\, (1 - E_n) < 0$",
              r"$f > \dfrac{\alpha A_n}{(1-\alpha)(1 - E_n)} = f_c$"],
    "in_leaky": [r"$L_n = \dfrac{s\, P_\mathrm{st}\, T_\mathrm{cpu}}{E_\mathrm{cpu}}$",
                 r"$f_c = \dfrac{\alpha A_n + (1-\alpha) L_n}{(1-\alpha)(1 + L_n - E_n)}$"],
    "in_power": [r"$P_n = \dfrac{E_\mathrm{soc}/T_\mathrm{soc}}{E_\mathrm{cpu}/T_\mathrm{cpu}} = E_n\,\dfrac{T_\mathrm{cpu}}{T_\mathrm{soc}}$",
                 r"$f_{c,\mathrm{time}} = \dfrac{\alpha A_n}{(1-\alpha)(1 - P_n)}$"],
    "in_approx": [r"$f_c \approx \dfrac{\alpha A_n}{1-\alpha}\,(1 + E_n + \dots)$"],
    # 04 full search
    "fs_dominance": [r"$y$ is dominated by $x$ if, for every $r$:",
                     r"$u_x(r) \leq u_y(r),\;\; i_x(r) \leq i_y(r),\;\; u_x - i_x \leq u_y - i_y$",
                     r"$E_{\mathrm{work},x} \leq E_{\mathrm{work},y}$",
                     r"$T_x \leq T_y,\;\; P_{\mathrm{st},x} \leq P_{\mathrm{st},y}$"],
    "fs_ifc": [r"shared interface:",
               r"$s_\mathrm{set} = \max_r \left[\, \sum_b \left( u_b(r) - i_b(r) \right) + \max_b i_b(r) \,\right]$",
               r"an interface each:",
               r"$s_\mathrm{set} = \max_r \sum_b u_b(r)$",
               r"both: $T_\mathrm{set} = \sum_b T_b, \;\; E_\mathrm{soc} = \sum_b E_{\mathrm{work},b} + s_\mathrm{set}\, \bar P\, T_\mathrm{set}$"],
    "fs_gap": [r"$\mathrm{gap} = 100 \times \left( \dfrac{\mathrm{NCF}_\mathrm{policy}}{\mathrm{NCF}_\mathrm{optimum}} - 1 \right)\ \%$"],
    "fs_member": [r"$\mathrm{NCF}_b = \alpha\,(1 + 6.807\, s_\mathrm{set}) + (1-\alpha)\,\dfrac{E_b}{E_{\mathrm{cpu},b}}$",
                  r"$E_b = E_{\mathrm{work},b} + s_\mathrm{set}\, \bar P\, T_b$"],
    # 04 new formulas (section 6)
    "nf_sonly": [r"$\mathrm{NCF} < 1 \;\Leftrightarrow\; s_\mathrm{set} < s^*$",
                 r"$s^* = \dfrac{(1-\alpha)(1-\mathrm{op})}{6.807\,\alpha}$",
                 r"$\mathrm{op} \approx 0.1:\;\; s^*(0.2) = 52.9\ \%$",
                 r"$\qquad\qquad\;\; s^*(0.5) = 13.2\ \%$"],
    "nf_bound": [r"$s_\mathrm{set} \;\geq\; \max_r \left[\, \sum_b \min_{d \in b} (u_d - i_d)(r) + \max_b \min_{d \in b} i_d(r) \,\right]$",
                 r"if this bound $\geq s^*$: never sustainable,",
                 r"whatever designs are chosen"],
    "nf_member": [r"every member below 1 $\;\Leftrightarrow\;$",
                  r"$s_\mathrm{set} < \dfrac{(1-\alpha)\,(1 - \max_b \mathrm{op}_b)}{6.807\,\alpha}, \quad"
                  r" \mathrm{op}_b = \dfrac{E_b}{E_{\mathrm{cpu},b}}$"],
    "nf_share": [r"$\eta = \dfrac{s_\mathrm{set}}{\sum_b s_b} \approx 0.66 \quad (0.55 \ldots 1.00)$"],
    "nf_switch": [r"$\mathrm{NCF}_\mathrm{rp}(R) = \mathrm{NCF}_\mathrm{rp}(\infty) + (1-\alpha)\,\dfrac{E_\mathrm{conf}}{R\, e_{c1}}$",
                  r"$\mathrm{NCF}_\mathrm{rp}(R) < \mathrm{NCF}_\mathrm{co} \;\Leftrightarrow$",
                  r"$R > \dfrac{(1-\alpha)\, E_\mathrm{conf}}{e_{c1}\,(\mathrm{NCF}_\mathrm{co} - \mathrm{NCF}_\mathrm{rp}(\infty))}$"],
}


def draw(name, lines):
    steps = [0.66 if ("dfrac" in ln or "sum_" in ln or "max_" in ln or "lfloor" in ln) else 0.42 for ln in lines]
    H = sum(steps) + 0.1
    fig = plt.figure(figsize=(9, H))
    y = H - 0.05
    for ln, st in zip(lines, steps):
        fig.text(0.05, y - st / 2, ln, fontsize=17, va="center", ha="left", transform=fig.dpi_scale_trans)
        y -= st
    fig.savefig(os.path.join(OUT, name + ".png"), bbox_inches="tight", pad_inches=0.12, dpi=150,
                facecolor="white", metadata={"Software": None})
    plt.close(fig)


for k, v in EQ.items():
    draw(k, v)
print(len(EQ), "formula images in", OUT)
