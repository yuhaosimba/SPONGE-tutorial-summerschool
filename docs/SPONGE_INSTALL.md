# SPONGE 配置与安装

本教程从官方源码构建 SPONGE。建议将 SPONGE 仓库与教程仓库放在同一目录：

```text
workshop/
├── SPONGE/
└── SPONGE-hands-on-tutorial/
```

## 1. 获取源码

在 `workshop` 目录执行：

```bash
git clone https://github.com/SPONGEMM/SPONGE.git
git -C SPONGE rev-parse HEAD
```

记录最后一条命令输出的提交号。SPONGE 2 仍处于预发布阶段，提交号是复现实验环境的一部分。

## 2. 选择构建环境

| 硬件与平台 | 环境 | 说明 |
|---|---|---|
| NVIDIA GPU，驱动不低于 570 | `dev-cuda13` | 推荐 |
| NVIDIA GPU，驱动不低于 525 | `dev-cuda12` | 较旧驱动 |
| AMD GPU 或海光 DCU，Linux | `dev-hip` | 系统需预装 HIP/ROCm |
| CPU | `dev-cpu` | Linux、Windows、macOS ARM64 |
| CPU + MPI | `dev-cpu-mpi` | Linux |

Linux 上可用 `nvidia-smi` 检查 NVIDIA 驱动。macOS Intel 不在当前官方平台列表中；Apple Silicon 使用 `dev-cpu`。

## 3. Linux 构建

NVIDIA GPU 示例：

```bash
cd SPONGE
SPONGE_ENV=dev-cuda13
pixi install -e "$SPONGE_ENV"
pixi run -e "$SPONGE_ENV" configure
pixi run -e "$SPONGE_ENV" compile 4
pixi run -e "$SPONGE_ENV" SPONGE --help
```

驱动只满足 CUDA 12 时，将 `SPONGE_ENV` 改为 `dev-cuda12`。没有可用 GPU 时：

```bash
cd SPONGE
SPONGE_ENV=dev-cpu
pixi install -e "$SPONGE_ENV"
pixi run -e "$SPONGE_ENV" configure
pixi run -e "$SPONGE_ENV" compile 4
pixi run -e "$SPONGE_ENV" SPONGE --help
```

CPU 配置默认不指定 SIMD。确认计算机支持 AVX2 后，可改用：

```bash
pixi run -e dev-cpu configure avx2
pixi run -e dev-cpu compile 4
```

## 4. macOS 构建

当前官方构建支持 Apple Silicon CPU：

```bash
cd SPONGE
SPONGE_ENV=dev-cpu
pixi install -e "$SPONGE_ENV"
pixi run -e "$SPONGE_ENV" configure
pixi run -e "$SPONGE_ENV" compile 4
pixi run -e "$SPONGE_ENV" SPONGE --help
```

## 5. Windows PowerShell 构建

使用 PowerShell，不使用 WSL。进入 SPONGE 仓库后选择环境：

```powershell
cd SPONGE
$env:SPONGE_ENV = "dev-cuda13"
pixi install -e $env:SPONGE_ENV
pixi run -e $env:SPONGE_ENV install-msvc
pixi run -e $env:SPONGE_ENV configure
pixi run -e $env:SPONGE_ENV compile 4
pixi run -e $env:SPONGE_ENV SPONGE --help
```

CUDA 12 使用 `$env:SPONGE_ENV = "dev-cuda12"`。没有可用 NVIDIA GPU 时使用：

```powershell
$env:SPONGE_ENV = "dev-cpu"
pixi install -e $env:SPONGE_ENV
pixi run -e $env:SPONGE_ENV install-msvc
pixi run -e $env:SPONGE_ENV configure
pixi run -e $env:SPONGE_ENV compile 4
pixi run -e $env:SPONGE_ENV SPONGE --help
```

## 6. 连接教程仓库

Linux 与 macOS：

```bash
cd ../SPONGE-hands-on-tutorial
export SPONGE_BIN="../SPONGE/.pixi/envs/${SPONGE_ENV}/bin/SPONGE"
test -x "$SPONGE_BIN"
pixi install
pixi run check-env
```

Windows PowerShell：

```powershell
cd ..\SPONGE-hands-on-tutorial
$env:SPONGE_BIN = "..\SPONGE\.pixi\envs\$env:SPONGE_ENV\bin\SPONGE.exe"
if (-not (Test-Path $env:SPONGE_BIN)) {
    throw "SPONGE executable not found: $env:SPONGE_BIN"
}
pixi install
pixi run check-env
```

后续 `pixi run` 任务都读取 `SPONGE_BIN`。关闭终端后需要重新设置该变量。

## 7. 常见问题

| 现象 | 处理 |
|---|---|
| `SPONGE not found` | 检查 `SPONGE_BIN`，并确认所选环境已经完成 `compile` |
| CUDA 配置失败 | 检查驱动版本和所选 `dev-cuda12`/`dev-cuda13` 环境 |
| Windows 找不到编译器 | 执行对应环境的 `install-msvc` 后重新打开 PowerShell |
| HIP 配置失败 | 先安装 HIP/ROCm，并确认 `hipcc` 和 `hipconfig` 位于 `PATH` |
| 依赖或环境混乱 | 在 SPONGE 仓库执行 `pixi install -e <环境名> --clean-envs` |

官方资料：

- <https://github.com/SPONGEMM/SPONGE>
- <https://github.com/SPONGEMM/SPONGE/blob/master/docs/getting-started.md>
- <https://github.com/SPONGEMM/SPONGE/blob/master/docs/build-guide.md>
