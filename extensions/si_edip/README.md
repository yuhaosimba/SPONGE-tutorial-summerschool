# EDIP 硅的 NVT 温度与空位动力学

本实验使用 Xponge 1.7.1 构建 3×3×3 金刚石硅超胞，使用 SPONGE 2.0.0-beta.2 和 EDIP 力场运行 NVT。完整晶体含 216 个原子，单空位体系含 215 个原子。盒长固定为 16.29 Å。

最终结果使用两组指标：

1. RDF 与第一配位壳键角分布，用于描述局域晶体结构及其温度变化；
2. 空位 MSD、扩散系数和 Arrhenius 拟合，用于描述空位动力学。

温度、压力和势能用于检查平衡与数值稳定性，不作为最终结构或动力学指标。

## 运行

在仓库根目录执行：

```bash
pixi run si-nvt-run
pixi run si-nvt-analysis
```

默认温度为 300、900 和 1200 K。每个体系先进行 1000 步能量最小化，再直接进入目标温度的 50 ps NVT 平衡，随后进行 100 ps 同温 NVT 生产模拟。没有线性升温段。

生成文件位于：

```text
runs/si-nvt/
├── topology/
├── minimized/
├── 300K/{bulk,vacancy}/{equilibration,production}/
├── 900K/{bulk,vacancy}/{equilibration,production}/
└── 1200K/{bulk,vacancy}/{equilibration,production}/
```

`runs/` 不纳入 Git。脚本、汇总表和参考图保存在仓库中。

## NVT 输入

最小化和 NVT 输入分别位于 `inputs/minimization.mdin` 和 `inputs/nvt.mdin`。脚本按体系、温度和模拟长度填入参数，并将实际使用的 `mdin.spg.toml` 写入运行目录。下面是 300 K 平衡段的实际设置：

```toml
md_name = "EDIP Si bulk 300 K equilibration"
mode = "nvt"
pbc = true
step_limit = 100000
dt = 0.0005000
cutoff = 3.122
skin = 0.4
default_in_file_prefix = "bulk"
coordinate_in_file = "start_coordinate.txt"
velocity_in_file = "start_velocity.txt"
target_temperature = 300.0
print_pressure = true
print_zeroth_frame = true

[thermostat]
mode = "middle_langevin"
tau = 0.1
seed = 20263824

[neighbor_list]
refresh_interval = 20

[write.interval]
information = 200
mdout = 200
trajectory = 200
restart = 100000
```

生产段把 `step_limit` 改为 200000，并读取平衡段的 `restart_coordinate.txt` 和 `restart_velocity.txt`。900 和 1200 K 只修改 `target_temperature` 与随机种子。

## 分析方法

`scripts/analyze_si_nvt_study.py` 使用 Xponge 的 `MdoutReader` 读取热力学输出，通过 Xponge 注册的 MDAnalysis 读取器载入 `mdcrd.dat` 和 `mdbox.txt`。脚本计算：

- 温度、压力和势能；
- 径向分布函数和第一配位壳键角；
- 去除质心平移后的原子时间原点平均 MSD；
- 一对一 Wigner–Seitz 位点分配得到的空位轨迹；
- 0 K 空位形成能和有限温度势能差。

## 0 K 静态势能检查

这里的“0 K 能量”是 EDIP 经典势函数在能量最小化结构上的静态势能，不是量子零点振动能。计算没有包含声子频率和 \(\frac{1}{2}\sum_i\hbar\omega_i\) 修正。

空位形成能使用：

\[
E_f=E_{215}-\frac{215}{216}E_{216}.
\]

| 指标 | SPONGE/EDIP | EDIP 原论文 |
|---|---:|---:|
| 完整晶体结合能 (eV atom⁻¹) | -4.64995 | -4.650 |
| 未弛豫空位形成能 (eV) | 3.465 | 3.47 |
| 空位弛豫能 (eV) | 0.236 | 0.25 |
| 弛豫后空位形成能 (eV) | 3.229 | 3.22 |

直接相减得到 \(E_{215}-E_{216}=7.879\) eV，不是空位形成能。加入完整晶体的原子化学势 \(\mu_{Si}=-4.650\) eV 后得到：

\[
E_f=(E_{215}-E_{216})+\mu_{Si}=3.229\ \mathrm{eV}.
\]

![EDIP 硅的 0 K 静态势能检查](results/figures/si_static_0k_validation.png)

