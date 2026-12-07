# CDISC Rules Engine 版本记录

来源仓库及更新核对基线：[verisianHQ/cdisc-rules-engine](https://github.com/verisianHQ/cdisc-rules-engine)

## 当前集成版本

| 记录日期 | 应用版本 | CORE Rules Engine | Commit SHA | `vendor/core` revision |
| --- | --- | --- | --- | --- |
| 2026-12-05 | `0.1.0` | `1.0.0` | `4a734105540a83f1df80d061df5049bd4b6bda4d` | `v1.0.0-4a734105540a83f1df80d061df5049bd4b6bda4d` |

`vendor/RULES_REVISION.txt` 记录的 `v1.0.0-4a734105540a83f1df80d061df5049bd4b6bda4d` 与 `vendor/README.md` 所述 `verisianHQ/cdisc-rules-engine` 的 `v1.0.0` tag 一致。官方 `cdisc-org/cdisc-rules-engine` 仓库中可查询到该 commit，但官方 `v1.0.0` tag 指向 `f3282a0d870bbdf57e326e9992cceea3ed0d9af5`，且两者提交历史已分叉。因此当前集成基线按 Verisian tag 的 commit 记录，不能视为官方 `cdisc-org` 的 `v1.0.0` tag 基线。

[2026-12-05 gpt-6-luna undefined] 来源核验更正：此前将更新核对仓库列为 `cdisc-org/cdisc-rules-engine`。现已核对 `verisianHQ/cdisc-rules-engine` 的 `v1.0.0` tag 指向 commit `4a734105540a83f1df80d061df5049bd4b6bda4d`，与本地 `vendor/RULES_REVISION.txt` 一致；`vendor/README.md` 也记录源包来自该 tag。后续版本核对以上述 Verisian 仓库为准，官方仓库仅作对照。本次为来源说明核验，CORE 集成版本未变。

## 更新记录

仅在 CORE Rules Engine 或 rules/cache 更新时追加集成版本记录，填写更新日期、`verisianHQ/cdisc-rules-engine` 上游 CORE 版本、完整 commit SHA、rules/cache revision 和项目集成 revision。仅应用层更新且 CORE 与 rules/cache 未变时无需更新本文件。保留既有记录。

[2026-12-07 gpt-6.2-sol undefined] 对现有 v1.0.0 基线完成 rules snapshot、三范围 CORE 回放和 atomic promotion。上游来源仍为 `verisianHQ/cdisc-rules-engine`，commit `4a734105540a83f1df80d061df5049bd4b6bda4d`，`vendor/RULES_REVISION.txt` 为 `v1.0.0-4a734105540a83f1df80d061df5049bd4b6bda4d`；本次未更新 CORE/rules/cache 版本，只将已验证的该基线发布为 current revision。
