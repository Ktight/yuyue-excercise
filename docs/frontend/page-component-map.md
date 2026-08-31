# Phase 2–12 页面与组件实施清单

本清单描述前端“需要实现什么”，不规定视觉方案。页面只能调用 `openapi/backend-v2.json` 已存在的端点。

## 页面

| 路由建议 | 页面职责 | 必须实现的交互 |
|---|---|---|
| `/register/:registrationSlug` | G03 公开学员注册申请 | 先读取租户入口和正常门店；提交姓名、手机号、密码、主门店；202 后只保存一次性 tracking token 并进入结果页，不自动登录 |
| `/register/result/:applicationId` | G04 注册申请结果 | 使用 `X-Registration-Token` 查询 pending/approved/rejected；错误凭据按不可恢复结果处理；仅 approved 引导返回登录 |
| `/admin/users` | 账号列表与创建 | 名称/手机号搜索、角色筛选、互斥角色表单、按角色约束公司与主门店 |
| `/admin/registration-applications` | ADM14 注册申请列表 | 超管平台只读、公司管理员本公司、门店经理本门店；支持状态/门店/姓名手机号筛选 |
| `/admin/registration-applications/:id` | ADM15 注册申请审核 | 展示终态；pending 时公司/门店审核人可批准并填写完整初始权益，或填写非空原因拒绝；重复审核刷新终态 |
| `/admin/organizations` | 公司列表与生命周期管理 | 新建禁用公司、查看注册链接标识、启用/停用/删除冲突说明 |
| `/admin/stores/:id` | 门店和教室详情 | 结构化周营业时间、门店状态、教室容量/设施、停用后删除 |
| `/admin/course-templates` | 课程模板列表与维护 | 搜索、类别/状态筛选、费用正整数、启停、单张私有封面上传/缩略图/替换 |
| `/trainer/students` | 学员列表与创建 | 名称/手机搜索、门店/主教练/会员状态筛选、按教练门店范围创建 |
| `/trainer/students/:id` | 学员详情 | 固定四 Tab：基本信息、健康评估、上课记录、会员权益；当前主要训练师可编辑，历史授课训练师只读 |
| `/trainer/students/:id/assessments/new` | 新增体测 | 指标校验、最多 9 张独立上传、逐张状态与部分成功、只保存成功引用 |
| `/trainer/students/:id/assessments/:assessmentId` | 体测详情/编辑 | 显示录入人和归属；仅符合权限时编辑；不显示删除操作 |
| `/admin/schedules` | 排课日历 | 真实月/周日历网格切换、门店/训练师/课程类型筛选、状态与预约容量、场次详情入口 |
| `/admin/schedules/recurring/new` | 单次/周期排课 | 课程模板联动时长容量、门店联动教室、周几 1–7 去重升序、周数 1–52、整批失败提示 |
| `/admin/bookings` | 预约管理 | 场次预约名册、管理角色代预约/代取消；文案明确单条预约取消不等于整场取消 |
| `/trainer/schedule` | 训练师课表 | 月/周日历查看本人授课场次；不显示修改或取消整场入口 |
| `/trainer/schedule/:id` | 授课场次与预约 | 查看本人授课场次预约名册；为当前负责学员代预约；进入点名页 |
| `/trainer/schedule/:id/attendance` | 点名签到 | 未签到派生状态、单人/批量登记、整批回滚提示、请假与带原因更正、实时签到进度 |
| `/trainer/records` | T11 课时档案列表 | 按学员、场次、训练师、状态和日期查看；草稿进入编辑、完成进入详情 |
| `/trainer/records/create?attendance_id=...` | T12 课时档案编辑/新建 | 只从本人授课场次的出勤/迟到签到进入；主题、结构化体式、评分、标签、备注、作业、图片/视频；草稿与完成分离提交 |
| `/trainer/records/:id` | T13 课时档案详情 | 完整档案和短期媒体地址；完成不可退回；可将内容复制为个人模板 |
| `/trainer/records/:id/edit` | T12 课时档案编辑 | 仅原授课训练师；不允许更换签到、学员、场次或来源模板 |
| `/trainer/batch-record/:scheduleId` | T12 小班批量建档模式 | 服务端自动覆盖该场全部出勤/迟到学员；公共内容一次填写、逐人评分/评语/作业/标签覆盖；一键原子提交 |
| `/trainer/class-templates` | T14 课时模板列表 | 训练师管理个人模板并只读使用正常公司共享模板；范围/状态/课程类型筛选 |
| `/trainer/class-templates/new`、`/trainer/class-templates/:id/edit` | T15 个人模板编辑 | 训练师只维护自己的个人模板；停用后才允许删除且有历史时禁止删除 |
| `/admin/class-records`、`/admin/class-records/:id` | ADM33–ADM34 课时档案监督 | 管理角色按平台/公司/主门店范围只读，不代训练师编辑档案或媒体 |
| `/admin/class-templates`、`/admin/class-templates/new`、`/admin/class-templates/:id/edit` | ADM35–ADM36 公司共享模板 | 超级/公司管理员维护共享模板；门店经理仅列表/详情只读，不进入编辑路由 |
| `/admin/training-plans`、`/admin/training-plans/:id` | ADM32 训练规划监督 | 管理角色按平台/公司/学员主门店范围只读；支持学员、训练师、状态筛选，不显示写操作 |
| `/trainer/students/:studentId/training-plans` | T09 训练规划详情 | 当前主要训练师查看当前与历史规划、进度、评分周趋势及分页关联课时；原创建训练师可读历史 |
| `/trainer/students/:studentId/training-plans/new`、`/trainer/training-plans/:id/edit` | T10 训练规划编辑 | 仅当前主要训练师创建/维护；进行中与暂停互转、完成不可逆；仅未完成且无关联课时的规划可删 |
| `/trainer/feedback` | T16 学员反馈收件箱 | 查看本人授课场次或当前负责学员的单份反馈；按学员、训练师、感受和有无图片筛选，只读展示私有照片 |
| `/trainer/reports`、`/trainer/reports/new` | T17–T18 阶段报告列表/生成预览 | 仅当前主要训练师选择负责学员；支持近 4 周、近 8 周、全部、自定义周期；先取实时预览，再保存独立草稿版本 |
| `/trainer/reports/:id` | T19 阶段报告详情与发布 | 展示评分趋势和感受分布图；草稿可刷新、编辑和发布；发布时重新聚合冻结，已发布不可撤回或覆盖 |
| `/admin/feedback`、`/admin/feedback/:id` | ADM37–ADM38 反馈监督 | 管理角色按平台/公司/学员主门店范围只读，不能代学员填写、修改或删除 |
| `/admin/reports`、`/admin/reports/:id` | ADM39–ADM40 报告监督 | 管理角色按范围查看草稿和已发布版本及冻结快照，不显示生成、修改、刷新或发布动作 |
| `/admin/dashboard` | ADM01 管理工作台 | 根据后端 scope 展示指标、门店场地利用率柱状图、训练师授课量排名、会员净消耗和提醒；不在客户端扩大范围 |
| `/trainer/dashboard` | T01 教练工作台 | 展示个人指标、周平均评分折线、负责学员出勤率排名、今日课程和最近课时 |
| `/trainer/data` | T20 个人教学数据 | 复用 trainer 看板区间查询，展示评分周趋势与负责学员正式出勤；不得另算“绩效” |
| `/student/home` | S01 学员首页 | 本人完成课时、评分/出勤、下一预约和当前规划摘要；预约、签到、档案、规划、报告和数据入口均按当前 `LIVE-V2` 页面映射开放 |
| `/student/courses` | S02 可预约场次 | 调用 `GET /api/schedules/?available=true`，按日期、门店、课程类型筛选；卡片显示私有封面、课程、时间、门店、训练师和预约容量 |
| `/student/courses/:id` | S03 场次详情与预约 | 展示课程说明、难度、训练师、时间地点、容量与本人预约状态；`open` 才显示预约动作，成功进入 S04 |
| `/student/bookings`（别名 `/student/schedule`） | S04 我的日程 | 一次读取本人有效、已取消和历史预约；直接使用嵌套 attendance/class_record_id/feedback_id 派生状态，不按客户端猜测 |
| `/student/bookings/:id/check-in` | S05 自助签到 | 向 `/api/bookings/{booking_id}/check-in/` 发送空请求体；服务端决定出勤或迟到，重复提交显示同一结果 |
| `/student/records` | S06 训练档案 | 只列本人 completed 档案，倒序展示日期、课程、训练师和评分；不显示训练师草稿 |
| `/student/records/:id` | S07 档案详情与单份反馈 | 只读完整体式、评语、作业和短期媒体；无反馈时创建，有反馈时修改同一份，支持最多 9 张私有反馈图片，不提供删除 |
| `/student/training-plans` | S08 我的训练规划 | 只读本人当前与历史规划、进度和已完成关联课时；不显示任何状态写动作 |
| `/student/assessments` | S09 身体评估历史 | 只读本人历次体测、私有照片和选定两次记录的同口径数值差异；不提供新建、编辑或删除 |
| `/student/reports`、`/student/reports/:id` | S10–S11 阶段报告 | 只列本人 published 版本；详情原样展示不可变快照、训练师评语和下阶段建议 |
| `/student/data` | S12 个人训练数据 | 使用 student dashboard 日期区间展示本人完成课时、平均评分、正式出勤与评分趋势 |
| `/student/membership` | S13 会员权益 | 展示本人权益类型、有效期、余额和只读审计；单笔预约预占只在 S04 展示，不在本页聚合推算 |
| `/alerts` | G07 提醒中心 | 展示未读/已读，单条已读/忽略和全部已读；忽略后隐藏，已忽略终态不提供恢复动作 |

