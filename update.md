# 2.1.9
---
## XComboBox 弹出动画修正
- 去掉 Qt 自带的组合框弹出滚动动画：Windows 下 `Qt.UI_AnimateCombo` 默认开启，`QComboBox::showPopup()` 内部会执行 150ms `qScrollEffect`；现在在 `super().showPopup()` 期间临时关闭该效果并在 `finally` 恢复为原状态，避免动画与自绘圆角透明弹层冲突产生闪烁/残影等异常
- 保留 6px 弹层偏移：普通弹层继续在 `showPopup()` 后下移 6px；搜索补全弹层原来用 `QTimer.singleShot(0)` 延迟一帧再下移，改为在 `QEvent.Show` 中同步下移，消除可见跳动

# 2.1.8
---
## XNavTree 收起分组修复
- 修复 XNavTree 收起包含当前选中项的分组后被立刻重新展开：`_restore_active_selection()` 现在检查 `_active_item` 的祖先链，若存在已收起的祖先则不调用 `setCurrentItem()`（Qt 会自动展开祖先），改为 `clearSelection()` + `_active_item.setSelected(True)` 仅恢复当前项选中高亮；祖先全展开时保持原有 `setCurrentItem + setSelected` 行为
- `tools/compat_smoke.py` 新增真实鼠标点击回归：收起箭头/分组文字、选中高亮仅保留当前项、展开后恢复 currentItem 与滚动定位、收起后点击其他导航项正常发出 changed

# 2.1.7
---
## 主题切换性能 P2（动画与首帧）
- ThemeTransitioner 改为不透明双图遮罩（`WA_OpaquePaintEvent`）：切换后捕获新主题外观，动画帧只绘制旧图/新图裁剪，不再每帧触发底层窗口树重绘；528 控件 1300×852@1.5x 窗口动画从 8 帧/最大间隔 88ms 改善到 29 帧/最大间隔 21ms
- 动画绘制去掉 `SmoothPixmapTransform`（1:1 pixmap 无需重采样），扫掠光带颜色在捕获新图时缓存，不再每帧查色
- 动画成本判定新增 `animation_enabled` 与 `animation_max_pixels`（默认 800 万设备像素）；新增 `theme_manager.set_animation_enabled(bool)` 开关，`animation_widget_limit` 保留
- 文档 `docs/Theme.md` 补充主题切换动画配置说明

# 2.1.6
---
## 主题切换性能 P1
- 按钮 QSS 按实际使用的 (variant, color) 组合裁剪（QSSLoader.load_theme_stylesheet 新增 button_combos 参数）：XPushButton 构造 / set_variant / set_color 时向 `theme_manager.register_button_style` 登记，QSS 只保留命中组合的规则；默认只在 solid/primary 的界面下按钮选择器 150 → 45，整份 QSS 528 → 423 选择器。新组合首次显示时由 `flush_button_style_combos()` 在 Show 前同步刷新一次
- `load_theme_stylesheet` 主题缓存命中时提前返回，跳过每次约 14–20ms 的变量字典重建
- 评估后否决的两个方案（留档）：按顶层窗口懒应用 QSS 会改变窗口自有 `setStyleSheet` 相对全局规则的优先级并破坏未显示窗口的尺寸计算；合并相同声明规则对 Qt 规则匹配无收益（选择器匹配数不变）

# 2.1.5
---
## 主题切换性能 P0
- `ThemeConfig.color()` 增加精确命中快路径与归一化查找表（`_token_key` 改为非正则实现并 lru_cache）；`Theme.semantic_color` 复用同一套查找表；QColor 文本解析结果缓存。单次 `theme_manager.color()` 约 175µs → 1µs
- checkbox / radio / switch / slider / progressbar 的 `_parse_color` 改为按需查询单个 token，不再每次构造 6 项颜色映射；200 个 checkbox 切换主题约 100ms+ → 32ms
- `XBorderOverlay` 收到 StyleChange / Polish 时只重绘，不再对每个控件 `setGeometry + raise_`；`sync()` 先比较几何再移动
- `set_theme()` 无论是否播放扫掠动画，都先冻结可见顶层窗口更新，`setStyleSheet` 与 `theme_changed` 回调产生的重绘合并为一次；728 控件模拟窗口 `set_theme` 370ms → 179ms，后续重绘 151ms → 67ms

# 2.1.4
---
## XComboBox 弹出首帧黑角
- 修复 XComboBox 在 Windows 11（Qt 6.7+ windows11 style）弹出瞬间露出黑色角：style 的 polish 会给下拉容器 QComboBoxPrivateContainer 挂 QGraphicsDropShadowEffect，此前在 super().showPopup() 返回后才清除，弹出首帧/窗口动画期间已画出阴影；现改为在 showPopup() 显示前 ensurePolished() 并清除，super() 后保留兜底
- 修复 _resources.py 使用 Python 3.10+ 的 `str | None` 注解导致 Python 3.8 下无法导入 xsideui：改为 typing.Optional

# 2.1.2
---
## zipimport 环境修复
- 修复 XI18N 内置译文在 zip 打包（如 BmScriptsBox 的 _pure_packages.zip）下静默失效：`Path(__file__).parent / "langs"` 定位在 zipimport 下恒为不存在，现改为 `importlib.resources.files("xsideui.i18n")` 读取包内 .qm 并按 bytes 加载（Python 3.8 无 files API，走 `zipimporter.get_data` 兜底）；bytes 加载不可用时回退真实目录路径
- bytes 加载后保留 `_lib_qm_bytes` 引用，防止 Qt 侧未持拷贝时缓冲被提前回收
- `base_lang_path` 语义不变；外部目录与 Qt 标准翻译逻辑不变；语言切换保持先 removeTranslator 再 installTranslator 的时序

