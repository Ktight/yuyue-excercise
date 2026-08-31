# 27 管理工作台与训练师目标态

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 页面：ADM01 `/admin/home`；ADM16 `/admin/trainers`；ADM17 `/admin/trainers/:id`
- 能力：三类管理角色按 JWT 范围读取经营看板；训练师名册/详情在后端独立资源未开放前保持明确、无假数据、无假动作的 TARGET
- 当前基线：ADM01=`LIVE-V2`；ADM16/ADM17=`TARGET-V2`
- 不在本任务：账号列表替代训练师名册、创建/编辑训练师、ADM02–ADM15/ADM18–ADM40、T01/T20/S01/S12、修改后端/OpenAPI 或成熟度

## 权威输入

- `.scratch/mobile-ui-definition/pages.md:79,120,140-141,275`
- `.scratch/mobile-ui-definition/backend-ui-input.md:41,156-157`
- `docs/frontend/page-component-map.md:44,91`
- `docs/frontend/phase-2-5-backend-contract.md:156-171,228-245`
- `openapi/backend-v2.json` 的 `/api/dashboard/`、ManagementDashboard 及其分区 schema
- `backend/application/queries/v2_analytics.py` 的 management scope、统计口径与排序
- 已封存 task04 提醒中心、task19/20/25 的 dashboard runtime/日期/竞态词汇；不得用 T20/S01 的测试替代 ADM01 真实组件复验

## 冻结验收要求

1. ADM01 mount/load/query/retry 具有 active manager 函数硬门槛；trainer/student/disabled actor 直挂/直调对 dashboard 零请求。
2. 默认 GET `/api/dashboard/` 无 params，使用后端确认的上海本月 period；显式筛选只发送完整 exact `start_date/end_date`，不发送 company/store/role 等 scope override。
3. 日期函数仅接受两个同时完整的真实 ISO 日期，`start<=end<=上海今天` 且最多 366 日；空单端、伪日期、逆序、未来、367日、程序化附加字段均零请求并显示字段级安全提示。
4. 同 request identity hard single-flight，不同区间 generation/latest-wins；A→B 后 A 的 success/error/finally 不覆盖 B。读取期间锁日期控件和查询按钮；retry 使用冻结的 lastAttempt。
5. runtime 验证 `kind=management`、role 等于当前 manager、period 精确匹配默认/显式冻结请求。
6. scope 按角色严格验证：super_admin=`platform/company_id:null/store_id:null`；company_admin=`company/actor.company_id/store_id:null`；store_manager=`store/actor.company_id/actor.primary_store_id`。账号 id 不与业务 id 混用。
7. summary 所有计数为非负整数；active<=student_total；attendance 四状态/total/rate 满足求和与 0.1 half-up 口径；异常 summary 不进入正常指标。
8. `new_students_by_month` 验证真实 YYYY-MM、非负整数、严格升序/唯一并完整展示；合法/异常混合隔离，全异常不得冒充真实空。
9. stores 逐项验证正 id、company/scope、safe name、非负 course/booking/occupied/available、nullable attendance/utilization；store_manager 只允许本人主门店；available=0 时 utilization=null，否则按 occupied/available 的 0.1 口径且不越界；重复/异常隔离。
10. trainer_ranking 验证正 trainer id、safe name、非负 course/service count、nullable 1–5 rating、唯一，并按服务端冻结顺序/授课量稳定排序；只称“授课量”，不得称绩效。
11. membership_consumption 的 count_units/stored_value_cents 接受冻结合同允许的整数（含更正导致净负），分别显示次数和人民币，不相加、不称营收/收入。
12. 各分区具有 ready/partial/invalid/empty；首次 loading、后台 refreshing、request/local error、retry 分层。后台失败/非空全异常保留旧合法事实，权威空数组才收敛该分区真实空。
13. null 明确显示“暂无正式出勤/暂无评分/暂无可用场地时段”，不得用破折号或假 0；图表不得把 null utilization 强制画成 0。
14. 400 稳定日期码、403、404、network、5xx/解析错误使用白名单中文；动态 message/code/details/HTML、HTTP/API/OpenAPI/V1/V2、ADM01、内部 id 不进 DOM。
15. ADM01 只消费 dashboard 派生事实，不另查 students/schedules/bookings/attendance/records 后客户端重算；待办只能链接/读取已封存 G07 提醒事实，不编造数量或假成功。
16. ADM16/ADM17 保持 target：三管理角色路由可达但全部控件 disabled、零 users/students/dashboard/schedules/records/training API；明确“独立训练师资源尚未开放”，不得从账号列表推断训练师、主门店、负责学员、跨门店授课或历史聚合，不展示模拟个人资料/编号/成功。
17. 自动化覆盖三管理角色 scope、两非管理+disabled 零请求、默认无参、exact query、日期负例、single-flight/latest-wins、顶层/summary/month/store/trainer/consumption parser、partial/invalid/empty、null、后台保留、安全错误、零额外聚合 API、ADM16/17 target 零请求。
18. 375×812 company_admin 与 store_manager 人工验收：顶部栏/抽屉、指标、长趋势、门店/训练师列表、净消耗、日期键盘/触控、partial/error/empty、无横向滚动；ADM16/17 目标态无假交互。无可接管 store_manager 时明确待人工补证，不切号、不输入凭据。

