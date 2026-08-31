# 10 场次修改、发布、完成与整场取消

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 流程：`F-ADMIN-06`
- 页面：ADM27 场次详情、ADM28 已有场次编辑边界；复用 T03 时只核对训练师只读/动作权限
- 能力：草稿场次修改、发布、整场取消、场次完成与终态历史
- 当前文档基线：F-ADMIN-06、ADM27、ADM28 均为 `LIVE-V2`
- 不在本任务：新建单次/周期排课（已在 F-ADMIN-05 封存）、单个 Booking 取消/代预约（F-ADMIN-07）、签到录入与更正（后续流程）

## 权威输入

- `CONTEXT.md`
- `docs/frontend/phase-2-5-backend-contract.md`
- `docs/frontend/page-component-map.md`
- `.scratch/mobile-ui-definition/pages.md`
- `.scratch/mobile-ui-definition/interaction-flows.md` 的 `F-ADMIN-06`
- `openapi/backend-v2.json`
- `docs/domain/**` 只读；附加 HTML 仅作视觉参考，不覆盖合同

## 必须成立的流程

1. ADM27 只从 `GET /api/schedules/{schedule_id}/` 读取权威事实；loading、404/403/network/5xx、重试和返回路径明确，动态技术 code/details/HTML 不进入 DOM。
2. 管理动作按 JWT 与场次状态双重收口：super_admin/company_admin/store_manager 仅在后端范围内操作；trainer 在 T03 不得修改、发布、整场取消或人工完成场次。前端隐藏不是后端授权替代。
3. 草稿场次允许通过 `PATCH /api/schedules/{schedule_id}/` 修改且请求体只能含 `store_id/room_id/trainer_id/starts_at/ends_at/capacity/booking_deadline`；不得携带 course template、company、mode、status、publish、bookings_count 或永久系列字段。
4. ADM28 已有场次编辑只有在真实 GET 回填、active 可见参考、硬校验、exact PATCH、失败保留和 dirty 离页保护全部闭环后才可升级；否则继续显示明确未开放且必须保持零 GET/PATCH/POST，不得把编辑意图变成新建。不得为了本流程擅自升级 maturity。
5. 修改硬校验：真实上海日期时间、开始未来且早于结束、不跨日；容量为正整数、不得低于已有有效预约数、不得超过 active 教室容量；门店/教室/训练师属于同一公司和允许范围；预约截止 nullable，非空时早于开始。服务端仍作最终并发校验。
6. 发布只调用空请求体 `POST /api/schedules/{id}/publish/`；仅草稿显示/允许。函数防重、受控确认、不乐观；成功消费响应并刷新状态，409/404 后权威重读。
7. 整场取消只调用 `POST /api/schedules/{id}/cancel/`，body 精确为 `{reason}`；reason 去空白后非空。确认文案必须明确“取消全部有效预约并释放权益预占”，不得与单个学员 Booking 取消按钮、端点或文案混用。
8. 存在 `present/late` 签到时整场取消必须失败并提示先更正；前端不得显示假成功、不得局部取消。取消成功消费服务端响应后状态为 cancelled，取消原因/时间可见且不可恢复；历史预约、签到、档案入口仍可查看。
9. 完成只调用空请求体 `POST /api/schedules/{id}/complete/`；仅允许已结束且 published 的场次由有权管理者操作。成功后显示 completed/completed_at，未签到有效预约由服务端事务内自动记 absent 并释放预占；事务失败保持 published、显示可重试错误，不得先行改变 UI。
10. cancelled/completed 为终态：不显示修改、发布、整场取消或恢复动作；重复/冲突请求不得制造成功。周期生成的每个场次独立执行生命周期，不存在整系列发布、取消、完成或回滚。
11. publish/cancel/complete/update 共享函数互斥；双击或并发触发只发一次。动作期间按钮 loading/disabled，失败保留输入与当前权威状态；400/401/403/404/409/network/5xx 有安全可操作反馈。
12. 稳定业务冲突按后端 code 白名单映射，至少覆盖状态不允许、时间/教室/训练师冲突、营业时间、合同期、容量低于预约、存在出勤不可取消、尚未结束不可完成等真实 code；未知错误遵守冻结合同的纯文本/固定回退策略，不泄漏 code/details。
13. 自动化覆盖三管理角色与 trainer 权限、状态动作矩阵、exact PATCH/空 publish/空 complete/trim cancel body、函数防重、409 权威重读、取消不可恢复、完成事务失败不乐观、单 Booking 与整场隔离、ADM28 partial 边界、loading/404/403/network/5xx/dirty。完成后跑专项、相关、全量、typecheck、build。

