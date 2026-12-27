# 用法: python3 hd.py 輸出.mp4 一.mp4 二.mp4 三.mp4 四.mp4   （需 ffmpeg、Pillow；同資料夾要有 f.ttf）
import subprocess as sp,sys,json,os
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
out,src=sys.argv[1],sys.argv[2:6]
def probe(f):
    j=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','json',f]))['streams'][0];return j['width'],j['height']
d=[probe(f) for f in src];W,H=max(d,key=lambda x:x[1]);print('來源解析度',d,'→ 輸出',W,H)
K=H/480;Z=2
def line(im,t,size,gap,cy,col):
    s=size*K;g=gap*K;f=ImageFont.truetype('f.ttf',round(s*Z));D=ImageDraw.Draw(im);x=W/2-(len(t)*s+(len(t)-1)*g)/2
    for c in t: D.text((x*Z,(cy*K+s*.38)*Z),c,font=f,fill=col,anchor='ls');x+=s+g
def card(fn,rows):
    im=Image.new('RGBA',(W*Z,H*Z),(255,250,235,0))
    for r in rows: line(im,*r)
    im=im.resize((W,H),Image.LANCZOS);a=im.getchannel('A')
    k=a.filter(ImageFilter.GaussianBlur(5*K)).point(lambda v:min(255,int(v*1.5)));k2=a.filter(ImageFilter.GaussianBlur(1.6*K))
    sh=Image.new('RGBA',im.size,(0,0,0,0));sh.putalpha(ImageChops.lighter(k,k2).point(lambda v:int(v*.8)));sh.alpha_composite(im);sh.save(fn)
G=(246,214,140,255);T=(252,249,236,255)
card('k0.png',[('交響合唱組曲',27,12,166,G)])
for i,(a,b,y) in enumerate((('第一樂章','海之初生',134),('第二樂章','千帆入港',128),('第三樂章','大河改道',134),('第四樂章','海，曾經在這裡',52)),1): card(f'k{i}.png',[(a,24,12,y,G),(b,50,9,y+54,T)])
tm=[(2.2,10.3),(289.6,297.8),(547.2,555.4),(870.6,879),(1260.4,1271.2)]
c=['ffmpeg','-y','-v','error','-stats']
for f in src:c+=['-i',f]
for i,(a,b) in enumerate(tm):c+=['-loop','1','-framerate','24','-t',f'{b-a:.3f}','-i',f'k{i}.png']
F=''.join(f'[{i}:v]scale={W}:{H}:flags=lanczos,setsar=1,fps=24,format=yuv420p[v{i}];[{i}:a]aresample=48000[a{i}];' for i in range(4))
F+=''.join(f'[v{i}][a{i}]' for i in range(4))+'concat=n=4:v=1:a=1[p0][s];'
for i,(a,b) in enumerate(tm):
    L=b-a;F+=f'[{i+4}:v]format=rgba,fade=in:st=0:d=1.4:alpha=1,fade=out:st={L-1.2:.3f}:d=1.2:alpha=1,setpts=PTS-STARTPTS+{a}/TB[c{i}];[p{i}][c{i}]overlay=eof_action=pass:format=auto[p{i+1}];'
F+='[p5]format=yuv420p[v]'
c+=['-filter_complex',F,'-map','[v]','-map','[s]','-map_metadata','-1','-metadata','title=海，曾經在這裡｜交響合唱組曲','-c:v','libx264','-preset',os.environ.get('P','medium'),'-crf',os.environ.get('Q','19'),'-tune','stillimage','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k','-ac','2','-movflags','+faststart',out]
sp.check_call(c)
