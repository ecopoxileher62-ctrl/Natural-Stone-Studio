from measure import measure,root
import json
prev=root.parent/"G4-62-STABILITY"
old=json.loads((prev/"results.json").read_bytes())
out={}
lines=["# 固定种子 43 复测","","南京第 8 区使用原图分布、密拼。未换种子。余量单位 mm。","",
       "|样本|基线|本轮|块数|P/M/S 面积 %|余量|邻板比|分缝偏差|阶段目录|",
       "|---|---|---|---|---|---|---|---|---|"]
def status(d):
    return "未生成" if "error" in d else ("通过" if d["grade"] else "比例未过")
for name,base in old.items():
    style,idx,stock,size=name.split("-")
    # Each later run supersedes its earlier stage even on failure.
    folder=next(p for k in ("final","corner","boundary","capacity","topology","grid","field") if (p:=root/k/name).is_dir())
    file=folder/idx/"layout.json"
    if file.exists():
        d=json.loads(file.read_bytes())
        row=measure(file)
        cfg=d["request"]
        assert cfg["style"]==style and cfg["size"]==[int(stock),int(stock)*2//3]
        assert cfg["stone_scale"]==size and row["seed"]==cfg["seed"]==43
        assert cfg["placement"]=="reference" and cfg["joint_mode"]=="tight"
        assert idx!="1" or row["area"]==120000000
        report=json.loads((file.parent/"actual/report.json").read_bytes())
        assert report["local_pass"] and not report["violations"] and not d["production_released"]
        if "error" not in base:
            before=json.loads((prev/base["stage"]/name/idx/"layout.json").read_bytes())
            row["identical"]=all(before[key]==d[key] for key in ("faces","seams"))

        cells=[row["n"],"/".join(f"{row['shares'][k]*100:.2f}" for k in "PMS"),row["gap"],row["median"],row["deviations"]]
    elif (folder/"failed.txt").exists():
        row={"error":(folder/"failed.txt").read_text(encoding="utf8").splitlines()[-1]}
        cells=["—"]*5
    else:
        print("pending",name)
        continue
    row["stage"]=folder.parent.name
    out[name]=row
    lines.append("|"+"|".join(map(str,[name,status(base),status(row),*cells,row["stage"]]))+"|")
for idx in ("8","1"):
    data=[v for k,v in out.items() if k.split("-")[1]==idx]
    print(idx,len(data),sum("n" in v for v in data),sum(v.get("grade",False) for v in data))
for k,v in out.items():
    if not v.get("grade"): print("open",k)
    if old[k].get("grade") and not v.get("grade"): print("regression",k)
(root/"results.json").write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding="utf8")
(root/"matrix.md").write_text("\n".join(lines)+"\n",encoding="utf8")

assert len(out)==35
lines.extend(["","## 与 G4-62 的实际几何对比","","仅列出轮廓或分缝变化的组合。近等大指相邻面积比不超过 1.2，不能代替视觉验收。","",
              "|样本|块数|余量 mm|近等大相邻占比|邻板中位比|意向图目标|偏差数|","|---|---|---|---|---|---|---|"])
for name,b in out.items():
    a=old[name]
    assert b["grade"]
    if not b["identical"]:
        def change(k):
            return f"{a[k]} → {b[k]}"
        lines.append("|"+"|".join([name,change("n"),change("gap"),change("equal20"),change("median"),str(b["ref"]),change("deviations")])+"|")
for style in "ABCDE":
    for stock in ("1500","1800"):
        counts=[out[f"{style}-8-{stock}-{m}"]["n"] for m in ("small","standard","large")]
        print(style, stock, counts)
        assert counts[0]>counts[1]>counts[2]
(root/"matrix.md").write_text("\n".join(lines)+"\n",encoding="utf8")
