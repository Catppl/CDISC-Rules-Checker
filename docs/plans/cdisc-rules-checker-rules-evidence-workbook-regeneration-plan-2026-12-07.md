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
- 规则更新后重新生成 rules-derived full-study manifest、resolver audit、CORE summary、coverage report 和 CORE ID logical index；
- 在文档中记录上游 tag/commit、rules revision、cache SHA、工作簿 SHA、生成器版本和自动比较结论。

### 非范围

- 不修改 `vendor/core` 中上游 CORE 业务代码；
- ~~不让生成器自动改写人工审核过的跨 domain 关系；~~
- 不把所有引用了多个变量的规则自动宣称为跨 domain 规则；
- 不把 CORE 内部 rule semantics 重新实现到应用中；
- 不在本计划中改变 Single Domain UI、resolver 运行逻辑或 CORE runner；
- 不删除旧 revision 的工作簿、manifest、coverage 或 core-index 快照。

## 4. 目标架构与数据流

规则更新的正式执行流程固定为两条独立链。比较集合由 rules snapshot/classification 决定，Excel evidence 只负责关联域 traceability，不决定哪些 CORE ID 进入比较。

```text
verisianHQ/cdisc-rules-engine tag/commit
        ↓
vendor/core + rules/cache + RULES_REVISION.txt
        ↓
rules snapshot + 全量 CORE inventory/classification
        ├──────────────────────────────────────┐
        ↓                                      ↓
Excel evidence parser                 independent full-study builder
        ↓                                      ↓
candidate workbook                    rules-derived full-study universe
        ↓                                      ↓
dependency JSON                       full-study manifest/fixture
        ↓                                      ↓
mapped-context CORE                   full-study CORE
        └──────────────────┬───────────────────┘
                           ↓
              compare rules-snapshot rule set
                           ↓
              MATCH / DIFFERENCE / BLOCKED
                           ↓
             completeness + provenance + reopen
                           ↓
                    UNEXPLAINED = 0 ?
                      ↓              ↓
                    no               yes
                      ↓              ↓
             留在 staging 并留证       PROMOTE
```

target-only 是额外的诊断 scope：可以从 target fixture 生成并参与结果比较，但不能参与 dependency mapping 或 full-study universe 的生成。

事实来源分工：

| 内容 | 来源 | 是否可自动生成 |
| --- | --- | --- |
| CORE ID、规则描述、scope、conditions、operations、Match Datasets | pinned CORE `list-rules` / rules cache snapshot | 是 |
| 全量 CORE ID 的比较资格和分类 | rules snapshot + classification gate | 是；不得由 Excel evidence 集合决定 |
| SDTMIG version、rules revision、cache SHA | `RULES_REVISION.txt`、cache 文件和 CORE 输出 | 是 |
| Excel evidence row、related domain、target-scoped mapping | Excel evidence parser 的精细推导 | 是 |
| full-study domain universe | 独立 rules-derived builder 的保守 superset 推导 | 是；不得复用 Excel pair mapping |
| target-domain comparison result | mapped-context/full-study CORE native result + canonical join key | 是 |
| fake fixture 是否足以观察目标行为 | 独立 fixture recipe 与真实 CORE 结果 | 需验证 |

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
    ├── validation-summary.json
    ├── core-index.json
    ├── full-study-manifest.json
    ├── promotion-manifest.json
    └── promotion-result.json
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

### 阶段 B：生成 rules snapshot、classification 和候选工作簿

示意命令：

```bash
python scripts/generate_sdtm_cross_domain_evidence_workbook.py \
  --core-python <python> \
  --core-script vendor/core/core.py \
  --cache-path vendor/core/resources/cache \
  --rules-revision "$(cat vendor/RULES_REVISION.txt)" \
  --previous-workbook resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx \
  --snapshot-output build/rules-evidence/<rules_revision>/00-inputs/rules-snapshot.json \
  --classification-output build/rules-evidence/<rules_revision>/00-inputs/rules-classification.json \
  --output build/rules-evidence/<rules_revision>/10-workbook/SDTMIG_CrossDomain_Rule_Evidence.candidate.xlsx
```

生成器首先调用 `list-rules` 获取 3.2、3.3、3.4 的规则元数据，建立全量 CORE inventory 和 classification。比较器后续必须遍历 classification 中的 `CROSS_DOMAIN_EVIDENCE` 与 `DYNAMIC` rule set；Excel 中是否有 evidence row 不能决定某个 CORE ID 是否进入比较。不能安全分类的规则进入 `BLOCKED`/`UNRESOLVED`，不能静默丢失。

### 阶段 C：在 staging 生成 Excel chain

所有 generator 必须接受显式输入和输出路径。不得默认读取 active workbook，也不得默认直接写入 `resources/`。至少提供以下接口：

```text
python scripts/build_domain_dependencies.py \
  --workbook build/rules-evidence/<revision>/10-workbook/SDTMIG_CrossDomain_Rule_Evidence.candidate.xlsx \
  --output build/rules-evidence/<revision>/20-excel-chain/sdtm-domain-dependencies.json \
  --rules-revision <revision> \
  --source-workbook-sha256 <sha256>

python scripts/build_core_rule_catalog.py \
  --rules-snapshot build/rules-evidence/<revision>/00-inputs/rules-snapshot.json \
  --output build/rules-evidence/<revision>/20-excel-chain/core-rule-catalog.json \
  --rules-revision <revision>
```

实现要求：

- `--workbook`、`--output` 是 staging 流程的显式参数；不提供时只允许在帮助信息中提示，不得隐式覆盖 active resource；
- 输出 JSON 必须写入 `rules_revision`、`source_pipeline`、source path（repo-relative）和输入 SHA；
- promotion 前任何脚本都不得写入 `resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx`、`resources/sdtm-domain-dependencies.json` 或 `resources/core-rule-catalog.json`；
- 当前 `build_domain_dependencies.py` 的硬编码输入/输出路径属于待改造项，实施时必须补齐 CLI 参数并添加路径隔离测试。

### 阶段 D：独立生成 rules-derived full-study chain

full-study builder 只接受 pinned rules/cache snapshot、classification 和 fixture recipe，不读取 Excel dependency JSON、resolver audit 或 core-index 来推导 domain：

```bash
python scripts/generate_rules_derived_full_study.py \
  --rules-snapshot build/rules-evidence/<revision>/00-inputs/rules-snapshot.json \
  --classification build/rules-evidence/<revision>/00-inputs/rules-classification.json \
  --fixture-recipes tests/fixtures/sdtm_cross_domain/recipes \
  --output-dir build/rules-evidence/<revision>/30-full-study-chain
```

Excel chain 采用精细的 target → related domain 推导；full-study chain 采用保守 superset 推导，宁可载入可能相关的 domain，也不得复用同一个 `extract_related_domains()` 或 pair mapping helper。两个 builder 的输出必须带不同的 `source_pipeline`，并通过测试证明删除 Excel evidence row 不会减少 rules-derived full-study universe。

### 阶段 E：执行三种 scope 并比较

1. 从 full-study manifest 生成 target-only、full-study 输入；从 Excel chain 生成 mapped-context 输入；
2. 使用固定 Verisian CORE SQL Engine 执行三种 scope；
3. 比较器从 rules snapshot/classification 取得 canonical comparison rule set，只比较 `CROSS_DOMAIN_EVIDENCE` 和 `DYNAMIC` rule set；
4. 每条比较的 canonical join key 为：

   ```text
   rules_revision + SDTMIG version + target domain + CORE ID
   ```

   `scenario_id` 只作辅助定位；Excel evidence sheet/row 只作可选 traceability，缺失 evidence reference 不能让 CORE ID 退出比较；
5. 保留 target-only、mapped-context、full-study 的 native status/reason、Issue identity、输入文件清单和 source pipeline；
6. 输出 `MATCH`、`DIFFERENCE`、`BLOCKED`、`UNCOVERED` 或 `UNRESOLVED`，不把缺少 Excel evidence 当作无事发生。

### 阶段 F：门禁、promotion 和 current pointer

1. 在 `build/rules-evidence/<revision>/80-gates/` 检查 rules snapshot completeness、两个 source pipeline、canonical comparison set、所有 artifact SHA 和 XLSX/JSON/SQLite reopen；
2. 失败项留在 staging，状态为 `BLOCKED`、`UNRESOLVED`、`UNCOVERED` 或 `DIFFERENCE`，不进入 promotion；
3. 在 staging 生成 `promotion-manifest.json`。它不是事后日志，而是本次 promotion 的权威执行清单和 release contract；所有 required artifact 必须属于同一个 `rules_revision`，并记录 source、destination、expected SHA-256、artifact role 和 required/optional；
4. 根据 `promotion-manifest.json` 预检所有 required source artifact：文件存在、source SHA 正确、revision 一致、destination 不越出项目允许路径；预检失败则 `promotion=FAILED`，不接触 current pointer；
5. 将 revision-specific artifact 写入 `resources/rule-evidence/<revision>/`，包括 workbook、dependency JSON、catalog、rules snapshot、validation summary、comparison summary、post-run core-index、regression manifest、promotion manifest 和 `promotion-result.json`（初始状态 `READY_TO_COMMIT`）；写入后逐项校验 destination SHA；
6. 在更新 active compatibility files 前先检查并处理未完成的 `promotion-journal.json`；确认没有未恢复事务后，使用 `temporary file → validate → atomic replace`，并在 journal 中逐项记录备份、旧 SHA、新 SHA 和替换状态。如任一替换失败，必须按 promotion journal 恢复旧 active compatibility files，再将 promotion 标记为 `FAILED`；
7. 再次验证整套正式 artifact：所有 current candidate 的 `rules_revision`、SHA、source pipeline、core-index、regression manifest 和 promotion manifest 互相一致；在此之前 `resources/rule-evidence/index.json` 仍保持旧 revision；
8. `resources/rule-evidence/index.json` 是 current revision 的唯一 commit authority；其 pointer switch 是本次 promotion 的最终 commit point。只有第 1–7 步全部成功后，才用临时 index + SHA 校验 + 原子替换更新 `active_revision` 及所有 current artifact paths；
9. pointer 切换前任一步失败时：`promotion=FAILED`、current pointer 保持旧 revision、旧 active revision 继续可用，不允许留下被默认查询/运行流程视为 current 的混合 revision；
10. `promotion-result.json` 必须在 pointer switch 前已写入并校验，记录 manifest SHA、全部 promoted artifact SHA、预定 commit point 和 promotion decision；pointer switch 时在新 `index.json` 中以 `promotion_state=PROMOTED`、commit point 和 result SHA 一并提交，因此 pointer 成功后不再依赖额外的必需写入；不得把后续观察错误静默改写为未发布；
11. `query_sdtm_cross_domain_core_index.py` 默认读取 `resources/rule-evidence/index.json` 指向的 current core-index，并通过 `--index` 支持历史 revision 查询；不得默认固定读取上一版 `tests/fixtures/sdtm_cross_domain/global/core-index.json`；
12. 新 revision 的 regression baseline 使用 `tests/fixtures/sdtm_cross_domain/regression/<rules_revision>/` 的版本化 manifest/fixture 引用；现有 `tests/fixtures/sdtm_cross_domain/global/` 作为历史 v1.0.0 corpus 保留，不静默覆盖；`resources/rule-evidence/index.json` 同时记录 current regression manifest；
13. promotion 完成后再更新 `docs/reversion.md`、`docs/decision.md` 和本计划的施工结果，记录 active pointer、promotion manifest/result、core-index 和 regression baseline。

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
- `promotion-manifest.json` schema、required/optional artifact 校验、revision 一致性和 expected SHA 校验稳定；manifest 缺项不得被 executor 猜测补齐。
- promotion manifest 不包含自身 SHA，也不把 result SHA 写回 manifest；验证 `manifest → result → index` 的单向哈希关系。

### 集成测试

- 使用固定 CORE CLI 输出验证 `list-rules → workbook draft`；
- 使用自动校验通过工作簿验证 `workbook → sdtm-domain-dependencies.json`；
- 验证 dependency JSON 与 workbook 的 revision/source SHA 一致；
- 重新生成 rules-derived full-study manifest、post-run core-index，确认 comparison rule set 中所有 CORE ID 均有结果或明确 BLOCKED/UNCOVERED；
- 对 representative scenarios 执行 resolver audit 和 mapped/full CORE 对照。
- successful promotion 后 pointer 切换到新 revision，所有 current artifact SHA 与 promotion manifest 一致；
- missing artifact、wrong SHA、revision mismatch、copy/write failure 和 active copy 中途失败时，pointer 保持旧 revision、旧 active 文件可用并完成恢复；
- promotion 后检查 workbook、dependency JSON、catalog、core-index、regression manifest 和 pointer 不存在 mixed revision。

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

