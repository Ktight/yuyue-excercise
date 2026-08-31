# 13 教练课程履约主闭环

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 流程：`F-TRAINER-01`
- 页面：T01、T02、T03、T04、T11、T12、T13
- 主链：`T01/T02 -> T03 -> T04 -> 按出勤学员逐人建档 -> T12 -> T13`
- 当前基线：T02–T04、T11–T13 `LIVE-V2`；T01 `PARTIAL-LIVE-V2`
- 不在本任务：管理端代预约/批量签到；T05–T10 学员与规划的完整复审；T14–T19 模板、反馈与报告；擅自提升 T01 maturity

## 权威输入

- `CONTEXT.md`
- `docs/frontend/phase-2-5-backend-contract.md`
- `docs/frontend/page-component-map.md`
- `.scratch/mobile-ui-definition/pages.md`
- `.scratch/mobile-ui-definition/interaction-flows.md` 的 `F-TRAINER-01`
- `.scratch/mobile-ui-definition/interaction-map.md` 的教练课程履约图
- `openapi/backend-v2.json`
- `docs/domain/**` 只读；用户提供 HTML 与手机稿只作为视觉层级参考，不作为权限或 API 合同

## 必须成立的流程

1. T01/T02 只展示当前 JWT 训练师本人授课事实；不得发送客户端 company/store/trainer 越权覆盖参数。T01 后端看板虽已接入，未完成真实浏览器闭环前保持 PARTIAL，登录默认落点仍遵循冻结映射。
2. T02 进入本人场次；开始前所有签到、建档与完成类动作必须按服务端状态/时间窗口禁用或隐藏，不能只靠按钮文案。
3. T03 独立读取场次、有效预约、签到与课时档案关联；任一辅助请求失败不能抹掉已成功的核心场次事实，支持安全重试、后台刷新和 latest-wins。
4. T03 清楚区分未点名、待填写档案、草稿档案、已完成档案，并在每次签到/建档后重读权威事实；不得本地推算或制造成功。
5. T04 只允许该场次的本人授课训练师操作；预约名单只来自服务端有效预约，不可凭客户端添加学员或越过主门店/JWT 范围。
6. 初次批量签到对所有有效预约形成一次原子请求；任一失败整批回滚，页面保留原名单和选择，不得显示部分成功。未签到只是派生展示，不能在课程结束前提前写缺席。
7. 签到字面状态只使用合同枚举；相同状态重放应显示权威同一结果，不重复消耗权益。已有不同状态的签到必须进入“更正”并填写非空原因，不能伪装成首次签到。
8. 已有课时档案时，不允许把对应签到更正为缺席或请假；前端函数层阻止请求，后端继续最终校验。签到更正成功后重读签到、预约与档案关联，重读失败与写成功分区提示。
9. 仅 present/late 学员出现建档入口；absent/leave/未点名均不得创建。入口必须携带服务端 attendance 绑定，不允许用学员/场次 ID 自行拼接关系。
10. 团体课按每位出勤学员分别创建独立档案；批量建档请求覆盖服务端当前全部 present/late，绝不发送 `attendance_ids`，任一失败整批回滚，不显示部分成功。
11. T12 新建时先验证 attendance 属于本人授课、状态 present/late 且尚无档案；编辑时只允许原训练师。请求不得更换 attendance、student、schedule、trainer 或伪造 source template。
12. T12 草稿与完成分离；completed 档案不可退回 draft。防重复提交、字段白名单、服务端 400 字段错误、404/409 权威重读、网络/5xx 安全恢复必须完整。
13. T13 展示单份档案的服务端事实、媒体与关联反馈；核心、媒体、反馈分区加载，失败不互相遮蔽。只有原训练师可编辑草稿/符合合同的内容，其他角色或非本人直接挂载零写。
14. T13 媒体上传按单文件逐项请求，图片/视频限制、10MiB、最多 20 项、短期 URL、失败项独立保留与重试均符合合同；不得提供永久 URL 文本框或泄漏 reference/storage key。
15. 运行中的并发请求使用 latest-wins；旧详情、旧名单、旧筛选结果不能覆盖新选择。写操作具备函数级共享锁，快速重复触发只发一次请求。
16. 401/403/404/409/network/5xx 使用稳定中文语义；未知 code/message/details/HTML、HTTP/OpenAPI、内部页面 ID 与内部数字筛选不进入可见 UI。
17. 375×812 真实浏览器至少覆盖训练师 T01–T04、T11–T13 的顶部栏/底栏、返回链、卡片密度、无横向滚动及可操作层级；无数据分支与真实有数据分支必须区分证据。用户手机稿只用于标题、卡片和移动阅读节奏参考。
18. 自动化至少覆盖本人/非本人、开始前/进行中/结束后、原子批量失败、更正原因、已有档案禁止 absent/leave、present/late 独立建档、completed 不回草稿、媒体失败、竞态、防重复和未知技术信息隔离；最后运行专项、相关、全量、typecheck、build并写回。

## 首轮请求

请前端窗口先只读核对，不修改代码或 maturity，逐项写明：

