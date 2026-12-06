#!/usr/bin/env python3
"""Paper figure: NCF_fw of the lowest-NCF design of each benchmark (faster than the CPU), alpha 0.2/0.5/0.8,
SoC accounting A and B, stacked embodied / operational. Reads only simulation/5_sustainability/data/single_design_ncf.csv.
  python3 paper/figures/make_bench_ncf.py  -> paper/figures/bench_ncf.pdf"""
import csv, os
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(H))
R = [r for r in csv.DictReader(open(os.path.join(ROOT, "simulation/5_sustainability/data/single_design_ncf.csv")))
     if r["faster_than_cpu_e2e"] == "yes"]
B = ["aes", "gemm_blocked", "gemm", "spmv_ellpack", "knn", "nw", "viterbi", "stencil2d", "stencil3d"]
AL = [0.8, 0.5, 0.2]; COL = {0.8: "#1f4e79", 0.5: "#2e7d32", 0.2: "#c55a11"}
fig, axs = plt.subplots(2, 1, figsize=(7.2, 4.6), sharex=True)
for ax, m in zip(axs, "AB"):
    w = 0.26
    for j, a in enumerate(AL):
        emb, op = [], []
        for b in B:
            c = [r for r in R if r["benchmark"] == b and abs(float(r["alpha"]) - a) < 1e-6]
            x = min(c, key=lambda r: float(r["NCF_fw_" + m]))
            e = a * (1 + float(x["A_fpga_mm2"]) / float(x["A_cpu_mm2"]))
            emb.append(e); op.append(float(x["NCF_fw_" + m]) - e)
        xs = [i + (j - 1) * w for i in range(len(B))]
        ax.bar(xs, emb, w, color=COL[a], label="α = %.1f embodied" % a)
        ax.bar(xs, op, w, bottom=emb, color=COL[a], alpha=0.4, label="α = %.1f operational" % a)
    ax.axhline(1, color="red", lw=1)
    ax.set_ylabel("NCF (SoC %s)" % m); ax.grid(axis="y", alpha=0.3)
axs[1].set_xticks(range(len(B))); axs[1].set_xticklabels(B, rotation=20, fontsize=8)
axs[0].legend(ncol=3, fontsize=6.5, loc="upper left")
fig.tight_layout(); fig.savefig(os.path.join(H, "bench_ncf.pdf"))
