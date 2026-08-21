# Ala12 运行配置

- `smoke/`：每阶段 2-3 步，仅验证 CPU 输入链。
- `teaching/`：用于课堂演示的起始参数，仍需按体系诊断和课时调整。

顺序固定为：

```text
00_minimize -> 01_nvt_heat -> 02_npt_equilibrate -> 03_production
```

`scripts/run_ala12_protocol.py` 会把上一阶段的 restart coordinate/velocity 复制成下一阶段的 `start_*` 输入。

教学参数只是起点：正式结论必须检查温度、密度、能量、约束释放和独立重复。

