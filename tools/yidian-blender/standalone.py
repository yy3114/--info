"""把 yi-dian.html 與素材合併成單一離線檔: python standalone.py <out.html> [map]，加 map 則輸出藏寶圖遊戲，再加 full 會含影片與字型（MV、FONTS 環境變數）"""
import base64, json, os, re, sys
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../..'); G='map' in sys.argv[2:]; D=R+('/media/tmap/' if G else '/media/yidian/')
s=open(R+('/yi-dian-map.html' if G else '/yi-dian.html'),encoding='utf8').read(); T={'webp':'image/webp','mp4':'video/mp4','svg':'image/svg+xml'}
u={f:f"data:{T[f.split('.')[-1]]};base64,"+base64.b64encode(open(D+f,'rb').read()).decode() for f in os.listdir(D) if not(G and f.endswith('.mp4'))}
beta="const PRIZE_API='';" in s # 公測版只附 30 秒影片
if G and 'full' in sys.argv: u['lena.mp4']='data:video/mp4;base64,'+base64.b64encode(open(D+'lena.mp4','rb').read()).decode()
if G and beta and 'full' in sys.argv: u.update({f:'data:video/mp4;base64,'+base64.b64encode(open(D+f,'rb').read()).decode() for f in('history-30.mp4','suite-30.mp4')})
elif G and 'full' in sys.argv: u['mv.mp4']='data:video/mp4;base64,'+base64.b64encode(open(os.environ['MV'],'rb').read()).decode() # MV 指向壓縮過的影片
if not G: s=s.replace('src="media/yidian/bg10.webp"',f'src="{u["bg10.webp"]}"').replace('src="media/yidian/fly.mp4"',f'src="{u.pop("fly.mp4")}"')
if not G: s=s.replace(' href="yi-dian-map.html"',' hidden').replace('display:block;width:fit-content','display:none')
if 'full' in sys.argv: # 內嵌霞鶩文楷 TC（SIL OFL），只留頁面用到的字；FONTS 指向 wk400.ttf、wk700.ttf 所在資料夾
    import io; from fontTools import subset
    css=''
    for w in(400,700):
        o=subset.Options(); o.flavor='woff2'; o.layout_features=['*']; f=subset.load_font(f"{os.environ['FONTS']}/wk{w}.ttf",o)
        z=subset.Subsetter(o); z.populate(text=''.join(set(s))+''.join(map(chr,range(32,127)))); z.subset(f); b=io.BytesIO(); f.flavor='woff2'; f.save(b)
        css+=f"@font-face{{font-family:'LXGW WenKai TC';font-weight:{w};src:url(data:font/woff2;base64,{base64.b64encode(b.getvalue()).decode()}) format('woff2')}}"
    s=re.sub(r'<link[^>]*fonts\.g[^>]*>\n?','',s).replace('<style>','<style>'+css+'\n',1)
s=re.sub(r'<link rel="preload"[^>]*>\n','',s)
s=re.sub(r'href="media/tmap/logo-mark\.svg"',lambda m:f'href="{u["logo-mark.svg"]}"',s) if G else s
i=s.rindex('<script>'); s=s[:i]+'<script>window.EMBED='+json.dumps(u)+'</script>\n'+s[i:]
open(sys.argv[1],'w',encoding='utf8').write(s)
