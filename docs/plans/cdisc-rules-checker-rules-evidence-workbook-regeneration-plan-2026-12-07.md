# CDISC Rules Checker 规则证据工作簿生成与更新计划 — 2026-12-07

## 1. 目标

~~在每次更新 `verisianHQ/cdisc-rules-engine` 或 rules/cache 后，能够从新的 CORE 规则快照自动生成一份可审阅的 SDTMIG 规则证据工作簿草稿，并在人工核对后将其接入现有 Single Domain 依赖选择和跨 domain 全局验证流程。~~
在用户修正后的流程中，工作簿、两个 JSON 和验证结果均由程序自动生成并对照，异常才进入 BLOCKED/UNCOVERED/DIFFERENCE。

目标不是让程序臆测所有跨 domain 业务关系，而是把以下内容自动取证并明确区分：

- 当前 rules/cache 实际包含哪些 CORE ID、SDTMIG version、target domain 和规则结构；
- 与上一 revision 相比新增、删除、修改和未能分类的规则；
- ~~哪些跨 domain 证据与单域候选上下文仍需要人工确认；~~
- ~~审核通过后的工作簿是否与当前 `vendor/RULES_REVISION.txt`、CORE cache SHA-256 和应用依赖 JSON 一致；~~
- 自动生成的工作簿、两个 JSON 与当前 `vendor/RULES_REVISION.txt`、CORE cache SHA-256 是否一致；
- 规则更新后，resolver 和全局 corpus 是否重新覆盖并验证了新规则。

## 2. 当前行为

当前工作簿为人工整理并核对的应用资源：

```text
resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx
        ├── 规则证据
        ├── 单域建议
        └── 说明与来源
```

当前派生和消费关系为：

```text
SDTMIG_CrossDomain_Rule_Evidence.xlsx
    ├── scripts/build_domain_dependencies.py
    │       ↓
    │   resources/sdtm-domain-dependencies.json
    │       ↓
    │   src/cdisc_rules_checker/domain_validation.py
    │
    └── scripts/generate_sdtm_cross_domain_global.py
            ↓
        global manifest + XPT corpus
```

当前仓库没有“从 CORE rules/cache 生成该工作簿”的可复现程序。`scripts/build_core_rule_catalog.py` 只生成 CORE ID 到 SDTMIG 内容的 JSON 目录，不负责跨 domain 证据和单域建议。

> [2026-12-07 gpt-6.2-sol undefined] 对当前实现的核对发现：`scripts/generate_sdtm_cross_domain_global.py` 目前从工作簿的“建议一并准备的候选文件”生成 global fixture 的 context。因此现有 global manifest 不能作为独立于 Excel 的 full-study 事实来源；该差异在第 21 节修正，当前不修改代码。

## 3. 范围与非范围

### 范围

- 新增规则快照提取和规则证据工作簿草稿生成工具；
- 为每个 rules revision 保存源规则快照、生成结果、差异和自动状态；
- 保留现有工作簿的 `规则证据`、`单域建议`、`说明与来源` 语义和应用兼容路径；
- 自动生成 `sdtm-domain-dependencies.json` 前进行 revision、行数和 CORE ID 完整性校验；
- 规则更新后重新生成 global manifest、resolver audit、CORE summary、coverage report 和 CORE ID logical index；
- 在文档中记录上游 tag/commit、rules revision、cache SHA、工作簿 SHA、生成器版本和自动比较结论。

### 非范围

- 不修改 `vendor/core` 中上游 CORE 业务代码；
- ~~不让生成器自动改写人工审核过的跨 domain 关系；~~
- 不把所有引用了多个变量的规则自动宣称为跨 domain 规则；
- 不把 CORE 内部 rule semantics 重新实现到应用中；
- 不在本计划中改变 Single Domain UI、resolver 运行逻辑或 CORE runner；
- 不删除旧 revision 的工作簿、manifest、coverage 或 core-index 快照。

## 4. 现有架构与数据流

规则更新后的目标流程为：

```text
verisianHQ/cdisc-rules-engine tag/commit
        ↓
vendor/core + vendor/core/resources/cache + RULES_REVISION.txt
        ↓
CORE list-rules / cache snapshot
        ↓
规则快照提取器
        ↓
~~候选工作簿草稿 + revision diff + 待审核清单~~
~~        ↓ 人工审核~~
~~版本化已审核工作簿~~
自动工作簿 + revision diff + 自动异常清单
        ↓
build_domain_dependencies.py
        ↓
resources/sdtm-domain-dependencies.json
        ↓
Single Domain resolver
        ↓
重新生成 global corpus / manifest
        ↓
resolver audit + target/context/full CORE 对照
        ↓
coverage-report.json + core-summary.json + core-index.json
```

事实来源分工：

| 内容 | 来源 | 是否可自动生成 |
| --- | --- | --- |
| CORE ID、规则描述、scope、conditions、operations、Match Datasets | 当前 CORE `list-rules` / rules cache | 是 |
| SDTMIG version、rules revision、cache SHA | `RULES_REVISION.txt`、cache 文件和 CORE 输出 | 是 |
| 文档 section、rule identifier、引用文本 | CORE rule metadata | 是，需核对缺失项 |
| ~~跨 domain 关系解释~~ | ~~CORE metadata + 规则证据 + 人工判断~~ | ~~只能生成候选，不能完全自动定论~~ |
| 跨 domain 关系和单域推荐上下文 | CORE metadata + Excel + 两套 JSON 的 CORE 对照 | 自动生成并分类，异常标记 BLOCKED/DIFFERENCE |
| ~~单域推荐上下文~~ | ~~审核后的 `单域建议`~~ | ~~候选可自动生成，最终需审核~~ |
| fake fixture 是否足以观察目标行为 | fixture recipe 与真实 CORE 结果 | 需验证 |

## 5. 建议的文件和目录设计

### 5.1 生成器

新增维护脚本：

```text
scripts/generate_sdtm_cross_domain_evidence_workbook.py
```

该脚本只负责协调提取、合并、差异计算、工作簿写入和校验。CORE 规则读取通过已配置的 CORE CLI 完成，不复制 CORE 代码。

若提取/分类逻辑需要被应用运行时复用，再把纯数据转换逻辑下沉到 `src/cdisc_rules_checker/`；第一阶段不让应用依赖维护脚本，避免把规则更新工具变成生产运行时依赖。

### 5.2 版本化规则证据资源

建议新增：

```text
resources/rule-evidence/
├── README.md
├── index.json
└── v1.0.0-4a734105540a83f1df80d061df5049bd4b6bda4d/
    ├── SDTMIG_CrossDomain_Rule_Evidence.xlsx
    ├── core-rules-snapshot.json
    ├── rules-diff.json
    ├── ~~review-status.json~~
    └── validation-summary.json
```

现有路径继续作为应用兼容入口：

```text
resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx
```

~~审核通过后，将当前已批准 revision 的工作簿同步到该路径；历史 revision 只保留在 `resources/rule-evidence/<rules_revision>/`，不覆盖历史记录。~~
自动校验通过后，将当前 revision 的工作簿同步到该路径；历史 revision 只保留在 `resources/rule-evidence/<rules_revision>/`，不覆盖历史记录。

`resources/rule-evidence/index.json` 记录当前 active revision、工作簿相对路径和 SHA-256。应用仍直接读取现有 `resources/sdtm-domain-dependencies.json`，不会在运行时扫描全部历史快照。

