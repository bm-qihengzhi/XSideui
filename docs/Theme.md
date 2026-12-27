# 主题系统

XSideUI 默认使用 Ant Design 5 Compact 的结构与密度，语义强调色参考 Element Plus，支持浅色/深色主题、自定义 seed 主题、色板 token 和组件 token。

设计规范：[UI_GUIDELINES.md](UI_GUIDELINES.md)

## 导入

```python
from xsideui.theme import theme_manager, ThemeType, ThemeConfig
```

## 默认主题

| 主题 | 说明 |
|------|------|
| `light` | Ant Design 5 Compact 结构 + Element Plus 浅色语义 |
| `dark` | Ant Design 5 Compact 结构 + Element Plus 深色语义 |

## 2.0 已移除的旧主题 API

- `ThemeColors`
- `theme_manager.colors`
- `text_0` / `text_1` / `text_2` / `text_3` / `text_disabled`
- `bg_0` / `bg_1` / `bg_2`
- `fill` / `border` / `shadow` / `text_inverse` / `code_*` 旧字段
- `bg.elevated`、`fill.subtle`、`fill.neutral`、`fill.disabled`
- 旧 QSS `*_alpha_*` 变量

2.0 使用 `seed + palette + semantic + components`，并通过 `theme_manager.color()` / `semantic_color()` / `palette_color()` 读取。

```python
theme_manager.set_theme("dark", animate=False)
theme_manager.set_theme("light", animate=False)
theme_manager.toggle_theme()
```

## 主题切换动画

`set_theme()` / `toggle_theme()` 默认对简单窗口播放对角扫掠动画：遮罩改为不透明双图（旧主题图 + 新主题图），动画期间不再每帧触发底层窗口树重绘。可通过以下属性控制：

- `theme_manager.set_animation_enabled(False)` 或 `theme_manager.animation_enabled = False`：整体关闭动画，直接切换
- `theme_manager.animation_widget_limit = 200`：可见控件数超过该值时跳过动画（`<= 0` 等价关闭）
- `theme_manager.animation_max_pixels = 8_000_000`：窗口设备像素面积超过该值时跳过动画（避免 4K / 高缩放整窗 pixmap 开销）

## 默认颜色

### 浅色

```text
primary   #1677ff
success   #67c23a
warning   #e6a23c
danger    #f56c6c
info      #909399
text.strong      #1f1f1f
text.primary     #484B4F
text.secondary   #606266
text.tertiary    #909399
bg.canvas        #f2f3f5
bg.surface       #ffffff
border.default   #d9d9d9
fill.track       #f0f0f0
```

### 深色

```text
primary   #4c8dff
success   #4b8f4b
warning   #b88230
danger    #c24a4a
info      #909399
text.strong      #ffffff
text.primary     #A8ABB2
text.secondary   #a3a6ad
text.tertiary    #8d9095
bg.canvas        #141414
bg.surface       #1f1f1f
border.default   #424242
fill.track       #303030
```

## 背景层级

背景只保留两层，浮层不再使用第三层底色：

| 层级 | Token | 浅色 | 深色 | 用途 |
|---|---|---|---|---|
| 画布 | `bg.canvas` | `#f2f3f5` | `#141414` | 窗口框架、标题栏、导航栏 |
| 表面 | `bg.surface` | `#ffffff` | `#1f1f1f` | 内容区、卡片、列表、表格、输入框、按钮、菜单、浮层 |
| 轨道 | `fill.track` | `#f0f0f0` | `#303030` | Slider / Switch / ProgressBar 轨道 |

`XWidget` 内容容器默认使用 `bg.surface`，标题栏和导航栏使用 `bg.canvas`。如需让内容区回到画布色，可调用 `set_content_background("canvas")`。

交互状态使用 `fill.hover`、`fill.pressed`、`fill.selected`、`fill.selected_hover`；
列表/表格的行状态另用中性色：斑马纹 `fill.row_alternate`、hover `fill.row_hover`、
选中 `fill.row_selected`，三档依次加深且均为不透明色；不影响按钮的 `fill.selected`。

