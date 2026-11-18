# XGroupBox

分组框组件，支持自定义标题，自动适配主题切换。

## 示例

> 截图待补充。

## 导入

```python
from xsideui import XGroupBox
```

## 参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `title` | str | "" | 分组标题 |
| `parent` | QWidget | None | 父组件 |
| `background` | str / None | None | 实例背景覆盖 |

## 方法

| 方法 | 说明 | 返回值 |
|------|------|--------|
| `setTitle(title)` | 设置分组标题 | None |
| `setEnabled(enabled)` | 设置启用/禁用状态 | None |

## 示例

```python
# 基础用法
group = XGroupBox(title="用户设置")

# 添加内容
from PySide2.QtWidgets import QVBoxLayout, QLabel
layout = QVBoxLayout(group)
layout.addWidget(QLabel("用户名：张三"))
layout.addWidget(QLabel("邮箱：zhangsan@example.com"))

# 动态修改标题
group.setTitle("新标题")

# 禁用分组框
group.setEnabled(False)

# 启用分组框
group.setEnabled(True)
```

## 特性

- ✅ 自动适配主题切换
- ✅ 圆角边框
- ✅ 自定义标题
- ✅ 禁用状态样式
- ✅ 透明背景
- ✅ 顶边框穿过标题文字中心，标题不会落在边线下方
- ✅ 无标题时保留完整顶边框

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

