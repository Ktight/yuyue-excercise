# 19 教练个人教学数据

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 流程：`F-TRAINER-07`
- 页面：T20 个人教学数据（`/trainer/data`）
- 主链：训练师进入个人教学数据 -> 默认本人本月区间 -> 可选择不超过 366 天且结束不晚于上海今天的区间 -> 服务端按本人身份聚合授课、服务学员、平均评分、评分周趋势与当前负责学员正式出勤 -> 页面只读展示
- 当前基线：T20=`LIVE-V2`

## 权威上下文

- `docs/frontend/phase-2-5-backend-contract.md`
- `docs/frontend/page-component-map.md`
- `openapi/backend-v2.json` 的 `GET /api/dashboard/`、`TrainerDashboard`
- `.scratch/mobile-ui-definition/pages.md`
- `.scratch/mobile-ui-definition/interaction-flows.md`
- `backend/application/queries/v2_analytics.py`
- `backend/interfaces/api/v2/analytics_views.py`
- `backend/tests/test_v2_dashboard_alert_api.py`
- `frontend/src/api/modules/dashboard.ts`
- `frontend/src/views/trainer/TrainerInsights.vue`
- `frontend/src/views/trainer/TrainerHome.vue`

## 总控逻辑验收清单

1. T20 mount/load/区间提交必须有函数级 trainer 硬门槛；super_admin/company_admin/store_manager/student 直接挂载时对 dashboard API 零请求。
2. 只调用 `GET /api/dashboard/`；无筛选时不发送空对象伪参数，有筛选时只允许 `start_date/end_date`，不得发送 company/store/trainer/student/scope/page 或 `/api/v2`。
3. 日期函数层校验真实 ISO 日期、`start<=end<=Asia/Shanghai today`、区间最多 366 个自然日；非法、重复或程序化注入零请求，字段显示稳定中文错误。
4. 区间筛选单飞并有 generation/latest-wins；快速 A→B 时旧 A 成功/失败不能覆盖 B，提交期间有 disabled/loading，后台重读保留旧成功数据并明确状态。
5. 首次 loading、后台 loading、首次错误、旧数据上的后台错误、默认空态与筛选空态分开；错误提供可恢复重试且重试使用当前区间。
6. 响应必须运行时验证 `kind==='trainer'`、`role==='trainer'`、scope 为本人 trainer 范围，不能只看 kind；异常 management/student/foreign trainer scope 零 DOM。
7. `period.start_date/end_date` 必须是合法日期并与本次请求/后端默认本月语义一致；明确筛选时响应 period 必须精确回显，旧/异常 period 不覆盖当前数据。
8. summary 必须完整验证：course_count/service_student_count/responsible_student_count 为非负整数，average_rating 为 null 或 0–5 有限数；不得把缺失/null/异常补成假 0。
9. T20 明确展示四项：区间授课、服务学员、负责学员、平均评分；`course_count` 只能叫“区间授课/课程量”，不得误称“完成课时”或“绩效”。
10. rating_trend 每行验证合法 week_start、0–5 有限 average_rating；重复 week_start、乱序或异常行不得用重复 key/危险数据进入正常 DOM，并给稳定数据异常提示。空数组显示准确空态。
11. student_attendance 每行验证正 ID、非空姓名、非负整数 attendance_total、attendance_rate 为 null 或 0–100 有限数；重复 student_id、异常行不进入正常 DOM，null 显示准确“暂无口径数据”而非假 0%。
12. 当前负责学员正式出勤由服务端返回，前端不得另查 attendance/students/class-records 重算，不得展示或筛选内部 student_id，不得把“服务学员”与“负责学员”混为一项。
13. T20 不展示 today_courses/recent_records 作为本页核心，也不派生排名、绩效、收入、提成或跨训练师比较；不得出现公司/门店范围切换器。
14. 401/403/400 date_order/future_end_date/date_range_too_large/network/5xx 使用稳定安全中文；未知 backend message/details/code、HTML、HTTP/API/OpenAPI、内部 ID 不进 DOM。
15. 响应异常或请求失败不得清掉旧成功数据并展示假空态；重试成功后错误消失，当前区间和响应 period 保持一致。
16. 真实组件专项覆盖：五角色零读；exact query；日期负例；同次双击；A→B 成功/失败乱序；kind/role/scope/period/summary 防御；趋势/出勤异常与重复；null/empty；后台失败保旧；安全错误。
17. API contract 测试证明 dashboard 路径和仅两日期 query；不得新增写请求、客户端聚合或第二数据源。
18. 375×812 真实有数据训练师会话：参考老板手机稿的层级密度，核对顶部/底部导航、指标卡、趋势、长学员列表、日期控件、空态/错误、无横向滚动；没有可接管训练师会话时必须明确人工待验，不切号、不输入凭据、不用源码/空态冒充。

