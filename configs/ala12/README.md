# Ala12 运行配置

- `teaching/`：讲义使用的唯一 mdin 集合，包括最小化、50 ps NVT 和
  500 ps NPT。
- `reference`：运行任务名，不复制另一套 mdin；当前参考图使用同一套
  Ala12 教学参数。

阶段顺序：

```text
00_minimize -> 01_nvt_heat -> 02_npt
```

`scripts/run_ala12_protocol.py` 会把上一阶段的 restart coordinate/velocity 复制成下一阶段的 `start_*` 输入。

正式结论需检查温度、密度、能量和独立重复。
