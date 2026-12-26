"""扭蛋機素材打包: python gacha_pack.py <render_dir> <media_dir>"""
import sys
from PIL import Image, ImageFilter
S,D=sys.argv[1:3]; o=lambda n,z:Image.open(f'{S}/{n}.png').convert('RGBA').resize(z,Image.LANCZOS)
for n,z in(('machine',(1200,1500)),('knob',(352,352)),('sign',(1170,360))): o(n,z).save(f'{D}/{n}.webp',quality=86,method=6)
for out,names,z in(('half',[f'bot{k}' for k in range(7)]+['top0'],240),('prize',[f'prize{k}' for k in range(7)],300)):
    A=Image.new('RGBA',(z*len(names),z))
    for i,n in enumerate(names): A.paste(o(n,(z,z)).filter(ImageFilter.MedianFilter(5)) if n=='top0' else o(n,(z,z)),(i*z,0))
    A.save(f'{D}/{out}.webp',quality=87,method=6)
A=Image.new('RGBA',(7*180,4*180))
for k in range(7):
    for t in range(4): A.paste(o(f'egg{k}_{t}',(180,180)),(k*180,t*180))
A.save(f'{D}/egg.webp',quality=88,method=6)