- T01/T02/T03/T04/T11/T12/T13 的组件、路由、API 字面路径与真实请求体；
- 场次时间/状态、本人授课、签到更正、已有档案限制、present/late 建档和批量原子语义分别由哪一层保证；
- loading/empty/403/404/409/network/5xx、后台刷新、latest-wins、防重复和失败后保留事实的现状；
- 375px 真实浏览器能证明与不能证明的内容，尤其不要用空态代替有数据主链；
- 现有自动化逐项证据、缺口和成熟度判断。

## Comments

- 2026-08-27：F-ADMIN-08 独立复验通过并封存，开始记录 F-TRAINER-01；本轮先请求只读交接，未授权修改业务代码或 maturity。

## 前端只读现状交接（2026-08-27）

本节只记录当前工作树真实实现与自动化结果。未修改业务代码、测试、pageRegistry、路由 maturity 或 `docs/domain/**`，也未进入 F-TRAINER-02。`ready-for-human / resolved` 仅表示只读交接完成、等待总控审查，不表示 F-TRAINER-01 已通过逻辑验收。用户手机稿仅用于移动信息层级参考，没有用于推导权限、状态机或接口字段。

### 一、路由、组件与当前成熟度

| 页面 | 路由与组件 | 当前 maturity | 真实入口/返回 |
|---|---|---|---|
| T01 | `/trainer/home` → `views/trainer/TrainerHome.vue`（`router/pageRegistry.ts:72`、`router/index.ts:80`） | `partial` | 登录默认落点仍是 `/trainer/students`，不是 T01（`router/index.ts:14-18`）；TrainerLayout 首页仍标“开发中”。 |
| T02 | `/trainer/schedule`，兼容 alias `/trainer/courses` → `Schedule.vue`（registry `:73`、router `:81`） | `live` | T01 快捷入口或底栏进入，点击场次去 T03。 |
| T03 | `/trainer/schedule/:id` → `Booking.vue`（registry `:74`、router `:82`） | `live` | 返回 `/trainer/schedule`；满足状态/时间时进入 T04。 |
| T04 | `/trainer/schedule/:id/attendance` → `CheckIn.vue`（registry `:75`、router `:83`） | `live` | 返回 T03；present/late 行进入 T12/T13，另有 T12 批量入口。 |
| T11 | `/trainer/records` → `RecordList.vue`（registry `:82`、router `:90`） | `live` | 草稿进入 T12，完成进入 T13。 |
| T12 | `/trainer/records/:id/edit` 与辅助 `/trainer/records/create` → `RecordForm.vue`；`/trainer/batch-record/:scheduleId` → `BatchRecord.vue`（registry `:83`、router `:91,177-183`） | `live` | 单人保存成功去 T13；媒体部分失败留在编辑页；批量成功回 T03。 |
| T13 | `/trainer/records/:id` → `RecordDetail.vue`（registry `:84`、router `:92`） | `live` | 返回 T11；原训练师可进入 T12 修订。 |

路由 meta 仅允许 trainer，正常导航会由全局守卫隔离其他角色。T01 保持 `PARTIAL-LIVE-V2`，T02–T04、T11–T13 保持 `LIVE-V2`；本轮没有改动。

### 二、字面 API 与真实请求体

统一客户端 `frontend/src/api/client.ts:30-31` 的 base URL 是 `/api/`，下列相对路径最终均为 `/api/...`，没有 `/api/v2/`。