## 执行边界

先只读交接 ADM01/ADM16/ADM17 当前真实逻辑、后端/OpenAPI、现有测试与 P0/P1/P2；禁止修改业务代码/测试/maturity/pageRegistry/docs/domain，禁止进入其它功能。写回本文件后停止，等待总控独立审查与整改边界。

## 前端只读现状交接（2026-08-28）

### 1. 路由、页面装配与真实调用链

- `frontend/src/router/pageRegistry.ts:29,44-45`：ADM01 实际路由是 `/admin/home`、`maturity:'live'`；ADM16 `/admin/trainers` 与 ADM17 `/admin/trainers/:id` 均为 `target`，三页角色均是 `super_admin/company_admin/store_manager`。`docs/frontend/page-component-map.md:44` 仍写 `/admin/dashboard`，当前 router 没有该 alias；本任务冻结入口 `/admin/home` 与代码一致，文档路径存在 P1 不一致，但本轮未改文档。
- `frontend/src/router/index.ts:54,69-70,205-235`：三页均懒加载各自 `views/admin/pages/ADMxx.vue`。全局守卫会恢复会话、校验 admin 区域及 route `roles`，trainer/student 会回各自 home；这是路由层保护，不等于组件函数硬门槛。
- 三个 `ADMxx.vue` 只把 page id 交给 `AdminPageRenderer`。`frontend/src/views/admin/AdminPageRenderer.vue:53` 对 ADM01 装配 `AdminDashboardWorkspace`；`:41,56` 对 ADM16/17 装配 `AdminTargetWorkspace`。
- ADM01 mount 后 `AdminDashboardWorkspace.vue:11` 立即 `load()`：把当前两个输入中非空值拼入对象后调用 `dashboardApi.get(params)`，只校验 `result.kind==='management'`，随后直接把响应赋给 `data`。页面不调用 students/schedules/bookings/attendance/records 等资源。
- `frontend/src/api/modules/dashboard.ts:8-10` 只声明 `start_date/end_date`，字面请求为 `dashboard/`（由客户端基础 `/api/` 组成 `/api/dashboard/`）。API wrapper 无参数时不带 config；但 ADM01 默认调用传入的是空对象 `{}`，因此真实默认组件调用是 `get('dashboard/', {params:{}})`，不是冻结要求的无 params 调用。
- ADM16/17 在 `AdminTargetWorkspace.vue:30-38` 只有静态结构；所有 input/select/button 均 `disabled`，没有脚本 API import、onMounted、提交或跳转动作。`AdminWorkspacePage` 还根据 catalog 展示“开发中/暂未开放”说明。

### 2. 后端与 OpenAPI 权威合同

