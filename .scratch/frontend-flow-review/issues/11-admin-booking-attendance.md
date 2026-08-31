# 11 代预约、单个预约取消与批量签到

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 流程：`F-ADMIN-07`
- 页面：ADM30 预约管理、T03 授课场次预约名单、T04 点名签到；ADM31 仅核对 TARGET 安全边界
- 能力：管理角色代预约/代取消单个 Booking、训练师为当前负责学员代预约、名单与权益预占、本人授课场次批量签到和带原因更正
- 当前基线：ADM30、T03、T04 `LIVE-V2`；ADM31 `TARGET-V2`
- 不在本任务：修改/发布/完成/取消整个 CourseSchedule（F-ADMIN-06 已封存）、学员自助预约/取消/签到页面、课时档案写入

## 权威输入

- `CONTEXT.md`
- `docs/frontend/phase-2-5-backend-contract.md`
- `docs/frontend/page-component-map.md`
- `.scratch/mobile-ui-definition/pages.md`
- `.scratch/mobile-ui-definition/interaction-flows.md` 的 `F-ADMIN-07` 与 F-TRAINER-01/02
- `openapi/backend-v2.json`
- `docs/domain/**` 只读；附加 HTML 仅作视觉参考

## 必须成立的流程

1. ADM30/T03 从权威 schedule 与 `GET /api/bookings/?schedule_id=` 读取完整有效/已取消名单；loading、后台刷新、empty、403/404/network/5xx、latest-wins 和核心/辅助错误分区成立，失败不制造空名单或假状态。
2. super_admin/company_admin/store_manager 仅按 JWT 平台/公司/主门店范围代预约与代取消；trainer 只可为当前主要负责学员代预约，绝不能代取消 Booking 或整场；student/未知角色零员工写入口。组件函数须有纵深校验，后端仍最终授权。
3. 代预约精确调用 `POST /api/bookings/`：管理/训练师 body 为 `{schedule_id,student_id}`；不得发送 company/store/trainer/权益/价格/status。学生本人流程可省略 student_id，但不属于本页。
4. 候选学员必须来自当前 JWT `students` 可见范围且 active；训练师候选必须进一步只保留 `primary_trainer.id == auth.user.id`，不能只依赖后端 403。门店经理不得跨主门店；输入/选择变化清除非法隐藏 student_id。
5. 仅 published、未开始、未过 booking_deadline 且未满的场次允许代预约；函数层重复验证。成功只消费服务端 Booking，再权威刷新名单/场次容量；不得立即减少会员余额或伪造扣费成功。
6. 名单明确显示 `hold_type=count|stored_value|null`、hold_value、`held/released/consumed/none` 的中文语义；stored_value 从分转人民币展示。预约成功为 held 预占而非 consumed；未知枚举不直显到 DOM。
7. 预约冲突白名单至少覆盖会员期无效、余额不足、容量满、截止、已开始/未发布、重复预约、学员时间冲突、租户/门店/负责关系权限；409 不显示部分成功，输入保留并刷新权威名单/场次事实。
8. 管理角色取消单个 Booking 只调用 `POST /api/bookings/{booking_id}/cancel/`，body 精确 `{reason}`（允许合同空字符串，但管理 UI 应提供明确原因或采用冻结固定原因）；受控确认必须写明“只取消这一条预约，不取消整个场次”。trainer/student 无此入口。
9. 单 Booking 取消成功只更新该 Booking 为 cancelled、held 变 released，并保持 CourseSchedule 原状态；成功响应与后续刷新失败分区，不得反向提示取消失败。存在 Attendance 时取消失败并展示稳定可操作原因。
10. 代预约与单取消分别函数防重，必要时共享名单写锁，双击/跨动作不得并发制造竞态；按钮 loading/disabled。404/409 后权威重读，失败保留选择/原因；技术 code/details/HTML 不进入 DOM。
11. ADM31 继续 TARGET：路由/页面不得暴露假管理端跨场次签到聚合或假成功；不得因 T04 已 live 自动升级 ADM31。
12. T04 只允许场次授课训练师进入；只对 published 且已开始的本人场次显示人工点名。名单来源是 Booking/Attendance 权威事实，不把 cancelled Booking 当待点名。
13. 批量签到精确调用 `POST /api/schedules/{schedule_id}/attendance/batch/`，body 仅 `{entries:[{booking_id,status}]}`；status 只允许 present/late/absent/leave。整批一次提交、单一函数锁；任一条失败整批不改变本地名单、不显示部分成功。
14. 首次 present/late 才核销 held 预占并扣减；absent/leave 释放 held；相同状态重放使用服务端原结果且不重复扣减。前端只展示响应事实，不本地计算余额。
15. 已签到记录不可混入批量新增。不同状态更正只调用 `POST /api/attendance/{attendance_id}/correct/`，body 精确 `{status,reason}`；reason trim 后非空。已有课时档案时 present/late→absent/leave 的 `attendance_has_class_record` 冲突明确不可操作；成功展示更正后权威状态/时间/操作人。
16. 批量与更正覆盖 400/401/403/404/409/network/5xx、防重、失败保留、刷新竞态和稳定 code；未知错误使用安全回退，不展示技术字面。
17. 自动化覆盖三管理角色、trainer/student 纵深、候选范围、exact booking/cancel/batch/correct body、单取消不改变 schedule、预占/核销/释放展示、双击/跨动作、防部分成功、相同状态幂等、带档案更正冲突、ADM31 TARGET 零假动作。完成后跑专项、相关、全量、typecheck、build。

