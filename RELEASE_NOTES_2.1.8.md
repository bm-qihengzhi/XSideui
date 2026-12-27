# XSideUI 2.1.8

2.1.x 系列聚焦于 Qt 6.8 / 高 DPI 兼容、zipimport 打包环境修复、主题切换性能优化，以及 XNavTree / XComboBox / XMenu 等组件的交互问题修复。

> 2.1.x 不包含破坏性 API 变更，可从 2.0.x 直接升级。支持 Python 3.8+、PySide2 5.15+ / PySide6 6.0+；完整逐版本记录见 `update.md`。

## 亮点

- 修复 Qt 6.7+ Windows 11 `windows11` style 自动给菜单/下拉弹层挂载黑色投影导致的黑角（XMenu、XComboBox）
- 修复 zipimport 打包（如 `_pure_packages.zip`）环境下 XI18N 内置译文静默失效，并用单 `ZipFile` 句柄优化资源读取性能
- 主题切换性能完成 P0 / P1 / P2 三轮优化：颜色查找约 175µs → 1µs，按钮 QSS 按实际使用组合裁剪，切换动画改为不透明双图遮罩
- 修复 XNavTree 收起包含当前选中项的分组后被立即重新展开的问题
- 修复 Python 3.8 下因 `_resources.py` 使用 `str | None` 注解导致无法导入的问题

## 版本更新

### 2.1.8 — XNavTree 收起分组修复

- 修复 XNavTree 收起包含当前选中项的分组后被 `_restore_active_selection()` 立即重新展开：改为检查 `_active_item` 祖先链，存在已收起祖先时不再调用 `setCurrentItem()`（Qt 会自动展开祖先），仅通过 `clearSelection()` + `_active_item.setSelected(True)` 恢复当前项选中高亮，同时清除被点击分组行的残留选中态
- 祖先全部展开时保持原有 `setCurrentItem + setSelected` 行为，currentItem 恢复、滚动定位与键盘交互不变
- `tools/compat_smoke.py` 新增真实鼠标点击回归：点击箭头/分组文字收起、选中高亮只保留当前项、展开后恢复 currentItem 与滚动定位、收起后点击其他导航项正常发出 `changed`

### 2.1.7 — 主题切换性能 P2（动画与首帧）

- `ThemeTransitioner` 改为不透明双图遮罩（`WA_OpaquePaintEvent`）：切换完成后捕获新主题外观，动画帧只绘制旧图/新图裁剪，不再每帧触发底层窗口树重绘
  - 528 控件、1300×852@1.5x 窗口：动画从 8 帧 / 最大帧间隔 88ms 改善到 29 帧 / 最大帧间隔 21ms
- 动画绘制移除 `SmoothPixmapTransform`（1:1 pixmap 无需重采样），扫掠光带颜色在捕获新图时缓存；底图使用 Source 合成保留无边框窗口透明圆角
- 新增 `theme_manager.animation_enabled` / `set_animation_enabled(bool)` 动画总开关，新增 `animation_max_pixels`（默认 8,000,000 设备像素）成本上限；保留 `animation_widget_limit`（默认 200）
- `docs/Theme.md` 补充主题切换动画配置说明

### 2.1.6 — 主题切换性能 P1

- 按钮 QSS 按实际使用的 `(variant, color)` 组合裁剪：`QSSLoader.load_theme_stylesheet()` 新增 `button_combos` 参数，`XPushButton` 构造 / `set_variant` / `set_color` 时登记组合；默认 solid/primary 界面下按钮选择器 150 → 45，整份 QSS 528 → 423 选择器。新组合首次显示时自动同步刷新一次
- `load_theme_stylesheet()` 主题缓存命中时提前返回，跳过约 14–20ms 的变量字典重建（缓存命中约 0.09ms）
- 冒烟测试补充按钮 QSS 裁剪回归断言

### 2.1.5 — 主题切换性能 P0

- `ThemeConfig.color()` 增加精确命中快路径与归一化查找表（`_token_key` 改为非正则实现并 `lru_cache`）；`Theme.semantic_color` 复用同一套查找表；QColor 文本解析结果缓存。单次 `theme_manager.color()` 约 175µs → 1µs
- checkbox / radio / switch / slider / progressbar 的 `_parse_color` 改为按需查询单个 token，不再每次构造完整颜色映射；200 个 checkbox 切换主题约 100ms+ → 32ms
- `XBorderOverlay` 收到 `StyleChange` / `Polish` 时只重绘，不再对每个控件执行 `setGeometry + raise_`；`sync()` 先比较几何再移动
- `set_theme()` 无论是否播放扫掠动画，都先冻结可见顶层窗口更新，将 `setStyleSheet` 与 `theme_changed` 回调产生的重绘合并为一次；728 控件模拟窗口 `set_theme` 370ms → 179ms，后续重绘 151ms → 67ms

