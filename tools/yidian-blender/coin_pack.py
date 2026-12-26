"""代幣 36 格合成一張圖: python coin_pack.py <render_dir> <out.webp>"""
import sys
from PIL import Image
S,O=sys.argv[1:3]; z=340; A=Image.new('RGBA',(z*6,z*6))
for i in range(36): A.paste(Image.open(f'{S}/c{i:02d}.png').convert('RGBA').crop((32,32,368,368)).resize((z,z),Image.LANCZOS),(i%6*z,i//6*z))
A.save(O,quality=76,method=6)
