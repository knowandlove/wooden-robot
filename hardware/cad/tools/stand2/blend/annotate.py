import json, math
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/robot/stand2/blend/'; P = json.load(open(D + 'pts.json')); meta = json.load(open(D + 'blend.json'))['meta']
F = '/usr/share/fonts/opentype/inter/'
def font(n, s): return ImageFont.truetype(F + n, s)
ft, fh, fr, fs, fd, ftag = font('Inter-SemiBold.otf', 46), font('Inter-SemiBold.otf', 34), font('Inter-Regular.otf', 26), font('Inter-Regular.otf', 21), font('Inter-SemiBold.otf', 25), font('Inter-SemiBold.otf', 22)
GOLD, INK, DIM, BG, LINE = (240, 196, 110), (236, 232, 224), (160, 160, 168), (23, 24, 26), (52, 53, 58)
WOOD, WOOD_E, CARTC, BLACK, NECK, ALU = (217, 189, 142), (150, 124, 84), (192, 154, 98), (30, 31, 34), (52, 53, 58), (150, 153, 160)
CW, RH, CAP, PH, TOP, NOTE, CROP = 640, 550, 172, 566, 122, 296, 28
W, H = 3*CW, TOP + RH + CAP + PH + NOTE
im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
def wrap(text, f, width):
    out, cur = [], ''
    for w in text.split():
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=f) <= width: cur = t
        else: out.append(cur); cur = w
    return out + [cur]
IN = lambda mm: f'{mm/25.4:.1f} in'
d.text((40, 26), 'The new base at real size', font=ft, fill=INK)
d.text((40, 82), 'Renders 5 and 6 blended, on the real robot. Every picture here is at the same scale.', font=fr, fill=DIM)
COLS = [('now', 'Today', 'The wood collar sits on the Yoga. The cartridge slides in at the front.', f"Base {IN(meta['base_now'])} tall."),
        ('A', 'A · Pill', 'As small as the Yoga allows. Round ends, like the eyes.', f"{IN(meta['A']['W'])} wide, {IN(meta['A']['D'])} deep, {IN(meta['y_top'])} tall."),
        ('B', 'B · Square', 'As wide as the screen. Spare room inside for the motor board and wires.', f"{IN(meta['B']['W'])} wide, {IN(meta['B']['D'])} deep, {IN(meta['y_top'])} tall.")]
# ---- row 1: the three renders, same camera
for i, (k, title, l1, l2) in enumerate(COLS):
    ox, oy = i*CW, TOP
    im.paste(Image.open(D + f'main_{k}.png').convert('RGB').crop((0, CROP, CW, CROP + RH)), (ox, oy))
    if i: d.rectangle([ox - 3, oy, ox + 2, oy + RH], fill=BG)
    (x0, y0), (x1, y1) = P[f'main_{k}']['b0'], P[f'main_{k}']['b1']; y0 -= CROP; y1 -= CROP; x = ox + min(x0, x1) - 16
    d.line([x, oy + y0, x, oy + y1], fill=GOLD, width=3)
    for y in (y0, y1): d.line([x - 8, oy + y, x + 8, oy + y], fill=GOLD, width=3)
    lab = IN(meta['base_now'] if k == 'now' else meta['y_top']); tw = d.textlength(lab, font=fd)
    d.text((x - 20 - tw, oy + (y0 + y1)/2 - 15), lab, font=fd, fill=GOLD)
    y = oy + RH + 14
    d.text((ox + 40, y), title, font=fh, fill=GOLD if k != 'now' else INK); y += 48
    for ln in wrap(l1, fr, CW - 76): d.text((ox + 40, y), ln, font=fr, fill=INK); y += 33
    d.text((ox + 40, y + 2), l2, font=fr, fill=DIM)
