# 15 教练训练规划

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 流程：`F-TRAINER-03`
- 页面：T06 规划入口、T09 规划详情/历史、T10 新建/编辑/状态迁移/条件删除
- 主链：`T06 -> T09 当前与历史规划 -> T10 创建或维护 -> T09 权威进度与关联课时`
- 当前基线：T09–T10 `PARTIAL-LIVE-V2`，后端 53-path 合同与页面已接入，真实浏览器闭环未验收
- 不在本任务：ADM32 管理监督、S08 学员只读的完整复审；T11–T13 档案编辑逻辑；擅自提升 maturity

## 权威输入

- `CONTEXT.md`
- `docs/frontend/phase-2-5-backend-contract.md` 的“训练规划与课时关联”
- `docs/frontend/page-component-map.md`
- `.scratch/mobile-ui-definition/pages.md`
- `.scratch/mobile-ui-definition/interaction-flows.md` 的 `F-TRAINER-03`
- `.scratch/mobile-ui-definition/interaction-map.md` 的“教练学员成长闭环”
- `openapi/backend-v2.json`
- 已封存 task 14 的 T06 负责关系/状态事实边界，以及 task 13 的课时档案关联事实；不得以旧测试替代本流程独立复验
- `docs/domain/**` 只读；用户提供 HTML/手机稿仅作视觉层级参考，不作权限或 API 合同

## 必须成立的流程

1. T06 只有可见学员才出现训练规划入口；进入 T09 后，以服务端 JWT 范围读取。当前主要训练师可读写当前规划，原创建训练师在负责关系变化后仍可只读历史，其他越界对象不显示。
2. T09 列表请求只接受 `student_id/trainer_id/status`；训练师页面不得用 company/store 或自由 trainer ID 扩大范围。响应按目标 student 和可见权限防御核对，异常跨学员事实不进 DOM。
3. T09 清楚区分无规划、active、paused、completed；当前与历史规划均来自服务端。状态、title、日期、目标、focus tags、创建训练师、真实 progress、评分趋势、next_session_number 与关联课时分页不得由客户端猜测或重算。
4. T09 核心规划、选中详情/进度、关联课时分页至少分区 loading/background/error/retry；辅助失败不抹掉已成功列表/核心。路由、学员、规划切换和翻页均 latest-wins，旧事实不可误归属。
5. T09 的 `linked_records_limit` 必须为 1–100，offset 从 0 开始；前后翻页使用响应 total/limit/offset。关联课时序号只显示服务端 `session_number`，允许有缺口，不用数组下标或“记录数+1”补序号。
6. T10 新建仅允许当前主要训练师，且 student/account active；保存前重新 GET student/规划事实。负责关系或状态在页面打开后变化时零 POST/PATCH并转只读，不能仅依赖路由守卫或缓存。
7. 创建 body 精确为 `student_id/title/start_date/end_date/target_frequency_per_week/goal_description` 与可选 `focus_tags`；不发送 company/trainer/status/progress/session number。标题/目标去空白后必填，日期真实且 start≤end，频次按合同正整数，标签去空白、去重、无空项。
8. 同一学员最多一份 active 规划；`active_training_plan_exists` 或并发 409 后重读现有规划并进入/提示权威当前规划，不能显示新建成功或保留双 active 假象。
9. 编辑只允许当前主要训练师，且请求至少一个变化字段，只接受 title/date/frequency/goal/tags。已完成规划不可编辑；修改日期排除关联课时、scope/session 冲突等 409 后保留输入并重读权威规划。
10. 状态机固定为 `active ↔ paused`、`active/paused → completed`；完成不可逆。pause/resume/complete 请求体为空，函数层校验角色、对象、状态并共享单飞；相同动作重放消费服务端当前结果，不制造重复成功流水。
11. resume 若已有另一 active 规划返回 409；页面重读当前学员规划集合，明确哪份仍 active、目标规划仍 paused。完成后永久移除编辑/暂停/恢复/删除入口，仅历史只读。
12. 删除只允许当前主要训练师删除 active/paused、从未关联任何课时的规划；点击前重新 GET detail/linked records 并校验。completed 或任一关联档案时函数层零 DELETE；后端 `training_plan_completed/training_plan_has_records` 等继续最终裁决。
13. DELETE 成功后返回 T09 并重读集合；删除 404/409 后不乐观移除，重读权威详情/列表。若状态/记录在确认期间变化，以服务端结果为准。
14. 规划 progress 全部使用响应：target/completed/percentage/average rating/trend；percentage 保留合同一位小数和 100 上限语义，不用本地日期或课次数重算。空评分、空趋势、无关联课时显示自然空态。
15. T10 表单、状态动作和删除覆盖 dirty/离开保护、字段白名单、函数防重、失败保留、成功清 dirty；401/403/404/409/network/5xx 使用稳定中文，unknown code/message/details/HTML、HTTP/OpenAPI、T09/T10、内部 ID 不进 DOM。
16. 375×812 真实训练师有数据浏览器覆盖 T06→T09→T10、当前/历史切换、进度与关联课时、状态按钮、确认弹窗、返回链和无横向滚动。没有可接管会话时明确列人工补证，不登出其他账号、不输入凭据、不用空态/源码冒充。
17. 自动化至少覆盖：当前/历史训练师读写边界、非 trainer 零写、无规划、跨学员响应防御、三状态、progress 不重算、关联课时分页/序号缺口、A→B竞态、新建精确体/双 active 409、编辑白名单/日期排除 records、三状态迁移空 body与等幂、resume 冲突、删除前重读/有 records 零删、404/409收敛、dirty、防重复与技术信息隔离；最后跑专项、相关、全量、typecheck、build。

