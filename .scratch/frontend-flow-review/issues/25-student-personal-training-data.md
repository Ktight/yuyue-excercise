# 25 学员个人训练数据

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 页面：S12 `/student/data`
- 能力：按日期区间读取本人 student dashboard，展示完成课次、正式出勤、平均评分与评分周趋势；同周期体测作为独立只读辅助分区
- 当前基线：S12=`LIVE-V2`
- 不在本任务：S13 会员权益、G05 资料编辑、训练师 T20、S01 首页、修改成熟度或领域文档

## 权威输入

- `.scratch/mobile-ui-definition/pages.md:249`
- `.scratch/mobile-ui-definition/backend-ui-input.md:130`
- `docs/frontend/page-component-map.md:56,97`
- `docs/frontend/phase-2-5-backend-contract.md` 的 dashboard、统计口径、分页与体测只读规则
- `openapi/backend-v2.json` 的 `/api/dashboard/`、StudentDashboard、students/assessments 合同
- 已封存 task19 的日期/竞态/统计防御词汇、task20 的 student dashboard scope 事实、task24 的本人 profile/assessment parser；不得直接用旧页面通过替代 S12 组件复验

## 冻结验收要求

1. mount/load/query/retry 所有函数有 student 硬门槛；其余四角色直挂/直调零 dashboard/profile/assessment 请求。
2. S12 dashboard 只发送 `GET /api/dashboard/?start_date=&end_date=` 两个完整日期参数，不传 student/company/trainer/store scope，不另查 attendance/class-record 聚合。
3. 默认范围按 Asia/Shanghai 今天向前 89 天（含首尾共 90 个自然日），不使用 UTC `toISOString()` 造成跨日；页面显示服务端确认的统计区间。
4. 函数层仅接受两个都完整的真实 ISO 日期，`start<=end<=上海今天` 且最多 366 个自然日；空单端、2月30日、逆序、未来、367日、程序化附加字段均零请求并给字段级安全提示。
5. 同区间 hard single-flight，不同区间 generation/latest-wins；A→B 后 A 的成功、失败、finally 不覆盖 B。查询期间锁日期输入和按钮。
6. dashboard runtime 验证 `kind=student`、`role=student`、scope.type/student_id/company_id、period 精确回显当前冻结请求；账号 id 不等于 StudentProfile id，只验证后端本人 scope + company/结构，不误比较两者。
7. summary 验证 completed_record_count、nullable average_rating、present/late/absent/leave/total、总和与 attendance_rate 的 null/0.1 四舍五入口径；异常 summary 不进入 DOM。
8. rating_trend 验证真实周一、0–5 finite、严格升序和去重；合法/异常混合逐项隔离，分区具有 ready/partial/invalid/empty 明确事实，全异常不得显示真实空态。
9. dashboard 的 next_booking 与 active_plan 虽不在 S12 主展示，也要完成结构/公司范围可推导事实防御或在安全 view 中明确丢弃；不得让异常附属字段拖垮已确认统计主分区。
10. 体测辅助区先解析唯一 active 本人 StudentProfile（account id/company/status），再用 profile id 完整消费 assessments 分页；不把账号 id 当 profile id，不传 scope override。
11. 体测复用 task24 的完整 runtime parser并按日期区间过滤、稳定倒序、重复/异常隔离；只展示安全摘要并链接 S09，不展示内部 id、媒体 reference 或写操作。
12. dashboard 与体测分区独立加载/错误/重试；体测/profile 辅助失败不得抹掉已成功 dashboard，dashboard 失败也不得把旧合法体测误称为本期为空。
13. 首次 loading、后台 refreshing、request error、local field error、partial/invalid/empty 分层；后台失败或非空全异常保留旧合法事实，权威 `[]` 才收敛体测真实空。
14. 页面只消费后端派生统计，不从 assessments、当前 records 或 Booking 客户端重算完成课次/出勤率/平均评分；不展示排名、绩效、收入或范围切换器。
15. 400 稳定日期码、403、404、network、5xx/解析错误使用白名单安全中文；动态 message/code/details/HTML、HTTP/API/OpenAPI/V1/V2/S12 不进入 DOM。
16. null 口径明确显示“未记录/暂无评分/暂无正式出勤”，不得用破折号含混或补假 0；筛选真实空与默认真实空使用准确文案。
17. 自动化覆盖五角色、exact query、上海默认、日期负例、single-flight/latest-wins、kind/role/scope/period/summary、趋势 partial/invalid/empty、dashboard/assessment 分区失败、后台保留/权威空、安全错误与零额外 API。
18. 375×812 有数据 student 人工验收：顶部/底栏、三指标、长趋势、四类出勤、体测摘要、日期控件/键盘/触控、partial/error/empty、无横向滚动。无可接管 student 会话时明确人工待验，不切号、不输入凭据、不用空态冒充。