# 2.0.1
---
## 高 DPI 修复
- 修复 Qt 6.8 下图标在 125% / 150% 缩放下模糊：`QIconEngine.scaledPixmap()` 的 `scale` 参数此前被忽略，图标按 1x 栅格化后被拉伸；现在按 `size * scale` 生成物理像素
- 修复标题栏 logo 在 125% / 225% 等分数缩放下右侧被裁切：DPR 改为由实际像素宽反推（`pix.width() / 18`），逻辑尺寸精确等于 QLabel，不再溢出
- XTableWidget 关闭 hover 高亮（`row_hover=False`）：`_init_ui()` 不再无条件 `setMouseTracking(True)`，否则系统样式会给单元格画 hover 背景；整行 overlay 默认也不创建，需要时显式传 `row_hover=True`
- 修复 XMenu 在 Qt 6.7+ Windows 11 下右下角出现黑色直角色块：windows11 style 的 `polish()` 会给菜单 popup 自动安装 `QGraphicsDropShadowEffect`（blur 3 / offset 3,3，QTBUG-134257），`NoDropShadowWindowHint` 无法移除它；`showEvent` 统一清掉 style 偷装的 effect（XComboBox 下拉容器已有同款处理）


# 2.0.0
---
## 破坏性主题 API 重构
- 删除 `ThemeColors` 和 `theme_manager.colors`
- 主题 JSON 删除 `colors`，改用 `seed + palette + semantic + components`
- 删除 `text_0/text_1/text_2/text_3/text_disabled` 旧 token
- 删除 `bg_0/bg_1/bg_2`、`fill`、`border`、`shadow`、`text_inverse`、`code_*` 旧字段
- 删除 `bg.elevated`、`fill.subtle`、`fill.neutral`、`fill.disabled` 兼容 token
- QSS loader 删除旧变量和 `*_alpha_*` 兼容变量
- 新增 `theme_manager.seed`、`seed_color()`、`color()`
- `XColor.TEXT_1/2/3` 重命名为 `TEXT_PRIMARY/SECONDARY/TERTIARY`
- 修复 XWidget 最小化后从任务栏恢复不可见：不再在 hideEvent 中把窗口透明度设为 0
- 修复 XWidget 在 Windows 11 下隐藏后再次显示时 DWM 圆角丢失的问题
- 修复标题栏 logo 在 125% / 175% / 225% 等分数缩放下被重复缩小导致模糊：物理像素尺寸改为统一四舍五入
- 修复 XGroupBox 标题文字整体落在顶边下方：边框顶边现在穿过标题文字中心，并修正 title 的 `top center` 拼写
- `XIcon.icon()` 改为 live QIconEngine：主题颜色和 DPR 在绘制时解析，QListWidgetItem / QTableWidgetItem / QTabWidget / QComboBox / QAction 等无需组件自行刷新
- `XIcon.pixmap()` 保持静态快照语义；QLabel、XImage、空状态等 pixmap 场景单独刷新
- XMenu、list/listview/table item 图标不再需要保存 XIcon 规格或重建 QAction/QListWidgetItem 图标
- 修复 `xmenu_example.py` 混用 `xsideui` 与 `src.xsideui` 导致 `XIcon` 类身份不一致、被误传给 QAction 的 TypeError
- XMenu 图标参数改为鸭子类型识别，兼容重复导入产生的 XIcon 类对象
- 修复 XCollapse 展开后主题切换把 DOWN 箭头还原成 RIGHT：改用 `set_x_icon()`
- 修复 XNotif 主图标保存已解析 hex 导致主题切换不更新：改为保存语义 token
- XListWidget / XListView / XTableWidget 空状态图标监听主题切换刷新
- 标题栏默认 logo 保存 `IconName.XSIDEUI` 并在主题切换后重建；外部切换主题时同步 MOON/SUN 按钮
- 深色 `danger` seed 调整为 `#c24a4a`，降低高饱和红色刺眼感
- 同步重建深色 error 10 级色板
- 深色 `success` seed 调整为 `#4b8f4b`，降低亮绿色刺眼感
- 同步重建深色 success 10 级色板
- 浅色 `bg.canvas` 调整为 `#f2f3f5`，标题栏/导航栏保持 canvas，内容区使用 surface
- `XWidget` 内容容器默认使用 `bg.surface`；`XTabWidget` 内容面板同步为 surface
- `XNavTree` / `XNavSimple` 导航背景显式使用 `bg.canvas`，确保标题栏、导航栏比内容区更深
- 主色加深：浅色 `#1677ff`、深色 `#4c8dff`（原 `#409eff` 白字对比仅 2.78:1），同步重建 primary 浅/深色板与 `border.hover` / `border.focus` / `fill.selected` / `focus.ring`
- 浅色 success/warning/danger 切换为 Element Plus `#67c23a/#e6a23c/#f56c6c`
- info 切换为中性灰 `#909399`，新增中性 info 10 级色板
- 深色 warning 调整为 `#b88230`；深色 info 使用 `#909399`
- 文本层级切换为 `#484B4F/#606266/#909399/#c0c4cc`，深色为 `#A8ABB2/#a3a6ad/#8d9095/#6c6e72`
- `icon.default/secondary/tertiary/disabled` 与文本层级同步
- 修改主色不再联动 `info` seed 和 info 色板
- 所有组件内部颜色读取迁移到 seed / semantic
- 修复标题栏按钮在深色模式下图标变黑：改用 `icon.secondary` 等不透明图标 token
- 修复 CheckBox / RadioButton 在深色模式下文字和边框变黑：绘制时使用 QColor 语义色
- CheckBox / RadioButton 边框统一使用默认文字色 `text.primary`，禁用态使用 `text.disabled`
- Radio / CheckBox 未选中边框使用 `text.primary`，选中态边框恢复当前强调色
- List / ListWidget / Table 选中态统一为淡背景 + `text.primary` 文本 + 主色图标
- List / ListWidget 选中项增加左侧 3px 主色选择条，Table 保持整行背景
- List / Table 左侧选择条高度按行高 20% 内缩，避免过高
- List / ListWidget 分割线改为铺满整行，不再保留左右内边距
- 修复 Badge 在 `secondary/tertiary` 语义色下绘制变黑：使用安全的 QColor 解析
- Badge 边框和文字改用 `text.inverse`，不再写死白色
- 修复 XNotif 关闭按钮图标在深色模式下变黑：按钮图标统一走 `icon.secondary`
- 修复 XSwitch 深色拇指、XSlider / XProgressBar 自定义 secondary/tertiary 颜色变黑
- XNavTree 主图标改用 icon token，避免 QColor 直接进入 SVG 重着色
- `XTableWidget` 新增 `select_mode`（`row` / `cell`）和 `hover_mode`（`none` / `row` / `cell`），`row_hover` 保留为兼容参数；默认仍为整行选中、无 hover
- 表格选中与 hover 改为 delegate 一次绘制整行，删除 `_RowHoverOverlay` / `_RowSelectionOverlay` 与 `_paint_selection_filler`：修复逐格拼接的竖缝、hover 覆盖选中条/分隔线、hover 行由全局鼠标位置推导导致的错位
- 表格 QSS 的 `::item:selected` / `::item:hover` 背景改为透明，斑马纹改由 delegate 绘制；选中行/选中格不再叠加 hover 底色
- 修复 `XTableWidget` 鼠标移到其他行时选中行底色闪烁：整行底色改到 `paintEvent` 中、item 绘制之前统一铺一次，不再只在首列 delegate 里画并改写裁剪区（局部重绘时非首列会被清成背景色）；hover 变化只失效 old/new 两行
- 新增 `fill.row_alternate`（浅色 `rgba(0,0,0,0.02)` / 深色 `rgba(255,255,255,0.04)`），斑马纹与 hover、选中形成三档；深色 `fill.row_selected` 调整为 `#3a3a3a`
- `XListView` 斑马纹改用 `fill.row_alternate`，并屏蔽调色板 `AlternateBase`，避免与 delegate 底色叠加
- 列表 / 表格行选中底色统一为中性 token `fill.row_selected`（浅色 `#f2f2f2` / 深色 `#333333`），比 hover 的 `fill.hover` 深一档；按钮等控件仍用 `fill.selected`
- `XListView` / `XListWidget` 的 hover 底色同步改用 `fill.row_hover`，QSS `::item:hover` 置空，避免和 delegate 重复叠色
- 新增 `fill.row_hover`（浅色 `#f5f5f5` / 深色 `#313131`），`fill.row_alternate` 改为不透明 `#fafafa` / `#282828`：行状态色不再用半透明 token，避免被重复绘制叠深、看起来像「只有单元格 hover」
- `XImage` / `XTitleBar` 的 `screenChanged` 连接改为按窗口句柄比对：窗口句柄变化（重设父窗口、重建窗口）时自动断开旧句柄并重连，跨屏 DPR 变化不再丢失通知
- `XImage` 缓存增加按字节淘汰：除 128 条上限外，总占用超过 64 MB（`_IMAGE_CACHE_MAX_BYTES`）时丢弃最旧条目，至少保留最新一张
- `XImage` 缓存增加文件签名校验（`mtime_ns + size`）：文件被替换后再次加载会自动失效重读，不再需要手动右键刷新
- `XImage` 点击语义调整：`clicked` 改在左键释放时触发，位移超过 `QApplication.startDragDistance()` 或释放点不在控件内则不触发，避免滚动/拖动误点
- `XImage` 右键菜单国际化：保存 / 复制 / 刷新及保存对话框标题、文件过滤器改用 `tr()` + `XI18N.x_tr()`，并在 `i18n/langs/{zh_CN,en_US}.ts` 补充条目、重新生成 `.qm`
- `XImage` 懒加载定时器改为按需启停：未显示不创建定时器，`hide()` 停止轮询，显示时立即检查，加载成功/失败后停止，避免隐藏图片长期以 2Hz 轮询
- `XImage` 修复：`showEvent` 不再清空加载失败的错误状态（之前 hide/show 会把错误图标变回占位图）；淡入动画改为单实例，换图时停掉并释放旧动画，结束后自动 `deleteLater`，避免多段动画同时改写 `_opacity` 造成闪烁
- smoke 新增 XImage 用例（错误状态在 hide/show 后保留、连续 set_source 不产生多个运行中的淡入动画）
- `XCarousel` P3：圆点点击热区扩大到 24×24（视觉尺寸不变，由指示器容器统一命中并处理 hover）；新增键盘导航（←/→/Home/End，`ClickFocus`）；图片改为懒加载并按「当前页 ± 1」预加载
- `XCarousel` P2：指示器尺寸/间距/底部留白/圆点圆角/动画时长全部进 `components.carousel` token（`indicator_width`、`indicator_height`、`indicator_active_width`、`indicator_gap`、`indicator_bottom`、`indicator_area_height`、`indicator_radius`、`animation_duration`），主题切换会重新应用；构造参数 `animation_duration` 显式传值时优先
- `XCarousel` P1：新增 `add_page()` / `remove_page()` / `clear()` / `set_animation_duration()` 和 `page_changing` 信号；`animation_duration=0` 时同步切页；删除页后指示器按布局位置取索引，不会错位
- `XCarousel` 修复与加固：越界/同页索引返回 False 不再触发无效动画；两条滑动动画合并为 `QParallelAnimationGroup`，resize 或中断后可复位状态；`auto_play` 改为可写 property，新增 `set_auto_play()` / `is_auto_playing()` / `set_interval()`；指示器首次显示即贴底；圆点点击改在 `mouseReleaseEvent`，点击当前页不再重置计时；焦点暂停只对本窗口内的输入控件生效
- smoke 新增 XCarousel 用例（越界索引、动画完成、指示器数量/激活态、自动播放开关、resize 中断、圆点点击）
- 修复真实窗口下选中行比预期深一档、列边界出现 1px 竖线：Qt 样式会在 item 之上叠一层半透明选中高亮并在单元格边缘描边；整行底色改为在 delegate 内先填充、再清掉 `State_Selected` / `State_MouseOver` 交给样式画文字，最后一列右侧留白仍在 `paintEvent` 里补
- 修复高版本 PySide6（6.12 实测）选中行被系统高亮覆盖成蓝色：`XTableWidget` 调色板 `Highlight` 置为透明，`HighlightedText` 跟随正文色，底色完全由组件绘制
- 修复 PySide6 6.8+ 导入崩溃：`utils/qt_compat.py` 不再用 `from PySide6.QtCore/QtGui/QtWidgets import *`（6.8 下连续星号导入会触发 access violation），改为逐模块复制公开名字，对外导出不变
- `tools/compat_smoke.py` 新增表格底色像素回归：选中行 / 悬停行 / 单元格选中，避免高版本 PySide6 绘制差异悄悄回归
- 新增 `border.row` token，列表 / 表格行间分割线改用它（浅色 `#ebeef5` / 深色 `#363636`）：白底可见，hover / 选中行内对比仅 1.09，接近 Element 的悬停观感
- 修复 `XTableWidget` 选中行底色只铺到最后一列、右侧留白仍是白色的问题（新增 `_paint_selection_filler`），列表与表格选中态现在一致
- `XBorderOverlay` 外框默认改为 1 物理像素：不再按 1 逻辑像素随 DPI 放大（150% / 200% 下原来是 2px）；显式传 `width_logical` 的虚线边框（如 XUpload）仍按逻辑像素换算
- 列表 / 表格分割线改为设备像素绘制（新增 `utils/border.py::draw_hairline`）：100%~200% 缩放下都只占 1 物理像素，D9D9D9 实心线不再在 125% 变成 2px
- `XTableWidget` 表头底线与行间线不再使用 QSS `border-bottom`，改由 painter 绘制；斑马纹样式保持不画行线
- 修复 `XDialog` 及其子类按回车会直接关窗：标题栏按钮不再作为默认按钮（`setAutoDefault(False)` + `NoFocus`）
- `XMessageBox` 确定按钮设为默认按钮，`information()` / `ask()` 回车 = 确定（`ask()` 返回值由 `Rejected` 变为 `Accepted`）
- 版本升至 `2.0.0`

