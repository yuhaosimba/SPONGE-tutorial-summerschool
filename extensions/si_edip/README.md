# EDIP 硅课后拓展

本示例使用 Xponge 1.7.1 构建 3×3×3 金刚石硅超胞，使用 SPONGE 2.0.0-beta.2 和 EDIP 势函数计算。完整晶体含 216 个原子，单空位体系含 215 个原子，盒长固定为 16.29 Å。

课后任务分为三节：

1. 0 K 势能与空位形成能；
2. NVT 局域结构；
3. 高温空位扩散。

两种输入模板位于：

```text
inputs/minimization.mdin
inputs/nvt.mdin
```

NVT 的主要设置为：

```toml
mode = "nvt"
pbc = true
dt = 0.0005
cutoff = 3.122
skin = 0.4
target_temperature = 300.0

[thermostat]
mode = "middle_langevin"
tau = 0.1

[neighbor_list]
refresh_interval = 20
```

运行目录不纳入 Git。每节的运行与分析脚本相互独立，公共的建模、执行和轨迹处理函数位于 `scripts/si_simulation_common.py` 和 `scripts/si_analysis_common.py`。

## 1. 0 K 势能与空位形成能

本节使用能量最小化后的 EDIP 经典势能。“0 K”不包含声子频率或量子零点振动能修正。

```bash
pixi run si-0k-run
pixi run si-0k-analysis
```

运行脚本构建完整晶体和单空位体系，并分别执行 1000 步能量最小化。运行产物保存在 `runs/si-0k-energy/`。

单空位形成能按下式计算：

\[
E_f=E_{215}-\frac{215}{216}E_{216}.
\]

| 指标 | SPONGE/EDIP | EDIP 原论文 |
|---|---:|---:|
| 完整晶体结合能 (eV atom⁻¹) | -4.64995 | -4.650 |
| 未弛豫空位形成能 (eV) | 3.465 | 3.47 |
| 空位弛豫能 (eV) | 0.236 | 0.25 |
| 弛豫后空位形成能 (eV) | 3.229 | 3.22 |

![EDIP 硅的 0 K 势能与空位形成能](results/figures/si_0k_energy_analysis.png)

图中给出结合能、空位形成能和空位弛豫能。机器可读结果位于 `results/si-0k-energy.json`。参考值来自 [EDIP 原论文](https://doi.org/10.1103/PhysRevB.58.2539)。

## 2. NVT 局域结构

```bash
pixi run si-nvt-structure-run
pixi run si-nvt-structure-analysis
```

运行脚本先最小化完整晶体和单空位体系，再分别在 300、900 和 1200 K 进行 50 ps NVT 平衡和 100 ps NVT 生产模拟。各温度独立设置，不使用线性升温。运行产物保存在 `runs/si-nvt-structure/`。

局域结构使用 100 ps 生产轨迹中均匀抽取的 120 帧计算：

- Si–Si 径向分布函数；
- 以 2.8 Å 为第一配位壳截断的 Si–Si–Si 键角分布。

RDF 第一峰位于约 2.35 Å。键角分布以金刚石结构的 109.47° 为中心，并随温度升高而展宽。

![EDIP 硅的 RDF 和键角分布](results/figures/si_nvt_local_structure.png)

实线表示完整晶体，虚线表示单空位体系。作图数据位于：

```text
results/si-nvt-rdf.csv
results/si-nvt-bond-angle.csv
```

温度、压力和势能只用于检查平衡和数值稳定性，汇总在 `results/si-nvt-structure-summary.csv`。本任务固定晶格常数为 5.43 Å，不用于预测热膨胀。

## 3. 高温空位扩散

高温扩展任务只计算单空位体系：

```bash
pixi run si-vacancy-diffusion-run
pixi run si-vacancy-diffusion-analysis
```

1200、1350 和 1500 K 分别执行 20 ps NVT 平衡和 500 ps NVT 生产模拟。分析流程为：

1. 使用一对一 Wigner–Seitz 位点分配构建空位轨迹；
2. 计算时间原点平均空位 MSD；
3. 由 MSD 线性区得到空位扩散系数；
4. 使用五个 100 ps 分块估计误差；
5. 对三个温度点进行 Arrhenius 拟合。

| 温度 (K) | 空位跳跃数 | \(D_v\) (cm² s⁻¹) | 分块标准误 (cm² s⁻¹) |
|---:|---:|---:|---:|
| 1200 | 248 | 1.74×10⁻⁵ | 0.44×10⁻⁵ |
| 1350 | 369 | 3.95×10⁻⁵ | 0.81×10⁻⁵ |
| 1500 | 499 | 5.21×10⁻⁵ | 0.68×10⁻⁵ |

Arrhenius 拟合得到迁移能垒 0.57 eV，第一性原理参考值为 0.40 eV。

![EDIP 硅空位 MSD 和扩散系数](results/figures/si_vacancy_diffusion.png)

运行产物保存在 `runs/si-vacancy-diffusion/`。这里的 \(D_v\) 是人为放入单空位后的点缺陷扩散系数，不是平衡硅自扩散系数或电荷迁移率。当前每个温度只有一条轨迹，定量结论需要独立随机种子重复。机器可读结果位于 `results/si-vacancy-diffusion.json`。

## 脚本对应关系

| 任务 | 运行脚本 | 分析脚本 |
|---|---|---|
| 0 K 势能与空位形成能 | `run_si_0k_energy.py` | `analyze_si_0k_energy.py` |
| NVT 局域结构 | `run_si_nvt_structure.py` | `analyze_si_nvt_structure.py` |
| 高温空位扩散 | `run_si_vacancy_diffusion.py` | `analyze_si_vacancy_diffusion.py` |
