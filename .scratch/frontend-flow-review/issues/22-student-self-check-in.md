# 22 学员自主签到

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 流程：`F-STUDENT-03`
- 页面：S04 我的预约、S05 自助签到
- 主链：本人有效 booked Booking -> 开课前 30 分钟至场次结束前进入/提交 -> 空请求体签到 -> 服务端按开课后 10 分钟阈值裁决 `present|late` -> 同一 Attendance 幂等收敛 -> held 权益变为 consumed 并核销，none 保持 none -> S04 展示同一 Booking 的真实签到事实
- 当前基线：S04/S05=`LIVE-V2`

## 权威输入

- `.scratch/mobile-ui-definition/interaction-flows.md:301-309`
- `.scratch/mobile-ui-definition/interaction-map.md:160-163`
- `.scratch/mobile-ui-definition/pages.md:242,266-268`
- `.scratch/mobile-ui-definition/backend-ui-input.md:127-130`
- `docs/frontend/page-component-map.md:50-51`
- `docs/frontend/phase-2-5-backend-contract.md:113-119`
- `openapi/backend-v2.json` 的 `/api/bookings/{booking_id}/check-in/`、`Attendance`、`BookingAttendance`
- `CONTEXT.md:69-80`

## 冻结验收要求

1. S04/S05 的读取、重试和签到函数都必须有函数级 student 门槛；super_admin、company_admin、store_manager、trainer 直接挂载或直调均零请求、零成功提示。
2. S05 路由 `booking id` 必须是正整数；缺失、0、负数、浮点、非数字及 route reuse 都要安全收敛。A 的迟到读取/写响应不得覆盖 B。
3. 首读只能从本人 Booking 合同取得目标；校验 actor 为 student、company scope、Booking id、student/schedule 交叉引用、`booked`、无 attendance、场次 `published`、时间结构和权益预占结构。账号 ID 不等于 StudentProfile ID，不得错误比较二者；本人身份依赖后端本人 scope，并做公司/结构/交叉引用防御。
4. S04 仅对 booked、无 attendance 且按客户端当前时钟处于冻结窗口的预约显示“自助签到”入口；客户端时间只决定 affordance，不替代服务端裁决。窗口外应说明“尚未开放/已结束”，不得提供注入式写入口。
5. 点击签到必须函数级 single-flight；同一 Booking 的确认期/请求期重复触发只产生一次写请求。不同 route/target 之间共享 identity/generation 锁，旧 `finally` 不得清除新锁。
6. 写前必须再次权威读取本人 Booking 并复核第3条事实及当前 target identity；发生取消、场次取消/完成、attendance 已存在、schedule/student/公司变化时不得盲写。
7. 若写前已存在合法 `present|late` Attendance，应按幂等成功事实收敛并显示同一结果，**不得再次 POST、不得再次 toast 新成功**。
8. 字面调用 `POST /api/bookings/{booking_id}/check-in/`，请求体为空；不得发送 `{}`、attendance id、status、checked_in_at 或任何自选 `present/late/absent/leave` 字段。
9. 2xx 响应必须运行时验证：Attendance id、booking/schedule/student 与写前事实一致；status 只能 `present|late`；checked_in_at 有效；operated_by_id 为当前账号；不得接受 `absent|leave`、错对象、错公司链、缺字段或技术值进入 DOM。
10. 核销事实必须一致：held count/stored_value 的成功 Attendance deduction type/value 必须匹配预占且 deducted_at 有效；none 必须为 null/0/null。成功后重读同一 Booking，held 必须变 consumed，none 保持 none，嵌套 attendance 必须与响应同一 Attendance。
11. 成功写和成功后同步失败分离：合法 2xx 先保留已验证签到结果；后续 Booking 重读失败不得回滚或提示“签到失败”，应提供只 GET 的“重试同步”，绝不二次 POST。
12. 网络不确定、404/409 和稳定业务错误必须先权威重读本人 Booking 后收敛：若 Attendance 已存在则显示该事实；若仍未签到则保留可重试状态。不得因异常列表项被 parser 丢弃而误判目标不存在。
13. 至少安全映射真实稳定码：`self_checkin_window_closed`、`booking_not_active`、`schedule_not_attendable`、`student_account_disabled`、`student_disabled`、`membership_balance_changed`、`attendance_requires_correction`；不得继续依赖不存在的 `booking_cancelled`/`schedule_cancelled`。
14. 重复签到必须收敛到同一 Attendance，不重复核销、不重复成功提示。特别覆盖首次请求网络响应丢失后重试，以及跨 present/late 阈值或场次结束后恢复页面的情形；前端优先 GET 发现既有 Attendance，规避重复 POST。
15. S05 状态分层完整：首次 loading、保留合法事实的后台同步、真实 empty、403、404、409、网络/5xx、异常响应、重试；本地路由错误不得显示网络重试或发请求。
16. UI 只显示用户语言“出勤/迟到”，不得泄漏 `present/late`、Attendance/Booking ID、HTTP 状态、API/OpenAPI/V1/V2。学员不能选择迟到、缺席、请假，也不能自行更正。
17. S04 与 S05 必须显示同一 Booking 的 attendance、签到时间和核销状态；成功返回 S04 后不得靠 toast 猜成功。取消入口在 attendance 存在后消失。
18. 自动化至少覆盖：五角色矩阵、非法 route、route reuse/latest-wins、窗口 affordance、写前变化零写、确认/请求 single-flight、exact empty-body API、异常2xx、present/late、held/none、网络不确定恢复、幂等零二次写、所有稳定码、成功写+同步失败、同 Booking 回 S04。
19. 375×812 人工验收：有数据 student 会话下检查长课程名、时间窗提示、按钮触控、loading/error/result、核销文案、返回 S04、底栏与无横向滚动。没有可接管 student 会话时必须明确保留人工项，不得切换账号、输入凭据或用空态冒充。

