# 24 学员查看规划、身体评估与已发布报告

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 流程：`F-STUDENT-05`
- 页面：S08 我的训练规划、S09 身体评估历史、S10 已发布阶段报告列表、S11 阶段报告快照详情
- 主链：本人只读规划与进度/关联 completed 档案；本人只读历次体测与私图；本人只读 published 报告版本与不可变 snapshot
- 当前基线：S08–S11=`LIVE-V2`

## 权威输入

- `.scratch/mobile-ui-definition/interaction-flows.md:320-326`
- `.scratch/mobile-ui-definition/pages.md:245-248`
- `.scratch/mobile-ui-definition/backend-ui-input.md:105-130`
- `docs/frontend/page-component-map.md:54-55,119-131`
- `docs/frontend/phase-2-5-backend-contract.md` 的体测、训练规划、阶段报告与私有媒体规则
- `openapi/backend-v2.json` 的 students/assessments、training-plans、stage-reports schema/path
- `CONTEXT.md` 的 Body Assessment、Training Plan、Stage Report 术语
- 已封存 task 08、15、18 中相同后端事实；不得用管理/训练师页面已通过替代学生端组件复验

## 冻结验收要求

1. S08–S11 所有 mount/load/filter/retry/detail/print 函数有 student 硬门槛；其余四角色直挂或直调零请求、零成功。
2. S08 只调用本人训练规划列表，不传 company/student/trainer scope override，完整消费分页；响应 runtime 验证 actor company、正整数 plan/student/trainer identity、日期、状态与字段结构，异常/重复隔离。
3. S08 只读展示 active/paused/completed 历史事实及安全中文状态；不得显示创建、编辑、暂停、恢复、完成或删除动作，不得调用任何 plan 写 API。
4. S08 进度必须来自后端 `progress`，纵深验证 target/completed sessions、封顶百分比、nullable average rating、按周趋势；不得从当前 records 客户端重算或补假 0。
5. S08 linked_records 完整消费其分页事实并只接受同 company/student/plan 的 completed + present|late record；异常、重复、乱序隔离，进入 S07 的链接只使用已验证 record id。不得把首屏 results 当全部记录。
6. S08 选中规划与 route/component reuse 安全；列表后台刷新保留旧合法事实，selected plan 被移除/失效时收敛到权威首项或真实空态，旧请求不得覆盖新结果。
7. S09 先安全解析当前本人 StudentProfile，再用 profile id 读取 assessments 全部分页；账号 id 不等于 StudentProfile id，不得误比较或传 scope override。
8. S09 runtime 验证 assessment id/company/student/recorder/date、身高体重、脊柱/骨盆/肩部体态、柔韧/核心、备注、photos、时间；异常/重复/乱序隔离，按日期稳定倒序。
9. S09 始终只读，五角色中只有 student 本人可发读请求；无新建、编辑、上传、移除或删除入口/调用。不得根据体测数据生成医疗诊断或健康结论。
10. S09 私图只接受 `body_assessment` 私有 reference，通过共享短期 access 组件展示；过期自动重签、单图失败独立重试，reference/永久 URL/技术错误不进 DOM。
11. S09 比较只在两次同口径真实数值存在时展示差异；缺失保持“未记录”，不补 0、不杜撰改善/恶化结论。切换比较对象需 latest-wins，异常一项不拖垮整个时间线。
12. S10 字面读取本人 stage reports `status=published` 并完整消费分页；不得显示 draft、传 student/company override，响应 runtime 验证本人 company/student、published、版本、period、generated_by/published_at/snapshot 摘要。
13. S10 月份只接受真实 `YYYY-MM` 并精确按 published_at 过滤；发布人只能来自已验证本页事实。筛选 single-flight/different-generation latest-wins，后台刷新保留旧合法列表。
14. S10 异常/重复/乱序报告隔离；有异常项不得显示真实空态。版本并存且稳定排序，不把同周期新版本覆盖旧版本；详情链接只使用已验证 report id。
15. S11 route report id 仅正整数，route reuse A→B 清 A，迟到 A 结果/finally 不覆盖 B。只读取本人可见详情，不另查 records/feedback/assessments/dashboard 重算 snapshot。
16. S11 只接受 `status=published` 且 actor company/student、report identity/period/version/generated_by/published_at 合法的报告；draft、错 scope、错 id 与异常顶层事实不进 DOM。
17. S11 snapshot 分区原样展示 schema/generated_at/period、total sessions、四类 attendance 与 nullable rate、rating trend、before/after assessment 全字段与私图、feedback distribution、trainer/student summaries、顶层总结/下阶段建议和版本/发布时间。
18. S11 对 snapshot 各分区独立 runtime 防御：合法分区可保留，异常分区显示稳定不可确认；null/空数组使用准确空态，不补 0、不渲染 HTML、不泄漏 record/feedback/trainer/student 内部 id。
19. S11 学员只读且不可发布、刷新、编辑或撤回。打印仅完整 published snapshot 可用；任一 snapshot warning 时隐藏/硬阻断打印，直接调用函数也不得 `window.print()`。
20. 四页 loading/background/error/partial/empty/retry 分层；404/403/network/5xx 用稳定安全文案，后端动态 message/code/HTML、HTTP/API/OpenAPI/V1/V2 与 Sxx 页面号不进入 DOM。
21. 自动化覆盖五角色、精确参数/分页、runtime parser、异常与重复、single-flight/latest-wins、S08 progress/linked records、S09 本人解析/只读/私图/比较、S10 published-only/version、S11 route reuse/冻结分区/打印门槛及零写 API。
22. 375×812 有数据 student 人工链：S01/资料入口→S08/S09/S10→S11；长规划、趋势、两次完整体测与照片、多版本报告、null/partial、键盘/触控/底栏、无横向滚动。无可接管 student 会话时明确留人工项，不得切号或用空态冒充。

