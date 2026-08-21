# SPONGE 与 Xponge 上机讲义

本教程使用两个体系：

- 显式 TIP3P 水中的丙氨酸十二肽，AMBER ff19SB
- 真空 `ACE–ALA–NME` 丙氨酸二肽，AMBER ff19SB。

克隆或复制教程仓库后，进入仓库根目录：

```bash
cd SPONGE-hands-on-tutorial
```

运行脚本会重建对应的 `runs/<case>` 目录。需要保留旧结果时，先复制该目录。

# 第一部分　环境配置

## 1.1 安装 Pixi

Linux 与 macOS 均可使用 SPONGE 国内镜像安装 Pixi：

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

本仓库提供原生 `win-64` 环境。

在 CMD 中使用同一国内镜像安装 Pixi：

```bat
powershell -ExecutionPolicy ByPass -c "irm https://conda.spongemm.cn/pixi/install.ps1 | iex"
```

关闭并重新打开 CMD，检查版本：

```bat
pixi --version
```

## 1.2 获取 SPONGE 源码

将 SPONGE 与教程仓库放在同一目录：

```text
workshop/
├── SPONGE/
└── SPONGE-hands-on-tutorial/
```

在该目录中执行：

```bash
git clone https://github.com/SPONGEMM/SPONGE.git
git -C SPONGE rev-parse HEAD
```

保存输出的提交号。SPONGE 2 当前是预发布版本，不能只记录版本名。

Windows CMD 使用相同的 `git clone` 和 `cd` 命令。

## 1.3 选择并编译 SPONGE

| 硬件与平台 | 构建环境 | 说明 |
|---|---|---|
| NVIDIA GPU，驱动不低于 570 | `dev-cuda13` | 推荐 |
| NVIDIA GPU，驱动不低于 525 | `dev-cuda12` | 较旧驱动 |
| AMD GPU 或海光 DCU，Linux | `dev-hip` | 系统需预装 HIP/ROCm |
| CPU | `dev-cpu` | Linux、Windows、macOS ARM64 |
| CPU + MPI | `dev-cpu-mpi` | Linux |

Linux NVIDIA GPU 示例：

```bash
nvidia-smi
cd SPONGE
SPONGE_ENV=dev-cuda13
pixi install -e "$SPONGE_ENV"
pixi run -e "$SPONGE_ENV" configure
pixi run -e "$SPONGE_ENV" compile 4
pixi run -e "$SPONGE_ENV" SPONGE --help
```

驱动只满足 CUDA 12 时，将环境改为 `dev-cuda12`。没有可用 GPU，或在 macOS ARM64 上运行时，使用 CPU 环境：

```bash
cd SPONGE
SPONGE_ENV=dev-cpu
pixi install -e "$SPONGE_ENV"
pixi run -e "$SPONGE_ENV" configure
pixi run -e "$SPONGE_ENV" compile 4
pixi run -e "$SPONGE_ENV" SPONGE --help
```

Windows CMD 示例：

```bat
cd SPONGE
set SPONGE_ENV=dev-cuda13
pixi install -e %SPONGE_ENV%
pixi run -e %SPONGE_ENV% install-msvc
pixi run -e %SPONGE_ENV% configure
pixi run -e %SPONGE_ENV% compile 4
pixi run -e %SPONGE_ENV% SPONGE --help
```

Windows 无 NVIDIA GPU 时将第一条设置命令改为 `set SPONGE_ENV=dev-cpu`。Windows 全程使用原生 CMD。

完整的 CUDA、HIP、CPU、MPI 和故障处理命令见 `docs/SPONGE_INSTALL.md`。

## 1.4 连接教程环境

SPONGE 编译完成后进入同级的教程仓库。Linux 与 macOS：

```bash
cd ../SPONGE-hands-on-tutorial
export SPONGE_BIN="../SPONGE/.pixi/envs/${SPONGE_ENV}/bin/SPONGE"
test -x "$SPONGE_BIN"
pixi install
pixi run check-env
```