1. 固定 `vendor/core`、rules/cache、`RULES_REVISION.txt`、上游 commit 和输入 SHA，生成 rules snapshot 与全量 CORE classification；
2. 定义 snapshot、classification、workbook、Excel dependency JSON、rules-derived full-study manifest、comparison result、core-index 和 promotion pointer schema；
3. 实现 evidence parser 和候选 workbook staging 输出，并验证生成 XLSX 可 reopen；
4. 实现 Excel chain：显式 `--workbook`/`--output` 的 dependency builder，禁止默认覆盖 active resource；
5. 实现独立 full-study builder：只读 rules snapshot/classification/fixture recipe，生成保守 rules-derived superset，不复用 Excel chain 的 domain 推导函数；
6. 实现 rules snapshot 驱动的 comparison rule set，使用 `rules_revision + SDTMIG version + target domain + CORE ID` 作为 canonical join key；
7. 实现 target-only、mapped-context、rules-derived full-study 三种 scope 的 CORE runner、结果标准化和差异分类；
8. 实现 rules snapshot completeness gate，验证每个 CORE ID 都分类为 `CROSS_DOMAIN_EVIDENCE`、`DYNAMIC`、`NON_CROSS_DOMAIN`、`BLOCKED` 或 `UNRESOLVED`；
9. 实现 post-run core-index、coverage、provenance 和人工查看 Excel，确保展示文件不反向驱动输入；
10. 实现 staging → gate → promotion：版本化 snapshot、current pointer、current core-index 和 regression baseline 均可追溯；
11. 用当前 revision 进行无行为变化回放，并用人为制造的新增/删除/修改/Excel 漏项 metadata fixture 验证 completeness、独立 full-study 和 comparison 漏项检测；
12. 在真实上游 rules 更新后执行完整流程，最后更新 `AGENTS.md`、`docs/reversion.md`、`docs/decision.md`、`docs/update.md` 和本计划的实际结果。

## 16. 验收标准

- [ ] rules snapshot 能枚举当前 revision 的全部 CORE ID；classification 集合与 snapshot 集合完全一致，不存在 silent omission。
- [ ] comparison rule set 由 rules snapshot/classification 生成，而不是由 Excel evidence 行集合生成；Excel 漏掉 CORE ID 时，该 CORE ID 仍进入 comparison 并被标记为 `UNCOVERED`/`BLOCKED`。
- [ ] Excel chain 和 rules-derived full-study chain 使用不同的 domain 推导模块；删除 Excel evidence row 不会减少 full-study universe，且 full-study builder 生成保守 superset。
- [ ] 所有 generator/builder/catalog 支持显式输入、输出和 source SHA 参数；staging 执行不会写入 active resource。
- [ ] 生成器位于 `scripts/`，可从固定 CORE CLI/cache 生成 raw snapshot、classification 和 candidate workbook。
- [ ] 当前 active 工作簿路径保持兼容，每个 rules revision 有独立快照、dependency JSON、full-study manifest 和 validation summary。
- [ ] 工作簿包含规则快照、跨域证据、单域建议、版本差异、自动异常和校验汇总。
- [ ] `BLOCKED`、`UNRESOLVED`、`UNCOVERED`、`DIFFERENCE` 不会被静默写成正常 context 或 PASS。
- [ ] 每次发布都能追溯上游 commit、rules revision、cache SHA、workbook SHA、两条 source pipeline、manifest SHA 和 generator version。
- [ ] canonical comparison key 为 `rules_revision + SDTMIG version + target domain + CORE ID`；`scenario_id` 只作辅助键，Excel evidence reference 只作可选 traceability。
- [ ] target-only、mapped-context、rules-derived full-study 的 CORE 结果均保留 native status/reason、Issue identity、输入文件清单和文件 SHA。
- [ ] `core-index.json` 仅在 CORE run 后记录实际 fixture/结果；不得作为 full-study domain universe 或 resolver mapping 的输入。
- [ ] promotion 后 `resources/rule-evidence/index.json` 明确指向 current core-index、regression manifest 和 active revision；查询工具默认读取 current pointer，并支持历史 index 显式查询。
- [ ] 新 revision regression baseline 使用版本化目录；现有历史 corpus 不被静默覆盖。
- [ ] 生成的 XLSX/JSON/SQLite 被 reopen 并验证 sheet、行数、状态、关键字段和 SHA；不以文件存在作为唯一证据。
- [ ] 现有 Full Study、Single Domain、Fake Engine、结果导出和完整回归测试不受影响。
- [ ] 真实规则更新完成后，`UNEXPLAINED = 0`，或每个例外均有明确 disposition、原生证据和可追溯原因。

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
rules snapshot + 全量 CORE classification
        ├───────────────┬────────────────┐
        ↓               ↓                ↓
Excel evidence   rules-derived     target-only
parser           full-study        diagnostic scope
        ↓               ↓                ↓
dependency JSON  full-study        CORE runs
        ↓         manifest/fixture       │
mapped-context CORE     CORE full-study │
        └───────────────┴────────────────┘
        ↓
比较 rules-snapshot rule set 对应的 target-only / Excel-mapped-context / full-study
        ↓
core-index/coverage/comparison → completeness/provenance/reopen → promotion
```

程序不要求用户逐条确认跨 domain 关系。无法安全推断的关系也不得被默认当作通过，而是自动标为 `BLOCKED` 或 `UNCOVERED`，由报告直接暴露。

### 17.2 三种运行范围必须区分

“target-only”存在一个容易混淆的含义，流程中固定记录以下三种 scope：

1. **target-only**：严格只载入目标 domain，用于观察缺少上下文时 CORE 的原生行为；
2. **Excel-mapped-context**：根据 `SDTMIG_CrossDomain_Rule_Evidence.xlsx` 生成的 target-scoped 关联文件清单，用于验证 Excel 关系是否足够；
3. **full-study**：根据当前 revision 的 rules-derived full-study manifest 指向的 fixture scenario，载入该 scenario 的完整 Study 文件；`core-index.json` 只在运行后记录实际使用的 fixture。

严格 target-only 与 full-study 出现 `SKIPPED`、缺少上下文或规则适用性差异并不自动代表失败。比较集合由 rules snapshot/classification 决定，而不是由 Excel evidence 行集合决定：

```text
rules snapshot 中的 CROSS_DOMAIN_EVIDENCE / DYNAMIC rule set
        ↓
对每个 rules_revision + SDTMIG version + target domain + CORE ID 比较
        ↓
Excel-mapped-context 的目标域结果
        ==
rules-derived full-study 的目标域结果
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
- `core-index.json` 不保存 XPT 内容，只保存 post-run 可追溯的 scenario、相对 fixture 路径、full-study manifest SHA 和实际输入文件 SHA；实际数据来自当前 revision 的 full-study manifest 指向的 fixture。
- index 顶层必须追加 `source_pipeline=rules-derived-full-study`、`rules_revision`、`rules_cache_sha256`、`source_full_study_manifest_sha256` 和实际输入清单 SHA；`source_workbook`/`source_workbook_sha256` 只能作为可选 traceability，不得成为 index 或 comparison 的必需输入。

### 17.4 自动生成和自动状态

生成器不再输出“待人工审核后才能发布”的正常门禁，而输出可机器判定的状态：

- `AUTO_MATCHED`：新旧规则结构和证据映射稳定；
- `AUTO_ADDED`：新 revision 新增 CORE ID/evidence；
- `AUTO_REMOVED`：旧 revision 有而当前 revision 没有；保留历史，但不进入当前 active mapping；
- `AUTO_CHANGED`：规则 hash、scope、conditions、datasets 或 relationship mapping 变化；自动进入重新验证矩阵；
- `BLOCKED`：没有可安全生成的 fixture/context 或外部前置条件缺失；
- `UNCOVERED`：rules snapshot classification 中应比较的 CORE ID 没有形成可比较的 mapped/full 结果；即使 Excel evidence 缺失，也必须保留该 CORE ID 并标记此状态；
- `ACCEPTED_DIFFERENCE`：已记录并接受的原生 CORE 差异，仅作为 disposition，不删除规则或证据。

### 17.5 规则更新后的实际顺序

1. 更新 `vendor/core`、rules/cache 和 `vendor/RULES_REVISION.txt`；
2. 在 staging 自动提取新 revision 的 CORE rule snapshot 和全量 classification；
3. 在 staging 生成新的 `SDTMIG_CrossDomain_Rule_Evidence.candidate.xlsx` 和规则差异；
4. 使用显式 `--workbook`/`--output` 从 candidate workbook 生成 staging dependency JSON；
5. 从 rules snapshot/classification 独立生成 rules-derived full-study universe、manifest 和 fixture；
6. 从 target fixture 生成 target-only，从 Excel chain 生成 mapped-context 输入；
7. 运行 target-only、Excel-mapped-context 和 rules-derived full-study CORE；
8. 按 rules snapshot/classification 的 comparison rule set 自动比较并输出 `MATCH`、`DIFFERENCE`、`BLOCKED`、`UNCOVERED`；
9. 生成 coverage、post-run core-index、标准化 comparison result 和人工查看 Excel；
10. 只有 completeness、traceability、provenance、reopen 和 comparison gates 通过后，才 promotion 新 revision 的资源和 current pointers。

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

### 18.2 full-study chain

这一链负责从 pinned rules/cache 独立确定完整 Study fixture 和 full-study 运行证据：

```text
rules snapshot + classification + fixture recipe
        ↓ independent full-study builder
rules-derived-full-study-universe.json
        ↓
full-study-manifest.json + fixture files
        ↓
CORE full-study run
        ↓
core-index.json（post-run traceability）
```

full-study builder 必须使用保守 superset 推导，不能读取 Excel dependency mapping、resolver 输出或 core-index 来决定 domain。`core-index.json` 仅记录 CORE ID、version、target、scenario、实际 fixture、输入 SHA、native status/reason 和 comparison status；它不负责计算 Single Domain 关联域，也不保存 XPT 内容。

### 18.3 两条链的共同锚点和独立性

两条链可以共享以下 canonical join key，但不能共享 domain mapping 实现：

```text
rules_revision
rules_cache_sha256
SDTMIG version
target domain
CORE ID
```

`scenario_id` 只作辅助键；`source_workbook_sha256` 和 Excel sheet/row/evidence reference 只作可选 traceability 字段，不能成为 CORE ID 进入比较的前提。

建议在两个 JSON 中分别写明：

```json
{
  "source_pipeline": "excel-dependency-mapping"
}
```

或：

```json
{
  "source_pipeline": "rules-derived-full-study"
}
```

这样可以防止后续维护时把 `sdtm-domain-dependencies.json` 和 `core-index.json` 当成同一份关系表。

### 18.4 正确的自动比较

验证编排器需要分别读取两条链的输出：

