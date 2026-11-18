# XListView

基于 Qt Model/View 的富内容列表视图，支持单行、双行、三行布局，以及图标、徽章、尾部图标、自定义行高和空状态。

## 导入

```python
from xsideui import (
    XListView, XListItemRole, XListBadge,
    XIcon, IconName, XColor,
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QStandardItemModel, QStandardItem
from PySide6.QtWidgets import QAbstractItemView
```

## 构造参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `show_border` | bool | True | 是否显示外边框 |
| `selection_mode` | SelectionMode | SingleSelection | 选择模式 |
| `drag_enabled` | bool | False | 是否允许拖拽 |
| `show_alternating_colors` | bool | False | 是否显示交替行色 |
| `parent` | QWidget | None | 父组件 |
| `background` | str / None | None | 实例背景覆盖 |
| `row_height` | int / dict / tuple | None | 行高；None 使用 48/64/80 自动策略 |
| `empty_text` | str | 内置翻译 | 空状态主文字 |
| `empty_subtext` | str | "" | 空状态副文字 |
| `empty_icon` | IconName / str / QIcon / QPixmap / None | `IconName.EMOTION_HAPPY` | 空状态图标 |
| `empty_icon_size` | int | 32 | 空状态图标尺寸 |
| `separator_visible` | bool | False | 是否显示行间分隔线 |

## 富内容角色

标题仍使用 `Qt.DisplayRole`，图标使用 `Qt.DecorationRole`。

```python
XListItemRole.SUBTITLE       # 第二行副标题
XListItemRole.DESCRIPTION    # 第三行描述 / 路径 / 摘要
XListItemRole.BADGES         # 右侧徽章列表
XListItemRole.TRAILING_ICON  # 右侧尾部图标，例如置顶图钉
```

角色从 `Qt.UserRole + 1000` 开始，不使用 `Qt.UserRole`，不会影响业务存放在 `Qt.UserRole` 的 SearchItem 等数据。

### 徽章

```python
from xsideui import XListBadge, XColor

badges = [
    XListBadge("脚本", XColor.PRIMARY),
    XListBadge("已更新", "#13c2c2"),
]
item.setData(badges, XListItemRole.BADGES)
```

徽章支持 `XColor` 和十六进制颜色，自动生成浅色底和同色文字；多个徽章从右向左排列。

### 图标

`Qt.DecorationRole` 支持 `QIcon`、`QPixmap` 和 `IconName`：

```python
item.setIcon(XIcon.get(IconName.FILE, size=20).icon())
item.setData(IconName.PIN, XListItemRole.TRAILING_ICON)
```

`IconName` 默认使用 `TEXT_PRIMARY`，选中态使用 `PRIMARY`；尾部辅助图标默认使用 `TEXT_SECONDARY`。`XIcon.icon()` 返回 live QIcon，会跟随主题；外部普通 `QIcon` / `QPixmap` 保留原始颜色。

## 行高

默认行高：

- 单行：48
- 双行（有 SUBTITLE）：64
- 三行（有 DESCRIPTION）：80

优先使用 `Qt.SizeHintRole`：

```python
item.setData(QSize(0, 96), Qt.SizeHintRole)
```

也可以通过视图统一设置：

```python
list_view.set_row_height(56)
list_view.set_row_heights(single=52, subtitle=70, description=88)
list_view.row_height()
list_view.row_heights()
```

`setUniformItemSizes(False)` 已自动启用，不同行高可以混排。

## 空状态

```python
list_view.set_empty_text("没有匹配结果")
list_view.set_empty_subtext("请换个关键词或检查筛选条件")
list_view.set_empty_icon(IconName.SEARCH)
```

也可以在构造时传入空状态配置。空状态会在无 model 或 `rowCount() == 0` 时自动显示。

## 方法