### 5.3 临时和中间产物

未审核草稿、CORE CLI 原始输出和比较中间文件放在：

```text
build/rules-evidence/<rules_revision>/
```

这些是可重建产物，不纳入应用资源，也不应混入 `resources/` 的 active 文件。

## 6. 建议的工作簿结构

保持现有三个应用依赖的工作表名称不变，并增加自动取证和自动状态表：

| Sheet | 责任 | 来源 |
| --- | --- | --- |
| `说明与来源` | revision、commit、cache/workbook SHA、生成器版本、命令和自动状态 | 自动生成 |
| `规则快照` | 每个 version/CORE ID 的规则结构、scope、conditions、operations、datasets、rule hash | CORE cache 自动生成 |
| `规则证据` | 跨 domain 证据行、Excel 引用、related domain、relationship type | 自动生成 + CORE 对照 |
| `单域建议` | target domain 应载入哪些 related/context domain | 自动生成 + CORE 对照 |
| `版本差异` | ADDED、REMOVED、CHANGED、UNCHANGED、REVIEW_REQUIRED | 自动生成 |
| ~~`待人工复核`~~ | ~~无法安全分类、缺证据、目标 pattern 未映射、关系含义不确定的行~~ | ~~自动生成~~ |
| `自动异常` | 无法分类、缺证据、目标 pattern 未映射或 CORE 对照不一致的行 | 自动生成 |
| `校验汇总` | CORE ID 集合、证据行数、各版本覆盖、阻塞和未覆盖项目 | 自动生成 |

~~`规则证据` 和 `单域建议` 中的人工审核行必须带有：~~

~~- `rules_revision`；~~
~~- `source_rule_hash`；~~
~~- `evidence_status`：`REVIEWED`、`NEW`、`CHANGED`、`BLOCKED`、`RETIRED`；~~
~~- `review_note`；~~
~~- `reviewed_by` 和 `reviewed_at`（若项目决定记录人员信息）；~~
~~- 原始 CORE ID、SDTMIG version、sheet/row 或上游引用。~~

~~规则更新时，不能用新候选直接覆盖旧审核行。应通过 CORE ID + version + source rule hash 匹配：~~

~~- 完全一致 → `UNCHANGED`，保留原审核内容；~~
~~- CORE ID 新增 → `NEW`，进入待审核；~~
~~- rule hash 或 scope/conditions/datasets 变化 → `CHANGED`，暂不自动保留旧结论；~~
~~- 旧规则在新 revision 消失 → `RETIRED`，保留历史行但不进入 active 依赖 JSON；~~
~~- 无法确定关系 → `REVIEW_REQUIRED`，不能生成默认 context。~~

当前改用 `AUTO_MATCHED`、`AUTO_ADDED`、`AUTO_CHANGED`、`AUTO_REMOVED`、`BLOCKED`、`UNCOVERED` 和 `DIFFERENCE`，详见第 17、18 节。

## 7. 生成和发布流程

### 阶段 A：锁定上游版本

1. 同步 `verisianHQ/cdisc-rules-engine` 的指定 tag/commit。
2. 更新 `vendor/core`、`vendor/core/resources/cache` 和 `vendor/RULES_REVISION.txt`。
3. 计算 CORE 代码、rules/cache、规则快照的 SHA-256。
4. 追加 `docs/reversion.md`，记录日期、tag、commit、rules revision 和 cache SHA。

如果只有应用代码变化而 CORE/rules/cache 未变，不进入本流程。

### 阶段 B：生成规则快照和候选工作簿

示意命令：

```bash
python scripts/generate_sdtm_cross_domain_evidence_workbook.py \
  --core-python <python> \
  --core-script vendor/core/core.py \
  --cache-path vendor/core/resources/cache \
  --rules-revision "$(cat vendor/RULES_REVISION.txt)" \
  --previous-workbook resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx \
  --output build/rules-evidence/<rules_revision>/SDTMIG_CrossDomain_Rule_Evidence.draft.xlsx
```

生成器首先调用 `list-rules` 获取 3.2、3.3、3.4 的规则元数据，再对 `datasets`、`operations.domain`、跨域变量引用、`RELREC`、`SUPP--`、study inventory 等结构生成候选关系。不能安全判断的关系进入 `BLOCKED`/`UNCOVERED`，并由后续 CORE 对照报告暴露，不能默认为相关域或默认为通过。

### ~~阶段 C：人工审核和批准~~（已由第 17、18 节自动对照流程取代）

~~审核重点：~~

~~- 新增、修改和删除的 CORE ID；~~
~~- 每个候选 related domain 是否真的属于跨 domain 关系；~~
~~- relationship type 是否正确；~~
~~- 每个 SDTMIG version 的适用范围是否正确；~~
~~- `SUPP--`、`RELREC`、dynamic `RDOMAIN` 和 split domain 是否需要特殊说明；~~
~~- `AP--` 等没有可用 fixture 的 evidence 是否应保持 BLOCKED；~~
~~- 现有 generic fixture 是否还能承载新规则，还是需要 rule-specific recipe。~~

~~审核通过后，才把草稿提升为：~~

```text
~~resources/rule-evidence/<rules_revision>/SDTMIG_CrossDomain_Rule_Evidence.xlsx~~
~~resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx~~

当前改为：自动校验和结果对照通过后，生成同一 revision 的版本化工作簿和 active 工作簿。
```

### 阶段 D：重新生成应用映射和规则目录

按顺序执行：

```text
~~审核通过的工作簿~~
自动生成且校验通过的工作簿
    ↓
scripts/build_domain_dependencies.py
    ↓
resources/sdtm-domain-dependencies.json
    ↓
scripts/build_core_rule_catalog.py
    ↓
resources/core-rule-catalog.json
```

两个 JSON 都必须携带同一个 rules revision 和 source SHA，不能只更新其中一个。

### 阶段 E：重新验证 rule coverage 和 resolver

1. 用工作簿重新生成 pilot/global fake corpus；
2. 先执行 manifest、XPT read-back 和 expected metadata 校验；
3. 执行 resolver audit，确认新增/修改关系的 selected context；
4. 使用固定 Verisian CORE SQL Engine 对 target-only、mapped-context、full-study 执行对照；
5. 重新生成 coverage report、core-summary 和 core-index；
6. 对照旧 revision 的 index，分类 `ADDED`、`REMOVED`、`CHANGED`、`UNCHANGED`；
7. 对每个新增或变化规则自动分类：已覆盖、`BLOCKED`、`UNCOVERED` 或 `DIFFERENCE`；不能静默消失。

该阶段验证的是 dependency discovery、dataset selection 和目标域结果可追溯性，不重新承担 CORE 内部业务逻辑的全面正确性证明。

## 8. 用户和应用行为

规则更新流程不增加普通用户的运行时操作。应用只读取自动校验通过的 active：

```text
resources/sdtm-domain-dependencies.json
```

如果 active 映射的 revision 与应用传入的 rules revision 不一致，Single Domain 预览应提示 revision mismatch，并允许用户手动选择 context 或使用 Full Study；不能静默使用旧映射。

## 9. 数据和状态约定

~~建议统一使用以下状态：~~

```text
~~candidate       自动推断，尚未审核~~
~~review_required 无法安全判断，禁止自动发布~~
~~reviewed        人工确认，可进入 active 映射~~
~~blocked         有证据但当前无安全 fixture 或前置条件~~
~~retired         旧 revision 存在，新 revision 不再存在~~
```