- `openapi/backend-v2.json /api/dashboard/`：仅 JWT GET；query 只有可选 `start_date`、`end_date`，响应为 `V2Dashboard` oneOf management/trainer/student。400/401/403/404/409/500 均使用统一错误信封。
- `backend/interfaces/api/v2/analytics_views.py:46-88`：拒绝除两日期外的 query；重复参数也拒绝。稳定日期 code 为 `date_order/future_end_date/date_range_too_large`，未知角色为 `unsupported_role`。
- `backend/application/queries/v2_analytics.py:35-49`：默认上海今天与当月首日；`start<=end<=today`；差值最多 365 天，即最多 366 个自然日；区间通过上海时区 `[start, end+1day)` 计算。
- `v2_analytics.py:65-124,286-334`：三类管理角色按 JWT 生成 management。super_admin scope=`platform/null/null`；company_admin=`company/company_id/null`；store_manager=`store/company_id/primary_store_id`。学生、场次、门店、课时档案均按该角色范围查询。
- management 固定分区为 `summary/new_students_by_month/stores/trainer_ranking/membership_consumption`。正式出勤率为 `(present+late)/total` 的 0.1 舍入且零分母为 null；门店利用率分母为启用教室×结构化营业时间，零分母为 null；训练师列表由授课量降序、trainer id 稳定排序；会员次卡和储值卡净消耗允许负数且不可相加或称收入。
- OpenAPI schema 对各计数、rate、月份格式和评分上下限有基础约束，但 `role/scope` 仍为宽类型，跨字段求和、scope 身份、排序/唯一和 utilization 数学必须由前端 runtime 纵深验证，不能只依赖 TypeScript 断言。
- 后端/OpenAPI 没有独立 trainers collection/detail 资源。当前 `/api/users/?role=trainer` 只是账号范围列表，不能替代 ADM16/17 的训练师名册、负责学员、跨门店授课或历史聚合。

### 3. 冻结 18 条逐项核对

1. **P0 不通过。** ADM01 组件没有读取 auth store，也没有 active manager 函数门槛；direct mount 或函数直调时 trainer/student/disabled 都会请求 dashboard。只有 router guard 提供页面导航层保护。ADM16/17 由 router 限三管理角色，但 target 组件自身也没有角色分支；因其零请求，越权直挂不会产生网络写读，但仍缺纵深提示测试。
2. **P0 不通过。** API wrapper 合同支持真正无参和 exact 双日期，`dashboard-api.test.ts:9-18` 有覆盖；ADM01 默认却传 `{}`。显式输入会按存在性拼装日期且没有 scope override，这是仅有的合格部分。
3. **P0 不通过。** 没有真实 ISO 日期、双字段完整、顺序、未来、366 天函数校验；单端会直接发送；程序化附加字段未在组件边界净化（虽然当前表单只暴露两字段）；没有字段级错误。
4. **P0 不通过。** 没有 request identity、single-flight、generation/latest-wins 或冻结 lastAttempt。A/B 可并发，迟到 A 可覆盖 B；任一旧 finally 都会关闭全局 loading。读取期间日期和按钮不 disabled；页面无重试按钮。
5. **P0 不通过。** 仅验证 `kind==='management'`；不验证 `role` 是否等于当前 manager，也不验证返回 period 是否等于默认/显式请求。
6. **P0 不通过。** `scope` 在类型层是 `unknown` 且组件完全不解析；foreign company/store、错误 scope type 或账号 id/业务 id 混用响应都会作为正常数据展示。
7. **P0 不通过。** summary 直接渲染；不验证有限非负整数、`active<=total`、attendance 四状态求和和 0.1 half-up。异常对象可能进入正常指标，缺字段还会在 render 中抛错。
8. **P1 不通过。** 页面完全没有展示 `new_students_by_month`，也无月份格式、唯一、严格升序、mixed/all-invalid/empty 状态。
9. **P0 不通过。** stores 直接渲染且以 id 作 key；不验证 id/company/scope/name/计数/rate/分钟/利用率、重复或 store_manager 主门店。`storeValues` 把 null utilization 强制转 0，直接违反空分母语义。
10. **P1 不通过。** trainer_ranking 直接相信服务端数组；无正 id、安全姓名、计数、rating、唯一或冻结顺序验证。用户文案是“授课量排名/授课场次”，没有称“绩效”，该措辞合格。
11. **P1 部分通过。** 页面将次数与人民币分开显示并称“会员净消耗”，未称收入/营收，负数可自然显示；但没有有限整数 runtime，异常/浮点/缺字段仍会进入 DOM，`toFixed` 还可能抛错。
12. **P0 不通过。** 只有单一 `loading/error/data`；没有分区 ready/partial/invalid/empty、后台 refreshing 或 local/request error 区分。旧 data 在失败时偶然保留，但错误时仍显示整份旧事实且无分区确认状态；非空全异常没有隔离，权威空数组也没有独立分区收敛语义。
13. **P1 不通过。** null rate 显示破折号 `—`；利用率图表把 null 画成 0；平均评分仅显示“暂无”。未按冻结文案区分“暂无正式出勤/暂无评分/暂无可用场地时段”。
14. **P1 不通过。** network 与其余错误使用固定中文，没有回显动态后端 message/code/details/HTML，这是合格的安全底线；但三个稳定 400 日期码、403、404、409、5xx、解析错误没有分别映射，也没有可执行 retry。401 依赖全局客户端登录恢复/跳转，本组件无状态证明。
15. **P1 部分通过。** ADM01 生产组件只调用 dashboard，不另查并重算任何资源；也没有伪造待办数字。catalog 声明“待处理事项/快捷入口”，但生产 ADM01 实际没有 G07 提醒事实、入口或待办区，未完成文档所称“指标和待办/提醒”。静态 `AdminTargetWorkspace` 的 ADM01 假骨架不会由当前 renderer 使用。
16. **当前实现基本符合 TARGET，自动化不足。** ADM16/17 catalog、registry 和 renderer 都保持 TARGET；控件均 disabled，源码零 API import/请求，不从 users 列表推断 trainer。顶层 pending notice 明确“独立教练名册/教练详情与教学汇总暂未开放”，列表与详情不显示真实姓名、手机号、内部编号或成功反馈。静态“唯一角色=训练师”“跨门店授课由真实场次决定”是边界说明，不是模拟对象。用语混用“教练/训练师”，但没有扩充后端能力。
17. **P0 测试覆盖不足。** 当前 `dashboard-api.test.ts` 只证明 wrapper 的无参/exact query/type禁止 scope；`admin-workspaces.test.ts:120-139` 只证明 ADM01 可显示一个宽松 fixture 的“课程量3”和成熟度；`:90-103` 只证明 ADM16/17 有独立结构；`:141-151` 只做技术词静态扫描。没有三 manager scope、两非 manager/disabled 零请求、默认组件无参、日期负例、single-flight/latest-wins、runtime 各分区、partial/invalid/null/background preservation、安全错误、ADM16/17 全 API 零请求和全控件 disabled 的专项回归。不能用已封存 T20/S01/S12 测试替代。
18. **P2 人工待验。** 本窗口未登出、切号或输入凭据，也未把其它角色空态冒充 ADM01 有数据链。未取得本轮 375×812 company_admin/store_manager 的指标、长趋势、门店/训练师列表、净消耗、日期触控、partial/error/empty 和无横向滚动证据；store_manager 明确待人工补证。ADM16/17 375×812 target 控件禁用与无假交互同样待人工确认。