### 2.1.4 — XComboBox 弹出首帧黑角 / Python 3.8 兼容

- 修复 XComboBox 在 Windows 11（Qt 6.7+ `windows11` style）弹出瞬间露出黑色角：style 的 polish 会给 `QComboBoxPrivateContainer` 挂 `QGraphicsDropShadowEffect`，此前在 `super().showPopup()` 返回后才清除，弹出首帧/窗口动画期间已画出阴影；现改为在 `showPopup()` 显示前 `ensurePolished()` 并清除，`super()` 后保留兜底
- 修复 `_resources.py` 使用 Python 3.10+ 的 `str | None` 注解导致 Python 3.8 下无法导入 xsideui：改为 `typing.Optional`

### 2.1.3 — zipimport 资源读取优化

- 新增 `_resources.py`：统一读取包内资源（QSS / 主题 JSON / 内置 `.qm`），真实目录安装直接走文件路径；zipimport 环境使用进程级缓存的单个 `ZipFile` 句柄线程安全直读
- 避免 `importlib.resources` 在 zip 包上每读一个资源就重建完整目录索引的问题（BmScriptsBox 实测 41 个资源约 1 秒 → 首次约 8ms、后续 <1ms）

### 2.1.2 — zipimport 环境修复

- 修复 XI18N 内置译文在 zip 打包（如 BmScriptsBox 的 `_pure_packages.zip`）下静默失效：`Path(__file__).parent / "langs"` 在 zipimport 下恒不存在，现改为读取包内 `.qm` 并按 bytes 加载（Python 3.9+ 走 `importlib.resources.files`，3.8 走 `zipimporter.get_data` 兜底）；bytes 加载不可用时回退真实目录路径
- bytes 加载后保留 `_lib_qm_bytes` 引用，防止 Qt 侧未持有拷贝时缓冲被提前回收
- `base_lang_path` 语义不变；外部目录与 Qt 标准翻译逻辑不变；语言切换保持先 `removeTranslator` 再 `installTranslator` 的时序

### 2.0.1 — 高 DPI 与 Windows 11 样式修复

- 修复 Qt 6.8 下图标在 125% / 150% 缩放下模糊：`QIconEngine.scaledPixmap()` 的 `scale` 参数此前被忽略，图标按 1x 栅格化后被拉伸；现在按 `size * scale` 生成物理像素
- 修复标题栏 logo 在 125% / 225% 等分数缩放下右侧被裁切：DPR 改为由实际像素宽反推（`pix.width() / 18`），逻辑尺寸精确等于 QLabel，不再溢出
- `XTableWidget` 关闭 hover 高亮（`row_hover=False`）：`_init_ui()` 不再无条件 `setMouseTracking(True)`，否则系统样式会给单元格画 hover 背景；整行 overlay 默认也不创建，需要时显式传 `row_hover=True`
- 修复 XMenu 在 Qt 6.7+ Windows 11 下右下角出现黑色直角色块：`windows11` style 的 `polish()` 会给菜单 popup 自动安装 `QGraphicsDropShadowEffect`（blur 3 / offset 3,3，QTBUG-134257），`NoDropShadowWindowHint` 无法移除它；`showEvent` 统一清掉 style 偷装的 effect（XComboBox 下拉容器已有同款处理）

## 验证

- 自动化冒烟测试 `tools/compat_smoke.py`（离屏 `QT_QPA_PLATFORM=offscreen`）双环境通过：
  - Python 3.12.13 + PySide6 6.8.3
  - Python 3.8.10 + PySide6 6.6.3
- 新增回归覆盖：按钮 QSS 裁剪、主题动画开关与成本阈值、XNavTree 收起分组（真实鼠标点击）、XComboBox 弹出阴影清理时机、XI18N zipimport 翻译加载等

## 升级说明

- 无破坏性 API 变更，直接升级依赖版本即可。
- 主题切换动画可通过 `theme_manager.set_animation_enabled(False)` 关闭；如需在更大窗口启用动画，可调大 `theme_manager.animation_widget_limit`，或通过 `animation_max_pixels` 控制设备像素面积阈值。
- `dist/` 下已提供对应 wheel 与 sdist 产物（`xsideui-2.1.8-py3-none-any.whl`）。
