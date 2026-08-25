# Ala12 运行配置

- `teaching/`：课堂直接运行的 mdin，包括最小化、50 ps NVT 和 100 ps NPT。
- `reference-overrides.toml`：参考任务的差异参数，将 NPT 延长至 500 ps。

两档共用 `teaching/` 中的 mdin，运行器生成参考任务的最终输入，避免复制近似配置。

阶段顺序：

```text
00_minimize -> 01_nvt_heat -> 02_npt
```

`scripts/run_ala12_protocol.py` 会把上一阶段的 restart coordinate/velocity 复制成下一阶段的 `start_*` 输入。每个运行目录中的 `mdin.spg.toml` 是该档实际使用的配置。

正式结论需检查温度、密度、能量和独立重复。
