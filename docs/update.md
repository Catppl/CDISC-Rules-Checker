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

#### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-004 — rules snapshot/classification 施工首步

- 状态：第 1–2 步已开始并完成基础实现；完整 rules update 流程尚未完成。
- 问题/依据：原仓库没有从 pinned `list-rules` 产出可复现 snapshot 和全量 classification 的工具；现有 catalog builder 只能直接调用 CORE，不能把 snapshot 作为后续 staging 的稳定输入。当前主机也没有项目声明的 Python 3.12 环境，CORE CLI 的真实依赖缺少 `dask`，因此本轮不能执行真实 `list-rules` CLI 回放。
- 解决办法：新增 `src/cdisc_rules_checker/rules_snapshot.py` 和 `scripts/generate_rules_snapshot.py`。工具支持真实 CORE `list-rules` 输入，也支持固定 JSON 回放输入；输出包含 rules revision、cache/source SHA、每条 rule hash、版本和分类，且 fail closed 检查 snapshot/classification ID 集合一致。`scripts/build_core_rule_catalog.py` 增加 `--rules-snapshot`，使 catalog 可消费 staging snapshot。
- 测试及结果：新增 `tests/unit/test_rules_snapshot.py`，5/5 PASS；与既有 rule catalog 测试合计 8/8 PASS；Python 3.13 `compileall`、`git diff --check` PASS；用当前缓存 pickle 做只读结构核对得到 SDTMIG 3.2/3.3/3.4 共 1619 个版本化规则项，分类为 `NON_CROSS_DOMAIN=1348`、`CROSS_DOMAIN_EVIDENCE=112`、`DYNAMIC=129`、`BLOCKED=30`，snapshot/classification ID 校验通过。该缓存核对不是 CORE CLI 回放，不能替代真实 CORE 环境验收。
- 人工验证：未完成；未生成 candidate workbook、dependency JSON、full-study manifest，也未修改 active resource。
- 后续进展：补齐 Python 3.12/CORE 依赖后，用固定 `list-rules` CLI 重新生成并 reopen staging snapshot；随后继续 §15 第 3 步的 candidate workbook/evidence parser，再进入 Excel chain。

