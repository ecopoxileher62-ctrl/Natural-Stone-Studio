"""Tabulate accepted drafts separately from blocked runs and superseded experiments."""
from pathlib import Path
import json

root=Path(__file__).resolve().parent
data=json.loads((root/'audit.json').read_bytes())
lines=['# G4-30 实测记录','',
       '下表列出最终样板和交叉回归。面积按共享分缝中心线统计，余量为最大板旋转后限制边至荒料边的距离。偏差为尚未解决的分缝数。秒数包含生成和导出，存在并发负载。','',
       '|样板 / 区域|实际种子|围合块数|孔洞|大 / 中 / 小面积 %|面积门|余量 mm|偏差|总秒|',
       '|---|---:|---:|---:|---|---|---:|---:|---:|']
for d in data:
    group,name=d['path'].split('/')
    if not (group in ('final','cross','recheck44') or
            group=='distribution' and name in ('mixed','C1200','D1800') or
            group=='regression' and name in ('single_region_with_hole','two_small_regions')):
        continue
    if 'blocked' in d:
        lines.append(f"|{d['path']}|43|未生成|—|—|—|—|—|{d['seconds']:.1f}|")
        continue
    for row in d['regions']:
        share=' / '.join(f"{100*row['gross'][k]:.2f}" for k in 'PMS')
        lines.append(f"|[{d['path']}]({d['path']}/plan.dxf) · {row['region']}|{row['seed']}|{row['cells']}|{row['holes']}|{share}|{'通过' if row['grade_pass'] else '越界'}|{row['remaining_mm']:.1f}|{row['deviations']}|{d['seconds']:.1f}|")
lines.extend(['','[原始读回结果](audit.json)包含迭代样本及拒绝记录，按路径区分，不重复计入最终结果。'])
(root/'RESULTS.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
