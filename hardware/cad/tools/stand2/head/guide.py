from PIL import Image, ImageDraw, ImageFont
F='/usr/share/fonts/opentype/inter/'; f=lambda n,s: ImageFont.truetype(F+n,s)
GOLD, INK, DIM, BG, LINE = (240,196,110),(236,232,224),(160,160,168),(23,24,26),(52,53,58)
D='/home/claude/robot/stand2/head/'; W=1280; TOP=120; R1=560; R2=600
steps=['Print the front (face down, no supports, about 68 g) and the gap ring (flat, about 42 g). Black.',
       'Cut the back from one sheet of basswood.',
       'Take the screen out of the old case. Lay the front face down and drop the screen in, glass first.',
       'Drop the gap ring over the five posts. Its three tabs hold the circuit board down.',
       'Lay the wood on, with its bite toward the plugs. Screws go through the wood into the corner posts.',
       'Hook the bracket you already have under the chin. Its screw goes into the middle post.']
H=TOP+R1+R2+70+len(steps)*40+110
im=Image.new('RGB',(W,H),BG); d=ImageDraw.Draw(im)
d.text((40,22),'Screen case B, version 1',font=f('Inter-SemiBold.otf',44),fill=INK)
d.text((40,78),'Front 178 x 132 mm, wood 187 x 141 mm, 19.7 mm thick. Cables stay exposed on the right.',font=f('Inter-Regular.otf',25),fill=DIM)
im.paste(Image.open(D+'front_real.png'),(0,TOP)); im.paste(Image.open(D+'rear_real.png'),(640,TOP))
d.rectangle([638,TOP,641,TOP+R1],fill=BG)
ex=Image.open(D+'side_explode.png'); im.paste(ex,(0,TOP+R1)); oy=TOP+R1
fl=f('Inter-SemiBold.otf',24); fs=f('Inter-Regular.otf',22)
labs=[('1','Front','printed',(150,140),(445,215)),('2','Your screen','',(120,440),(505,395)),('3','Gap ring','printed',(700,70),(735,212)),
      ('4','Wood back','laser cut',(940,220),(835,275)),('5','Bracket','you already have it',(900,500),(800,515))]
for n,a,b,(lx,ly),(px,py) in labs:
    tw=d.textlength(n+'  '+a,font=fl); ax = lx+tw+8 if px>lx else lx-8
    d.line([ax,oy+ly+14,px,oy+py],fill=GOLD,width=2); d.ellipse([px-4,oy+py-4,px+4,oy+py+4],outline=GOLD,width=2)
    d.text((lx,oy+ly),n+'  '+a,font=fl,fill=GOLD)
    if b: d.text((lx,oy+ly+30),b,font=fs,fill=DIM)
y=TOP+R1+R2+20; d.text((40,y),'How it goes together',font=f('Inter-SemiBold.otf',30),fill=GOLD); y+=52
for i,s in enumerate(steps):
    d.text((40,y),str(i+1),font=fl,fill=GOLD); d.text((76,y),s,font=f('Inter-Regular.otf',23),fill=INK); y+=40
y+=14
d.text((40,y),'Screws: it uses the four from the old case (one in the bracket, three in the wood). The fifth post is a spare.',font=fs,fill=DIM)
d.text((40,y+30),'If a screw is hard to drive into a post, stop and tell me. I had to guess the screw size from a photo.',font=fs,fill=DIM)
im.save('/home/claude/robot/fab/case-b/case-b-guide.png'); print(im.size)
