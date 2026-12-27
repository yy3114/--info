"""把圖B中「藍椅子倒影」造成的非題目差異換回圖A像素（羽化邊緣）。用法: python clean_reflections.py DIR"""
import sys
from PIL import Image, ImageDraw, ImageFilter
d = sys.argv[1]; a, b = (Image.open(f'{d}/{n}.png').convert('RGB') for n in 'ab'); W, H = a.size
m = Image.new('L', a.size, 0); r = ImageDraw.Draw(m)
for x0, y0, x1, y1 in ((.42, .650, .487, .698), (.258, .780, .285, .813), (.40, .945, .55, 1.01)):
    r.rectangle((x0*W, y0*H, x1*W, y1*H), fill=255)
r.rectangle((.31*W, .80*H, .405*W, .96*H), fill=0)   # 保留椅子本身
Image.composite(a, b, m.filter(ImageFilter.GaussianBlur(6))).save(f'{d}/b.png')
