# XCarousel

走马灯/轮播组件，支持自动播放、滑动切换动画、高 DPI 适配、底部指示器。

## 示例

![XCarousel示例](./images/XCarousel.png "XCarousel示例")

## 导入

```python
from xsideui import XCarousel
```

## 参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `interval` | int | 3000 | 轮播间隔(毫秒) |
| `min_height` | int | 200 | 最小高度 |
| `parent` | QWidget | None | 父组件 |
| `animation_duration` | int | 500 | 切页动画时长（毫秒），0 表示无动画直接切换 |

## 方法

| 方法 | 说明 | 返回值 |
|------|------|--------|
| `add_image_page(source, scale_mode)` | 添加图片页面 | XImage |
| `add_page(widget)` | 添加任意控件作为一页 | QWidget |
| `remove_page(index)` | 移除指定页及其指示器 | bool |
| `clear()` | 清空所有页面与指示器 | None |
| `set_animation_duration(ms)` | 设置切页动画时长，0 为无动画（也可赋值 `animation_duration`） | XCarousel |
| `set_current_page(index)` | 切换到指定页面；越界、同页或动画中返回 False | bool |
| `get_current_page()` | 获取当前页索引 | int |
| `get_page_count()` | 获取总页数 | int |
| `set_auto_play(enabled)` | 开关自动播放（也可直接赋值 `auto_play`） | None |
| `is_auto_playing()` | 当前是否在自动播放 | bool |
| `set_interval(ms)` | 修改轮播间隔，播放中立即生效 | XCarousel |

## 信号

| 信号 | 说明 |
|------|------|
| `image_clicked(index)` | 图片点击时发出 |
| `page_changing(index)` | 开始切页时发出（动画开始时） |
| `current_page_changed(index)` | 页面切换完成时发出（动画结束时） |

## 缩放模式

| 模式 | 字符串值 | 说明 |
|------|----------|------|
| 填充容器 | "cover" | 保持比例，填充整个容器（可能裁剪） |
| 完整显示 | "contain" | 保持比例，完整显示在容器内 |
| 拉伸填充 | "fill" | 拉伸填充容器（不保持比例） |

## 示例

```python
# 创建
carousel = XCarousel(interval=3000, min_height=300)

# 添加图片 (支持路径、QPixmap、bytes)
carousel.add_image_page("image1.jpg", scale_mode="cover")
carousel.add_image_page("image2.jpg", scale_mode="cover")

# 监听事件
carousel.image_clicked.connect(lambda idx: print(f"点击第{idx}张"))
carousel.current_page_changed.connect(lambda idx: print(f"切换到第{idx}页"))

# 本地图片
carousel.add_image_page(r"D:\photos\banner.jpg", scale_mode="cover")

# QPixmap
from PySide2.QtGui import QPixmap
pixmap = QPixmap(":/images/logo.png")
carousel.add_image_page(pixmap, scale_mode="contain")

# bytes
with open("image.jpg", "rb") as f:
    carousel.add_image_page(f.read(), scale_mode="cover")

# 手动控制
carousel.set_current_page(0)  # 跳转到第一页
```

## Token

指示器与动画参数可在主题 `components.carousel` 中覆盖（缺省回退到组件内置值）：

| Token | 默认 | 说明 |
|---|---|---|
| `indicator_width` | `8px` | 未激活圆点宽度 |
| `indicator_height` | `4px` | 圆点高度 |
| `indicator_active_width` | `24px` | 激活圆点宽度 |
| `indicator_gap` | `8px` | 圆点间距 |
| `indicator_bottom` | `15px` | 指示器距底部内边距 |
| `indicator_area_height` | `45px` | 指示器容器高度 |
| `indicator_radius` | `2px` | 圆点圆角（QSS） |
| `animation_duration` | `500` | 切页动画时长（毫秒） |

```python
theme_manager.register_custom_theme({
    "name": "brand",
    "seed": {"primary": "#7c4dff"},
    "components": {"carousel": {"indicator_active_width": "30px", "animation_duration": 300}},
})
```

构造参数 `animation_duration` 显式传值时优先于 token；主题切换后指示器尺寸会自动重新应用。

## 交互与性能优化

### 圆点点击热区

圆点的**视觉尺寸**仍由 token 决定（未激活 `8×4`、激活 `24×4`），但**命中区域**固定按 24×24 计算，避免小圆点难以点中：

- 圆点设置 `WA_TransparentForMouseEvents`，点击与 hover 统一由 `indicator_container` 的事件过滤器处理；
- `_dot_index_at()` 以圆点中心为基准判断（横向/纵向各 12px），多个热区重叠时取水平距离最近的圆点；
- hover 通过动态属性 `hover="true"` 切换，QSS 规则为 `QLabel#carousel_indicator[hover="true"]`，颜色取 `primary_hover`；
- 光标进入任一圆点热区时容器变为手型，离开恢复箭头。

