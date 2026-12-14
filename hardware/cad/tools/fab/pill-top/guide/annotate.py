import json, math
from PIL import Image, ImageDraw, ImageFont
D = '/home/claude/robot/fab/pill-top/guide/'; J = json.load(open(D + '../top.json')); meta = J['meta']; plan = J['plan']; P = json.load(open(D + 'pts.json'))
F = '/usr/share/fonts/opentype/inter/'
def font(n, s): return ImageFont.truetype(F + n, s)
ft, fh, fr, fd, fs = font('Inter-SemiBold.otf', 44), font('Inter-SemiBold.otf', 30), font('Inter-Regular.otf', 25), font('Inter-SemiBold.otf', 23), font('Inter-Regular.otf', 21)
GOLD, INK, DIM, BG, LINE = (240, 196, 110), (236, 232, 224), (160, 160, 168), (23, 24, 26), (52, 53, 58)
WOOD, WOOD2, EDGE = (222, 196, 150), (207, 180, 134), (74, 54, 38)
CW, RH, TOP, CROP = 800, 540, 118, 30
W, H = 2*CW, TOP + 2*RH + 60
S = 4                                                                    # supersample the plan drawing
im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
def wrap(text, f, width):
    out, cur = [], ''
    for w in text.split():
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=f) <= width: cur = t
        else: out.append(cur); cur = w
    return out + [cur]
d.text((40, 24), 'The wood top', font=ft, fill=INK)
d.text((40, 78), f"Two layers of your basswood, glued. {meta['inches'][0]} x {meta['inches'][1]} in. It sits on the frame's four small pegs.", font=fr, fill=DIM)

# ---- panel 1: what the file cuts (same layout as the file: two pieces lying on their sides, front to the right) ----
CARD = Image.open(D + 'built.png').convert('RGB').getpixel((6, 300))          # same card colour as the 3D panels
sc = 1.50; PW, PH = CW, RH
pl = Image.new('RGB', (PW*S, PH*S), CARD); pd = ImageDraw.Draw(pl)
x0 = 272.0; yU, yL = 44.0 + 73*sc, 44.0 + 73*sc + (146 + 12)*sc                 # the two pieces on the panel (px)
def pg(x, z, cy): return ((x0 + (z + 97)*sc)*S, (cy + x*sc)*S)
for key, cy, col in (('upper', yU, WOOD), ('lower', yL, WOOD2)):
    rings = plan[key]
    pd.polygon([pg(x, z, cy) for x, z in rings[0]], fill=col)
    for r in rings[1:]: pd.polygon([pg(x, z, cy) for x, z in r], fill=CARD)
    for r in rings: pd.line([pg(x, z, cy) for x, z in r] + [pg(*r[0], cy)], fill=EDGE, width=2*S)
    cxp, cyp = pg(0, meta['zn'], cy); rr = meta['ring_r']*sc*S                     # where the black ring will sit (dashed)
    for k in range(48):
        a0, a1 = math.radians(k*7.5), math.radians(k*7.5 + 4.0)
        pd.line([cxp + rr*math.cos(a0), cyp + rr*math.sin(a0), cxp + rr*math.cos(a1), cyp + rr*math.sin(a1)], fill=(60, 52, 46), width=S + 2)
pl = pl.resize((PW, PH), Image.LANCZOS); im.paste(pl, (0, TOP)); d = ImageDraw.Draw(im)
d.text((40, TOP + 16), 'What the file cuts', font=fd, fill=GOLD)
def pp(x, z, cy): return (x0 + (z + 97)*sc, cy + x*sc)
def lab(lines, tx, ty, targets, side='r'):
    tw = max(d.textlength(t, font=fs) for t in lines)
    for j, t in enumerate(lines): d.text((tx, TOP + ty + j*26), t, font=fs, fill=INK)
    sx = tx + tw + 8 if side == 'r' else tx - 8; sy = TOP + ty + 13*len(lines)
    for px, py in targets:
        d.line([sx, sy, px, TOP + py], fill=GOLD, width=2); d.ellipse([px - 4, TOP + py - 4, px + 4, TOP + py + 4], outline=GOLD, width=2)