## 执行边界

先只读交接当前真实调用链、后端合同、状态机和已有测试，逐条给 P0/P1/P2；禁止修改业务代码、测试、maturity/pageRegistry、`docs/domain/**`，禁止进入 F-STUDENT-06。无 student 浏览器会话时不得登出、切号或输入凭据。

## 前端首轮只读交接（2026-08-28）

### 结论

F-STUDENT-05 当前**逻辑审查不通过**。S08–S11 的 API 字面方向和只读外观基本正确：规划列表不传 scope、体测先解析本人 profile、报告列表固定 `status=published`，四页都没有业务写按钮；但实现仍是未做 runtime 防御的最小 happy path。四页均缺少函数级 student 门槛，S08 只消费关联档案前 20 条，S09 不校验体测/私图且没有比较，S10 无 parser/筛选竞态，S11 对 published 响应几乎完全信任并无条件打印。pageRegistry/docs 的 `LIVE-V2` 是当前冻结标记，不能替代本次 student 组件逻辑验收。本轮严格只读，未修改业务代码、测试、maturity、pageRegistry 或 `docs/domain/**`，未进入 F-STUDENT-06。

### 当前真实调用链与后端合同

#### S08 本人训练规划

- 路由 `/student/training-plans` 装配 `views/student/TrainingPlan.vue`，registry 为 student-only live。组件 `onMounted(load)` 后调用 `trainingPlansApi.list()`；wrapper 经 `getAllPages('training-plans/')` 完整消费规划列表分页，未传 company/student/trainer override。
- 后端 `_visible_plans()` 对 student 固定 `student__account_id=actor.id`；列表允许 `student_id/trainer_id/status/page`，但页面不传任何筛选。
- list 成功后页面选 active，否则第一项；`choose(id)` 调 `GET /api/training-plans/{id}/?linked_records_limit=20&linked_records_offset=0`，把详情替换回本地 plans。
- 后端 detail 的 `linked_records` 是独立 offset/limit 分页，最大 100；student 只返回 completed record。当前页面固定只取 offset 0 的 20 条，完全不根据 `total` 继续读取。
- 后端 `progress` 是服务端聚合事实，含 target/completed/progress percentage/nullable average/rating trend。页面直接显示前三者和 average，没有客户端重算，这是正确方向；但完全不显示/校验 `rating_trend`，也不校验进度数值关系。
- 页面只有历史选择按钮，无 create/edit/pause/resume/complete/delete 调用，这一只读边界真实成立。

#### S09 本人体测与私图

- 路由 `/student/assessments` 装配 `AssessmentHistory.vue`。`load()` 先调用共享 `useCurrentStudent().loadCurrentStudent()`，内部 `studentsApi.getList()` 无参数且完整分页；只要求返回数量恰好 1，未校验 auth role、actor company、profile.account.id 或 profile status。
- profile 存在后调用 `assessmentsApi.getList(profile.id)`，字面为 `GET /api/students/{student_id}/assessments/` 并完整消费分页；没有 scope query。后端先用 `visible_students(actor)` 授权 student 本人，再返回该 StudentProfile 的全部 assessment。
- 页面仅按 `assess_date` 字符串倒序，直接渲染 recorder、柔韧、核心、体重、photos、notes；未渲染 height、脊柱/骨盆/肩部体态，也没有两次评估比较。
- 图片逐 reference 使用 `PrivateMediaImage` 调 `GET /api/media/access/?reference=...`，组件会在 expires_at 前 15 秒重读并支持单图错误点击重试；但页面未验证 assessment photos 是合法私有 reference，组件也未验证 access 响应的 reference、purpose=`body_assessment`、state、URL 或最长 5 分钟，且异步旧 reference 响应可覆盖新 reference。
- 页面没有新建、编辑、上传、移除、删除入口或调用，也不生成诊断结论；只读方向成立。

#### S10 published 报告列表

- 路由 `/student/reports` 装配 `ReportList.vue`。`onMounted(load)` 字面调用 `stageReportsApi.list({status:'published'})`，wrapper 完整分页；不传 student/company override。
- 后端 `_visible_reports()` 已对 student 固定本人且只含 published；前端再次传 published，方向正确。
- 月份和发布人都是本地 computed filter：月份用 `published_at?.startsWith(month)`，发布人来自原始响应 `generated_by_id/name`。没有真实 `YYYY-MM` 硬校验、single-flight/generation、后台 preserve 或 runtime parser。
- 列表直接使用原始 id、period、version、generated_by、published_at 生成 DOM 和详情链接；无 company/student/published/snapshot 摘要校验，无异常/重复隔离和稳定版本排序。