## 执行边界

先只读交接当前真实逻辑、后端合同、已有测试与 P0/P1/P2；禁止修改业务代码/测试/maturity/pageRegistry/docs/domain，禁止进入 S13/G05。完成只读交接后停止等待总控。

## 前端首轮只读交接（2026-08-28）

### 结论

**S12 已接入真实 `GET /api/dashboard/`、本人学员列表与本人嵌套体测列表，registry/docs 既有成熟度为 `LIVE-V2`；但当前实现不满足本任务 18 条冻结验收，逻辑审查结论为不通过。** 页面只有一个串行 `load()`、一个 `loading` 和一个 `error`，把 TypeScript 类型直接当作运行时事实。除 `dashboard.kind==='student'` 外没有角色、scope、period、summary、趋势或体测纵深校验，也没有函数单飞、generation/latest-wins 或独立辅助分区。

用户点名的两项均为真实缺口：

- `TrainingInsights.vue:10-12` 使用本地 `Date` 做减日、再用 UTC `toISOString()` 截日期。在上海 `2026-08-28 00:30 +08:00`，实际生成 end=`2026-08-27`、start=`2026-05-30`，而冻结 90 日范围应为 `2026-05-31` 至 `2026-08-28`，存在确定跨日偏差。
- dashboard 成功后才串行读取 profile/assessments（`:16`）。profile 失败被 `useCurrentStudent()` 内部吞掉并返回 `undefined`，S12 随即把 assessments 设为 `[]`，误显示“当前周期无身体评估”；assessment 失败则落入外层 catch，显示整页级“个人训练数据加载失败”，虽然 dashboard `data` 已写入而仍继续渲染。两种情况都没有独立错误/重试，无法表达 dashboard 已成功、辅助分区失败。

本轮只读核对未修改业务代码、测试、maturity、pageRegistry 或 `docs/domain/**`，也未进入 S13/G05。

### 当前真实调用链与合同

