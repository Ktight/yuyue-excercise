# 20 学员浏览与预约

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 流程：`F-STUDENT-01`
- 页面：S01 学员首页（`/student/home`）、S02 可预约场次（`/student/courses`）、S03 场次详情与预约（`/student/courses/:id`）；S04 只核对预约成功后的同步落点，不在本任务整改取消逻辑
- 主链：学员进入首页/课程列表 -> 只浏览服务端确认可预约的本公司已发布场次 -> 查看详情 -> 服务端再次裁决预约 -> 创建或恢复本人 Booking -> 权益预占为 `held` 或 `none` -> S03/S04 显示同一权威 Booking
- 当前基线：S01–S04=`LIVE-V2`

## 权威上下文

- `.scratch/mobile-ui-definition/interaction-flows.md` 的 F-STUDENT-01
- `.scratch/mobile-ui-definition/pages.md` 的 S01–S04
- `.scratch/mobile-ui-definition/interaction-map.md` 的学员预约链
- `docs/frontend/page-component-map.md`
- `docs/frontend/phase-2-5-backend-contract.md`
- `openapi/backend-v2.json`
- `CONTEXT.md` 与 `docs/domain/**`（只读）
- 视觉层级参考：`C:\Users\82759\xwechat_files\wxid_k769pwlnh4q922_75d7\temp\RWTemp\2026-08\9e20f478899dc29eb19741386f9343c8\5111a87e903d3c16242243fa1117bf15.png`；仅用于 375px 信息层级与密度，不作为权限或 API 真相

## 首轮只读审查要求

先只读核对并把源码、API、测试和可见状态证据写回本文件，不得修改业务代码、测试、maturity、pageRegistry 或 `docs/domain/**`，不得进入 F-STUDENT-02。

逐项回答：

1. S01/S02/S03 组件函数级必须仅允许 `student`；其余四角色即使直接挂载也零读取、零预约。
2. S01 默认只调用本人范围 `GET /api/dashboard/`，不传 student/company/store 等 scope override；响应必须校验 `kind=student`、`role=student`、本人 scope、period、summary、下一预约和当前规划身份，异常字段不得进入 DOM。
3. S01 下一预约只能来自服务端 `next_booking`；链接身份必须与该 Booking/Schedule 一致，不得客户端从列表猜测；空态与读取失败分离。
4. S02 字面调用 `GET /api/schedules/?available=true`；只允许冻结的日期边界、门店、课程类型与排序参数，不添加 `/v2`，不自行推导可预约资格。
5. S02 必须纵深验证每个场次的 id/company、published/未取消/未开始事实、时间、门店、教室、课程、训练师、容量、`can_book` 与 `booking_availability`；异常/重复/乱序项隔离，不能以“可预约”标签展示未经确认的数据。
6. S02 日期必须是真实 ISO 日期，门店必须来自当前合法响应，课程类型只能是合同枚举；注入或非法筛选零请求。筛选切换需 single-flight、generation/latest-wins，旧响应不能覆盖当前控件。
7. S02 首次 loading、后台刷新、真实空态、部分异常、全异常、网络/HTTP/解析错误与重试分层；失败保留上次成功列表但不得假称当前筛选成功。
8. S03 route schedule id 必须为正整数且在 route reuse 时清除旧场次/错误/成功状态；非法 id 零请求。
9. S03 字面调用 `GET /api/schedules/{schedule_id}/`，并纵深验证返回 id 与 route、本人公司范围、课程/门店/教室/训练师、时间、容量和预约裁决字段；404/403/异常响应不得保留旧对象。
10. 预约按钮只在权威 `can_book=true && booking_availability=open` 时出现或可用；任何未知状态必须安全只读，不得显示技术码、内部页面 ID 或 API 术语。
11. 预约函数开头硬防重；`POST /api/bookings/` 的学员请求体必须精确只含 `schedule_id`，不得传 `student_id`、权益选择、状态或 scope override。
12. 写前必须重读同一 schedule 并再次验证 route/公司/状态/时间/容量/裁决；若事实变化则零 POST、权威收敛到最新详情。
13. 成功响应必须纵深验证 Booking id、student 为本人、schedule 与 route 一致、`status=booked`，以及 `hold_type/hold_value/hold_status` 合法；异常响应不得 toast 假成功或导航。
14. 若后端按合同恢复同一已取消 Booking，前端必须使用返回的权威 Booking，不得伪造第二份或客户端改写状态。
15. 满员、权益无效/不足、时间冲突、预约截止、已开始、已存在/并发 409 必须映射稳定业务含义；409/404 后重读详情，网络/5xx 可重试且不丢当前合法详情。
16. 预约成功后 S03/S04 必须同步到同一 Booking：优先以成功响应或权威重读证明；不得只 toast 后无状态证据。S04 本任务只核对此入口与同一 Booking，不改取消动作。
17. 权益语义只展示本次 Booking 返回的 `hold_type/hold_value/hold_status`；不得从 S13 或客户端余额推算，不得宣称已消费。
18. 私有课程封面如存在，必须走冻结的短期媒体访问/失败恢复策略；不得永久缓存 URL、不得显示永久 URL 输入框；缺图使用项目既有真实资产/空态，不用伪造图形。
19. 自动化需覆盖五角色函数矩阵、exact API、非法筛选/route、latest-wins、写前重读、防重、异常成功响应、稳定错误码、成功后同一 Booking、loading/empty/partial/error/retry/route reuse。
20. 375×812 真实有数据学员链路需核对底部导航、无横向滚动、课程卡信息层级和触控区；若当前 in-app browser 没有可接管学员会话，只记录人工补证，禁止登出、切号或输入凭据。

