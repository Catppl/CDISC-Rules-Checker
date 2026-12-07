# CDISC-Rules-Checker

建立记录 `[2026-12-05 gpt-5.6-luna undefined]`

## 核心用途

这是一个独立的 Windows 桌面应用，用于读取 SDTM study 文件夹中的 XPT 或 SAS7BDAT 数据，使用固定版本的 CORE SQL Engine 执行 SDTMIG 3.2、3.3 或 3.4 规则检查。应用支持可选 Define-XML，展示规则结果和问题明细，并导出 CORE 原生 JSON/XLSX、增强 XLSX 及诊断归档。

## 引擎来源与版本

当前集成的 CORE SQL Engine 来源为 [`verisianHQ/cdisc-rules-engine`](https://github.com/verisianHQ/cdisc-rules-engine)。选用该来源的原因见 [docs/decision.md](docs/decision.md)；当前版本和 commit 记录见 [docs/reversion.md](docs/reversion.md)。`resources/core-rule-catalog.json` 提供 CORE ID 到 SDTMIG 内容的本地追溯信息。

## 开发与更新约束

[2026-12-05 gpt-6-luna undefined]

- 每次更新都必须保留来自 `verisianHQ/cdisc-rules-engine` 的核心代码，不得直接修改或本地补丁化 `vendor/core` 中的上游核心实现。
- 不得改变 CORE 规则执行、验证结果含义、规则状态或其他已确认的 CDISC 检查业务逻辑。
- 需要更新规则引擎时，只能基于已核对的 `verisianHQ/cdisc-rules-engine` 上游 commit/tag 同步版本，并记录上游 commit、CORE 版本、rules/cache revision 和本项目实际使用的 revision。官方 `cdisc-org/cdisc-rules-engine` 可用于对照，不作为本项目 SQL 引擎版本更新的上游基线。应用层的修改也必须保持上述业务行为。
- 只有更新 CORE Rules Engine 或 rules/cache 时，才在 [docs/reversion.md](docs/reversion.md) 追加记录，写明更新日期、上游版本号、完整 commit SHA 和项目集成 revision。仅应用层更新且 CORE 与 rules/cache 未变时，不更新 `docs/reversion.md`。追加历史，不覆盖既有记录。

## 决策记录约束

[2026-12-05 gpt-6-luna undefined]

- 每次发生与本项目相关的更新或形成新的技术决策时，都必须同步在 [docs/decision.md](docs/decision.md) 追加记录，说明更新或决策内容及原因。只允许追加，不得覆盖、删除或改写既有记录。

## Issue 更新记录约束

[2026-12-05 gpt-6-luna undefined]

- 每次发现需要更新的 issue，都必须立即在 [docs/update.md](docs/update.md) 新增记录，描述问题、影响、发现依据和当前状态。
- 解决 issue 时，在记录中补充原因、解决办法、新增的验证测试及运行结果，并注明人工验证是否完成、验证范围和结果。未新增测试或未完成人工验证时，明确注明，不得表述为已验证。
- 状态变化和后续进展按日期追加，保留发现及处理历史，不删除既有记录。

## 上游 CORE 能力边界

[2026-12-05 undefined model undefined]

- 本项目固定使用 `verisianHQ/cdisc-rules-engine` 的 SQL 引擎。该上游 README 的规则范围是完整支持 SDTMIG 3.2、3.3、3.4；ADaM 规则仍在开发，当前基线对 ADaMIG 没有可运行规则；Define-XML 规则校验也仍在开发。Define-XML 可作为部分规则的输入，不能据此宣称引擎能全面校验 Define-XML。
- 上游 SQL 引擎支持 XPT 和 SAS7BDAT 混合输入；Dataset-JSON 等其他格式不受 SQL 路径支持，会被跳过。上游保留的 `--cdisc` pandas 路径不由 Verisian fork 维护，也不属于本项目应用能力；不得把它的格式支持记成本应用支持。
- 本项目真实 CORE 验证时，XPT 与 SAS7BDAT 均由同一个 `verisian-core-sql`（Verisian CORE SQL Engine）处理，并通过 `-dp` 作为数据集路径传入；不得按文件扩展名将 XPT 描述为使用 pandas 引擎或独立引擎。源码开发运行若未配置发布 manifest/CORE runtime，可能启用 Fake Engine；这是运行配置差异，不是按文件格式分流，且 Fake Engine 不执行真实 CORE 规则。
- 引擎不附带 MedDRA、WHODrug、LOINC、Med-RT、UNII、SNOMED 字典；需要用户提供相应字典文件。缺少规则所需字典或 Define-XML 时，相关规则会跳过，不能报告为规则失败或完整通过。
- 当前固定 Verisian v1.0.0 SQL CORE 代码为上述六类外部字典实现了 reader。当前 SDTMIG 3.2、3.3、3.4 规则缓存每版均有同一组 26 条需字典的规则（MedDRA 12、WHODrug 3、LOINC 1、MED-RT 2、UNII 6、SNOMED 2）；缺少依赖时相关规则按 Not applicable/Skipped 处理。代码能力不等于本项目已完成人工真实数据验收；详情见 [docs/update.md](docs/update.md) 的 ISSUE-2026-12-05-001。
- 上游 README 给出的处理规模约为总提交 2.5 GB，较佳结果建议数据集不超过 1.5 GB；超过该范围或遇到性能问题时不承诺性能。数据集文件名须以 domain 名称开头；同一数据集重复放入不同格式文件会造成重复加载。应用说明和验收不得弱化这些限制。
- 上游引擎本身是命令行工具，本项目桌面界面和其他产品行为由本项目代码提供。新增应用能力应标明是应用层能力，并独立验证，不得归因给上游 CORE。

## 文档位置与读取顺序

[2026-12-06 gpt-5.6-luna undefined]

- 本文件 `AGENTS.md` 必须保留在项目根目录；Codex 开始处理本项目任务时，先读取根目录 `AGENTS.md`。
- CDISC Rules Checker 的设计、施工、验证和运行记录集中在 `docs/`；关联施工计划位于 `docs/plans/`，问题更新记录位于 `docs/update.md`，技术决策记录位于 `docs/decision.md`。
- `reversion.md` 位于 `docs/`，用于记录 CORE Rules Engine 和 rules/cache 版本变更；项目根目录仅保留本 `AGENTS.md` 作为 Codex 入口。

- [2026-12-06 gpt-6.2-sol undefined] 每次为项目更新编写的计划均以 Markdown 文件保存到 [docs/plans/](docs/plans/)，后续施工记录在对应计划中按日期追加。
- [2026-12-06 gpt-6.2-sol undefined] 新建计划时，文件名应清楚说明计划主题，并在 `.md` 前加上创建日期，格式为 `<计划主题>-YYYY-MM-DD.md`。后续追加施工记录时沿用原文件名和创建日期，便于追溯。
- [2026-12-06 gpt-6.2-sol undefined] 每次完成项目更新时，必须在 `docs/plans/` 下的对应计划 Markdown 中按实际日期追加完成记录。写明实际完成的内容、与原计划的差异及原因、已执行的测试和验收结果，以及尚未验证或待完成的事项。区分实施完成与验收通过，保留原计划及历次记录。

## 项目结构目录

[2026-12-06 gpt-5.6-luna undefined]

以下目录说明以当前仓库结构为准。新增文件或目录时，应放入对应职责区域，不要把业务代码、上游引擎代码和施工记录混在一起。

```text
CDISC-Rules-Checker/
├── AGENTS.md                  # Codex 必须首先读取的项目约束和工作规则
├── README.md                  # 项目用途、运行方式、构建说明和公开边界
├── pyproject.toml             # Python 包、依赖和命令入口配置
├── requirements-build.txt     # Windows 构建所需依赖
├── run_cdisc.py               # 源码运行入口
├── CdiscRulesChecker.spec     # PyInstaller 独立包规格
├── LICENSE                    # 项目主体许可证
├── assets/                    # 应用正式图标及随应用使用的图形资源
├── resources/                 # 规则目录、跨 domain 分析表和图标概念稿等应用资源
│   ├── SDTMIG_CrossDomain_Rule_Evidence.xlsx # active 规则证据工作簿兼容路径
│   ├── core-rule-catalog.json  # CORE ID 到规则来源内容的 active 追溯目录
│   ├── cdisc-icon-concept-*.png # 图标概念稿资源
│   ├── rule-evidence/          # 按 rules revision 保存 snapshot、comparison、core-index 和 promotion pointer
│   │   ├── README.md            # 双验证链、current pointer 和 atomic promotion 约定
│   │   ├── index.json           # 唯一 current revision commit authority
│   │   ├── promotion-journal.json # promotion crash recovery journal
│   │   └── <rules_revision>/    # revision-specific workbook、snapshot、comparison、catalog 和 manifest
│   └── sdtm-domain-dependencies.json # 从跨域工作簿导出的版本化候选域及规则依据
├── src/cdisc_rules_checker/   # 独立桌面应用源码
│   ├── app.py                 # CLI 参数、运行模式、Qt 应用和引擎装配
│   ├── engines/               # EngineAdapter、Verisian CORE SQL 和明确标识的 Fake Engine
│   ├── models/                # 验证请求、数据集和运行模型
│   ├── staging.py              # 输入文件、Define-XML 和字典的只读暂存与运行目录管理
│   ├── runtime.py              # managed-pip CORE runtime 的准备、复用和状态管理
│   ├── manifest.py             # 运行探针和应用能力清单
│   ├── release_manifest.py    # 独立包 manifest、资源边界和完整性校验
│   ├── domain_validation.py   # 单域文件选择、分片归类及动态 RDOMAIN 关系解析
│   ├── rule_catalog.py         # CORE ID 与规则来源内容的本地追溯目录
│   ├── rules_snapshot.py       # pinned rules snapshot、分类和完整性校验
│   ├── results/                # CORE JSON 解析、SQLite 结果存储和 Enhanced XLSX 导出
│   ├── integration/            # IPC 客户端和协议；独立 App 无 Viewer 时保持可选
│   └── ui/                     # 主窗口、后台验证 worker、结果浏览和 runtime 设置界面
│       └── validation_setup.py # 整套和单域两个表单及后台文件预览
├── vendor/                    # 固定上游 CORE 及版本追溯文件
│   ├── core/                   # verisianHQ/cdisc-rules-engine 的 vendored SQL CORE 核心代码
│   ├── README.md               # vendor 来源、许可证和集成说明
│   └── RULES_REVISION.txt      # 当前 rules/cache 集成 revision
├── scripts/                   # 规则目录生成、Windows 构建和发布包校验脚本
│   ├── build_core_rule_catalog.py # 从 rules snapshot 或规则缓存构建 CORE catalog
│   ├── build_windows.ps1       # Windows 发布包构建
│   ├── generate_sdtm_cross_domain_pilot.py # 生成固定数据、读回校验和独立 expected manifest
│   ├── run_sdtm_cross_domain_pilot.py # 用真实 CORE 比较 target-only、mapped-context 和 full-study
│   ├── generate_sdtm_cross_domain_global.py # 从跨域工作簿生成全量固定 XPT corpus 和独立 expected manifest
│   ├── audit_sdtm_cross_domain_global.py # 对全量 corpus 审计 resolver 实际选域及无关域排除
│   ├── run_sdtm_cross_domain_global.py # 对全量 corpus 执行三 scope 真实 CORE 对照
│   ├── build_sdtm_cross_domain_coverage.py # 从全量 manifest/CORE 汇总生成逐 evidence row 覆盖报告
│   ├── build_sdtm_cross_domain_core_index.py # 从 global manifest/validation metadata 生成 CORE ID 逻辑索引
│   ├── query_sdtm_cross_domain_core_index.py # 查询单个 CORE ID 的版本、目标、证据和 fixture 引用
│   ├── generate_rules_snapshot.py # 从 pinned list-rules 输出生成 rules snapshot/classification（staging）
│   ├── rules_evidence_workbook.py # 候选工作簿 evidence 解析、异常和汇总 sheet 生成
│   ├── generate_sdtm_cross_domain_evidence_workbook.py # 生成 rules evidence 候选工作簿（仅 staging）
│   ├── build_domain_dependencies.py # 从候选工作簿生成 staging dependency JSON（显式输入/输出）
│   ├── build_evidence_completeness_report.py # 将候选工作簿自动异常逐条导出为可追溯 JSON
│   ├── augment_rule_specific_workbook.py # 将 read-back 已验证的 rule-specific evidence 仅追加到 staging candidate workbook
│   ├── generate_core_000235_fixture.py # 生成 CORE-000235 APDM 规则专用 XPT fixture 并执行 read-back 校验
│   ├── generate_rules_derived_full_study.py # 从 rules snapshot/classification 和 fixture recipe 生成独立 full-study universe/manifest
│   ├── build_rules_derived_domain_inventory.py # 从 pinned CORE cache/classification 生成独立 expected domain universe
│   ├── build_sdtm_cross_domain_comparison_set.py # 从 rules snapshot/classification 生成 canonical comparison rule set
│   ├── compare_sdtm_cross_domain_scopes.py # 标准化 target-only/mapped-context/full-study 结果并分类差异
│   ├── validate_rules_evidence_completeness.py # 在 comparison 前校验 snapshot/classification/比较集合无静默漏项
│   ├── build_rules_derived_core_index.py # 从 full-study manifest 和实际结果生成 post-run CORE ID 索引
│   ├── build_rules_derived_coverage.py # 从 full-study manifest 与 normalized comparison 生成 staging coverage
│   ├── write_sdtm_cross_domain_comparison_xlsx.py # 将标准化比较结果导出为人工查看 Excel
│   ├── run_rules_evidence_scopes.py # 使用两条独立 metadata chain 执行三 scope CORE 对照
│   ├── promote_rules_evidence.py # 按 manifest/journal/pointer 契约执行 staging artifact atomic promotion
│   ├── build_promotion_manifest.py # 从 staging artifact 和 promotion_gate 生成权威 release contract
│   ├── run_rules_evidence_update.py # 编排 snapshot→workbook→双链→gate 的 staging 流程，不自动 promotion
│   └── release_bundle.py       # 发布包内容和完整性校验
├── tests/                     # 自动化测试
│   ├── unit/                   # 应用层、引擎适配、结果、manifest、runtime 和 UI 单元测试
│   │   ├── test_app_arguments.py # 应用命令行参数
│   │   ├── test_architecture.py # 应用层架构边界
│   │   ├── test_domain_validation.py # 单域选档、运行、Issue 范围及界面回归
│   │   ├── test_core_results.py # CORE 结果解析和存储
│   │   ├── test_core_sql_engine.py # SQL CORE 引擎适配
│   │   ├── test_fake_engine.py # Fake Engine 明确标识和开发期行为
│   │   ├── test_ipc.py          # IPC 客户端与协议
│   │   ├── test_manifest.py     # 运行能力 manifest
│   │   ├── test_release_bundle.py # 发布包内容校验
│   │   ├── test_release_manifest.py # 独立包 manifest 和资源边界
│   │   ├── test_result_explorer.py # 结果浏览 UI
│   │   ├── test_rule_catalog.py # CORE rule catalog
│   │   ├── test_runtime.py      # managed-pip CORE runtime
│   │   ├── test_staging.py      # 输入暂存和运行目录
│   │   ├── test_ui_smoke.py     # Qt UI smoke regression
│   │   ├── test_rules_snapshot.py # rules snapshot/classification 完整性与确定性
│   │   ├── test_rules_evidence_workbook.py # 候选工作簿 reopen、UNCOVERED 和 active 路径隔离
│   │   ├── test_domain_dependencies_builder.py # staging dependency JSON 的 revision/SHA/路径门禁
│   │   ├── test_rules_derived_full_study.py # 独立 rules-derived full-study universe/manifest 与 Excel 解耦
│   │   ├── test_rules_derived_domain_inventory.py # expected domain universe 的 cache/classification provenance
│   │   ├── test_comparison_rule_set.py # rules snapshot 驱动的比较集合与 Excel 解耦
│   │   ├── test_scope_comparison.py # 三种 scope 的 target issue identity 和状态差异分类
│   │   ├── test_rules_evidence_completeness.py # rules evidence snapshot/comparison completeness gate
│   │   ├── test_post_run_artifacts.py # post-run core-index 和人工查看 Excel reopen
│   │   ├── test_promotion.py # promotion SHA、pointer commit point、rollback 和 crash roll-forward
│   │   ├── test_promotion_manifest.py # promotion artifact 清单、SHA 和 gate 阻塞
│   │   ├── test_evidence_completeness_report.py # UNCOVERED/BLOCKED/UNRESOLVED 逐条报告
│   │   ├── test_rules_evidence_revision_replay.py # 当前 revision 回放、新删规则和 Excel 漏项 fail-closed
│   │   ├── test_core_index_query.py # current pointer 与历史 core-index 查询解析
│   │   ├── test_rules_evidence_scopes.py # 三 scope runner 的 scenario 聚合和 mapped domain 选择
│   │   ├── test_rule_specific_workbook.py # rule-specific staging workbook augmentation 与 provenance
│   │   ├── test_core_000235_fixture.py # CORE-000235 APDM fixture 写入/read-back 回归
│   │   ├── test_rules_derived_coverage.py # rules-derived coverage 状态与来源追溯
│   │   └── test_rules_evidence_update_orchestrator.py # staging 编排 replay 与 active resource 隔离
│   ├── integration/            # 真实 CORE SQL Engine 集成测试；需明确运行前置条件
│   │   └── test_single_domain_core.py # 用合成 study 对照单域和整套验证的真实 CORE 结果
│   └── fixtures/               # 合成报告、规则目录等测试固定输入
│       └── sdtm_cross_domain/   # 跨 domain dependency 选择验证 corpus
│           ├── pilot/           # 小范围 pilot corpus
│           └── global/           # 3.2/3.3/3.4 全量 XPT corpus、manifest、CORE index 和汇总证据
└── docs/                      # 设计、施工、验证、问题、决策和版本记录
    ├── plans/                  # 项目更新计划及归档的 CDISC 设计、施工和验收文档
    │   ├── cdisc-rules-checker-p0-validation-log.md # P0 验证日志
    │   ├── cdisc-rules-checker-phase-2-plan.md # 第二阶段实施计划
    │   ├── cdisc-rules-checker-sidecar-implementation-plan.md # sidecar 集成计划
    │   ├── cdisc-rules-checker-standalone-implementation-plan.md # 独立 App 实施计划
    │   ├── cdisc-rules-checker-windows11-p0-runbook.md # Windows 11 P0 验收运行手册
    │   ├── cdisc-sdtmig-content-tab-implementation-plan.md # SDTMIG 内容页实施计划
    │   ├── cdisc-rules-checker-single-domain-validation-plan-2026-12-06.md # 单域验证及关联文件载入计划
    │   ├── cdisc-rules-checker-cross-domain-fixture-validation-plan-2026-12-06.md # 跨域 fake data 双向覆盖与单引擎验收计划
    │   ├── cdisc-rules-checker-core-id-logical-index-plan-2026-12-06.md # CORE ID 逻辑索引生成与追溯计划
    │   └── cdisc-rules-checker-rules-evidence-workbook-regeneration-plan-2026-12-07.md # rules 更新后的证据工作簿生成与重新验证计划
    ├── update.md               # issue 发现、原因、解决办法、测试和人工验证记录
    ├── decision.md             # 技术决策及其追加历史
    └── reversion.md            # CORE Rules Engine、rules/cache 版本和 commit 记录
```

`build/`、`dist/`、`.venv/`、缓存目录和 Python 字节码是本地构建或运行产物，受 `.gitignore` 管理，不属于项目源代码或版本记录。

### 项目结构同步规则

[2026-12-06 gpt-5.6-luna undefined]

- 每次新增、删除、移动或重命名重要目录或文件时，必须同步检查并更新本节“项目结构目录”中的树形结构和功能说明。
- 重要文件包括应用入口、源码模块、上游引擎、规则缓存、资源、构建/发布脚本、测试、设计/施工记录、问题记录、决策记录和版本记录。
- 目录结构说明必须反映当前仓库实际状态；不得只更新代码路径而保留过期的 AGENTS 目录说明。

## Git 网络权限

[2026-12-06 gpt-6.2-sol undefined]

- 执行 `git push` 时需要访问远程 GitHub；如果用户已授予网络权限，直接以 `sandbox_permissions=require_escalated` 执行 push，不要先尝试一次没有网络权限的普通 push。
- 普通本地 Git 操作（status、diff、add、commit、log）继续使用默认权限；只有需要访问远程仓库的 fetch、pull、push 等操作才直接申请用户授予的网络权限。

