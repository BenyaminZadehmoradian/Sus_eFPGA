"""Slide 10: where the FPGA area A_FPGA comes from (owner 2026-12-01).
Source: AMD UG475 v1.20 (March 13, 2024), page 280, Figure 4-26 "XC7K70T FB676, FBG676, and FBV676 Die Dimensions with
Capacitor Locations": DIE 5.99 x 9.68 mm. scripts/ug475_fig4_26.png = that figure cropped from page 280 (200 dpi render of
the PDF downloaded from docs.amd.com, sha1 4633eb48c641b4c3731123844dd6993b6fa2a65a), the two die sizes circled in red.
A_cpu: McPAT processor area of the CPU (soc/sustainability/single_design_ncf.csv, A_cpu_mm2).
Run from anywhere: python3 slides/scripts/make_slide_area.py"""
import csv
import os
import sys

from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ab_data as AB  # noqa: E402
import make_ab_slides as MS  # noqa: E402
import make_slide_latency as ML  # noqa: E402  (rect helper)

FOLDER = '10_fpga_area'
W_MM, H_MM = 5.99, 9.68
A = round(W_MM * H_MM, 2)
r = next(csv.DictReader(open(AB.SD + '/single_design_ncf.csv')))
assert abs(float(r['A_die_mm2']) - W_MM * H_MM) < 0.01, r['A_die_mm2']        # same number as the tables
A_CPU = float(r['A_cpu_mm2'])
DARK, GREY, BLUE, RED = ML.DARK, ML.GREY, ML.BLUE, RGBColor(0xC6, 0x28, 0x28)

f, p, s = MS.fresh(FOLDER, '10', 'FPGA Area')
MS.text(s, 0.8, 0.88, 8.8, 0.4, [('Where the FPGA area A_FPGA comes from', 14, True)])
MS.picture(s, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ug475_fig4_26.png'), 0.8, 1.35, 3.95)
MS.text(s, 0.8, 4.57, 4.4, 0.2, [('AMD UG475 v1.20 (March 13, 2024), page 280, Figure 4-26', 7.5, False)])
ML.rect(s, 5.45, 1.45, 4.1, 1.15, ML.PANEL, [
    [('Our FPGA: ', 10, True, DARK), ('xc7k70tfbg676-1', 10, True, BLUE)],
    [('= XC7K70T die in the FBG676 package', 9, False, DARK)],
    [('UG475 draws the die of this package and gives its size: ', 9, False, DARK), ('"DIE" 5.99 × 9.68 mm', 9, True, RED)]],
    shape=ML.MSO_SHAPE.ROUNDED_RECTANGLE, anchor=MSO_ANCHOR.MIDDLE)
ML.rect(s, 5.45, 2.75, 4.1, 0.75, ML.LB, [
    [('A_FPGA = 5.99 × 9.68 = ', 13, True, DARK), ('%.2f mm²' % A, 13, True, BLUE)]],
    shape=ML.MSO_SHAPE.ROUNDED_RECTANGLE, anchor=MSO_ANCHOR.MIDDLE, line=BLUE)
ML.rect(s, 5.45, 3.65, 4.1, 1.35, None, [
    [('• the whole die: logic, block RAM, DSP, I/O, transceivers, clocking, configuration', 8.5, False, DARK)],
    [('• the keep-out area around it (11.99 × 13.68 mm) is not counted', 8.5, False, DARK)],
    [('• a design uses the share s of it: ', 8.5, False, DARK), ('A_eFPGA = s · A_FPGA', 8.5, True, DARK)],
    [('• CPU: A_cpu = %.2f mm² (McPAT processor area)' % A_CPU, 8.5, False, DARK)]])
p.save(f)
print('slide 10: A_FPGA %.2f mm2, A_cpu %.4f mm2' % (A, A_CPU))
