from pathlib import Path
import json
root = Path('development/records/G4-CODEX/G4-13')
prior = root.parent / 'REVIEW102'
rows = json.loads((root/'results-summary.json').read_bytes())
parts = [
    ('A', '1200×1200', prior/'matrix-final/A-1200x1200'),
    ('A', '900×600', prior/'matrix-fixed/A-900x600')
]
cases = {f"{x['style']}-{int(x['stock'][0])}×{int(x['stock'][1])}":x
         for x in rows if x.get('area_mm2') == 120e6}
for style, stock, folder in parts:
    data = json.loads((folder/'result.json').read_bytes())
    report = json.loads(next(folder.rglob('actual/report.json')).read_bytes())
    cases[f'{style}-{stock}'] = dict(export=data['export'], seconds=data['click_to_render'],
                                    grade_distribution=report['grade_distribution'],
                                    case=f'REVIEW102/{folder.parent.name}/{folder.name}')
fails = {
    'B-900×600': '固定种子 43 失败，4 有效边及有效宽 170.54 mm；44、42 亦失败',
    'B-1200×1200': '固定种子 43 失败，两块石板精确旋转裁切超限'
}
print('# 120㎡ ABCDE · 多荒料诊断矩阵\n')
print('固定 CAD 与请求种子 43。G4-13 对 A/C/D/E 的生成路径无改动，A 两个尺寸复用已在 REVIEW102 审核的实测。B 两个失败规格保留质量门报告，已停止追加种子重试。并行耗时用于记录，不能作为受控提速对照。\n')
print('| 风格 | 荒料 mm | 生成 s | DXF 围合块数 | 剩余偏差 | 面积份额 | 试验目录 |')
print('|---|---|---:|---:|---:|---|---|')
for style in 'ABCDE':
    for stock in ('1500×1000', '1200×1200', '900×600'):
        key = f'{style}-{stock}'
        if key in fails:
            print(f'| {style} | {stock} | — | — | — | {fails[key]} | failed-seeds |')
        else:
            r = cases[key]
            export = r['export']
            grades = 'PASS' if r['grade_distribution']['passed'] else 'FAIL'
            print(f"| {style} | {stock} | {r['seconds']:.2f} | {export['faces']} | {export['deviations']} | {grades} | {r['case']} |")