# 1.4.0
---
## 设计系统重构
- 新增 `docs/UI_GUIDELINES.md`，默认视觉基准切换为 Ant Design 5 Compact
- 浅色/深色主题替换为 Ant Design 5 色板和语义色
- 新增 `primary/success/warning/error/info/neutral` 10 级色板
- 新增 `ThemeConfig.palette`、`semantic`、`components`
- `theme_manager` 新增 `palette`、`semantic`、`components` 属性
- 新增自定义主题 seed 生成能力，支持显式色板覆盖
- 主题 JSON 新增语义色和组件 token
- QSS 支持色板、语义色和组件 token 变量
- 选中态背景切换为色板 selected 语义
- 默认主色切换为 `#1677ff`，深色主色为 `#1668dc`
- 移除 QSS 和组件内剩余的常见硬编码颜色
- 修复 `ThemeConfig.with_primary_color()` 色板和选中态同步
- 更新 `docs/Theme.md`、`docs/index.md`、`README.md`

- QSS 旧 alpha token 全部迁移到语义色/色板，QSS 不再包含硬编码颜色
- 新增 `primary/success/warning/danger/error/info` hover/active/disabled 状态 token
- 新增 `semantic_color()`、`component_token()`、`palette_color()` 读取接口
- 补全 button/input/list/table/nav/dialog/popover/menu/card/badge/pagination 等组件 token
- QSS 缓存纳入 palette、semantic、components，修复自定义主题 token 更新后样式不刷新
- 新增 `example/design_system_preview.py`，覆盖色板、字体、间距、控件、状态、图标和明暗主题
- 更新 `docs/Theme.md`、`docs/UI_GUIDELINES.md`、`docs/XIcon.md`
- 背景收敛为 `bg.canvas` + `bg.surface` 两层，`bg.elevated` 作为 surface 别名
- 标题栏改用 `bg.canvas`，导航栏透明，不再用 surface 形成额外色块
- `XDialog` 标题栏透明，继承对话框 surface，避免与内容区出现上下色差
- 新增 `fill.track`，统一 Slider / Switch / ProgressBar 轨道
- 卡片头、折叠头、列表 alternate、表格斑马纹改用 surface / fill.hover
- 输入框、按钮、代码块、菜单、浮层统一 surface，禁用态统一 canvas
- 清理 QSS 中 `bg_elevated`、`fill_subtle`、`fill_neutral`、`fill_disabled` 作为普通背景的用法
- `XColor.TEXT_1` 默认色：浅色 `#333333`，深色 `#d9d9d9`
- 统一输入类控件 hover：XLineEdit / XComboBox / 日期 / 时间 / 数字输入框均使用 `border.hover`
- `XArrowButton` 统一绘制 `fill.hover` / `fill.pressed` 背景
- 输入框辅助图标统一使用 `icon.secondary`，hover 仅改变背景
- 新增组件级 `background` API，支持 `surface / canvas / transparent / #RRGGBB`
- `XWidget` 新增 `content_background` / `set_content_background()`
- 容器、输入、列表、表格、菜单、Popover、通知、Dialog 均可实例级覆盖背景
- 浅色 `text.primary` / `icon.default` 调整为 `#333333` 进行对比度视觉测试

