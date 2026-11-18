# XDateTimeEdit

日期时间编辑框，继承自 QDateTimeEdit。
## 示例
![XDateTimeEdit示例](./images/xdatetimeedit.png "XDateTimeEdit示例")


## 导入

```python
from xsideui import XDateTimeEdit, XSize
from PySide2.QtCore import QDateTime
```

## 用法

```python
# 创建
datetime_edit = XDateTimeEdit() 

# 设置尺寸
datetime_edit.set_size(XSize.LARGE)

# 获取/设置日期时间
datetime_edit.setDateTime(QDateTime.currentDateTime())
current_datetime = datetime_edit.dateTime()
```

## 构造参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `size` | XSize | XSize.DEFAULT | 控件尺寸 |
| `parent` | QWidget | None | 父组件 |
| `background` | str / None | None | 实例背景覆盖 |

## 尺寸

| 枚举 | 字符串 |
|------|--------|
| `XSize.LARGE` | `"large"` |
| `XSize.DEFAULT` | `"default"` |
| `XSize.SMALL` | `"small"` |
| `XSize.MINI` | `"mini"` |

## 信号

继承自 QDateTimeEdit：`dateTimeChanged(QDateTime)`

## 样式

由 `qdatetimeedit.qss` 控制，通过 padding 调整高度。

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