```text
Rules snapshot/classification:
  CROSS_DOMAIN_EVIDENCE / DYNAMIC rule set
      ↓ canonical join key
  comparison rule set

Excel chain:
  sdtm-domain-dependencies.json
      ↓
  mapped-context input scope

Full-study chain:
  full-study-manifest.json → scenario.fixture_path
      ↓
  full-study input scope

Post-run:
  full-study CORE result → core-index.json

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

只有当 rules snapshot comparison rule set 已完整建立、两条独立链都完成、且 Excel-mapped-context 与 rules-derived full-study 的目标域结果可解释时，才能判定 dependency update 完成；`core-index.json` 只能回指 full-study 运行所用的 fixture，不能反过来定义 full-study 的 domain 集合。

## 19. 当前实施状态（截至 2026-12-07）

状态标记：

- **已存在**：当前仓库已有对应文件或流程，但不代表本计划的全部增强能力已经完成；
- **部分实现**：已有固定 revision 的基础能力，但尚未接入规则更新自动流程；
- **未实现**：计划内容已设计，但仓库尚无对应实现。

| 计划内容 | 当前状态 | 当前证据/说明 |
| --- | --- | --- |
| 现有 `resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx` | 已存在 | 当前工作簿已纳入仓库，作为现有跨 domain 证据来源。 |
| `scripts/build_domain_dependencies.py` | 已存在 | 当前仍硬编码读取/写入 active resource；施工必须增加显式 `--workbook`/`--output`/revision/source SHA 参数和 staging 隔离门禁。 |
| `resources/sdtm-domain-dependencies.json` | 已存在 | 当前 Single Domain resolver 使用的映射文件；尚未形成每次 rules 更新自动重建、校验和回归的完整流程。 |
| `scripts/generate_sdtm_cross_domain_evidence_workbook.py` | **未实现** | 计划中的规则快照、工作簿生成、自动 diff 和异常输出脚本尚不存在。 |
| `resources/rule-evidence/` 版本化快照目录 | **未实现** | 当前没有 `index.json`、revision 子目录、raw snapshot、rules diff 和 validation summary。 |
| 从 CORE `list-rules` 自动生成规则快照 | **未实现** | 当前 `build_core_rule_catalog.py` 只生成 CORE 内容目录，不生成跨 domain 证据工作簿。 |
| rules snapshot 全量 CORE classification/comparison set | **未实现** | 当前没有独立的 `CROSS_DOMAIN_EVIDENCE`/`DYNAMIC` 比较集合；不能发现 Excel 漏掉但 rules/cache 已存在的 CORE ID。 |
| 工作簿新增规则快照/版本差异/自动异常 sheet | **未实现** | 当前工作簿没有本计划新增的自动化 sheet 和状态字段。 |
| 自动状态 `AUTO_MATCHED` / `AUTO_ADDED` / `AUTO_CHANGED` / `AUTO_REMOVED` | **未实现** | 当前没有规则 revision 生命周期 diff 实现。 |
| global corpus 生成和三 scope CORE 对照 | 部分实现 | 当前 revision 已有 global manifest、resolver audit、target-only/mapped-context/full-study 运行证据；尚未在 rules 更新后由工作簿生成器自动串联。 |
| `core-index.json` 当前 revision 索引 | 部分实现 | 当前索引已存在并可查询 CORE ID；后续需改为 post-run 索引，增加 `source_pipeline=rules-derived-full-study`、full-study manifest SHA 和 current pointer。 |
| rules-derived full-study manifest 装载 fixture | **未实现** | 当前固定 corpus 仍由 workbook-derived global generator 生成；尚无独立 rules/cache superset builder 和 post-run core-index 编排。 |
| Excel chain / full-study chain 独立 domain 推导逻辑 | **未实现** | 当前尚无独立 full-study builder；计划要求不得复用 Excel pair mapping，full-study 使用保守 superset。 |
| staging-safe generator CLI | **未实现** | `build_domain_dependencies.py` 等工具尚未统一支持显式输入/输出路径，仍有 active resource 硬编码边界。 |
| Excel-mapped-context 与 full-study 结果比较器 | **未实现** | 当前有固定 corpus 的比较产物，但没有本计划要求的双 JSON 来源标识、统一比较键和自动 `MATCH/DIFFERENCE/BLOCKED/UNCOVERED` 分类器。 |
| 跨 scope 标准化差异结果 | **未实现** | 当前 `core-summary.json` 和 `coverage-report.json` 是结构化摘要；单次 CORE run 虽会生成 `normalized-results.sqlite`，但尚无统一的跨 target-only/mapped-context/full-study comparison result JSON/SQLite。 |
| 人工查看用 Excel 差异报告 | **未实现** | 当前没有从跨 scope 标准化比较结果生成可筛选、可排序、便于人工查看的独立 XLSX 报告。 |
| rules revision 更新后的完整重建流程 | **未实现** | 尚未实现“更新 CORE → 生成工作簿 → 生成 dependency JSON → 生成 core-index → 重跑 CORE → 输出差异”的一键或可重复编排。 |
| current pointer 与 regression baseline 生命周期 | **未实现** | 尚无 `resources/rule-evidence/index.json` 驱动的 current core-index/query 默认入口和版本化 regression baseline promotion。 |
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
- full-study 链的 `full-study-manifest.json` 和 post-run `core-index.json`；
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

两条链只能在比较器通过 canonical `rules_revision`、SDTMIG version、target、CORE ID 汇合；`scenario_id` 和 Excel scenario/evidence reference 只作辅助 traceability。full-study 的 domain 集合不能由 Excel 间接决定。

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

#### 21.6.1 `promotion-manifest.json` 是权威 release contract

`promotion-manifest.json` 必须在 staging 中生成，并在 revision snapshot 中一并保存。它不是 promotion 完成后的被动记录，而是 promotion executor 唯一允许执行的 artifact 清单。至少包含：

```json
{
  "schema_version": 1,
  "promotion_id": "<unique-id>",
  "rules_revision": "<revision>",
  "source_staging_path": "build/rules-evidence/<revision>/",
  "artifacts": [
    {
      "role": "active-workbook",
      "source": "10-workbook/SDTMIG_CrossDomain_Rule_Evidence.candidate.xlsx",
      "destination": "resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx",
      "sha256": "<expected-sha256>",
      "required": true,
      "artifact_revision": "<revision>"
    }
  ],
  "current_pointer": {
    "destination": "resources/rule-evidence/index.json",
    "expected_active_revision": "<old-revision>",
    "new_active_revision": "<revision>"
  }
}
```

每个 artifact entry 至少记录：

- `role`：如 `active-workbook`、`active-dependency-json`、`active-core-catalog`、`revision-workbook`、`revision-rules-snapshot`、`revision-core-index`、`revision-regression-manifest`、`comparison-summary`；`promotion-manifest.json` 和 `promotion-result.json` 是 control files，不作为自身或相互循环哈希的普通 artifact entry；
- `source`：staging 内 repo-relative path；
- `destination`：正式 revision 目录或 active compatibility path；
- `sha256`：写入前必须匹配、写入后必须重新计算匹配；
- `required`：required artifact 任一缺失即不得 promotion，optional artifact 缺失必须显式记录；
- `artifact_revision`：必须与 manifest 顶层 `rules_revision` 一致；
- 可选的 `size_bytes`、`source_pipeline`、`content_type` 和 provenance 字段。

`promotion-manifest.json` **不得在自己的 `artifacts` 清单中登记自己的 SHA**，也不得把需要记录 manifest SHA 的 `promotion-result.json` 以 expected SHA 写回 manifest，避免自哈希或相互哈希循环。promotion executor 在 manifest 内容最终确定后计算 manifest SHA，由 `promotion-result.json` 记录 `promotion_manifest_sha256`，再由最终 `index.json` 记录 `promotion_manifest_sha256` 和 `promotion_result_sha256`。因此哈希方向固定为：

```text
promotion-manifest.json
        ↓ calculate SHA
promotion-result.json
        ↓ calculate SHA
index.json
```

manifest 本身的 SHA 仍必须纳入 promotion 记录，但只由 result/index 从外部引用，不能写回 manifest 自身。

#### 21.6.2 promotion 顺序和 commit point

正式 promotion 按以下语义执行：

```text
1. staging 中所有 artifact 已生成
2. completeness / provenance / comparison / reopen gates 全部通过
3. 按 promotion-manifest 校验 required source：存在、revision 一致、SHA 正确
4. 将 revision-specific artifact 写入 resources/rule-evidence/<revision>/
5. 重新校验每个 destination artifact 的 SHA
6. 用 temporary file → validate → atomic replace 更新 active compatibility files
7. 再次验证整套正式 artifact、manifest、SHA 和 revision 一致
8. 最后才 atomic replace resources/rule-evidence/index.json
```

第 8 步的 `index.json` pointer switch 是本次 promotion 的最终 commit point。在 pointer switch 之前，current revision 必须继续是旧 revision；新 revision 即使已经写入正式 revision 目录，也不能被应用或默认查询工具视为 current。

如果第 1–7 步任一步失败：

```text
promotion = FAILED
current pointer = old revision
old active revision = usable
```

如果 active compatibility path 已开始替换，必须使用 promotion journal/旧文件备份恢复旧路径，再返回 FAILED；不能留下 new workbook + old dependency/core-index 这种可被默认流程读取的混合状态。`promotion-result.json` 在 pointer switch 前以 `READY_TO_COMMIT` 写入并校验；pointer 的新内容同时提交 `promotion_state=PROMOTED`、完整 manifest SHA、promoted artifact SHA、commit point 和 result SHA，因此 pointer 成功后无需再执行一个可能失败的必需写入。

#### 21.6.3 current pointer 的完整引用集合

`resources/rule-evidence/index.json` 是唯一 current revision 入口和 commit authority，必须从同一 promotion manifest 解析并引用整套 current artifact：

```json
{
  "active_revision": "<revision>",
  "promotion_state": "PROMOTED",
  "commit_point": "<pointer-switch-id>",
  "promotion_manifest_path": "rule-evidence/<revision>/promotion-manifest.json",
  "promotion_manifest_sha256": "<sha256>",
  "promotion_result_path": "rule-evidence/<revision>/promotion-result.json",
  "promotion_result_sha256": "<sha256>",
  "workbook_path": "rule-evidence/<revision>/SDTMIG_CrossDomain_Rule_Evidence.xlsx",
  "dependency_json_path": "rule-evidence/<revision>/sdtm-domain-dependencies.json",
  "core_catalog_path": "rule-evidence/<revision>/core-rule-catalog.json",
  "core_index_path": "rule-evidence/<revision>/core-index.json",
  "regression_manifest_path": "rule-evidence/<revision>/full-study-manifest.json",
  "artifacts": {
    "workbook_sha256": "<sha256>",
    "dependency_json_sha256": "<sha256>",
    "core_catalog_sha256": "<sha256>",
    "core_index_sha256": "<sha256>",
    "regression_manifest_sha256": "<sha256>"
  }
}
```

默认运行和查询流程必须先解析该 pointer，再打开 workbook、dependency JSON、catalog、core-index、regression manifest 和其他 current artifacts；不能通过“最后复制了哪个文件”判断 current revision。

#### 21.6.4 promotion 测试要求

计划必须覆盖：

- **Successful promotion**：所有 required artifact 存在、revision 一致、SHA 正确；promotion 成功，pointer 切换到新 revision，所有 current artifact SHA 与 manifest 一致；
- **Failure before pointer switch**：分别模拟 missing artifact、wrong SHA、revision mismatch、copy/write failure；promotion 返回 FAILED，pointer 保持旧 revision，旧 active revision 仍可运行/查询；
- **No mixed revision**：发布后逐项检查 current pointer、`rules_revision`、artifact SHA、core-index、regression manifest 和 active compatibility files，禁止 new workbook + old dependency/core-index 的混合状态；
- **Rollback after prepared active copy**：在 active compatibility path 替换中途人为失败，验证 journal/备份恢复旧文件，且 pointer 不切换；
- **Manifest authority**：篡改或漏删 manifest artifact 时 promotion 必须失败，不能由 executor 自动补文件或根据目录猜测 release set。

#### 21.6.5 promotion journal 的 crash recovery

异常捕获回滚不能覆盖进程被 kill、机器断电或解释器崩溃的情况。`promotion-journal.json` 必须是可恢复状态记录，至少保存：

- `promotion_id`、`rules_revision`、manifest SHA；
- `state`：`PREPARING`、`WRITING_REVISION`、`PREPARING_ACTIVE`、`ACTIVE_REPLACEMENT`、`READY_TO_COMMIT`、`COMMITTED`、`FAILED`、`RECOVERED`；
- `expected_current_revision` 和 pointer 状态；
- 每个 active compatibility path 的旧文件路径/备份路径/旧 SHA、新 SHA、替换状态；
- journal 自身的更新时间和最后一个已完成步骤。

`resources/rule-evidence/index.json` 是唯一 commit authority。journal 状态、compatibility files 的最后修改时间、revision 目录是否存在，都不能取代 pointer 对 current revision 的判断。

在下一次 promotion 开始前，以及应用/默认查询流程准备读取 active compatibility files 前，必须先检查是否存在未完成 journal：

```text
检查 promotion-journal.json
        ↓
读取 index.json 的 active_revision
        ├── pointer = old revision
        │       ↓
        │   state ∈ {PREPARING_ACTIVE, ACTIVE_REPLACEMENT, READY_TO_COMMIT}
        │       ↓
        │   按旧文件备份恢复全部 active compatibility files
        │       ↓
        │   校验旧文件 SHA 与 old revision/index 一致
        │       ↓
        │   写入 RECOVERED，清理 incomplete marker
        │
        └── pointer = new revision
                ↓
            promotion 已提交，不得 rollback
                ↓
            校验 new revision 全部 artifact、manifest/result SHA 和 current pointer
                ↓
            补写/重建 journal 为 COMMITTED，或报告 POST_COMMIT_RECONCILIATION_REQUIRED
