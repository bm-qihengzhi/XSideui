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
| `empty_text` | str | `tr("Empty Data")` | 空数据提示文字，支持 i18n 翻译键 |
| `parent` | QWidget | None | 父组件 |

## 方法

| 方法 | 说明 | 返回值 |
|------|------|--------|
| `set_show_border(show)` | 动态设置是否显示外边框 | self |
| `set_empty_text(text)` | 设置空数据提示文字 | self |
| `empty_text()` | 获取空数据提示文字 | str |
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

# 自定义空状态文字（列表为空时显示）
empty_list = XListWidget(empty_text="暂无数据")
empty_list.set_empty_text("没有更多内容")
```

## 特性

- ✅ 自动适配主题切换
- ✅ 悬浮效果（鼠标悬浮时项目背景变化）
- ✅ 选中效果（项目选中时背景高亮）
- ✅ 自定义滚动条样式（极细风格）
- ✅ 默认单选模式
- ✅ 支持像素级滚动
- ✅ 可选边框（默认显示，可通过 `show_border=False` 或 `set_show_border(False)` 关闭）
- ✅ 空数据提示（图标 + 文字，列表为空时自动显示）