# 1.3.24
---
## 图标默认颜色
- `XColor` 新增 `TEXT_1`、`TEXT_2`、`TEXT_3`、`TEXT_DISABLED`
- 图标主题解析支持 `text_1` 等正文语义色
- `XIcon()`、`XIcon.get()`、`XIcon.reset()` 默认统一为 `XColor.TEXT_1`
- 浅色默认 `#4e5969`，深色默认 `#c5c5c5`
- 修复 `XIcon.reset()` 后颜色变成 `None`
- `XListView` 普通图标默认 `TEXT_1`，选中态 `PRIMARY`，尾部图标 `TEXT_2`
- 文档补充默认图标颜色说明

# 1.3.23
---
## XListView / XListWidget
- 新增 `XListItemRole` 富内容角色协议：副标题、描述、徽章、尾部图标
- 角色从 `Qt.UserRole + 1000` 开始，不占用 `Qt.UserRole`
- 新增 `XListBadge`，支持 `XColor`、十六进制颜色、多个徽章从右向左排列
- `item_paint` 支持单行/双行/三行自动布局、徽章、尾部图标、行高和禁用透明度
- 支持 `Qt.SizeHintRole` 行高覆盖，默认 48/64/80
- `XListView` 新增行高配置、分隔线、空状态 API 和模型空状态联动
- `XListView` 设置 `setUniformItemSizes(False)`，支持混排行高
- `XListWidget` 单行默认行高保持 44px，沿用统一绘制器
- 图标按目标 DPR 绘制，避免高 DPI 裁切
- 顶层导出 `XListItemRole` / `XListBadge`
- 更新 XListView 文档和 smoke 回归

