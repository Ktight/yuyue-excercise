# 21 学员取消自己的预约

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 流程：`F-STUDENT-02`
- 页面：S03 场次详情、S04 我的预约
- 主链：学员从本人 booked Booking 发起取消 -> 明确确认课程名称与开始时间 -> 服务端在开课前裁决 -> 同一 Booking 变为 `cancelled` -> `held` 预占变为 `released`，`none` 保持 `none` -> CourseSchedule 不被取消/修改 -> 历史保留 -> 后续符合规则时预约恢复同一 Booking
- 当前基线：S03/S04=`LIVE-V2`

## 权威上下文

- `.scratch/mobile-ui-definition/interaction-flows.md` 的 F-STUDENT-02
- `.scratch/mobile-ui-definition/pages.md` 的 S03–S04
- `.scratch/mobile-ui-definition/interaction-map.md`
- `docs/frontend/page-component-map.md`
- `docs/frontend/phase-2-5-backend-contract.md`
- `openapi/backend-v2.json`
- `backend/application/commands/v2_scheduling.py:578-624`（只读事实）
- 视觉参考图继续只作为 375px 信息层级参考，不作为权限/API 真相

## 首轮只读审查要求

先只读审查并写回证据，不得修改业务代码、测试、maturity、pageRegistry、`docs/domain/**`，不得进入 F-STUDENT-03。

1. S03/S04 取消函数必须仅允许 `student`；其余四角色直接挂载/直调均零 Booking 读写。
2. 取消入口只来自本人列表或详情中权威 `Booking.status=booked`、无 attendance、schedule 尚未开始的对象；不得仅凭客户端时间或 Schedule 字段制造资格。
3. S03 若提供取消入口，必须先从本人 Booking 列表按当前 schedule 的 `viewer_booking_id` 找到并纵深核对同一 Booking；不得把 schedule id 当 booking id。
4. S04 列表必须纵深隔离 foreign/malformed/duplicate Booking；取消按钮绑定当前可见 Booking id，route/tab 切换不得错绑旧对象。
5. 点击取消前对话框必须显示课程名称与明确开始时间，并说明只取消本人预约、场次保持；不能只显示泛化说明。
6. 用户关闭/拒绝确认必须零 POST、零 toast、零状态改写。
7. 取消函数与按钮双层防重；不同 Booking 之间也必须使用明确的写 identity，迟到响应不能改写当前对象或释放新对象的锁。
8. 写前必须权威重读本人 Booking 列表并确认同一 id、status booked、无 attendance、schedule identity/公司/时间仍一致；事实变化则零 POST并收敛最新状态。
9. 字面调用 `POST /api/bookings/{booking_id}/cancel/`；请求体只能是冻结 `{reason}`，不得传 schedule/student/status/hold 或 scope override。默认原因是否发送空串或稳定中文须与 UI/测试一致。
10. 成功 2xx 必须纵深验证返回 Booking id 与写入目标相同、本人 own-scope/company、status cancelled、cancelled_at、reason、schedule identity 不变；异常成功响应不得 toast 或改写列表。
11. 权益状态机必须验证：原 held -> returned released 且 hold_type/value 不变；原 none -> returned none；不得把 released 说成退款/充值或客户端自行加余额。
12. 必须验证返回 schedule 的 id、status、starts_at/ends_at、capacity 等关键事实与写前版本一致；取消个人 Booking 不能显示/暗示整个 CourseSchedule 被取消。
13. 重复取消后端可幂等返回同一 cancelled Booking；前端应收敛到同一 id 的已取消历史，不得创建第二条、显示二次成功或恢复按钮错误。
14. `booking_has_attendance`、`booking_not_cancellable`、403、404、409、网络/5xx 必须安全映射；404/409 后权威重读本人列表，网络/5xx 保留原合法 Booking并允许重试。
15. 成功后 S04 自动移出“待上课”并进入“已取消”，保留 cancelled_at/reason/hold released；筛选空态不能把写失败冒充已取消。
16. 与 F-STUDENT-01 的恢复链闭合：cancelled Booking 再次符合预约条件时，S03 的 viewer booking identity 与预约成功响应必须仍为同一 Booking id；本任务只核对取消侧不破坏这一事实，不重写预约逻辑。
17. 自动化覆盖五角色、确认内容/拒绝、exact body、防重、写前重读、route/tab/对象竞态、异常 2xx、held/none、幂等重复、稳定冲突、成功列表迁移、失败保留与同一 id 恢复兼容。
18. 375×812 真实有数据学员会话核对确认弹窗、长课程名/时间、按钮触控、成功迁移和无横向滚动；无可接管 student 会话则人工待验，禁止切号或输入凭据。

