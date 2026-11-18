# XSideUI UI 设计规范

> 状态：Implemented baseline 2.0  
> 默认视觉基准：Ant Design 5 Compact 结构 + Element Plus 语义色  
> 默认主题：`light` / `dark`  
> 适用范围：XSideUI 全部组件、主题、示例、文档和后续新增组件  
> 约束：本规范确认后，组件实现以本规范为准，不再以旧视觉为准。

## 1. 目标与范围

XSideUI 将从“组件集合”升级为有统一视觉语言、交互状态和主题契约的 Qt UI 组件库。

本次重构目标：

- 默认视觉采用 Ant Design 5 Compact 的结构与密度，语义强调色参考 Element Plus
- 不保留旧视觉的运行时 legacy 主题
- 保留必要的旧 API 兼容别名
- 统一颜色、字体、间距、尺寸、圆角、边框、阴影、图标和动效
- 统一 normal / hover / pressed / selected / focus / disabled / error / success 状态
- 支持自定义主题 seed 和完整色板覆盖
- 所有组件文档、示例和截图同步更新

不在本次范围：

- Web 端组件实现
- 引入浏览器运行时
- 直接复制 Ant Design 源码
- 保留旧视觉作为可选运行时主题

## 2. 设计原则

### 2.1 桌面优先

XSideUI 面向桌面应用，使用 Compact 密度：

- 控件以 28px / 32px 高度为主
- 列表支持单行、双行、三行
- 信息密度高于 Web 默认值
- 键盘焦点必须清晰可见
- hover 只作为辅助反馈，不能作为唯一状态提示

### 2.2 单一视觉来源

默认视觉以 Ant Design 5 Compact 为结构和密度基础，语义强调色参考 Element Plus；不同时混用 Material 或 Fluent 的主视觉。

Fluent 仅借鉴 Windows 键盘焦点和可访问性细节，不作为视觉基准。

### 2.3 Token 优先

组件不得直接写：

- 颜色值
- hover / selected / focus 状态色
- 关键间距
- 控件高度
- 图标尺寸
- 关键圆角

所有值必须来自 token。

### 2.4 兼容原则

旧 API 可以保留兼容别名，但旧视觉和旧 token 不再作为新组件的实现依据。

## 3. Token 架构

### 3.1 分层

```text
Seed Token
  ↓
Map Token
  ↓
Alias Token
  ↓
Component Token
  ↓
Instance Override
```

### 3.2 Seed Token

```text
colorPrimary
colorSuccess
colorWarning
colorError
colorInfo
colorTextBase
colorBgBase
fontFamily
fontSize
borderRadius
controlHeight
sizeUnit
motionUnit
```

### 3.3 Map Token

颜色色板：

```text
primary-1 ... primary-10
success-1 ... success-10
warning-1 ... warning-10
error-1 ... error-10
info-1 ... info-10
neutral-1 ... neutral-10
```

### 3.4 Alias Token

```text
text.primary
text.secondary
text.tertiary
text.disabled

icon.default
icon.secondary
icon.active
icon.disabled

bg.canvas
bg.surface
bg.mask

border.default
border.subtle
border.row
border.strong
border.hover
border.active
border.focus
border.disabled

fill.hover
fill.pressed
fill.selected
fill.selected_hover
fill.row_selected
fill.row_hover
fill.row_alternate
fill.track
```

### 3.5 Component Token

```text
button.height
button.paddingX
button.iconSize
button.radius

input.height
input.paddingX
input.iconSize
input.radius

list.rowHeight.single
list.rowHeight.subtitle
list.rowHeight.description
list.paddingX
list.iconSize
list.badgeHeight

table.headerHeight
table.rowHeight
table.cellPadding

nav.rowHeight
nav.indent
nav.iconSize
nav.arrowSize

dialog.padding
dialog.radius
dialog.shadow

popover.padding
popover.radius
popover.shadow

carousel.indicatorWidth
carousel.indicatorHeight
carousel.indicatorActiveWidth
carousel.indicatorGap
carousel.indicatorBottom
carousel.indicatorAreaHeight
carousel.indicatorRadius
carousel.animationDuration
```