# 1.3.22
---
## 箭头图标
- 修复 XComboBox 下拉箭头右侧/底部被裁切的问题
- `XArrowButton` 改为按目标 DPR 显式获取 pixmap 并用 `drawPixmap` 绘制，不再依赖 `QIcon.paint` 自动选图
- 同步覆盖 XSpinBox、XDateEdit、XTimeEdit、XDateTimeEdit 的上下箭头
- XNavTree 的节点图标和展开箭头改用同一套目标 DPR pixmap 绘制
- smoke 增加 XComboBox 各尺寸箭头右侧/底部裁切回归

# 1.3.21
---
## XLabel
- 字体不再通过 QSS 设置，改用经过字体族校验的 QFont
- 修复不存在的 `PingFang SC` 字体优先匹配导致的字体回退
- 默认字间距从 `0.3px` 改为 `0`，避免子像素字形定位造成粗体边缘发虚
- H1 使用实际 Bold 700；H3/H4 字重与文档、实现统一为 500/400
- QSS 仅保留颜色、背景和文本装饰，字体族/字号/字重由 QFont 管理
- 主题切换、`set_style()`、`set_weight()`、`set_font_size()` 后重新应用 QFont
- smoke 增加默认/预设字间距和 QSS 字体回归

# 1.3.20
---
## 边框
- 修复 125% 下底边/右边仍偶发被裁切的问题
- 边框外框改为按实际可绘制边界向内 floor 取整，不再越过窗口表面
- 圆角半径改为浮点物理半径，不再单独整数化
- 实线/虚线统一使用 1 物理像素中心线描边
- `XBorderOverlay` 的 gap 裁剪同步使用 floor 对齐
- smoke 增加 340x34、121x40、120x41、160x33 等尺寸的 125% 边框完整性回归

# 1.3.19
---
## 边框
- 修复 125% 缩放下部分控件底部/右边框被裁切的问题
- 物理尺寸改用与 Qt backing store 一致的半入舍入，不再向上取整越界
- 实线边框由填充圆环改为 1 物理像素中心线描边，圆角厚度更均匀
- 圆角半径按物理像素对齐，中心线半径为外半径减去半个边框宽度
- `draw_dashed_border()` 同步中心线逻辑
- GroupBox gap 裁剪使用同一套半入物理像素对齐
- smoke 增加 121x40、120x41、160x33 等非整数尺寸的边框完整性与 125% 回归

# 1.3.18
---
## 边框
- 修复 `XBorderOverlay` 在 125% 缩放下右边框、底边框和圆角出现半像素锯齿的问题
- 外框、内框和四个圆角半径统一对齐到设备像素
- 物理宽度使用向上取整，避免浮点尺寸把右边框挤到最后一个像素之前
- `draw_dashed_border()` 同步物理像素对齐，修复虚线/上传区边框
- `XBorderOverlay` 的 gap 裁剪区域同步对齐
- smoke 增加 1.25 DPR 右侧/底部边框完整颜色回归

# 1.3.17
---
## 图标系统
- 修复图标 DPR 缓存参数错位：`xicon_cache.set()` 的 `theme_aware` 与 `dpr` 绑定错误，导致不同 DPR 的图标互相覆盖
- 修复双屏 100% + 125% 下，100% 屏幕图标模糊的问题
- `XIcon.pixmap()` 新增 `target` 参数，支持从 QWidget / QWindow / QScreen 推断 DPR；未传时按光标所在屏幕推断
- `XIcon.icon()` 记录 DPR 签名，屏幕 DPR 集合变化时自动重建 QIcon
- `XIconEngine.create_icon()` 的 QIcon 缓存加入 DPR 签名
- `XTableWidget`、`XListWidget` 空状态图标按控件所在屏幕 DPR 生成，并在屏幕切换后刷新
- 修复 `XIconEngine.preload_icons()` 的错误参数调用
- smoke 增加 DPR 缓存污染、QIcon 24/30 尺寸和双 DPI 回归

# 1.3.16
---
## XNavTree
- 定位为复杂导航组件，补齐 P0 + P1 能力
- 修复 `indent` 未生效：Delegate 改为按 `self.indent` 计算层级缩进
- 修复 `text_size` 未生效：改用 `get_font_px()` 按像素应用字号
- 新增 `item_height` 行高配置、长文本省略和 tooltip
- 新增 `add_item()`、`update_item()`、`remove_item()`、`item_by_id()`、`get_item()`
- 新增 `current_id()`、`current_item()`、`set_current_id(emit=False)`
- 新增 `set_item_expanded()`、`expand_all()`、`collapse_all()`
- 新增 `set_item_visible()`、`set_item_enabled()`、`set_badge()`、`set_status()`
- 新增 `filter_text()` / `clear_filter()`，支持空状态
- 新增 `save_state()` / `restore_state()` 和批量刷新保留状态
- 父节点支持 `navigable` 配置；非导航父节点点击只展开/折叠
- 点击箭头只展开/折叠，点击文字才执行导航
- 支持鼠标点击、Enter、Space 激活；新增 `node_expanded` / `node_collapsed` 信号
- 新增 `context_menu_requested(item_id, global_pos)` 信号
- Delegate 支持徽标、状态点、禁用态和省略文本绘制
- smoke 增加 XNavTree API、过滤、状态恢复和空状态回归

# 1.3.15
---
## 滚动条
- 修复全局滚动条手柄圆角失效、显示为直角的问题
- 根因是 `6px` 宽手柄使用 `radius_s = 4px`，超过手柄宽度一半，Qt QSS 会退化为直角
- 垂直、水平手柄圆角改为 `3px`，125% 等高 DPI 缩放下仍保持圆角
- smoke 增加离屏渲染回归，检查手柄顶角不是全不透明

