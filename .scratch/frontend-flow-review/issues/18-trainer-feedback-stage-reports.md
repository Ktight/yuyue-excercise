# 18 教练反馈收件箱与阶段报告

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 流程：`F-TRAINER-06`
- 页面：T16 学员反馈收件箱、T17 阶段报告列表、T18 报告预览/草稿编辑、T19 报告详情/刷新/发布/打印
- 主链：`T16 只读反馈 -> T17 选择报告 -> T18 对当前负责学员生成实时预览并保存独立草稿 -> T19 草稿刷新/编辑/一次发布 -> published 永久只读并可打印`
- 当前基线：T16–T19 为 `LIVE-V2`
- 不在本任务：S07 学员写反馈、ADM37–ADM40 管理监督、S10–S11 学员读报告、T20、修改 pageRegistry/maturity/docs/domain

## 权威输入

- `CONTEXT.md`
- `docs/frontend/phase-2-5-backend-contract.md` 的反馈、阶段报告、错误合同与私有图片规则
- `docs/frontend/page-component-map.md`
- `.scratch/mobile-ui-definition/pages.md`
- `.scratch/mobile-ui-definition/interaction-flows.md` 的 `F-TRAINER-06`
- `.scratch/mobile-ui-definition/interaction-map.md`
- `openapi/backend-v2.json`
- 已封存 task 16 的 T13 反馈只读分区与课时身份事实；必须重新核对当前实现，不能以旧结论代替本流程验收
- 用户手机稿只作 375px 视觉层级参考，不作权限、数据或 API 合同证据

## 必须成立的流程

1. T16–T19 组件函数级仅 trainer；五角色直接挂载时非 trainer 对 feedback、stage reports、students、assessments/records 等业务端点零读写，全部写函数也硬短路。
2. T16 只读展示本人授课场次或当前负责学员的唯一反馈；响应须核对当前公司、feedback/class_record/student 绑定及本人授课/负责关系。异常跨公司、错 record/student、重复同 record、未知 feeling 不进正常 DOM，绝无 create/update/delete 动作。
3. T16 筛选只使用 OpenAPI 声明的 student_id/trainer_id/feeling/has_photos；学员筛选来自真实可见负责学员，不暴露内部 ID。感受、是否有图、本人授课/负责范围语义清晰；筛选请求 latest-wins。
4. T16 核心反馈、负责学员引用、私有照片分别有 loading/background/error/retry；引用或单图失败不抹掉已成功反馈。照片只通过私有短期引用组件渲染，失败/过期可重取，不产生永久 URL 输入、公开链接、日志或 HTML 注入。
5. T17 只列当前权限范围内真实报告；响应核对当前公司、student、generated_by、status/version/period 合法性，异常他人/错公司/未知 status 不进可操作 DOM。draft 进入 T19 可维护详情，published 进入不可变详情。
6. T17 筛选只用合同 status/student_id/trainer_id；学员来自当前负责学员，不能自由输入内部 ID。列表/引用分区 loading/background/error/retry/latest-wins，首次空态与筛选无结果分开，后台失败保留旧列表。
7. T18 create 只能选择当前 trainer 的当前负责且 active 学员；学生列表异常跨公司/他人负责/停用项过滤。日期完整、start<=end<=today，文本与合同长度函数硬校验；注入 student id、非法日期零 preview/create。
8. 预览是纯 GET `/api/stage-reports/preview/`，query 精确为 student_id/start_date/end_date；函数防重复、快速学员/日期变化 latest-wins。预览必须绑定当前参数身份，参数变化后旧快照明确失效或标记过期，不能把 A/旧区间快照当 B/新区间预览。
9. create body 只含 student_id/start_date/end_date/trainer_comment/next_stage_advice；保存草稿前重读当前负责学员事实并复核日期。预览和保存是两种明确动作；保存响应必须核对 id/company/student/generator/status=draft/period 后才提示成功和导航。
10. T18 edit 首读和每次保存前 GET 报告；必须 route/query id 匹配、当前公司、generated_by=本人、student 仍为当前负责、status=draft。published、转交、对象消失或异常响应零 PATCH并锁定只读；student 永不更换。
11. edit 建立服务端 baseline，PATCH 只发送相对写前 latest 真正变化的 start_date/end_date/trainer_comment/next_stage_advice，至少一项；零变化零 PATCH。并发变化采用三方收敛，不回滚用户未修改字段。
12. T18 dirty/离开保护及 route reuse 完整：create A→B、edit A→B、edit↔new 清旧 student/period/comment/advice/snapshot/baseline/errors；同 route 重试保草稿与 dirty。预览不清 dirty，保存成功清 dirty，失败保留输入。
13. T19 首读核对 route id、company、generated_by/权限、student、status、snapshot schema；A→B 先清旧报告/动作并 latest-wins。异常响应不显示为当前报告，不出现编辑/刷新/发布。
14. T19 draft 的刷新与发布共享单飞锁。两者在写前重新 GET 并复核本人、当前负责学员、draft、绑定不变；refresh/publish 均使用合同要求的空请求体，取消发布确认零 POST。
15. refresh 响应必须仍为同一 draft 且身份/period合法，消费服务端新 snapshot；异常响应不覆盖旧快照、不 toast。404/409/version conflict 后权威重读，若已 published 切换终态只读。
16. publish 响应必须同一报告且 status=published、published_at/版本/冻结 snapshot 合法后才提示成功。发布一次后立即移除编辑/刷新/发布；不可撤回、覆盖或回草稿；重复点击/并发调用只发一次 POST。
17. published 详情始终原样展示服务端冻结 snapshot，不以当前 records/feedback/assessments 重算。至少覆盖总课次、出勤明细与空分母、评分趋势、期初/期末评估和私有照片、反馈分布与摘要、训练师课时评语摘要、总结/建议、生成/发布时间；缺项用准确空态，不补假 0。
18. “分享给学员”只能是 publish 状态改变，不能生成永久公开链接。打印/PDF 仅对 published 开放并调用浏览器打印能力，不上传、不持久化 PDF URL；draft 不提供打印成正式报告的入口。
19. 401/403/404/409/network/5xx 与 date_order/future_date/stage_report_published/stage_report_version_conflict 等稳定 code 使用安全中文；400 只映射白名单字段。未知 message/details/HTML/code、HTTP/API/OpenAPI、内部 ID 不进 DOM。
20. 自动化至少覆盖：五角色零读写、T16 范围/重复/过滤/照片失败、T17 响应隔离和筛选竞态、T18 学员注入/日期/preview identity/exact create/edit preflight/changed-only/dirty/route reuse、T19 A→B/refresh/publish 空 body/确认取消/并发/异常响应/409收敛/published 冻结/print。最后跑专项、相关、全量、typecheck、build。
21. 375×812 真实训练师有数据浏览器覆盖 T16 有图/无图反馈、T17→T18→T19 预览/草稿/刷新/发布/打印入口、长快照、返回链和无横向滚动；无可接管会话时只列人工补证，不登出/切换账号、不输入凭据，不用源码、空态或参考图冒充。

