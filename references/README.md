# 唯一视觉基准：用户原始 A–E 意向图

这五张原图是当前开发和正式视觉验收的唯一图像基准。每次生成只选其中一张，不混合平均；其他图像须用户明确批准后才能扩充基准。原图只读，禁止重压缩、裁切、描图、生成或联网图片替换。软件真实输出可生成预览，不得修图冒充生成结果。

| 图 | 原始文件 |
|---|---|
| A | [原图 A](originals/A/REF-A-original.webp) |
| B | [原图 B](originals/B/REF-B-original.webp) |
| C | [原图 C](originals/C/C_原始意向图_上传顺序1.webp) |
| D | [原图 D](originals/D/D_原始意向图_上传顺序2.webp) |
| E | [原图 E](originals/E/E_原始意向图_上传顺序3.webp) |

逐张 SHA-256、字节数、尺寸见 [机器清单](originals/MANIFEST.json)，来源链见 [身份登记](ABCDE-ORIGINAL-IMAGE-REGISTER.md)。执行 `python3 tools/verify_governance.py` 校验。

视觉评测必须按 [视觉验收规程](../governance/VISUAL-ACCEPTANCE.md) 比较砖块形态、凸凹咬合、邻接、大中小面积分布和空间节奏；颜色和材质不能掩盖线稿缺陷。总纲规定的 35/50/15 面积级配同时有效，原图中未标尺的像素不能擅自推定毫米尺寸。


## 当前A图（用户最新指定）

A-r2-20261212，用户上传image(10).webp，1875×839。旧A仅供历史追溯。当前学习/对照以此图与机器清单新SHA为准，旧profile/缓存不自动适用；详见[A替换记录](A/REFERENCE-CHANGE-20261212.md)。

![用户最新指定A图](originals/A/REF-A-original.webp)


## 当前B图（用户最新指定）

B-r2-20261212，用户上传image(20261212-154800).webp，1254×1254。旧B仅历史，当前学习与对照使用本图和新SHA，旧profile/路由不自动适用。详见[B替换记录](B/REFERENCE-CHANGE-20261212.md)。

![用户最新指定B图](originals/B/REF-B-original.webp)
