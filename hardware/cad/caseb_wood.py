"""Screen case B in wood only (Jason, 9 Dec 2026: the printer is down). Eight layers of 2.54 basswood, front to back:
  1 face      178 x 132, window 147 x 81.5 (2.25 up): fab/case-b/case-b-face-cut.svg, already sent
  2,3 glass   pocket 167 x 110 for the glass and panel
  4 board     ear bay for the circuit board
  5 keeper    holds the board in (three tongues), small screw holes: the screw heads sit on this layer
  6,7 spacer  same shape, big holes so the screw heads pass
  8 back      187 x 141, big holes, notch for the bracket, bite for the plugs
1 to 4 glue into the FRONT block; 5 to 8 glue into the LID. Four short screws join lid to front; the bracket's own screw
bites into layers 5 to 7. Layers 5 to 7 carry a chin so the existing bracket can hook under it."""
import json, os
from shapely.geometry import box as sbox, Point
from shapely.ops import unary_union
from shapely import affinity
import caseb as c, frame as f, swivel as sw
B = c.B; OUT = '/home/claude/robot/fab/case-b-wood'; T = 2.54
CORN = B['posts']; BR = B['bpost']
def holes(pts, d): return unary_union([Point(p).buffer(d/2, resolution=24) for p in pts])
OUTL = c.OUTL
glass = OUTL - f.pocket - holes(CORN, 2.0)
board = OUTL - f.earbay - holes(CORN, 2.0)
chin = sbox(-B['chin_u'], -c.CY, B['chin_u'], -B['h']/2 + 1)
ring = unary_union([OUTL, chin]) - f.keep_open - sbox(80.0, B['plug'][0], 120.0, B['plug'][1]) - holes([BR], 2.0)
keeper = ring - holes(CORN, 3.4)
spacer = ring - holes(CORN, 7.6)
back = c.back_shape().union(holes(CORN, 3.4)) - holes(CORN, 7.6)          # the printed version's back with the holes opened up
ov = f.F['overlay']; face = OUTL - f.rr(ov['win'][0], ov['win'][1], ov['win'][2], 0, ov['win_cy'])
PIECES = [('1 face', face), ('2 glass', glass), ('3 glass', glass), ('4 board', board), ('5 keeper', keeper), ('6 spacer', spacer), ('7 spacer', spacer), ('8 back', back)]
def checks():
    out = {}
    for n, g in PIECES: out[n] = dict(pieces=1 if g.geom_type == 'Polygon' else len(g.geoms), size=[round(g.bounds[2] - g.bounds[0], 1), round(g.bounds[3] - g.bounds[1], 1)])
    out['thick_mm'] = round(8*T, 2)
    out['screw_in_front_block_mm'] = round(10.0 - T, 2); out['front_block_depth_behind_face_mm'] = round(3*T, 2)     # 7.46 into 7.62: stops short of the face
    out['bracket_screw_in_lid_mm'] = round(min(10.0 - sw.S_['under_head'], 3*T), 2)
    out['narrowest_keeper_strip_mm'] = round(B['w']/2 - 167.0/2, 2)
    wall = min(Point(p).buffer(3.8).exterior.distance(spacer.exterior) for p in CORN); out['big_hole_to_edge_mm'] = round(wall, 2)
    out['tongue_area_mm2'] = round(keeper.intersection(f.pocket).area, 0)
    return out
def sheet(name, items, W_=200, H_=300):
    cut = []; y = 5.0
    for n, g in items:
        b = g.bounds; dx = W_/2 - (b[0] + b[2])/2; dy = y + b[3]
        assert b[2] - b[0] <= W_ - 6 and dy - b[1] <= H_ - 3, (name, n)
        for p in (list(g.geoms) if g.geom_type == 'MultiPolygon' else [g]):
            for r_ in list(p.interiors) + [p.exterior]:
                pts = list(r_.coords); cut.append('<path d="M' + ' L'.join(f'{x + dx:.3f},{dy - yy:.3f}' for x, yy in pts[:-1]) + ' Z"/>')
        y += (b[3] - b[1]) + 4.0
    lab = ', '.join(n for n, _ in items)
    open(f'{OUT}/{name}', 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W_}mm" height="{H_}mm" viewBox="0 0 {W_} {H_}">\n<!-- Case B in wood. Top to bottom on this sheet: {lab}. 2.54 mm basswood. -->\n<g fill="none" stroke="#ff0000" stroke-width="0.1">\n' + '\n'.join(cut) + '\n</g>\n</svg>\n')
    return lab
if __name__ == '__main__':
    print(json.dumps(checks()))
    for i in range(4): print(i + 1, sheet(f'case-b-wood-sheet-{i + 1}.svg', PIECES[2*i:2*i + 2]))
    e = f.earbay; out = {}
    for n, g in PIECES[1:4]: out[n + ' least wall'] = round(g.exterior.distance(g.interiors[0]) if g.geom_type == 'Polygon' and len(g.interiors) else -1, 2)
    print(out)