#### S11 published 不可变快照

- 路由 `/student/reports/:id` 装配 `ReportDetail.vue`。id 仅 `String(route.params.id)`，mount 时调用 `GET /api/stage-reports/{id}/`；只检查 `item.status==='published'`，不 watch route。
- 后端 detail 使用 `_visible_reports()`，student 只能得到本人 published report；已发布报告的写命令不可修改/刷新，UI 也没有 update/refresh/publish/unpublish 控件，冻结只读方向成立。
- 页面不另查 records/feedback/assessments/dashboard，直接读 snapshot，符合“不重算”方向；但只展示顶层 period/generated_by/version、total、attendance rate、评分趋势、简化体测 before/after、trainer comment 和 next advice。
- 缺失 snapshot schema/generated_at/内层 period、present/late/absent/leave 独立完整口径、assessment height/三姿态/photos/notes、feedback distribution、trainer/student summaries；没有分区 runtime/warning。
- `printReport()` 无任何 role、report、published 或 warning 门槛，直接 `window.print()`；按钮对任意已赋值的 published 对象始终出现，异常 snapshot 也可打印。

### 22 条逐项核对

1. **不满足，P0。** S08–S11 均未使用 auth store；mount/load/choose/retry/print 函数没有 student 纵深。四种非 student 直接挂载会发请求；S11 直接调用 `printReport` 必然打印。router meta 不能替代函数门槛。
2. **部分满足，P0。** S08 list 字面无 scope override且完整分页；但响应零 runtime 校验，错 company、非法 id/status/date/结构、重复项均进入本地事实。
3. **只读动作满足，runtime 不满足，P1。** active/paused/completed 仅通过本地映射显示中文，页面无任何写按钮/API；未知状态可能显示空标签，原始异常计划仍可进入 DOM。
4. **部分满足，P0。** progress 直接取服务端，没有 records 重算或补假 0；但 target/completed/百分比/average/trend 均未验证，百分比未校验 0–100/封顶，rating trend 完全不显示。
5. **不满足，P0。** detail 固定 limit 20/offset 0，`total>20` 时丢失后页；linked record 不校验 id/date/session/rating/completed/present|late、重复/顺序，也没有 company/student/plan 绑定防御。详情链接直接用未验证 id。
6. **不满足，P0。** `choose` 先写 selectedId 再请求，无 role/id/single-flight/generation；A/B 乱序会覆盖。list reload 先清/覆盖 plans，不保留旧事实；selected 失效仅 computed 偶然 fallback，selectedId 未收敛，旧 choose 可重新写回。
7. **部分满足，P0。** S09 确实先取单一 profile 再传 profile.id，未误用 account id且无 scope override；但共享 helper 只验数量，不验 student role、actor company/account identity/status，非 student 也会请求 students 和 assessments。
8. **不满足，P0。** Assessment 无 runtime parser；id/company/student/recorder/date/数值范围/姿态/照片/时间、重复和真实日期均未验证，仅字符串排序。
9. **UI 只读满足，权限不满足，P0/P1。** 页面无写入口/API，也无医疗诊断；但四种非 student 直挂仍能发本人解析与 assessment 读请求，完全依赖后端拒绝。
10. **部分组件能力、流程不满足，P0。** 有短期重签和单图失败重试，reference 不以文本显示；但无 body_assessment purpose/access runtime 校验，无异步 generation，错误或异常 access 可能显示错图/长期地址。
11. **不满足，P0。** S09 没有比较选择、比较计算或 latest-wins；只显示每条单值。缺失值用 `—`，未补 0，这一点正确；异常一项会未经隔离直接进入整条时间线。
12. **字面请求满足，P0。** S10 固定 `{status:'published'}`、完整分页且不传 scope override；但无 actor/company/student/published/version/period/generated_by/published_at/snapshot 摘要 parser，draft/错 scope 异常响应照样渲染。
13. **不满足，P0。** month 没有函数硬校验，仅客户端 `startsWith`；发布人选项也来自未验证响应。load 没有 single-flight/latest-wins/background preserve，filter 本身无请求代次概念。
14. **不满足，P0。** 无异常/重复/乱序隔离；同周期版本不显式稳定排序，完全依赖后端返回。异常全被接收，所以可显示假空态或用未验证 id 建详情链接。
15. **不满足，P0。** S11 id 接受 0/负数/浮点/文本并发 GET；只 onMounted，不处理 A→B route reuse，A 内容和迟到响应可留在 B 标题下。它确实不另查其它事实重算 snapshot。
16. **不满足，P0。** 只验 status published；不验 report id、actor company/student、period、version、generated_by、published_at。错 scope或异常 published 对象进入 DOM。
17. **不满足，P0。** 页面只展示冻结 snapshot 的少数分区，缺失 schema/generated/inner period、四类出勤独立值、完整 assessment/private photos、feedback distribution 与两类 summary；顶层总结/建议和版本时间有展示。
18. **不满足，P0。** 没有任何 snapshot 分区 parser/隔离/warning；null 只在 assessment/attendance rate/空 trend 有部分文案。异常子对象可能导致渲染异常或把技术值写入 DOM；未渲染 summaries 因而暂时不会泄漏其中内部 id，但属于缺功能而非安全验证。
19. **只读写动作满足，打印门槛不满足，P0。** 无发布/刷新/编辑/撤回；`printReport` 无条件打印，异常、draft、无 report、非 student 直接调用均不能阻断。
20. **不满足，P0/P1。** 四页只有初始 loading/error/empty 的粗粒度；无 background/partial/latest retry 分层。动态后端 message/code 目前未直接插入 DOM，常见网络/403/404有部分安全文案；S09 无可执行 retry，S08 detail 错误与 list 混用，技术对象可经未经 parser 的业务字段进入 DOM。
21. **不满足，P0。** 现有 student 自动化主要为 S08/S10/S11/S09 各一条 happy-path smoke；API 测试只证明字面路径/空 action body；router 测试只证明 meta。没有五角色、runtime、分页后页、竞态、partial、private purpose、比较、route reuse、snapshot 分区和打印硬门槛回归，也未断言 student 四页零写 API。
22. **人工待验，P2。** 当前没有可接管 student 有数据浏览器会话；遵令未登出、切号或输入凭据。375×812 的 S01/资料入口→S08/S09/S10→S11、长规划和趋势、两次完整体测与照片、多版本、null/partial、打印、触控/底栏/横向滚动均待人工补证。

