"""Paper footprint, real size, US Letter: print at 100%, lay it on the counter, stand the Yoga on the dashed circle."""
import json
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import mm, inch
meta = json.load(open('/home/claude/robot/stand2/blend/blend.json'))['meta']
PW, PH = letter; OUT = '/home/claude/robot/stand2/new-base-paper-footprint.pdf'
c = canvas.Canvas(OUT, pagesize=letter); c.setTitle('Robot base: paper footprint, real size'); c.setAuthor('Wooden robot project')
INK, GREY, GOLD = (0.10, 0.10, 0.11), (0.45, 0.45, 0.48), (0.72, 0.52, 0.12)
for key in ('A', 'B'):
    V = meta[key]; W, D, r = V['W'], V['D'], min(V['r'], V['W']/2); zf, zb, zn = meta['zf'], meta['zb'], meta['zn']
    cx = PW/2; yb = 33*mm                                   # front edge of the base sits 33 mm above the page bottom
    Y = lambda z: yb + (zf - z)*mm                          # z (front positive) -> page y: the front is at the bottom of the page
    c.setFillColorRGB(*INK); c.setFont('Helvetica-Bold', 15); c.drawString(13*mm, PH - 14*mm, f"Robot base, shape {key} ({V['name']}): real size")
    c.setFont('Helvetica', 10.5); c.setFillColorRGB(*GREY)
    c.drawString(13*mm, PH - 20*mm, f"{W/25.4:.1f} in wide, {D/25.4:.1f} in deep. Print at 100% (\"Actual size\"), not \"Fit to page\".")
    # outline
    c.setStrokeColorRGB(*INK); c.setLineWidth(1.4); c.roundRect(cx - W/2*mm, Y(zf), W*mm, D*mm, r*mm, stroke=1, fill=0)
    # the Yoga
    c.setDash(5, 4); c.setLineWidth(1.0); c.setStrokeColorRGB(*GREY); c.circle(cx, Y(0), 65*mm, stroke=1, fill=0); c.setDash()
    c.setFont('Helvetica', 10); c.setFillColorRGB(*GREY); c.drawCentredString(cx, Y(0) - 42*mm, 'Stand the Yoga on this dashed circle')
    # neck
    c.setStrokeColorRGB(*INK); c.setLineWidth(0.8); c.circle(cx, Y(zn), 52*mm, stroke=1, fill=0); c.circle(cx, Y(zn), 31*mm, stroke=1, fill=0)
    c.line(cx - 5*mm, Y(zn), cx + 5*mm, Y(zn)); c.line(cx, Y(zn) - 5*mm, cx, Y(zn) + 5*mm)
    c.setFillColorRGB(*INK); c.drawCentredString(cx, Y(zn) + 9*mm, 'neck'); c.setFillColorRGB(*GREY); c.drawCentredString(cx, Y(zn) - 43*mm, 'neck foot ring')
    # cartridge slot
    w0, w1 = meta['well']; c.setLineWidth(1.0); c.setStrokeColorRGB(*INK); c.rect(cx - 20.4*mm, Y(w1), 40.8*mm, (w1 - w0)*mm, stroke=1, fill=0)
    c.setFillColorRGB(*INK); c.drawCentredString(cx, Y((w0 + w1)/2) - 1.3*mm, 'cartridge slot')
    c.setFont('Helvetica-Bold', 11); c.drawCentredString(cx, Y(zf) - 6*mm, 'FRONT')
    # scale check
    x0, y0 = 13*mm, 12*mm; c.setStrokeColorRGB(*GOLD); c.setLineWidth(1.2); c.line(x0, y0, x0 + 4*inch, y0)
    for i in range(5): c.line(x0 + i*inch, y0 - 2*mm, x0 + i*inch, y0 + 2*mm)
    c.setFont('Helvetica', 9.5); c.setFillColorRGB(*GOLD); c.drawString(x0 + 4*inch + 3*mm, y0 - 1.2*mm, 'Check: this bar should measure exactly 4 inches.')
    c.showPage()
c.save(); print('saved', OUT)