每次生成至少保存：

- `rules_revision`；
- 上游 commit SHA；
- CORE source SHA-256；
- rules/cache SHA-256；
- raw `list-rules` snapshot SHA-256；
- previous workbook SHA-256；
- draft workbook SHA-256；
- approved workbook SHA-256；
- `sdtm-domain-dependencies.json` SHA-256；
- generator version/commit；
- generated_at；
- review status。

## 10. 错误和边界情况

- CORE CLI 不可用：停止生成，不产生 active workbook；
- cache revision 与 `RULES_REVISION.txt` 不一致：停止发布；
- `list-rules` 返回缺失或重复 CORE ID：标记失败，不覆盖旧 active 资源；
- 规则新增但没有可解释的跨 domain 证据：进入 `BLOCKED` 或 `UNCOVERED`，不能自动加入 context；
- 规则删除：标记 `RETIRED`，保留历史 snapshot，不从历史 evidence 删除；
- ~~旧 workbook 与新规则 hash 不匹配：禁止把旧审核结论直接复制为新 revision；~~
- 工作簿或 JSON 写入中断：使用临时文件，校验通过后原子替换；
- Excel 行号或 sheet 改变：同时保存稳定的 `source_reference` 和 rule hash，不能只依赖行号；
- 新增 evidence 没有 fixture：进入 BLOCKED，不能伪造 PASS；
- 规则结果与 mapped/full 不一致：保留原生 CORE status/reason，进入差异解释，不自动改写为 PASS。

## 11. 可能受影响的文件和模块

### 新增

- `scripts/generate_sdtm_cross_domain_evidence_workbook.py`：规则快照、候选生成、差异和工作簿输出。
- `resources/rule-evidence/README.md`：目录、自动生成、对照和发布规则。
- `resources/rule-evidence/index.json`：active revision 和快照索引。
- `resources/rule-evidence/<rules_revision>/...`：已审核版本化证据。

### 需要扩展

- `scripts/build_domain_dependencies.py`：读取自动状态、校验 revision/source SHA，并拒绝不一致工作簿。
- `scripts/build_core_rule_catalog.py`：确保 catalog 使用同一 rules revision 和 cache SHA。
- `scripts/generate_sdtm_cross_domain_global.py`：将工作簿/规则快照 SHA 和 revision 写入 manifest。
- `scripts/build_sdtm_cross_domain_core_index.py`：将当前 rules snapshot、工作簿 SHA 和证据状态纳入 index traceability。
- `AGENTS.md`：补充规则证据生成器、快照目录和更新顺序。
- `docs/reversion.md`：记录 CORE/rules 更新及工作簿发布版本。
- `docs/decision.md`：记录自动生成和双 JSON 对照边界。

### 不应修改

- `vendor/core` 中的上游 CORE 业务逻辑；
- `src/cdisc_rules_checker/domain_validation.py` 的既有 resolver 语义；
- 生产 CORE runner 的规则执行逻辑。

## 12. 测试策略

### 单元测试

- 从固定 `list-rules` JSON fixture 生成稳定的 `规则快照`；
- 规则 hash、version、CORE ID、scope 和 source reference 计算稳定；
- 静态 `Match Datasets`、`Operations.domain`、`SUPP--`、`RELREC`、dynamic `RDOMAIN` 候选分类；
- 新增/删除/修改/未变化规则的 diff 分类；
- ~~旧审核行只在 source rule hash 未变时复用；~~
- 不可分类关系进入 `BLOCKED`/`UNCOVERED`，不静默写入可用 context；
- malformed workbook、revision mismatch、重复 CORE ID 和缺失 sheet 都失败。

### 集成测试

- 使用固定 CORE CLI 输出验证 `list-rules → workbook draft`；
- 使用自动校验通过工作簿验证 `workbook → sdtm-domain-dependencies.json`；
- 验证 dependency JSON 与 workbook 的 revision/source SHA 一致；
- 重新生成 manifest、core-index，确认所有非空 evidence CORE ID 均可追溯；
- 对 representative scenarios 执行 resolver audit 和 mapped/full CORE 对照。

### 回归测试

- 现有应用单域、整套 Study、结果浏览、Fake Engine 和完整 unittest 套件保持通过；
- 现有 active workbook 未更新时，生成器不得改变应用行为；
- 工作簿中既有 `规则证据`/`单域建议` 行的顺序、语义和应用读取结果不变；
- 既有全局 corpus 的文件 hash 和 expected metadata 不因工具本身改变。

## 13. 验证、性能和可观测性

生成器是维护任务，不应阻塞桌面 UI。每次生成应输出：

- 输入 revision、commit、cache SHA；
- 规则数量和每版数量；
- ADDED/REMOVED/CHANGED/UNCHANGED/REVIEW_REQUIRED 数量；
- evidence 行数和单域建议行数；
- BLOCKED/未覆盖数量；
- 输出文件路径和 SHA-256；
- 失败的 sheet、CORE ID 或 source row。

必须重新打开生成的 XLSX，检查 sheet、表头、行数、revision、SHA 和校验汇总；不能只检查文件存在。

## 14. 风险与处理

- **自动推断过度**：只把规则结构转成候选，不自动批准语义关系。
- ~~**人工审核被覆盖**：按 revision + source rule hash 合并，旧 workbook 只读保留。~~
- **两套 JSON 被混用**：分别记录 `source_pipeline`、输入 SHA 和实际文件清单，只在比较器按共同键汇合。
- **规则更新但 JSON 未更新**：发布前执行 workbook、dependency JSON、catalog 和 revision 一致性检查。
- **新规则未进入全局 corpus**：由 coverage summary 和 core-index 完整性检查列出未映射 CORE ID。
- **缓存和上游 commit 不匹配**：生成器启动时硬失败，禁止 active 发布。
- **历史不可追溯**：每个 revision 保存 workbook、raw snapshot、diff 和 validation summary。
- **Excel 行号漂移**：使用稳定 source reference、CORE ID、version 和 rule hash 共同定位。

## 15. 实施顺序

1. 定义 snapshot、workbook、两套 JSON 和自动状态 schema；
2. 用固定当前 revision 生成 raw `list-rules` snapshot，和现有 catalog 对照；
3. 实现 draft workbook 生成和 reopen 校验；
4. 实现 previous workbook merge 与 revision diff；
5. 为 `build_domain_dependencies.py` 增加 revision/source SHA/自动状态门禁；
6. 扩展 manifest、coverage 和 core-index 的 traceability；
7. 用当前 revision 做一次无行为变化的回放；
8. 用一个人为制造的新增/修改/删除规则 metadata fixture 做 diff 测试；
9. 在真实上游 rules 更新后执行完整流程；
10. 更新 `AGENTS.md`、`docs/reversion.md`、`docs/decision.md` 和本计划的实际结果。

## 16. 验收标准