## 边界

- 首轮只读，不修改共享文件。
- 不审查 F-STUDENT-03 签到；不得修改 S03/S04 maturity。
- 不把浏览器权限不足当成功证据。

## Comments

## 前端首轮只读交接（2026-08-27）

### 结论

S03/S04 的 registry、路由与文档成熟度均为 `LIVE-V2`，后端取消本人 Booking 的事务和字面端点也已开放；但按本任务 18 条逐项核对，**F-STUDENT-02 当前逻辑审查不通过**。真实 UI 只有 S04 提供取消，当前实现是“泛化确认 -> 直接 POST -> 忽略响应 -> 重载列表”，缺少写前本人 Booking 权威重读、目标/代次锁、成功响应与 hold/schedule 状态机验证、稳定冲突收敛及取消结果迁移证据。S03 完全没有取消入口。本轮只读，未修改业务代码、测试、maturity、pageRegistry 或 `docs/domain/**`，未进入 F-STUDENT-03。

### 当前真实调用链与权威后端事实

1. `pageRegistry.ts:97-98` 将 S03 `/student/courses/:id` 与 S04 `/student/bookings`（alias `/student/schedule`）标为 student-only LIVE；`router/index.ts:101-102` 分别装配 `CourseDetail.vue`、`BookingList.vue`。
2. S03 `CourseDetail.vue:1-21` 只实现场次读取与预约/恢复，没有 `cancel` 函数、取消按钮或本人 Booking 列表读取。它仅解析 schedule 内的 `viewer_booking_id/viewer_booking_status`，未将其用于取消。
3. S04 `BookingList.vue:16` mount 后调用 `bookingApi.getMyBookings()`；`courses.ts:198` 通过通用分页读取 `GET /api/bookings/`，不传 scope/filter。后端 `v2_scheduling.py:45-67` 对 student 强制 `student__account_id=actor.id`，因此列表是后端 own-scope。
4. S04 `BookingList.vue:12` 将 parsed Booking 按 tab 派生：未来 `booked` 为“待上课”，过去 `booked` 为“历史”，`cancelled` 为“已取消”。取消按钮在 `:19` 仅出现在 upcoming + booked 卡片。
5. 点击按钮调用 `BookingList.vue:17 cancel(item)`：先检查 student/status/全局 `cancelling`，再打开 `showConfirmDialog`；确认后固定调用 `bookingApi.cancel(item.id,'学员本人取消')`。`courses.ts:192-193` 形成字面 `POST /api/bookings/{booking_id}/cancel/` 与精确 `{reason:'学员本人取消'}`。成功响应被丢弃，立即 toast“预约已取消”，随后 `await load()`。
6. OpenAPI `backend-v2.json:1206-1280,8798-8808` 声明该 POST、200 Booking 与 `BookingCancelRequest`；body 只有可选 `reason`，`additionalProperties:false`。前端固定非空中文原因属于合同内行为。
7. 后端 `v2_scheduling.py:578-624` 在事务内锁 schedule、student、entitlement、booking；student 必须为该 Booking 对应账号。已 cancelled 直接返回同一 Booking；有 Attendance 抛 `booking_has_attendance`；`now >= schedule.starts_at` 抛 `booking_not_cancellable`；held 变 released，none 保持 none；写 cancelled_at/by/reason 和审计，但不修改 CourseSchedule。`test_v2_scheduling_commands.py:73-90` 证明个人取消后 schedule 仍 published；`:92-113` 证明重新预约恢复同一 Booking id；`:243-267` 证明有出勤时保持 booked/consumed。

