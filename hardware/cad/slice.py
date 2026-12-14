"""Pill base: slat TEST SLICE (7 Dec 2026). A 66 mm piece of the pill's front wall at real size, to try in real materials
before the whole shell is designed: do the slats drop in, does wood on black look right, how does light come through.

Wall build-up, outside to inside (R = the wood top's edge):
  slat 8 x 2.54 x 42 basswood, face 1.5 in from R | printed post 6 x 2 behind every slat | open slot behind every gap (light, air, sound)
  black foot rail 5 mm tall, set 1.2 mm behind the slat faces, with a small block in every gap that spaces the slats
  top rail under the wood top; 1.6 mm of it shows above the slats as a shadow line
Prints as drawn, foot rail on the bed, no supports. Build frame: Z up, the wall's outside faces -Y."""
import json, math, numpy as np, manifold3d as m3, trimesh
import hub_stand as hs, hub_v1 as h
M = m3.Manifold; CS = m3.CrossSection
T = h.T                                                   # 2.54, Jason's basswood as measured
S = dict(R=73.0, inset=1.5, slat_w=8.0, gap=3.5, n=6,
         y_feet=3.0, y_ledge=8.0, y_slat_top=50.0, y_top0=51.6, top_t=2*T,
         post_w=6.0, post_t=2.0, rail_in=64.0, rail_set=1.2, nub_w=3.1, nub_h=2.0,
         toprail_in=66.0, fin_in=54.0, fin_t=2.0, cap_in=55.0, puck=(12.0, 3.0))
R_FACE = S['R'] - S['inset']; R_BACK = R_FACE - T; R_MID = (R_FACE + R_BACK)/2              # 71.5, 68.96, 70.23
PITCH = S['slat_w'] + S['gap']; DA = PITCH/R_MID; HALF = S['n']/2*DA                          # 11.5 mm, 9.38 deg, 28.15 deg
SLAT_H = S['y_slat_top'] - S['y_ledge']                                                       # 42.0
ANG = [(i - (S['n'] - 1)/2)*DA for i in range(S['n'])]; GAPS = [(j - S['n']/2)*DA for j in range(S['n'] + 1)]

def sector(r0, r1, a0, a1, y0, y1, seg=96):
    a = np.linspace(a0, a1, seg)
    pts = [(r1*math.sin(t), -r1*math.cos(t)) for t in a] + [(r0*math.sin(t), -r0*math.cos(t)) for t in a[::-1]]
    return M.extrude(CS([pts]), y1 - y0).translate([0, 0, y0])
def block(w, r0, r1, y0, y1, ang):
    """A flat block: w wide across the wall, from radius r0 to r1 at its middle, turned to face outward at angle ang."""
    return M.cube([w, r1 - r0, y1 - y0]).translate([-w/2, -r1, y0]).rotate([0, 0, math.degrees(ang)])

def frame():
    rail = sector(S['rail_in'], R_FACE - S['rail_set'], -HALF, HALF, S['y_feet'], S['y_ledge'])
    top = sector(S['toprail_in'], R_BACK - 0.3, -HALF, HALF, 47.5, S['y_top0'])
    posts = M.compose([block(S['post_w'], R_BACK - S['post_t'], R_BACK, S['y_ledge'] - 0.5, 48.0, a) for a in ANG])
    nubs = M.compose([block(S['nub_w'], S['rail_in'] + 0.3, R_FACE - 0.3, S['y_ledge'] - 0.5, S['y_ledge'] + S['nub_h'], a) for a in GAPS[1:-1]])
    off = S['fin_t']/2 + 0.3                                                                # fins sit 0.3 mm inside the end faces
    fins = M.compose([block(S['fin_t'], S['fin_in'], R_BACK - 0.3, S['y_feet'], S['y_top0'], a).translate(
                      [-s*off*math.cos(a), -s*off*math.sin(a), 0]) for a, s in ((-HALF, -1), (HALF, 1))])
    return (rail + top + posts + nubs + fins).as_original()
def slats(): return [block(S['slat_w'], R_BACK, R_FACE, S['y_ledge'], S['y_slat_top'], a) for a in ANG]
def cap(): return sector(S['cap_in'], S['R'], -HALF, HALF, S['y_top0'], S['y_top0'] + S['top_t'])
def pucks(): return M.compose([M.cylinder(S['puck'][1], S['puck'][0]/2, S['puck'][0]/2, 48).translate([x, -40, S['y_feet']]) for x in (-9, 9)])