## 总控初始源码观察（仅用于询问，不代替前端交接）

- 当前 `CheckIn.vue` 无函数级角色门槛，只把 route id 转字符串；不监听 route reuse，也无 load/write generation。
- `load()` 直接信任 `getMyBookings()` 项并按 id 查找；未使用已有 student runtime parser，也未验证公司、本人 scope、schedule/hold/attendance 纵深。
- `checkIn()` 有 `saving` 短路，但写前不重读；2xx Attendance 被直接写入 DOM，未验证 identity、`present|late`、核销或 operated_by。
- API wrapper 当前 `apiClient.post(url)` 符合“无 requestBody”；既有 API 测试只证明一次字面调用。
- 成功后不重读 Booking，因此页面仍持有旧 hold，无法证明 consumed/none 事实；网络/409 也不以本人列表收敛。
- 当前错误映射使用 `booking_cancelled`、`schedule_cancelled`，而后端真实命令返回 `booking_not_active`、`schedule_not_attendable`，另有余额/账号/档案/更正冲突。
- S04 对任意 `booked && !attendance` 显示签到入口，包括太早或已结束场次。
- 后端即时重复测试已证明同一 Attendance；但命令在检查 existing attendance 前先裁决当前窗口和当前 status，跨阈值/场次结束后的直接重复可能返回冲突。前端必须通过写前 GET/冲突 GET 收敛，不可把再次 POST 当唯一幂等手段。

## 执行边界

先只读交接当前真实逻辑、已有测试和逐条结论，禁止修改代码、测试、maturity、pageRegistry、`docs/domain/**`，禁止进入 F-STUDENT-04。总控确认定向整改边界后再实施。浏览器没有可接管 student 会话时不得登出、切号或输入凭据。

## 前端首轮只读交接（2026-08-27）

### 结论