# 1.3.14
---
## XListWidget
- 空数据状态改为图标 + 两行居中文字
- 新增 `empty_subtext` 构造参数与 `set_empty_subtext()` / `empty_subtext()` API
- 新增 `set_empty_texts(text, subtext)`，一次配置两行文字
- 新增 `empty_icon` / `empty_icon_size` 构造参数与 `set_empty_icon()` / `empty_icon()` API
- `empty_icon` 支持 IconName、图标名、路径、QIcon、QPixmap、QImage、bytes；传 None 可隐藏图标
- 空状态主文字改用 BODY 样式，副文字使用 SECONDARY 样式，均居中显示

# 1.3.13
---
## XTitleBar
- 修复高分屏下标题栏 logo 只显示半边/被裁切的问题
- 此前把 `18 * dpr` 的物理尺寸传给 `QIcon.pixmap()`，Qt 又按 DPR 放大一次，逻辑尺寸变成 18*dpr
- 现改为按逻辑尺寸 18 请求，并校正到 `int(18*dpr)` 物理像素，保证标签内完整显示

## XComboBox
- 移除 Qt 6.8 为下拉弹层自动添加的 `QGraphicsDropShadowEffect`（offset 3,3 / blur 3 / #3f3f3f α180）
- `NoDropShadowWindowHint` 不会移除该效果，之前的浅色主题下弹层右侧/底部会出现黑边
- 保留 QSS 主题边框，搜索补全弹层行为不变

## XLineEdit
- 新增 `border_visible` 构造参数，默认显示边框
- 新增 `set_border_visible()` / `border_visible()` API
- 隐藏边框时同步关闭 QSS 边框和 `XBorderOverlay`，覆盖 focus / hover / error / success / readOnly / disabled 状态
- 重新显示时恢复原有状态边框逻辑

## 测试
- `tools/compat_smoke.py` 增加标题栏 logo 逻辑尺寸、下拉弹层阴影和 XLineEdit 边框回归

# 1.3.12
---
## 兼容性
- XDialog 标题栏拖拽改用 `mouse_global_pos()`，PySide6 下不再依赖弃用的 `globalPos()`
- XTableWidget 行 hover 改用 `mouse_pos()`，兼容 Qt5 / Qt6
- XNavSimple 重复显示时不再对未连接信号执行 `disconnect`，消除 `RuntimeWarning`
- menu / messagebox / upload / image 统一使用 `exec_dialog()` / `exec_menu()`

## XDialog
- 公开 `SHADOW_MARGIN` 与 `XDialog.SHADOW_MARGIN`
- 新增 `resize_content()` / `set_content_minimum_size()`
- 新增 `content_size()` / `content_rect()` / `content_global_rect()`
- 固定内容尺寸、贴父窗口或屏幕边缘定位时不再需要手动计算 18px 阴影边距

## XWidget
- 新增 `first_show_fade` / `auto_size_on_first_show` / `center_on_first_show` 开关
- 新增 `show_animation` / `show_duration` / `show_offset`：隐藏后再次显示时播放淡入 + 上浮
- 新增 `stop_show_animation()` / `is_show_animating()`
- `hideEvent` 停止唤起动画并恢复到目标位置，避免位置漂移

## XNavSimple
- 新增 `XNavSimple.DEFAULT_RAIL_WIDTH` 与 `rail_width()`

## XTableWidget
- 新增 `row_hover` 参数（默认 True）；设为 False 时不创建整行 hover 覆盖层

## 测试
- `tools/compat_smoke.py` 增加：XDialog 拖拽、XTableWidget hover、XNavSimple 重复显示无警告、XWidget 动画停止、XDialog 内容尺寸 API

# 1.3.12
---
## XImage
- 修复跨不同 DPI 屏幕移动时缩放缓存未重建导致图片模糊
- 增加窗口 `screenChanged` 监听和绘制时 DPR 变化兜底
- 主题切换不再错误清空图片缩放缓存
- 懒加载改为按 `visibleRegion()` 判断，滚动区域外图片不会提前加载
- 加载失败统一发出一次 `error` 信号
- 实现 `alt` 备用文本绘制
- 右键刷新会移除对应路径缓存，解决文件替换后刷新无效
- 图片缓存改为 128 项 LRU
- 统一图片缩放绘制使用平滑变换
- 修正文档中 `lazy` 默认值和 `min_size` 示例
- 增加 XImage 懒加载/错误回归测试

# 1.3.11
---
## XTableWidget
- 新增整行 hover：鼠标经过时按所有可见列合并绘制整行背景
- 通过 viewport 事件过滤跟踪 hover 行，滚动、缩放、列宽变化时同步更新
- 选中行不重复叠加 hover，保留现有选中样式
- 修复 `headers` 构造参数未创建对应列数的问题
- `tools/compat_smoke.py` 增加表格整行 hover 与列数回归
- 更新 XTableWidget 文档说明

# 1.3.10
---
## XIcon
- 扩展多 DPR 图标变体，覆盖 225% / 250% / 275% / 300% / 350% / 400% 缩放
- `icon()` 合并当前所有屏幕的实际 DPR，避免高分屏切换到未覆盖 DPR 时放大模糊
- `pixmap()` 未指定 DPR 时使用当前主屏 DPR
- 标题栏 logo 改为按 `devicePixelRatioF()` 获取图标，修复 PySide2 高 DPI 下 logo 低清
- 标题栏监听窗口 `screenChanged`，跨不同 DPI 屏幕移动时重新生成 logo
- `XImage` 状态图标改用 `XIcon.pixmap(dpr)`，避免预乘尺寸后再二次缩放
- `create_icon()` 改为复用多 DPR 图标生成
- 补充 XIcon 高 DPI 文档与 smoke 回归