## 边界

- 本轮只读，不得修改任何共享文件。
- 不审查或整改 F-STUDENT-02 取消、F-STUDENT-03 签到及后续学员流程。
- 不因后端合同已存在而自动判定页面逻辑通过。

## Comments

## 前端首轮只读交接（2026-08-27）

### 结论

当前 registry、路由和权威文档均把 S01–S04 标为 `LIVE-V2`，字面 API 也已经接入；但按本任务 20 条逐项核对，**F-STUDENT-01 当前逻辑审查不通过**。现有实现是可渲染、可发起基础请求的页面，不具备足以支撑 LIVE 闭环的函数级角色纵深、运行时响应身份校验、筛选/路由竞态隔离、预约写前重读、成功 Booking 校验与 S03→S04 同一对象同步证据。只读审查未修改 maturity、pageRegistry、业务代码、测试或 `docs/domain/**`。

### 当前真实调用链

1. 登录守卫根据 `pageRegistry.ts:94-99` 的 student-only meta 和 `router/index.ts:207-237` 的工作区/roles 判断把正常学员放入 `/student/**`；`StudentLayout.vue:19-25` 提供首页、课程、日程、记录、数据、我的底栏，其中“日程”走 `/student/schedule`，由 `pageRegistry.ts:98` alias 到 S04。
2. S01 `StudentHome.vue:2-3` mount 后直接调用 `dashboardApi.get()`；`dashboard.ts:10` 形成 `GET dashboard/`，由 `api/client.ts:30-32` 的 `/api/` baseURL 得到字面 `/api/dashboard/`。页面读取 summary、rating_trend、next_booking、active_plan；下一预约当前直接链接 S05 `/student/bookings/{booking_id}/check-in`（`StudentHome.vue:5`），不是 S03。
3. S02 `CourseList.vue:8-15` mount 后调用 `schedulesApi.getList({available:true, ordering:'starts_at', ...筛选})`；`courses.ts:170-174` 形成 `GET /api/schedules/`。列表行点击进入 `/student/courses/{id}`（`CourseList.vue:18`）。
4. S03 `CourseDetail.vue:10-16` mount 后按 route `id` 调用 `GET /api/schedules/{id}/`；按钮条件是当前内存对象的 `can_book && booking_availability==='open'`。点击后直接调用 `bookingApi.book(item.id)`；`courses.ts:186-190` 在未传 studentId 时形成精确 `{schedule_id:Number(id)}` 的 `POST /api/bookings/`。成功响应被丢弃，只 toast 后导航 `/student/bookings`。
5. S04 `BookingList.vue:10-16` 独立 mount 后调用无参 `GET /api/bookings/`。它没有接收 S03 的 Booking id、响应对象、route state 或共享 store；因此 S03 成功后是否显示同一 Booking 完全依赖后续列表 GET，当前没有身份核对或失败恢复闭环。本任务不审查其取消命令逻辑。

### 20 条逐项现状

