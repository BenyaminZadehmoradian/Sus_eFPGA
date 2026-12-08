# Slides

`all_slides.pdf` is the presentation (111 pages, version of 2026-12-07), one page per slide at the end of its animation.
The numbers on the slides come from the tables of this repository with the two SoC accounting modes A and B
(`simulation/5_sustainability/accounting_modes.md`).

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
- With GitHub Pages switched on for this repository (Settings → Pages → branch `main`, folder `/`), the deck opens at
  `https://<user>.github.io/Sus_eFPGA/slides/html/`.
- Fonts: Inter, JetBrains Mono, Lato, Fira Sans and Arimo (for Arial, used only when Arial is not installed), all SIL Open
  Font License or Apache 2.0, licence file next to each font in `html/fonts/`.
- Built by `scripts/make_html_deck.py` from the deck's own files.