## 执行边界

- 第一次仅做只读现状交接：逐条说明当前调用链、请求/响应、状态与自动化证据，按 P0/P1/P2 分类。
- 未经总控复审不得修改业务代码、测试、maturity、pageRegistry 或 `docs/domain/**`。
- 不得进入学生端 S01–S13 或其它流程。

## Comments

- 2026-08-27：F-TRAINER-06 已封存，进入 F-TRAINER-07。浏览器仍只有 company_admin 会话；T20 训练师 375×812 真实数据视觉仅人工待验。

## 前端首轮只读交接（2026-08-27）

### 结论

**当前 T20 虽已接入真实 `GET /api/dashboard/` 并冻结为 `LIVE-V2`，但不满足本任务 18 条逻辑验收。** 页面具备基础日期输入、三项指标、评分趋势、负责学员出勤、首次 loading、两类通用错误和数组空态；请求路径也没有 `/v2`，未另查 attendance/students/class-records，未展示排名、绩效、收入或公司/门店切换器。

主要风险是页面仍把 TypeScript 返回类型当作运行时事实：组件没有 trainer 函数硬门槛，默认请求发送 `{}`，只检查 `kind`，完全不验证 `role/scope/period/summary/rating_trend/student_attendance`；日期没有函数校验或 single-flight/generation；第四项“负责学员”指标缺失，null 口径使用破折号；错误、空态和后台刷新没有按任务要求分层。registry 的 `LIVE-V2` 是既有冻结事实，本轮只读核对未改 maturity。

### 当前真实调用链

1. registry 将 T20 注册为 `/trainer/data`、`roles:['trainer']`、`maturity:'live'`（`frontend/src/router/pageRegistry.ts:91`），组件懒加载映射为 `TrainerInsights.vue`（`frontend/src/router/index.ts:98`）。正常路由访问先经过全局守卫的会话恢复、工作区和 roles 判断（`router/index.ts:207-229`），非 trainer 会被送回其角色首页。
2. `TrainerInsights.vue:7-18` 初始化 `data=null/loading=true/error=''`，`onMounted(load)` 立即读取；但组件自身不导入 auth store，所以直接挂载或程序化调用 `load()` 不做角色检查。
3. `load()` 每次先设 `loading=true` 并清 error，然后调用 `dashboardApi.get({...})`（`TrainerInsights.vue:9-16`）。开始/结束输入为空时实际传入空对象 `{}`；非空时只拼 `start_date/end_date`，没有其它 scope 参数。
4. `dashboardApi.get()` 的 TypeScript 参数只声明两个日期，并调用相对路径 `dashboard/`（`frontend/src/api/modules/dashboard.ts:9`）；API client 默认 baseURL 为 `/api/`（`frontend/src/api/client.ts:30-32`），所以字面请求为 `GET /api/dashboard/`，没有 `/api/v2/`。
5. 请求成功后只执行 `value.kind==='trainer'`，然后整对象写入 `data`；失败只区分“Axios 且无 response”的网络失败和其它失败（`TrainerInsights.vue:12-15`）。模板直接读取 summary、rating_trend 和 student_attendance（`:27-28`）。
6. 后端默认周期事实为上海今天作为 end、该月 1 日作为 start，`start>end`、未来 end、跨度超过 365 天差值（即最多 366 个自然日）分别抛稳定 code（`backend/application/queries/v2_analytics.py:35-47`）；视图只允许两个 query，并映射稳定中文（`backend/interfaces/api/v2/analytics_views.py:65-91`）。训练师返回 `kind/role/scope(type=trainer, trainer_id=actor.id, company_id=actor.company_id)/period/summary/rating_trend/student_attendance/today_courses/recent_records`（`v2_analytics.py:371-421`）。