1. **不满足，P0。** 路由层确实把 S01–S04 roles 限为 `student`（`pageRegistry.ts:95-98`），守卫也会把跨工作区角色送回其 home（`router/index.ts:226-237`）。但四个组件均未导入 `useAuthStore`；S01/S02/S04 `onMounted(load)`，S03 `onMounted(load)` 加公开 `book()` 都没有函数级 student 门槛。`student-pages.test.ts:70-109` 甚至在无 Pinia、无 auth user 时直接挂载并成功发请求，实证 direct mount 会越过角色纵深。没有五角色零读/零写矩阵。
2. **仅 exact 无参调用满足，其余不满足，P0。** `StudentHome.vue:3` 与 `student-pages.test.ts:70-76` 证明默认只调用 `dashboardApi.get()`，无 scope override。组件只判断 `value.kind==='student'`，不校验 `role==='student'`、`scope.type/student_id/company_id` 与当前 auth、period、summary 数值、attendance、rating_trend、next_booking、active_plan。与后端真实 scope `{type:'student', student_id, company_id}`（`v2_analytics.py:452-476`）未形成前端纵深；异常/foreign 字段会直接进入 DOM。
3. **不满足，P0。** S01 的下一预约确实只读取服务端 `next_booking`，没有另查列表；但 `StudentHome.vue:5` 不验证 booking_id/schedule_id 为正整数、时间区间、公司/本人范围，也没有证明链接中的 booking 身份与 schedule 身份一致。当前链接只使用 booking_id 去 S05，schedule_id 完全未消费。首次错误与无下一预约在模板上基本分离，但后台重读失败会保留旧 data 并同时显示错误，没有明确旧事实状态；测试仅覆盖 `next_booking:null`，不覆盖下一预约身份与链接。
4. **基础路径/参数形状满足，筛选边界未满足，P1。** `CourseList.vue:14` 固定发送 `available:true`、`ordering:'starts_at'`，可选 starts_from/starts_before/store_id/category；`courses.ts:60-69,170-173` 的类型与 OpenAPI 已声明参数一致，baseURL 无 `/v2`。但页面没有冻结排序控件（固定升序可接受），日期边界依赖浏览器本地时区 `new Date(...).toISOString()`（`CourseList.vue:12`），不是显式上海边界；函数入口也不验证注入值。
5. **不满足，P0。** `CourseList.vue:14` 将整个响应直接赋给 items，`CourseList.vue:18` 对每项无条件显示“可预约”。没有验证正整数 id、当前用户 company、`status=published`、未取消/未开始、合法时间、门店/教室/课程/训练师身份、容量与 bookings_count、`can_book=true`、`booking_availability=open`。重复、乱序和部分异常项均不隔离；任何强转成功的异常对象都可能作为可预约卡片及路由进入 DOM。
6. **不满足，P0。** category 的模板选项是合同枚举，store 选项来自当前 items（`CourseList.vue:9-11,18`），但函数层可被程序化设置任意 category/store/date；无正整数、严格 ISO 日历日期、合法当前门店集合校验。日期或门店变化直接并行 `load()`，无 single-flight、generation/latest-wins；旧响应可以覆盖新控件。当前响应更新还会重建 stores，而已选 store 若失效不会被清理或协调在途请求。
7. **不满足，P1。** 只有单个 `loading/error/items`。首次和后台刷新不分层，loading 时旧列表被隐藏；失败时旧 items 虽留在内存，但模板也隐藏。无 partial/all-invalid 事实、无解析错误、无 last successful filter/last attempt；重试使用当前可变控件而非冻结失败身份。空态只基于返回 items.length，异常全被当正常卡片而非异常态。
8. **不满足，P0。** S03 仅用 `if(!id.value)` 拦空字符串（`CourseDetail.vue:10-14`）；`0`、负数、小数、非数字均会请求。只在 onMounted 读取，没有 watch route id；A→B route reuse 不会加载 B，旧场次、错误和成功状态均不清除。非法 id 空态也只写“缺少有效场次编号”，无严格判断测试。
9. **字面 GET 满足，纵深和失败收敛不满足，P0。** `courses.ts:174` 使用 `schedules/{id}/`，与 `/api/schedules/{schedule_id}/` 一致。组件直接接受响应，不校验返回 id 等于 route、company 等于当前学生、对象嵌套身份、时间、容量与预约裁决字段。GET 403/404/解析异常不会清 item；在未来 route reuse 或重试场景旧对象可能继续显示。错误映射仅区分网络、404 和 fallback。
10. **表面按钮条件满足，未知状态安全性不足，P1。** 模板按钮与 `book()` 都要求 `can_book` 和 `open`（`CourseDetail.vue:12,15,19`）。但该事实未经 parser 认证；`availabilityText[item.booking_availability]` 对未知值产生空/undefined 文案，详情其余未知英文枚举 `course_difficulty/category` 直接显示，未形成安全只读 warning。没有 unknown status 技术码隔离测试。
11. **调用点 body 满足、防重仅部分满足，P0/P1。** `book()` 函数开头以 `saving` 硬短路，按钮也 disabled，属于双层防重。S03 调用 `bookingApi.book(item.id)`，当前 wrapper 生成只含 `schedule_id` 的 body，不传 student_id/权益/status/scope。可是 `scheduling-attendance-api.test.ts:22,31` 只测试训练师/管理调用的含 student_id 分支；没有学生 exact body 和并发 Promise 测试证明双触发只发一次。
12. **不满足，P0。** `book()` 在 POST 前没有重读 schedule；只复用最初/上次详情对象。没有再次核对 route、公司、published、未开始、容量、deadline、can_book/availability。场次事实变化只能等 POST 返回冲突；不存在“重读发现变化则零 POST并收敛最新详情”的链。
13. **不满足，P0。** POST 成功返回值被完全忽略（`CourseDetail.vue:15`）。不验证 Booking id、company、student.id 与当前用户对应 profile、schedule.id/route、status booked、hold_type `count|stored_value|null`、hold_value 非负、hold_status `held|none`。任何异常成功响应都会 toast“预约成功”并导航，构成假成功。
14. **后端支持，前端未证明，P1。** 后端 `v2_scheduling.py:489-512` 会把同一 cancelled Booking 恢复为 booked 并返回原对象；前端没有伪造第二份，但也不消费返回 Booking，无法证明使用的是恢复后的同一 id，更无法在 S03/S04 同步展示恢复事实。现有测试没有 cancelled→restore 场景。
15. **不满足，P0。** 当前 known codes 使用 `booking_full`、`duplicate_booking`、`insufficient_entitlement`、`schedule_started`（`CourseDetail.vue:13`），与冻结稳定码 `schedule_full`、`booking_already_exists`、`membership_balance_insufficient`、`schedule_not_bookable` 不一致；缺 `membership_not_valid`、`student_time_conflict`。因此主要 409 都落通用文案。catch 对所有错误（包括 network/5xx）都立即 `await load()`；load 开头清 error，详情 GET 成功会抹掉预约失败说明。虽然 404/409也会重读，但没有区分重读成功/失败，网络/5xx也不保留明确可重试写错误状态。
16. **不满足，P0。** 成功仅 toast 后 push S04；S03 不落返回 Booking、不把 item 收敛为 already_booked，也不传 Booking identity。S04 重新 GET 后没有按成功 id 查找/确认，读取失败只显示通用列表错误。`student-pages.test.ts:95-102` 仅断言 book('81') 和导航路径，booking mock 甚至未设置合法成功响应；没有证明 S03/S04 是同一 Booking。
17. **S03 不满足，S04 部分满足但有泄漏，P1。** S03 成功不展示任何 hold。S04 从 Booking 响应读取 hold_status，但只把 `held` 翻译“已预占”，其他值原样输出英文（`BookingList.vue:19`），不展示 hold_type/hold_value，无法区分 count/stored_value/null；也没有明确“预占不是消费”。没有从 S13 推算，这是正确的。
18. **不满足，P1。** 合同明确 course_cover 是稳定私有媒体 reference（`phase-2-5-backend-contract.md:123-125`），但 S02/S03 均直接把它放进 CSS `backgroundImage:url(...)`（`CourseList.vue:18`、`CourseDetail.vue:19`）。没有使用 `PrivateMediaImage.vue:13-31` 的 `/api/media/access/`、短期 URL 到期重签及失败点击重试。空 cover 使用渐变 thumb，没有永久 URL 输入框，但私有封面当前无法按合同正确加载。
19. **不满足，P0/P1。** 当前相关前端自动化只有：S01 无参 dashboard smoke（`student-pages.test.ts:70-76`）、S02 available+ordering smoke（87-93）、S03 一次 book+导航 smoke（95-102）、S04 own list/取消文案 smoke（104-110）、通用路径 wrapper（`scheduling-attendance-api.test.ts:10-35`）、router LIVE/alias smoke（`router-auth.test.ts:186-192,284-298`）。缺五角色函数矩阵、runtime scope/parser、非法筛选/route、single-flight/latest-wins、写前重读、并发防重、异常 2xx、稳定冲突、恢复同一 Booking、S03/S04 identity、loading/background/partial/error/retry/route reuse、私有媒体。
20. **人工待验，P2。** 当前可用浏览器只有 company_admin，按边界未登出、未切号、未输入凭据，也未用管理空态冒充学员有数据主链。因此没有新的 375×812 学员真实数据证据；底栏六项、卡片密度、无横向滚动、触控区、真实封面、筛选和 S02→S03→S04 成功链均待可接管 student 会话后人工补证。静态样式 `StudentPageScaffold.vue:15-16` 有移动断点、overflow-x hidden 和 42/44px 基础控件，但不能替代浏览器验收。

