# XSideUI

<div align="center">

![Version](https://img.shields.io/badge/Version-2.1.9-blue?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.8+-green?style=for-the-badge)
![PySide2](https://img.shields.io/badge/PySide2-5.15+-red?style=for-the-badge)
![PySide6](https://img.shields.io/badge/PySide6-6.0+-blue?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)

**一款现代化的 Python Qt UI 组件库（PySide2 / PySide6）**

[快速开始](#-快速开始) • [主题系统](#-主题系统) • [组件列表](#-组件列表) • [使用示例](#-使用示例) • [开发测试](#-开发与测试)

</div>

---

## 2.0.0 更新亮点

XSideUI 2.0.0 完成了主题系统重构，改用 `seed + palette + semantic + components` 四层 token 模型，并集中修复了高 DPI、深色模式和图标主题切换问题。

### 主要变化

- 移除 `ThemeColors`、`theme_manager.colors` 和旧 `text_0` / `bg_0` token
- `XColor.TEXT_1/2/3` 重命名为 `TEXT_PRIMARY/SECONDARY/TERTIARY`
- 默认主色调整为 `#1677ff`（深色 `#4c8dff`），提高实心按钮白字的可读性
- `XIcon.icon()` 改为 live QIconEngine，主题切换时图标自动刷新
- 修复 Windows 11 下 XWidget 隐藏后再次显示时 DWM 原生圆角丢失的问题
- 改善深色模式、分数缩放、列表/表格选中态和标题栏显示

```bash
pip install -U xsideui
```

2.0 包含破坏性主题 API 变更，旧主题 token 需要迁移到 `seed` / `semantic` / `palette` / `components` 体系。2.0 迁移说明见 [RELEASE_NOTES_2.0.0.md](https://github.com/bmscriptsbox/xsideui/blob/master/RELEASE_NOTES_2.0.0.md)，最新 2.1.9 更新说明见 [RELEASE_NOTES_2.1.9.md](https://github.com/bmscriptsbox/xsideui/blob/master/RELEASE_NOTES_2.1.9.md)（2.1.8 及之前见 [RELEASE_NOTES_2.1.8.md](https://github.com/bmscriptsbox/xsideui/blob/master/RELEASE_NOTES_2.1.8.md)）。

## ✨ 特性

- **双版本兼容** – 一套代码同时支持 PySide2 5.15+ 与 PySide6 6.0+，内置跨版本兼容层。
- **50+ 开箱组件** – 覆盖基础、表单、按钮、数据展示、导航、反馈与容器等常用场景。
- **2.0 主题引擎** – 基于 `seed + palette + semantic + components` 的四层 token 体系，支持明暗主题和自定义主题。
- **live 图标引擎** – `XIcon.icon()` 返回动态 QIcon，主题切换与高 DPI 变化时无需手动重建。
- **设备像素级绘制** – 边框、圆角、滚动条和图标按物理像素对齐，适配 125% / 150% / 200% 等缩放。
- **完整中文文档** – 核心组件均提供中文文档和可运行示例，内置国际化支持。
- **跨平台** – 支持 Windows、Linux、macOS；`XWidget` 在 Windows 下提供原生无边框窗口体验。

## ✨ 样式展示

![xsideui 示例](./docs/images/xsideui.gif "xsideui 示例")

## 📦 安装

XSideUI 不强制绑定 Qt 版本，请先安装 PySide2 或 PySide6：

```bash
# 推荐：新项目使用 PySide6
pip install PySide6

# 或：已有 PySide2 项目
pip install "PySide2>=5.15"

# 安装 XSideUI
pip install xsideui
```

> PySide2 建议使用 Python 3.8–3.10；Python 3.11+ 请使用 PySide6。

从源码安装：

```bash
git clone https://github.com/bmscriptsbox/xsideui.git
cd xsideui
pip install -e .
```

---

## 🚀 快速开始

```python
try:
    from PySide6.QtWidgets import QApplication
except ImportError:
    from PySide2.QtWidgets import QApplication

from xsideui import XWidget, XLabel, XPushButton, XColor, XButtonVariant

app = QApplication([])

window = XWidget(title="XSideUI 快速开始")
window.addWidget(XLabel("Hello, XSideUI"))
window.addWidget(
    XPushButton("点击我", color=XColor.PRIMARY, variant=XButtonVariant.SOLID)
)
window.resize(640, 420)
window.show()

if hasattr(app, "exec"):
    app.exec()
else:
    app.exec_()
```

> 2.0 默认主题采用 Element Plus 配色与 Ant Design 5 Compact 结构。

---

## 🎨 主题系统

2.0 移除了旧的 `ThemeColors`、`theme_manager.colors` 和 `text_0` / `bg_0` 系列 token，统一使用四层主题模型：

| 层级 | 说明 | 读取方式 |
|------|------|----------|
| `seed` | 基础品牌色 | `theme_manager.seed` / `seed_color()` |
| `palette` | 每类颜色 10 级色板 | `theme_manager.palette` / `palette_color()` |
| `semantic` | 语义色，如 `bg.surface`、`text.primary` | `theme_manager.semantic` / `semantic_color()` |
| `components` | 组件尺寸与样式 token | `theme_manager.components` / `component_token()` |

### 切换与读取

```python
from xsideui import theme_manager

# 切换主题
theme_manager.set_theme("dark")
theme_manager.toggle_theme()

# 读取主题 token
primary = theme_manager.seed_color("primary")
surface = theme_manager.semantic_color("bg.surface")
primary_6 = theme_manager.palette_color("primary", 6)
button_height = theme_manager.component_token("button", "height")
```

### 自定义主题

```python
from xsideui import theme_manager

theme_manager.register_custom_theme({
    "name": "brand",
    "display_name": "Brand",
    "theme_type": "light",
    "seed": {
        "primary": "#7c4dff",
        "success": "#00b96b",
        "warning": "#ed6c02",
        "error": "#d32f2f",
    },
})

theme_manager.set_theme("brand", animate=False)
```

系统会根据 seed 自动生成 10 级色板和状态色；如需精确控制，也可以显式提供 `palette`、`semantic` 和 `components`。

### 默认 seed

| Token | 浅色 | 深色 |
|------|------|------|
| `primary` | `#1677ff` | `#4c8dff` |
| `success` | `#67c23a` | `#4b8f4b` |
| `warning` | `#e6a23c` | `#b88230` |
| `danger` | `#f56c6c` | `#c24a4a` |
| `info` | `#909399` | `#909399` |

常用语义 token 包括 `bg.canvas`、`bg.surface`、`text.primary`、`text.secondary`、`border.default`、`fill.track`、`icon.default` 等。

### 2.0 迁移速查

| 1.x 用法 | 2.0 替代 |
|----------|----------|
| `ThemeColors` / `theme_manager.colors` | `theme_manager.seed` / `semantic` / `palette` / `components` |
| `text_0` / `text_1` / `text_2` / `text_3` | `text.primary` / `text.secondary` / `text.tertiary` / `text.disabled` |
| `bg_0` / `bg_1` / `bg_2` | `bg.canvas` / `bg.surface` |
| `fill` / `border` / `shadow` / `code_*` | 对应的 semantic token |
| `XColor.TEXT_1/2/3` | `XColor.TEXT_PRIMARY/SECONDARY/TERTIARY` |
| 组件内硬编码颜色 | `theme_manager.color()` / `semantic_color()` |

`XColor` 当前提供：`PRIMARY`、`SUCCESS`、`WARNING`、`DANGER`、`SECONDARY`、`TERTIARY`、`TEXT_PRIMARY`、`TEXT_SECONDARY`、`TEXT_TERTIARY`、`TEXT_DISABLED`。

- UI 设计规范：[UI_GUIDELINES.md](docs/UI_GUIDELINES.md)
- 完整主题文档：[Theme.md](docs/Theme.md)
- 设计系统预览：[design_system_preview.py](example/design_system_preview.py)

---

## 🧩 组件列表

> 组合组件（如 `XHeaderCard`、`XPushButtonGroup`、`XDoubleSpinBox`）与主组件共用文档入口。

### 基础组件

| 组件 | 说明 | 文档 |
|------|------|------|
| `XLabel` | 标签 | [文档](docs/XLabel.md) |
| `XIcon` | SVG 图标 | [文档](docs/XIcon.md) |
| `XDivider` / `XTextDivider` | 分隔线 / 带文字分隔线 | [文档](docs/XDivider.md) |
| `XBadge` / `XTextBadge` / `XIconBadge` | 徽章 / 文字徽章 / 图标徽章 | [文档](docs/XBadge.md) |
| `XCard` / `XHeaderCard` / `XGroupCard` | 卡片 / 标题卡片 / 分组卡片 | [文档](docs/XCard.md) |
| `XGroupBox` | 分组框 | [文档](docs/XGroupBox.md) |
| `XFlowLayout` | 流式布局 | [文档](docs/flow_layout.md) |

### 表单组件

| 组件 | 说明 | 文档 |
|------|------|------|
| `XLineEdit` | 单行输入框 | [文档](docs/XLineEdit.md) |
| `XTextEdit` | 多行文本框 | [文档](docs/XTextEdit.md) |
| `XComboBox` | 下拉选择框（支持搜索） | [文档](docs/XComboBox.md) |
| `XCheckBox` | 复选框 | [文档](docs/XCheckBox.md) |
| `XRadioButton` | 单选按钮 | [文档](docs/XRadioButton.md) |
| `XSwitch` | 开关 | [文档](docs/XSwitch.md) |
| `XSlider` | 滑块 | [文档](docs/XSlider.md) |
| `XSpinBox` / `XDoubleSpinBox` | 数字输入框 / 浮点数字输入框 | [文档](docs/XSpinBox.md) |
| `XDateEdit` | 日期选择器 | [文档](docs/XQDateEdit.md) |
| `XTimeEdit` | 时间选择器 | [文档](docs/XQTimeEdit.md) |
| `XDateTimeEdit` | 日期时间选择器 | [文档](docs/XQDateTimeEdit.md) |

### 按钮与菜单

| 组件 | 说明 | 文档 |
|------|------|------|
| `XPushButton` | 按钮 | [文档](docs/XPushButton.md) |
| `XPushButtonGroup` | 按钮组 | [文档](docs/XPushButton.md) |
| `XPushButtonDropdown` | 下拉按钮 | [文档](docs/XPushButton.md) |
| `XMenu` | 菜单 | [文档](docs/XMenu.md) |

### 数据展示

| 组件 | 说明 | 文档 |
|------|------|------|
| `XListWidget` | 列表组件 | [文档](docs/XListWidget.md) |
| `XListView` / `XListItemRole` / `XListBadge` | Model/View 列表与富内容角色 | [文档](docs/XListView.md) |
| `XTableWidget` | 表格 | [文档](docs/XTableWidget.md) |
| `XImage` | 图片 | [文档](docs/XImage.md) |
| `XCodeBlock` | 代码块 | [文档](docs/XCodeBlock.md) |
| `XCarousel` | 轮播 | [文档](docs/XCarousel.md) |

### 导航组件

| 组件 | 说明 | 文档 |
|------|------|------|
| `XTabWidget` | 标签页 | [文档](docs/XTabWidget.md) |
| `XNavSimple` / `NavItem` | 简易导航栏 | [文档](docs/XNavSimple.md) |
| `XNavTree` | 树形导航 | [文档](docs/XNavTree.md) |
| `XPagination` | 分页 | [文档](docs/XPagination.md) |
| `XPopover` | 气泡浮层 | [文档](docs/XPopover.md) |
| `XTitleBar` | 标题栏 | [文档](docs/XTitleBar.md) |

### 反馈组件

| 组件 | 说明 | 文档 |
|------|------|------|
| `XMessageBox` | 消息对话框 | [文档](docs/XMessageBox.md) |
| `XNotif` | 通知 | [文档](docs/XNotif.md) |
| `XProgressBar` / `XCircleProgress` | 进度条 / 环形进度 | [文档](docs/XProgressBar.md) |
| `XLoadingMask` | 加载遮罩 | [文档](docs/XLoadingMask.md) |
| `XUpload` | 上传 | [文档](docs/XUpload.md) |

### 容器组件

| 组件 | 说明 | 文档 |
|------|------|------|
| `XWidget` | 无边框窗口 / 容器 | [文档](docs/XWidget.md) |
| `XDialog` | 对话框 | [文档](docs/XDialog.md) |
| `XScrollArea` | 滚动区域 | [文档](docs/XScrollArea.md) |
| `XCollapse` / `XCollapseGroup` | 折叠面板 / 折叠组 | [文档](docs/XCollapse.md) |

---

## 💡 使用示例

### 按钮

```python
from xsideui import XPushButton, XColor, XButtonVariant, XSize

button1 = XPushButton("实心按钮", variant=XButtonVariant.SOLID, color=XColor.PRIMARY)
button2 = XPushButton("描边按钮", variant=XButtonVariant.OUTLINED, color=XColor.PRIMARY)
button3 = XPushButton("文本按钮", variant=XButtonVariant.TEXT, color=XColor.PRIMARY)

# 带图标与 Loading 状态
button4 = XPushButton("提交", icon="check", color=XColor.SUCCESS)
button4.set_loading(True)

# 链式调用
button5 = XPushButton("按钮") \
    .set_variant(XButtonVariant.FILLED) \
    .set_color(XColor.WARNING) \
    .set_size(XSize.LARGE)
```

### 卡片

```python
from xsideui import XCard, XHeaderCard, XGroupCard, XLabel

card = XCard()
card.addWidget(XLabel("卡片内容"))

header_card = XHeaderCard(title="设置")
header_card.addWidget(XLabel("内容"))

group_card = XGroupCard(title="配置")
group_card.add_group().add(XLabel("分组 1"))
group_card.add_group().add(XLabel("分组 2"))
```

### 表格

```python
from xsideui import XTableWidget

table = XTableWidget()
table.set_headers(["姓名", "年龄", "城市"])
table.add_row(["张三", 25, "北京"])
table.add_row(["李四", 30, "上海"])
```

### Model/View 列表

```python
from PySide6.QtGui import QStandardItem, QStandardItemModel

from xsideui import XListView, XListItemRole, XListBadge, XColor

model = QStandardItemModel()
item = QStandardItem("季度报告.docx")
item.setData("2026-11-06 · 2.4 MB", XListItemRole.SUBTITLE)
item.setData([XListBadge("已同步", XColor.SUCCESS)], XListItemRole.BADGES)
model.appendRow(item)

view = XListView()
view.setModel(model)
```

### 图标

```python
from xsideui import XIcon, IconName, XColor

icon = XIcon.get(IconName.SETTING, size=20, color=XColor.PRIMARY)

# QPushButton / QAction / Item View 等使用动态 QIcon
button.setIcon(icon.icon())

# QLabel / XImage 等 pixmap 场景
label.setPixmap(icon.pixmap(target=label))
```

### 国际化

```python
from xsideui import tr, XI18N, XPushButton

XI18N.set_language("zh_CN")
button = XPushButton(tr("Download"))

raw_key = tr("User %1 has %2 messages.")
text = XI18N.x_tr(raw_key, args=["Tom", "15"])
```

更多示例见 [example](example/) 目录。

---

## 🏗️ 项目结构

```text
xsideui/
├── src/xsideui/
│   ├── widgets/       # 组件实现
│   ├── theme/         # 主题、色板、语义 token 与 QSS
│   ├── icon/          # SVG 图标引擎与图标枚举
│   ├── i18n/          # 国际化
│   └── utils/         # 兼容层、边框绘制、列表绘制等
├── docs/              # 组件与设计文档
├── example/           # 可运行示例
├── resources/         # SVG 图标资源
├── tools/             # 兼容性冒烟测试
└── .github/           # CI 配置
```

---

## 🧪 开发与测试

```bash
# 安装开发版本
pip install -e .

# 运行设计系统预览
python example/design_system_preview.py

# 运行完整示例
python -m example.main_example

# 运行 PySide2 / PySide6 兼容性冒烟测试
python tools/compat_smoke.py
```

CI 会分别在 Python 3.8 + PySide2 5.15 和 Python 3.11 + PySide6 环境下运行兼容性测试。

---

## 🤝 贡献

欢迎贡献代码、报告问题或提出建议！

1. Fork 本仓库
2. 创建特性分支（`git checkout -b feature/AmazingFeature`）
3. 提交更改（`git commit -m 'Add some AmazingFeature'`）
4. 推送到分支（`git push origin feature/AmazingFeature`）
5. 开启 Pull Request

---

## 📄 许可证

本项目采用 MIT 许可证，代码完全开放，您可以在商业项目中自由使用、修改和分发，只需保留原始版权声明。

---

## 🙏 致谢

- [Qt for Python](https://wiki.qt.io/Qt_for_Python) – PySide2 / PySide6
- [Ant Design](https://ant.design/) – 设计结构与规范参考
- [Element Plus](https://element-plus.org/) – 默认配色参考

---

## 📮 联系方式

- 项目主页：[https://github.com/bmscriptsbox/xsideui](https://github.com/bmscriptsbox/xsideui)
- 问题反馈：[Issues](https://github.com/bmscriptsbox/xsideui/issues)
- 邮箱：<bmscriptsbox@163.com>

---

<div align="center">

**如果这个项目对你有帮助，请给个 ⭐️ Star 支持一下！**

Made with ❤️ by XSideUI Team

</div>