### 18 条逐项核对

1. **部分满足，P1。** S04 `load()` 与 `cancel()` 都有 `isStudent` 函数门槛（`BookingList.vue:16-17`），非 student 直调可零读取/零取消；S03 没有取消函数。F-STUDENT-01 的四角色 mount 测试覆盖 S04 零读取与零 `book`，但没有直调 `cancel()` 并断言四角色零 `bookingApi.cancel` 的矩阵。
2. **不满足，P0。** UI 入口以 `status==='booked'` 加客户端 `new Date(schedule.starts_at)>new Date()` 派生 upcoming（`:12,19`）；按钮没有要求 `attendance===null`。资格没有来自写前重读的本人 Booking 事实，也没有后端 `can_cancel` 字段；直接函数调用只验 status，不验 attendance、schedule id/company/开始时间。当前主要依赖客户端时间制造资格。
3. **不满足，P0。** S03 没有取消入口，也不调用本人 Booking 列表去核对 `viewer_booking_id`；因此既没有误用 schedule id，也没有实现文档要求的 S03 取消链（`interaction-flows.md:296`）。
4. **部分满足，P0/P1。** `parseBooking()` 会隔离 foreign company 和 malformed Booking，且取消按钮传当前 card 的 Booking 对象/id；但 `load()` 没有 seen set，重复合法 Booking 会重复进入 DOM。异常项被静默丢弃，无 partial/all-invalid 提示。列表读取无 generation/latest-wins；取消也没有 target identity 与列表 generation，缺 route/tab/后台刷新竞态证明。
5. **不满足，P1。** 确认标题为“取消本人预约”，message 只有“仅取消你在本场次的预约，并释放对应权益预占”（`:17`）。未显示课程名称、明确开始时间，也未明确写出“整个场次保持不变”；页面底部虽另有“不取消整个场次”，不能替代对话框的目标确认。
6. **源码满足、缺测试，P1。** `showConfirmDialog` reject 会进入空 catch 并 return，发生在设置 `cancelling`、清错误、POST、toast 和列表修改之前，所以拒绝确认是零 POST/零 toast/零状态改写。现有学员测试未覆盖。
7. **不满足，P0。** `cancelling` 可阻止确认后的函数重复调用，但锁在确认对话框完成后才建立，同一/不同 Booking 可并行打开多个确认框。模板仅禁用当前 id 的按钮，其他按钮看似可点；函数则用任意非空 cancelling 阻止所有写，UI 与函数锁不一致。没有 write generation/target identity，迟到响应可重载当前列表并无条件在 finally 清空锁。
8. **不满足，P0。** 确认后直接 POST，没有重读本人 Booking 列表；未再次确认同一 id、booked、无 attendance、schedule/company/时间一致。用户查看后 Booking 被签到、场次开始或列表事实变化时仍会发 POST，只靠后端冲突裁决。
9. **满足，P1。** `bookingApi.cancel()` 使用 `/api/bookings/{booking_id}/cancel/` 且 body 精确 `{reason}`；S04 固定 `reason='学员本人取消'`，不传 schedule/student/status/hold/scope。`scheduling-attendance-api.test.ts:24,34` 只证明管理原因的 wrapper 形状，未证明学员固定原因及无附加字段。
10. **不满足，P0。** S04 完全忽略 cancel 2xx 返回值；未验证 id、company、student 结构、status cancelled、cancelled_at/reason、schedule identity。malformed/foreign/仍 booked 的 2xx 也会 toast 成功并触发 load，存在假成功。
11. **不满足，P0。** 未比较写前/写后 hold。没有验证 held→released 且 type/value 不变，也没有验证 none→none。后续列表 parser 虽接受 released/none，但 cancelled 卡片模板优先显示取消时间/原因，不显示 `holdText()`，所以已取消记录看不到“预占已释放”。当前没有“退款/充值”字样，也不计算余额，这一点正确。
12. **不满足，P0。** 未验证返回 schedule 的 id/status/time/capacity 与写前事实一致，也未消费返回 schedule。页面 footer 固定说明个人取消不会取消整个场次，文案方向正确；但异常 2xx 中 schedule 被标 cancelled 时仍会先 toast 成功，无法证明状态机未被前端错误接受。
13. **不满足，P1。** 后端在 `booking.status==cancelled` 时幂等返回同一对象（`v2_scheduling.py:600-601`）。正常成功重载后按钮会消失，但前端若对旧对象再次直调，仍会再次 POST并再次 toast“预约已取消”；若首次成功后的列表刷新失败，旧 booked 卡片和按钮仍保留，更容易触发二次成功。没有同一 id 收敛/不二次提示测试。
14. **不满足，P0。** 当前 `errorText()` 映射的是 `booking_cancellation_closed`、`booking_already_cancelled`、`schedule_started`（`BookingList.vue:15`），不是实际冻结 `booking_has_attendance`、`booking_not_cancellable`。403/404/409 落安全 fallback，不泄露动态技术 message；network/5xx 也安全且原 items 尚在。但 404/409 不自动权威重读列表，写错误后按钮只是调用普通 `load()`，不是冻结目标的取消重试/冲突收敛。
15. **不满足，P0。** 成功后只有再次 GET 决定列表。若 GET 成功，cancelled 项会从 upcoming 消失，但 tab 仍停在 upcoming，不会自动进入/突出“已取消”；用户需手动切 tab。若 GET 失败，toast 已宣称取消成功，而旧 booked 项仍显示在待上课并可再次取消。取消历史虽显示 cancelled_at/reason，但不显示 released hold；因此成功写与刷新失败未分区表达。
16. **取消侧未证明，预约侧兼容，P1。** F-STUDENT-01 已在 S03 校验 `viewer_booking_status=cancelled` 时预约成功响应必须保留原 `viewer_booking_id`，测试 `student-booking-flow.test.ts:258-263` 覆盖错误 id 拒绝与相同 id 成功。取消侧不消费响应、不记录同一 id，也没有 cancel→history→restore 的串联回归；不能证明它未破坏恢复链，只能依赖后端幂等与唯一约束。
17. **不满足，P0/P1。** 当前相关自动化只有：S04 own-list/按钮文案 smoke（`student-pages.test.ts:109-114`）、通用 cancel path/body 的管理原因断言（`scheduling-attendance-api.test.ts:10-35`）、F-STUDENT-01 的角色读取矩阵与恢复 id 测试。缺五角色 cancel 直调、确认内容/拒绝、学员 exact body、确认期/请求期防重、写前重读、对象/tab竞态、异常2xx、held/none、幂等重复、两稳定冲突、404/409重读、成功消费/刷新失败、列表迁移及 cancel→restore 串联。
18. **人工待验，P2。** 当前无可接管 student 会话，遵令未登出、未切号、未输入凭据，也未用空态替代主链。375×812 的真实长课程名/时间确认框、触控目标、成功迁移、released 展示与横向滚动均待人工补证。