## 组件背景覆盖

下列组件支持实例级背景覆盖。背景模式会跟随主题切换；自定义颜色只在当前实例生效。

```python
widget.set_background("surface")      # 默认表面
widget.set_background("canvas")       # 画布
widget.set_background("transparent")  # 透明，继承父级
widget.set_background("#RRGGBB")      # 自定义颜色
widget.set_background(None)           # 恢复默认
widget.background()                   # 读取当前设置
```

`XWidget` 使用内容区专用 API，不会影响标题栏：

```python
panel.set_content_background("surface")
panel.set_content_background("canvas")
panel.content_background()
```

支持 `background` 参数和 `set_background()` 的组件：

```text
XWidget（content_background）
XDialog / XMenu / XPopover / XNotif
XCard / XHeaderCard / XGroupCard
XCollapse / XGroupBox / XUpload
XListView / XListWidget / XTableWidget
XLineEdit / XTextEdit / XCodeBlock
XComboBox / XDateEdit / XTimeEdit / XDateTimeEdit
XSpinBox / XDoubleSpinBox
XMessageBox（继承 XDialog）
```

按钮、分页、开关、滑块、进度条等状态型控件不提供该 API，因为它们的背景由 variant 和交互状态决定。`XTabWidget`、`XTitleBar`、导航组件和 `XImage` 也不提供实例背景覆盖。

## 色板

每个语义色系提供 10 级色板：

```python
palette = theme_manager.palette
primary = palette["primary"]

primary[0]   # primary-1
primary[4]   # primary-5，浅色 hover
primary[5]   # primary-6，默认主色
primary[6]   # primary-7，浅色 active / 深色 hover
```

QSS 中可使用：

```text
primary_1 ... primary_10
success_1 ... success_10
warning_1 ... warning_10
error_1 ... error_10
info_1 ... info_10
neutral_1 ... neutral_10
```

交互状态由主题自动推导，避免 QSS 直接猜测色板序号：

```text
primary_hover / primary_active / primary_disabled / primary_disabled_text
primary_bg / primary_bg_hover / primary_text_hover
success_* / warning_* / danger_* / error_* / info_*
```

Primary 浅色色板：

```text
#e6f4ff #bae0ff #91caff #69b1ff #4096ff
#1677ff #0958d9 #003eb2 #002c8c #001d66
```

Primary 深色色板：

```text
#161d2c #1c2a45 #25385a #2d4a7e #3863ad
#4c8dff #6b9de8 #97bff3 #c2dbf8 #ecf2fa
```

## 语义色

```python
semantic = theme_manager.semantic

semantic["text.primary"]
semantic["text.secondary"]
semantic["icon.default"]
semantic["bg.surface"]
semantic["border.default"]
semantic["border.hover"]
semantic["fill.hover"]
semantic["fill.pressed"]
semantic["fill.selected"]
semantic["fill.selected_hover"]
semantic["fill.row_selected"]
semantic["fill.row_hover"]
semantic["fill.row_alternate"]
semantic["fill.track"]
semantic["focus.ring"]
```

QSS 中语义 key 会转换为下划线变量：

```text
text_primary
icon_default
bg_surface
border_default
fill_hover
fill_pressed
fill_selected
fill_selected_hover
fill_row_selected
fill_row_hover
fill_row_alternate
fill_track
```

语义 key 支持点号、下划线和 camelCase 三种写法，例如
`fill.selectedHover`、`fill.selected_hover` 会解析到同一个 token。

## 组件 token

```python
components = theme_manager.components

components["button"]["height"]
components["input"]["padding_x"]
components["list"]["row_height_single"]
components["table"]["row_height"]
components["dialog"]["radius"]
components["popover"]["shadow"]
```

也可以通过 API 读取：

```python
theme_manager.component_token("button", "padding_x")        # "16px"
theme_manager.component_token("button", "paddingX")         # camelCase 兼容
theme_manager.semantic_color("fill.selectedHover")
theme_manager.palette_color("primary", 6)
```

