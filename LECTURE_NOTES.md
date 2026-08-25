# SPONGE 与 Xponge 上机讲义

本教程使用两个体系：

- 显式 TIP3P 水中的丙氨酸十二肽，AMBER ff19SB
- 真空 `ACE–ALA–NME` 丙氨酸二肽，AMBER ff19SB。

## 课程安排

课上完成环境配置、体系构建、短轨迹模拟和分析流程：

| 内容 | 课堂参数 | 命令 | 主要输出 |
|---|---|---|---|
| 环境检查 | SPONGE、Xponge 1.7.1、绘图环境 | `pixi run check-env` | 环境检查报告 |
| 构建体系 | Ala12 显式水；真空丙氨酸二肽 | `pixi run build-systems` | `data/generated/` |
| Ala12 平衡 | 5000 步最小化；50 ps NVT；100 ps NPT | `pixi run ala12-teaching` | 温度、势能、密度和压力 |
| Ala12 分析 | teaching 轨迹 | `pixi run analyze-ala12-teaching` | 热力学图和 JSON 摘要 |
| 二肽采样 | 100 ps 公共平衡；200 ps Normal MD；200 ps MetaD | `pixi run alad-teaching` | φ/ψ 采样和 MetaD 偏置 |
| 二肽分析 | Normal MD、MetaD | `pixi run analyze-alad-teaching` | 采样分布和 MetaD 面 |
| Umbrella | 24 × 50 ps | `pixi run umbrella-teaching` | 24 个窗口轨迹 |
| Umbrella/WHAM 分析 | teaching 窗口 | `pixi run analyze-umbrella-teaching` | 窗口重叠和一维 PMF |
| 方法比较 | 三个分析结果 | `pixi run compare-alad-teaching` | `results/figures/alad_teaching_sampling_comparison.png` |

课堂只运行 `teaching` 短模拟。感兴趣的同学可在课后完成 `production` 实际全量模拟，并检查结果对模拟长度的依赖：

| 内容 | 课后参数 | 命令 | 检查项 |
|---|---|---|---|
| Ala12 全量平衡 | 50 ps NVT；500 ps NPT | `pixi run ala12-production` | 分块温度、密度、势能和压力 |
| Ala12 分析 | production 轨迹 | `pixi run analyze-ala12-production` | 热力学图和 JSON 摘要 |
| 二肽全量轨迹 | 2 ns Normal MD；2 ns MetaD | `pixi run alad-production` | φ/ψ 覆盖、跨区事件和分块差异 |
| 二肽分析 | production Normal MD、MetaD | `pixi run analyze-alad-production` | 采样分布和 MetaD 面 |
| Umbrella 全量窗口 | 24 × 500 ps | `pixi run umbrella-production` | 相邻窗口重叠、分块 PMF |
| Umbrella/WHAM 分析 | production 窗口 | `pixi run analyze-umbrella-production` | 重叠和 PMF |
| 全量结果比较 | 三个分析结果 | `pixi run compare-alad-production` | teaching/production 图形差异 |

课后报告应说明平衡区间、丢弃帧、窗口重叠和分块结果。可增加独立随机种子。`production` 表示本教程的实际全量参数，不自动代表折叠或自由能已经收敛。

`extensions/si_edip/` 中的硅晶体 NVT、RDF、键角分布和空位迁移分析作为课后拓展，简要说明见讲义末尾。

克隆或复制教程仓库后，进入仓库根目录：

```bash
cd SPONGE-hands-on-tutorial
```

运行脚本会重建对应的 `runs/<case>` 目录。需要保留旧结果时，先复制该目录。

三个模拟任务默认实时显示 SPONGE 命令行输出，并在阶段或窗口开始时打印标题。批处理时可直接运行对应 Python 脚本并传入 `--no-stream-output`。

# 第一部分　环境配置

## 1.1 安装 Pixi

Linux 与 macOS：

```bash
curl -fsSL https://conda.spongemm.cn/pixi/install.sh | sh
```

