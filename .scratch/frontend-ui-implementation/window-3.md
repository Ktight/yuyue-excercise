# 前端窗口 3：训练师与学员页面实现

Status: complete
Progress: phase-8-trainer-records-and-templates-resolved

## 范围与权威输入

- 所有权：`frontend/src/views/trainer/**`、`frontend/src/views/student/**`、`frontend/src/components/trainer/**`、`frontend/src/components/student/**` 及对应专用测试。
- 页面：T01–T20、S01–S13。
- 已完整读取任务指定的 `AGENTS.md`、`CONTEXT.md`、五份 domain 基线、frontend 三份契约/映射、OpenAPI、mobile UI 四份定义和唯一视觉参考。
- 未修改 `App.vue`、`router/**`、`layouts/**`、`styles.css`、`components/common/**`、`views/admin/**`。

## 页面 ID → 组件及建议路由名

窗口 1 应继续以 `frontend/src/router/pageRegistry.ts` 为唯一注册表。下表路径均相对项目根目录；绝对根目录为 `D:\newyoga\`。

| ID | 组件路径 | 建议 route name |
|---|---|---|
| T01 | `frontend/src/views/trainer/TrainerHome.vue` | `trainer-home` |
| T02 | `frontend/src/views/trainer/Schedule.vue` | `trainer-schedule` |
| T03 | `frontend/src/views/trainer/Booking.vue` | `trainer-schedule-detail` |
| T04 | `frontend/src/views/trainer/CheckIn.vue` | `trainer-attendance` |
| T05 | `frontend/src/views/trainer/Students.vue` | `trainer-students` |
| T06 | `frontend/src/views/trainer/StudentDetail.vue` | `trainer-student-detail` |
| T07 | `frontend/src/views/trainer/AssessmentHistory.vue` | `trainer-assessments` |
| T08 | `frontend/src/views/trainer/AssessmentForm.vue` | `trainer-assessment-form` |
| T09 | `frontend/src/views/trainer/TrainingPlanDetail.vue` | `trainer-training-plans` |
| T10 | `frontend/src/views/trainer/TrainingPlanForm.vue` | `trainer-training-plan-form` |
| T11 | `frontend/src/views/trainer/RecordList.vue` | `trainer-records` |
| T12 | `frontend/src/views/trainer/RecordForm.vue` | `trainer-record-create`（新建）/ `trainer-record-form`（编辑） |
| T12 | `frontend/src/views/trainer/BatchRecord.vue` | `trainer-batch-record` |
| T13 | `frontend/src/views/trainer/RecordDetail.vue` | `trainer-record-detail` |
| T14 | `frontend/src/views/trainer/ClassTemplateList.vue` | `trainer-class-templates` |
| T15 | `frontend/src/views/trainer/ClassTemplateForm.vue` | `trainer-class-template-create`（新建）/ `trainer-class-template-form`（编辑） |
| T16 | `frontend/src/views/trainer/FeedbackInbox.vue` | `trainer-feedback` |
| T17 | `frontend/src/views/trainer/ReportList.vue` | `trainer-reports` |
| T18 | `frontend/src/views/trainer/ReportForm.vue` | `trainer-report-form` |
| T19 | `frontend/src/views/trainer/ReportDetail.vue` | `trainer-report-detail` |
| T20 | `frontend/src/views/trainer/TrainerInsights.vue` | `trainer-data` |
| S01 | `frontend/src/views/student/StudentHome.vue` | `student-home` |
| S02 | `frontend/src/views/student/CourseList.vue` | `student-courses` |
| S03 | `frontend/src/views/student/CourseDetail.vue` | `student-course-detail` |
| S04 | `frontend/src/views/student/BookingList.vue` | `student-bookings` |
| S05 | `frontend/src/views/student/CheckIn.vue` | `student-check-in` |
| S06 | `frontend/src/views/student/RecordList.vue` | `student-records` |
| S07 | `frontend/src/views/student/RecordDetail.vue` | `student-record-detail` |
| S08 | `frontend/src/views/student/TrainingPlan.vue` | `student-training-plans` |
| S09 | `frontend/src/views/student/AssessmentHistory.vue` | `student-assessments` |
| S10 | `frontend/src/views/student/ReportList.vue` | `student-reports` |
| S11 | `frontend/src/views/student/ReportDetail.vue` | `student-report-detail` |
| S12 | `frontend/src/views/student/TrainingInsights.vue` | `student-data` |
| S13 | `frontend/src/views/student/Membership.vue` | `student-membership` |

稳定导出位于 `frontend/src/views/trainer/index.ts` 与 `frontend/src/views/student/index.ts`。注册路径及 alias 以 `pageRegistry.ts` 为准。

## 已验证实现事实

- T02–T08 使用真实 `/api/...` 客户端。T05 固定按当前训练师查询，创建门店受训练师主门店约束；T06 只向训练师开放专业字段；T07/T08 使用真实体测端点和共享私有媒体组件，并按主要训练师/原记录者权限控制写操作。
- T02 `Schedule.vue` 对训练师显式发送数值 `trainer_id`，仅显示本人跨门店授课场次；管理角色提供注册表一致的“新建单次” `/admin/schedules/edit` 和“新建周期” `/admin/schedules/recurring/new`。
- T03 `Booking.vue` 作为训练师页面仅显示本人授课场次，学员候选由训练师负责学员后端范围提供，只可代预约、永不显示取消；管理角色按后端范围显示单条预约取消。预约卡明确显示 `count`/`stored_value` 预占及 held/released/consumed，预约本身不扣减。
- 预约名单展示全部有效与已取消记录；取消记录保留取消时间、原因和 released/consumed 预占状态，容量仍只计算 booked。取消按钮仅对管理角色的 booked 记录显示，训练师可只读查看取消历史但不能代取消。
- 代预约表单仅在场次 `published`、尚未开始且未过 booking deadline 时出现；draft/cancelled/completed 和超时场次不展示可提交入口，最终并发与权益校验仍由后端负责。
- 同一 `Booking.vue` 作为 ADM27/ADM30 时按场次状态分别提供发布、整场取消、完成；整场取消要求非空原因并明确会取消全部有效预约及释放预占，与单条预约取消严格分开。训练师不显示这些管理动作。
- 冻结状态机允许 draft/published → cancelled：管理角色在草稿和已发布场次均可整场取消并使用同一 cancel endpoint；草稿文案说明通常无有效预约但仍会转为已取消。单条预约取消额外要求场次仍为 published 且未开始；draft、cancelled、completed、已开始场次只读，不显示必然冲突的单条取消按钮。
- T04 `CheckIn.vue` 为每个有效预约提供 `present/late/absent/leave` 四状态选择，未登记项通过一次 batch 请求整批成功或回滚；已有记录选择同状态不发请求，选择不同状态必须输入非空原因并调用 correction 端点。页面明确出勤/迟到才扣减，缺席/请假释放预占，并展示 `stored_value` 金额扣减。
- `ScheduleForm.vue` 根据当前注册路径初始化判别模式：`/admin/schedules/edit` 为 single，`/admin/schedules/recurring/new` 为 recurring；按 mode 分支构造精确 `ScheduleWrite`，不发送联合类型中的非法字段。
- `Schedule.vue` 明确区分 draft/published/cancelled/completed：草稿、已取消、已完成均使用自身状态；只有 published 才派生“已满”或“可预约”，不会把终态误标为可预约。
- S09 先解析当前登录学员，再读取真实体测历史；S13 读取真实权益和权益审计，不提供购买、续费、转赠、退款，也不从审计推导 holds。
- Phase 8 已将 T11–T15 升级为 LIVE：T11 精确筛选本人课时档案；T12 支持从 `attendance_id` 新建、草稿/已完成档案编辑和按场次整批创建；T13 展示并维护本人档案媒体；T14/T15 支持个人模板筛选、新建、编辑、停用/启用及有条件删除。T01、T09–T10、T16–T20、S01–S08、S10–S12 继续为页面专属 TARGET UI，不发起未开放业务请求。S02–S05、S06–S07 的 maturity 均未因底层能力存在而升级。
- T02 仅说明训练师查看本人授课场次；S02 才说明学员浏览本公司已发布场次。
- 私有媒体基础上传能力已 LIVE。T12/T13 已按 Phase 8 课时档案媒体合同接入；S07 仍准确区分可用的基础上传与暂不可保存的反馈业务绑定。
- T12 一份档案只绑定一条出勤/迟到记录；编辑请求不发送 attendance、学员或场次绑定字段。已完成档案只能以 completed 状态修订，不能退回草稿，也没有删除动作。
- T12 批量请求只发送 `schedule_id`、`common_data` 和可选 `student_overrides`，不发送 `attendance_ids`；名单由服务端覆盖本场全部出勤/迟到学员，页面明确整批失败不产生局部成功。
- 课时媒体组件精确接受 JPEG/PNG/WebP/MP4/QuickTime，校验 `0 < 文件 <= 10 MiB`、最多 20 个，逐文件独立上传并保留逐项失败/重试状态；详情页重新请求短期查看地址。
- 个人模板只允许创建者管理；启用模板先停用后才显示删除，存在历史引用时保留服务端冲突原因；公司共享模板对训练师只读。模板载入和“保存为个人模板”均深拷贝体式内容。
- 目标态语义覆盖：训练师负责关系；训练师可代预约但不可代取消；签到更正；仅 draft 规划可删除；已完成档案可修订；单份反馈可修改不可删除；报告不可撤回且新报告不覆盖旧报告。这些能力均未冒充当前可用。

## TARGET 完整 UI 重验收

- 训练师 TARGET：T01 是指标卡 + 今日时间轴 + 待处理/快捷入口；T09 是版本摘要 + 规划时间线；T10 是 disabled 规划字段与阶段编辑器；T16 是本人授课/负责学员双范围反馈收件箱；T17–T19 是报告列表、参数/快照双栏编辑预览和发布快照详情；T20 是指标卡、授课量趋势与出勤/评分空态。T11–T15 已迁出本节并按 Phase 8 LIVE 合同实现。
- 学员：S01 是下一节课、指标和最近训练首页；S02 是日期/门店课程浏览器；S03 是场次详情与预约容量；S04 是待上课/历史/已取消预约视图；S05 是自助签到条件面板；S06/S07 是档案列表、档案详情与 disabled 单份反馈字段；S08 是规划阶段时间线；S10/S11 是已发布报告列表与快照详情；S12 是个人指标及训练趋势空态。
- 每页都有自己的关键内容标记与布局测试，不再只替换 title/sections。列表页提供筛选、tabs、卡片骨架和真实空态；编辑页使用 `role=form` presentation section + disabled fieldset，不存在 form submit、假成功或本地缓存；图表仅使用浅色骨架并明确不代表业务数值。
- S07 继续准确区分媒体基础上传能力和未开放的反馈绑定/提交：字段及 9 图上限可见，但反馈动作处于 disabled presentation 状态。
- `TrainerTargetPage`/`StudentTargetPage` 在 trainer/student views 中引用为 0。三个不再由 router 使用的旧 trainer T02–T04 文件改为 LIVE Schedule/Booking/CheckIn 兼容入口，不再保留第二套 TARGET 壳。
- 当前实际 TARGET 文件扫描未发现未开放业务请求、假提交、`page-enter` 或局部整页 keyframes；LIVE 文件按各自发布合同发起请求。

## Motion 自查

- 33 个页面依赖 App 级唯一 transition 边界，由共享 `routeTransitionName()` 选择 `route-forward`、`route-back`、`route-fade`。
- 页面无需直接调用 `useRouteMotion()`，未嵌套第二层 route transition。
- `TrainerTargetPage.vue`、`StudentTargetPage.vue` 及所有窗口 3 LIVE 页面已移除局部整页 `page-enter` 和重复页面入场动画。
- `rg -n "page-enter|motion-duration-page|@keyframes"` 在窗口 3 views/components/tests 中 0 命中；reduced-motion 统一由共享边界负责。

## OpenAPI 47 paths 复核

- 对最终映射的全部 TARGET view 执行请求/import 扫描：0 命中；通用旧说明壳不再被任何 trainer/student view 引用。
- 最新权威 `openapi/backend-v2.json` 已为 47 paths。逐项确认 Phase 8 class-records、batch、record media 与 class-templates schemas 已落盘；训练师/学员页面请求仍只命中各自已经发布的端点，TARGET 页面继续不发起未开放业务请求。
- Phase 8 字段级复核：创建档案使用 snake-case `attendance_id`；更新类型不含不可变绑定；pose_sequence 固定为 warmup/main/cooldown，体式时长必须大于 0；batch schema 不含 `attendance_ids`；媒体 multipart 单请求单文件；模板列表只发送 scope/status/course_template_id。
- T02–T04 页面请求参数已按精确 schema 校对：筛选 ID 为 number、ordering 为字面量；booking 使用 integer `schedule_id/student_id`；batch entries 仅含 integer `booking_id` 与四状态枚举；correction 必含 `status/reason`；整场 cancel 必含非空 `reason`。
- 基础列表同样执行 additionalProperties 阻断：ScheduleForm 对 stores/rooms 不发送 query，users 只发送 `{ role: 'trainer' }` 后客户端过滤 active；Booking 对 students 不发送 `status`，改为响应后客户端过滤 active。专项测试断言请求中不存在未声明字段。
- 409 响应优先保留后端业务 code/message；已知容量、时段、权益、权限、重复状态和课时档案冲突使用明确中文原因，不降级为“网络失败”。
- 只读复验共享路由最终为：T02/ADM26→`Schedule.vue`，T03/ADM27/ADM30→`Booking.vue`，T04→`CheckIn.vue`，ADM28/ADM29→`ScheduleForm.vue`。窗口 3 未修改冻结路由行。

## 验证

- 2026-08-26 生产文案复核：trainer/student scaffolds 与页面已将可见的 API、接口、端点、V2、前后端、HTTP/状态码、技术枚举、“真实空态”“目标态”“骨架”等实现或验收措辞翻译为“功能开发中”“暂不可操作”“数据尚未就绪”等自然业务文案；页面编号仍只存在于 `data-page-id`。本轮未改变成熟度、请求、router 或全局 transition。
- `tests/trainer-phase8-pages.test.ts`：5/5 通过，覆盖 snake-case 单档绑定、completed 修订保护、无 `attendance_ids` 的原子批量、媒体逐文件 MIME 校验、模板先停用后删除与共享只读。`tests/class-record-api.test.ts`：4/4 通过；`tests/trainer-pages.test.ts`：10/10 通过。
- 本窗口最新 `npm.cmd run typecheck`：通过。
- 本窗口最新共享全量 `npm.cmd test -- --run`：25 个测试文件、175/175 通过，无测试路由警告。
- 本窗口最新 `npm.cmd run build`：通过，648 modules transformed。

## 遗留与暂未开放

- Phase 6–7 管理端及训练师 T02–T04 已 LIVE；S02–S05 仍为 TARGET，不能因底层 API 可用而标记 student-app 页面完成。
- 规划、反馈、报告和相关聚合能力仍未开放，对应 TARGET 页面不可操作；S06–S07 仍为 TARGET，未接入 Phase 8 trainer-app 档案页面。
- 窗口 1 仍需在共享 router 中补 T15 新建辅助路由 `/trainer/class-templates/new` → `ClassTemplateForm.vue`；编辑保持 `/trainer/class-templates/:id/edit`。T12 已需要并使用 `/trainer/records/create?attendance_id=...` 与 `/trainer/batch-record/:scheduleId`，窗口 3 未修改冻结 router。
- 2026-08-26 浏览器抽查发现共享 `TrainerLayout.vue`/`StudentLayout.vue` 的 Vant “开发中”底部导航徽标在桌面宽度可能竖排并遮挡图标/文字。该布局不属于窗口 3 文件所有权，已通知窗口 1 将徽标修为定位于 nav item 角上的小型横排 chip，并同时复验手机/桌面；窗口 3 未修改共享布局或增加第二层 route transition。
- 冻结路由、全套测试与生产构建均已通过；无窗口 3 代码阻塞。