S04/S05 的 registry、路由、OpenAPI 和后端自助签到命令均已标记/发布为 `LIVE-V2`，字面空 body 端点也正确；但按本任务 19 条逐项核对，**F-STUDENT-03 当前逻辑审查不通过**。S05 真实实现仍是“按字符串 id 从未解析的本人列表查找 -> 直接 POST -> 直接信任 Attendance 响应并 toast”，缺函数级角色/route/identity 防御、写前权威重读、Attendance 与权益状态机 parser、冲突/网络恢复和成功后 Booking 同步。S04 入口也没有 30 分钟至结束前的窗口收口。本轮只读，未修改业务代码、测试、maturity、pageRegistry 或 `docs/domain/**`，未进入 F-STUDENT-04。

### 当前真实调用链与后端合同

1. `pageRegistry.ts:98-99` 将 S04 `/student/bookings`、S05 `/student/bookings/:id/check-in` 标为 student-only `live`；`router/index.ts:102-103` 分别装配 `BookingList.vue`、`CheckIn.vue`。路由守卫能拦正常导航，但不能替代组件函数纵深。
2. S04 `BookingList.vue:27-40` mount 后调用无参数 `bookingApi.getMyBookings()`，使用已存在的取消流程 parser；`:118` 对任意 `booked && !attendance` 渲染 S05 链接，不校验 published 或冻结签到窗口。
3. S05 `CheckIn.vue:10-16` 只把 route param `String()` 化；onMounted 调 `load()`，后者读取 `GET /api/bookings/` 后用 `item.id===route id` 直接找对象并直接提取嵌套 attendance。没有 auth store、student gate、runtime parser、route watch 或 generation。
4. 点击 S05“确认签到”调用 `CheckIn.vue:15`：仅检查本地 booking、`status=booked`、无 truthy attendance、`saving=false`，随后执行 `bookingApi.checkIn(booking.id)`；成功响应直接写 `attendance` 并 toast，不重读 Booking。
5. `courses.ts:198-201` 的 wrapper 调用 `apiClient.post('bookings/{id}/check-in/')`，没有第二个参数，因此前端字面请求确为 `POST /api/bookings/{booking_id}/check-in/` 且无 request body。OpenAPI `backend-v2.json:1320-1413` 同样没有 `requestBody`，200 为 `Attendance`。
6. 后端 `scheduling_views.py:288-310` 明确拒绝非空 `request.data`、只允许 student、先用 `_visible_bookings()` 取得本人 Booking，不可见为 404；`v2_scheduling.py:709-810` 在事务锁内执行窗口、预约/场次/账号/档案、existing Attendance 和权益扣减裁决。
7. 后端窗口为 `[starts_at-30min, ends_at)`；不晚于 `starts_at+10min` 为 present，之后为 late（`v2_scheduling.py:733-760`）。held 成功变 consumed 并按 count/stored_value 扣减，none 保持零扣减；existing status 相同时返回同一 Attendance，状态不同时为 `attendance_requires_correction`（`:762-808`）。窗口、booking 和 schedule 裁决发生在 existing Attendance 返回之前，所以跨阈值或结束后不能依赖再次 POST 等幂，前端必须先 GET 收敛。

### 19 条逐项核对