## 首轮请求

请前端窗口先只读核对，暂不修改业务代码、测试、pageRegistry、maturity 或 `docs/domain/**`，逐项写明：

- T16–T19 路由、组件、maturity、API 字面路径、query/body、响应类型和真实角色/对象范围；
- feedback 本人授课/当前负责学员边界、唯一反馈与私有照片生命周期；
- report preview/create/update/refresh/publish 的首次与写前事实、exact payload、空 body、快照/版本/不可逆状态；
- 列表/引用/预览/详情的 loading/empty/background/error/retry/latest-wins，dirty/route reuse/防重/安全错误；
- published 冻结快照、学员可见性、打印能力与“无永久分享链接”的代码/后端证据；
- 现有自动化能证明与不能证明的分支，及是否存在可接管的真实有数据训练师浏览器会话。

## Comments

- 2026-08-27：F-TRAINER-05 经两轮整改和总控独立复验通过并封存；开始 F-TRAINER-06，只授权只读交接，未授权修改代码或成熟度。

## 前端首轮只读交接（2026-08-27）

### 结论

**当前实现未满足 F-TRAINER-06 的 21 条验收要求。** T16–T19 的路由、真实反馈/报告端点、私有图片读取、草稿创建/修改、刷新、发布和 published-only 打印入口已经存在，registry 与权威文档均冻结为 `LIVE-V2`。但四个页面目前均没有组件函数级 trainer 门槛；T16/T17 信任列表响应且主要做本地筛选；T18/T19 缺少首次及写前对象复核、响应防御、三方 changed-only、latest-wins、dirty/route reuse，以及完整冻结快照呈现。现有测试只有 API 字面路径和四页 smoke，不能证明主链逻辑闭环。

本轮严格只读；未修改业务代码、测试、`pageRegistry`、maturity 或 `docs/domain/**`，未进入 F-TRAINER-07。

### 路由、maturity 与字面 API

- T16 `/trainer/feedback` → `views/trainer/FeedbackInbox.vue`；T17 `/trainer/reports` → `ReportList.vue`；T18 `/trainer/reports/new` → `ReportForm.vue`；T19 `/trainer/reports/:id` → `ReportDetail.vue`。组件映射见 `frontend/src/router/index.ts:94-97`，registry 四项均为 trainer-only、`live`，见 `frontend/src/router/pageRegistry.ts:87-90`。T18 编辑复用 `/trainer/reports/new?edit={report_id}`，由 T19 的“编辑草稿”链接进入（`ReportDetail.vue:18`），没有独立 edit path。
- API client 基址是 `/api/`，没有 `/v2`（`frontend/src/api/client.ts:31`）。反馈字面路径在 `frontend/src/api/modules/feedback.ts:39-42`：`GET/POST /api/student-feedbacks/`、`GET/PATCH /api/student-feedbacks/{id}/`。报告字面路径在 `frontend/src/api/modules/reports.ts:27-33`：list/create、detail/update、preview、refresh、publish。
- OpenAPI list 参数：反馈仅 `class_record_id/student_id/trainer_id/feeling/has_photos`；报告仅 `student_id/trainer_id/status`；preview 精确必填 `student_id/start_date/end_date`。报告 create 精确允许 `student_id/start_date/end_date/trainer_comment/next_stage_advice`，update 仅后四项且不允许 student_id。refresh/publish 的 schema 无 request body；当前 client 以 `post(url)` 发送无业务 body，API 测试也按此断言（`frontend/tests/reports-api.test.ts:18-30`）。
- 后端事实：训练师反馈可见范围是本人授课档案或当前主要负责学员（`backend/interfaces/api/v2/feedback_report_views.py:72-87`）；报告写者必须是当前主要训练师，编辑既有报告还必须是原生成者（`backend/application/commands/v2_feedback_reports.py:384-393`）。训练师报告列表只含当前负责学员，其中草稿还必须本人生成；已发布可由当前负责训练师读取（`feedback_report_views.py:199-214`）。发布会重新聚合、写 published/published_at；重复发布等幂返回原报告（`v2_feedback_reports.py:497-515`）。

### 21 条逐项核对

