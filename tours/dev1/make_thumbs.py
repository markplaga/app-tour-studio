from PIL import Image, ImageDraw, ImageFont
F=lambda w,s: ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{w}.otf', s)
PAPER=(247,244,238); INK=(31,29,26); ACC=(184,69,42); LINE=(217,211,199)
def stage(p, w=700):
    im=Image.open(p).convert('RGB'); h=int(w*im.height/im.width); return im.resize((w,h),Image.LANCZOS)
def card(cv, im, x, y):
    d=ImageDraw.Draw(cv); d.rectangle((x-6,y-6,x+im.width+5,y+im.height+5),fill=LINE); cv.paste(im,(x,y))
# A: MAKE A CARTOON
A=Image.new('RGB',(1280,720),PAPER); d=ImageDraw.Draw(A)
s=stage('/tmp/cat0.png',620); card(A,s,620,190)
d.text((40,110),'MAKE',font=F('Black',160),fill=INK)
d.text((40,270),'A',font=F('Black',160),fill=ACC)
d.text((40,440),'CARTOON',font=F('Black',100),fill=INK)
d.rounded_rectangle((40,610,340,670),radius=30,fill=ACC); d.text((190,640),'FREE TOOL',font=F('ExtraBold',34),fill='white',anchor='mm')
A.save('out/Thumbnail A - Make a Cartoon.png')
# B: FREE ANIMATOR
B=Image.new('RGB',(1280,720),PAPER); d=ImageDraw.Draw(B)
s=stage('/tmp/cat2.png',640); card(B,s,40,330)
d.text((40,30),'FREE',font=F('Black',150),fill=ACC)
d.text((40,175),'ANIMATOR',font=F('Black',130),fill=INK)
d.text((760,420),'Cartoons in',font=F('Bold',44),fill=(107,102,93))
d.text((760,480),'your browser.',font=F('Bold',44),fill=(107,102,93))
d.text((760,560),'Make one today.',font=F('Bold',44),fill=ACC)
B.save('out/Thumbnail B - Free Animator.png')
c=Image.new('RGB',(1280,1450),'black'); c.paste(A,(0,0)); c.paste(B,(0,730)); c.resize((640,725)).save('/tmp/thumbs.png')
