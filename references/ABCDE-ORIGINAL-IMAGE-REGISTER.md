# 原始ABCDE身份登记（当前）

A已按用户新上传图切换到A-r2-20261212，B–E保持原身份。PR #11中的A为旧版历史记录，不能覆盖本次明确替换。图像身份通过不等于生成器视觉通过。

| 图 | 原始文件 | 字节 | 像素 | SHA-256 |
|---|---|---:|---|---|
| A | [REF-A-original.webp](../references/originals/A/REF-A-original.webp) | 60580 | 1875×839 | `be5fdd0e020b0efdae0ac217a2d3fe7cf11ced568c83d04f2cf8da9cd729cc52` |
| B | [REF-B-original.webp](../references/originals/B/REF-B-original.webp) | 277092 | 1600×1600 | `5a900728e55d981626422f03b34c6a27037db29f9d5cad369227a4ca6ef45113` |
| C | [C_原始意向图_上传顺序1.webp](../references/originals/C/C_原始意向图_上传顺序1.webp) | 59910 | 948×1659 | `e607ef4d808c23c718406b4f0734dcc535017682fd0236b471eaa90053acb36a` |
| D | [D_原始意向图_上传顺序2.webp](../references/originals/D/D_原始意向图_上传顺序2.webp) | 44994 | 1278×1231 | `e7180d26d502be9165b1ce3d9ec0047bac7e2c33a77ebd558a32d23d49cfe08f` |
| E | [E_原始意向图_上传顺序3.webp](../references/originals/E/E_原始意向图_上传顺序3.webp) | 32000 | 2048×704 | `d14fd9e4195789f666cbdc5d8de8eddc013a31ec7ad9a33095c6626a85b215ef` |

## 来源链与保留限制

当前A来自用户本轮上传image(10).webp，已获用户明确替换授权，保存原始上传字节，不裁切或重压缩。旧A SHA256 e3b1ce08d19577bde1c3191cf3148ec1bba0d825c20dbdd7fefa667c17736f32已退役，仅留Git历史及历史恢复包，不再是当前视觉/学习基准。详见A/REFERENCE-CHANGE-20261212.md。

B来自NSS-development-checkpoint-0.6.15.zip，包SHA256 f96c71c70f630d8960fb680146b91545d9748f26d9865724229dc5cc7fa099de，保持原哈希；独立原始上传位置链仍未核验。

C/D/E来自NSS_CDE_original_reference_assets.zip，包SHA256 5685cd06551b6bf1d446dbc05e4ae58a47a2392134ee13aea4c890cc01bb3054；原上传名按包记录分别image(2).webp、image(3).webp、image(4).webp。不得由其他同名图片推断身份。

完整五图包NSS-ABCDE-ORIGINAL-REFERENCES-COMPLETE-20261212.zip：684702字节，SHA256 575f8d5fd946a5b9132595ca2765997eed6bf000107c3d4bb9cb62117d91d740，CRC通过。该包是旧五图历史快照，含已退役A，不再代表当前完整ABCDE集合；当前A须从本仓库references/originals/A取得，B–E与旧包相同。

机器清单为originals/MANIFEST.json，固定身份锁为../governance/BASELINE-IDENTITIES.json。改名、换图或扩充基准需独立用户批准及可追溯变更，不得仅改清单使检查通过。一次生成绑定一张图；唯一图像基准、形态与咬合等验收见../governance/VISUAL-ACCEPTANCE.md。目标70–80%以上为用户感知裁定，机器分数不代表通过。