1. `pageRegistry.ts:106` 注册 S12 `/student/data`、`roles:['student']`、`maturity:'live'`；`router/index.ts:110` 懒加载 `views/student/TrainingInsights.vue`。正常导航经过守卫的会话恢复、工作区和 role 检查（`router/index.ts:207-237`），非 student 会回其角色首页，但组件函数自身不导入 auth store。
2. 模块初始化立即计算 `today/start`，以 `start.setDate(today.getDate()-89)` 形成意图上的 90 个自然日，再由 `toISOString().slice(0,10)` 写入 range（`TrainingInsights.vue:10-12`）；`onMounted(load)` 自动查询（`:17`）。
3. `load()` 只做字符串 `end_date < start_date`；随后每次调用 `dashboardApi.get({...range})`，成功仅判断 `kind`，立刻把原始对象写入 `data`（`:16`）。API wrapper 只声明两个日期字段并调用 `dashboard/`（`api/modules/dashboard.ts:9-10`）；baseURL 为 `/api/`，真实字面路径是 `GET /api/dashboard/`，没有 `/v2`，页面不提交 student/company/trainer/store scope。
4. dashboard 成功后调用 `useCurrentStudent().loadCurrentStudent()`。该 helper 调 `studentsApi.getList()` 并只验证数量恰好为 1，不验证 account/company/status（`components/student/useCurrentStudent.ts:10-21`）。`visible_students()` 的后端 student 分支确实限定 `account_id=actor.id`（`backend/application/queries/v2_students.py:65-67`），但前端响应防御仍缺失。
5. profile 存在时调用 `assessmentsApi.getList(student.id)`。wrapper 通过 `getAllPages()` 完整消费分页，后续仅用 page 参数（`members.ts:118-120`、`pagination.ts:10-22`）；嵌套端点为 `/api/students/{student_id}/assessments/`，后端先按 `visible_students(actor)` 授权并按 `-assess_date,-id` 返回（`assessment_views.py:19-42`、`v2_students.py:78-83`）。S12 不传范围覆盖参数，也没有任何写请求。
6. 前端对 assessment 不做 runtime parser、去重或显式排序，只用字符串比较过滤 `assess_date`，然后直接展示日期、柔韧、核心与体重并链接 S09（`TrainingInsights.vue:16,19`）。
7. 后端 dashboard 只接受可选 `start_date/end_date`；未知/重复 query 被拒绝。`date_order`、`future_end_date`、`date_range_too_large` 为稳定 400 code；区间最多 366 个自然日，服务端以本地日期边界聚合（`analytics_views.py:31-35,66-91`、`v2_analytics.py:35-47`）。student scope 由 `StudentProfile.account_id=actor.id` 得到，completed records、completed schedule 的四类 Attendance、评分周趋势均由服务端聚合（`v2_analytics.py:427-477`）。
8. StudentDashboard 合同要求 kind/role/scope/period/summary/rating_trend/next_booking/active_plan；summary 的 completed count 非负，average rating 为 null 或 1–5，attendance 四类/total 非负、rate 为 null 或 0–100；RatingPoint 是真实日期与 1–5（`analytics_serializers.py:13-24,78-80,128-142`，`openapi/backend-v2.json` 的 `StudentDashboard/StudentSummary/AttendanceMetric/RatingPoint`）。OpenAPI 对 next_booking/active_plan 只声明 nullable JSON，具体结构事实来自 query 返回代码（`v2_analytics.py:463-476`）。

### 18 条逐项核对