Windows CMD：

```bat
cd ..\SPONGE-hands-on-tutorial
set "SPONGE_BIN=..\SPONGE\.pixi\envs\%SPONGE_ENV%\bin\SPONGE.exe"
if not exist "%SPONGE_BIN%" echo SPONGE executable not found
pixi install
pixi run check-env
```

教程仓库的 Pixi 环境安装 Xponge 1.7.1、Python、JupyterLab 和绘图分析工具，不另外安装 SPONGE。后续任务通过 `SPONGE_BIN` 使用刚才编译的引擎。

## 1.5 软件源

仓库已在 `pixi.toml` 中设置：

```toml
channels = [
  "conda-forge",
]

[pypi-options]
index-url = "https://pypi.org/simple"
```

Linux、macOS 和 Windows 均可使用 `conda.spongemm.cn` 提供的 Pixi 安装脚本。教程仓库的 Conda 依赖使用 conda-forge，Xponge 使用官方 PyPI；不要为 `pip` 或 PyPI 设置国内镜像。SPONGE 源码仓库自身的依赖定义以其 `pixi.toml` 为准。

## 1.6 检查环境

设置 `SPONGE_BIN` 后运行：

```bash
pixi run check-env
pixi run build-smoke
pixi run validate-all
```

检查 JSON 中的缺失动态库和运行探针。Smoke test 只检查程序、输入和输出链路。

## 1.7 启动 JupyterLab

```bash
pixi run notebooks
```

Notebook 位于 `notebooks/`。Kernel 使用本仓库的 Pixi Python。

## 1.8 仓库目录

```text
configs/          SPONGE mdin 和 CV 配置
data/generated/   Xponge 导出的体系
runs/             运行输入副本和原始输出
results/figures/  图片
scripts/          建模、运行和分析脚本
notebooks/        上机 notebook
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
pixi run build-teaching
```

脚本中的主要代码：

```python
import Xponge
import Xponge.forcefield.amber.ff19sb
import Xponge.forcefield.amber.tip3p

residue_types = Xponge.ResidueType.get_all_types()
globals().update(residue_types)

ala12 = Xponge.get_peptide_from_sequence("AAAAAAAAAAAA")
ala12 = Xponge.add_solvent_box(ala12, WAT, 10.0)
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
| `02_npt` | NPT | 250000 | 2 fs | 500 ps | 300 K、1 bar |

配置文件位于 `configs/ala12/extended/`。

## 2.4 最小化 mdin

`00_minimize.spg.toml`：

```toml
md_name = "Ala12 extended minimization"
mode = "minimization"
step_limit = 5000
default_in_file_prefix = "ALA12"
write_information_interval = 500
write_mdout_interval = 500
write_restart_file_interval = 1000
print_zeroth_frame = 1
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

constrain_mode = "SHAKE"
thermostat = "middle_langevin"
target_temperature = 300.0
write_information_interval = 500
write_mdout_interval = 500
write_trajectory_interval = 1000
write_restart_file_interval = 1000
print_zeroth_frame = 1
```

`dt = 0.001 ps`，即 1 fs；总时间为 50 ps。恒温器目标温度从该阶段开始设为 300 K，不再设置 100 K 和 200 K 中间阶段。SHAKE 用于约束含氢高频键。

## 2.6 NPT mdin

NPT 使用一个 250000 步的阶段：

```toml
md_name = "Ala12 NPT"
mode = "npt"
step_limit = 250000
dt = 0.002

default_in_file_prefix = "ALA12"
coordinate_in_file = "start_coordinate.txt"
velocity_in_file = "start_velocity.txt"

constrain_mode = "SHAKE"
thermostat = "middle_langevin"
target_temperature = 300.0

barostat = "andersen_barostat"
target_pressure = 1.0

write_information_interval = 500
write_mdout_interval = 500
write_trajectory_interval = 1000
write_restart_file_interval = 1000

