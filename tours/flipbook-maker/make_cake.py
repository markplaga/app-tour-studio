from PIL import Image, ImageDraw
import math
W,H=600,400; S=3  # draw at 3x then downsample for smooth lines
N=48
cand=[225,300,375]
out_at=[8,13,18]      # candle j goes out at this frame (front half: 0-23)
relit_at=[32,36,40]   # trick candles relight (back half: 24-47)
def L(v): return int(v*S)
def flame(d,x,y,s):
    pts=[(x,y-44*s),(x+12*s,y-20*s),(x+10*s,y-6*s),(x,y),(x-10*s,y-6*s),(x-12*s,y-20*s)]
    d.polygon([(L(a),L(b)) for a,b in pts],fill='black')
    inner=[(x,y-24*s),(x+5*s,y-10*s),(x,y-3*s),(x-5*s,y-10*s)]
    d.polygon([(L(a),L(b)) for a,b in inner],fill='white')
def smoke(d,x,y,t):
    for k in range(3):
        tt=t-k*0.15
        if tt<=0 or tt>1: continue
        r=5+14*tt; yy=y-14-80*tt; xx=x+12*math.sin(tt*5+k*2)
        d.ellipse((L(xx-r),L(yy-r),L(xx+r),L(yy+r)),outline='black',width=L(2.5))
def spark(d,x,y,t):
    r=6+16*t
    for a in range(8):
        ang=a*math.pi/4+t
        d.line((L(x+math.cos(ang)*r*0.4),L(y-18+math.sin(ang)*r*0.4),L(x+math.cos(ang)*r),L(y-18+math.sin(ang)*r)),fill='black',width=L(3))
def puff(d,t):
    # breath lines sweeping in from the left
    for k in range(3):
        x0=t; y=95+k*22
        d.line((L(x0-60),L(y),L(x0),L(y)),fill='black',width=L(3))
frames=[]
for i in range(N):
    im=Image.new('L',(W*S,H*S),255); d=ImageDraw.Draw(im)
    d.line((L(40),L(360),L(560),L(360)),fill=0,width=L(6))
    d.rounded_rectangle((L(140),L(255),L(460),L(360)),radius=L(14),outline=0,width=L(7))
    d.rounded_rectangle((L(185),L(185),L(415),L(258)),radius=L(14),outline=0,width=L(7))
    for x in range(150,450,30): d.arc((L(x),L(238),L(x+30),L(278)),0,180,fill=0,width=L(5))
    for x in (210,300,390):
        d.ellipse((L(x-7),L(300),L(x+7),L(314)),fill=0)
    for j,x in enumerate(cand):
        d.rectangle((L(x-9),L(120),L(x+9),L(186)),outline=0,width=L(5))
        for yy in range(128,186,16): d.line((L(x-9),L(yy+8),L(x+9),L(yy)),fill=0,width=L(4))
        lit = i<out_at[j] or i>=relit_at[j]
        if lit:
            flame(d,x,114,1+0.1*math.sin(i*1.9+j*2.1))
        elif i<relit_at[j]-3:
            smoke(d,x,114,(i-out_at[j])/12)
        else:
            spark(d,x,114,(i-(relit_at[j]-3))/3)
    if 4<=i<=19: puff(d,225+(i-8)*15+10)
    frames.append(im.resize((W,H),Image.LANCZOS).convert('RGB'))
q=[f.convert('P',palette=Image.ADAPTIVE,colors=16) for f in frames]
q[0].save('assets/birthday-cake.gif',save_all=True,append_images=q[1:],duration=83,loop=0)
sheet=Image.new('RGB',(W*4,H*2),'white')
for k,i in enumerate([0,10,16,22,26,34,41,47]):
    sheet.paste(frames[i],((k%4)*W,(k//4)*H))
sheet.resize((W*2,H)).save('/tmp/cake_sheet.png')