### 权威 API 与后端事实核对

- `/api/` 基础路径由 `frontend/src/api/client.ts:30-32` 固定，不含 `/v2`。
- OpenAPI 当前 schedules list 只接受 available/category/ordering/starts_before/starts_from/status/store_id/trainer_id；本流程实际仅应使用 available、日期边界、store、category、ordering。`courses.ts:60-69` 没有额外 query。
- 后端 `scheduling_views.py:166-200` 在 available=true 时筛 published、未来、未过截止且有容量，并验证查询参数；客户端不应重新推导资格，但仍须防御异常响应。
- 学员 schedule 可见范围由后端 `_visible_schedules` 限本公司 published 或本人已有预约（`scheduling_views.py:77-101`）；detail 是 `/api/schedules/{schedule_id}/`（235-247）。
- 学员 POST Booking 时服务端忽略/覆盖 student_id 为本人 profile（`scheduling_views.py:317-332`）；前端本流程仍必须只传 schedule_id。
- 后端预约恢复同一 cancelled Booking、预占 `held|none` 的事实位于 `v2_scheduling.py:485-512`；当前前端未消费该响应。

### 自动化验证

只读运行：

`npm.cmd test -- --run tests/student-pages.test.ts tests/scheduling-attendance-api.test.ts tests/router-auth.test.ts --reporter=dot`