1. **不通过。** 四页均未读取 auth store，也没有 `isTrainer`；`load/preview/save/refresh/publish/print` 直接可调用（`FeedbackInbox.vue:9-14`、`ReportList.vue:8-12`、`ReportForm.vue:11-20`、`ReportDetail.vue:10-16`）。非 trainer 直接挂载仍会发反馈、报告和学员请求，写函数也无角色硬短路；仅路由 meta 不能满足纵深要求。
2. **不通过。** T16 `load()` 直接把无参数 list 响应写入 `items`，只按本地文本/feeling 过滤（`FeedbackInbox.vue:9-13`）。不校验 company、nested record/student id 一致、授课/负责关系、同 record 唯一或合法 feeling；异常项会进入正常 DOM，未知 feeling 会渲染空标签。页面没有 create/update/delete，训练师只读文案成立。
3. **不通过。** T16 暴露的是不在 OpenAPI 的本地“姓名或手机号”搜索和本地 feeling 下拉；请求始终 `list()`，没有 `student_id/trainer_id/feeling/has_photos` 参数（`FeedbackInbox.vue:13,16`）。没有真实负责学员引用、是否有图或本人授课/负责范围筛选，也无 latest-wins。
4. **部分通过。** 核心反馈只有一套 loading/error，没有负责学员引用分区、background 或 generation；刷新期间隐藏旧列表。每张图片使用 `PrivateMediaImage`，该组件通过 media access 获取短期原图/缩略图、到期前重签、失败后单图重试且卸载清 timer（`frontend/src/components/common/PrivateMediaImage.vue:12-34`），没有永久 URL 输入或 HTML 注入。单图失败不会抹掉反馈，但 T16 本身没有照片分区状态/测试。
5. **不通过。** T17 无参数 list 后完全信任响应（`ReportList.vue:8-11`），没有 company、student、generated_by、draft 生成者、status、正 version、日期/period/snapshot 合法性防御；未知 status 被模板误显示为“草稿”，异常项仍进入 T19。
6. **不通过。** T17 的姓名和 status 都是本地过滤，未发送合同参数；没有真实负责学员下拉、引用分区、background/retry/latest-wins。错误时无重试按钮，首次空态与筛选无结果都显示“暂无阶段报告”（`ReportList.vue:14`）。
7. **不通过。** T18 `studentsApi.getList()` 后只过滤 `status==='active'`（`ReportForm.vue:19`）；虽然后端对 trainer 正常响应按当前负责范围过滤，但组件不防御跨公司、转交或异常项。`valid()` 只校验非空和 start<=end，不验证 end<=上海今天、日期格式/完整身份，也不确认 student id 来自当前响应（`:16`）；注入任意非空 id 可发 preview/create。OpenAPI 未声明 comment/advice 最大长度，因此当前不应自行发明长度，但类型/trim 之外缺少函数字符串防御。
8. **部分通过但主链不通过。** preview API query 精确为三字段（`reports.ts:29`、`ReportForm.vue:17`）。UI 按钮在 loading/saving 时禁用，但 `preview()` 入口不检查 loading，函数并发可重复；无 generation/latest-wins。snapshot 不绑定 student/日期参数，任一参数变化后旧快照仍显示，可能把 A/旧区间当作 B/新区间。
9. **部分通过。** create payload 当前只含五个允许字段且预览/保存是独立按钮（`ReportForm.vue:18,22`）。但保存前不重读负责学员、不复核 active/company/primary trainer/日期；响应只取 `saved.id` 导航，不校验 id/company/student/generated_by/status=draft/period/version/snapshot，因此异常响应可 toast 并导航。
10. **不通过。** edit 首读只检查 `status==='draft'`（`ReportForm.vue:19`），不核对 query id、company、generated_by、student 当前负责关系或响应绑定；每次保存前不 GET。published 只显示错误但表单仍存在，写函数仍可直接调用。student 不进入 update body且选择控件 disabled，这一点成立，但只是 UI 层。
11. **不通过。** 没有服务端 baseline；edit 每次 PATCH 固定发送 `start_date/end_date/trainer_comment/next_stage_advice` 四字段，即使零变化也写（`ReportForm.vue:18`）。没有 changed-only 或三方并发收敛，可能覆盖服务端未被用户修改的并发变化。
12. **不通过。** T18 无 `useUnsavedChangesGuard`、baseline、beforeunload 或 route watch；create/edit identity 变化不会重置学生、日期、文本、snapshot、错误。预览和失败虽不会主动清 form，但没有可验证 dirty；成功直接导航而不是显式更新 baseline。
13. **不通过。** T19 `load()` 仅按当前 route id GET 并直接写 `report`（`ReportDetail.vue:10-12`）；不核对 route id、company、draft generator/权限、student、status、version、period 或 snapshot schema。无 route watch/generation；A→B 复用不会重新加载，失败还会保留旧 A 并继续显示其动作。
14. **不通过。** refresh/publish 共享 `saving`，但都不在写前 GET，不复核本人、当前负责学员、draft 或绑定（`ReportDetail.vue:13-14`）。发布确认取消会零 POST；API 层 refresh/publish 的确发送无业务 body。但 publish 在确认框打开期间尚未上锁，refresh 或第二次 publish 可并发，不能证明共享单飞。
15. **不通过。** refresh 响应被直接写入 `report` 并 toast，不验证同 id/company/student/generator/draft/period/version/snapshot；异常响应可覆盖旧快照。404/409/version conflict 不做权威 GET，若服务端已 published 页面不会收敛终态。
16. **不通过。** publish 响应同样直接信任，不验证同报告、status=published、非空 published_at、版本和冻结 snapshot；异常响应可假成功。正常 published 响应会因模板分支立即移除编辑/刷新/发布并出现打印入口，且后端重复 publish 等幂；但确认阶段竞态可发多次 POST，前端无一次性证明，也无 404/409 权威收敛。
17. **大部分不通过。** T19 使用响应 snapshot，不另查 records/feedback/assessment 重算，因此“冻结事实来源”成立；但只展示 total_sessions、四状态/attendance_rate、rating_trend 的数量、feedback_distribution 和顶层 comment/advice（`ReportDetail.vue:18`）。缺少 schema/generated_at/period、评分趋势明细、before/after 体测全字段与私有照片、trainer_comment_summary、student_feedback_summary、generated/published 时间；缺失项没有准确空态。`attendance_rate=null` 显示 `—`，但其余快照分支未覆盖。
18. **通过当前代码边界。** T19 只有 `status==='published'` 才显示“打印或保存 PDF”，函数仅 `window.print()`，打印 CSS 隐藏操作区；draft 无正式打印入口（`ReportDetail.vue:15,18-19`）。四页没有永久公开链接、PDF 上传或持久化 URL；所谓“分享给学员”只由 publish 状态实现。
19. **部分通过。** 网络失败和固定 fallback 不泄漏动态 message/details/HTML；T18 映射 date_order/future_date/stage_report_published，T19 只映射 stage_report_published（`ReportForm.vue:15`、`ReportDetail.vue:11`）。缺 `stage_report_version_conflict`、company/student 状态码、401/403/404/409/500 分层和 400 白名单字段回填；T16/T17 也只有粗粒度错误。没有技术码直显，但恢复动作不足。
20. **不通过自动化门槛。** `frontend/tests/reports-api.test.ts:6-30` 仅证明报告 list/detail/preview/create/update/refresh/publish 的相对路径和 payload 透传；没有反馈 API 合同测试，也没有 request type 负例。`frontend/tests/trainer-pages.test.ts:109-131` 只挂载四页、断言 page id/无开发中文案，以及一次无参数 list/get；没有角色、范围、私图、筛选、竞态、写前复核、exact create、changed-only、dirty/route reuse、空 body 行为、冲突收敛、冻结快照或 print 测试。后端 `test_v2_feedback_report_api.py:92-308` 覆盖唯一反馈、范围、媒体授权、快照、草稿/发布/不可变和关系重检；并发版本另有 PostgreSQL 测试，但这些后端事实不能替代前端组件回归。
21. **本轮无可用人工证据。** 当前没有已确认、可接管且具有真实反馈/报告数据的训练师会话；未登出、切换账号或输入凭据，也未用空态、源码或手机稿冒充 375×812 主链。权威文档记录过历史隔离浏览器验收，但本次只读审查无法据此证明当前实现的有数据 T16→T19 行为。人工待补：有图/无图反馈、长快照、预览→草稿→刷新→发布、发布后打印、返回链及无横向滚动。

