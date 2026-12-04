# 技术决策

## CDISC 引擎来源选择

- 决策日期：2026-12-05
- 当前集成来源：[`verisianHQ/cdisc-rules-engine`](https://github.com/verisianHQ/cdisc-rules-engine)，`v1.0.0` tag，commit `4a734105540a83f1df80d061df5049bd4b6bda4d`。
- 选择原因：本项目需要检查 SAS7BDAT 和 XPT 数据；当前核对的官方 [`cdisc-org/cdisc-rules-engine`](https://github.com/cdisc-org/cdisc-rules-engine) pandas 引擎不支持 SAS7BDAT，因此当前集成采用 Verisian 仓库提供的 SQL 引擎。
- 后续维护：Verisian 仓库可能不会继续更新 pandas 引擎。若以后需要更新或替换 pandas 引擎，应以官方 `cdisc-org/cdisc-rules-engine` 为上游来源；SQL 引擎的版本核对仍以 `verisianHQ/cdisc-rules-engine` 为准。

## Issue 跟踪记录

[2026-12-05 gpt-6-luna undefined] 决定在根目录 `update.md` 追踪需要更新的 issue；发现时记录问题及状态，解决时补充原因、解决办法、新增测试及结果、人工验证状态。记录按日期追加，保留处理历史。

[2026-12-05 gpt-6-luna undefined] 已在 `update.md` 登记待解决 issue `ISSUE-2026-12-05-001`：移除未实现的 Define-XML 选择功能，并核验字典支持范围。实现、测试及人工验证均未开始。
