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
| `logo` | str / IconName / QIcon | None | 窗口图标；不传时默认显示 `IconName.XSIDEUI` |
| `show_min` | bool | True | 显示最小化按钮 |
| `show_max` | bool | True | 显示最大化按钮 |
| `show_close` | bool | True | 显示关闭按钮 |
| `show_dark` | bool | True | 显示主题切换按钮 |
| `parent` | QWidget | None | 父组件 |
| `first_show_fade` | bool | True | 首次显示是否播放 150ms 内容淡入 |
| `auto_size_on_first_show` | bool | True | 首次显示是否按内容 sizeHint 放大窗口 |
| `center_on_first_show` | bool | True | 首次显示是否自动居中 |
| `show_animation` | bool | True | 隐藏后再次显示是否播放唤起动画 |
| `show_duration` | int | 180 | 唤起动画时长（毫秒） |
| `show_offset` | int | 8 | 唤起动画上浮像素 |
| `content_background` | str / None | None | 内容区背景：surface / canvas / transparent / #RRGGBB |

## 方法

| 方法 | 说明 | 返回值 |
|------|------|--------|
| `addWidget(widget)` | 添加组件，首次显示前可多次调用 | XWidget |
| `addLayout(layout)` | 添加布局，首次显示前可多次调用 | XWidget |
| `set_title(title)` | 设置标题，传空字符串可清空 | XWidget |
| `set_logo(icon)` | 设置图标，支持路径、IconName、图标名或 QIcon；传 None 清除 | XWidget |
| `set_content_background(value)` | 设置内容区背景，不影响标题栏 | XWidget |
| `content_background()` | 读取内容区背景设置 | str / None |
| `hide_title_bar()` | 隐藏标题栏 | XWidget |
| `hide_minimize_button()` | 隐藏最小化按钮 | XWidget |
| `hide_maximize_button()` | 隐藏最大化按钮 | XWidget |
| `hide_theme_button()` | 隐藏主题按钮 | XWidget |
| `add_title_bar_widget(widget)` | 向标题栏中间区域添加组件 | XWidget |
| `stop_show_animation()` | 立即结束唤起动画并恢复目标位置 | None |
| `is_show_animating()` | 是否正在播放唤起动画 | bool |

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

# 内容区背景（不影响标题栏）
window.set_content_background("surface")
window.set_content_background("canvas")
window.set_content_background(None)

# 向标题栏添加搜索框等自定义控件
window.add_title_bar_widget(XLineEdit())
```

## 平台差异

- Windows：保留 Win32 无边框实现，同时保留 `WS_CAPTION` 以启用系统最小化、最大化、恢复和双击标题栏过渡动画；通过 `WM_NCCALCSIZE` 隐藏原生标题栏，并支持边缘缩放、标题栏拖拽和 Windows 11 Snap Layouts。
- Windows 最大化时会按当前显示器工作区修正客户区，避免内容溢出或遮挡任务栏。
- Linux / macOS：使用系统原生窗口边框，并自动隐藏自定义标题栏，以保证缩放、移动和窗口管理器行为正常。

## 唤起动画

- 首次显示：使用 `first_show_fade` 控制的 150ms 内容淡入（不修改窗口透明度，避免原生窗口闪现）
- 隐藏后再次显示：`windowOpacity 0→1` + 从下方 `show_offset` 上浮到目标位置，时长 `show_duration`
- 外部播放窗口尺寸动画前，可调用 `stop_show_animation()` 避免与位置动画冲突
- 最小化/恢复同样按“再次显示”处理

```python
window = XWidget(
    title="主窗口",
    show_animation=True,
    show_duration=220,
    show_offset=8,
    first_show_fade=False,
    auto_size_on_first_show=False,
)
```

## 内容挂载

- 在窗口首次显示前调用 `addWidget()` / `addLayout()` 不会互相覆盖，所有内容会在首次显示时一次性挂载。
- 首次显示前会预挂载内容、计算尺寸并居中，避免先显示空白窗口。
- 首次显示期间临时关闭 DWM 非客户区渲染，首帧绘制后恢复，避免 Windows 原生标题栏闪现。
- 首次显示时窗口会执行一次 150ms 的内容淡入，不再有 100ms 的空窗等待。

## 标题栏交互

- 标题和 logo 默认允许拖动窗口。
- 主题按钮图标会跟随外部 `theme_manager.set_theme()` 同步 MOON/SUN。
- 图标 logo 建议使用 `IconName` / 图标名，主题切换时会自动重建；外部 QIcon/路径为静态资源。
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

## 背景覆盖

`XWidget` 使用内容区专用 API，不影响标题栏：

```python
window = XWidget(content_background="surface")
window.set_content_background("canvas")
window.set_content_background("transparent")
window.set_content_background("#RRGGBB")
window.set_content_background(None)
window.content_background()
```

背景模式会跟随明暗主题切换；自定义颜色只在当前实例生效。

## 主题与图标

主题切换按钮会跟随外部 `theme_manager.set_theme()` 同步 MOON/SUN。logo 建议使用 `IconName` / 图标名；主题切换时会自动重建，外部 QIcon 或文件路径保持静态。