| 页面/动作 | 当前字面请求 | 当前 params/body |
|---|---|---|
| T01 工作台 | `GET /api/dashboard/`（`dashboard.ts:9`） | 无 params；服务端按 JWT 返回 `kind=trainer`。 |
| T02 本人课表 | `GET /api/schedules/`（`courses.ts:170-174`） | trainer 固定 `{ordering:'starts_at', trainer_id:Number(auth.user.id)}`（`Schedule.vue:21`），不传 company/store。返回后又按当前 user id 客户端过滤。 |
| T03 场次核心/名单 | `GET /api/schedules/{id}/`；`GET /api/bookings/?schedule_id={id}`；`GET /api/students/`（`Booking.vue:51-53`） | 详情无 body；名单仅 `schedule_id`；学员候选无 query，随后按 active、账号 active、`primary_trainer.id===auth.user.id` 过滤。 |
| T03 训练师代预约 | `POST /api/bookings/`（`courses.ts:186-190`） | 精确 `{schedule_id:Number(id), student_id:Number(student.id)}`；训练师没有取消单条/整场动作。 |
| T04 事实读取 | `GET /api/schedules/{id}/`、`GET /api/bookings/?schedule_id={id}`、`GET /api/attendance/?schedule_id={id}`、`GET /api/class-records/?schedule_id={id}`（`CheckIn.vue:49-52`） | 预约/签到/档案分别读取；只显示 `status==='booked'` 名单。 |
| T04 初次批量签到 | `POST /api/schedules/{id}/attendance/batch/`（`attendance.ts:49-50`） | `{entries:[{booking_id:Number(id),status:'present'|'late'|'absent'|'leave'}]}`。entries 来自当前所有尚无 Attendance 的有效预约，一次请求提交。 |
| T04 更正 | `POST /api/attendance/{attendance_id}/correct/`（`attendance.ts:55-56`） | 精确 `{status,reason}`，reason 在函数内 trim 后要求非空。相同状态不发请求。 |
| T11 列表 | `GET /api/class-records/`（`training.ts:76-80`） | 可传 `student_id/schedule_id/trainer_id/status/date_from/date_to/ordering`；训练师 UI 不显示 trainer_id，但仍显示学员/场次数字输入。 |
| T12 单人创建 | `POST /api/class-records/`（`training.ts:81-82`） | `{attendance_id, plan_id?, theme, source_template_id?, pose_sequence, trainer_notes, homework, completion_rating, improvement_tags, next_focus, status}`；不传 student/schedule/trainer。 |
| T12 单人更新 | `PATCH /api/class-records/{id}/`（`training.ts:84-85`） | 仅可变字段；draft 可传 `plan_id`，completed 不传 plan 变更；不传 attendance/student/schedule/trainer/source_template。 |
| T12 批量创建 | `POST /api/class-records/batch/`（`training.ts:87-88`） | `{schedule_id,common_data:{theme,pose_sequence,trainer_notes,homework,improvement_tags,next_focus,status:'draft'},student_overrides:{[student_id]:{completion_rating?,trainer_notes?,homework?,improvement_tags?,next_focus?}}}`；不发送 `attendance_ids`。 |
| T12/T13 课时媒体 | `GET/POST /api/class-records/{record_id}/media/`、`PATCH/DELETE /api/class-records/{record_id}/media/{media_id}/`（`training.ts:92-101`） | 上传为每文件独立 `FormData(file)`；更新只传 `{caption}`；删除无 body。 |
| T13 反馈 | `GET /api/student-feedbacks/?class_record_id={recordId}`（`RecordDetail.vue:32-35`） | 取 results 第一条作为该档案单份反馈；训练师无反馈写动作。 |

### 三、真实调用链与保证层

