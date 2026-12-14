from PIL import Image, ImageDraw, ImageFont
import re
src = open('/home/claude/robot/stand2/motor/annotate.py').read()
F = re.search(r"^F = (.+)$", src, re.M).group(1); F = eval(F)
def font(n, s): return ImageFont.truetype(F + n, s)
GOLD, INK, DIM, BG, LINE = (240, 196, 110), (236, 232, 224), (160, 160, 168), (23, 24, 26), (52, 53, 58)
D = '/home/claude/robot/stand2/head/'
CW, CH, PAD, TOP = 640, 560, 0, 120
OPTS = [('ring', 'A', 'Slat ring', ['Short slats all round the edge,', 'the same stripes as the base.', 'Front 185 x 139 mm, 15 mm thick.']),
        ('back', 'B', 'Wood back', ['Black front, a wooden panel', 'behind it, a lit gap between.', 'Front 187 x 141 mm, 16 mm thick.']),
        ('bare', 'C', 'No case', ['One thin black shell, nothing', 'else. Thick only in the middle.', 'Front 178 x 132 mm, 6 mm at the edge.'])]
W = CW*3; H = TOP + CH*2 + 250
im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
ft, fr, fh, fs = font('Inter-SemiBold.otf', 44), font('Inter-Regular.otf', 25), font('Inter-SemiBold.otf', 32), font('Inter-Regular.otf', 23)
d.text((40, 22), 'New screen case: three directions', font=ft, fill=INK)
d.text((40, 78), 'Idea pictures on the pill base, all at the same scale. Not cut or print files.', font=fr, fill=DIM)
for i, (k, L, name, lines) in enumerate(OPTS):
    for j, t in enumerate(('front', 'rear')):
        im.paste(Image.open(D + f'{t}_{k}.png'), (i*CW, TOP + j*CH))
    y = TOP + 2*CH + 18; x = i*CW + 40
    d.text((x, y), L, font=fh, fill=GOLD); d.text((x + 40, y), '·  ' + name, font=fh, fill=GOLD)
    for n, ln in enumerate(lines): d.text((x, y + 50 + n*30), ln, font=fs, fill=INK)
for i in (1, 2): d.rectangle([i*CW - 2, TOP, i*CW + 1, TOP + 2*CH], fill=BG)
d.rectangle([0, TOP + CH - 2, W, TOP + CH + 1], fill=BG)
# today's head, small, for comparison
t = Image.open(D + 'front_now.png').resize((224, 196)); im.paste(t, (W - 224 - 24, 6)); d.rectangle([W - 224 - 24, 6, W - 24, 202], outline=LINE, width=2)
d.text((W - 224 - 24 - d.textlength('Today: 198 x 141 mm  ', font=fs), 84), 'Today: 198 x 141 mm', font=fs, fill=DIM)
d.text((40, H - 62), 'Sizes are first guesses: the screen\'s two plugs on its right edge still have to be hidden, which may add up to 12 mm of width.', font=fs, fill=DIM)
im.save('/home/claude/robot/stand2/screen-case-ideas.png'); print(im.size)