图中包含最小化收敛、完整晶体结合能和空位形成能。机器可读结果保存在 `results/si-static-0k.json`。参考值来自 EDIP 原论文（[DOI: 10.1103/PhysRevB.58.2539](https://doi.org/10.1103/PhysRevB.58.2539)）。

有限温度曲线只包含平均势能差，不包含熵，因此不是空位形成自由能。

## 平衡与稳定性检查

| 体系 | 目标温度 (K) | 平均温度 (K) | 平均压力 (GPa) | 100 ps 空位跳跃数 |
|---|---:|---:|---:|---:|
| 完整晶体 | 300 | 300.7 | 0.177 | — |
| 单空位 | 300 | 298.9 | 0.361 | 0 |
| 完整晶体 | 900 | 900.7 | 0.383 | — |
| 单空位 | 900 | 900.3 | 0.555 | 0 |
| 完整晶体 | 1200 | 1199.3 | 0.413 | — |
| 单空位 | 1200 | 1196.3 | 0.582 | 0 |

三个温度的平均温度均接近设定值。

平均压力为正。原因是盒长固定在 5.43 Å，而实验晶格常数随温度从 300 K 的 5.431092 Å 增至 900 K 的 5.443130 Å 和 1200 K 的 5.450121 Å。固定体积 NVT 不能用于预测热膨胀；研究热膨胀时应改用充分平衡的 NPT 或按实验晶格常数分别设置盒长。实验数据来自 Okada 和 Tokumaru 的高温 X 射线测量（[DOI: 10.1063/1.333965](https://doi.org/10.1063/1.333965)）。

本次 0 K 空位形成能为 3.229 eV。EDIP 原论文给出 3.22 eV，两者相差 0.009 eV（[DOI: 10.1103/PhysRevB.58.2539](https://doi.org/10.1103/PhysRevB.58.2539)）。300、900 和 1200 K 的势能差分别为 3.214、3.230 和 3.357 eV；这些数值不是形成自由能。

诊断图：

```text
results/figures/si_nvt_thermodynamics.png
results/figures/si_nvt_reference_comparison.png
```

## 最终指标一：局域结构

RDF 用于检查配位壳位置、峰宽和晶体有序性。第一峰位于约 2.35 Å，对应金刚石硅的第一近邻；后续峰在升温后仍可分辨。温度升高使各峰展宽，未出现液体 RDF 的宽峰形态。

Si–Si–Si 键角分布以 109.47° 为中心。300 K 分布较窄，900 和 1200 K 的热振动使分布展宽。

![EDIP 硅的 RDF 和键角](results/figures/si_nvt_local_structure.png)

图中实线为完整晶体，虚线为单空位体系。RDF 和键角使用 100 ps 生产轨迹中均匀抽取的 120 帧；键角分析用 2.8 Å 截断定义第一配位壳。

作图数据保存为：

```text
results/si-nvt-rdf.csv
results/si-nvt-bond-angle.csv
```

## 最终指标二：空位动力学

100 ps 轨迹中没有检测到空位跳跃，不能据此拟合扩散系数。长轨迹命令为：

```bash
pixi run si-vacancy-mobility-run
pixi run si-vacancy-mobility-analysis
```

扩展组在 1200、1350 和 1500 K 直接平衡 20 ps，再生产 500 ps。分析脚本只在检测到至少 10 次持续空位跳跃时报告扩散系数。输出的 \(D_v\) 是人为放入一个空位后的点缺陷扩散系数，不是包含平衡空位浓度的硅自扩散系数，也不是电荷载流子迁移率。

本次扩展结果：

| 温度 (K) | 位点切换数 | 平均切换距离 (Å) | \(D_v\) (cm² s⁻¹) | 分块标准误 (cm² s⁻¹) | \(D_v/k_BT\) (cm² eV⁻¹ s⁻¹) |
|---:|---:|---:|---:|---:|---:|
| 1200 | 248 | 2.369 | 1.74×10⁻⁵ | 0.44×10⁻⁵ | 1.69×10⁻⁴ |
| 1350 | 369 | 2.375 | 3.95×10⁻⁵ | 0.81×10⁻⁵ | 3.40×10⁻⁴ |
| 1500 | 499 | 2.409 | 5.21×10⁻⁵ | 0.68×10⁻⁵ | 4.03×10⁻⁴ |

扩散系数由空位 MSD 的线性区得到。标准误来自五个 100 ps 分块。位点切换数包含迁移过渡附近的短时来回切换，不单独用于计算最终 \(D_v\)。三个温度点的 Arrhenius 拟合给出迁移能垒 0.57 eV、指前因子 4.8×10⁻³ cm² s⁻¹。第一性原理参考值为 0.40 eV。当前 EDIP 结果高 0.17 eV，但该差值还包含单条轨迹、固定体积和有限尺寸误差；定量结论需要独立重复。

曾测试 1800 K、500 ps。轨迹在约 353 ps 后出现非有限坐标，已从拟合中排除。运行脚本会检查最终重启坐标中的 `nan`/`inf`，推荐扩展任务只保留 1200–1500 K。

可用 Einstein 关系定义力学迁移系数 \(M_v=D_v/(k_BT)\)。中性空位没有电荷迁移率。第一性原理研究给出的中性空位最近邻迁移势垒为 0.40 eV，可用于检查数量级（[DOI: 10.1103/PhysRevB.70.205202](https://doi.org/10.1103/PhysRevB.70.205202)）。定量比较需要多个独立随机种子、误差条和体积条件检查。

最终动力学图为 `results/figures/si_vacancy_mobility.png`。左图给出不同温度的空位时间原点平均 MSD，右图给出扩散系数及 Arrhenius 拟合。

![EDIP 硅空位动力学最终图](results/figures/si_vacancy_mobility.png)