结果：**3 files / 34 tests passed**。存在既有未注册 `van-loading` stub 与局部 Router route warning，无测试失败；这些 warning 不解释上述覆盖缺口。未运行全量/typecheck/build，因为本轮没有代码或测试变更，且任务要求的是只读现状审查。

### 缺口分级与成熟度判断

- **P0：** 四页函数级 student 纵深；S01 dashboard 本人 scope/runtime parser；S02 场次逐项认证与筛选 latest-wins；S03 正整数 route/reuse、detail identity、写前权威重读；Booking 2xx 深校验；稳定 409 码；S03→S04 同一 Booking 成功落点。
- **P1：** 首次/后台/partial/error 状态分区；学生 exact body 与 Promise 防重自动化；取消 Booking 恢复身份；完整 hold 展示与“不等于消费”；私有封面短期访问；安全未知枚举。
- **P2：** 375×812 真实有数据 student 浏览器链、触控和横向滚动人工补证。
- **成熟度：** registry/docs 当前事实标记仍为 `LIVE-V2`，本轮遵令不改；但按代码证据，F-STUDENT-01 的**逻辑验收成熟度不成立，应保持 changes-required，待上述 P0/P1 完成并独立回归后才能封存**。

## 总控第一次审查与定向整改边界（2026-08-27）

结论：**不通过，只整改 F-STUDENT-01。** 首轮 P0/P1 与源码、后端稳定错误码一致；现有 34 项绿色测试只证明基础 wrapper 与 smoke，不足以证明 LIVE 预约链真实性。

按本任务 20 条完整收口，整改边界如下：

1. 为 S01/S02/S03 以及本任务触及的 S04 同一 Booking 核对入口增加函数级 student 门槛和五角色零读/零写真实组件矩阵。
2. 建立本流程局部 runtime parser：S01 校验 student dashboard 的 role/本人 scope/period/summary/next_booking/active_plan；S02 校验场次列表身份、排序、裁决并隔离异常/重复项；S03 校验 route identity、本人公司范围、详情与预约裁决；Booking 成功响应校验本人、同 schedule、booked 与 hold 合同。不得把技术码或异常字段放入 DOM。
3. S02 筛选实行真实 ISO/上海日期边界、合法门店与类别白名单、非法输入零请求、同请求 single-flight、跨筛选 generation/latest-wins；区分首次/后台/empty/partial/invalid/request error/retry，并冻结 last attempt。
4. S03 正整数 route、route reuse 清旧状态；预约开始前权威重读同一详情，事实变化零 POST；POST 函数与按钮双层防重，学生 exact body 仅 `{schedule_id}`；异常 2xx 不能 toast 或导航。
5. 按冻结码映射 `schedule_full`、`schedule_not_bookable`、`membership_not_valid`、`membership_balance_insufficient`、`student_time_conflict`、`booking_already_exists`。404/409 后权威重读详情；网络/5xx 保留合法详情与可重试写状态。
6. 预约成功必须让 S04 按返回 Booking id 权威重读并确认同一对象，支持恢复原 cancelled Booking 的相同 id；S04 仅允许为本成功落点补 identity、hold 显示和读取恢复，不得修改取消动作。hold 只来自 Booking，明确预占不等于消费。
7. S02/S03 私有封面复用项目现有短期媒体访问组件/策略，覆盖访问、过期重签、单图失败重试与无封面状态；不得直用稳定私有 reference 作为 CSS URL。
8. 以 TDD 保存 RED/GREEN，至少覆盖第 19 条矩阵；完成后跑专项、相关、全量、typecheck、production build并写回精确数字。

不得修改 S01–S04 maturity、pageRegistry、`docs/domain/**`，不得进入 F-STUDENT-02 的取消状态机或 F-STUDENT-03。当前浏览器无学员会话，继续保留 375×812 人工补证，禁止切号或输入凭据。

