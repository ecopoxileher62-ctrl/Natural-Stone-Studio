# G4-13 交接

Codex / Codex Desktop Windows / 01a28436-2ed9-7bc3-9884-557d52154e99。Issue #95，草稿 PR #102，分支 workbuddy/g4-stock-size-seam-20261219。基线 f9a57a36ba57c2e0443867c6b3955c8270aca1ab。候选以 GitHub PR head 为准。

固定几何回放和真实桌面 DXF 对照证明，B 120㎡的共享节点调整消除了 3 处分缝偏差。仍剩 174 处，需处理邻缝有效边和初始划分给曲线预留的空间。先按 B1800-final 内的 geometry.json 回放第一个纯直线或低弯幅偏差，给相关石板与相邻缝联合预留转弯空间。不能放宽 5–8 边、物理毫米宽度、节点及曲率阈值。曲线带孔和直线带孔已各完成一次原生 DXF 围合回读及一致性检查，其他类型组合单独验证。

多荒料采用 120㎡固定 CAD、请求种子 43，原图由程序登记。对面积分位与参考图的差异，不能把 P/M/S 面积通过当作分布已完全一致。最大板由登记原图轮廓的精确旋转裁切极限定目标，但部分实际板仍达不到该目标。诊断记录每个样本的余量，不把能放进荒料当作贴极限。

回归环境 Python 3.12.10、NumPy 2.2.6、Shapely 2.1.2、SciPy 1.15.3、ezdxf 1.4.5、PySide6 6.12.1。根目录运行 python -m pytest tests/ -q。执行 REVIEW102/run-matrix.ps1 传入 B/runs/742fe9697ae64111a3b95ef44b756836/1/source.dxf 与新目录，可复现批次。用本目录 summarize.py 输出实测表。证据包括验收失败样本和中止的高耗时尝试。G5 暂停，未发布试用包、未放行施工。

状态及结果见 README.md 和 results-summary.json。检查点后 Codex 释放单一源码写入权，后续端先核对 #102 再登记。回滚使用逐提交 revert。