- [ ] 生成器位于 `scripts/`，可从固定 CORE CLI/cache 生成 raw snapshot 和工作簿 draft。
- [ ] 当前 active 工作簿路径保持兼容，且每个 rules revision 有独立快照。
- [ ] 工作簿包含规则快照、跨域证据、单域建议、版本差异、自动异常和校验汇总。
- [ ] 生成器不会把 `BLOCKED`/`UNCOVERED`/`DIFFERENCE` 条目静默当作正常 context 发布。
- [ ] 每次发布都能追溯上游 commit、rules revision、cache SHA、workbook SHA 和 generator version。
- [ ] 新增、删除、修改、未变化 CORE ID 均能被报告，旧历史记录不被删除。
- [ ] 自动校验通过后，dependency JSON 和 rule catalog 与同一 revision 对齐。
- [ ] 规则更新后 global manifest、resolver audit、CORE summary、coverage report 和 core-index 均可重建。
- [ ] 所有非空 evidence CORE ID 都能出现在当前 core-index，无法生成 fixture 的条目标为 BLOCKED/REVIEW_REQUIRED。
- [ ] 现有 Full Study、Single Domain、Fake Engine、结果导出和完整回归测试不受影响。
- [ ] 生成的 XLSX 被重新打开并验证 sheet、行数、状态和 SHA；不以文件存在作为唯一证据。
- ~~[ ] 真实规则更新至少完成一次人工审核和一次固定 CORE 的 mapped-context/full-study 重新验证。~~
- [ ] 真实规则更新至少完成一次 Excel-mapped-context 与 core-index full-study 的固定 CORE 重新验证，并自动解释所有差异。

## Plan confidence

已直接核对：当前工作簿、`build_domain_dependencies.py`、`build_core_rule_catalog.py`、`domain_validation.py`、global corpus 生成器、CORE ID index、`vendor/RULES_REVISION.txt` 和 `vendor/core/resources/cache` 的职责与路径。

仍需在实现时确认：上游新 revision 的 `list-rules` 输出字段是否始终包含足够的跨 domain 元数据；如果不包含，生成器需要把缺口标记为 `BLOCKED`/`UNCOVERED`，而不是要求逐条人工审核后才能继续。

本计划只保存设计和验收契约，当前未修改应用代码、CORE、rules/cache 或 active 工作簿。

## 17. 用户修正：取消逐条人工审核，改为自动对照验证

### 17.1 新的责任边界

原计划中“人工审核后发布”不再作为正常更新流程的前置条件。规则更新后的主要验证方式是：

```text
当前 rules/cache
        ↓
自动生成规则快照和工作簿
        ↓
自动生成/更新 core-index.json
        ↓
按不同数据集提取规则并运行 CORE
        ↓
比较 target-only / Excel-mapped-context / full-study
        ↓
自动分类 MATCH / DIFFERENCE / BLOCKED / UNCOVERED
```

程序不要求用户逐条确认跨 domain 关系。无法安全推断的关系也不得被默认当作通过，而是自动标为 `BLOCKED` 或 `UNCOVERED`，由报告直接暴露。

### 17.2 三种运行范围必须区分

“target-only”存在一个容易混淆的含义，流程中固定记录以下三种 scope：

1. **target-only**：严格只载入目标 domain，用于观察缺少上下文时 CORE 的原生行为；
2. **Excel-mapped-context**：根据 `SDTMIG_CrossDomain_Rule_Evidence.xlsx` 生成的 target-scoped 关联文件清单，用于验证 Excel 关系是否足够；
3. **full-study**：根据当前 revision 的 `core-index.json`/global manifest 指向的 fixture scenario，载入该 scenario 的完整 Study 文件。

严格 target-only 与 full-study 出现 `SKIPPED`、缺少上下文或规则适用性差异并不自动代表失败。主要通过以下断言判断 dependency completeness：

```text
Excel-mapped-context 的目标域结果
        ==
full-study 的目标域结果
```

比较内容包括：

- CORE ID；
- 目标 domain；
- target-domain Issue identity（USUBJID、dataset、row、relationship evidence）；
- native rule status/reason；
- 实际载入的 domain/file 清单。

如果只有 target-only 与 full-study 不同，但 Excel-mapped-context 与 full-study 一致，则分类为“缺少上下文导致的预期差异”，不是 resolver 失败。若 Excel-mapped-context 与 full-study 不一致，分类为 `DIFFERENCE`，必须保留原始 CORE 证据，不自动改写为 PASS。

### 17.3 Excel 和 core-index 的职责

- Excel 是 target-scoped 规则证据和关联域提取依据。生成 target-only/mapped-context 的 expected context 时，使用对应 SDTMIG version、target pattern、CORE ID 和 related domain。
- ~~`core-index.json` 是 full-study 规则/fixture 的逻辑入口。它必须随 rules revision 重新生成，按 CORE ID 保留 version、target、scenario、evidence 和 `fixture_path`；full-study runner 根据 scenario/fixture 引用装载完整数据集。~~（旧表述；full-study runner 改由 rules-derived full-study manifest 驱动，core-index 仅在 CORE run 后追溯实际 fixture。）
- `core-index.json` 不保存 XPT 内容，只保存可追溯的 scenario 和相对 fixture 路径；实际数据仍来自 `tests/fixtures/sdtm_cross_domain/global/`。
- index 顶层必须追加 `source_workbook`、`source_workbook_sha256`、`rules_revision`、`rules_cache_sha256`、`source_manifest_sha256`，使其能证明自己与当前 Excel 和 rules/cache 属于同一 revision。

### 17.4 自动生成和自动状态

生成器不再输出“待人工审核后才能发布”的正常门禁，而输出可机器判定的状态：

- `AUTO_MATCHED`：新旧规则结构和证据映射稳定；
- `AUTO_ADDED`：新 revision 新增 CORE ID/evidence；
- `AUTO_REMOVED`：旧 revision 有而当前 revision 没有；保留历史，但不进入当前 active mapping；
- `AUTO_CHANGED`：规则 hash、scope、conditions、datasets 或 relationship mapping 变化；自动进入重新验证矩阵；
- `BLOCKED`：没有可安全生成的 fixture/context 或外部前置条件缺失；
- `UNCOVERED`：规则/证据未进入当前 manifest 或 core-index；
- `ACCEPTED_DIFFERENCE`：已记录并接受的原生 CORE 差异，仅作为 disposition，不删除规则或证据。

### 17.5 规则更新后的实际顺序

1. 更新 `vendor/core`、rules/cache 和 `vendor/RULES_REVISION.txt`；
2. 自动提取新 revision 的 CORE rule snapshot；
3. 自动生成新的 `SDTMIG_CrossDomain_Rule_Evidence.xlsx` draft/active resource，并生成规则差异；
4. 从该 Excel 生成 `resources/sdtm-domain-dependencies.json`；
5. 直接根据 Excel 生成 target-only 和 Excel-mapped-context 的输入 manifest；
~~6. 重新生成 global manifest 和 fixture metadata；~~
~~7. 从新的 manifest/evidence/core-summary/coverage 重新生成 `core-index.json`；~~
~~8. 用 core-index 选择 full-study fixture，运行 target-only、mapped-context、full-study；~~
6. 从 pinned rules/cache 独立生成 rules-derived full-study universe 和 full-study manifest；
7. 由该 full-study manifest 生成完整 fixture metadata，并运行 full-study CORE；
8. 运行 target-only、Excel-mapped-context 和 rules-derived full-study；CORE ID index 只在运行后作为 traceability/index 产物生成或补充；
9. 自动比较目标域行为，输出 `MATCH`、`DIFFERENCE`、`BLOCKED`、`UNCOVERED`；
10. 只有 completeness、traceability 和比较报告通过后，才将新的 workbook、dependency JSON、catalog、manifest、coverage 和 core-index 作为同一 revision 交付。

