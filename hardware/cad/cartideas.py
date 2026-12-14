"""Cartridge ideas (Jason, 6 Dec 2026, late): where the cartridge goes if the stacked-wood collar goes away.
Review mock-ups only, not print files. Four ideas, all on the real model:
  1  In the base, like now (front loader), with the collar as one black shoulder that matches the neck. Base height unchanged.
  2  In the head, top loader: the cartridge drops into a holster on the back of the screen case and peeks over the top edge.
  3  In the head, side loader: a thin wooden disk slides into a sleeve on the back of the screen case; a tab shows at the side.
  4  A dock beside the robot: cartridges stand in a small rack, the front slot plays.
Ideas 2-4 swap the collar for a slim cap, so everything above the Yoga drops by DROP.
World parts are built Z-up (X = x, Y = -z, Z = height) and converted by hs.tm(man, True); head parts are frame-local (u, v, w)."""
import json, numpy as np, manifold3d as m3
import hub_stand as hs, hub_v1 as h
M = m3.Manifold; CS = m3.CrossSection
hs.setup_back()
T, YH = h.T, h.YOGA['H']
DECK = hs.DECK_TOP                           # 74.0: where the turntable base sits today
CAP_DECK = YH + 2.0                          # slim cap: 2 mm floor under the turntable base
DROP = DECK - CAP_DECK                       # 23.4 mm
CART = h.CART                                # 40 x 65 x 12.7
SEG = 128

def cyl(r0, r1, y0, y1): return M.cylinder(y1 - y0, r0, r1, SEG).translate([0, 0, y0])
def wbox(x0, x1, z0, z1, y0, y1): return M.cube([x1 - x0, z1 - z0, y1 - y0]).translate([x0, -z1, y0])       # world x, z (front +), y
def rbox(u0, u1, v0, v1, w0, w1, r): return M.extrude(hs.rrect(u1 - u0, v1 - v0, r), w1 - w0).translate([(u0 + u1)/2, (v0 + v1)/2, w0])
lbox = hs.lbox

def shoulder():                              # idea 1: same height as the collar, one black piece, stepped in and tapered
    body = cyl(63.0, 54.5, YH, YH + 11*T)
    seat = cyl(44.2, 44.2, DECK, YH + 11*T + 1)
    slot = wbox(-h.SLOT_W/2, h.SLOT_W/2, h.ZB, 90.0, YH + 3*T, YH + 9*T)
    return body - seat - slot

def cap():                                   # ideas 2-4: a slim black cap that only carries the turntable
    return cyl(63.0, 57.0, YH, CAP_DECK + T) - cyl(44.2, 44.2, CAP_DECK, CAP_DECK + T + 1)

def snes(uc=62.0, proud=22.0):               # idea 2, frame-local. The cartridge's wide face (with its sticker) faces the reader.
    v0 = hs.FH + proud - CART[1]             # cartridge's lower end
    wf = -hs.FT - 0.6                        # cartridge front face, just behind the case back
    hol = rbox(uc - 24.5, uc + 24.5, v0 - 5.0, hs.FH, wf - CART[2] - 0.6 - 7.0, -hs.FT, 4.0) \
        - lbox(uc - CART[0]/2 - 0.4, uc + CART[0]/2 + 0.4, v0 - 0.3, hs.FH + 1, wf - CART[2] - 0.4, wf + 0.2)
    cart = lbox(uc - CART[0]/2, uc + CART[0]/2, v0, v0 + CART[1], wf - CART[2], wf)
    label = lbox(uc - 16, uc + 16, hs.FH + 3.0, hs.FH + proud - 3.0, wf, wf + 0.3)
    return hol, cart, label