1. **T01/T02 范围。** T01 的 `dashboardApi.get()` 不带客户端 scope，后端 `queries/v2_analytics.py:376-393` 按 actor trainer id 形成本人授课、负责学员、今日课程和最近档案。T02 明确发送当前 JWT user id 的 `trainer_id` 且返回后再次过滤本人，没有 company/store 覆盖。正常路由只允许 trainer；但 T01/T02 组件本身没有非 trainer 函数纵深，直接挂载仍会发 dashboard/schedules 请求，这是现有缺口。
2. **T02→T03 时间/状态。** T02 所有本人场次均可进入只读详情。T03 的“点名签到”必须同时满足 trainer、本人、`published`、`now>=starts_at`（`Booking.vue:32,84`）；课程开始前不显示签到入口。T03 的代预约则仅在 published、未开始、未过 deadline、未满员时开放，符合预约自身流程。
3. **T03 事实分区。** 场次核心、预约名单、学员候选已分别维护 loading/error/retry 和 generation（`Booking.vue:14-17,51-54`）；名单/候选失败不抹除核心场次，切场期间 roster 写锁禁止切换。**但 T03 没有读取 attendance 和 class-record 关联**，因此不能显示“未点名、待填写、草稿、已完成”四类权威状态，也不会在签到/建档后在本页重读这些状态。该要求当前主要落在 T04，而不是 T03。
4. **T04 权限与有效名单。** `canOperate` 同时验证 role=trainer、schedule trainer id=本人、published、已开课；batch/correction 函数入口再次检查 `canOperate && factsReady && !attendanceWriting`（`CheckIn.vue:35-37,59-60`）。名单只来自 `GET bookings` 的 booked 项，不提供客户端添加学员。后端 `scheduling_views.py:117,133` 继续按本人授课范围过滤预约和签到。
5. **原子批量签到。** 前端用当前事实快照的全部未登记 booked 预约构造一个 entries 请求，提交前验证 booking id 正整数、状态枚举和无重复；写期间选择/更正共享锁。后端 `batch_record_attendance()` 是 `transaction.atomic`，锁场次、学员、权益和预约，并逐条调用 `record_attendance()`，任一异常整批回滚（`v2_scheduling.py:773-812`）。页面只在整个请求返回 results 后显示成功；失败保留选择，稳定冲突显示“整批未写入”。
6. **状态、预占与幂等。** 前后端枚举均仅 `present/late/absent/leave`。相同已有状态在页面不进入更正，后端也直接返回同一 Attendance，不重复扣减；不同状态必须走 correct 且非空 reason。present/late 核销预占并扣减，absent/leave 释放；页面只展示服务端 deduction/hold 值，不本地算余额。
7. **明确缺口：提前缺席。** T04 在 `now>=starts_at` 后即允许四种状态，未要求 `now>=ends_at` 才可首次写 absent/leave；因此“课程结束前不得提前写缺席”当前只靠流程约定，前端与后端 `record_attendance()` 都没有该限制。
8. **已有档案禁止改缺席/请假。** 当 `classRecordsApi.list(schedule_id)` 成功时，changeStatus 和 submitCorrection 都会按 attendance id 阻止 present/late→absent/leave；后端 `correct_attendance()` 也最终检查 `ClassRecord` 并返回 `attendance_has_class_record`（`v2_scheduling.py:857-862`）。**但 records 读取失败时页面明确写“不影响点名”，factsReady 不包含 records，仍允许更正；404/409 重读也只重读 schedule/bookings/attendance，不重读 records。** 因此函数层保证在档案辅助事实失败时不完整。
9. **逐人建档入口。** T04 只对有 Attendance 且状态 present/late 的行显示入口；已有 record 进入 `/trainer/records/{id}`，否则进入 `/trainer/records/create?attendance_id={serverAttendanceId}`。absent/leave/未点名没有单人入口，关系完全携带服务端 attendance id，不拼 student/schedule id。
10. **团体批量建档。** `BatchRecord.vue:40-53` 从服务端 attendance 中仅保留 present/late，并用已存在 records 阻断整批；请求不含 attendance_ids。后端 `batch_create_class_records()` 在事务内重新查询该场全部 present/late，验证 override keys、本人授课、学员 active、每个 attendance 唯一并逐人创建，任一失败整批回滚（`v2_class_records.py:298-369`）。前端成功只消费完整 results 数量；失败显示“整批未创建”。
11. **明确缺口：T12 单人新建前置。** `RecordForm.vue` 新建只检查 route query 的 attendance_id 是非零数值（`:21-22,79`），没有先 GET attendance/schedule/record 验证本人授课、present/late、已开始且尚无档案，也没有把当前学员/场次事实展示给用户。伪造或过期 id 会直接进入 create，由后端 `_create_locked()` 最终拦截。source template 下拉来自 active 列表，但 save 函数没有验证 templateId 仍属于已加载集合，注入值仍会提交并交给后端校验。
12. **T12 状态与写入。** 编辑先 GET record 并核对 trainer_id；update body 不可改变 attendance/student/schedule/trainer/source template。original completed 会强制每次 PATCH 继续传 completed，不能退回 draft；后端也不可逆。saving 同时禁按钮并函数短路。**缺口：**无 400 字段白名单回填、无 404/409 权威重读、无 dirty/beforeunload；completion_rating 仅 HTML min/max，函数未硬校验；读取 templates/record/plans 串在一个 try 中，无分区或 latest-wins。
13. **T13 核心/媒体/反馈。** 详情按 record→media→feedback 顺序读取，canEdit 只在 trainer 且 record.trainer_id=本人时成立；其他角色直接挂载零请求，非本人训练师即使获得模拟 record 也无写按钮。**缺口：**三块没有独立 loading/error/retry/generation；媒体或反馈失败虽不会清掉已经赋值的 record，但只弹 toast，页面没有分区错误；旧路由详情无 watch/latest-wins。媒体 caption/delete 也没有共享写锁，快速重复函数调用可能并发。
14. **媒体合同。** `ClassRecordMediaUploader.vue:18-21,35-80` 仅接受 JPEG/PNG/WebP/MP4/QuickTime、`0<size<=10MiB`、按 existing+queue 限 20；每个文件独立 POST、逐项 success/failed/retry，上传前与重试前重新 GET record 验证 trainer ownership。T13 只消费后端短期 access/thumbnail URL，不显示 reference/storage key/永久 URL 输入。**缺口：**T13 对 available 但 URL 缺失会产生空 src，URL 失败/过期没有逐项重新取得地址的按钮；现有自动化只覆盖 MIME 和独立请求，没有覆盖 10MiB、20 项、短期 URL 失败重试。
15. **竞态与防重。** T02、T03、T04 各读取已有 generation/latest-wins；T03 roster 共享写锁、T04 batch/correction 共享写锁，响应先落服务端事实再做辅助刷新。RecordForm 与 BatchRecord 有 saving 单飞。**缺口：**T01、T11、T12、BatchRecord、T13 没有 request generation；T11 loading 会暂时隐藏旧列表而非后台保留；T13 media update/delete 无共享锁；T12/BatchRecord 没有针对真实并发触发的自动化。
16. **错误与可见技术信息。** Booking/CheckIn 的已知 code 与 HTTP 状态使用稳定中文，未知 code/message/details/HTML 不入 DOM；签到 404/409 会重读核心事实并在重读失败时说明“最新事实暂时无法确认”。Record 页面错误也不直显动态后端 message。**缺口：**T11 仍把“学员编号/场次编号”作为可见筛选；T01 今日课程直接显示服务端英文 status；T01/T11/T12/T13 缺完整 401/403/404/409/network/5xx 分区，其中 T11/T13 主要依赖 toast，页面内无可重试状态。
17. **375×812 浏览器证据。** 当前浏览器没有任何已打开/可接管页面，也没有可证明的训练师登录会话；因此本轮没有新建页面、切换账号或输入凭据，不能给出 T01–T04/T11–T13 的真实有数据主链、顶部/底栏、返回链或横向滚动证据。源码媒体查询只能证明存在 560/700/720px 响应式规则，不能替代真实浏览器验收；空态也未被用来宣称有数据主链通过。
18. **总体判断。** 路由、API、本人授课基础守卫、一次原子批量签到、更正 reason、present/late 入口、批量建档后端全量重算、completed 不回草稿和媒体基础能力真实存在；但第 3、4、7、8、11–17 条仍有 P1/P2 缺口。当前 6 个 LIVE 页面不能据本次只读结果追加“完整主闭环已验收”结论，T01 也不得提升 maturity。