### 18 条逐项核对

1. **P0，不通过——函数级角色门槛。** 路由 meta 与全局守卫正常访问时能挡非 trainer，但 T20 的 mount/load/submit 无 `auth.user.role==='trainer'` 判断。五类非 trainer 直接挂载都会调用 dashboard；若异常响应伪装成 `kind:'trainer'` 还会进入 DOM。现有 T01 有直接挂载门槛，T20 没有（对比 `TrainerHome.vue:2-3` 与 `TrainerInsights.vue:1-18`）。
2. **P1，部分通过。** API 类型只允许 `start_date/end_date`，路径正确为 `/api/dashboard/`，页面也未构造 company/store/trainer/student/scope/page。但默认 mount 调的是 `dashboardApi.get({})`，不是无参数调用；现有测试先对 T01 的无参调用做 `toHaveBeenCalledWith()`，随后挂 T20，却没有断言 T20 的实际 `{}`（`frontend/tests/trainer-pages.test.ts:56-66`）。没有独立 dashboard API contract 测试证明字面路径和仅两 query。
3. **P0，不通过——日期硬校验。** 两个 `type=date` 只有浏览器控件层约束，没有 `max`、ISO 真日期、顺序、上海 today 或 366 日函数校验；`load()` 可被程序化写入任意字符串，非法、重复提交均会发请求。当前也允许只填一端，后端会采用其冻结默认值，但页面不说明该语义（`TrainerInsights.vue:9-12,23`）。
4. **P0，不通过——并发与 latest-wins。** 无 busy 硬短路、按钮 disabled、generation 或请求 identity。快速 A→B、双击、旧成功/旧失败均可能后到覆盖当前 data/error/loading；任意请求 finally 都能提前结束另一请求的 loading（`:9-16,23`）。
5. **P1，不通过——状态分层。** 首次 loading 存在；刷新时不会主动清旧 data，故旧数据偶然保留并与 spinner 同时显示。但没有明确后台刷新文案、首次/后台错误区分、默认/筛选空态区分、错误旁重试动作，重试也未固定为当前已提交区间。筛选过程中输入仍可改变和重复提交（`:23-29`）。
6. **P0，不通过——角色与 scope 纵深。** 只验证 `kind`；不验证 `role==='trainer'`，也不验证 `scope.type==='trainer'`、`trainer_id===auth.user.id`、`company_id===auth.user.company_id`。API 类型甚至把 `role` 写成任意 string、`scope` 写成 unknown（`dashboard.ts:6`）。management/student/foreign trainer 结构若携带 trainer kind 可污染页面。
7. **P0，不通过——period。** 页面既不运行时验证合法日期，也不校验显式筛选精确回显；默认请求也不核对“上海本月 1 日至今天”。period 完全不展示、不参与请求 identity，旧/异常 period 可与当前输入并存（`TrainerInsights.vue:7-28`）。
8. **P0，不通过——summary。** 类型声明了四项和数值范围意图，但无运行时验证。负数、小数、NaN、Infinity、缺字段、字符串或越界 average_rating 会被模板直接渲染；异常/null 可能被 Vue 显示为空或假正常。没有“异常数据”稳定状态（`dashboard.ts:6`、`TrainerInsights.vue:27`）。
9. **P1，部分通过。** `course_count` 正确命名“区间授课”，未称完成课时或绩效；服务学员和平均评分存在。但 `responsible_student_count` 未展示，要求的四项只有三项。页面描述正确声明“不作为绩效排名”（`:22,27`）。
10. **P0，不通过——趋势纵深。** 直接遍历响应，未验证 `week_start`、0–5 有限评分、顺序或重复 week；重复值会使用重复 key，异常日期/评分进入正常 DOM。空数组文案“该区间暂无评分”成立，但异常行没有隔离或稳定警告（`:28`）。
11. **P0，不通过——出勤纵深。** 直接遍历，未验证正 student_id、非空姓名、非负整数 total、rate 为 null 或 0–100 有限数，也不处理重复 student_id；异常值进入正常 DOM并产生重复 key。null 当前显示 `—`，不符合冻结文案“暂无口径数据”（`:28`）。
12. **通过。** 本页只消费 dashboard 的 `student_attendance`，没有调用 attendance/students/class-records 重算；student_id 仅作为 Vue key，不显示或提供筛选。服务学员与负责学员没有被合并成同一个字段，但负责学员指标当前直接缺失，因此仍受第 9 项 P1 缺口影响。
13. **通过。** T20 不渲染响应中的 today_courses/recent_records，也不派生排名、绩效、收入、提成或跨训练师比较；没有公司/门店范围切换器。页面只展示个人 summary、趋势和负责学员出勤（`:22-28`）。
14. **P1，部分通过。** 未直接显示 backend message/details/code/HTML、HTTP/API/OpenAPI 或内部 ID，网络文案也是固定中文。但所有有 response 的 400/401/403/5xx/异常对象都被误归为“教学数据加载失败，请检查日期”，没有识别 date_order/future_end_date/date_range_too_large，也没有权限和服务失败的稳定分层（`:13-15`）。401 的刷新/跳登录依赖全局 client，不是本页测试覆盖。
15. **P0/P1，不通过。** 请求失败不会主动清旧 data，这一点可保留旧成功事实；但没有 generation，旧失败可覆盖新成功，旧成功也可清掉当前错误。页面不验证 response period 与当前请求，重试成功后也不能证明区间一致。首次失败时 data 为 null，不会展示假指标，但缺明确失败空态和可靠重试（`:9-16`）。
16. **P0，自动化严重不足。** 现有唯一 T20 组件 smoke 是 `trainer page inventory and live student scope > T01 and T20 render the server-scoped trainer dashboard without client scope overrides`（`trainer-pages.test.ts:56-66`）：只断言正常 fixture 的区间授课、服务学员、非“已完成授课/排行榜”文案。fixture 的 `scope:{}` 本身无法证明本人范围（`:47`）；测试未给 T20 安装 Pinia，反而说明组件不依赖 auth。五角色、exact query、日期、双击、乱序、response 防御、重复、null、后台错误和安全错误全部缺失。
17. **P1，不通过——API contract 自动化。** `dashboard.ts:9` 的源码路径和参数类型正确，但 `frontend/tests` 没有 dashboard 专用 API test；现有 mock 将模块整体替换，不能证明 Axios 实际 URL/params，也没有类型负例证明 company/store/trainer/student/scope/page 被禁止。当前页面确实没有写请求或第二数据源。
18. **P2，人工待验。** `TrainerLayout.vue:18-26` 有固定底部导航且“数据”指向 T20；`TrainerPageScaffold.vue:18-19` 有 `overflow-x:hidden`、680px 以下单列 metric/split/row 样式，源码层具备移动收口意图。但浏览器仍只有 company_admin，会话不能证明 T20。未登出、未切号、未输入凭据，也未用空态或源码冒充。375×812 真实有数据时的顶部/底部、四指标、趋势、长名单、日期控件、错误/空态和无横向滚动全部明确人工待验。