> 以上为概念命名；主题 JSON 实际使用 snake_case，例如 `list.row_height_single`、`button.padding_x`、`height.default`。

### 3.6 命名规则

- 颜色使用语义名，不使用组件名。
- 间距使用 `spacing.*`。
- 圆角使用 `radius.*`。
- 控件尺寸使用 `control.height.*`。
- 组件专属值使用 `组件名.属性`。
- 不允许出现 `color1`、`gray2`、`specialBlue` 这类无语义名称。

## 4. 颜色系统

### 4.1 默认 Seed

```text
primary  #1677ff   # 浅色默认
success  #67c23a
warning  #e6a23c
error    #f56c6c
info     #909399
link     #1677ff
```

### 4.2 Primary 浅色色板

```text
primary-1  #e6f4ff
primary-2  #bae0ff
primary-3  #91caff
primary-4  #69b1ff
primary-5  #4096ff
primary-6  #1677ff   # 默认
primary-7  #0958d9
primary-8  #003eb2
primary-9  #002c8c
primary-10 #001d66
```

### 4.3 Primary 深色色板

```text
primary-1  #161d2c
primary-2  #1c2a45
primary-3  #25385a
primary-4  #2d4a7e
primary-5  #3863ad
primary-6  #4c8dff   # 深色默认
primary-7  #6b9de8
primary-8  #97bff3
primary-9  #c2dbf8
primary-10 #ecf2fa
```

### 4.4 Success 色板

浅色：

```text
#f7fff0 #edf5e6 #cbe8b5 #a9db88 #88cf5f
#67c23a #4a9c27 #307517 #1b4f0c #0d2906
```

深色：

```text
#171e17 #1d2c1d #253a25 #2d4d2d #386638
#4b8f4b #609760 #82b282 #a5cba5 #cbe2cb
```

### 4.5 Warning 色板

浅色：

```text
#fffbf0 #fff8e6 #ffebbd #ffdb94 #f2bf66
#e6a23c #bf7e28 #995d18 #73400d #4c2808
```

深色：

```text
#211b14 #332717 #45351c #5e4621 #7f5c26
#b88230 #c99a4a #d9b46f #e8ce9d #f3e5c6
```

### 4.6 Error 色板

浅色：

```text
#fff2f0 #ffe9e6 #ffedeb #ffc6c2 #ff9c99
#f56c6c #cf5155 #a83941 #82262f #5c1a23
```

深色：

```text
#261616 #3b1c1c #4e2222 #692a2a #903333
#c24a4a #ce6161 #de8585 #e9a9a9 #f1cccc
```

### 4.7 Info 色板

浅色：

```text
#f4f4f5 #e9e9eb #dedfe0 #d3d4d6 #c8c9cc
#909399 #82848a #73767a #65676b #56585c
```

深色：

```text
#1b1c1c #232324 #2d2d2f #393a3c #4c4d50
#909399 #9b9ea3 #a6a9ad #b1b3b8 #bcbec2
```

### 4.8 Neutral 色板

浅色：

```text
#ffffff #fafafa #f5f5f5 #f0f0f0 #d9d9d9
#bfbfbf #8c8c8c #595959 #434343 #262626
```

深色：

```text
#151515 #1f1f1f #2d2d2d #393939 #494949
#5a5a5a #6a6a6a #7b7b7b #888888 #969696
```

### 4.9 语义色映射

#### 浅色

| Alias | 值 |
|---|---|
| `text.primary` | `#484B4F` |
| `text.secondary` | `#606266` |
| `text.tertiary` | `#909399` |
| `text.disabled` | `#c0c4cc` |
| `icon.default` | `#484B4F` |
| `icon.secondary` | `#606266` |
| `icon.tertiary` | `#909399` |
| `icon.disabled` | `#c0c4cc` |
| `bg.canvas` | `#f2f3f5` |
| `bg.surface` | `#ffffff` |
| `border.default` | `#d9d9d9` |
| `border.subtle` | `#f0f0f0` |
| `border.row` | `#ebeef5` |
| `fill.hover` | `rgba(0, 0, 0, 0.04)` |
| `fill.pressed` | `rgba(0, 0, 0, 0.08)` |
| `fill.selected` | `primary-1` |
| `fill.selected_hover` | `primary-2` |
| `fill.row_selected` | `#f2f2f2` |
| `fill.row_hover` | `#f5f5f5` |
| `fill.row_alternate` | `#fafafa` |
| `fill.track` | `#f0f0f0` |
| `border.active` | `primary` |
| `border.disabled` | `#d9d9d9` |

