# XMessageBox

消息框组件，支持明暗切换，自定义组件和回调函数。

## 示例

![XMessageBox示例](./images/XMessageBox.png "XMessageBox示例")

## 导入

```python
from xsideui import XMessageBox
```

## 构造函数

```python
XMessageBox(
    title="提示",
    text="",
    icon: IconName = None,
    color: XColor = XColor.SECONDARY,
    parent=None,
    background=None,
)
```

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `title` | str | "提示" | 消息框标题 |
| `text` | str | "" | 消息文本 |
| `icon` | IconName / None | None | 标题栏/窗口图标；None 不显示 |
| `color` | XColor / str | XColor.SECONDARY | 图标语义色 |
| `parent` | QWidget | None | 父组件 |
| `background` | str / None | None | 背景覆盖，继承 XDialog API |

消息框默认隐藏最小化、最大化和主题切换按钮。

## 静态方法

### `information(parent, title, text, widget=None, layout=None, on_confirm=None)`

显示信息提示框。

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `parent` | QWidget | None | 父组件 |
| `title` | str | - | 消息框标题 |
| `text` | str | - | 消息文本内容 |
| `widget` | QWidget | None | 自定义组件 |
| `layout` | QLayout | None | 自定义布局 |
| `on_confirm` | callable | None | 确定按钮回调函数 |

### `ask(parent, title, text, widget=None, layout=None, on_confirm=None) -> bool`

显示询问对话框。

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `parent` | QWidget | None | 父组件 |
| `title` | str | - | 消息框标题 |
| `text` | str | - | 消息文本内容 |
| `widget` | QWidget | None | 自定义组件 |
| `layout` | QLayout | None | 自定义布局 |
| `on_confirm` | callable | None | 确定按钮回调函数 |

**返回值：** `True` 表示确定，`False` 表示取消

## 实例方法

| 方法 | 说明 | 返回值 |
|------|------|--------|
| `add_custom_widget(widget)` | 添加自定义组件 | self |
| `add_custom_layout(layout)` | 添加自定义布局 | self |
| `set_on_confirm(callback)` | 设置确定按钮的回调函数 | self |

## 示例

```python
# 信息提示框
XMessageBox.information(parent, "操作成功", "您的操作已成功完成！")

# 询问对话框
result = XMessageBox.ask(parent, "删除确认", "确定要删除此项目吗？")
if result:
    print("用户确认删除")

# 带输入框的消息框
input_field = XLineEdit(placeholder="请输入内容...")

def on_confirm(msg_box):
    print(f"用户输入: {input_field.text()}")

XMessageBox.information(
    parent,
    "输入信息",
    "请输入信息：",
    widget=input_field,
    on_confirm=on_confirm
)

# 带开关组件的消息框
switch = XSwitch()
switch.setChecked(True)

def on_confirm(msg_box):
    print(f"开关状态: {switch.isChecked()}")

XMessageBox.information(
    parent,
    "开关设置",
    "请设置开关状态：",
    widget=switch,
    on_confirm=on_confirm
)

# 带表单布局的消息框
from PySide2.QtWidgets import QFormLayout

form_layout = QFormLayout()
name_input = XLineEdit(placeholder="请输入姓名...")
email_input = XLineEdit(placeholder="请输入邮箱...")

form_layout.addRow("姓名：", name_input)
form_layout.addRow("邮箱：", email_input)

def on_confirm(msg_box):
    print(f"姓名: {name_input.text()}, 邮箱: {email_input.text()}")

XMessageBox.information(
    parent,
    "填写信息",
    "请填写以下信息：",
    layout=form_layout,
    on_confirm=on_confirm
)

# 使用实例方法
msg_box = XMessageBox("标题", "内容", parent=parent)
msg_box.add_custom_widget(XLineEdit()).add_custom_widget(XSwitch())
msg_box.exec_()
```

## 特性

- ✅ 信息提示框和询问对话框
- ✅ 支持自定义组件和布局
- ✅ 支持回调函数获取表单数据
- ✅ 文本可选择，方便复制
- ✅ 自动换行显示长文本
- ✅ 自动适配主题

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

`icon + color` 使用 `IconName + XColor` 语义 token，主题切换后自动更新；外部 QIcon 保持静态。

