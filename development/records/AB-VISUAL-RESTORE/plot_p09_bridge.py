"""Render real CAD linework only. Reference stays byte-for-byte in the HTML."""
from p09_bridge import OUT,context,LineString,ROOT
from p09_stock_loss import HERE
from check_neighbours import read_overlay,closed,GRID
from export_p09 import CUTS
from shapely import union_all
from PIL import Image,ImageDraw
from hashlib import sha256
from base64 import b64encode


def plot():
    parent,pts,fixed,rim,prior,p05,amp,bg=context()
    frozen=closed(union_all(bg,grid_size=GRID),123)
    ring=[f for f in frozen if f.distance(parent)<.01]
    print(len(ring))
    region=union_all(ring)
    x,y,u,v=region.bounds
    size=1000
    k=(size-28)/max(u-x,v-y)
    height=round((v-y)*k+28)
    width=round((u-x)*k+28)
    def render(paths,name):
        im=Image.new('RGB',(width*3,height*3),'white')
        draw=ImageDraw.Draw(im)
        for path in paths:
            draw.line([(round((14+(a-x)*k)*3),round((14+(v-b)*k)*3)) for a,b in path.coords],
                      fill='#171717',width=10,joint='curve')
        im.resize((width,height),Image.Resampling.LANCZOS).save(OUT/name)
    for folder,name in [(HERE,'fan.png'),(OUT,'sample.png')]:
        cuts=read_overlay(folder/CUTS)
        render(bg+fixed+cuts,name)
    render(bg,'frozen.png')
    x,y,u,v=parent.bounds
    k=620/max(u-x,v-y)
    x-=155/k
    v+=130/k
    width,height=900,880
    render(bg+fixed+cuts,'close.png')
    render([parent.exterior]+cuts,'detail.png')
    ref=ROOT.parents[2]/'references/originals/A/REF-A-original.webp'
    assert sha256(ref.read_bytes()).hexdigest()=='be5fdd0e020b0efdae0ac217a2d3fe7cf11ced568c83d04f2cf8da9cd729cc52'
    def uri(p):
        return 'data:image/'+p.suffix[1:]+';base64,'+b64encode(p.read_bytes()).decode()
    html="""<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>A 原图与 P09 实际邻区</title><style>body{max-width:1180px;margin:auto;padding:18px;background:#f2f2ee;color:#183832;font:16px system-ui}img{width:100%;display:block}main{display:grid;grid-template-columns:1fr 1fr;gap:14px}h2{font-size:18px}button{padding:9px;border:1px solid #bfcac2;background:white;border-radius:6px;cursor:pointer}button[aria-pressed=true]{background:#18473d;color:white}@media(max-width:650px){main{display:block}}</style>
<h2>原始意向图 A · 完整原图</h2><img alt="原图 A" src="REF">
<h2>同一邻区 · 右图固定显示新五件分区</h2>
<button aria-pressed="true">左侧显示上版</button> <button aria-pressed="false">左侧显示冻结原缝</button> <button aria-pressed="false">左侧放大新五件</button>
<main><section><h2 id="label">上版扇形分切</h2><img id="left" alt="对照"></section><section><h2>新方案 · P05 保持原样</h2><img alt="新方案" src="NEW"></section></main>
<p>上下为风格对照，原图无毫米比例。新旧邻区 CAD 同尺度、同线宽，放大模式除外，保留接邻整砖。仅供视觉小样确认，未放行施工。</p>
<script>const images=['OLD','BASE','DETAIL'],labels=['上版扇形分切','冻结原缝','新五件放大'];const buttons=document.querySelectorAll('button');buttons.forEach((b,i)=>b.onclick=()=>{document.querySelector('#left').src=images[i];document.querySelector('#label').textContent=labels[i];buttons.forEach(t=>t.setAttribute('aria-pressed',String(t===b)))});buttons[0].click()</script></html>"""
    import re
    files={'REF':ref,'NEW':OUT/'sample.png','OLD':OUT/'fan.png','BASE':OUT/'frozen.png','DETAIL':OUT/'detail.png'}
    (OUT/'compare.html').write_text(re.sub('REF|NEW|OLD|BASE|DETAIL',lambda m:uri(files[m[0]]),html),encoding='utf-8')

if __name__=='__main__':
    plot()