1. **不满足，P0。** S04 读取/取消函数已有 student 门槛，但其 S05 链接是模板派生；S05 `load()`、重试和 `checkIn()` 完全不读取 auth store，也无函数级 student 门槛。四类非 student 直接挂载/直调可调用本人列表和签到 wrapper，现有测试无五角色零请求矩阵。
2. **不满足，P0。** S05 只检查 `!id.value`；`0/-1/1.5/abc` 都是 truthy 并发 GET。没有 `isPositiveRouteId()`，没有 watch route；A→B 复用不重新读取，A 的请求/写响应也没有 generation/target identity，可覆盖 B。
3. **不满足，P0。** 后端 GET 本身是 own-scope（`application/queries/v2_scheduling.py:45-66`），但页面直接信任数组项。未使用已有 `parseBooking()`（`studentBookingFlow.ts:21`），不验证 actor student、company、Booking/schedule/student 交叉引用、booked、无 attendance、published、时间结构、hold 结构。页面没有错误比较 account id 与 StudentProfile id，但只是因为完全没做身份结构校验；本人归属只能依赖后端 scope，前端仍应做 company/结构/引用防御。
4. **不满足，P0。** S04 `:118` 仅验 booked+无 attendance。未来几天的预约也立即显示入口；开课后至结束前反而因 `visible` 把它移入 history 而看不到入口。没有“尚未开放/已结束”窗口说明，也未验 schedule published。
5. **部分满足，P0/P1。** `saving` 能阻止同一组件请求期的同步重复调用，按钮也 disabled；但无确认阶段、无 Booking/route generation、无跨 target identity，旧 finally 可无条件 `saving=false`。没有确认期/请求期或 route reuse 竞态测试。
6. **不满足，P0。** 点击后不再次 GET，本地旧 booking 直接 POST。取消、场次取消/完成、已有 attendance、scope/company/student/schedule/hold 变化均只能由后端报错，页面不做零写 preflight。
7. **部分源码行为但不成立，P0。** 初次 GET 若 `attendance` truthy，按钮会禁用且零 POST；但没有验证它是否为同一 Booking 的合法 present/late Attendance。absent/leave、错对象或畸形对象也会被当作已完成，不能称为幂等事实收敛；无“零二次 toast”测试。
8. **满足 wrapper，缺独立强证明，P1。** `courses.ts:199-201` 的 `post(url)` 确实不传 `{}` 或 status。`scheduling-attendance-api.test.ts:10-35` 断言 `post('bookings/41/check-in/')`；后端 journey 还证明非空 `{status:'absent'}` 返回 `must_be_empty`。前端页面 smoke 只断言 `checkIn('91')`，没有直接捕获 page→client 的第二参数，但 wrapper 形状正确。
9. **不满足，P0。** 2xx Attendance 直接赋值。未验证 id、booking/schedule/student、company 链、status present/late、checked_in_at、operated_by_id、deduction。`statusText[status] ?? status` 还会把未知技术枚举原样写入 DOM；absent/leave 也被当作合法完成。
10. **不满足，P0。** 没有核对 held count/stored_value 与 deduction type/value/deducted_at，也没有 none→null/0/null。成功后不重读 Booking，页面继续持有旧 held，权益区只有泛化说明，不能证明 consumed/none 或嵌套 attendance 与 2xx 是同一对象。
11. **不满足，P0。** 合法 2xx 后只设置 attendance+toast，不进行 GET。不存在“写成功/同步失败”分区，也没有只 GET 的同步重试；页面无法在网络刷新失败时保留已验证结果并明确告知。
12. **不满足，P0。** 网络不确定、404/409或业务冲突只写 `errorText()`；没有权威 GET 收敛，不会发现其实已生成的 Attendance。也没有 parser invalidCount，无法区分异常项被丢弃与目标真实不存在。
13. **不满足，P0。** 只映射真实 `self_checkin_window_closed`，却仍依赖不存在的 `booking_cancelled/schedule_cancelled`（`CheckIn.vue:13`）。缺 `booking_not_active`、`schedule_not_attendable`、`student_account_disabled`、`student_disabled`、`membership_balance_changed`、`attendance_requires_correction`；403/409/5xx 均退回泛化文案。
14. **不满足，P0。** 页面本地 attendance 存在时不会重复 POST，这是唯一局部保护。首次响应丢失后 retry 会再次 POST；如果跨 present/late 阈值，后端可能返回 correction 冲突；场次结束后先返回 window closed。页面没有“先 GET 找同一 Attendance”的恢复路径，也没有同一 Attendance/零重复 toast/零重复核销测试。
15. **不满足，P0/P1。** 有首次 loading、简单 error、未找到 booking 和 saving；但没有合法事实后台同步、route-local error 分层、parser abnormal、403/409专态、写成功同步失败或只读 retry。非法非空 route 被当网络读取；`load()` 失败时也没有 generation/latest-wins。
16. **不满足，P0/P1。** 不提供 status 选择和更正，这是正确边界；但 present 文案是“已签到”而非冻结“出勤”，schedule status 直接显示英文 `published`，未知 attendance status 会原样泄漏。页面还显式准备展示缺席/请假，异常响应可进入正常结果区。当前未显示 Booking/Attendance ID、HTTP/OpenAPI 技术词，这一点满足。
17. **部分满足，P1/P0。** S04 对合法嵌套 attendance 显示中文状态、签到时间，consumed 用“权益已按出勤核销”；attendance 后取消和签到入口均消失。S05 显示状态与时间，但不显示实际 deduction/consumed/none。返回 S04 是手动 back，S04 会重新 GET而非只靠 toast，方向正确；没有成功后同 Booking 回 S04 的真实回归，也没有 S05→S04一致性校验。
18. **不满足，P0。** 当前只有 `student-pages.test.ts:117-124` 一项 smoke：找到 id、调用 `checkIn('91')`、显示“已签到”、无 input/select；它使用 2099 远未来场次，恰好证明页面未执行窗口 affordance/preflight。`scheduling-attendance-api.test.ts:10-35` 只证明 wrapper 空 body；`router-auth.test.ts:289` 仅证明路由角色守卫。缺五角色、非法 route/reuse、窗口、preflight、双层防重、异常2xx、present/late、held/none、网络恢复、全稳定码、成功+同步失败与回 S04。
19. **人工待验，P2。** 当前无可接管 student 会话；遵令未登出、未切号、未输入凭据，也未用空态替代主链。375×812 的长课程名、窗口提示、触控、loading/error/result、核销文案、返回 S04、底栏和横向滚动均待人工补证。