### 权威后端与前端边界证据

- OpenAPI 只声明 `GET /api/dashboard/` 和可选 `start_date/end_date`（`openapi/backend-v2.json:3356-3375`）；`TrainerDashboard` 要求全部九个顶层字段且 additionalProperties=false（`:10546-10598`），但前端没有运行时解析器。
- 后端 query 的训练师范围固定使用 `trainer_id=actor.id`，负责学员来自 `_scope_students(actor)` 中 active 学员；正式出勤只统计 completed schedule，并由服务端汇总四状态和 rate（`backend/application/queries/v2_analytics.py:344-368,371-421`）。
- 后端测试 `test_dashboard_returns_role_specific_scoped_metrics_and_strict_periods` 覆盖三类 dashboard、scope 基础事实、训练师 summary/attendance，以及 future/重复/未知 query 拒绝（`backend/tests/test_v2_dashboard_alert_api.py:55-110`）。它是后端合同证据，不是 T20 前端防御证据。

### 现有自动化与独立运行

本轮仅运行现有 T20 定向 smoke：

```text
cd D:\newyoga\frontend
npm.cmd test -- --run tests/trainer-pages.test.ts -t "T01 and T20" --reporter=dot
```

结果：**1 file / 1 test passed，5 skipped**。运行出现现有测试未注册 Vant `van-loading` 的 Vue warning，无失败。该用例只证明正常 fixture 的基础渲染和部分产品文案，不抵消上述 P0/P1 缺口。本轮为只读交接，未运行全量、typecheck 或 build，也未修改任何业务代码、测试或成熟度。