# 1.3.9
---
## XLabel
- 修复 Qt5 高 DPI 下自定义字号被手动乘以 DPR、默认 QSS 字号却未缩放的问题
- 字号统一按逻辑像素处理，DPR 缩放交由 Qt5 / Qt6 自身处理
- 自定义样式改用主题字体族，默认标签与自定义标签的字体族、宽度和行高保持一致
- 默认 QSS 标签统一使用 0.3px 字间距，与自定义样式保持一致
- 自定义字体族缺失时提供跨平台兜底字体
- 修复 `set_style()` 后旧的自定义颜色、字号、字重、装饰线残留问题
- XLabel 不再强制设置 `WA_TranslucentBackground`，避免影响文字抗锯齿；子标签仍由布局和 QSS 保持透明背景
- 同步修正 `docs/XLabel.md` 中 H3/H4/CAPTION/SECONDARY/DISABLED 的字号和字重
- `tools/compat_smoke.py` 增加默认/自定义 XLabel 字号一致性检查

# 1.3.8
---
## XWidget / XTitleBar
- 修复 Windows 启动时短暂出现原生窗口的问题
- 根因是 `XTitleBar.set_logo()` 在父窗口显示前调用了 `icon_label.show()`
- 初始构造时不再显式显示标题栏图标，交由布局和父窗口显示流程处理
- 运行中调用 `set_logo()` 时仅在标题栏已可见时显示图标
- 新增 `XTitleBar.showEvent()`，在标题栏显示后根据 `_logo` 恢复图标可见性

# 1.3.7
---
## XWidget
- 修复 Windows 首次启动时短暂出现原生窗口/原生标题栏的问题
- 首次显示前预挂载内容、计算尺寸并居中，避免先显示空白窗口
- 首次 ShowWindow 期间临时关闭 DWM 非客户区渲染，首帧绘制后恢复
- 移除启动阶段依赖窗口透明度隐藏的方案
- 保留 150ms 内容淡入及现有原生窗口动画

# 1.3.6
---
## 主题性能
- 图标增加懒主题失效机制，不再为每个 `XIcon` 实例连接主题信号
- 图标重着色与 SVG 渲染器增加按 `(图标, 颜色)` 缓存
- `XLineEdit`、`XNavTree`、`XBadge`、`XImage` 改用池化图标，避免每轮主题切换重复创建 SVG
- 主题增加版本号，进度条缓存按版本只清理一次
- 主题切换增加自适应扫掠动画：默认超过 200 个可见控件直接切换，可通过 `theme_manager.animation_widget_limit` 调整
- 复杂窗口切换时批量暂停窗口更新，完成后统一恢复
- 内置 light / dark 主题在初始化阶段预加载，避免首次切换启动预加载线程
- 预加载线程不再在主线程执行 `wait()` 等待
- 本地 721 控件基准中，`set_theme(animate=False)` 从约 800ms 降至约 450ms，其中 QSS 全量重刷仍是主要剩余成本

# 1.3.5
---
## XDialog
- 修复扩大阴影边距后四角 `QSizeGrip` 落在透明区域，被 Windows 分层窗口点击穿透导致无法调整大小的问题
- 抓手改为透明绘制，由顶层在抓手区域绘制 `alpha=1` 的命中层，视觉不可见但可正常接收鼠标事件
- 四角缩放、关闭按钮点击和阴影显示现在可以同时正常工作

# 1.3.4
---
## XDialog
- 修复阴影被窗口边界裁切的问题，阴影缓冲区由 2px 调整为 18px
- 修复四角 `QSizeGrip` 覆盖标题栏与关闭按钮的问题，关闭按钮右上角现在可正常点击
- 初始化时同步设置窗口标题和窗口图标
- `logo=None` 现在真正不显示标题栏图标，也不设置窗口图标
- `set_logo()` 支持路径、IconName、图标名和 QIcon；传 None 可清除图标
- `XTitleBar` 新增 `show_logo` 参数，默认保持原有显示行为
- 修复无父窗口时对话框错误地出现在鼠标位置而非屏幕中心的问题
- 对话框居中时会限制在当前屏幕可用区域内，避免移出屏幕
- 阴影恢复改用挂在对话框下的单次定时器，避免关闭后回调
- 移除 `_is_maximized`、`_original_margins` 等未使用字段
- `tools/compat_smoke.py` 增加 XDialog 回归用例
- 更新 `docs/XDialog.md` 的图标与兼容接口说明

# 1.3.3
---
## XWidget / XTitleBar
- 修复最大化按钮返回 `HTMAXBUTTON` 后无法触发 Qt hover 的问题
- 标题栏按钮增加原生非客户区 hover 状态，由 `WM_NCMOUSEMOVE` / `WM_NCMOUSELEAVE` 同步
- 保留 Snap Layouts、按下状态和最大化/恢复原生动画
- 最小化、关闭、主题按钮的 Qt hover 行为不变

# 1.3.2
---
## XWidget / XTitleBar
- 恢复 Windows 原生最小化、最大化、任务栏恢复及双击标题栏过渡动画
- 保留 `WS_CAPTION` / `WS_SYSMENU` / `WS_THICKFRAME` 等窗口样式，继续通过 `WM_NCCALCSIZE` 隐藏原生标题栏
- 显式启用 DWM 窗口过渡（`DWMWA_TRANSITIONS_FORCEDISABLED=0`）
- 最大化时按当前显示器工作区修正客户区，避免 `WS_CAPTION` 导致内容溢出或遮挡任务栏
- 标题栏高度与现有无边框布局保持不变

# 1.3.1
---
## XWidget / XTitleBar
- 修复 `show_max=False` 时窗口状态变化访问不存在的 `max_button` 导致崩溃
- 修复首次显示前多次 `addWidget()` / `addLayout()` 只保留最后一个内容的问题
- 修复 `XTitleBar.set_logo()` 引用不存在的 `src.xsideui.icon.get_icon`，现支持路径、IconName、图标名和 QIcon
- 修复标题/logo 被误判为交互控件导致无法拖动窗口；自定义标题栏控件可通过 `titleBarInteractive` 属性声明交互
- 修复标题标签 objectName 与 QSS 不匹配，恢复 `QLabel#xtitlebartitle` 样式，并禁止标题文字被选中
- 实现 Windows 11 Snap Layouts：最大化按钮返回 `HTMAXBUTTON`，并保留点击模拟
- Windows 未最大化/还原时同步切换最大化按钮图标
- 非 Windows 平台改用系统原生窗口边框并隐藏自定义标题栏，避免 `windll` 导入和窗口行为异常
- 首次显示移除 100ms 空窗等待，立即挂载全部内容，并保留 150ms 淡入
- 窗口初始化时同步设置原生窗口标题
- `tools/compat_smoke.py` 增加 XWidget / XTitleBar 回归用例
- 更新 `docs/XWidget.md` 的跨平台、内容挂载、图标和标题栏交互说明

