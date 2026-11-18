# XNavTree

复杂树形导航组件，基于 `QTreeWidget`，支持多级菜单、父节点导航、徽标、状态点、搜索过滤、动态增删改和状态恢复。

## 导入

```python
from xsideui import XNavTree
from xsideui.icon import IconName
```

## 构造参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `indent` | int | 16 | 每级缩进宽度（像素） |
| `icon_size` | int | 16 | 图标尺寸（像素） |
| `text_size` | int | 13 | 文本字号（像素） |
| `parent` | QWidget | None | 父组件 |
| `item_height` | int | 42 | 导航项行高 |
| `empty_text` | str | 内置翻译 | 空状态文字 |
| `enable_context_menu` | bool | True | 是否发出右键菜单信号 |

## 节点配置

```python
{
    "id": "settings",              # 唯一 ID；空值表示纯分组节点
    "text": "系统设置",
    "icon": IconName.SETTING,      # 字符串或 IconName
    "children": [],
    "navigable": False,            # 父节点默认 False，叶子节点默认 True
    "disabled": False,
    "visible": True,
    "expanded": True,
    "badge": "12",                 # 或 {"text": "12", "color": "danger"}
    "status": "danger",            # success / warning / danger
    "tooltip": "打开系统设置",
    "data": {...},                 # 业务自定义数据
}
```

### 父节点行为

- `navigable=False`：点击文字或按 Enter/Space 只展开/折叠，不触发 `changed`。
- `navigable=True`：点击文字或按 Enter 导航；点击右侧箭头只展开/折叠。
- 叶子节点默认 `navigable=True`。
- 非导航父节点不会显示页面选中高亮。

## 方法

| 方法 | 说明 | 返回值 |
|------|------|--------|
| `add_item(cfg, parent_id=None)` | 添加单个节点 | self |
| `add_item_batch(items, preserve_state=False)` | 批量添加节点，可保留当前项和展开状态 | self |
| `update_item(item_id, **changes)` | 更新节点；`id` 和 `children` 不原地修改 | self |
| `remove_item(item_id)` | 删除节点及子树 | self |
| `item_by_id(item_id)` | 按 ID 获取节点 | QTreeWidgetItem |
| `get_item(item_id)` | `item_by_id()` 的别名 | QTreeWidgetItem |
| `current_id()` | 获取当前导航项 ID | str / None |
| `current_item()` | 获取当前导航项 | QTreeWidgetItem |
| `set_current_id(item_id, emit=False)` | 设置当前导航项 | self |
| `set_item_expanded(item_id, expanded=True)` | 设置展开状态 | self |
| `expand_all()` / `collapse_all()` | 展开/折叠全部节点 | self |
| `set_item_visible(item_id, visible)` | 设置节点可见性 | self |
| `set_item_enabled(item_id, enabled)` | 设置节点启用状态 | self |
| `set_badge(item_id, badge)` | 设置徽标，传 None 隐藏 | self |
| `set_status(item_id, status)` | 设置状态点，传 None 隐藏 | self |
| `filter_text(text)` | 文本过滤；空字符串恢复 | self |
| `clear_filter()` | 清除过滤 | self |
| `save_state()` | 保存当前项、展开项和滚动位置 | dict |
| `restore_state(state)` | 恢复 `save_state()` 状态 | self |
| `set_empty_text(text)` | 设置空状态文字 | self |

`update_item()` 支持更新 `text`、`icon`、`navigable`、`disabled`、`visible`、`expanded`、`badge`、`status`、`tooltip`、`data`。

## 信号

| 信号 | 说明 |
|------|------|
| `changed(str)` | 导航项实际切换时发出，自动去重 |
| `node_expanded(str)` | 节点展开时发出 |
| `node_collapsed(str)` | 节点折叠时发出 |
| `context_menu_requested(str, QPoint)` | 右键节点时发出 item_id 和全局坐标 |

## 示例

```python
nav_tree = XNavTree(indent=20, icon_size=20, text_size=14, item_height=42)

menu_items = [
    {"icon": IconName.HOME, "text": "首页", "id": "home"},
    {
        "icon": IconName.SETTING,
        "text": "系统设置",
        "id": "settings",
        "navigable": True,
        "children": [
            {"icon": IconName.USER, "text": "用户管理", "id": "user_management"},
            {
                "icon": IconName.LOCK,
                "text": "权限管理",
                "id": "permission_management",
                "badge": {"text": "!", "color": "danger"},
                "status": "warning",
            },
        ],
    },
]

nav_tree.add_item_batch(menu_items)
nav_tree.changed.connect(lambda item_id: print(f"切换到: {item_id}"))
nav_tree.set_current_id("home")
```

```python
nav_tree.add_item(
    {"id": "report", "text": "报表中心", "badge": "3"},
    parent_id="settings",
)
nav_tree.update_item("report", text="报表中心（新）", status="success")
nav_tree.set_item_visible("report", False)
nav_tree.set_badge("user_management", "99")
nav_tree.remove_item("report")
```

```python
nav_tree.filter_text("权限")

state = nav_tree.save_state()
nav_tree.add_item_batch(menu_items, preserve_state=True)
nav_tree.restore_state(state)
```

```python
nav_tree.context_menu_requested.connect(
    lambda item_id, pos: print(f"右键 {item_id}: {pos.x()}, {pos.y()}")
)
```

## 特性

- 多级树形导航，自定义缩进
- 父节点支持“只展开”或“展开 + 导航”
- 图标、文本、徽标、状态点、右侧箭头统一布局
- 长文本省略，悬停显示 tooltip
- 禁用态、可见性和非导航分组态
- 搜索过滤、空状态
- 单条增删改、批量刷新保留状态
- 键盘 Enter/Space 激活，方向键切换焦点
- 右键菜单信号
- 主题切换自适应