### 现有自动化与独立运行

只读运行：

`npm.cmd test -- --run tests/student-booking-flow.test.ts tests/student-pages.test.ts tests/scheduling-attendance-api.test.ts --reporter=dot --silent=passed-only`

结果：**3 files / 47 tests passed**。这些绿色测试证明 F-STUDENT-01 预约链、基础 S04 列表 smoke 和通用 API wrapper，没有覆盖上述取消 P0/P1。

### 缺口分级与成熟度判断

- **P0：** S03 取消入口与 viewer Booking 核对；S04 资格/去重；确认期即建立 target lock；写前 own-list 重读；2xx Booking/hold/schedule 状态机校验；稳定冲突与404/409收敛；成功响应先落事实并把刷新失败分开表达。
- **P1：** 确认框课程名称/时间/场次保持文案；拒绝确认自动化；幂等不二次成功；取消历史 released 展示；取消到恢复同一 id 串联测试。
- **P2：** 375×812 真实 student 有数据浏览器验收。
- **成熟度：** registry/docs 当前仍为 `LIVE-V2`，本轮遵令不改；但按当前源码和测试，F-STUDENT-02 的逻辑验收成熟度不成立，应保持 changes-required，待 P0/P1 完成并由总控独立复验后封存。

## 总控第一次审查与定向整改边界（2026-08-27）

