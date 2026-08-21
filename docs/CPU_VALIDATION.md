# CPU-only 验收记录

本文记录早期预编译 `sponge-cpu` 包的最低设备验收，不是当前讲义的安装步骤。当前教程从官方 SPONGE 源码构建，见 `docs/SPONGE_INSTALL.md`。

## 2026-08-21 Linux x86_64

验收对象是本仓库 `pixi.lock` 解决得到的全新环境，不是系统 Python 或 CUDA SPONGE。

### 环境

- SPONGE: `sponge-cpu 2.0.0_alpha`
- Xponge: `1.7.1`
- Python: `3.12.13`
- NumPy: `1.26.4`
- MDAnalysis: `2.10.0`
- 环境大小：约 2.9 GiB
- `ldd` CPU gate: passed; no `libcuda` or `libcudart`
- missing shared libraries: none

### 体系构建

- `ACE-ALA-NME`: 22 atoms, 3 residues
- Ala12 smoke water box: 2010 atoms, 641 residues, 5 A solvent padding

### SPONGE 运行

| case | steps | result | observed wall time |
|---|---:|---|---:|
| Ala12 explicit TIP3P NVT | 2 | pass | 0.06-0.09 s |
| ALAD normal MD | 5 | pass | 0.04-0.06 s |
| ALAD psi umbrella | 5 | pass | 0.03-0.05 s |
| ALAD 2D standard MetaD | 1000 | pass | measured again after valid-box fix |

新增完整链验收：

- Ala12 `minimization -> NVT -> NPT -> production`：4/4 stages passed。
- 周期 psi Umbrella：4/4 CPU windows passed。
- Xponge WHAM 接口：passed；smoke 的有限 PMF 比例为 0，按预期标记为未收敛而不是科学结果。

早期 observational 数据已证明 Ala12 60 ps NPT 和 ALAD 10-200 ps 采样不足，不再作为主结果。延长实测如下：

| case | simulated time | backend/wall time | observed result |
|---|---:|---:|---|
| Ala12 staged heating | 50 ps | CUDA, 14.5 s total | 100/200/300 K targets reached |
| Ala12 NPT equilibration | 200 ps | CUDA, 38.0 s | density enters stable region |
| Ala12 NPT production | 500 ps | CUDA, 96.1 s | density 1.0618 g/cm3, T 301.07 K |
| ALAD shared equilibration | 100 ps | CUDA, 19.6 s | common restart |
| ALAD normal MD | 2 ns | CUDA, 397.4 s | 36x36 coverage 14.1% |
| ALAD standard MetaD | 2 ns | CUDA, 482.6 s | coverage 86.4%, 4001 hill records |
| ALAD Umbrella | 24 x 500 ps | CPU OMP=1, 372 s total | overlap mean 0.459, WHAM 100% finite |

CUDA 测试使用 RTX 4090 和源码 CUDA13 构建。MetaD 必须使用有效 60 A 周期盒；`pbc=false` + 999 A sentinel 会使当前 SPONGE 2.0 二面角 CV 输出 `****`、bias 保持为零。Umbrella 改用核心周期二面角势，中心跟随平均绝对偏差 0.166 rad，Xponge WHAM PMF 范围约 0-6.36 kcal/mol。个别邻窗重叠约 0.20，尚需分块和独立重复。

不同机器的耗时会变化，验收判据是返回码、`mdout` 产生与 CPU 链接检查，不是上表的绝对时间。

### 自动化检查

- `pytest`: 10 passed
- `00_environment.ipynb`: top-to-bottom pass
- `01_ala12_explicit_solvent.ipynb`: top-to-bottom pass
- `02_alad_sampling.ipynb`: top-to-bottom pass
- `03_umbrella_wham.ipynb`: top-to-bottom pass
- `04_analysis_and_comparison.ipynb`: top-to-bottom pass
- `05_observational_results.ipynb`: top-to-bottom pass

### 安装时发现并锁定的兼容性

1. Xponge 1.7.1 要求 NumPy `<2`；仓库锁定 NumPy 1.26.x。
2. `sponge-cpu 2.0.0_alpha` 要求 MKL 2025 `.so.2` SONAME；仓库锁定 MKL `<2026`。
3. 非周期 ALAD 需要 999 A sentinel box；MetaD/打印 CV 的运行副本改为 60 A 有效周期盒。
4. 非周期模式的二面角 CV 可显示为 `****`；Umbrella 不依赖该 CV，分析从 `mdcrd.dat` 独立复算 psi 后再交给 Xponge WHAM。

### 科学性声明

Smoke 只验证输入链。延长运行支持“热力学准稳定”和“MetaD 显著增加覆盖”的观察，但单种子仍不是 Ala12 构象平衡或 ALAD 自由能严格收敛证据。