## 待前端只读交接

请前端窗口只读回答当前真实调用链、各角色与状态动作矩阵、PATCH/publish/cancel/complete 精确请求、取消和完成的事务/错误表现、ADM28 partial 边界、现有测试证据及逐条缺口。未经总控审查不得修改代码、maturity 或进入 F-ADMIN-07。

## Comments

- 2026-08-27：F-ADMIN-05 第二轮独立复验通过并封存，开始 F-ADMIN-06。
- 共享 `tests/admin-workspaces.test.ts` 的 ADM01 旧结构断言失败已确认与本任务无关；本流程不得顺手修改。
- 2026-08-27：总控第一次审查不通过，授权只整改 F-ADMIN-06；ADM28 在独立验收前继续保持 `partial`，不得进入 F-ADMIN-07。
- 2026-08-27：总控独立复验专项 55/55、全量 400/400、typecheck、build 通过；ADM28 真实编辑闭环验收成立，仅授权同步 maturity 后再封存。
- 2026-08-27：ADM28 成熟度已同步为 `LIVE-V2`，F-ADMIN-06 封存完成；未修改 API/页面动作，未进入 F-ADMIN-07。

## 成熟度同步封存（2026-08-27）

- `frontend/src/router/pageRegistry.ts`：ADM28 `partial → live`；路由、角色、depth 和组件装配未改。
- `.scratch/mobile-ui-definition/pages.md`：ADM28 改为 `LIVE-V2`，职责同步为单次新建及已有场次权威回填、范围校验和精确字段修改。
- `.scratch/mobile-ui-definition/interaction-flows.md`：F-ADMIN-05 当前态同步为 ADM26–ADM29 全部 `LIVE-V2`，移除已有场次编辑未开放的过期说明。
- 为避免同一成熟度事实继续冲突，同步更新 `interaction-map.md` 与 `adminPageCatalog.ts` 中 ADM28 的 partial/未开放旧描述；没有修改任何 API 或页面动作。
- `frontend/tests/router-auth.test.ts` 增加 ADM26–ADM30 冻结入口全部为 `live` 的断言。
- 静态扫描：`frontend/src`、`frontend/tests`、`.scratch/mobile-ui-definition` 内不存在 ADM28 与 `partial/PARTIAL/待完成/未开放` 的当前态组合。

最终验证：

- maturity/router 定向：3 files / 57 tests passed。
- 前端全量：36 files / 401 tests passed。首次全量遇到共享 S10–S12 页面与旧 target 测试并发窗口，未越界修改；共享测试稳定后复跑全绿。
- `npm run typecheck`：passed。
- `npm run build`：passed，Vite 6.4.3，668 modules transformed。

最终结论：F-ADMIN-06 与 ADM28 均已冻结为 `LIVE-V2`；F-ADMIN-07 未开始。

## 总控第一次整改独立复验（2026-08-27）

结论：**F-ADMIN-06 逻辑通过，等待 ADM28 成熟度同步后封存**。

- 独立专项：3 files / **55 tests passed**。
- 独立全量：35 files / **400 tests passed**。
- 独立 typecheck：**passed**。
- 独立 production build：**passed，Vite 6.4.3，667 modules transformed**。
- 源码与回归确认：核心/辅助读取分区、三管理角色纵深、状态和上海时间矩阵、确认前共享互斥、写成功与辅助刷新分离、稳定错误/404/409重读、终态时间、T03 开课后签到入口均成立。
- ADM28 已有场次已实现 GET 回填、active 参考、changed-field exact PATCH、硬校验、失败保留、409 草稿恢复、dirty/离页保护和非管理角色零写；已达到 `LIVE-V2` 逻辑条件。

只授权以下收尾：将 `pageRegistry.ts` 的 ADM28 maturity 从 `partial` 改为 `live`，同步 `.scratch/mobile-ui-definition/pages.md` 和 `interaction-flows.md` 中“已有场次编辑待完成/partial”的过期说明及相关冻结测试。不得修改 API/页面动作，不得进入 F-ADMIN-07。同步后运行 maturity/router 定向、全量、typecheck、build并写回。

### 总控成熟度同步复验（2026-08-27）