## 待前端只读交接

请前端窗口只读回答 ADM30/T03/T04/ADM31 当前真实调用链、角色与时间/状态矩阵、候选学员过滤、预约/取消/批量/更正 exact body、预占与核销显示、事务失败表现、现有测试和逐条缺口。未经总控审查不得修改代码/maturity，不进入 F-ADMIN-08。

## 前端只读交接（2026-08-27）

### 结论与成熟度

- 本轮只读结论：**现有 ADM30/T03/T04 虽维持 `LIVE-V2`，但尚未完整满足本任务的 17 条验收流程；F-ADMIN-07 当前不宜直接封存。** 主要 P1 缺口是员工写动作的组件函数纵深、候选清值、预约/取消共享单飞、签到批量与更正互斥、写成功与刷新失败分区、安全错误映射、T04 权限/时间状态硬校验与响应事实消费。
- ADM31 继续为 `TARGET-V2`，当前实现是禁用的职责专属目标态，没有真实请求或假成功；不应升级。
- 本轮没有修改页面、API、路由、测试、maturity 或领域文档；仅写入本交接记录。

### 一、真实路由与调用链

#### ADM30 / T03：预约名单、代预约、单 Booking 取消

- 注册与装配：`frontend/src/router/pageRegistry.ts:58` 的 ADM30 `/admin/bookings` 为三管理角色 `live`；`:74` 的 T03 `/trainer/schedule/:id` 为 trainer-only `live`。`frontend/src/router/index.ts:82,114,117` 均把 T03、ADM27、ADM30 装配到 `views/trainer/Booking.vue`。路由元数据是第一层权限边界。
- 首次读取：`Booking.vue:65` 挂载调用 `loadCore()`。带 `route.query.schedule` 或 `route.params.id` 时调用 `GET schedules/{id}/`；ADM30 无 ID 时调用 `GET schedules/?status=published&ordering=starts_at`；T03 再按返回的 `trainer_id == auth.user.id` 客户端收口（`:52`）。选中场次后并行触发名单和候选读取。
- 名单读取：`Booking.vue:49` 调用 `bookingApi.getScheduleBookings(id)`；API 实际为 `GET bookings/?schedule_id=<number>`（`frontend/src/api/modules/courses.ts:202-203`）。后端完整返回当前 JWT 可见范围内的 `booked/cancelled` 记录（`backend/interfaces/api/v2/scheduling_views.py:99-120,284-309`），页面遍历完整 `roster`，容量只计算 `booked`（`Booking.vue:23,74,77`）。
- 候选读取：`Booking.vue:50` 调用无查询参数的 `GET students/`，仅按 StudentProfile `status==='active'` 过滤；姓名/手机搜索只在本地进行（`:24`）。后端 `_visible_students` 已按 super/company/store/trainer/student 的 JWT 范围收口，trainer 只返回 `primary_trainer_id == actor.id`（`backend/interfaces/api/v2/student_views.py:25-44,103-134`）。
- 代预约：`Booking.vue:62` 调用 `bookingApi.book(schedule.id, selectedStudent)`；精确请求由 `courses.ts:186-190` 构造为 `POST bookings/` + `{schedule_id:Number,student_id:Number}`，没有附带 company/store/trainer/权益/价格/status。成功响应当前被丢弃，只提示成功并重读名单。
- 单 Booking 取消：`Booking.vue:63` 确认框明确“只取消这一条预约，不会取消整个场次”，之后调用 `bookingApi.cancel(item.id,'管理人员代取消')`；精确请求为 `POST bookings/{id}/cancel/` + `{reason:'管理人员代取消'}`（`courses.ts:192-194`）。成功响应同样被丢弃，只提示并重读名单。

#### T04：批量签到与更正

