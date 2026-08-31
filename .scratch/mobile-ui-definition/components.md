# NewYoga V2 全局组件定义

Status: complete-target-inventory
Updated: 2026-08-25

## 1. 文档职责

本文只定义可复用组件、组件数量、变体、状态和复用边界。

- 页面清单见 [pages.md](pages.md)。
- 组件在流程中的使用规则见 [interaction-flows.md](interaction-flows.md)。
- 页面本身、纯布局分组、图标和一次性装饰不计入组件数量。

## 2. 组件总量

V2 全局目标需要 **67 个可复用组件**。Phase 2–5 契约要求的组件使用 `docs/frontend/page-component-map.md` 中的正式名称：

| 分类 | 数量 |
| --- | ---: |
| 应用壳层与导航 | 8 |
| 输入与操作 | 10 |
| 状态与反馈 | 6 |
| 业务展示 | 21 |
| 管理工作区专用 | 22 |
| 合计 | **67** |

67 是设计系统中的组件种类数，不是 Vue 文件数。角色差异、颜色、尺寸和状态用属性或权限配置表达，不复制为新组件。

## 3. 应用壳层与导航（8）

| ID | 组件 | 主要变体/状态 | 使用边界 |
| --- | --- | --- | --- |
| S01 | `MobileAppShell` | 学员、教练；安全区 | 所有登录后页面唯一外壳 |
| S02 | `SplashCanvas` | 有插画、无插画跳过 | 只用于启动缓冲 |
| S03 | `MobileTopBar` | 返回、标题、右侧动作 | 二级和三级页 |
| S04 | `MobileBottomNav` | 学员严格 4 项（课程、日程、档案、我的）；教练 6 项 | 只在一级页显示；学员首页和数据页不占底栏位置 |
| S05 | `PageHeader` | 标题、说明、右侧动作 | 一级页内容标题 |
| S06 | `ScrollContainer` | 普通、下拉刷新 | 页面滚动容器 |
| S07 | `StickyActionBar` | 单按钮、双按钮、保存状态 | 长表单和关键写操作 |
| S08 | `DataScopeIndicator` | 平台、公司、门店、本人 | 显示当前角色的数据范围；V2 不提供多角色切换 |

## 4. 输入与操作（10）

| ID | 组件 | 主要变体/状态 | 使用边界 |
| --- | --- | --- | --- |
| I01 | `PrimaryButton` | 默认、按下、加载、禁用 | 每个页面最多一个视觉主操作 |
| I02 | `SecondaryButton` | 线框、浅色、危险 | 次操作和取消 |
| I03 | `IconButton` | 默认、按下、禁用 | 返回、显示密码、媒体控制 |
| I04 | `TextField` | 文本、手机号、数字、多行 | 带标签、说明和错误信息 |
| I05 | `PasswordField` | 隐藏、显示、错误 | 登录和修改密码 |
| I06 | `SearchField` | 空、有值、清除 | 学员和记录搜索 |
| I07 | `FilterChipGroup` | 单选、多选、横向滚动 | 列表筛选；必须有当前选中态 |
| I08 | `SegmentedTabs` | 2–4 项 | 同一页面内容切换，不改变一级导航 |
| I09 | `RatingInput` | 1–5、未选、只读 | 学员反馈和课时完成评分 |
| I10 | `PrivateImageUploader` | 选择、逐张上传、成功、失败、重试、部分成功、放弃未绑定引用 | 每请求 1 个大于 0 且不超过 10 MiB 的 JPEG/PNG/WebP；purpose 固定四值；输出稳定引用数组；不传 object_id，不使用 URL 文本框 |

## 5. 状态与反馈（6）