### 17.6 自动验收补充

- 不需要人工逐条确认跨 domain 关系；
- 需要人工介入的情况仅限于程序已经明确标出的 `BLOCKED`、`UNCOVERED` 或无法解释的 `DIFFERENCE`，而不是默认流程；
- 新 rules revision 不得因为没有 fixture 或无法推断关系而静默缺失；
- ~~规则更新的完成条件是 target-scoped Excel run 与 core-index full-study run 的目标域结果可解释且可追溯，而不是 Excel 文件生成成功。~~
- 规则更新的完成条件是 target-scoped Excel run 与 rules-derived full-study run 的目标域结果可解释且可追溯；`core-index` 只提供 full-study 实际运行的回指信息，而不是 full-study 输入来源。

## 18. 流程修正：Excel-mapped-context 与 full-study 使用两套独立 JSON

上一节的箭头图容易让人误解为两个 scope 共用一份 domain 关系 JSON。实际必须保留两条独立生成链：

### 18.1 Excel-mapped-context 链

这一链负责“根据跨域工作簿决定目标域验证需要带哪些上下文”：

```text
SDTMIG_CrossDomain_Rule_Evidence.xlsx
        ↓ scripts/build_domain_dependencies.py
resources/sdtm-domain-dependencies.json
        ↓ DependencyCatalog / domain_validation.py
Excel-mapped-context 文件清单
        ↓
CORE mapped-context run
```

`sdtm-domain-dependencies.json` 是 resolver 的 domain 关系映射，内容包括：

- SDTMIG version；
- target domain/pattern；
- related domain；
- static/dynamic/study-inventory 标记；
- 相关 CORE ID。

它不能被 `core-index.json` 替代，也不能从 CORE 实际运行结果反推 expected context。

### 18.2 ~~full-study 链（旧流程，保留历史）~~

> 本节原有的“Excel → global manifest → full-study → core-index”链已失效，仅保留用于说明历史设计；正式流程见第 21 节。当前实现仍按该旧链生成固定 corpus，不能据此宣称 full-study 已独立于 Excel。

这一链负责“确定完整 Study fixture 和 full-study 运行证据”：

```text
SDTMIG_CrossDomain_Rule_Evidence.xlsx
        ↓ scripts/generate_sdtm_cross_domain_global.py
global manifest + global fixture directories
        ↓ scripts/run_sdtm_cross_domain_global.py
full-study CORE results
        ↓ scripts/build_sdtm_cross_domain_core_index.py
tests/fixtures/sdtm_cross_domain/global/core-index.json
        ↓
按 scenario/fixture_path 装载 full-study 文件
```

`core-index.json` 是 CORE ID 到 version/target/scenario/evidence/fixture 的逻辑索引，内容包括：

- CORE ID；
- SDTMIG version；
- target domain；
- scenario；
- evidence row；
- related domain（用于追溯，不作为 resolver 的运行时映射源）；
- `fixture_path`；
- full-study/native comparison status。

它不负责计算 Single Domain 的关联域，也不保存 XPT 内容。full-study 使用的是 scenario fixture 目录中的完整文件集合，而不是从 `sdtm-domain-dependencies.json` 再选一次 domain。

### 18.3 两条链的共同锚点和独立性

两条链可以共享以下核对键，但不能共享 domain mapping 实现：

```text
rules_revision
rules_cache_sha256
source_workbook_sha256
SDTMIG version
target domain
CORE ID
scenario/evidence reference
```

建议在两个 JSON 中分别写明：

```json
{
  "source_pipeline": "excel-dependency-mapping"
}
```

或：

```json
{
  "source_pipeline": "global-fixture-core-index"
}
```

这样可以防止后续维护时把 `sdtm-domain-dependencies.json` 和 `core-index.json` 当成同一份关系表。

### 18.4 正确的自动比较

验证编排器需要分别读取两条链的输出：

```text
Excel chain:
  sdtm-domain-dependencies.json
      ↓
  mapped-context input scope

Full-study chain:
  core-index.json → scenario.fixture_path
      ↓
  full-study input scope

两者只在比较器汇合：
  mapped-context target result
        vs
  full-study target result
```

严格 target-only 仍可作为第三种诊断 scope，但它不参与 domain mapping 的生成。比较器必须报告每个输入 scope 的：

- 来源 pipeline；
- JSON 路径及 SHA-256；
- 实际文件清单；
- CORE ID/status/reason；
- target-domain Issue identity；
- 解释后的 MATCH、EXPECTED_CONTEXT_DIFFERENCE、DIFFERENCE、BLOCKED 或 UNCOVERED。

只有当两条独立链都完成、且 Excel-mapped-context 与 rules-derived full-study 的目标域结果可解释时，才能判定 dependency update 完成；`core-index.json` 只能回指 full-study 运行所用的 fixture，不能反过来定义 full-study 的 domain 集合。

## 19. 当前实施状态（截至 2026-12-07）

状态标记：

- **已存在**：当前仓库已有对应文件或流程，但不代表本计划的全部增强能力已经完成；
- **部分实现**：已有固定 revision 的基础能力，但尚未接入规则更新自动流程；
- **未实现**：计划内容已设计，但仓库尚无对应实现。

| 计划内容 | 当前状态 | 当前证据/说明 |
| --- | --- | --- |
| 现有 `resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx` | 已存在 | 当前工作簿已纳入仓库，作为现有跨 domain 证据来源。 |
| `scripts/build_domain_dependencies.py` | 已存在 | 可以从当前 Excel 导出 `resources/sdtm-domain-dependencies.json`；尚未具备本计划要求的全部自动状态和双 JSON provenance 门禁。 |
| `resources/sdtm-domain-dependencies.json` | 已存在 | 当前 Single Domain resolver 使用的映射文件；尚未形成每次 rules 更新自动重建、校验和回归的完整流程。 |
| `scripts/generate_sdtm_cross_domain_evidence_workbook.py` | **未实现** | 计划中的规则快照、工作簿生成、自动 diff 和异常输出脚本尚不存在。 |
| `resources/rule-evidence/` 版本化快照目录 | **未实现** | 当前没有 `index.json`、revision 子目录、raw snapshot、rules diff 和 validation summary。 |
| 从 CORE `list-rules` 自动生成规则快照 | **未实现** | 当前 `build_core_rule_catalog.py` 只生成 CORE 内容目录，不生成跨 domain 证据工作簿。 |
| 工作簿新增规则快照/版本差异/自动异常 sheet | **未实现** | 当前工作簿没有本计划新增的自动化 sheet 和状态字段。 |
| 自动状态 `AUTO_MATCHED` / `AUTO_ADDED` / `AUTO_CHANGED` / `AUTO_REMOVED` | **未实现** | 当前没有规则 revision 生命周期 diff 实现。 |
| global corpus 生成和三 scope CORE 对照 | 部分实现 | 当前 revision 已有 global manifest、resolver audit、target-only/mapped-context/full-study 运行证据；尚未在 rules 更新后由工作簿生成器自动串联。 |
| `core-index.json` 当前 revision 索引 | 部分实现 | 当前索引已存在并可查询 CORE ID；目前只有 manifest/core-summary/coverage provenance，尚未包含本计划要求的 `source_workbook_sha256` 和 `source_pipeline`。 |
| full-study 从 `core-index.json` 装载 fixture | 部分实现 | index 已记录 scenario/fixture 引用，但尚未有独立的规则更新编排器消费两套 JSON 并自动完成对照。 |
| Excel-mapped-context 与 full-study 结果比较器 | **未实现** | 当前有固定 corpus 的比较产物，但没有本计划要求的双 JSON 来源标识、统一比较键和自动 `MATCH/DIFFERENCE/BLOCKED/UNCOVERED` 分类器。 |
| 跨 scope 标准化差异结果 | **未实现** | 当前 `core-summary.json` 和 `coverage-report.json` 是结构化摘要；单次 CORE run 虽会生成 `normalized-results.sqlite`，但尚无统一的跨 target-only/mapped-context/full-study comparison result JSON/SQLite。 |
| 人工查看用 Excel 差异报告 | **未实现** | 当前没有从跨 scope 标准化比较结果生成可筛选、可排序、便于人工查看的独立 XLSX 报告。 |
| rules revision 更新后的完整重建流程 | **未实现** | 尚未实现“更新 CORE → 生成工作簿 → 生成 dependency JSON → 生成 core-index → 重跑 CORE → 输出差异”的一键或可重复编排。 |
| 规则更新后的自动化测试和 artifact reopen 校验 | **未实现** | 当前已有固定 revision 的回归测试，但没有针对本计划生成器、差异分类、双 JSON provenance 和 XLSX 重开校验的测试。 |