#### 深色

| Alias | 值 |
|---|---|
| `text.primary` | `#A8ABB2` |
| `text.secondary` | `#a3a6ad` |
| `text.tertiary` | `#8d9095` |
| `text.disabled` | `#6c6e72` |
| `icon.default` | `#A8ABB2` |
| `icon.secondary` | `#a3a6ad` |
| `icon.tertiary` | `#8d9095` |
| `icon.disabled` | `#6c6e72` |
| `bg.canvas` | `#141414` |
| `bg.surface` | `#1f1f1f` |
| `border.default` | `#424242` |
| `border.subtle` | `#303030` |
| `border.row` | `#363636` |
| `fill.hover` | `rgba(255, 255, 255, 0.08)` |
| `fill.pressed` | `rgba(255, 255, 255, 0.12)` |
| `fill.selected` | `primary-3` |
| `fill.selected_hover` | `primary-4` |
| `fill.row_selected` | `#3a3a3a` |
| `fill.row_hover` | `#313131` |
| `fill.row_alternate` | `#282828` |
| `fill.track` | `#303030` |
| `border.active` | `primary` |
| `border.disabled` | `#424242` |

### 4.9.1 背景层级

背景只允许两层，浮层使用 `bg.surface` 加边框/阴影，不再引入第三层底色：

```text
bg.canvas   窗口框架、标题栏、导航栏
bg.surface  内容区、卡片、列表、表格、输入框、按钮、菜单、浮层
fill.track  Slider / Switch / ProgressBar 轨道
```

`XWidget` 内容容器默认使用 `bg.surface`，标题栏和导航栏使用 `bg.canvas`。


组件实例可以覆盖背景：

```python
widget.set_background("surface" | "canvas" | "transparent" | "#RRGGBB")
widget.set_background(None)  # 恢复默认
```

`XWidget` 使用 `set_content_background()`，只影响内容区。状态型控件（按钮、分页、
开关、滑块、进度条）不使用该 API，避免覆盖 variant 和交互状态。

列表和表格的行选中态使用 `fill.row_selected` 作为背景（整行铺满到可视区域右侧），
斑马纹使用更浅的 `fill.row_alternate`，hover 使用 `fill.row_hover`，三档依次加深；三者都是不透明色，避免重复绘制时叠深；行间分割线使用 `border.row`（介于 `border.default` 与 `border.subtle` 之间），
hover / 选中行内几乎不可见。可视区域左侧绘制 3px `primary` 选择条，选中文字使用
`text.primary`，选中图标使用 `icon.active`。
按钮等其他控件的 selected 状态仍使用 `fill.selected`。

### 4.10 状态色映射

主色状态沿用 Ant Design 5 的色板派生规则：

```text
colorPrimaryBg          = primary-1
colorPrimaryBgHover     = primary-2
colorPrimaryBorder      = primary-3
colorPrimaryBorderHover = primary-4
colorPrimaryHover       = primary-5
colorPrimary            = primary-6
colorPrimaryActive      = primary-7
colorPrimaryTextHover   = primary-8
colorPrimaryText        = primary-9
colorPrimaryTextActive  = primary-10
```

深色主题沿用 Ant Design 5 dark algorithm 的映射：

```text
colorPrimaryBg          = primary-3
colorPrimaryBgHover     = primary-4
```

success / warning / info 使用相同逻辑；error 的默认基色使用 Element Plus `#f56c6c`，info 使用中性灰 `#909399`。

### 4.11 自定义主题色板

自定义主题支持两种方式。

