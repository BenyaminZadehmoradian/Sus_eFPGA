# Slides

`all_slides.pdf` is the presentation (120 pages, version of 2026-12-08), one page per slide at the end of its animation.
The numbers on the slides come from the tables of this repository with the two SoC accounting modes A and B
(`simulation/5_sustainability/README.md`, section "The model").

## The deck with its animations: `html/`

`html/index.html` is the same deck as one web page that runs offline in any browser (Chrome, Firefox, Edge, Safari):
every image and font is inside `html/`, nothing is loaded from the internet.

- Open it: download the `slides/html/` folder (or the whole repository) and open `index.html` in a browser.
- Keys: → / Space / PageDown or a click = next slide, ← / PageUp or a click on the left quarter = back,
  Home / End = first / last, F = full screen. The address ends in `#n` (n = position in the deck), so a link can open slide n.
- Phone or tablet: swipe left / right, or the ‹ › buttons at the bottom (they hide after a few seconds; touch the
  screen to show them again), ⛶ = full screen. Turn the phone sideways for the largest slide; pinch to zoom (while zoomed
  in, a tap does not turn the page).
- Every slide plays its animations again each time it is shown.
- Presenter view: press **S** in the deck. A second window opens with the current slide, the next slide, the speaker notes
  and a timer; keep it on your own screen and put the deck window on the projector (F = full screen). Keys and the
  back / next buttons work in both windows and the two follow each other. The notes are in `html/notes.md`, one section per
  slide (`## <n>`, n = the number in the address `#n`); edit that file on GitHub, no rebuild needed. The presenter window
  reads `notes.md` from the web address, so open the deck from GitHub Pages or a local web server, not as a file.
- Automatic show with subtitles (owner 2026-12-08): press **A** (or the small button top left) to switch it on or off; it
  is off by default, so the deck is presented by hand as before. While on, the slides advance by themselves and the notes of
  `html/notes.md` appear one line or sentence at a time as subtitles, each for its reading time (150 words a minute, at
  least 2.2 s); Space = pause, left / right arrow = previous / next subtitle. A notes line starting with `>` is a private
  note: it shows in the presenter window only. Code: `html/autoplay.js` (kept across rebuilds by `make_html_deck.py`).
  All 120 slides have notes (2026-12-08; slides that only add a box to the previous one have notes for the new part).
- With GitHub Pages switched on for this repository (Settings → Pages → branch `main`, folder `/`), the deck opens at
  `https://<user>.github.io/Sus_eFPGA/slides/html/`.
- Fonts: Inter, JetBrains Mono, Lato, Fira Sans and Arimo (for Arial, used only when Arial is not installed), all SIL Open
  Font License or Apache 2.0, licence file next to each font in `html/fonts/`.
- Built by `scripts/make_html_deck.py` from the deck's own files.

## Which slide shows which number: `slide_numbers.csv`

Every number on the result slides that comes from a table of this repository has one row in `slide_numbers.csv`: the
slide (its position `#n` in `html/` and its id in the Claude Slides deck), the words next to it, the number as written on
the slide, and how it is computed (`query`, `args`) from which CSV (`source`). After any change of
`simulation/5_sustainability/data/single_design_ncf.csv` or `multi_workload/data/sets_full_*.csv` run

    python3 slides/scripts/check_slide_numbers.py

It lists every slide number that no longer matches the data (exit 1) or says that all match (exit 0). Rows with query
`none` are charts or numbers from studies outside the tables: their row says where they come from. The two charts made
from the tables are redrawn with `scripts/make_result_charts.py <Sus root> <out dir>`.
On 2026-12-08 slides 46-47 and 72-75 were updated this way (new charts; co-resident, mode B, α = 0.2: 5 benchmarks, was 4);
their pages in `all_slides.pdf` are pictures of the HTML deck. Backup slides B27 (sustainable sets out of 511) and B28 (what
the DRAM and CPU static power add, all nine benchmarks) were added the same day, built from the same CSVs and checked by
the same script (pages 112-113, also pictures). Backups B29 (co-resident example aes + nw: single bests against the best pair) and B30
(co-resident size ceiling with the energy term, and the assumptions of the model) were added later that day the same way
(pages 114-115, pictures), when `multi_workload/01_coresident.md` was removed. Backups B31-B33 (reprogrammed: example aes +
gemm + spmv_ellpack, all 9 benchmarks one by one against chosen together, gap over all 511 sets and assumptions) were added
when `multi_workload/02_reprogram.md` was removed (pages 116-118, pictures). Backups B34 (intermittent: ideal and leaky
f_c, example aes V3301) and B35 (f_c of every faster design at α = 0.2) were added when `multi_workload/03_intermittent.md`
was removed (pages 119-120, pictures).
Slide 45 (fastest design per benchmark) was updated too: gemm_ncubed 9.48× (V4202), viterbi 6.95× (V145); page 45 of the PDF
is a picture as well. On 2026-12-08 every checkable number matches (377 numbers). Slide 33 (deck p50, the largest E_SoC / E_CPU against α) is redrawn by
`scripts/make_result_charts.py` too (`energy_ratio_limit.png`); its band "0.52 (aes) ... 1.84 (viterbi)" = A_n of the
best design of each benchmark at α = 0.5 is checked by `slide_numbers.csv`.