QSS 中对应：

```text
button_height
button_padding_x
input_padding_x
list_row_height_single
table_row_height
dialog_radius
popover_shadow
```

内置组件 token 覆盖：

```text
button / input / combobox / checkbox / radio / switch / slider
list / table / nav / nav_simple / dialog / popover / menu / card
badge / tag / pagination / notification / scrollbar
```

## 自定义主题

### 只提供 seed

```python
theme_manager.register_custom_theme({
    "name": "brand",
    "display_name": "Brand",
    "seed": {
        "primary": "#7c4dff",
        "success": "#00b96b",
        "warning": "#ed6c02",
        "error": "#d32f2f",
    },
})
theme_manager.set_theme("brand", animate=False)
```

系统会按 `theme_type` 自动生成对应明暗色板；需要同时注册两套主题时，分别传入
`theme_type: "light"` 和 `"dark"` 两个配置。

### 提供完整色板

```python
theme_manager.register_custom_theme({
    "name": "brand",
    "display_name": "Brand",
    "theme_type": "light",
    "palette": {
        "primary": ["#...", "#...", "#...", "#...", "#...", "#...", "#...", "#...", "#...", "#..."],
        "neutral": ["#...", "#...", "#...", "#...", "#...", "#...", "#...", "#...", "#...", "#..."],
    },
})
```

显式色板优先于自动生成。

也可以覆盖语义色和组件 token：

```python
theme_manager.register_custom_theme({
    "name": "brand",
    "theme_type": "dark",
    "seed": {"primary": "#7c4dff"},
    "semantic": {"fill.selected": "#2a1f45"},
    "components": {
        "button": {"height": "36px", "padding_x": "18px"},
    },
})
```

## 修改主色

```python
theme_manager.set_primary_colors({
    "light": "#7c4dff",
    "dark": "#642ab5",
})
```

修改主色会重建 primary 色板、hover/active 状态和选中态语义色；`info` 保持中性灰，不跟随主色变化。

## 主题属性

| 属性 | 类型 | 说明 |
|------|------|------|
| `seed` | Dict[str, str] | 当前基础色 seed |
| `palette` | Dict[str, list] | 当前 10 级色板 |
| `semantic` | Dict[str, str] | 当前语义色 |
| `components` | Dict[str, dict] | 当前组件 token |
| `theme_name` | str | 当前主题名 |
| `theme_type` | ThemeType | 当前主题类型 |
| `is_dark` | bool | 是否深色 |
| `theme_revision` | int | 主题版本号 |
| `fonts` | Dict | 字体配置 |
| `spacing` | Dict | 间距配置 |
| `height` | Dict | 控件高度配置 |
| `border_radius` | Dict | 圆角配置 |

读取方法：

| 方法 | 说明 |
|------|------|
| `color(name, default=None)` | 按语义 token 或 seed 读取颜色 |
| `seed_color(name, default=None)` | 按 seed 名读取基础色 |
| `semantic_color(name, default=None)` | 按语义名读取颜色 |
| `component_token(component, name, default=None)` | 读取组件 token |
| `palette_color(family, step, default=None)` | 读取 1-10 级色板 |

## 信号

| 信号 | 说明 |
|------|------|
| `theme_changed` | 主题已经切换 |
| `theme_changing` | 主题开始切换 |
| `theme_preloaded` | 主题预加载完成 |

## 高分屏边框

可见边框由 `XBorderOverlay` 按 1 物理像素绘制：

- QSS 只保留透明占位边框
- 外框按实际可绘制区域向内取整
- 圆角使用浮点物理半径
- 边框使用中心线描边
- 125% / 150% 下分别回归

## 注意事项

- 组件不要直接写颜色、hover 色、选中色和关键尺寸
- 优先使用 `theme_manager.semantic_color()`、`palette`、`component_token()`
- 自定义主题缺少色板时回退到内置主题
- 字体使用经过校验的 QFont，不要直接依赖 QSS 字体族
- PySide2 必须在创建 QApplication 前启用 High DPI