### 现有自动化独立运行

在 `D:\newyoga\frontend` 运行：

```text
npm.cmd test -- --run tests/reports-api.test.ts tests/trainer-pages.test.ts --reporter=dot
```

结果：**2 files / 8 tests passed**。输出仅有现有 Vant 浅挂载和 router route warning，无失败。该数字只证明 API 路径与页面 smoke，不抵消上述流程缺口。本轮是只读交接，未运行全量/typecheck/build，也没有修改实现来制造通过结论。

### 缺口分级与 maturity 判断

- **P0**：四页函数级 trainer 硬门槛及五角色零读写；T16/T17 响应纵深与真实负责学员/合同筛选；T18 当前负责学员和日期防注入、preview identity/latest-wins、create/edit 首读与写前复核、响应验证；T19 route identity、写前 GET、refresh/publish 共享锁、异常响应与 404/409 权威收敛。
- **P0**：T18 服务端 baseline、changed-only 和三方收敛；dirty/route reuse；T19 published snapshot 的全字段原样展示与私有体测照片。
- **P1**：四页核心/引用/照片/preview/详情分区 loading-background-error-retry，首次空态与筛选空态；稳定错误和 400 白名单；完整真实组件自动化及 `window.print()` 行为断言。
- **P2/人工**：375×812 真实有数据训练师会话链路、长内容打印分页与横向溢出。
- **maturity**：T16–T19 的冻结标记仍为 `LIVE-V2`，本轮未修改；但当前源码按本任务 21 条标准不能视为逻辑审查通过，需总控决定定向整改并再次复验。

## 总控第一次审查（2026-08-27）

结论：**不通过，只整改 F-TRAINER-06。** 现有 `2 files / 8 tests passed` 只证明 API 字面路径和页面 smoke，不能抵消对象范围、写前事实、冻结快照和并发状态机缺口。不得进入 F-TRAINER-07/T20，不得修改 T16–T19 maturity、pageRegistry 或 `docs/domain/**`。