因此，当前仓库状态是：**固定 v1.0.0 revision 的证据、global corpus 和 CORE ID index 已存在；本计划新增的规则更新自动生成、双 JSON 对照编排、标准化 comparison result、人工查看 Excel 和 revision diff 仍未实现。**

## 20. 人工查看用 Excel 差异报告（未实现）

规则更新验证完成后，除机器使用的 JSON/SQLite 外，额外生成一份面向人工检查的 XLSX：

```text
build/rules-evidence/<rules_revision>/
└── cross-domain-comparison.xlsx
```

该 Excel 是展示和审阅产物，不是规则、expected result 或 resolver mapping 的事实来源。事实来源仍然是：

- Excel-mapped-context 链的 `sdtm-domain-dependencies.json`；
- full-study 链的 `core-index.json`；
- 每次 CORE run 的原生 JSON/XLSX 和标准化结果；
- 最终的标准化 comparison result。

建议工作表：

| Sheet | 用途 |
| --- | --- |
| `Overview` | revision、CORE commit、rules/cache SHA、工作簿 SHA、两套 JSON 路径和总体计数 |
| `Scenario Comparison` | 每个 version/target/scenario 的 mapped-context、full-study 文件数、状态和最终分类 |
| `CORE Differences` | CORE ID、target domain、native status/reason、Issue identity、差异原因和 disposition |
| `Input Provenance` | 两条 pipeline 使用的 JSON SHA、run ID、fixture path、实际输入文件和文件 SHA |
| `Coverage` | evidence row、Excel sheet/row、CORE ID、related domain、MATCH/DIFFERENCE/BLOCKED/UNCOVERED |
| `Blocked and Uncovered` | 缺失映射、缺 fixture、revision mismatch、执行错误和未覆盖条目 |

人工查看报告至少应提供：

- 首行冻结、自动筛选、按 status/SDTMIG/target/CORE ID 分组；
- `MATCH`、`EXPECTED_CONTEXT_DIFFERENCE`、`DIFFERENCE`、`BLOCKED`、`UNCOVERED` 的明显颜色区分；
- 从 CORE ID 回指 `core-index.json` entry；
- 从 evidence row 回指源工作簿 sheet/row；
- 同一 scenario 下并列显示两套 JSON 产生的输入文件清单；
- 不把差异数量当作唯一结论，保留 status/reason/Issue identity 原文；
- 空结果、执行错误和缺失上下文必须显示为明确状态，而不是空白或 PASS。

Excel 的生成顺序应为：

```text
标准化 comparison result
        ↓
人工查看 Excel writer
        ↓
cross-domain-comparison.xlsx
        ↓
重新打开并检查 sheet、表头、行数、状态和关键差异
```

该报告不应反过来驱动 `sdtm-domain-dependencies.json`、`core-index.json` 或 expected result，避免人工修改展示文件后改变验证事实。

## 21. 审阅修正：full-study 必须独立于 Excel 生成（2026-12-07）

本节是对第 17、18 节流程边界的正式修正，保留旧文本作为历史记录，但以下定义优先于旧的 full-study 流程描述。

### 21.1 发现的问题

对当前 commit `07eafaf` 及现有脚本的核对发现：

- `scripts/build_domain_dependencies.py` 从 `SDTMIG_CrossDomain_Rule_Evidence.xlsx` 生成 `resources/sdtm-domain-dependencies.json`，这是 Excel-mapped-context 链，职责正确；
- `scripts/generate_sdtm_cross_domain_global.py` 当前也读取工作簿的“建议一并准备的候选文件”，再把这些域放进 global fixture；
- 因此当前 global manifest/full-study fixture 仍可能由 Excel 漏项驱动，不能用来独立证明 Excel 没有漏掉 dependency；
- `manifest CORE IDs == core-index CORE IDs` 只能证明索引没有遗漏 manifest 已知内容，不能发现 rules/cache 中整条 CORE rule 从未进入 Excel 或 manifest 的情况。

该问题属于规则更新验证流程设计缺口，不代表当前 resolver 或 CORE 业务逻辑已经失败。本次只更新计划与记录，不修改代码、`vendor/core`、rules/cache 或现有 corpus。

### 21.2 修正后的双链架构

```text
                         pinned rules/cache
                         /              \
                        /                \
          rule snapshot + inventory       rules-derived full-study universe
                    ↓                                  ↓
          evidence/workbook staging              full-study manifest
                    ↓                                  ↓
        sdtm-domain-dependencies.json       full-study fixture generation
                    ↓                                  ↓
          Excel-mapped-context CORE          full-study CORE
                         \                    /
                          \                  /
                           comparison result
                                  ↓
                 core-index / coverage / human Excel
                                  ↓
                           staging → promotion
```

两条验证链的职责必须保持为：

1. **Excel dependency chain**：回答“根据工作簿，Single Domain 应该带哪些 context domain”。输入是版本化工作簿，输出是候选 dependency JSON 和 mapped-context 文件清单。
2. **Rules-derived full-study chain**：回答“在固定 rules/cache 的完整规则世界中，本 scenario 应有哪些可识别的 domain/context”。输入只能来自 pinned rules/cache、规则快照和明确的 fixture recipe；不得读取 Excel dependency mapping、resolver 输出或 `core-index.json` 来补齐 domain 集合。

两条链只能在比较器通过共同的 `rules_revision`、SDTMIG version、target、CORE ID、scenario/evidence reference 汇合。full-study 的 domain 集合不能由 Excel 间接决定。

### 21.3 rules-derived full-study universe

新增计划产物：

```text
build/rules-evidence/<rules_revision>/
├── rules-derived-full-study-universe.json
├── full-study-manifest.json
└── fixtures/                # 可重建的 staging fixture，不直接替换现有 active 资源
```

生成要求：