## 首轮请求

请前端窗口先只读核对，不修改业务代码、测试、pageRegistry、maturity 或 `docs/domain/**`，逐项写明：

- T06/T09/T10 的组件、路由、API 字面路径、query/body 与页面成熟度；
- 当前主要训练师、原创建训练师历史只读、student/account 状态在首次进入、写前和冲突后的真实收敛；
- 新建/编辑/暂停/恢复/完成/删除的函数门槛、空请求体、重读和防重复；
- progress、trend、next_session_number、linked_records 分页与 session_number 的数据来源，确认没有客户端重算；
- loading/empty/background/error/latest-wins/dirty、安全错误与现有自动化的逐项证据和缺口；
- 375px 浏览器能证明与不能证明的内容，不用空态替代真实有规划、有课时主链。

## Comments

- 2026-08-27：F-TRAINER-02 经两轮整改和总控独立复验通过并封存；开始 F-TRAINER-03，只请求只读交接，未授权修改代码或 maturity。

## 前端首轮只读交接（2026-08-27）

### 结论

**当前不满足 F-TRAINER-03 的 17 条验收要求。** T09/T10 已接入 53-path OpenAPI 的真实训练规划端点，列表、详情、创建、全字段编辑、三种状态动作及删除都能发出真实请求；页面也原样显示部分服务端 progress 和 `session_number`。但当前实现仍主要依赖后端拒绝越权写入，缺少当前/历史训练师的组件纵深、学员事实与写前复核、冲突后的权威收敛、详情/关联课时分区与分页、条件删除、dirty 和安全错误隔离。T06 当前没有训练规划入口，因此 `T06 → T09` 主链本身未闭合。权威成熟度仍保持 T09/T10 `PARTIAL-LIVE-V2`，本轮未修改。

### 页面、路由与 API 事实

- T06：`frontend/src/views/trainer/StudentDetail.vue`，registry 为 `/trainer/students/:id`、`live`、trainer-only（`frontend/src/router/pageRegistry.ts:77`），由 `frontend/src/router/index.ts:85` 懒加载。当前模板只提供档案编辑与身体评估入口，没有任何 `training-plans` 链接；因此无法从 T06 进入 T09。
- T09：`frontend/src/views/trainer/TrainingPlanDetail.vue`，registry `/trainer/students/:id/training-plans`、`partial`、trainer-only、depth 3（`pageRegistry.ts:80`），`router/index.ts:88` 接入专属组件。
- T10：`frontend/src/views/trainer/TrainingPlanForm.vue`，registry `/trainer/students/:id/training-plans/:planId?/edit`、`partial`、trainer-only、depth 4（`pageRegistry.ts:81`），`router/index.ts:89` 接入专属组件。无 planId 是新建，有 planId 是编辑。
- `frontend/src/api/client.ts:30-31` 基础路径默认 `/api/`；`frontend/src/api/modules/trainingPlans.ts:60-74` 拼出字面端点：`GET/POST /api/training-plans/`、`GET/PATCH/DELETE /api/training-plans/{id}/`、`POST /api/training-plans/{id}/pause|resume|complete/`，没有 `/v2`。
- list 类型只允许 `student_id/trainer_id/status`；T09 实际只发 `{student_id:Number(route.params.id)}`（`TrainingPlanDetail.vue:20`），没有 company/store/free trainer 参数。detail 类型只允许 `linked_records_limit/linked_records_offset`；T09 固定发 `{20,0}`（`:25`）。
- create 类型和当前页面 body 均为 `student_id/title/start_date/end_date/target_frequency_per_week/goal_description/focus_tags`；update 类型只允许后六个字段。pause/resume/complete 的 API 方法只传 URL、不传数据参数，符合 OpenAPI `request=None` 的空请求体合同。