## 注册闭环成熟度

- `LIVE-V2`：G03、G04、ADM14、ADM15。已完成租户入口、公开申请、凭据化 pending 查询、公司管理员范围列表、完整权益批准、不可逆终态、新学员原密码登录及 `/student/profile` 落点的真实浏览器闭环。
- 超级管理员在 ADM14/ADM15 只读；公司管理员审核本公司，门店经理审核本门店；训练师与学员无审核入口。

## Phase 6–7 成熟度边界

- `LIVE`：ADM26–ADM30、T02–T04。它们已具备真实 API、页面映射、路由接入、交互回归和生产构建证据。
- Phase 6–7 当时的学员页面边界已被 Phase 12 合同取代：S02–S05 已完成真实页面与浏览器验收，成熟度为 `LIVE-V2`。
- `pageRegistry.ts` 是页面成熟度的执行映射；本文和后端契约不得把 `TARGET` 描述成已开放能力。

## Phase 8 成熟度边界

- `LIVE-V2`：T11–T15、ADM33–ADM36。47-path OpenAPI、页面源码、辅助路由、registry、权限、API mock、批量请求和媒体交互均已完成并经 UI 总控验收；前端最终证据为 25 files / 176 tests、typecheck 通过、production build 通过（648 modules transformed）。
- Phase 8 当时的 S06–S07 目标边界已被 Phase 12 取代，当前页面与学员浏览器闭环均已完成，成熟度为 `LIVE-V2`。
- T12 同时承载单人编辑与小班批量模式；批量请求不得发送 `attendance_ids`，不得让客户端选择性漏建已出勤学员。