def floppy(tab=13.0):                        # idea 3, frame-local. Disk 60 x 50 x 5.08 (two sheets with the sticker between them)
    FW2 = hs.FW/2; D = (60.0, 50.0, 2*T); vc = hs.FH/2
    u1 = FW2 + tab; u0 = u1 - D[0]; wf = -hs.FT - 0.5
    sl = rbox(u0 - 7.0, FW2, vc - D[1]/2 - 4.5, vc + D[1]/2 + 4.5, wf - D[2] - 0.6 - 7.0, -hs.FT, 4.0) \
       - lbox(u0 - 0.5, FW2 + 1, vc - D[1]/2 - 0.5, vc + D[1]/2 + 0.5, wf - D[2] - 0.4, wf + 0.2)
    c = 7.0                                  # one cut corner, like a floppy
    pts = [(u0, vc - D[1]/2), (u1, vc - D[1]/2), (u1, vc + D[1]/2 - c), (u1 - c, vc + D[1]/2), (u0, vc + D[1]/2)]
    disk = M.extrude(CS([pts]), D[2]).translate([0, 0, wf - D[2]])
    label = lbox(FW2 + 2.0, u1 - 2.0, vc - D[1]/2 + 5.0, vc + D[1]/2 - 9.0, wf, wf + 0.3)
    return sl, disk, label

def dock(xc=126.0):                          # idea 4, world. Cartridges stand up, labels to the front; the front slot plays.
    zs = [38.0, 14.0, -6.0, -26.0]           # slot centres, front to back
    body = wbox(xc - 26, xc + 26, -40.0, 50.0, 0.0, 18.0)
    for z in zs: body -= wbox(xc - CART[0]/2 - 0.4, xc + CART[0]/2 + 0.4, z - CART[2]/2 - 0.3, z + CART[2]/2 + 0.3, 4.0, 19.0)
    fin = wbox(xc - 23, xc + 23, zs[0] - CART[2]/2 - 8.0, zs[0] - CART[2]/2 - 1.2, 17.9, 60.0)     # reader stands behind the play slot
    carts, labels = [], []
    for z in (zs[0], zs[1], zs[3]):
        carts.append(wbox(xc - CART[0]/2, xc + CART[0]/2, z - CART[2]/2, z + CART[2]/2, 4.2, 4.2 + CART[1]))
        labels.append(wbox(xc - 16, xc + 16, z + CART[2]/2, z + CART[2]/2 + 0.3, 4.2 + CART[1] - 19.0, 4.2 + CART[1] - 3.0))
    return body, fin, carts, labels

def payload():
    W = lambda man: h.pack(hs.tm(man, True)); L = lambda man: h.pack(hs.tm(man, False))
    P = {}
    sh = shoulder(); P['i1_shoulder'] = W(sh)
    P['i1_label'] = W(wbox(-16, 16, 66.5, 85.5, YH + 3*T + CART[2], YH + 3*T + CART[2] + 0.3))       # on the part of the cartridge that shows
    P['cap'] = W(cap())
    hol, cart, lab = snes(); P['i2_holster'], P['i2_cart'], P['i2_label'] = L(hol), L(cart), L(lab)
    sl, disk, lab3 = floppy(); P['i3_sleeve'], P['i3_disk'], P['i3_label'] = L(sl), L(disk), L(lab3)
    body, fin, carts, labels = dock()
    P['i4_dock'], P['i4_fin'] = W(body), W(fin)
    for i, (c, l) in enumerate(zip(carts, labels)): P[f'i4_cart{i}'], P[f'i4_label{i}'] = W(c), W(l)
    for n, man in (('shoulder', sh), ('cap', cap()), ('holster', hol), ('sleeve', sl), ('dock', body)):
        assert man.status() == m3.Error.NoError and man.volume() > 0, n
    meta = dict(drop=round(DROP, 2), base_now=round(YH + 11*T, 2), base_slim=round(CAP_DECK + T, 2),
                holster_depth=round(hs.FT + 0.6 + CART[2] + 0.6 + 7.0 - hs.FT, 1), sleeve_depth=round(0.5 + 2*T + 0.6 + 7.0, 1),
                disk=[60.0, 50.0, round(2*T, 2)], dock=[52.0, 90.0, 18.0])
    return dict(parts=P, meta=meta)

if __name__ == '__main__':
    d = payload(); json.dump(d, open('/home/claude/robot/stand2/cartideas/ideas.json', 'w'))
    print(d['meta'], {k: len(v)//1024 for k, v in d['parts'].items()})