### 17 条逐项核对

1. **T06 入口与当前/历史权限：不通过。** T06 无规划入口。后端 `_visible_plans()` 允许训练师读取“当前主要训练师为本人或规划创建训练师为本人”的规划，因此原创建训练师可读历史；但 T09 不读取 student 事实、不核对 `trainer_id`/主要训练师，也不区分当前与历史，所有未完成规划都显示编辑和状态动作。直接挂载组件也没有 trainer 函数门槛。
2. **列表 query 与响应防御：部分通过。** 请求只发合法 `student_id`，没有扩大范围；但响应落状态前不核对 `item.student_id===route student`，也不根据当前/历史可见关系做防御，异常跨学员数据会进入 DOM。
3. **当前、历史与服务端事实：部分通过。** `statusText()` 将 active/paused/completed 映射为进行中/已暂停/已完成，无结果有自然空态；页面显示服务端 title、日期、频次、目标、tags、trainer、progress completed/target/percentage/average 和 linked records。缺当前/历史分组、评分趋势、`next_session_number`；T09 也没有学员事实确认，不能证明哪份是当前可维护规划。
4. **读取分区与 latest-wins：不通过。** `TrainingPlanDetail.vue:12-25` 只有一组 `loading/error`；list 与初选 detail 串在 `load()` 中，详情、progress、linked records 未分区。`choose()` 没有 loading/background/retry/generation；规划快速切换的旧响应可覆盖新选择，路由/学员变化也没有 watch，翻页不存在。辅助失败会写共享 error。
5. **关联课时分页：不通过。** 固定请求 limit 20/offset 0 虽在合同范围内，但无前后翻页、无 total/limit/offset 驱动。`linked_records` 缺失时以 `progress.completed_sessions` 代替关联总数（`TrainingPlanDetail.vue:44`），这不是服务端 linked page 事实。课时序号确实直接显示 `record.session_number`，未用数组下标，允许缺口。
6. **新建写权限与写前事实：不通过。** T10 不导入 auth/students，不检查 trainer、student/account active 或当前主要训练师；打开与保存前均不 GET student/规划集合。关系或状态变化后仍会尝试 POST，只有后端最终拒绝，页面不会主动转只读。
7. **创建 body 与硬校验：部分通过。** `TrainingPlanForm.vue:16` 构造的字段集合精确，无 company/trainer/status/progress/session number。仅硬校验字符串形式的 `end_date < start_date`；标题/目标 trim 后可为空仍发送，日期格式/真实日期未函数校验，频次可经函数调用发送 0、负数、非整数或 NaN，tags 只 trim/filter、不去重。HTML `required/min` 不能替代函数边界。
8. **双 active 409：不通过。** `active_training_plan_exists` 与其他错误一样进入 `errorText()`；不重读集合、不定位权威 active 规划、不跳回 T09，也不会给稳定业务提示。页面不乐观插入新规划，但仍停留在新建表单，主链未收敛。
9. **编辑白名单、变化字段和关联课时冲突：不通过。** 编辑加载一次 detail 后，保存始终 PATCH 六个字段，不计算 changed fields，空变化仍发请求。completed 规划仍显示可编辑表单和删除。`training_plan_period_excludes_records` 等 409 仅显示错误，不重读权威 detail；输入会因未 hydrate 而保留，这一项仅“失败保留”成立。
10. **状态机、空 body 与共享单飞：部分通过。** 模板对 active 显示 pause+complete、paused 显示 resume+complete、completed 隐藏全部动作，符合可见矩阵；API 动作不传 body。`transition()` 函数只检查 selected/busy，不检查角色、作者、主要负责关系或合法源状态；直接调用可发非法请求。pause/resume 共享 busy；complete 在确认框返回前才设 busy，确认阶段可重复进入。成功消费服务端响应，重复合法动作由后端等幂，但前端没有独立等幂/重放测试。
11. **resume active 冲突和完成终态：部分通过。** completed 详情会隐藏编辑/状态动作并显示不可逆说明；但 T10 直接路由仍可编辑/删除 completed。resume 发生 `active_training_plan_exists` 时不重读集合，不能明确另一份仍 active、目标仍 paused，且动态后端 message 可能直接显示。
12. **条件删除与删除前重读：不通过。** `TrainingPlanForm.vue:17` 只检查 editing/saving；确认前后都不重新 GET detail/linked records，不检查 current trainer、active/paused、completed 或 `linked_records.total===0`。所有编辑详情均显示删除按钮。completed/有关联课时只靠后端 409，函数层不能做到零 DELETE。
13. **删除成功与 404/409 收敛：部分通过。** DELETE 204 后 push T09，正常路由重建会重新 list；失败不乐观移除。但 404/409 不重读详情/集合，不处理确认期间状态或关联记录变化，也不提供稳定重试收敛。
14. **progress/趋势/序号数据来源：部分通过。** 已显示的 target/completed/percentage/average 均直接来自响应，没有按日期或数组本地重算，课时 `session_number` 也来自响应。页面没有显示 `rating_trend` 和 `next_session_number`；`rating_trend` 在 TS 中还是 `unknown`。linked page 缺失时用 completed count 冒充 total，是需移除的客户端推断。百分比原样显示，未擅自重算或二次舍入。
15. **dirty、错误、防重复：不通过。** T10 没有 `useUnsavedChangesGuard`、baseline、route leave 或 beforeunload；成功/失败无 dirty 生命周期。save 使用 `saving` 单飞，remove 复用 saving，但删除确认前未加锁，可并发打开确认或与保存竞争；T09 transition 的 complete 也有同类确认前窗口。没有 400 字段白名单或稳定 403/404/409 code 映射。两页 `errorText()` 直接渲染 `response.data.error.message`（`TrainingPlanDetail.vue:15`、`TrainingPlanForm.vue:13`），可能泄漏 unknown message/HTML/技术细节；401 仅依赖全局 client。
16. **375×812 浏览器：未取证。** 本轮没有已确认、可接管的训练师有规划且有关联课时会话；未登出其他账号、未输入凭据，也未用空态冒充主链。人工待补：T06→T09→T10、当前/历史切换、progress+trend、关联课时分页和序号缺口、状态/删除确认、返回链及横向溢出。
17. **自动化矩阵：不通过。** 当前 `trainer-pages.test.ts:79-88` 只证明 T09 会发一次 list、空态不含“暂未开放”、T10 存在表单；没有真实路由/角色/有数据 fixture，甚至该测试挂载时缺 route/router injection 并产生 Vue warning。`router-auth.test.ts` 证明通用角色守卫，但没有本流程的组件函数纵深。`trainer-phase8-pages`/`trainer-record-fulfillment` 只证明课时档案选择可见 plan、拒绝注入 plan_id 等 F-TRAINER-01/F-TRAINER-04 边界，不能替代本流程测试。任务要求的当前/历史权限、跨学员响应、三状态、progress 原样、分页、竞态、精确 create/update、双 active、状态等幂、删除前重读、冲突收敛、dirty/防重/安全错误均缺测。

