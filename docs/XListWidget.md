# XListWidget

列表组件，继承自 QListWidget，支持明暗主题切换。

## 示例

![XListWidget示例](./images/xlistwidget.png "XListWidget示例")

## 导入

```python
from xsideui import XListWidget
```

## 参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `show_border` | bool | True | 是否显示组件外边框。嵌入 XCard、XCollapse 等容器时建议设为 False |
| `empty_text` | str | `tr("Empty Data")` | 空数据主提示文字，支持 i18n 翻译键 |
| `empty_subtext` | str | "" | 空数据副提示文字 |
| `empty_icon` | IconName / str / QIcon / QPixmap / QImage / bytes | `IconName.EMOTION_HAPPY` | 空状态图标；传 None 隐藏 |
| `empty_icon_size` | int | 32 | 空状态图标尺寸 |
| `parent` | QWidget | None | 父组件 |
| `background` | str / None | None | 实例背景覆盖 |

## 方法

| 方法 | 说明 | 返回值 |
|------|------|--------|
| `set_show_border(show)` | 动态设置是否显示外边框 | self |
| `set_empty_text(text)` | 设置空数据主提示文字 | self |
| `set_empty_subtext(text)` | 设置空数据副提示文字 | self |
| `set_empty_texts(text, subtext)` | 同时设置两行空数据文字 | self |
| `set_empty_icon(icon, size=None)` | 设置空状态图标，传 None 隐藏 | self |
| `empty_text()` | 获取空数据主提示文字 | str |
| `empty_subtext()` | 获取空数据副提示文字 | str |
| `empty_icon()` | 获取空状态图标配置 | object |
| `addItems(items)` | 添加多个项目 | None |
| `addItem(item)` | 添加单个项目 | None |
| `currentItem()` | 获取当前选中的项目 | QListWidgetItem |
| `currentRow()` | 获取当前选中项目的行号 | int |

## 信号

| 信号 | 说明 |
|------|------|
| `itemClicked(item)` | 项目被点击时发出 |
| `itemSelectionChanged()` | 项目选择改变时发出 |

## 示例

```python
# 基础用法
list_widget = XListWidget()
list_widget.addItems(["项目 1", "项目 2", "项目 3"])

# 添加单个项目
list_widget.addItem("新项目")

# 监听项目点击
list_widget.itemClicked.connect(lambda item: print(f"点击: {item.text()}"))

# 监听选择变化
list_widget.itemSelectionChanged.connect(lambda: print(f"选择改变"))

# 获取当前选中项目
current_item = list_widget.currentItem()
if current_item:
    print(f"当前选中: {current_item.text()}")

# 获取当前选中行号
current_row = list_widget.currentRow()
print(f"当前行号: {current_row}")

# 自定义两行空状态文字和图标
empty_list = XListWidget(
    empty_text="暂无数据",
    empty_subtext="请添加第一条记录",
    empty_icon=IconName.EMOTION_HAPPY,
    empty_icon_size=32,
)
empty_list.set_empty_texts("没有更多内容", "稍后再试")
empty_list.set_empty_icon(IconName.SEARCH)
empty_list.set_empty_icon(None)  # 隐藏图标
```

## 特性

- ✅ 自动适配主题切换
- ✅ 悬浮效果（鼠标悬浮时项目背景变化）
- ✅ 选中效果（项目选中时背景高亮）
- ✅ 自定义滚动条样式（极细风格）
- ✅ 默认单选模式
- ✅ 支持像素级滚动
- ✅ 可选边框（默认显示，可通过 `show_border=False` 或 `set_show_border(False)` 关闭）
- ✅ 空数据提示（可配置图标 + 两行居中文字，列表为空时自动显示）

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

`item.setIcon(XIcon.get(..., size=16).icon())` 使用 live QIcon，会跟随主题切换；外部普通 `QIcon` / `QPixmap` 保持静态。空状态图标会在主题和屏幕 DPR 变化时重新生成。