print_zeroth_frame = 1
print_pressure = 1
```

`dt = 0.002 ps`，250000 步对应 500 ps。延长到 10 ns 时，将 `step_limit` 改为 `5000000`。

## 2.7 运行三个阶段

```bash
pixi run ala12-extended
```

该任务会构建 10 Å 水盒，并给每阶段设置 1800 s 超时。运行前必须按第一部分设置 `SPONGE_BIN`。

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
pixi run python -c "import json,pathlib; r=json.loads(pathlib.Path('runs/ala12-extended/report.json').read_text()); print('all_passed =',r['all_passed']); [print(x['stage'],x['passed'],x['wall_seconds']) for x in r['stages']]"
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

总报告位于 `runs/ala12-extended/report.json`。

## 2.9 热力学曲线

```bash
pixi run plot-extended
```

输出：

```text
results/figures/ala12_extended_thermodynamics.png
```

参考结果：

![Ala12 NVT 和 NPT 热力学曲线](results/figures/ala12_extended_thermodynamics.png)

该图来自 10 Å TIP3P 水层体系：50 ps NVT 和 500 ps NPT。图中给出温度、势能、密度和压力；当前轨迹用于课堂分析，不作为折叠平衡结论。

检查温度、势能、密度和压力。压力使用时间平均，不使用单帧值。密度或势能仍有持续漂移时，延长 NPT 平衡。

## 2.10 热力学分析脚本

使用 `Xponge.analysis.MdoutReader` 读取 `mdout.txt`。其中 `****` 会转换为 `NaN`：

```python
from Xponge.analysis import MdoutReader

nvt = MdoutReader("runs/ala12-extended/01_nvt_heat/mdout.txt")
npt = MdoutReader("runs/ala12-extended/02_npt/mdout.txt")
```

各列可按表头名称读取：

```python
temperature = nvt.temperature
potential = npt.potential
density = npt.density
pressure = npt.pressure
```

`scripts/analysis.py` 在 `MdoutReader` 外封装了一层 DataFrame，供 Matplotlib 绘图脚本使用。Notebook `notebooks/04_analysis_and_comparison.ipynb` 展示 Xponge 读取、二面角计算和 WHAM。

## 2.11 折叠分析

生产轨迹可分析：

- 主链 RMSD
- 回转半径 `Rg`
- N/C 端到端距离
- 每残基 RMSF
- 主链氢键
- 各残基 φ/ψ
- 构象聚类。

显式水轨迹先进行 PBC whole-molecule 处理，再对齐肽链。500 ps 通常只覆盖早期松弛。折叠分析需要更长轨迹和独立随机种子。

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
pixi run build-smoke
```

φ/ψ 使用零基原子索引：

```text
φ = 4 6 8 14
ψ = 6 8 14 16
```

`configs/alad/cv-normal.txt`：

```text
print
{
    CV = phi_cv psi_cv
}
phi_cv
{
    CV_type = dihedral
    atom = 4 6 8 14
}
psi_cv
{
    CV_type = dihedral
    atom = 6 8 14 16
}
```

角度范围为 `[-π, π)`，周期为 `2π`。

Normal MD 和 MetaD 使用 60 Å 周期空盒及 8 Å cutoff。当前 SPONGE 2.0 在非周期模式下可能无法输出二面角 CV。60 Å 空盒不是溶剂模型。

## 3.2 Normal MD 和 MetaD 的公共设置

两种方法共享 100 ps NVT 平衡。生产阶段从同一份坐标和速度开始。

| 运行 | 步数 | dt | 时间 | CV 文件 |
|---|---:|---:|---:|---|
| 公共平衡 | 100000 | 1 fs | 100 ps | `cv-normal.txt` |
| Normal MD | 2000000 | 1 fs | 2 ns | `cv-normal.txt` |
| MetaD | 2000000 | 1 fs | 2 ns | `cv-meta.txt` |

公共 `mdin` 模板：