结论：**不通过，只整改 F-STUDENT-02。** 首轮 P0/P1 与源码和后端事务状态机一致；现有 47 项绿色测试不能证明取消本人 Booking 的真实性。

按原 18 条完整收口：

1. 建立本流程局部取消状态机/parser，校验写前 Booking、成功 cancelled Booking、held→released / none→none、hold type/value 不变、schedule 关键快照不变、attendance 为空、同一 Booking id；异常 2xx 零 toast、零假迁移。
2. S03 仅在权威 schedule 的 `viewer_booking_status=booked` 且 `viewer_booking_id` 合法时，从本人列表找到并纵深核对同一 Booking后显示取消；不得用 schedule id。S03 route reuse 必须清除旧 Booking/取消状态并废弃迟到读写。
3. S04 列表按 id 去重，partial/all-invalid 与真实 empty 分开；取消目标必须来自当前权威 parsed item。不得把客户端时间当最终资格，只可用于隐藏明显已开始入口，写前仍以本人列表+后端裁决为准。
4. 确认框必须含课程名、明确开始时间、“仅取消本人预约、整个场次保持不变”。target identity 锁在打开确认框前建立；拒绝为零 POST/零 toast/零状态变化，确认期和请求期均防重复，旧 target 的迟到完成不得清除新锁或改写新对象。
5. 确认后先权威重读本人列表，核对同一 id/booked/无 attendance/company/schedule/time/hold 与写前一致；变化时零 POST并收敛。POST exact `{reason:'学员本人取消'}`。
6. 成功先以已验证 2xx 在本地将同一 id 收敛为 cancelled，再 toast；S04 自动进入并突出已取消记录，显示 cancelled_at/reason/released 或 none。随后后台权威重读失败只能提示“取消已确认、刷新失败”，不得回滚为 booked、重复按钮或冒充整场取消。S03 同样隐藏取消入口并显示个人取消事实。
7. 已 cancelled 的写前重读视为幂等收敛：零二次 POST、零二次成功 toast；映射 `booking_has_attendance`、`booking_not_cancellable`、403/404/409/network/5xx。404/409 权威重读本人列表并按同一 id收敛，网络/5xx保留合法原事实与重试入口。
8. TDD 覆盖第17条完整矩阵，至少包含 S03/S04 五角色、确认文本/拒绝、确认期多目标锁、写前变化零写、异常2xx、两种hold、schedule不变、幂等、冲突重读、成功写+刷新失败、列表迁移、route reuse与 cancel→restore 同 id 兼容。完成后跑专项、相关、全量、typecheck、build。

只允许修改 S03/S04、F-STUDENT-02 局部 helper、必要 API contract 测试及 task21；不得重写 F-STUDENT-01 创建预约，不得改 maturity/pageRegistry/`docs/domain/**`，不得进入签到。浏览器人工边界不变。

## 总控第二次审查（2026-08-27）

第一次整改的确认目标、写前重读、exact POST、成功 transition、held/none、本地迁移、冲突与 route reuse 主链已通过源码复核；尚有四处恢复/异常边界需定向收口：

