# SPONGE 上机教程大纲

## 课程目标

学员将使用 SPONGE 完成从建模、输入导出、运行到分析的完整链路。

## 模块 0：课前准备

- SPONGE、Xponge 与分析工具的职责边界。
- SPONGE Conda 包、可执行文件和 PATH。
- 输入文件、restart、`mdout`、轨迹与 box 文件。
- 随机种子、版本锁定和结果可复现性。

## 模块 1：从零安装 SPONGE 环境

1. 检查操作系统、内存和磁盘。
2. 在 Linux、macOS 或 Windows CMD 中安装 Pixi；三种系统均可使用 SPONGE 国内镜像提供的安装脚本。
3. 按硬件选择 `sponge-cuda13`、`sponge-cuda12`、`sponge-cpu` 或 `sponge-cpu-mpi`。
4. 从 `conda.spongemm.cn` 安装预编译 SPONGE 包并检查可执行文件。
5. 在教程仓库安装 Xponge、JupyterLab、NumPy、SciPy、pandas、Matplotlib、seaborn 和 MDAnalysis。
6. 运行环境检查和最小 smoke test。

## 模块 2：显式溶剂化丙氨酸十二肽

### 2.1 Xponge 建模

- 构建 `NALA + ALA*10 + CALA`，共 12 个丙氨酸残基。
- 使用 AMBER ff19SB 和 TIP3P，与二肽教程共用一个蛋白力场家族。
- 添加显式水盒，检查原子数、残基数、电荷和盒子尺寸。
- 导出 PDB 和 SPONGE raw 输入。

### 2.2 标准 MD 流程

- 能量最小化。
- NVT 升温。
- NPT 密度平衡。
- 无约束 production MD。
- restart 与续算。

### 2.3 基础分析

- 温度、压力、密度和能量。
- PBC 与 whole-molecule 处理。
- RMSD、RMSF、回转半径、端到端距离。
- Ramachandran 分布与构象变化。

## 模块 3：丙氨酸二肽公共体系

- 构建 `ACE-ALA-NME`，使用 AMBER ff19SB。
- 定义φ：`4 6 8 14`，ψ：`6 8 14 16`。
- 独立用 Python 验证 SPONGE 输出的二面角。
- 说明 `[-π, π)` 周期边界。

## 模块 4：Normal MD

- 不施加偏置，仅输出φ/ψ。
- 绘制时间序列、Ramachandran 图和二维占据直方图。
- 从 `-kBT ln P` 构造教学性自由能面。
- 识别未跨越势垒与未收敛的情形。

## 模块 5：标准 Metadynamics

- 二维φ/ψ周期 CV 网格。
- Gaussian height、sigma 和更新间隔。
- `sink = 0`，明确区别于 SinkMeta。
- hills、bias restart、续算与自由能诊断。
- 网格边界、周期性、分块稳定性与重加权风险。

## 模块 6：Umbrella Sampling

### 课堂主线：一维ψ PMF

- 生成周期伞形窗口。
- 每个窗口先平衡再采样。
- 检查相邻窗口直方图重叠。
- 用 WHAM 重建周期 PMF。

### 进阶：二维φ/ψ 伞形网格

- 批量生成二维窗口。
- 失败窗口检测与续算。
- 二维 WHAM/MBAR 与计算成本。

## 模块 7：统一比较

- 展示 `mdout.txt`、`mdcrd.dat` 和 MetaD 网格的 Python 解析代码。
- 展示 `Xponge.analysis.wham.WHAM` 的实际调用。
- 统一体系、力场、温度、CV 和分箱协议。
- 比较采样覆盖、盆地位置、相对自由能和不确定性。
- 对比 normal MD 的时间收敛、MetaD 的 bias/覆盖稳定性和 Umbrella 的窗口重叠。
- 明确短程课堂输出不是生产级收敛结果。

## 模块 8：练习与验收

- 改变水盒尺寸，比较 Ala12 原子数和运行速度。
- 改变 Umbrella 窗口间隔或力常数，观察重叠。
- 改变 MetaD sigma、hill height 和更新间隔，评估覆盖与边界效应。
- 对两个独立随机种子的结果进行误差讨论。
