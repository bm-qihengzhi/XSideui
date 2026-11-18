# XDialog

无边框 Dialog 窗口容器组件，支持拖拽移动、调整大小和阴影效果。
该组件不建议作为主窗口使用，建议作为模态窗口使用。

## 示例

> 截图待补充。

## 导入

```python
from xsideui import XDialog
```

## 参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `title` | str | "XDialog" | 窗口标题 |
| `logo` | str / IconName / QIcon | None | 窗口图标；为 None 时不显示标题栏图标，也不设置窗口图标 |
| `show_close` | bool | True | 是否显示关闭按钮 |
| `parent` | QWidget | None | 父组件 |
| `background` | str / None | None | 实例背景覆盖 |

## 方法

| 方法 | 说明 | 返回值 |
|------|------|--------|
| `addWidget(widget)` | 添加组件到内容区域 | self |
| `addLayout(layout)` | 添加布局到内容区域 | self |
| `set_title(title)` | 设置窗口标题 | self |
| `set_logo(icon)` | 设置窗口图标，支持路径、IconName、图标名或 QIcon；传 None 清除 | self |
| `hide_title_bar()` | 隐藏标题栏 | self |
| `hide_minimize_button()` | 隐藏最小化按钮 | self |
| `hide_maximize_button()` | 隐藏最大化按钮 | self |
| `hide_theme_button()` | 隐藏主题切换按钮 | self |
| `resize_content(width, height)` | 按可见内容尺寸调整窗口（自动加阴影边距） | None |
| `set_content_minimum_size(width, height)` | 按可见内容尺寸设置最小尺寸 | None |
| `content_size()` | 可见内容区尺寸 | QSize |
| `content_rect()` | 可见内容区矩形（窗口本地坐标） | QRect |
| `content_global_rect()` | 可见内容区矩形（全局坐标） | QRect |

## 示例

```python
# 基础使用
dialog = XDialog(title="设置", parent=parent)
dialog.addWidget(XLabel("这是对话框内容"))
dialog.exec_()

# 带图标的对话框
from xsideui import XIcon, IconName
dialog = XDialog(
    title="系统设置",
    logo=XIcon.get(IconName.SETTING, size=20, color="primary").icon(),
    parent=parent
)
dialog.addWidget(XLabel("设置内容"))
dialog.exec_()

# 链式调用
dialog = (XDialog(title="用户信息", parent=parent)
    .addWidget(XLabel("姓名：张三"))
    .addWidget(XLabel("年龄：25"))
    .addWidget(XPushButton("确定")))

# 添加自定义布局
from PySide2.QtWidgets import QFormLayout

form_layout = QFormLayout()
form_layout.addRow("姓名：", XLineEdit(placeholder="请输入姓名"))
form_layout.addRow("邮箱：", XLineEdit(placeholder="请输入邮箱"))
form_layout.addRow("电话：", XLineEdit(placeholder="请输入电话"))

dialog = XDialog(title="填写信息", parent=parent)
dialog.addLayout(form_layout)
dialog.exec_()

# 隐藏标题栏按钮
dialog = XDialog(title="提示", show_close=False, parent=parent)
dialog.addWidget(XLabel("这是一个没有关闭按钮的对话框"))
dialog.hide_title_bar()
dialog.exec_()

# 组合使用多个组件
dialog = XDialog(title="登录", parent=parent)

content_widget = QWidget()
content_layout = QVBoxLayout(content_widget)

username_input = XLineEdit(placeholder="请输入用户名")
password_input = XLineEdit(placeholder="请输入密码", echo_mode=2)
login_button = XPushButton("登录")

content_layout.addWidget(username_input)
content_layout.addWidget(password_input)
content_layout.addWidget(login_button)

dialog.addWidget(content_widget)
dialog.exec_()

# 获取用户输入
dialog = XDialog(title="登录", parent=parent)

username_input = XLineEdit(placeholder="请输入用户名")
password_input = XLineEdit(placeholder="请输入密码", echo_mode=2)
login_button = XPushButton("登录")

dialog.addWidget(username_input)
dialog.addWidget(password_input)
dialog.addWidget(login_button)

if dialog.exec_() == QDialog.Accepted:
    print(f"用户名: {username_input.text()}")
    print(f"密码: {password_input.text()}")
```

## 特性

- ✅ 无边框设计，现代化外观
- ✅ 支持拖拽移动窗口
- ✅ 支持调整窗口大小
- ✅ 优雅的阴影效果
- ✅ 标题栏支持图标和标题
- ✅ 自动居中显示
- ✅ 支持链式调用
- ✅ 灵活的内容区域
- ✅ 可隐藏标题栏按钮
- ✅ 兼容 PySide2 和 PySide6

## 尺寸语义

- `SHADOW_MARGIN = 18`，可通过 `XDialog.SHADOW_MARGIN` 读取
- `resize(w, h)`、`setMinimumSize(w, h)` 都包含阴影边距，可见内容区会比外框小 36px
- 需要固定**内容尺寸**时，使用 `resize_content(w, h)` / `set_content_minimum_size(w, h)`
- 贴父窗口、右下角或屏幕边缘定位时，使用 `content_global_rect()` 计算可见边缘

```python
dialog.resize_content(360, 260)          # 可见内容 360x260
rect = dialog.content_global_rect()      # 可见区域全局坐标
dialog.move(rect.x(), rect.y())           # 用外框坐标移动
```

## 注意事项

1. **窗口拖拽**：按住标题栏可以拖拽移动窗口
2. **调整大小**：窗口四角可以调整窗口大小
3. **居中显示**：窗口会自动在父组件中居中显示，并限制在当前屏幕可用区域内
4. **阴影优化**：调整窗口大小时会暂时移除阴影效果以提高性能
5. **关闭按钮**：默认显示关闭按钮，可通过 `show_close=False` 隐藏
6. **最小化/最大化/主题按钮**：XDialog 默认不显示这些按钮，对应的 `hide_*` 方法仅保留兼容接口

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

标题栏和窗口 logo 在传入 `IconName` / 图标名时会随主题刷新；外部 QIcon 或文件路径保持静态。对话框标题栏透明，继承 `bg.surface`。

