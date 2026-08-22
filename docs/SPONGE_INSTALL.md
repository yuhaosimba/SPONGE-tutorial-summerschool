# SPONGE 配置与安装

本教程使用 SPONGE 官方发布的预编译 Conda 包。普通上机不需要克隆和编译 SPONGE 源码。

## 1. 安装 Pixi

Linux 与 macOS：

```bash
curl -fsSL https://conda.spongemm.cn/pixi/install.sh | sh
```

Windows 使用原生 CMD，不使用 WSL：

```bat
powershell -ExecutionPolicy ByPass -c "irm https://conda.spongemm.cn/pixi/install.ps1 | iex"
```

关闭并重新打开终端：

```text
pixi --version
```

## 2. 选择 SPONGE 包

| 包 | 硬件 | 平台 |
|---|---|---|
| `sponge-cuda13` | NVIDIA GPU，驱动 ≥ 570 | Linux x86_64、Windows x64 |
| `sponge-cuda12` | NVIDIA GPU，驱动 ≥ 525 | Linux x86_64、Windows x64 |
| `sponge-cpu` | CPU | Linux x86_64/aarch64、Windows x64、macOS ARM64 |
| `sponge-cpu-mpi` | CPU + MPI | Linux x86_64/aarch64 |

有可用 NVIDIA GPU 时优先选择 CUDA 包。驱动版本可用 `nvidia-smi` 查看。没有可用 GPU 时使用 `sponge-cpu`。

当前二进制分发表不包含 HIP/海光 DCU 包。这些平台使用文末的源码构建入口。

## 3. 安装预编译包

Linux NVIDIA GPU、驱动不低于 570：

```bash
pixi global install \
  --channel https://conda.spongemm.cn \
  --channel conda-forge \
  sponge-cuda13
SPONGE -v
```

驱动不低于 525 但低于 570 时，将包名改为 `sponge-cuda12`。Linux CPU 和 macOS ARM64：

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

Windows CPU 将最后一个参数改为 `sponge-cpu`。

## 4. 安装教程环境

```bash
git clone https://github.com/yuhaosimba/SPONGE-tutorial-summerschool.git SPONGE-hands-on-tutorial
cd SPONGE-hands-on-tutorial
pixi install
pixi run check-env
```

`pixi run check-env` 应报告 SPONGE 路径、版本探针、Xponge 1.7.1 和分析环境。后续任务直接调用 PATH 中的 `SPONGE`，不设置 `SPONGE_BIN`。

完整短程验收：

```bash
pixi run validate-all
```

## 5. 更新或切换包

查看全局环境：

```bash
pixi global list
```

更新当前 SPONGE 包：

```bash
pixi global update
SPONGE -v
```

要切换 CPU/CUDA 包，先查看 `pixi global list` 中安装 SPONGE 的环境名，再删除该环境并安装目标包。不要同时暴露多个名为 `SPONGE` 的可执行文件。

## 6. 可选：源码构建

仅在以下情况使用源码构建：

- 开发或修改 SPONGE；
- 使用 HIP/AMD GPU/海光 DCU；
- 需要预编译包未提供的平台或编译选项。

构建命令以官方 [Build Guide](https://github.com/SPONGEMM/SPONGE/blob/master/docs/build-guide.md) 为准。源码构建不是本教程的课堂主线。

## 7. 常见问题

| 现象 | 处理 |
|---|---|
| `SPONGE not found` | 重新打开终端，检查 `pixi global list` 和 PATH |
| CUDA 包不能启动 | 用 `nvidia-smi` 检查驱动；按驱动选择 CUDA 12/13 包 |
| macOS 求解不到 CUDA 包 | macOS ARM64 使用 `sponge-cpu` |
| Windows 找不到命令 | 在新 CMD 中运行 `pixi global list`，不要使用 WSL |
| Conda 包求解失败 | 同时保留 `https://conda.spongemm.cn` 和 `conda-forge` 两个 channel |
| Xponge 安装失败 | 检查官方 PyPI 是否可访问，不设置 PyPI 国内镜像 |

官方资料：

- [SPONGE Getting Started](https://github.com/SPONGEMM/SPONGE/blob/master/docs/getting-started.md)
- [SPONGE Build Guide](https://github.com/SPONGEMM/SPONGE/blob/master/docs/build-guide.md)
