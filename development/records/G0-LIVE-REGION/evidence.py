"""Package generated field diagnostics and the unchanged first-run failures."""
import base64
import hashlib
import json
import zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parent
def package():
    index={}
    for key,roots in [('initial',['cases']),('samples',['final','inputs'])]:
        with zipfile.ZipFile(ROOT/(key+'.zip'),'x',zipfile.ZIP_DEFLATED) as z:
            for name in roots:
                for p in sorted((ROOT/name).rglob('*')):
                    if not p.is_file():continue
                    path=p.relative_to(ROOT).as_posix()
                    z.write(p,path)
                    index[path]=hashlib.sha256(p.read_bytes()).hexdigest()
        with zipfile.ZipFile(ROOT/(key+'.zip')) as z:
            if z.testzip() is not None:raise ValueError('CRC')
            for path in z.namelist():
                if hashlib.sha256(z.read(path)).hexdigest()!=index[path]:raise ValueError(path)
    (ROOT/'members.json').write_text(json.dumps(index,indent=2)+'\n')
    print(len(index))

def gallery():
    blocks=[];summary={}
    for key,label in zip('ABCDE',['L 形','斜边','内孔','U 形','变宽长条']):
        cards=[]
        for seed in (43,44):
            folder=ROOT/'final'/f'{key}{seed}'
            report=json.loads((folder/'report.json').read_bytes())
            if not report['local_pass']:raise ValueError(folder.name)
            image=base64.b64encode((folder/'sample.png').read_bytes()).decode()
            summary[folder.name]={k:report[k] for k in ['cad_faces','cad_fragments','cad_delta_mm2',
                'wall_drift_mm','overlap_mm2','junctions','local_pass']}
            count=report['cad_faces']
            cards.append(f'<figure><figcaption>种子 {seed}　·　{count} 块</figcaption><a href="#{key}{seed}"><img alt="{key} {seed}" src="data:image/png;base64,{image}"></a></figure>')
        blocks.append(f'<section id="{key}"><h2>{key}　{label}</h2><div>{"".join(cards)}</div></section>')
    (ROOT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    page="""<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>五风格 · 输入边界试验</title>
<style>
body{margin:0;background:#f5f3ed;color:#183b34;font:16px/1.55 system-ui}main{max-width:1440px;margin:auto;padding:3vw}
nav{position:sticky;top:0;background:#f5f3ed;padding:15px 0}nav a{padding:8px 16px;background:#20483f;color:white;border-radius:6px;text-decoration:none}
div{display:grid;grid-template-columns:1fr 1fr;gap:14px}section{scroll-margin-top:76px}figure{background:white;padding:16px;margin:0;border-radius:8px}
figcaption{margin-bottom:16px}img{width:100%;cursor:zoom-in}dialog{width:94vw;max-width:94vw;border:0}dialog img{cursor:zoom-out}
@media(max-width:720px){div{grid-template-columns:1fr}}
</style><main><small>NATURAL STONE STUDIO　/　G0</small><h1>五种边界下的铺装</h1>
<p>10 组新小样 · 344 块。图面由生成的几何数据直接绘制，点图放大。原始输入和 DXF 随 samples.zip 保存。</p>
<nav>""" + ' '.join(f'<a href="#{k}">{k}</a>' for k in 'ABCDE') + """</nav>""" + ''.join(blocks) + """
<p>本页为输入边界试验，已通过视觉验收的小样见独立的 #49 版本。所有试算均使用历史净板 1170 × 570 mm，尚未核验工程加工与交付。</p>
<dialog><button>关闭</button><img alt="放大图"></dialog></main>
<script>const box=document.querySelector('dialog');for(const a of document.querySelectorAll('figure a'))a.onclick=e=>{e.preventDefault();box.querySelector('img').src=a.firstChild.src;box.showModal()};box.onclick=()=>box.close()</script></html>"""
    (ROOT/'preview.html').write_text(page,encoding='utf8')

if __name__=='__main__':
    package()
    gallery()