### 现有自动化与独立只读验证

运行：

`npm.cmd test -- --run tests/student-pages.test.ts tests/student-management-flow.test.ts tests/training-plans-api.test.ts tests/reports-api.test.ts tests/media-api.test.ts tests/router-auth.test.ts --reporter=dot --silent=passed-only`

结果：**6 files / 73 tests passed**。这些测试证明当前 student smoke、管理/训练师已封存组件、API wrapper 字面路径和 router meta，不证明本任务 student 组件的 22 条逻辑状态机。测试进程打印仓库既有远期媒体计时器 `TimeoutOverflowWarning`，无失败。

`npm.cmd run typecheck`：**通过**。

### 缺口分级与成熟度判断

- **P0：** 四页函数级 student 门槛；S08 plan/progress/linked parser、完整 linked pagination、选择/刷新竞态；S09本人 profile 纵深、assessment parser、完整字段与比较、私图 purpose/access generation；S10 published report parser、月份/版本/竞态/partial；S11 positive route/reuse、顶层和分区 parser、完整 snapshot/private photos、warning 与打印硬门槛。
- **P1：** loading/background/error/partial/empty/retry 细分；稳定排序/选中项收敛；准确中文 null/异常文案；安全的长期媒体计时器。
- **P2：** 375×812 student 有数据人工主链。
- **成熟度：** pageRegistry、pages 和 page-component-map 当前均为 S08–S11 `LIVE-V2`，本轮遵令不改；但当前源码与测试不足以通过 F-STUDENT-05 逻辑验收，应保持 `ready-for-review / readonly-complete`，等待总控下发定向整改。

## 总控第一次整改边界（2026-08-28）

只读结论与源码一致，授权在 task24 内定向整改 S08–S11，并可新增 student 专用 runtime helper；共享 `PrivateMediaImage` 仅允许做向后兼容的 expected purpose/response identity/generation 加固并跑全体使用方回归。不得修改 maturity/pageRegistry/docs/domain，不得进入 F-STUDENT-06。

合同澄清：TrainingPlan 的 `linked_records.results` 摘要本身不含 company/student/plan/attendance_status，前端不得虚构这些字段。S08 应以已验证的 plan detail identity/company/student 为容器真源，只验证摘要合同中实际存在的 id、completed、真实日期、session/rating/theme、重复与稳定顺序，并按 `total/limit/offset` 逐页合并；每一页返回的 plan 顶层 identity/scope 必须与首读一致。

第一轮实现重点：

1. 四页函数级 student 门槛、safe error、首次/后台/partial/empty/retry 与 generation/single-flight。
2. S08 plan/progress parser、全部 linked records offset 分页、选择竞态/失效收敛、趋势和 null 口径，只读零写。
3. S09 actor↔StudentProfile account/company 纵深、assessment parser/完整字段、两次同口径比较、`body_assessment` 私图短期 access identity/purpose/generation，只读零写。
4. S10 published-only parser、真实月份、发布人来自合法事实、版本并存稳定排序与异常隔离。
5. S11 positive route/reuse、published 顶层和 snapshot 分区防御、完整冻结字段/私图、warning 打印硬门槛；不得另查当前业务事实。
6. 先用真实组件测试形成 RED，再实现 GREEN；覆盖五角色与所有零写 API。完成后回传专项/相关/全量/typecheck/build 并停止等待独立复验。

## 前端第一轮定向整改交接（2026-08-28）

### 结论与边界