### 4. 现有自动化与本轮只读验证

- `frontend/tests/dashboard-api.test.ts`：2 项，覆盖 `dashboard/` 字面路径、真正无参、exact 两日期，以及类型层禁止 scope 参数。
- `frontend/tests/admin-workspaces.test.ts`：ADM01 只有宽松 happy-path DOM；ADM16/17 只有专属结构和生产技术词扫描。fixture 的 `scope:{}`、固定 `role:'super_admin'` 即可通过，反向证明当前测试未验证真实 scope。
- `frontend/tests/router-auth.test.ts`：覆盖全局五角色路由落点/守卫的一般行为，但没有 ADM01 组件函数级角色矩阵。
- 本轮独立命令：`npm.cmd test -- --run tests/dashboard-api.test.ts tests/admin-workspaces.test.ts tests/router-auth.test.ts --reporter=dot --silent=passed-only` → **3 files / 33 tests passed**。通过不改变上述未覆盖结论。

### 5. 成熟度结论与整改优先级

- **ADM01：registry/catalog/docs 当前均冻结为 LIVE-V2，但实现不满足 LIVE 的运行时可信性。** 后端 endpoint 与范围语义已经 live，前端页面也真实请求；然而 task27 第 1–14、17 条存在多项 P0，当前应判定为“合同成熟度仍标 LIVE、实现待整改”，本轮不擅自降级或改 maturity。
- **ADM16/ADM17：TARGET-V2 与当前实现一致。** 保持明确不可用、禁用和零请求，不应连接 `/api/users/?role=trainer` 或拼装任何训练师业务事实。主要缺口是专门的角色/全 API 零请求/全控件 disabled 自动化与移动人工证据，不是升级后端能力。
- **P0 汇总：** ADM01 函数角色门槛、默认无参/exact 日期、日期硬校验、single-flight/latest-wins、role/scope/period/runtime parser、summary/store 纵深、状态分区、核心专项测试。
- **P1 汇总：** 月趋势完整展示与隔离、trainer/consumption runtime、null 精确文案、稳定错误/retry、G07 待办边界、`/admin/dashboard` 文档路径差异、ADM16/17 零请求专项。
- **P2 汇总：** 375×812 company_admin/store_manager 有数据及三页 target 视觉/触控人工验收。