- 注册与装配：`pageRegistry.ts:75` 为 trainer-only `live`，`router/index.ts:83` 装配 `views/trainer/CheckIn.vue`。T03 的“点名签到”仅在 trainer、本人授课、published、`now >= starts_at` 时显示（`Booking.vue:31,72`）。
- 首次读取：`CheckIn.vue:53-68` 使用一个 `Promise.all` 同时读取 `GET schedules/{id}/`、`GET bookings/?schedule_id=`、`GET attendance/?schedule_id=` 和 `GET class-records/?schedule_id=`。只把 `booking.status==='booked'` 放入待点名列表（`:23,63-66,129-141`），取消预约不会进入批量。
- 批量签到：`CheckIn.vue:86-100` 只为尚无 Attendance 的有效 Booking 构造 entries，调用 `attendanceApi.batchCheckIn()`；精确请求为 `POST schedules/{schedule_id}/attendance/batch/` + `{entries:[{booking_id:Number,status}]}`（`frontend/src/api/modules/attendance.ts:49-50`）。
- 不同状态更正：选择与既有状态相同不发请求；选择不同状态打开原因表单（`CheckIn.vue:70-79`）。`submitCorrection()` trim 后校验非空原因，精确调用 `POST attendance/{attendance_id}/correct/` + `{status,reason}`（`:102-115`；`attendance.ts:55-56`）。
- 服务端最终权限与事务：管理三角色或本人授课 trainer 可人工登记/更正（`backend/application/commands/v2_scheduling.py:41-58,695-705,842-850`）。批量命令为 `@transaction.atomic`，先锁场次/学员/权益/预约，拒绝空数组、重复 ID、跨场 Booking，再逐条登记；任一异常回滚整批（`:772-809`）。present/late 对 held 预占扣减并置 `consumed`，absent/leave 置 `released`（`:725-769`）；更正会按前后状态退回或重新扣减并保存审计（`:850-910`）。

#### ADM31：目标态安全边界

- `pageRegistry.ts:59` 保持三管理角色 `target`；`router/index.ts:118` 只装配 `views/admin/pages/ADM31.vue`，最终由 `AdminTargetWorkspace.vue:41-43` 渲染全部 disabled 的跨场次聚合骨架。
- 用户可见文案明确“任一失败整批回滚”；没有调用 schedules/bookings/attendance/stats API，也没有可提交动作或假成功。`adminPageCatalog.ts:49-50,95-96` 仍把 ADM31 标为 `TARGET-V2`，并说明当前只开放授课场次内 T04 点名。

### 二、当前角色、状态与时间矩阵

| 动作 | 当前页面条件 | 后端最终条件 | 当前偏差 |
|---|---|---|---|
| ADM30 管理代预约 | `canProxyBook` 只校验 published、未开始、未过 deadline；按钮另按容量 disabled（`Booking.vue:32,78`） | super 全平台；company 同公司；store 仅主门店；还检查公司合同、学员账号/档案、权益、容量、冲突（`v2_scheduling.py:446-487`） | 函数未校验管理角色、容量及 selectedStudent 仍属于候选；student/未知角色若绕过模板可直接调用 exposed setup 函数逻辑。 |
| T03 trainer 代预约 | 同上；标题只声明“当前负责学员” | trainer 仅同公司且 `student.primary_trainer_id == actor.id`（`:449-451`） | 后端和 students 范围正确，但组件未显式比较 primary_trainer/account active，非法旧选择不清除。 |
| 单 Booking 取消 | 按钮仅三管理角色、published、未开始、item booked（`Booking.vue:33,77`） | 管理范围；cancelled 幂等；已有 Attendance 禁止；开课后禁止（`:535-582`） | `cancelBooking()` 函数本身没有角色/状态/时间/item status 硬校验，也无防重锁；trainer 仅靠入口隐藏。 |
| T04 入口 | trainer、本人授课、published、已开始（`Booking.vue:31`） | 管理角色或本人授课 trainer 均可人工登记；人工登记不得早于开课（`:53-58,695-705`） | T04 路由仅 trainer 符合产品边界；但 CheckIn 组件本身完全不读取 auth，直接挂载/函数调用没有纵深校验，也不检查 schedule 状态和开课时间。 |
| T04 批量 | 页面只排除 cancelled 与已有 Attendance | published、booked、active 账号/档案、合法四状态；held 权益足够（`:688-713,720-769`） | 函数层未校验 role/owner/published/started/status enum，依赖 API 拒绝。 |
| T04 更正 | 不同状态 + trim 后非空 reason | 管理或本人 trainer；取消场次禁止；已有档案不能 present/late→absent/leave；权益须足够（`:842-910`） | 函数层只有 reason/独立 correcting 锁，无 schedule/role/status硬校验。 |

后端数据范围证据：Bookings 对 super/company/store/trainer/student 分别为全平台、公司、主门店、本人授课、本人（`scheduling_views.py:99-120`）；Attendance 同样按全平台/公司/主门店/本人授课/本人（`:123-136`）。因此服务端不会跨范围，但前端纵深仍不足。

### 三、候选学员范围与选择生命周期

- 满足：API 不增加未声明 query；JWT 后端范围正确，trainer 的 `GET students/` 已只返回当前主要负责学员，store_manager 已只返回主门店学员；页面过滤 inactive StudentProfile。
- 不满足：页面没有同时过滤 `student.account.status==='active'`；trainer 没有再次显式比较 `primary_trainer.id`；`studentQuery` 改变导致已选项隐藏、后台候选重读、身份/场次切换后均不会清空已经不在 `candidates` 中的 `selectedStudent`。`proxyBook()` 也不重新验证所选 ID 是否仍在候选集合。
- 风险：后端仍会安全拒绝越权/停用学员，但 UI 可携带陈旧 ID 产生可避免的 403/409，不能满足第 4 条的函数级要求。

### 四、预占、核销、释放的当前展示