### 现有自动化与独立运行

只读运行：

`npm.cmd test -- --run tests/student-pages.test.ts tests/scheduling-attendance-api.test.ts tests/router-auth.test.ts --reporter=dot --silent=passed-only`

结果：**3 files / 36 tests passed**。这些绿色测试证明 S05 路由已装配、API wrapper 无请求体以及最小 happy-path smoke，不证明上述 19 条冻结逻辑。

后端已有只读证据：`test_v2_student_journey_api.py:77-95` 覆盖太早409、非空 body 400、同阈值即时重复同 Attendance、非 student 403；`:228-257` 覆盖他人 Booking 404；`test_v2_scheduling_commands.py:221-243` 覆盖窗口与服务端强制 present。它们证明后端合同，不替代前端恢复/竞态/UI 自动化。

### 缺口分级与成熟度判断

- **P0：** S05 五角色函数门槛；正整数 route/reuse generation；Booking/Attendance/权益 runtime parser；S04 冻结窗口入口；写前本人 Booking 重读；2xx纵深；冲突/网络 GET 收敛；成功后 Booking consumed/none 同步；跨阈值/结束幂等恢复；稳定错误码与状态分层。
- **P1：** present 文案统一为“出勤”、schedule 状态本地化；S05→S04 同一 Booking 真实回归；完整后台刷新/空态措辞。
- **P2：** 375×812 真实 student 有数据浏览器验收。
- **成熟度：** registry/docs 当前是 `LIVE-V2`，本轮遵令不改；但当前源码与测试无法支持 F-STUDENT-03 的逻辑验收结论，应保持 changes-required，待 P0/P1 定向整改和总控独立复验后封存。

## 前端定向整改交接（2026-08-28）

### 结论与修改边界

F-STUDENT-03 的定向实现已完成，未修改 API wrapper、pageRegistry、maturity、`docs/domain/**`，未进入 F-STUDENT-04。修改仅为：

