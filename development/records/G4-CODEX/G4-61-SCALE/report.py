from measure import root,measure
import json
cases={}
for s in "ABCDE":
    standard={"D":"contrast","E":"pairs"}.get(s)
    for idx in (1,8):
        for size in ((1800,) if idx==1 else (1800,1500)):
            for scale in (("standard",) if idx==1 else ("small","standard","large")):
                stage=(standard or "field") if idx==1 else "grid"
                if idx==8 and size==1800 and scale=="standard" and standard:
                    stage=standard
                name=f"{s}-{idx}-{size}-{scale}"
                folder=root/stage/name
                file=folder/str(idx)/"layout.json"
                if file.exists():
                    f=json.loads(file.read_bytes())
                    req=f["request"]
                    assert req["style"]==s and req["size"]==[size,size*2//3] and req["stone_scale"]==scale
                    assert req["seed"]==43 and (idx!=1 or req["area"]==120000000)
                    cases[name]=dict(stage=stage,**measure(file))
                elif (folder/"failed.txt").exists():
                    cases[name]=dict(stage=stage,error=(folder/"failed.txt").read_text(encoding="utf8").splitlines()[-1])
                else:
                    print("pending",name)
for s in "ABCDE":
    print(s,[(v.get("n"),v.get("grade")) for k,v in cases.items() if k.startswith(s)])
for idx in (1,8):
    group=[v for k,v in cases.items() if k.split("-")[1]==str(idx)]
    print(idx,len(group),sum("n" in v for v in group),sum(v.get("grade",False) for v in group))
(root/"results.json").write_text(json.dumps(cases,indent=2,ensure_ascii=False),encoding="utf8")
assert len(cases)==35
square=root/"square/B-1-1200-standard"
if (square/"1/layout.json").exists():
    print("supplemental",measure(square/"1/layout.json"))
lines=["# 固定种子 43 实测","", "图纸分为 120㎡ 矩形和南京第 8 区。表中余量是最大面积板在最佳角度的限制边余量。面积通过不代表分缝或视觉验收通过。","",
       "|图纸|风格|荒料 mm|尺度|块数|P/M/S 面积 %|面积门|余量 mm|邻板比|偏差|",
       "|---|---|---|---|---|---|---|---|---|---|"]
for name,result in sorted(cases.items()):
    style,idx,size,scale=name.split("-")
    label={"small":"偏小","standard":"标准","large":"偏大"}[scale]
    row=["120㎡" if idx=="1" else "南京",style,size+"×"+str(int(size)*2//3),label]
    if "error" in result:
        row+=["未生成","—","—","—","—","—"]
    else:
        shares="/".join(f"{result['shares'][k]*100:.2f}" for k in "PMS")
        row += [result['n'],shares,"通过" if result["grade"] else "未过",result["gap"],result["median"],result["deviations"]]
    lines.append("|"+"|".join(map(str,row))+"|")
(root/"matrix.md").write_text("\n".join(lines)+"\n",encoding="utf8")
