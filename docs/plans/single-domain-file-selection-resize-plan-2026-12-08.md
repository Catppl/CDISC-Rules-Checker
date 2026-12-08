# Single Domain 文件选择区可调节计划（2026-12-08）

## 1. 目标

让 Single Domain 页面的数据文件选择区能够随主窗口调整，并允许用户拖拽选择区与结果区之间的边界，方便查看较多的 XPT/SAS7BDAT 文件。现有自动选择 target/context、手动勾选、缺失提示和冲突校验逻辑保持不变。

## 2. 范围

### 包含

- 将主窗口上方的验证设置区与下方的结果区放入可拖拽的垂直分隔布局。
- 让 Single Domain 文件列表在可用空间变化时伸缩，并保留合理的最小高度。
- 增加 UI 回归测试，验证窗口/分隔区可调整，且调整不改变已选文件和 `ready` 状态。
- 更新 `docs/update.md`，记录实现与验证结果。

### 不包含

- 不改变 dependency resolver、自动选择规则、CORE 输入范围或验证业务逻辑。
- 不重做 Full Study/Single Domain tab 结构，不新增依赖，不改变 active resources。
- 不把文件选择改成新的独立业务对话框。

## 3. 当前实现与数据流

```text
QMainWindow
  ├─ setup_tabs (Full Study / Single Domain)
  │    └─ SingleDomainSetup.files (QListWidget，当前有最大高度)
  └─ result tabs (history / results / diagnostics)
```

`SingleDomainSetup` 通过异步 `resolve_preview` 填充文件列表；`selected_paths`、`ready` 和 `request()` 是选择状态的现有来源。此次只改变布局/尺寸策略，不改变这些状态接口。

## 4. 设计

- 在 `CdiscRulesCheckerWindow` 中使用垂直 `QSplitter` 承载 setup tabs 与 result tabs；默认分割位置保持当前可用性，用户可拖动边界。
- `SingleDomainSetup.files` 移除固定最大高度，设置可扩展的 size policy 与最小高度；窗口缩放或 splitter 调整时，列表可显示更多/更少文件。
- 保留 `Review or add files` 开关：列表隐藏时不改变已选状态，重新显示后选择仍可见。
- 当窗口高度不足时，列表允许滚动；不得因为缩放改变 target/context 的勾选状态、冲突判断或运行按钮 readiness。

## 5. 测试与验收

新增/调整 UI 单元测试：

1. 创建窗口后确认 setup/result 区位于可调整的垂直 splitter 中。
2. 改变 splitter sizes，确认两侧尺寸随之变化且仍为正值。
3. 对 Single Domain 文件列表改变高度约束/窗口尺寸，确认列表可见区域变化，不抛异常。
4. 在有预览选择的情况下调整布局，确认 `selected_paths` 和 `ready` 不变。
5. 运行现有完整 `tests/unit`，并执行 `ruff`、`compileall`、`git diff --check`。

## 6. 风险与回滚

- Qt 风格或平台差异可能导致 splitter 默认比例不同；测试只断言可调整性和状态保持，不绑定像素值。
- 若现有布局在某平台出现空间不足，回滚仅需恢复原布局，不触碰验证逻辑和数据资源。

## 7. 完成标准

- 用户可以拖动 setup/result 分界线，Single Domain 文件列表能够随可用空间伸缩。
- 文件选择状态、自动依赖选择、冲突/缺失提示和运行行为与改动前一致。
- 新增测试通过，完整回归与静态检查通过；实现记录追加到 `docs/update.md`。

## 8. 范围澄清（2026-12-08）

本次“可调节大小”特指 Single Domain 当前显示 XPT/SAS7BDAT 选择项的灰色列表区域（`SingleDomainSetup.files`）。拖拽的是该列表所在的设置区与下方结果区之间的边界；不改变结果表格、验证窗口业务流程或文件选择规则。

## 9. 实施结果（2026-12-08）

- 已移除 `SingleDomainSetup.files` 的固定最大高度，并设置可扩展 size policy。
- 已将验证设置区和结果区放入垂直 `QSplitter`；灰色文件列表区域可通过拖拽分隔线扩大或缩小。
- 新增 UI 回归测试，确认分隔区调整会改变文件列表高度，同时保持已选路径和 `ready` 状态。
- 验证：完整 `tests/unit` `138/138 PASS`；`ruff`、`compileall`、`git diff --check` PASS。
- Windows/package 中的人工拖拽验收仍未完成。
