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
