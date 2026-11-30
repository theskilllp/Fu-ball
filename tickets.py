import io
from PIL import Image, ImageDraw, ImageFont
import requests
from functools import lru_cache

@lru_cache(maxsize=256)
def crest(url):
    if not url or not url.startswith('https://crests.football-data.org/'): return None
    try:
        r=requests.get(url,timeout=3); r.raise_for_status()
        if len(r.content)>2000000: return None
        im=Image.open(io.BytesIO(r.content)).convert('RGBA'); im.thumbnail((88,88)); return im
    except Exception: return None

def ticket(games, title, single=False):
    h=190+len(games)*(350 if single else 235)+100
    im=Image.new('RGB',(760,h),'#f2f3f5'); d=ImageDraw.Draw(im)
    def font(n,b=False):
        try: return ImageFont.truetype('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf',n)
        except OSError: return ImageFont.load_default(size=n)
    def txt(x,y,s,n=24,b=False,c='#20242b'): d.text((x,y),str(s),font=font(n,b),fill=c)
    def fit(x,y,s,w,n=27):
        while n>12 and d.textlength(s,font=font(n,True))>w: n-=1
        txt(x,y,s,n,True)
    d.rounded_rectangle((18,18,742,h-18),radius=24,fill='white'); d.rounded_rectangle((18,18,742,132),radius=24,fill='#c90028')
    txt(42,35,'FUSSBALL-KI 6.1',34,True,'white'); txt(42,83,title,25,False,'white')
    y=155
    for g in games:
        txt(42,y,g['league']+'  |  '+g.get('day',g.get('date','')[:10]),22)
        for k,x in [('home',42),('away',405)]:
            logo=crest(g.get(k+'_crest',''))
            if logo: im.paste(logo,(x,y+40),logo)
            else:
                d.ellipse((x,y+40,x+70,y+110),fill='#e8e9ec'); txt(x+10,y+60,g[k][:2].upper(),23,True)
            fit(x,y+119,g[k],310)
        s=g['scores'][0]; txt(285,y+55,s['score'],43,True,'#c90028'); txt(285,y+105,f"{s['p']:.2f} %",23)
        if single:
            for i,s in enumerate(g['scores'][:5]):
                yy=y+165+i*30; txt(45,yy,s['score'],21,True); d.rounded_rectangle((135,yy+5,535,yy+19),7,fill='#eee'); d.rounded_rectangle((135,yy+5,135+max(2,400*s['p']/100),yy+19),7,fill='#c90028'); txt(565,yy,f"{s['p']:.2f} %",21)
        y+=350 if single else 235
        d.line((42,y-12,718,y-12),fill='#ddd',width=2)
    if len(games)==2: txt(42,y,f"Gemeinsam: {games[0]['scores'][0]['p']*games[1]['scores'][0]['p']/100:.2f} %",27,True,'#c90028'); y+=40
    txt(42,y+10,'Statistische Prognose · kein offizieller Wettschein',19)
    out=io.BytesIO(); im.save(out,format='PNG'); return out.getvalue()
