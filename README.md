# SPONGE 上机教程

这是一个可执行的 SPONGE 与 Xponge 教程仓库。主线包含：

1. 从零安装 SPONGE、Xponge、Jupyter 和绘图环境；
2. 显式 TIP3P 水盒中丙氨酸十二肽的基础 MD；
3. 丙氨酸二肽的 normal MD、标准 MetaD 和 Umbrella Sampling；
4. 用 Python 进行运行诊断、二面角分析和自由能比较。

完整教学结构见 [OUTLINE.md](OUTLINE.md)；可直接发给学员的中文讲义见 [LECTURE_NOTES.md](LECTURE_NOTES.md)。

## 从零安装

### Linux 与 macOS：安装 Pixi

两种系统均可使用 SPONGE 国内镜像提供的安装脚本：

```bash
curl -fsSL https://conda.spongemm.cn/pixi/install.sh | sh
```

重新打开终端后，获取并编译 SPONGE。下面是 Linux NVIDIA GPU、驱动不低于 570 的命令：

```bash
git clone https://github.com/SPONGEMM/SPONGE.git
cd SPONGE
SPONGE_ENV=dev-cuda13
pixi install -e "$SPONGE_ENV"
pixi run -e "$SPONGE_ENV" configure
pixi run -e "$SPONGE_ENV" compile 4
```

CUDA 12 使用 `dev-cuda12`。Linux CPU 和 macOS ARM64 使用 `dev-cpu`，安装、配置和编译命令相同，只需设置：

```bash
SPONGE_ENV=dev-cpu
```

编译后进入同级教程仓库：

```bash
cd ../SPONGE-hands-on-tutorial
export SPONGE_BIN="../SPONGE/.pixi/envs/${SPONGE_ENV}/bin/SPONGE"
pixi install
pixi run validate-all
```

### Windows

在 CMD 中使用同一国内镜像安装 Pixi：

```bat
powershell -ExecutionPolicy ByPass -c "irm https://conda.spongemm.cn/pixi/install.ps1 | iex"
```

关闭并重新打开 CMD，获取源码并编译：

```bat
git clone https://github.com/SPONGEMM/SPONGE.git
cd SPONGE
set SPONGE_ENV=dev-cuda13
pixi install -e %SPONGE_ENV%
pixi run -e %SPONGE_ENV% install-msvc
pixi run -e %SPONGE_ENV% configure
pixi run -e %SPONGE_ENV% compile 4
```

Windows 使用原生 `win-64` 环境，不使用 WSL。CPU 构建将环境名改为 `dev-cpu`。编译后：

```bat
cd ..\SPONGE-hands-on-tutorial
set "SPONGE_BIN=..\SPONGE\.pixi\envs\%SPONGE_ENV%\bin\SPONGE.exe"
pixi install
pixi run validate-all
```

完整平台选择、HIP、MPI、验证和故障处理见 [docs/SPONGE_INSTALL.md](docs/SPONGE_INSTALL.md)。教程环境只安装 Xponge/Jupyter/分析工具；SPONGE 来自上一步的官方源码构建。

Linux、macOS 和 Windows 均可从 `conda.spongemm.cn` 安装 Pixi。conda-forge 和 PyPI 保持官方源，不设置 PyPI 国内镜像。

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

当前仓库保存的历史 Ala12 延长结果来自早期 5 Å smoke 拓扑和旧的分段升温协议；不能把旧曲线当作当前体系的结果。修正后的 `ala12-extended` 会重新构建 10 Å teaching 水盒，使用一次 NVT 直接升至 300 K，再运行一个 250000 步、500 ps 的 NPT 阶段。ALAD 协议为 2 ns normal MD、2 ns 标准二维 MetaD，以及 24 × 500 ps 周期 Umbrella。结果图位于 `results/figures/`，可交互讲解见 `notebooks/05_observational_results.ipynb`。仍需用独立种子和时间分块验证科学收敛。
