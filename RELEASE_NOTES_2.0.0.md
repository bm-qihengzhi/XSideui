# XSideUI 2.0.0

2.0.0 是一次以主题系统为核心的大型重构，同时集中修复了高 DPI、深色模式和图标主题切换相关问题。

> 此版本包含破坏性主题 API 变更，升级前请先阅读下方迁移说明。

## 亮点

- 完成以 `seed + palette + semantic + components` 为核心的主题系统重构
- 默认视觉更新为 Ant Design 5 Compact 结构 + Element Plus 配色
- `XIcon.icon()` 升级为 live QIconEngine，主题切换和 DPR 变化时自动生效
- 全面改善深色模式、125% / 175% / 225% 等分数缩放下的显示效果
- 修复 XWidget 在 Windows 11 下隐藏后再次显示时 DWM 原生圆角丢失的问题
- 统一列表、表格、导航和状态控件的选中态与图标颜色规则

## 破坏性变更

- 移除 `ThemeColors` 和 `theme_manager.colors`
- 主题 JSON 删除 `colors`，改用 `seed + palette + semantic + components`
- 移除 `text_0` / `text_1` / `text_2` / `text_3` / `text_disabled`
- 移除 `bg_0` / `bg_1` / `bg_2`、`fill`、`border`、`shadow`、`text_inverse`、`code_*`
- 移除 `bg.elevated`、`fill.subtle`、`fill.neutral`、`fill.disabled`
- QSS 旧变量和 `*_alpha_*` 兼容变量已删除
- `XColor.TEXT_1/2/3` 重命名为 `XColor.TEXT_PRIMARY/SECONDARY/TERTIARY`

## 迁移指南

| 1.x 用法 | 2.0 替代 |
|---|---|
| `ThemeColors` / `theme_manager.colors` | `theme_manager.seed` / `semantic` / `palette` / `components` |
| `text_0` / `text_1` / `text_2` / `text_3` | `text.primary` / `text.secondary` / `text.tertiary` / `text.disabled` |
| `bg_0` / `bg_1` / `bg_2` | `bg.canvas` / `bg.surface` |
| `fill` / `border` / `shadow` / `code_*` | 对应的 semantic token |
| `XColor.TEXT_1/2/3` | `XColor.TEXT_PRIMARY/SECONDARY/TERTIARY` |

```python
from xsideui import theme_manager

primary = theme_manager.seed_color("primary")
surface = theme_manager.semantic_color("bg.surface")
primary_6 = theme_manager.palette_color("primary", 6)
button_height = theme_manager.component_token("button", "height")
```

## 主要更新

### 主题与视觉

- 默认主色切换为 Element Plus `#409eff`
- 浅色 success / warning / danger 切换为 `#67c23a` / `#e6a23c` / `#f56c6c`
- 深色 danger / success / warning 调整为更柔和的颜色，降低刺眼感
- 文本层级统一为 `text.primary` / `text.secondary` / `text.tertiary` / `text.disabled`
- 背景收敛为 `bg.canvas` + `bg.surface` 两层体系
- 标题栏、导航栏和内容区使用一致的背景层级
- 所有组件内部颜色读取迁移到 seed / semantic token

### 图标系统

- `XIcon.icon()` 改为 live QIconEngine，主题颜色和 DPR 在绘制时解析
- `XMenu`、列表、表格、`QTabWidget`、`QComboBox`、`QAction` 等无需手动刷新图标
- `XIcon.pixmap()` 保持静态快照语义；`QLabel`、`XImage` 等 pixmap 场景按需刷新
- 修复 `xmenu_example.py` 混用导入路径导致的 `XIcon` 类型不一致问题
- 修复 `XCollapse`、`XNotif`、空状态图标在主题切换后不更新的问题

### 显示与交互

- 修复 XWidget 最小化后从任务栏恢复不可见的问题
- 修复 XWidget 在 Windows 11 下 hide/show 后 DWM 圆角丢失的问题
- 修复标题栏 logo 在分数缩放下被重复缩小导致模糊的问题
- 修复 `XGroupBox` 标题与边框位置不一致的问题
- 修复深色模式下标题栏按钮、CheckBox、RadioButton、Badge、Switch、Slider、ProgressBar 等控件变黑的问题
- 统一 List / ListWidget / Table 的选中态为淡背景 + 主色文本 + 主色图标
- List / ListWidget 选中项增加左侧 3px 主色选择条
- 修复 Badge 在 `secondary/tertiary` 语义色下的绘制异常

## 安装与升级

```bash
pip install -U xsideui
```

兼容环境：

- Python 3.8+
- PySide2 5.15+
- PySide6 6.0+
- Windows / Linux / macOS