只提供 seed：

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
```

系统自动生成浅色和深色 10 级色板。

显式提供完整色板：

```python
{
    "name": "brand",
    "display_name": "Brand",
    "palette": {
        "primary": ["#...", "#...", "#...", "#...", "#...", "#...", "#...", "#...", "#...", "#..."],
        "neutral": ["#...", "#...", "#...", "#...", "#...", "#...", "#...", "#...", "#...", "#..."],
    },
}
```

显式色板优先于自动生成。

### 4.12 色板生成规则

- 浅色色板：5 个浅色阶 + seed 基色 + 4 个深色阶
- 深色色板：以 `#141414` 为背景，按 Ant Design 5 dark algorithm 混合
- 色相、饱和度、亮度调整遵循 Ant Design Colors 的生成逻辑
- 近中性 seed（如 info `#909399`）使用独立中性色阶，避免产生偏蓝或纯黑结果
- 生成后必须做对比度检查
- 对比度不合格时记录警告，不静默使用

### 4.13 对比度

- 正文文字：至少 4.5:1
- 大字号文字：至少 3:1
- 图标和边框：至少 3:1
- focus ring：至少 3:1
- disabled 可低于 4.5:1，但必须明显不可交互
- 不能只靠颜色表达错误或选中，必须同时使用边框、图标、文字或布局变化

## 5. 字体规范

### 5.1 字体族

Windows：

```text
"Microsoft YaHei UI", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif
```

macOS：

```text
"PingFang SC", "Helvetica Neue", sans-serif
```

字体族必须经过 `QFontDatabase` 校验；不能把不存在的字体名直接交给 QSS。

### 5.2 字号

```text
10  辅助注释
12  caption / 辅助文字
14  正文 / 默认控件
16  小标题
18  区块标题
20  页面标题
```

### 5.3 字重

只允许：

```text
300 Light
400 Regular
500 Medium
600 DemiBold
700 Bold
```

禁止使用 750。Windows 中文字体缺少对应字面时会触发合成粗体，边框和笔画容易发毛。

### 5.4 行高

- 正文行高：字号 × 1.5
- 标题行高：字号 × 1.3
- 单行控件：在控件高度内垂直居中
- 多行列表：按字体 metrics 计算，行间距 2px
- 列表行高由组件 token 控制，不靠字体撑开

### 5.5 字体渲染

- 字体通过 QFont 设置，不通过 QSS 设置字体族、字号和字重
- 默认使用 `QFont.PreferAntialias`
- 默认 letter-spacing 为 0
- 主题切换后重新应用字体
- PySide2 必须在创建 QApplication 前启用 High DPI

## 6. 间距规范

### 6.1 标准间距

```text
2   极小内部间距
4   图标与文字之间
8   紧凑控件内部
12  默认组件间距
16  卡片/对话框内容边距
20  区块间距
24  大区块间距
32  页面分区
40  大页面分区
```

### 6.2 禁止随意值

不允许组件继续新增：

```text
6 / 10 / 11 / 15 / 18 / 22 / 30
```

如果确实需要，必须进入组件 token，并说明使用场景。

### 6.3 推荐用途

| 场景 | 间距 |
|---|---|
| 按钮左右 padding | 12 / 16 |
| 输入框左右 padding | 8 / 12 |
| 列表项左右 padding | 12 |
| 卡片内容边距 | 16 / 20 |
| 对话框内容边距 | 20 / 24 |
| 表单标签与控件 | 8 |
| 表单字段之间 | 16 / 20 |
| 页面区块之间 | 20 / 24 |

## 7. 尺寸规范

### 7.1 控件高度

```text
mini    24
small   28
default 32
large   40
```

### 7.2 图标尺寸

```text
12  小箭头、状态点
16  输入框后缀、列表图标
20  按钮图标、导航图标
24  页面级图标
32  空状态图标
```

### 7.3 列表行高

```text
单行        48
双行        64
三行        80
Qt.SizeHintRole 可覆盖
```

### 7.4 圆角

```text
2   极小标签
4   small
6   default
8   large
12  弹层/卡片
```

### 7.5 边框

- 默认 1 物理像素
- 强调 2 逻辑像素
- 可见边框由 XBorderOverlay 或统一绘制器绘制
- QSS 中使用透明占位边框和圆角
- 125% / 150% 下必须对齐物理像素
- 不使用 `widget.grab()` 作为真实窗口裁切验证

### 7.6 主要组件 Token

