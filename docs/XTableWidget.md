# XTableWidget

表格组件，提供丰富的样式定制和主题支持功能。
## 示例
![XTableWidget示例](./images/XTableWidget.png "XTableWidget示例")

## 导入
```python
from xsideui import XTableWidget
```

## 参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `headers` | list | None | 表头列表 |
| `column_widths` | list | None | 列宽列表，-1 表示自动拉伸 |
| `alignment` | Qt.Alignment | Qt.AlignLeft \| Qt.AlignVCenter | 对齐方式 |
| `style` | Style 或 str | Style.DEFAULT | 表格样式类型 |
| `row_height` | int | 48 | 行高（像素） |
| `parent` | QWidget | None | 父组件 |
| `row_hover` | bool | False | 兼容参数，等价于 `hover_mode="row"` |
| `select_mode` | str | "row" | 选中粒度：`"row"` 整行 / `"cell"` 单元格 |
| `hover_mode` | str | "none" | 悬停粒度：`"none"` / `"row"` 整行 / `"cell"` 单元格 |
| `background` | str / None | None | 实例背景覆盖：surface / canvas / transparent / #RRGGBB |

## 样式

| 样式 | 枚举值 | 字符串值 | 斑马纹 | 适用场景 |
|------|--------|----------|--------|---------|
| 默认样式 | Style.DEFAULT | "default" | 否 | 简洁表格、数据量较少 |
| 斑马纹样式 | Style.STRIPED | "striped" | 是 | 数据量较多、需要区分行 |

## 方法

| 方法 | 说明 | 返回值 |
|------|------|--------|
| `set_headers(headers)` | 设置表头 | XTableWidget |
| `set_column_widths(widths)` | 设置列宽度 | XTableWidget |
| `set_alignment(alignment)` | 设置表格内容对齐方式 | XTableWidget |
| `set_style_type(style)` | 设置表格样式类型 | XTableWidget |
| `set_row_height(height)` | 设置行高 | XTableWidget |
| `set_select_mode(mode)` | 切换 "row" / "cell" 选中粒度（会清空当前选中） | XTableWidget |
| `set_hover_mode(mode)` | 切换 "row" / "cell" / "none" 悬停粒度 | XTableWidget |

## 选中与悬停

默认是整行选中 + 无 hover。需要鼠标反馈或单元格粒度时显式配置：

```python
# 整行 hover + 整行选中（推荐）
table = XTableWidget(select_mode="row", hover_mode="row")

# 单元格 hover + 单元格选中
table = XTableWidget(select_mode="cell", hover_mode="cell")

# 运行期切换
table.set_hover_mode("cell")
table.set_select_mode("cell")
```

- 斑马纹使用 `fill.row_alternate`，hover 使用 `fill.row_hover`，选中行/选中格使用 `fill.row_selected`，三档依次加深；选中行/选中格不会再叠一层 hover。
- 整行模式下底色由 delegate 一次铺满整行（含最后一列右侧留白），不会出现逐格拼接的竖缝。

## 示例

```python
# 基础表格
table = XTableWidget()
table.set_headers(["姓名", "年龄", "职位", "部门"])
table.set_column_widths([100, 80, 120, -1])

# 斑马纹样式
table = XTableWidget(style=XTableWidget.Style.STRIPED)
table.set_headers(["姓名", "年龄", "职位", "部门"])

# 添加数据
from PySide2.QtWidgets import QTableWidgetItem
table.setRowCount(3)
table.setItem(0, 0, QTableWidgetItem("张三"))
table.setItem(0, 1, QTableWidgetItem("28"))
table.setItem(0, 2, QTableWidgetItem("软件工程师"))
table.setItem(0, 3, QTableWidgetItem("研发部"))

# 链式调用
table = XTableWidget() \
    .set_headers(["姓名", "年龄"]) \
    .set_column_widths([100, 80]) \
    .set_style_type(XTableWidget.Style.STRIPED) \
    .set_alignment(Qt.AlignCenter) \
    .set_row_height(50)

# 自定义对齐方式
from PySide2.QtCore import Qt
table.set_alignment(Qt.AlignCenter)

# 设置行高
table.set_row_height(50)
```

## 特性

- ✅ 预设样式：默认样式和斑马纹样式
- ✅ 自定义样式：支持自定义行高、对齐方式等属性
- ✅ 主题适配：自动适配主题切换，支持明暗主题
- ✅ 空状态显示：内置空状态提示，提升用户体验
- ✅ 灵活布局：支持自定义列宽，支持自动拉伸
- ✅ 行选择模式：默认行选择模式，适合大多数场景
- ✅ 整行 hover：鼠标经过时整行高亮，选中行不会重复叠加
- ✅ 像素级滚动：精确控制滚动行为
- ✅ 无网格线：简洁的视觉设计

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

`QTableWidgetItem.setIcon(XIcon.get(..., size=16).icon())` 使用 live QIcon，会跟随主题切换；外部普通 `QIcon` / `QPixmap` 保持静态。内置空状态图标会在主题和屏幕 DPR 变化时重新生成。

