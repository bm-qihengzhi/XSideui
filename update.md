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