1. T16–T19 所有 load/preview/save/refresh/publish/print 函数增加 trainer 入口硬门槛；五角色直接挂载时非 trainer 对 feedback/reports/students/media 零读写、零 print。
2. 建立当前负责学员引用事实，按当前公司、active、primary trainer=本人防御过滤；独立 loading/background/error/retry/generation。引用失败不清已成功核心，但依赖负责关系的写全部锁定。
3. T16 列表响应只保留当前公司、合法 feeling、nested student/class_record 绑定一致，且满足 `class_record.trainer_id===本人` 或 student 在当前负责集合；同一 class_record 只接受可确认的一份，异常重复统一不进正常 DOM并显示稳定数据异常。
4. T16 改为真实负责学员、feeling、has_photos 以及明确“本人授课/当前负责”筛选，request 只发送合同字段；不暴露内部 ID。列表 generation/latest-wins、后台刷新保留旧结果、首次空态/筛选空态/错误重试分开。
5. T16 继续用 `PrivateMediaImage` 渲染每张短期私图，补反馈行与单图失败隔离回归；不得新增永久 URL/公开链接/HTML 注入或日志。
6. T17 响应只保留当前公司且 student 在当前负责集合：published 可由历史 generator 生成，draft 必须 generated_by=本人；id/student/period/version/status/snapshot 基本结构合法。异常/未知项不进 DOM或 T19。
7. T17 使用合同 status/student_id/trainer_id 筛选和真实负责学员下拉；列表/引用独立 generation、latest-wins、background/error/retry，首次空态与筛选空态分开，旧请求不得覆盖新筛选。
8. T18 create 学员只来自当前负责集合；函数层校验 student id、ISO 日期、start<=end<=上海 today。非法/注入值零 preview/create；comment/advice 仅按合同已有约束清洗，不发明长度。
9. preview 加函数 single-flight 与 generation，精确 GET 三参数；保存 `{student_id,start_date,end_date}` identity。学员或日期变化立即把旧 snapshot 标为过期/清除，旧响应不得挂到新 identity。
10. create 保存前重读负责学员事实，确认 active/current-primary/company 与日期；exact body 仅五字段。响应校验 id、company、student、generated_by=本人、draft、正 version、period/snapshot 后才 toast/导航；异常响应保留表单、零假成功。
11. T18 edit 首读 GET 并核对 query edit id、company、generated_by=本人、student 当前负责、draft、period/snapshot；不符转只读。每次保存前重新 GET report 和负责学员事实，转交/published/消失/异常零 PATCH。
12. edit 建立服务端 baseline，PATCH changed-only 四字段且至少一项；零变化零 PATCH并与 latest 三方收敛，绝不覆盖用户未修改的并发服务端字段。student_id/identity/version/status/snapshot 不进 body。
13. T18 dirty/离开保护和 route identity：new、edit A、edit B 互换时先清旧 student/period/comment/advice/snapshot/baseline/error；同 route 重试保草稿与 dirty。预览不清 dirty，保存成功清，失败保留。
14. T19 load 增加 route watch/generation；A→B 立即清 A 的 report/error/actions。响应校验 route id、company、student 当前负责、正 version/period、draft own-generator 或 published 历史 generator、snapshot schema；异常零 DOM/动作。
15. refresh/publish 共用一个动作锁，并在发布确认开始前占锁；取消确认只释放锁且零 POST。函数入口并发触发只能产生一次动作。
16. refresh/publish 写前重新 GET report + 负责学员，复核 route/id/company/student/binding：draft 必须本人生成且当前负责。任一事实失败、转交、published 均零对应 POST并收敛只读状态。
17. API refresh/publish 继续严格无业务 request body。补客户端 contract 测试证明只有 URL，没有 `{}`、version 或 snapshot 等 payload。
18. refresh 写响应必须同 id/company/student/generator、status=draft、合法 version/period/snapshot；异常不覆盖、不 toast。404/409/version conflict 后 GET 权威重读，若 published 立即终态只读。
19. publish 写响应必须同对象、status=published、published_at 非空、合法冻结 snapshot 后才 toast。成功立即撤下 edit/refresh/publish；异常响应不覆盖/不假成功。重复发布的服务端幂等只作为恢复，不替代前端 single-flight。
20. T19 完整原样展示 snapshot：schema/generated_at/period、total、四类出勤及 null rate、评分趋势明细、before/after 体测全部合同字段与私图、反馈分布、trainer_comment_summary、student_feedback_summary、顶层总结/建议、版本/生成/发布时间。缺失/空数组/null 用准确空态，不补假 0、不从当前事实重算。
21. 体测照片复用私有短期图片组件，单图失败独立；反馈/训练师摘要不渲染 HTML且不显示内部 record/feedback/trainer id。对 snapshot 结构做运行时防御，异常分区不拖垮整个详情。
22. published-only `window.print()` 保持函数 trainer/状态门槛；draft、加载中、异常对象零 print。无永久分享链接、PDF URL、上传或持久化；补 print 调用和打印样式回归。
23. 四页统一安全错误：401/403/404/409/network/5xx、date_order/future_date/stage_report_published/stage_report_version_conflict 等稳定码；400 仅映射 student_id/start_date/end_date/trainer_comment/next_stage_advice。未知 message/details/HTML/code、HTTP/API/OpenAPI/内部 ID 不进 DOM。
24. 新增真实组件专项：五角色零读写；T16 范围/重复/筛选/latest/photo；T17 published 历史 generator 与 draft own/筛选竞态；T18 注入/日期/preview identity/exact create/edit preflight/changed-only/三方/dirty/route reuse；T19 A→B、锁、确认取消、空 body、异常响应、409/published 收敛、完整快照/私图/print。先保存红灯证据，再修绿；跑专项、相关、全量、typecheck、build。
25. 375×812 仍仅在真实有数据训练师会话可接管时补 T16→T19、长快照/私图/发布/打印入口/返回链/横向滚动；无会话继续人工待验，不切换账号、不输入凭据、不以源码/空态冒充，且不改变 maturity。

完成后把修改文件、红绿证据、精确验证数字和遗留写回本任务，交回总控后停止。

## 前端第一次整改交接（2026-08-27）

### 结论与边界

已仅整改 F-TRAINER-06 的 T16–T19，未修改 pageRegistry、任何 maturity、`docs/domain/**`、T20、S 页面或 ADM 页面。四页现具备组件函数级 trainer 纵深、当前负责学员事实、响应运行时防御、真实合同筛选、报告写前复核、三方 changed-only、共享动作锁、冻结快照完整展示与安全错误。权限语义按本轮冻结实现：当前主要训练师可读当前负责学员由历史生成者生成的 published 报告；draft 仅原生成者本人可读写，所有写动作还会重新确认当前主要训练师关系。

### 25 项整改落盘证据

