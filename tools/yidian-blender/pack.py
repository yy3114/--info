"""把渲染 PNG 打包成網頁素材: python pack.py <render_dir> <media_dir>；印出船圖集參數"""
import sys, glob, os, math, json, subprocess
from PIL import Image, ImageChops
S, D = sys.argv[1:3]; os.makedirs(D, exist_ok=True)
for f in sorted(glob.glob(S+'/bg*.png')): Image.open(f).convert('RGB').save(f'{D}/{os.path.basename(f)[:-4]}.webp', quality=84, method=6)
Image.open(S+'/mask.png').convert('RGB').save(D+'/mask.webp', lossless=True, quality=100, method=6)
B=[Image.open(f).convert('RGBA') for f in sorted(glob.glob(S+'/boat*.png'))]
if len(B)==16:
    a=B[0].getchannel('A')
    for b in B: a=ImageChops.lighter(a,b.getchannel('A'))
    x0,y0,x1,y1=a.point(lambda v:255*(v>8)).getbbox(); x0-=4;y0-=4;x1+=4;y1+=4; w,h=x1-x0,y1-y0; k=B[0].width/800
    A=Image.new('RGBA',(w*4,h*4))
    for i,b in enumerate(B): A.paste(b.crop((x0,y0,x1,y1)),(i%4*w,i//4*h))
    A.save(D+'/boats.webp',quality=88,method=6)
    wl=B[0].height/2+3200*k*math.tan(math.atan(11.5/53)-math.atan(10.15/53))
    print('META',json.dumps({'boat':{'w':round(w/(2*k)/1600,5),'h':round(h/(2*k)/720,5),'wl':round((wl-y0)/h,4),'ax':round((B[0].width/2-x0)/w,4)}}))
Q=sorted(glob.glob(S+'/bird*.png'))
if len(Q)==12:
    A=Image.new('RGBA',(1200,70))
    for i,f in enumerate(Q): A.paste(Image.open(f).convert('RGBA').resize((100,70),Image.LANCZOS),(i*100,0))
    A.save(D+'/birds.webp',quality=90,method=6)
if len(glob.glob(S+'/fly*.png'))==120:
    subprocess.run(['ffmpeg','-y','-v','error','-framerate','24','-i',S+'/fly%03d.png','-c:v','libx264','-crf','20','-preset','slow','-pix_fmt','yuv420p','-movflags','+faststart','-an',D+'/fly.mp4'],check=True)
print({f:os.path.getsize(D+'/'+f)//1024 for f in sorted(os.listdir(D))})