### 缺口分级与成熟度判断

- **P0：** T20 mount/load/submit trainer 函数硬门槛和五角色零读；合法 role + 本人 trainer/company scope；period/summary/trend/attendance 全量运行时解析；异常响应零正常 DOM。
- **P0：** 上海日期硬校验、区间边界、双层防重、request identity/generation/latest-wins；响应 period 必须与当前请求/default identity 一致；趋势/出勤重复与异常隔离。
- **P1：** 默认无参调用、第四项负责学员指标、null 明确口径、首次/后台/默认空/筛选空/错误/重试分层；稳定错误码安全映射；保留旧事实时明确后台状态。
- **P1：** 新增真实 dashboard API contract 与 T20 组件专项，覆盖任务第 16、17 项全部矩阵，不能继续用 T01 的无参断言替代 T20 exact query。
- **P2：** 375×812 真实有数据训练师视觉、长列表和无横向滚动人工验收。
- **成熟度：** T20 当前 registry/docs 仍为 `LIVE-V2`，本轮严格未修改；但按本次 18 条逻辑审查，当前实现不能视为通过，应由总控决定定向整改后再独立复验。

## 总控第一次审查（2026-08-27）

结论：**不通过，只整改 F-TRAINER-07/T20。** 首轮交接的 P0/P1 判断成立，现有 `1 passed / 5 skipped` smoke 不足以证明本人范围、日期、并发和异常响应安全。按本任务 18 条全部收口，不得进入学生端或修改 T20 maturity、pageRegistry、`docs/domain/**`。

整改重点：

1. 组件函数级 trainer 门槛，五角色直接挂载零 dashboard 请求；保留路由守卫但不能只依赖守卫。
2. 默认无参 `dashboardApi.get()`；显式区间 exact 两日期。函数层 ISO/上海 today/顺序/366 天校验、single-flight、generation/latest-wins，后台刷新保旧事实和明确状态。
3. 建立 dashboard runtime parser：kind/role/本人 trainer+company scope、period、四项 summary、趋势、负责学员出勤。异常或 foreign scope 零正常 DOM；重复/异常行隔离并显示稳定警告，不泄漏内部 ID/HTML/code。
4. 明确展示“负责学员”第四指标；平均评分 null 与出勤率 null 使用准确口径文案；默认/筛选空态、首次/后台错误和当前区间重试分层。
5. 只映射安全稳定错误；未知 message/details/code 不进 DOM。继续禁止客户端另查数据、范围切换、排名/绩效/收入派生。
6. TDD 新增 dashboard API contract 与 T20 真实组件专项，覆盖第 16、17 项矩阵；保存 RED，再跑专项、相关、全量、typecheck、build并写回精确数字。

375×812 仍只有在可接管真实有数据训练师会话时补证；现有 company_admin 会话不得切号或输入凭据。完成后交回总控并停止。

## 前端第一次整改交接（2026-08-27）

### 结论与边界

已只整改 F-TRAINER-07/T20，并完成 dashboard API 合同与真实组件专项。未修改 T20 maturity、pageRegistry、`docs/domain/**`，未进入学生端，也未新增客户端聚合、第二数据源、范围切换或写请求。

### 18 条整改结果