## Phase 9 成熟度边界

- `LIVE-V2`：ADM32、T09–T10、S08。53-path OpenAPI 已冻结训练规划 CRUD、筛选、状态迁移、进度和关联课时分页；隔离浏览器已验证创建、暂停、恢复、完成档案关联以及管理/学员只读视图。
- 前端不得用“记录数 + 1”计算规划课次序号；`session_number` 与 `next_session_number` 只使用后端响应。草稿档案可解除/重建规划关联，已完成档案不可解除，解除后的序号不复用。

## Phase 10 成熟度边界

- `LIVE-V2`：T16–T19、ADM37–ADM40、T13 反馈只读区、S07、S10–S11。隔离浏览器已验证学员唯一反馈、训练师与管理端只读、报告预览/草稿/发布不可变快照及学员/管理端读取；打印/PDF 入口由自动化验证调用浏览器打印能力。
- “分享给学员”只能调用发布端点改变服务端状态；不得生成永久公开链接。PDF 使用打印样式和浏览器打印预览，不上传或持久化伪造 PDF URL。

## Phase 11 成熟度边界

- `LIVE-V2`：G07。提醒列表、三种筛选、单条 read/ignore、read-all、共享未读计数、三套工作区入口与横幅、安全内部路由、registry、角色守卫和交互回归均已完成并通过 UI 总控验收。
- `LIVE-V2`：ADM01、T01、T20、S01。65-path OpenAPI 与五角色范围看板页面已接入，并已在隔离栈完成平台/公司/主门店/训练师/学员范围和三类真实数据浏览器验收。
- 管理页不得提供公司/门店选择器来覆盖服务端 scope；训练师与学员不得看到其他人的数据。`kind=management|trainer|student` 决定响应结构，前端不能把三个 schema 合并成带假默认值的万能对象。
- 看板空分母必须显示“暂无口径数据”，不显示 0%；次数和人民币分分开展示。提醒 `link` 是内部相对路由但仍须通过全局角色守卫；不得将后端文案作为 HTML 注入。