1. **取消终态列表仍接受不可能组合。** `parseOwnBookingList()` 复用通用 Booking parser，会接受 `status=cancelled` 但带 attendance、或 hold 为 `held/consumed` 的对象；S03/S04 随后可能显示“已取消”同时“已核销”。本取消流程的列表 parser 必须拒绝 cancelled+attendance，并要求 cancelled 的 hold 只能是原无预占对应 `none`，或有预占对应 `released`。异常终态不得进入 DOM。
2. **异常列表不能被误判为对象消失。** S03/S04 的 404/409 reconcile 若 parser 丢弃目标且 `invalidCount>0`，当前会按“已不在本人列表”移除旧 Booking。只有权威原始列表真实为空/无目标且没有解析异常时才能判定缺失；存在异常时保留原合法事实并提示“最新状态无法确认”。成功后的后台 refresh 同样只能用合法 cancelled 终态覆盖本地已验证结果。
3. **S03 同 route 重载可留下永久取消锁。** `currentCancel()` 绑定 `loadGeneration`，但同 route `load()` 会递增 load generation却不递增 cancel generation/清 active id；旧操作 finally 因 identity 失效又无法释放，页面会永久保持 `activeCancelId`。同 route load 开始必须明确废弃旧取消代次并安全释放旧锁，同时保证旧 finally 不能清除之后的新锁。补确认期/请求期触发同 route load 的真实组件回归。
4. **S03“取消已确认、刷新失败”没有可执行恢复。** 此时 viewerBooking 已 cancelled，模板只在 `canCancelBooking` 时显示“重试取消”，实际没有任何按钮可重读预约事实。提供明确的“重试同步预约”入口，调用安全的当前 route/list 重读而非二次 cancel。另，用户拒绝确认不得清掉进入弹窗前已有的 cancel error/retry 状态；暂时 target lock可见，但关闭后页面事实应恢复原样。

第二轮只允许修改 `studentCancellationFlow.ts`、S03/S04 和取消专项/task21；不得扩改创建预约、API wrapper、maturity/pageRegistry/docs/domain或签到。保存 RED/GREEN并跑专项、相关、全量、typecheck、build。

## 前端第一次整改交接（2026-08-27）

### 结论与边界

F-STUDENT-02 的 8 组定向整改已落盘，等待总控独立复验。仅修改 S03、S04、局部取消 helper、取消流程/API 合同测试和本任务记录；未修改预约创建 API、S03/S04 maturity、pageRegistry、`docs/domain/**`，也未进入 F-STUDENT-03。

### TDD 红绿证据

- RED 1：新增 S04 真实组件确认框测试首次为 **1 failed / 1 total**，旧实现只显示泛化说明，缺课程名、开始时间和“整个场次保持不变”。
- RED 2：新增 S03 真实组件测试首次两项失败：没有读取本人 Booking，且没有按 `viewer_booking_id` 提供取消入口；route reuse 测试中的旧 viewer 请求也无法建立。
- GREEN：最终 `student-cancel-booking-flow.test.ts` **19/19**，取消 API wrapper 另有 **1** 个 exact-body 合同用例；与既有排课 API 文件合跑后专项为 **2 files / 24 tests passed**。

### 八组整改结果与源码证据

