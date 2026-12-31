# 2027 新年短片（media/newyear-2027.mp4）

需要 Python 3.13、`pip install bpy==5.3.1 pillow numpy`、ffmpeg。
字型（OFL）放在本資料夾的 `f/`：`TitanOne-Regular.ttf`、`Huninn-Regular.ttf`（取自 google/fonts）。

    python scene.py                       # 建場景，輸出 newyear.blend
    python render.py 67 9 final 1-385     # 解析度 %、取樣數、輸出夾、影格；4 核約 50 分鐘
    python post.py final finalp           # 光暈與調色
    python caption.py finalp finalc       # 盤旋段字幕
    python audio.py                       # 合成 music.wav
    ffmpeg -framerate 24 -i finalc/%04d.png -i music.wav -vf scale=720:1280,format=yuv420p -c:v libx264 -crf 22 -c:a aac -shortest -movflags +faststart newyear-2027.mp4