| ID | 组件 | 主要变体/状态 | 使用边界 |
| --- | --- | --- | --- |
| F01 | `LifecycleStatusBadge` | active、disabled 及业务状态 | 公司、门店、教室、模板等生命周期 |
| F02 | `InlineNotice` | 信息、警告、错误、成功 | 与当前内容直接相关的持续反馈 |
| F03 | `Toast` | 成功、失败、信息 | 短暂反馈，不承载关键决定 |
| F04 | `ConfirmBottomSheet` | 普通、危险 | 取消预约、放弃编辑、退出等确认 |
| F05 | `AsyncPageState` | loading、empty、error、forbidden | 区分无数据、无权限和网络失败 |
| F06 | `FeaturePendingNotice` | 底部提示、页内提示 | 无端点能力隐藏或显示暂未开放 |

## 6. 业务展示（21）

| ID | 组件 | 主要变体/状态 | 使用边界 |
| --- | --- | --- | --- |
| D01 | `Avatar` | 图片、姓名首字、占位 | 学员、教练和账号统一使用 |
| D02 | `MetricCard` | 数值、百分比、趋势 | 只展示有明确口径的真实或派生数据 |
| D03 | `CourseCard` | 待上课、进行中、已结束、已取消 | 课程列表和首页任务 |
| D04 | `CourseSummary` | 学员视角、教练视角 | 课程详情头部 |
| D05 | `ScheduleDayStrip` | 选中、今日、有课程 | 课表和日程日期切换 |
| D06 | `AttendanceMemberRow` | 待登记、出勤、迟到、缺席、请假 | 教练点名页 |
| D07 | `StudentCard` | 正常、停用、需关注 | 教练学员列表 |
| D08 | `StudentProfileHeader` | 有头像、无头像；只读 | 学员详情头部 |
| D09 | `MembershipSummary` | 次卡、月卡、季卡、年卡、储值卡 | 显示开始日、到期日和余额；期限卡余额固定为 0；金额使用人民币分存储并按货币格式展示 |
| D10 | `TrainingPlanCard` | 进行中、暂停、完成、无规划 | 首页、数据页、学员详情 |
| D11 | `RecordCard` | 待填写、草稿、已完成 | 记录列表和首页任务 |
| D12 | `RecordTimeline` | 课程记录、训练动态 | 学员详情和动态页 |
| D13 | `RecordEditorSection` | 展开、收起、校验错误 | 记录主题、体式、评语、作业等分段 |
| D14 | `MediaCarousel` | 图片、视频、混合、空 | 记录详情只读媒体浏览 |
| D15 | `FeedbackSummary` | 未提交、本人可编辑、他人只读 | 每份课时档案最多一份反馈；学员可修改但不可删除 |
| D16 | `ProfileMenuItem` | 普通、含状态、危险 | “我的”页面入口 |
| D17 | `MembershipStatusBadge` | not_started、active、expiring、expired | 直接使用后端返回状态，不重复计算 |
| D18 | `MembershipChangeTimeline` | create、renew、replace、balance_correction、attendance_deduction、attendance_correction | 只读展示原因、操作人、时间和前后快照 |
| D19 | `AssessmentTimeline` | 按日期、录入人、只读状态 | 体测历史；绝不提供删除入口 |
| D20 | `AssessmentComparisonCard` | 两次同口径数值对比 | 只比较真实数值，不生成健康结论 |
| D21 | `PrivateMediaImage` | 原图、512px JPEG 缩略图、加载、失效、失败 | 使用稳定引用调用 access API；地址最长 5 分钟，过期重新获取，不写回业务字段 |

## 7. 管理工作区专用（22）

