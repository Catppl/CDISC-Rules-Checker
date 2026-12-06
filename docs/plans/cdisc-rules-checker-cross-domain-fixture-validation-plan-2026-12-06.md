# SDTMIG 跨 domain 双向测试数据与单引擎验收计划

创建日期：2026-12-06
状态：计划待批准；本文件创建阶段不修改应用代码、`vendor/core` 或 rules/cache。

## 1. 目标

根据 `resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx` 及其固定的 `vendor/RULES_REVISION.txt`，建立一套可重复生成、可追溯的 SDTMIG 跨 domain fake study，用于同时回答两个问题：

1. 当前单域选择和关联文件推荐是否覆盖工作簿列出的全部版本、目标域、候选关联和动态关联情形。
2. 当前唯一的真实验证引擎——固定版本的 Verisian CORE SQL Engine——是否能在单域目标文件、推荐关联文件和整套 Study 三种输入范围下，稳定读入数据并得到预期的跨域结果。

每条有规则证据的关联都要有正向（关系正确、不应报该目标问题）和反向（只破坏该关系、应报指定 CORE ID）测试；只有候选关联但没有可触发的规则证据时，至少验证文件选择覆盖，并明确标记为“选择覆盖、非规则触发覆盖”，不能伪造通过结论。

## 2. 当前行为与验证缺口

- 工作簿分为“单域建议”“版本差异”“规则证据”“说明与来源”四张表。当前固定 revision 为 `v1.0.0-4a734105540a83f1df80d061df5049bd4b6bda4d`。
- 生成的 `resources/sdtm-domain-dependencies.json` 已将工作簿转换成应用使用的版本化候选映射，但它是选择清单，不是逐规则测试数据或预期结果清单。
- 当前映射统计为：

  | SDTMIG | 目标 domain | 候选关联边 | 规则证据行 | 唯一 CORE ID | 动态/Study inventory 目标行 |
  | --- | ---: | ---: | ---: | ---: | ---: |
  | 3.2 | 47 | 211 | 120 | 80 | 4/4 |
  | 3.3 | 60 | 264 | 125 | 82 | 4/4 |
  | 3.4 | 64 | 336 | 131 | 85 | 4/4 |

- 当前真实 CORE 集成测试只用 DS、DM、LB 的合成 XPT，在三个版本完成 9 次代表性对照；尚未对工作簿中所有目标域、关联类型、版本差异、SUPP/RELREC、`RDOMAIN` 和 Study domain inventory 建立逐项双向数据。
- XPT 与 SAS7BDAT 在产品中共用同一个 Verisian SQL Engine；Fake Engine 只适合应用层测试，不能作为本计划的引擎验收证据。

## 3. 范围与非范围

### 3.1 纳入范围

- 读取并校验工作簿、随包规则缓存和 `RULES_REVISION.txt` 的一致性。
- 对 SDTMIG 3.2、3.3、3.4 的每个目标 domain 建立可追溯的测试条目。
- 对每条“规则证据”建立 positive/negative 场景；对只有候选关系而没有规则证据的关系建立 resolver 选择覆盖场景。
- 覆盖 `Match Datasets`、`Operations.domain`、条件中的跨域变量引用、`RDOMAIN` 动态关联、`Study domain inventory`、SUPP/RELREC 及版本新增或删除的关联。
- 用 XPT 作为完整矩阵的基准格式，并用 SAS7BDAT 和混合格式覆盖同一 SQL 引擎的格式一致性。
- 运行真实 CORE，比较单域目标文件、目标加关联文件、整套 Study 的输入清单与结果。
- 输出 fixture manifest、预期结果、运行日志、报告摘要和 Excel 覆盖审计结果。

### 3.2 不纳入范围