- ADM30/T03 `holdText()`（`Booking.vue:46`）展示：null/none=`期限卡无需预占`；count=`N 次`；stored_value 将分除以 100 显示人民币；held=`已预占，尚未扣减`；released=`预占已释放`；consumed=`出勤后已核销`。完整 booked/cancelled 历史均显示。
- 缺口：未知 `hold_status` 直接回退原枚举进 DOM；运行时未知 `hold_type` 会被当作次数，均未安全回退。预约成功响应未被消费，页面依赖名单重读，且不重读场次详情的 `bookings_count`，容量事实可能陈旧。
- T04 `deductionText()`（`CheckIn.vue:46-50`）仅依据 Attendance 的 `deduction_type/value/deducted_at` 展示“已扣次数/金额”或“未扣减”，不本地计算余额，方向正确。缺席/请假只显示未扣减，没有从 Booking 明确展示 `held→released`；批量/更正成功响应被丢弃，必须等待全量重读后才能看到核销事实。

### 五、错误、事务与并发表现

- 名单/候选读取：各自有 generation latest-wins、独立 loading/error/retry，失败不清空旧名单/候选，和场次核心分区（`Booking.vue:49-52`）。核心读取也有 generation 与前后台 loading 区分。满足主要读取分区方向。
- 代预约：仅 `booking` 布尔防重复；按钮只有 loading，未显式以 `booking` disabled，且 `cancelBooking` 可同时运行。成功后不消费返回 Booking、不重读场次容量；名单刷新失败仍只保留 toast，不提供明确“写成功、刷新失败”持久状态。409 不权威重读名单/场次，输入虽然保留但动态后端 message 可能通过 `bookingError()` 直显（`Booking.vue:39,42-43,62`）。缺少 `schedule_not_bookable`、`company_contract_inactive`、`student_account_disabled`、`student_disabled` 等稳定码。
- 单取消：没有函数防重、按钮 loading/disabled 或与代预约共享名单写锁；确认过程中同/跨动作可并发。成功响应不消费，刷新失败不会被误报为 Axios 取消失败，但也无可重试分区；404/409 不权威重读。缺少 `booking_has_attendance`、`booking_not_cancellable` 稳定可操作文案，未知后端 message 可直显。
- T04 首次读取：一个 `Promise.all` 把核心场次、名单、Attendance、课时档案绑在一起；任一辅助读取失败即整页无数据，仅 toast，无持久错误/重试/后台刷新/latest-wins，不能满足核心/辅助分区和竞态要求（`CheckIn.vue:53-68,117`）。
- 批量：`saving` 能阻止同一批量双击；请求前无乐观写入，因此 API 失败时本地名单保持不变，且 fallback 明确整批未写入。但 `saving` 与 `correcting` 相互独立，批量和更正可并发；更正也可在刷新中发起。批量成功后 `load()` 失败会落入同一 catch，反向提示“批量签到失败，整批未写入”，与服务端实际成功矛盾（`:86-100`）。
- 更正：有独立 `correcting` 防双击和非空原因校验；同状态不会调用更正。成功后 `load()` 失败同样会被反向提示“签到更正失败”。失败保留 correction 输入，但错误映射不足；`manual_attendance_too_early`、`attendance_requires_correction`、`booking_not_active`、`schedule_not_attendable`、`student_account_disabled`、`student_disabled`、`membership_balance_changed`、`schedule_cancelled` 等未稳定映射，未知 `error.message` 可直显技术信息（`:31-44,102-115`）。
- `attendance_has_class_record` 已有明确中文映射，但没有自动化穿过该真实冲突；成功后也没有显示 correction 操作人或更正审计事实（响应 schema 本身只给当前 operated_by_id，没有更正历史列表）。

### 六、对 17 条必须流程的逐项判定

