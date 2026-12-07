# CDISC Rules Checker CORE ID Logical Index Plan — 2026-12-06

## 1. 目标

在现有 global cross-domain validation corpus 上增加一层 CORE ID 逻辑索引，使维护人员可以从一个 CORE ID 直接追溯到：

- SDTMIG version；
- target domain / target domain pattern；
- scenario；
- Excel evidence sheet/row；
- related domain 与 relationship type；
- 当前 generic fixture 路径；
- 当前 validation status，以及未来可扩展的 disposition。

索引只增加 metadata，不复制或重新生成 XPT，不改变现有 `SDTMIG version + target domain` 物理目录组织。

## 2. 范围与非范围

### 范围

- 从现有 `global/manifest.json` 的 `evidence_refs` 自动生成 `core-index.json`；
- 从现有 `core-summary.json` 和 `coverage-report.json` 补充 scope/status metadata；
- 保留同一 CORE ID 跨多个 version、target、scenario、related domain 和 evidence row 的全部 entry；
- 当前所有 fixture 标记为 `generic`，schema 预留 `rule-specific` fixture；
- 增加简单 CORE ID 查询脚本；
- 验证 manifest → index 完整性、entry traceability 和重复生成确定性。

### 非范围

- 不重命名或重排现有 global fixture 目录；
- 不按 CORE ID 复制 XPT；
- 不重写 CORE runner、resolver audit 或 coverage generator；
- 不修改生产 resolver、CORE、rules/cache；
- 不实现完整 rules revision diff；
- 不把 disposition 当作 PASS/FAIL 过滤器。

## 3. 现有架构与数据流

```text
global/manifest.json
    ├── evidence_refs: CORE ID、Excel row、target、related、scenario
    └── scenario: fixture scenario 与 expected context
          ↓
core-summary.json / coverage-report.json
    └── 当前 scope、comparison、coverage status
          ↓
build_sdtm_cross_domain_core_index.py
          ↓
global/core-index.json
          ↓
query_sdtm_cross_domain_core_index.py CORE-xxxxx
```

`manifest.json` 是 CORE ID/evidence 的事实来源；XPT 文件名不参与 CORE ID 推断。索引只引用 fixture 目录，并将详细文件哈希、完整输入清单和 Issue 明细留在既有 manifest/core-summary 证据中。

## 4. Schema 设计

索引顶层保存：

- `schema_version`、`index_type`；
- `rules_revision`、`rules_cache_sha256`；
- `source_manifest`/`source_manifest_sha256`；
- `source_core_summary`/SHA-256；
- `source_coverage_report`/SHA-256；
- `fixture_policy`：generic reuse、rule-specific root、disposition 支持；
- `validation`：manifest/index CORE ID 集合、missing/not-in-manifest、entry count、completeness；
- `core_ids`：按 CORE ID 分组的完整 entry 列表。

每个 entry 保存：

- `core_id`、`rules_revision`；
- `sdtmig_version`、`target_domain`、`target_domain_pattern`、`scenario_id`；
- `related_domain`、`relationship_type`；
- `evidence_source.sheet`、`row`、target scope、source reference；
- `fixture_type=generic`、`fixture_requirement=generic`、`fixture_scenario`、repo-relative `fixture_path`；
- `rule_specific_fixture`（当前为 `null`）；
- `validation.selection_status`、`comparison_status`、scope status、coverage status；
- `validation.disposition` 与 `disposition_source`（当前为 `null`，不影响索引存在性）。

## 5. 实现文件

- `scripts/build_sdtm_cross_domain_core_index.py`：从现有 validation metadata 构建索引，支持 `--check` 完整性检查。
- `scripts/query_sdtm_cross_domain_core_index.py`：无额外 CLI 框架，按 CORE ID输出版本、目标、scenario、evidence、fixture 和 status。
- `tests/fixtures/sdtm_cross_domain/global/core-index.json`：生成的当前 revision 逻辑索引。
- `AGENTS.md`：同步项目结构说明及索引脚本职责。

## 6. 测试与验收设计

### 自动检查