- 不修改 `vendor/core`，不修改上游 CORE 规则、规则含义、状态或 rules/cache。
- 不把官方 `cdisc-org/cdisc-rules-engine` 引入本次验收，也不评估替换 SQL Engine。
- 不用 fake engine 的结果证明真实规则正确。
- 不以真实受试者数据为前提；fake data 仅用于规则触发和文件选择验证，不能替代业务方对真实 study 的人工确认。
- Define-XML、外部字典、ADaM 和未在工作簿中列出的规则不在本计划的覆盖结论内；如测试样例触及这些依赖，必须单独标记为前置条件或跳过。
- 不改变现有生产 UI；如需命令行入口或测试报告，只作为测试工具，不改变用户的单域验证语义。

## 4. 现有架构与数据流

```text
SDTMIG 跨域工作簿 + RULES_REVISION
        ↓
版本化 fixture manifest（映射、CORE ID、预期、来源行）
        ↓
确定性 fake-data generator（XPT / SAS7BDAT）
        ↓
测试 study 目录（目标域、关联域、无关域、缺失/冲突变体）
        ↓
DependencyCatalog / resolve_preview（单域候选与警告）
        ↓
DatasetStager（冻结路径与摘要）
        ↓
CoreSqlEngineAdapter（同一 Verisian SQL Engine，多次 -dp）
        ↓
CORE JSON/XLSX + 日志
        ↓
预期比较器 + 覆盖审计报告
```

工作簿和规则缓存是测试预期的来源；被测 resolver 的输出只能作为实际结果，不能反过来生成“应当选入哪些文件”的预期。每个场景都记录上游 revision、SDTMIG 版本、目标域、关联域、规则证据行和文件 SHA-256。

## 5. 建议设计

### 5.1 Fixture manifest 与覆盖分层

新增测试 manifest（具体文件名在施工时确认），每条记录至少包含：

- `scenario_id`、`sdtmig_version`、`target_domain`、目标类别；
- `related_domain`、关联类型（direct/general/dynamic/inventory）、工作簿 sheet/row 引用；
- `core_ids`、规则证据字段、规则说明和预期目标 Issue 归属；
- `variant`（positive/negative/context-missing/conflict/irrelevant）；
- `format`（xpt/sas7bdat/mixed）、文件清单和输入哈希；
- 预期的 resolver 选择、缺失/警告、CORE 结果和允许的基线 Issue；
- `covered`、`blocked`、`not_applicable` 及原因。

覆盖分为四层，避免把不同问题混在一起：

1. **目标域清单覆盖**：每个版本的 47/60/64 个目标 domain 都至少有一个可读的目标文件和单域启动场景。
2. **候选文件选择覆盖**：811 条版本化候选关联边逐条映射到选入、缺失、冲突或动态补充的 resolver 场景。
3. **规则证据覆盖**：376 条版本化规则证据行（120/125/131）逐条映射至少一个 positive 和一个 negative 场景；同一 CORE ID 可复用数据，但 manifest 必须保留每个证据行的独立引用。
4. **版本/动态覆盖**：3.2、3.3、3.4 的差异、每版 4 个动态 `RDOMAIN` 目标行和 4 个 Study inventory 目标行分别有显式场景和断言。

工作簿中的每一条规则证据行和每一条候选关联边都必须生成一个独立的逻辑 `fixture_set_id`，其下至少有 `positive` 和 `negative`（或有明确原因的 `blocked/not_applicable`）记录。物理文件允许按内容哈希复用，以控制磁盘和运行量，但不能因为复用而合并或删除工作簿行级追溯关系。

### 5.2 数据生成策略

- 生成器使用固定 seed、固定受试者键值和固定日期，保证同一 revision 下重复生成的文件字节和 manifest 稳定；随机数据不得作为预期依据。
- 每个场景使用最小可读数据集：目标域至少包含规则所需主键和变量；关联域包含同一研究/受试者键及触发规则所需变量；额外的无关域用于证明单域选择不会扩大范围。
- 正向数据保持跨域关系一致，且先跑目标域基线以确认没有未列入 allowlist 的错误。
- 反向数据只改变一个关系谓词（例如键不匹配、日期/值不一致、父记录缺失、错误 `RDOMAIN`、孤立 SUPP/RELREC 或 Study domain 缺失），其余字段保持正向数据不变；预期必须指定 CORE ID 和目标域。
- 对无法由通用模板安全触发的规则，建立“规则 recipe registry”，按规则说明、操作配置或变量引用编写专用 recipe；若仍无法可靠触发，标为 blocked，并记录缺少的规则前置条件，不得标为通过。