```toml
md_name = "RUN_NAME"
mode = "nvt"
pbc = true
step_limit = STEP_LIMIT
dt = 0.001
cutoff = 8.0
default_in_file_prefix = "ALAD"
coordinate_in_file = "start_coordinate.txt"
velocity_in_file = "start_velocity.txt"
constrain_mode = "SHAKE"
thermostat = "middle_langevin"
thermostat_tau = 0.1
thermostat_seed = 2026
target_temperature = 300.0
cv_in_file = "cv.txt"
write_information_interval = 500
write_mdout_interval = 500
write_trajectory_interval = 500
write_restart_file_interval = 100000
print_zeroth_frame = 1
dont_check_input = 1
neighbor_list_refresh_interval = 20
```

公共平衡从 Xponge 坐标启动，因此不写 `coordinate_in_file` 和 `velocity_in_file`。两个生产阶段写入这两行，从公共 restart 启动。

## 3.3 Normal MD

Normal MD 不添加偏置。运行器从 `mdcrd.dat` 独立计算 φ/ψ，并保存：

```text
runs/alad-extended/normal-md/phi-psi-from-trajectory.txt
```

采样充分时，可从无偏占据概率计算：

```text
F(φ,ψ) = -kBT ln P(φ,ψ) + C
```

零计数 bin 保留为空值，不直接取对数。

## 3.4 标准 MetaD

`configs/alad/cv-meta.txt`：

```text
phi_cv
{
    CV_type = dihedral
    atom = 4 6 8 14
}
psi_cv
{
    CV_type = dihedral
    atom = 6 8 14 16
}
meta
{
    Ndim = 2
    CV = phi_cv psi_cv
    CV_minimal = -3.1415927 -3.1415927
    CV_maximum = 3.1415927 3.1415927
    CV_period = 6.2831853 6.2831853
    CV_grid = 80 80
    CV_sigma = 0.25 0.25
    height = 0.25
    potential_update_interval = 500
    sink = 0
}
print
{
    CV = phi_cv psi_cv
}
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
pixi run alad-extended
```

输出目录：

```text
runs/alad-extended/equilibration/
runs/alad-extended/normal-md/
runs/alad-extended/meta/
```

MetaD 主要输出：

```text
myhill.log                    hill 中心和高度
Meta_Potential.txt            最终 80×80 累积偏置
phi-psi-from-trajectory.txt   从轨迹计算的 φ/ψ
mdout.txt                     能量、bias 和 CV
```

绘制偏置面：

```bash
pixi run plot-metad-surface
```

输出：

```text
results/figures/alad_metad_potential_surface.png
```

左图为最终累积偏置 `Vbias(φ,ψ)`。右图按

```text
F(φ,ψ) ≈ -Vbias(φ,ψ) + C
```

绘制相对自由能估计，并将最低值平移到 0 kcal/mol。它不是体系的瞬时势能面。当前数据是 2 ns 单次运行，尚未完成重加权和收敛检验，因此称为 Ramachandran 诊断面。

两处 `-Vbias` 图使用相同的 `magma` 色标和数值范围：深色表示低相对自由能，浅色表示高相对自由能。`Meta_Potential.txt` 读取为 `[psi, phi]` 网格；横轴为 φ，纵轴为 ψ。

## 3.5 周期 Umbrella Sampling

Umbrella 偏置 ψ。窗口势为：

```text
U_bias(ψ) = 2w[1 - cos(ψ - ψ0)]
```

中心附近为：

```text
U_bias(ψ) ≈ w(ψ - ψ0)^2
```

Extended 设置：

| 项目 | 值 |
|---|---:|
| 窗口数 | 24 |
| 中心范围 | `[-π, π)` |
| 每窗步数 | 500000 |
| 每窗时间 | 500 ps |
| `dt` | 1 fs |
| `w` | 10 kcal/mol |
| burn-in | 20% |
| WHAM bins | 72 |

运行器复制 `ALAD_dihedral.txt`，在每个运行副本中加入周期二面角势。原始 Xponge 拓扑不变。

每个窗口的 `mdin`：