- `frontend/src/views/student/BookingList.vue`：S04 时间窗入口、历史归类、签到/核销事实和取消入口收敛。
- `frontend/src/views/student/CheckIn.vue`：S05 角色/route/identity 门槛、写前重读、签到写状态机、权威同步与恢复。
- `frontend/src/views/student/studentSelfCheckInFlow.ts`：局部 Booking/Attendance/权益运行时校验、窗口和安全错误映射。
- `frontend/tests/student-self-check-in-flow.test.ts`：新增 29 项真实组件专项。
- `frontend/tests/student-pages.test.ts`：仅更新 S05 旧远未来 smoke，使其使用真实签到窗内场次并断言“出勤”。

### 19 条收敛证据

1. S05 `load/checkIn/retry` 均有 `student` 函数门槛；四类非 student 直接挂载/直调零 GET、零 POST、零 toast。S04 原有读取/取消门槛保持。
2. route 只接受正整数字符串；`watch(id)` 在 A→B 时废弃 load/write generation、清旧事实与锁。A 的迟到 GET/POST/finally 均不能覆盖 B。
3. `parseSelfCheckInList/Booking` 在后端本人列表 scope 上校验 actor role、company、Booking/schedule/student 引用、状态、时间和 hold；没有错误比较 account id 与 StudentProfile id。
4. S04 以客户端时钟派生 `[starts_at-30min, ends_at)` 入口，30 秒更新一次；太早显示“签到尚未开放”，结束后归历史并显示“签到时间已结束”。客户端仅控制入口，S05 仍会权威预读。
5. `saving` 与 write generation 构成函数 single-flight/identity lock；并发直调只产生一次 POST，旧 route 的 finally 不会释放新 identity。
6. 每次 POST 前重新 GET 本人 Booking；合法但已取消/场次不可用对象明确显示“预约事实已变化”，异常对象不会被误判消失；公司、student、schedule、hold 或 attendance 变化均零写。
7. 写前或首读发现合法 existing `present|late` Attendance 时直接收敛，零 POST、零新成功 toast；跨阈值/结束恢复同样先 GET。
8. 页面仍只调用 `bookingApi.checkIn(id)`；wrapper 保持 `apiClient.post(url)`，无 `{}` 或任何 status/body 字段。
9. `parseSelfCheckInAttendance` 校验 Attendance id、booking/schedule/student、`present|late`、有效时间、当前 account `operated_by_id` 及 deduction；`absent|leave`、错对象、技术字段均不进入正常 DOM。
10. held count/stored_value 必须精确匹配 deduction 且有 deducted_at；none 必须 null/0/null。成功后 GET 要求 consumed/none 与同一个 Attendance 的全部冻结事实一致，否则保留 2xx 事实并进入“重试同步”。
11. 合法 2xx 先落地“签到已确认”；同步失败不回滚，不说签到失败，提供只 GET 的“重试同步”，绝不二次 POST。
12. 网络不确定、404/409和稳定业务错误都会 GET 收敛；若已存在 Attendance 则显示权威事实且不 toast，若仍未签到保留安全错误与重试；invalid target 不当作普通不存在。
13. 已移除旧 `booking_cancelled/schedule_cancelled` 依赖，安全映射七个冻结稳定码；未知 message/details/code/HTML 不进 DOM。
14. 重复、响应丢失、跨阈值和结束后均通过 GET 优先收敛；现有 Attendance 不再 POST、不重复 toast、不重复核销。
15. S05 分开首次 loading、保留事实的 refreshing、route-local error、普通 load、check-in retry、sync retry、异常响应与 empty；非法 route 零请求且无网络重试。
16. UI 仅显示“出勤/迟到”，schedule 状态中文；无 present/late 原值、内部 ID、HTTP/API/OpenAPI/V1/V2；无出勤状态选择或更正入口。
17. S04 历史卡和 S05 均展示同一 attendance、签到时间与核销事实；attendance 后 S04 取消/签到入口消失，不依赖 toast 猜测成功。
18. 自动化覆盖五角色、非法/复用 route、窗口边界、写前变化、并发 single-flight、异常 2xx、present/late、count/stored_value/none、响应丢失、稳定码、同步失败/只 GET 重试、同 Attendance、S04 一致事实。空 body 继续由既有 API contract 测试证明。
19. 当前浏览器仍无可接管 student 会话；遵令未登出、切号或输入凭据。375×812 长名称、窗口动态变化、触控、结果/核销、返回 S04、底栏和横向滚动继续列为人工补证，未以空态冒充主链。

