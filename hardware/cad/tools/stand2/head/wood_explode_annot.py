import json
from PIL import Image, ImageDraw, ImageFont
F='/usr/share/fonts/opentype/inter/'; f=lambda n,s: ImageFont.truetype(F+n,s)
GOLD, INK, DIM, BG = (240,196,110),(236,232,224),(160,160,168),(23,24,26)
D='/home/claude/robot/stand2/head/'; P=json.load(open(D+'wood_explode_pts.json'))
CX0, CY0 = 200, 150; TOP = 120
ren = Image.open(D+'wood_explode.png').crop((CX0, CY0, CX0+1400, CY0+620))
W = 1400; H = TOP + 620 + 470
im = Image.new('RGB', (W, H), BG); im.paste(ren, (0, TOP)); d = ImageDraw.Draw(im)
def pt(k): x, y = P[k]; return (x - CX0, y - CY0 + TOP)
d.text((40, 22), 'How the wood head goes together', font=f('Inter-SemiBold.otf', 44), fill=INK)
d.text((40, 78), 'Seen from behind and pulled apart. The face (1) is at the far end.', font=f('Inter-Regular.otf', 24), fill=DIM)
fn = f('Inter-SemiBold.otf', 24); fs = f('Inter-Regular.otf', 21)
ytag = TOP + 40
xs = {}
for i in range(1, 9):
    x, y = pt(f'L{i}'); ty = ytag + (0 if i <= 4 else 30)
    d.line([x, y - 4, x, ty + 30], fill=GOLD, width=2); d.ellipse([x - 3, y - 7, x + 3, y - 1], fill=GOLD)
    d.ellipse([x - 16, ty - 2, x + 16, ty + 30], outline=GOLD, width=2)
    tw = d.textlength(str(i), font=fn); d.text((x - tw/2, ty), str(i), font=fn, fill=GOLD); xs[i] = (x, ty)
def bracket(a, b, label):
    x0, y0 = xs[a][0] - 18, xs[a][1] - 14; x1 = xs[b][0] + 18
    d.line([x0, y0, x1, y0], fill=GOLD, width=2); d.line([x0, y0, x0, y0 + 8], fill=GOLD, width=2); d.line([x1, y0, x1, y0 + 8], fill=GOLD, width=2)
    tw = d.textlength(label, font=fs); d.text(((x0 + x1)/2 - tw/2, y0 - 30), label, font=fs, fill=INK)
bracket(8, 5, 'LID: glue 5, 6, 7, 8 together'); bracket(4, 1, 'FRONT BLOCK: glue 1, 2, 3, 4 together')
def call(k, tx, ty, lines, dx=0, dy=0):
    x, y = pt(k); x += dx; y += dy
    d.line([x, y, tx, ty + 12], fill=GOLD, width=2); d.ellipse([x - 4, y - 4, x + 4, y + 4], outline=GOLD, width=2)
    for j, ln in enumerate(lines):
        fo = fn if j == 0 else fs; lx = tx + 6 if tx > x else 40
        d.text((lx, ty + j*28), ln, font=fo, fill=GOLD if j == 0 else DIM)
call('screen', 1060, TOP + 560, ['Your screen', 'glass faces the face (1)'], dx=-10, dy=150)
call('screw', 230, TOP + 120, ['3 screws', 'from the old case'])
call('bracket', 268, TOP + 520, ['Bracket', 'you already have it'], dx=-6, dy=-20)
y = TOP + 640
d.text((40, y), 'The layers', font=f('Inter-SemiBold.otf', 30), fill=GOLD)
names = ['1  face', '2  glass pocket', '3  glass pocket', '4  board pocket', '5  keeper (small holes)', '6  spacer (big holes)', '7  spacer (big holes)', '8  back']
for i, n in enumerate(names): d.text((40 + (i % 4)*330, y + 48 + (i // 4)*32), n, font=f('Inter-Regular.otf', 22), fill=INK)
y += 140
d.text((40, y), 'Steps', font=f('Inter-SemiBold.otf', 30), fill=GOLD); y += 46
steps = ['Glue 1 to 4 into the front block (wider face border at the bottom) and 5 to 8 into the lid. Let both dry.',
         'Lay the front block face down. Drop the screen in, glass first, and plug in its cables.',
         'Put the lid on. Three screws go down the big holes in the back into the front block.',
         'Hook the bracket under the chin at the bottom of the lid and drive its screw into the small hole.']
for i, s in enumerate(steps):
    d.text((40, y), str(i + 1), font=fn, fill=GOLD); d.text((76, y), s, font=f('Inter-Regular.otf', 22), fill=INK); y += 36
im.save('/home/claude/robot/fab/case-b-wood/case-b-wood-assembly.png'); print(im.size)