- 独立运行 `admin-course-scheduling-flow`、`router-auth`、`admin-workspaces`：3 files / **57 tests passed**。
- registry、页面定义、交互流程、交互图和 catalog 中 ADM28 当前态一致为 `LIVE-V2/live`；未发现残留的“已有编辑未开放/partial”表述。
- F-ADMIN-06 与 ADM28 正式封存；下一流程为 F-ADMIN-07。

## 总控第一次审查（2026-08-27）

结论：**不通过，只整改 F-ADMIN-06**。只读交接准确，现有 3 files / 37 tests 只能证明基础端点和少量可见性，不能证明生命周期闭环。按以下边界实施：

1. 将 ADM27 的场次核心读取与 F-ADMIN-07 辅助数据解耦：schedule detail 成功后必须立即保留并展示；students 或 roster 失败不得遮蔽核心事实。为 schedule、roster、student candidates 分别提供安全错误/重试；403/404/network/5xx 和返回日历路径明确，函数防重/latest-wins，禁止错误后伪装成 empty。
2. 增加显式 `canManageSchedule = super_admin/company_admin/store_manager`，模板与 publish/cancel/complete/edit 函数入口都使用同一角色纵深；trainer/student/未知角色即使绕开路由挂载也必须零生命周期写请求。T03 仍仅允许既有只读、代预约与签到边界，本轮不改 F-ADMIN-07 判断。
3. 生命周期函数状态/时间矩阵必须在模板和函数双层一致：publish 仅 draft；cancel 仅 draft/published 且未开始；complete 仅 published 且上海当前时间已不早于 ends_at；cancelled/completed 无修改、发布、取消、完成或恢复。过早完成显示明确尚未结束，不发送请求。
4. publish 和 complete 增加受控确认；三个动作共享单飞互斥并在确认前获得锁，双击/跨动作并发只能有一次请求。publish/complete 使用真正无 body 的 POST，cancel trim 后精确 `{reason}`；动作不乐观，按钮 loading/disabled。
5. 将写命令成功与后续辅助刷新分离。特别是 cancel：成功响应一经消费，就显示 cancelled、原因/时间和成功事实；roster 重读失败只能提示“场次已取消，名单刷新失败，可重试”，绝不能再提示取消失败。完成后同理，辅助事实失败不得否定完成成功。
6. 404/409 动作失败后重读 `GET schedule/{id}` 收敛权威状态；重读本身失败需分区表达，不覆盖原业务失败。稳定白名单至少映射 `schedule_not_publishable`、`schedule_not_editable`、`schedule_scope_invalid`、`trainer_scope_invalid`、`schedule_resource_disabled`、`schedule_time_conflict`、`schedule_outside_business_hours`、`company_contract_inactive`、`capacity_below_bookings`、`booking_invalid_after_schedule_change`、`schedule_not_cancellable`、`schedule_has_attendance`（明确先更正出勤）、`schedule_not_completable`、`schedule_not_ended`。未知 message 仅 Vue 纯文本回退，不显示 code/details/HTML。
7. ADM27 展示 `cancelled_at/completed_at`。终态仍保留当前 roster 历史；只为真实已注册且有权限的签到/档案路由保留入口，不新增假入口。T03 点名签到至少按允许签到的真实场次状态收口，cancelled/completed/draft 不显示；不在本轮修改签到命令。
8. 完成 ADM28 已有场次编辑的真实实现，但 **暂不修改 registry maturity**：existing route 先 GET schedule，再分区加载可见 active stores/rooms/trainers；显示不可变课程模板快照、mode 和当前有效预约数。只有有权管理者、未开始且非 cancelled/completed 才显示编辑表单；否则安全只读返回 ADM27。
9. ADM28 PATCH 只能构造 `store_id/room_id/trainer_id/starts_at/ends_at/capacity/booking_deadline` 的 changed-field 白名单，至少提交一项；不得携带 course_template/company/mode/status/publish/bookings_count/recurring_batch_key。补 API 类型编译负例与 runtime exact PATCH 测试。
10. 编辑硬校验按任务冻结：Asia/Shanghai 真实日期时间、开始晚于当前且早于结束、不跨日；capacity 为正整数、`>= bookings_count` 且 `<= active room.capacity`；store/room/trainer active、同公司、room 属于 store，store_manager 锁主门店；booking_deadline 可为 null，非空必须早于 starts_at。参考失败阻止保存但保留已填输入；400 字段白名单回填，409 不假成功。
11. 编辑器初始回填建立 baseline，用户修改后 dirty/route leave/beforeunload 成立；保存失败保留，成功消费服务端响应、更新 baseline 后回 ADM27。重复提交只 PATCH 一次；404/409 后重读并按权威状态决定继续编辑或收口只读。
12. 保持“整场取消”和“单个 Booking 取消”按钮、函数、端点、确认文案完全隔离；本轮可重构共享读取/错误基础，但不得改变代预约、单 Booking 取消、签到的业务合同或声称 F-ADMIN-07 已验收。
13. 新增专项真实组件/API 回归：三管理角色与 trainer/student 纵深；四状态×动作矩阵和时间边界；publish/complete 空 body、cancel trim exact body、ADM28 changed-field exact PATCH；确认阶段/请求阶段跨动作防重；404/409 重读；`schedule_has_attendance` 与 `schedule_not_ended`；cancel 成功+roster 失败不误报；complete 事务失败保持 published；核心/辅助加载分区；终态时间与无恢复；编辑 hard validation/dirty/失败保留。
14. 完成后运行专项、相关、全量、typecheck、build并写回。共享 ADM01 旧断言若仍为全量唯一失败，只记录证据，不越界修改。ADM28 保持 `partial` 直到总控独立验证后再决定是否同步成熟度；不得进入 F-ADMIN-07。