def checks():
    F = frame(); sl = slats(); C = cap(); out = {}
    assert F.status() == m3.Error.NoError and F.num_vert() > 0
    assert len(F.decompose()) == 1, 'frame must be one piece'
    out['slat_in_frame_mm3'] = round(max((s ^ F).volume() for s in sl), 4)                  # slats must not cut into the print
    out['cap_in_frame_mm3'] = round((C ^ F).volume(), 4)
    seat = (2*math.pi*R_MID*DA/(2*math.pi)) - S['nub_w']                                     # room between two spacer blocks, at the slat
    out['seat_mm'] = round(seat, 2); out['play_mm'] = round(seat - S['slat_w'], 2)
    out['slot_open_mm'] = round(PITCH*(R_BACK - 1)/R_MID - S['post_w'], 2)                   # clear opening between posts
    b = F.bounding_box(); out['print_mm'] = [round(b[3] - b[0], 1), round(b[4] - b[1], 1), round(b[5] - b[2], 1)]
    out['print_cm3'] = round(F.volume()/1000, 1); out['print_g'] = round(F.volume()/1000*1.24, 1)
    out['chord_mm'] = round(2*S['R']*math.sin(HALF), 1); out['slat'] = [S['slat_w'], SLAT_H]; out['span_deg'] = round(math.degrees(2*HALF), 2)
    out['reveal_mm'] = round(S['y_top0'] - S['y_slat_top'], 2); out['foot_shows_mm'] = S['y_ledge'] - S['y_feet']
    return out

def export(out='/home/claude/robot/fab/pill-slice'):
    import os; os.makedirs(out, exist_ok=True)
    F = (frame() + pucks()).translate([0, 0, -S['y_feet']])                                  # foot rail on the bed
    t = hs.tm(F, world=False)
    t.apply_translation([-t.bounds[0][0], -t.bounds[0][1], 0]); assert t.is_watertight; t.export(f'{out}/pill-slice-print.stl')
    # cut file: 8 slats (6 + 2 spare), 2 cap layers. Red = cut. Slats are drawn standing up: run the wood grain up the page.
    Mg, sp = 4.0, 2.0; n = 8; W_ = max(n*S['slat_w'] + (n - 1)*sp, 2*S['R']*math.sin(HALF)) + 2*Mg
    els = [f'<rect x="{Mg + i*(S["slat_w"] + sp):.3f}" y="{Mg:.3f}" width="{S["slat_w"]}" height="{SLAT_H}"/>' for i in range(n)]
    y_base = Mg + SLAT_H + sp
    # second arc nests under the first: clear its lower corners by sp
    NEST = math.sqrt(S['R']**2 - (S['cap_in']*math.sin(HALF))**2) - S['cap_in']*math.cos(HALF) + sp
    for k in range(2):
        cx, cy = W_/2, y_base + S['R'] + k*NEST                                               # arc centre below the strip
        p = lambda r, a: (cx + r*math.sin(a), cy - r*math.cos(a))
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = p(S['R'], -HALF), p(S['R'], HALF), p(S['cap_in'], HALF), p(S['cap_in'], -HALF)
        els.append(f'<path d="M{x0:.3f},{y0:.3f} A{S["R"]},{S["R"]} 0 0 1 {x1:.3f},{y1:.3f} L{x2:.3f},{y2:.3f} A{S["cap_in"]},{S["cap_in"]} 0 0 0 {x3:.3f},{y3:.3f} Z"/>')
    H_ = y_base + (S['R'] - S['cap_in']*math.cos(HALF)) + NEST + Mg
    open(f'{out}/pill-slice-cut.svg', 'w').write(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W_:.2f}mm" height="{H_:.2f}mm" viewBox="0 0 {W_:.2f} {H_:.2f}">\n'
        f'<!-- Pill base test slice: cut every red line in 2.54 mm basswood. 8 slats {S["slat_w"]:g} x {SLAT_H:g} mm (6 + 2 spare), '
        f'grain running up the slats. 2 arc pieces = the two layers of the wood top (outer radius {S["R"]:g}, inner {S["cap_in"]:g}). -->\n'
        '<g fill="none" stroke="#ff0000" stroke-width="0.1">\n' + '\n'.join(els) + '\n</g>\n</svg>\n')
    P = dict(frame=h.pack(hs.tm(frame(), True)), pucks=h.pack(hs.tm(pucks(), True)),
             cap1=h.pack(hs.tm(sector(S['cap_in'], S['R'], -HALF, HALF, S['y_top0'], S['y_top0'] + T), True)),
             cap2=h.pack(hs.tm(sector(S['cap_in'], S['R'], -HALF, HALF, S['y_top0'] + T, S['y_top0'] + 2*T), True)))
    for i, s in enumerate(slats()): P[f'slat{i}'] = h.pack(hs.tm(s, True))
    json.dump(dict(parts=P, meta=dict(S, half=HALF, da=DA, slat_h=SLAT_H, r_face=R_FACE, r_back=R_BACK, sheet=[round(W_, 1), round(H_, 1)], **checks())),
              open(f'{out}/slice.json', 'w'))
    return round(W_, 1), round(H_, 1), t.bounds.round(1).tolist()

if __name__ == '__main__':
    for k, v in checks().items(): print(k, v)
    print(export())