- 从固定 CORE `list-rules`/rules cache 快照提取所有相关 CORE ID、datasets、operations.domain、动态 `RDOMAIN`、SUPP--、RELREC、study inventory 和版本范围；
- 为每个 rule/scenario 计算完整 Study 的候选 domain universe，并记录推导字段、source rule hash 和推导原因；
- 规则元数据不足以安全推导时，必须写为 `BLOCKED`/`UNRESOLVED`，不能从 Excel 猜测，也不能静默省略；
- fixture generator 只使用该 universe 和已声明的 deterministic recipe 生成 full-study manifest；
- `core-index.json` 在 CORE run 后建立/补充索引，记录实际使用的 fixture，不承担 universe 计算。

现有 `generate_sdtm_cross_domain_global.py` 仍可作为固定历史 corpus 的生成工具，但在本计划实施前，不能把其当前的 workbook-derived manifest 当作规则更新流程的独立 full-study 证据。必要时应新增独立入口或明确拆分其 rules-derived 模式，避免悄悄改变历史 corpus。

### 21.4 CORE ID 全量 completeness gate

`manifest → core-index` 完整性检查保留，但新增更高一级的 rules snapshot gate：

```text
rules snapshot 中的全部 CORE ID
        ↓
逐一分类并记录去向
        ↓
cross-domain evidence / non-cross-domain / dynamic / unresolved / blocked
        ↓
不得存在 silent omission
```

每个 CORE ID 必须至少落入以下一种状态：

- `CROSS_DOMAIN_EVIDENCE`：有对应工作簿 evidence、target/version 和后续验证入口；
- `NON_CROSS_DOMAIN`：经规则结构判定不属于本流程，但保留 rule hash 和判定依据；
- `DYNAMIC`：依赖 `RDOMAIN`、SUPP--、RELREC 或 study inventory 等动态发现，进入专门路径；
- `BLOCKED`/`UNRESOLVED`：资料、规则字段或 fixture 前置条件不足，列出精确原因。

规则更新验收必须同时满足：

1. `rules snapshot CORE IDs == classification CORE IDs`；
2. 所有 `CROSS_DOMAIN_EVIDENCE` 都能回指 evidence/workbook 或明确 `BLOCKED/UNCOVERED`；
3. manifest/core-index 的低级完整性检查通过；
4. 未分类、未映射、无法生成 fixture 的项目全部显式列出。

### 21.5 core-index 的职责边界

`core-index.json` 的正式定义改为：

> CORE ID → rules revision / version / target / scenario / evidence / 实际 fixture / CORE 运行证据的逻辑追溯索引。

它不是：

- full-study domain universe 的来源；
- resolver 的 dependency mapping；
- expected result 的生成器；
- CORE 运行前用来决定完整 Study 输入的权威清单。

生命周期固定为：

```text
rules/cache → rules-derived universe → full-study manifest → CORE run
                                                   ↓
                                             core-index enrichment
```

现有索引可继续用于查询、回溯和报告；后续需要增加 `source_pipeline=rules-derived-full-study`、full-study manifest SHA 和实际输入文件清单 SHA，以证明它引用的是独立 full-study 产物。

### 21.6 staging 与 promotion

计划中的“生成”和“发布”必须分开：

```text
STAGING
build/rules-evidence/<revision>/
  rules snapshot
  candidate workbook
  candidate dependency JSON
  rules-derived full-study universe/manifest
  CORE native results
  normalized comparison result
  candidate core-index
  human-readable Excel report
        ↓
completeness + provenance + comparison + reopen checks
        ↓ 仅全部通过后
PROMOTE
resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx
resources/sdtm-domain-dependencies.json
resources/core-rule-catalog.json
resources/rule-evidence/<revision>/
```

在 promotion 之前不得覆盖 active workbook、dependency JSON 或其他 active resource。任何 `BLOCKED`、`UNRESOLVED`、`UNCOVERED` 或无法解释的 `DIFFERENCE` 都必须保留在 staging 证据中并阻止自动 promotion，除非已有独立 disposition 明确允许交付。

### 21.7 旧计划文本的适用性说明

以下旧概念不再属于规范流程，只保留作历史记录：

- `draft workbook SHA` / `approved workbook SHA` / `review status` 作为逐条人工审核门禁；
- “Excel → global manifest → full-study”作为独立 full-study 证据链；
- “从 `core-index.json` 决定 full-study domain 集合”；
- 仅以 `manifest CORE IDs == core-index CORE IDs` 作为 rules coverage 完整性证明。

正常流程不设置逐条人工审核门；人工只处理程序明确暴露的 `BLOCKED`、`UNRESOLVED`、`UNCOVERED` 或无法解释的 `DIFFERENCE`。

### 21.8 本次文档更新结果

- 已将上述独立 full-study、rules snapshot completeness、core-index 生命周期和 staging/promotion 边界加入本计划；
- 已明确当前 global generator 的 workbook-derived full-study 是待改造缺口，而不是已完成能力；
- 未修改应用代码、生产 resolver、CORE、rules/cache、active workbook 或现有 fixture；
- 本次仅完成文档一致性检查，实施测试和真实 rules 更新回放仍待后续施工。

### 21.9 正式规则更新验证流程图

以下流程图替代前文容易把 Excel 与 full-study 混为同一来源的简化图。两条输入链在 CORE 结果比较处才汇合；`core-index` 是 full-study CORE 执行后的追溯产物，不参与 full-study domain universe 的生成。

```text
                                pinned rules/cache
                         (commit / revision / cache SHA)
                                         │
                                         ▼
                         rule snapshot + CORE inventory
                                         │
                         ┌───────────────┴────────────────┐
                         │                                │
                         ▼                                ▼
              evidence parser / workbook           rules-derived full-study
                         │                         universe + classification
                         ▼                                │
              STAGING workbook                         ▼
          build/rules-evidence/<revision>/       full-study manifest
                         │                                │
                         ▼                                ▼
       sdtm-domain-dependencies.json       full-study fixture generation
             (Excel chain only)                    │             │
                         │                         │             ▼
                         ▼                         │      CORE full-study run
              mapped-context manifest              │             │
                         │                         ▼             ▼
                         ▼                  target-only run  core-index enrichment
                 CORE mapped-context run     (target file)  (post-run traceability)
                         │                         │             │
                         └─────────────────┬───────┴─────────────┘
                                         │
                                         ▼
                           normalized comparison result
                    (target-only / mapped-context / full-study)
                                         │
                         ┌───────────────┴────────────────┐
                         │                                │
                         ▼                                ▼
                coverage + provenance             human-readable Excel
                + core-index snapshot              (presentation only)
                         │
                         ▼
       completeness + source SHA + input SHA + artifact reopen
                         │
                         ▼
                  UNEXPLAINED = 0 ?
                    │             │
                  no              yes
                    │               │
                    ▼               ▼
       BLOCKED / UNRESOLVED /   PROMOTE active resources
       UNCOVERED / DIFFERENCE   workbook + dependency JSON
       留在 staging 并留证       + catalog + revision snapshot
```

流程图中的关键约束：

1. **Excel chain** 只负责从工作簿生成 dependency JSON 和 mapped-context；它不能生成 full-study universe。
2. **Rules-derived chain** 只读取 pinned rules/cache、规则快照和 fixture recipe；它不能读取 Excel dependency mapping、resolver 输出或 `core-index` 来补齐 domain。
3. `target-only` 是诊断 scope，可与另外两种 scope 一起进入比较，但不参与任何 dependency mapping 或 full-study universe 的生成。
4. `core-index` 只有在 full-study CORE run 后记录实际使用的 scenario、fixture、输入 SHA 和结果；它不向上游提供输入。
5. 任一 completeness、provenance、comparison 或 reopen 检查未通过，都只能生成 staging 证据，不得覆盖 active 资源。