| # | 判定 | 只读证据与缺口 |
|---|---|---|
| 1 | 部分成立 | ADM30/T03 完整名单、核心/辅助分区、名单 latest-wins 成立；ADM30 只列 published。名单没有独立后台刷新概念，404/409 不收敛。T04 读取未分区、无 latest-wins/持久错误。 |
| 2 | 不成立 | 模板入口大体按角色隐藏，路由守卫成立；但 proxy/cancel/T04 函数纵深不足。trainer 不能取消仅为 DOM 隐藏，CheckIn 无 auth 校验。 |
| 3 | 成立 | booking exact body 由 `courses.ts:186-190` 固定并有 API 合同测试。 |
| 4 | 部分成立 | 后端 JWT 范围与 profile active 过滤成立；缺 account active、trainer 二次过滤及非法/隐藏选择清值。 |
| 5 | 不成立 | 状态/时间/deadline 主要显示条件成立，但函数未重验角色、容量、候选；成功不消费响应、不刷新场次容量。 |
| 6 | 部分成立 | 三种 hold type 与四种 hold status 的正常值中文展示基本完整，stored_value 单位正确；未知枚举会泄漏/误标。 |
| 7 | 不成立 | 仅映射部分冲突；未知/遗漏稳定码与 raw message 泄漏；409 不刷新事实。 |
| 8 | 部分成立 | 路径/body/确认文案正确，trainer 无按钮；函数纵深与管理原因输入不足（当前固定原因符合合同但不可编辑）。 |
| 9 | 不成立 | 后端保证单 Booking 取消与 held→released；前端不消费返回事实，无 attendance 冲突稳定提示，刷新失败无明确成功分区。 |
| 10 | 不成立 | 代预约仅单锁；单取消无锁；跨动作可并发；404/409 无权威重读；动态技术 message 可入 DOM。 |
| 11 | 成立 | ADM31 保持 TARGET、全控件 disabled、零真实写动作/假成功。 |
| 12 | 部分成立 | T03 入口矩阵正确、cancelled 排除；CheckIn 组件无本人 trainer/published/started 纵深硬校验。 |
| 13 | 部分成立 | exact batch body、一次请求、同批单锁、失败前不改本地名单成立；status 无运行时白名单，批量与更正可并发，成功后刷新失败会误报整批未写入。 |
| 14 | 部分成立 | 后端核销/释放/幂等事务正确；前端不本地算余额，但不消费批量响应，缺 released 展示与相同状态重放的组件回归。 |
| 15 | 部分成立 | 已签到不进 batch、different-status exact correct body、trim reason、class-record 中文码成立；写成功不消费响应/刷新失败反向报错，操作人/权威更新时间不完整。 |
| 16 | 不成立 | 缺完整 HTTP/稳定码、安全兜底、刷新竞态、跨动作互斥与成功/刷新分区。 |
| 17 | 不成立 | 当前专项覆盖基础 exact body、四状态、部分矩阵与一个 409，但缺所列角色纵深、候选清值、cancel exact body/单场不变、跨动作、核销释放、幂等、带档案冲突及 T04 失败分区等大量回归。 |

### 七、现有自动化证据与本轮独立运行

现有直接证据：

- `frontend/tests/trainer-scheduling-pages.test.ts:167-185`：T03 trainer scope 文案、取消入口隐藏、held/released 与 cancelled 历史。
- `:187-208`：管理取消入口与终态隐藏。
- `:263-274`：场次核心与名单/候选读取失败分区及技术字符串隔离。
- `:276-318`：三管理角色生命周期入口、终态时间、T03 签到入口 published + 已开始 + 本人 trainer。
- `:320-338`：T04 四状态一次 batch exact entries。
- `:340-358`：同状态不更正、不同状态 reason 非空、correct exact body。
- `:360-369`：membership 409 显示“整批未写入”。
- `frontend/tests/scheduling-attendance-api.test.ts:10-33,47-57`：字面 `/api/` 客户端相对路径、booking create/list、batch/correct exact body；没有 cancel exact-body 用例。
- `frontend/tests/admin-workspaces.test.ts:81-99,119-129`：ADM31 独立目标态结构与用户文案，无技术词；不是“零网络调用”行为测试。

本轮独立只读运行：

```text
npm.cmd test -- --run tests/trainer-scheduling-pages.test.ts tests/scheduling-attendance-api.test.ts tests/admin-workspaces.test.ts
Test Files  3 passed (3)
Tests       40 passed (40)
```

测试有既存 Vue Router `onBeforeRouteLeave()` warning，但无失败。本轮是只读交接，未运行全量、typecheck、build；任务第 17 条要求的完整验证应在获准整改并补齐专项后执行。

### 八、建议总控优先级（仅记录，不实施）

- P1：Booking/CheckIn 写函数显式角色、范围、状态与时间硬校验；候选 active/account/primary trainer 二次收口与非法选择清除。
- P1：为代预约/单取消建立共享 roster write lock；为 batch/correct 建立共享 attendance write lock；确认阶段即上锁。
- P1：消费成功响应，分别表达“写入成功”和“权威刷新失败”；代预约/取消同步名单与场次容量；签到成功先用响应事实收口，刷新失败不能反向宣称事务失败。
- P1：404/409 权威重读、完整稳定 code 白名单、安全 fallback；禁止 raw backend message/enum 进入 DOM。
- P2：T04 核心/辅助加载分区、latest-wins、后台刷新与持久重试；补齐第 17 条真实组件回归。

## Comments

- 2026-08-27：F-ADMIN-06 与 ADM28 独立验收并同步为 LIVE，开始 F-ADMIN-07。
- 2026-08-27：完成 F-ADMIN-07 只读交接；未修改业务代码或 maturity。专项 3 files / 40 tests 通过，识别 P1/P2 缺口，等待总控审查。
- 2026-08-27：总控第一次审查不通过，仅授权整改 F-ADMIN-07；ADM31 保持 target，不进入 F-ADMIN-08。

## 总控第一次审查（2026-08-27）

结论：**不通过，只整改 F-ADMIN-07**。按以下边界实施，不修改 F-ADMIN-06 场次生命周期合同：

