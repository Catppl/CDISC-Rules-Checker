# 技术决策

## CDISC 引擎来源选择

- 决策日期：2026-12-05
- 当前集成来源：[`verisianHQ/cdisc-rules-engine`](https://github.com/verisianHQ/cdisc-rules-engine)，`v1.0.0` tag，commit `4a734105540a83f1df80d061df5049bd4b6bda4d`。
- 选择原因：本项目需要检查 SAS7BDAT 和 XPT 数据；当前核对的官方 [`cdisc-org/cdisc-rules-engine`](https://github.com/cdisc-org/cdisc-rules-engine) pandas 引擎不支持 SAS7BDAT，因此当前集成采用 Verisian 仓库提供的 SQL 引擎。
- 后续维护：Verisian 仓库可能不会继续更新 pandas 引擎。若以后需要更新或替换 pandas 引擎，应以官方 `cdisc-org/cdisc-rules-engine` 为上游来源；SQL 引擎的版本核对仍以 `verisianHQ/cdisc-rules-engine` 为准。

## Issue 跟踪记录

[2026-12-05 gpt-6-luna undefined] 决定在根目录 `update.md` 追踪需要更新的 issue；发现时记录问题及状态，解决时补充原因、解决办法、新增测试及结果、人工验证状态。记录按日期追加，保留处理历史。

[2026-12-05 gpt-6-luna undefined] 已在 `update.md` 登记待解决 issue `ISSUE-2026-12-05-001`：移除未实现的 Define-XML 选择功能，并核验字典支持范围。实现、测试及人工验证均未开始。

[2026-12-05 gpt-6-luna undefined] 已在 `update.md` 登记待更新 issue `ISSUE-2026-12-05-002`：增加单个文件验证，并评估如何纳入 DM、EX 等基础 domain 以尽量保证验证结果完整。实现、测试及人工验证均未开始。

[2026-12-05 gpt-6-luna undefined] 已在 `update.md` 登记待更新 issue `ISSUE-2026-12-05-003`：完善 README，并评估未来分别维护中文和英文 README。

[2026-12-05 gpt-6-luna undefined] 已在 `update.md` 登记待评估 issue `ISSUE-2026-12-05-004`：评估将 SAS7BDAT 预转换为 XPT 或 CSV 后使用官方 pandas 引擎，以缓解报告阶段卡顿并判断能否移除 SQL 引擎依赖；当前引擎未变。

[2026-12-05 gpt-6-luna undefined] 已在 `update.md` 登记待处理 issue `ISSUE-2026-12-05-005`：独立 app 尚未完成人工验证，需尽快打包验证；GitHub Actions 为待评估的打包方式。

[2026-12-05 undefined model undefined] 已对 `update.md` 中 ISSUE-2026-12-05-001 至 ISSUE-2026-12-05-005 进行只读调查，并将各项代码/CI 依据与更新建议逐项追加到对应 issue。调查未修改代码、未新增或运行测试。第 5 项确认 Windows GitHub Actions 打包和上传已成功，仍待真实 Windows 环境的人工验收；详细证据与范围记录在 `update.md`。

[2026-12-05 undefined model undefined] 为单文件验证 issue 核对了当前缓存的 SDTMIG 3.2/3.3/3.4 跨 domain 规则。DM/EX 不是全部规则的固定上下文，多个规则还依赖 DS、TA、TV、SE、SUPP/RELREC 等域；部分依赖由 RDOMAIN 动态确定。建议单文件验证按目标域和规则版本列出上下文需求，避免硬编码 DM/EX 即宣称完整；明细及代表 CORE ID 追加在 `update.md` 的 ISSUE-2026-12-05-002。

[2026-12-05 undefined model undefined] 核对了上游 `verisianHQ/cdisc-rules-engine` v1.0.0 的 README 并将固定版本的能力边界追加至 `AGENTS.md`：SDTMIG 3.2/3.3/3.4 有完整规则；该版本 ADaMIG 无规则可运行，Define-XML 自身规则校验仍在开发；SQL 路径支持 XPT/SAS7BDAT，不支持 Dataset-JSON；外部字典由用户提供；README 对规模和数据集命名也有限制。锁定 tag 与当前 `main` 的 README blob 相同（`bf1f5afc2f4482fd48672a15a35ac92e79818161`）。来源：[v1.0.0 README](https://github.com/verisianHQ/cdisc-rules-engine/blob/v1.0.0/README.md)。

[2026-12-05 undefined model undefined] 已将当前固定规则缓存中的 SDTMIG 3.2、3.3、3.4 跨 domain 关联清单、版本差异和 CORE ID 级证据整理至 [resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx](resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx)，作为后续单域验证上下文推荐的版本化依据。此次只更新分析文档，未修改应用代码、CORE 或规则缓存，因此不更新 `reversion.md`。

[2026-12-05 undefined model undefined] ISSUE-2026-12-05-001 的字典核查已确认：固定 SQL 引擎实现六类外部字典 reader，当前 SDTMIG 3.2/3.3/3.4 缓存每版含相同的 26 条字典依赖规则；规则缺少所需字典时会跳过。Verisian v1.0.0 README 明确说明用户需提供字典，官方 README 仅指向 Verisian SQL fork，未明确说明字典支持。真实字典的端到端人工验收仍待完成；详情与建议见 `update.md`。

[2026-12-05 undefined model undefined] 已在 `AGENTS.md` 明确记录：真实 CORE 验证中，XPT 与 SAS7BDAT 共用 `verisian-core-sql`，均通过 `-dp` 传入；源码开发模式可能使用 Fake Engine 是发布配置差异，不是文件格式路由。此次只补充项目说明，未修改代码、CORE 或规则缓存。

[2026-12-06 gpt-5.6-luna undefined] 已将 CDISC Rules Checker 相关设计、施工和验证文档复制到本项目 `docs/plans/`，并将 issue 更新、技术决策和 CORE 版本记录移动到 `docs/update.md`、`docs/decision.md`、`docs/reversion.md`。根目录 `AGENTS.md` 保留为 Codex 的项目入口。

[2026-12-06 gpt-5.6-luna undefined] 已在根目录 `AGENTS.md` 补充当前项目结构目录和各区域职责，明确源码、vendor CORE、资源、测试、构建脚本及 `docs/` 记录的边界。该变更仅更新项目说明，不修改应用代码、CORE 或 rules/cache。

[2026-12-06 gpt-5.6-luna undefined] 已在根目录 `AGENTS.md` 增加项目结构同步规则：重要目录或文件发生新增、删除、移动或重命名时，必须同步更新 AGENTS 中的项目目录和功能说明。

[2026-12-06 gpt-6.2-sol undefined] 全局 fake-data 验收继续采用已确认的 dependency-resolver 边界：expected context 直接来自跨域工作簿，静态依赖只比较 target-only/mapped-context/full-study scope，动态依赖只验证 resolver 读取的 `RDOMAIN` 等选域字段；CORE 内部变量业务逻辑不作为本项目验收目标。全局 CORE 对照中保留 native status/reason，TV/CORE-000952 的 mapped/full 差异不通过修改引擎或 resolver 消除，待 rule-specific fixture 或适用性决策后复测。

[2026-12-06 gpt-6.2-sol undefined] 项目更新计划统一以 Markdown 文件保存在 `docs/plans/`，便于后续按计划查阅并追加施工记录。此约定已写入根目录 `AGENTS.md`。

[2026-12-06 gpt-6.2-sol undefined] 用户确认单域验证时，缺少关联文件需提示并允许继续，应用 Issue 只显示目标 domain。关联文件按 SDTMIG 版本和规则依据从同一 study 文件夹选入，详见 [单域验证与关联数据集载入计划](plans/cdisc-rules-checker-single-domain-validation-plan-2026-12-06.md)。

[2026-12-06 gpt-6.2-sol undefined] 新建计划采用清晰的主题作为文件名，并以创建日期 `YYYY-MM-DD` 结尾，方便查找和追溯。已将此规则写入 `AGENTS.md`，并给单域验证计划补上创建日期。

[2026-12-06 gpt-6.2-sol undefined] 单域验证计划采用两个可切换的验证设置 Tab，使目标域和关联文件控件集中在单域页。两页共用运行进度、结果、历史和诊断区域。界面行为和验收要求见计划第 6 节。

[2026-12-06 gpt-6.2-sol undefined] 单域验证按可自动验收、补齐资料或环境后可自动验收、需人工判断三类记录。计划第 7 节列出各类通过条件、当前缺项和取证方式，便于施工后逐项验收。

[2026-12-06 gpt-6.2-sol undefined] 单域验证计划第 8 节细化自动化验收，以独立核对的预期结果为基准，分别记录应用层测试、真实 CORE 对照、Windows 实包运行及性能数据。

[2026-12-06 gpt-6.2-sol undefined] 已在根目录 `AGENTS.md` 记录完工回写要求。完成项目更新时，在对应计划中按日期追加实际完成范围、偏差、测试与验收结果和待办事项，保留施工历史。

[2026-12-06 gpt-6.2-sol undefined] 单域验证已接入两个独立的设置 Tab，并随应用打包按 SDTMIG 和 CORE revision 生成的关联映射。Issue 在应用展示层按目标域收窄，原生导出采用实际运行范围，以保留 CORE 输出的可追溯性。真实 CORE 的代表性 DS 跨域对照结果见对应计划第 9 节。

[2026-12-06 gpt-6.2-sol undefined] 确认单域 fake-data 验收边界：本项目只验证 dependency resolver 的依赖发现、dataset selection、unrelated domain 排除以及 mapped-context 与 full-study 的 target-domain 结果一致性，不重新验证 CORE rule 内部的变量比较和 CDISC 业务逻辑。静态依赖使用同一固定 fixture 对照 target-only、mapped-context、full-study；动态依赖只对 resolver 实际读取的 `RDOMAIN` 等发现字段做 mutation。DSSTDTC/DTHDTC、EPOCH、IDVAR/IDVARVAL 等仅作稳定观察信号，除非它们直接参与 resolver 选择，否则不建立 CORE 语义 positive/negative。该边界用于收敛 pilot 和全量 corpus，避免将上游 CORE 的规则正确性误归入本项目验收责任。

[2026-12-06 gpt-6.2-sol undefined] 对全局 TV 场景的 CORE-000952 差异作出处理决策：mapped-context 为 `SKIPPED`、full-study 为 `SUCCESS`，但 resolver 已正确选择 DM/TA（3.4 另含 RELREC），且目标域 Issue identity 没有差异。该差异属于 CORE 按 study 中 domain/class 组成判断规则适用性的原生状态差异，不属于 dependency resolver 失败，也不修改代码、CORE 或 rules/cache。应用保留 CORE 原生状态和提示，由用户结合实际 study 判断；本项目验收不再将该情况作为 resolver 失败。

[2026-12-06 gpt-6.2-sol undefined] 新增 CORE ID logical index：索引由现有 global manifest、evidence refs、core-summary 和 coverage metadata 自动生成，按 CORE ID 保留全部 version/target/scenario/evidence entry；物理 fixture 继续按 SDTMIG version + target domain 组织并复用 generic fixture。索引只做事实追溯，不过滤已接受差异、不删除 historical evidence，schema 预留 rule-specific fixture 和 disposition 字段。施工计划与结果见 [CORE ID logical index plan](plans/cdisc-rules-checker-core-id-logical-index-plan-2026-12-06.md)。

[2026-12-06 gpt-6.2-sol undefined] 完整性复核补充：manifest 中 6 条没有现有 scenario 的 `unmapped_evidence_rows` 也必须进入 CORE ID 索引；本次将 `CORE-000235` 的 6 条 AP-- evidence 明确记录为 `BLOCKED_UNMAPPED_EVIDENCE`，不创建伪 fixture、不改写为 PASS。当前索引统计修正为 114 个 unique CORE ID、5,266 个 entry。

[2026-12-07 gpt-6.2-sol undefined] 规则证据工作簿采用“自动生成候选与 revision diff、人工审核后发布”的边界。CORE `list-rules`/cache 可以自动提供 CORE ID、规则结构、版本和 source hash，但不能单独决定跨 domain 语义及单域上下文；因此保留 `resources/SDTMIG_CrossDomain_Rule_Evidence.xlsx` 作为 active 兼容入口，并为每个 rules revision 保存版本化工作簿和 raw snapshot。未审核、无法分类或无安全 fixture 的条目不得自动进入 `sdtm-domain-dependencies.json`，必须标记为 `REVIEW_REQUIRED` 或 `BLOCKED`。详细实施契约见 [规则证据工作簿生成与重新验证计划](plans/cdisc-rules-checker-rules-evidence-workbook-regeneration-plan-2026-12-07.md)。

[2026-12-07 gpt-6.2-sol undefined] 用户修正规则证据更新边界：不以逐条人工审核作为正常发布门槛，改为自动生成工作簿、自动更新 `core-index.json`，并通过 `target-only`、Excel-mapped-context 与 `full-study` 的 CORE 对照验证规则/依赖完整性。主要等价断言是 Excel-mapped-context 与 core-index full-study 的目标域结果一致；严格 target-only 因缺少上下文产生的原生 `SKIPPED` 或适用性差异单独分类，不直接判定 resolver 失败。无法推断、未覆盖或无法解释的条目必须自动标记 `BLOCKED`、`UNCOVERED` 或 `DIFFERENCE`，不得静默通过。上述修正 supersede 本记录中“人工审核后发布”的正常流程表述，详见计划第 17 节。

[2026-12-07 gpt-6.2-sol undefined] 流程进一步明确为两套独立 JSON：`resources/sdtm-domain-dependencies.json` 由 Excel 通过 `build_domain_dependencies.py` 生成，专门供 Single Domain resolver 选择 mapped-context；`tests/fixtures/sdtm_cross_domain/global/core-index.json` 由 global manifest、CORE summary 和 coverage 生成，专门索引 full-study scenario/fixture。两者只在最终结果比较器按 revision、version、target、CORE ID 和 scenario/evidence 汇合，不能互相替代或使用同一份 domain mapping。详见规则证据计划第 18 节。

[2026-12-07 gpt-6.2-sol undefined] 规则更新验证除机器可读的标准化 comparison result 外，还应生成独立的人工查看 Excel。该 XLSX 只作为展示、筛选和追溯报告，不作为 rules evidence、expected result、dependency mapping 或 core-index 的事实来源；机器 JSON/SQLite 与原生 CORE 报告仍是权威证据。报告结构和未实现状态见规则证据计划第 20 节。

[2026-12-07 gpt-6.2-sol undefined] 规则更新验证采用独立的 rules-derived full-study 链：pinned rules/cache → 全量 CORE inventory/classification → full-study universe → full-study manifest/fixture → CORE run。现有 `generate_sdtm_cross_domain_global.py` 仍会从 Excel 的候选 context 生成固定 corpus，因此该实现不能作为独立 full-study 证据，计划已将其记录为待改造缺口。

[2026-12-07 gpt-6.2-sol undefined] `core-index.json` 的职责收窄为 CORE ID 到实际 full-study scenario、证据和运行结果的 post-run 逻辑索引，不负责定义 full-study domain 集合，也不替代 resolver 的 `sdtm-domain-dependencies.json`。规则更新必须增加 rules snapshot 的全量 CORE completeness gate，确保每个 CORE ID 都被分类为 cross-domain、non-cross-domain、dynamic、BLOCKED 或 UNRESOLVED，不能只用 manifest 与 core-index 相等证明完整。

[2026-12-07 gpt-6.2-sol undefined] 规则更新产物采用 staging → completeness/provenance/comparison/reopen checks → promotion 流程。验证完成前不得覆盖 active workbook、dependency JSON 或其他 active resource。本次只更新文档，未修改代码、CORE、rules/cache 或现有 corpus。

[2026-12-07 gpt-6.2-sol undefined] 已在规则证据工作簿计划第 21.11 节固定程序、数据、staging、CORE 结果、比较报告和 promotion 清单的目录架构。`20-excel-chain` 与 `30-full-study-chain` 分开保存；`60-comparison` 只消费两条链和 target-only 结果；人工查看 Excel 放在 `70-reports`，不作为事实来源；active 资源只有在门禁通过后才从 staging promotion。

[2026-12-07 gpt-6.2-sol undefined] 施工前补充并锁定五项边界：正式执行契约改为唯一的新双链流程；comparison rule set 由 rules snapshot/classification 决定，Excel evidence 只做 traceability；Excel chain 与 full-study chain 必须使用独立的 domain 推导逻辑，full-study 采用保守 superset；所有 builder 支持显式 staging CLI 输入/输出；promotion 后由 `resources/rule-evidence/index.json` 指向 current core-index、regression manifest 和 active revision，历史 global corpus 不静默覆盖。canonical join key 固定为 `rules_revision + SDTMIG version + target domain + CORE ID`，scenario/evidence 仅作辅助追溯。

[2026-12-07 gpt-6.2-sol undefined] promotion 采用原子发布契约：`promotion-manifest.json` 是一次 promotion 的权威 release contract，完整列出同一 rules revision 的 required/optional artifact、staging source、destination、expected SHA-256 和 role。所有 artifact 写入、destination SHA 校验、active compatibility path 的临时文件原子替换和整套一致性验证完成后，才允许原子切换 `resources/rule-evidence/index.json`；该 pointer switch 是最终 commit point。pointer 切换前任一步失败都保持旧 current revision 并恢复旧 active path，禁止形成混合 revision；成功后必须保留 promotion manifest/result 和 promoted SHA 证据。

[2026-12-07 gpt-6.2-sol undefined] 补充 promotion crash recovery：`promotion-journal.json` 必须记录 active path 旧/新 SHA、备份和替换状态；下一次 promotion 或应用读取 active compatibility files 前，发现 `PREPARING_ACTIVE`/`ACTIVE_REPLACEMENT` 等未完成状态且 pointer 仍为旧 revision 时，必须先幂等恢复旧文件、校验旧 SHA，再清理 incomplete marker。备份缺失或状态矛盾时进入 `RECOVERY_BLOCKED`，不得猜测修复。

[2026-12-07 gpt-6.2-sol undefined] 明确 promotion manifest 的哈希为单向链：manifest 不在自己的 artifact 清单中记录自身 SHA，也不把 result SHA 写回 manifest；由 `promotion-result.json` 记录外部计算的 `promotion_manifest_sha256`，最终 `index.json` 记录 manifest/result SHA 和 `promotion_state`。哈希关系为 `manifest → result → index`。

[2026-12-07 gpt-6.2-sol undefined] 进一步明确 `resources/rule-evidence/index.json` 是 promotion 的唯一 commit authority。若 pointer 仍指向 old revision，未完成的 active replacement 才允许 rollback；若 pointer 已切换到 new revision，则 promotion 已提交，即使 journal 尚未标记 `COMMITTED`，也必须 roll forward/reconcile journal，不得恢复旧 active compatibility files 或把 pointer 改回 old revision。pointer 缺失、损坏或无法匹配 old/new revision 时进入 `RECOVERY_BLOCKED`。

[2026-12-07 gpt-6.2-sol undefined] 规则更新施工第 1–2 步采用独立、确定性的 rules snapshot/classification 产物：snapshot 只记录 pinned `list-rules` 结构、每条 rule hash、rules revision 和 cache/source SHA；classification 逐个记录 `CROSS_DOMAIN_EVIDENCE`、`DYNAMIC`、`NON_CROSS_DOMAIN`、`BLOCKED` 或 `UNRESOLVED`，并以 snapshot ID 集合做完整性校验。catalog 可以读取 snapshot，不再要求 staging 阶段重新调用 CORE；这些维护工具不进入应用运行时，也不改变 CORE 规则业务逻辑。

[2026-12-07 gpt-6.2-sol undefined] 第 3 步候选工作簿采用“既有 evidence 基线 + 独立 rules snapshot/classification 追溯 sheet”的增量方式：不从规则结构臆造新的跨域语义，不覆盖旧 `规则证据`/`单域建议` 行；对 comparison-eligible 但没有现有 evidence 的 CORE ID 显式标记 `UNCOVERED`，对 `BLOCKED`/`UNRESOLVED` 保留异常。候选 XLSX 只能写入 staging，保存后必须 reopen 验证，不能更新 active `resources/`。
[2026-12-07 gpt-6.2-sol undefined] §15 第 4 步采用 staging-only 的 Excel dependency builder：`scripts/build_domain_dependencies.py` 不再硬编码 active workbook/JSON，而是强制接收候选工作簿、输出路径、rules revision 和源工作簿 SHA-256。它校验工作簿 revision、必需 sheet 和 SHA 后，输出带 `source_pipeline=excel-mapped-context`、源路径、源 SHA 和 revision 的候选 JSON；任何位于 `resources/` 的输出都会被拒绝。候选工作簿生成器同步把目标 revision 写入 `说明与来源!C8`，以便后续 builder 作为机器可读版本门禁。此决策保持 active resource 只由后续 promotion 更新。

[2026-12-07 gpt-6.2-sol undefined] §15 第 5 步采用独立的 rules-derived full-study builder：`scripts/generate_rules_derived_full_study.py` 只接受 rules snapshot、classification 和显式 fixture recipe，使用规则分类中的 target/related domain 与 recipe 声明的保守候选域集合生成 full-study universe/manifest。它不读取 Excel evidence、`sdtm-domain-dependencies.json`、resolver audit 或 `core-index.json`，也不把未生成或未读回的 fixture 标成 PASS；缺少 recipe 标为 `BLOCKED`，只有 recipe 但尚无 fixture 路径标为 `UNEXECUTED`。该边界用于防止 Excel chain 和 full-study chain 同算法漏项。

[2026-12-07 gpt-6.2-sol undefined] §15 第 6 步的比较集合由 rules snapshot/classification 单独生成：`scripts/build_sdtm_cross_domain_comparison_set.py` 只纳入 `CROSS_DOMAIN_EVIDENCE`/`DYNAMIC`，使用 `rules_revision + SDTMIG version + target domain + CORE ID` 作为 canonical key；Excel evidence 仅保留为空的可选 traceability 字段，不是 CORE ID 进入比较的门票。snapshot/classification revision 或 ID 集合不一致时 fail closed。

[2026-12-07 gpt-6.2-sol undefined] §15 第 7 步的标准化比较采用 target issue identity 优先：`scripts/compare_sdtm_cross_domain_scopes.py` 对 rules-snapshot comparison set 中的每个 CORE ID 读取 actual target-only、mapped-context、full-study 结果，比较目标域、subject、row 等 issue identity，并保留 native status/reason。mapped/full identity 一致但 target-only 或 native status/reason 不同，标记为 `EXPECTED_CONTEXT_DIFFERENCE`；mapped/full identity 不一致才标记 `DIFFERENCE`；缺少 scope 结果为 `UNCOVERED`，执行错误为 `BLOCKED`。不把 CORE ID 出现或 issue 数量单独当作通过。

[2026-12-07 gpt-6.2-sol undefined] §15 第 8 步采用独立 completeness gate：`scripts/validate_rules_evidence_completeness.py` 校验 snapshot/classification ID 集合、允许的分类值、comparison canonical key 集合和三者 rules revision 一致性。该 gate 不从 Excel evidence 生成或删减 comparison entry；缺失 key、额外 key 或非法分类直接失败并写出可追溯报告。

[2026-12-07 gpt-6.2-sol undefined] §15 第 9 步将 `core-index` 收窄为 post-run 事实索引：`scripts/build_rules_derived_core_index.py` 只消费 rules-derived full-study manifest、实际 CORE scope 结果和标准化 comparison，不决定 full-study domain universe。人工查看结果由 `scripts/write_sdtm_cross_domain_comparison_xlsx.py` 从 normalized comparison 生成并 reopen 校验；该 XLSX 不是 expected、dependency 或 core-index 输入。

[2026-12-07 gpt-6.2-sol undefined] §15 第 10 步实现 promotion 时，`resources/rule-evidence/index.json` 仍是唯一 commit authority。`scripts/promote_rules_evidence.py` 先校验 manifest required artifact、revision、source/destination SHA，再写 revision-specific artifact、备份并原子替换 active compatibility path，最后才切换 pointer；pointer 切换前失败按 journal/backup 回滚，pointer 已指向新 revision 时 recovery 只能 roll forward/reconcile，不得恢复旧 active 文件。manifest 不允许登记自身或 promotion-result 的 SHA。

[2026-12-07 gpt-6.2-sol undefined] §15 第 11 步的回放测试使用独立 metadata fixtures 验证新增/删除 eligible rule、stale comparison set 和 Excel 漏项不会静默通过；测试只验证 fail-closed 追溯链，不修改现有 global corpus、CORE 规则或 resolver 逻辑。

[2026-12-07 gpt-6.2-sol undefined] 为闭合 staging 流程，新增 `scripts/run_rules_evidence_update.py` 作为 metadata 编排器：它按 snapshot → catalog/workbook → Excel dependency JSON → rules-derived full-study → comparison set → completeness gate 顺序写入显式 staging root；可选接收 actual CORE results 生成 normalized comparison、post-run core-index 和人工 Excel，但默认不启动 promotion。这样“生成”和“发布”保持分离，active resource 只能由 promotion executor 更新。
[2026-12-07 gpt-6.2-sol undefined] §15 第 7 步新增 `scripts/run_rules_evidence_scopes.py`。三 scope 只在执行阶段汇合：target-only 仅诊断目标域，mapped-context 仅读取 Excel chain 的 staging dependency JSON，full-study 仅读取 rules-derived full-study manifest；不得用 core-index 或 resolver 输出反向决定 full-study 输入。runner 先按 version/target/scenario/fixture 聚合 manifest entries，保留全部 CORE ID，再按 rules-snapshot comparison set 计算未覆盖 key；CORE 的 native status/reason、Issue identity、输入文件和 SHA 进入结果。固定 v1.0.0 global fixture 的代表性真实回放证明 mapped-context 与 full-study 目标结果一致；native reason 差异单独记录，不改写为失败或 PASS。
[2026-12-07 gpt-6.2-sol undefined] current CORE index 查询的默认来源固定为 `resources/rule-evidence/index.json`。`scripts/query_sdtm_cross_domain_core_index.py` 不再默认读取历史 global index；只有 pointer 标记为 `PROMOTED` 且引用的 core-index 文件存在时才允许默认查询，历史 revision 必须通过 `--index` 显式指定。pointer 解析测试覆盖历史查询、PROMOTED 解析和未发布状态拒绝。
[2026-12-07 gpt-6.2-sol undefined] 规则中的 `ALL`、`SUPP--`、`AP--` 等值被定义为 target pattern，不是可直接运行 CORE 的 concrete domain。comparison/full-study builder 必须保留这些规则并生成 `<UNRESOLVED>`/`BLOCKED` 记录，直到独立 study domain inventory 或 fixture recipe 将 pattern 展开为具体 domain；不得将 pattern 当作 READY target，也不得因无法展开而删除 rule。
[2026-12-07 gpt-6.2-sol undefined] 允许使用独立 rules-derived full-study domain inventory 展开 target pattern，但 inventory 只定义可执行 domain universe，不决定 CORE rule 是否进入 comparison；进入 comparison 的唯一门票仍是 rules snapshot/classification。用历史 global CORE summary replay 时若某个 snapshot key 没有 native outcome，必须保留 `UNCOVERED`，不能因旧 corpus 有相同 target fixture 就推断该 key 已验证。
[2026-12-07 gpt-6.2-sol undefined] completeness gate 不再自行重算 target pattern 的 concrete 展开；它校验 rules snapshot/classification 中每个 comparison-eligible `(SDTMIG version, CORE ID)` 至少出现在 comparison set，且 comparison key revision 合法、无重复/非法 key。具体 target expansion 的 provenance 由 comparison set 的独立 `domain_inventory` SHA 记录，避免 gate 与 builder 共享第二套 pattern 算法而产生循环自证。
[2026-12-07 gpt-6.2-sol undefined] mapped-context 的 dynamic 处理边界固定为：静态域来自 staging Excel dependency JSON，`RELREC.RDOMAIN`/SUPP 等动态域可由目标 fixture 经现有 `resolve_preview`/`relationship_reader` 发现；full-study 仍不得读取 resolver 输出，只使用独立 rules-derived manifest。该动态发现是单域选择逻辑的一部分，必须进入三 scope evidence，但不改变 CORE rule semantics。
[2026-12-07 gpt-6.2-sol undefined] promotion executor 在开始下一次 promotion 前先处理未完成 journal；若 `index.json` 已指向新 revision，则先校验 pointer 引用的全部 artifact、manifest/result SHA，校验通过后只将 journal reconcile 为 `COMMITTED`，校验失败进入错误状态且不回滚新 revision。只有 pointer 仍为旧 revision 时才按备份恢复旧 active compatibility files。该实现不改变 `resources/rule-evidence/index.json` 的唯一 commit authority。

[2026-12-07 gpt-6.2-sol undefined] 对 `domains.Exclude` 且无 Include target 的动态规则，允许在 rules-derived 独立 domain inventory 已明确时按 inventory 减去排除模式展开 concrete target；该展开不读取 Excel、不改变 CORE semantics。若 inventory 不足，仍保留 `UNRESOLVED/BLOCKED`；不能用当前有限 recipes 推断全局覆盖。
[2026-12-07 gpt-6.2-sol undefined] 三 scope 比较对 mapped/full 的 target issue identity 采用两层规则：CORE ID、dataset、USUBJID、variables、values 一致但 scope union 导致物理 row 偏移时，记录为 `EXPECTED_CONTEXT_DIFFERENCE`；上述稳定字段任一不一致仍为 `DIFFERENCE`。这样不把 full-study 的行号重排误判为 dependency selection 失败，同时保留原始 row 供追溯。
[2026-12-07 gpt-6.2-sol undefined] classification 增加 `domain_exclusions` 后将 classification schema version 升为 2；旧 schema 1 artifact 不得与新 comparison/full-study builder 混用，必须在 staging 中重新生成并记录 SHA。
[2026-12-07 gpt-6.2-sol undefined] `CORE-000235/AP--` 不再仅保留为无 fixture 的 UNRESOLVED：新增 rule-specific APDM fixture 后，三个 SDTMIG 版本均复现 target-only/mapped-context 报 issue、full-study 不报 issue，确认当前 Excel dependency chain 未选择 DM/POOLDEF。该结果记录为真实 `DIFFERENCE`，不是 accepted difference；在补齐可追溯 APDM → DM/POOLDEF evidence 或明确不支持 AP-- 前，不得 promotion，也不修改生产 resolver/CORE。
[2026-12-07 gpt-6.2-sol undefined] AP--/CORE-000235 的处理决策：允许在 staging 使用明确的 rule-specific fixture manifest 补充候选 workbook 的 APDM → DM/POOLDEF 映射；该补充必须保留 fixture manifest SHA、工作簿 reopen 证据和实际 dependency JSON source SHA，不能直接写入 active resource。三版本真实 CORE 已证明补充后 mapped-context 与 full-study 目标结果一致，因此不再把该条目标为“不支持”或 accepted difference；是否进入 active promotion 仍由全局 rules snapshot comparison/completeness gates 决定。
[2026-12-07 gpt-6.2-sol undefined] CORE-000235/AP-- 的 rule-specific manifest 现在可以同时作为 comparison-set 与 full-study manifest 的 staging 输入，但只按明确的 `(SDTMIG version, CORE ID)` 展开对应 concrete target；不得把该 APDM fixture 当作 generic inventory，避免为其他规则虚构 APDM corpus。完整回放证明该限定展开后全局 mapped/full comparison `unexplained=0`；候选 workbook 的独立 Excel evidence `UNCOVERED` 仍是 promotion blocker，不因 CORE 结果为 MATCH 而静默忽略。
[2026-12-07 gpt-6.2-sol undefined] 当前 revision 的 promotion 决策：即使 rules-snapshot comparison 已达到 `unexplained=0`，candidate workbook 仍有 79 条 eligible CORE 没有 Excel evidence，因此只生成 `promotion-manifest.json` 并将 `promotion_allowed=false`；不得用 full-study comparison 结果替代 Excel-chain completeness，也不得执行 active promotion。
[2026-12-07 gpt-6.2-sol undefined] 记录更正：当前 candidate workbook 的发布阻塞不只包含 79 条 UNCOVERED，还包含 30 条 BLOCKED（UNRESOLVED=0）；三类异常共 109 条，必须逐项补齐或形成明确 disposition 后才可 promotion。
[2026-12-07 gpt-6.2-sol undefined] 证据完整性与 rules-derived comparison 分离：最新 staging 的 rules-snapshot comparison 已达到 `unexplained=0`，但这不等价于 Excel-mapped-context 发布证据完整。候选 workbook 的 109 条异常（`UNCOVERED=79`、`BLOCKED=30`、`UNRESOLVED=0`）必须继续作为 promotion blocker；动态 `SUPP--`/`RELREC`/`ALL`、静态 `EX` 等缺口和无 target pattern 的规则不得通过猜测 domain 或复用 full-study mapping 自动消除。`evidence-completeness.json` 作为 required artifact 保留逐条事实，直到补 evidence、提供独立 inventory/rule-specific recipe 或形成明确 disposition。
[2026-12-07 gpt-6.2-sol undefined] 证据异常报告允许在逐条事实之外提供机器聚合摘要，但聚合只用于分组和后续处理，不改变原始状态、不替代逐条 traceability，也不影响 promotion gate。当前报告新增 `group_counts` 与按状态列出的 `affected_core_ids`；任何处理仍须回指原始 version、CORE ID、rule hash 和原因。
[2026-12-07 gpt-6.2-sol undefined] 聚合摘要改动已通过完整 `tests/unit` 117/117、ruff、compileall 和 diff check；未执行 active promotion，故不改变当前 revision 或 pointer。

[2026-12-07 gpt-6.2-sol undefined] rules snapshot 中使用 `domains.Exclude` 的规则按“独立 study inventory 减去排除模式”处理；只引用自身 target dataset 的规则分类为 `NON_CROSS_DOMAIN`。这两项修正用于避免把排除型规则误报 BLOCKED、把 self-domain 规则误纳入跨域 comparison；不得修改 CORE 业务逻辑或生产 resolver。

[2026-12-07 gpt-6.2-sol undefined] 对没有显式 `规则证据` 行但被 `单域建议` 覆盖的动态规则，新增机器状态 `GUIDANCE_COVERED` 和 `自动覆盖` sheet。该状态只证明 guidance 能覆盖目标 pattern，不等同于人工审核或 CORE evidence；comparison 仍由 rules snapshot/classification 驱动，真正没有 evidence/guidance 的条目继续阻塞 promotion。

[2026-12-07 gpt-6.2-sol undefined] 最终 v1.0.0 staging 采用固定 Verisian CORE SQL Engine 完成 174 scenarios/4665 comparison entries 的三范围回放：`MATCH=3390`、`EXPECTED_CONTEXT_DIFFERENCE=1275`、`DIFFERENCE=0`、`UNEXPLAINED=0`。这证明当前 staged dependency selection 与 rules-derived full-study 的目标行为可解释；`promotion-manifest.json` 已 READY，但未在本次执行中切换 active pointer，保留用户确认边界。

[2026-12-07 gpt-6.2-sol undefined] 首次发布前，`resources/rule-evidence/index.json` 缺失属于当前仓库基线，而非本轮失败。它仍是唯一 current commit authority；在完整 artifact set 和 compatibility paths 验证完成前不创建。首次正式 promotion 才允许原子创建并切换 pointer，不能通过文件复制顺序推断 current。

[2026-12-07 gpt-6.2-sol undefined] promotion source/destination 路径采用不同安全边界：staging source 可以位于仓库外（如 `/tmp`），但必须落在 `promotion-manifest.json` 的 `source_staging_path` 内；所有 destination、active compatibility path、journal 和 current pointer 必须保持仓库根目录内。未声明或越界 source 必须 fail closed，不能为了执行 promotion 放宽 destination 路径限制。

[2026-12-07 gpt-6.2-sol undefined] v1.0.0 已完成首次 atomic promotion：`resources/rule-evidence/index.json` 现为唯一 current pointer，状态 `PROMOTED`，journal 状态 `COMMITTED`，15 项 artifact SHA 与 pointer 一致。post-run core-index 没有强制补写历史 Excel evidence；查询工具对缺失 evidence reference 显示明确的 post-run traceability 文本。

[2026-12-07 gpt-6.2-sol undefined] promotion 实现必须严格分两阶段：先写 revision-specific artifact，再在 journal=`PREPARING_ACTIVE` 后备份并替换 active compatibility files。审计发现并修正了旧实现提前写 active path 的顺序问题；当前 v1.0.0 成功发布未发生中途失败，未伪造修改历史 journal，后续 promotion 采用修正后的顺序。

[2026-12-07 gpt-6.2-sol undefined] 发布后的自动验收要求 active workbook/JSON 全部 reopen，且对已 `PROMOTED` pointer 执行 recovery 必须返回 `COMMITTED`、不得回滚。v1.0.0 已通过该验收；人工 Windows/UI 验收仍独立保留。

[2026-12-07 gpt-6.2-sol undefined] macOS 源码/现有 PyInstaller smoke 只能证明入口协议可启动；probe 明确为 fake engine、`validation_available=false`，不能替代 Windows 11 x64 的真实 CORE、SAS7BDAT、取消和 GUI 验收。

[2026-12-07 gpt-6.2-sol undefined] post-implementation hardening 确认：rules snapshot/classification 决定理论 comparison universe；expected domain inventory 必须从 pinned CORE cache metadata 与 classification 的 concrete targets 独立生成，历史 fixture recipe 只能回答当前有哪些物理 fixture 可执行。expected domain 没有对应 fixture 时必须保留 comparison key 并标记 BLOCKED/UNRESOLVED，不能因 fixture 缺失从 universe 中删除。completeness gate 当前明确证明的是 eligible CORE ID coverage，不伪造 concrete target expected count。

[2026-12-07 gpt-6.2-sol undefined] 真实 CORE 的 `EXECUTION ERROR` 属于 execution failure，不能因 target issue identity 为空而归类为 `EXPECTED_CONTEXT_DIFFERENCE`；比较器统一 fail closed 为 BLOCKED。该修正改变的是 evidence classification，不改变 CORE、rules/cache 或 resolver 业务逻辑。

[2026-12-07 gpt-6.2-sol undefined] 旧 promoted validation evidence 已因 comparator bug 失效；当前 staging 重新标准化得到 990 个 BLOCKED，promotion 保持阻塞，不手工覆盖 active resources，也不在 gates 未通过时重新 promotion。待缺失 fixture 和 execution blocker 有真实 evidence 后，才按 atomic promotion contract 发布新的整套 revision artifact。
[2026-12-08 luna5.6 high] 为满足独立 Checker 的稳定获取门槛，新增 `.github/workflows/windows-release.yml`。正式发布只接受 `vMAJOR.MINOR.PATCH` tag，从被标记的精确 commit 构建 Windows x64 ZIP，重新校验 `SHA256SUMS.txt`，并将源码 commit、版本号、ZIP 文件名和 SHA-256 写入 GitHub Release notes。普通 Windows build workflow 继续只提供临时 Artifact。这样可以避免把会过期的 Actions Artifact 误当作 Viewer CDISC sidecar 的正式替代下载渠道；该自动化本身不代表 Windows 11 或真实 CORE 验收已经完成。
[2026-12-07 gpt-6.2-sol undefined] 对 `domains.Include = ALL` 的规则，若条件中的 `get_dataset` 明确引用另一个 dataset，则该 domain 定义为所有目标域共享的 study-presence context，而不是某一个 target 的普通 pair dependency。`CORE-000739` 的 `get_dataset(EX)` 因此必须传播到 DD、AE 等每个具体目标域；生成链在 rules snapshot/classification 记录 `global_context_domains`，candidate workbook 追溯该列，dependency builder 以 `kind=study-presence` 写入每个目标域。只有规则描述明确称其为 dataset 的引用才进入该集合，变量检查不会被误当作 domain。该变化只更新应用层依赖选择 metadata，不修改 vendor/core、rules/cache 或 CORE 业务逻辑；必须重新 staging 验证并通过 promotion gates 后才可进入 active resources。
[2026-12-08 gpt-6.2-sol undefined] 对 `CORE-002056` 这类 `domains.Include=ALL` 且通过 `standard_domains(domain_class=TRIAL DESIGN)` 计算缺失集合的规则，Trial Design class 定义为所有 target 共享的 study-presence context。具体域必须按 SDTMIG 版本的标准 metadata/category 展开，不能只补 TS，也不能把某一版本的 TM 误加到 3.2。该 class context 与直接 `get_dataset(TS)` 的 `CORE-002095` 并列追溯；dependency JSON 保留 `context_classes` 与 CORE ID，不改变 CORE 规则语义。active resource 仍只能通过完整 staging gates 和 atomic promotion 更新。