1. `TrainerInsights.vue` 现在以 auth store 建立函数级 `isTrainer` 门槛；mount、默认读取、区间提交、retry 和直接 `load()` 均先核对 trainer。组件专项覆盖五角色矩阵：trainer 正常读取，super_admin/company_admin/store_manager/student 对 dashboard 零请求并只显示稳定拒绝态。
2. `dashboard.ts` 导出只含 `start_date/end_date` 的 `DashboardParams`。无筛选走 `dashboardApi.get()` 并使底层精确调用 `apiClient.get('dashboard/')`；显式筛选只走两个完整日期和 `{params}`，仍由 `/api/` baseURL 形成 `/api/dashboard/`，无 `/v2`。
3. 新增 `trainerDashboardFlow.ts` 的真实 ISO 日期、上海 today、顺序和 inclusive 366 日校验；T20 只接受“两个都空”默认请求或“两个都完整”显式区间。非法日期、单端、逆序、未来、367 日和带额外 key 的程序化注入均零请求并显示固定字段中文。
4. T20 用 request identity set 对同区间 single-flight，用 generation 对不同区间 latest-wins；快速 A→B 后，旧 A 成功或失败均不能覆盖 B。首次读取与后台读取分开，后台过程保留旧成功事实、显示刷新状态并禁用日期控件和提交按钮。
5. 首次 loading、后台 refreshing、首次 error、旧数据上的 background error、默认空态“本月暂无教学数据”和筛选空态“所选区间暂无教学数据”已经分开。错误旁提供“重试当前区间”，并使用最后一次请求的冻结日期参数。
6. runtime parser 同时校验 `kind/role`，以及 `scope.type==='trainer'`、`trainer_id===auth.user.id`、`company_id===auth.user.company_id`；actor 本身也必须是有效 trainer/company 身份。management/student/foreign trainer/跨公司响应均不进入正常 DOM。
7. period 必须是合法日期并精确等于请求 identity；默认身份严格等于上海本月 1 日至今天，显式区间严格回显两请求日期。旧或异常 period 不覆盖当前成功数据；页面明确显示服务端统计区间。
8. summary 四项运行时完整校验：三个 count 必须非负整数，average_rating 只能是 null 或 0–5 有限数；负数、缺失、Infinity 和越界对象拒绝，不补假 0。
9. 页面指标补齐“区间授课、服务学员、负责学员、平均评分”四项；仍使用“区间授课”而非完成课时/绩效。average_rating null 明确显示“暂无口径数据”。
10. rating_trend 逐行验证真实周一日期和 0–5 有限平均值；重复、倒序、非周一或异常行逐项隐藏，合法行保留，并显示“部分评分趋势数据异常，已隐藏”。空数组仍显示准确无评分空态。
11. student_attendance 逐行验证正 ID、非空姓名、非负整数总数及 null/0–100 有限 rate；重复或异常行隔离，合法行保留并显示稳定 warning。内部 student_id 只作不重复 key，不进入 DOM；null 显示“暂无口径数据”。
12. T20 仍只消费 dashboard 响应；未导入或调用 attendance/students/class-records。服务学员和负责学员保持两个独立服务端指标，无内部 ID 筛选。
13. 页面仍不展示 today_courses/recent_records，不产生排名、绩效、收入、提成或跨训练师比较，也没有公司/门店/训练师范围选择器。
14. `safeDashboardError()` 固定映射 401、403、date_order、future_end_date、date_range_too_large、network、5xx 和安全 fallback。unknown message/details/code/HTML、HTTP/API/OpenAPI、scope/student 内部 ID 均不插入 DOM。
15. 背景解析异常或请求失败只更新当前 generation 的稳定错误，不清旧成功 data；重试成功后错误消失并用响应 period 替换为同一请求区间。A/B 乱序不能改变该事实。
16. 新增 `frontend/tests/trainer-insights-flow.test.ts`，共 15 项真实组件回归，覆盖角色矩阵、默认与显式 query、日期负例/注入、同次双击、A→B 成功/失败乱序、按钮状态、kind/role/scope/period/summary 防御、趋势/出勤重复异常、null/default/filter empty、后台保留/retry 与安全错误。
17. 新增 `frontend/tests/dashboard-api.test.ts` 两项 API contract：精确相对路径、默认无第二参数、显式仅两日期 params，以及 TypeScript 对 trainer_id 等 scope override 的负例。未增加任何 dashboard 写方法。
18. 现有浏览器仍只有 company_admin，会话不能证明 T20；未登出、切号或输入凭据。375×812 训练师真实有数据的顶部/底部导航、四指标、趋势、长名单、日期控件、错误/空态和横向滚动继续明确人工待验。