## Phase 12 成熟度边界

- `LIVE-V2`：S02–S08、S10–S12。66-path OpenAPI 与真实页面已完成可预约场次、本人预约/取消、空请求体自助签到、完成档案、唯一反馈、规划、已发布报告和个人数据的隔离浏览器闭环。
- `LIVE-V2`：S09 本人体测只读、S13 基础会员权益与审计；它们与 S01–S08、S10–S12 共同构成当前完整的学员工作区。
- UI 验收必须覆盖：预约成功后 S04 出现同一 Booking；本人取消不改变 CourseSchedule；签到窗口边界与服务端 `present/late`；完成档案后才出现反馈；训练师端能读取反馈；只显示 published 报告；四项底栏、别名和 student-only 守卫无越权。
- HTML 建议 `/student/schedule/:id/feedback`，而冻结对象关系以 ClassRecord 为反馈主键。前端可保留该路径作为 S07 辅助别名，但必须由 `attendance.class_record_id` 导航并将 `:id` 解释为 `record_id`，不得用 schedule 或 attendance ID 创建反馈。

## 共享组件

| 组件 | 输入/职责 | 关键规则 |
|---|---|---|
| `AsyncPageState` | loading、empty、error、forbidden | 区分无数据、无权限和网络失败 |
| `RoleScopedAction` | 当前角色、对象范围、动作 | 只负责界面可见性；后端仍是最终权限判断 |
| `LifecycleStatusBadge` | active/disabled 等状态 | 公司、门店、教室、模板复用 |
| `ConflictMessage` | HTTP 状态与业务错误体 | 原样保留可操作原因，重点处理 409 |
| `CompanyActivationPanel` | 合同、管理员、首次启用状态 | 创建后不能直接假定已启用 |
| `WeeklyBusinessHoursEditor` | mon–sun 时间段数组 | 本地阻止跨日、乱序、重叠；仍提交后端复核 |
| `RoomCapacityField` | 正整数容量 | 展示不能低于未结束场次容量的冲突 |
| `CourseCostFields` | count/stored-value cost | 两项最小值均为 1 |
| `PrivateImageUploader` | 文件、用途、公司、数量上限；输出私有媒体引用数组 | JPEG/PNG/WebP、10 MiB、逐张上传/重试/失败、部分成功、放弃未绑定上传；不退化成 URL 输入框 |
| `PrivateMediaImage` | 私有媒体引用、原图/缩略图选择 | 通过 access API 刷新最长 5 分钟的地址；不缓存为业务字段 |
| `MembershipStatusBadge` | active/expiring/expired | 使用后端返回状态，不在多个页面重复计算 |
| `MembershipEditorWithReason` | 变更类型、原因、允许字段 | 仅平台/公司/门店管理角色按范围使用；训练师与学员只读；类型决定可编辑字段；原因必填；提交时防重复 |
| `MembershipChangeTimeline` | 只读审计记录 | 展示类型、原因、操作人、时间和前后快照，无编辑/删除 |
| `AssessmentTimeline` | 按日期体测记录 | 无删除入口；显示录入人 |
| `AssessmentComparisonCard` | 两次体测的同口径指标 | 只比较真实存在的数值，不生成健康结论 |
| `ScheduleCalendar` | 场次列表、日期与角色范围 | 月/周展示；已满、已取消、草稿和已完成必须区分 |
| `RecurringScheduleFields` | 起始日、周几、周数、时间 | 周几去重升序；不提供永久系列整体编辑 |
| `BookingRoster` | 场次与预约列表 | 学员、训练师、管理角色操作入口不同；展示权益预占状态 |
| `AttendanceRoster` | 有效预约与已有签到 | 不提前写缺席；无签到显示为派生“未签到” |
| `BatchAttendanceAction` | booking_id/status 数组 | 单一请求、提交中禁用；失败显示整批未写入，禁止部分成功文案 |
| `AttendanceCorrectionDialog` | 新状态与非空原因 | 不把不同状态提交到创建端点；已有课时档案时不可从出勤/迟到改为缺席/请假；权益恢复/扣减以后端结果为准 |
| `TrainingPlanCard` | 规划、状态、日期、进度 | 区分进行中/暂停/完成；只展示后端返回的目标课次、完成课次、百分比和评分，不在客户端重算 |
| `TrainingPlanStatusActions` | 规划、当前角色、负责关系 | 只对当前主要训练师显示合法状态动作；完成不可逆，删除前显示“无关联课时”条件并以 409 为最终判断 |
| `LinkedClassRecordList` | `linked_records` 分页结果 | 按后端 total/limit/offset 翻页；不按序号连续性判断遗漏，序号允许因解除关联出现缺口 |
| `StudentFeedbackPanel` | 单份反馈或空状态 | 感受颜色映射 easy/green、moderate/yellow、hard/red；训练师/管理只读，学员本人页面才允许新增或修改 |
| `StageReportSnapshot` | 冻结 snapshot、评语、建议 | 展示训练次数、四状态出勤、评分趋势、体测对比、感受分布及两类评语；空评估和空出勤率保持 `null`，不补零 |
| `ReportPrintLayout` | 已保存草稿或已发布报告 | 隐藏操作栏、分页避免卡片截断；只打印当前响应，不调用公开分享链接或重新计算历史快照 |
| `DashboardMetricGrid` | 后端 `kind/scope/period/summary` | 先展示持续可见的数据范围和统计区间；`null` 不补零，字段标题严格对应冻结口径 |
| `StoreUtilizationPanel` | management `stores` | 展示课程、预约、正式出勤及占用/可用分钟；零可用分钟显示空态，不画 0% 柱 |
| `TrainerTeachingPanel` | trainer summary、rating_trend、student_attendance | 评分仅 1–5 完成评分；授课排序不称绩效，学员出勤零分母为空 |
| `AlertBanner` | `results/unread_count` | danger/warning/info 分组；使用后端 message/link；逐条处置失败独立恢复，不做跨对象乐观删除 |
| `AlertReceiptActions` | 稳定提醒键、当前 disposition | 路径段 URL 编码；重复提交等幂；read 可转 ignored，ignored 后无恢复按钮；read-all 请求体为空 |
| `PoseSequenceEditor` | warmup/main/cooldown 三组动作 | 每项名称、正数时长、备注、变体、辅具；提交完整固定结构 |
| `ClassRecordMediaUploader` | 单个图片/视频文件 | 每项独立上传与失败状态；图片预览缩略图，视频播放器；最多 20 项、单项 10 MiB，不持久化短期 URL |
| `BatchClassRecordEditor` | 场次、公共内容、逐人覆盖 | 自动显示全部出勤/迟到学员；提交中禁用；任一失败显示整批未创建 |
| `ClassTemplatePicker` | 个人正常模板、公司共享正常模板 | 选择后深拷贝内容；后续编辑不反向修改模板 |

