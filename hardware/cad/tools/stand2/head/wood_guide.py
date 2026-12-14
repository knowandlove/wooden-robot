import sys; sys.argv = ['x']; sys.path.insert(0, '/home/claude/robot/cad')
import caseb_wood as w
from PIL import Image, ImageDraw, ImageFont
F='/usr/share/fonts/opentype/inter/'; f=lambda n,s: ImageFont.truetype(F+n,s)
GOLD, INK, DIM, BG = (240,196,110),(236,232,224),(160,160,168),(23,24,26)
S=1.55; CW,CHh=330,270; cols=4; W=cols*CW+60; TOP=120
notes={'1 face':'window over the picture','2 glass':'pocket for the glass','3 glass':'same as 2','4 board':'pocket for the board',
       '5 keeper':'tabs, small holes','6 spacer':'big holes','7 spacer':'same as 6','8 back':'big holes, notch, bite'}
steps=['Cut the four sheets (8 pieces) from 2.54 mm basswood. Layer 4 has thin strips: lift it out gently.',
       'FRONT block: glue 1, 2, 3, 4 in that order, edges lined up. Wider border of the face at the bottom. Let it dry.',
       'LID: glue 5, 6, 7, 8 in that order. The chin (bottom middle) and the open side for the plugs must line up. Let it dry.',
       'Lay the front block face down, drop the screen in glass first, plug the cables in.',
       'Put the lid on. Screws go down the big holes in the back and bite into the front block.',
       'Hook the bracket under the chin; its screw goes into the small hole at the bottom middle of the lid.']
H=TOP+2*CHh+60+len(steps)*38+150; im=Image.new('RGB',(W,H),BG); d=ImageDraw.Draw(im)
d.text((40,22),'Screen case B in wood only',font=f('Inter-SemiBold.otf',44),fill=INK)
d.text((40,78),'Eight layers, front to back, seen from the front. Face 178 x 136 mm, back 187 x 145 mm, 20.3 mm thick.',font=f('Inter-Regular.otf',24),fill=DIM)
for i,(n,g) in enumerate(w.PIECES):
    cx=30+(i%cols)*CW+CW/2; cy=TOP+(i//cols)*CHh+118
    for p in (list(g.geoms) if g.geom_type=='MultiPolygon' else [g]):
        d.polygon([(cx+x*S,cy-y*S) for x,y in p.exterior.coords],fill=(222,196,150) if i<4 else (200,172,126))
        for r in p.interiors: d.polygon([(cx+x*S,cy-y*S) for x,y in r.coords],fill=BG)
    d.text((cx-150,cy+118),n,font=f('Inter-SemiBold.otf',24),fill=GOLD); d.text((cx-150+d.textlength(n+'  ',font=f('Inter-SemiBold.otf',24)),cy+121),notes[n],font=f('Inter-Regular.otf',19),fill=DIM)
y=TOP+2*CHh+30; d.text((40,y),'How it goes together',font=f('Inter-SemiBold.otf',30),fill=GOLD); y+=50
for i,s in enumerate(steps): d.text((40,y),str(i+1),font=f('Inter-SemiBold.otf',23),fill=GOLD); d.text((76,y),s,font=f('Inter-Regular.otf',22),fill=INK); y+=38
y+=12
for ln in ['Sheets: 1 = face + glass, 2 = glass + board, 3 = keeper + spacer, 4 = spacer + back.',
           'For the black band of design B: colour the outside edges of layers 2 to 7 black (marker or paint) before gluing.',
           'Screws: the four from the old case. One in the bracket, three in the corners; the fourth corner is a spare.']:
    d.text((40,y),ln,font=f('Inter-Regular.otf',21),fill=DIM); y+=30
im.save(w.OUT+'/case-b-wood-guide.png'); print(im.size)