已仅在 F-STUDENT-05 范围完成 S08–S11 逻辑闭环，并新增一个 student 专用 runtime helper。共享 `PrivateMediaImage` 只增加了可选 `expectedPurpose`、在该严格模式下的 response identity/purpose/短期地址校验，以及所有模式共用的异步 generation 防旧响应覆盖；未传新 prop 的既有调用保持兼容。未修改 maturity、pageRegistry、`docs/domain/**`，未进入 F-STUDENT-06，四页保持零业务写。

### 修改文件

- `frontend/src/views/student/studentGrowthFlow.ts`：新增真实日期/月、角色、本人档案、规划/进度/关联档案、体测、报告列表、报告顶层和 snapshot 分区 runtime parser；稳定安全读错误映射。
- `frontend/src/views/student/TrainingPlan.vue`：函数级 student 门槛；规划列表与详情分层；single-flight/generation；服务端 progress 与周趋势；按返回 `total/limit/offset` 读取全部 linked records；逐页 plan identity/company/student/trainer 一致；异常/重复隔离、稳定排序、选择失效收敛和后台保留。
- `frontend/src/views/student/AssessmentHistory.vue`：actor account↔唯一 active StudentProfile/company 纵深；assessment 完整字段 parser、稳定倒序、异常隔离；身高/体重/三姿态/评分/备注完整展示；两次真实数值差异，不补 0、不作医疗结论；私图固定 `expected-purpose="body_assessment"`。
- `frontend/src/views/student/ReportList.vue`：固定 `{status:'published'}`；published report/snapshot 摘要 parser；真实月份校验；合法发布人选项；重复/混合 student scope 防御、版本并存稳定排序；首次/后台/错误/partial/empty 分层。
- `frontend/src/views/student/ReportDetail.vue`：正整数 route、A→B 清旧及 generation；published 顶层 identity/company/student/period/version/parser；冻结 snapshot 的 schema/generated/period、出勤、评分、完整体测与私图、反馈分布、训练师/学员摘要逐分区隔离；warning 时按钮隐藏且函数直调零 print；不读取其它当前业务事实。
- `frontend/src/components/common/PrivateMediaImage.vue`：向后兼容加固。显式 expected purpose 的 S09/S11 验证 reference、purpose、available、URL 和最长五分钟有效期；reference/purpose/thumbnail 变化与卸载均废弃旧 generation。
- `frontend/tests/student-plans-assessments-reports-flow.test.ts`：新增 S08–S11 真实组件与共享私图专项 15 项。

### 22 条整改结果摘要

1. 五角色：四种非 student 直挂/直调零规划、profile、assessment、report 请求且零 print；student 才能 load/filter/retry/detail/print。
2. S08 list 仍严格无 scope 参数；runtime 验证 company 与正整数 plan/student/trainer identity、日期、三状态、文本、时间和重复。混合 student scope 不进入正常 DOM。
3. S08 只展示进行中/已暂停/已完成，测试同时断言 create/update/pause/resume/complete/remove 全部零调用。
4. progress 仅消费服务端 target/completed/0–100 percentage/nullable rating/weekly trend，不从 records 重算、不补假 0。
5. linked page 首读 limit 100，后续严格沿服务端 limit/offset 直到 total；每页顶层 scope 和 total 一致。摘要只验证合同实际包含的 id、真实日期、theme、session、rating、completed，未虚构 company/student/attendance 字段。
6. S08 detail 与 list 各自 generation；A/B 乱序、跨选择迟到响应均不覆盖；selected 被权威列表移除时回 active/首项或真实空态；同一事实后台刷新保留旧合法内容。
7. S09 只在 users 响应总数恰好 1 且 profile.account.id=actor.id、company 相同、两级 active 时读取 assessments；明确不把 account id 当 StudentProfile id。
8. assessment 对全部冻结字段、照片引用、真实日期/时间、数值范围与 recorder 做 runtime；异常/重复单项隔离并安全提示。
9. S09 无 form/业务写；create/update 专项断言零调用；用户可见文案明确无医疗诊断。
10. 体测图片只通过私有 access 组件，严格 body_assessment；错误 identity/purpose/过长或失效地址不进入 DOM；旧 reference 响应不能覆盖新图，单图可重试。
11. 比较只在两侧均为真实 number 时显示差异，null 为“未记录”，不输出改善/恶化判断。
12. S10 精确调用 `stageReportsApi.list({status:'published'})`，完整分页仍由 wrapper 完成；parser 拒绝 draft、错 company、错 nested identity、非法版本/period/published_at/snapshot 摘要。
13. 月份仅接受真实 `YYYY-MM`，非法本地值零新增请求；发布人只取合法列表事实；load single-flight、generation 与后台 preserve 已落盘。
14. 异常、重复、混合 student scope 隔离；有异常显示 partial 而非空态；按 published_at→version→id 稳定排序，版本不相互覆盖。
15. S11 非正整数 route 零 GET；route A→B 立即清 A，迟到 A 响应和 finally 不覆盖 B。
16. detail 顶层只接受 expected id、actor company、单一 student identity、published、版本、period、generated_by、published_at 与安全摘要文本。
17. snapshot 所有冻结分区均已展示，体测照片使用 body_assessment 短期 access；页面没有 records/feedback/assessment/dashboard 重读或客户端重算。
18. attendance、trend、assessment comparison、feedback distribution、trainer/student summaries 独立 parser；坏分区只显示固定“无法确认”，其他合法冻结事实保留；内部 record/feedback/trainer/student id 不渲染。
19. S11 无发布/刷新/编辑/撤回；任一 warning 时显示稳定不可打印说明、隐藏按钮，`printReport()` 函数直调也零 `window.print()`。
20. 四页均区分首次 loading、后台 refreshing、稳定 error、partial warning、真实 empty 与 retry；动态 message/details/code/HTML 不进 DOM。
21. 新专项覆盖五角色、精确参数/后页、runtime/异常/重复、乱序、route reuse、私图 identity/generation、完整 snapshot/打印门槛和所有零写 API。
22. 当前没有可接管的 student 有数据会话；未登出、切号或输入凭据。375×812 S01/资料入口→S08/S09/S10→S11 的长规划、趋势、完整体测照片、多版本、null/partial、触控/底栏/横向滚动仍保留人工补证。

