# Clean the Cycles shadow-catcher output: smooth the noisy shadow, fade it out toward the edges, trim, save webp.
import sys
from PIL import Image, ImageFilter, ImageChops, ImageDraw
src, out = sys.argv[1], sys.argv[2]
im = Image.open(src).convert("RGBA")
W, H = im.size
r, g, b, a = im.split()
lum = Image.merge("RGB", (r, g, b)).convert("L")
glassy = ImageChops.multiply(lum.point(lambda v: 255 if v > 35 else 0), a.point(lambda v: 255 if v > 12 else 0))   # glass / highlights: not black shadow
obj = ImageChops.lighter(a.point(lambda v: 255 if v > 245 else 0), glassy).filter(ImageFilter.MaxFilter(3))      # object pixels
shadow = a.filter(ImageFilter.GaussianBlur(6 * W / 480))                                          # de-noise the shadow
# radial falloff centred under the object
cx = W / 2; bb = obj.getbbox() or (0, 0, W, H); cy = bb[3] - (bb[3] - bb[1]) * 0.15
mask = Image.new("L", (W, H), 0); d = ImageDraw.Draw(mask)
for i in range(60, 0, -1):
    t = i / 60; rx = W * 0.5 * t; ry = H * 0.22 * t
    d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=int(255 * (1 - t) ** 0.8))
mask = mask.filter(ImageFilter.GaussianBlur(10))
shadow = ImageChops.multiply(shadow, mask).point(lambda v: min(255, int(v * 1.1)))
alpha = ImageChops.lighter(ImageChops.multiply(a, obj), shadow)
alpha = ImageChops.lighter(alpha, ImageChops.multiply(a, glassy))
# shadow pixels are pure black; object pixels keep colour
black = Image.new("RGB", (W, H), (0, 0, 0))
rgb = Image.composite(Image.merge("RGB", (r, g, b)), black, obj)
res = Image.merge("RGBA", (*rgb.split(), alpha))
bbox = res.getbbox(); res = res.crop(bbox)
# square canvas so it drops into the 118x118 prize box
s = max(res.size); can = Image.new("RGBA", (s, s), (0, 0, 0, 0)); can.paste(res, ((s - res.width) // 2, s - res.height)); OS = int(sys.argv[3]) if len(sys.argv) > 3 else 300; can = can.resize((OS, OS), Image.LANCZOS)
can.save(out, quality=90)
print(out, bbox)