### 21.10 本次流程图补充记录

[2026-12-07 gpt-6.2-sol undefined] 已按用户确认，将“pinned rules/cache → 双独立链 → CORE 对照 → normalized comparison → completeness/provenance/reopen gate → staging/promotion”的完整流程图加入本计划第 21.9 节。此次仅补充计划表达，未修改代码或运行验证；后续施工必须以该图和第 21 节的职责边界为实现契约。

### 21.11 程序、数据与结果文件夹架构

以下目录是本计划的目标架构。`scripts/`、`resources/`、`tests/fixtures/` 和 `docs/` 中的现有文件继续保留；标记为“计划新增”的文件或目录在施工完成前不得视为已实现。`build/` 为可重建的本地 staging/结果目录，默认不作为应用 active resource。

```text
CDISC-Rules-Checker/
├── AGENTS.md                                  # 项目入口约束
├── vendor/
│   ├── core/                                   # 固定 Verisian CORE SQL Engine（只读上游代码）
│   ├── RULES_REVISION.txt                      # 当前 rules/cache revision
│   └── ...
│
├── scripts/                                   # 规则更新、验证编排和报告生成程序
│   ├── generate_sdtm_cross_domain_evidence_workbook.py  # 计划新增：规则快照/工作簿生成
│   ├── build_domain_dependencies.py            # Excel → resolver dependency JSON
│   ├── build_core_rule_catalog.py              # rules snapshot → CORE catalog
│   ├── generate_sdtm_cross_domain_global.py    # 现有历史 corpus 生成器；后续拆出 rules-derived 模式
│   ├── generate_rules_derived_full_study.py    # 计划新增：rules/cache → full-study universe/manifest
│   ├── run_rules_evidence_update.py            # 计划新增：staging 全流程编排器
│   ├── compare_sdtm_cross_domain_scopes.py     # 计划新增：target/mapped/full 标准化比较
│   ├── build_sdtm_cross_domain_core_index.py   # CORE run 后生成逻辑索引
│   ├── query_sdtm_cross_domain_core_index.py   # CORE ID 查询
│   └── write_sdtm_cross_domain_comparison_xlsx.py # 计划新增：人工查看 Excel
│
├── resources/                                 # 应用 active 资源（仅 promotion 后更新）
│   ├── SDTMIG_CrossDomain_Rule_Evidence.xlsx  # active Excel evidence 入口
│   ├── sdtm-domain-dependencies.json          # Excel chain 的 resolver 映射
│   ├── core-rule-catalog.json                 # CORE ID 内容追溯目录
│   └── rule-evidence/                         # 计划新增：按 revision 的已发布快照
│       ├── index.json
│       └── <rules_revision>/
│           ├── SDTMIG_CrossDomain_Rule_Evidence.xlsx
│           ├── core-rules-snapshot.json
│           ├── rules-diff.json
│           └── validation-summary.json
│
├── tests/fixtures/sdtm_cross_domain/          # 测试数据与历史验证证据
│   ├── pilot/                                 # pilot fixture、manifest 和 CORE 对照
│   └── global/                                # 现有固定 3.2/3.3/3.4 corpus
│       ├── G-<version>-<target>/              # 物理 fixture 仍按 version + target 组织
│       ├── manifest.json
│       ├── resolver-audit.json
│       ├── core-summary.json
│       ├── coverage-report.json
│       └── core-index.json                    # CORE ID → scenario/evidence/fixture 索引
│
├── build/                                     # 计划中的本地 staging（可删除、可重建、默认不提交）
│   └── rules-evidence/<rules_revision>/
│       ├── 00-inputs/                          # source revision、commit、cache/workbook 输入 SHA
│       │   ├── rules-snapshot.json
│       │   ├── rules-inventory.json
│       │   └── source-provenance.json
│       ├── 10-workbook/                        # 工作簿候选与规则差异
│       │   ├── SDTMIG_CrossDomain_Rule_Evidence.candidate.xlsx
│       │   ├── rules-diff.json
│       │   └── workbook-reopen-check.json
│       ├── 20-excel-chain/                     # Excel-mapped-context 链
│       │   ├── sdtm-domain-dependencies.json
│       │   ├── dependency-provenance.json
│       │   └── mapped-context-manifest.json
│       ├── 30-full-study-chain/                # 独立 rules-derived full-study 链
│       │   ├── rules-derived-full-study-universe.json
│       │   ├── full-study-manifest.json
│       │   ├── fixture-recipes.json
│       │   ├── fixtures/                       # 本 revision 的 staging fixture
│       │   └── runs/                           # CORE full-study native output/log
│       ├── 40-target-only/                     # 诊断 scope，不参与 dependency 生成
│       │   ├── target-only-manifest.json
│       │   └── runs/
│       ├── 50-mapped-context/                 # Excel chain 的 CORE output
│       │   └── runs/
│       ├── 60-comparison/                     # 三 scope 标准化比较和 coverage
│       │   ├── normalized-comparison.json
│       │   ├── normalized-results.sqlite
│       │   ├── coverage-report.json
│       │   └── core-index.json                 # candidate/post-run index
│       ├── 70-reports/                         # 展示结果，不是事实来源
│       │   └── cross-domain-comparison.xlsx
│       ├── 80-gates/                           # 发布前门禁证据
│       │   ├── core-completeness.json
│       │   ├── provenance-check.json
│       │   ├── artifact-reopen-check.json
│       │   └── promotion-decision.json
│       └── 90-promotion/                       # promotion 清单和复制前后 SHA
│           ├── promotion-manifest.json
│           └── promoted-sha256.json
│
└── docs/
    ├── plans/                                 # 本计划及施工记录
    ├── decision.md                             # 架构和边界决策
    ├── update.md                               # issue、原因、建议和验证状态
    └── reversion.md                             # CORE/rules/cache 版本记录
```

目录职责和数据流对应关系：

| 区域 | 主要内容 | 生命周期 | 是否作为事实来源 |
| --- | --- | --- | --- |
| `scripts/` | 生成器、编排器、比较器和导出器 | 版本控制 | 是，定义可复现流程 |
| `resources/` | 已通过门禁的 active/版本化资源 | promotion 后更新 | 是，供应用或后续追溯使用 |
| `tests/fixtures/` | 固定历史 corpus 和已确认的测试证据 | 保留历史 | 是，作为固定回归输入；不由 `core-index` 重新推导 |
| `build/rules-evidence/<revision>/` | 当前 revision 的 staging 输入、运行结果和门禁 | 可重建 | 是当前 revision 的验证证据，但未 promotion 前不供应用读取 |
| `docs/` | 计划、决策、issue 和版本记录 | 追加历史 | 是流程和决策记录，不是运行时规则映射 |

特别约束：

- `20-excel-chain/` 与 `30-full-study-chain/` 必须分别保存输入 SHA、source pipeline 和 manifest，禁止共用一份 domain mapping 文件；
- `60-comparison/` 只能消费两条链和 target-only 的结果，不能反向修改任何输入；
- `70-reports/cross-domain-comparison.xlsx` 只用于人工查看，不得作为 expected result、dependency JSON 或 `core-index` 的输入；
- `90-promotion/` 的清单只有在 `UNEXPLAINED = 0` 或已有明确 disposition 后才允许执行，promotion 前 active 资源保持不变。