1. Booking 页面增加明确员工动作纵深：代预约只允许三管理角色或 trainer；单 Booking 取消只允许三管理角色。student/未知角色即使直接挂载/调用函数也必须零写请求。所有函数重验 selected schedule、状态、开始/截止、容量、Booking 状态和候选 ID，不能只靠模板隐藏。
2. 候选学员在 JWT 结果上再过滤 StudentProfile active + account active；trainer 再显式校验 `primary_trainer.id == auth.user.id`。场次切换、候选重读、搜索导致选项隐藏或身份变化时，若 selectedStudent 不再属于当前 candidates，立即清空；proxy 函数再次以候选集合校验。store_manager 继续依赖 JWT 主门店范围，不能自行扩大。
3. 为 proxy booking 与单 Booking cancel 使用同一个 roster write lock。proxy 在函数验证后、请求前置锁；cancel 在打开确认/确认等待前置锁，取消确认时释放。同动作双击及跨动作并发只能发一个写请求，所有相关按钮 loading/disabled。
4. 代预约成功消费返回 Booking：将响应权威 upsert 到 roster，并消费其嵌套 schedule 更新 `bookings_count/can_book/availability`；显示“权益已预占、尚未扣减”的真实语义。随后后台重读 schedule/roster；重读失败只提示“预约已成功，名单或容量刷新失败，可重试”，不得反向报预约失败。
5. 单 Booking 取消继续使用固定原因 `管理人员代取消`（本轮无需扩展原因 UI），确认文案保持只取消一条、不取消整场。成功消费返回 Booking 与嵌套 CourseSchedule，展示该条 cancelled、released/取消时间/原因并保持 schedule 状态；后续刷新失败不得反向报取消失败。
6. roster 写失败按稳定白名单映射 `company_contract_inactive/schedule_not_bookable/booking_deadline_passed/student_account_disabled/student_disabled/membership_not_valid/schedule_full/student_time_conflict/membership_balance_insufficient/booking_already_exists/booking_has_attendance/booking_not_cancellable` 及权限错误。未知 message 不直显；400/401/403/404/409/network/5xx 固定安全回退。404/409 后分区重读 schedule+roster，失败保留选择和原错误。
7. `holdText` 只接受 `count/stored_value/null` 与 `none/held/released/consumed`；未知值统一显示“权益状态暂时无法识别”，不得把英文枚举或错误金额/次数带入 DOM。stored_value 继续按分转人民币，不读取或伪造余额。
8. T04 引入 auth 纵深：只允许当前登录 trainer、schedule.trainer_id 为本人、schedule=published 且 `now >= starts_at` 执行 batch/correct。任一条件不成立显示安全只读/返回 T03，函数零写。ADM31 与管理角色不能借 T04 组件获得跨场次签到 UI。
9. 拆分 T04 读取：schedule 核心、Booking+Attendance 点名事实、ClassRecord 辅助关联分别有 generation/latest-wins、loading/error/retry；核心成功不被辅助失败遮蔽。点名事实任一部分失败时阻止写但保留已成功核心；ClassRecord 失败只影响档案入口，不影响点名。
10. 只把 active booked 且无 Attendance 的预约加入 batch；函数运行时白名单校验 `present/late/absent/leave`、去重 booking_id、非空 entries、当前操作权限和事实已完整。请求 exact `{entries}`，不得乐观修改。
11. batch 与 correct 共享同一个 attendance write lock，双击/跨动作只发一次；请求/刷新期间控件禁用。批量失败保留 choices、attendances、bookings 原样并明确“整批未写入”，绝不显示部分成功。
12. batch 成功先消费 `results` 权威 upsert Attendance，显示已登记事实与 deduction；再后台刷新 Booking/Attendance 以取得 held→consumed/released。刷新失败仅提示“整批登记已成功，权益/名单刷新失败”，不得说整批未写入。登记进度以四种 Attendance 的已登记人数计算，另行展示 present/late 数量，不把 absent/leave 当未登记。
13. 更正只对已有 Attendance 且不同状态；reason trim 后非空，exact `{status,reason}`。若已有 ClassRecord 且 present/late→absent/leave，前端先阻止并提示，后端 `attendance_has_class_record` 仍最终裁决。成功消费返回 Attendance 后再刷新；刷新失败不否定更正成功。相同状态不发请求。
14. T04 稳定错误白名单覆盖 `manual_attendance_too_early/booking_not_active/schedule_not_attendable/student_account_disabled/student_disabled/attendance_requires_correction/membership_balance_changed/schedule_cancelled/attendance_has_class_record/membership_balance_insufficient` 与权限；HTTP/网络固定回退，unknown code/message/details/HTML 不进入 DOM。
15. 只展示合同真实提供的 Attendance 状态、checked_in_at 与扣减事实；`operated_by_id` 没有自然名称时不要作为内部 ID 显示。更正前后在确认面板与成功结果中用本地化状态表达，不伪造不存在的审计列表。
16. ADM31 保持 target、disabled、零 attendance/booking/schedule/stats 请求与零假成功；补行为测试，不修改 maturity。ADM30/T03/T04 维持既有 live，不进入 F-ADMIN-08。
17. 新增真实组件/API 自动化覆盖：三管理角色、trainer/student 纵深；候选 account/primary trainer/隐藏选择清空；booking/cancel exact body与共享锁；成功响应+刷新失败；单取消保持 schedule；未知 hold；T04 权限/时间/状态；分区读取；batch/correct exact、共享锁、全回滚、响应消费、四状态进度、相同状态幂等、档案冲突；ADM31 零请求。完成后跑专项、相关、全量、typecheck、build并写回。