### 四、现有自动化证据与缺测

只读独立运行：

`npm test -- --run tests/trainer-pages.test.ts tests/trainer-scheduling-pages.test.ts tests/trainer-phase8-pages.test.ts tests/router-auth.test.ts tests/media-api.test.ts`

结果：`5 files / 84 tests passed`。

已覆盖的主要证据：

- `trainer-pages.test.ts:55`：T01 dashboard 无客户端 scope 参数。
- `trainer-scheduling-pages.test.ts:111,167,187,290,418`：T02 本人 trainer_id；T03 本人范围、负责学员候选、训练师不能代取消、开课后才显示点名。
- `trainer-scheduling-pages.test.ts:425,445,455,469,481,487,492,497,502,507,512,532`：四状态 exact batch、非 trainer/非本人/开始前零写、响应先落事实、签到共享锁、已有档案阻止更正、技术信息隔离、事实刷新阻断、409 重读、写成功与刷新失败分离、非空 reason、整批失败文案。
- `trainer-phase8-pages.test.ts:53,70,89,102,126,142,150`：单人 create 只带 attendance binding、completed 不回 draft、合法 plan、批量无 attendance_ids、媒体逐文件、非本人媒体零上传、非 trainer 直接挂载零 trainer 业务读写。
- `router-auth.test.ts:245`：T11–T15 与 create/batch 辅助路由装配和 trainer role meta。

尚未覆盖或现有测试反而固化缺口：

- 没有 T01/T02 非 trainer 直接挂载零请求，也没有 T01 latest-wins/错误矩阵/状态本地化。
- 没有 T03 attendance+record 四分类、签到/建档后权威重读，因为实现尚不存在。
- 现有 T04 测试明确允许开课后立即提交 absent/leave，没有“结束前禁止缺席/请假”边界。
- `separates ... class-record auxiliary failures` 当前断言 records 失败“不影响点名”，未覆盖 records 未知时禁止 present/late→absent/leave；409 重读测试也未断言 records 重读。
- T12 create 测试只证明 body 不含 student/schedule，未证明 attendance 的本人、present/late、唯一档案前置；没有 injected source template、字段 400、404/409 重读、dirty、保存并发。
- BatchRecord 没有状态/时间纵深、事实读取分区/latest-wins、字段硬校验和失败保留的完整回归。
- T13 没有核心/媒体/反馈分区失败、详情 latest-wins、媒体 URL 失效重试、caption/delete 并发锁；媒体测试没有 10MiB/20 项上限。

### 五、缺口优先级

- **P1：** T04 结束前可写 absent/leave；records 失败时仍可做可能违反已有档案约束的更正；T12 create 不预读验证 attendance/本人/状态/唯一档案；T03 缺签到与档案四状态闭环。
- **P1：** T13 核心/媒体/反馈没有分区和可重试错误，T11/T12/T13 缺 latest-wins；多处写动作没有共享函数锁。
- **P2：** T11 内部数字筛选、T01 英文状态；T01/T11/T12/T13 错误矩阵与 dirty 不完整；T13 临时媒体 URL 单项失败恢复不足。
- **验收阻塞：** 没有可接管的训练师浏览器会话，375×812 真实有数据主链尚无证据。

## Comments（只读交接）

- 2026-08-27：完成 F-TRAINER-01 只读现状交接；专项 5 files / 84 tests passed。确认基础 API 主链和部分关键保护真实存在，但 18 条流程尚未闭环，未修改任何业务代码、测试、maturity 或领域文档，等待总控审查。

## 总控第一次审查（2026-08-27）

结论：**不通过，只整改 F-TRAINER-01**。不得进入 F-TRAINER-02，不得修改 pageRegistry maturity 或 `docs/domain/**`。已有原子签到、更正原因、本人授课基础守卫、批量建档事务和 completed 不回草稿应保留；整改集中在以下真实缺口：