安装后重新打开终端，或按当前 shell 加载配置：

```bash
source ~/.bashrc    # Linux bash
source ~/.zshrc     # macOS 默认 zsh
pixi --version
```

Windows 使用原生 CMD，不使用 WSL：

```bat
powershell -ExecutionPolicy ByPass -c "irm https://conda.spongemm.cn/pixi/install.ps1 | iex"
```

关闭并重新打开 CMD，检查版本：

```bat
pixi --version
```

## 1.2 选择 SPONGE 二进制包

| 包 | 硬件 | 平台 |
|---|---|---|
| `sponge-cuda13` | NVIDIA GPU，驱动 ≥ 570 | Linux x86_64、Windows x64 |
| `sponge-cuda12` | NVIDIA GPU，驱动 ≥ 525 | Linux x86_64、Windows x64 |
| `sponge-cpu` | CPU | Linux x86_64/aarch64、Windows x64、macOS ARM64 |
| `sponge-cpu-mpi` | CPU + MPI | Linux x86_64/aarch64 |

有可用 NVIDIA GPU 时优先使用 CUDA 包。Linux 可用 `nvidia-smi` 查看驱动版本。没有可用 GPU 时使用 `sponge-cpu`。

当前预编译包不包含 HIP/海光 DCU。这些平台按官方 Build Guide 从源码构建，不属于课堂主线。

## 1.3 安装 SPONGE

Linux NVIDIA GPU、驱动不低于 570：

```bash
pixi global install \
  --channel https://conda.spongemm.cn \
  --channel conda-forge \
  sponge-cuda13
SPONGE -v
```

驱动不低于 525 但低于 570 时使用 `sponge-cuda12`。Linux CPU 和 macOS ARM64：

```bash
pixi global install \
  --channel https://conda.spongemm.cn \
  --channel conda-forge \
  sponge-cpu
SPONGE -v
```

Windows CMD：

```bat
pixi global install --channel https://conda.spongemm.cn --channel conda-forge sponge-cuda13
SPONGE -v
```

Windows CPU 将最后一个参数改为 `sponge-cpu`。安装过程下载预编译 Conda 包，不调用 CMake、CUDA 编译器或 MSVC。

## 1.4 安装教程环境

```bash
git clone https://github.com/yuhaosimba/SPONGE-tutorial-summerschool.git SPONGE-hands-on-tutorial
cd SPONGE-hands-on-tutorial
pixi install
pixi run check-env
```

教程 Pixi 环境安装 Xponge 1.7.1、Python 和绘图工具。SPONGE 已由全局 Pixi 环境暴露到 PATH，后续任务直接执行 `SPONGE`，无需设置 `SPONGE_BIN`。

