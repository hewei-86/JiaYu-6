"""Deterministic relief artwork. Run this module to export the uni-app assets."""
from math import cos, sin, pi, hypot
from pathlib import Path
from functools import lru_cache
from random import Random
from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageChops

from .design_catalog import GROUPS, CHARMS
GOLD, WHITE, PINK, BLUE, SILVER = '#eeb966','#fff3df','#ff9ab8','#92d1ee','#d0d9ed'


def radial(n, x, y, rx, ry, start=-pi/2):
    return [(x+rx*cos(start+i*2*pi/n), y+ry*sin(start+i*2*pi/n)) for i in range(n)]


def star(n, x=100, y=100, r=80, inner=.4):
    return [(x+a*cos(i*pi/n-pi/2), y+a*sin(i*pi/n-pi/2))
            for i in range(n*2) for a in [r if i%2==0 else r*inner]]


@lru_cache(maxsize=100)
def jewel(kind):
    rng = Random(kind)
    canvas = Image.new('RGBA', (200,200))
    def relief(points, color=GOLD, line=0, pearl=False):
        mask = Image.new('L', canvas.size)
        pen = ImageDraw.Draw(mask)
        if line:
            pen.line(points,255,line,joint='curve')
        else:
            pen.polygon(points,255)
        soft = mask.filter(ImageFilter.GaussianBlur(3))
        light = ImageChops.subtract(ImageChops.offset(soft,3,4), ImageChops.offset(soft,-3,-4),1,128)
        tile = ImageOps.colorize(light, '#402321', '#fffffa',color)
        if pearl:
            a,b,c,d = mask.getbbox()
            pix = tile.load()
            for y in range(b,d):
                for x in range(a,c):
                    if not mask.getpixel((x,y)): continue
                    u,v=(x-a)/(c-a)-.5,(y-b)/(d-b)-.5
                    dist = hypot(u+.16,v+.2)
                    bright = 1.1-.52*dist+.21*max(0,(hypot(u,v)-.39)*10)
                    pix[x,y] = tuple(min(255,int(t*bright+135*max(0,1-dist*12))) for t in pix[x,y])
        shadow = ImageChops.offset(soft,2,4).point(lambda a:a*.45)
        canvas.paste((44,20,24,170),(0,0,200,200),shadow)
        canvas.paste(tile,(0,0),mask)
    def ball(x,y,r,color=WHITE,ry=None):
        relief(radial(48,x,y,r,ry or r),color,pearl=True)
    def wire(p,w=7,c=GOLD):
        relief(p,c,w)
    def ring(x,y,r,w=7,c=GOLD):
        p=radial(48,x,y,r,r)
        wire(p+p[:1],w,c)
    def facet(p,c):
        relief(p,c)
        x,y=map(lambda a:sum(a)/len(a),zip(*p))
        middle=[(x+.48*(a-x),y+.48*(b-y)) for a,b in p]
        draw=ImageDraw.Draw(canvas)
        for i,a in enumerate(p):
            for triangle in [[p[i-1],a,middle[i]],[middle[i-1],middle[i],p[i-1]]]:
                shade=rng.choice(['#362739','#ffffff',c,c,'#fffbee'])
                draw.polygon(triangle,Image.blend(Image.new('RGB',(1,1),c),Image.new('RGB',(1,1),shade),rng.uniform(.35,.96)).getpixel((0,0)))
        draw.polygon(middle,c,'white',2)
        wire(p+p[:1],5,SILVER)
        draw.polygon(star(4,*middle[0],15,.15),'white')
    def heart():
        return [(100+5*16*sin(t)**3,94-5*(13*cos(t)-5*cos(2*t)-2*cos(3*t)-cos(4*t))) for t in [i*pi/60 for i in range(120)]]
    k=kind
    if k=='scales':
        for y in (65,100,135):
            for x in (56,100,144):
                ball(x,y,26,BLUE if y!=100 else '#cebbfb')
    elif k=='orbit':
        ball(100,100,52,'#ad98ea')
        p=radial(64,100,100,86,23)
        wire([(x,y-(x-100)*.42) for x,y in p+p[:1]],10)
    elif k=='rose':
        for i in range(14):
            t=i*2.4
            r=64-i*4
            p=[(100+r*cos(t+a),100+r*sin(t+a)) for a in [j/12 for j in range(25)]]
            wire(p,24,'#fff2e8' if i%2 else '#e4c6ba')
        ball(100,100,12,PINK)
    elif k=='coral':
        for x,y in [(32,74),(75,31),(120,60),(161,49)]:
            wire([(100,177),(x,104),(x,y)],15,'#f27466')
            wire([(x,103),(x+21,y+6)],10,'#ff978d')
    elif k=='comet':
        for i in range(3): wire([(27,160-i*15),(139,66)],6,SILVER)
        relief(star(5,136,62,50))
    elif k=='snow':
        for x,y in radial(6,100,100,76,76):
            wire([(100,100),(x,y)],9,SILVER)
            for s in [-1,1]:
                wire([((100+x)*.5,(100+y)*.5),(100+.7*(x-100)+s*.2*(y-100),100+.7*(y-100)-s*.2*(x-100))],6,WHITE)
        ball(100,100,20,BLUE)
    elif k=='gel':
        wire([(25,150),(45,90),(87,64),(140,87),(128,140),(82,136),(80,104),(175,32)],18,'#ccedf8')
    elif k=='prism':
        for x,y,c in [(60,105,BLUE),(138,84,PINK),(124,133,'#af96fc')]:
            facet(radial(5,x,y,33,46),c)
    elif k in ('silver','gold-foil','copper','chips','nacre','prism'):
        for i in range(11):
            x,y=rng.randint(40,160),rng.randint(42,155)
            c={'silver':SILVER,'copper':'#eb9182','gold-foil':GOLD}.get(k,rng.choice([WHITE,PINK,BLUE]))
            p=radial(5,x,y,rng.randint(10,26),rng.randint(12,28),rng.random()*3)
            if k=='chips': facet(p,c)
            else:
                relief(p,c)
                ImageDraw.Draw(canvas).polygon(p[:3],'#fff4e4')
    elif k in GROUPS[0][1].split():
        p=radial(12,100,100,79,79)
        if k=='drop': p=[(100,12),(145,78),(158,115),(148,151),(123,177),(77,177),(52,151),(42,115),(55,78)]
        if k=='marquise': p=[(100,12),(140,65),(148,100),(140,135),(100,188),(60,135),(52,100),(60,65)]
        if k in ('gem','emerald'): p=radial(8,100,100,80,88,pi/8) if k=='emerald' else [(28,28),(100,28),(172,28),(172,100),(172,172),(100,172),(28,172),(28,100)]
        if k=='heart': p=heart()[::6]
        facet(p,dict(heart=PINK,sapphire='#4570cc',champagne=GOLD,aurora='#aca4f9',emerald='#66d4af').get(k,SILVER))
    elif k in ('cluster','twin','necklace'):
        for x,y,r in ([(24+i*25,85+30*sin(i*pi/6),13) for i in range(7)] if k=='necklace' else [(60,80,42),(128,122,51)]+([(128,48,25)] if k=='cluster' else [])): ball(x,y,r)
    elif k in ('pearl-drop','dew','baroque'):
        relief([(100,12),(145,81),(158,128),(140,168),(88,180),(46,147),(48,95)] if k!='baroque' else [(35,72),(70,32),(110,45),(158,39),(174,115),(133,166),(61,170),(25,128)],BLUE if k=='dew' else WHITE,pearl=True)
    elif k in ('bead','black','pink','framed','mother','stud','bubble','ice'):
        ball(100,100,76,dict(black='#545062',pink=PINK,mother='#dfcce6',stud=GOLD,bubble=BLUE,ice='#d9faff').get(k,WHITE))
        if k in ('framed','bubble'): ring(100,100,78,12,GOLD if k=='framed' else SILVER)
        if k=='ice': facet(radial(6,100,100,71,74),BLUE)
    elif k in ('chain','links','orbit'):
        for i in range(5):
            p=radial(40,32+i*34,83+28*sin(i*.78),24,9 if i%2 else 19)
            wire(p+p[:1],7 if k=='chain' else 11,GOLD if k=='chain' else SILVER)
        if k=='orbit': ball(100,111,26)
    elif k in ('moon','crescent'):
        arc = [i*pi/64 for i in range(65)]
        outer = [(111-80*sin(t),100-81*cos(t)) for t in arc]
        inner = [(111-41*sin(t),100-81*cos(t)) for t in reversed(arc)]
        relief(outer+inner,GOLD if k=='moon' else SILVER)
        if k=='crescent': relief(star(4,129,73,34))
    elif k in ('brass-heart','candy-heart','glass-heart'):
        relief(heart(),GOLD if k=='brass-heart' else PINK if k=='candy-heart' else BLUE,pearl=True)
    elif k in ('bow','brass-bow','ice-bow','wing','butterfly','moth','candy'):
        c=GOLD if k in ('wing','brass-bow') else BLUE if k in ('ice-bow','moth') else PINK
        for s in [-1,1]:
            def side(p): return [(100+s*x,y) for x,y in p]
            if 'bow' in k: relief(side([(0,94),(58,153),(32,149),(27,177)]),c)
            if k in ('wing','butterfly','moth'): relief(side([(0,96),(63,110),(65,141),(36,164),(14,148)]),c,pearl=True)
            relief(side([(0,95),(51,41),(82,34),(78,88),(58,113),(4,108)]),c,pearl=True)
            wire(side([(6,98),(49,78)]),5,WHITE)
        ball(100,98,39 if k=='candy' else 17,WHITE)
    elif k in ('flower','rose','sakura','frost','daisy','orchid','lace'):
        n=dict(daisy=12,sakura=5,orchid=4,frost=7).get(k,8)
        for layer in range(2 if k in ('flower','rose') else 1):
            for x,y in radial(n,100,100,51-26*layer,51-26*layer,layer*.4):
                r=32-10*layer if n<9 else 20
                if k=='lace': ring(x,y,r,6,WHITE)
                else: ball(x,y,r,PINK if k in ('sakura','orchid') else BLUE if k=='frost' else WHITE)
        ball(100,100,20,GOLD)
    elif k in ('bear','bunny','paw'):
        if k=='paw':
            for x,y in [(37,90),(75,50),(125,50),(163,90)]: ball(x,y,18,PINK)
            ball(100,130,44,PINK)
        else:
            for x in [60,140]: ball(x,64,21 if k=='bunny' else 32,PINK,53 if k=='bunny' else 32)
            ball(100,119,64,WHITE if k=='bunny' else GOLD)
            for x in [77,123]: ball(x,110,7,'#46292a')
            ball(100,132,9,PINK)
    elif k in ('cherry','berry','lily','coral'):
        for x in ([100] if k=='berry' else [54,142]):
            wire([(100,28),(x,124)],10,'#73a870')
            ball(x,125,53 if k=='berry' else 38,WHITE if k=='lily' else '#f24b65')
        if k=='berry':
            for x,y in radial(8,100,125,30,34): ball(x,y,4,WHITE)
        if k=='coral': wire([(25,58),(100,151),(166,53)],15,'#ff987a')
    elif k in ('shell','scales','conch'):
        for x,y in radial(22,100,110,80,77,pi)[0:12]:
            wire([(100,163),(x,y)],19,WHITE if k=='shell' else BLUE)
        if k=='conch': ball(100,120,42,PINK)
        if k=='scales': ring(100,100,53,8)
    elif k in ('wave','silver-ribbon','liquid','gel','melt'):
        for i in range(3 if k in ('liquid','melt') else 1):
            wire([(x,100+23*sin(x/25+i)-29*i) for x in range(18,183)],dict(gel=24,melt=15,liquid=10).get(k,7),SILVER if k in ('gel','silver-ribbon') else GOLD)
    elif k in ('ring','cameo','frame','outline'):
        p=star(5) if k=='outline' else radial(4,100,100,95,100,pi/4) if k=='frame' else radial(60,100,100,73,78)
        wire(p+p[:1],12)
        if k=='cameo': ball(100,100,55,PINK,68)
    elif k=='cross':
        wire([(100,17),(100,183)],26,SILVER)
        wire([(33,77),(167,77)],26,SILVER)
        ball(100,77,21)
    elif k in ('comet','zodiac'):
        p=[(24,148),(69,78),(105,120),(151,52)]
        wire(p,6)
        for x,y in p: relief(star(4,x,y,34 if x==151 else 15))
    else:
        n=dict(star=4,six=6,rays=8,sun=12,snow=6,nova=8,starfish=5)[k]
        p=star(n,inner=.47 if k=='starfish' else .18)
        relief(p,PINK if k=='starfish' else SILVER if k in ('snow','nova') else GOLD)
        for x,y in p[::2]: wire([(100,100),(x,y)],3,WHITE)
        ball(100,100,27 if k=='sun' else 16)
    if k=='nova':
        facet(radial(8,100,100,39,39),BLUE)
    if k=='wing':
        for x in [53,147]: ring(x,72,16,6)
    if k=='lily':
        for x in [54,142]: ball(x,162,10,GOLD)
    return canvas.resize((144,144),Image.Resampling.LANCZOS)


def tint_jewel(icon, tone):
    if tone not in ('gold','silver','rose'):
        return icon
    tint = {'gold':'#e7b149','rose':'#dc8975','silver':'#c2cfdf'}[tone]
    colored = ImageOps.colorize(icon.convert('L'), '#342229', '#ffffff', tint)
    colored.putalpha(icon.getchannel('A'))
    return colored


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[2]
    out = root / 'frontend/src/static/jewels'
    out.mkdir(parents=True, exist_ok=True)
    sheet = Image.new('RGB',(1000,800),'#f6eee6')
    for i, key in enumerate(CHARMS):
        icon = jewel(key)
        thumb = icon.resize((88,88),Image.Resampling.LANCZOS)
        sheet.paste(thumb,(i%10*100+6,i//10*100+6),thumb)
        for tone in ['gold','silver','rose']:
            tint_jewel(icon, tone).resize((96,96)).quantize(48).save(out/(key+'-'+tone+'.png'),optimize=True)
        icon.quantize(64).save(out/(key+'.png'),optimize=True)
    (root/'output').mkdir(exist_ok=True)
    sheet.save(root/'output/jewels.png')