### 修改文件

- `frontend/src/api/modules/dashboard.ts`
- `frontend/src/views/trainer/TrainerInsights.vue`
- `frontend/src/views/trainer/trainerDashboardFlow.ts`（新增 runtime/date/error 边界）
- `frontend/tests/dashboard-api.test.ts`（新增）
- `frontend/tests/trainer-insights-flow.test.ts`（新增）
- `frontend/tests/trainer-pages.test.ts`（旧 T20 smoke fixture 补真实 trainer scope）
- 本任务文件

### TDD 红绿证据

- API RED：首次 `tests/dashboard-api.test.ts` 为 **1 failed / 1 passed**；失败精确证明默认调用仍发送 `{params:undefined}`。
- API GREEN：最小修复后 **1 file / 2 tests passed**。
- T20 首批组件 RED：角色门槛与四指标/period 两项均失败，即 **1 file / 2 failed**；分别证明 super_admin 直接挂载仍发请求，以及页面缺服务端 period/负责学员。
- 扩展矩阵中一次运行是 **2 failed / 14 passed**：两处失败分别由测试把“恰好 366 天”误写成超限、以及未等待 Vue nextTick 读取刷新态造成；纠正独立期望/调度后全绿，未为其篡改产品边界。
- 最终专项：`dashboard-api.test.ts + trainer-insights-flow.test.ts` → **2 files / 17 tests passed**。

### 完整验证

- 相关回归（dashboard API、T20、trainer pages、router、student dashboard consumers、admin workspaces、production copy）：**7 files / 111 tests passed**。仅有既有 Vant stub 与局部 Router warning，无失败。
- 全量：`npm.cmd test -- --run --reporter=dot --silent=passed-only` → **50 files / 593 tests passed**。
- 类型：`npm.cmd run typecheck` → passed。
- 构建：`npm.cmd run build` → passed，Vite 6.4.3，**675 modules transformed**。
- 全量中的既有远未来私有媒体 fixture 仍触发 Node `TimeoutOverflowWarning`，不影响 593/593，和本轮 T20 无关。

### 遗留

仅剩第 18 项 375×812 真实有数据训练师会话人工验收。等待总控独立复验；本轮没有变更 maturity。

## 总控第二次审查（2026-08-27）

第一次整改的权限、日期、并发、本人 scope、period、summary、exact query 和安全错误已通过源码复核；专项独立重跑 **2 files / 17 tests passed**。尚有两处状态语义需定向补齐：

1. **异常分区不能同时冒充空数据。** 当前 `empty` 只看归一后的 summary/trend/attendance，不看 `warnings`；若 summary 为零且所有 raw trend/attendance 行均异常被隐藏，会同时显示“本月/所选区间暂无教学数据”。各分区也会在全部行异常时同时显示“部分数据异常”和“暂无评分/暂无正式出勤统计”。这把“收到但无法确认”误报为“没有数据”。为 dashboard view 增加明确的分区异常事实；存在 warning 时不得显示全局真实空态，相应异常分区显示“数据无法确认/异常项已隐藏”，只有 raw 数组确实为空且无异常时才显示“暂无”。补默认与筛选两种全异常响应的真实组件回归。
2. **本地字段校验错误不应提供错误的请求重试。** `applyRange()` 的本地日期失败也写入共用 `error`，模板始终显示“重试当前区间”；但 `retry()` 使用 `lastAttempt`，实际上会重跑上一次成功/default 区间，而不是当前非法输入。区分 field/local validation 与 request/parse error：本地错误只提示修正字段、不得显示请求重试按钮、点击或函数路径零请求；网络/HTTP/解析错误继续按冻结的 lastAttempt 重试。补回归证明两种状态不会串线。

只允许修改 T20/runtime helper/专项测试与 task19；不得改 maturity/pageRegistry/docs/domain，不得进入学生端。完成后跑专项、相关、全量、typecheck、build并交回。

