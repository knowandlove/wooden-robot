from PIL import Image, ImageDraw, ImageFont
S = 6.0; W, L, R = 40, 65, 5; GAP = 12; M = 14
F = '/usr/share/fonts/opentype/inter/'
fb, fr, ft = (ImageFont.truetype(F + n, s) for n, s in (('Inter-SemiBold.otf', 26), ('Inter-Regular.otf', 22), ('Inter-SemiBold.otf', 30)))
WOOD, EDGE, DARK, INK, SUB, GOLD = (232, 207, 154), (184, 147, 90), (52, 50, 48), (30, 30, 32), (95, 95, 100), (200, 140, 40)
top = 150; w_img = int((2 * M + 5 * W + 4 * GAP) * S); h_img = int(top + L * S + 190)
im = Image.new('RGB', (w_img, h_img), (250, 248, 244)); d = ImageDraw.Draw(im)
d.text((M * S, 30), 'One cartridge, five layers (1 is the top, 5 sits on the slot floor)', font=ft, fill=INK)
d.text((M * S, 78), 'Back end at the top of each piece: it goes into the slot first.', font=fr, fill=SUB)
names = ['1  Top', '2  Middle', '3  Middle', '4  Pocket', '5  Bottom']
for i in range(5):
    x0 = (M + i * (W + GAP)) * S; y0 = top
    X = lambda mm: x0 + mm * S; Y = lambda mm: y0 + mm * S
    d.rounded_rectangle([X(0), Y(0), X(W), Y(L)], int(R * S), fill=WOOD, outline=EDGE, width=3)
    if i in (1, 2, 3):
        for s in (-1, 1):
            cx = W / 2 + s * 11; d.rounded_rectangle([X(cx - 4.05), Y(1.5), X(cx + 4.05), Y(4.6)], 3, fill=DARK)
    if i == 0:
        for k in range(int(3 * S), int((W - 3) * S), 18): d.line([x0 + k, Y(43), x0 + k + 10, Y(43)], fill=(40, 90, 200), width=3)
    if i == 3:
        cx, cz = W / 2, 20.0
        d.ellipse([X(cx - 13), Y(cz - 13), X(cx + 13), Y(cz + 13)], fill=DARK)
        d.ellipse([X(cx - 12.5), Y(cz - 12.5), X(cx + 12.5), Y(cz + 12.5)], fill=(245, 245, 245))
        for rr in (11.0, 10.2, 9.4, 8.6): d.ellipse([X(cx - rr), Y(cz - rr), X(cx + rr), Y(cz + rr)], outline=(170, 170, 175), width=2)
    tw = d.textlength(names[i], font=fb); d.text((x0 + W * S / 2 - tw / 2, Y(L) + 18), names[i], font=fb, fill=INK)
notes = [(0, 'Blue line: where the', 'visible part starts'), (1, 'Magnet slots', 'in 2, 3 and 4'), (3, '26 mm hole: the 25 mm', 'sticker sits in it, on 5'), (4, 'Solid, so the', 'sticker stays hidden')]
for i, a, b in notes:
    x0 = (M + i * (W + GAP)) * S; tw = max(d.textlength(a, font=fr), d.textlength(b, font=fr))
    d.text((x0 + W * S / 2 - d.textlength(a, font=fr) / 2, top + L * S + 62), a, font=fr, fill=SUB)
    d.text((x0 + W * S / 2 - d.textlength(b, font=fr) / 2, top + L * S + 90), b, font=fr, fill=SUB)
d.text((M * S, h_img - 46), "The sticker's centre is 20 mm from the back end, so it sits right over the reader under the slot floor.", font=fr, fill=INK)
im.save('cartridge-nfc-preview.png'); print(im.size)