## 第一次审查整改交接（2026-08-27）

本轮只整改 F-ADMIN-06；未进入 F-ADMIN-07，未修改 `docs/domain/**`，未修改 registry/page docs 的 ADM28 `partial` 成熟度，也未修改共享 ADM01 旧断言。

### ADM27/T03 生命周期闭环

- `frontend/src/views/trainer/Booking.vue:22-33` 增加显式三管理角色纵深及状态+时间计算矩阵。publish 只限 draft；cancel 只限未开始的 draft/published；complete 只限已结束的 published；终态无修改/发布/取消/完成/恢复。T03 点名入口额外要求本人授课、published 且 `now >= starts_at`，只改入口可见性，未改签到命令。
- `Booking.vue:47-53` 将 schedule 核心、roster、student candidates 拆为独立读取状态和请求代次。核心 GET 成功立即展示；辅助读取失败保留场次及已有数据，各自提供安全错误和重试，不把错误伪装为空态。
- `Booking.vue:54-60` 三个生命周期命令共享确认前单飞锁。publish/complete 均为无 body 调用；整场取消只发送 trim 后 `{reason}`，并与单 Booking 取消保持独立函数、文案和端点。稳定生命周期 code 使用固定中文；404/409 后 GET detail 收敛，重读失败不覆盖原失败。
- 写成功与辅助刷新已解耦：取消/完成先消费响应并呈现终态；roster 刷新失败只显示“场次已取消/完成，名单刷新失败”，不反转为命令失败。`Booking.vue:73` 展示取消/完成时间并保留终态历史名单。

### ADM28 真实编辑（成熟度仍为 partial）

- `frontend/src/views/trainer/ScheduleForm.vue:15-28,47-51` existing route 先 `GET schedules/{id}`，展示本地化状态、课程快照、mode、有效预约数；只有三管理角色、未开始且非 cancelled/completed 才读取 active stores/rooms/trainers 并显示表单。trainer/student 纵深只读且零参考/写请求；store_manager 锁 JWT 主门店。
- `ScheduleForm.vue:44` 对上海日期时间、未来开始、结束晚于开始且不跨日、正整数容量、预约数下限、active 教室容量上限、同公司/门店/教室/训练师范围和 nullable 截止时间做函数硬校验；参考失败阻止保存但保留输入。
- `ScheduleForm.vue:54,60` 运行时只构造 changed-field 白名单 `store_id/room_id/trainer_id/starts_at/ends_at/capacity/booking_deadline`，至少一项变化，函数+按钮双层防重；成功消费响应、更新 baseline 后回 ADM27，失败保留输入。
- `ScheduleForm.vue:57-59` 400 仅按允许字段输出固定中文，不字符串化后端对象/code。404/409 权威重读使用普通可序列化表单快照；最新仍可编辑时先更新 schedule/baseline，再恢复用户草稿并保持 dirty；最新不可编辑时才收口只读。动态 message/details/HTML 不进入 DOM。
- `ScheduleForm.vue:62-64` 已有场次编辑具备 dirty baseline、route leave 和 beforeunload；成功保存解除拦截。创建单次/周期既有合同保持不变。

### 自动化证据

