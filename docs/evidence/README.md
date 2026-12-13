# Evidence

Every check result is saved here as JSON by the tool that produced it. A stage is reported done only when its files here say `passed`.

| File | Tool | Stage | What "passed" means |
|---|---|---|---|
| `stage1-pinmux-check.json` | `tools/neo_pinmux.py` | 1 | 1088 balls assigned; mux, domain, duplicate and header checks clean **against secondary sources**. `primary_source_checked` stays `false` until the RK3588 datasheet is checked |
| `stage1-pinmux-selftest.json` | `tools/neo_pinmux.py` | 1 | the checker caught every injected fault |
| `stage1-power-budget.json` | `tools/power_budget.py` | 1 | worst case within the approved 72 W input rating and every rail below its converter rating. Currently `failed` by 0.6 W (OI-PWR-11) |