因此点击圆点之间的空白、或圆点上下 12px 内都能命中，视觉间距和圆点大小不受影响。

### 键盘导航

`XCarousel` 的焦点策略是 `Qt.ClickFocus`：点击组件一次即可用键盘，不会占用 Tab 顺序。

| 按键 | 行为 |
|---|---|
| `←` | 上一页（第一页时循环到最后一页） |
| `→` | 下一页（最后一页时循环到第一页） |
| `Home` | 跳到第一页 |
| `End` | 跳到最后一页 |

没有页面时按键忽略；其它按键交给父类处理。切页仍遵循 `_is_animating` 保护，动画进行中按键不会排队。

### 图片懒加载

`add_image_page()` 创建 `XImage` 时使用 `lazy=True`，不再在添加时一次性解码全部图片：

- `_preload_around(index)` 只预加载**当前页、前一页、后一页**三张；
- 触发时机：`add_page()` 添加新页后、`QStackedWidget.currentChanged` 切页后；
- `add_page()` 添加的普通控件不是 `XImage`，会被自动跳过；
- 页面第一次成为当前页（或相邻页）时才解码，首屏不会出现占位闪烁。

如果确实需要一次性加载全部图片（例如页数很少、希望切换零延迟），可以自行遍历：

```python
for i in range(carousel.get_page_count()):
    page = carousel.stack_widget.widget(i)
    if hasattr(page, "load_image"):
        page.load_image()
```

### 相关常量

以下为组件内部常量（不作为公开 API，可读不可改）：

| 常量 | 值 | 说明 |
|---|---|---|
| `INDICATOR_HIT_SIZE` | 24 | 圆点最小命中区边长 |
| `INDICATOR_WIDTH` / `INDICATOR_DOT_HEIGHT` | 8 / 4 | 圆点回退尺寸（token 缺失时使用） |
| `INDICATOR_ACTIVE_WIDTH` | 24 | 激活圆点回退宽度 |
| `INDICATOR_GAP` / `INDICATOR_BOTTOM` | 8 / 15 | 间距与底部留白回退值 |
| `INDICATOR_HEIGHT` | 45 | 指示器容器回退高度 |
| `ANIMATION_DURATION` | 500 | 动画时长回退值 |

## 注意

- 切页动画默认 500ms，期间 `get_current_page()` 仍返回旧页；`page_changing` 在开始时发，`current_page_changed` 在结束后发。
- `animation_duration=0` 时切页同步完成，`current_page_changed` 立即发出。
- 动画进行中再次调用 `set_current_page()` 会被忽略；组件 resize 会中断动画并立即落到目标页。
- 圆点热区、键盘导航、懒加载策略见上文「交互与性能优化」。
- `auto_play` 是可写属性，赋值等价于 `set_auto_play()`；鼠标进入暂停、离开恢复。

## 特性

- ✅ 基于 XImage 组件，自动获得所有图片特性
- ✅ **滑动切换动画（500ms，OutCubic 缓动）**
- ✅ 鼠标悬停时暂停播放
- ✅ 底部指示器点击切换
- ✅ 窗口 resize 时自动重绘
- ✅ **高 DPI 适配（Retina/4K）**
- ✅ **跨显示器 DPR 切换支持**
- ✅ **图片加载淡入动画**
- ✅ **智能缩放缓存**

## 高级特性

### 滑动切换动画

页面切换时自动播放滑动动画：

```python
# 自动播放，无需配置
carousel = XCarousel()
carousel.add_image_page("photo1.jpg", scale_mode="cover")
carousel.add_image_page("photo2.jpg", scale_mode="cover")

# 动画特性：
# - 持续时间：500ms
# - 缓动曲线：OutCubic
# - 方向：根据切换方向自动判断（左滑/右滑）
```

### 高 DPI 适配

基于 XImage 组件，自动适配高 DPI 显示器（Retina/4K）：

```python
# 无需额外配置，自动适配
carousel = XCarousel()
carousel.add_image_page("photo.jpg", scale_mode="cover")
```

### DPR 切换支持

窗口在不同 DPI 显示器间拖动时，自动检测并重新渲染：

```python
# DPR 1.0 显示器 → DPR 1.25 显示器
# 自动检测变化，重新渲染，保持清晰
```

### 图片加载动画

每张图片加载完成后自动播放淡入动画（300ms）：

```python
# 自动播放，无需配置
carousel.add_image_page("photo.jpg", scale_mode="cover")
```

### 智能缩放缓存

大图缩放后自动缓存，避免重复计算，提升性能：

```python
# 首次加载：计算缩放并缓存
# 后续绘制：直接使用缓存
# 窗口 resize：自动更新缓存
```

## 架构说明

XCarousel 内部使用 XImage 组件作为页面，因此自动继承 XImage 的所有特性：

- 懒加载
- 图片缓存
- 右键菜单（保存、复制、刷新）
- 圆角处理
- 主题适配
- 错误处理
- 占位图