- `frontend/tests/trainer-scheduling-pages.test.ts:263-318`：核心/辅助读取分区，三管理角色与 trainer/student 纵深，四状态/时间矩阵，确认阶段跨动作单飞，稳定冲突+权威重读，取消成功+名单失败，终态时间，T03 开课时间边界。
- `frontend/tests/admin-course-scheduling-flow.test.ts:161-205`：ADM28 权威 GET/active refs/不可变事实、changed-only exact PATCH、函数防重、容量/截止硬校验、参考失败保留、409 草稿恢复+dirty、400 固定字段中文、状态中文、非管理角色零写、dirty 导航保护。
- `frontend/tests/scheduling-attendance-api.test.ts`：字面 `/api/...` 路径、PATCH runtime exact body，以及 course_template/status/recurring_batch_key 三项 TypeScript 负例。

验证结果：

- F-ADMIN-06 专项：3 files / 55 tests passed。
- 前端全量：35 files / 400 tests passed；共享 ADM01 旧断言本次未复现失败，且本轮没有改该测试。
- `npm run typecheck`：passed。
- `npm run build`：passed，Vite 6.4.3，667 modules transformed。

遗留：ADM28 按总控硬边界继续保持 `PARTIAL-LIVE-V2/partial`，等待独立逻辑验收后再决定成熟度；本轮未声称 F-ADMIN-07 已验收。测试中仍有既存的直接 mount `onBeforeRouteLeave` Vue Router warning，不影响断言或生产构建。

## 前端只读现状交接（2026-08-27）

本节只记录当前工作树事实；未修改业务代码、测试、路由、maturity 或 `docs/domain/**`，未进入 F-ADMIN-07，也未处理 ADM01 旧测试。

### 一、路由、复用组件与角色边界

- `frontend/src/router/pageRegistry.ts:55-56,74`：ADM27 `/admin/schedules/:id` 为三管理角色 `live`；ADM28 `/admin/schedules/:id?/edit` 为三管理角色 `partial`；T03 `/trainer/schedule/:id` 仅 trainer 且为 `live`。本轮未改这些标记。
- `frontend/src/router/index.ts:82,114-115`：ADM27 与 T03 都加载 `views/trainer/Booking.vue`；ADM28 加载 `views/trainer/ScheduleForm.vue`。
- `Booking.vue:22,166-176` 只用 `isTrainer` 区分动作：trainer 隐藏发布、完成、整场取消和单 Booking 取消；三管理角色经路由进入后使用同一管理 UI。组件本身没有显式 `canManage = super/company/store` 纵深判断，若绕开路由挂载 student 等非 trainer 角色，会被当作管理者；最终后端 `_can_administer_schedule()` 仍按 super、本公司 company_admin、本主门店 store_manager 拒绝越权（`backend/application/commands/v2_scheduling.py:43-54`）。
- T03 的详情 GET 后还按 `trainer_id === auth.user.id` 做客户端收紧（`Booking.vue:77-80`）。后端可见查询允许 trainer 读取同公司 published 或本人场次（`scheduling_views.py:77-88`），因此访问别人的 published 场次时前端会将其过滤为空，而不会展示管理动作。

### 二、当前真实状态动作矩阵

| 场次状态 | ADM27 三管理角色当前 UI | T03 trainer 当前 UI | 只读结论 |
|---|---|---|---|
| `draft` | 显示“发布场次”和“取消整个场次”；不显示完成；没有修改入口 | 不显示三类生命周期动作；若能读取详情仍显示“点名签到”按钮 | 发布/取消入口存在；ADM28 编辑未接入。签到按钮没有按状态收口。 |
| `published` | 显示“完成场次”和“取消整个场次”；完成不判断是否已结束；没有修改入口 | 不显示生命周期动作；可见点名签到和 F07 代预约条件入口 | 完成过早只能由后端 409 拦截；发布后、开课前其实后端仍允许修改，但 UI 没有编辑入口。 |
| `cancelled` | 不显示发布/完成/取消/恢复；显示取消原因，但不显示 `cancelled_at` | 不显示生命周期动作，但仍显示点名签到入口 | 终态无恢复动作成立；历史时间和入口不完整。 |
| `completed` | 不显示发布/完成/取消/恢复；未显示 `completed_at` | 不显示生命周期动作，但仍显示点名签到入口 | 终态动作隐藏成立；完成时间和历史收口信息不完整。 |

