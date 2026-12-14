import json
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/robot/fab/pill-frame/guide/'; meta = json.load(open(D + '../frame.json'))['meta']
F = '/usr/share/fonts/opentype/inter/'
def font(n, s): return ImageFont.truetype(F + n, s)
ft, fh, fr, fd = font('Inter-SemiBold.otf', 44), font('Inter-SemiBold.otf', 30), font('Inter-Regular.otf', 25), font('Inter-SemiBold.otf', 24)
GOLD, INK, DIM, BG, LINE = (240, 196, 110), (236, 232, 224), (160, 160, 168), (23, 24, 26), (52, 53, 58)
CW, RH, TOP, CROP = 800, 500, 118, 50
W, H = 2*CW, TOP + 2*RH + 60
im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
def wrap(text, f, width):
    out, cur = [], ''
    for w in text.split():
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=f) <= width: cur = t
        else: out.append(cur); cur = w
    return out + [cur]
d.text((40, 24), 'The frame: your long print', font=ft, fill=INK)
d.text((40, 78), 'The test slice, carried all the way round the pill. The slats glue onto it.', font=fr, fill=DIM)
cells = [('print', 0, 0, 'What prints'), ('front', 1, 0, 'With slats, over the Yoga'), ('back', 0, 1, 'The back stays open for the plugs')]
for k, cx, cy, cap in cells:
    ox, oy = cx*CW, TOP + cy*(RH + 30)
    im.paste(Image.open(D + k + '.png').convert('RGB').crop((0, CROP, CW, CROP + RH)), (ox, oy))
    d.text((ox + 40, oy + 16), cap, font=fd, fill=GOLD)
d.rectangle([CW - 3, TOP, CW + 2, TOP + RH], fill=BG)
ox, y = CW + 40, TOP + RH + 30 + 14
SECTIONS = [('Print it', ['pill-frame-print.stl in matte black, as it sits, no supports. Same settings as the slice.',
                          f"It is {meta['print_mm'][0]:.0f} x {meta['print_mm'][1]:.0f} mm on the bed, {meta['print_mm'][2]:.0f} mm tall, about {meta['grams']} g.",
                          'The four small discs in the middle are the feet.']),
            ('Different from the mock-up', [f"{meta['inches'][1]} in deep, not 7.5, so the cartridge reader fits in front of the slot.",
                                            f"{meta['n_slats']} slats: {meta['on_frame']} on this frame, {meta['on_door']} on a back door later.",
                                            'It is floppy at the back until the wood top is glued on. Handle it gently.'])]
for hd, items in SECTIONS:
    d.text((ox, y), hd, font=fh, fill=GOLD); y += 46
    for txt in items:
        d.ellipse([ox + 4, y + 10, ox + 12, y + 18], fill=GOLD)
        for ln in wrap(txt, fr, CW - 120): d.text((ox + 28, y), ln, font=fr, fill=INK); y += 31
        y += 8
    y += 14
im.save('/home/claude/robot/fab/pill-frame/pill-frame-guide.png'); print(im.size)
