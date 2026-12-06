#!/usr/bin/env python3
"""Paper versions of the result charts of slides 31, 35, 37 and 41 (same data, same content, sized for a two-column
page with large fonts). Reads only simulation/5_sustainability/data/{single_design_ncf,multi_design_ncf_A,_B}.csv.
  python3 paper/figures/make_paper_figs.py -> paper/figures/fig_{single_ncf,fc,reprogram,coresident}.pdf"""
import csv, os
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Patch
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(os.path.dirname(os.path.dirname(H)), "simulation/5_sustainability/data")
plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10.5, "xtick.labelsize": 9, "ytick.labelsize": 9.5,
                     "legend.fontsize": 9, "pdf.fonttype": 42})
AL = [0.2, 0.5, 0.8]; COL = {0.2: "#9cc3ee", 0.5: "#4a8fe0", 0.8: "#1f4ea8"}
MT = {"A": "A: CPU on while the eFPGA runs", "B": "B: CPU power-gated"}
SH = {"gemm_blocked": "gemm_bl.", "spmv_ellpack": "spmv_ell.", "stencil2d": "stencil2d", "stencil3d": "stencil3d"}
R = [r for r in csv.DictReader(open(os.path.join(D, "single_design_ncf.csv"))) if r["faster_than_cpu_e2e"] == "yes"]
B = sorted({r["benchmark"] for r in R})
def best(b, a, m):
    c = [r for r in R if r["benchmark"] == b and abs(float(r["alpha"]) - a) < 1e-6]
    return min(c, key=lambda r: float(r["NCF_fw_" + m]))
order = sorted(B, key=lambda b: float(best(b, 0.5, "B")["NCF_fw_B"]))
def panels(h):
    return plt.subplots(1, 2, figsize=(7.16, h), sharey=True)
def bg(ax):
    ax.axhline(1, color="#c62828", ls="--", lw=1.2); ax.grid(axis="y", alpha=0.3)
# --- slide 31: one benchmark
fig, axs = panels(2.9); w = 0.27
for ax, m in zip(axs, "AB"):
    for j, a in enumerate(AL):
        v = [float(best(b, a, m)["NCF_fw_" + m]) for b in order]
        ax.bar([i + (j - 1) * w for i in range(len(order))], v, w, color=COL[a], label="α = %.1f" % a)
    bg(ax); ax.set_title(MT[m]); ax.set_xticks(range(len(order)))
    ax.set_xticklabels([SH.get(b, b) for b in order], rotation=50, ha="right")
axs[0].set_ylabel("NCF"); axs[0].legend(loc="upper left", ncol=3, handlelength=1, columnspacing=0.8)
fig.tight_layout(w_pad=0.5); fig.savefig(os.path.join(H, "fig_single_ncf.pdf")); plt.close(fig)
# --- slide 35: f_c
fig, axs = panels(2.9); w = 0.38
for ax, m in zip(axs, "AB"):
    for j, a in enumerate([0.2, 0.5]):
        for i, b in enumerate(order):
            vals = [float(r["fc_ideal_" + m]) for r in R if r["benchmark"] == b and abs(float(r["alpha"]) - a) < 1e-6
                    and r["fc_ideal_" + m] not in ("", "inf", "nan") and 0 < float(r["fc_ideal_" + m]) <= 1]
            x = i + (j - 0.5) * w
            if vals:
                v = 100 * min(vals); ax.bar(x, v, w, color=COL[a]); ax.text(x, v + 2, "%.0f" % v, ha="center", fontsize=8)
            else:
                ax.bar(x, 100, w, color="none", edgecolor="#c62828", hatch="////", lw=0.6)
    ax.set_title(MT[m]); ax.set_ylim(0, 112); ax.grid(axis="y", alpha=0.3); ax.set_xticks(range(len(order)))
    ax.set_xticklabels([SH.get(b, b) for b in order], rotation=50, ha="right")
axs[0].set_ylabel(r"$f_c$ (% of runs)")
fig.legend(handles=[Patch(color=COL[0.2], label="α = 0.2"), Patch(color=COL[0.5], label="α = 0.5"),
                    Patch(facecolor="none", edgecolor="#c62828", hatch="////", label="no fraction is enough")],
           loc="upper center", ncol=3, frameon=False)
fig.tight_layout(rect=(0, 0, 1, 0.92), w_pad=0.5); fig.savefig(os.path.join(H, "fig_fc.pdf")); plt.close(fig)
# --- slides 37 / 41: sets
AB = {"crd": "aes", "gemm": "gemm", "gemm_blocked": "gemmB", "spmv_ellpack": "spmv"}
for scen, out in (("reprogram", "fig_reprogram.pdf"), ("coresident", "fig_coresident.pdf")):
    fig, axs = panels(3.0); w = 0.27; top = 0
    for ax, m in zip(axs, "AB"):
        M = [r for r in csv.DictReader(open(os.path.join(D, "multi_design_ncf_%s.csv" % m)))
             if r["scenario"] == scen and r["policy"] == "min_ncf"]
        lab = {}
        for j, a in enumerate(AL):
            bestk = {}
            for r in M:
                if abs(float(r["alpha"]) - a) < 1e-6:
                    k = int(r["k"])
                    if k not in bestk or float(r["NCF_fw"]) < float(bestk[k]["NCF_fw"]): bestk[k] = r
            K = sorted(bestk); x = [k + (j - 1) * w for k in K]
            e = [float(bestk[k]["embodied"]) for k in K]; o = [float(bestk[k]["operational"]) for k in K]
            ax.bar(x, e, w, color=COL[a], hatch="///", edgecolor="white", lw=0)
            ax.bar(x, o, w, bottom=e, color=COL[a])
            top = max(top, max(ei + oi for ei, oi in zip(e, o)))
            if a == 0.5:
                lab = {k: bestk[k]["subset"] for k in K}
        bg(ax); ax.set_title(MT[m]); ax.set_xticks(K)
        ax.set_xticklabels(["%d" % k + ("\n" + "\n".join({"gemm_blocked": "gemmB", "spmv_ellpack": "spmv"}.get(b, b) for b in lab[k].split()) if k <= 3 else "") for k in K], fontsize=7.5)
        ax.set_xlabel("k = number of kernels on the eFPGA")
    axs[0].set_ylabel("NCF of the best set")
    fig.legend(handles=[Patch(color=COL[a], label="α = %.1f" % a) for a in AL] +
               [Patch(facecolor="#888", hatch="///", edgecolor="white", label="embodied"), Patch(color="#888", label="operational")],
               loc="upper center", ncol=5, frameon=False, handlelength=1.2)
    fig.tight_layout(rect=(0, 0, 1, 0.92), w_pad=0.5); fig.savefig(os.path.join(H, out)); plt.close(fig)
