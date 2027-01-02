from measure import root, measure
import json
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

prev=root.parent/"G4-64-FIELD"
fontpath="C:/Windows/Fonts/msyh.ttc"
def font(n):
    return ImageFont.truetype(fontpath,n)
def path(base,s):
    return base/"field"/f"{s}-1-1800-standard"/"1"/"layout.json"
def read(p):
    return json.loads(p.read_bytes())
def render(d,w):
    k=w/12000
    im=Image.new("RGB",(w,round(10000*k)),"#fffdf8")
    pen=ImageDraw.Draw(im)
    for f in d["faces"]:
        pen.line([(round(x*k),round((10000-y)*k)) for x,y in f["ring"]],
                 fill="#243536",width=4,joint="curve")
    return im.resize((w//2,round(5000*k)),Image.Resampling.LANCZOS)
rows={}
sheet=Image.new("RGB",(1560,5*734+90),"#f2f2ec")
header=ImageDraw.Draw(sheet)
header.text((32,21),"120㎡    /    1800 × 1200 mm    /    种子 43                左   上轮                 右   本轮采用",font=font(30),fill="#153a37")
for i,s in enumerate("ABCDE"):
    a,b=path(prev,s),path(root,s)
    old,new=read(a),read(b)
    same=all(old[key]==new[key] for key in ("faces","seams"))
    if s == "C":
        assert same, "C geometry changed"
    row=rows[s]=dict(before=measure(a),after=measure(b),same=same)
    report=read(b.parent/"actual/report.json")
    assert report["local_pass"] and not report["violations"] and not new["production_released"]
    assert row["after"]["grade"] and row["after"]["area"]==120000000
    assert new["request"]["size"]==[1800,1200] and row["after"]["seed"]==43
    print(s,same,row["after"]["equal20"],row["after"]["median"],flush=True)
    card=Image.new("RGB",(3120,1468),"#f2f2ec")
    pen=ImageDraw.Draw(card)
    for j,(d,m) in enumerate([(old,row["before"]),(new,row["after"])]):
        x=64+j*1520
        title="上轮" if not j else ("本轮 · 沿用原布局" if same else "本轮 · 新布局")
        pen.text((x,18),f"{s}    {title}",font=font(48),fill="#14534b")
        pen.text((x,94),f'{m["n"]} 块     近等大相邻 {m["equal20"]:.1%}     邻板面积比中位数 {m["median"]:.3f}     分缝偏差 {m["deviations"]}',font=font(34),fill="#334746")
        card.paste(render(d,2880),(x,164))
    card.save(root/f"{s}.png")
    if same and s != "C":
        trial=b.parent/"mix-refit"
        if (trial/"geometry.json").is_file():
            data=read(trial/"geometry.json")
            audit=read(b.parent/"mix.json")
            assert not audit["accepted"]
            pen.rectangle((1560,0,3120,1468),fill="#f2f2ec")
            pen.text((1584,18),f"{s}    试验候选 · 未采用",font=font(48),fill="#963c22")
            pen.text((1584,94),"仅供观察穿插和曲线变化，不可用于施工",font=font(34),fill="#963c22")
            ox,oy=data["origin_mm"]
            lines=[dict(ring=[(x+ox,y+oy) for x,y in e["points"]]) for e in data["edges"]]
            card.paste(render(dict(faces=lines),2880),(1584,164))
            card.save(root/f"{s}-rejected.png")
            card=Image.open(root/f"{s}.png")
    sheet.paste(card.resize((1560,734),Image.Resampling.LANCZOS),(0,90+734*i))
sheet.save(root/"compare.png")
(root/"results.json").write_text(json.dumps(rows,indent=2))