补充：`Booking.vue:166-169` 的动作可见性只在模板层按状态判断；`publishSchedule/completeSchedule/cancelSchedule` 函数入口仅校验“存在 selected、不是 trainer、scheduleSaving=false”，没有再次校验目标状态、是否开始/结束等。`scheduleSaving` 在三动作间共享，能阻止已进入请求阶段后的并发，但发布和完成没有受控确认；整场取消通过独立表单二次提交确认。

### 三、ADM27 读取链与错误表现

1. `Booking.vue:67-86` 从路由 `params.id` 取 schedule id。ADM27/T03 有 id 时调用 `schedulesApi.getDetail(id)`，即 `GET /api/schedules/{id}/`（`courses.ts:153`）；不会先调用 schedules list。
2. 同一个 `Promise.all` 还调用 `studentsApi.getList()`；随后 `selectSchedule()` 调 `bookingApi.getScheduleBookings(id)`，即 `GET /api/bookings/?schedule_id={id}`。场次核心事实来自 detail 响应，预约名单来自 bookings，代预约候选来自 students。
3. `LoadingSpinner` 有首次 loading；但 schedule GET、students GET 或 roster GET 任一失败都会由 `onMounted(...catch)` 统一 toast“预约数据加载失败”。页面没有持久错误区、重试按钮或明确返回路径，也不区分 403/404/network/5xx。由于 schedule 与 students 被 `Promise.all` 绑定，students 参考读取失败会连同已经成功的场次事实一起隐藏；loading 结束后还可能误显示“暂无可管理的已发布课程”。
4. 加载错误使用固定中文，不泄漏 code/details/message；生命周期写错误则使用 `businessError()`，已知 code 白名单仅覆盖预约类错误，未知 code 回退后端 `error.message` 并由 Vue 文本插值转义，不直接渲染 HTML，但 schedule 生命周期稳定 code 没有专门映射。

### 四、精确 API 调用和当前前端实现

| 能力 | OpenAPI/客户端精确合同 | 当前页面调用 | 结论 |
|---|---|---|---|
| 详情 | `GET /api/schedules/{schedule_id}/`，无 body | ADM27/T03 `getDetail(requested)` | 已接，但错误/重试不完整。 |
| 修改 | `PATCH /api/schedules/{schedule_id}/`；`ScheduleUpdateRequest` 只含 `store_id/room_id/trainer_id/starts_at/ends_at/capacity/booking_deadline`，`additionalProperties=false` | `courses.ts:157-159` 的 `ScheduleUpdate` 类型和 API 方法存在；任何真实页面均未调用 | API seam 正确，F-ADMIN-06 编辑 UI 未实现。 |
| 发布 | `POST /api/schedules/{id}/publish/`，OpenAPI `request=None` | `Booking.vue:111-118` → `schedulesApi.publish(id)`；`courses.ts:160` 调 `apiClient.post(url)`，不发送 body | 路径/body 正确；无确认、函数状态硬校验、404/409 重读。 |
| 整场取消 | `POST /api/schedules/{id}/cancel/`，精确 body `{reason}` | `Booking.vue:131-142` 先 trim、空白阻断，再 `schedulesApi.cancel(id, reason)`；`courses.ts:161` 只发送 `{reason}` | 路径/body 与函数非空校验正确；成功后的 roster 重读与写操作错误表达耦合。 |
| 完成 | `POST /api/schedules/{id}/complete/`，OpenAPI `request=None` | `Booking.vue:121-128` → `schedulesApi.complete(id)`；`courses.ts:162` 调 `apiClient.post(url)`，不发送 body | 路径/body 正确；UI 不校验结束时间，无确认/404/409 重读。 |

`ScheduleUpdate` 类型本身排除了 template/company/mode/status/publish/bookings_count/recurring 字段，但缺编译期负例和运行时 exact PATCH 回归。OpenAPI 字面基础路径仍为 `/api/...`，没有 `/v2`。

### 五、整场取消与完成的事务事实和 UI 表现

**整场取消后端事实**

- `backend/application/commands/v2_scheduling.py:586-665` 使用 `transaction.atomic` 和 `select_for_update`；只允许有权管理者对 draft/published 且未开始场次操作，trim 后原因必须非空。
- 它锁定有效 Booking、学员和权益；若存在 `present/late` 出勤，抛 `schedule_has_attendance`，事务不改变场次或预约。成功时场次转 cancelled，写取消人/原因/时间和状态流水；全部有效 Booking 转 cancelled，held 预占转 released，并逐条写状态流水。没有“部分取消”。已 cancelled 重复调用直接返回当前事实，不提供恢复。
- 当前 UI 的确认文案明确“取消全部有效预约并释放相应权益预占”，且不乐观更新。失败时 selected 保持原状态。但 `schedule_has_attendance` 未做稳定中文 code 映射，只回退后端 message，未明确提示“先更正出勤”。
- 成功路径先 `replaceSelected(cancelled)`、关闭表单、清原因并 toast 成功，再 `await selectSchedule()` 重读 roster。若 roster 重读失败，会落入同一个 catch 再 toast“取消整个场次失败”，形成“服务端已成功但页面又报告失败”的矛盾；没有把写成功与后续重读失败分区表达。