[2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-004 施工补充：使用当前 cache 提取的固定 JSON replay 做了 CLI 级回放，3 个 SDTMIG 版本各 1 条规则成功生成 snapshot/classification，catalog 读取 snapshot 生成 9 条 entry；classification 中记录的 snapshot 文件 SHA 与实际文件一致。另以错误 revision 验证 catalog fail closed（退出码 1）。真实 CORE CLI 仍因 `dask` 缺失未执行。

[2026-12-07 gpt-6.2-sol undefined] 完整 unittest 收集复核：46 个用例中 2 个条件性真实 CORE 用例 SKIPPED，5 个既有应用/UI/IPC 用例因当前 Python 3.13 环境缺少 `PySide6` 导入失败；本次新增 snapshot/catalog focused tests 未出现失败。该结果仍为环境阻塞，不宣称完整回归通过。

#### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-005 — candidate workbook/evidence parser 施工

- 状态：§15 第 3 步基础实现完成；尚未进入 Excel dependency JSON、full-study 或 promotion。
- 问题/依据：规则更新流程需要把 rules snapshot/classification 与现有 `规则证据` 对照，但不能让 workbook 自己生成 expected result，也不能在 staging 阶段覆盖 active workbook。此前仓库没有候选工作簿生成器、自动异常 sheet 或 reopen gate。
- 解决办法：新增 `scripts/rules_evidence_workbook.py` 和 `scripts/generate_sdtm_cross_domain_evidence_workbook.py`。生成器保留既有 evidence 基线，新增 `规则快照`、`自动异常`、`校验汇总`，按 `rules_revision + SDTMIG version + CORE ID` 统计已有 evidence；eligible 且缺失 evidence 的条目标记 `UNCOVERED`，`BLOCKED`/`UNRESOLVED` 原样留证。输出路径禁止位于 `resources/`，保存后重新打开并检查必需 sheet。
- 测试及结果：新增候选工作簿测试 2/2 PASS；与 snapshot、catalog 测试合计 10/10 PASS；固定 JSON replay CLI 生成候选 XLSX，重新打开确认 7 个 sheet、行数和结果 JSON；`ruff`、`compileall`、`git diff --check` PASS。
- 人工验证：未完成；本轮未更新 active workbook、dependency JSON、rules/cache 或 CORE，也未使用真实 `list-rules` CLI。
- 后续进展：补齐 Python 3.12/CORE 依赖后，用真实全量 snapshot 运行候选工作簿；随后按 §15 第 4 步改造 `build_domain_dependencies.py` 为显式 staging CLI。

[2026-12-07 gpt-6.2-sol undefined] 第 3 步完成后的完整 unittest 收集为 48 个用例：2 个条件性真实 CORE 用例 SKIPPED，5 个既有 UI/IPC/app 用例因缺少 `PySide6` 导入失败；新增候选工作簿和 snapshot/catalog 测试均通过。该环境阻塞仍未改变，不能宣称完整回归通过。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-006 — Excel dependency builder 仍写死 active resource

- 状态：§15 第 4 步已完成 staging-safe 基础实现；尚未 promotion。
- 问题与影响：原 `scripts/build_domain_dependencies.py` 固定读取 `resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx`，并直接写入 `resources/sdtm-domain-dependencies.json`，无法在 rules 更新验证阶段隔离 candidate artifact，存在未通过门禁就覆盖 active resource 的风险。
- 原因：脚本没有显式输入/输出接口，也没有对候选工作簿 revision 和源文件完整性做门禁。
- 解决办法：改为显式 `--workbook`、`--output`、`--rules-revision`、`--source-workbook-sha256` CLI；校验候选工作簿存在、SHA、必需 sheet 和 `说明与来源!C8` revision；输出带 `schema_version`、`source_pipeline`、源路径、源 SHA、revision 和版本/目标域映射的 staging JSON；任何 `resources/` 输出路径均 fail closed。候选工作簿生成器同步写入目标 revision 到 `C8`。
- 新增测试及运行结果：`tests/unit/test_domain_dependencies_builder.py` 覆盖显式 staging 输出、3.2/3.3/3.4 映射、错误 SHA、错误 revision 和 active 输出拒绝，2/2 PASS；与候选工作簿、snapshot、catalog focused tests 合计 12/12 PASS。真实 staging CLI 回放生成 171 个目标域映射并成功 reopen；`ruff`、Python 3.13 `compileall`、`git diff --check` PASS；active workbook 和 active dependency JSON 未产生 diff。
- 人工验证：未完成；尚未在 Windows 实包或 promotion 流程中人工验证。
- 解决日期：2026-12-07
- 后续进展：按 §15 第 5 步实现不依赖 Excel pair mapping 的 rules-derived full-study universe/builder；继续保持 active resource 不变，直到 promotion 门禁完成。

补充验证：本轮完整 unittest 收集为 50 个用例，2 个条件性真实 CORE 用例 SKIPPED，5 个 UI/IPC/app 用例因当前环境缺少 `PySide6` 导入失败；新增和相关非 UI focused tests 均通过。该结果仍是环境阻塞，不代表完整回归通过。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-008 — comparison rule set 不能由 Excel evidence 驱动

- 状态：§15 第 6 步基础实现完成；尚未接入三种 scope 的真实 CORE 结果比较。
- 问题与影响：如果比较器只遍历 Excel evidence，rules/cache 新增但 Excel 漏掉的 CORE ID 会根本不进入比较，无法发现漏项；这会让 Excel chain 变成 comparison 的隐含 source of truth。
- 原因：此前没有独立的 rules snapshot 驱动 comparison-set artifact，只有 global corpus 的历史摘要和 Excel evidence metadata。
- 解决办法：新增 `scripts/build_sdtm_cross_domain_comparison_set.py`，读取 snapshot/classification 并校验 revision/ID 集合一致，仅为 `CROSS_DOMAIN_EVIDENCE`/`DYNAMIC` 生成 canonical comparison entries；每条 entry 记录 target、CORE ID、rule hash、related domains、dynamic markers 和 `rules_revision + SDTMIG version + target domain + CORE ID` key。Excel evidence 设置为可选 traceability，不参与准入；active 输出路径 fail closed。
- 新增测试及运行结果：新增 `tests/unit/test_comparison_rule_set.py`，覆盖 snapshot 驱动、Excel 可选、canonical key、revision mismatch；2/2 PASS。与前五步 focused tests 合计 16/16 PASS；`ruff`、Python 3.13 `compileall`、`git diff --check` PASS。
- 人工验证：未完成；尚未执行三 scope CORE、标准化结果比较或 Windows 实包人工验收。
- 解决日期：2026-12-07
- 后续进展：按 §15 第 7 步实现 target-only、mapped-context、rules-derived full-study 三种 scope 的 CORE runner、结果标准化和差异分类；继续保持 comparison set 不依赖 Excel evidence。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-009 — 三种 scope 尚无统一标准化比较结果

- 状态：§15 第 7 步已完成标准化比较基础实现；尚未接入新的三 scope CORE runner 或生成正式 regression comparison artifact。
- 问题与影响：历史 global summary 虽保存 target-only、mapped-context、full-study，但没有以 rules snapshot comparison set 为准的统一 canonical key、target issue identity 和差异状态，容易把缺少 context、native reason 差异和真正 mapped/full 差异混为一谈。
- 原因：此前只有 corpus-specific runner/coverage 汇总，没有独立的 snapshot-driven comparison adapter。
- 解决办法：新增 `scripts/compare_sdtm_cross_domain_scopes.py`，按 `rules_revision + SDTMIG version + target domain + CORE ID` 消费 comparison set 和 actual results；保留每个 scope 的 native status/reason、target issue identity 和证据。`mapped/full` identity 一致但 target-only 或 native status/reason 不同时分类 `EXPECTED_CONTEXT_DIFFERENCE`；identity 不一致分类 `DIFFERENCE`；缺 scope 分类 `UNCOVERED`；执行错误分类 `BLOCKED`。
- 新增测试及运行结果：新增 `tests/unit/test_scope_comparison.py`，覆盖预期 context 差异、真实 mapped/full 差异和缺少 scope 不得 PASS，2/2 PASS；与前六步 focused tests 合计 18/18 PASS；`ruff`、Python 3.13 `compileall`、`git diff --check` PASS。
- 人工验证：未完成；尚未运行真实三 scope CORE、生成 normalized SQLite/XLSX 或 Windows 实包人工验收。
- 解决日期：2026-12-07
- 后续进展：将现有 CORE runner 输出接入该 comparison adapter，并按 §15 第 8 步补齐 rules snapshot completeness gate；未完成前不把历史 global summary 宣称为新流程 regression result。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-010 — rules snapshot completeness gate 尚未独立执行

- 状态：§15 第 8 步基础 gate 已实现；尚未对真实全量 rules snapshot 执行，也未进入 promotion gate。
- 问题与影响：仅验证 snapshot/classification 自己生成成功，不能证明 comparison set 没有静默漏掉某个 eligible CORE ID；revision mismatch、ID 漏项或非法分类可能在后续比较中被隐藏。
- 原因：此前只有 snapshot helper 的内部 ID 校验，没有独立消费 snapshot、classification 和 comparison set 的发布前 gate。
- 解决办法：新增 `scripts/validate_rules_evidence_completeness.py`，校验三者 revision 一致、snapshot/classification ID 集合一致、分类属于允许集合，以及所有 eligible rule 的 canonical comparison key 均存在且无额外 key；失败时先写 gate 报告，再以非零错误退出。
- 新增测试及运行结果：新增 `tests/unit/test_rules_evidence_completeness.py`，覆盖完整集合通过和 comparison key 缺失失败，2/2 PASS；与前七步 focused tests 合计 20/20 PASS；`ruff`、Python 3.13 `compileall`、`git diff --check` PASS。
- 人工验证：未完成；尚未执行真实 rules update 回放、三 scope CORE 或 Windows 实包验收。
- 解决日期：2026-12-07
- 后续进展：将 gate 接入后续 staging 编排，确保 comparison、coverage、reopen 和 promotion 前都不能绕过该检查。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-011 — post-run core-index 与人工查看报告尚未接入新链

- 状态：§15 第 9 步基础实现完成；尚未接入真实 full-study run，也未更新 active/current pointer。
- 问题与影响：历史 `core-index.json` 由旧 global manifest 生成，不能证明它来自 rules-derived full-study manifest；同时缺少从标准化 comparison 生成、可 reopen 的人工查看 Excel，容易把展示文件误当事实来源。
- 原因：新双链的 full-study manifest、actual scope result 和 normalized comparison 尚未有独立 post-run 编排入口。
- 解决办法：新增 `scripts/build_rules_derived_core_index.py`，以 full-study manifest + actual results + normalized comparison 生成 `source_pipeline=rules-derived-full-study` 的 post-run CORE ID 索引并记录各源 SHA；新增 `scripts/write_sdtm_cross_domain_comparison_xlsx.py`，从 normalized comparison 生成 `Summary`/`Comparison` 工作表并重新打开校验。两者都拒绝写入 `resources/`。
- 新增测试及运行结果：新增 `tests/unit/test_post_run_artifacts.py`，覆盖 post-run index、comparison status 回指和人工 Excel reopen，1/1 PASS；与前八步 focused tests 合计 21/21 PASS；`ruff`、Python 3.13 `compileall`、`git diff --check` PASS。
- 人工验证：未完成；尚未运行真实 CORE、生成标准化 SQLite 或 Windows 实包验收。
- 解决日期：2026-12-07
- 后续进展：将 post-run index/Excel 接入 staging 编排，再按 §15 第 10 步实现 promotion；active 资源继续保持不变。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-012 — promotion 需要代码化 atomic release contract

- 状态：§15 第 10 步基础 promotion executor 已实现；未对当前 active 资源执行 promotion。
- 问题与影响：若 workbook、dependency JSON、catalog、core-index 和 regression manifest 逐个复制，可能出现 mixed revision；若 pointer 切换后进程崩溃，恢复逻辑还可能错误地回滚已提交 revision。
- 原因：之前只有计划中的 manifest/journal/pointer 约束，没有可执行的 promotion executor 和 crash recovery 测试。
- 解决办法：新增 `scripts/promote_rules_evidence.py`。它校验 required source、revision、SHA 和 manifest 自哈希边界；按 revision-specific artifact → destination SHA → active compatibility temp/atomic replace → pointer final commit 顺序执行；写 `promotion-journal.json`，pointer 仍为 old 时允许 rollback，pointer 已为 new 时 `recover()` 只 roll forward/reconcile。
- 新增测试及运行结果：新增 `tests/unit/test_promotion.py`，覆盖成功 promotion、错误 SHA 保持旧 pointer、active replacement 中途失败恢复旧文件、pointer 已切换后的 roll-forward，4/4 PASS；`ruff`、Python 3.13 `compileall`、`git diff --check` PASS。
- 人工验证：未完成；本轮使用临时 root，不修改当前 `resources/`，未执行真实 rules promotion。
- 解决日期：2026-12-07
- 后续进展：将 promotion executor 接入 staging 全流程，补充 optional artifact、current pointer 完整引用、真实 revision gate 和 Windows/发布验收；在此之前 active resource 不变。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-013 — 当前 revision 回放缺少 metadata 漏项回归

- 状态：§15 第 11 步的最小 metadata replay 已完成；真实全量规则更新回放仍待环境和上游输入。
- 问题与影响：只验证正常 snapshot/classification 通过，不能证明新增/删除 rule、stale comparison set 或 Excel 漏项会被 gate 发现。
- 原因：此前没有把规则生命周期变化构造成独立测试 fixture。
- 解决办法：新增 `tests/unit/test_rules_evidence_revision_replay.py`，构造当前 revision、增加 eligible CORE、删除 classification entry 和不提供 Excel evidence 的场景；复用 snapshot → comparison-set → full-study metadata → completeness gate 链验证新增/删除漏项 fail closed，full-study builder 不依赖 Excel。
- 新增测试及运行结果：2/2 PASS；与第 1–10 步相关 focused tests 合计 27/27 PASS；`ruff`、Python 3.13 `compileall`、`git diff --check` PASS。
- 人工验证：未完成；尚未执行真实上游 rules update、真实 CORE 三 scope 或 Windows 实包验收。
- 解决日期：2026-12-07
- 后续进展：补齐 Python 3.12、CORE `dask` 运行环境后执行真实当前 revision replay，并将结果纳入 staging/promotion gate。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-014 — 真实 §15 全流程回放环境仍未满足

- 状态：代码和 metadata 测试链已完成基础施工；真实上游 rules update、CORE 三 scope、正式 promotion 和 Windows 人工验收仍 BLOCKED。
- 原因：当前主机使用 Python 3.13；项目声明的 Python 3.12 环境未配置，Verisian CORE SQL CLI 导入时缺少 `dask`，UI/IPC/app 测试导入时缺少 `PySide6`。因此不能运行真实 `list-rules`、全量 candidate workbook、真实 full-study 或 promotion。
- 证据：完整 unittest 收集 65 个用例，2 个条件性真实 CORE 用例 SKIPPED，5 个 UI/IPC/app 模块因 `ModuleNotFoundError: PySide6` 导入失败；新增规则更新 focused tests 27/27 PASS；`ruff`、Python 3.13 `compileall`、`git diff --check` PASS。
- 处理方式：不切换引擎、不修改 `vendor/core`、rules/cache、resolver 或 active resource；保留当前 staging-safe 代码和失败/阻塞状态，待 Python 3.12 + CORE `dask` + PySide6 环境具备后，从 rules snapshot 开始执行真实第 12 步，并逐项保留 SHA、native CORE 输出和 promotion evidence。
- 人工验证：未完成。

- 解决日期：
- 后续进展：环境补齐后继续真实 replay；在此之前不得宣称规则更新流程、full-study regression 或 promotion 已完成。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-015 — staging 各步骤尚无统一编排入口

- 状态：已实现 metadata staging 编排器；真实 CORE/promotion 仍未执行。
- 问题与影响：各个 builder 虽已支持显式 staging 输入/输出，但没有统一入口容易漏掉 catalog、completeness 或 provenance 步骤，无法稳定复现完整 rules update 流程。
- 原因：此前实现是逐个 CLI/函数，缺少一个按 §15 顺序串联的 orchestrator。
- 解决办法：新增 `scripts/run_rules_evidence_update.py`。它在指定的非 `resources/` staging root 下依次生成 snapshot/classification、catalog、candidate workbook、dependency JSON、rules-derived full-study manifest、comparison set 和 completeness gate；传入 actual CORE results 时再生成 normalized comparison、post-run core-index 和人工 Excel。默认 `promotion=NOT_STARTED`，不自动覆盖 active 资源。
- 新增测试及运行结果：新增 `tests/unit/test_rules_evidence_update_orchestrator.py`，用固定 JSON replay 运行完整 metadata staging，确认 gate PASS、无 actual results 时不 promotion、active resource 路径状态不变，1/1 PASS；`ruff`、Python 3.13 `compileall`、`git diff --check` PASS。
- 人工验证：未完成；该测试不是真实 CORE 或 Windows 验收。
- 解决日期：2026-12-07
- 后续进展：环境补齐后用真实 `list-rules`/CORE results 运行该入口，并将 promotion manifest/result 接入最终发布验证。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-007 — 缺少独立 rules-derived full-study builder

- 状态：§15 第 5 步基础实现完成；尚未生成真实 revision fixture、执行 CORE 或进入 comparison/promotion。
- 问题与影响：若 full-study universe 继续由 Excel 的“建议一并准备的候选文件”生成，Excel 漏掉 dependency 时 mapped-context 和 full-study 会同时漏项，比较结果可能循环自证，无法验证 rules update 是否完整。
- 原因：此前只有 workbook-derived global corpus 生成器，没有只读 rules snapshot/classification 和独立 fixture recipe 的 full-study universe/manifest builder。
- 解决办法：新增 `scripts/generate_rules_derived_full_study.py`。它只读取 pinned snapshot、classification 和 recipe，按 `rules_revision + SDTMIG version + target domain + CORE ID` 生成带 source SHA、rules cache SHA、规则 hash、规则相关域、recipe 候选域和状态的 `rules-derived-full-study-universe.json` 与 `full-study-manifest.json`；不读取 Excel chain、resolver audit 或 core-index。缺 recipe 为 `BLOCKED`，有 recipe 但尚无 fixture path 为 `UNEXECUTED`，不伪造 PASS。
- 新增测试及运行结果：新增 `tests/unit/test_rules_derived_full_study.py`，覆盖独立 rules/recipe 输入、保守候选域、无 recipe 的 `BLOCKED`、active 输出拒绝；2/2 PASS。CLI replay 生成 1 条 full-study entry，manifest 可 reopen 且 source universe SHA 一致；与前四步 focused tests 合计 14/14 PASS；`ruff`、Python 3.13 `compileall`、`git diff --check` PASS。
- 人工验证：未完成；尚未生成 XPT/SAS7BDAT fixture、执行真实 CORE 或在 Windows 实包中验证。
- 解决日期：2026-12-07
- 后续进展：按 §15 第 6 步实现由 rules snapshot 驱动的 comparison rule set；随后再接入三种 scope 的真实 CORE runner。当前 full-study builder 只提供 metadata/manifest 施工基础，不宣称 full-study 结果已验证。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-016 — 三 scope CORE runner 尚未连接两条独立输入链

- 状态：基础实现完成；代表性场景真实回放通过；全量 comparison 仍未完成。
- 问题与影响：只有 metadata builder 和 comparison adapter 时，无法证明 Excel-mapped-context 与 rules-derived full-study 实际使用了不同输入来源，也无法保留 target-only 的原生上下文不足结果。
- 原因：此前 `run_sdtm_cross_domain_global.py` 依赖旧的 active catalog/manifest，不能直接消费 staging dependency JSON、rules-derived full-study manifest 和 snapshot comparison set。
- 解决办法：新增 `scripts/run_rules_evidence_scopes.py`。它按 scenario 聚合 full-study manifest 的 CORE ID，mapped-context 只从 staging dependency JSON 选域，full-study 只从 fixture manifest 选全部文件，comparison expected key 只来自 rules snapshot comparison set；输出每个 scope 的输入文件、SHA、native status/reason、Issue identity 和 `BLOCKED`/`UNCOVERED` 结果。
- 新增测试及运行结果：新增 `tests/unit/test_rules_evidence_scopes.py`，覆盖 scenario 聚合和 dependency JSON 选域，2/2 PASS；固定 v1.0.0 的 `G-3.2-AE` 真实 CORE 三 scope 回放在外部批准环境完成，三 scope 均 `COMPLETED`，mapped/full 目标行为为 `PASS_WITH_NATIVE_REASON_DIFFERENCE`，target-only 的缺上下文状态被保留；当前 comparison set 268 个 key，仅跑 1 个 scenario，故仍有 263 个 `UNCOVERED`。
- 人工验证：未完成；尚未执行全量三 scope、覆盖报告最终 gate 或正式 promotion。
- 解决日期：2026-12-07
- 后续进展：先补齐所有 revision fixture recipe/read-back 状态并按 stop condition 处理 BLOCKED/UNCOVERED，再逐步扩大 runner 范围；不把单个代表性场景结果宣称为全局 regression 完成。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-017 — 真实 CORE 回放需要外部进程权限

- 状态：已查明并绕过当前 sandbox 限制；不属于业务代码失败。
- 问题与影响：sandbox 内运行 Verisian SQL CORE 时，`pgserver` 的锁目录和 macOS `psutil` 系统进程枚举分别触发权限错误，导致三 scope 均 `ENGINE_ERROR`，不能据此判断 fixture 或 dependency mapping 失败。
- 原因：`pgserver` 使用 `platformdirs.user_runtime_path`，且初始化时调用 `psutil.process_iter()`；当前受限执行环境不允许访问默认用户 runtime/cache 和 `sysctl(KERN_PROC_ALL)`。
- 解决办法：真实回放使用隔离 `/tmp` 的 Python 3.12 conda 环境、`XDG_RUNTIME_DIR=/tmp/cdisc-runtime` 和外部批准执行；项目文件、active resource、vendor/core、rules/cache 均未修改。
- 新增测试及运行结果：在临时环境安装 `vendor/core/requirements.txt` 后，真实 `list-rules` 成功返回 3.4 的 562 条规则；三版本 staging snapshot 共 1619 条，completeness gate PASS（268 comparison key）；代表性 `G-3.2-AE` 三 scope CORE 回放成功。
- 人工验证：未完成；Windows 实包和全量人工查看 Excel 仍待执行。
- 解决日期：2026-12-07
- 后续进展：继续在批准的隔离环境执行全量前置检查；若任一 fixture read-back、CORE scope 或 mapped/full comparison 触发 stop condition，立即记录并停止扩展。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-018 — 新增 runner/query 后回归状态需明确

- 状态：新增代码的 focused regression 通过；完整单元集合仍有环境性导入错误。
- 原因：新增三 scope runner、current pointer query 和对应测试后，需重新核对全量 unittest 数量，避免沿用旧记录造成误判。
- 解决办法：重新执行 `PYTHONPATH=src /tmp/cdisc-rules-312-conda/bin/python -m unittest discover -s tests/unit -p 'test_*.py'`，并分开执行 rules-evidence focused suite。
- 新增测试及运行结果：rules-evidence focused suite 30/30 PASS；完整 unittest 收集 69 个，64 个通过，5 个模块因当前临时环境未安装 `PySide6` 导入失败（`test_app_arguments`、`test_domain_validation`、`test_ipc`、`test_result_explorer`、`test_ui_smoke`）。`ruff check scripts src tests/unit`、Python compileall、`git diff --check` PASS。
- 人工验证：未完成；该回归结果不代表全局 CORE coverage 或 Windows package acceptance 完成。
- 解决日期：2026-12-07
- 后续进展：保持 `PySide6` 环境问题与规则更新流程分开处理；先完成全量 recipe/read-back/CORE scope coverage，再进入 promotion gate。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-019 — target pattern 被误当作 concrete target

- 状态：已修正生成器并重新生成 staging metadata；未修改 active resource。
- 问题与影响：真实 v1.0.0 snapshot 中存在 `ALL`、`SUPP--`、`AP--` 等 target pattern。旧 comparison builder 将它们当作 READY 的 `target_domain`，会让 comparison 产生无法与实际 fixture 对齐的假门票。
- 原因：target pattern 与具体 SDTM domain 的语义未在 comparison/full-study builder 边界处区分；仅依赖字符串非空就生成 READY entry。
- 解决办法：`build_sdtm_cross_domain_comparison_set.py` 和 `generate_rules_derived_full_study.py` 现在只把 concrete domain 作为可执行 target；`ALL`/`SUPP--`/`AP--` 或其他 pattern 额外保留为 `<UNRESOLVED>`，明确标记为不可安全执行，而不是静默丢弃或伪造 PASS。comparison entry 同时保留 `target_domain_pattern` 追溯字段。
- 新增测试及运行结果：新增 target-pattern regression test；相关 focused tests 7/7 PASS，`ruff` 通过。真实 v1.0.0 staging 重建后仍保留全部 268 个 eligible comparison entries，其中 165 个 concrete READY、103 个 pattern UNRESOLVED；full-study builder 对应为 165 个 `PENDING_REOPEN`、103 个 `BLOCKED`，没有静默删除规则。
- 人工验证：未完成；`<UNRESOLVED>` 项需要后续通过 study domain inventory/fixture recipe 明确展开后才能进入真实 CORE。
- 解决日期：2026-12-07
- 后续进展：扩展 full-study recipe/domain inventory，使 pattern 能有独立、可追溯的 concrete domain 展开；在此之前不得把 unresolved pattern 计为 coverage PASS。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-020 — target-pattern 门禁后的 focused 回归计数更新

- 状态：已完成计数复核。
- 原因：ISSUE-019 新增一个 target-pattern regression 后，先前 ISSUE-018 的 focused suite 计数已过时。
- 解决办法：重新执行同一 rules-evidence focused suite，并单独记录新增 pattern 门禁测试。
- 新增测试及运行结果：当前 focused suite 31/31 PASS；`ruff check scripts src tests/unit`、compileall、`git diff --check` PASS。完整 unittest 仍为 69 个，5 个 UI/IPC/app 模块因缺少 `PySide6` 导入失败。
- 人工验证：未完成。
- 解决日期：2026-12-07

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-042 — promotion 后 active reopen/recovery 验收

- 状态：已完成自动验收。
- 验证内容：active workbook 重新打开并包含 `规则证据`、`单域建议`、`规则快照`、`自动异常`、`自动覆盖`、`校验汇总`；active dependency/catalog/pointer/core-index/normalized comparison 均可重新解析。
- recovery 验证：对已提交 current pointer 执行 `promote_rules_evidence.py --recover` 返回 `COMMITTED`，没有回滚或改写 active revision。
- 结果：`ACTIVE_REOPEN_PASS`、`POST_PROMOTION_INVARIANTS_PASS`；当前 pointer 仍为 `PROMOTED`，journal 仍为 `COMMITTED`。
- 人工验证：未完成；仍需 Windows/package 和用户界面人工验收。
- 解决日期：2026-12-07

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-043 — Windows package 门槛核对

- 状态：本机可执行的 package 预检完成；Windows 11 实机验收仍待外部环境。
- 自动结果：源码入口 `run_cdisc.py --smoke-test/--probe-json` 与现有 macOS PyInstaller 入口均正常返回；probe 明确报告 `engine_mode=fake`、`validation_available=false`，因此没有把本机结果误报为真实 Windows CORE 验收。
- 环境边界：当前开发机没有 PowerShell、Windows Python 3.12 x64 或 Windows runtime，无法执行 `scripts/build_windows.ps1` 和 Windows GUI/真实 CORE 流程。
- 后续：在 Windows 11 x64 上执行既有 build script/CI artifact，完成 XPT、SAS7BDAT、真实 CORE、取消、导出和 UI 人工验收，并把 ZIP SHA、OS/build、runtime 和结果写入 Windows P0 log。
- 人工验证：未完成。
- 解决日期：2026-12-07

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-041 — promotion active backup 顺序

- 状态：已修正并通过回归；当前已发布 revision 未发生中途崩溃，pointer/artifact 最终一致。
- 问题：审计发现旧 executor 在建立 active 备份前，第一轮会把 active compatibility destination 与 revision artifact 一起写入；因此当前这次成功 promotion 的 journal `old_sha` 不能作为真实旧文件备份证据。
- 原因：revision-specific 写入和 active replacement 没有在实现中严格分阶段，违反 `PREPARING_ACTIVE` 前不得触碰 active path 的契约。
- 解决办法：第一阶段只写 `resources/rule-evidence/<revision>/` 内的 revision-specific artifact；进入 `PREPARING_ACTIVE` 后才记录旧 SHA、创建备份并原子替换 active paths。新增测试锁定旧/新 SHA 必须不同。
- 测试及结果：promotion focused 10/10 PASS；完整 `tests/unit` 125/125 PASS；ruff、compileall、git diff check PASS。
- disposition：本次已发布 v1.0.0 没有失败或混合 revision；修正用于后续 promotion，未回写伪造历史 journal。
- 人工验证：未完成。
- 解决日期：2026-12-07
- 后续进展：以 31/31 作为当前 focused baseline；全量 CORE coverage、Windows package 和 promotion 仍未完成。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-021 — pattern 展开后历史 CORE evidence 仍不覆盖全部 snapshot key

- 状态：已查明，未把历史结果伪装成全量 PASS。
- 问题与影响：引入独立 full-study domain inventory 后，v1.0.0 的 268 个 eligible entry 扩展为 2189 个 concrete comparison key；其中 2171 个可由 recipe inventory 展开，18 个仍无可执行 inventory。用现有 global CORE summary 作为历史 replay evidence 时，normalized comparison 为 `MATCH=1193`、`EXPECTED_CONTEXT_DIFFERENCE=201`、`UNCOVERED=795`，`UNEXPLAINED=795`。
- 原因：旧 global CORE summary 只保留当时 Excel evidence/manifest 的 expected CORE ID 结果，不包含 rules snapshot 新发现的每个 target/domain 组合的完整 native outcome；因此不能用旧 summary 自证新 comparison set 的全覆盖。
- 解决办法：保留这些 entry 为 `UNCOVERED`，不删除 rule、不扩写 expected、不把旧 summary 当作新全量 run；要归零必须让三 scope runner 对 2189 个 rules-snapshot key 产生完整 native outcomes，并对 18 个无 inventory pattern 提供独立 recipe/domain inventory 或明确 BLOCKED disposition。
- 新增测试及运行结果：full-study builder 增加独立 recipe domain inventory，comparison builder 支持用该 inventory 展开 `ALL`/`SUPP--`/`AP--`；相关 focused suite 31/31 PASS，staging 产物和人工 Excel 均可 reopen。
- 人工验证：未完成；本 issue 是全局扩展的真实覆盖缺口，不是程序可静默忽略的差异。
- 解决日期：2026-12-07
- 后续进展：先完善 18 个 pattern 的可执行 inventory，再运行真实全量三 scope CORE；在 `UNEXPLAINED=0` 前禁止 promotion。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-022 — domain inventory 展开测试计数更新

- 状态：已完成计数复核。
- 原因：新增独立 inventory 展开测试后，focused suite 的旧计数已过时。
- 解决办法：重新执行完整 rules-evidence focused suite、ruff、compileall 和 diff 检查。
- 新增测试及运行结果：当前 focused suite 32/32 PASS；静态检查全部 PASS；完整 unittest 仍为 69 个，5 个 `PySide6` 导入错误。
- 人工验证：未完成。
- 解决日期：2026-12-07
- 后续进展：维持 32/32 为当前 focused baseline，继续处理 18 个 unresolved pattern 和 795 个历史 replay uncovered key。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-023 — inventory 展开后 completeness gate 算法需与 builder 解耦

- 状态：已完成修正并回放通过。
- 问题与影响：comparison set 使用独立 inventory 将一个规则扩展到多个 concrete target 后，旧 gate 按未展开的 target pattern 重算 expected key，会把合法的 expanded comparison 错判为 extra/missing。
- 原因：gate 同时承担了 rule-ID 完整性和 target pattern 展开，导致它与 builder 共享一套容易漂移的推导逻辑。
- 解决办法：gate 现在只校验 snapshot/classification 的 comparison-eligible `(version, CORE ID)` 都至少出现在 comparison set，并校验 key 的 revision、重复和结构；具体 target expansion 由 comparison set 及其 `domain_inventory` SHA 负责。
- 新增测试及运行结果：固定 JSON orchestrator replay 使用 `ALL` + 独立 inventory 展开 64 个 concrete key，completeness gate PASS；相关 focused suite 32/32 PASS。
- 人工验证：未完成。
- 解决日期：2026-12-07
- 后续进展：继续执行真实全量 CORE；inventory 只扩展 target，不改变 rules snapshot comparison set 的 CORE 来源。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-024 — RELREC dynamic context 未纳入 mapped runner

- 状态：已修正并重跑 3 个版本的 RELREC 场景；原 9 个 `DIFFERENCE` 已消失。
- 问题与影响：首次全量三 scope 运行中，3.2/3.3/3.4 的 `RELREC` target 对 CORE-000384、CORE-000502、CORE-000916 均出现 mapped-context 有 issue、full-study 无 issue 的 target identity difference。
- 原因：runner 初版只读取 Excel dependency JSON 的静态 `related` 域，没有执行 `RELREC.RDOMAIN` 动态发现；因此 mapped-context 漏掉 `AE`，而 full-study 包含 `AE`。
- 解决办法：`run_rules_evidence_scopes.py` 现在仍以 staging dependency JSON 为 mapped chain 的静态来源，但对 dynamic/RELREC 场景调用现有 `resolve_preview` + `relationship_reader` 扫描目标数据中的 RDOMAIN，再将动态域加入 mapped scope；full-study 仍只由独立 manifest 决定。
- 新增测试及运行结果：外部批准环境重跑 `F-3.2-RELREC`、`F-3.3-RELREC`、`F-3.4-RELREC`，mapped-context 均加入 `AE`，三组 CORE-000384/000502/000916 与 full-study 的 target identity 一致。重建 normalized comparison 后，`DIFFERENCE=0`、`MATCH=1811`、`EXPECTED_CONTEXT_DIFFERENCE=360`，剩余 `UNCOVERED=18` 全部来自无可执行 target/inventory 的 dynamic pattern。
- 人工验证：未完成；尚未 promotion。
- 解决日期：2026-12-07
- 后续进展：将 18 个 dynamic unresolved 规则逐项标为 BLOCKED/补充独立 recipe 或 domain inventory；在 `UNEXPLAINED=18` 降为 0 前不发布。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-025 — dynamic mapped-domain regression 计数更新

- 状态：已完成测试补充和计数复核。
- 原因：为防止 RELREC dynamic 修正回退，新增了 `resolve_preview` 调用边界的单元测试，旧 focused 计数已过时。
- 解决办法：测试 mapped runner 在提供 dynamic preview 时把 discovered domain 合并到 mapped scope，同时保留静态 dependency JSON 来源。
- 新增测试及运行结果：当前 rules-evidence focused suite 33/33 PASS；`ruff`、compileall、`git diff --check` PASS。
- 人工验证：未完成。
- 解决日期：2026-12-07
- 后续进展：继续处理剩余 18 个 dynamic unresolved；不得把测试计数或 RELREC 修正误报为 promotion 完成。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-026 — Python 3.12/CORE staging 环境阻塞状态更新

- 状态：CORE staging 环境已在隔离 `/tmp` conda 前缀具备并完成真实回放；UI/PySide6 环境和正式 promotion 仍未完成。
- 原因：前期记录的环境阻塞是默认 Python 3.13、缺少 `dask/openpyxl/pyreadstat` 及 sandbox 的 pgserver 权限；本轮没有改项目运行时，而是使用项目固定 requirements 创建临时 Python 3.12 环境并在批准的外部执行权限下运行。
- 解决办法：临时环境安装 `vendor/core/requirements.txt`，用 `XDG_RUNTIME_DIR=/tmp/cdisc-runtime` 运行 CORE；项目目录、active resource、vendor/core 和 rules/cache 均保持不变。
- 新增测试及运行结果：真实 `list-rules` 取得 509/548/562 条规则；全量三 scope CORE 运行完成，最终 normalized comparison 已生成。`PySide6` 未安装导致完整 unittest 仍有 5 个 UI/IPC/app 导入错误。
- 人工验证：未完成；Windows package、用户界面和正式 promotion 尚未验收。
- 解决日期：2026-12-07
- 后续进展：保留旧阻塞记录作为历史事实；当前阻塞集中到 18 个 dynamic unresolved、`UNEXPLAINED=18`、PySide6 和 promotion gate。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-027 — runner summary 将 native reason difference 误报为 failed

- 状态：已修正并通过单元回归；历史全量 artifact 的 normalized comparison 不受影响。
- 问题与影响：初版 `run_rules_evidence_scopes.py` 复用旧 helper，只要 mapped/full native status/reason 不同就标记 scenario failed，导致 runner summary 显示 `failed=83`，与 normalized comparison 中 target identity 全部可解释的结果不一致。
- 原因：runner 层把 CORE native status/reason 差异与 target Issue identity 差异混为同一失败；本项目验收边界要求先比较 target Issue identity，native reason 差异应为 `EXPECTED_CONTEXT_DIFFERENCE`。
- 解决办法：新增本 runner 的 semantic comparison：target issue identity 不同才是 `FAIL_MAPPED_FULL_TARGET_DIFFERENCE`；identity 相同而 status/reason 不同则是 `PASS_WITH_NATIVE_REASON_DIFFERENCE`。
- 新增测试及运行结果：新增 native status difference regression，当前 rules-evidence focused suite 34/34 PASS；`ruff`、compileall、`git diff --check` PASS。已生成的最终 normalized comparison 仍为 `DIFFERENCE=0`、`MATCH=1811`、`EXPECTED_CONTEXT_DIFFERENCE=360`、`UNCOVERED=18`。
- 人工验证：未完成。
- 解决日期：2026-12-07
- 后续进展：下次全量 runner 运行将直接输出与 normalized comparator 一致的 scenario summary；当前仍不得 promotion，因为 18 个 unresolved dynamic key 未解决。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-028 — dynamic/semantic tests 后完整 unittest 计数更新

- 状态：已完成计数复核。
- 原因：本轮新增 dynamic preview、native reason、inventory expansion 等测试后，完整测试集合不再是旧的 69 个。
- 解决办法：重新执行完整 `unittest discover` 和当前 focused suite。
- 新增测试及运行结果：完整 unittest 收集 73 个，68 个通过，5 个因临时环境缺少 `PySide6` 导入失败；rules-evidence focused suite 34/34 PASS；`ruff`、compileall、`git diff --check` PASS。
- 人工验证：未完成。
- 解决日期：2026-12-07
- 后续进展：以 73/68+5 作为当前完整回归基线；PySide6、18 个 unresolved dynamic key 和 promotion 仍未完成。
- [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-029：promotion crash recovery 的可执行边界已补齐。
  - 原因：原实现有 `recover()`，但下一次 promotion 未强制先处理 incomplete journal；pointer 已切换到新 revision 时也未在 reconcile 前校验 pointer 引用的整套 artifact SHA。
  - 解决办法：`promote()` 开始时先执行 recovery；`index.json` 已指向新 revision 时校验所有 promoted artifact、promotion manifest/result 及 SHA 后只 roll forward/reconcile journal；校验失败不回滚新 revision。pointer 仍为旧 revision 时才允许按备份恢复旧 active compatibility files。
  - 新增测试及运行结果：promotion focused tests 6/6 PASS；`ruff`、Python compileall、`git diff --check` PASS。
  - 人工验证：未完成；尚未对真实 active resource 执行 promotion，也未进行断电/强制 kill 的现场测试。
- [2026-12-07 gpt-6.2-sol undefined] 回归计数修正：promotion recovery 新增 2 个测试后，当前 `tests/unit` 共 75 个用例，70 个通过，5 个因临时环境缺少 `PySide6` 导入失败；rules-evidence focused 与 promotion focused 均已使用 Python 3.12 staging 环境通过。该计数替代此前 73 个用例的旧摘要，不改变任何历史记录。
- [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-030：补充动态规则的排除模式展开能力。
  - 原因：部分 rules snapshot 规则没有 Include target，而是 `domains.Exclude`（如 `SUPP--`、`RELREC`）；旧逻辑只能生成 `<UNRESOLVED>`，即使独立 full-study inventory 足够也无法进入比较。
  - 解决办法：snapshot/classification 现在保留 `domain_exclusions`；comparison set 与 rules-derived full-study builder 在存在独立 inventory 时按“inventory − excluded patterns”生成 concrete targets，`AP--` 等仍无可展开 inventory 的模式继续 BLOCKED/UNRESOLVED。
  - 新增测试及运行结果：comparison/full-study exclusion expansion tests 通过；相关 13/13 focused PASS，`ruff`、compileall、`git diff --check` PASS。
  - 当前验证：现有临时 recipes 只有 DS，不能据此扩展 15 条排除规则；当前全量 `UNEXPLAINED=18` 结论不改写，需补充独立全域 fixture recipe/inventory 后再重跑 CORE。另 3 条 AP-- 仍缺 AP fixture。
  - 人工验证：未完成。
- [2026-12-07 gpt-6.2-sol undefined] 回归计数再次修正：动态排除模式展开新增 2 个测试后，当前 Python 3.12 完整 unittest 为 77 个用例，72 个通过，5 个因缺少 `PySide6` 导入失败；此前 75 个记录保留为历史。
- [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-026 环境阻塞已部分解决：在隔离 `/tmp/cdisc-rules-312-conda` 安装 `PySide6-Essentials`，未修改项目依赖、代码或 active resource。`QT_QPA_PLATFORM=offscreen` 下完整 `tests/unit` 现为 106/106 PASS；`ruff`、compileall、`git diff --check` 通过。18 个 rules-derived comparison unresolved 仍未解决，因此 promotion 仍不启动。
- [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-031：全局 inventory 回放后发现 43 个 CORE-002061 差异仅为 full-study 行号偏移。
  - 原因：CORE-002061 在 mapped-context 与 full-study 中报告相同 CORE/dataset/USUBJID/variables/values，但 full-study 合并更多 domain 后目标记录的物理 row 发生变化；比较器把 row 直接纳入 identity，造成误报。
  - 解决办法：比较器和 runner 先比较稳定 issue 字段；仅 row offset 时归类 `EXPECTED_CONTEXT_DIFFERENCE`，仍保留两侧原始 row。稳定字段变化才保留 `DIFFERENCE`。
  - 新增测试及运行结果：row-offset focused test 通过；重新标准化全量实际结果：`MATCH=2342`、`EXPECTED_CONTEXT_DIFFERENCE=558`、`DIFFERENCE=0`、`UNCOVERED=6`、`UNEXPLAINED=6`；core-index 2,906 entries / 87 unique CORE IDs，人工 XLSX 已重新生成并 reopen。
  - 人工验证：未完成。
  - 剩余原因：6 个 unresolved 是 3 个 SDTMIG 版本的 `CORE-000235` `AP--` target pattern；当前独立 fixture inventory 没有 AP domain，未伪造 target 或 PASS。
- [2026-12-07 gpt-6.2-sol undefined] 最终回归计数：row-offset 比较测试新增后，隔离 Python 3.12 + PySide6-Essentials、`QT_QPA_PLATFORM=offscreen` 下完整 `tests/unit` 为 107/107 PASS；`ruff`、compileall、`git diff --check` PASS。该环境结果不改变 6 个 AP-- unresolved 的 BLOCKED 状态。
- [2026-12-07 gpt-6.2-sol undefined] 因 classification 新增 `domain_exclusions` 字段，`CLASSIFICATION_SCHEMA_VERSION` 已从 1 升为 2；完整 unittest 107/107 PASS，静态检查通过。旧 classification artifact 需在下一次 staging 中重新生成，不能与 schema 2 混用。
- [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-032：AP-- rule-specific fixture 已完成真实 CORE 验证。
  - 原因：原先 `CORE-000235` 的 AP-- evidence 没有可执行 target。旧状态只能是 UNRESOLVED，无法判断是缺 fixture 还是 dependency selection 漏域。
  - 解决办法：新增 [`scripts/generate_core_000235_fixture.py`](../scripts/generate_core_000235_fixture.py)，生成 3.2/3.3/3.4 的 APDM + DM + POOLDEF + LB 最小 XPT fixture；每个文件写入后立即 read-back，manifest 标记 `readback_status=PASS`。新增 [`validation-summary.json`](../tests/fixtures/sdtm_cross_domain/rules/CORE-000235/validation-summary.json) 保存 SHA、scope domain 和结果。
  - 实际结果：三个版本均为 target-only=`ISSUE REPORTED`、mapped-context（只含 APDM）=`ISSUE REPORTED`、full-study（APDM+DM+POOLDEF+LB）=`SUCCESS`。这证明 Excel dependency chain 没有把 DM/POOLDEF 选入 APDM 上下文；不是 CORE 内部语义失败。
  - 状态：`DIFFERENCE`，promotion 禁止。下一步应在 staging evidence/workbook 中补充 APDM → DM/POOLDEF 的可追溯映射，或由用户明确接受 AP-- 不支持；本轮不修改 active workbook、resolver 或 CORE。
  - 自动化验证：XPT read-back 0 failures；三版本真实 Verisian CORE scope 均 `COMPLETED`。
  - 人工验证：未完成。
- [2026-12-07 gpt-6.2-sol undefined] APDM fixture generator新增 unit test 后，完整 `tests/unit` 为 108/108 PASS；`ruff`、compileall、`git diff --check` 通过。rule-specific CORE-000235 evidence 仍为 3 个 `DIFFERENCE`，不进入 promotion。
- [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-032 后续：staging-only rule-specific evidence 已验证闭合。原因是原始 Excel dependency JSON 未为 APDM 选入 DM/POOLDEF；解决办法是用 `scripts/augment_rule_specific_workbook.py` 将 read-back 已通过的 CORE-000235 fixture manifest 追溯追加到 staging candidate workbook，并让 dependency builder 支持 `AP--` wildcard，同时修正编排器记录 augmented workbook 的实际 source SHA。三版本真实 Verisian CORE 的 target-only 均为 `ISSUE REPORTED`，mapped-context=`APDM+DM+POOLDEF`、full-study=`APDM+DM+POOLDEF+LB` 均为 `SUCCESS`，mapped/full 3/3 PASS、uncovered=0。`validation-summary.json` 已更新；active resources、vendor/core、rules/cache 均未修改，promotion 仍被全局 gates 阻止，人工验证未完成。
- [2026-12-07 gpt-6.2-sol undefined] provenance 回归补充：新增 orchestrator rule-specific augmentation test，确认 dependency JSON 的 `source_workbook_sha256` 等于 augmented workbook 实际 SHA，且 APDM 映射存在。隔离 Python 3.12 + PySide6-Essentials 完整 `tests/unit` 更新为 111/111 PASS；ruff、compileall、diff check 仍 PASS。
- [2026-12-07 gpt-6.2-sol undefined] §15 第 9 步 coverage 补齐：新增 `scripts/build_rules_derived_coverage.py`，从独立 `full-study-manifest.json` 与标准化 comparison 生成 staging coverage JSON，记录 version/target/CORE/scenario/fixture/related domains、comparison status/reason、输入 SHA 和汇总计数；`run_rules_evidence_update.py` 在有 actual results 时自动生成该 coverage。新增 coverage reopen 单元测试；active resource 未写入。
- [2026-12-07 gpt-6.2-sol undefined] coverage 增量回归后完整 `tests/unit` 为 112/112 PASS；ruff、compileall、diff check PASS。coverage 仅在 staging actual-results 路径生成，未改变 active resources 或 promotion 状态。
- [2026-12-07 gpt-6.2-sol undefined] coverage 编排器集成回归补充：orchestrator synthetic actual-results test 已确认 `60-comparison/coverage.json` 在实际结果路径生成，并保留缺失 scope 的 UNCOVERED 诊断；完整 `tests/unit` 仍为 112/112 PASS。
- [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-032 最终 staging 回放：rule-specific manifest 已接入 rules-snapshot comparison 与独立 full-study manifest，仅对 `3.2/3.3/3.4 + CORE-000235` 展开 APDM，不影响其他 unresolved pattern。完整真实三 scope CORE 完成 174 scenarios、2,991 comparison keys；normalized comparison 为 `MATCH=2388`、`EXPECTED_CONTEXT_DIFFERENCE=603`、`DIFFERENCE=0`、`UNCOVERED=0`、`BLOCKED=0`，`unexplained=0`。post-run core-index 为 87 unique CORE IDs / 2,991 entries，coverage 同步为 uncovered=0，人工 Excel 已 reopen。候选 workbook 仍有 79 条 Excel evidence `UNCOVERED`，因此 promotion gate 仍必须保持阻塞；active resources 未修改。
- [2026-12-07 gpt-6.2-sol undefined] promotion gate 增量：`run_rules_evidence_update.py` 现在显式输出 `promotion_gate`；即使 normalized comparison `unexplained=0`，candidate workbook 的 79 条 `UNCOVERED` eligible evidence 仍使 gate=`BLOCKED`。新增 orchestrator 断言；完整 `tests/unit` 更新为 114/114 PASS，ruff、compileall、diff check PASS。
- [2026-12-07 gpt-6.2-sol undefined] promotion contract 增量：新增 `scripts/build_promotion_manifest.py`，staging actual-results 路径自动生成完整 required artifact 清单、source/destination、revision、SHA 和 promotion gate；`promotion_allowed=false` 时 `promote_rules_evidence.py` fail closed。新增 manifest/blocked-gate tests；完整 `tests/unit` 为 116/116 PASS，静态检查通过。当前 79 条 Excel evidence UNCOVERED，故 manifest 明确 BLOCKED，未执行 promotion。
- [2026-12-07 gpt-6.2-sol undefined] 最终 staging 编排回放：同一份真实 global actual-results 重新生成 `90-promotion/promotion-manifest.json`，包含 14 个 required artifact roles、每项 source/destination/revision/SHA；manifest 不登记自身 hash，`promotion_allowed=false`，唯一 blocker 为 candidate workbook 的 79 条 UNCOVERED evidence。active resource/current pointer 未修改。
- [2026-12-07 gpt-6.2-sol undefined] 记录更正：candidate workbook 的 promotion blocker 为 `UNCOVERED=79`、`BLOCKED=30`、`UNRESOLVED=0`，共 109 条异常 evidence；此前只写 79 条 UNCOVERED 不完整。gate 已改为输出三类计数，完整 `tests/unit` 仍为 116/116 PASS。
- [2026-12-07 gpt-6.2-sol undefined] evidence gate 可追溯性补充：新增 `scripts/build_evidence_completeness_report.py`，从候选 workbook 的 `自动异常` sheet 逐条导出异常状态、version、CORE ID、target pattern、related domain、rule hash 和原因；报告随 staging 产物生成并纳入 15 项 promotion artifact 清单。新增测试后完整 `tests/unit` 为 117/117 PASS，promotion 仍因 79 UNCOVERED + 30 BLOCKED 阻止。
- [2026-12-07 gpt-6.2-sol undefined] 最终 staging 复核：`evidence-completeness.json` 逐条记录 109 个异常（BLOCKED=30、UNCOVERED=79），promotion manifest 已扩展为 15 个 artifact，report SHA 已纳入清单；gate 明确 `promotion_allowed=false`。
- [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-033 证据异常已完成分类调查：最新 staging 的 `evidence-completeness.json` 共 109 条异常，`UNCOVERED=79`、`BLOCKED=30`、`UNRESOLVED=0`。79 条 `UNCOVERED` 覆盖 27 个 CORE ID，按每个 SDTMIG 版本分别出现；主要为 `SUPP--`（23）、无具体 target pattern（15）、`ALL`（12）、`RELREC`（9），另含 `PC/PP`、`CO`、`MS`、`EX`、`DM` 等 pattern。30 条 `BLOCKED` 覆盖 10 个 CORE ID（`CORE-000139`、`000177`、`000249`、`000262`、`000269`、`000270`、`000552`、`000553`、`002088`、`002101`），三个版本各一条，原因均为 cross-domain rule 没有 target domain pattern。该结果不是三 scope CORE comparison 失败：独立 rules-derived 全量 comparison 仍为 `MATCH=2388`、`EXPECTED_CONTEXT_DIFFERENCE=603`、`DIFFERENCE=0`、`UNCOVERED=0`、`BLOCKED=0`、`unexplained=0`；阻塞点是候选 Excel evidence/dependency 发布完整性。
  - 解决办法：保留每条异常及其 version、CORE ID、target pattern、related domain、rule hash 和 reason 于 staging `10-workbook/evidence-completeness.json`，并将该报告纳入 15 项 promotion artifact；promotion gate 继续 fail closed，不把缺少 evidence 或缺少 target pattern 自动改成 PASS，也不修改 active workbook、dependency JSON、vendor/core 或 rules/cache。
  - 后续建议：对 79 条 `UNCOVERED` 先由规则/fixture 生成流程补足可追溯 evidence（动态 `SUPP--`/`RELREC`/`ALL` 需独立 inventory 或 rule-specific recipe；`EX` 等静态依赖需补 Excel evidence）；对 30 条 `BLOCKED` 保留 rules-snapshot classification，并为无 target pattern 的规则建立可执行 target/inventory 或明确 BLOCKED disposition。补齐后必须重新生成 candidate workbook、dependency JSON 和 evidence report，再运行三 scope/reopen/provenance gates；在 109 条异常得到明确处理前禁止 promotion。
  - 测试及结果：本次为只读分类与文档记录；沿用最新完整 `tests/unit` 117/117 PASS、`ruff`、compileall、`git diff --check` PASS。人工验证：未完成；未执行 active promotion。
- [2026-12-07 gpt-6.2-sol undefined] evidence report 可操作性补充：`build_evidence_completeness_report.py` 现在在保留逐条 `rows` 的同时输出稳定排序的 `summary.group_counts`（status/reason/target pattern）和 `summary.affected_core_ids`，便于后续按异常类型处理而不重新解析 Excel。对当前 staging 重开验证仍为 109 条异常（BLOCKED=30、UNCOVERED=79），聚合为 12 个 status/reason/pattern 组、BLOCKED 10 个 CORE ID、UNCOVERED 27 个 CORE ID；不改变 promotion gate 或异常状态。
  - 测试及结果：`test_evidence_completeness_report` 1/1 PASS；staging workbook 重新读取成功；active resources、current pointer、vendor/core、rules/cache 未修改。
- [2026-12-07 gpt-6.2-sol undefined] 聚合摘要改动回归完成：`QT_QPA_PLATFORM=offscreen PYTHONPATH=src /tmp/cdisc-rules-312-conda/bin/python -m unittest discover -s tests/unit -p 'test_*.py'` 为 117/117 PASS；`ruff check scripts src tests/unit`、Python `compileall`、`git diff --check` 均通过。该结果只验证当前 working tree 的代码回归，未执行 active promotion、Windows 人工验收或真实 pointer 切换。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-034 — excluded-domain 与 self-domain 分类导致 staging 覆盖错误

- 状态：已修正并完成最终 staging/真实回放。
- 原因：`domains.Exclude` 规则没有显式 Include target 时，旧分类把它们误判为 BLOCKED；同时只引用自身 target dataset 的规则被误判为 cross-domain，导致 comparison/full-study 集合多出错误条目。
- 解决办法：保留 `domain_exclusions`，在独立 inventory 可用时按 inventory 减去排除模式展开；精确 self-domain dataset reference 分类为 `NON_CROSS_DOMAIN`，不进入跨域 comparison。
- 新增测试及运行结果：相关 focused tests 通过；最终完整 `tests/unit` 为 122/122 PASS，`ruff`、compileall、`git diff --check` 通过。
- 人工验证：未完成；未修改 active resources、vendor/core、rules/cache 或 resolver 业务逻辑。
- 解决日期：2026-12-07

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-035 — 动态规则缺少显式 evidence 时的自动覆盖状态

- 状态：已完成自动化处理并纳入最终 staging。
- 原因：部分 `DYNAMIC` 规则没有 `规则证据` 行，但 `单域建议` 已提供目标域级覆盖；若直接记为 UNCOVERED 会把已有机器可用 guidance 误报为缺失，若直接补写 CORE evidence 又会制造事实。
- 解决办法：新增 `自动覆盖` sheet 和 `GUIDANCE_COVERED` 状态，仅当 `单域建议` 与 version/target pattern 匹配时记录；不生成伪造 evidence，真正无 evidence/guidance 的条目仍保持 UNCOVERED/BLOCKED。
- 新增测试及运行结果：候选 workbook 76 条 guidance-covered、192 条已有 evidence、0 条 UNCOVERED/BLOCKED/UNRESOLVED；evidence-completeness report `exception_rows=0`，相关 workbook/dependency JSON 均 reopen 通过。
- 人工验证：未完成；`GUIDANCE_COVERED` 是机器追溯状态，不等同于人工确认。
- 解决日期：2026-12-07

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-036 — 最终全量 rules-snapshot 三范围回放

- 状态：staging 验证完成，promotion manifest 已 READY；active promotion 尚未执行。
- 原因：前一次全量回放因 `/tmp` 磁盘空间耗尽而中断，不能把半成品当作验证结果。
- 解决办法：清理明确由本流程产生的临时 CORE 运行目录后，在固定 Python 3.12 + Verisian CORE SQL Engine 环境重新运行 target-only、Excel-mapped-context、rules-derived full-study；comparison rule set 仍完全来自 rules snapshot/classification，Excel 只负责映射和追溯。
- 新增测试及运行结果：全量 174 scenarios、4665 canonical comparison entries，CORE runner `blocked=0`、`failed=0`、`uncovered=0`；normalized comparison 为 `MATCH=3390`、`EXPECTED_CONTEXT_DIFFERENCE=1275`、`DIFFERENCE=0`、`UNEXPLAINED=0`。post-run core-index 为 96 个 unique CORE ID/4665 entries；coverage uncovered=0；人工查看 Excel 已写入并 reopen。完整单元回归为 122/122 PASS。
- 人工验证：未完成；Windows/package、用户界面和真实 active pointer 切换尚未验收。
- 解决日期：2026-12-07
- 当前 disposition：promotion gate=`READY`，但本次只完成 staging 和证据生成，未执行 active promotion。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-037 — current pointer 首次发布边界

- 状态：已核对，未执行修改。
- 事实：仓库当前不存在 `resources/rule-evidence/index.json`；本次 staging 不创建它，也不把 staging 目录或最后复制的文件视为 current。
- 处理：保留现有 active compatibility files 不变。首次正式 promotion 时，按 atomic promotion contract 将完整 revision artifact set 写入版本目录，验证全部 SHA 后再由 `index.json` 作为唯一 commit authority 创建并切换 current pointer。
- 验证：`promotion-manifest.json` 记录 15 项 required artifact，`promotion_allowed=true`；`git diff --check` 通过，`resources/`、`vendor/core`、rules/cache 无本次变更。
- 人工验证：未完成；等待明确的 active promotion 授权。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-038 — promotion manifest 外部 staging source 路径边界

- 状态：已修正并通过回归。
- 问题：真实 staging 位于 `/tmp` 时，manifest 使用绝对 source path；旧 executor 只接受仓库内相对路径，READY manifest 无法执行 promotion。
- 原因：source 与 destination 复用了同一个 root-confined resolver，未表达“staging 可在仓库外、发布 destination 必须在仓库内”的边界。
- 解决办法：新增 source resolver：绝对 source 必须位于 manifest 声明的 `source_staging_path` 下；destination 和 journal/active path 继续强制仓库根目录内。未声明或越界 source fail closed。
- 新增测试及运行结果：外部 staging source 成功发布、越界 source 拒绝测试加入；promotion focused 10/10 PASS，完整 `tests/unit` 124/124 PASS，ruff、compileall、git diff check PASS。
- 人工验证：未完成；未执行真实 active promotion。
- 解决日期：2026-12-07

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-039 — v1.0.0 artifact set 已完成 atomic promotion

- 状态：已完成并通过发布后核验。
- 解决办法：按 `promotion-manifest.json` 将 15 个 required artifact 写入 `resources/rule-evidence/<rules_revision>/`，以 temporary file → SHA 校验 → atomic replace 更新 active compatibility files，最后原子创建 `resources/rule-evidence/index.json`。
- 发布结果：`active_revision=v1.0.0-4a734105540a83f1df80d061df5049bd4b6bda4d`，`promotion_state=PROMOTED`，journal=`COMMITTED`，commit point=`362f65c8-400e-48a2-8a94-04634e348e95`；pointer、manifest、result 和 15 个 artifact 的 SHA 全部一致。
- 自动验证：post-promotion no-mixed-revision check PASS；默认 CORE ID query 已解析 current pointer。
- 人工验证：未完成；Windows/package 和用户界面仍需人工验收。
- 解决日期：2026-12-07

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-040 — post-run core-index 查询兼容性

- 状态：已修正并回归通过。
- 原因：post-run `core-index.json` 的 entry 以 validation/comparison 结果为主，不一定有历史 Excel schema 的 `evidence_source`，查询脚本直接索引该字段导致 `KeyError`。
- 解决办法：查询 formatter 兼容两种 schema；没有 Excel evidence 时明确显示 `post-run core-index (no Excel evidence reference)`，保留 fixture、related domain 和 comparison status。
- 测试及结果：query focused tests 4/4 PASS；默认查询 `CORE-000952` 成功读取 current pointer；完整 `tests/unit` 125/125 PASS，ruff、compileall、git diff check PASS。
- 人工验证：未完成。
- 解决日期：2026-12-07

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-041 — post-implementation validation/completeness hardening

- 状态：代码修正和 staging 复核已完成；当前 promoted revision 未重新发布。
- 根因 1（CORE execution error）：`compare_sdtm_cross_domain_scopes.py` 只把少数字符串视为不可用状态，真实 Verisian CORE 输出中的 `EXECUTION ERROR` 因 target issue identity 为空，被错误归类为 `EXPECTED_CONTEXT_DIFFERENCE`。现已统一规范化 status（大小写、空白、下划线/连字符），对空值、`ERROR`、`FAILED`、`EXECUTION ERROR` 及明确的 runtime/abort/timeout/unavailable 等失败状态 fail closed 为 `BLOCKED`；`SKIPPED`、`SUCCESS`、`ISSUE REPORTED` 保留既有语义。
- 根因 2（revision gate）：completeness 使用 chained `!=`，无法保证 snapshot、classification、comparison-set 三者全部相等。现已改为三个 revision 的显式 equality gate，任一不一致即失败。
- 根因 3（假的 expected key count）：completeness 报告的 expected/actual 曾同时复制 actual，不能证明 concrete target key 完整性。已删除伪造的 `comparison_expected_key_count`，报告改为明确的 eligible CORE ID coverage 范围，并单独记录 actual comparison key count、eligible/comparison rule ID count、duplicate/missing/extra key；具体 target 展开由独立 rules-derived inventory provenance 负责。
- 根因 4（inventory provenance）：full-study target expansion 旧实现可能从历史 fixture recipe 的可用域反推理论 universe，存在 fixture 缺失导致 comparison key 静默消失的风险。新增 `scripts/build_rules_derived_domain_inventory.py`，从 pinned CORE cache metadata 加上 classification 中的 concrete target 生成 `expected-domain-universe`；fixture recipe 只记录 `available-fixture-inventory`。comparison builder 现在显式分开 `--domain-inventory`（理论 universe）和 `--fixture-manifest`（可执行 fixture 声明）。expected target 存在而物理 fixture 缺失时，full-study manifest 和 comparison 均保留该 key 并标记 `BLOCKED`，不再静默省略。
- 生命周期修正：生成的 full-study manifest 使用 `fixture_declaration_status=DECLARED/BLOCKED`；`PENDING_REOPEN` 不再作为最终状态。coverage/core-index 另记录 `post_run_validation_state`，由实际 CORE/reopen evidence 决定，避免把声明阶段元数据误读为最终验证完成。
- 新增/更新测试：execution failure vocabulary（含 `EXECUTION ERROR` 双端失败与单端失败）、revision mismatch 两方向、expected/available inventory 分离、缺失 fixture 保留 BLOCKED、expected inventory cache/classification provenance、coverage/post-run 字段和 promotion manifest artifact 均有回归覆盖。focused hardening tests `41/41 PASS`；完整 `tests/unit` `133/133 PASS`；`ruff check scripts src tests/unit`、compileall、`git diff --check` 均通过。
- 当前 staging 证据：rules revision `v1.0.0-4a734105540a83f1df80d061df5049bd4b6bda4d` 的 expected inventory 为 3.2/3.3/3.4 分别 53/62/68 个域；comparison set 保留 4,976 个 canonical keys，其中 4,665 个有已声明 fixture、311 个因物理 fixture 缺失明确 BLOCKED。复用固定 raw CORE evidence 重新标准化后为 `MATCH=3,380`、`EXPECTED_CONTEXT_DIFFERENCE=606`、`BLOCKED=990`、`DIFFERENCE=0`；`unexplained=990`。其中既有 raw `EXECUTION ERROR` 被正确改判为 BLOCKED，新增 311 个 rules-derived expected target 也因缺 fixture 保持 BLOCKED。post-run core-index 为 96 个 unique CORE ID / 4,976 entries；promotion manifest 为 16 artifacts，promotion gate=`BLOCKED`。
- 真实 CORE 是否重跑：本次 comparator/status normalization、completeness/reporting 修正不改变 CORE 输入，故对已有且 scope 未变化的 raw actual evidence 只做带 SHA 的重标准化，没有无意义地重跑长时间 CORE。inventory review 新增的 311 个 canonical keys 没有可执行 fixture，不能伪造 actual；它们保持 BLOCKED，后续补齐 fixture 后必须对受影响 scope 重新执行真实 CORE。若后续 inventory 或 scope 输入改变，旧 raw evidence 不得继续覆盖新 key。
- 已发布证据处置：本次确认旧 promoted evidence 曾把部分 `EXECUTION ERROR` 错误归类为 `EXPECTED_CONTEXT_DIFFERENCE`，因此记录为 `previous promoted validation evidence was invalidated by comparator bug`。没有手工覆盖 `resources/`，没有修改 vendor/core、rules/cache 或生产 resolver，也没有重新 promotion；current pointer/active revision 保持原状，直到新的 completeness/comparison gates 解除 990 个 blocker。
- 人工验证：未完成；Windows/package、真实 Windows CORE、SAS7BDAT、取消、GUI 和 active re-promotion 仍需独立验收。
- 解决日期：2026-12-07

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-042 — DD 单域验证未自动载入 EX，CORE-000739 报告缺少 EX

- 状态：只读调查完成，未修改代码或 active resource。
- 现象：选择 DD 作为 target 时，当前单域映射自动选择 DM、SV、TA、TV；SDTMIG 3.4 另选择 RELREC，但没有自动选择 EX。若输入 scope 中没有 EX，CORE 会报告 `CORE-000739` 缺少 EX。
- 规则事实：该规则的完整 CORE ID 是 `CORE-000739`（用户所称 CORE-00739 为省略前导零的写法）。固定 rules snapshot 的 3.2/3.3/3.4 定义均为 `domains.Include=["ALL"]`，条件为 `get_dataset` 对 EX 执行 `not_exists`，描述为“Raise an error when EX dataset is not present”，并标记 `executability=partially executable - possible overreporting`。它不是 DD → EX 的记录级 cross-domain pair，而是面向整个 study 的 domain-presence check。
- 当前分类原因：`src/cdisc_rules_checker/rules_snapshot.py` 的分类器主要从 `datasets` 结构字段推导 related domain；CORE-000739 没有 `datasets`，EX 只出现在 condition 的 `get_dataset` 参数中，因此被分类为 `NON_CROSS_DOMAIN`、`comparison_eligible=false`。它没有进入 `规则证据`，也没有进入 DD 的 dependency JSON。
- 当前映射证据：active `resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx` 的 DD 行写明“缓存未列出显式跨域文件”，3.2/3.3 为 `DM, SV, TA, TV`，3.4 为 `DM, RELREC, SV, TA, TV`；active `resources/sdtm-domain-dependencies.json` 的 DD `related` 集合与此一致，均不含 EX。该 JSON 不是漏读 EX 文件，而是按当前 workbook 映射生成的结果。
- 运行时原因：`resolve_preview()` 只自动选择 dependency catalog 的 `related` 域；它不会从 CORE rule condition 反向解析 `get_dataset(EX)`。因此单域 CORE scope 中没有 EX 时，CORE 只能把“当前传入 scope 没有 EX”解释为缺失。即使完整 study 文件夹中存在 EX，只要没有传给这次单域运行，CORE-000739 仍可能出现。
- 处理建议：当前不要把 EX 直接伪装成 DD 的普通 cross-domain 依赖。正确的后续方案是把这类 `get_dataset`/study-inventory 规则单独建模为“全 study presence context”，在运行前提示或自动纳入适用 study-level domain，而不是只给 DD 增加 EX。短期用户可在单域页手动勾选 EX；若 EX 确实不适用于该 study，需按 CORE 原生提示由用户解释，不应把该结果误判为 DD 业务关系错误。
- 自动化验收建议：新增规则分类测试，确认含 `get_dataset` 的 domain-presence rule 不再静默落入 `NON_CROSS_DOMAIN`；新增 resolver 测试，区分“target-specific related domain”与“study-presence context”；用 DD + EX 的真实 CORE 对照验证有 EX 时不报告缺失、DD-only scope 保留明确的 context limitation。未获授权前不实施这些代码修改。
- 人工验证：本次未进行 GUI 或真实 study 人工复核；以上结论来自固定 rules snapshot、workbook、dependency JSON 和 resolver 源码的只读核对。
- 解决日期：2026-12-07

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-042 后续 — ALL 目标域规则的条件级 study context 未传播到单域依赖

- **状态**：代码已完成最小修正并在 staging 验证；active resources/current pointer 未重新 promotion。
- **原因**：`CORE-000739` 在 `domains.Include = ALL` 下通过 `conditions → get_dataset(target=EX)` 判断 EX 是否存在，而不是通过旧 `datasets` 字段声明静态依赖。原分类只读取 `datasets`，因此将该规则分类为 `NON_CROSS_DOMAIN`，candidate dependency JSON 没有把 EX 传给 DD 等目标域。
- **解决办法**：rules snapshot 分类新增 `global_context_domains`。仅对 `Include=ALL` 且规则描述明确把 `get_dataset` 目标称为“dataset”的条件引用提取 study context；当前 revision 识别出 DM、EX、TM、TS，不会把 `EPOCH`、`MIDS`、`DOMAIN`、`POOLID` 等变量误当作 domain。候选 workbook 的 `规则快照` 增加“全局上下文domain”列；dependency builder 将这些域以 `kind=study-presence` 合并到该 SDTMIG 版本每一个 `单域建议` 目标的 `related` 中。
- **可见结果**：在 staging 生成的 dependency JSON 中，3.2/3.3/3.4 的 DD 均包含 `EX: {kind: study-presence, core_ids: [CORE-000739]}`。因此选择 DD 且目录中存在 EX 时，resolver 会将 EX 作为 context 一起传入 CORE；若目录缺 EX，仍按 study presence 规则提示缺少 context，不会伪造通过。
- **新增测试**：rules snapshot 的 ALL/条件级 dataset 提取与变量排除；候选 workbook 列与 reopen；dependency builder 的全目标域 study-presence 合并；resolver 使用生成的 DD→EX catalog。focused tests `16/16 PASS`；`ruff`、compileall、`git diff --check` PASS。
- **验证范围**：使用固定 v1.0.0 snapshot 生成 staging candidate/dependency JSON；未重新执行完整 CORE，也未修改 vendor/core、rules/cache、active workbook 或 `resources/sdtm-domain-dependencies.json`。由于新增的 CORE-000739/DM/TM/TS 全目标域 comparison/evidence 影响 rules-derived universe，后续必须按 frozen staging gates 重新生成和验证受影响证据，完成后才可 promotion。
- **人工验证**：未完成；Windows/package、GUI 和 active re-promotion 仍需单独验收。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-043 — DD 单域验证未自动载入 TS，规则 ID 与当前 pinned revision 不一致

- **状态**：只读调查完成；未修改代码、active resource 或 current pointer。
- **现象**：当前 active `resources/sdtm-domain-dependencies.json` 的 DD 在 3.2/3.3/3.4 均没有 TS，因此 DD 单域运行不会自动将 TS 作为 context 传入 CORE。
- **当前 revision 事实**：项目固定 `v1.0.0-4a734105540a83f1df80d061df5049bd4b6bda4d`；其 3.2/3.3/3.4 rules snapshot 和固定 cache 的 `list-rules` 输出均包含 `CORE-002095`，该规则为 `domains.Include=["ALL"]`、`get_dataset(target=TS, operator=not_exists)` 的 TS study-presence 检查；当前 snapshot/cache/catalog 中没有 `CORE-002956`。
- **原因**：active dependency JSON 是在 ALL study-presence 修正前 promotion 的旧 artifact，DD 映射只来自 workbook 的 `DM, SV, TA, TV`（3.4 另含 `RELREC`），没有把 ALL 规则的 TS context 传播到每个 target。此前提交 `edebff0` 已修正生成链，但按 frozen promotion contract 未直接覆盖 active resource，因此当前已发布映射仍是旧版本。
- **版本差异风险**：如果 native CORE 报告确实是 `CORE-002956`，它不属于当前 pinned revision，不能直接用当前 snapshot 的 `CORE-002095` 解释；必须保留 native report、运行时 CORE version、rules/cache revision 和 rules list SHA，确认是否使用了另一版上游规则或是否为 ID 记法错误。不能把不同 revision 的结果混用。
- **短期处理**：在未完成新的 rules-evidence staging 和 promotion 前，DD 单域页手动勾选 TS；若 study 文件夹没有 TS，CORE 的 study-presence 结果仍应由用户根据研究设计判断，不能把缺失 context 静默当作验证通过。
- **后续建议**：用当前 pinned revision 重新生成 snapshot → candidate workbook → dependency JSON，确认 DD 的 `TS` 记录为 `kind=study-presence`（对应 `CORE-002095`），再按 comparison/completeness/reopen/atomic promotion gates 发布。若用户确认 `CORE-002956` 来自新 revision，则先完成 rules/cache 更新和版本记录，再重新生成整套 evidence；不得只手工把 TS 加入 active JSON。
- **自动化验证**：已核对 current cache `list-rules` 3.4 共 562 条、无 `CORE-002956`，并核对 active DD dependency；未执行真实 CORE 重跑或 active promotion。
- **人工验证**：未完成；需要用户提供 native CORE 报告中的 rules revision/version，或确认 `CORE-002956` 是否应为 `CORE-002095`。

### [2026-12-07 gpt-6.2-sol undefined] ISSUE-2026-12-07-044 — CORE-002056 是 ALL 规则的 Trial Design 集合检查

- **状态**：只读调查完成；未修改代码、active resource 或 current pointer。
- **规则事实**：当前 pinned v1.0.0 中，`CORE-002056` 在 3.2/3.3/3.4 均为 `domains.Include=["ALL"]`。它不是直接 `get_dataset(target=TS)`，而是先执行 `standard_domains(domain_class="TRIAL DESIGN")` 得到 `$trial_design_domains`，再与实际 `$dataset_names` 做差集 `$missing_trial_design_domains`；当差集非空时报告 “At least one Trial Design Dataset is missing.”
- **当前 Trial Design 范围**：根据当前 SDTMIG workbook 的 domain category，3.2 包含 TA、TD、TE、TI、TS、TV；3.3/3.4 还包含 TM。具体集合应以该 rules revision 的标准 metadata 为准，不应只硬编码 TS。
- **原因**：active DD dependency JSON 只包含 DM、SV、TA、TV（3.4 另含 RELREC），没有把 ALL 规则的 Trial Design domain class 作为全局 study context 传播。因此 TS、TD、TE、TI（以及适用版本的 TM）即使存在于 study 文件夹，也不会进入 DD 的 `-dp` scope；CORE-002056 看到的是当前传入 scope 的不完整 Trial Design 集合，因而报告缺失。
- **与 CORE-002095 的关系**：`CORE-002095` 是直接检查 TS 的单域 presence rule；`CORE-002056` 是检查整个 Trial Design domain 集合的 study-level rule。两者可以同时出现，且不代表同一条规则重复报错。只补 TS 只能处理 002095，不能保证 002056 不报告其他缺失的 Trial Design domain。
- **与上一次修正的关系**：上次 `edebff0` 已覆盖 `ALL + get_dataset(target=TS/EX/DM/TM)` 这类直接 domain reference，但尚未覆盖 `ALL + standard_domains(domain_class=TRIAL DESIGN) + missing inventory` 这类动态集合引用；这是新的遗漏类型。
- **短期处理**：DD 单域验证时手动勾选该 SDTMIG 版本适用的全部 Trial Design 文件，而不是只勾选 TS；若 study 本身确实没有某个适用 Trial Design dataset，应按 CORE 原生提示结合研究设计判断，不能将 scope 限制导致的结果当作验证通过。
- **后续建议**：在 staging classification 中增加 `global_context_domain_classes`，识别 ALL 规则的 `standard_domains` class；dependency builder 按 SDTMIG 版本的标准 metadata/`单域建议` category 将该 class 展开到每个目标域，并保留 CORE-002056 provenance。完成后重新生成 dependency JSON，跑 resolver/completeness/comparison/reopen gates，再按 atomic promotion contract 发布；不直接手工把 TS 或整套 Trial Design 域写入 active JSON。
- **自动化验证**：已核对固定 cache 的 3.2/3.3/3.4 rule definition、active DD mapping 和 workbook Trial Design domain rows；未执行真实 CORE 重跑或 active promotion。
- **人工验证**：未完成；需要用包含 DD、TS 及其他 Trial Design 文件的真实 study 在单域页确认最终选入 scope 和 002056 结果。

### [2026-12-08 gpt-6.2-sol undefined] ISSUE-2026-12-07-044 后续 — Trial Design class context 已接入 staging 依赖生成

- **状态**：代码修正完成并通过 staging 验证；active resources/current pointer 未重新 promotion。
- **解决办法**：rules snapshot 分类新增 `global_context_domain_classes`，识别 `domains.Include=ALL` 规则中被后续 operation/condition 使用的 `standard_domains(domain_class=...)`。候选 workbook 的 `规则快照` 新增“全局上下文类别”列；dependency builder 按 SDTMIG 版本从 `单域建议` 的 domain category 展开 `TRIAL DESIGN`，将具体域以 `kind=study-presence` 写入每个 target，并保存 `context_classes` 和 CORE ID provenance。
- **实际 staging 结果**：3.2 的 DD 增加 TA、TD、TE、TI、TS、TV；3.3/3.4 的 DD 增加 TA、TD、TE、TI、TM、TS、TV。`CORE-002056` 作为 Trial Design class context，`CORE-002095` 作为直接 TS context，均保留在相关 provenance 中。
- **新增测试**：standard domain class classification、workbook reopen、dependency builder 的版本化 Trial Design 展开；完整 `tests/unit` `137/137 PASS`；`ruff`、compileall、`git diff --check` PASS。另用 staging dependency JSON 和 DD/Trial Design 文件验证 resolver preview 的版本差异。
- **发布边界**：本次未重新执行完整 CORE，未修改 vendor/core、rules/cache、active workbook、active dependency JSON 或 current pointer。candidate workbook 仍需通过后续 evidence/comparison/completeness/reopen/atomic promotion gates 后才能进入 active。
- **人工验证**：未完成；需要在 Windows/package 的单域界面用真实 study 验证最终选入 scope，以及 CORE-002056/002095 的结果变化。

### [2026-12-08 gpt-6.2-sol undefined] ISSUE-2026-12-08-045 — Single Domain 灰色文件选择区域不可调节

- **状态**：代码修正完成，UI 回归通过；尚未进行 Windows/package 人工验收。
- **原因**：`SingleDomainSetup.files` 原来设置了 `setMaximumHeight(135)`，且设置区与结果区没有可拖拽的垂直分隔器，文件较多时灰色选择区域无法由用户扩大查看。
- **解决办法**：移除文件列表固定最大高度，设置可扩展的垂直 size policy；将包含 Single Domain 文件列表的验证设置区与结果区放入 `QSplitter(Qt.Vertical)`，用户可以拖动分隔线调整灰色列表区域高度。没有改变自动依赖选择、手动勾选、冲突检查、`selected_paths` 或 `ready` 逻辑。
- **测试及结果**：新增 UI 回归测试，验证 splitter 可调整、文件列表高度随分隔区变化、已选文件和 `ready` 状态保持不变；相关 UI 测试 `16/16 PASS`。完整 `tests/unit`、`ruff`、`compileall`、`git diff --check` 仍需在本次实现结束时汇总确认。
- **人工验证**：未完成；需在 Windows/package 中拖动设置区与结果区分隔线，确认灰色文件选择区域可按预期扩大/缩小且勾选状态不变。

### [2026-12-08 gpt-6.2-sol undefined] ISSUE-2026-12-08-045 后续 — 灰色文件选择区域可调节实现已完成

- **实现结果**：`SingleDomainSetup.files` 已移除固定最大高度并改为可扩展 size policy；验证设置区与结果区通过垂直 `QSplitter` 分隔，用户可拖动边界调整灰色文件列表区域大小。
- **回归结果**：新增 UI 测试确认 splitter 可调整、列表高度随之变化、已选文件和 `ready` 状态保持不变；完整 `tests/unit` `138/138 PASS`，`ruff`、`compileall`、`git diff --check` 均 PASS。
- **发布边界**：未修改验证业务逻辑、active resources 或 rules；本次仅为 UI 布局增量。
- **人工验证**：仍未完成；需在 Windows/package 中实际拖动分隔线确认视觉与交互效果。

### [2026-12-08 gpt-6.2-sol undefined] ISSUE-2026-12-08-046 — SDTMIG Content 的 SDTMIG 列为空

- **状态**：根因已查明，尚未修改代码或重新打包。
- **现象**：在选择 SDTMIG 3.4 后，`SDTMIG Content` 页中 CORE-000701 以及其他 CORE ID 的 `SDTMIG` 列为空。
- **规则事实**：当前 `resources/core-rule-catalog.json` 对 CORE-000701 明确有 3.2、3.3、3.4 三条记录；catalog 中所有 1835 条记录的 `standard_version` 均非空。因此不是 CORE-000701 没有 SDTMIG 版本。
- **根因**：catalog 条目记录的 `rules_sha256` 为 `8c5d78276f78b61d85c19be14d7472ef2e7b64880073eebb3757cce61ed0880c`，它来自 rules snapshot 的 `sha256_tree` 算法；发布/运行时 manifest 使用 `release_bundle.py` 的另一套 `digest_tree` 算法，当前 cache SHA 为 `15749ba1e4f0934ed0db752d69b66bca0e3917df14545a473730452169ea4145`。`RuleCatalog.lookup()` 要求 revision 和 SHA 同时精确匹配，因此运行时 lookup 返回 0 条，所有 CORE 的本地 SDTMIG metadata 都无法显示。
- **独立复核**：用当前 catalog 直接 lookup CORE-000701/3.4 时，使用 catalog SHA 返回 1 条；使用运行时 cache SHA 返回 0 条，证明问题在 provenance hash 不一致，而不在单条规则。
- **建议解决办法**：统一 catalog、rules snapshot、release manifest 和 CORE 运行时使用同一种 cache SHA 计算契约；重新生成 catalog/staging artifact，更新对应 manifest SHA，并通过 reopen、catalog lookup、release/promotion gates 后再打包。不得仅在 UI 中放宽 SHA 匹配或忽略 revision/hash。
- **当前发布边界**：本次只完成调查和记录，未修改 active resources、vendor/core、rules/cache 或代码；当前 Windows/package 需要在修复并重新打包后再验收。
- **人工验证**：未完成。

### [2026-12-08 gpt-6.2-sol undefined] ISSUE-2026-12-08-046 后续 — 统一 rules cache SHA，恢复 SDTMIG 显示

- **状态**：代码修正完成，回归通过；现有旧 Windows/package 仍需重新构建，未宣称用户端验收完成。
- **解决办法**：`scripts/release_bundle.py` 和 `src/cdisc_rules_checker/release_manifest.py` 改为复用 `src/cdisc_rules_checker/rules_snapshot.py::sha256_tree()`，与 rules snapshot/catalog 使用同一哈希契约；保留 revision/SHA 精确匹配，不在 UI 中放宽校验。
- **新增测试**：发布 manifest 与 catalog SHA 一致性 lookup 测试；`SDTMIG Content` 表格版本显示测试，确认 CORE-000701 在 3.4 下显示 `3.4`。
- **验证结果**：当前 cache runtime canonical SHA 与 catalog SHA 均为 `8c5d78276f78b61d85c19be14d7472ef2e7b64880073eebb3757cce61ed0880c`；CORE-000701/3.4 lookup 返回 1 条。focused tests `17/17 PASS`；完整 `tests/unit` `139/139 PASS`；ruff、compileall、git diff check 均 PASS。
- **发布边界**：未修改 vendor/core、rules/cache 或规则业务逻辑；未手工覆盖 active resource。旧已发布 ZIP 中的 manifest 仍可能携带旧 hash，必须重新执行 Windows/package 构建后再人工确认 SDTMIG Content 页面。
- **人工验证**：未完成。

### [2026-12-08] ISSUE-2026-12-08-047 — 独立 Checker 缺少正式 versioned Release 渠道

- 状态：处理中
- 问题与影响：独立 Checker 之前只能通过 GitHub Actions 临时 Artifact 获取 Windows ZIP，无法满足 SASDataViewer 移除 CDISC sidecar 所要求的稳定、可追溯下载渠道。
- 发现依据：独立仓库原 `windows-build.yml` 只上传 `CDISC-Rules-Checker-Windows-x64.zip` 和 `SHA256SUMS.txt` artifact；GitHub Releases 当前为空。
- 原因：没有将已完成的 Windows 构建产物绑定到版本 tag、源 commit 和正式 Release 创建步骤。
- 解决办法：新增 `.github/workflows/windows-release.yml`。workflow 只接受 `vMAJOR.MINOR.PATCH` tag，从 tag 对应 commit 执行既有 Windows 3.12 构建，核对 ZIP SHA-256，并创建包含版本、源 commit、资产文件名和 SHA-256 的 GitHub Release。README 同步写明 tag 发布方式和 Artifact/Release 的区别。
- 新增测试及运行结果：已完成 YAML、脚本路径和文档的静态检查；当前 macOS 没有 Windows PowerShell/Python 3.12，未执行 Windows workflow、未创建 Release，不能将正式发布标记为通过。
- 人工验证：未开始；仍需推送 workflow、在 Windows runner 完成构建，并用同一 Release ZIP 完成 Windows 11、真实 CORE、结果与导出验收。
- 解决日期：
- 后续进展：SASDataViewer 继续保留 CDISC sidecar，直到该 issue 和替代门槛全部通过。
