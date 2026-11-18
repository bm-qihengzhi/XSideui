# XNavSimple

简单高效的导航栏组件，支持主题切换、图标缓存、悬停提示等功能。

## 示例
![XNavSimple示例](./images/xnavsimple.png "XNavSimple示例")


## 导入

```python
from xsideui import XNavSimple
from xsideui.icon import IconName
```

## 参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `icon_size` | int | 18 | 导航项图标尺寸（像素） |
| `parent` | QWidget | None | 父组件 |

## 位置

| 位置 | 字符串值 | 说明 |
|------|----------|------|
| 顶部 | "top" | 主要导航区域 |
| 底部 | "bottom" | 辅助功能区域 |

## 宽度

- 默认导轨宽度 `XNavSimple.DEFAULT_RAIL_WIDTH`（48px），可通过 `setFixedWidth()` 调整，运行时用 `rail_width()` 读取。
- item 横向填满导轨内容区；hover / selected 绘制为居中的方形 tile：
  `tile = min(item 宽度, max(40, icon_size + 8))`。
- 调整 `icon_size` 不会把 hover 拉成长条；`set_icon_size(size)` 只在图标放不下时加宽导轨，并保持 tile 为正方形。
- 导轨变宽时 tile 居中，不会被拉扁；导轨变窄时 tile 同步缩小，图标保持居中。
- 无文字时悬停约 300ms 显示主题化 tooltip，120ms 淡入、80ms 淡出，并自动避让屏幕边缘。
- 标题栏默认高度为 36px。需要左上角对齐时，请将导航栏宽度设为 36（或标题栏实际高度），不要修改标题栏高度，以免影响标题栏内部控件布局。

## 方法

| 方法 | 说明 | 返回值 |
|------|------|--------|
| `add_item(item_id, icon_name, text, position)` | 添加导航项 | self（支持链式调用） |
| `set_current_item(item_id)` | 设置当前选中项 | None |
| `current_item()` | 获取当前选中项 ID | str 或 None |
| `set_icon_size(size)` | 更新图标尺寸，必要时加宽导轨以保持方形 tile | self |

## 信号

| 信号 | 参数 | 说明 |
|------|------|------|
| `changed` | item_id (str) | 导航项切换时发送 |

## 示例

```python
# 基础用法
navbar = XNavSimple()
navbar.add_item("home", icon_name=IconName.HOME_FILLED, text="首页")
navbar.add_item("settings", icon_name="settings", text="设置", position="bottom")

# 监听切换事件
navbar.changed.connect(lambda item_id: print(f"切换到: {item_id}"))

# 链式调用
navbar = XNavSimple()
navbar.add_item("home", icon_name=IconName.HOME_FILLED, text="首页") \
       .add_item("dashboard", icon_name="dashboard", text="仪表盘") \
       .add_item("settings", icon_name="settings", text="设置", position="bottom")

# 页面切换
from PySide2.QtWidgets import QStackedWidget

navbar = XNavSimple()
stacked_widget = QStackedWidget()

# 创建页面
home_page = QWidget()
dashboard_page = QWidget()
settings_page = QWidget()

stacked_widget.addWidget(home_page)
stacked_widget.addWidget(dashboard_page)
stacked_widget.addWidget(settings_page)

# 添加导航项
navbar.add_item("home", icon_name=IconName.HOME_FILLED, text="首页")
navbar.add_item("dashboard", icon_name="dashboard", text="仪表盘")
navbar.add_item("settings", icon_name="settings", text="设置", position="bottom")

# 页面映射
page_map = {"home": 0, "dashboard": 1, "settings": 2}

# 监听切换事件
def on_nav_changed(item_id):
    if item_id in page_map:
        stacked_widget.setCurrentIndex(page_map[item_id])

navbar.changed.connect(on_nav_changed)

# 设置默认选中
navbar.set_current_item("home")

# 自定义图标尺寸
navbar = XNavSimple(icon_size=28)
navbar.add_item("home", icon_name="home", text="首页")
navbar.add_item("dashboard", icon_name="dashboard", text="仪表盘")

# 修改导航栏宽度
navbar.setFixedWidth(60)

# 禁用某个导航项
item = navbar._items["settings"]
item.setEnabled(False)

# 隐藏某个导航项
item = navbar._items["settings"]
item.setVisible(False)
```

## 特性

- ✅ 主题适配（自动适配深色/浅色主题）
- ✅ 图标缓存（高效缓存，提升性能）
- ✅ 悬停提示（主题化 tooltip，淡入淡出，自动避让屏幕边缘）
- ✅ 平滑悬停（120ms 背景/图标颜色过渡）
- ✅ 选中指示（左侧指示条 + 平滑选中过渡）
- ✅ 上下布局（支持顶部和底部两个区域）
- ✅ 链式调用（支持流畅的 API 调用）