```

pointer 状态是唯一分流条件：

- **pointer 仍指向 old revision**：promotion 尚未提交，允许 rollback；只恢复旧 active compatibility files，不把新 revision 设为 current；
- **pointer 已切换到 new revision**：promotion 已提交，即使进程在 journal 标记 `COMMITTED` 前崩溃，也只能 roll forward/reconcile；不得恢复旧 active compatibility files，也不得把 pointer 改回 old revision；
- **pointer 缺失、损坏或既不匹配 old/new revision**：进入 `RECOVERY_BLOCKED`，停止默认读取和下一次 promotion，不得猜测 current revision。

恢复要求：

- 恢复必须是幂等的；重复启动/重复恢复不会破坏已恢复的旧文件；
- 旧备份缺失、旧 SHA 不匹配或 journal 与 pointer 状态矛盾时，不得猜测修复，必须停止并报告 `RECOVERY_BLOCKED`，保持 active 读取受保护；
- 只要 `index.json` 已经成功切换到 new revision，promotion 就已经提交；journal 是否已经写成 `COMMITTED` 只表示 journal 是否完成，不影响 commit authority。pointer 仍为 old revision 时，任何 `ACTIVE_REPLACEMENT` 都视为未提交事务并允许 rollback；
- crash recovery 不得把新 revision 的半套 compatibility files 当作 current，也不得删除历史 revision-specific artifacts。

相应测试必须覆盖：

- 进程在 workbook 替换后、dependency JSON 替换前被强制终止，且 pointer 仍为 old revision：下一次启动 rollback，恢复旧 active 文件、旧 pointer、旧 SHA 和旧 revision 可用；
- 进程在 pointer 已切换到 new revision、journal 尚未标记 `COMMITTED` 时被强制终止：下一次启动不得 rollback，必须校验 new artifact 并 roll forward/reconcile journal；
- journal 损坏、备份缺失、pointer 缺失或 old/new 不匹配时进入 `RECOVERY_BLOCKED`。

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
│           ├── promotion-manifest.json          # 权威 release contract
│           ├── promotion-journal.json           # active path 替换/恢复记录
│           ├── promotion-result.json            # FAILED/PROMOTED 与 commit point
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

### 21.12 施工前五项边界补充

#### 21.12.1 正式契约只保留新流程

§4、§7、§15、§16 已改为 rules-derived full-study、rules snapshot comparison set、staging CLI 和 promotion pointer 的唯一正式执行契约。旧的“Excel → global manifest → full-study”过程不再出现在这些正式章节；历史原因只保留在本节的修订记录和 `docs/update.md`，施工时不得按旧流程实现。

#### 21.12.2 comparison rule set 的唯一来源

比较器必须先读取 `rules-snapshot.json` 和 `rules-classification.json`，选出 `CROSS_DOMAIN_EVIDENCE` 与 `DYNAMIC` rule set，再为每个 CORE ID 建立比较任务。Excel evidence row 只用于提供 target-scoped related domain 和可选 traceability；Excel 漏掉某个 CORE ID 时，该 CORE ID 仍必须进入比较并最终显示 `UNCOVERED`、`BLOCKED` 或实际差异。

canonical join key 固定为：

```text
rules_revision + SDTMIG version + target domain + CORE ID
```

`scenario_id` 是辅助键；Excel sheet/row、evidence reference 和 workbook SHA 是可选追溯字段，不能作为比较任务存在与否的条件。

#### 21.12.3 两条链使用独立推导逻辑

- Excel chain 使用精细的 `target → related domain` 证据映射，服务 dependency JSON 和 mapped-context；
- full-study chain 从 rules/cache 构造保守的 rules-derived superset，服务 full-study manifest；
- 两条链不得共享 `extract_related_domains()`、pair mapping 或由 Excel 派生的 domain 集合；允许共享底层的文件读写、SHA 和 schema 工具，但不得共享决定 domain 选择的业务函数；
- 测试必须人为删除 Excel evidence row，确认 full-study universe 不减少，并能由 comparison rule set 暴露 `UNCOVERED`。

#### 21.12.4 staging CLI 是强制接口

所有生成器和 builder 都必须显式接收输入和输出：

```text
--rules-snapshot <path>
--classification <path>
--workbook <path>
--output <path>
--output-dir <path>
--rules-revision <value>
```

不同工具按职责选择适用参数，但不得把 `resources/` active 路径写死为默认输出。`build_domain_dependencies.py` 当前硬编码读取 active workbook 并直接写 active JSON，必须在施工中改为 staging-safe CLI，并通过“候选输入不会改变 active 文件”的回归测试。

#### 21.12.5 promotion 后的 current pointer 与 regression baseline

发布后的唯一 current 入口为：

```text
resources/rule-evidence/index.json
```

其中至少记录：

`active_revision`、`promotion_manifest_path`/SHA、workbook、dependency JSON、catalog、core-index、regression manifest 的 repo-relative path 和各自 SHA；完整 schema 与切换顺序以第 21.6.3 节为准。

- `query_sdtm_cross_domain_core_index.py` 默认解析该 pointer，并以 `--index` 查询历史 revision；不得默认固定上一版 `tests/fixtures/sdtm_cross_domain/global/core-index.json`；
- 新 revision 的 regression baseline 放在 `tests/fixtures/sdtm_cross_domain/regression/<rules_revision>/`，或由 revision snapshot 的 manifest 指向不可变 fixture 根目录；
- 现有 `tests/fixtures/sdtm_cross_domain/global/` 保留为历史 v1.0.0 corpus，不被新 revision 静默覆盖；
- promotion 必须同时更新 active pointer、core-index、regression manifest 和各自 SHA，任一 pointer/文件不一致即失败。

### 21.13 本轮施工前修订记录

[2026-12-07 gpt-6.2-sol undefined] 已根据施工前审阅完成五项计划收紧：清理 §4、§7、§15、§16 中的旧正式流程；把 comparison rule set 固定为 rules snapshot/classification；要求 Excel chain 与 full-study chain 使用独立 domain 推导逻辑和保守 superset；要求所有 builder 支持显式 staging CLI；固定 `resources/rule-evidence/index.json`、current core-index 和版本化 regression baseline 的 promotion 生命周期。`git diff --check` 已通过；本轮未修改代码、CORE、rules/cache 或 active resource，未运行软件测试和人工验证。

### 21.14 原子 promotion 修订记录

[2026-12-07 gpt-6.2-sol undefined] 已将 promotion 明确为一个完整 rules revision artifact set：`promotion-manifest.json` 作为权威 release contract，列出 required/optional artifact、source/destination、expected SHA-256 和 role；所有 source/destination、revision、SHA、active compatibility path 和 rollback 校验完成后，才原子切换 `resources/rule-evidence/index.json`。pointer switch 是最终 commit point；切换前失败保持旧 current revision 并恢复旧 active path，禁止 mixed revision。已补充 successful promotion、pointer 前失败、错误 SHA、revision mismatch、写入失败、回滚和 no-mixed-revision 测试要求。本次仅更新计划和记录，未实施代码、未修改 active resource、未运行 rules regeneration 或人工验证。

### 21.15 promotion 边界补充记录

[2026-12-07 gpt-6.2-sol undefined] 根据最新审阅补充两项边界：`promotion-journal.json` 必须支持进程崩溃/断电后的下一次启动恢复，未提交且 pointer 仍为旧 revision 时先恢复全部旧 active compatibility files；`promotion-manifest.json` 不得在自身 artifacts 中记录自身 SHA，也不得与 result 互相哈希，正式哈希链固定为 `manifest → result → index`。本次仅更新文档，未实施 promotion code、未修改 active resource、未运行 rules regeneration 或人工验证。

### 21.16 commit authority 修订记录

[2026-12-07 gpt-6.2-sol undefined] 明确 `resources/rule-evidence/index.json` 是唯一 commit authority。pointer 仍指向 old revision 时，未完成 promotion 才允许 rollback；pointer 已切换到 new revision 时，promotion 已经 committed，即使进程在 journal 标记 `COMMITTED` 前崩溃，也只能校验新 artifact 并 roll forward/reconcile journal，绝不能恢复旧 active compatibility files 或回切旧 pointer。pointer 缺失、损坏或无法匹配时进入 `RECOVERY_BLOCKED`。本次仅更新文档，未实施代码、未修改 active resource、未运行 rules regeneration 或人工验证。

### 21.17 冻结计划施工记录：§15 第 1–2 步

[2026-12-07 gpt-6.2-sol undefined] 已按冻结版 §15 开始施工，完成第 1–2 步的基础增量：

- 新增 `src/cdisc_rules_checker/rules_snapshot.py`，提供确定性 canonical JSON、文件/目录 SHA-256、pinned `list-rules` snapshot、逐版本 CORE classification 和 snapshot/classification ID completeness gate；动态 `RDOMAIN`、`RELREC`、`SUPP--`、study inventory 标记优先归入 `DYNAMIC`，静态 `datasets` 归入 `CROSS_DOMAIN_EVIDENCE`，无法安全推导显式归入 `BLOCKED`/`UNRESOLVED`。
- 新增 `scripts/generate_rules_snapshot.py`，支持真实 CORE CLI 和固定 JSON replay 两种输入，显式写入 snapshot/classification 输出路径；未写入 `resources/` active 路径。
- 扩展 `scripts/build_core_rule_catalog.py` 的 `--rules-snapshot` staging 输入，并在 catalog 中记录 rules revision、source pipeline 和 snapshot SHA。
- 新增 `tests/unit/test_rules_snapshot.py`，覆盖 static/dynamic/non-cross-domain、重复/缺失 CORE ID、ID mismatch、确定性和 JSON reopen。

验证结果：规则 snapshot focused tests 5/5 PASS；与既有 rule catalog focused tests 合计 8/8 PASS；Python 3.13 `compileall` 和 `git diff --check` PASS。直接读取当前固定 cache 的只读核对确认 3.2/3.3/3.4 为 509/548/562 条、合计 1619 个版本化 rule entry，classification completeness PASS。当前主机没有 Python 3.12 项目环境，且真实 CORE CLI 缺少 `dask`，因此真实 `list-rules` CLI 回放、candidate workbook、Excel dependency JSON、full-study 和 promotion 均未执行；未修改 `vendor/core`、rules/cache、resolver、active resource 或历史 fixture。下一步按 §15 第 3 步实现 evidence parser/candidate workbook，并保留上述环境阻塞状态。

[2026-12-07 gpt-6.2-sol undefined] 施工补充：固定 JSON replay 的 CLI 级验证已通过（3 个版本共 9 条输入，snapshot/classification/catalog 均可 reopen，classification 记录的 snapshot SHA 与实际文件一致）；错误 `rules_revision` 会使 catalog 构建失败。该 replay 不替代真实 CORE `list-rules`，后者待补齐 Python 3.12 与 CORE 依赖后执行。

[2026-12-07 gpt-6.2-sol undefined] 完整 unittest 收集复核：46 个用例中 2 个条件性真实 CORE 用例 SKIPPED，5 个既有应用/UI/IPC 用例因当前 Python 3.13 环境缺少 `PySide6` 导入失败；新增 snapshot/catalog focused tests 未出现失败。该结果记录为环境阻塞，不能宣称完整回归通过。

### 21.18 冻结计划施工记录：§15 第 3 步

[2026-12-07 gpt-6.2-sol undefined] 已完成候选工作簿/evidence parser 的基础增量：

- 新增 `scripts/rules_evidence_workbook.py`，从既有 `规则证据` 读取 version/CORE ID evidence 计数，并将 rules classification 与 baseline evidence 做独立追溯；不推导新的跨域业务语义。
- 新增 `scripts/generate_sdtm_cross_domain_evidence_workbook.py`，串联 snapshot/classification 与候选 XLSX 输出。候选工作簿保留原有 `单域建议`、`版本差异`、`规则证据`、`说明与来源`，新增 `规则快照`、`自动异常`、`校验汇总`；缺失 eligible evidence 标记 `UNCOVERED`，`BLOCKED`/`UNRESOLVED` 显式保留。
- 生成器拒绝把候选输出写入 `resources/`，保存后重新打开 XLSX，检查必需 sheet 和行数；机器 JSON 结果只记录候选状态与 SHA，不反向驱动 resolver 或 expected result。
- 新增 `tests/unit/test_rules_evidence_workbook.py`，覆盖 sheet/reopen、`UNCOVERED` 分类和 active resource 路径隔离；修复子流程 stdout 混入机器 JSON 的问题，候选 CLI 现在输出单一 JSON 结果。

验证结果：候选工作簿 focused tests 2/2 PASS；与 snapshot/catalog focused tests 合计 10/10 PASS；固定 JSON replay CLI 已生成候选 XLSX 并重新打开确认 7 个 sheet、行数和摘要；`ruff`、Python 3.13 `compileall`、`git diff --check` PASS。真实 CORE `list-rules`、全量 candidate workbook、active resource、Excel dependency JSON、full-study 和 promotion 仍未执行；当前环境依旧缺少 Python 3.12、`dask` 和 `PySide6`，因此完整回归/人工验收仍为 BLOCKED。下一步按 §15 第 4 步改造 `build_domain_dependencies.py` 为显式 staging CLI。

[2026-12-07 gpt-6.2-sol undefined] 第 3 步完成后的完整 unittest 收集为 48 个用例：2 个条件性真实 CORE 用例 SKIPPED，5 个既有 UI/IPC/app 用例因缺少 `PySide6` 导入失败；新增候选工作簿和 snapshot/catalog focused tests 均通过。该环境阻塞仍未改变，不能宣称完整回归通过。

### 21.19 冻结计划施工记录：§15 第 4 步

[2026-12-07 gpt-6.2-sol undefined] 已完成 Excel-mapped-context dependency builder 的 staging-safe 改造：

- `scripts/build_domain_dependencies.py` 现在强制接收 `--workbook`、`--output`、`--rules-revision` 和 `--source-workbook-sha256`，不再硬编码 active workbook 或 active dependency JSON。
- builder 先校验候选工作簿存在、源 SHA、`说明与来源`/`规则证据`/`单域建议` 必需 sheet，以及 `说明与来源!C8` 与目标 rules revision 一致，再生成 `schema_version=1`、`source_pipeline=excel-mapped-context`、源路径、源 SHA、revision 和版本/目标域映射的 staging JSON。
- 输出路径位于 `resources/` 时直接拒绝；候选工作簿生成器同步把目标 revision 写入 `说明与来源!C8`，保证后续 builder 有机器可读版本门禁。未执行 promotion，active resource 未修改。
- 新增 `tests/unit/test_domain_dependencies_builder.py`，覆盖 staging 输出、版本/目标域映射、错误 SHA、错误 revision 和 active 输出拒绝；`AGENTS.md` 项目结构已同步记录脚本和测试。

验证结果：dependency builder focused tests 2/2 PASS；与候选工作簿、rules snapshot、catalog focused tests 合计 12/12 PASS；真实当前工作簿 staging CLI 回放生成 3 个版本、171 个目标域映射，输出 JSON 可重新打开；`ruff`、Python 3.13 `compileall`、`git diff --check` PASS。active workbook 和 `resources/sdtm-domain-dependencies.json` 未产生 diff。完整 unittest 收集为 50 个用例，其中 2 个条件性真实 CORE 用例 SKIPPED、5 个 UI/IPC/app 用例因缺少 `PySide6` 导入失败；真实 CORE `list-rules`/full-study/promotion/Windows 人工验收仍受 Python 3.12、`dask`、`PySide6` 和未实现后续步骤限制，不能宣称整体完成。下一步按 §15 第 5 步实现独立的 rules-derived full-study universe/builder。

### 21.20 冻结计划施工记录：§15 第 5 步

[2026-12-07 gpt-6.2-sol undefined] 已完成独立 rules-derived full-study universe/manifest builder 的基础实现：

- 新增 `scripts/generate_rules_derived_full_study.py`，只读取 rules snapshot、classification 和显式 fixture recipe；不读取 Excel evidence、`sdtm-domain-dependencies.json`、resolver audit 或 `core-index.json`。
- 对每个 comparison-eligible 的 `rules_revision + SDTMIG version + target domain + CORE ID` 生成 candidate domain superset：包含规则结构声明的 related domain，并合并 recipe 声明的保守候选 domain；记录 rule hash、recipe、source SHA、rules cache SHA、推导原因和状态。
- 生成 `rules-derived-full-study-universe.json` 与 `full-study-manifest.json`。缺少匹配 recipe 标为 `BLOCKED`；recipe 存在但尚未提供生成 fixture path 标为 `UNEXECUTED`；已声明 path 也只标 `PENDING_REOPEN`，不伪造 fixture 已生成或 CORE PASS。输出目录拒绝位于 `resources/`。
- 新增 `tests/unit/test_rules_derived_full_study.py`，并同步更新 `AGENTS.md` 项目结构。当前只完成 metadata/manifest 施工基础，不改变生产 resolver、CORE、rules/cache 或 active resource。

验证结果：full-study builder focused tests 2/2 PASS；与前四步相关 focused tests 合计 14/14 PASS；CLI replay 生成 1 条 entry，universe/manifest 可重新打开且 manifest 回指 universe SHA；`ruff`、Python 3.13 `compileall`、`git diff --check` PASS。真实全量 rules snapshot、fixture 文件生成/read-back、CORE full-study、comparison、promotion 和 Windows 人工验收仍未执行，不能宣称 full-study 验证完成。下一步按 §15 第 6 步实现 rules snapshot 驱动的 comparison rule set。

### 21.21 冻结计划施工记录：§15 第 6 步

[2026-12-07 gpt-6.2-sol undefined] 已完成 rules snapshot 驱动 comparison rule set 的基础实现：

- 新增 `scripts/build_sdtm_cross_domain_comparison_set.py`，只读取 snapshot/classification，先执行 snapshot/classification revision 和 CORE ID 集合完整性校验，再为 `CROSS_DOMAIN_EVIDENCE`/`DYNAMIC` 生成 canonical comparison entry。
- canonical key 固定为 `rules_revision + SDTMIG version + target domain + CORE ID`；每条 entry 保留 rule hash、related domains、dynamic markers、状态和原因。Excel evidence 不作为输入门票，`excel_evidence` 仅预留为可选 traceability 字段。
- 输出带 `source_pipeline=rules-snapshot-comparison-set`、snapshot/classification 路径及 SHA，写入 `resources/` 时 fail closed；不运行 CORE、不修改 resolver、CORE、rules/cache 或 active resource。
- 新增 `tests/unit/test_comparison_rule_set.py`，覆盖 snapshot 驱动、Excel 可选、canonical key 和 revision mismatch；`AGENTS.md` 项目结构同步更新。

验证结果：comparison-set focused tests 2/2 PASS；与前五步相关 focused tests 合计 16/16 PASS；CLI/JSON reopen、`ruff`、Python 3.13 `compileall`、`git diff --check` PASS。尚未接入 target-only/mapped-context/full-study 的真实 CORE 输出，尚未生成标准化 comparison result、coverage、post-run core-index、人工查看 Excel 或 promotion；下一步按 §15 第 7 步实现三种 scope runner、结果标准化和差异分类。

### 21.22 冻结计划施工记录：§15 第 7 步基础实现

[2026-12-07 gpt-6.2-sol undefined] 已完成三种 scope 标准化比较 adapter 的基础实现：

- 新增 `scripts/compare_sdtm_cross_domain_scopes.py`，消费 rules snapshot 驱动的 comparison set 与 actual CORE results，不从 Excel evidence 生成比较任务。
- 对每个 canonical key 保留 target-only、mapped-context、full-study 的 native status/reason、目标域 issue identity（CORE ID、dataset、row、USUBJID）和原始 issue；`mapped/full` identity 一致但 target-only 或 native status/reason 不同时输出 `EXPECTED_CONTEXT_DIFFERENCE`，mapped/full identity 不一致输出 `DIFFERENCE`，缺少 scope 输出 `UNCOVERED`，执行错误输出 `BLOCKED`。
- 输出带 comparison-set/actual-results SHA 和 `unexplained` 汇总；写入 `resources/` 时 fail closed。此步未运行 CORE，也未生成 SQLite/XLSX 或 post-run core-index。
- 新增 `tests/unit/test_scope_comparison.py`，覆盖预期 context 差异、mapped/full identity 差异和缺 scope；`AGENTS.md` 项目结构同步更新。

验证结果：scope comparison focused tests 2/2 PASS；与前六步相关 focused tests 合计 18/18 PASS；`ruff`、Python 3.13 `compileall`、`git diff --check` PASS。真实三 scope CORE runner、标准化全量 comparison、coverage、core-index、人工查看 Excel、promotion 和 Windows 人工验收仍未执行。下一步接入现有 CORE runner 输出，并继续 §15 第 8 步的 rules snapshot completeness gate。

### 21.23 冻结计划施工记录：§15 第 8 步基础实现

[2026-12-07 gpt-6.2-sol undefined] 已完成 rules snapshot completeness gate 的基础实现：

- 新增 `scripts/validate_rules_evidence_completeness.py`，读取 snapshot、classification 和 comparison set，校验三者 `rules_revision` 一致、snapshot/classification ID 集合一致、每条 classification 使用允许状态，并按 canonical key 检查所有 eligible CORE entry 均进入 comparison set且没有额外 entry。
- gate 失败时先写出 `rules-evidence-completeness` 报告，再以非零错误退出；不读取 Excel evidence，不修改任何 active resource。
- 新增 `tests/unit/test_rules_evidence_completeness.py`，覆盖完整集合 PASS 和 comparison key 缺失 FAIL；`AGENTS.md` 项目结构同步更新。

验证结果：completeness focused tests 2/2 PASS；与前七步相关 focused tests 合计 20/20 PASS；`ruff`、Python 3.13 `compileall`、`git diff --check` PASS。尚未对真实全量 rules snapshot、三 scope CORE、coverage/core-index、人工查看 Excel 或 promotion 执行该 gate。下一步将 gate 接入 staging 编排，并补齐 §15 第 9 步 post-run core-index、coverage、provenance 和人工查看 Excel。

### 21.24 冻结计划施工记录：§15 第 9 步基础实现

[2026-12-07 gpt-6.2-sol undefined] 已完成 post-run core-index 和人工查看 Excel 的基础实现：

- 新增 `scripts/build_rules_derived_core_index.py`，只消费 rules-derived full-study manifest、实际三 scope CORE results 和 normalized comparison，按 CORE ID 保留 version/target/scenario/fixture、scope status/reason、comparison status 和输入 SHA；不决定 full-study domain universe。
- 新增 `scripts/write_sdtm_cross_domain_comparison_xlsx.py`，从 normalized comparison 生成 `Summary` 和 `Comparison` 两张人工查看表，写入后重新打开验证 sheet；展示文件不反向驱动 expected、dependency JSON 或 core-index。
- 两个输出均拒绝写入 `resources/`；`generate_rules_derived_full_study.py` 的 manifest entry 同步带 deterministic `scenario_id`，供 post-run 回指。
- 新增 `tests/unit/test_post_run_artifacts.py`，`AGENTS.md` 项目结构同步更新。

验证结果：post-run artifact focused tests 1/1 PASS；与前八步相关 focused tests 合计 21/21 PASS；`ruff`、Python 3.13 `compileall`、`git diff --check` PASS。尚未运行真实 full-study CORE、标准化 SQLite、完整 coverage、promotion 或 Windows 人工验收。下一步按 §15 第 10 步实现 staging → gate → promotion 编排和 atomic promotion contract 的代码。

### 21.25 冻结计划施工记录：§15 第 10 步基础实现

[2026-12-07 gpt-6.2-sol undefined] 已完成 atomic promotion executor 的基础实现：

- 新增 `scripts/promote_rules_evidence.py`，按 `promotion-manifest.json` 校验 required source、artifact revision、source SHA、destination SHA 和 current pointer expected revision；manifest 禁止把自身或 `promotion-result` 列入 artifacts。
- promotion 顺序固定为 revision-specific artifact 写入/校验 → active compatibility path 备份并 temp/atomic replace → 生成并校验 `promotion-result.json` → 最后 atomic replace `resources/rule-evidence/index.json`。pointer switch 是唯一 commit point。
- `promotion-journal.json` 记录旧/新 pointer 和 active path backup。`recover()` 根据 pointer 分流：仍为 old 时恢复旧文件，已为 new 时只 roll forward/reconcile 为 `COMMITTED`，不回滚旧 active；异常/备份缺失不猜测修复。
- 新增 `tests/unit/test_promotion.py`，覆盖成功发布、错误 SHA、active replacement 失败回滚和 pointer 已切换后的 crash roll-forward；本轮所有测试使用临时 root，未修改当前 active resource。

验证结果：promotion focused tests 4/4 PASS；与前九步相关 focused tests 合计 25/25 PASS；`ruff`、Python 3.13 `compileall`、`git diff --check` PASS。尚未接入完整 staging 编排、真实 rules revision artifact、optional artifact、current pointer 全量资源引用、真实 promotion 或 Windows 人工验收；下一步按 §15 第 11 步做当前 revision 无行为变化回放和 metadata 漏项回归。

### 21.26 冻结计划施工记录：§15 第 11 步最小 metadata replay

[2026-12-07 gpt-6.2-sol undefined] 已完成当前 revision 生命周期变化的最小回放测试：

- 新增 `tests/unit/test_rules_evidence_revision_replay.py`，以独立 snapshot/classification fixture 验证正常 revision gate、增加 eligible CORE 后 stale comparison set 被拒绝、删除 classification entry 时 snapshot/classification ID gate 被拒绝。
- 同一回放通过 full-study builder 生成 metadata，确认不提供 Excel evidence 不会减少 rules-derived entry；未重新生成或覆盖现有 global XPT corpus。
- 此步仍未执行真实上游 rules update、真实 CORE 或 promotion；不修改 `vendor/core`、rules/cache、resolver 和 active resource。

验证结果：revision replay focused tests 2/2 PASS；与第 1–10 步相关 focused tests 合计 27/27 PASS；`ruff`、Python 3.13 `compileall`、`git diff --check` PASS。真实 Python 3.12/CORE `dask` 环境回放、全量 fixture read-back、三 scope CORE、coverage、Windows 人工验收和正式 promotion 仍待完成。下一步按 §15 第 12 步执行真实上游 revision 流程后更新全部项目记录。

### 21.27 冻结计划施工记录：§15 第 12 步环境门禁

[2026-12-07 gpt-6.2-sol undefined] 已完成当前环境的真实流程前置检查，但未伪造执行第 12 步：

- 当前 Python 为 3.13；项目所需 Python 3.12 环境未配置。Verisian CORE SQL CLI 导入缺少 `dask`，UI/IPC/app 测试导入缺少 `PySide6`，因此真实 `list-rules`、全量 candidate workbook、full-study CORE、三 scope comparison 和正式 promotion 均无法执行。
- 完整 unittest 收集为 65 个用例：2 个条件性真实 CORE 用例 SKIPPED，5 个 UI/IPC/app 模块因缺少 `PySide6` 导入失败；此前新增规则更新 focused tests 27/27 PASS；`ruff`、Python 3.13 `compileall`、`git diff --check` PASS。
- 依据环境门禁，本轮不安装/切换运行时、不修改 `vendor/core`、rules/cache、resolver 或 active resource；现有 staging-safe 代码和所有阻塞证据保留。待 Python 3.12、CORE `dask` 与 PySide6 具备后，从真实 rules snapshot 重新执行 §15 第 1–12 步，并补齐 native CORE、fixture read-back、coverage、Windows 人工验收和 promotion result。

### 21.28 §15 staging 编排补充

[2026-12-07 gpt-6.2-sol undefined] 新增 `scripts/run_rules_evidence_update.py`，将已实现的 metadata 阶段按计划顺序串联：snapshot/classification → catalog → candidate workbook → Excel dependency JSON → rules-derived full-study universe/manifest → snapshot comparison set → completeness gate；若显式提供 actual CORE results，则继续生成 normalized comparison、post-run core-index 和人工查看 Excel。编排器要求非 `resources/` staging root，默认只生成 staging 结果并保持 `promotion=NOT_STARTED`，不会自动修改 active resource。

固定 JSON replay 已验证该入口能够生成各阶段 artifact，completeness gate PASS，candidate workbook 的 `UNCOVERED` 状态被保留，且 active resource 路径未改变。新增 orchestrator test 1/1 PASS；`ruff`、compileall、`git diff --check` PASS。真实 `list-rules`、CORE 三 scope、fixture read-back、promotion 和 Windows 人工验收仍受环境门禁限制。

### 21.29 §15 三 scope CORE runner 与 current-index 查询补充

[2026-12-07 gpt-6.2-sol undefined] 新增 `scripts/run_rules_evidence_scopes.py`，把两条独立 metadata chain 接入真实执行阶段：mapped-context 只读取 staging Excel dependency JSON，full-study 只读取 rules-derived full-study manifest，comparison expected key 仍只来自 rules snapshot/classification；按 version/target/scenario 聚合 manifest entries 时保留全部 CORE ID，并记录每个 scope 的输入文件、SHA、native status/reason、Issue identity 和 `BLOCKED`/`UNCOVERED`。新增 `tests/unit/test_rules_evidence_scopes.py` 覆盖聚合和独立选域；当前 pointer 查询新增 `tests/unit/test_core_index_query.py`，默认只解析 `resources/rule-evidence/index.json` 的 `PROMOTED` current pointer，历史索引必须显式 `--index`。

验证结果：使用临时 Python 3.12 conda 环境安装固定 `vendor/core/requirements.txt`，真实 `list-rules` 成功取得 3.2/3.3/3.4 共 509/548/562 条（1619 条）；staging candidate workbook、dependency JSON、rules-derived full-study manifest、comparison set 和 completeness gate 均生成并 reopen，其中 comparison set 268 个 canonical key、completeness gate PASS。使用现有 global fixture 的代表性 `G-3.2-AE` 执行 target-only、mapped-context、full-study 三 scope，三者 CORE 均 `COMPLETED`，mapped/full 目标行为为 `PASS_WITH_NATIVE_REASON_DIFFERENCE`，差异为 native reason，不是 target Issue identity 差异；target-only 的上下文不足原生状态已保留。全量 runner 尚未执行：当前 recipe/fixture matrix 仍有 BLOCKED/UNEXECUTED 条目，单场景结果不能替代全局覆盖。首次 sandbox 运行遇到 pgserver runtime/psutil 权限错误，已在外部批准环境重跑；未修改 `vendor/core`、rules/cache、resolver、active resource 或历史 fixture。

回归补充：runner/query 新增后 rules-evidence focused suite 为 30/30 PASS；完整 unittest 收集为 69 个，64 个通过，5 个 UI/IPC/app 模块因临时环境缺少 `PySide6` 导入失败。`ruff`、compileall、`git diff --check` 均通过。该环境性失败不改变 `UNEXPLAINED` 尚未归零、全量 CORE 未完成和 promotion 未执行的结论。

### 21.30 target pattern 安全门禁补充

[2026-12-07 gpt-6.2-sol undefined] 真实 v1.0.0 snapshot 回放发现 `ALL`、`SUPP--`、`AP--` 等值是 target pattern，不能直接作为三 scope CORE 的 concrete target。已收紧 comparison/full-study builder：具体 domain 才生成 READY/PENDING_REOPEN，pattern 额外生成 `<UNRESOLVED>`/`BLOCKED` entry，并保留 `target_domain_pattern`；不删除规则、不把 pattern 当作 PASS。

验证结果：target-pattern focused regression 通过；重新生成的 268 个 eligible comparison entry 中 165 个 concrete READY、103 个 pattern UNRESOLVED；full-study 对应 165 个 PENDING_REOPEN、103 个 BLOCKED。该门禁解释了为什么全量 `UNEXPLAINED` 仍不能归零：pattern 必须由独立 study domain inventory/fixture recipe 展开后才可执行。

计数修正：target-pattern 测试加入后，当前 rules-evidence focused suite 为 34/34 PASS；完整 unittest 当前为 73 个（68 PASS、5 个 `PySide6` 导入错误）。

### 21.31 独立 domain inventory 展开与全局 coverage 结论

[2026-12-07 gpt-6.2-sol undefined] 为避免把 `ALL`/`SUPP--`/`AP--` 当作可执行 target，full-study builder 现在从独立 fixture recipe 构造 `domain_inventory`，comparison builder 可显式消费该 inventory 展开 pattern；rules snapshot/classification 仍是 comparison rule set 的唯一来源，inventory 不会新增或删除 CORE ID。

当前固定 v1.0.0 recipe inventory 将 268 个 eligible entry 展开为 2189 个 concrete comparison key，2171 个可执行、18 个仍为 `UNRESOLVED/BLOCKED`。将现有 global CORE summary（同 rules revision、仅作为历史 evidence replay）转换为新 scenario key 后，normalized comparison 为 `MATCH=1193`、`EXPECTED_CONTEXT_DIFFERENCE=201`、`UNCOVERED=795`，因此 `UNEXPLAINED=795`。这证明历史 corpus 不能替代按 rules snapshot key 全量重跑：旧 summary 未保存新发现 CORE/target 组合的 native outcome。该结果已写入 staging comparison、post-run core-index 和人工 Excel，未进入 active resource/promotion。
[2026-12-07 gpt-6.2-sol undefined] completeness gate 同步收紧为 rule-ID 覆盖门禁：它检查每个 snapshot/classification comparison-eligible `(SDTMIG version, CORE ID)` 在 comparison set 至少出现一次，并检查 comparison key 的 revision、重复和非法结构；具体 pattern→concrete target 的展开由 comparison set 使用独立 inventory 完成，gate 不复用第二套展开算法。固定 JSON orchestrator replay 已验证 inventory-expanded comparison（64 个 concrete key）仍能通过 completeness gate。

### 21.32 全量三 scope CORE 回放与 dynamic 修正

[2026-12-07 gpt-6.2-sol undefined] 在批准的外部隔离环境完成固定 v1.0.0 global XPT corpus 的全量三 scope CORE 回放：rules-derived manifest 产生 2189 个 comparison key，171 个 concrete scenario 全部有三 scope run；3 个无 concrete target 的 dynamic scenario 作为 blocked entries 保留。初版 runner 发现 9 个 RELREC target identity difference，定位为 mapped-context 没有执行 RDOMAIN dynamic discovery，而不是 CORE rule semantics。

已修正 runner：mapped-context 仍从 staging dependency JSON 读取静态域，并对 dynamic/RELREC 通过现有 `resolve_preview`/`relationship_reader` 读取 fixture 的 RDOMAIN；full-study 仍只读取独立 rules-derived manifest。重跑 `F-3.2-RELREC`、`F-3.3-RELREC`、`F-3.4-RELREC` 后，normalized comparison/core-index/人工 XLSX 已重新生成并 reopen：`MATCH=1811`、`EXPECTED_CONTEXT_DIFFERENCE=360`、`DIFFERENCE=0`、`UNCOVERED=18`，`UNEXPLAINED=18`。剩余 18 条均为 dynamic rule 无 concrete target/inventory（含 AP-- 或无 target pattern），不是被静默遗漏；因此尚未进入 promotion。

### 21.33 runner semantic summary 收紧

[2026-12-07 gpt-6.2-sol undefined] 发现 runner 自身的 scenario summary 仍将 native status/reason difference 计为 failed，已在 `run_rules_evidence_scopes.py` 中改为与 normalized comparator 一致：先比较 target Issue identity，identity 相同但 native status/reason 不同记为 `PASS_WITH_NATIVE_REASON_DIFFERENCE`，只有 identity 不同才记为失败。新增对应单元测试，focused suite 达到 34/34 PASS。最终全量 normalized artifact 保持 `DIFFERENCE=0`、`UNEXPLAINED=18`；18 条 unresolved dynamic key 仍是唯一 comparison 缺口。
[2026-12-07 gpt-6.2-sol undefined] §15 promotion recovery 增量实现完成：`promote_rules_evidence.py` 在下一次 promotion 前先处理 incomplete journal；当 `resources/rule-evidence/index.json` 已指向新 revision 时，先验证 pointer 引用的 promoted artifact、manifest/result 和 SHA，再只 roll forward/reconcile journal，禁止回滚已提交 revision；pointer 仍为旧 revision 时才按备份恢复旧 active compatibility files。新增 promotion focused tests 后为 6/6 PASS；`ruff`、compileall、`git diff --check` PASS。真实 active promotion、强制 kill/断电现场验证仍未执行。
[2026-12-07 gpt-6.2-sol undefined] 回归计数修正：promotion recovery 增加 2 个测试后，Python 3.12 环境完整 unittest 为 75 个用例、70 个通过、5 个因缺少 PySide6 导入失败；promotion focused 6/6、rules-evidence focused 18/18 PASS。旧的 73 个用例记录保留为历史，不再作为当前摘要。
[2026-12-07 gpt-6.2-sol undefined] §15 动态 target pattern 增量：classification 保留 `domain_exclusions`；当 rules-derived 独立 inventory 足够时，comparison/full-study builder 可按 inventory 减去 `SUPP--`、`RELREC` 等排除模式生成 concrete target。当前临时 recipe 仅含 DS，不能安全扩展 15 条排除规则；现有全量 `UNEXPLAINED=18` 不因此伪造归零。`AP--` 仍需独立 AP fixture/inventory。相关 focused tests 13/13 PASS。
[2026-12-07 gpt-6.2-sol undefined] 回归计数再次修正：动态排除模式展开新增 2 个测试后，当前 Python 3.12 完整 unittest 为 77 个用例，72 个通过，5 个因缺少 PySide6 导入失败；此前 75 个记录保留为历史。
[2026-12-07 gpt-6.2-sol undefined] 环境门禁更新：隔离 Python 3.12 环境已安装 `PySide6-Essentials`，使用 `QT_QPA_PLATFORM=offscreen` 执行完整 `tests/unit`，106/106 PASS；`ruff`、compileall、`git diff --check` PASS。PySide6 不再是当前阻塞。rules-derived inventory 不足导致的 18 个 comparison unresolved、真实全量重跑和 promotion 仍未完成。
[2026-12-07 gpt-6.2-sol undefined] 全量 inventory 回放结果：从现有物理 fixture 生成独立临时 recipe inventory 后，三 scope CORE 完成 174 scenario entries；comparison set 2,906 keys（2,903 READY，3 个 AP-- unresolved）。重新标准化并生成 post-run core-index/人工 XLSX：MATCH=2,342、EXPECTED_CONTEXT_DIFFERENCE=558、DIFFERENCE=0、UNCOVERED=6、UNEXPLAINED=6。剩余 6 条为 CORE-000235 在 3 个 SDTMIG 版本的 AP-- pattern，当前 fixture inventory 无 AP domain；按计划保持 BLOCKED，不创建伪造 fixture 或 promotion。
[2026-12-07 gpt-6.2-sol undefined] row-offset 比较测试加入后，隔离 Python 3.12 + PySide6-Essentials、`QT_QPA_PLATFORM=offscreen` 下完整 `tests/unit` 107/107 PASS；`ruff`、compileall、`git diff --check` PASS。6 个 AP-- unresolved 仍阻止 promotion。
[2026-12-07 gpt-6.2-sol undefined] classification 新增 `domain_exclusions` 后，`CLASSIFICATION_SCHEMA_VERSION` 已升为 2；下一次 staging 必须重新生成 classification 并重新记录 source SHA，禁止把 schema 1 artifact 与新 builder 混用。完整回归仍为 107/107 PASS。
[2026-12-07 gpt-6.2-sol undefined] AP-- rule-specific validation 已推进：新增 `scripts/generate_core_000235_fixture.py` 和 `tests/fixtures/sdtm_cross_domain/rules/CORE-000235/`，3 个版本 XPT 全部 read-back PASS。真实三 scope CORE 结果均为 target-only/mapped-context 报 CORE-000235、full-study 不报；因此将原 6 个 AP-- unresolved 收敛为 3 个可复现 `DIFFERENCE`（每版一条），明确证据为 Excel dependency chain 未选择 DM/POOLDEF。补齐 evidence/workbook 或明确不支持前，UNEXPLAINED 不得归零、不得 promotion。
[2026-12-07 gpt-6.2-sol undefined] APDM rule-specific fixture generator unit test 已通过；完整 unittest 更新为 108/108 PASS。`CORE-000235/AP--` 的三版本 evidence 已从 UNRESOLVED 变为可复现 DIFFERENCE，等待 evidence/workbook 决策，不得 promotion。
[2026-12-07 gpt-6.2-sol undefined] §15 第 4 步补充：当 rules snapshot 中的 target pattern 需要规则专用 fixture 承载时，`scripts/augment_rule_specific_workbook.py` 只对 staging candidate workbook 做可追溯追加，不覆盖原始 evidence workbook。`run_rules_evidence_update.py --rule-specific-manifest` 将 augmented workbook 作为 dependency builder 的实际输入，并以 augmented workbook SHA 写入 dependency provenance；若仍使用原始 candidate SHA，staging 必须 fail closed。

验证结果：`CORE-000235` 的 3.2/3.3/3.4 APDM rule-specific fixture 均 read-back PASS。补充后的 staging dependency JSON 对每个版本选择 APDM、DM、POOLDEF；固定 CORE SQL Engine 的 target-only/mapped-context/full-study 三 scope 中，mapped/full 均 `SUCCESS` 且 target 结果 3/3 `PASS`。本次只验证 rule-specific staging 路径，未 promotion active resources；全局 comparison 未全部归零前仍不得发布。

[2026-12-07 gpt-6.2-sol undefined] 本次增量回归：隔离 Python 3.12 + PySide6-Essentials、`QT_QPA_PLATFORM=offscreen` 下完整 `tests/unit` 为 110/110 PASS；`ruff check scripts src tests/unit`、Python `compileall` 和 `git diff --check` 均 PASS。实际 CORE 证据在未提交 working tree 中产生，`validation-summary.json` 保留当前 HEAD SHA 并明确标注 working-tree 状态；active resources、vendor/core、rules/cache 未修改。
[2026-12-07 gpt-6.2-sol undefined] §15 implementation update：rule-specific staging path已接入并通过真实验证。新增 `scripts/augment_rule_specific_workbook.py`、`scripts/generate_core_000235_fixture.py` 及对应测试；`run_rules_evidence_update.py` 支持可选 rule-specific manifest，并以 augmented workbook 的实际 SHA 生成 dependency provenance。CORE-000235/APDM 三版本 mapped-context/full-study 3/3 PASS，完整 `tests/unit` 110/110 PASS，ruff、compileall、diff check PASS。该结果只关闭 APDM staging 子问题；全局 comparison、所有 required artifact 的 promotion 和人工验收仍未完成，不能标记计划整体完成。
[2026-12-07 gpt-6.2-sol undefined] provenance 回归补充：新增 orchestrator rule-specific augmentation test，确认 dependency JSON 的 `source_workbook_sha256` 等于 augmented workbook 实际 SHA，且 APDM 映射存在。隔离 Python 3.12 + PySide6-Essentials 完整 `tests/unit` 更新为 111/111 PASS；ruff、compileall、diff check 仍 PASS。
[2026-12-07 gpt-6.2-sol undefined] §15 第 9 步 coverage 补齐：新增 `scripts/build_rules_derived_coverage.py`，从独立 `full-study-manifest.json` 与标准化 comparison 生成 staging coverage JSON，记录 version/target/CORE/scenario/fixture/related domains、comparison status/reason、输入 SHA 和汇总计数；`run_rules_evidence_update.py` 在有 actual results 时自动生成该 coverage。新增 coverage reopen 单元测试；active resource 未写入。
[2026-12-07 gpt-6.2-sol undefined] coverage 增量回归后完整 `tests/unit` 为 112/112 PASS；ruff、compileall、diff check PASS。coverage 仅在 staging actual-results 路径生成，未改变 active resources 或 promotion 状态。
[2026-12-07 gpt-6.2-sol undefined] coverage 编排器集成回归补充：orchestrator synthetic actual-results test 已确认 `60-comparison/coverage.json` 在实际结果路径生成，并保留缺失 scope 的 UNCOVERED 诊断；完整 `tests/unit` 仍为 112/112 PASS。
[2026-12-07 gpt-6.2-sol undefined] 当前实施状态补充（覆盖第 19 节当时的“未实现”快照，但不删除历史）：rules snapshot/classification、candidate workbook、staging dependency builder、独立 full-study metadata、snapshot comparison set、三 scope runner、completeness gate、post-run core-index、coverage、人工查看 XLSX、atomic promotion executor、crash recovery、metadata replay 和 rule-specific staging augmentation 均已有代码与回归测试。尚未完成的正式验收仍包括：全局 rules-snapshot comparison 的所有 unresolved/difference 归零或逐项 disposition、完整 revision update 的真实上游回放、真实 active promotion、Windows/用户人工验收及 promotion 后 current pointer 验证。执行时以本补充和后续 dated records 为当前状态，历史表格仅作当时快照。
[2026-12-07 gpt-6.2-sol undefined] §15 第 5–8 步补充：rule-specific manifest 已接入 independent full-study builder 与 rules-snapshot comparison builder。它只按 manifest 声明的 `(SDTMIG version, CORE ID, target)` 替换同一 rule 的 `<UNRESOLVED>` pattern，不扩展 generic inventory，也不为其他 CORE ID 复用 APDM fixture；manifest revision mismatch、classification 中不存在对应 CORE ID 或字段不完整时 fail closed。

真实 staging 回放结果：完整三 scope CORE 执行 174 scenarios、2,991 canonical comparison keys；normalized `MATCH=2388`、`EXPECTED_CONTEXT_DIFFERENCE=603`、`DIFFERENCE=0`、`UNCOVERED=0`、`BLOCKED=0`，`unexplained=0`；post-run core-index 为 87 unique CORE IDs/2,991 entries，coverage uncovered=0，人工 Excel 已写入并 reopen。候选 workbook 仍报告 79 条没有现有 Excel evidence 的 eligible entries；该 independent Excel-chain blocker 尚未有 disposition，因此不得 promotion。
[2026-12-07 gpt-6.2-sol undefined] promotion gate 增量：`run_rules_evidence_update.py` 现在显式输出 `promotion_gate`；即使 normalized comparison `unexplained=0`，candidate workbook 的 79 条 `UNCOVERED` eligible evidence 仍使 gate=`BLOCKED`。新增 orchestrator 断言；完整 `tests/unit` 更新为 114/114 PASS，ruff、compileall、diff check PASS。
[2026-12-07 gpt-6.2-sol undefined] promotion contract 增量：新增 `scripts/build_promotion_manifest.py`，staging actual-results 路径自动生成完整 required artifact 清单、source/destination、revision、SHA 和 promotion gate；`promotion_allowed=false` 时 `promote_rules_evidence.py` fail closed。新增 manifest/blocked-gate tests；完整 `tests/unit` 为 116/116 PASS，静态检查通过。当前 79 条 Excel evidence UNCOVERED，故 manifest 明确 BLOCKED，未执行 promotion。
[2026-12-07 gpt-6.2-sol undefined] 最终 staging 编排回放：同一份真实 global actual-results 重新生成 `90-promotion/promotion-manifest.json`，包含 14 个 required artifact roles、每项 source/destination/revision/SHA；manifest 不登记自身 hash，`promotion_allowed=false`，唯一 blocker 为 candidate workbook 的 79 条 UNCOVERED evidence。active resource/current pointer 未修改。
[2026-12-07 gpt-6.2-sol undefined] 记录更正：当前 candidate workbook 的发布阻塞不只包含 79 条 UNCOVERED，还包含 30 条 BLOCKED（UNRESOLVED=0）；三类异常共 109 条，必须逐项补齐或形成明确 disposition 后才可 promotion。gate 已输出三类计数。
[2026-12-07 gpt-6.2-sol undefined] evidence gate 可追溯性补充：新增 `scripts/build_evidence_completeness_report.py`，从候选 workbook 的 `自动异常` sheet 逐条导出异常状态、version、CORE ID、target pattern、related domain、rule hash 和原因；报告随 staging 产物生成并纳入 15 项 promotion artifact 清单。新增测试后完整 `tests/unit` 为 117/117 PASS，promotion 仍因 79 UNCOVERED + 30 BLOCKED 阻止。
[2026-12-07 gpt-6.2-sol undefined] 最终 staging 复核：`evidence-completeness.json` 逐条记录 109 个异常（BLOCKED=30、UNCOVERED=79），promotion manifest 已扩展为 15 个 artifact，report SHA 已纳入清单；gate 明确 `promotion_allowed=false`。
[2026-12-07 gpt-6.2-sol undefined] §15/§16 施工复核：候选 workbook evidence gate 与 rules-derived comparison gate 已明确分离。固定 v1.0.0 staging 的 rules-snapshot comparison 已完成 2,991 个 canonical key，`MATCH=2388`、`EXPECTED_CONTEXT_DIFFERENCE=603`、`DIFFERENCE=0`、`UNCOVERED=0`、`BLOCKED=0`、`unexplained=0`；但 candidate workbook 的 `evidence-completeness.json` 仍报告 109 条异常（`UNCOVERED=79`、`BLOCKED=30`、`UNRESOLVED=0`）。79 条主要是动态/模式化 target 的 Excel evidence 缺口，30 条来自 10 个 CORE ID 在三个 SDTMIG 版本均没有 target domain pattern。该情况不允许通过删除 comparison key、复用 full-study mapping 或猜测 domain 来消除；必须补可追溯 evidence、提供独立 inventory/rule-specific recipe，或形成明确 BLOCKED disposition 后重新执行 §15 第 3–10 步。promotion 继续保持 fail closed，当前 active resources、current pointer、vendor/core、rules/cache 均未修改。
[2026-12-07 gpt-6.2-sol undefined] §15 施工增量：`evidence-completeness.json` 在逐条异常外增加稳定的 `group_counts` 和 `affected_core_ids` 聚合字段，供后续自动分派 evidence/inventory 处理；该摘要不能把 `UNCOVERED`/`BLOCKED` 变成 PASS，也不能替代逐条 provenance。focused test 1/1 PASS，当前 staging 计数仍为 BLOCKED=30、UNCOVERED=79。
[2026-12-07 gpt-6.2-sol undefined] 聚合摘要改动完成回归：完整 `tests/unit` 117/117 PASS，ruff、compileall、git diff check PASS。该增量不改变前述 promotion blocker，active resources/current pointer 仍未修改。

[2026-12-07 gpt-6.2-sol undefined] §15 implementation update：修正 `domains.Exclude` 的 inventory-minus-exclusion 展开和 exact self-domain `NON_CROSS_DOMAIN` 分类；新增 `自动覆盖`/`GUIDANCE_COVERED` 作为单域建议覆盖动态规则的机器追溯状态，不伪造规则证据。隔离 Python 3.12 + PySide6-Essentials、`QT_QPA_PLATFORM=offscreen` 下完整 `tests/unit` 为 122/122 PASS，ruff、compileall、git diff check PASS。

[2026-12-07 gpt-6.2-sol undefined] §15 第 7–9 步最终 staging 回放完成：固定 Verisian CORE SQL Engine 执行 174 scenarios、4665 canonical comparison entries；runner `blocked=0/failed=0/uncovered=0`，normalized `MATCH=3390`、`EXPECTED_CONTEXT_DIFFERENCE=1275`、`DIFFERENCE=0`、`UNEXPLAINED=0`。post-run core-index 为 96 unique CORE IDs/4665 entries，coverage uncovered=0，人工查看 Excel 已 reopen，promotion manifest 为 READY。此前 `/tmp` 磁盘不足导致的半成品回放已丢弃，不能作为证据。

[2026-12-07 gpt-6.2-sol undefined] 当前仍未执行 §15 第 10 步的 active promotion：`resources/rule-evidence/index.json` 未切换，active workbook/dependency/catalog、vendor/core、rules/cache、resolver 和历史 corpus 均未修改。下一步如需发布，应在用户明确授权后按 atomic promotion contract 执行并验证 pointer commit point、journal recovery 和 no-mixed-revision。

[2026-12-07 gpt-6.2-sol undefined] current-pointer 现状补充：仓库基线当前没有 `resources/rule-evidence/index.json`，因此本轮 staging 不创建或猜测 current revision。首次 promotion 必须把完整 artifact set 写入版本目录并验证后，才由 `index.json` 作为唯一 commit authority 原子创建/切换；在此之前现有 compatibility paths 继续保持原样。

[2026-12-07 gpt-6.2-sol undefined] §15 第 10 步 preflight 修正：promotion executor 现在允许真实 `/tmp` staging source，但只接受 manifest `source_staging_path` 下的绝对路径；destination 仍必须仓库内。外部 source 成功路径和越界拒绝路径均有测试，完整回归更新为 124/124 PASS。该修正只补齐发布接口，不改变 atomic pointer、journal recovery 或 artifact contract。

[2026-12-07 gpt-6.2-sol undefined] §15 第 10 步已实际完成：v1.0.0 的 15 项 required artifact 已写入版本目录并通过 destination SHA 校验，active compatibility files 以原子替换更新，最后创建并切换 `resources/rule-evidence/index.json`。发布后验证为 `PROMOTED`、journal=`COMMITTED`、no-mixed-revision PASS；默认 CORE ID query 已验证 current pointer。随后修正 post-run index 缺失 `evidence_source` 的查询兼容性，完整回归更新为 125/125 PASS。

[2026-12-07 gpt-6.2-sol undefined] §15 当前 revision 生命周期已闭合：staging → gates → promotion-manifest → revision directory → active compatibility files → pointer commit point → post-promotion SHA/journal/query verification。后续 rules revision 更新必须从新的 staging 重新生成整套 artifact，不得直接覆盖当前 revision 或按文件复制时间判断 current。

[2026-12-07 gpt-6.2-sol undefined] promotion 顺序审计补充：修正 executor，使 `WRITING_REVISION` 阶段不触碰 active compatibility paths；只有进入 `PREPARING_ACTIVE` 并记录旧 SHA/备份后才允许替换 active files。该修正由 promotion focused 10/10 与完整 125/125 回归覆盖。已发布 v1.0.0 未发生失败或 mixed revision，但其成功发布前的 journal old SHA 不作为未来 rollback 证据；后续 promotion 使用修正实现。

[2026-12-07 gpt-6.2-sol undefined] §15 收尾自动验收：active workbook/JSON/`core-index`/normalized comparison 均 reopen 通过；对已 PROMOTED pointer 执行 recovery 返回 `COMMITTED` 且未回滚。自动化施工范围已闭合；Windows/package 和用户界面人工验收仍是独立待办，不伪称已完成。

## 22. 最终自动验收状态（2026-12-07）

以下记录是对第 16 节历史复选框的当前证据补充，不删除或改写原记录：

| 验收项 | 当前状态 | 证据 |
| --- | --- | --- |
| rules snapshot / classification 全量无 silent omission | PASS | 1619/1619；completeness gate PASS |
| comparison 由 rules snapshot 驱动 | PASS | 4665 canonical keys；不依赖 Excel evidence 集合 |
| Excel chain 与 full-study chain 独立 | PASS | 两个 source pipeline、独立 builder 和独立 JSON |
| staging CLI 与 active resource 隔离 | PASS | staging replay、路径门禁和 tests/unit |
| snapshot/workbook/generator | PASS | 固定 CORE CLI/cache 生成并 reopen |
| active compatibility 与 revision artifact | PASS | v1.0.0 已 atomic promotion |
| workbook 自动 sheet | PASS | 规则快照、版本差异、自动异常、自动覆盖、校验汇总均存在 |
| BLOCKED/UNRESOLVED/UNCOVERED/DIFFERENCE 不静默 PASS | PASS | evidence-completeness 与 normalized comparison gates |
| provenance / SHA / source pipeline | PASS | 15 项 manifest、pointer、result、journal 一致 |
| canonical comparison key | PASS | revision + version + target + CORE ID |
| 三 scope native evidence | PASS | 174 scenarios、输入文件/SHA/status/reason 保留 |
| post-run core-index 职责 | PASS | 仅由 actual CORE run 生成，未作为 resolver 输入 |
| current pointer/query/history | PASS | `index.json` PROMOTED；默认 query 和 `--index` 均验证 |
| regression baseline 生命周期 | PASS | revision manifest 发布，历史 global corpus 未覆盖 |
| XLSX/JSON/SQLite reopen | PASS | active reopen、staging reopen、post-run artifacts reopen |
| 应用回归 | PASS（自动） | 隔离 Python 3.12/offscreen `tests/unit` 125/125 |
| `UNEXPLAINED` | PASS | MATCH=3390、EXPECTED_CONTEXT_DIFFERENCE=1275、DIFFERENCE=0、UNEXPLAINED=0 |

仍未完成的不是自动化施工门禁，而是 Windows/package 和用户界面人工验收；在取得该人工证据前，不将其表述为用户端最终验收完成。

[2026-12-07 gpt-6.2-sol undefined] Windows 门槛核对补充：本机源码与现有 macOS bundle smoke/probe 均通过，但 probe 为 fake engine 且 `validation_available=false`；由于没有 PowerShell/Windows 11 x64 runtime，本次不宣称 Windows package 或真实用户端验收完成。

## 23. Post-implementation validation/completeness hardening（2026-12-07）

本节是冻结版架构上的 targeted hardening 施工记录，不替换前文已冻结的双链、rules-snapshot comparison source-of-truth 或 atomic promotion contract。

### 已实施

1. `compare_sdtm_cross_domain_scopes.py` 对 CORE status 做统一规范化；空 status、`ERROR`、`FAILED`、`EXECUTION ERROR` 及明确 runtime/abort/timeout/unavailable 失败状态均 fail closed 为 `BLOCKED`。`SKIPPED`、`SUCCESS`、`ISSUE REPORTED` 保持既有语义。
2. `validate_rules_evidence_completeness.py` 改为显式校验 snapshot/classification/comparison-set 三个 revision 全部相等；移除复制 actual 的伪 expected key count，并明确 gate 的证明范围是 eligible CORE ID coverage。
3. 新增 `build_rules_derived_domain_inventory.py`。expected domain universe 来自 pinned CORE cache metadata 与 classification concrete targets；fixture recipes 只作为 available physical fixture inventory。comparison builder 显式接收独立的 expected inventory 与 full-study fixture manifest，full-study/comparison 保留缺失 fixture 的 canonical key 并标记 BLOCKED。
4. 将 `PENDING_REOPEN` 与最终验证状态分离：fixture declaration 使用 `DECLARED/BLOCKED`，coverage/core-index 通过 `post_run_validation_state` 表达真实 CORE/reopen 状态；promotion manifest 纳入 expected-domain-inventory artifact。

### 验证结果

- focused hardening tests：`41/41 PASS`。
- 完整 `tests/unit`：`133/133 PASS`（隔离 Python 3.12 + PySide6-Essentials，`QT_QPA_PLATFORM=offscreen`）。
- `ruff`、`compileall`、`git diff --check`：PASS。
- 当前 revision staging：comparison set `4,976` keys；full-study manifest `DECLARED=4,665`、`BLOCKED=311`；normalized comparison `MATCH=3,380`、`EXPECTED_CONTEXT_DIFFERENCE=606`、`BLOCKED=990`、`DIFFERENCE=0`，`unexplained=990`；post-run core-index `96` unique CORE IDs / `4,976` entries；promotion manifest `16` artifacts，gate=`BLOCKED`。

### 偏差、证据和后续门槛

- 旧 promoted evidence 中的部分 `EXECUTION ERROR` 曾被错误归类为 `EXPECTED_CONTEXT_DIFFERENCE`，本次明确记为 `previous promoted validation evidence was invalidated by comparator bug`。旧 raw actual evidence 仅在 scope 未变化的 key 上用于重标准化；不把它当作新 inventory key 的 actual。
- 311 个 rules-derived expected target 没有可执行 physical fixture，不能伪造 CORE 结果，故保留 BLOCKED。补齐 fixture 后必须对受影响 scope 重新跑真实 CORE；在此之前禁止 promotion。
- 未手工覆盖 `resources/`，未修改 vendor/core、rules/cache、生产 resolver；current pointer/active revision 保持原状。promotion 仍严格遵循已冻结的 manifest、SHA、journal 和 pointer commit point 契约。
- Windows/package、真实 Windows CORE/SAS7BDAT、取消、GUI 和 active re-promotion 仍未完成人工验收。

## 24. ALL 目标域规则的 study-presence context 增量（2026-12-07）

本节是冻结版 rules-evidence 双链架构上的最小实现补充，不改变 rules snapshot 驱动的 comparison source-of-truth、Excel/full-study 两条链的独立性或 atomic promotion contract。

### 24.1 需求边界

当 pinned rule 的 `domains.Include = ALL`，且条件通过 `get_dataset` 检查另一个明确的数据集是否存在时，该数据集属于所有具体 target domain 运行共享的 study-presence context。例如 `CORE-000739` 的条件引用 `EX`，因此验证 DD 时也必须把 EX 作为 context 候选；它不能只因为不是 DD 的记录级 pair 而被忽略。

变量级 `get_dataset` 目标（如 `EPOCH`、`MIDS`、`DOMAIN`、`POOLID`）不属于该 context。只有规则描述明确把目标称为 dataset 的条件引用才可进入此集合，避免把 CORE 内部变量语义误转成 domain dependency。

### 24.2 实现链

```text
rules snapshot
    ↓