## 前端第一次整改交接（2026-08-27）

### 结论与边界

F-STUDENT-01 的八组整改已落盘。S01–S04 的 maturity、`pageRegistry`、`docs/domain/**` 均未修改；S04 只增加预约成功后的权威 Booking 核对、hold 展示和同一 id 恢复，没有进入取消动作；未进入 F-STUDENT-02/03。当前逻辑实现与本任务专项/相关回归已通过，但共享分支同期引入的通用分页升级与训练师课表月区间请求尚有旧测试未同步，因此全量套件不能虚报全绿，精确阻断列于下文。

### 修改文件

- `frontend/src/views/student/studentBookingFlow.ts`：本流程 runtime parser、上海日期边界、稳定安全错误和枚举中文映射。
- `frontend/src/views/student/StudentHome.vue`：student 函数门槛、本人 dashboard 纵深、下一预约身份及 S03 链接、读取状态分层。
- `frontend/src/views/student/CourseList.vue`：可预约场次 parser、筛选白名单、single-flight/latest-wins、首次/后台/空/部分异常/失败状态、私有封面。
- `frontend/src/views/student/CourseDetail.vue`：正整数 route/reuse、详情纵深、写前权威重读、exact Booking POST、防重、异常 2xx、稳定冲突与 404/409 收敛、私有封面。
- `frontend/src/views/student/BookingList.vue`：成功 Booking id 的权威列表确认、同一 id 恢复、hold 类型/状态中文和“预占不等于消费”。
- `frontend/tests/student-booking-flow.test.ts`：真实组件矩阵、parser、竞态、路由复用、写前重读、冲突、异常响应、同一 Booking、私有媒体等专项。
- `frontend/tests/student-pages.test.ts`：真实 student auth 装配及合法 dashboard/Booking fixture。
- `frontend/tests/scheduling-attendance-api.test.ts`：学生预约 exact body `{schedule_id}`；同步当前通用分页 helper 的 `page:1` 请求事实。

### 八组整改结果

1. **五角色函数矩阵。** 四页的首次读与公开写函数均先验证 `auth.user.role === 'student'`；super_admin、company_admin、store_manager、trainer 直接挂载均为零 dashboard/schedule/booking 请求，S03 直调预约也为零写。
2. **运行时身份与数据纵深。** `studentBookingFlow.ts` 对 dashboard 的 kind/role/company/student scope、period、summary、next_booking/active_plan，对 schedule 的正整数 identity、company、published/时间/容量/嵌套事实/can_book，对 Booking 的 company/schedule、student 结构、status/hold/attendance 做白名单解析。foreign、重复或异常对象不进入正常 DOM；技术 message/details/code 不显示。
3. **S02 筛选与状态。** 固定 `available:true` 与 `ordering:'starts_at'`；仅合法门店、category 和 ISO 日历日期进入请求，日期转换为上海 `00:00:00+08:00` 边界。相同请求 Promise single-flight，跨筛选 generation latest-wins；失败重试冻结 last attempt，首次、后台刷新、真实空、部分异常、全部异常、请求失败分别表达。
4. **S03 写前事实与 exact POST。** route id 必须为正整数，A→B 复用清除旧事实并用 generation 拒绝迟到响应。每次预约前重读同一 schedule 并再次核对公司、状态、时间和裁决；事实变化零 POST。函数锁与 disabled 双层防重；学生请求只调用 `bookingApi.book(id)`，wrapper 精确发送 `{schedule_id:Number(id)}`。成功响应必须通过 Booking parser，否则零 toast、零导航。
5. **冲突与收敛。** 已映射 `schedule_full`、`schedule_not_bookable`、`membership_not_valid`、`membership_balance_insufficient`、`student_time_conflict`、`booking_deadline_passed`、`booking_already_exists`。404/409 后重读详情，以权威结果收敛；网络/5xx 保留合法详情和稳定可重试写错误。
6. **S03→S04 同一对象。** S03 成功导航为 `/student/bookings?booked={booking_id}`。S04 必须从本人 Booking 列表中找到该 id 且通过纵深后才显示成功；恢复 cancelled Booking 时要求返回原 id。hold 仅来自 Booking，区分次数、储值、无预占、已释放、已核销，并明确预占尚未消费。
7. **私有封面。** S02/S03 改用既有 `PrivateMediaImage`，稳定 reference 只用于 `/api/media/access/` 鉴权解析；继承短期 URL 失败重试/过期重签与无封面占位，不再把 reference 直接放进 CSS URL。
8. **安全边界。** 未新增 scope override、额外 API、客户端资格推导、第二份 Booking、取消动作或技术错误透传；异常 2xx 和 foreign 对象不能形成假成功。