# 1.3.0
---
## 兼容性
- 全面兼容 PySide2 / PySide6：
  - 修复 QAbstractItemView.update() 在 PySide6 下被 update(QModelIndex) 遮蔽的问题
  - 新增 get_font_families() / get_translations_path() 跨版本助手
  - 修复 QFontDatabase 实例化、QLibraryInfo 枚举/路径、Signal(str).emit() 无参等 PySide6 崩溃点
  - 修复 i18n 内置语言目录指向错误，zh_CN / en_US 翻译现在能正常加载
  - 修复示例中 stateChanged 与 Qt.Checked 的枚举比较
- 新增 tools/compat_smoke.py 与 .github/workflows/compat.yml，覆盖 PySide2 / PySide6 双环境

## 边框与高分屏
- 新增设备像素对齐的 XBorderOverlay，按 1 物理像素绘制边框，修复 125% / 150% 缩放下圆角边框发虚、锯齿的问题
- 迁移 XCard / XHeaderCard / XGroupCard、XGroupBox、XDialog、XPopover、XNotif、XCollapse、XMenu、输入类、按钮、分页、上传等边框
- QSS 边框改为 transparent 仅保留布局，由 overlay 按状态绘制
- 修复 QSS 未定义变量，以及全局 QPushButton / QTableWidget 等选择器泄漏
- XCard 可点击卡片 hover 边框加深，普通卡片保持边框

## XNavSimple
- 重构 hover：改为居中方形 tile，hover / selected 不再随导轨宽度、图标尺寸拉伸
- 导轨宽度与图标尺寸解耦；默认导轨宽度 48px，set_icon_size() 仅在图标放不下时加宽
- hover 120ms、selected 150ms 过渡，图标颜色交叉淡入淡出
- 新增主题化动画 tooltip：300ms 延迟、120ms 淡入、80ms 淡出、自动避让屏幕边缘
- 移除全局 QToolTip 样式，避免影响 Slider 等其他组件
- 移除 XWidget.set_title_bar_height()，不再调整标题栏高度
- 示例导航栏宽度 36、item/tile 28，与标题栏 36 高度自然对齐

## 表单控件
- CheckBox / Radio / Switch 统一 H3 尺寸：行高 40/32/24/22，字体 15/14/12/11，控件高度 24/20/16/14
- 三者改为 QPainter 直接绘制，去除 pixmap 裁切与分数 DPR 锯齿
- CheckBox / Radio 统一边框宽度与填充环绘制，对勾线宽与边框一致
- 修复 Switch 缩略圆在 125% 下被裁切的问题，hover / 动画更平滑
- 修复 XLabel 自定义字号在 Qt6 下重复乘 DPR 的问题
- XLineEdit 修复 Qt6 ImMicroFocus 报错、IME 组合跟踪与清空按钮显示
- XLineEdit / XComboBox / XSpinBox / XDateEdit / XTimeEdit 等边框统一设备像素绘制
- 移除 XSwitch 冗余的 XI18N 信号连接，避免 PySide6 下销毁时堆损坏

## 列表
- XListWidget / XListView item 左右内边距改为 12px，QSS item padding 不再被误用
- 新增统一列表项绘制：图标、文本、省略、hover / selected / alternate
- XListWidget 分隔线左右缩进 12px，最后一项不绘制；XListView 保持无分隔线
- XListView.set_item_spacing() 修复为真正调用 setSpacing()
- XTableWidget 空状态改为 viewport 覆盖层，支持鼠标穿透与自动显隐

## 其他
- XArrowButton 图标尺寸与绘制矩形一致，修复下拉箭头模糊
- XTabWidget 使用 get_text_width()，修复 PySide6 QFontMetrics.width 崩溃及 Slot 报错
- 新增 tools/compat_smoke.py、CI 配置；补充主题、边框、尺寸相关文档
- 删除失效文档 docs/XTableView.md，修复文档图片大小写

# 1.2.0
---
* XListWidget 增加空状态与空状态文字 API

# 1.1.0
---
## 增加
- XCombobox 增加可搜索选项
- XUpload 增加图标支持参数

## 优化
- XUpload 修复已知BUG
- XDialog 修复关闭按钮显示方形的问题
- XLinedit 统一文字左侧内边距


# 0.9.7
---
## 增强
- XNavSimple 优化Item流畅度
- 优化QSS读取方法

# 0.9.6版本
---
## 新增组件
- XListView 新增列表视图组件
- XTextDivider 新增带文字分割线组件，导出到包顶层

## 增强
- XBadge 优化销毁机制
- XTable / XImage / XSwitch 整体优化
- 优化 Win10 下窗口阴影效果
- XImage 修复衍生问题

## Bug 修复
- XNotification: 修复关闭按钮不显示时右侧缺少边距的问题
- XNotification: 图标尺寸从 20 调整为 18，视觉更协调
- XCarousel: 修复程序强制关闭时定时器引发的 KeyboardInterrupt / RuntimeError
- XDialog: 调整 parent 参数至第一位，兼容 `super().__init__(parent)` 默认写法

## 重构
- XTitleBar: 标题栏按钮改为 `_TitleBarButton`（QPushButton 自绘），移除对 XPushButton 的依赖
  - 移除 eventFilter，悬浮/按下效果由 paintEvent 直接处理
  - 关闭按钮悬浮显示红色背景 + 白色图标
  - 所有按钮为直角绘制，解决 Win10 无边框窗口下按钮圆角不协调的问题