### TDD 与验证

- RED（修正专项文件语法后）：`student-self-check-in-flow.test.ts` **23/23 failed**，失败均落在未实现的角色、route、窗口、preflight、纵深、恢复与稳定码行为。
- GREEN 专项：`student-self-check-in-flow.test.ts` **1 file / 29 tests passed**。
- 相关回归命令（签到、学员页面、浏览/取消、attendance API）：Vitest 实际收集 **4 files / 74 tests passed**。
- `npm.cmd run typecheck`：通过。
- `npm.cmd run build`：通过，Vite 6.4.3，**688 modules transformed**。
- 全量 `npm.cmd test -- --run --reporter=dot --silent=passed-only`：**54 files，53 passed / 1 failed；684 tests，683 passed / 1 failed**。唯一失败为 `tests/trainer-pages.test.ts` 的 T20 旧 dashboard 响应在 2026-08-28 被 runtime period 校验拒绝（期望“区间授课2”，实际安全异常态）；它不导入或调用 S04/S05/self-check-in helper，本轮依边界未修改。

### 遗留

- P2：375×812、有真实数据的 student 会话人工视觉/触控验收。
- 共享全量阻断：T20 跨日测试应由对应已封存流程/总控处理；F-STUDENT-03 自身专项与相关回归均为绿色。

## 总控第一次独立复验（2026-08-28）

主链实现方向正确，但暂不封存，需再收三项状态边界和一项共享测试夹具：

1. **P1：retry/sync 的角色门槛不完整。** `CheckIn.vue` 的 `retry()` 在 `retryMode==='sync'` 时可直接进入 `synchronize()`；后者会先执行本人 Booking GET，之后才由 `currentWrite()` 检查角色。因此页面已形成 sync retry 后若 auth 角色变化，点击“重试同步”仍会发请求，不满足“重试函数级 student 门槛”。需在 retry 与同步读取前双层拦截，并用真实组件覆盖 student→非 student 后零 GET/POST。
2. **P1：稳定业务码会被权威事实变化遮蔽。** `reconcileFailure()` 在 authoritative GET 返回“合法但已取消/场次不可签到”的目标时，strict parser 将其计入 invalid，而 `findTarget.changed=true` 未被使用，最终把 `booking_not_active` / `schedule_not_attendable` 等安全文案覆盖为“签到结果无法确认”。当前稳定码测试只让 GET 继续返回原 booked fixture，没有覆盖真实冲突后的变化对象。需保留稳定码并明确“已同步到事实变化”，不得显示数据异常。
3. **P2：S05 时间窗不是响应式时钟。** S04 有 30 秒时钟；S05 `windowState` 只依赖 booking/attendance，默认 `Date.now()` 不会触发 computed 重算。页面停留跨过开始前 30 分钟或 ends_at 后，按钮可能保持旧状态直到其它状态变化。需复用轻量定时刷新并在卸载清理，覆盖开放和结束边界；服务端仍是最终裁决。
4. **共享测试夹具：必须收绿后封存。** 全量唯一失败 `trainer-pages.test.ts` 将默认 dashboard period 固定到 `2026-08-27`，在上海日期进入 `2026-08-28` 后被 T20 runtime 正确拒绝。只允许更新该测试的默认 period 夹具为当前上海月首至今日（或在该用例局部冻结系统时间并可靠恢复），不得修改 T20 生产逻辑。总控已独立复现 1 failed / 6 passed。

