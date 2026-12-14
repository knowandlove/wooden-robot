from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/robot/stand2/blend/'; F = '/usr/share/fonts/opentype/inter/'
def font(n, s): return ImageFont.truetype(F + n, s)
ft, fh, fr = font('Inter-SemiBold.otf', 46), font('Inter-SemiBold.otf', 32), font('Inter-Regular.otf', 26)
GOLD, INK, DIM, BG = (240, 196, 110), (236, 232, 224), (160, 160, 168), (23, 24, 26)
CW, RH, CAP, TOP, CROP = 960, 500, 78, 122, 30
W, H = 2*CW, TOP + 2*(RH + CAP) + 10
im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
d.text((40, 26), 'The new base, up close', font=ft, fill=INK)
d.text((40, 82), 'Same model as the size sheet. Top row: light on. Bottom row: light off.', font=fr, fill=DIM)
CELLS = [('close_A', 'A · Pill', 'light on'), ('close_B', 'B · Square', 'light on'), ('off_A', 'A · Pill', 'light off'), ('off_B', 'B · Square', 'light off')]
for i, (f, t, s) in enumerate(CELLS):
    ox, oy = (i % 2)*CW, TOP + (i//2)*(RH + CAP)
    im.paste(Image.open(D + f + '.png').convert('RGB').crop((0, CROP, CW, CROP + RH)), (ox, oy))
    if i % 2: d.rectangle([ox - 3, oy, ox + 2, oy + RH], fill=BG)
    d.text((ox + 40, oy + RH + 16), t, font=fh, fill=GOLD); tw = d.textlength(t, font=fh)
    d.text((ox + 40 + tw + 16, oy + RH + 22), s, font=fr, fill=DIM)
im.save('/home/claude/robot/stand2/new-base-close-up.png'); print(im.size)
