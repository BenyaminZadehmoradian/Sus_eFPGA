"""Divider slides, one per part of the talk (owner 2026-12-01): only the part's number and name, full slide.
Folders 03_sec_introduction, 07_sec_related_works, 08_sec_methodology, 20_sec_results (sections.py); 38_backup (no part).
Run from anywhere: python3 slides/scripts/make_slide_sections.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_ab_slides as MS  # noqa: E402
from slide_shapes import rect, MSO_ANCHOR, PP_ALIGN, DARK  # noqa: E402
from sections import SECTIONS  # noqa: E402

FOLDER = {'sec_introduction': '03', 'sec_related_works': '07', 'sec_methodology': '08', 'sec_results': '20'}
for num, name, col, key in SECTIONS:
    folder = FOLDER[key] + '_' + key
    os.makedirs(os.path.join(MS.SL, folder), exist_ok=True)
    f, p, s = MS.fresh(folder, str(int(FOLDER[key])), name)
    rect(s, 0.8, 1.35, 8.8, 1.35, None, [[(num, 66, True, col)]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    rect(s, 0.8, 2.75, 8.8, 0.9, None, [[(name, 36, True, DARK)]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    rect(s, 4.6, 3.75, 1.2, 0.07, col, [])
    p.save(f)
    print('divider', folder)
# Backup divider (owner 2026-12-01): after the GIT slide, before the run-ratio slides; belongs to no part (sections.NO_PART).
os.makedirs(os.path.join(MS.SL, '38_backup'), exist_ok=True)
f, p, s = MS.fresh('38_backup', '38', 'Backup')
rect(s, 0.8, 2.0, 8.8, 1.2, None, [[('Backup', 44, True, DARK)]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
rect(s, 4.6, 3.3, 1.2, 0.07, DARK, [])
p.save(f)
print('divider 38_backup')