### TDD 与验证证据

- RED：先增加四页五角色直接挂载回归，初次运行 **1 file / 4 failed**，证明旧实现会由非 student 角色发起读取。
- GREEN：实现函数门槛后同组 **4/4 passed**；随后扩充完整真实组件流程回归。
- F-STUDENT-01 专项：`student-booking-flow.test.ts`、`student-pages.test.ts`、`scheduling-attendance-api.test.ts`、`private-media-uploader.test.ts`，**4 files / 52 tests passed**。
- 相关回归：再加入 media、dashboard、router/auth、global foundation、production copy，**9 files / 130 tests passed**。
- `npm.cmd run typecheck`：通过。
- `npm.cmd run build`：通过，Vite 6.4.3，**676 modules transformed**。
- 全量：**41 files passed / 10 files failed；611 tests passed / 11 failed（总计 51 files / 622 tests）**。失败均为共享同期改动的旧合同断言：通用 `getAllPages` 现增加 `page:1`/分页响应 `next`，但 alerts/class-record/course-template/organization/registration/report/student/training-plan/user 的测试或 mock 尚未同步；另 `trainer-scheduling-pages.test.ts:116` 仍期望 T02 只传 ordering，而现行训练师页面同时发送冻结的上海月起止边界。相关失败未触及上述学员实现；本任务遵守边界未修改这些非学员文件。

### 遗留与人工证据

- 共享全量测试需由对应所有权窗口同步分页 mock/断言及训练师 T02 旧断言后再重跑；本任务不越界代修。
- 浏览器仍只有 company_admin 会话，没有可接管 student 会话。未登出、未切号、未输入凭据，也未用空态冒充主链；375×812 的学员真实有数据 S01→S02→S03→S04、封面重签、触控和横向滚动仍为人工待验。

## 前端第二次整改交接（2026-08-27）

### 第二轮结论

总控第二次审查的三个 P0 已定向修复并由真实组件回归覆盖；Booking 本人身份能力边界已校正。第二轮只修改 `studentBookingFlow.ts`、S02、S03、本流程测试和本任务记录；S04 未扩改，未修改 maturity、pageRegistry、`docs/domain/**`，未处理 F-STUDENT-02/03。

### 三项 P0 收口

1. **S02 A→B→A 同 key 竞态。** 网络请求去重与页面选择代次已解耦：`pending` 只缓存无 UI 副作用的原始 API Promise，每次 `request(attempt)` 都建立新的当前 generation 并在共享 Promise 返回后按最终控件身份裁决。最终回到 A 时，复用 A 的同一在途请求但由最后一次 A generation 落盘；迟到的 B 不能覆盖 A。相同 key 仍只发一次实际网络请求。
2. **S03 route identity + write generation。** 每次预约捕获 `requested route id`、当前 `loadGeneration` 与独立 `writeGeneration`。preflight 返回后、解析/写入最新详情前、POST 前、POST 返回后、成功 toast/导航前及冲突重读返回后均调用同一 identity 门槛。route reuse 会递增两类 generation、清 success/write state并释放旧页面写锁；旧操作的 `finally` 不能释放新页面正在使用的锁。A preflight 期间切 B 为零 POST；A POST/冲突重读迟到不会覆盖 B、不会显示 A 错误、不会 toast 或导航。
3. **S01 上海默认 period 与汇总纵深。** dashboard parser 只接受运行时上海日期的“当月 1 日至上海今天”，不再接受任意合法区间；attendance 必须满足 `total = present + late + absent + leave`。评分趋势逐项校验日期/评分，并要求 `week_start` 严格升序且不重复；异常、重复或乱序趋势使整份首页事实进入安全错误态，不进入正常 DOM。测试 fixture 使用运行时上海日期，避免跨日硬编码回归。

### Booking 本人身份合同边界校正

当前 auth user 的 `id` 是账号 id，而 Booking 的 `student.id` 是 StudentProfile id；当前首页/预约链未额外读取本人 StudentProfile，因此前端**不能也没有**猜测两者相等。现有保证准确表述为：

- 后端 student JWT scope 保证 `/api/bookings/` 与学生预约写入只作用于本人 StudentProfile；
- 前端函数层验证当前角色为 student、Booking company 与当前账号 company 一致，并校验 `student` 对象结构、schedule identity、status、hold 和 attendance 交叉引用；
- 前端没有可比较的本人 StudentProfile id，不能声称已把 `booking.student.id` 与 auth account id 做字面相等校验。本轮没有为制造表面校验新增档案请求，也没有改变 exact Booking POST。

### 第二轮 TDD 与最终验证

