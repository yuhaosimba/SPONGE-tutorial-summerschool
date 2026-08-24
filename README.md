# SPONGE 上机教程

这是一个可执行的 SPONGE 与 Xponge 教程仓库。主线包含：

1. 从零安装 SPONGE、Xponge、Jupyter 和绘图环境；
2. 显式 TIP3P 水盒中丙氨酸十二肽的基础 MD；
3. 丙氨酸二肽的 normal MD、标准 MetaD 和 Umbrella Sampling；
4. 用 Python 进行运行诊断、二面角分析和自由能比较。

完整教学结构见 [OUTLINE.md](OUTLINE.md)；可直接发给学员的中文讲义见 [LECTURE_NOTES.md](LECTURE_NOTES.md)。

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

`SPONGE` 来自上一步安装的预编译 Conda 包；教程 Pixi 环境安装 Xponge 1.7.1、Jupyter 和绘图分析工具。无需设置 `SPONGE_BIN`。

源码构建仅用于 SPONGE 开发、HIP/海光 DCU 或预编译包不支持的平台，见 [SPONGE Build Guide](https://github.com/SPONGEMM/SPONGE/blob/master/docs/build-guide.md)。完整说明见 [docs/SPONGE_INSTALL.md](docs/SPONGE_INSTALL.md)。

### 4. 软件源

Linux、macOS 和 Windows 均可从 `conda.spongemm.cn` 安装 Pixi 和 SPONGE Conda 包。教程的 Python Conda 依赖使用 conda-forge；Xponge 使用官方 PyPI，不设置 PyPI 国内镜像。

## 环境验收

- 至少运行 Ala12 显式水体系、ALAD normal MD、Umbrella 和标准 MetaD 的短程案例。
- 短程验收只证明输入链可执行，不证明平衡或自由能收敛。
- 完整教学参数与几步 smoke test 严格分离。

## 仓库结构

```text
configs/      SPONGE 输入配置
docs/         版本、科学性与运行说明
notebooks/    教学 notebook
scripts/      建模、运行和分析脚本
tests/        仓库和结果验收
```

分析代码见 `scripts/analysis.py`、`scripts/plot_extended_results.py` 和 `scripts/run_umbrella_windows.py`。逐步讲解见 `notebooks/04_analysis_and_comparison.ipynb` 及讲义的 2.10、3.6 节。

晶体扩展实验见 `docs/SI_NVT_STUDY.md`。该实验使用 EDIP 硅比较完整晶体与单空位体系的 NVT 热力学、局域结构和空位动力学。

## 查看实测曲线

```bash
pixi run ala12-observational
pixi run alad-observational
pixi run umbrella-observational
pixi run plot-observational
```

短程 observational 档用于快速观察。推荐使用延长档：

```bash
# 构建 10 Å TIP3P 水层；ala12-extended 也会自动执行这一依赖
pixi run build-teaching

pixi run ala12-extended
pixi run alad-extended
pixi run umbrella-extended
pixi run plot-extended
```

仓库中的 Ala12 参考图使用 10 Å teaching 水盒、50 ps NVT 和 250000 步（500 ps）NPT。ALAD 参考图使用 2 ns normal MD、2 ns 标准二维 MetaD，以及 24 × 500 ps 周期 Umbrella。

![Ala12 NVT 和 NPT 热力学曲线](results/figures/ala12_extended_thermodynamics.png)

![丙氨酸二肽采样、MetaD 二维面和 WHAM PMF](results/figures/alad_extended_sampling_comparison.png)

图片由 `pixi run plot-extended` 生成。两处 MetaD `-Vbias` 图使用相同的 `magma` 色标：深色表示低相对自由能，浅色表示高相对自由能。`-Vbias` 是未重加权的诊断面，不是瞬时势能面；这些轨迹仍需通过延长模拟、时间分块和独立种子检验收敛。可交互讲解见 `notebooks/05_observational_results.ipynb`。