### 现有自动化与独立运行

执行：

```text
cd D:\newyoga\frontend
npm.cmd test -- --run tests/trainer-pages.test.ts tests/router-auth.test.ts tests/trainer-students-assessments-flow.test.ts tests/trainer-record-fulfillment.test.ts tests/trainer-phase8-pages.test.ts
```

结果：`5 files / 63 tests passed`。这只能证明已有烟测与已封存相邻流程没有失败，不能证明上述 F-TRAINER-03 缺失分支。按只读授权，本轮未运行全量/typecheck/build，也未修改任何产品代码或测试。

### 缺口分级与成熟度判断

- **P1**：补 T06 受权限控制的规划入口；T09/T10 当前/历史训练师纵深和跨学员响应防御；student/account/主要训练师首次与写前重读；三类读取分区和 latest-wins；active 冲突、状态动作、删除 404/409 的权威收敛。
- **P1**：完成创建硬校验与精确 body、changed-field PATCH、completed 全入口只读、状态函数矩阵及确认阶段共享锁、删除前 detail+linked records 重读并在有关联课时时零 DELETE。
- **P1**：实现 linked records 的服务端分页、rating trend 和 next session 展示；移除用 completed count 猜 linked total。
- **P2**：dirty/beforeunload、字段白名单、安全错误映射、后台刷新/失败保留、自然空趋势/空评分状态及完整真实组件回归。
- **成熟度**：T09/T10 继续保持 `PARTIAL-LIVE-V2`；真实 API 已接入不等于本流程已通过。未经总控整改复验和真实训练师有数据浏览器验收，不应提升为 LIVE-V2。