### 5.3 关联类型的场景模板

| 关联类型 | Positive | Negative | 主要断言 |
| --- | --- | --- | --- |
| `Match Datasets` | 同一键的关联值相等或满足日期关系 | 仅改变关联值/日期/键 | 指定 CORE ID 在目标域出现/消失 |
| `Operations.domain` | 需要的父 domain/记录存在且一致 | 删除父记录、错误 domain 或不一致值 | CORE 依赖的 domain 被正确读取并触发预期结果 |
| 条件跨域变量 | 两侧变量相等 | 仅改变一侧变量 | 规则条件和目标归属正确 |
| `RDOMAIN` 动态关联 | 有效 RDOMAIN 指向实际 domain | 缺失、未知或指向错误 domain | resolver 警告、选入范围和 CORE 结果一致 |
| `Study domain inventory` | 要求的 domain 存在 | 移除一个要求的 domain | 研究级规则状态/Issue 与预期一致 |
| SUPP/RELREC | 父记录、关联键和扩展记录可对应 | 孤立、重复或关系键不一致 | 分片/通配解析及目标归属正确 |

### 5.4 格式矩阵

- **XPT**：运行全部规则证据场景，作为跨版本和覆盖审计的基准格式；优先使用 CORE 可稳定读取的 XPT V5。
- **SAS7BDAT**：对每个关联类型、每个目标类别、每个 SDTMIG 版本、每种版本差异各运行至少一组 positive/negative；对所有动态、inventory、SUPP/RELREC 场景必须覆盖。若格式差异导致任一预期不一致，再扩展到该关系的全部场景。
- **Mixed**：选取每版至少一组目标为 XPT、关联为 SAS7BDAT 及相反方向的场景，确认仍由同一 SQL Engine 通过多个 `-dp` 读取，且不发生重复域加载。
- 文件写入后必须由相应 reader 重新读取并核对列名、行数、键值和关键变量；不能只检查文件存在。

### 5.5 三种运行范围

每个可触发的跨域场景尽量对照以下三种输入：

1. 目标文件：确认缺少上下文时应用提示范围受限，不能把“未报 Issue”当作规则通过。
2. 目标文件 + 工作簿推荐/动态解析的关联文件：确认反向数据能触发预期 CORE ID，正向数据不产生该目标问题。
3. 完整 Study：确认关联运行与整套运行的目标域结果一致；差异必须能解释为缺失域、全局规则或归属范围差异。

目标文件缺失、关联文件缺失或冲突时，测试的是应用提示、允许继续和实际 `-dp` 清单，不强行判定 CORE 规则覆盖。

## 6. UI 与用户可见行为

本计划不改变生产 UI。现有 Single Domain Tab 的行为保持不变：缺少关联文件仍可继续但提示范围受限，应用 Issue 只显示目标域，CORE 原生报告保留实际输入范围。

测试工具可以生成 HTML/JSON/CSV 摘要，但不新增用户设置项。若施工中需要在界面显示“fixture coverage”，必须另立 UI 变更范围并先更新计划。

## 7. 数据、状态与产物

生产数据模型不变。测试侧新增或生成的产物建议放在 `tests/fixtures/` 或受 `.gitignore` 管理的临时目录：

- 版本/场景目录及 XPT/SAS7BDAT 文件；
- fixture manifest 和规则证据映射；
- 每次运行的 CORE JSON/XLSX、stdout/stderr、输入清单、SHA-256、耗时；
- 汇总覆盖报告：按版本、目标域、关联类型、CORE ID、格式和 variant 分组；
- `PASS`、`FAIL`、`BLOCKED`、`NOT_APPLICABLE` 的判定原因。

提交到仓库的 fixture 只保留小型、可再分发、无敏感信息的文件或生成源；大批量运行结果和临时数据库不得提交。