1. **局部状态机/parser。** `studentCancellationFlow.ts:8-56` 新增本人列表解析/按 id 去重、取消资格、写前快照比较、取消 2xx transition parser、安全错误映射和确认内容。成功必须是同一 Booking/company/student、`cancelled + cancelled_at + 固定 reason`，schedule 稳定快照不变；只接受 `held→released` 或 `none→none` 且 hold type/value 不变，异常 2xx 零 toast、零迁移。
2. **S03 viewer Booking 链。** `CourseDetail.vue:23-33,47` 仅当当前 schedule 带合法 `viewer_booking_id/status` 时读取本人列表，并纵深核对同一 schedule/Booking；`cancelCurrentBooking()` 在 `:61-86` 使用 Booking id 而非 schedule id。route load/cancel generation 会废弃 A→B 的迟到 viewer 读取、取消响应与刷新结果；取消后显示“本人预约已取消”和真实 hold，既有恢复调用仍以相同 Booking id 校验。
3. **S04 列表事实。** `BookingList.vue:27-40` 对 own-scope 响应运行 parser，区分 genuine empty、partial、all-invalid；重复 id 只保留一条。取消目标必须是 `items` 中当前对象且通过 status/attendance/future/hold 门槛，不能用外部旧对象直调。
4. **确认与共享锁。** `BookingList.vue:68-95` 在打开确认框前建立 `activeCancelId + cancelGeneration`；确认期和请求期所有 target 共用单飞锁，函数与按钮双层防重。拒绝确认释放当前 identity，零 POST、零 toast、零状态改写。确认正文来自 helper，包含完整课程名、上海显示时间、“仅取消本人预约，整个场次保持不变”。
5. **写前权威重读与 exact POST。** S03/S04 确认后均执行无 query 的 `GET /api/bookings/`，按当前 id 重验 booked、无 attendance、company/schedule/time/hold 快照；事实变化则本地收敛且零写。`scheduling-attendance-api.test.ts:55-59` 证明字面 `bookings/41/cancel/` 且 body 仅 `{reason:'学员本人取消'}`。
6. **成功先落事实、刷新失败隔离。** S04 `BookingList.vue:55-66,84-89` 先消费已验证 2xx、upsert 同一 id、切到“已取消”并突出记录、显示 cancelled_at/reason/released 或 none，再后台重读；刷新失败保留 cancelled 和成功事实，只提示“取消已确认，最新列表刷新失败”。S03 使用同一顺序，个人取消不会把 CourseSchedule 标为 cancelled。
7. **幂等、冲突和恢复。** 写前发现同一 id 已 cancelled 时零二次 POST/toast并收敛；`booking_has_attendance`、`booking_not_cancellable`、403/404/409/network/5xx 均走稳定安全文案。`BookingList.vue:42-53` 在 404/409 后权威重读；缺失则从本人列表移除，已取消则收敛，重读失败明确“暂时无法确认”。网络/5xx 保留原合法 Booking并提供针对当前 id 的重试。cancel→restore 回归证明恢复仍调用当前 schedule，成功 identity 为同一 Booking id。
8. **竞态与矩阵测试。** `student-cancel-booking-flow.test.ts:53-203` 覆盖五角色函数门槛、S03/S04、确认文本/拒绝、多目标锁、去重与异常状态、写前变化零 POST、异常 2xx、held/none、幂等、两稳定冲突、404、网络、成功写+刷新失败、route reuse 和 cancel→restore 同 id。非 student 四角色直接挂载/直调为零 schedule/Booking 读写。

### 验证证据

- 取消专项 + API：`npm.cmd test -- --run tests/student-cancel-booking-flow.test.ts tests/scheduling-attendance-api.test.ts --reporter=dot` → **2 files / 24 tests passed**。
- 相关回归：取消、预约创建、学生页面、学生 API、注册、路由权限、生产文案、全局 UI 共 **9 files / 167 tests passed**。
- 全量前端：`npm.cmd test -- --run --reporter=dot` → **53 files / 647 tests passed**。
- 类型检查：`npm.cmd run typecheck` → **passed**。
- 生产构建：`npm.cmd run build` → **passed，Vite 6.4.3，687 modules transformed**。

### 遗留与人工验收

- 自动化中的 `van-loading` 未注册与精简 memory-router 缺父列表路由属于既有测试 warning，不影响断言或构建；本轮未扩改共享测试基建。
- 当前没有可接管的 student 会话；遵令未登出 company_admin、未切号、未输入凭据。375×812 的真实长课程确认、触控、成功迁移和横向滚动仍列人工待验，未用空态冒充有数据主链。

## 前端第二次整改交接（2026-08-27）

### 结论与 TDD 证据

第二次审查四项已定向收口，等待总控复验。新增真实组件回归最初得到 **19 passed / 6 failed**：三种异常取消终态仍被接受、异常重读误判消失、S03 确认期/请求期同路由重载留下锁、成功后无同步入口、拒绝确认丢失既有错误。第一轮实现后为 25/25；再补 S04 拒绝确认恢复事实的 tracer 首次 **25 passed / 1 failed**，完成后最终 **26/26 passed**。

### 四项整改证据