1. T01/T02 增加组件函数级角色门槛，非 trainer 直接挂载时对 dashboard/schedules 零请求。T01 保持 PARTIAL 和冻结登录落点，不因本轮整改提升成熟度。
2. T02 不再把客户端 `trainer_id` 当作本人范围来源；训练师列表请求只使用服务端 JWT 范围和排序参数，返回后仍可做防御性本人核对。若当前合同/后端确实要求该筛选，必须在任务中给出权威证据，不能仅以既有测试固化实现。
3. T01 今日课程和所有场次/签到/档案枚举完整本地化；未知枚举显示安全业务缺省，不把英文状态或技术字面值直接放入 DOM。
4. T03 在场次核心、预约名单之外独立读取 attendance 与 class-record 关联，四块分别 generation/loading/background-refresh/error/retry；任何辅助失败不清空或遮蔽已成功核心事实。
5. T03 用服务端 attendance/record 事实逐人分类并汇总：未点名、已出勤但无档案（待填写）、草稿、已完成。不得用预约数、签到数或本地缓存推算；同一 attendance 最多对应一份档案，异常重复事实显示安全冲突态。
6. T03 从 T04、单人 T12、批量 T12 返回时重读 schedule/bookings/attendance/records，并在写成功但辅助重读失败时保留成功、单独提示待同步；返回链不得制造旧汇总。
7. T04 首次签到在开课后、结束前只允许 present/late；absent/leave 仅在 `now >= ends_at` 后可人工登记，未签到在结束前继续只是派生状态。函数层重新验证时间和目标状态，不能只禁用 option。
8. T04 records 事实加入危险更正的可用性门槛：records 正在加载或失败时，仍可做不依赖档案约束的安全操作，但 present/late→absent/leave 必须零请求并提示先恢复档案事实。不能继续用“不影响点名”笼统掩盖风险。
9. T04 404/409 冲突重读必须同时重读 schedule、bookings、attendance、records；保留用户尚未提交的有效选择。更正/批量成功后也重读四类权威事实，写成功与任一重读失败分区提示。
10. T04 保留一条共享 attendance 写锁覆盖 batch、correction、刷新与选择；确认/更正期间快速重复函数调用只发一次。补课程开始、结束边界的可控时钟回归。
11. T11 移除“学员编号/场次编号”等内部数字输入，改为 JWT 可见范围内的姓名/手机号、课程+日期+门店等选择器；参考读取与主列表分区，非法/隐藏选择清空，请求仍只发送 OpenAPI 声明的 ID。
12. T11 增加首次 loading、后台刷新、保留旧列表、latest-wins、清空筛选、日期合法性、稳定 401/403/404/409/network/5xx 和页面内重试。非 trainer 直接挂载零请求，未知后端 message/details/HTML 不进 DOM。
13. T12 单人创建入口同时携带服务端 attendance id 与其 schedule id；创建页先 GET 该 schedule 的 schedule/attendance/records，验证场次属于本人、已开始、attendance 为 present/late、id 确实在该场次且尚无档案。任一事实缺失或辅助读取失败时零 create。
14. T12 不信任注入的 `attendance_id/schedule_id/source_template_id/plan_id`。source template 与 plan 必须来自成功加载且当前可用的服务端集合；非法或过期选择清空并零写。请求仍不得发送 student/trainer 或可变 schedule 绑定。
15. T12 将 templates、核心 record、schedule/attendance/records preflight、plans 分区加载并分别重试；编辑只允许 record.trainer_id=本人。路由变化和并发读取 latest-wins，旧表单数据不能覆盖新档案。
16. T12 对主题、体式、评分 1–5、标签、状态、规划选择做函数级硬校验；400 仅将白名单字段映射为稳定中文并保留输入。404/409 后重读当前 attendance/record 权威事实；保存与媒体上传结果继续分区。
17. T12/BatchRecord 增加 dirty/beforeunload/路由离开保护和共享保存锁。BatchRecord 把 schedule、attendance、records 分区读取，校验本人、已开始、present/late 全量和无已有档案；latest-wins，失败保留已填写公共/个人内容，仍绝不发送 `attendance_ids`。
18. T13 将核心 record、media、feedback 拆为独立 generation/loading/error/retry；核心成功永不被媒体/反馈失败遮蔽。路由变化时旧请求不得覆盖新详情，反馈保持单份事实，未知重复显示安全异常。
19. T13 的 caption、delete、refresh、媒体 URL 重签使用同一共享媒体锁，并在函数内重新验证 trainer ownership。available 但无 URL、图片/视频加载失败或 URL 过期时逐项显示安全失败与重新取得短期地址；不渲染空 `src`，不泄漏 reference/storage key。
20. 自动化新增本任务专用真实组件矩阵：非 trainer 零请求、T03 四分类与分区失败/返回重读、T04 开始/结束边界和 records 失败阻断危险更正、T11 named selectors/latest-wins、T12 preflight/注入/字段错误/冲突/dirty/并发、BatchRecord 分区与输入保留、T13 分区/竞态/媒体锁/短期 URL 恢复。最后跑专项、相关、全量、typecheck、build。
21. 375×812 真实训练师有数据主链在有可用会话时覆盖 T01–T04、T11–T13 的顶部/底栏、返回、卡片密度和横向滚动；没有可接管会话时继续明确列为人工补证，不登出其他账号、不输入凭据、不用空态或源码媒体查询冒充实机验收。
22. 本轮静态与自动化独立基线：`trainer-scheduling-pages + trainer-phase8-pages + trainer-pages + scheduling-attendance-api + class-record-api` 为 `5 files / 74 tests passed`；通过仅证明既有分支，不抵消上述 P1/P2。

## 前端第一次整改交接（2026-08-27）

本轮仅整改 F-TRAINER-01，未进入 F-TRAINER-02，未修改 pageRegistry maturity、冻结登录落点或 `docs/domain/**`。实现先由真实组件测试复现缺口，再逐段转绿。

### T01–T04