- RED：新增四条真实组件回归首次运行 **1 file / 4 failed**：上海默认 period/attendance/trend、S02 A→B→A、S03 A preflight→B、S03 A conflict reread→B 均稳定复现缺口。
- GREEN：实现后同组 **4/4 passed**。
- F-STUDENT-01 专项：**4 files / 56 tests passed**。
- 相关回归：**9 files / 134 tests passed**。
- 全量最终复跑：**52 files / 627 tests passed，0 failed**。第一次整改时列出的共享分页/T02 旧断言已由对应共享所有权变更收敛；本轮未越界修改它们。
- `npm.cmd run typecheck`：通过。
- `npm.cmd run build`：通过，Vite 6.4.3，**685 modules transformed**。

### 人工遗留

浏览器仍无可接管 student 会话。本轮未登出 company_admin、未切号或输入凭据；375×812 学员真实有数据主链与封面重签仍按既定边界人工待验。

## 总控第二次审查（2026-08-27）

第一次整改的角色门槛、基础 parser、exact POST、私有媒体、稳定错误码和 S04 成功 identity 已通过源码复核；但暂不能封存，尚有三处可导致当前页面身份与写入事实错位的 P0，以及一处交接表述需要校正：

1. **S02 A→B→A 在途切换不满足 latest-wins。** `request()` 在发现同 key 的 pending Promise 时直接返回，不推进 generation，也不能让现有 A 结果重新成为最新权威。若 A 在途、切到 B、再切回 A，A 结果仍按旧 generation 被丢弃，随后 B 可能覆盖当前已回到 A 的筛选。补真实组件回归并把“请求去重”与“当前筛选 generation”解耦，确保最终控件身份决定唯一可见结果。
2. **S03 写前重读跨 route 竞态仍可能写错 B。** `book()` 在 await A 的 preflight 后没有核对捕获的 route/generation，却用实时 `id.value` 发 POST；A 重读期间切到 B 后可能未经 B 写前重读直接 `book(B)`。同样，`rereadAfterConflict()` await 后没有核对 route/generation，A 的迟到重读可覆盖 B。为整次写操作捕获 route identity + write generation，在 preflight 后、POST 前、POST 后、冲突重读后逐次硬校验；A→B 必须零 B POST、旧响应不得覆盖 B、不得 toast/导航。route reuse 同时清除旧 success/write state，并安全释放旧写锁。
3. **S01 period 仍未绑定默认上海本月。** parser 目前只验证任意合法 start/end，错误区间仍会作为首页事实进入 DOM。按 dashboard 默认合同校验 `period = 上海当月首日..上海今天`；同时校验 attendance total 与四状态合计一致、趋势重复/乱序/异常不得进入正常 DOM。补默认 period 和异常 summary/trend 的真实组件回归。
4. `parseBooking()` 只能验证 student 结构和后端 own-scope/company，当前 auth 合同不含 student profile id，不能声称前端已将 `booking.student.id` 与本人 id 做了字面比较。请在任务记录中准确区分“后端本人范围 + 前端角色/公司/结构防御”与“前端可比较的本人 id”；不要为制造表面校验而猜测 account id 等于 student id。若使用既有本人档案读取补强，必须说明新增请求、失败语义与 single-flight，并不得影响 exact Booking POST。

第二轮只允许修改 `studentBookingFlow.ts`、S01/S02/S03、task20 专项测试与本任务记录；S04 已通过部分不扩改。不得处理共享分页或 T02 旧断言，不得进入 F-STUDENT-02/03。保存 RED/GREEN，重跑专项、相关、全量、typecheck、build；共享全量阻断需单列，不能用相关回归替代最终全绿。

## 总控最终独立复验与封存（2026-08-27）

第二轮三个 P0 已通过独立源码与真实组件复验：S02 的网络 Promise 去重与最终控件 generation 已解耦；S03 在 preflight、POST 和冲突重读的每个 await 边界均验证 route identity、load generation 与 write generation；S01 只接收上海本月首日至今天，并验证 attendance 合计与趋势顺序/去重。Booking 的本人身份边界也已按真实合同校正，没有猜测 account id 等于 StudentProfile id。

独立验证：

- F-STUDENT-01 专项：**4 files / 56 tests passed**。
- 相关回归：**9 files / 134 tests passed**。
- 全量：**52 files / 627 tests passed**。
- `npm.cmd run typecheck`：通过。
- `npm.cmd run build`：通过，Vite 6.4.3，**685 modules transformed**。

共享分页与 T02 旧断言已由对应所有权变更收敛，全量无失败。F-STUDENT-01 逻辑审查封存为 resolved；375×812 真实有数据 student 会话、触控、横向滚动及真实封面重签仍按安全边界留作人工视觉补证，不作为逻辑封存阻断。