1. **P0，不通过——函数级 student 门槛。** 路由 meta/守卫能挡正常跨角色导航，但 S12 mount/load/retry 不检查 `auth.user.role==='student'`。super_admin、company_admin、store_manager、trainer 或无 user 的直接挂载都会依次请求 dashboard，若 mock/异常服务返回 student kind 还会继续请求 students/assessments。现有测试只在 student Pinia 下挂载，未覆盖五角色零请求（`TrainingInsights.vue:1-17`；`student-pages.test.ts:54-62,165-172`）。
2. **通过/有类型边界。** 每次 dashboard 请求实际为 `dashboardApi.get({start_date,end_date})`，页面不构造 scope 或其它聚合 API。`DashboardParams` 只允许两个日期，API contract 测试证明相对路径 `dashboard/` 及非法 `trainer_id` 类型负例（`dashboard.ts:9-10`；`dashboard-api.test.ts:9-30`）。但 `DashboardParams` 两字段可选且组件可程序化传空字符串，日期安全受第 4 项缺口影响。
3. **P0，不通过——上海默认跨日。** 当前不是上海日期 helper，而是本地 Date 加 UTC 序列化（`TrainingInsights.vue:10-12`）。固定 `2026-08-28T00:30:00+08:00` 的只读 Node 复现输出 `actualEnd=2026-08-27, actualStart=2026-05-30`；正确 90 日应为 `2026-05-31..2026-08-28`。页面也不显示服务端确认的 `data.period`。
4. **P0，不通过——日期函数硬校验。** 只有字符串逆序检查；无真实 ISO 日历校验、双端必填、上海 today、未来日期、366 日上限或字段级错误。空单端、`2026-02-30`、未来、367 日及直接改 reactive 值都会请求；输入没有 `max`。后端会拒绝一部分，但不能代替函数层零请求（`:16,19`）。
5. **P0，不通过——并发。** 按钮只以 `loading` disabled，但 `load()` 入口没有 busy 硬短路，日期输入也未禁用。相同/不同区间均可函数直调并发；无 request identity/generation，A→B 后旧成功、失败、finally 可覆盖 B 的 data/error/loading，且请求期间输入可变（`:13,16,19`）。
6. **P0，不通过——dashboard identity/scope。** 只验 `kind`；不验 `role==='student'`、scope.type、正 StudentProfile id、company 与 actor company，也不验证 period 精确回显冻结请求。正确地没有把 account id 与 student id 比较，但原因是完全未检查本人 scope，而非实现了正确身份模型（`dashboard.ts:7` 将 role 写成任意 string、scope 写成 unknown；`TrainingInsights.vue:16`）。
7. **P0，不通过——summary 口径。** completed count、average、四类 attendance、total 与 rate 全部直接渲染；负数、小数、字符串、NaN/Infinity、缺字段、四类和不等于 total、total=0 但 rate 非 null、非零 rate 不等于 `(present+late)/total` 的 0.1 口径均无防御（`:19`）。异常 summary 可进入正常 DOM或造成运行时错误。
8. **P0，不通过——rating trend。** 直接遍历 `rating_trend`，不验证真实周一、有限 1–5、严格升序或重复。合法/异常混合不会逐项隔离；全异常也不会形成 invalid 状态。数组 `[]` 的“当前周期无评分趋势”是真空文案，但 malformed 非空可冒充正常行并产生重复 key（`:19`）。
9. **P1，部分通过。** next_booking/active_plan 不在模板中展示，不参与客户端统计，因此异常附属字段通常不会拖垮主 DOM；但页面把整个未解析 raw 对象写入 `data`，没有完成结构/公司范围防御，也没有显式安全 view/丢弃策略。它们当前只是偶然未读取，不能证明第 9 条纵深。
10. **P0，不通过——本人 profile。** server endpoint 确实按 JWT 仅返回本人，但 helper 只验 `items.length===1`，不验 `profile.account.id===auth.user.id`、company 相同、account/profile active。数量为 0/多条被统一吞掉；一条 foreign/disabled fixture 会被当作本人并继续请求其 id（`useCurrentStudent.ts:10-21`）。
11. **P0，不通过——体测 parser/区间。** S12 未复用 task24 的 `assessmentFact()`（`studentGrowthFlow.ts:59-61`）。没有验证 assessment id/company/student/recorder、真实 assess_date、数值范围、姿态、照片、时间戳或重复；只做字符串区间过滤，没有稳定倒序保障。`2026-02-30`、foreign student/company、技术字符串均可能进入摘要 DOM；仅做到不显示媒体 reference 和内部 id、不提供写操作（`TrainingInsights.vue:16,19`）。
12. **P0，不通过——分区独立性。** dashboard/profile/assessment 串在单一 try/catch。profile 失败由 helper 吞掉并把体测误报为空；assessment 失败把整页 error 写成“个人训练数据加载失败”，没有体测独立重试。dashboard data 已提交后不会被清空，故指标仍显示，但错误语义谎称整页失败；旧 assessments 还可能在新 range 的 dashboard 下继续显示（`:13-16,19`）。反向 dashboard 失败时不会加载辅助分区，也没有独立保留/说明当前体测事实。
13. **P0/P1，不通过——状态与权威收敛。** 只有统一首次/刷新 spinner 和 error；无 refreshing、local field error、partial/invalid、默认/筛选 empty 区分。刷新不主动清 data/assessments，属于偶然保留旧事实；但无 generation 且无当前事实标识。assessment 权威 `[]` 能清旧，非空全 malformed 也会经直接过滤清旧并误报真实空，违反只有权威空才收敛（`:13-16,19`）。
14. **通过。** 三项主指标和趋势都直接消费 dashboard 派生结果，没有读取 attendance/class-records/Booking 重新计算；体测只作为独立只读列表，不参与完成课次、出勤率或评分聚合。页面无排名、绩效、收入、跨范围选择器或写操作（`:4-8,19`）。
15. **P1，不通过——安全错误分层。** 动态 backend message/code/details/HTML 当前没有直接进入 DOM，这是正向边界；但 `errorText()` 把任何非 Axios parse/identity 错误也误判为网络错误（条件为 `!isAxiosError || !response`），400 不区分三个稳定日期 code，403/404/409/5xx 全部归为同一通用整页失败。401 依赖全局 client；S12 没有独立测试。文案本身未泄漏 HTTP/API/OpenAPI/V1/V2/S12（`:15`）。
16. **P1，不通过——null/empty 口径。** average_rating null 和 attendance_rate null 都显示含混的 `—`，未明确“暂无评分/暂无正式出勤”；趋势空和体测空虽有中文，但无法区分默认/筛选，也会把异常或辅助失败误报为空。completed count 为 0 会显示真实 0，这一项正确（`:19`）。
17. **P0，自动化不足。** 现有 S12 组件测试仅一条正常 smoke：断言 dashboard 带任意两个日期、students 无参、assessments 用 `31`，以及显示完成课次 3（`student-pages.test.ts:165-172`）。它没有断言精确上海 90 日、角色矩阵、日期负例、scope/period/summary/trend、辅助分区、single-flight/latest-wins、后台保留、权威空或安全错误。dashboard API contract 两项只证明 wrapper URL/params 类型；router 测试只证明 `/student/data` maturity 为 live（`dashboard-api.test.ts:9-30`；`router-auth.test.ts:284-297`）。不存在 S12 专项文件。
18. **P2，人工待验。** `StudentPageScaffold` 在 680px 以下把指标、split 和 row 收为单列，并有 `overflow-x:hidden`（`StudentPageScaffold.vue:15-16`），但当前没有可接管的 student 有数据会话。本轮未登出、切号或输入凭据，也未用空态冒充。375×812 的顶部/底栏、三指标、长趋势、四类出勤、体测摘要、日期键盘/触控、partial/error/empty 与横向滚动仍全部待人工补证。

