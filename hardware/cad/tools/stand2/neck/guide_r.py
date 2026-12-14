from PIL import Image, ImageDraw, ImageFont
F='/usr/share/fonts/opentype/inter/'; f=lambda n,s: ImageFont.truetype(F+n,s)
GOLD, INK, DIM, BG = (240,196,110),(236,232,224),(160,160,168),(23,24,26)
D='/home/claude/robot/stand2/neck/'; CW, CH = 620, 640; TOP = 130
caps = [('1', 'Motor into the lower neck', ['Plug its cable in first; the cable drops', 'down the slot at the back. Shaft at the', 'front, tail in the bump. 2 to 4 pointed', 'screws up from underneath.']),
        ('2', 'Through the wood top', ['Press the cap onto the bump. Push the', 'neck up through the hole from below', '(the rim stays under the wood), then', 'screw the ring down from above.']),
        ('3', 'Turning part on the disc', ['Have Codex move the motor to centre', 'first. Then the turning part, flat face', 'to the front, onto the silver disc.', 'Four bolts from the top.']),
        ('4', 'Magnet, then the head', ['Glue a magnet into the pocket on the', 'front (check it pulls the bracket).', 'Slide the head\'s bracket down the', 'groove until it clicks.'])]
W = 4*CW; H = TOP + CH + 200 + 300
im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
d.text((40, 22), 'Motor neck: how it goes together', font=f('Inter-SemiBold.otf', 46), fill=INK)
d.text((40, 82), 'Cables run outside the neck, so the motor\'s tail sits in a small bump at the back. Pictures are seen from behind (1 to 3) and the front (4).', font=f('Inter-Regular.otf', 24), fill=DIM)
for i, (n, t, ls) in enumerate(caps):
    im.paste(Image.open(D + f'p{i+1}.png').crop((0, 30, 620, 670)), (i*CW, TOP))
    x = i*CW + 30; y = TOP + CH + 14
    d.ellipse([x, y, x + 40, y + 40], fill=GOLD); tw = d.textlength(n, font=f('Inter-SemiBold.otf', 28)); d.text((x + 20 - tw/2, y + 3), n, font=f('Inter-SemiBold.otf', 28), fill=BG)
    d.text((x + 54, y + 4), t, font=f('Inter-SemiBold.otf', 27), fill=GOLD)
    for j, ln in enumerate(ls): d.text((x, y + 56 + j*30), ln, font=f('Inter-Regular.otf', 22), fill=INK)
for i in (1, 2, 3): d.rectangle([i*CW - 2, TOP, i*CW + 1, TOP + CH], fill=BG)
y = TOP + CH + 200
d.text((40, y), 'Print (black, no supports)', font=f('Inter-SemiBold.otf', 30), fill=GOLD)
rows = [('neck-motor-lower-print.stl', 'lower neck, rim down', 'about 115 g'), ('neck-motor-upper-print.stl', 'turning part, as it sits', 'about 35 g'),
        ('neck-motor-cap-print.stl', 'little cap for the bump', 'under 1 g'), ('neck-ring-print.stl', 'the ring (skip if you printed it with the foot test)', 'about 18 g')]
for j, (a, b, c) in enumerate(rows):
    d.text((40, y + 50 + j*34), a, font=f('Inter-SemiBold.otf', 22), fill=INK); d.text((420, y + 50 + j*34), b, font=f('Inter-Regular.otf', 22), fill=INK); d.text((1000, y + 50 + j*34), c, font=f('Inter-Regular.otf', 22), fill=DIM)
x2 = 1340
d.text((x2, y), 'You also need', font=f('Inter-SemiBold.otf', 30), fill=GOLD)
for j, ln in enumerate(['From the motor box: the silver disc, its centre bolt, 4 disc bolts,', '2 to 4 small pointed screws.', 'One 8 x 3 mm magnet. The bracket you already have.', 'Turning stops at 95 degrees each way; the software stops at 90.']):
    d.text((x2, y + 50 + j*34), ln, font=f('Inter-Regular.otf', 22), fill=INK if j < 3 else DIM)
im.save('/home/claude/robot/fab/neck-motor/neck-motor-guide.png'); print(im.size)
