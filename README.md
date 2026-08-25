# SPONGE 上机教程

这是一个可执行的 SPONGE 与 Xponge 教程仓库。主线包含：

1. 从零安装 SPONGE、Xponge 和 Python 绘图环境；
2. 显式 TIP3P 水盒中丙氨酸十二肽的基础 MD；
3. 丙氨酸二肽的 normal MD、标准 MetaD 和 Umbrella Sampling；
4. 用 Python 进行运行诊断、二面角分析和自由能比较。

可直接发给学员的中文讲义见 [LECTURE_NOTES.md](LECTURE_NOTES.md)。

## 课程安排

课上运行短参数：

```bash
pixi run check-env
pixi run build-systems
pixi run ala12-teaching
pixi run analyze-ala12-teaching
pixi run alad-teaching
pixi run analyze-alad-teaching
pixi run umbrella-teaching
pixi run analyze-umbrella-teaching
pixi run compare-alad-teaching
```

感兴趣的同学可在课后运行实际全量模拟，并比较采样与收敛性：

```bash
pixi run ala12-production
pixi run analyze-ala12-production
pixi run alad-production
pixi run analyze-alad-production
pixi run umbrella-production
pixi run analyze-umbrella-production
pixi run compare-alad-production
```

具体参数、输出和检查项见讲义“课程安排”。

## 从零安装

### 1. 安装 Pixi

Linux 与 macOS：

```bash
curl -fsSL https://conda.spongemm.cn/pixi/install.sh | sh
```

Windows 使用原生 CMD，不使用 WSL：

```bat
powershell -ExecutionPolicy ByPass -c "irm https://conda.spongemm.cn/pixi/install.ps1 | iex"
```

重新打开终端后运行 `pixi --version`。

### 2. 安装 SPONGE 二进制包

按硬件选择一个包：

| 包 | 硬件 | 平台 |
|---|---|---|
| `sponge-cuda13` | NVIDIA GPU，驱动 ≥ 570 | Linux x86_64、Windows x64 |
| `sponge-cuda12` | NVIDIA GPU，驱动 ≥ 525 | Linux x86_64、Windows x64 |
| `sponge-cpu` | CPU | Linux x86_64/aarch64、Windows x64、macOS ARM64 |
| `sponge-cpu-mpi` | CPU + MPI | Linux x86_64/aarch64 |

有可用 NVIDIA GPU 时优先使用 CUDA 包，否则使用 `sponge-cpu`。Linux 与 macOS 示例：

```bash
pixi global install \
  --channel https://conda.spongemm.cn \
  --channel conda-forge \
  sponge-cuda13
SPONGE -v
```

macOS ARM64 将包名改为 `sponge-cpu`。Windows CMD 使用单行命令：

```bat
pixi global install --channel https://conda.spongemm.cn --channel conda-forge sponge-cuda13
SPONGE -v
```

将最后一个参数替换为表中的其他包即可切换后端。

### 3. 安装教程环境

```bash
git clone https://github.com/yuhaosimba/SPONGE-tutorial-summerschool.git SPONGE-hands-on-tutorial
cd SPONGE-hands-on-tutorial
pixi install
pixi run check-env
pixi run validate-all
```

`SPONGE` 来自上一步安装的预编译 Conda 包；教程 Pixi 环境安装 Xponge 1.7.1 和绘图分析工具。无需设置 `SPONGE_BIN`。

源码构建仅用于 SPONGE 开发、HIP/海光 DCU 或预编译包不支持的平台，见 [SPONGE Build Guide](https://github.com/SPONGEMM/SPONGE/blob/master/docs/build-guide.md)。

### 4. 软件源

Linux、macOS 和 Windows 均可从 `conda.spongemm.cn` 安装 Pixi 和 SPONGE Conda 包。教程的 Python Conda 依赖使用 conda-forge；Xponge 使用官方 PyPI，不设置 PyPI 国内镜像。

## 环境验收

- `pixi run check-env` 检查 SPONGE、Xponge 和分析环境。
- `pixi run validate-all` 检查环境、配置、讲义和分析代码。
- 模拟分为课堂短模拟 `teaching` 和实际全量模拟 `production` 两档。

## 仓库结构

```text
inputs/       各任务实际使用的 SPONGE mdin 和 CV 输入
scripts/      建模、运行和分析脚本
tests/        仓库和结果验收
extensions/   独立拓展实验
```

核心任务的完整 `mdin` 位于 `inputs/<体系>/<档位>/`。运行脚本只选择并复制对应文件，实际使用的副本保存在 `runs/<任务>/mdin.spg.toml`。Si 温度扫描的输入模板位于 `extensions/si_edip/inputs/`。

分析入口分别为 `scripts/analyze_ala12.py`、`scripts/analyze_alad.py` 和 `scripts/analyze_umbrella.py`。`scripts/compare_alad.py` 只生成三种采样方法的比较图。逐步讲解见讲义的 2.10、3.6 节。

`ala12-*`、`alad-*` 和 `umbrella-*` 任务只运行 SPONGE。二面角计算、WHAM、统计和作图均由对应的 `analyze-*` 任务完成。

晶体扩展实验见 `extensions/si_edip/README.md`。该实验使用 EDIP 硅比较完整晶体与单空位体系的 NVT 热力学、局域结构和空位动力学。

## 两档运行参数

`teaching` 用于课堂操作：

```bash
pixi run ala12-teaching
pixi run analyze-ala12-teaching
pixi run alad-teaching
pixi run analyze-alad-teaching
pixi run umbrella-teaching
pixi run analyze-umbrella-teaching
pixi run compare-alad-teaching
```

Ala12 课堂任务使用 50 ps NVT 和 100 ps NPT。二肽课堂任务使用 200 ps Normal MD、200 ps MetaD 和 24 × 50 ps Umbrella。

`production` 是实际全量模拟，留作感兴趣同学的课后作业：

```bash
pixi run ala12-production
pixi run analyze-ala12-production
pixi run alad-production
pixi run analyze-alad-production
pixi run umbrella-production
pixi run analyze-umbrella-production
pixi run compare-alad-production
```

仓库中的 Ala12 production 图使用相同的 10 Å 水盒、50 ps NVT 和 250000 步（500 ps）NPT。ALAD production 图使用 2 ns normal MD、2 ns 标准二维 MetaD，以及 24 × 500 ps 周期 Umbrella。

![Ala12 NVT 和 NPT 热力学曲线](results/figures/ala12_production_thermodynamics.png)

![丙氨酸二肽采样、MetaD 二维面和 WHAM PMF](results/figures/alad_production_sampling_comparison.png)

Ala12 图由 `analyze-ala12-production` 生成；二肽比较图由三个分析任务完成后运行 `compare-alad-production` 生成。MetaD `-Vbias` 使用 `magma` 色标：深色表示低相对自由能，浅色表示高相对自由能。`-Vbias` 是未重加权的诊断面，不是瞬时势能面；这些轨迹仍需通过时间分块和独立种子检验收敛。
