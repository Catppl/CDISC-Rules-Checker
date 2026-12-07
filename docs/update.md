# Issue 更新记录

发现需要更新的 issue 时，在本文件新增记录。解决 issue 后补充原因、解决办法、用于验证修复的新增测试及其结果，并注明人工验证是否完成。没有新增测试或未完成人工验证时，明确写明状态和原因；不得将未执行的验证记为已完成。

## Issue 记录模板

### [发现日期] [Issue 编号或简短标识] 标题

- 状态：发现 / 处理中 / 已解决 / 暂缓
- 问题与影响：
- 发现依据：
- 原因：解决时填写
- 解决办法：解决时填写
- 新增测试及运行结果：未解决时填写待办；无新增测试时说明原因
- 人工验证：未开始 / 进行中 / 已完成 / 未进行；记录范围与结果
- 解决日期：
- 后续进展：按日期追加

### [2026-12-05] ISSUE-2026-12-05-001 — 移除未实现的 Define-XML 选择功能并核验字典支持

- 状态：待解决
- 问题与影响：软件目前提供 Define-XML 选择功能，但所集成的引擎包尚未实现对应功能；需要从软件中移除此功能。当前引擎是否支持字典也尚未确认，需进一步验证。
- 发现依据：软件界面已有 Define-XML 选择项；上游包能力核对显示尚未实现对应功能。
- 原因：已知原因是上游包未实现该功能；字典支持范围待核实。
- 解决办法：移除软件中的 Define-XML 选择功能；核验并记录当前引擎的字典支持范围及限制。
- 新增测试及运行结果：待解决后补充；尚未添加或运行验证测试。
- 人工验证：未进行；待功能调整及字典支持核验后记录。
- 解决日期：
- 后续进展：

#### [2026-12-05 undefined model undefined] 位置更正

- 更正：关于 Windows GitHub Actions 打包、ZIP 产物及人工验收状态的调查记录实际属于 ISSUE-2026-12-05-005；此前编辑时曾误置在其他 issue 条目附近，现已归回 ISSUE-005。ISSUE-001 的调查结论见本更正之后关于 Define-XML 与字典的记录。

#### 调查结论与更新建议（2026-12-05）

- Define-XML：当前集成的 Verisian SQL 引擎并非没有对应代码。界面读取路径后，`CoreSqlEngineAdapter.build_command()` 会传入 `-dxp`；CORE CLI 将该路径交给 SQL 数据服务，规则代码也会通过 Define-XML reader 读取变量/VLM 元数据。原记录以“官方包未实现”为移除理由，但它没有对应到当前实际运行的 SQL 引擎，不能据此断定当前界面功能无效。实际运行效果仍未验证；现有测试只覆盖路径暂存/记录，没有 Define-XML 规则的端到端测试。
- 字典：应用层映射了 MedDRA、WHODrug、LOINC、Med-RT、UNII、SNOMED 六类参数；SQL 引擎也为这六类提供 reader。代码路径表明具备输入和处理实现，但 UI 只检查路径存在，不能验证字典目录结构、版本解析及具体规则执行；当前测试没有字典端到端覆盖，因此真实数据支持情况仍未确认。
- 原因结论：此项的不确定性来自把不同上游/引擎路径的能力混为一谈，以及缺少真实 Define-XML 与字典的端到端验证；代码检查没有证实“当前 SQL 引擎完全未实现”。
- 更新建议：先用受支持版本的 Define-XML 和依赖 Define-XML 的规则验证现有路径；如仍决定移除，应将其作为产品范围决策，明确清理界面、请求字段和 CLI 参数。字典则按类型准备合规样例，逐项验证读取、版本显示和相关规则结果；在验证前不要把“有 reader”表述成已完成人工验收。
- 代码依据：`src/cdisc_rules_checker/ui/main_window.py`、`src/cdisc_rules_checker/engines/core_sql.py`、`vendor/core/core.py`、`vendor/core/scripts/run_sql_validation.py`、`vendor/core/cdisc_rules_engine/rules_engine.py`、`vendor/core/cdisc_rules_engine/models/sql_external_dictionaries_container.py`。

#### [2026-12-05 undefined model undefined] 字典代码、规则缓存与 README 核查补充