| 组件 | 关键 token |
|---|---|
| Button | height, paddingX, iconSize, radius |
| Input | height, paddingX, iconSize, radius, focus ring |
| ComboBox | height, paddingRight, arrowSize, popup radius |
| Checkbox / Radio | controlSize, labelGap, borderWidth |
| Switch | trackWidth, trackHeight, thumbSize |
| Slider | trackHeight, handleSize |
| ListView / ListWidget | rowHeight(single/subtitle/description), paddingX, iconSize, badgeHeight |
| TableWidget | rowHeight, headerHeight, cellPadding, iconSize |
| NavTree | rowHeight, indent, iconSize, arrowSize |
| NavSimple | railWidth, tileSize, iconSize, tooltipDelay |
| Dialog | padding, titleHeight, footerGap, radius, shadow |
| Menu | itemHeight, itemPaddingX, iconSize, popup radius |
| Popover / Notif | padding, gap, radius, shadow |
| Card | padding, gap, radius, border |
| Badge / Tag | height, paddingX, radius, fontSize |
| Pagination | height, itemMinWidth, gap, radius |
| Carousel | indicatorWidth, indicatorHeight, indicatorActiveWidth, indicatorGap, indicatorBottom, indicatorAreaHeight, indicatorRadius, animationDuration |

组件 token 可以由主题覆盖，但组件代码不得绕过 token 直接写值。

## 8. 阴影和层级

```text
shadow.xs  轻量卡片
shadow.s   卡片、轻浮层
shadow.m   下拉菜单、Popover
shadow.l   对话框
shadow.xl  通知、重点浮层
```

深色主题使用独立阴影值，不直接复用浅色阴影。

## 9. 动效

```text
fast    100ms
mid     200ms
slow    300ms
```

推荐曲线：

```text
standard  cubic-bezier(0.645, 0.045, 0.355, 1)
enter     cubic-bezier(0.215, 0.61, 0.355, 1)
exit      cubic-bezier(0.55, 0.055, 0.675, 0.19)
```

规则：

- hover 只做轻量颜色/透明度变化
- 展开/折叠使用 mid
- 对话框、通知使用 slow
- 禁止高频无限动画
- 主题切换动画不能阻塞主线程

## 10. 图标规范

### 10.1 默认颜色

```text
icon.default   = text.primary
icon.secondary = text.secondary
icon.active    = primary
icon.disabled  = text.disabled
```

默认 `XIcon` 使用 `XColor.TEXT_PRIMARY`。

`XIcon.icon()` 返回 live QIcon，由 `XIconThemeEngine` 在绘制时解析当前主题颜色和 DPR；主题切换后不需要组件重新 `setIcon()`。`XIcon.pixmap()` 仍是静态快照。

图标 token 使用不透明色值，避免深色模式下的 rgba 值直接进入 SVG。
输入框内部的清空、密码、前缀、后缀和上下箭头图标统一使用
`icon.secondary`；disabled 使用 `icon.disabled`；错误/成功/密码显示状态保留语义色。
hover / pressed 只改变背景，不改变图标颜色。

### 10.2 绘制规则

- `XIcon.icon()` 使用 live QIconEngine，按绘制时的主题、DPR 和 QIcon mode 渲染
- `XIcon.pixmap()` 是静态快照；需要 pixmap 时按目标 DPR 显式获取
- 外部传入的普通 `QIcon` / `QPixmap` / 文件路径保留原始颜色，属于静态资源
- 自绘控件直接读取 `icon.*` token，在 paint 时解析
- 图标不能越过目标矩形
- 多行列表图标顶部对齐，单行垂直居中

### 10.3 尺寸

```text
12 / 16 / 20 / 24 / 32
```

## 11. 组件状态矩阵

| 状态 | 背景 | 边框 | 文字 | 图标 |
|---|---|---|---|---|
| normal | `bg.surface` | `border.default` | `text.primary` | `icon.default` |
| hover | `fill.hover` | `border.hover` | `text.primary` | `icon.default` |
| pressed | `fill.pressed` | `border.active` | `text.primary` | `primary` |
| selected | `fill.selected` | `primary-3` | `primary` | `primary` |
| focus | normal | `focus.ring` | `text.primary` | `primary` |
| disabled | normal + opacity | `border.disabled` | `text.disabled` | `icon.disabled` |
| error | `bg.surface` | `error` | `error` | `error` |
| success | `bg.surface` | `success` | `success` | `success` |