- `frontend/src/views/trainer/TrainerHome.vue`：增加 trainer 函数级读取门槛；非 trainer 直接挂载不请求 dashboard。今日场次状态使用中文白名单，未知枚举显示安全缺省，T01 继续保持 PARTIAL。
- `frontend/src/views/trainer/Schedule.vue`：训练师课表只请求 `{ordering:'starts_at'}`，不再发送客户端 `trainer_id/company/store` 覆盖；返回后仍按当前用户做防御性本人核对。trainer 路由被其他角色直接挂载时零请求。
- `frontend/src/views/trainer/Booking.vue`：场次、预约、签到、课时档案成为四个独立读取分区，分别有 generation、loading/background、稳定错误与重试；基于服务端 Attendance/ClassRecord 逐人显示未点名、待填写档案、档案草稿、档案已完成，重复档案显示安全异常。页面激活时重读四类事实，不用旧缓存制造汇总。
- `frontend/src/views/trainer/CheckIn.vue`：开课后到结束前仅允许 present/late；absent/leave 在 `now >= ends_at` 后才允许，option 与提交函数双层校验。records 正在加载或失败时仅阻断 present/late→absent/leave 危险更正；成功或 404/409 后统一重读 schedule/bookings/attendance/records，保留未提交的有效选择并将写成功与刷新失败分区表达。单人建档入口同时携带服务端 `attendance_id` 和 `schedule_id`。
- 对应测试：`frontend/tests/trainer-pages.test.ts`、`frontend/tests/trainer-scheduling-pages.test.ts`；可控时钟覆盖开始/结束边界，定向结果 `2 files / 62 tests passed`。

### T11、T12 与批量建档

- `frontend/src/views/trainer/RecordList.vue`：移除可见数字 ID 输入，改为 JWT 范围内学员姓名/手机号与课程、日期、门店事实选择器；参考数据和列表分区，支持后台保留、latest-wins、清筛选、日期/隐藏选择硬校验、稳定错误与重试；非 trainer 直接挂载零请求。
- `frontend/src/views/trainer/RecordForm.vue`：新建必须同时接收 `attendance_id + schedule_id`，并先读取 schedule/attendance/records 验证本人授课、已开始、present/late 且无既有档案；模板和规划只接受成功加载集合中的值，拒绝路由/DOM 注入。读取分区且 latest-wins，保存具备硬校验、字段白名单、404/409 权威重读且保留草稿、dirty/beforeunload 和函数单飞；请求不包含 student/trainer 或可变 schedule 绑定。
- `frontend/src/views/trainer/BatchRecord.vue`：场次、签到、档案分区读取并验证本人、已开始、全部 present/late 与无既有档案；参考重试不清用户输入，支持 latest-wins、dirty、评分/体式硬校验和共享保存锁；请求继续只发送 `schedule_id/common_data/student_overrides`，不发送 `attendance_ids`。
- 对应测试：更新 `frontend/tests/trainer-phase8-pages.test.ts`，新增 `frontend/tests/trainer-record-fulfillment.test.ts`；新专项 `10/10`，新专项加 Phase 8 为 `19/19`。

### T13 与私有媒体

- `frontend/src/views/trainer/RecordDetail.vue`：核心档案、媒体、反馈独立 generation/loading/background/error/retry；核心成功不被辅助失败遮蔽，路由变化 latest-wins，重复反馈显示安全异常。媒体说明、删除、刷新和短期地址恢复共用一条锁，写前重新读取并核对原训练师归属；无/失效 URL 不渲染空 `src`，可逐项安全重取，不显示 reference/storage key。
- `frontend/src/components/trainer/ClassRecordMediaUploader.vue`：上传函数单飞；精确允许 `<=10 MiB`，超出拒绝；现有媒体加队列最多 20 项。每个文件仍独立请求、独立失败和重试。
- 新增 `frontend/tests/trainer-record-detail-media.test.ts`，覆盖三分区、latest-wins、旧事实保留、重复反馈、媒体共享锁/归属复核、短期 URL 恢复、上传单飞、10 MiB 与 20 项边界；该文件 `9/9`，相关三文件 `22/22`。

### 最终验证

- F-TRAINER-01 专项与相关 API：`7 files / 97 tests passed`。
- 全量前端：`40 files / 467 tests passed`。
- `npm run typecheck`：通过。
- `npm run build`：通过，Vite 生产构建 `671 modules transformed`。
- `git diff --check`（本任务训练师源码与测试范围）：无输出。
- 静态合同复核：T02 trainer 请求不含 `trainer_id`；单人建档链接含 `attendance_id + schedule_id`；批量建档生产代码不发送 `attendance_ids`；字面 API 继续由 `/api/` base URL 组成，无 `/api/v2/`。

### 遗留人工证据

- 当前仍没有可接管的训练师登录会话，因此没有输入凭据、没有登出其他账号，也没有以空态或 CSS 媒体查询冒充 375×812 真实有数据主链。T01–T04、T11–T13 的移动端顶部/底栏、返回链、卡片密度和横向滚动仍需具备训练师真实数据会话后补做人工浏览器证据；这不改变本轮自动化与合同整改已完成的结论。

## Comments（第一次整改）

- 2026-08-27：完成总控第一次审查 22 项整改；最终专项 7 files / 97 tests、全量 40 files / 467 tests、typecheck、production build 全部通过。保持 T01 PARTIAL、T02–T04/T11–T13 既有 maturity，不进入下一功能，等待总控独立复验。