1. **取消终态严格 parser。** `studentCancellationFlow.ts:8-22` 在通用 Booking parser 之后增加本流程终态约束：cancelled 必须无 attendance；只接受有预占的 `released + count/stored_value + positive value`，或无预占的 `none + null + 0`。cancelled+attendance、cancelled+held、cancelled+consumed 均计入 invalid 并从 DOM 隔离。
2. **invalidCount 不等于对象消失。** S04 `BookingList.vue:42-53,56-66` 和 S03 `CourseDetail.vue:60-61` 的 reconcile/refresh 都只在“目标缺失且 parser 无异常”时认定权威消失；目标因异常被丢弃时保留旧合法 Booking 或本地已验证 cancelled 结果，并显示“最新状态暂时无法确认”。写前 preflight 也采用同一防御（S04 `:82`、S03 `:88`）。
3. **S03 同 route 取消代次。** `CourseDetail.vue:38-43` 每次 `load()` 开始显式递增 cancel generation、释放旧 active lock；旧确认/请求返回因 token+route generation 不匹配而不能写 UI，旧 finally 也不能清除随后建立的新锁。真实组件分别覆盖确认 pending 重载、POST pending 重载，以及“新确认锁建立后旧 POST/finally 到达仍保持新锁”。
4. **同步重试与拒绝恢复。** S03 `CourseDetail.vue:60-73,104` 在成功 2xx 后刷新失败设置 `cancelSyncRequired`，显示“重试同步预约”，只调用本人列表 GET，绝不二次 POST cancel；异常同步继续保留本地 cancelled。打开取消弹窗前保存错误/重试状态，拒绝时恢复（`:80-82`）。S04 也在 `BookingList.vue:74-76` 恢复弹窗前错误与 target retry id，避免取消重试被用户关闭后丢失事实。

### 新增回归覆盖

- `student-cancel-booking-flow.test.ts:206-273` 覆盖三类不可能终态、S04 conflict invalid target、S04 success refresh invalid target、S03 确认期和请求期同 route reload、旧 finally/新锁隔离、同步重试零二次 cancel，以及 S03/S04 拒绝确认恢复既有错误。
- 原 19 项取消主链回归全部保留；本轮未修改预约创建或 API wrapper 测试。

### 最终验证

- 取消专项：`student-cancel-booking-flow.test.ts` → **1 file / 26 tests passed**。
- 相关回归：**9 files / 174 tests passed**。
- 全量：**53 files / 654 tests passed**。
- `npm.cmd run typecheck`：**passed**。
- `npm.cmd run build`：**passed，Vite 6.4.3，687 modules transformed**。
- 全量运行出现既有远期 fake-time `TimeoutOverflowWarning`，无失败且与本次取消代码无关。

### 边界与人工项

仅修改 `studentCancellationFlow.ts`、S03、S04、取消专项和 task21；未修改创建预约、API wrapper、maturity、pageRegistry、`docs/domain/**` 或签到。仍无可接管 student 会话，375×812 真实有数据人工验收继续待补。

## 总控独立复验与封存（2026-08-27）

第二轮四项按源码与真实组件回归逐条复验通过：异常 cancelled 组合被隔离；`invalidCount` 不会把被 parser 丢弃的目标误判为消失；S03 同 route 重载会废弃旧取消代次并释放旧锁，旧 `finally` 不会清除新锁；成功后同步失败只提供本人预约 GET 重试，不会再次取消。拒绝确认恢复既有错误与重试身份，未发现新的 P0/P1。

总控独立执行：取消专项 **1 file / 26 tests passed**；全量 **53 files / 654 tests passed**；typecheck 通过；production build 通过（Vite 6.4.3，**687 modules transformed**）。运行中仅有既有 Vant/memory-router warning 与远期 fake-time `TimeoutOverflowWarning`，无测试或构建失败。

F-STUDENT-02 逻辑审查封存通过。375×812 真实有数据 student 会话仍保留为人工视觉补证，不以 company_admin 会话或空态替代。
