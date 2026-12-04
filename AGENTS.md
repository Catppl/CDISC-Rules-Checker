# CDISC-Rules-Checker

建立记录 `[2026-12-05 gpt-5.6-luna undefined]`

## 核心用途

这是一个独立的 Windows 桌面应用，用于读取 SDTM study 文件夹中的 XPT 或 SAS7BDAT 数据，使用固定版本的 CORE SQL Engine 执行 SDTMIG 3.2、3.3 或 3.4 规则检查。应用支持可选 Define-XML，展示规则结果和问题明细，并导出 CORE 原生 JSON/XLSX、增强 XLSX 及诊断归档。

## 引擎来源与版本

当前集成的 CORE SQL Engine 来源为 [`verisianHQ/cdisc-rules-engine`](https://github.com/verisianHQ/cdisc-rules-engine)。选用该来源的原因见 [decision.md](decision.md)；当前版本和 commit 记录见 [reversion.md](reversion.md)。`resources/core-rule-catalog.json` 提供 CORE ID 到 SDTMIG 内容的本地追溯信息。

## 开发与更新约束

[2026-12-05 gpt-6-luna undefined]

- 每次更新都必须保留来自 `verisianHQ/cdisc-rules-engine` 的核心代码，不得直接修改或本地补丁化 `vendor/core` 中的上游核心实现。
- 不得改变 CORE 规则执行、验证结果含义、规则状态或其他已确认的 CDISC 检查业务逻辑。
- 需要更新规则引擎时，只能基于已核对的 `verisianHQ/cdisc-rules-engine` 上游 commit/tag 同步版本，并记录上游 commit、CORE 版本、rules/cache revision 和本项目实际使用的 revision。官方 `cdisc-org/cdisc-rules-engine` 可用于对照，不作为本项目 SQL 引擎版本更新的上游基线。应用层的修改也必须保持上述业务行为。
- 只有更新 CORE Rules Engine 或 rules/cache 时，才在根目录 `reversion.md` 追加记录，写明更新日期、上游版本号、完整 commit SHA 和项目集成 revision。仅应用层更新且 CORE 与 rules/cache 未变时，不更新 `reversion.md`。追加历史，不覆盖既有记录。

## 决策记录约束

[2026-12-05 gpt-6-luna undefined]

- 每次发生与本项目相关的更新或形成新的技术决策时，都必须同步在根目录 [decision.md](decision.md) 追加记录，说明更新或决策内容及原因。只允许追加，不得覆盖、删除或改写既有记录。

## Issue 更新记录约束

[2026-12-05 gpt-6-luna undefined]

- 每次发现需要更新的 issue，都必须立即在根目录 [update.md](update.md) 新增记录，描述问题、影响、发现依据和当前状态。
- 解决 issue 时，在记录中补充原因、解决办法、新增的验证测试及运行结果，并注明人工验证是否完成、验证范围和结果。未新增测试或未完成人工验证时，明确注明，不得表述为已验证。
- 状态变化和后续进展按日期追加，保留发现及处理历史，不删除既有记录。