- 应用输入：界面接受 `TYPE=PATH`；`CoreSqlEngineAdapter` 映射 MedDRA、WHODrug、LOINC、MED-RT、UNII、SNOMED 六类 CLI 参数。`ValidationRequest` 目前只检查路径存在，不校验目录结构或字典版本。
- SQL 引擎：`SqlExternalDictionariesContainer` 为六类字典均注册 reader，SQL 数据服务会读取提供的目录并装载字典元数据及内容。因此代码证实引擎支持用户提供的外部字典；字典不随引擎打包。
- SDTMIG rules：按固定 `rules.pkl`、`rules_dictionary.pkl` 及 `rule_required_inputs.py` 的字典依赖识别逻辑扫描，3.2、3.3、3.4 每版都有相同的 26 条需字典规则：MedDRA 12、WHODrug 3、LOINC 1、MED-RT 2、UNII 6、SNOMED 2。示例 `CORE-002120` 需要 LOINC 字典及 Define-XML 中的版本信息。缺少规则所需字典时，CORE 将相关结果标为 Not applicable/Skipped，而不是规则失败。
- README 对照：当前官方 `cdisc-org/cdisc-rules-engine` README 指出 SDTM/FDA Business Rules 使用 Verisian SQL fork，但没有明确说明外部字典能力；这属于 README 未说明，不能据此判定不支持。项目固定上游 [`verisianHQ/cdisc-rules-engine` v1.0.0 README](https://github.com/verisianHQ/cdisc-rules-engine/blob/v1.0.0/README.md#external-dictionaries) 明确写出部分规则会校验外部字典、引擎不附带字典、用户需提供文件路径，未提供时相关规则会 SKIPPED；README 列出六种字典及目录要求。官方 README：[cdisc-org/cdisc-rules-engine](https://github.com/cdisc-org/cdisc-rules-engine/blob/main/README.md#which-engine-should-i-use)。
- 结论与建议：SQL 引擎、应用参数和当前 SDTMIG rules 都支持外部字典，且规则缓存实际引用了六类字典。功能级静态证据已确认，但没有用真实字典目录和研究数据完成人工端到端验证；后续应按 README 目录格式逐类验证 reader、版本识别、代表规则结果及缺少输入时的跳过提示。本次未修改代码、未新增或运行测试、未完成人工验证；ISSUE-001 仍待实际验收。

### [2026-12-05] ISSUE-2026-12-05-002 — 增加单个文件验证并兼顾基础域

- 状态：待更新
- 问题与影响：需要增加单个数据集文件的验证方式。仅验证所选文件可能无法覆盖依赖其他基础域的规则；应考虑 DM、EX 等基础 domain，以尽量保证验证结果完整。
- 发现依据：用户提出的功能需求。
- 原因：待实现及需求边界确认。
- 解决办法：增加单文件验证入口；设计时评估如何纳入 DM、EX 等必要基础域，并说明基础域缺失时对结果完整性的影响。
- 新增测试及运行结果：待实现后补充，重点验证单文件输入、基础域参与方式及结果完整性提示。
- 人工验证：未进行；待实现后验证。
- 解决日期：
- 后续进展：

#### 调查结论与更新建议（2026-12-05）

- 原因：应用的输入模型以目录为单位：界面使用目录选择器，`ValidationRequest` 要求 `source_path` 是目录，并只枚举该目录的直接子项。当前没有单个文件选择或“主数据集 + 上下文数据集”的概念。因此限制在应用输入层，而非 CORE 完全不支持单数据集；CORE CLI 支持重复传入 `-dp`，现有集成测试也覆盖了只含一个 DM 数据集的验证。
- DM/EX 完整性：当前应用把目录中全部 XPT/SAS7BDAT 路径传给 CORE，没有按主数据集筛选结果或解析规则所需的基础域。把 DM/EX 一律硬编码进单文件验证没有代码依据，且可能多跑与目标无关的规则；具体依赖需要按规则元数据或实际规则执行确认。
- 更新建议：增加“目标文件”选择，并允许用户补充上下文文件或目录；将目标与上下文以多个 `-dp` 传入 CORE。实现前明确报告范围是只展示目标域，还是展示全部传入数据集的结果；对缺少规则所需上下文的情况给出提示，避免把不完整结果误认为完整验证。
- 代码依据：`src/cdisc_rules_checker/ui/main_window.py` 的目录选择、`src/cdisc_rules_checker/models/run.py` 的目录校验和文件枚举、`src/cdisc_rules_checker/engines/core_sql.py` 的多路径 `-dp` 组装、`vendor/core/core.py` 的多次 `--dataset-path` 支持、`tests/integration/test_real_core_sql_engine.py` 的单 DM 数据集用例。

#### [2026-12-05 undefined model undefined] 逐版本跨 domain 依据

- SDTMIG 3.2、3.3、3.4 的目标 domain 关联清单、逐版本差异、CORE ID 级规则证据，以及单域验证候选上下文文件依据，统一见 [resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx](resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx)。后续单域验证设计以该工作簿为理论依据；本文件不重复规则明细。
- 工作簿基于项目固定规则缓存 revision。候选上下文不代表每次运行都必需，也不保证单文件结果完整；未修改代码、未新增或运行测试，未用真实 study 人工验证。

#### [2026-12-06 gpt-6.2-sol undefined] 单域验证更新计划

- 用户确认缺少关联文件时提示并允许继续验证，应用的 Issue 仅显示目标 domain。按目录选择、关联文件载入、结果口径和真实 CORE 验收见 [单域验证与关联数据集载入计划](plans/cdisc-rules-checker-single-domain-validation-plan-2026-12-06.md)，关联依据见 [跨域规则工作簿](../resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx)。当前为计划阶段，实施、测试和人工验收均待开展。

- [2026-12-06 gpt-6.2-sol undefined] 按用户提出的分 Tab 方式，在计划第 6 节补充验证设置界面、表单切换、共用运行与结果区域及界面验收要求。

- [2026-12-06 gpt-6.2-sol undefined] 在计划第 7 节补充自动化验收、缺条件的自动化项目和人工验收。目前缺少已配置的真实 CORE 运行条件、带预期结果的多域样例，以及最终包的目标 Windows 验收环境和性能基线。具体缺项与补齐后的验证方式见计划。

- [2026-12-06 gpt-6.2-sol undefined] 单域验证计划第 8 节补充自动化验收执行清单，逐项记录样例、断言、执行入口和证据要求。新增与运行用例均待施工阶段开展。

- [2026-12-06 gpt-6.2-sol undefined] 已完成单域验证源码实现。原入口按目录传入全部文件，现新增独立单域 Tab，按版本选入目标和关联文件，缺关联域时提示并允许继续，应用 Issue 只显示目标域。新增应用层回归及真实 CORE 集成用例。合成 DS／DM／LB 在三版 SDTMIG 共完成 9 次对照，同一跨域规则在单域加 DM 和整套运行中均命中目标域。Windows 实包、其余格式及资料场景、性能和人工验收仍待开展。详见 [施工及验收记录](plans/cdisc-rules-checker-single-domain-validation-plan-2026-12-06.md#9-施工结果与验收记录)。

#### [2026-12-06 gpt-6.2-sol undefined] 验收边界修订

- 用户重新明确：单域 fake-data corpus 的首要目标是验证 dependency resolver 是否选入正确 context，以及 mapped-context 是否复现 full-study 的相关 target-domain 结果；不重新验证 CORE rule 内部变量比较或 CDISC 业务逻辑。
- 静态依赖的 positive/negative 改为同一固定 study 的 scope 对照：context 存在并被选入，或 context 仍在 full study 但被 target-only 省略。DSSTDTC/DTHDTC、EPOCH、IDVAR/IDVARVAL 等只作为稳定观察信号，不再做规则语义 mutation。
- 动态依赖只对 resolver 实际读取的 `RDOMAIN` 及其导致的 context 选择、缺失和警告进行测试。原先计划中用 IDVAR/IDVARVAL 触发 CORE issue 的部分不再作为 resolver 的 PASS/FAIL。
- 本修订尚未生成 pilot fixture、未运行新的 CORE 对照；具体 pilot gate 和后续全量范围见 [跨域 fake-data 验收计划](plans/cdisc-rules-checker-cross-domain-fixture-validation-plan-2026-12-06.md#17-pilot-scope-revision--dependency-resolver-boundary)。
- [2026-12-06 gpt-6.2-sol undefined] 已完成小范围 pilot：7 个固定数据 study、9 个 manifest 条目、21 个 XPT 全部读回通过；9/9 resolver selection 与独立工作簿 expected 一致，6/6 三范围 mapped/full target evidence 对照通过，3 个版本差异 mapping-only 条目通过。真实 CORE 使用固定 Verisian SQL Engine 1.0.0/revision 完成；target-only 的 Skipped、Dependency unavailable 和 Execution error 均按 native 状态保留，未计为 PASS。SAS7BDAT/mixed、全量矩阵、Windows 和人工验收仍未完成。

### [2026-12-05 gpt-6-luna undefined] ISSUE-2026-12-05-003 — 完善 README 并评估中英文双版本维护

- 状态：待更新
- 问题与影响：需要完善项目 README；后续考虑分别维护中文和英文 README，方便不同语言的使用者阅读。
- 发现依据：用户提出的文档需求。
- 原因：待评估 README 当前内容及双语维护范围。
- 解决办法：完善 README，并评估采用中文、英文两份文件长期维护的可行方式。
- 新增测试及运行结果：文档项，不涉及软件测试；完成时检查链接、命令和中英文内容一致性。
- 人工验证：未进行；待文档更新后检查。
- 解决日期：
- 后续进展：

#### 调查结论与更新建议（2026-12-05）

- 原因：当前根目录只有中文 `README.md`，内容覆盖项目定位、本地开发、Windows 构建、数据与运行目录及许可来源；没有英文版，也没有双语维护或内容对照规则。这是文档覆盖不足，不是代码功能故障。
- 更新建议：保留中文说明并新增英文 README（或明确哪种语言作为 GitHub 默认首页），在两份文件顶部互相链接；保持用途、安装/构建、支持格式、运行限制、引擎来源、输出与人工验收章节一致。文档完成后核对链接、命令和双语内容。
- 代码依据：根目录 `README.md` 当前内容；仓库没有第二份 README。

### [2026-12-05 gpt-6-luna undefined] ISSUE-2026-12-05-004 — 评估预转换数据并改用官方 pandas 引擎

- 状态：待评估
- 问题与影响：当前验证中，XPT 通常能较顺利地生成报告；SAS7BDAT 容易在报告生成阶段卡顿，影响验证流程。
- 发现依据：用户反馈的当前验证结果；卡顿是否稳定复现及具体发生阶段尚未确认。
- 原因：待定位，尚不能确认问题来自 SAS7BDAT 读取、引擎处理还是报告生成。
- 解决办法：评估验证前先将数据转换到本地或临时目录中的 XPT 或 CSV，再使用官方 `cdisc-org/cdisc-rules-engine` pandas 引擎验证；同时评估转换准确性、结果一致性及能否移除 SQL 引擎依赖。方案尚未确定。
- 新增测试及运行结果：尚未添加或运行；评估后需验证 SAS7BDAT 转换结果与报告内容的一致性。
- 人工验证：未进行；待方案评估及实现后验证。
- 解决日期：
- 后续进展：当前仍使用 Verisian SQL 引擎，待评估完成后再决定是否调整。

#### 调查结论与更新建议（2026-12-05）

- 已确认的代码路径：CORE 按规则顺序执行；完成规则后才推进规则进度。随后 JSON、XLSX 报告逐个生成，CORE 只在全部报告结束后打印总验证时间和报告生成时间。JSON 导出会先构造完整的 summary/details/rules 结构再写文件。独立 app 收到 CORE 退出后，还会重新读取全部源文件计算 SHA-256、一次性 `json.loads()` 整份 JSON，再逐条写入 SQLite。应用进度将裸百分比解释为“验证规则进度”，没有明确的报告写入、复核哈希和 JSON/SQLite 阶段状态。
- 原因结论：代码确认存在多个可能造成长时间无明显进展的串行/全量处理阶段，且进度显示无法准确区分报告生成与 app 后处理。SAS7BDAT 相比 XPT 的卡顿是否由数据量、CORE 读取、特定规则、报告体积、源文件复核哈希或 JSON/SQLite 后处理导致，当前没有实际运行日志和分阶段计时，不能据此断定具体根因或认定转换引擎即可解决。
- 更新建议：先对同一份研究数据记录各阶段开始/结束时间、最后一条 CORE 日志、源文件总字节数、JSON/XLSX 大小及进程 CPU/内存；将 CORE 验证、CORE 报告写入、源文件复核、JSON 解析、SQLite 入库分别计时。再比较 XPT 与 SAS7BDAT 输入。只有确认耗时阶段后再决定是否预转换；若采用转换方案，需对照数据行数、变量、缺失值、报告问题与规则状态，确认结果一致。
- 代码依据：`vendor/core/scripts/run_sql_validation.py`、`vendor/core/cdisc_rules_engine/services/reporting/json_report.py`、`src/cdisc_rules_checker/engines/core_sql.py`、`src/cdisc_rules_checker/staging.py`、`src/cdisc_rules_checker/results/core_json.py`、`src/cdisc_rules_checker/results/sqlite_store.py`。当前仓库没有该 SAS7BDAT 卡顿案例的运行日志或报告文件。

### [2026-12-05 gpt-6-luna undefined] ISSUE-2026-12-05-005 — 打包独立 app 并完成人工验证

- 状态：待处理
- 问题与影响：项目改为独立 app 后尚未完成人工验证，需尽快生成可运行安装包并验证，确认交付包和主要操作流程可用。
- 发现依据：用户反馈独立 app 尚未经过人工验证。
- 原因：打包及人工验收尚未完成；具体打包流程待确定。
- 解决办法：尽快打包并进行人工验证；可评估使用 GitHub Actions 构建 Windows 包，打包方式尚未确定。
- 新增测试及运行结果：待打包方案确定后补充；目前未新增或运行相关测试。
- 人工验证：未进行；待生成安装包后验证启动、数据选择、规则运行和报告生成流程。
- 解决日期：
- 后续进展：

#### [2026-12-05 undefined model undefined] 调查结论与更新建议

- 原因：打包机制并非缺失。`.github/workflows/windows-build.yml` 已在 `main` push 和 PR 时运行 Windows 构建；`scripts/build_windows.ps1` 执行静态检查、完整测试套件、PyInstaller 打包、包内 smoke test、release manifest 校验及 ZIP 校验和生成。GitHub Actions run `47387268625` 对应当前 `main` commit `82db6e5b9d2a9c0de32a9f26b1d95ac7b128aa57`，构建、校验和产物上传全部成功。Issue 未闭环的原因是 CI 成功不等于用户已在真实 Windows 环境完成人工验收，仓库也没有实机验收记录。
- 现有产物：GitHub Actions artifact `CDISC-Rules-Checker-Windows-x64`，大小约 151 MB，已于 2026-12-04 17:29 UTC 创建，当前未过期，预计 2026-12-18 17:29 UTC 过期。workflow 产物是 ZIP 应用包及 SHA-256 文件，不是安装程序。
- 验证证据：[Windows Package run 47387268625](https://github.com/Catppl/CDISC-Rules-Checker/actions/runs/47387268625) 的 Windows job、Build standalone package、Verify checksum file、Upload package artifact 步骤均成功。该自动化流程未提供真实用户机器、真实研究数据和完整业务流程的人工验收证据。
- 更新建议：优先在产物过期前下载 ZIP 与校验和文件，在 Windows 机器校验哈希、完整解压并启动 GUI；用代表性 XPT 与 SAS7BDAT study 分别执行验证，确认规则结果、诊断信息及 JSON/XLSX 导出可用，并记录 Windows 版本、CORE 首次运行依赖安装情况及结果。若要覆盖当前未验证的格式或报告性能，应保留输入特征和阶段日志。现阶段无需另建 GitHub Actions 打包流程；完成手工验收后再记录其范围和结果。
- 新增测试及运行结果：本次没有新增或运行测试。已有 workflow 的自动化构建及包内 smoke/probe 均通过，不能替代上述人工验收。
- 人工验证：未完成；本次只检查仓库配置与 GitHub Actions 结果，没有下载、安装或运行产物。
- 代码依据：`.github/workflows/windows-build.yml`、`scripts/build_windows.ps1`、根目录 `README.md`；GitHub Actions run `47387268625` 与 artifact `15869522960`。

#### [2026-12-06 gpt-5.6-luna undefined] 文档归档位置调整

- CDISC Rules Checker 相关设计、施工、验证记录已集中复制到 `docs/plans/`；本文件已移动到 `docs/update.md`。后续 issue 更新继续追加到本文件，不在项目根目录重新建立 `update.md`。

#### [2026-12-06 gpt-5.6-luna undefined] 版本记录归档位置调整

- CORE Rules Engine 版本记录已从项目根目录移动到 `docs/reversion.md`。后续只有 CORE 或 rules/cache 变更时才继续追加该文件；根目录保留 `AGENTS.md` 作为 Codex 项目入口。

### [2026-12-06 gpt-6.2-sol undefined] 全局单域跨域 fake-data 验收进展

- 已将 pilot 范围扩展到工作簿全部 3.2/3.3/3.4 条目：171 个目标版本 study、1,156 个 XPT 文件、5,257 条独立 evidence row；全部文件读回 PASS。
- Resolver selection 171/171 PASS，171/171 排除无关 sentinel domain。真实固定 Verisian CORE SQL Engine 完成 171 条 target-only、mapped-context、full-study 三范围对照（513 次 run）。
- mapped/full 目标行为 168 条通过；3 条失败集中在 TV（3.2/3.3/3.4）的 CORE-000952。SAS7BDAT/mixed 仍 BLOCKED，未伪造格式通过。
- 证据文件见 `tests/fixtures/sdtm_cross_domain/global/resolver-audit.json`、`core-summary.json` 和 `coverage-report.json`；完整 CORE run diagnostics 保留在 `/private/tmp/cdisc-cross-domain-global/results-runs/`。

### [2026-12-06 gpt-6.2-sol undefined] ISSUE-2026-12-06-001 — TV/CORE-000952 mapped/full 状态差异

- 状态：待处理，已定位并保留失败证据。
- 问题与影响：`G-3.2-TV`、`G-3.3-TV`、`G-3.4-TV` 中，mapped-context 的 CORE-000952 为 `SKIPPED`，full-study 为 `SUCCESS`；目标域未出现 Issue identity 差异，但该状态差异使 216 个 scope-variant evidence 行不能计为通过。
- 原因：全局 generic fixture 只提供最小通用列，未提供 CORE-000952 所需的完整 TV/TA 适用性字段；full-study 额外 domain 又改变了该规则的适用性判定。该差异不是 resolver context 选择错误，不能通过修改 CORE、rules/cache 或 resolver 消除。
- 解决建议：为 TV/CORE-000952 编写独立 rule-specific fixture recipe，只补充该规则必要的固定字段并保持三种 scope 数据字节不变；若经独立规则证据确认该条仅在 study inventory/full-study 语境执行，则将其标为明确的 scope 前置条件并从 resolver 的 mapped/full 等价断言中单独分类。复测前不得把当前 FAIL 改写为 PASS。
- 新增测试及运行结果：已完成全局 XPT 读回、resolver 171/171、真实 CORE 513 次 scope run；失败条目、native status/reason 和目标 Issue 已写入 `global/core-summary.json` 与 `global/coverage-report.json`。尚未新增 TV 专用 recipe。
- 人工验证：未完成；尚未在 Windows 实包或人工 UI 中复现该条差异。
- 解决日期：
- 后续进展：保持 `FAIL_MAPPED_FULL_TARGET_DIFFERENCE`，待 rule-specific fixture/适用性决策后复测。

#### [2026-12-06 gpt-6.2-sol undefined] 决策闭环

- 决策：该差异不改动代码，也不再作为 dependency resolver 失败。原因是 resolver 已正确选入工作簿要求的上下文，mapped/full 没有目标域 Issue identity 差异；差异仅是 CORE 原生的规则适用性状态（`SKIPPED` 与 `SUCCESS`）。
- 处理方式：保留 CORE 原生 status/reason 和诊断信息，由用户在实际 study 上判断；本项目的 resolver 验收结果以选域正确性和目标域 Issue identity 为准。相关决策已追加至 `docs/decision.md`。
- 验证与人工验收：未修改代码、CORE 或 rules/cache；既有全局 evidence 和回归测试结果保持不变。人工判断由用户在实际报告界面完成，尚未进行 Windows 实包人工验收。
- 状态：已按决策关闭本 issue 的代码变更要求；原始运行记录和差异证据保留，不删除或改写。

#### [2026-12-06 gpt-6.2-sol undefined] 全局 evidence 追溯复核补充

- 复核发现原汇总有 9 条证据行未挂接：每版 `SUPPDM` 1 条已补入对应 `SUPP--` fixture 并重跑该版本 scope；每版 `AP--` 2 条因没有对应的“单域建议”目标条目，现明确标记为 `BLOCKED_UNMAPPED_EVIDENCE`。
- 修正后的全局 manifest/coverage report 为 5,260 条已挂接 evidence row、6 条 unmapped row、15,786 个覆盖行；未覆盖 222（TV/CORE-000952 216 + AP-- unmapped 6）。原生 CORE 结果未被改写，未修改应用、CORE 或 rules/cache。
- 回归验证：单域 focused tests 7/7 PASS；完整测试套件 70 PASS、2 个条件性真实 CORE 测试因环境变量缺失 SKIPPED；4 个全局脚本 `py_compile`、Ruff check/format 和 `git diff --check` PASS；全量生成器重跑后 1,156 个 XPT 文件 SHA-256 与项目 corpus 一致。

#### [2026-12-06 gpt-6.2-sol undefined] CORE ID logical index 增量

- 已根据现有 global manifest、evidence refs、core-summary 和 coverage metadata 自动生成 `tests/fixtures/sdtm_cross_domain/global/core-index.json`，未重排或复制现有 fixture，也未修改生产 resolver、CORE 或 rules/cache。
- 当前索引包含 113 个 unique CORE ID、5,260 个 evidence entry；manifest 与 index 的 CORE ID 集合一致，完整性检查通过。
- 新增 `scripts/build_sdtm_cross_domain_core_index.py` 和 `scripts/query_sdtm_cross_domain_core_index.py`；索引保留 version/target/scenario/evidence 的多重映射，并预留 rule-specific fixture 与 disposition 字段。
- 已验证生成确定性、source SHA-256 追溯、Ruff/编译检查、`git diff --check` 和完整测试套件（70 PASS、2 个条件性真实 CORE 测试 SKIPPED）。施工计划与详细结果见 `docs/plans/cdisc-rules-checker-core-id-logical-index-plan-2026-12-06.md`。

#### [2026-12-06 gpt-6.2-sol undefined] CORE ID logical index 完整性补充

- 复核发现 manifest 的 `unmapped_evidence_rows` 不能从 CORE ID 完整性统计中排除；已将 6 条 `AP--/CORE-000235` evidence 行纳入索引，并保留其 `BLOCKED_UNMAPPED_EVIDENCE` 原因。
- 这些 entry 没有现有 fixture scenario，因此不生成 XPT、不伪造 fixture path 或 PASS；索引标记为 `fixture_type=unmapped`，待后续补齐映射或 rule-specific recipe。
- 修正后的索引为 114 个 unique CORE ID、5,266 个 entry，完整性检查通过；详细修正记录见对应计划的“完整性边界补充”。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-002 — rules 更新验证的 full-study 独立性与发布边界

- 状态：已查明原因，计划已修正；代码尚未修改。
- 问题：规则证据更新计划原先把 Excel-mapped-context 和 full-study 描述成两条独立链，但当前 `scripts/generate_sdtm_cross_domain_global.py` 也从 Excel 的“建议一并准备的候选文件”生成 global context。若 Excel 漏掉某个 dependency，mapped-context 和 full-study 可能同时漏掉，比较结果会循环自证。
- 影响：`manifest CORE IDs == core-index CORE IDs` 只能证明 index 没有遗漏 manifest 已知内容，不能发现 rules/cache 中整条 CORE rule 未进入 Excel/manifest；`core-index.json` 若被用来决定 full-study 输入，还会混淆 post-run traceability 与 pre-run domain universe。
- 原因依据：已核对当前 commit `07eafaf` 的 `scripts/generate_sdtm_cross_domain_global.py`（读取“建议一并准备的候选文件”）和 `scripts/build_domain_dependencies.py`（从 Excel 生成 dependency JSON）。
- 更新建议：新增 rules-derived full-study universe/manifest，唯一输入为 pinned rules/cache、rule snapshot 和明确 fixture recipe；Excel 只生成 `sdtm-domain-dependencies.json` 与 mapped-context。`core-index.json` 改为 CORE run 后的实际 fixture/结果索引；新增 rules snapshot 全量 CORE classification gate；所有产物先写入 `build/rules-evidence/<revision>/`，完成 completeness、provenance、comparison 和 reopen 校验后才 promotion 到 active resources。
- 计划记录：已将上述边界追加到 [规则证据工作簿生成与重新验证计划](plans/cdisc-rules-checker-rules-evidence-workbook-regeneration-plan-2026-12-07.md) 第 21 节，并明确现有 global generator 的 workbook-derived full-study 只是待改造缺口。
- 新增测试及运行结果：本次为文档/计划修订，执行了当前实现与计划的一致性核对；未修改代码，未新增或运行软件测试。后续施工必须增加 rules snapshot 全量 CORE completeness、独立 full-study manifest、staging 不覆盖 active、promotion 前后 SHA 和 artifact reopen 测试。
- 人工验证：未进行；当前仅完成代码阅读和计划审阅，未执行新的 rules 更新回放或 Windows 实包验证。
- 解决日期：
- 后续进展：待后续施工实施 rules-derived full-study generator、completeness gate 和 staging/promotion 编排；在此之前不得把当前 workbook-derived global corpus 宣称为独立 full-study 验证证据。

#### [2026-12-07 gpt-6.2-sol undefined] 计划流程图补充

- 已在规则证据工作簿计划第 21.9 节加入正式流程图，明确 Excel dependency chain、rules-derived full-study chain、target-only 诊断 scope、post-run core-index、normalized comparison、completeness/provenance/reopen gate 以及 staging → promotion 顺序。
- 本次仍为文档更新，未修改代码、CORE、rules/cache 或 active resource；自动化测试和人工验证均未新增/执行。

#### [2026-12-07 gpt-6.2-sol undefined] 文件夹架构补充

- 已在计划第 21.11 节增加程序文件、active 资源、固定 fixture、revision staging、三种 CORE scope、比较结果、人工查看 Excel、发布门禁和 promotion 清单的目录架构图。
- 已明确 `20-excel-chain` 与 `30-full-study-chain` 的物理分区，以及 `core-index` 位于 full-study 执行后的追溯位置；本次未创建这些计划目录，也未修改代码。
- 新增测试及运行结果：执行 `git diff --check` 通过；未运行软件测试。
- 人工验证：未进行；该变更为施工计划和文档架构设计。

#### [2026-12-07 gpt-6.2-sol undefined] 施工前五项边界补充

- 已将正式契约中的旧流程清除并重写：§4、§7、§15、§16 现在只描述 rules snapshot → 独立双链 → comparison → gate → promotion。
- 已明确 comparison rule set 来自 rules snapshot/classification；Excel evidence row 不再决定 CORE ID 是否进入比较，canonical join key 为 `rules_revision + SDTMIG version + target domain + CORE ID`。
- 已明确 Excel chain 与 rules-derived full-study chain 不得共享 domain 推导业务函数，full-study 使用保守 superset，并增加删除 Excel evidence row 的漏项检测要求。
- 已明确 `build_domain_dependencies.py` 和其他 builder 必须支持显式 staging CLI 输入/输出，不能硬编码 active resource 路径。
- 已明确 promotion 后使用 `resources/rule-evidence/index.json` 作为 current pointer，查询工具默认跟随 current core-index；新 regression baseline 版本化保存，历史 `global/` corpus 不静默覆盖。
- 新增测试及运行结果：本次仅完成计划和记录修订，`git diff --check` 待本轮结束执行；未修改代码，未运行软件测试。
- 人工验证：未进行；待施工实现后验证 CLI 隔离、rules snapshot 漏项、pointer 更新和 regression baseline 生命周期。

#### [2026-12-07 gpt-6.2-sol undefined] 本轮文档校验结果

- `git diff --check` 已通过。
- 本轮未修改代码、CORE、rules/cache 或 active resource；未运行软件测试，人工验证仍未进行。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-003 — rules revision 原子 promotion 契约

- 状态：计划已补充；未实施 promotion code。
- 问题：已有 staging → gate → promotion、`promotion-manifest.json` 和 `resources/rule-evidence/index.json`，但尚未明确 manifest 是否为权威 release contract、required artifact 的完整清单、pointer switch 的最终提交点以及失败恢复语义。
- 影响：若 workbook、dependency JSON、catalog、core-index 或 regression manifest 分步复制，可能出现新旧 revision 混合，应用和默认查询流程无法判断当前整套 artifact 是否一致。
- 原因：原计划只描述“写入 revision 目录、更新 active compatibility files、切换 pointer”，没有把 source/destination/expected SHA/role/required、promotion 顺序和 rollback 约束完整固化。
- 更新建议：已在计划 §7 阶段 F 和 §21.6 增加原子 promotion 契约。`promotion-manifest.json` 作为权威执行清单；先验证所有 required source artifact，再写入 revision 目录并校验 destination SHA，使用 temporary file → validate → atomic replace 更新 active compatibility files，最后才原子切换 `resources/rule-evidence/index.json`。pointer 切换前失败时保持旧 revision、恢复旧 active path；成功后保存 promotion result、manifest SHA 和 promoted artifact SHA。
- 测试要求：增加 successful promotion、missing artifact、wrong SHA、revision mismatch、copy/write failure、active copy 中途失败回滚、no mixed revision 和 manifest authority 测试。
- 新增测试及运行结果：本次仅修改计划和记录；`git diff --check` 待本轮结束执行，未修改代码、active resource、CORE 或 rules/cache，未运行 rules regeneration。
- 人工验证：未进行；待 promotion code 实施后验证失败恢复、旧 revision 可用性和 pointer commit point。
- 解决日期：
- 后续进展：施工时以 `promotion-manifest.json` 和 `index.json` current pointer 的原子切换契约为唯一发布实现依据。

#### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-003 补充：崩溃恢复与 manifest 自哈希边界

- 已补充 crash recovery：promotion journal 记录状态、旧/新 SHA、备份和替换进度；下一次 promotion 或应用读取 active compatibility files 前，若发现未完成的 active replacement 且 pointer 仍为旧 revision，必须先幂等恢复旧文件并校验旧 SHA；备份缺失或状态矛盾时进入 `RECOVERY_BLOCKED`。
- 已补充 manifest 哈希约束：`promotion-manifest.json` 不在自身 artifacts 清单中记录自身 SHA，也不把 `promotion-result.json` 的 SHA 写回 manifest；由 result 外部记录 manifest SHA，最终 index 记录 manifest/result SHA，形成 `manifest → result → index` 单向链。
- 新增测试要求：强制终止发生在 workbook 替换后、dependency JSON 替换前时，下一次启动必须恢复旧 active revision；另测备份缺失、journal 损坏、manifest 自哈希循环和 no-mixed-revision。
- 本轮仍仅更新文档，未实施 promotion code、未修改 active resource、未运行 rules regeneration 或人工验证。

#### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-003 补充：pointer 是唯一 commit authority

- 已明确 `resources/rule-evidence/index.json` 是唯一 commit authority；journal 状态、revision 目录是否存在或 compatibility file 的修改时间都不能决定 current revision。
- pointer 仍指向 old revision 时，未完成 promotion 才允许 rollback；pointer 已切换到 new revision 时，promotion 已经 committed，即使 journal 尚未写成 `COMMITTED`，也只能校验新 artifact 并 roll forward/reconcile journal，严禁恢复旧 active compatibility files 或把 pointer 改回旧 revision。
- 新增测试要求：模拟 pointer 已切换但进程在 journal 标记 `COMMITTED` 前崩溃，下一次启动必须保留 new revision 并完成 reconcile；同时覆盖 pointer 缺失/损坏和 old/new 不匹配的 `RECOVERY_BLOCKED`。

#### [2026-12-07 gpt-6.2-sol undefined] 本轮 promotion 文档校验结果

- `git diff --check` 已通过。
- 本轮未实施 promotion code，未修改 active resource、CORE 或 rules/cache，未运行 rules regeneration；人工验证未进行。