classification.global_context_domains
    ↓
candidate workbook / 规则快照 / 全局上下文domain
    ↓
Excel dependency builder
    ↓
每个 SDTMIG 版本的每个单域目标 related[kind=study-presence]
    ↓
single-domain resolver 自动选择可用 context 文件
```

- `src/cdisc_rules_checker/rules_snapshot.py` 从 ALL 规则的条件级 dataset 引用生成 `global_context_domains`，并将有此依赖的规则标记为 `CROSS_DOMAIN_EVIDENCE` / `comparison_eligible=true`；同时把该域并入 `related_domains`，供已有 full-study metadata 链复用。
- `scripts/rules_evidence_workbook.py` 在机器生成的 `规则快照` sheet 增加“全局上下文domain”列；旧 `规则证据` 和 `单域建议` 人工基线不被覆盖或臆造新 evidence 行。
- `scripts/build_domain_dependencies.py` 从候选 workbook 的规则快照读取全局 context，按 SDTMIG 版本合并到每个 `单域建议` target 的 `related`；同时在 JSON 的 `study_presence_context` 中保留 CORE ID provenance。
- resolver 不需要新增规则解析逻辑：它继续消费 dependency JSON；因此 active 应用只有在该 candidate 经过完整 staging gates 并 atomic promotion 后才会获得新映射。

### 24.3 验证结果与发布边界

- fixed v1.0.0 snapshot 的 staging candidate 识别出 DM、EX、TM、TS 等真实 study-presence context；`CORE-000739` 在 3.2/3.3/3.4 均记录 EX。
- staging dependency JSON 的 DD 在 3.2/3.3/3.4 均包含 `EX`，其 kind 为 `study-presence`，CORE ID 为 `CORE-000739`；resolver catalog regression 已确认 DD + EX 会被选入 context。
- 新增 snapshot、workbook reopen、dependency builder 和 resolver 回归；focused tests `16/16 PASS`，`ruff`、compileall、`git diff --check` PASS。
- 本次未重跑完整 CORE，未覆盖 active `resources/`，未切换 current pointer。新增 ALL 规则会扩大 comparison/evidence universe；必须在 staging 重新生成受影响 artifact，完成 comparison/completeness/reopen/promotion gates 后才能发布，不能以 staging JSON 直接作为 current。

## 25. Trial Design class context 增量（2026-12-08）

### 25.1 需求与边界

`CORE-002056` 与 `CORE-002095` 都是 `domains.Include=ALL` 的 study-level 检查，但依赖形态不同：002095 直接引用 `get_dataset(TS)`，002056 通过 `standard_domains(domain_class=TRIAL DESIGN)` 计算标准 Trial Design domain 集合，再与实际 dataset inventory 做差集。单域 resolver 必须把对应版本的全部 Trial Design domain 作为 context 候选，不能只增加 TS，也不能将 3.3/3.4 的 TM 加入 3.2。

### 25.2 实现链

```text
rules snapshot operations
    ↓ standard_domains(domain_class)