lab(['Upper layer:', 'the one you see'], 40, 70, [pp(-52, -62, yU)])
lab(['Neck hole. The', 'black ring covers', 'the dashed circle'], 40, 150, [pp(22, meta['zn'] - math.sqrt(meta['ring_r']**2 - 22**2), yU)])
sx_, sz_ = meta['slot_cut_box'][2], meta['slot_cut_box'][3]
lab(['Cartridge', 'slot'], 668, 70, [pp(-8, sz_, yU)], 'l')
pk = meta['pegs']
for (x, z) in pk: cx_, cy_ = pp(x, z, yL); d.ellipse([cx_ - 8, TOP + cy_ - 8, cx_ + 8, TOP + cy_ + 8], outline=GOLD, width=2)
lab(['Lower layer:', 'hidden. It has', '4 small holes', 'for the pegs'], 40, 318, [(pp(pk[2][0], pk[2][1], yL)[0] - 8, pp(pk[2][0], pk[2][1], yL)[1])])
gx = 716; d.line([gx, TOP + 214, gx, TOP + 344], fill=GOLD, width=3); d.polygon([(gx, TOP + 202), (gx - 9, TOP + 222), (gx + 9, TOP + 222)], fill=GOLD)
d.text((gx - 44, TOP + 352), 'Grain up', font=fs, fill=INK); d.text((gx - 44, TOP + 378), 'the page', font=fs, fill=INK)
d.text((x0 + 4, TOP + PH - 36), 'back', font=fs, fill=DIM); d.text((x0 + 194*sc - 50, TOP + PH - 36), 'front', font=fs, fill=DIM)

# ---- panels 2 and 3: 3D ----
def paste(k, cx, cy, cap):
    ox, oy = cx*CW, TOP + cy*(RH + 36)
    im.paste(Image.open(D + k + '.png').convert('RGB').crop((0, CROP, CW, CROP + RH)), (ox, oy)); d.text((ox + 40, oy + 16), cap, font=fd, fill=GOLD)
    return ox, oy - CROP
ox, oy = paste('exploded', 1, 0, 'How it stacks')
def call(k, key, lines, tx, ty, side='r'):
    x, y = P[k][key]; x += ox; y += oy; tw = max(d.textlength(t, font=fs) for t in lines)
    for j, t in enumerate(lines): d.text((ox + tx, oy + CROP + ty + j*26), t, font=fs, fill=INK)
    sx = ox + tx + tw + 8 if side == 'r' else ox + tx - 8; sy = oy + CROP + ty + 13*len(lines)
    d.line([sx, sy, x, y], fill=GOLD, width=2); d.ellipse([x - 4, y - 4, x + 4, y + 4], outline=GOLD, width=2)
call('exploded', 'up', ['Upper layer'], 610, 150, 'l')
call('exploded', 'low', ['Lower layer'], 630, 270, 'l')
call('exploded', 'peg', ['Peg on the frame'], 40, 420)
ox, oy = paste('built', 0, 1, 'On the frame')
call('built', 'edge', ['Dark laser edge', 'stays'], 40, 78)
call('built', 'reveal', ['Black line', 'under the top'], 590, 420, 'l')
d.rectangle([CW - 3, TOP, CW + 2, TOP + RH], fill=BG); d.rectangle([0, TOP + RH, CW, TOP + RH + 36], fill=BG)

# ---- notes ----
ox, y = CW + 40, TOP + RH + 36 + 10
SECTIONS = [('Cut it', ['pill-top-cut.svg in your basswood, same settings as the slats. One sheet, two pieces.',
                        'Place it so the wood grain runs up the page.']),
            ('Glue it', ['Wood glue, a thin coat. The piece with 4 small holes goes underneath.',
                         'Line up the round hole and the slot with your fingertips. Press flat under books until dry.']),
            ('Fit it', ["Sit it on the frame: the 4 pegs go into the 4 holes.",
                        'Do not glue it to the frame yet. We still need to get inside.'])]
for hd, items in SECTIONS:
    d.text((ox, y), hd, font=fh, fill=GOLD); y += 44
    for txt in items:
        d.ellipse([ox + 4, y + 10, ox + 12, y + 18], fill=GOLD)
        for ln in wrap(txt, fr, CW - 110): d.text((ox + 28, y), ln, font=fr, fill=INK); y += 31
        y += 6
    y += 12
print('notes end y', y, 'of', H)
im.save('/home/claude/robot/fab/pill-top/pill-top-guide.png'); print(im.size)