第二轮仍限 S04/S05、局部签到 helper、签到专项，以及上述单个 T20 测试夹具；不得扩改生产 T20、maturity/pageRegistry/docs/domain 或进入 F-STUDENT-04。完成后重跑专项、相关、全量、typecheck、build。

## 前端第二轮定向整改交接（2026-08-28）

### 四项收敛

1. `CheckIn.vue` 的 `retry()` 入口现在先做 student/auth 函数门槛；`synchronize()` 在任何 GET 前再次做 student/auth/current identity 门槛。已形成双层防御：student 已得到合法 2xx、进入 sync retry 后，即使 auth 变为 super_admin/company_admin/store_manager/trainer，直调 retry 也为零新增 GET、零 POST、零新成功提示。
2. `findTarget()` 保留 strict self-check-in parser 之外的合法 general Booking 变化事实。409/业务冲突后的 GET 若返回已取消 Booking 或 cancelled schedule，`reconcileFailure()` 继续显示稳定业务码中文，同时明确“预约事实已变化，当前不能自助签到”，不再退化为“数据异常”，也不显示后端动态 message/code。
3. S05 增加只更新本地 `now` 的 30 秒轻量时钟；`windowState` 显式依赖该响应式时钟。页面停留时可从“签到尚未开放”自动切到“确认签到”，并在 `ends_at` 自动移除写入口、显示“签到时间已结束”。组件卸载会 `clearInterval`，不产生网络轮询。
4. 仅修改 `frontend/tests/trainer-pages.test.ts` 默认 dashboard mock period：用上海当前月份首日到上海今日动态生成。未修改 T20 生产源码；跨日全量失败已消除。

### 第二轮 TDD 与验证

- 第二轮 RED：新增用例运行 **29 passed / 7 failed**；7 个失败精确覆盖四种角色变化后的 sync retry、两类 409 权威事实变化、S05 跨时间窗响应。
- 第二轮 GREEN 专项：`student-self-check-in-flow.test.ts` **1 file / 36 tests passed**。
- 相关回归（签到、学员页面、浏览/取消、attendance API、T20 夹具）：**5 files / 88 tests passed**。
- 全量：**54 files / 691 tests passed**。
- `npm.cmd run typecheck`：通过。
- `npm.cmd run build`：通过，Vite 6.4.3，**688 modules transformed**。

### 第二轮修改文件与遗留

- `frontend/src/views/student/CheckIn.vue`
- `frontend/tests/student-self-check-in-flow.test.ts`
- `frontend/tests/trainer-pages.test.ts`（仅默认 period 测试夹具）
- 本任务文件

未修改 S04 既有第一轮实现、API wrapper、局部 parser、maturity、pageRegistry、`docs/domain/**` 或 T20 生产逻辑，未进入 F-STUDENT-04。唯一遗留仍是没有可接管 student 会话时无法完成的 375×812 有数据人工视觉/触控验收；未切换账号或输入凭据。

## 总控第二次独立复验与封存（2026-08-28）

第二轮四项均按源码和真实组件回归复验通过：sync retry 在角色变化后双层零请求；真实取消/场次变化保留稳定错误并说明事实变化；S05 响应式时钟跨开放与结束边界更新且卸载清理；T20 仅修动态上海默认周期测试夹具，未改生产逻辑。未发现新的 P0/P1。

总控独立执行：专项 **1 file / 36 tests passed**；扩大后的签到、浏览、取消、API 与 T20 联合回归 **6 files / 117 tests passed**；全量 **54 files / 691 tests passed**；typecheck 通过；production build 通过（Vite 6.4.3，**688 modules transformed**）。全量仅有既有远期 fake-time `TimeoutOverflowWarning`，无失败。

F-STUDENT-03 逻辑审查封存通过。375×812 真实有数据 student 页面仍是人工视觉/触控补证，不构成逻辑阻断，也未用 company_admin 会话或空态代替。