**场次完成后端事实**

- `v2_scheduling.py:914-963` 同样为单一事务并锁定场次、有效 Booking、学员、权益和已有 Attendance。只有 published 且 `now >= ends_at` 可完成；缺少 Attendance 的有效 Booking 会在同一外层事务中调用 `record_attendance(... absent ...)`，释放预占，最后场次转 completed、写 `completed_at` 和状态流水。任何一步失败都会回滚，场次保持 published。
- 当前 UI 等待 API 响应后才 `replaceSelected()`，所以事务失败不会假装完成；但它不在前端判断“已结束”，过早点击必然请求并由 `schedule_not_ended` 409 拒绝。`schedule_not_completable/schedule_not_ended` 均未白名单映射。
- 完成成功后只消费 schedule 响应，不重读预约/签到事实；页面不显示 `completed_at`，也不说明哪些未签到预约已由服务端记缺席。失败只用 toast，虽然 selected 保持 published，但没有可重试错误区或权威重读。

### 六、ADM28 PARTIAL 安全边界

- `ScheduleForm.vue:12-14,35,38,43` 用 `/admin/schedules/<非空id>/edit` 正则识别 existing edit；该分支明确显示“已有场次编辑尚未开放”，不会执行参考数据 load，也不会 GET/PATCH/POST。
- `admin-course-scheduling-flow.test.ts:161-164` 已断言模板、门店、教室、训练师、schedule detail/create/update 均为零请求。`/admin/schedules/edit` 仍是已封存 F-ADMIN-05 的单次新建入口，不会被误判为已有场次编辑。
- 因此当前安全边界成立，但 F-ADMIN-06 所需的真实 GET 回填、active 参考、预约数/教室容量校验、exact PATCH、失败保留、dirty 离开保护均不存在；ADM28 不能升级 maturity。

### 七、按 13 条必须流程的现状结论

1. **不通过。** detail 路径正确且有 loading；缺 403/404/network/5xx 分型、持久错误、重试和返回，且 students 失败会遮蔽 schedule 成功事实。
2. **部分通过。** 路由角色矩阵正确，trainer UI 隐藏生命周期动作，后端范围正确；组件只判断 trainer，缺三管理角色显式纵深，函数入口缺状态硬校验。
3. **未实现。** API update 类型/路径已存在但 ADM28 零请求，没有 PATCH 表单或 exact body。
4. **通过安全边界。** ADM28 继续 partial、明确未开放且零 GET/PATCH/POST；尚不具备升级条件。
5. **未实现。** 已有场次编辑的上海时间、未来/跨日、有效预约数、教室容量、引用范围、nullable deadline 硬校验全部不存在。
6. **部分通过。** publish 端点和空 body 正确、共享防重且不乐观；仅 draft 按模板显示。缺受控确认、函数状态校验、404/409 权威重读和安全持久错误。
7. **大部分通过。** cancel 端点、trim 非空 reason、精确 `{reason}`、整场/单 Booking 文案和端点分离成立；动作只靠模板状态，缺函数状态/开始时间硬校验，重读失败会误报写失败。
8. **部分通过。** 后端事务满足存在出勤整场失败和成功全量取消/释放；UI 不乐观且显示取消原因。缺 `schedule_has_attendance` 可操作映射、`cancelled_at`、历史签到/档案入口及成功后重读失败分区。
9. **部分通过。** complete 端点/空 body 和后端事务正确，UI 失败不乐观。缺“仅已结束”前端收口、稳定冲突映射、`completed_at`、完成后事实刷新及持久重试状态。
10. **部分通过。** cancelled/completed 隐藏管理生命周期动作且无恢复/系列入口；函数层未按终态阻断，T03 点名签到按钮也未按终态隐藏。
11. **部分通过。** publish/cancel/complete 共用 `scheduleSaving`，请求期间按钮 loading/disabled，失败保留 selected/reason；缺确认阶段锁、函数状态防御、错误状态矩阵和404/409重读。现有测试没有 Promise 并发证明。
12. **不通过。** 当前 `errorMessages` 是预约码，不含 `schedule_not_publishable/schedule_not_editable/schedule_time_conflict/schedule_outside_business_hours/company_contract_inactive/capacity_below_bookings/schedule_has_attendance/schedule_not_cancellable/schedule_not_completable/schedule_not_ended` 等生命周期码；只依赖后端 message 回退。
13. **不通过自动化完整度。** 现有测试覆盖若干可见性和路径，但缺三管理角色、真实 update、状态函数矩阵、防重、确认、409/404重读、取消事务失败、完成不乐观/结束边界、加载错误/重试、时间字段和 dirty。