## 总控第一次审查（2026-08-27）

结论：**不通过，只整改 F-TRAINER-03。** 不得进入 F-TRAINER-04，不得修改 T09/T10 maturity、pageRegistry 或 `docs/domain/**`。独立相邻基线 `5 files / 63 tests passed` 仅证明 smoke 与已封存流程未坏，不抵消下列缺口。

1. T06 仅在当前 trainer、student/account active、当前主要训练师为本人时显示“训练规划”入口并进入 T09；历史创建训练师若通过规划 URL/后端仍可见，只读展示其历史规划，不要求 T06 暴露已不再负责学员。
2. T09 增加组件函数级 trainer 门槛；非 trainer 直接挂载零规划请求/零动作。列表只发送 `{student_id}` 与用户实际状态选择，不发送 company/store/free trainer；响应落状态前过滤 `student_id===route student`，异常跨学员项不进 DOM。
3. T09 独立读取当前 student 权限事实，但允许该读取对历史创建训练师返回不可见而不抹掉后端仍授权的历史计划列表。写权限只在 student/account active 且当前主要训练师为本人时成立；原创建训练师只读自己可见历史，无编辑/迁移/删除动作。
4. T09 把列表与选中 detail/linked page 分成 generation/loading/background/error/retry。列表成功不被 detail/关联页失败抹掉；A→B 学员、计划切换和翻页 latest-wins，旧详情不能挂到新标题下。同计划后台刷新保留本计划旧事实。
5. T09 实现真实关联课时分页：limit 固定或受控在 1–100，offset 使用响应；上一页/下一页根据 total/limit/offset，翻页只重新 GET 当前 plan。移除以 `progress.completed_sessions` 代替 `linked_records.total` 的 fallback；缺 linked page 显示待同步/错误，不猜总数。
6. T09 原样展示服务端 `next_session_number`、target/completed/progress percentage/average rating/rating trend；trend 定义精确类型并按服务端周/评分事实展示。空评分、空趋势、无 linked records 自然空态；`session_number` 直接使用响应并允许缺口。
7. T09 current/history 分组与三状态中文白名单完整，未知状态安全缺省。completed 永久只读；paused 不能显示 pause；active 不能显示 resume。所有动作在模板与函数层都受同一当前负责+状态事实门槛。
8. pause/resume/complete 共享一条从确认开始即占用的锁；动作请求保持真正空 body。点击前重新 GET student 与 plan detail，校验当前负责、student/account active 和源状态；非法或事实读取失败零动作请求。
9. pause/resume/complete 成功消费服务端响应并重读集合/detail；相同合法动作重放收敛当前结果。`active_training_plan_exists` resume 冲突后重读集合，明确另一 active 与目标 paused；完成后所有写动作消失且不可逆。
10. T10 新建首次读取 student 与规划集合；只有当前主要训练师、student/account active 且不存在 active 规划才可编辑。保存前再重读 student/集合，关系/状态变化或已有 active 时零 POST，草稿保留并转只读/指向权威 active。
11. T10 创建函数硬校验真实日期、start≤end、trim 后非空 title/goal、频次为正整数、focus tags 去空/去重/无空项；构造精确 create body，空 tags 可省略或按合同发 `[]`，不得发送 UI/权限/状态/进度字段。
12. T10 编辑首次 GET detail 并以服务端 baseline；仅当前主要训练师可写，completed/历史创建训练师只读。保存前重读 student+detail，PATCH 只发送实际变化的允许字段且至少一项；空变化零请求并稳定提示。
13. 编辑日期排除 records、scope/session conflict 等 409 只映射稳定 code，保留输入并重读权威 detail/linked page；不能用重读值覆盖用户草稿。404/409 后若 completed、转交或对象消失，收口只读。
14. 删除按钮只在当前负责、active/paused、服务端 linked_records.total===0 时显示；确认和 DELETE 共用保存/动作锁。确认后再次 GET student 与 detail（limit 至少 1），completed、任一关联课时、转交/停用或读取失败均零 DELETE。
15. DELETE 204 后返回 T09 并触发权威列表重读；404/409 不乐观移除，重读集合/detail。`training_plan_completed/training_plan_has_records` 等稳定冲突自然中文，不泄漏后端 message。
16. T10 增加 baseline dirty、route leave/beforeunload、成功清 dirty、失败保留；save/remove/状态动作函数级防重复。两页统一安全错误：400 白名单字段，401/403/404/409/network/5xx 固定中文，unknown code/message/details/HTML 不进 DOM。
17. 新增 F-TRAINER-03 真实组件专项：T06 入口、non-trainer 零请求、当前/历史写边界、跨学员响应、无规划/三状态、progress+trend+next number 原样、linked 分页/序号缺口/A→B竞态、精确 create/changed PATCH/双 active、空 body三迁移与确认锁、resume 冲突、completed 全入口只读、删除前重读/有关联零删、404/409、dirty/technical-secret。完成后跑专项、相关、全量、typecheck、build并写回。
18. 375×812 仍在有真实训练师有数据会话时补 T06→T09→T10、历史/当前、分页/趋势、确认与返回链；没有会话继续人工待验，不登出其他账号、不输入凭据、不用空态冒充。逻辑整改完成也不提升 PARTIAL maturity。

