"""All the slats for the pill base. LOCKED by Jason on 7 Dec 2026 from the test slice: 8 mm slats, 3.5 mm gaps, dark laser
edges kept, slats dropped into the spacer blocks easily. Slat = 8.0 x 42.0 mm in 2.54 mm basswood, grain running up the slat.
The pill needs 46 (perimeter 529 mm at 11.5 mm pitch; 47 if it ends up 150 mm wide). This sheet cuts 56: 10 spares."""
import math
W_SLAT, H_SLAT, SP, MG, PER_ROW, ROWS = 8.0, 42.0, 2.0, 5.0, 28, 2
R, W, D, INSET, T, PITCH = 73.0, 146.0, 190.0, 1.5, 2.54, 11.5
r_mid = R - INSET - T/2; perim = 2*math.pi*r_mid + 2*(D - W); need = round(perim/PITCH)
sheet_w = 2*MG + PER_ROW*W_SLAT + (PER_ROW - 1)*SP; sheet_h = 2*MG + ROWS*H_SLAT + (ROWS - 1)*SP
els = [f'<rect x="{MG + i*(W_SLAT + SP):.2f}" y="{MG + r*(H_SLAT + SP):.2f}" width="{W_SLAT}" height="{H_SLAT}"/>' for r in range(ROWS) for i in range(PER_ROW)]
open('pill-slats-cut.svg', 'w').write(
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{sheet_w:.2f}mm" height="{sheet_h:.2f}mm" viewBox="0 0 {sheet_w:.2f} {sheet_h:.2f}">\n'
    f'<!-- Pill base slats: cut every red line in 2.54 mm basswood. {len(els)} slats, each {W_SLAT:g} x {H_SLAT:g} mm. The base needs {need}. '
    'Place the file so the wood grain runs up the slats (along the 42 mm side). Same settings as the test slice. -->\n'
    '<g fill="none" stroke="#ff0000" stroke-width="0.1">\n' + '\n'.join(els) + '\n</g>\n</svg>\n')
print('slats', len(els), 'needed', need, 'perimeter', round(perim, 1), 'sheet mm', round(sheet_w, 1), round(sheet_h, 1), 'fits 12 in sheet', sheet_w <= 304.8 and sheet_h <= 304.8)
