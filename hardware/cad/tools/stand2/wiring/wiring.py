from PIL import Image, ImageDraw, ImageFont
F='/usr/share/fonts/opentype/inter/'; f=lambda n,s: ImageFont.truetype(F+n,s)
GOLD, INK, DIM, BG, BOX, LINE = (240,196,110),(236,232,224),(160,160,168),(23,24,26),(38,40,45),(70,72,78)
PWR, USB, VID, SIG = (232,96,76),(96,160,255),(190,130,255),(110,210,140)
W, H = 2240, 1640
im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
fb, fr, fs, ft = f('Inter-SemiBold.otf', 26), f('Inter-Regular.otf', 21), f('Inter-Regular.otf', 19), f('Inter-SemiBold.otf', 46)
d.text((40, 22), 'Wooden robot v1: full wiring', font=ft, fill=INK)
d.text((40, 82), 'Every cable, numbered. Colours: red = power, blue = USB, purple = picture, green = thin signal wires.', font=f('Inter-Regular.otf', 24), fill=DIM)
def box(x0, y0, x1, y1, title, sub=None, where=None, col=BOX):
    d.rounded_rectangle([x0, y0, x1, y1], 14, fill=col, outline=LINE, width=2)
    d.text((x0 + 16, y0 + 12), title, font=fb, fill=INK)
    if sub:
        for i, s in enumerate(sub): d.text((x0 + 16, y0 + 48 + i*25), s, font=fs, fill=DIM)
    if where:
        tw = d.textlength(where, font=fs); d.rounded_rectangle([x1 - tw - 28, y0 + 12, x1 - 10, y0 + 40], 12, outline=GOLD, width=1); d.text((x1 - tw - 19, y0 + 14), where, font=fs, fill=GOLD)
def port(x, y, label, side):
    d.rounded_rectangle([x - 9, y - 9, x + 9, y + 9], 4, fill=INK)
    tw = d.textlength(label, font=fs); d.text((x + 16, y - 12) if side == 'r' else (x - 16 - tw, y - 12), label, font=fs, fill=INK)
