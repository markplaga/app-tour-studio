from PIL import Image, ImageDraw, ImageFont
import math
W,H,S=600,400,3
def canvas():
    im=Image.new('L',(W*S,H*S),255); return im, ImageDraw.Draw(im)
def L(v): return int(v*S)
def save(frames,name,dur=90):
    fr=[f.resize((W,H),Image.LANCZOS).convert('P',palette=Image.ADAPTIVE,colors=16) for f in frames]
    fr[0].save(f'assets/{name}.gif',save_all=True,append_images=fr[1:],duration=dur,loop=0)
def font(sz):
    for p in ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf','/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf']:
        try: return ImageFont.truetype(p, L(sz))
        except: pass
    return ImageFont.load_default()
# 1 seed -> flower
fr=[]
for i in range(36):
    im,d=canvas(); t=i/35
    d.line((L(60),L(330),L(540),L(330)),fill=0,width=L(6))
    d.arc((L(270),L(318),L(330),L(342)),180,360,fill=0,width=L(6))  # soil mound
    h=max(0,min(1,(t-0.1)/0.6))*190
    if h>0:
        d.line((L(300),L(325),L(300),L(325-h)),fill=0,width=L(7))
        if h>60:
            lv=min(1,(h-60)/60)
            d.chord((L(300),L(270-0),L(300+50*lv),L(290)),180,360,fill=0)
            d.chord((L(300-50*lv),L(240),L(300),L(262)),180,360,fill=0)
    b=max(0,min(1,(t-0.65)/0.3))
    if b>0:
        cy=325-190
        for k in range(6):
            a=k*math.pi/3; r=34*b
            x=300+math.cos(a)*r; y=cy+math.sin(a)*r
            d.ellipse((L(x-18*b),L(y-18*b),L(x+18*b),L(y+18*b)),outline=0,width=L(6))
        d.ellipse((L(300-14*b),L(cy-14*b),L(300+14*b),L(cy+14*b)),fill=0)
    else:
        d.ellipse((L(292),L(318),L(308),L(330)),fill=0)
    fr.append(im)
save(fr,'seed')
# 2 logo assemble: MW from bars
fr=[]
target=[((170,120),(170,290)),((170,120),(215,200)),((215,200),(260,120)),((260,120),(260,290)),
        ((330,120),(355,290)),((355,290),(385,180)),((385,180),(415,290)),((415,290),(440,120))]
for i in range(30):
    im,d=canvas(); t=min(1,i/22)
    for k,(a,b) in enumerate(target):
        tk=max(0,min(1,t*1.6-k*0.08)); e=1-(1-tk)**3
        ox=(k%2*2-1)*300*(1-e); oy=((k//2)%2*2-1)*200*(1-e); rot=(1-e)*1.5
        cx=(a[0]+b[0])/2; cy=(a[1]+b[1])/2
        def tr(p):
            x,y=p[0]-cx,p[1]-cy
            return (L(cx+ox+x*math.cos(rot)-y*math.sin(rot)), L(cy+oy+x*math.sin(rot)+y*math.cos(rot)))
        d.line((tr(a),tr(b)),fill=0,width=L(16))
    if i>24:
        d.text((L(300),L(340)),"MARK'S WORKSHOP",font=font(26),fill=0,anchor='mm')
    fr.append(im)
save(fr,'logo')
# 3 question card: front asks, back answers (split)
fr=[]
for i in range(32):
    im,d=canvas()
    if i<16:
        q="Guess what's inside?"; dots='.'*(i%4)
        d.text((L(300),L(170)),q,font=font(38),fill=0,anchor='mm')
        d.text((L(300),L(250)),"turn me over"+dots,font=font(24),fill=0,anchor='mm')
    else:
        t=(i-16)/15; s=0.4+0.6*min(1,t*1.5)
        d.rounded_rectangle((L(300-90*s),L(200-60*s),L(300+90*s),L(200+60*s)),radius=L(10),outline=0,width=L(7))
        d.line((L(300),L(200-60*s),L(300),L(200+60*s)),fill=0,width=L(7))
        d.line((L(300-90*s),L(200),L(300+90*s),L(200)),fill=0,width=L(7))
        d.ellipse((L(300-38*s),L(200-60*s-30*s),L(300),L(200-60*s)),outline=0,width=L(7))
        d.ellipse((L(300),L(200-60*s-30*s),L(300+38*s),L(200-60*s)),outline=0,width=L(7))
        d.text((L(300),L(330)),"Concert tickets!",font=font(36),fill=0,anchor='mm')
    fr.append(im)
save(fr,'question-card',dur=110)
# 4 stick figure flipping a tiny flipbook
fr=[]
for i in range(24):
    im,d=canvas()
    d.line((L(60),L(350),L(540),L(350)),fill=0,width=L(5))
    d.ellipse((L(250),L(80),L(310),L(140)),outline=0,width=L(6))           # head
    d.line((L(280),L(140),L(280),L(260)),fill=0,width=L(6))                 # body
    d.line((L(280),L(260),L(245),L(350)),fill=0,width=L(6)); d.line((L(280),L(260),L(315),L(350)),fill=0,width=L(6))
    d.line((L(280),L(175),L(340),L(205)),fill=0,width=L(6))                 # arm to book
    th=-0.6+1.2*((i%6)/5)
    d.line((L(280),L(175),L(330),L(210)),fill=0,width=L(6))
    d.rectangle((L(335),L(195),L(385),L(225)),outline=0,width=L(5))         # tiny book
    px=360+22*math.cos(th); py=195-22*abs(math.sin(th))
    d.line((L(360),L(195),L(px),L(py)),fill=0,width=L(4))                  # flipping page
    # tiny ball bouncing inside the book page
    bx=342+36*((i%12)/11); by=218-14*abs(math.sin(i/11*math.pi*2))
    d.ellipse((L(bx-3),L(by-3),L(bx+3),L(by+3)),fill=0)
    d.arc((L(262),L(100),L(274),L(112)),0,360,fill=0,width=L(3)); d.arc((L(286),L(100),L(298),L(112)),0,360,fill=0,width=L(3))
    d.arc((L(265),L(110),L(295),L(128)),20,160,fill=0,width=L(4))           # smile
    fr.append(im)
save(fr,'flipbook-maker-maker',dur=100)