### 现有自动化与独立只读验证

执行：

```text
cd D:\newyoga\frontend
npm.cmd test -- --run tests/dashboard-api.test.ts tests/student-pages.test.ts tests/router-auth.test.ts --reporter=dot --silent=passed-only
```

结果：**3 files / 33 tests passed**。其中与 S12 直接相关的实质覆盖仍只有一个成功态 smoke、两个 dashboard wrapper contract 断言和一个 live route catalog 断言，其余 18 条主要矩阵未覆盖。

上海边界只读复现：

```text
new Date('2026-08-28T00:30:00+08:00').toISOString().slice(0,10)
=> 2026-08-27
```

按当前同一实现减 89 日后得到 `2026-05-30`；冻结正确值应为 `2026-05-31`。本轮为只读审查，未运行全量/typecheck/build，因为没有代码或测试修改。

### 缺口分级与成熟度判断

- **P0：** S12 五角色函数硬门槛；上海 90 日默认与完整日期硬校验；同区间单飞、跨区间 generation/latest-wins；dashboard role/scope/period/summary/trend runtime parser。
- **P0：** profile 本人 account/company/active 唯一性；体测完整 parser/重复/排序/区间；dashboard 与 profile/assessment 三分区加载、错误、重试和后台事实收敛，防止辅助失败伪装 dashboard 失败或真实空。
- **P1：** next_booking/active_plan 显式安全丢弃；稳定错误码映射；首次/后台/local/partial/invalid/empty 状态；null 明确中文；补完整 S12 组件与 helper 专项。
- **P2：** 375×812 合法 student 有数据主链人工视觉与触控验收。
- **成熟度：** S12 当前 registry/docs 仍为既有 `LIVE-V2`，本轮严格未改；但按 task25 的 18 条逻辑验收，当前实现不能视为通过，应等待总控下发定向整改并完成独立复验。

