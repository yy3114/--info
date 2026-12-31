# Burn the orbit caption into finished frames: python caption.py finalp finalc
import sys,os,glob,math,shutil
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from multiprocessing import Pool
S=os.path.dirname(os.path.abspath(__file__)); a,b=sys.argv[1:3]; os.makedirs(f'{S}/{b}',exist_ok=True)
LINES=(('馬兒還在',.105,.118,160),('羊羊先來湊熱鬧',.187,.098,184)); OUT=(246,254)   # text, y, size/width, first frame
def sprite(t,px):
    f=ImageFont.truetype(S+'/f/Huninn-Regular.ttf',px*2); p=px//2; l,u,r,d=f.getbbox(t,stroke_width=px//4)
    im=Image.new('RGBA',(r-l+2*p,d-u+2*p)); o=(p-l,p-u)
    sh=im.copy(); ImageDraw.Draw(sh).text((o[0],o[1]+px//9),t,font=f,fill=(110,40,60,130),stroke_width=px//4,stroke_fill=(110,40,60,130)); im=sh.filter(ImageFilter.GaussianBlur(px/9))
    D=ImageDraw.Draw(im); D.text(o,t,font=f,fill='#fff0d2',stroke_width=px//4,stroke_fill='#fff0d2'); D.text(o,t,font=f,fill='#d4202a',stroke_width=max(1,px//22),stroke_fill='#d4202a'); return im
def go(p):
    f=int(os.path.basename(p)[:4]); q=f'{S}/{b}/'+os.path.basename(p)
    if not LINES[0][3]<=f<OUT[1]: return shutil.copy(p,q)
    im=Image.open(p).convert('RGBA'); W,H=im.size
    for t,y,s,f0 in LINES:
        if f<f0: continue
        u=(f-f0+1)/24; k=1-math.exp(-6.5*u)*math.cos(15*u)
        if f>=OUT[0]: k*=1-(f-OUT[0]+1)/(OUT[1]-OUT[0]+1)
        sp=sprite(t,int(s*W)); w,h=[max(1,round(v*k/2)) for v in sp.size]; sp=sp.resize((w,h),Image.LANCZOS)
        im.alpha_composite(sp,(max(0,(W-w)//2),max(0,round(y*H-h/2)))) if w<=W else im.alpha_composite(sp.crop(((w-W)//2,0,(w-W)//2+W,h)),(0,max(0,round(y*H-h/2))))
    im.convert('RGB').save(q)
if __name__=='__main__':
    with Pool(4) as P: P.map(go,sorted(glob.glob(f'{S}/{a}/*.png')))