1. 运行索引生成器并检查 `completeness=true`；
2. 比较 manifest CORE ID 集合与 index CORE ID 集合，要求 missing/not-in-manifest 均为空；
3. 检查每个 entry 均有 scenario、version、target、Excel sheet/row、fixture path；
4. 用同一输入连续生成两份 JSON，要求字节完全一致；
5. 查询 `CORE-000952`，确认可看到 3 个 SDTMIG version、多个 target/scenario/evidence；
6. 运行现有 focused/full regression，不改变生产验证行为。

### 未来 revision 使用方式

新的 rules/cache revision 重新生成 manifest/validation metadata 后，再运行本索引生成器；历史 index 文件可按 revision 另存，供后续 ADDED/REMOVED/CHANGED/UNCHANGED 对照。当前不实现 diff framework。

## 7. 风险与处理

- evidence row 重复：按 evidence row 保留 entry，不因 CORE ID 相同折叠；
- generic fixture 复用：通过 `fixture_scenario` 和 repo-relative `fixture_path` 追溯，不创建副本；
- 已接受的 native difference：保留 raw validation status，disposition 字段独立预留，不删除 CORE ID；
- source path 稳定性：索引使用 repo-relative path，并保存源文件 SHA-256；
- 外部运行结果缺失：仍生成索引，但 scope/coverage status 明确为 `null`，不伪造 PASS。

## 8. 实施与验收记录

### [2026-12-06 gpt-6.2-sol undefined] 已完成

- 新增索引生成脚本和 CORE ID 查询脚本；未修改 global corpus 物理目录、XPT、CORE runner、resolver、CORE 或 rules/cache。
- 生成 `tests/fixtures/sdtm_cross_domain/global/core-index.json`，索引直接来自 manifest/evidence refs，并引用 core-summary/coverage metadata。
- 当前索引包含 **113 个 unique CORE ID**、**5,260 个 evidence entry**；manifest/index CORE ID 集合完全一致，`missing_from_index=[]`、`not_in_manifest=[]`、`completeness=true`。
- 多重追溯已保留：例如 `CORE-000952` 覆盖 3 个 SDTMIG version、168 个 scenario、168 个 evidence entry；`CORE-000206` 覆盖多个 version/target/scenario/related domain。
- 当前全部 fixture 为 `fixture_type=generic`；`rule_specific_fixture=null`，schema 已支持未来 rule-specific fixture 和 disposition metadata。
- `core-index.json` 不写入生成时间；同一 manifest、revision、summary、coverage 连续生成结果字节一致。
- 查询示例：

  ```bash
  python scripts/query_sdtm_cross_domain_core_index.py CORE-000952
  ```

### 验证结果

- `python scripts/build_sdtm_cross_domain_core_index.py --check`：PASS；
- 两次独立生成文件 `cmp`：PASS；
- 两个新增脚本 `py_compile`、Ruff check/format：PASS；
- 现有完整测试套件：70 PASS、2 个条件性真实 CORE 测试 SKIPPED；
- `git diff --check`：PASS。

### 当前状态

索引功能已完成并可用于 CORE ID → version/target/scenario/evidence/fixture 查询。当前不实现 revision diff；未来 revision 更新时应重新生成新的 index snapshot，并保留旧 snapshot 供比较。

### [2026-12-06 gpt-6.2-sol undefined] 完整性边界补充

- 回归复核发现 `manifest.json` 另有 6 条 `unmapped_evidence_rows`，属于 `AP--/CORE-000235`，没有安全对应的现有 fixture scenario。原先只按 scenario `evidence_refs` 统计会遗漏该 CORE ID，已按“不得静默遗漏”要求修正生成器。
- 现在这些行也进入 `core-index.json`，每行保留 version、target pattern、related domain、relationship type、Excel sheet/row 和阻塞原因；其 `fixture_type` 为 `unmapped`、`fixture_path`/`scenario_id` 为 `null`，不伪造测试 fixture 或 PASS 结果。
- 修正后当前索引为 **114 个 unique CORE ID**、**5,266 个 entry**（5,260 个已映射 evidence row + 6 个 unmapped evidence row），manifest/index CORE ID 集合及 evidence entry 完整性检查均通过。
- `CORE-000235` 当前明确显示为 `BLOCKED_UNMAPPED_EVIDENCE`；后续若补齐 AP-- 单域建议或 rule-specific recipe，可在同一逻辑索引中追加可追溯 fixture entry，不删除本次阻塞记录。