## 总控第一次整改边界（2026-08-28）

只读结论成立，授权仅整改 S12/task25。可新增 S12 专用 runtime helper，并复用 task24 `ownProfile/assessmentFact`；不得改共享 T20/S01 行为，不得进入 S13/G05，不改 maturity/pageRegistry/docs/domain。

实现必须完整收口：上海 90 日默认与 366 日日期函数；五角色纵深；exact dashboard 两日期 query；同 identity single-flight 与跨区间 latest-wins；StudentDashboard 顶层/scope/period/summary/attendance/rating 分区 runtime；next_booking/active_plan 显式安全解析或丢弃；dashboard、profile、assessment 三分区独立 loading/error/retry/generation，辅助失败不污染主指标；assessment 本人/完整 parser/区间/异常与权威空；后台保留旧事实；安全稳定错误和明确 null/empty 文案。先做真实组件 RED，再实现 GREEN，补 API 零额外调用与五角色回归；完成后跑专项、相关、全量、typecheck、build并停止等待独立复验。

## 前端第一轮定向整改交接（2026-08-28）

### 结论

task25 的 18 条已在授权范围内完成真实组件 TDD 收口。S12 现在使用上海自然日的固定 90 日默认区间，只发送精确两个日期；具有函数级 student 门槛、日期硬校验、同 identity single-flight、跨区间 latest-wins、StudentDashboard runtime view，以及 dashboard/profile/assessment 三个互不污染的读取分区。未修改 T20、S01 生产行为，未进入 S13/G05，未修改 maturity、pageRegistry 或 `docs/domain/**`。

### 实现证据

1. **上海日期与 query：** 新增 `studentPersonalDataFlow.ts`，`shanghaiToday()` 使用上海偏移取得自然日，`defaultStudentPeriod()` 从上海今天按 UTC 日历减 89 日。固定上海 `2026-08-28 00:30` 得到精确 `2026-05-31..2026-08-28`。`exactStudentParams()` 仅接受 `start_date/end_date` 两键，S12 始终调用 `dashboardApi.get({start_date,end_date})`，无 scope 覆盖。
2. **函数校验：** `validateStudentRange()` 拒绝空单端、伪日期、逆序、未来和 367 日；控件 max 为上海 today。函数直调注入额外字段也零请求并保留字段级固定中文。
3. **角色与并发：** mount、应用区间、dashboard/profile/assessment load 与三个 retry 均检查 active student；四类非 student 和 disabled student 零请求。dashboard 与 assessments 各自按 request identity 单飞并使用 generation；A→B 的旧成功、失败和 finally 均不覆盖 B。profile 在途时记录最新目标区间，返回后只读取最新区间体测；三分区任一仍处于首次读取或后台刷新时，日期输入和查询按钮均保持锁定。
4. **dashboard runtime：** `parseStudentPersonalDashboard()` 验证 `kind/role`、本人 student scope、actor company、精确 period、completed count、nullable 1–5 average、attendance 四状态/total 及 0.1 half-up rate。异常顶层/summary 不进入正常指标 DOM，背景异常保留旧合法 dashboard 并可按冻结 attempt 重试。
5. **趋势状态：** 仅接受真实周一、finite 0–5、严格升序、唯一 week。合法与异常混合为 partial 并隐藏异常行；全异常为 invalid 且不显示真实空；raw `[]` 为 empty；ready fixture 独立覆盖。
6. **附属 dashboard 字段：** S12 专用 view 明确只投影 period/summary/rating_trend/status/warnings，`next_booking/active_plan` 即使 malformed 也被安全丢弃，不进入 DOM且不拖垮已确认统计。
7. **三分区：** dashboard、profile、assessment 各有首次 loading、后台 refreshing、固定 error 和独立 retry。dashboard 失败不阻止本人 profile/assessment 成功；profile 或 assessment 失败不覆盖主指标，也不再伪装 dashboard 失败或体测真实空。
8. **本人和体测：** profile 要求列表恰好一条，并复用 task24 `ownProfile()` 校验 actor account/company 及两级 active；assessment 复用 `assessmentFact()` 完整校验，按当前区间过滤、日期/id 稳定倒序、重复/异常隔离。非空且零合法时保留旧事实并显示不可确认；只有权威 `[]` 清旧进入真实 empty。
9. **口径与安全：** null 平均评分显示“暂无评分”，零分母 rate 显示“暂无正式出勤”，不补假 0。400 三个稳定日期码、401/403/404/409/network/5xx 使用固定中文；动态 message/code/details/HTML 与内部 id 不进 DOM。
10. **只读聚合边界：** 组件仅调用 dashboard、students 和嵌套 assessments；专项断言 booking/class-record 聚合零调用。页面不从体测、预约、签到或档案重算完成课次、正式出勤率或平均评分。

