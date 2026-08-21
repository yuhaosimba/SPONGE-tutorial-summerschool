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
| `01_nvt_100K` | NVT | 10000 | 1 fs | 10 ps | 100 K |
| `02_nvt_200K` | NVT | 10000 | 1 fs | 10 ps | 200 K |
| `03_nvt_300K` | NVT | 30000 | 1 fs | 30 ps | 300 K |
| `04_npt_equilibrate` | NPT | 100000 | 2 fs | 200 ps | 300 K、1 bar |
| `05_production` | NPT | 250000 | 2 fs | 500 ps | 300 K、1 bar |

配置文件位于 `configs/ala12/extended/`。

## 2.4 最小化 mdin

`00_minimize.spg.toml`：

```toml
md_name = "Ala12 extended minimization"
mode = "minimization"
step_limit = 5000
cutoff = 8.0
default_in_file_prefix = "ALA12"
write_information_interval = 500
write_mdout_interval = 500
write_restart_file_interval = 5000
print_zeroth_frame = 1
```

输出的 `restart_coordinate.txt` 传给 NVT。

## 2.5 NVT mdin

三个 NVT 阶段使用相同结构：

```toml
md_name = "STAGE_NAME"
mode = "nvt"
step_limit = STEP_LIMIT
dt = 0.001
cutoff = 8.0
default_in_file_prefix = "ALA12"
coordinate_in_file = "start_coordinate.txt"
velocity_in_file = "start_velocity.txt"
constrain_mode = "SHAKE"
thermostat = "middle_langevin"
thermostat_tau = 0.1
thermostat_seed = SEED
target_temperature = TEMPERATURE
write_information_interval = 500
write_mdout_interval = 500
write_trajectory_interval = 1000
write_restart_file_interval = RESTART_INTERVAL
print_zeroth_frame = 1
```

阶段差异：

| 文件 | `step_limit` | `thermostat_seed` | `target_temperature` | `write_restart_file_interval` |
|---|---:|---:|---:|---:|
| `01_nvt_100K.spg.toml` | 10000 | 2026 | 100.0 | 10000 |
| `02_nvt_200K.spg.toml` | 10000 | 2027 | 200.0 | 10000 |
| `03_nvt_300K.spg.toml` | 30000 | 2028 | 300.0 | 30000 |

`dt = 0.001 ps`，即 1 fs。SHAKE 用于约束含氢高频键。

## 2.6 NPT mdin

NPT 平衡和生产使用相同的温压设置：

```toml
md_name = "STAGE_NAME"
mode = "npt"
step_limit = STEP_LIMIT
dt = 0.002
cutoff = 8.0
default_in_file_prefix = "ALA12"
coordinate_in_file = "start_coordinate.txt"
velocity_in_file = "start_velocity.txt"
constrain_mode = "SHAKE"
thermostat = "middle_langevin"
thermostat_tau = 0.1
thermostat_seed = SEED
target_temperature = 300.0
barostat = "andersen_barostat"
barostat_tau = 1.0
barostat_update_interval = 10
target_pressure = 1.0
write_information_interval = 500
write_mdout_interval = 500
write_trajectory_interval = 1000
write_restart_file_interval = 50000
print_zeroth_frame = 1
print_pressure = 1
```

阶段差异：

| 文件 | `step_limit` | `thermostat_seed` | 时间 |
|---|---:|---:|---:|
| `04_npt_equilibrate.spg.toml` | 100000 | 2029 | 200 ps |
| `05_production.spg.toml` | 250000 | 2030 | 500 ps |

500 ps 生产段用于课堂演示。延长到 10 ns 时，将生产阶段的 `step_limit` 改为 `5000000`。

## 2.7 运行六个阶段

```bash
pixi run ala12-extended
```

该任务会构建 10 Å 水盒，并给每阶段设置 1800 s 超时。已设置 `SPONGE_BIN` 时使用指定的 SPONGE，否则使用环境中的 SPONGE。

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

检查温度、势能、密度和压力。压力使用时间平均，不使用单帧值。密度或势能仍有持续漂移时，延长 NPT 平衡。

仓库内原有 Ala12 曲线来自 5 Å 水层。重建 10 Å 体系后需要重新运行和绘图，两套体系的能量绝对值不混用。

## 2.10 折叠分析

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

左图为最终 `Vbias(φ,ψ)`。右图为相对 `-Vbias`。当前数据是 2 ns 单次运行，右图作为偏置面诊断使用。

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

三种数据的处理方式：

| 方法 | 原始数据 | 分析 |
|---|---|---|
| Normal MD | 无偏 φ/ψ | 占据概率或 KDE |
| MetaD | 时间依赖偏置 | bias 重建或重加权 |
| Umbrella | 固定窗口偏置 | WHAM 或 MBAR |

当前 MetaD 为二维 φ/ψ，Umbrella PMF 为一维 ψ。数值比较前，需要把重加权后的 MetaD 分布边缘化到 ψ。

## 3.7 收敛检查

Normal MD：比较时间分块和独立种子，记录构象间往返次数。

MetaD：比较不同累计时间的偏置面，检查周期边界、hill 沉积和 restart 连续性。

Umbrella：比较各窗口时间分块、相邻重叠和首尾重叠，检查 PMF 对补窗和采样长度的稳定性。

## 常见错误

| 现象 | 检查项 |
|---|---|
| `SPONGE not found` | 使用 `pixi run`，或设置绝对路径 `SPONGE_BIN` |
| SPONGE 构建依赖混乱 | 在 SPONGE 源码仓库执行 `pixi install -e <环境名> --clean-envs`，然后重新配置和编译 |
| `the box is too small` | ALAD coordinate 文件末行的 box |
| MetaD CV 为 `****` | MetaD 是否使用 60 Å 周期运行副本 |
| Umbrella CV 为 `****` | 使用脚本从 `mdcrd.dat` 计算 ψ |
| WHAM 出现非有限值 | 窗口覆盖、burn-in 和重叠 |
| Ala12 轨迹断链 | 先进行 PBC whole-molecule 处理 |

## 参考资料

- SPONGE 官方仓库：<https://github.com/SPONGEMM/SPONGE>
- SPONGE 安装：<https://spongemm.cn/en/install/>
- SPONGE 1.4 教程：<https://spongemm.cn/docs/1p4/tutorials/>
- 丙氨酸十二肽教程：<https://spongemm.cn/docs/1p4/tutorials/alanine-folding/>
- 二面角增强采样教程：<https://spongemm.cn/docs/1p4/tutorials/h2o2-dihedral-sampling/>
- Pixi 安装：<https://pixi.sh/latest/installation/>
- Pixi Windows 安装：<https://pixi.sh/latest/installation/>
