"""One-page card: how to wire the motor on the desk for a first test. Schematic."""
from PIL import Image, ImageDraw, ImageFont
F = '/usr/share/fonts/opentype/inter/'
def font(n, s): return ImageFont.truetype(F + n, s)
ft, fh, fr, fd, fsm = font('Inter-SemiBold.otf', 44), font('Inter-SemiBold.otf', 30), font('Inter-Regular.otf', 25), font('Inter-SemiBold.otf', 24), font('Inter-Regular.otf', 21)
GOLD, INK, DIM, BG, CARD = (240, 196, 110), (236, 232, 224), (160, 160, 168), (23, 24, 26), (33, 34, 37)
BOX, BOX2, GREEN, WHITE, STEEL, RED = (58, 60, 66), (74, 76, 83), (96, 168, 104), (226, 224, 216), (176, 180, 188), (214, 96, 80)
S = 2; W, H = 1600, 980
im = Image.new('RGB', (W*S, H*S), BG); d = ImageDraw.Draw(im)
def T(xy, t, f, fill, anchor=None):
    ff = f.font_variant(size=f.size*S)
    if anchor == 'c': w = d.textlength(t, font=ff); d.text((xy[0]*S - w/2, xy[1]*S), t, font=ff, fill=fill)
    else: d.text((xy[0]*S, xy[1]*S), t, font=ff, fill=fill)
def R(b, r=0, **k):
    if 'width' in k: k['width'] *= S
    d.rounded_rectangle([b[0]*S, b[1]*S, b[2]*S, b[3]*S], r*S, **k)
def C(cx, cy, r, **k): d.ellipse([(cx - r)*S, (cy - r)*S, (cx + r)*S, (cy + r)*S], **k)
def L(pts, w=5, fill=STEEL): d.line([(x*S, y*S) for x, y in pts], fill=fill, width=w*S, joint='curve')
def badge(x, y, ch):
    C(x, y, 20, fill=GOLD); ff = font('Inter-SemiBold.otf', 30).font_variant(size=30*S); w = d.textlength(ch, font=ff); d.text((x*S - w/2, (y - 19)*S), ch, font=ff, fill=BG)
T((40, 24), 'Make the motor move on your desk', ft, INK)
T((40, 78), 'A first test before it goes in the neck. Three cables, then Codex does the rest.', fr, DIM)
R((40, 130, 1560, 620), r=14, fill=CARD)
# supply
R((90, 250, 330, 400), r=12, fill=BOX); T((210, 292), '5 V supply', fd, INK, 'c'); T((210, 330), 'your GeeekPi', fsm, DIM, 'c')
# board
R((610, 220, 990, 430), r=12, fill=BOX)
T((800, 236), 'Motor board', fd, INK, 'c')
R((630, 300, 700, 360), r=6, fill=(20, 20, 22)); T((665, 366), 'round jack', fsm, DIM, 'c')
R((900, 304, 970, 334), r=6, fill=STEEL); T((935, 342), 'USB-C', fsm, DIM, 'c')
R((745, 376, 800, 412), r=4, fill=WHITE); R((815, 376, 870, 412), r=4, fill=WHITE)
R((776, 296, 824, 322), r=3, fill=(232, 208, 72)); T((800, 328), 'yellow jumpers', fsm, DIM, 'c')
# yoga
R((1270, 250, 1510, 400), r=12, fill=BOX); T((1390, 292), 'Yoga', fd, INK, 'c'); T((1390, 330), 'any USB port', fsm, DIM, 'c')
# motor
R((640, 500, 960, 590), r=12, fill=BOX2); T((800, 528), 'Motor', fd, INK, 'c')
# cables
L([(330, 325), (630, 330)], 6, (40, 40, 44)); L([(330, 325), (630, 330)], 3, STEEL)
L([(970, 319), (1270, 325)], 6, (40, 40, 44)); L([(970, 319), (1270, 325)], 3, STEEL)
L([(772, 412), (772, 455), (800, 470), (800, 500)], 6, (40, 40, 44)); L([(772, 412), (772, 455), (800, 470), (800, 500)], 3, WHITE)
badge(800, 462, '1'); badge(1120, 300, '2'); badge(480, 304, '3')
T((480, 346), 'USB-C to round plug', fsm, DIM, 'c'); T((1120, 342), 'USB-C cable', fsm, DIM, 'c'); T((900, 452), '3-wire cable, either white socket', fsm, DIM)
T((64, 146), 'Plug them in this order', fd, GOLD)
# steps
y = 652
steps = [('1', "Motor's 3-wire cable into either white socket on the board."), ('2', "Board's USB-C into the Yoga. This is data only."),
         ('3', '5 V supply into the round jack. Switch it on last.'), ('4', 'Paste codex-prompt-neck-motor.md into Codex and follow it.')]
for i, (ch, txt) in enumerate(steps):
    badge(84, y + 20, ch); T((120, y + 4), txt, fr, INK); y += 56
T((880, 652), 'Rules', fh, GOLD); yy = 700
for txt, col in (('5 V only. The board says DC 9-12.6V: ignore it.', INK), ('Leave the yellow jumpers where they are.', INK), ('Nothing bolted to the motor yet.', INK),
                 ('Codex says the motor does not answer?', INK), ('The 5 V supply is off, or its plug is not in.', DIM)):
    if col == INK: C(888, yy + 14, 4, fill=GOLD)
    T((908, yy), txt, fr, col); yy += 38
R((40, 896, 1560, 952), r=12, fill=CARD)
T((64, 910), 'No round-plug cable yet?  Do 1, 2 and 4. Codex will find the board and say the motor has no power. That is as far as it goes today.', fsm, INK)
im = im.resize((W, H), Image.LANCZOS); im.save('/home/claude/robot/stand2/motor-bench-test.png'); print(im.size)