1. `frontend/src/views/trainer/FeedbackInbox.vue:15-24`、`ReportList.vue:14-20`、`ReportForm.vue:15,31-38`、`ReportDetail.vue:14,20-27` 对 mount/load/preview/save/refresh/publish/print 均有 trainer 函数硬门槛；非 trainer 不读取 feedback/report/students/media，也不写或打印。
2. `reportFlow.ts:27` 统一校验 current company、student/account active、primary trainer；四页的负责学员读取均独立维护 loading/background/error/generation，引用失败不会清空已成功核心事实，但 T18/T19 写入被阻断。
3. T16 在 `FeedbackInbox.vue:18-20` 校验 company、student/class-record nested binding、合法 feeling、本人授课或当前负责关系、私有 media 引用；同一 class record 的重复反馈整组排除并显示稳定异常提示。
4. T16 的负责学员、感受、有无图片、本人授课/当前负责筛选见 `FeedbackInbox.vue:20,26`；请求仅构造 `student_id/trainer_id/feeling/has_photos`，列表 latest-wins，后台刷新保留旧结果，首次空态与筛选空态分开。
5. T16 每图继续使用 `PrivateMediaImage`，单图访问失败只显示该图重试，不抹掉反馈；不产生永久 URL、公开链接、HTML 注入或日志。
6. `reportFlow.ts:15-39` 对报告 id/company/student/generator/status/version/period/timestamps/snapshot 做运行时校验；`ReportList.vue:15` 只保留当前负责学员报告，own draft 与 historical-generator published 规则同时成立。
7. T17 在 `ReportList.vue:16-22` 仅构造 `status/student_id/trainer_id`，使用负责学员名称下拉；列表与引用分别具备 generation/background/error/retry，旧响应不覆盖新筛选。
8. `ReportForm.vue:28,32,34` 在函数层校验集合内学员、ISO 日期和 `start<=end<=Asia/Shanghai today`；注入学员、非法/未来日期零 preview/create。
9. `ReportForm.vue:32` 为 preview 建立同 identity 单飞和 generation，精确发送三 query；student/date 变化立即使旧快照过期，迟到响应不能挂到新 identity。
10. create 在 `ReportForm.vue:34` 写前重读负责学员，body 精确五字段；响应通过 id/company/student/generator/draft/version/period/snapshot 后才 toast/导航，异常保留输入且不假成功。
11. edit 首读和每次保存前分别在 `ReportForm.vue:31,34-35` GET report + 重读负责学员；published、转交、非本人生成、对象异常/消失均锁为只读且零 PATCH，student 不可修改。
12. `ReportForm.vue:29,33-35` 保存 server baseline，基于写前 latest 构造四字段 changed-only PATCH；零变化零 PATCH并吸收 latest，用户未改字段采用并发服务端值，用户改字段不被回滚。
13. `ReportForm.vue:21-26,31,37-38` 使用 dirty baseline/离开保护；new/edit A/edit B 身份变化清旧表单、快照、错误和 baseline，同 route 重试保留草稿，失败保留，成功清 dirty。
14. `ReportDetail.vue:21,27` route watch + generation；A→B 立即清 A。详情响应使用完整运行时校验，异常不进入 DOM或动作区。
15. `ReportDetail.vue:24-25` refresh/publish 共用 `actionBusy`；publish 在确认框前占锁，取消只释放锁且零 POST，重复/交叉动作只允许一个。
16. `ReportDetail.vue:22` 每次动作前重读 students + report，复核当前负责、route/id/company/student、own draft 与绑定；失败或状态变化零动作 POST并显示权威状态。
17. refresh/publish API 实现未改，仍以 `post(url)` 严格无 request body；`frontend/tests/reports-api.test.ts` 保留 URL-only 断言。
18. `ReportDetail.vue:23-24` 验证 refresh 同一对象/生成者/period/draft/合法快照；异常不覆盖不 toast；404/409/version conflict 权威重读，若已 published 即收敛终态。
19. `ReportDetail.vue:25` 验证 publish 同一对象/生成者/period、published、published_at 与冻结快照；成功立即撤下编辑/刷新/发布，异常不覆盖不假成功。
20. `ReportDetail.vue:17,29` 原样展示 schema/generated/period、total、四类出勤/null rate、评分趋势、期初/期末体测全部字段与私图、反馈分布、两类摘要、总结/建议、version/create/publish 时间；null/空数组有明确空态，不查询当前 records/feedback/assessments 重算。
21. `reportFlow.ts:12-25,42` 对 snapshot、摘要和 `media:` 引用做运行时防御；详情只用文本插值，不显示内部 record/feedback/trainer id，单图失败隔离。
22. `ReportDetail.vue:26,29-30` 仅 trainer + published + 非 loading/error 才 `window.print()`；draft 不显示也不能函数打印，无公开链接、PDF URL、上传或持久化。
23. `reportFlow.ts:44-56` 统一 401/403/404/409/network/5xx 和稳定 code 安全中文；T18 的 400 仅回填五个白名单字段。未知 message/details/HTML/code 不进 DOM。
24. 新增 `frontend/tests/trainer-feedback-reports-flow.test.ts:36-115`，真实挂载覆盖五角色零读写、T16 防御/筛选/私图、T17 historical published/own draft/latest、T18 注入/日期/preview identity/create/edit/三方/route reuse、T19 A→B/共享锁/确认取消/异常响应/冲突收敛/冻结快照/打印和技术信息隔离。
25. 未发现可安全接管且确认具有真实反馈/报告数据的训练师会话；未登出、切换账号或输入凭据，也未以源码/空态代替人工证据。375×812 有数据 T16→T19、长快照/私图、发布/打印入口、返回链与横向溢出仍为人工待验。

### 修改文件

- `frontend/src/views/trainer/FeedbackInbox.vue`
- `frontend/src/views/trainer/ReportList.vue`
- `frontend/src/views/trainer/ReportForm.vue`
- `frontend/src/views/trainer/ReportDetail.vue`
- `frontend/src/views/trainer/reportFlow.ts`（新增共享运行时校验与安全错误边界）
- `frontend/tests/trainer-feedback-reports-flow.test.ts`（新增）
- 本任务文件

### TDD 与验证证据

- RED：首次运行新增专项为 **1 file / 15 tests，15 failed**；失败覆盖非 trainer 仍读写、T16/T17 响应与筛选、T18 注入/预览/写前/三方/route reuse、T19 route/action/snapshot/print 等缺口。
- GREEN 新增专项：`npm.cmd test -- --run tests/trainer-feedback-reports-flow.test.ts --reporter=dot` → **1 file / 18 tests passed**。
- 相关回归：`npm.cmd test -- --run tests/reports-api.test.ts tests/trainer-pages.test.ts tests/trainer-feedback-reports-flow.test.ts --reporter=dot` → **3 files / 26 tests passed**。
- 生产文案 + 新专项：**2 files / 61 tests passed**。
- 全量：`npm.cmd test -- --run --reporter=dot --silent=passed-only` → **48 files / 571 tests passed**。
- 类型：`npm.cmd run typecheck` → passed。
- 构建：`npm.cmd run build` → passed，Vite 6.4.3，**674 modules transformed**。
- 全量中存在既有 `PrivateMediaImage` 远未来测试 fixture 触发的 Node `TimeoutOverflowWarning`，不影响 571/571 结果；本任务新增 fixture 已使用 20 分钟短期地址并无该警告。

### 遗留

仅剩第 25 项真实 375×812 有数据训练师会话人工验收。未修改成熟度；等待总控独立复验。

## 总控第二次审查（2026-08-27）

结论：**暂不封存，只补以下三组回归后再交回。** 第一轮专项独立重跑为 **1 file / 18 tests passed**，证明既有覆盖稳定，但下列边界不在现有 18 项中。不得进入 F-TRAINER-07/T20，不得修改 maturity、pageRegistry 或 `docs/domain/**`。