## 前端第一次整改交接（2026-08-27）

### 结论与边界

F-TRAINER-03 的 18 项代码整改已完成，交回总控独立复验。T09/T10 仍保持 `PARTIAL-LIVE-V2`；未修改 `pageRegistry`、成熟度文档或 `docs/domain/**`，也未进入 F-TRAINER-04。没有已确认可接管的真实训练师有数据会话，因此 375×812 主链仍列人工补证，没有用空态或源码冒充浏览器证据。

### 实现证据

- `frontend/src/views/trainer/StudentDetail.vue`：T06 仅在 `canEditProfile`（当前 trainer、学员与账号 active、主要训练师为本人）时渲染 `trainer-plan-entry`，进入 `/trainer/students/{id}/training-plans`；关系变化后不暴露入口。
- `frontend/src/views/trainer/TrainingPlanDetail.vue`：增加 trainer 直接挂载纵深；student、规划列表、选中详情/关联页使用独立 loading/background/error/generation。列表只构造 `{student_id}` 与实际 status，落状态前过滤目标 student；历史创建训练师可只读本人规划，当前主要训练师可维护当前学员规划。
- T09 详情固定使用合法 `linked_records_limit=20` 与服务端 offset/total/limit 翻页，计划/学员/翻页均 latest-wins；跨计划切换先解除旧详情归属，同计划后台失败保留自身旧事实。关联总数不再用 completed count 猜测。
- T09 原样显示服务端 `progress_percentage`、target/completed、average rating、typed `rating_trend`、`next_session_number` 和有缺口的 `session_number`；状态用 active/paused/completed 中文白名单，未知状态显示安全缺省。
- T09 pause/resume/complete 在确认开始即占共享锁；模板和函数都校验当前负责关系与合法源状态。确认后再次 GET student + detail，动作 API 只传 URL（真正空 body）；成功消费响应并重读，403/404/409 与 resume 双 active 冲突重读权威集合/详情，不显示动态 message/details。
- `frontend/src/views/trainer/TrainingPlanForm.vue`：非 trainer 零业务请求。新建首次与保存前读取 student + `{student_id}` 规划集合；当前负责关系、student/account active、无 active 规划同时成立才可写。并发 `active_training_plan_exists` 后重读并指向权威 active 规划。
- T10 创建做真实日期、先后顺序、trim 必填、正整数频次及标签 trim/去空/去重硬校验，body 精确为合同字段。编辑首次和写前读取 detail（linked limit 1），只 PATCH 相对写前权威事实发生变化的允许字段，空变化零 PATCH。
- 编辑 400 仅映射允许字段；稳定 409 使用固定中文。冲突重读不会 hydrate 覆盖草稿；若完成、转交、停用或对象不可见则收口只读。unknown code/message/details/HTML 不进 DOM。
- 删除按钮仅对当前负责、active/paused 且服务端 `linked_records.total===0` 显示。确认与保存共用锁；确认后再次读取 student + detail/linked，状态、关系或关联课时变化均零 DELETE。成功清 dirty 并回 T09；404/409 不乐观删除并尝试权威收敛。
- 表单使用 `useUnsavedChangesGuard`、服务端 baseline 与成功 bypass；失败保留草稿，route leave/beforeunload 生效。`frontend/src/api/modules/trainingPlans.ts` 补齐评分趋势强类型，动作路径仍是 `/api/` 基础下的字面相对路径。

