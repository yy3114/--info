"""把 yi-dian.html 與素材合併成單一離線檔: python standalone.py <out.html> [map]，加 map 則輸出藏寶圖遊戲"""
import base64, json, os, sys
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../..'); G='map' in sys.argv[2:]; D=R+('/media/tmap/' if G else '/media/yidian/')
s=open(R+('/yi-dian-map.html' if G else '/yi-dian.html'),encoding='utf8').read(); T={'webp':'image/webp','mp4':'video/mp4','svg':'image/svg+xml'}
u={f:f"data:{T[f.split('.')[-1]]};base64,"+base64.b64encode(open(D+f,'rb').read()).decode() for f in os.listdir(D) if not(G and f.endswith('.mp4'))}
if not G: s=s.replace('src="media/yidian/bg10.webp"',f'src="{u["bg10.webp"]}"').replace('src="media/yidian/fly.mp4"',f'src="{u.pop("fly.mp4")}"')
if not G: s=s.replace(' href="yi-dian-map.html"',' hidden').replace('display:block;width:fit-content','display:none')
i=s.rindex('<script>'); s=s[:i]+'<script>window.EMBED='+json.dumps(u)+'</script>\n'+s[i:]
open(sys.argv[1],'w',encoding='utf8').write(s)