## 第一次整改交接（2026-08-27）

### 范围与结果

- 仅修改 F-ADMIN-07 的 `Booking.vue`、`CheckIn.vue` 与对应自动化；F-ADMIN-06 的 publish/update/cancel schedule/complete 实现、所有 maturity、docs/domain 和 F-ADMIN-08 均未改动。
- ADM30/T03/T04 继续 `LIVE-V2`；ADM31 继续 `TARGET-V2`。
- 采用真实组件与 API 边界的 TDD 红绿循环。新增候选过滤和 T04 非训练师纵深用例均先观察到失败，再完成实现使其通过。

### Booking（ADM30/T03）整改证据

1. **角色、候选与函数纵深**：`frontend/src/views/trainer/Booking.vue:24-31,39,72-73` 只允许三管理角色或 trainer 代预约；单 Booking 取消只允许三管理角色。候选在 JWT 结果上再次过滤 StudentProfile active、Account active，trainer 再核对 primary trainer，store manager 再核对主门店。`proxyBook()` 在同一调用栈中以当前 `candidates` 复验 selected ID，并重验 published、开始时间、截止时间与容量；student 直接挂载/调用为零写请求。
2. **隐藏选择清理**：`Booking.vue:31,59,75` 在搜索、候选重读、身份变化或切换场次后，只要 ID 不再属于当前可见 candidates 即清空；提交函数不依赖 watcher 调度顺序。
3. **当前名单归属**：`Booking.vue:73` 取消前从当前 roster 按 ID 重取权威项，并同时核对传入 Booking 与当前项的 `schedule.id === selected.id`；别场或陈旧 Booking 零确认、零请求。
4. **共享 roster lock 与跨场竞态**：`Booking.vue:16,59,72-73,83,89-90` 代预约和单取消共用 `rosterWriting`。取消确认打开前即上锁，取消确认会释放；锁期间左侧场次切换、重试、候选控件和两个写按钮均禁用，`selectSchedule()` 也硬短路。`upsertBooking()` 仅接收当前 selected schedule 的响应，防止旧场响应污染新场 roster。
5. **成功响应先落事实**：`Booking.vue:55,70,72-73` 对 create/cancel 返回的 Booking 做权威 upsert，并消费嵌套 schedule 的 `bookings_count/can_book/availability/status`。create 明确显示“权益已预占、尚未扣减”；cancel 立即显示 cancelled、released、取消时间/原因并保持 CourseSchedule 响应状态。随后并行重读 schedule+roster，失败只显示“写成功，名单或容量刷新失败”，不反转业务成功。
6. **冲突收敛与安全错误**：`Booking.vue:46,50,70-71` 覆盖审查列出的预约/取消稳定 code，400/401/403/404/409/network/5xx 使用固定中文；不再透传 backend message/details/HTML。404/409 后重读 schedule+roster，重读失败保留选择和原业务错误。
7. **hold 防御**：`Booking.vue:53` 只接受 `count/stored_value/null` 与 `none/held/released/consumed`；stored_value 仍按分转人民币。未知类型或状态统一为“权益状态暂时无法识别”，不输出英文枚举或伪造金额/次数。
8. **精确请求**：`frontend/src/api/modules/courses.ts:186-203` 保持 `POST bookings/` 的 `{schedule_id,student_id}`、`POST bookings/{id}/cancel/` 的 `{reason}` 与 `GET bookings/?schedule_id=`；新增 API 回归覆盖固定取消原因 `管理人员代取消`。

### T04 点名整改证据

