# XMenu

圆角菜单组件，支持主题适配和图标集成。

## 示例

![XMenu示例](./images/XMenu.png "XMenu示例")

## 导入

```python
from xsideui import XMenu
```

## 参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `title` | str | "" | 菜单标题 |
| `parent` | QWidget | None | 父组件 |
| `background` | str / None | None | 实例背景覆盖 |

## 方法

| 方法 | 说明 | 返回值 |
|------|------|--------|
| `add_action(text, icon, triggered, shortcut)` | 便捷添加菜单项；`icon` 支持 `XIcon`、`QIcon`、路径 | QAction |
| `add_submenu(title, icon)` | 便捷添加子菜单；`icon` 支持 `XIcon`、`QIcon`、路径 | XMenu |
| `exec_at_widget(widget, offset)` | 在指定控件下方显示菜单 | QAction |
| `addSeparator()` | 添加分隔符 | QAction |
| `addMenu(menu)` | 添加子菜单 | QAction |

## 示例

```python
# 基础用法
menu = XMenu("菜单", parent)
action1 = menu.add_action("新建")
action1.triggered.connect(lambda: print("新建"))

menu.addSeparator()

action2 = menu.add_action("保存")
action2.triggered.connect(lambda: print("保存"))

# 在按钮下方显示
menu.exec_at_widget(button)

# 带图标的菜单项（推荐直接传 XIcon，主题切换会自动更新图标颜色）
from xsideui import IconName, XColor, XIcon

action = menu.add_action(
    "保存",
    icon=XIcon.get(IconName.SAVE, size=16, color=XColor.SUCCESS),
)
```

`XIcon.icon()` 返回的 QIcon 是 live 的，会跟随主题切换；外部传入的普通 `QIcon` 或文件路径仍是静态资源。

```python
# 添加子菜单
submenu = menu.add_submenu("打开最近")
submenu.add_action("文件1.txt")
submenu.add_action("文件2.txt")

# 禁用菜单项
action = menu.add_action("删除")
action.setEnabled(False)

# 设置快捷键
action = menu.add_action("保存", shortcut="Ctrl+S")
```

## 特性

- ✅ 圆角设计
- ✅ 主题适配（自动适配深色/浅色主题）
- ✅ 图标支持（推荐传入 `XIcon`，跟随明暗主题自动切换颜色）
- ✅ 分隔符（支持菜单项分组）
- ✅ 禁用状态（支持禁用菜单项）
- ✅ 悬停效果（菜单项悬停高亮）
- ✅ 子菜单（支持多级菜单）
- ✅ 快捷键（支持设置菜单项快捷键）
- ✅ 屏幕边界检查（自动调整位置避免超出屏幕）
- ✅ 便捷方法（add_action、add_submenu、exec_at_widget）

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

