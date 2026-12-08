# CDISC-Rules-Checker

独立的 Windows CDISC Rules Checker 桌面应用。它从 SDTM study 文件夹读取 XPT 或 SAS7BDAT，调用固定版本的 Verisian CORE SQL Engine，查看规则结果并导出 CORE 原生报告和增强报告。

「Full Study」检查整个 study 文件夹。「Single Domain」按所选 SDTMIG 版本推荐同目录的关联数据集，可在运行前查看并补充。缺少关联文件时会提示检查范围可能受限，仍可继续。单域界面的 Issue 只显示目标域，导出的 CORE 报告包含本次传入 CORE 的数据范围。

当前项目处于独立应用的第一阶段施工。源码与测试已从 SASDataViewer `6942a77` 的 CDISC sidecar 基线迁入。独立包的 Windows 构建、真实 CORE 对照、SAS7BDAT 响应性和用户实机验收仍需单独完成，不能用本地测试代替这些验收。

## 本地开发

项目需要 Python 3.12。创建环境后安装运行依赖：

```text
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e .
```

运行源码 UI 时，未提供发布 manifest 会使用明确标识的 fake engine，适合界面和单元测试。真实 CORE 运行需要发布 manifest 或显式提供 `--core-root`、`--core-python` 和固定 rules 参数：

```text
python run_cdisc.py --source "C:\path\to\sdtm-study"
```

## Windows 构建

在 64 位 Windows 和 Python 3.12 环境执行：

```powershell
.\scripts\build_windows.ps1
```

脚本会执行 Ruff、格式检查、compileall、完整单元测试、PyInstaller onedir 构建、入口 smoke test、CORE/rules/catalog 复制、release manifest 生成、manifest 校验和 ZIP SHA-256 输出。当前构建入口使用 managed-pip Thin 模式，首次真实运行需要目标机有 Python 3.12 x64，并在用户同意后安装固定 CORE 依赖。

产物为 `dist\CDISC-Rules-Checker-Windows-x64.zip`。完整解压后从 ZIP 根目录运行 `CDISC-Rules-Checker\CDISC-Rules-Checker.exe`。不要只复制 EXE。

### 正式 Windows Release

`.github/workflows/windows-release.yml` 只响应严格的 `vMAJOR.MINOR.PATCH` tag。维护者确认该版本已经完成 Windows 11、真实 CORE 和导出验收后，在独立仓库推送版本 tag：

```powershell
git tag -a v0.1.0 -m "CDISC Rules Checker v0.1.0"
git push origin v0.1.0
```

workflow 会从该 tag 的精确 commit 构建 ZIP，重新核对 `SHA256SUMS.txt`，并创建带有版本号、源码 commit、ZIP 文件名和 SHA-256 的 GitHub Release。Release 资产是正式用户下载入口；普通 `windows-build.yml` 产生的 Actions Artifact 只用于构建诊断，不能作为稳定获取渠道。重复使用同一 tag 或非 SemVer tag 会使发布任务失败，不会覆盖已有 Release。

## 数据与运行目录

- runtime 位于 `%LOCALAPPDATA%\CDISC-Rules-Checker\components\cdisc-runtime\<runtime-id>`。
- 临时 run 位于 `%TEMP%\CDISC-Rules-Checker\runs\<run-id>`。
- 源 study、Define-XML 和本地字典按原路径只读。原生 JSON/XLSX、Enhanced XLSX 和诊断归档由用户通过保存对话框显式导出。
- release manifest 固定 CORE 版本、rules revision、rules SHA-256、catalog、运行参数和 EXE SHA-256。启动时会拒绝缺失、篡改或逃逸包目录的资源。

## 许可与来源

应用主体沿用来源项目的 AGPL-3.0 许可。`vendor/core` 保留上游 CORE 的 MIT notice 和版本说明。rules/cache、catalog、测试数据和外部字典必须在发布前分别完成来源和再分发核对。

设计、施工和验收记录见本项目的 [CDISC Rules Checker 施工计划](docs/plans/cdisc-rules-checker-standalone-implementation-plan.md)。独立 App 通过实机门槛前，SASDataViewer 中的既有 CDISC sidecar 仍是并行基线。