### 6. 本轮边界

- 仅修改本任务记录；未修改任何业务代码、测试、maturity、pageRegistry、后端/OpenAPI 或 `docs/domain/**`，未进入其它功能。
- 未操作现有浏览器会话。等待总控独立审查与定向整改授权。

## 总控第一次整改边界（2026-08-28）

只读结论成立，授权仅整改 task27 的 ADM01 与 ADM16/17 安全测试；不得修改后端/OpenAPI、maturity/pageRegistry/docs/domain，不得进入其它页面。

- ADM01：新增局部 management dashboard runtime/state helper，完整实现 active manager 门槛、默认真正无参、显式 exact 双日期、上海日期校验、同 identity single-flight/跨 identity latest-wins、冻结 retry；验证 kind/role/scope/period、summary/attendance、月份趋势、stores、trainer ranking、membership consumption。各数组分区允许 mixed 隔离并提供 ready/partial/invalid/empty；全异常不得冒充空，后台失败或非空全异常保留旧合法事实，权威 `[]` 才清空。null 不得画 0或显示破折号。
- ADM01 待办：不得新增或编造 dashboard 不提供的待办数字。只允许复用现有全局 alerts store 的已确认未读事实及 `/admin/alerts` 入口；若 store 尚未确认，则显示安全入口/状态，不额外重复拉取或把未知当 0。不得把会员净消耗称营收、训练师授课量称绩效。
- ADM16/17：保持 TARGET 与现有禁用结构，只补三管理角色可达、两非管理角色安全边界、全部交互 disabled、底层 users/students/dashboard/schedules/records/training 等零请求的真实组件测试；不得连接账号列表或新增业务能力。
- 先补真实组件 RED 再 GREEN，运行专项、相关、全量、typecheck、build，写回整改交接后停止等待独立复验。

## 前端第一次整改交接（2026-08-28）

### 1. 范围与修改文件

- `frontend/src/views/admin/managementDashboardFlow.ts`：新增仅供 ADM01 使用的 active manager、上海日期、请求 period、management runtime parser 与安全错误映射。
- `frontend/src/components/admin/AdminDashboardWorkspace.vue`：按冻结合同重做 ADM01 的读取与展示状态；未改路由、maturity、后端/OpenAPI 或其它页面动作。
- `frontend/tests/admin-dashboard-targets-flow.test.ts`：新增 ADM01 与 ADM16/17 的 30 项真实组件/合同回归。
- `frontend/tests/admin-workspaces.test.ts`：仅把既有 ADM01 happy-path fixture 收紧为当前合法 platform scope 与默认上海 period，未改变其原验收目的。
- ADM16/ADM17 生产组件未接任何 API、未升级能力，继续保持 `TARGET-V2`。

### 2. TDD RED → GREEN 证据

- 首个 RED：新增专项初始运行 **1 file / 7 tests failed**，稳定复现非管理/disabled 仍请求、默认传空 params、日期与状态 DOM 缺失。
- 递进 RED：分别保存了同 identity 重复请求（1 项）、runtime/分区/空值（4 项）、后台保留/本地错误/提醒事实（3 项）、附加参数/异常 actor/重复月份（3 项）的失败。
- 最终 GREEN：`tests/admin-dashboard-targets-flow.test.ts` → **1 file / 30 tests passed**。

### 3. ADM01 已完成闭环

