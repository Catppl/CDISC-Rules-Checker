# Rules Evidence 发布目录

本目录保存经过 rules snapshot、Excel dependency chain、独立 rules-derived full-study chain 和三范围 CORE 对照验证的版本化发布产物。

## 当前入口

`index.json` 是唯一 current pointer 和 promotion commit authority。默认查询/运行流程必须先解析它，再读取其中的 `active_revision`、active compatibility files、`core-index`、regression manifest、promotion manifest/result 及其 SHA-256。不能通过文件最后修改时间或复制顺序判断 current。

当前 revision：

```text
v1.0.0-4a734105540a83f1df80d061df5049bd4b6bda4d
```

## 版本目录

每个 revision 目录包含同一发布集合的 snapshot、classification、workbook、dependency JSON、full-study manifest、comparison、coverage、post-run core-index、人工查看 Excel、promotion manifest 和 promotion result。`promotion-manifest.json` 是发布清单；它不把自身 SHA 写入 artifacts，哈希链为：

```text
promotion-manifest.json → promotion-result.json → index.json
```

只有 required artifact 全部存在、revision 一致、source/destination SHA 校验通过且 comparison/reopen gates 通过后，才允许原子切换 `index.json`。

## 两条验证链

- Excel chain：从候选工作簿生成 `sdtm-domain-dependencies.json`，供 Single Domain mapped-context 选择上下文。
- rules-derived full-study chain：从 rules snapshot、classification 和 fixture recipe 生成 full-study manifest；不读取 Excel dependency mapping 或 post-run core-index 来推导 domain universe。

两条链只在 comparison 阶段按 `rules_revision + SDTMIG version + target domain + CORE ID` 汇合。`core-index.json` 是 post-run 追溯索引，不是 dependency resolver 的输入。

## 生成与查询

规则更新先写入 staging，再运行 completeness、provenance、reopen 和 target-only/mapped-context/full-study comparison。promotion 失败时 current pointer 保持旧 revision；如果进程在 pointer 切换后崩溃，`promotion-journal.json` 必须按 pointer 状态 roll forward/reconcile，不能恢复旧 revision。

查询当前 CORE ID：

```bash
python scripts/query_sdtm_cross_domain_core_index.py CORE-000952
```

查询历史 revision 时显式传入 `--index`；不要把历史 `tests/fixtures/.../global/core-index.json` 当作 current。