1. **T16/T17 负责学员重读与列表筛选未形成同一代事实。** `FeedbackInbox.vue`、`ReportList.vue` 的 `loadStudents()` 在已选学员失效时只把 `studentId` 清空，不使在途 `listGeneration` 失效，也不按清空后的筛选自动重读。T16 的旧 student-specific 响应若仍满足“本人授课”，会在控件已显示“全部学员”时作为全部结果落盘；T17 会出现控件已清空但列表被旧响应过滤成错误空态。修复时让学员引用变更、筛选状态和列表 generation 协调；失效选项清空后只允许新参数的权威重读成为最终结果。新增两个真实组件乱序回归。
2. **T18 保存缺少 route/save identity，且保存期间表单仍可继续编辑。** `save()` 在异步重读前捕获 `draft/selected`，但日期与 textarea 只受 `writeLocked` 控制；用户可在等待期间继续修改。迟到 create/update 响应会 `hydrate()` 并导航，覆盖保存期间的新输入。若保存中从 new/edit A 切到 edit B，当前代码也没有 save generation/identity 检查，A 的响应可覆盖 B 并导航到 A。修复为共享保存锁下不可产生无归属的新编辑，或以 save identity/generation 保留新输入并拒绝旧 route 响应；新增“保存中改字段”和“A 保存中切 B”真实组件回归，证明无丢稿、无旧响应覆盖/导航。
3. **T19 的 snapshot 防御仍是整份拒绝，不符合第 21 项分区隔离。** `validSnapshot()` 任一 assessment、rating、feedback 或摘要行异常都会令 `validReport()` 失败，`ReportDetail` 因而整份报告零 DOM；一个坏照片引用或一条坏摘要会拖垮身份、状态、周期和其它完好冻结事实。保留报告级 identity/period/status 硬校验，但把可展示 snapshot 分区做独立安全归一/错误空态；异常分区不显示危险数据并给稳定提示，其余合法分区继续展示。新增至少 assessment/photo、rating 或两类 summary 的分区异常回归，并断言内部 ID、未知 HTML/message/code 不进 DOM。

浏览器只读检查证据：应用内浏览器访问 `/trainer/reports` 被现有 `company_admin` 会话守卫送回 `/admin/home`，截图为 `.scratch/frontend-flow-review/evidence/18-trainer-feedback-stage-reports/01-browser-session-blocker.png`。这只证明当前无可接管训练师页面，不证明 T16–T19 视觉通过；375×812 真实有数据主链继续人工待验，禁止切号或输入凭据。

## 前端第二次整改交接（2026-08-27）

### 结论

已仅修复第二次审查的三组边界，未进入 F-TRAINER-07/T20，未修改 maturity、pageRegistry、`docs/domain/**`、S 或 ADM 页面。

### 1. T16/T17 引用事实与列表筛选同代

- `frontend/src/views/trainer/FeedbackInbox.vue:21-22` 与 `ReportList.vue:17-18`：当负责学员重读使当前 `studentId` 失效时，先清空选择，再递增 `listGeneration` 废弃在途旧筛选请求，随后以当前“全部学员”参数 `await load()` 权威重读。
- 新读的成功/失败成为最终列表状态；旧 student-specific 成功或失败因 generation 不匹配均不能覆盖。控件、请求参数和最终列表不再出现跨代组合。
- 真实乱序回归位于 `trainer-feedback-reports-flow.test.ts:67-75`：T16 最终只显示“最新全部反馈”，T17 最终只显示新负责集合中的“最新全部报告”，迟到旧结果不进 DOM，select 值均为空。

### 2. T18 route/save identity

- `ReportForm.vue:20,26,34-36` 新增 `saveGeneration + saveIdentity`。每个 async 边界（负责学员重读、create、edit preflight GET、PATCH）之后均确认保存代次和 route identity；route identity 变化会立即递增 generation、清除旧 saving 状态，迟到 A 响应不能 hydrate B、toast 或导航回 A。
- `ReportForm.vue:40` 保存期间 student/date/comment/advice 全部显式 disabled，用户不能在请求在途时产生未归属编辑；保存按钮和预览按钮继续共享保存 UI 锁。
- 真实组件回归位于 `trainer-feedback-reports-flow.test.ts:98-105`：一项证明保存期间 textarea 锁定；一项证明 new A create 在途切到 edit B 后，A 响应不改变 `/trainer/reports/new?edit=9`，也不覆盖 B 表单。

### 3. T19 冻结快照分区隔离

- `reportFlow.ts:31-43` 将报告级 `validReportEnvelope` 与完整写入级 `validReport` 分开：route id、company、student、generator、status/version、顶层 period/generated timestamps 仍是硬门槛；refresh/publish/T18/T17 仍使用严格完整校验。
- `reportFlow.ts:45-68` 新增 `snapshotSections()`，分别校验总课次、出勤、rating、before/after assessment 与私有 `media:` 照片、feedback distribution、trainer comments、student feedback summaries。坏分区只返回 null/稳定中文 warning，不把危险值传给模板。
- `ReportDetail.vue:17,20-24,30` 首读/冲突重读使用 envelope，展示使用独立 sections；其它合法冻结事实继续显示。存在坏分区的 draft 不显示维护动作，写前仍坚持完整严格校验；published 可打印带稳定异常说明的现存合法部分。
- 回归位于 `trainer-feedback-reports-flow.test.ts:135-139`：同时注入非法 rating、公开照片引用、内部 record/trainer id 和 HTML/code 摘要，仍显示学员身份、总课次、出勤、合法期末体测、反馈分布、合法学员摘要与顶层总结；三个坏分区显示稳定异常态，危险 URL、内部 ID、HTML/message/code 均不进 DOM。

### 红绿与验证

