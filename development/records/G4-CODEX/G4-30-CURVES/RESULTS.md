# G4-30 实测记录

下表列出最终样板和交叉回归。面积按共享分缝中心线统计，余量为最大板旋转后限制边至荒料边的距离。偏差为尚未解决的分缝数。秒数包含生成和导出，存在并发负载。

|样板 / 区域|实际种子|围合块数|孔洞|大 / 中 / 小面积 %|面积门|余量 mm|偏差|总秒|
|---|---:|---:|---:|---|---|---:|---:|---:|
|[cross/C1500](cross/C1500/plan.dxf) · 1|43|206|0|36.11 / 49.89 / 14.00|通过|13.0|200|343.6|
|cross/C1800|43|未生成|—|—|—|—|—|455.6|
|[cross/D1200](cross/D1200/plan.dxf) · 1|43|235|0|38.93 / 46.32 / 14.75|通过|28.5|195|336.7|
|[cross/D1500](cross/D1500/plan.dxf) · 1|43|264|0|34.51 / 50.57 / 14.92|通过|57.6|187|330.7|
|[distribution/C1200](distribution/C1200/plan.dxf) · 1|43|271|0|37.27 / 47.65 / 15.08|通过|23.3|163|324.1|
|[distribution/D1800](distribution/D1800/plan.dxf) · 1|43|183|0|35.50 / 50.97 / 13.53|通过|12.9|192|320.4|
|[distribution/mixed](distribution/mixed/plan.dxf) · 1|43|306|0|36.10 / 49.52 / 14.37|通过|2.5|93|411.2|
|[final/arc](final/arc/plan.dxf) · 1|43|15|0|33.79 / 50.85 / 15.35|通过|2.9|5|19.3|
|[final/bulge](final/bulge/plan.dxf) · 1|43|14|0|38.31 / 46.63 / 15.06|通过|31.6|13|28.0|
|[final/concave_hole](final/concave_hole/plan.dxf) · 1|43|13|1|38.34 / 48.63 / 13.03|通过|12.3|0|9.2|
|[final/ellipse](final/ellipse/plan.dxf) · 1|43|13|0|34.52 / 51.12 / 14.36|通过|12.7|8|19.3|
|[final/spline](final/spline/plan.dxf) · 1|43|18|0|33.71 / 52.06 / 14.23|通过|12.0|3|17.1|
|[recheck44/C1800](recheck44/C1800/plan.dxf) · 1|44|144|0|33.83 / 50.81 / 15.36|通过|53.9|186|206.8|
|[regression/single_region_with_hole](regression/single_region_with_hole/plan.dxf) · 1|44|55|1|36.54 / 48.73 / 14.74|通过|7.6|17|133.5|
|[regression/two_small_regions](regression/two_small_regions/plan.dxf) · 1|44|16|0|40.55 / 43.68 / 15.78|越界|8.2|2|30.7|
|[regression/two_small_regions](regression/two_small_regions/plan.dxf) · 2|44|16|0|40.55 / 43.68 / 15.78|越界|8.2|2|30.7|

[原始读回结果](audit.json)包含迭代样本及拒绝记录，按路径区分，不重复计入最终结果。