## 前端实施验收条件

1. 类型定义与 OpenAPI 一致，不再允许公司创建时传 `status`。
2. 门店使用结构化 `weekly_business_hours`，不再用自由文本营业时间。
3. 课程模板费用最小值为 1，不再显示永久 URL 输入框。
4. 学员本人看不到专业健康字段的保存入口。
5. 权益修改强制选择变更类型并填写原因，成功后刷新审计时间线。
6. 体测页面不提供删除；权限不足、记录非本人录入时只读。
7. 所有页面覆盖加载、空数据、403/404/409、校验失败、网络失败和防重复提交。
8. 尚无端点的功能隐藏或明确标记“暂未开放”，不得用假数据伪装完成。
9. 周期排课“每周二、四共 8 周”从周一或更早的起始日提交后返回 16 个独立场次；任一冲突时页面不追加任何本地成功项。
10. 训练师只能代当前负责学员预约，不能显示代取消；管理人员取消预约与取消整场必须使用不同按钮、确认文案和端点。
11. 预约成功不立即减少会员余额；出勤或迟到后才展示核销结果。预占/扣减类型只接受 `count`、`stored_value`、`null`。
12. 批量签到任一失败时保持原名单；相同状态重放不重复扣减，不同状态必须打开更正原因表单。
13. 单人建档必须从 `attendance_id` 进入且仅授课训练师可写；完成档案不得退回草稿，也无删除入口。
14. 小班批量建档只提交 `schedule_id/common_data/student_overrides`；服务端自动选取全部出勤/迟到，任一失败时前端不得保留局部成功。
15. 课时媒体逐个上传，严格区分图片/视频和上传失败；所有访问地址到期后重新请求列表，不写入业务表单。
16. 训练师只维护个人模板；超级/公司管理员只维护公司共享模板；门店经理不得出现共享模板编辑/删除动作。
