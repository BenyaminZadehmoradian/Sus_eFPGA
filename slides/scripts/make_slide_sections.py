"""Divider slides, one per part of the talk (owner 2026-12-01): only the part's number and name, full slide.
Folders 03_sec_introduction, 07_sec_related_works, 08_sec_methodology, 21_sec_results (sections.py).
Run from anywhere: python3 slides/scripts/make_slide_sections.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_ab_slides as MS  # noqa: E402
from slide_shapes import rect, MSO_ANCHOR, PP_ALIGN, DARK  # noqa: E402
from sections import SECTIONS  # noqa: E402

FOLDER = {'sec_introduction': '03', 'sec_related_works': '07', 'sec_methodology': '08', 'sec_results': '21'}
for num, name, col, key in SECTIONS:
    folder = FOLDER[key] + '_' + key
    os.makedirs(os.path.join(MS.SL, folder), exist_ok=True)
    f, p, s = MS.fresh(folder, str(int(FOLDER[key])), name)
    rect(s, 0.8, 1.35, 8.8, 1.35, None, [[(num, 66, True, col)]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    rect(s, 0.8, 2.75, 8.8, 0.9, None, [[(name, 36, True, DARK)]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    rect(s, 4.6, 3.75, 1.2, 0.07, col, [])
    p.save(f)
    print('divider', folder)