## 8. 错误与边界场景

- 工作簿 revision 与 `RULES_REVISION.txt` 不一致：生成器拒绝运行并报告来源，不生成可通过的 manifest。
- 规则证据引用的 CORE ID 在当前 cache 不存在：标记数据资料/缓存不一致，阻断该版本覆盖结论。
- 目标 domain 在该 SDTMIG 版本不存在：生成版本差异 negative 场景，预期是不可选或明确无映射，不作为引擎失败。
- 文件名大小写、扩展名、分片、重复 XPT/SAS7BDAT、SUPP 通配和不可读文件：分别验证索引、冲突和警告。
- CORE 运行返回非零、超时、无 JSON、JSON 解析失败、报告缺少预期 CORE ID：记录为 engine failure，不自动转成 negative 通过。
- Positive 仍出现额外 Issue：只有在 manifest 明确列出的 baseline allowlist 内可接受；否则标为 false positive 并回到 recipe 修正。
- Negative 未出现指定 Issue：标为 false negative，保存日志和实际载入清单；不能只因为规则在完整 Study 中可能通过就忽略。
- SAS7BDAT 读回字段类型、日期或缺失值与 XPT 不一致：先标记格式不一致，再决定是生成器问题还是引擎差异。
- 运行中断、临时目录清理失败或路径包含 Unicode/空格：保留诊断并验证下次运行不受污染。

## 9. 受影响文件与模块（施工时确认）

### 测试工具与测试数据

- `scripts/generate_sdtm_cross_domain_fixtures.py`：读取工作簿和规则证据，生成确定性 manifest 与 fake study。
- `tests/fixtures/sdtm_cross_domain/`：小型可再分发 fixture、recipe 和预期清单；大产物使用临时目录。
- `tests/unit/test_cross_domain_fixture_manifest.py`：revision、数量、来源行、确定性和缺项审计。
- `tests/integration/test_cross_domain_fixture_matrix.py`：固定 CORE revision 下的 XPT/SAS7BDAT/mixed 实际运行与结果比较。
- 如需独立比较器，可新增 `scripts/compare_cross_domain_results.py`；它只能读取 CORE 输出，不能改变结果。

### 现有模块

- `scripts/build_domain_dependencies.py`、`src/cdisc_rules_checker/domain_validation.py`：只在发现 manifest 与 resolver 行为不一致时增加测试适配，不改变候选映射语义。
- `src/cdisc_rules_checker/engines/core_sql.py`、`src/cdisc_rules_checker/staging.py`：只通过现有接口记录命令、输入范围和摘要；不得改造 CORE 调用逻辑来迎合 fixture。

### 文档

- 本计划：追加实际施工、偏差、测试和验收记录。
- `docs/update.md`：若施工中发现真实缺陷，按 issue 追加原因、办法、测试和人工验证状态。
- `AGENTS.md`：新增重要测试目录或脚本后同步项目结构；保持其根目录入口位置。
- 不更新 `docs/reversion.md`，除非 CORE 或 rules/cache 实际改变。

## 10. 测试策略

### 单元测试

- 工作簿四张表能按 revision 解析，版本数、目标域数、候选边数和证据行数与基线一致。
- 每条证据行都有正向、反向或明确 blocked/not-applicable 记录，并保留 sheet/row 和 CORE ID。
- 同一输入和 seed 重复生成得到相同 manifest、文件清单、列/行摘要和哈希。
- 每个数据 writer 生成的 XPT/SAS7BDAT 可读回，关键列、键、日期和缺失值保留。
- 版本差异、`SUPP--`、`RDOMAIN`、分片和冲突场景的预期选择与工作簿相符。

### 真实 CORE 集成测试

- 以项目固定 Verisian CORE SQL Engine、固定 rules revision 和隔离临时数据库运行；不使用 Fake Engine。
- XPT 完整证据矩阵按 3.2/3.3/3.4 运行；每个场景比较目标-only、目标+context、full（能运行时）。
- SAS7BDAT 格式矩阵及 mixed 场景验证与 XPT 相同的引擎入口、输入清单和目标域归属。
- Positive 断言无指定目标 Issue；negative 断言指定 CORE ID 的目标 Issue 出现且行/受试者定位符合预期。规则状态只按 CORE 原生输出记录，不由应用自行推断。
- 动态/Study inventory 场景断言 `RDOMAIN`、关系键、缺失域和警告与 manifest 一致。