## 第二轮定向整改交接（2026-08-27）

独立复验指出 T03 在 A→B 切换时会把 A 的预约、签到和档案事实短暂挂到 B 的标题下；辅助读取失败后还可能持续误归属。本轮只修复该项，未修改 maturity 或其他流程。

- `frontend/src/views/trainer/Booking.vue` 为 roster、attendance、records 分别记录其服务端事实所属的 `schedule_id`。名单、履约分类、履约汇总和可预约容量只消费与当前 `selected.id` 一致的事实。
- `selectSchedule()` 或 `loadCore()` 切到不同场次后，旧场次事实即使仍在内存中也不会进入新场次 DOM；新场某一辅助请求失败时保持该分区错误和重试，不回退复用上一场事实。
- 同一场次后台刷新期间，所属 `schedule_id` 不变，因此继续保留并展示该场自身的旧名单与汇总；latest-wins 规则保持不变。
- roster 写入和权威刷新继续核对当前场次；成功刷新同时更新事实所属场次，跨场旧响应不能写入当前视图。

新增 `frontend/tests/trainer-scheduling-pages.test.ts` 三条真实组件回归：

1. A 有名单/签到/档案，点击 B 后在 B 请求 pending 期间不显示 A 学员或 A 汇总；B 名单失败后仍不复用 A，并隐藏技术错误。
2. 同一场次后台刷新期间保留该场自己的旧名单与汇总。
3. `loadCore()` 解析出不同 requested schedule 时同样隔离旧事实，辅助失败不误归属。

验证结果：

- T03 红灯先复现旧行为：跨场测试明确看到 B 标题下仍出现 A 学员“阿青”和 A 履约汇总；实现后转绿。
- `trainer-scheduling-pages.test.ts`：`59/59 passed`。
- F-TRAINER-01 专项与相关 API：`7 files / 100 tests passed`。
- 全量前端：`40 files / 470 tests passed`。
- `npm run typecheck`：通过。
- `npm run build`：通过，`671 modules transformed`。
- 保持 `Status: ready-for-human / Progress: resolved`，等待总控第二轮独立复验。

## 总控第二次审查（2026-08-27）

结论：**暂不通过，需一项定向修复。** 独立执行 `7 files / 97 tests`、全量 `40 files / 467 tests`、typecheck、build（671 modules）均通过；T12 preflight、T04 时间边界与 T13 媒体恢复证据成立。但 T03 跨场次切换仍存在事实误归属：

- `selectSchedule(item)` 会先把 `selected` 切到场次 B，再异步读取 B 的 roster/attendance/records；此前场次 A 的三组数组不会同步清空或带 schedule 归属。在 B 请求未完成期间，模板会把 A 的学员名单与四分类汇总显示在 B 的场次标题下；若 B 某辅助读取失败，该误归属可能持续。
- `loadCore()` 选择新的 requested/initial 场次时存在同类窗口。latest-wins 只能阻止旧响应覆盖新响应，不能阻止已经存在的旧事实被当前模板错误解释为新场次事实。
- 定向要求：跨场次切换时三组事实必须清空或绑定各自 schedule id，绝不能误归属；同一场次后台刷新仍应保留该场次自身旧事实。补 A→B pending、B 辅助失败、same-schedule background preserve 三个真实组件回归，随后重跑专项、相关、全量、typecheck、build。不得修改 maturity 或进入下一功能。

## 总控第二次审查整改完成（2026-08-27）

上述定向缺口已按前述“第二轮定向整改交接”完成：三类事实分别绑定所属场次，`selectSchedule` 与 `loadCore` 的跨场切换均不再显示上一场事实，同场后台刷新仍保留本场旧事实。红灯复现、三条组件回归及最终验证证据见上；最终为专项相关 `7 files / 100 tests`、全量 `40 files / 470 tests`、typecheck 与 build（671 modules）全部通过。状态恢复为 `ready-for-human / resolved`，未修改 maturity。

## 总控最终独立复验（2026-08-27）

结论：**F-TRAINER-01 逻辑审查通过并封存。** 总控独立复核了三类事实的 `schedule_id` 归属门槛及跨场/同场刷新语义，并重新执行最终验证：

- `trainer-scheduling-pages.test.ts`：`59/59 passed`，覆盖 A→B pending、B 辅助失败不复用 A、同场后台刷新保留本场事实。
- 全量前端：`40 files / 470 tests passed`。
- `npm run typecheck`：通过。
- `npm run build`：通过，Vite 6.4.3，`671 modules transformed`。
- T01 继续为 PARTIAL，T02–T04/T11–T13 保持原有 maturity；未修改 pageRegistry 或 `docs/domain/**`。

当前没有可接管的训练师真实登录会话，因此 375×812 有数据主链仍明确留作人工视觉补证；未登出其他账号、未输入凭据，也未把空态、源码或自动化冒充浏览器视觉证据。该人工证据不影响本功能合同与状态机逻辑封存。任务保持 `Status: ready-for-human / Progress: resolved`，总控可进入 F-TRAINER-02。