### 修改文件

- `frontend/src/views/student/TrainingInsights.vue`：S12 三分区页面状态机、筛选、状态与安全展示。
- `frontend/src/views/student/studentPersonalDataFlow.ts`：S12 专用上海日期、范围校验、dashboard runtime view 与安全错误映射。
- `frontend/tests/student-personal-training-data-flow.test.ts`：25 项真实 S12 组件专项。
- `frontend/tests/student-pages.test.ts`：仅将既有 S12 smoke fixture 改为冻结 90 日 period；S01/T20 生产行为未改。

### TDD 与验证

- RED（首次实现前保存）：`student-personal-training-data-flow.test.ts` **1 file / 17 tests：1 passed、16 failed**。失败覆盖上海跨日、角色越界、缺少公开查询函数、日期、并发、runtime、三分区、体测权威空、null 与安全错误。
- GREEN 专项扩展：**1 file / 25 tests passed**。追加 dashboard 背景异常保留、dashboard/assessment 分区独立、profile 在途切区间、assessment A→B 乱序/单飞、重复/foreign 隔离及 network/401/409。
- 相关回归：`student-personal-training-data-flow + student-pages + student-plans-assessments-reports-flow + student-booking-flow + dashboard-api + router-auth` → **6 files / 115 tests passed**。
- 全量：`npm.cmd test -- --run --reporter=dot --silent=passed-only` → **57 files / 771 tests passed**。
- `npm.cmd run typecheck` → **通过**。
- `npm.cmd run build` → **通过，Vite 6.4.3，691 modules transformed**。

### 遗留与状态

- 自动化、类型检查和生产构建均完成，等待总控独立复验。
- 仅保留 P2 人工视觉：当前无可接管 student 有数据会话，375×812 的真实长趋势、四类出勤、体测摘要、触控/键盘和无横向滚动待合法学员会话补证；本轮未登出、切号或输入凭据。

## 总控独立复验与封存（2026-08-28）

总控已逐项复核 `TrainingInsights.vue`、`studentPersonalDataFlow.ts`、复用的 `ownProfile/assessmentFact` 以及 25 项 S12 真实组件专项。确认上海默认区间、日期函数硬校验、五角色零越权请求、exact dashboard query、dashboard/体测双 generation 与同 identity single-flight、本人 profile 交叉验证、dashboard summary/attendance/trend runtime 防御、体测异常隔离及三分区独立错误/重试均与冻结验收一致；未发现需要继续返工的 P0/P1。

独立复验结果：

- 相关回归：**6 files / 115 tests passed**。
- 全量：**57 files / 771 tests passed**。
- `npm.cmd run typecheck`：通过。
- `npm.cmd run build`：通过，Vite 6.4.3，**691 modules transformed**。

结论：task25 逻辑与自动化封存为 `resolved`。仅保留既有 P2 人工项：当前无合法可接管的 student 有数据会话，375×812 真实视觉、触控与无横向滚动待人工补证；本次复验未切换账号、未输入凭据，也未用空态代替有数据验收。