### TDD 与自动化

- 红灯：新增真实组件切片后首次为 `11 tests / 6 failed`（T10 无纵深、无 selectors、无 active 锁及非 trainer 阻断）；T09 初版两处为断言空白/分页固定值偏差，修正测试期望后进入绿灯。
- `frontend/tests/trainer-training-plans-flow.test.ts`：21 项，覆盖 T06 入口、non-trainer 零请求、跨学员过滤、当前/历史只读、progress/trend/next/session gap、关联分页、状态 preflight/空 body 调用、确认阶段跨动作共享锁、resume 双 active、计划切换 latest-wins、精确 create、硬校验、创建冲突收敛、changed PATCH、400 字段白名单、冲突保草稿、安全文案、dirty、completed/有 records 零删、删除确认后事实变化、删除 409 权威收敛及 T10 非 trainer。
- `frontend/tests/training-plans-api.test.ts`：2 项，类型边界拒绝额外 query，并证明 list/detail 字面路径及 pause/resume/complete 无第二个 body 参数。
- `frontend/tests/trainer-pages.test.ts`：旧 T09/T10 烟测改为真实 router + Pinia 挂载，避免缺 route injection 的伪测试；未改变页面成熟度断言。

### 最终验证

```text
专项：npm.cmd test -- --run tests/trainer-training-plans-flow.test.ts tests/training-plans-api.test.ts
结果：2 files / 23 tests passed

相关：npm.cmd test -- --run tests/trainer-training-plans-flow.test.ts tests/trainer-pages.test.ts tests/router-auth.test.ts tests/trainer-students-assessments-flow.test.ts tests/trainer-record-fulfillment.test.ts tests/trainer-phase8-pages.test.ts
结果：6 files / 84 tests passed

全量：npm.cmd test -- --run
结果：43 files / 515 tests passed

类型：npm.cmd run typecheck
结果：通过

生产构建：npm.cmd run build
结果：通过，Vite 6.4.3，671 modules transformed
```

### 人工遗留

- 待具备真实训练师、当前/历史规划及关联课时数据的可接管会话后，补 375×812 的 T06→T09→T10、分页/趋势/状态确认/返回链与横向溢出证据。本轮未登出其他账号、未输入凭据。

## 总控第二次审查（2026-08-27）

结论：**专项 2 files / 23 tests 与 typecheck 独立通过，但仍有 3 项未闭环，暂不通过。** 继续只整改 F-TRAINER-03，不改 maturity/pageRegistry/docs/domain，不进入下一功能。

1. **P1：历史存在但无 active 时缺新建入口。** `TrainingPlanDetail.vue` 只在 `!plans.length` 空态内渲染 `plan-create`。当列表只有 completed，或主要训练师变更后只剩原训练师的 paused 历史规划时，当前主要训练师虽满足 `currentWriter` 且服务端不存在 active，T09 仍没有进入 T10 新建页的入口；`T06 -> T09 -> T10` 主链被历史数据卡断。应以“当前可写且 `currentPlans.length===0`”显示稳定新建入口，不以历史列表是否为空为条件，并补“completed-only/paused-history-only 可新建、已有 active 不显示”真实组件回归。
2. **P1：404 收敛失败后仍保留旧可写态。** `TrainingPlanForm.vue` 的 `reconcile()` catch 仅返回 false；更新或删除收到 404 后，若随后 detail GET 也 404，旧 `student/authoritative/lockedReason` 保留，`editable/canDelete` 仍可能为 true，页面允许继续基于已消失对象发 PATCH/DELETE。404/403 权威重读失败必须清除或锁定写权限，保留草稿但进入只读/不可恢复状态；补 PATCH 404 + reread 404、DELETE 404 + reread 404 的零后续写回归。
3. **P2：用户取消状态确认被误报失败。** `TrainingPlanDetail.vue transition()` 把 `showConfirmDialog` 的取消 rejection 交给通用 catch，显示“训练规划操作失败”。应把确认取消作为无副作用正常退出：零 preflight、零动作请求、无错误反馈，同时及时释放共享锁；补 cancel 回归。