```toml
md_name = "ALAD periodic psi umbrella"
mode = "nvt"
pbc = false
step_limit = 500000
dt = 0.001
cutoff = 999.0
default_in_file_prefix = "ALAD"
constrain_mode = "SHAKE"
thermostat = "middle_langevin"
target_temperature = 300.0
thermostat_seed = WINDOW_SEED
write_information_interval = 500
write_mdout_interval = 500
write_trajectory_interval = 500
write_restart_file_interval = 500000
print_zeroth_frame = 1
dont_check_input = 1
neighbor_list_refresh_interval = 999999999
```

窗口种子为 `2026 + 窗口编号`。非周期真空计算使用 999 Å sentinel box。

运行 Umbrella 和 Xponge WHAM：

```bash
pixi run umbrella-extended
```

脚本从 `mdcrd.dat` 计算 ψ，丢弃前 20%，再调用 `Xponge.analysis.wham.WHAM`。

输出：

```text
runs/umbrella-extended/window-00/ ... window-23/
runs/umbrella-extended/wham.dat
runs/umbrella-extended/report.json
```

查看窗口状态和重叠：

```bash
pixi run python -c "import json,pathlib; r=json.loads(pathlib.Path('runs/umbrella-extended/report.json').read_text()); print('execution_passed =',r['execution_passed']); print('windows =',r['window_count']); print('overlap =',r['analysis'].get('adjacent_histogram_overlap')); print('WHAM finite fraction =',r['analysis'].get('wham_finite_fraction'))"
```

检查相邻窗口、`+π/-π` 首尾窗口和各窗口中心跟随情况。弱重叠区域需要补窗或调整 `w`。

## 3.6 作图和数据处理

```bash
pixi run plot-extended
```

输出：

```text
results/figures/alad_extended_sampling_comparison.png
results/extended-summary.json
```

参考结果：

![丙氨酸二肽三种方法的采样、MetaD 二维面和 WHAM PMF](results/figures/alad_extended_sampling_comparison.png)

上排依次为 Normal MD、MetaD 和 Umbrella 的 φ/ψ 采样点。下排为 MetaD 的 `-Vbias` Ramachandran 诊断面、Umbrella 窗口 ψ 分布和 Xponge WHAM 得到的一维 ψ PMF。Umbrella 点的颜色表示窗口中心 ψ0。Ramachandran 面中深色为低相对自由能，浅色为高相对自由能。

MetaD 累积偏置及其二维诊断面可单独查看：

![丙氨酸二肽 MetaD 累积偏置和二维诊断面](results/figures/alad_metad_potential_surface.png)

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

case = "runs/alad-extended/normal-md"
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

完整实现位于 `scripts/run_umbrella_windows.py`。该脚本通过 Xponge 的 MDAnalysis reader 读取轨迹、计算 ψ，再把各窗口样本交给 Xponge WHAM。

当前 MetaD 为二维 φ/ψ，Umbrella PMF 为一维 ψ。数值比较前，需要把重加权后的 MetaD 分布边缘化到 ψ。

## 3.7 收敛检查

Normal MD：比较时间分块和独立种子，记录构象间往返次数。

MetaD：比较不同累计时间的偏置面，检查周期边界、hill 沉积和 restart 连续性。

Umbrella：比较各窗口时间分块、相邻重叠和首尾重叠，检查 PMF 对补窗和采样长度的稳定性。



## 参考资料

- SPONGE 官方仓库：<https://github.com/SPONGEMM/SPONGE>
- SPONGE 安装：<https://spongemm.cn/en/install/>
- SPONGE 1.4 教程：<https://spongemm.cn/docs/1p4/tutorials/>
- 丙氨酸十二肽教程：<https://spongemm.cn/docs/1p4/tutorials/alanine-folding/>
- 二面角增强采样教程：<https://spongemm.cn/docs/1p4/tutorials/h2o2-dihedral-sampling/>
- Pixi 安装：<https://pixi.sh/latest/installation/>
- Pixi Windows 安装：<https://pixi.sh/latest/installation/>
