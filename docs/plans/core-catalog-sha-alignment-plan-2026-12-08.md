# CORE catalog SHA 对齐修复计划（2026-12-08）

## 目标

修复 `SDTMIG Content` 页面无法显示 SDTMIG 版本的问题。保持 revision/SHA 严格匹配，不通过放宽查询条件掩盖 provenance 不一致。

## 根因

rules snapshot/catalog 使用 `src/cdisc_rules_checker/rules_snapshot.py::sha256_tree()`；发布 manifest 和运行时校验使用另一套 `digest_tree()`。同一 rules/cache 产生不同 SHA，导致 catalog lookup 被正确拒绝。

## 实施范围

- 让 `scripts/release_bundle.py` 和 `src/cdisc_rules_checker/release_manifest.py` 复用 `sha256_tree()`。
- 保留 `RuleCatalog.lookup()` 的 revision/SHA 精确匹配。
- 增加发布 manifest、catalog lookup 和 UI `SDTMIG Content` 列的回归测试。
- 更新 `docs/update.md`。

## 不包含

- 不修改 vendor/core、rules/cache、CORE 规则逻辑或 UI 的 SHA 校验语义。
- 不直接覆盖 active resource；现有安装包需通过重新打包流程获得修复后的 manifest。

## 验收

- 同一 cache 由 snapshot、release manifest 和 runtime validator 计算出相同 SHA。
- 使用该 SHA 查询 CORE-000701/3.4 能返回 catalog entry。
- `SDTMIG Content` 表格的 SDTMIG 列显示 `3.4`，不再为空。
- focused tests、完整 `tests/unit`、ruff、compileall、git diff check 通过。

## 实施结果（2026-12-08）

- `scripts/release_bundle.py` 与 `src/cdisc_rules_checker/release_manifest.py` 已复用 `sha256_tree()`；仍保留目录存在和非空校验。
- 当前 cache 的 runtime canonical SHA 与 `resources/core-rule-catalog.json` 均为 `8c5d78276f78b61d85c19be14d7472ef2e7b64880073eebb3757cce61ed0880c`；CORE-000701/3.4 lookup 返回 1 条。
- 新增 release manifest/catalog provenance 测试和 `SDTMIG Content` 版本显示测试。
- focused tests `17/17 PASS`；完整 `tests/unit` `139/139 PASS`；ruff、compileall、git diff check PASS。
- 已修复源码和测试，但旧 Windows ZIP 不会自动改变，需用修复后的构建流程重新打包后再进行人工验收。