### 回归测试

- 现有 `tests/unit`、UI 离屏测试、单域 DS↔DM 真实 CORE 测试和整套 Study 流程保持通过。
- 既有 `resources/sdtm-domain-dependencies.json` 与 `vendor/core` 的哈希/版本不变。
- 取消、失败、历史重开、原生导出和应用 Issue 目标域过滤不受测试工具影响。

## 11. 验证策略与自动化/人工边界

### 程序可自动验收

- 工作簿到 manifest 的完整性、版本差异和覆盖计数。
- fake data 的可读性、确定性和 positive/negative 的单变量变更。
- resolver 选入/缺失/冲突/动态补充的实际路径与预期路径。
- CORE 进程是否成功、加载了哪些文件、是否生成报告、指定 CORE ID/目标 Issue 是否按预期出现或不出现。
- XPT/SAS7BDAT/mixed 的输入清单、重复加载、结果摘要、日志和产物哈希。
- 生成按版本、目标域、关联类型、CORE ID、格式的 PASS/FAIL/BLOCKED 覆盖报告。

### 需要人工或补齐环境后验收

- 规则 recipe 是否真的表达了业务规则，而不是仅凭错误信息偶然触发；需要逐项抽查规则说明、输入行和 CORE 输出。
- 真实 Windows x64 包执行、文件路径、显示缩放、运行等待时间和用户对缺失关联提示的理解。
- 需要外部字典、Define-XML 或真实 study 才能触发的规则；当前无资料时只能记录 BLOCKED。
- “覆盖所有情形”的最终业务结论：自动化只能证明已列出的规则证据和数据变体，不能证明未在 cache/工作簿中的未知业务情形。

## 12. 性能与可观测性

- 每个场景记录生成耗时、文件数/字节数、CORE 启动/加载/规则/报告耗时、峰值或可得的资源信息。
- 运行日志按场景隔离，保留命令参数（不含敏感值）、CORE 版本、rules revision、输入哈希和退出码。
- 先小矩阵并行/串行基准，确认 PostgreSQL 临时数据库和文件系统不会因并发污染；默认串行以保证结果可重复。
- 对超时和卡顿只记录证据，不把提高超时阈值当作修复；SAS7BDAT 与 XPT 的阶段耗时单独对比。

## 13. 风险与缓解

| 风险 | 缓解 |
| --- | --- |
| 规则数量多，逐条生成导致测试矩阵过大 | 按 CORE ID/规则 recipe 做数据复用，但 manifest 保留每条证据行；先完整 XPT，再按类型扩展 SAS7BDAT。 |
| 通用数据无法稳定触发某些规则 | 专用 recipe；不能触发则 BLOCKED 并写明前置条件，不得假设通过。 |
| Positive 因其他规则产生噪声 | 最小 study、基线 allowlist、正向先验运行和单变量变更。 |
| resolver 通过自身输出“验证自己” | 预期从 Excel/规则证据和人工核对的 manifest 生成，resolver 只提供 actual。 |
| 不同 SDTMIG 版本 CORE ID/规则含义变化 | manifest 以版本+CORE ID 为键，禁止跨版本复用预期。 |
| SAS7BDAT/XPT 类型差异 | 每次写入后读回；关键场景做双格式对照，发现差异即单独调查。 |
| 运行时间、临时数据库和磁盘占用过大 | 小文件、隔离临时目录、默认串行、阶段计时和清理校验。 |
| 误改 CORE 或规则缓存 | 施工前后检查 `vendor/core`、rules revision 和哈希；代码 review 将其列为硬性门槛。 |

## 14. 实施顺序

