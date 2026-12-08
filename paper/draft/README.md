# Paper draft (first version)

The owner's first paper files, unchanged: `main.tex`, `acmart.cls`, `references.bib`, `pc.pdf`, `emb-vs-op-ratio.pdf`.
`main.pdf` = pdflatex + bibtex of these files as they are. Four figures that `main.tex` includes were not among the
files (`bench_all_footprint.pdf`, `sustainability_incremental_fw_stacked.pdf`, `sustainability_combo_fw_stacked.pdf`,
`offload_ratio.pdf`), so they appear as empty boxes in `main.pdf`.

## Revision (`main_rev.tex`, `main_rev.pdf`)

`main.tex` stays the first draft. `main_rev.tex` is a copy in which the text to be removed is red and the new text,
written from the results of this repository, is blue (figures and table: captions marked `[REMOVE]` in red, new ones in
`simulation/5_sustainability/data/single_design_ncf_detail.csv`), and the multi-workload figures of the slides copied from
The four figures of the first draft that were not among its files are removed from `main_rev.tex`.
Figures of the revision = the charts of slides 31, 35, 37, 41 redrawn for the paper with larger fonts from the same Sus data: ../figures/make_paper_figs.py -> fig_single_ncf.pdf, fig_fc.pdf, fig_reprogram.pdf, fig_coresident.pdf (full text width).
ICCAD_2026_reviews.pdf = the rebuttal of the first submission (reviewer points). The revision takes these points into account in the text itself (blue), not as answers.
ICCAD_2026_reviews.txt = the full reviews (A-E) and the authors' response. Used for the revision's writing: intro shortened
(2050 projection marked red; Table 1 kept, owner), "area area" fixed, results stated as this paper's own, Figure 1 sources
cited, production-volume / NRE limitation stated. `references_rev.bib` = references.bib with the review's fixes
(uncertainty title, GreenScale authors) and the Figure 1 product reports; main_rev uses it, main.tex keeps references.bib.
Still open: the bit.ly URL of Shao-ISCAat50 (original URL not known here).