完成后只跑新增专项、相关基线、全量、typecheck、build，并把精确结果写回本任务，交回独立复验。

## 前端第二次整改交接（2026-08-27）

### 三项收口

1. `TrainingPlanDetail.vue` 的新建入口改为由“当前训练师具备写权限且当前列表没有 active 规划”决定，不再依赖列表完全为空。completed-only、原训练师 paused 历史-only 均可进入 T10；存在 active 时入口隐藏。
2. `TrainingPlanForm.vue` 在 PATCH/DELETE 返回 404 后重读 detail 仍失败时，立即写入不可恢复只读锁。旧 authoritative fact 只用于展示，草稿值继续保留但所有输入禁用，保存/删除入口消失；即使对旧 DOM wrapper 再触发事件，函数门槛也保证零后续 PATCH/DELETE。403 重读失败采用同一安全收口。
3. `TrainingPlanDetail.vue` 将确认对话框与业务动作异常分开处理。用户取消时立即清锁并返回，不设置错误反馈，不执行 student/detail preflight，也不调用 pause/resume/complete；之后按钮恢复可用。

### 红绿证据

- 红灯：新增 4 项真实组件回归后为 `25 tests / 4 failed`，分别命中历史列表无新建入口、取消误报失败、PATCH 404 重读失败仍可写、DELETE 404 重读失败仍可删。
- 绿灯：同一文件 `25/25` 通过；测试 mock 在 `beforeEach` 中显式 reset，避免前序用例的默认 Promise 行为污染 404 场景。
- 新增回归覆盖：completed-only / paused-history-only / active 三分支；确认取消的零 preflight、零动作、无反馈与锁释放；PATCH 404 + reread 404 的草稿保留/输入禁用/零二次写；DELETE 404 + reread 404 的入口移除/零二次删。

### 最终验证

```text
专项：npm.cmd test -- --run tests/trainer-training-plans-flow.test.ts tests/training-plans-api.test.ts
结果：2 files / 27 tests passed

相关：npm.cmd test -- --run tests/trainer-training-plans-flow.test.ts tests/trainer-pages.test.ts tests/router-auth.test.ts tests/trainer-students-assessments-flow.test.ts tests/trainer-record-fulfillment.test.ts tests/trainer-phase8-pages.test.ts
结果：6 files / 89 tests passed

全量：npm.cmd test -- --run
结果：43 files / 521 tests passed

类型：npm.cmd run typecheck
结果：通过

生产构建：npm.cmd run build
结果：通过，Vite 6.4.3，671 modules transformed
```

### 边界确认

- 未修改 T09/T10 `PARTIAL-LIVE-V2` maturity、`pageRegistry` 或 `docs/domain/**`。
- 未进入 F-TRAINER-04。
- 375×812 真实训练师有数据会话人工证据仍保持原遗留，本轮未输入凭据或伪造浏览器事实。

## 总控最终独立复验（2026-08-27）

结论：**逻辑审查通过并封存。** 第二轮三项均已从源码和真实组件回归确认：无 active 且存在历史时可进入新建；PATCH/DELETE 404 且重读失败后保留草稿但锁定全部写入口；取消状态确认零 preflight、零动作、无错误并释放共享锁。T09/T10 继续保持 `PARTIAL-LIVE-V2`，仅因 375×812 真实训练师有数据浏览器证据未补，不以自动化冒充实机。

独立执行结果：

```text
专项：2 files / 27 tests passed
相关：6 files / 89 tests passed
全量：43 files / 521 tests passed
typecheck：通过
production build：通过，Vite 6.4.3 / 671 modules transformed
```

验收边界：未修改 pageRegistry、maturity 或 docs/domain；下一流程可以开始，但本任务浏览器遗留仍按人工证据项保留。