- 初始 RED：新增 5 项后首次专项为 **1 file / 23 tests：4 failed、19 passed**；失败项为 T16 乱序、T17 乱序、T18 保存输入未锁、T19 分区异常拖垮整份报告。最初的 edit A→edit B 版本因旧代码动态 id 校验已安全而通过，随后按审查原意修正为真正缺口 new A→edit B。
- route/save identity 测试敏感性：临时移除 create 响应后的 identity guard，定向回归 **1 failed / 22 skipped**，明确收到错误导航 `/trainer/reports/8`；恢复 guard 后 **1 passed / 22 skipped**。临时 mutation 未保留在工作区。
- GREEN 专项：`tests/trainer-feedback-reports-flow.test.ts` → **1 file / 23 tests passed**。
- 相关回归：新专项 + reports API + trainer pages + production copy → **4 files / 74 tests passed**。
- 全量：`npm.cmd test -- --run --reporter=dot --silent=passed-only` → **48 files / 576 tests passed**。
- `npm.cmd run typecheck` → passed。
- `npm.cmd run build` → passed，Vite 6.4.3，**674 modules transformed**。
- 全量仍有既有远未来媒体 fixture 的 Node `TimeoutOverflowWarning`，无失败且与本轮逻辑无关。

### 人工遗留

浏览器仍只有 `company_admin` 会话，守卫将 trainer 路由送回 `/admin/home`。继续沿用总控证据截图；未切号、未输入凭据。375×812 真实有数据训练师主链仍人工待验。

## 总控第三次审查（2026-08-27）

第二轮三组整改的源码与新增专项已独立复核，专项重跑 **1 file / 23 tests passed**。T16/T17 引用代次、T18 save route identity、T19 分区隔离均符合要求；尚有 **1 个打印门槛缺口**，修完即可再交回：

- `ReportDetail.vue` 对含 `sections.warnings` 的 published 报告仍显示“打印或保存 PDF”，`printReport()` 也只检查 trainer/loading/error/status，不检查分区完整性。一个已确认坏 rating、坏私图引用或坏摘要的报告可以被打印成不完整正式件，与第一次审查第 22 项“异常对象零 print”冲突。保持当前屏幕上的分区隔离与稳定提示，但当任一 snapshot section 警告存在时，打印按钮不得出现，直接调用 `printReport()` 也必须零 `window.print()`；显示一句稳定的“快照数据不完整，暂不可打印”说明。补真实组件回归：malformed published 仍展示合法分区和警告，但按钮缺席、函数直调零 print；完整 published 既有打印回归继续通过。

只允许修改 T19/共享分区 helper（如确有必要）及 task 18 专项测试；不得改 maturity/pageRegistry/docs/domain，不得进入 T20。完成后跑专项、相关、全量、typecheck、build，写回精确数字后停止。

## 前端第三次整改交接（2026-08-27）

### 结论

已仅修复 T19 异常快照的打印门槛，未修改 maturity、pageRegistry、`docs/domain/**`，未进入 T20，也未改动其它页面或 API 合同。

### 实现与回归

- `frontend/src/views/trainer/ReportDetail.vue` 新增快照完整性门槛：只有 `sections` 已生成且 `sections.warnings` 为空时才允许打印。
- 含任一分区 warning 的 published 报告仍保留合法冻结事实和逐分区稳定 warning，但隐藏 `[data-testid="print-report"]`，并显示“快照数据不完整，暂不可打印。”。
- `printReport()` 同样执行函数级完整性校验；即使绕过模板直接调用，也不会触发 `window.print()`。
- `frontend/tests/trainer-feedback-reports-flow.test.ts` 的 malformed published 真实组件回归现同时证明：合法分区继续展示、稳定 warning 保留、打印说明可见、按钮缺席、函数直调零 print。完整 published 报告原有打印用例继续通过。

### 红绿与验证

- RED：`npm.cmd test -- --run tests/trainer-feedback-reports-flow.test.ts -t "isolates malformed" --reporter=dot` → **1 failed / 22 skipped**；失败明确显示旧页面缺少“快照数据不完整，暂不可打印”，且仍存在打印按钮。
- GREEN 专项：`npm.cmd test -- --run tests/trainer-feedback-reports-flow.test.ts --reporter=dot` → **1 file / 23 tests passed**。
- 相关回归：新专项 + reports API + trainer pages + production copy → **4 files / 74 tests passed**。
- 全量：`npm.cmd test -- --run --reporter=dot --silent=passed-only` → **48 files / 576 tests passed**。
- `npm.cmd run typecheck` → passed。
- `npm.cmd run build` → passed，Vite 6.4.3，**674 modules transformed**。
- 全量仍出现既有远未来媒体 fixture 的 Node `TimeoutOverflowWarning`，无测试失败，和本次打印门槛无关。

### 边界与遗留

- 本轮无需修改共享 helper；屏幕分区隔离逻辑保持不变。
- 浏览器仍只有 `company_admin` 会话，未切换账号、未输入凭据；375×812 真实有数据训练师主链继续人工待验。

## 总控最终独立复验与封存（2026-08-27）

结论：**F-TRAINER-06 逻辑审查通过并封存。** T16/T17 引用事实与筛选代次、T18 preview/save/route identity、create/edit 写前事实与 changed-only、T19 route/action/冲突/冻结快照分区、私图和完整快照打印门槛均已按三轮审查收口。未发现本任务范围内剩余 P0/P1；未修改 T16–T19 maturity、pageRegistry 或 `docs/domain/**`。

独立验证：

- 专项：`tests/trainer-feedback-reports-flow.test.ts` → **1 file / 23 tests passed**。
- 相关：专项 + reports API + trainer pages + role-page production copy → **4 files / 74 tests passed**。
- 全量：**48 files / 576 tests passed**。
- `npm.cmd run typecheck` → passed。
- `npm.cmd run build` → passed，Vite 6.4.3，**674 modules transformed**。
- 全量仅出现既有远未来媒体 fixture 的 `TimeoutOverflowWarning`，无失败且与本任务逻辑无关。

浏览器人工边界保持：现有应用内浏览器是 `company_admin`，访问 `/trainer/reports` 被守卫送回 `/admin/home`；证据截图为 `.scratch/frontend-flow-review/evidence/18-trainer-feedback-stage-reports/01-browser-session-blocker.png`。因此 375×812 真实有数据训练师 T16→T19、长快照/私图、发布/打印和无横向滚动仍记为人工视觉补证，不影响本次逻辑封存，也不得宣称已完成真实训练师视觉验收。
