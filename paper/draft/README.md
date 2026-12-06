# Paper draft (first version)

The owner's first paper files, unchanged: `main.tex`, `acmart.cls`, `references.bib`, `pc.pdf`, `emb-vs-op-ratio.pdf`.
`main.pdf` = pdflatex + bibtex of these files as they are. Four figures that `main.tex` includes were not among the
files (`bench_all_footprint.pdf`, `sustainability_incremental_fw_stacked.pdf`, `sustainability_combo_fw_stacked.pdf`,
`offload_ratio.pdf`), so they appear as empty boxes in `main.pdf`.

## Revision (`main_rev.tex`, `main_rev.pdf`)

`main.tex` stays the first draft. `main_rev.tex` is a copy in which the text to be removed is red and the new text,
written from the results of this repository, is blue (figures and table: captions marked `[REMOVE]` in red, new ones in
blue). New figures: `../figures/bench_ncf.pdf` (`../figures/make_bench_ncf.py` from
`simulation/5_sustainability/data/single_design_ncf.csv`), and the multi-workload figures of the slides copied from
`simulation/5_sustainability/multi_workload/figures/` (`reprogram_ncf_vs_k_B.png`, `coresident_ncf_vs_k_B.png`,
`fc_range_B.png`). Build from this folder: pdflatex, bibtex, pdflatex, pdflatex on `main_rev`.
The four figures of the first draft that were not among its files are removed from `main_rev.tex`.
Slides 31, 35, 37 and 41 (pages of slides/all_slides.pdf) are used as figures: ../figures/slide31_hls_pragmas.png, slide35_functions_tool.png, slide37_selection_rule.png, slide41_soc_accounting.png (cropped from the slide, no other change).
