import sys,glob,os,numpy as np
from PIL import Image,ImageFilter
from multiprocessing import Pool
S=os.path.dirname(os.path.abspath(__file__)); a,b=sys.argv[1:3]; os.makedirs(f'{S}/{b}',exist_ok=True)
def go(p):
    f=int(os.path.basename(p)[:4]); u=min(1,max(0,(f-132)/50)); u=u*u*(3-2*u)
    im=Image.open(p).convert('RGB'); W,H=im.size; x=np.asarray(im,np.float32)/255
    gain=1.12+.0*u; x=x*gain; x=np.where(x>.8,.8+.2*np.tanh((x-.8)/.2),x)      # exposure, soft shoulder
    x=x+.16*(x-.5)*4*x.clip(0,1)*(1-x.clip(0,1))                                  # contrast
    l=x.mean(2,keepdims=True); x=(l+(x-l)*1.2).clip(0,1)
    hi=(np.clip(x-.68,0,1)*2.2); hi=Image.fromarray((hi.clip(0,1)*255).astype('uint8'))
    g=sum(w*np.asarray(hi.resize((W//4,H//4)).filter(ImageFilter.GaussianBlur(W/r)).resize((W,H),3),np.float32)/255 for w,r in((.28,360),(.22,110)))
    g*=1-.45*u
    x=1-(1-x)*(1-g.clip(0,1))
    yy,xx=np.mgrid[0:H,0:W]; v=((xx/W-.5)**2*1.1+(yy/H-.5)**2*.9); x*=(1-.38*v)[...,None]
    x+=np.random.default_rng(f).normal(0,.004,(H,W,1))
    Image.fromarray((x.clip(0,1)*255+.5).astype('uint8')).save(f'{S}/{b}/'+os.path.basename(p))
if __name__=='__main__':
    with Pool(4) as q:q.map(go,sorted(glob.glob(f'{S}/{a}/*.png')))
