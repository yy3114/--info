"""把獎品照片加進圖示列：python prize_photo.py <prize.webp> <照片…>
gacha_pack.py 先產生前 7 格（每格 300×300），這支依序接在後面。照片若不是去背圖，先把外圍的底色去掉。"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
SHEET,PICS=sys.argv[1],sys.argv[2:]; Z=300
def cut(path):
    i=Image.open(path).convert('RGBA')
    i=Image.alpha_composite(Image.new('RGBA',i.size,'white'),i); w,h=i.size
    if min(i.getpixel(q)[3] and sum(i.getpixel(q)[:3]) for q in((0,0),(w-1,0),(0,h-1),(w-1,h-1)))>680:   # 白或淺灰底：從四個角往內去掉，邊緣柔化。純白底容差小，才不會吃掉白色包裝
        m=i.convert('RGB'); key=(255,0,255); tol=6 if m.getpixel((0,0))==(255,255,255) else 36
        for p in((0,0),(w-1,0),(0,h-1),(w-1,h-1)): ImageDraw.floodfill(m,p,key,thresh=tol)
        a=Image.fromarray(np.where((np.array(m)==key).all(2),0,255).astype('uint8')).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.8)); i.putalpha(a)
    i=i.crop(i.getchannel('A').point(lambda v:255 if v>12 else 0).getbbox()); k=min(268/i.width,276/i.height)
    return i.resize((round(i.width*k),round(i.height*k)),Image.LANCZOS)
A=Image.open(SHEET).convert('RGBA').crop((0,0,7*Z,Z)); O=Image.new('RGBA',((7+len(PICS))*Z,Z)); O.paste(A,(0,0))
for n,p in enumerate(PICS): i=cut(p); O.paste(i,((7+n)*Z+(Z-i.width)//2,(Z-i.height)//2))
O.save(SHEET,quality=90,method=6)