### TDD 与验证证据

- RED（实现前保存）：`tests/student-plans-assessments-reports-flow.test.ts` 初版 **1 file / 11 tests：1 passed、10 failed**。失败精确覆盖非 student 仍请求、linked 只读前 20、S09 缺字段/本人纵深、S10 无排序隔离、S11 缺分区与无条件打印。
- GREEN 专项：`npm.cmd test -- --run tests/student-plans-assessments-reports-flow.test.ts --reporter=dot --silent=passed-only` → **1 file / 15 tests passed**。
- 相关与共享私图全体使用方回归：`student-plans-assessments-reports-flow + student-pages + student-management-flow + training-plans-api + reports-api + media-api + private-media-uploader + trainer-feedback-reports-flow + admin-teaching-results-flow` → **9 files / 110 tests passed**。
- 全量：`npm.cmd test -- --run --reporter=dot --silent=passed-only` → **56 files / 733 tests passed**。
- `npm.cmd run typecheck` → **通过**。
- `npm.cmd run build` → **通过，Vite 6.4.3，690 modules transformed**。
- 静态零写扫描：S08–S11 生产组件对 plan/assessment/report write methods **0 命中**；本次修改范围对 maturity/pageRegistry/docs/domain 引用 **0 命中**。

### 遗留

- 仅 P2 人工视觉：无可接管 student 有数据会话，375×812 主链仍待后续在合法学员会话中补证。本轮没有使用空态冒充有数据主链。
- 代码与自动化已完成，等待总控独立复验；未自行改动 S08–S11 的既有 `LIVE-V2` 成熟度。

## 总控第一次独立复验（2026-08-28）

结论：首轮实现覆盖面明显提升，但尚不能封存；源码复验发现以下真实状态语义缺口，需第二轮定向整改。

1. **P0/P1 — S08 partial warning 被详情加载清掉，且全异常同时显示真空态。** `load()` 在规划列表有 invalid 时写入 warning，随后 `choose()` 开头立即 `warning=''`，所以“一个合法+一个异常”的列表不会保留 partial 提示。若全部计划异常，模板只判断 `!plans.length&&!error`，会同时显示“部分规划无法确认”和“暂无训练规划”，把无法确认误报为真实空。
2. **P1 — S09 全异常同样误报真实空。** assessments 原始非空但全部 invalid 时，warning 与“暂时没有身体评估记录”同时出现。真实 empty 必须仅在原始列表合法且确为空时出现；partial/all-invalid 应分别表达。
3. **P0/P1 — S08 progress 只做范围校验，没有验证服务端派生关系。** 合同下 date range 与每周频次保证 `target_sessions>0`；当前仍接受 target=0、completed/trend 汇总不一致、乱序周趋势以及与 completed/target 不一致的 progress percentage，可能展示自相矛盾的规划进度。应按后端冻结的 ceil-week 目标与 0.1 四舍五入/100 封顶口径验证，至少保证趋势严格升序且 completed 汇总一致。
4. **P1 — linked_records 分页信封可接受越界页。** 当前未验证 `results.length<=limit`、`offset+results.length<=total`，也未要求后页 echo 的 limit 与请求一致；伪造 `total=1/results=2` 可把超额记录进入 DOM。补分页越界/变 limit/重复回归。
5. **P1 — S11 snapshot 内部一致性不足。** `schema_version` 接受任意正数而冻结合同为 1；attendance_rate 只验 0–100，不验 total=0 时 null、非零时等于 `(present+late)/total` 的 0.1 四舍五入口径；rating trend 只去重不验严格日期升序。异常分区应 warning 并阻断打印。
6. **P1 — S11 旧快照在当前重读失败/解析失败时仍可打印。** 同 route 已有合法 snapshot 后再次 `load()`，若网络失败或新响应顶层不可确认，旧 report/snapshot 仍在且 `printable` 不看 refreshing/error，按钮继续可用。允许保留旧内容作背景事实，但当前无法确认时必须硬阻断打印，恢复成功后再开放。
7. **P1 — 严格私图尚未验证图片 MIME/大小。** `expectedPurpose` 模式已验 reference/purpose/state/TTL/URL，但仍接受 `video/*` 或超 10MiB access 响应作为体测图片。严格模式需白名单 JPEG/PNG/WebP、file_size>0且<=10MiB，并补错 MIME/大小不进 img 的回归。