1. **角色/场次/时间纵深**：`frontend/src/views/trainer/CheckIn.vue:35-38,56,59-60` 引入 auth；batch/correct 仅允许 trainer、本人授课、published、`now >= starts_at`。任一条件不满足显示安全只读和返回 T03，函数零写；三管理角色和 student 直接挂载也无点名动作。
2. **三段读取与 latest-wins**：`CheckIn.vue:17-20,49-54` 分开读取 schedule 核心、Booking、Attendance 和 ClassRecord 辅助关联；各自有 generation、loading/error/retry。核心成功不被辅助失败遮蔽；Booking/Attendance 任一初次失败阻止写；ClassRecord 失败只隐藏档案入口，不影响点名。
3. **刷新中/失败后硬阻断**：`CheckIn.vue:35-36` 将 schedule/bookings/attendance 的 loading、refreshing 和 error 全部纳入 `factsReady`。已有响应事实仍通过 `factsAvailable` 可见，但刷新期间或任一事实刷新失败后不能继续写，直至成功重试。
4. **batch exact 与本地全回滚**：`CheckIn.vue:45,56,59` 只从 booked 且无 Attendance 的 Booking 生成非空、去重、正整数 booking ID，运行时白名单限制四状态；仍通过 `attendanceApi.batchCheckIn()` 发送唯一 `{entries}`。请求前不修改本地名单，失败保留 choices/bookings/attendances，绝无部分成功。
5. **共享 attendance lock**：`CheckIn.vue:19,56-60,82,88-89` batch/correct 共用 `attendanceWriting`；双击、跨动作、请求与成功后刷新期间均禁用，最多一个写请求。
6. **响应消费与刷新失败分区**：`CheckIn.vue:47,53,59-60` batch results 和 correct Attendance 响应先权威 upsert，随后重读 Booking+Attendance 取得 held→consumed/released。刷新失败保持已登记/已更正事实并提示“写成功，权益或名单刷新失败”，不再宣称事务失败。
7. **四状态进度和真实事实**：`CheckIn.vue:31-34,43-44,68,83-84` “已登记”统计 present/late/absent/leave 全部 Attendance，另列 present/late 人数；展示本地化状态、合同返回的 checked_in_at、deduction type/value 和 Booking hold_status，不显示 operated_by_id，不计算会员余额。
8. **更正与档案冲突**：`CheckIn.vue:56-60,88` 同状态零请求；不同状态必须 trim 后非空 reason，并保持 exact `{status,reason}`。已知 ClassRecord 且 present/late→absent/leave 时前端先阻止，后端冲突仍保留最终裁决；确认面板与成功提示均用中文前后状态，不伪造审计列表。
9. **安全错误与 404/409 收敛**：`CheckIn.vue:40-42,54,59-60` 覆盖审查列出的十个稳定 code及权限错误，HTTP/网络固定回退；unknown code/message/details/HTML 不进 DOM。404/409 重读 schedule+Booking+Attendance；重读失败保留尚未写入的选择并锁住后续写，等待成功重试。

### 总控追加四项的逐项记录

1. `proxyBook()` 已从 `eligibleStudents.find` 改为当前 `candidates.find`；新增同 tick 改搜索后直接调用函数的零请求回归（`trainer-scheduling-pages.test.ts:275`）。
2. `cancelBooking()` 已核对当前 roster、Booking ID 和当前 schedule 双重归属；新增别场 Booking 直接调用零确认/零请求回归（`:280`）。
3. roster 写锁期间左侧 schedule 按钮 disabled，`selectSchedule()` 硬短路，且 `upsertBooking()` 拒绝旧场响应；新增确认等待期间尝试切场的竞态回归（`:285`）。
4. T04 `factsReady` 已包含核心/事实 loading、refreshing 与 error；刷新中和刷新失败后均零写。batch/correct 的 404/409 会重读 schedule+Booking+Attendance；失败时保留选择并提示最新事实无法确认。对应回归位于 `trainer-scheduling-pages.test.ts:497,502`。

### 自动化覆盖

- `frontend/tests/trainer-scheduling-pages.test.ts:187-300,445-507` 新增/扩展真实组件回归：候选 active/account/primary trainer/隐藏清值、三管理角色、assigned trainer、student 纵深、booking/cancel shared lock、跨场竞态、成功响应与刷新失败、取消保持 schedule、稳定冲突、unknown/consumed hold、T04 非 trainer/非本人/未开始、三段读取、四状态响应消费、batch/correct shared lock、ClassRecord 冲突、安全错误、刷新阻断、409 重读与选择保留、correction 成功不反转。
- `frontend/tests/scheduling-attendance-api.test.ts:10-34,47-57` 覆盖 booking create/list/cancel、batch/correct 精确路径与 body。
- 新增 `frontend/tests/admin-attendance-target.test.ts`：ADM31 所有控件 disabled，且对底层 client 的 GET/POST 均为零调用。
- 原有同状态更正零请求、四状态 exact entries、整批 409 不显示部分成功等回归继续通过。

### 最终验证

```text
相关：4 files / 71 tests passed
全量：37 files / 430 tests passed
typecheck：vue-tsc --noEmit passed
production build：Vite 6.4.3，672 modules transformed，passed
```

现有测试仍输出仓库既存的部分 Vue Router mount warning，但没有测试失败、类型错误或构建错误。

### 遗留

- 无本任务已知逻辑阻塞。等待总控独立复验；本窗口未自行修改成熟度或进入 F-ADMIN-08。

## 总控独立复验（2026-08-27）

- 结论：通过，F-ADMIN-07 封存为 `resolved`。ADM30/T03/T04 维持 `LIVE-V2`，ADM31 维持 `TARGET-V2`，没有修改 maturity。
- 源码复核确认总控追加四项均已落地：`proxyBook()` 以当前 `candidates` 复验；取消函数核对当前 roster 与 selected schedule；共享 roster 写锁阻止写入期间切场；T04 `factsReady` 同时纳入核心/事实 loading、refreshing、error，并在 404/409 后重读权威事实。
- 独立相关回归：`4 files / 71 tests passed`。
- 独立全量回归：`37 files / 430 tests passed`。
- 独立 `npm.cmd run typecheck`：通过。
- 独立 production build：通过，Vite 6.4.3，672 modules transformed。
- 仅观察到仓库既存 Vue Router/component mount warning，无失败、类型错误或构建错误；本任务无已知逻辑阻塞。