- 仅 active `super_admin/company_admin/store_manager` 可读；非管理角色、disabled actor、缺少/异常 company/store identity 均在函数入口零 dashboard 请求。
- 默认调用严格为 `dashboardApi.get()`，不传 `{}`；显式筛选只构造 `start_date/end_date`。两个日期必须同时存在且为真实 ISO 日历日期，满足顺序、上海今天和最多 366 个自然日；附加字段被拒绝且零请求。
- 同 request identity 共享单个在途 Promise；不同区间使用 generation/latest-wins。读取时锁定筛选控件；请求失败重试冻结 `lastAttempt`，本地字段错误不显示请求重试且函数直调仍零请求。
- parser 校验 management kind、当前 actor role、三管理角色精确 scope、冻结 period；summary、attendance 求和与 0.1 舍入、月份严格升序唯一、门店 scope/利用率、训练师授课量顺序/评分、权益净消耗整数均做 runtime 纵深。
- 月份、门店、训练师各自具有 `ready/partial/invalid/empty`。mixed 仅隐藏异常行；首次非空全异常显示不可确认而非空态；后台非空全异常保留旧合法事实；只有权威 `[]` 清空该分区。
- 首次 loading、后台 refreshing、local/request error 独立；网络、稳定日期码、401/403/404/409、5xx/解析使用固定安全中文，动态 `message/code/details/HTML/id` 不进入 DOM。
- `null` 分别显示“暂无正式出勤”“暂无评分”“暂无可用场地时段”；利用率图表排除 null，不强制绘制 0。次数与储值净消耗分开显示，不称营收；训练师只称授课量。
- 待办区只读取已封存的内存 alerts store：计数未确认时不显示假 0，已确认后显示服务端 `unread_count`，入口固定 `/admin/alerts`；ADM01 不调用 alerts API，也不额外请求 students/schedules/attendance/class records/training plans 重算数据。

### 4. ADM16/ADM17 TARGET 安全边界

- 新回归逐一覆盖 `super_admin/company_admin/store_manager/trainer/student` 直接挂载 ADM16 与 ADM17。
- 三管理角色仍看到明确目标态；trainer/student 也不能借 direct mount 触发底层能力。
- 两页所有 `input/select/button` 均 disabled；`users/students/dashboard/schedules/attendance/classRecords/trainingPlans` 全部零请求。
- 未连接 `/api/users/?role=trainer`，未展示模拟训练师身份、主门店、负责学员或跨门店聚合；maturity 保持 TARGET。

### 5. 最终验证

- 专项：`npm.cmd test -- --run tests/admin-dashboard-targets-flow.test.ts --reporter=dot --silent=passed-only` → **1 file / 30 tests passed**。
- 相关：专项 + dashboard API + admin workspaces + router auth + alerts store/flow/API → **7 files / 90 tests passed**。
- 全量：`npm.cmd test -- --run --reporter=dot --silent=passed-only` → **59 files / 824 tests passed**。
- 类型：`npm.cmd run typecheck` → 通过。
- 生产构建：`npm.cmd run build` → 通过，Vite 6.4.3，**692 modules transformed**。

### 6. 遗留与人工项

- 未修改任何 maturity、pageRegistry、`docs/domain/**`、后端/OpenAPI 或其它页面。
- 未操作现有 company_admin 浏览器会话。375×812 company_admin/store_manager 的有数据指标、长趋势、分区异常/空态、日期触控与无横向滚动，以及 ADM16/17 目标态视觉，仍按任务第 18 条等待具备相应真实会话后人工补证；本轮未切号、未输入凭据、未以空态冒充主链。

## 总控第二轮独立审查（2026-08-28）

第一次实现暂不封存，确认两项定向缺口：

1. **P0 — A→B→A 同 key 请求复用会丢失最新意图。** 当前 `flights` 只按日期 key 保存 Promise，而 UI generation 只在真正新建请求时递增。A 在途后请求 B，再切回 A 时，第三次 `load(A)` 直接返回最早 A Promise，不把 UI generation 切回 A；最早 A 仍因 generation 旧于 B 无法提交。即使 A 最后成功，页面仍停留 B，与最后一次用户选择不一致。需要像已封存 S02 一样把“网络请求去重”和“UI 意图 generation”分离：A→B→A 只允许两次底层请求，但最后意图 A 必须能消费共享 A 结果；A/B 的 success/error/finally 只能按最新 UI identity 提交/解锁。
2. **P1 — 服务端确认统计区间未显示。** parser 已验证并保存 `data.period`，但模板从不渲染。默认输入为空时用户无法知道后端实际按上海本月哪一天到哪一天统计，也不满足管理工作台“数据范围”信息层级。需显示“统计区间：start 至 end”，只能来自已验证的 `data.period`，不得从当前可编辑输入或本地推测。

