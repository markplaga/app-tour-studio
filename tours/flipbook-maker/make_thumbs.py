from PIL import Image, ImageDraw, ImageFont, ImageFilter
P1=Image.open('/tmp/pg-1.png').convert('RGB'); P5=Image.open('/tmp/pg-5.png').convert('RGB')
def slip(page,r,c): x0=152+700*c; y0=100+400*r; return page.crop((x0,y0,x0+700,y0+400))
F=lambda w,s: ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{w}.otf', s)
PAPER=(247,244,238); INK=(31,29,26); ACC=(184,69,42); LINE=(217,211,199)
def stack(cv, slips, x, y, angles, offs, scale=0.78):
    for s,a,(dx,dy) in zip(slips, angles, offs):
        s=s.resize((int(700*scale),int(400*scale)), Image.LANCZOS)
        b=Image.new('RGBA',(s.width+8,s.height+8),(0,0,0,0)); d=ImageDraw.Draw(b)
        d.rectangle((0,0,b.width-1,b.height-1),fill=LINE); b.paste(s,(4,4))
        r=b.rotate(a,expand=True,resample=Image.BICUBIC)
        cv.paste(r,(x+dx,y+dy),r)
# A: GIF -> PAPER
A=Image.new('RGB',(1280,720),PAPER)
sl=[slip(P1,0,0),slip(P1,4,0),slip(P1,4,1),slip(P1,0,1)]
stack(A, sl, 40, 170, [-14,-9,-4,2], [(0,40),(10,20),(20,5),(30,0)])
d=ImageDraw.Draw(A)
d.text((760,170),'GIF',font=F('Black',150),fill=INK)
d.text((760,330),'→',font=F('Black',120),fill=ACC)
d.text((760,440),'PAPER',font=F('Black',150),fill=INK)
d.rounded_rectangle((760,630,1060,690),radius=30,fill=ACC); d.text((910,660),'FREE TOOL',font=F('ExtraBold',34),fill='white',anchor='mm')
A.save('out/Thumbnail A - GIF to Paper.png')
# B: three frames + PAPER MOVIE
B=Image.new('RGB',(1280,720),PAPER); d=ImageDraw.Draw(B)
picks=[slip(P1,0,1), slip(P1,4,1), slip(P5,1,1)]
for i,s in enumerate(picks):
    s=s.resize((392,224),Image.LANCZOS); x=40+412*i
    d.rectangle((x-4,96,x+396,324),fill=LINE); B.paste(s,(x,100))
for i in range(2):
    d.text((40+412*i+404,212),'›',font=F('Black',90),fill=ACC,anchor='mm')
d.text((640,470),'PAPER MOVIE',font=F('Black',150),fill=INK,anchor='mm')
d.text((640,610),'Make one from any GIF. Free.',font=F('Bold',44),fill=(107,102,93),anchor='mm')
B.save('out/Thumbnail B - Paper Movie.png')
c=Image.new('RGB',(1280,1450),'black'); c.paste(A,(0,0)); c.paste(B,(0,730)); c.resize((640,725)).save('/tmp/thumbs.png')