## 前端第二次整改交接（2026-08-27）

### 结论与边界

已只完成总控第二次审查点名的两项 T20 状态语义整改。修改范围限定为 `TrainerInsights.vue`、`trainerDashboardFlow.ts`、T20 专项测试及本任务记录；未修改 maturity、pageRegistry、`docs/domain/**`，未进入学生端。

### 两项整改结果

1. runtime view 现在分别携带 `rating_trend_status` 与 `student_attendance_status`，稳定区分 `ready / partial / invalid / empty`。状态由原始数组是否为空、是否出现异常行及是否仍有合法行共同产生，不能再仅凭归一后数组为空推断“没有数据”。
2. 全局真实空态额外要求响应不存在任何 warning。summary 全零但趋势或出勤收到全异常数据时，不再显示“本月暂无教学数据”或“所选区间暂无教学数据”；相应分区改为“数据无法确认，异常项已隐藏”。只有原始数组确实为空且没有异常时，才保留原来的“暂无评分数据/暂无正式出勤统计”。专项覆盖默认区间与显式筛选区间两类全异常响应。
3. T20 新增独立 `localError`，与网络、HTTP、解析产生的请求错误彻底分开。本地日期校验失败只提示修正字段，不显示“重试当前区间”；函数直接调用 `retry()` 也会硬短路并保持零请求。
4. 合法请求开始会清除旧本地错误；请求或解析失败仍保留冻结的 `lastAttempt`，继续显示请求重试入口并精确重试上次请求身份。专项证明本地错误与请求错误不会互相串线。

### 修改文件

- `frontend/src/views/trainer/TrainerInsights.vue`
- `frontend/src/views/trainer/trainerDashboardFlow.ts`
- `frontend/tests/trainer-insights-flow.test.ts`
- 本任务文件

### TDD 与验证证据

- 第二轮 RED：新增三项真实组件回归首次运行 **1 file / 3 failed / 15 skipped**，分别稳定复现默认全异常、筛选全异常仍冒充空态，以及本地错误错误显示重试入口。
- 第二轮新增用例 GREEN：`trainer-insights-flow.test.ts -t "all-invalid|local date errors"` → **1 file / 3 passed / 15 skipped**。
- T20 + dashboard API 专项：**2 files / 20 tests passed**。
- 相关回归（dashboard API、T20、trainer pages、router、student pages、admin workspaces、production copy）：**7 files / 114 tests passed**。
- 全量：`npm.cmd test -- --run --reporter=dot --silent=passed-only` → **50 files / 596 tests passed**。
- 类型：`npm.cmd run typecheck` → passed。
- 构建：`npm.cmd run build` → passed，Vite 6.4.3，**675 modules transformed**。
- 相关测试仍只有既有 Vant/Router warning；全量仍有远未来私有媒体 fixture 引起的 Node `TimeoutOverflowWarning`，均无失败且与 T20 无关。

### 遗留

仅保留 375×812 真实有数据训练师会话的人工视觉验收。当前浏览器会话仍为 company_admin，本轮未登出、切号或输入凭据。任务现交回总控独立复验。

## 总控最终独立复验与封存（2026-08-27）

第二轮两项状态语义已通过源码与真实组件独立复验：趋势/出勤均保留 `ready / partial / invalid / empty` 权威事实，异常分区不再冒充真实空态；本地日期错误与请求/解析错误已经隔离，本地错误无重试入口且函数直调重试也保持零请求，请求错误仍按冻结的 `lastAttempt` 重试。

独立验证：

- T20 + dashboard API 专项：**2 files / 20 tests passed**。
- 相关回归：**7 files / 114 tests passed**。
- 全量：**50 files / 596 tests passed**。
- `npm.cmd run typecheck`：通过。
- `npm.cmd run build`：通过，Vite 6.4.3，**675 modules transformed**。

既有 Vant/Router warning 与远未来私有媒体 fixture 的 `TimeoutOverflowWarning` 均未造成失败，与本任务无关。F-TRAINER-07/T20 逻辑审查封存为 resolved；375×812 真实有数据训练师视觉证据仍按既定安全边界留作人工补证，不作为逻辑封存阻断。