请仅补这两条真实组件 RED→GREEN，保持第一次整改其它边界；不改后端/OpenAPI、maturity/pageRegistry/docs/domain、ADM16/17 生产能力或其它页面。修复后重跑专项、相关、全量、typecheck、build并写回第二次整改交接。

## 前端第二轮整改交接（2026-08-28）

### 1. A→B→A 网络去重与 UI 意图分离

- 在 `frontend/src/components/admin/AdminDashboardWorkspace.vue` 中将 `flights` 收窄为纯网络 Promise 缓存；每次 `load`（包括命中同 key 在途请求）都会建立新的 UI intent generation。
- A→B→A 时 A 仍只创建一个网络请求、B 只创建一个网络请求；最后一次 A 会独立等待并消费共享的 A 响应。较早 A 与 B 的 success/error/finally 均因 intent generation 不匹配而不能提交页面事实、错误或提前解除当前 loading/refreshing 锁。
- RED：新增真实组件竞态回归后，B 响应错误地进入 DOM，专项 **1 failed / 30 skipped**。
- GREEN：B 先完成时页面不提交 B 且继续保持控件锁；共享 A 完成后显示 A 的课程量、排除 B，并由最终 A intent 解锁；底层请求严格为 2 次。

### 2. 服务端确认统计区间

- ADM01 数据主体顶部新增 `data-testid="management-confirmed-period"`，显示 `统计区间：{data.period.start_date} 至 {data.period.end_date}`。
- 该内容只在 runtime parser 已成功产生 `data` 后渲染，唯一数据源为 `data.period`；没有读取空白筛选输入，也没有用本地上海日期自行拼装展示事实。
- RED：默认筛选输入均为空且 dashboard 成功时，真实组件找不到服务端确认区间，专项 **1 failed / 31 skipped**。
- GREEN：输入仍保持空白，页面准确显示已验证响应区间 `2026-08-01 至 2026-08-28`。

### 3. 最终验证

- 专项：`tests/admin-dashboard-targets-flow.test.ts` → **1 file / 32 tests passed**。
- 相关：专项 + dashboard API + admin workspaces + router auth + alerts store/flow/API → **7 files / 92 tests passed**。
- 全量：`npm.cmd test -- --run --reporter=dot --silent=passed-only` → **59 files / 826 tests passed**。
- 类型：`npm.cmd run typecheck` → 通过。
- 生产构建：`npm.cmd run build` → 通过，Vite 6.4.3，**692 modules transformed**。

### 4. 边界确认

- 本轮仅修改 ADM01 组件、ADM01 专项测试与本任务记录；未改变第一次整改的 parser、错误、提醒、ADM16/17 TARGET 安全边界。
- 未修改后端/OpenAPI、maturity、pageRegistry、`docs/domain/**` 或其它页面；未操作浏览器账号。375×812 的 company_admin/store_manager 有数据视觉证据仍按原人工项待补。

## 总控最终独立复验与封存（2026-08-28）

- 已独立复核第二轮两个缺口：A→B→A 相同 key 的最后一次 UI 意图会消费共享 A 结果，旧 A/B 响应不能覆盖或提前解锁；页面只从通过 runtime parser 的 `data.period` 展示服务端确认统计区间。
- ADM01 继续保持 LIVE；ADM16/ADM17 继续保持 TARGET，页面明确未开放、动作禁用且相关 API 零调用。
- 独立相关回归：**7 files / 92 tests passed**。
- 独立全量回归：**59 files / 826 tests passed**。
- `npm.cmd run typecheck`：通过。
- `npm.cmd run build`：通过；Vite 6.4.3，**692 modules transformed**。
- 自动化与逻辑审查无遗留 P0/P1。company_admin/store_manager 375×812 真实有数据视觉仍为人工浏览器补证，不影响本任务逻辑封存。