1. 锁定当前工作簿、rules revision、CORE 版本和基线统计，确认 171 个目标条目、811 条候选边及 376 条证据行。
2. 定义 manifest schema、覆盖状态和规则 recipe 分类，先人工抽查每类至少一条。
3. 实现工作簿/规则证据解析和确定性 XPT 生成器，先完成文件读回与 manifest 单元测试。
4. 为 `Match Datasets`、`Operations.domain`、条件变量、动态 `RDOMAIN`、inventory、SUPP/RELREC 建立 positive/negative recipe；对无法触发者登记 BLOCKED。
5. 生成三版 XPT 完整矩阵，先跑 resolver 选择覆盖，再用真实 CORE 执行并保存报告。
6. 运行版本差异、目标-only/context/full 对照，修正数据 recipe 或记录规则语义差异。
7. 扩展 SAS7BDAT 和 mixed 格式矩阵，重点覆盖每种关联类型、目标类别、版本差异及动态/inventory 场景。
8. 运行现有回归、打包前检查和（具备环境时）Windows 实包验证。
9. 生成覆盖审计报告；对所有 FAIL/BLOCKED 逐条说明原因、范围和下一步，不把未运行项计入通过。
10. 将实际完成范围、计划偏差、测试结果和待办追加到本计划；若发现产品 issue，同步追加 `docs/update.md`，不更新 CORE 版本记录。

## 15. 验收标准

- [ ] manifest 的 rules revision 与工作簿、`vendor/RULES_REVISION.txt` 一致；不一致时会阻断生成。
- [ ] 3.2/3.3/3.4 的 47/60/64 个目标 domain 均有可追溯单域场景。
- [ ] 211/264/336 条候选关联边均被分类为选择覆盖、动态覆盖或明确不适用/阻断，无静默遗漏。
- [ ] 120/125/131 条规则证据行均有 positive 与 negative 记录，或有审查过的 BLOCKED/NOT_APPLICABLE 原因；每条都保留工作簿行和 CORE ID。
- [ ] 每版 4 个动态 `RDOMAIN` 目标行和 4 个 Study inventory 目标行均有独立场景。
- [ ] XPT 完整矩阵由真实 Verisian CORE SQL Engine 运行；SAS7BDAT 和 mixed 至少完成约定的类型/版本/动态/特殊域矩阵，未把 Fake Engine 结果计入。
- [ ] Negative 场景能按预期出现指定目标 CORE Issue，Positive 场景不出现该指定目标 Issue；额外 Issue 有明确 allowlist 或被判为失败。
- [ ] 目标-only、目标+context、full 的差异均有输入清单、CORE 报告和解释；缺关联文件只产生范围警告，不被误判为规则通过。
- [ ] 生成文件可读回，CORE JSON/XLSX、日志、哈希和覆盖报告可重现；重复生成不产生非预期差异。
- [ ] 现有应用层、单域、导出和打包回归通过；`vendor/core`、rules/cache、集成 revision 未被修改。
- [ ] Windows 实包、真实业务资料或需要外部依赖的项目若未具备，明确记为未验收/阻断，并注明缺少的环境或资料。

## 16. 完成定义

本计划只有在“生成器 + manifest + 单元测试 + 真实 CORE 对照 + 格式验证 + 覆盖报告 + 回归检查 + 失败/阻断记录”全部闭环后，才能宣称已完成。仅生成 fake data、仅启动应用、或仅有一组 positive/negative 样例，都不等于引擎和工作簿已验收。

## Plan confidence

- 已直接核对：工作簿四张表、随包 revision、生成的 domain dependency catalog、当前单域 resolver、CORE SQL adapter、现有真实 CORE 测试及其 3.2/3.3/3.4 代表性范围。
- 仍属计划假设：所有证据规则是否都能由最小 fake data 稳定触发、SAS7BDAT writer 的跨平台可读性、完整矩阵的运行时长，以及 Windows 实包的人工体验。
- 施工前需确认：是否接受“XPT 全量 + SAS7BDAT 分层对照”的格式策略；若要求每个证据行都双格式运行，需增加运行时间、产物存储和 Windows/依赖环境预算。