| 方法 | 说明 | 返回值 |
|------|------|--------|
| `set_separator_visible(visible)` | 显示/隐藏行间分隔线 | self |
| `separator_visible()` | 获取分隔线状态 | bool |
| `set_row_height(height)` | 设置所有行固定行高 | self |
| `set_row_heights(single, subtitle, description)` | 按行类型设置行高 | self |
| `row_height()` | 获取单行行高 | int |
| `row_heights()` | 获取全部行高配置 | dict |
| `set_empty_text(text)` | 设置空状态主文字 | self |
| `set_empty_subtext(text)` | 设置空状态副文字 | self |
| `set_empty_texts(text, subtext)` | 同时设置两行空状态文字 | self |
| `set_empty_icon(icon, size=None)` | 设置空状态图标，None 隐藏 | self |
| `set_empty_icon_size(size)` | 设置空状态图标尺寸 | self |
| `empty_text()` / `empty_subtext()` / `empty_icon()` | 获取空状态配置 | str / object |
| `set_show_border(show)` | 设置边框 | self |
| `show_border()` | 获取边框状态 | bool |
| `set_selection_mode(mode)` | 设置选择模式 | self |
| `selection_mode()` | 获取选择模式 | SelectionMode |
| `set_alternating_row_colors(enabled)` | 设置交替行色 | self |
| `is_alternating_row_colors()` | 获取交替行色状态 | bool |
| `set_drag_enabled(enabled)` | 设置拖拽 | self |
| `is_drag_enabled()` | 获取拖拽状态 | bool |
| `set_icon_size(width, height=None)` | 设置图标尺寸 | self |
| `set_item_spacing(spacing)` | 设置项目间距 | self |
| `set_grid_size(width, height=None)` | 设置网格尺寸 | self |
| `clear_selection()` | 清除选择 | self |
| `select_all()` | 全选 | self |

## 完整示例

```python
from xsideui import (
    XListView, XListItemRole, XListBadge,
    XIcon, IconName, XColor,
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QStandardItemModel, QStandardItem

list_view = XListView(
    row_height=None,
    separator_visible=True,
    empty_text="没有匹配结果",
    empty_subtext="请换个关键词",
    empty_icon=IconName.SEARCH,
)

model = QStandardItemModel()

def add_item(title, subtitle=None, description=None, badges=None,
             trailing_icon=None, row_height=None):
    item = QStandardItem(title)
    item.setEditable(False)
    item.setIcon(XIcon.get(IconName.FILE, size=20).icon())

    if subtitle:
        item.setData(subtitle, XListItemRole.SUBTITLE)
    if description:
        item.setData(description, XListItemRole.DESCRIPTION)
    if badges:
        item.setData(badges, XListItemRole.BADGES)
    if trailing_icon:
        item.setData(trailing_icon, XListItemRole.TRAILING_ICON)
    if row_height:
        item.setData(QSize(0, row_height), Qt.SizeHintRole)

    model.appendRow(item)

add_item(
    "快速打开",
    subtitle="脚本文档",
    badges=[
        XListBadge("脚本", XColor.PRIMARY),
        XListBadge("已更新", "#13c2c2"),
    ],
    trailing_icon=IconName.PIN,
)

add_item(
    "项目说明",
    subtitle="文档",
    description="docs/项目说明.md",
    row_height=96,
)

list_view.setModel(model)
list_view.set_row_heights(single=48, subtitle=64, description=80)
```

## 与 XListWidget 的关系

`XListView` 和 `XListWidget` 共用 `utils/item_paint.py` 的绘制逻辑。`XListWidget` 现有单行列表默认保持 44px 行高；`XListView` 默认使用 48/64/80，并支持 `Qt.SizeHintRole` 和视图级行高配置。

## 背景覆盖

构造函数支持 `background=None`，也可以实例级修改：

```python
widget.set_background("surface")      # 默认表面
widget.set_background("canvas")       # 画布
widget.set_background("transparent")  # 透明，继承父级
widget.set_background("#RRGGBB")      # 自定义颜色
widget.set_background(None)           # 恢复默认
widget.background()                   # 读取当前设置
```

背景模式会跟随明暗主题切换；自定义颜色只在当前实例生效。

## 主题与图标

`Qt.DecorationRole` / `XListItemRole.TRAILING_ICON` 支持 `QIcon`、`QPixmap`、`IconName`、图标名字符串和 `QImage`。`XIcon.icon()` 返回 live QIcon，会跟随主题；外部普通 `QIcon` / `QPixmap` 保持静态。空状态图标会在主题和屏幕 DPR 变化时重新生成。