第二轮边界：只修改 `studentGrowthFlow.ts`、S08/S09/S11 必要状态、向后兼容的 `PrivateMediaImage` 严格模式及 task24 专项测试；S10 仅在需要保持现有回归时调整。补真实组件/函数回归覆盖上述七组，保持已有 15 项与所有共享图片使用方不退化。不得改 maturity/pageRegistry/docs/domain，不得进入 F-STUDENT-06。

## 前端第二轮定向整改交接（2026-08-28）

### 结论

总控第一次独立复验指出的 7 组缺口均已在 task24 边界内完成 TDD 修复。原有 15 项专项全部保持通过，新增 10 项真实组件/共享私图行为回归后专项为 25/25。未修改 S10 生产逻辑、maturity、pageRegistry 或 `docs/domain/**`，未进入 F-STUDENT-06。

### 七组逐项结果

1. **S08 warning 分区与异常空态：** `TrainingPlan.vue` 将列表 `listWarning` 与详情 `detailWarning` 独立保存；`choose()` 不再清除列表 partial。raw 非空且零合法 plan 时显示“规划数据无法确认”和可执行重试，不再同时显示“暂无训练规划”。一个合法加一个异常时列表 partial 在详情成功后仍保留。
2. **S09 全异常状态：** raw assessment 非空且零合法项时显示固定“评估数据无法确认”和重试，真实 empty 仅在 raw 确为空且无 warning 时出现；异常动态字段不进 DOM。
3. **S08 progress 派生关系：** `studentGrowthFlow.ts` 以真实 inclusive date span 计算 `ceil(days/7) * target_frequency_per_week`，要求 target_sessions 精确一致且大于 0；percentage 必须等于 `completed/target` 的 0.1 `ROUND_HALF_UP` 并封顶 100；weekly trend 日期严格升序，周 completed 合计必须等于总 completed。任一矛盾将整个 plan 隔离。
4. **linked_records 分页信封：** 每页要求 `results.length <= limit`、`offset + results.length <= total`；后页返回 limit 必须与实际请求 limit 一致，offset、total 和 plan identity/scope 继续保持一致。越界页、后页变 limit、零进展均安全失败且不提交暂存记录；重复 record 继续单项隔离并给 detail partial。
5. **S11 snapshot 一致性：** 顶层 schema_version 仅接受冻结值 1；attendance counts 先满足总和，total=0 时 rate 必须 null，total>0 时 rate 必须精确等于 `(present+late)/total` 的 0.1 `ROUND_HALF_UP`；rating trend 日期严格升序。坏 attendance/rating 分区独立 warning，其他合法冻结分区保留且打印阻断。
6. **S11 当前确认状态打印门槛：** `printable` 现在同时要求非 loading、非 refreshing、无当前 error、合法 published report/snapshot 且无 warning。同 route 背景刷新仍保留旧快照用于阅读，但请求中、网络失败、顶层/解析失败阶段按钮隐藏且函数直调零 print；只有合法重读成功、error 清除后恢复打印。
7. **严格私图 MIME/大小：** `PrivateMediaImage` 仅在显式 expectedPurpose 严格模式下额外要求 content_type 为 JPEG/PNG/WebP、file_size 为整数且 `>0 && <=10 MiB`。错误 MIME、空文件、超限文件不生成 img；未传 expectedPurpose 的既有调用保持兼容。原 reference/purpose/state/TTL/URL/generation 校验继续成立。

### TDD 与验证

- 第二轮 RED（实现前保存）：专项扩展为 **1 file / 25 tests，其中 15 passed、10 failed**。失败覆盖列表 partial 丢失、两类全异常假空态、矛盾 progress、分页越界/变 limit、错误 MIME/大小、snapshot rate/顺序/schema 与旧快照错误期仍可打印。
- 第二轮 GREEN 专项：`npm.cmd test -- --run tests/student-plans-assessments-reports-flow.test.ts --reporter=dot --silent=passed-only` → **1 file / 25 tests passed**。
- 相关与共享私图全使用方回归：`student-plans-assessments-reports-flow + student-pages + student-management-flow + training-plans-api + reports-api + media-api + private-media-uploader + trainer-feedback-reports-flow + admin-teaching-results-flow` → **9 files / 120 tests passed**。
- 全量：`npm.cmd test -- --run --reporter=dot --silent=passed-only` → **56 files / 743 tests passed**。
- `npm.cmd run typecheck` → **通过**。
- `npm.cmd run build` → **通过，Vite 6.4.3，690 modules transformed**。

### 遗留与状态

- 自动化与生产构建均已完成，继续等待总控独立复验。
- 仅保留既有 P2：当前无可接管 student 有数据会话，375×812 主链仍需后续合法学员会话人工补证；本轮未登出、切号或输入凭据。

## 总控第二次独立复验（2026-08-28）

第二轮 7 项均已按源码和 `9 files / 120 tests` 独立相关回归确认，但状态分层尚有一个共同 P1，需最后定向收口：