### 八、现有自动化证据与独立运行

- `frontend/tests/trainer-scheduling-pages.test.ts:166-256`：覆盖 trainer 无取消/管理动作、company_admin published 可完成/整场取消、draft 可发布/取消、取消原因非空、整场与单 Booking 文案隔离、terminal 隐藏动作。测试只 mock 模块方法，不验证底层 publish/cancel HTTP body，也没有 super/store_manager、并发或错误重读。
- `frontend/tests/scheduling-attendance-api.test.ts:7-29`：验证 `/api` 下 schedule/booking/attendance 字面路径，其中仅覆盖 complete 的无 body POST；没有 update/publish/cancel exact seam。
- `frontend/tests/admin-course-scheduling-flow.test.ts:161-164`：覆盖 ADM28 existing edit 的零 schedule/reference 请求；同文件其余排课创建测试属于已封存 F-ADMIN-05。
- 2026-08-27 独立只读运行上述 3 文件：**3 files / 37 tests passed**。仅出现测试直接 mount 时既有的 `onBeforeRouteLeave()` router warning，无失败。

明确缺测：super/company/store 三管理角色范围；student/其他角色组件纵深；四状态 × 三动作函数矩阵；publish/complete 空 body和 cancel trim body 的 API seam；ScheduleUpdate 编译期白名单与 runtime exact PATCH；双击/跨动作 Promise；受控确认取消；409/404 重读成功/失败；`schedule_has_attendance`、`schedule_not_ended`、`capacity_below_bookings` 等 code；取消成功但 roster 重读失败；完成事务失败保持 published；completed_at/cancelled_at；load 的 403/404/network/5xx 与重试；ADM28 编辑 dirty。

### 九、优先级缺口

**P1**

1. ADM28 仍是安全占位，真实已有场次 PATCH 完全未实现；这与 F-ADMIN-06 名义 LIVE 流程存在能力缺口，但不能在未闭环前升级 ADM28。
2. 生命周期函数入口没有角色枚举和状态/时间硬校验；complete 对所有 published（包括未结束）显示，依赖后端 409。
3. publish/cancel/complete 缺 404/409 权威重读和稳定错误映射；`schedule_has_attendance` 不提示先更正，终态冲突无法可靠收敛。
4. 整场取消成功与 roster 重读处于同一 try/catch，重读失败会把已成功事务错误表述为取消失败。
5. ADM27 加载把 schedule、students、bookings 失败耦合，缺可恢复错误 UI；辅助数据失败可遮蔽成功的权威场次。

**P2**

1. 发布/完成没有受控确认；现有共享锁未覆盖确认阶段，也无自动化证明并发单飞。
2. cancelled/completed 未显示 `cancelled_at/completed_at`，缺历史签到/档案入口；T03 点名签到入口未按终态收口。
3. 当前只有 company_admin 与 trainer 的少量组件回归；super_admin、store_manager、所有错误状态和 exact update API 缺测。
4. 后端真实规则允许未开始且非 cancelled/completed 的场次修改（包括 published），而当前 UI 对所有已有场次都阻断；后续整改应按领域规则与后端事实明确可编辑状态，不应自行假设仅 draft。

### 十、成熟度判断

- registry/docs 当前仍为 ADM27/T03 `LIVE-V2`、ADM28 `PARTIAL-LIVE-V2`，本轮未修改。
- 只读判断：ADM28 的 partial 安全边界可靠；ADM27 已有发布/取消/完成的基础路径和角色模板隔离，但 F-ADMIN-06 整体尚未满足任务的错误恢复、函数硬校验、事务结果表达与自动化标准。等待总控给出整改边界，不能基于 37/37 自行宣称本流程已完整闭环。