| ID | 组件 | 主要变体/状态 | 使用边界 |
| --- | --- | --- | --- |
| W01 | `AdminAppShell` | 平台、公司、门店 | 三类管理角色共用响应式壳层 |
| W02 | `AdminSidebar` | 展开、收起、移动抽屉 | 按角色和权限生成导航，不显示无权入口 |
| W03 | `Breadcrumbs` | 2–4 级 | 管理详情和编辑页返回路径 |
| W04 | `ScopeSelector` | 公司、门店、本人 | 仅展示用户有权选择的数据范围 |
| W05 | `DataTable` | 加载、空、错误、选择行 | 账号、人员、模板、预约、反馈等列表 |
| W06 | `TableToolbar` | 搜索、筛选、列设置 | 只开放 OpenAPI 支持的查询能力 |
| W07 | `CursorPagination` | 上一页、下一页、加载更多 | 适配后端 cursor 分页，不伪造页码 |
| W08 | `BulkActionBar` | 无选择、有选择、提交中 | 只用于后端明确支持的批量操作 |
| W09 | `EntityDetailSummary` | 只读、可编辑、停用 | 公司、门店、场地、账号等详情头部 |
| W10 | `EntityStatusControl` | 启用、停用、受限 | 状态操作必须显示影响与阻塞原因 |
| W11 | `EntityFormLayout` | 创建、编辑、只读 | 管理端长表单的分区布局 |
| W12 | `DetailDrawer` | 查看、选择、受控操作 | 代预约、分配教练等不需独立路由的任务 |
| W13 | `ScheduleCalendar` | 日、周；门店/训练师/场地视角 | 排课日历和冲突定位 |
| W14 | `ConflictMessage` | HTTP 状态与业务错误体 | 保留后端可操作原因，重点处理 409 |
| W15 | `AuditTimeline` | 状态变化、创建、取消 | 展示历史事实，不提供删除 |
| W16 | `DashboardPanel` | 平台、公司、门店 | 只展示有冻结口径的派生指标和待办 |
| W17 | `RoleScopedAction` | 当前角色、对象范围、动作 | 只控制界面可见性，后端仍最终鉴权 |
| W18 | `CompanyActivationPanel` | 合同、管理员、首次启用 | 新公司固定禁用，启用失败显示具体前置条件 |
| W19 | `WeeklyBusinessHoursEditor` | mon–sun 时间段数组 | 阻止跨日、乱序和重叠，不使用自由文本 |
| W20 | `RoomCapacityField` | 正整数、409 冲突 | 显示不能低于未结束场次容量的原因 |
| W21 | `CourseCostFields` | 次数成本、储值成本 | 两项都是最小值 1 的正整数；储值成本单位为人民币分，不接受小数元 |
| W22 | `MembershipEditorWithReason` | renew、replace、balance_correction；原因；可编辑字段 | renew 只改日期；replace 可改权益字段；balance_correction 只改余额；原因去空白后必须非空；提交期间防重复 |

## 8. 组件共同状态规范

### 8.1 写操作

所有触发写操作的组件必须支持：

`idle -> validating -> submitting -> success | error`

- `submitting` 时禁用重复提交。
- 成功反馈必须说明结果，并更新当前页面数据。
- 失败时保留用户已输入内容，错误贴近发生位置。
- 后端返回冲突时展示业务原因，不直接展示状态码或异常文本。

### 8.2 可访问性

- 可点击区域最小 44 × 44 px。
- 文字和背景对比度按 WCAG AA 设计；浅灰辅助文字不能承载关键内容。
- 颜色不能作为状态的唯一表达，必须同时使用文字或图标。
- 表单字段必须有可读标签；占位符不能替代标签。
- 键盘焦点、屏幕阅读器名称和错误关联必须在开发验收中检查。

### 8.3 动效

- 页面切换：200–300 ms 淡入或同层级轻位移。
- 按钮按下：`scale(0.97)`，不改变布局尺寸。
- 列表更新：只对新增或状态变化项做轻量过渡。
- 遵循系统“减少动态效果”设置。

## 9. 不应抽成组件的内容

- 只出现一次且没有状态或复用价值的装饰区块。
- 单个页面专属文案组合。
- 仅为复现 HTML 演示稿而存在的手机外框、系统状态栏和 Home Indicator。
- 用 emoji 代替产品图标的临时表达。
- 没有明确计算口径的统计卡或进度条。

## 10. 组件验收门槛

1. 67 个组件都有默认、交互、加载/禁用和错误适用状态。
2. 同一业务概念不出现两个命名不同但视觉和行为相同的组件。
3. 页面文档中的每个重复模式都能映射到本组件表。
4. 业务组件不直接决定路由；由页面流程编排跳转。
5. 组件不得提供当前角色无权执行的变体。