# callout on A: the cartridge
cx, cy = P['main_A']['cart']; cy -= CROP; ox, oy = CW, TOP; lx, ly = 42, 318 - CROP
d.text((ox + lx, oy + ly), 'Cartridge,', font=fd, fill=GOLD); d.text((ox + lx, oy + ly + 30), 'standing up', font=fd, fill=GOLD)
d.line([ox + lx + 118, oy + ly + 52, ox + cx - 16, oy + cy - 6], fill=GOLD, width=2); d.ellipse([ox + cx - 22, oy + cy - 12, ox + cx - 10, oy + cy], outline=GOLD, width=2)
# ---- row 2: footprints, drawn to scale (2 px per mm), looking straight down, front at the bottom
S = 2.0; SS = 2                                                    # supersample for clean edges
def plan(k):
    c = Image.new('RGB', (CW*SS, PH*SS), BG); g = ImageDraw.Draw(c); s = S*SS
    X0, Z0 = CW*SS/2, (84 + 107.4*S)*SS                              # the Yoga's centre: same spot in all three
    px = lambda x, z: (X0 + x*s, Z0 + z*s)
    def rrect(x0, z0, x1, z1, r, **kw): g.rounded_rectangle([*px(x0, z0), *px(x1, z1)], radius=r*s, **kw)
    def circ(x, z, r, **kw): g.ellipse([X0 + (x - r)*s, Z0 + (z - r)*s, X0 + (x + r)*s, Z0 + (z + r)*s], **kw)
    def dash(p, q, fill, w=2, on=9, off=7):
        L = math.dist(p, q); n = int(L/((on + off)*SS)) + 1
        for i in range(n):
            a, b = i*(on + off)*SS/L, min(1, (i*(on + off) + on)*SS/L)
            if a < 1: g.line([p[0] + (q[0] - p[0])*a, p[1] + (q[1] - p[1])*a, p[0] + (q[0] - p[0])*b, p[1] + (q[1] - p[1])*b], fill=fill, width=w*SS)
    def dcirc(x, z, r, fill, w=2, n=36):
        for i in range(n):
            a0, a1 = 2*math.pi*i/n, 2*math.pi*(i + 0.55)/n
            g.arc([X0 + (x - r)*s, Z0 + (z - r)*s, X0 + (x + r)*s, Z0 + (z + r)*s], math.degrees(a0), math.degrees(a1), fill=fill, width=w*SS)
    if k == 'now':
        Wd, zf, zb, zn = 130.0, 87.3, -65.0, 0.0
        g.rectangle([*px(-20, 22.3), *px(20, 87.3)], fill=CARTC, outline=WOOD_E, width=2*SS)
        circ(0, 0, 65, fill=WOOD, outline=WOOD_E, width=2*SS)
    else:
        V = meta[k]; Wd, zf, zb, zn = V['W'], meta['zf'], meta['zb'], meta['zn']
        rrect(-Wd/2, zb, Wd/2, zf, min(V['r'], Wd/2), fill=WOOD, outline=WOOD_E, width=2*SS)
        dcirc(0, 0, 65, ALU)
        w0, w1 = meta['well']; g.rectangle([*px(-22.3, w0 - 1.5), *px(22.3, w1 + 1.5)], fill=BLACK)
        g.rectangle([*px(-20, w0 + 0.3), *px(20, w1 - 0.3)], fill=CARTC)
    circ(0, zn, 52, fill=BLACK); circ(0, zn, 31, fill=NECK)
    hb0, hb1 = P[f'bounds_{k}']                                         # the head, from the model
    a, b, c_, e = px(hb0[0], hb0[2]), px(hb1[0], hb0[2]), px(hb1[0], hb1[2]), px(hb0[0], hb1[2])
    for p, q in ((a, b), (b, c_), (c_, e), (e, a)): dash(p, q, (120, 122, 130))
    c = c.resize((CW, PH), Image.LANCZOS); g = ImageDraw.Draw(c); s = S; X0, Z0 = CW/2, 84 + 107.4*S
    px = lambda x, z: (X0 + x*s, Z0 + z*s)
    # dimensions
    yb = px(0, zf)[1] + 26; xl, xr = px(-Wd/2, 0)[0], px(Wd/2, 0)[0]
    g.line([xl, yb, xr, yb], fill=GOLD, width=3)
    for x in (xl, xr): g.line([x, yb - 8, x, yb + 8], fill=GOLD, width=3)
    lab = IN(Wd) + ' wide'; g.text(((xl + xr)/2 - g.textlength(lab, font=fd)/2, yb + 10), lab, font=fd, fill=GOLD)
    xd = min(xl, px(hb0[0], 0)[0]) - 26; y0, y1 = px(0, zb)[1], px(0, zf)[1]
    g.line([xd, y0, xd, y1], fill=GOLD, width=3)
    for y in (y0, y1): g.line([xd - 8, y, xd + 8, y], fill=GOLD, width=3)
    lab = IN(zf - zb); tw = g.textlength(lab, font=fd); g.text((xd - 12 - tw, (y0 + y1)/2 - 30), lab, font=fd, fill=GOLD)
    g.text((xd - 12 - g.textlength('deep', font=fd), (y0 + y1)/2), 'deep', font=fd, fill=GOLD)
    hx, hy = px(hb1[0], hb0[2]); t = 'head, above'; g.text((hx - g.textlength(t, font=fs), hy - 30), t, font=fs, fill=(150, 152, 160))
    if k != 'now':
        t = 'Yoga inside'; g.text((X0 - g.textlength(t, font=fs)/2, px(0, 32)[1]), t, font=fs, fill=(110, 104, 92))
    return c
for i, (k, *_r) in enumerate(COLS): im.paste(plan(k), (i*CW, TOP + RH + CAP))
d.text((40, TOP + RH + CAP + 10), 'Looking straight down. The front is at the bottom.', font=fs, fill=DIM)
d.text((CW + 40, TOP + RH + CAP + 10), f"About {meta['A']['area_x']:.1f} times today's counter space.", font=fs, fill=DIM)
d.text((2*CW + 40, TOP + RH + CAP + 10), f"About {meta['B']['area_x']:.1f} times today's counter space.", font=fs, fill=DIM)
# ---- notes
y0 = TOP + RH + CAP + PH; d.line([40, y0 + 4, W - 40, y0 + 4], fill=LINE, width=2); d.line([40, TOP + RH + CAP - 4, W - 40, TOP + RH + CAP - 4], fill=LINE, width=2)
NOTES = [('Same as today', ['The head and hat are your parts, at the same height.', 'Your cartridges still work. They stand in a slot in the top.']),
         ('What changes', ['The collar is gone. One shell lowers over the Yoga: wood top, wood slats, black foot.',
                           f"The neck is {IN(meta['neck_len'] - meta['neck_len_now'])} longer. That is where the motor would hide.",
                           'The head sits further back, so it can turn all the way without touching the cartridge.']),
         ('Good to know', ['The glow needs a small light strip inside. That is one more part to buy.',
                           'The slats are small strips of your basswood, cut on the xTool: about 40 for A, about 50 for B.',
                           'This is a mock-up. The sizes are real. Details like the back, where the Yoga\'s ports are, still need designing.'])]
for i, (hd, items) in enumerate(NOTES):
    ox = i*CW; y = y0 + 26; d.text((ox + 40, y), hd, font=fd, fill=GOLD); y += 44
    for txt in items:
        d.ellipse([ox + 42, y + 10, ox + 50, y + 18], fill=GOLD)
        for ln in wrap(txt, fs, CW - 110): d.text((ox + 64, y), ln, font=fs, fill=INK); y += 28
        y += 8
im.save('/home/claude/robot/stand2/new-base-real-size.png'); print(im.size)
