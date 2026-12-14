# DXF 落盘验证

任务 NSS-NATURAL-SEAM-QUALITY-001。WorkBuddy。2026-12-15。

验证对象是**最终落盘的 DXF**，不是内存中的中间结果。

## 一、产品真实生产路径（0.8.6-dev，参考风格路径）

C 风格（由登记原始意向图 `references/originals/C/C_原始意向图_上传顺序1.webp`
学习得到），边界 6000×4000 mm，seed 43，产物 `review-candidate.dxf`。

### 1.1 公共曲率质量门（读落盘 DXF）

| 指标 | 修复前 | 修复后 |
|---|---|---|
| 内部共享缝实体（`OF-填充`） | 367 | 367 |
| 纯直线缝 | 270 | **0** |
| 明显长直段 | 42 | **0** |
| 弯深低于风格范围（C：0.0238） | 289 | 24（0.0221–0.0237，已记为已知例外） |
| 重复缝实体 | 0 | 0 |
| 外轮廓多段线（`0A-景观主线`） | 1（闭合） | 1（闭合） |
| 编号文字（`0F-铺装编号`） | 44 | 44 |

### 1.2 ezdxf 结构回读

```
0A-景观主线 color 4
OF-填充 color 251
0F-铺装编号 color 7
outline 1
seams 367
labels 44
audit errors 0
seams with >=3 vertices 367   （没有任何两点直缝）
```

### 1.3 AutoCAD 2024 真实回读

工具：`C:\Program Files\Autodesk\AutoCAD 2024\accoreconsole.exe`（U.61.0.0），
脚本枚举模型空间实体，日志 `product-after/C/run/accoreconsole.log`。

```
ENTITIES|412
0F-铺装编号|TEXT          44
OF-填充|LWPOLYLINE        367
0A-景观主线|LWPOLYLINE      1
```

AutoCAD 自己打开并解析了该 DXF，实体分层与 ezdxf 回读一致。

### 1.4 施工功能未受影响

`export_paving_dxf` 仍按合同导出：外轮廓闭合多段线、内部共享缝为独立开放多段线、
编号文字独立图层。修复只改共享缝的曲率，不改图层、颜色、编号与统计口径。

## 二、五风格引擎（诊断网络层）

五风格引擎导出的是诊断用 `network.dxf`（`BOUNDARY` / `JOINT` 图层），
不是合同施工 DXF；合同施工 DXF 由产品包 `io_dxf.export_paving_dxf` 导出，
其验证见上一节。五风格回归中每例都做了 DXF 回读比对（`field_sample.read` 断言
回读坐标与生成点逐点一致）与节点审计。

## 三、判定

- 产品真实生产路径：纯直线缝 270 → 0，明显长直段 42 → 0，DXF 结构与图层合同
  不变，AutoCAD 实测可读。**PASS**。
- 五风格锁定样本：见 `FIVE-STYLE-REGRESSION.md`，余 23 条缝受既有 5–8 有效边门槛
  限制，如实记录，**部分 PASS**。