- **后台刷新收到 raw 非空但零合法事实时，不应抹掉旧合法事实。** S08、S09、S10 当前都先把解析后的空数组赋给页面，再显示“数据无法确认/部分无法确认”。首次加载时这是正确的全异常状态；但若页面已有一组已验证事实，后台刷新返回全 malformed 或混合 student scope，现实现会清空旧内容。任务第 6/20 条要求后台刷新保留旧合法事实；全异常响应不能证明服务端真实变空，因此应保留旧 facts/selected/filter choices，显示稳定 warning/error 和重试。只有 raw 真实空数组（且响应结构合法）才可权威收敛为真实空并清旧。

第三轮边界：仅调整 S08/S09/S10 的 list commit 时机和 task24 专项测试；新增三页“先成功、后 raw 非空全异常”的真实组件回归，断言旧合法 DOM 保留、异常动态值不进 DOM、显示不可确认提示、可重试，且真正 `[]` 仍清旧进入真实空态。不得触碰其它逻辑、maturity/pageRegistry/docs/domain，不得进入 F-STUDENT-06。

## 前端第三轮定向整改交接（2026-08-28）

### 结论

总控第二次独立复验指出的共同 P1 已在限定范围内收口。S08、S09、S10 现在均先在局部变量中完成列表解析和范围核验，仅在能够确认权威事实时提交页面状态：raw 非空但零合法或混合 student scope 时保留已有合法 facts、selected 与合法筛选选项，显示固定不可确认提示和重试；只有权威 raw `[]` 才清空旧事实并进入真实 empty。异常响应中的动态 title、mobile 等技术值不会进入 DOM。

### 三页 commit 时机

1. **S08 `TrainingPlan.vue`：** raw 非空且零合法时不再提交空 `plans`；已有规划、当前选择和详情保持不变，列表层 `listWarning` 与重试入口可见。混合 student scope 采用同一不可确认路径。raw `[]` 才提交空列表、清 selected/detail，并显示真实“暂无训练规划”。
2. **S09 `AssessmentHistory.vue`：** assessment 先局部解析、排序；raw 非空且零合法时保留已有 assessments 和比较选择，显示固定“评估数据无法确认，请重试”。raw `[]` 才提交空列表并清理失效比较选择，显示真实空态。
3. **S10 `ReportList.vue`：** report 先局部解析、排序并核验单一 student scope；全 malformed 或混合 scope 不提交空数组，保留已有 reports 与发布人筛选，显示固定不可确认错误和重试。raw `[]` 才清空旧报告，并按权威空结果清理失效筛选、显示真实空态。

### TDD 与验证

- 第三轮 RED（实现前保存）：专项扩展为 **1 file / 28 tests，其中 25 passed、3 failed**；三个失败分别证明 S08/S09/S10 会在异常非空后台刷新时错误清除旧合法事实。
- 第三轮 GREEN 专项：`npm.cmd test -- --run tests/student-plans-assessments-reports-flow.test.ts --reporter=dot --silent=passed-only` → **1 file / 28 tests passed**。三页均覆盖“先成功 → 后全异常或混合 scope → 保留旧事实并安全提示 → 重试恢复 → 真正 `[]` 清旧”。
- 相关与共享私图全使用方回归：`student-plans-assessments-reports-flow + student-pages + student-management-flow + training-plans-api + reports-api + media-api + private-media-uploader + trainer-feedback-reports-flow + admin-teaching-results-flow` → **9 files / 123 tests passed**。
- 全量：`npm.cmd test -- --run --reporter=dot --silent=passed-only` → **56 files / 746 tests passed**。
- `npm.cmd run typecheck` → **通过**。
- `npm.cmd run build` → **通过，Vite 6.4.3，690 modules transformed**。

### 边界与遗留

- 本轮仅修改 S08/S09/S10 列表提交时机及 task24 专项测试；未修改其它业务逻辑、maturity、pageRegistry 或 `docs/domain/**`，未进入 F-STUDENT-06。
- 仍仅保留既有 P2 人工视觉项：当前无可接管 student 有数据会话，375×812 主链待后续合法学员会话补证；本轮未登出、切号或输入凭据。

## 总控最终独立复验与封存（2026-08-28）

结论：三轮整改后的源码、状态机与自动化均满足 task24 冻结逻辑要求，F-STUDENT-05 封存为 `ready-for-human / resolved`。

总控独立验证：

- 相关与共享私图使用方：`9 files / 123 tests passed`。
- 全量：`56 files / 746 tests passed`。
- `npm.cmd run typecheck`：通过。
- `npm.cmd run build`：通过，Vite 6.4.3，`690 modules transformed`。

最终确认：S08 linked 分页与进度派生、S09 本人只读体测/比较/严格私图、S10 published-only 版本列表、S11 分区冻结快照与打印门槛均已形成真实组件回归；三页列表在非空全异常后台刷新时保留旧合法事实，仅权威 `[]` 收敛为真实空。四页无业务写入口或调用。

人工遗留：没有可接管的 student 有数据浏览器会话，375×812 长规划、完整体测照片、多版本报告与打印视觉仍待合法会话补证；未以 company_admin 或空态替代。