源码构建见官方 [Build Guide](https://github.com/SPONGEMM/SPONGE/blob/master/docs/build-guide.md)。

## 1.5 软件源

仓库已在 `pixi.toml` 中设置：

```toml
channels = ["conda-forge"]

[pypi-options]
index-url = "https://pypi.org/simple"
```

Linux、macOS 和 Windows 均可使用 `conda.spongemm.cn` 提供的 Pixi 安装脚本和 SPONGE Conda 包。教程仓库的 Python Conda 依赖使用 conda-forge，Xponge 使用官方 PyPI；不要为 `pip` 或 PyPI 设置国内镜像。

## 1.6 检查环境

运行：

```bash
pixi run check-env
pixi run build-systems
pixi run validate-all
```

检查 JSON 中的缺失动态库和运行探针。`validate-all` 检查环境、配置、讲义和分析代码，不启动完整模拟。

## 1.7 仓库目录

```text
inputs/           各任务实际使用的 SPONGE mdin 和 CV 输入
data/generated/   Xponge 导出的体系
runs/             运行输入副本和原始输出
results/figures/  图片
scripts/          建模、运行和分析脚本
tests/            测试
```

# 第二部分　丙氨酸十二肽基础模拟

## 2.1 体系

肽链为：

```text
NALA + ALA × 10 + CALA
```

设置：

- 12 个丙氨酸残基
- AMBER ff19SB
- 带电 N/C 端
- TIP3P 显式水
- 水层厚度 10 Å。

## 2.2 用 Xponge 构建体系

```bash
pixi run build-systems
```

脚本中的主要代码：

```python
import Xponge
import Xponge.forcefield.amber.ff19sb
import Xponge.forcefield.amber.tip3p

ala12 = Xponge.get_peptide_from_sequence("AAAAAAAAAAAA")
wat = Xponge.ResidueType.get_type("WAT")
ala12 = Xponge.add_solvent_box(ala12, wat, 10.0)
Xponge.save_pdb(ala12, "ALA12.pdb")
Xponge.save_sponge_input(ala12, "ALA12", dirname="data/generated/ala12")
```

查看构建结果：

```bash
pixi run python -c "import json,pathlib; s=json.loads(pathlib.Path('data/generated/system-summary.json').read_text()); print(json.dumps(s['ala12'],indent=2,ensure_ascii=False)); print('padding =',s['ala12_padding_angstrom'],'angstrom')"
pixi run python -c "import pathlib; print('\n'.join(str(p) for p in sorted(pathlib.Path('data/generated/ala12').glob('ALA12*'))))"
```

当前锁定环境生成 6411 个原子和 2108 个残基，其中有 2096 个 TIP3P 水分子。检查以下文件：

```text
ALA12_coordinate.txt
ALA12_mass.txt
ALA12_charge.txt
ALA12_LJ.txt
ALA12_bond.txt
ALA12_angle.txt
ALA12_dihedral.txt
ALA12_exclude.txt
ALA12.pdb
```

## 2.3 模拟阶段

| 阶段 | mode | 步数 | dt | 时间 | 温度/压力 |
|---|---:|---:|---:|---:|---|
| `00_minimize` | minimization | 5000 | — | — | — |
| `01_nvt_heat` | NVT | 50000 | 1 fs | 50 ps | 300 K |
| `02_npt` | NPT | 50000 | 2 fs | 100 ps | 300 K、1 bar |

课堂输入文件位于 `inputs/ala12/teaching/`，实际全量模拟输入位于 `inputs/ala12/production/`。

## 2.4 最小化 mdin

`00_minimize.spg.toml`：

```toml
md_name = "Ala12 minimization"
mode = "minimization"
step_limit = 5000
default_in_file_prefix = "ALA12"
print_zeroth_frame = true

[write.interval]
information = 500
mdout = 500
restart = 1000
```

输出的 `restart_coordinate.txt` 传给 NVT。

## 2.5 NVT mdin

最小化后直接进行目标温度为 300 K 的 NVT：

```toml
md_name = "Ala12 direct NVT heating to 300 K"
mode = "nvt"
step_limit = 50000
dt = 0.001

default_in_file_prefix = "ALA12"
coordinate_in_file = "start_coordinate.txt"
velocity_in_file = "start_velocity.txt"

target_temperature = 300.0
print_zeroth_frame = true

[constrain]
mode = "SHAKE"

[thermostat]
mode = "middle_langevin"

[write.interval]
information = 500
mdout = 500
trajectory = 1000
restart = 1000
```

`dt = 0.001 ps`，即 1 fs；总时间为 50 ps。恒温器目标温度从该阶段开始设为 300 K，不再设置 100 K 和 200 K 中间阶段。SHAKE 用于约束含氢高频键。

## 2.6 NPT mdin

课堂任务使用一个 50000 步的 NPT 阶段：

```toml
md_name = "Ala12 NPT"
mode = "npt"
step_limit = 50000
dt = 0.002

default_in_file_prefix = "ALA12"
coordinate_in_file = "start_coordinate.txt"
velocity_in_file = "start_velocity.txt"

target_temperature = 300.0
target_pressure = 1.0
print_zeroth_frame = true

[constrain]
mode = "SHAKE"

[thermostat]
mode = "middle_langevin"

[barostat]
mode = "andersen_barostat"

[write.interval]
information = 500
mdout = 500
trajectory = 1000
restart = 1000
```

`dt = 0.002 ps`，50000 步对应 100 ps。`inputs/ala12/production/02_npt.spg.toml` 使用 250000 步（500 ps）。延长到 10 ns 时，将 `step_limit` 设为 `5000000`。

## 2.7 运行三个阶段

```bash
pixi run ala12-teaching
```

该任务会构建 10 Å 水盒并依次运行三个阶段。SPONGE 由第一部分安装的 Conda 包提供。

每个阶段实际执行：

```bash
SPONGE -mdin mdin.spg.toml
```

运行器把上一阶段的 restart 复制为下一阶段的输入：

```text
restart_coordinate.txt → start_coordinate.txt
restart_velocity.txt   → start_velocity.txt
```

检查报告：

```bash
pixi run python -c "import json,pathlib; r=json.loads(pathlib.Path('runs/ala12-teaching/report.json').read_text()); print('all_passed =',r['all_passed']); [print(x['stage'],x['passed'],x['wall_seconds']) for x in r['stages']]"
```

## 2.8 输出文件

每个阶段目录包含：

```text
mdin.spg.toml          本次输入
mdout.txt              热力学量
mdinfo.txt             运行状态
mdcrd.dat              float32 坐标轨迹
mdbox.txt              盒子轨迹
restart_coordinate.txt 续算坐标
restart_velocity.txt   续算速度
```

总报告位于 `runs/ala12-teaching/report.json`。

课后运行实际全量模拟：

```bash
pixi run ala12-production
```

## 2.9 热力学曲线

课堂模拟完成后运行：

```bash
pixi run analyze-ala12-teaching
```

该任务读取 `runs/ala12-teaching/`，生成 `results/figures/ala12_teaching_thermodynamics.png` 和 `results/ala12-teaching-summary.json`。

仓库包含由 `production` 档生成的热力学图：

```text
results/figures/ala12_production_thermodynamics.png
```

全量模拟结果：

![Ala12 NVT 和 NPT 热力学曲线](results/figures/ala12_production_thermodynamics.png)

production 轨迹的分析命令为：

```bash
pixi run analyze-ala12-production
```

该图来自 `production` 档的 10 Å TIP3P 水层体系：50 ps NVT 和 500 ps NPT。图中给出温度、势能、密度和压力，不作为折叠平衡结论。

检查温度、势能、密度和压力。压力使用时间平均，不使用单帧值。密度或势能仍有持续漂移时，延长 NPT 平衡。

## 2.10 热力学分析脚本

使用 `Xponge.analysis.MdoutReader` 读取 `mdout.txt`：

```python
from Xponge.analysis import MdoutReader

nvt = MdoutReader("runs/ala12-teaching/01_nvt_heat/mdout.txt")
npt = MdoutReader("runs/ala12-teaching/02_npt/mdout.txt")
```

各列可按表头名称读取：

```python
temperature = nvt.temperature
potential = npt.potential
density = npt.density
pressure = npt.pressure
```

`scripts/analysis.py` 在 `MdoutReader` 外封装了一层 DataFrame。完整作图和分块统计位于 `scripts/analyze_ala12.py`。

## 2.11 折叠分析

生产轨迹可分析：

- 主链 RMSD
- 回转半径 `Rg`
- N/C 端到端距离
- 每残基 RMSF
- 主链氢键
- 各残基 φ/ψ
- 构象聚类。

显式水轨迹先进行 PBC whole-molecule 处理，再对齐肽链。课堂任务的 100 ps NPT 用于练习平衡和分析流程；参考任务的 500 ps 通常也只覆盖早期松弛。折叠分析需要更长轨迹和独立随机种子。

# 第三部分　丙氨酸二肽增强采样

## 3.1 体系和 CV

体系为 `ACE–ALA–NME`：

- 22 个原子
- AMBER ff19SB
- 无显式水
- 未启用 GB 或 PB
- 真空模拟。

构建体系：

```bash
pixi run build-systems
```

φ/ψ 使用零基原子索引：

```text
φ = 4 6 8 14
ψ = 6 8 14 16
```

`inputs/alad/cv-normal.toml`：

```toml
[print]
CV = ["phi_cv", "psi_cv"]

[phi_cv]
CV_type = "dihedral"
atom = [4, 6, 8, 14]

[psi_cv]
CV_type = "dihedral"
atom = [6, 8, 14, 16]
```

角度范围为 `[-π, π)`，周期为 `2π`。

Normal MD 和 MetaD 使用 60 Å 周期空盒及 8 Å cutoff。当前 SPONGE 2.0 在非周期模式下可能无法输出二面角 CV。60 Å 空盒不是溶剂模型。

## 3.2 Normal MD 和 MetaD 的公共设置

两种方法共享 100 ps NVT 平衡。生产阶段从同一份坐标和速度开始。

| 运行 | teaching | production | dt | CV 文件 |
|---|---:|---:|---:|---|
| 公共平衡 | 100000 步（100 ps） | 100000 步（100 ps） | 1 fs | `cv-normal.toml` |
| Normal MD | 200000 步（200 ps） | 2000000 步（2 ns） | 1 fs | `cv-normal.toml` |
| MetaD | 200000 步（200 ps） | 2000000 步（2 ns） | 1 fs | `cv-meta.toml` |

课堂 Normal MD 输入为 `inputs/alad/teaching/01_normal.spg.toml`：

```toml
md_name = "ALAD normal MD"
mode = "nvt"
pbc = true
step_limit = 200000
dt = 0.001
cutoff = 8.0
default_in_file_prefix = "ALAD"
coordinate_in_file = "start_coordinate.txt"
velocity_in_file = "start_velocity.txt"
target_temperature = 300.0
cv_in_file = "cv.toml"
print_zeroth_frame = true
dont_check_input = true

[constrain]
mode = "SHAKE"

[thermostat]
mode = "middle_langevin"
tau = 0.1
seed = 2026

[neighbor_list]
refresh_interval = 20

[write.interval]
information = 100
mdout = 100
trajectory = 100
restart = 100000
```

公共平衡使用 `00_equilibration.spg.toml`，从 Xponge 坐标启动，因此不写 `coordinate_in_file` 和 `velocity_in_file`。MetaD 使用 `02_metad.spg.toml`。production 的完整输入位于 `inputs/alad/production/`。

## 3.3 Normal MD

Normal MD 不添加偏置。`analyze-alad` 从 `mdcrd.dat` 独立计算 φ/ψ，并保存：

```text
runs/alad-production/normal-md/phi-psi-from-trajectory.txt
```

采样充分时，可从无偏占据概率计算：

```text
F(φ,ψ) = -kBT ln P(φ,ψ) + C
```

零计数 bin 保留为空值，不直接取对数。

## 3.4 标准 MetaD

`inputs/alad/cv-meta.toml`：

```toml
[meta]
Ndim = 2
CV = ["phi_cv", "psi_cv"]
CV_minimal = [-3.1415927, -3.1415927]
CV_maximum = [3.1415927, 3.1415927]
CV_period = [6.2831853, 6.2831853]
CV_grid = [80, 80]
CV_sigma = [0.25, 0.25]
height = 0.25
potential_update_interval = 500
sink = 0

[print]
CV = ["phi_cv", "psi_cv"]

[phi_cv]
CV_type = "dihedral"
atom = [4, 6, 8, 14]

[psi_cv]
CV_type = "dihedral"
atom = [6, 8, 14, 16]
```

主要参数：

| 参数 | 值 | 单位/含义 |
|---|---:|---|
| `CV_grid` | 80 × 80 | 周期二维网格 |
| `CV_sigma` | 0.25、0.25 | rad |
| `height` | 0.25 | kcal/mol |
| `potential_update_interval` | 500 | 步 |
| `sink` | 0 | 标准 MetaD |

运行 Normal MD 和 MetaD：

```bash
pixi run alad-teaching
```

输出目录：

```text
runs/alad-teaching/equilibration/
runs/alad-teaching/normal-md/
runs/alad-teaching/meta/
```

课后延长轨迹：

```bash
pixi run alad-production
```

MetaD 主要输出：

```text
myhill.log                    hill 中心和高度
Meta_Potential.txt            最终 80×80 累积偏置
phi-psi-from-trajectory.txt   由 analyze-alad 生成的 φ/ψ
mdout.txt                     能量、bias 和 CV
```

分析 Normal MD 和 MetaD：

```bash
pixi run analyze-alad-teaching
```

输出：

```text
results/figures/alad_teaching_sampling.png
results/figures/alad_teaching_free_energy_comparison.png
results/alad-teaching-summary.json
```

production 使用 `pixi run analyze-alad-production`，参考图为 `results/figures/alad_production_free_energy_comparison.png`。

左图由 Normal MD 的二维占据概率计算：

```text
F_NMD(φ,ψ) = -kBT ln P(φ,ψ) + C
```

右图由 MetaD 最终累积偏置计算：

```text
F_MetaD(φ,ψ) ≈ -Vbias(φ,ψ) + C
```

两张图的最低值平移到 0 kcal/mol，使用相同的色标和数值范围。Normal MD 的未采样区域留白；MetaD 结果尚未重加权。当前数据是 2 ns 单次运行，两个面都只用于诊断采样，不作为已收敛的自由能面。

深色表示低相对自由能，浅色表示高相对自由能。`Meta_Potential.txt` 读取为 `[psi, phi]` 网格；横轴为 φ，纵轴为 ψ。

## 3.5 周期 Umbrella Sampling

Umbrella 偏置 ψ。窗口势为：

```text
U_bias(ψ) = 2w[1 - cos(ψ - ψ0)]
```

中心附近为：

```text
U_bias(ψ) ≈ w(ψ - ψ0)^2
```

两档设置：

| 项目 | teaching | production |
|---|---:|---:|
| 窗口数 | 24 | 24 |
| 中心范围 | `[-π, π)` | `[-π, π)` |
| 每窗步数 | 50000 | 500000 |
| 每窗时间 | 50 ps | 500 ps |
| `dt` | 1 fs | 1 fs |
| `w` | 10 kcal/mol | 10 kcal/mol |
| burn-in | 20% | 20% |
| WHAM bins | 72 | 72 |

运行器复制 `ALAD_dihedral.txt`，在每个运行副本中加入周期二面角势。原始 Xponge 拓扑不变。

production 每个窗口使用 `inputs/alad/production/03_umbrella.spg.toml`：

```toml
md_name = "ALAD periodic psi umbrella"
mode = "nvt"
pbc = false
step_limit = 500000
dt = 0.001
cutoff = 999.0
default_in_file_prefix = "ALAD"
target_temperature = 300.0
print_zeroth_frame = true

[constrain]
mode = "SHAKE"

[thermostat]
mode = "middle_langevin"
seed = 2026

[neighbor_list]
refresh_interval = 999999999

[write.interval]
information = 500
mdout = 500
trajectory = 500
restart = 500000
```

课堂窗口使用 `inputs/alad/teaching/03_umbrella.spg.toml`，其中 `step_limit = 50000`、输出间隔为 100 步。运行脚本将各窗口种子设置为 `2026 + 窗口编号`。非周期真空计算使用 999 Å sentinel box。Umbrella 不读取 `cv.toml`；φ/ψ 由分析脚本从 `mdcrd.dat` 轨迹重新计算。

课堂运行 Umbrella：

```bash
pixi run umbrella-teaching
```

该任务只运行 SPONGE，不计算二面角或 WHAM。

输出：

```text
runs/umbrella-teaching/window-00/ ... window-23/
runs/umbrella-teaching/report.json
```

窗口完成后运行分析：

```bash
pixi run analyze-umbrella-teaching
```

分析脚本从 `mdcrd.dat` 计算 φ/ψ，丢弃前 20%，调用 `Xponge.analysis.wham.WHAM`，并生成：

```text
runs/umbrella-teaching/wham.dat
results/figures/umbrella_teaching_analysis.png
results/umbrella-teaching-summary.json
```

课后延长每个窗口：

```bash
pixi run umbrella-production
pixi run analyze-umbrella-production
```

查看窗口状态和重叠：

```bash
pixi run python -c "import json,pathlib; r=json.loads(pathlib.Path('results/umbrella-teaching-summary.json').read_text()); print('overlap =',r['umbrella_overlap_min_mean_max']); print('WHAM finite fraction =',r['wham_finite_fraction'])"
```

检查相邻窗口、`+π/-π` 首尾窗口和各窗口中心跟随情况。弱重叠区域需要补窗或调整 `w`。

## 3.6 作图和数据处理

三个 teaching 分析任务完成后运行：

```bash
pixi run compare-alad-teaching
```

输出：

```text
results/figures/alad_teaching_sampling_comparison.png
```

![丙氨酸二肽教学档的采样、MetaD 诊断面和 WHAM PMF](results/figures/alad_teaching_sampling_comparison.png)

该图使用 200 ps Normal MD、200 ps MetaD 和 24 × 50 ps Umbrella。Normal MD 只覆盖局部构象区；MetaD 扩大了 φ/ψ 覆盖。WHAM 曲线用于课堂演示，不作为收敛 PMF。

三个 production 分析任务完成后运行：

```bash
pixi run compare-alad-production
```

输出：

```text
results/figures/alad_production_sampling_comparison.png
```

全量模拟结果：

![丙氨酸二肽三种方法的采样、MetaD 二维面和 WHAM PMF](results/figures/alad_production_sampling_comparison.png)

上排依次为 Normal MD、MetaD 和 Umbrella 的 φ/ψ 采样点。下排为 MetaD 的 `-Vbias` Ramachandran 诊断面、Umbrella 窗口 ψ 分布和 Xponge WHAM 得到的一维 ψ PMF。Umbrella 点的颜色表示窗口中心 ψ0。Ramachandran 面中深色为低相对自由能，浅色为高相对自由能。

Normal MD 占据自由能与 MetaD 二维诊断面可单独对比：

![丙氨酸二肽 Normal MD 与 MetaD 二维诊断面](results/figures/alad_production_free_energy_comparison.png)

以上结果来自 2 ns Normal MD、2 ns 标准 MetaD 和 24 × 500 ps Umbrella。`-Vbias` 尚未重加权，只作为当前采样长度下的诊断面；WHAM 曲线也需要通过延长窗口、分块和独立重复检查收敛。

三种数据的处理方式：

| 方法 | 原始数据 | 分析 |
|---|---|---|
| Normal MD | 无偏 φ/ψ | 占据概率或 KDE |
| MetaD | 时间依赖偏置 | bias 重建或重加权 |
| Umbrella | 固定窗口偏置 | WHAM 或 MBAR |

当前分析的职责边界：

| 数据 | 处理方式 |
|---|---|
| `mdout.txt` | `Xponge.analysis.MdoutReader` |
| raw 拓扑、`mdcrd.dat`、`mdbox.txt` | Xponge 的 MDAnalysis reader |
| φ/ψ、RMSD、Rg、RMSF | MDAnalysis，轨迹由 Xponge reader 提供 |
| `Meta_Potential.txt` | `read_metad_bias_grid` 按 `[psi, phi]` 映射 |
| hill 日志 | NumPy 或文本读取 |
| Umbrella PMF | `Xponge.analysis.wham.WHAM` |
| 作图 | Matplotlib |

读取 SPONGE 轨迹并计算二面角：

```python
import numpy as np
import MDAnalysis as mda
import Xponge.analysis.md_analysis  # 注册 SPONGE 拓扑和轨迹格式

case = "runs/alad-production/normal-md"
u = mda.Universe(f"{case}/ALAD_mass.txt", f"{case}/mdcrd.dat",
                 box=[999, 999, 999, 90, 90, 90])
phi_atoms = u.atoms[[4, 6, 8, 14]]
psi_atoms = u.atoms[[6, 8, 14, 16]]
phi = np.radians([phi_atoms.dihedral.value() for _ in u.trajectory])
psi = np.radians([psi_atoms.dihedral.value() for _ in u.trajectory])
```

Umbrella 使用 Xponge WHAM：

```python
import numpy as np
from Xponge.analysis.wham import WHAM

# samples 的形状为 (窗口数, 每窗口采样数)，单位为 rad
cvs = np.asarray(samples)
edges = np.linspace(-np.pi, np.pi, 73)
centers = np.linspace(-np.pi, np.pi, len(samples), endpoint=False)

wham = WHAM(edges, temperature=300.0, weight=10.0,
            references=centers, period=2 * np.pi)
wham.cvs = cvs
wham.sampling_steps = cvs.shape[1]
x, free_energy, f_record = wham.main()
np.savetxt("wham.dat", np.column_stack([x, free_energy]))
```

完整实现位于 `scripts/analyze_umbrella.py`。该脚本通过 Xponge 的 MDAnalysis reader 读取轨迹、计算 ψ，再把各窗口样本交给 Xponge WHAM。`scripts/run_umbrella_windows.py` 只负责运行窗口。

当前 MetaD 为二维 φ/ψ，Umbrella PMF 为一维 ψ。数值比较前，需要把重加权后的 MetaD 分布边缘化到 ψ。

## 3.7 收敛检查

Normal MD：比较时间分块和独立种子，记录构象间往返次数。

MetaD：比较不同累计时间的偏置面，检查周期边界、hill 沉积和 restart 连续性。

Umbrella：比较各窗口时间分块、相邻重叠和首尾重叠，检查 PMF 对补窗和采样长度的稳定性。

## 课后拓展：EDIP 硅体系

硅体系不在课堂运行。感兴趣的同学可使用 Xponge 构建 3 × 3 × 3 金刚石硅超胞，并用 SPONGE/EDIP 完成三项分析。

### 1. 0 K 势能与空位形成能

对完整晶体和单空位体系进行能量最小化，计算完整晶体结合能、未弛豫和弛豫后空位形成能，并与 EDIP 原论文比较。这里的 0 K 能量是经典势能，不包含量子零点振动能。

```bash
pixi run si-0k-run
pixi run si-0k-analysis
```

### 2. NVT 局域结构

在 300、900 和 1200 K 对完整晶体和单空位体系进行定体积 NVT 模拟，分析 Si–Si RDF 和第一配位壳 Si–Si–Si 键角分布。温度、压力和势能只用于平衡与数值稳定性检查。

```bash
pixi run si-nvt-structure-run
pixi run si-nvt-structure-analysis
```

### 3. 高温空位扩散

在 1200、1350 和 1500 K 计算空位 MSD、扩散系数和 Arrhenius 迁移能垒：

```bash
pixi run si-vacancy-diffusion-run
pixi run si-vacancy-diffusion-analysis
```

三张主图为 `si_0k_energy_analysis.png`、`si_nvt_local_structure.png` 和 `si_vacancy_diffusion.png`。每节均有独立的运行脚本和分析脚本，输入参数、计算方法和结果边界见 `extensions/si_edip/README.md`。



## 参考资料

- SPONGE 官方仓库：<https://github.com/SPONGEMM/SPONGE>
- SPONGE 安装：<https://spongemm.cn/en/install/>
- SPONGE 1.4 教程：<https://spongemm.cn/docs/1p4/tutorials/>
- 丙氨酸十二肽教程：<https://spongemm.cn/docs/1p4/tutorials/alanine-folding/>
- 二面角增强采样教程：<https://spongemm.cn/docs/1p4/tutorials/h2o2-dihedral-sampling/>
- Pixi 安装：<https://pixi.sh/latest/installation/>
- Pixi Windows 安装：<https://pixi.sh/latest/installation/>
