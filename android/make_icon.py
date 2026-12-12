# The app icon: a compass rose inside a Greek key border. Writes icon-1024.png, icon-512.png and fg-1024.png (transparent).
import math
from PIL import Image, ImageDraw, ImageFilter
S=4096; C=S/2
PARCH=(239,226,196); INK=(74,46,24); TERRA=(168,66,26); TERRA_D=(118,40,14); GOLD=(196,150,70); SEA=(150,178,184)
def make(full_bg=True):
    im=Image.new("RGBA",(S,S),PARCH+(255,) if full_bg else (0,0,0,0)); d=ImageDraw.Draw(im)
    R=1500
    # disc: sea-tinted parchment with a few coast hints
    d.ellipse([C-R,C-R,C+R,C+R],fill=(228,214,180))
    # meander band
    r1,r2=R-40,R-300
    d.ellipse([C-r1,C-r1,C+r1,C+r1],fill=INK)
    d.ellipse([C-r2,C-r2,C+r2,C+r2],fill=(228,214,180))
    # Greek key around the band
    n=24; w=(r1-r2)
    for k in range(n):
        a0=2*math.pi*k/n; a1=2*math.pi*(k+1)/n
        def P(a,r): return (C+r*math.sin(a), C-r*math.cos(a))
        rr=[r2+w*.18, r2+w*.82]; mid=(rr[0]+rr[1])/2
        lw=int(w*.11)
        am=a0+(a1-a0)*.75; aq=a0+(a1-a0)*.45; ap=a0+(a1-a0)*.2
        pts=[P(a0,rr[0]),P(am,rr[0]),P(am,rr[1]),P(ap,rr[1]),P(ap,mid),P(aq,mid)]
        d.line(pts,fill=PARCH,width=lw,joint="curve")
    # compass rose: 8 points, each split light/dark
    def star(rl,rs,n,c1,c2,rot=0):
        for k in range(n):
            a=rot+2*math.pi*k/n; b=a+math.pi/n; b2=a-math.pi/n
            tip=(C+rl*math.sin(a),C-rl*math.cos(a))
            s1=(C+rs*math.sin(b),C-rs*math.cos(b)); s2=(C+rs*math.sin(b2),C-rs*math.cos(b2))
            d.polygon([tip,s1,(C,C)],fill=c1); d.polygon([tip,s2,(C,C)],fill=c2)
    star(1000,190,4,GOLD,(150,108,40),math.pi/4)
    star(1150,230,4,TERRA,TERRA_D)
    # thin inner ring
    ri=620; d.ellipse([C-ri,C-ri,C+ri,C+ri],outline=INK,width=26)
    d.ellipse([C-120,C-120,C+120,C+120],fill=INK); d.ellipse([C-55,C-55,C+55,C+55],fill=GOLD)
    return im
for name,bg,size in [("icon-1024.png",True,1024),("icon-512.png",True,512),("fg-1024.png",False,1024)]:
    make(bg).resize((size,size),Image.LANCZOS).save(name)
