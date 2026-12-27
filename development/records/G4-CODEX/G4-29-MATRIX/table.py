"""Produce a report from all successful and rejected runs, not just passing grades."""
from summary import root, read
from collections import defaultdict

results=defaultdict(list)
for row in read(root/'summary.json'):
    results[row['case']].append(row)
lines=['# Windows 生成及 DXF 回读','',
       '秒数为并发运行下的生成至导出总时间，每区域重复列出同一任务时间。面积按共享中心线围合，净板比例另见 summary.json。余量按旋转裁切限制边，单位 mm。偏差列为尚未解决的共享缝。面积列只判总纲区间，不能代替施工验收。','',
       '|任务|区域|实际种子|块数|余量|大/中/小 %|面积|偏差|回读|总秒|',
       '|---|---|---|---|---|---|---|---|---|---|']
for f in sorted(root.glob('*/result.json')):
    r=read(f)
    name=r['name']
    if 'failure' in r:
        lines.append(f"|{name}|—|未通过|—|—|—|—|—|阻止|{r['total']:.1f}|")
        continue
    assert results[name]
    for row in results[name]:
        def pct(field):
            return '/'.join(f"{row[field][k]*100:.2f}" for k in 'PMS')
        lines.append(f"|{name}|{row['region']}|{row['seed']}|{row['count']}|{row['remaining_mm']:.1f}|{pct('gross')}|{'通过' if row['grade_pass'] else '越界'}|{row['deviations']}|通过|{r['total']:.1f}|")
(root/'RESULTS.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
