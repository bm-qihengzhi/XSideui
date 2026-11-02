# XWidget

XDialog 和 XWidget 是两个无边框窗口组件，支持标题栏、阴影、拖拽和最大化等功能，基础使用方式一致。XDialog 继承 QDialog，XWidget 继承 QWidget。

## 示例

![xwidget示例](./images/xwidget.png "xwidget示例")

## 导入

```python
from xsideui import XWidget, XDialog
```

## 参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `title` | str | "" | 窗口标题 |
| `logo` | str / IconName | None | 窗口图标 |
| `show_min` | bool | True | 显示最小化按钮 |
| `show_max` | bool | True | 显示最大化按钮 |
| `show_close` | bool | True | 显示关闭按钮 |
| `show_dark` | bool | True | 显示主题切换按钮 |
| `parent` | QWidget | None | 父组件 |

## 方法

| 方法 | 说明 | 返回值 |
|------|------|--------|
| `addWidget(widget)` | 添加组件，首次显示前可多次调用 | XWidget |
| `addLayout(layout)` | 添加布局，首次显示前可多次调用 | XWidget |
| `set_title(title)` | 设置标题，传空字符串可清空 | XWidget |
| `set_logo(icon)` | 设置图标，支持路径、IconName、图标名或 QIcon | XWidget |
| `hide_title_bar()` | 隐藏标题栏 | XWidget |
| `hide_minimize_button()` | 隐藏最小化按钮 | XWidget |
| `hide_maximize_button()` | 隐藏最大化按钮 | XWidget |
| `hide_theme_button()` | 隐藏主题按钮 | XWidget |
| `add_title_bar_widget(widget)` | 向标题栏中间区域添加组件 | XWidget |

## 示例

```python
# 基础用法
window = XWidget(title="窗口标题")

# 添加多个组件
window.addWidget(XLabel("内容"))
window.addWidget(XPushButton("按钮"))

# 链式调用
window = XWidget(title="标题") \
    .addWidget(XLabel("内容")) \
    .addWidget(XPushButton("按钮"))

# 自定义按钮显示
window = XWidget(
    title="标题",
    show_min=False,
    show_max=False
)
window.addWidget(XLabel("内容"))

# 隐藏标题栏
window = XWidget(title="标题")
window.hide_title_bar()
window.addWidget(XLabel("无标题栏内容"))

# 设置图标
window = XWidget(title="标题")
window.set_logo("path/to/icon.png")
window.set_logo(IconName.XSIDEUI)
window.addWidget(XLabel("内容"))

# 向标题栏添加搜索框等自定义控件
window.add_title_bar_widget(XLineEdit())
```

## 平台差异

- Windows：保留 Win32 无边框实现，同时保留 `WS_CAPTION` 以启用系统最小化、最大化、恢复和双击标题栏过渡动画；通过 `WM_NCCALCSIZE` 隐藏原生标题栏，并支持边缘缩放、标题栏拖拽和 Windows 11 Snap Layouts。
- Windows 最大化时会按当前显示器工作区修正客户区，避免内容溢出或遮挡任务栏。
- Linux / macOS：使用系统原生窗口边框，并自动隐藏自定义标题栏，以保证缩放、移动和窗口管理器行为正常。

## 内容挂载

- 在窗口首次显示前调用 `addWidget()` / `addLayout()` 不会互相覆盖，所有内容会在首次显示时一次性挂载。
- 首次显示前会预挂载内容、计算尺寸并居中，避免先显示空白窗口。
- 首次显示期间临时关闭 DWM 非客户区渲染，首帧绘制后恢复，避免 Windows 原生标题栏闪现。
- 首次显示时窗口会执行一次 150ms 的内容淡入，不再有 100ms 的空窗等待。

## 标题栏交互

- 标题和 logo 默认允许拖动窗口。
- 自定义标题栏控件可通过 `widget.setProperty("titleBarInteractive", True)` 声明为交互控件，避免被识别为拖拽区域。
- 点击最大化按钮时，Windows 11 会显示 Snap Layouts 菜单。

## 特性

- 无边框窗口
- 标题栏拖拽
- 阴影效果
- 最小化 / 最大化 / 关闭
- 主题切换按钮
- 四角窗口缩放
- 自动居中并限制尺寸
- 首次显示内容淡入