组件不允许定义另一套状态 token。

## 12. Qt 实现规则

### 12.1 QSS 负责

- 背景
- 纯色块
- 简单布局属性
- 伪状态占位
- 非复杂边框

### 12.2 QPainter 负责

- XBorderOverlay
- 复杂按钮/输入框背景
- 列表和表格 delegate
- 徽章
- 图标和箭头
- 焦点环
- 空状态

### 12.3 高 DPI

- 所有测量使用逻辑像素
- 边框、图标和 1px 线条对齐物理像素
- 使用 `devicePixelRatioF()`
- 125% / 150% 必须单独回归
- 不使用 `widget.grab()` 作为真实窗口裁切验证

### 12.4 PySide2 / PySide6

- 主题、图标、绘制逻辑保持同一 API
- PySide2 必须启用 High DPI
- 不依赖只在 Qt6 存在的隐式行为
- `Signal`、`QEvent`、鼠标坐标差异统一封装在 `qt_compat`

## 13. 自定义主题契约

### 13.1 只提供 Seed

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
```

### 13.2 提供完整色板

```python
{
    "name": "brand",
    "display_name": "Brand",
    "palette": {
        "primary": ["#...", "#...", "#...", "#...", "#...", "#...", "#...", "#...", "#...", "#..."],
        "neutral": ["#...", "#...", "#...", "#...", "#...", "#...", "#...", "#...", "#...", "#..."],
    },
}
```

### 13.3 回退规则

- 缺少色板时使用内置 Element Plus seed 派生值
- 缺少 dark 色板时由 dark algorithm 生成
- 显式色板优先于自动生成
- 生成后做对比度校验
- 不合格时发出警告，不静默使用

## 14. 旧 Token 已移除

2.0.0 起不再提供 `text_0`、`bg_0`、`fill`、`border`、`ThemeColors` 等旧 token/API。
所有组件必须使用 `seed`、`palette`、`semantic` 和 `components`。

## 15. 文档和示例规范

每个组件文档必须包含：

1. 组件定位
2. 构造参数
3. Token 使用说明
4. 浅色和深色示例
5. 尺寸示例
6. hover / selected / disabled / focus 状态示例
7. 可访问性说明
8. 与其他组件的组合示例

示例代码必须：

- 使用公开 API
- 使用 Token 或 XSize，不硬编码颜色
- 能直接运行
- 不依赖旧视觉主题
- 与当前组件实现同步

新增示例：

```text
example/design_system_preview.py
```

必须覆盖：

- 色板
- 字体
- 间距
- 控件尺寸
- 图标颜色
- 组件状态
- 浅色/深色
- 100% / 125%

## 16. 完成标准

- 所有组件只使用 token
- 组件内没有硬编码颜色
- QSS 内没有硬编码颜色
- 所有状态由统一矩阵驱动
- 浅色/深色色板完整
- 自定义 seed 能生成可用色板
- 字体族经过可用性校验
- 不使用 750 字重
- 图标默认使用 `TEXT_PRIMARY`
- 1px 边框在 125% / 150% 下完整
- 100% / 125% 下图标、箭头、文字清晰
- 组件文档和示例同步
- 截图与当前视觉一致
- PySide2 / PySide6 smoke 通过
- 关键组件视觉回归通过

## 17. 治理和版本

- 新组件必须遵守本文档
- 新 token 必须先入规范，再进代码
- 破坏性 token 变更必须升级次版本
- 旧 API 别名至少保留一个版本
- 每个版本更新 `update.md`
- 每次大改必须保留可回滚备份

## 18. 待落地项

本基线已进入实现阶段，下列项目已完成；视觉回归截图仍需补齐：

- [x] 色板和 token 命名确认
- [x] 主题 JSON 结构确认
- [x] 自定义 seed 生成算法确认
- [x] QSS / QPainter 职责清单确认
- [x] 组件迁移顺序确认
- [x] 旧 API 兼容清单确认
- [ ] 视觉回归基线确认（截图待补）