def wire(pts, col, n, at=None, dash=False):
    for a, b in zip(pts[:-1], pts[1:]): d.line([a, b], fill=col, width=5)
    for p in pts[1:-1]: d.ellipse([p[0] - 2, p[1] - 2, p[0] + 2, p[1] + 2], fill=col)
    x, y = at if at else ((pts[0][0] + pts[1][0])//2, (pts[0][1] + pts[1][1])//2)
    d.ellipse([x - 17, y - 17, x + 17, y + 17], fill=BG, outline=col, width=3); s = str(n); tw = d.textlength(s, font=fs); d.text((x - tw/2, y - 12), s, font=fs, fill=INK)
# wall
box(50, 210, 470, 320, 'Yoga’s own power adapter', ['the one that came with it'], 'wall')
box(50, 690, 470, 800, 'GeeekPi 5 V 4 A supply', ['with the switch on its cord'], 'wall')
box(50, 1010, 470, 1120, 'USB phone charger', ['2 A or more'], 'wall')
# yoga
box(640, 170, 1040, 560, 'Lenovo Yoga', ['', '', '', '', '', '', '', '', '', '', '', 'the computer; ports are on its back'], 'base')
port(640, 265, 'Power in (USB-C)', 'r'); port(1040, 245, 'HDMI', 'l'); port(1040, 320, 'USB-A', 'l'); port(1040, 400, 'USB-C', 'l')
# hub
box(1180, 340, 1420, 460, 'USB hub', ['4 ports  ·  to buy'], None)
# right column
box(1640, 150, 2190, 300, '7 inch screen', None, 'head'); port(1640, 215, 'Display', 'r'); port(1640, 265, 'Touch (either one)', 'r')
box(1640, 340, 2190, 440, 'Camera', ['Arducam board, in the hat'], 'head'); port(1640, 400, '', 'r')
box(1640, 480, 1900, 590, 'Reader’s USB adapter', ['CP2102'], None); port(1640, 545, '', 'r')
box(1990, 480, 2190, 590, 'Card reader', ['PN532, in the base'], None)
box(1640, 640, 2190, 800, 'Motor board', None, None); d.text((1950, 654), 'yellow jumpers stay on B', font=fs, fill=DIM); port(1640, 695, 'USB-C  (data only)', 'r'); port(1640, 755, 'Round socket  (power)', 'r'); port(2090, 800, '', 'r')
d.text((1962, 760), 'white socket', font=fs, fill=INK)
box(1840, 880, 2190, 980, 'Neck motor', ['Feetech STS3215, 7.4 V type'], 'neck')
box(860, 715, 1240, 795, 'USB-C to round-plug cable', ['plain 5 V  ·  to buy'], None)
box(640, 1010, 1040, 1120, 'Light strip', ['warm white, with its dimmer'], 'base')
# wires
wire([(470, 265), (640, 265)], PWR, 1)
wire([(1040, 245), (1520, 245), (1520, 215), (1640, 215)], VID, 2, (1280, 245))
wire([(1040, 320), (1570, 320), (1570, 265), (1640, 265)], USB, 3, (1280, 320))
wire([(1040, 400), (1180, 400)], USB, 4)
wire([(1420, 370), (1600, 370), (1600, 400), (1640, 400)], USB, 5, (1500, 370))
wire([(1420, 400), (1550, 400), (1550, 545), (1640, 545)], USB, 6, (1550, 480))
wire([(1420, 430), (1490, 430), (1490, 695), (1640, 695)], USB, 7, (1490, 580))
wire([(1900, 535), (1990, 535)], SIG, 8)
wire([(470, 755), (860, 755)], PWR, 9)
wire([(1240, 755), (1640, 755)], PWR, 10)
wire([(2090, 800), (2090, 880)], SIG, 11)
wire([(470, 1065), (640, 1065)], PWR, 12)
# list
y = 1190; d.line([40, y - 24, W - 40, y - 24], fill=LINE, width=2)
rows = [(1, PWR, 'Yoga’s adapter into its Power in port.'), (2, VID, 'HDMI cable you have: Yoga HDMI to the screen’s Display port.'),
        (3, USB, 'Micro-USB cable you have: Yoga USB-A to a Touch port. It carries touch and powers the screen.'), (4, USB, 'Hub into the Yoga’s USB-C port.'),
        (5, USB, 'Camera’s USB cable into the hub.'), (6, USB, 'Reader’s USB adapter into the hub.'),
        (7, USB, 'Motor board’s USB-C into the hub. Data only: it does not power the motor.'), (8, SIG, 'Four thin wires, about 30 cm: VCC to 5V, GND to GND, TXD to RXD, RXD to TXD.'),
        (9, PWR, '5 V supply’s USB-C plug into the adapter cable.'), (10, PWR, 'Adapter cable’s round plug into the board’s round socket. Switch on last.'),
        (11, SIG, 'Motor’s 3-wire cable into either white socket on the board.'), (12, PWR, 'Light strip’s USB plug into the phone charger, not the hub.')]
for i, (n, col, t) in enumerate(rows):
    x = 40 + (i % 2)*1100; yy = y + (i // 2)*44
    d.ellipse([x, yy, x + 34, yy + 34], outline=col, width=3); s = str(n); tw = d.textlength(s, font=fs); d.text((x + 17 - tw/2, yy + 5), s, font=fs, fill=INK); d.text((x + 48, yy + 4), t, font=fr, fill=INK)
y2 = y + 6*44 + 22; d.line([40, y2 - 12, W - 40, y2 - 12], fill=LINE, width=2)
d.text((40, y2), 'Rules', font=fb, fill=GOLD)
for i, t in enumerate(['The motor gets 5 V only. Never the white 9 V adapter. Ignore “DC 9-12.6V” printed on the board.', 'Three wall plugs in all: Yoga, motor supply, light. A small power strip keeps them together.']):
    d.text((140, y2 + 2 + i*30), t, font=fr, fill=INK)
d.text((1240, y2), 'Still to buy', font=fb, fill=GOLD)
for i, t in enumerate(['USB-C to 5.5 x 2.1 mm round-plug cable (plain 5 V), a 4-port USB hub,', 'and 30 cm jumper wires if yours are shorter.']):
    d.text((1420, y2 + 2 + i*30), t, font=fr, fill=INK)
im.save('/home/claude/robot/stand2/robot-wiring.png'); print(im.size)