classification.global_context_domain_classes
    ↓
candidate workbook / 规则快照 / 全局上下文类别
    ↓
单域建议的 SDTMIG version + domain category
    ↓
dependency JSON related[kind=study-presence, context_classes]
    ↓
DD 单域 resolver 选择该版本可用的 Trial Design context
```

- `rules_snapshot.py` 只识别被后续 operation/condition 使用的 `standard_domains` class，避免把未参与规则计算的 metadata 操作误当依赖。
- `rules_evidence_workbook.py` 在规则快照中记录 `global_context_domain_classes`，不改写原始人工 evidence 行。
- `build_domain_dependencies.py` 预先建立每个 SDTMIG 版本的 domain category inventory，再把 `TRIAL DESIGN` class 展开到每个 target；related entry 保留 `context_classes` 和产生该 context 的 CORE ID。
- resolver 继续消费 dependency JSON，不新增 CORE 规则解析；active 发布仍必须经过 frozen staging/promotion contract。

### 25.3 验证与状态

- fixed v1.0.0 staging：3.2 DD 包含 TA/TD/TE/TI/TS/TV；3.3/3.4 DD 包含 TA/TD/TE/TI/TM/TS/TV，并保留直接 TS/EX 等 study-presence context。
- focused tests 和 resolver staging preview 通过；完整 `tests/unit` `137/137 PASS`，`ruff`、compileall、`git diff --check` PASS。
- 本次未运行完整真实 CORE、未覆盖 active resources、未切换 current pointer。候选 workbook 新增的 evidence/comparison 影响仍需后续 staging gates 评估；在 gates 通过前不得 promotion。
