# 12 教学结果只读监督与共享模板

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 流程：`F-ADMIN-08`
- 页面：ADM32–ADM40，以及与管理监督事实直接对应的 T11–T15；T16–T19 仅用于核对写入归属与管理端只读边界
- 能力：管理角色按 JWT 范围只读监督训练规划、课时档案、媒体、反馈与阶段报告；超级/公司管理员维护公司共享课时模板；门店经理只读；管理角色绝不代训练师编辑档案、生成或发布报告
- 当前基线：ADM33–ADM36、T11–T15 `LIVE-V2`；ADM32、ADM37–ADM40、T16–T19 `PARTIAL-LIVE-V2`
- 不在本任务：重新审查 F-ADMIN-06/07 排课、预约和签到；学员端 S06–S11；将 PARTIAL 页面擅自升级为 LIVE

## 权威输入

- `CONTEXT.md`
- `docs/frontend/phase-2-5-backend-contract.md`
- `docs/frontend/page-component-map.md`
- `.scratch/mobile-ui-definition/pages.md`
- `.scratch/mobile-ui-definition/interaction-flows.md` 的 `F-ADMIN-08`
- `.scratch/mobile-ui-definition/interaction-map.md`
- `openapi/backend-v2.json`
- `docs/domain/**` 只读；附加 HTML 仅作视觉参考

## 必须成立的流程

1. ADM32–ADM40 的读取只使用服务端 JWT 数据范围：super_admin 平台、company_admin 本公司、store_manager 主门店；前端不得添加 company/store 越权覆盖参数，也不得用客户端聚合扩大范围。
2. ADM32 只读训练规划列表/详情，支持合同声明的学员、训练师、状态筛选；管理角色不出现创建、编辑、暂停、恢复、完成或删除动作。规划进度、`session_number`、`next_session_number` 只消费服务端事实，不能本地用记录数推算。
3. ADM33 列表按合同过滤学员、场次、训练师、状态和日期，具备首次 loading、后台刷新、empty、403/404/network/5xx、latest-wins；失败保留已显示数据，不制造空结果。
4. ADM34 只读显示档案结构化内容、评分、标签、备注、作业、来源模板、规划关联、媒体和反馈；管理角色不得出现编辑、完成、退回草稿、解绑规划、增删媒体或复制个人模板动作。
5. 档案媒体只通过私有媒体引用取得短期 URL；图片/视频类型、顺序与失败项独立显示。不得渲染永久 URL 文本框、技术引用、存储路径或把临时 URL 当持久业务事实。
6. T11–T13 的写权限归属保持训练师本人授课/原创建者合同；完成档案不可退回草稿。管理监督页不能通过路由、复用组件或函数调用绕过只读边界。
7. ADM35 读取公司共享模板与可见范围；个人模板不得被误标为公司共享。门店经理可查看列表/详情，但没有新建、编辑、启用、停用、删除入口或函数写请求。
8. ADM36 仅 super_admin/company_admin 可进入并维护 `scope=company_shared` 的共享模板；store_manager、trainer、student/未知角色即使直接挂载或调用函数也必须零写请求。super_admin 必须显式选择合法公司，company_admin 固定 JWT 公司。
9. 共享模板 create/update exact body 只能包含 OpenAPI 声明字段，不能提交 owner、store、scope 覆盖、状态假值或客户端生成 ID。启用/停用/删除遵守稳定状态机；有历史引用时不伪造删除成功。
10. ADM35/36 对引用数据、提交、状态迁移与删除有函数级防重和共享写锁；400 字段错误安全回填，403/404/409/network/5xx 使用稳定中文，未知 code/message/details/HTML 不进入 DOM；409 后重读权威模板事实。
11. ADM37–ADM38 仅按范围只读单份学员反馈，显示合同文本、感受和私有图片；管理角色不得代学员填写、修改或删除，也不得把多份反馈合并成一份。
12. ADM39 列出范围内草稿和已发布报告并明确版本/状态；不以同一学员“最新一份”覆盖历史版本，不混淆实时预览与已保存报告。
13. ADM40 只读展示保存/发布时冻结的报告快照与可见状态；管理角色没有生成、刷新、编辑、发布、撤回或覆盖动作。所谓“分享给学员”只可能由训练师调用发布端点，不生成公开永久链接。
14. 报告草稿和已发布版本按后端范围与角色可见；打印仅使用当前只读快照和浏览器打印样式，不上传 PDF、不持久化伪造 PDF URL，技术 ID/状态码/OpenAPI 字样不进入用户界面。
15. 所有只读详情对 404 使用不可泄漏存在性的安全状态；列表/详情 loading、empty、403/404/409/network/5xx 分区明确，重试 latest-wins，旧请求不得覆盖新筛选或新详情。
16. 页面 maturity 保持权威基线：ADM33–ADM36/T11–T15 为 LIVE；ADM32、ADM37–ADM40/T16–T19 为 PARTIAL，除非本任务后续完成真实浏览器验收并经总控单独授权；不得制造假成功或提前宣称上线。
17. 自动化覆盖三管理角色与 trainer/student 纵深、只读零写、JWT 范围、列表筛选/latest-wins、档案媒体失败分区、共享模板 exact body/角色/状态机/防重/冲突、反馈单份事实、报告版本/冻结快照/零发布动作、技术信息隔离及 maturity。整改后跑专项、相关、全量、typecheck、build。

## 待前端只读交接

请前端窗口先只读回答 ADM32–ADM40 与 T11–T15 当前真实调用链、角色/范围矩阵、列表与详情状态、私有媒体、共享模板 exact body 与状态机、反馈/报告只读边界、现有测试和上述 17 条逐项缺口。未经总控审查不得修改代码或 maturity，不进入下一功能。

## 前端只读现状交接（2026-08-27）

本节只记录当前工作树事实。未修改业务代码、测试、路由、registry/catalog maturity 或 `docs/domain/**`，也未进入下一功能。`Status: ready-for-human / Progress: resolved` 仅表示本次只读交接已完成、等待总控审查，不表示 F-ADMIN-08 已通过逻辑验收。用户提供的手机稿仅作为视觉与信息层级参考，没有用于推导权限、字段、状态机或 API。

### 一、页面装配、路由与角色边界

- `frontend/src/router/pageRegistry.ts:60-68` 注册 ADM32 `/admin/training-plans`、ADM33 `/admin/class-records`、ADM34 `/admin/class-records/:id`、ADM35 `/admin/class-templates`、ADM36 `/admin/class-templates/:id?/edit`、ADM37 `/admin/feedback`、ADM38 `/admin/feedback/:id`、ADM39 `/admin/reports`、ADM40 `/admin/reports/:id`。ADM32–35、ADM37–40 的 route meta 对 `super_admin/company_admin/store_manager` 开放；ADM36 仅 `super_admin/company_admin`。当前 maturity 与基线一致：ADM33–36 `live`，ADM32/37–40 `partial`。
- `frontend/src/router/index.ts:119-127,166-171` 把 ADM32–40 装配到各自 admin page；ADM36 另有 `/admin/class-templates/new` 辅助路由且同样只允许超级/公司管理员。各 `ADMxx.vue` 仅把 `page-id` 交给 `AdminPageRenderer`，实际组件映射位于 `frontend/src/views/admin/AdminPageRenderer.vue:30-40,51-55`。
- `frontend/src/router/pageRegistry.ts:82-86` 注册 T11 `/trainer/records`、T12 `/trainer/records/:id/edit`、T13 `/trainer/records/:id`、T14 `/trainer/class-templates`、T15 `/trainer/class-templates/:id?/edit`，均仅允许 `trainer` 且为 `live`；`frontend/src/router/index.ts:90-94,177-184` 另装配 T12 create/batch 与 T15 new 辅助路由。
- 全局守卫会按单一角色、工作区前缀和 route meta 拦截（`frontend/src/router/index.ts:191-221`），所以正常导航下 trainer/student 不能进入管理区、管理角色也不能进入 trainer 区。页面请求没有 company/store scope override；后端 `_visible_plans`、`_visible_records`、`_visible_templates`、`_visible_feedback`、`_visible_reports` 分别在 `backend/interfaces/api/v2/training_plan_views.py:61-74`、`class_record_views.py:64-93`、`feedback_report_views.py:72-87,199-214` 按 JWT 裁剪平台/公司/主门店/训练师/本人范围。
- 纵深并非全部成立：部分 trainer 写组件只依赖路由与后端最终授权，直接挂载后调用函数仍可能发请求，详见第 6、8、10 条。

### 二、页面真实调用链

| 页面 | 当前真实调用链 | 当前 UI/动作 |
|---|---|---|
| ADM32 | `AdminPageRenderer` → `AdminTrainingPlansWorkspace`；mounted 调 `trainingPlansApi.list(filters)`，点击行再 `get(id,{linked_records_limit:20,linked_records_offset:0})`（workspace `:7-12`；API `trainingPlans.ts:58-74`） | 同页列表+详情，只读；无独立 `/admin/training-plans/:id` 路由，无创建/编辑/状态/删除动作。 |
| ADM33 | `AdminClassRecordsWorkspace mode=list` → GET `class-records/`，只构造 `student_id/schedule_id/trainer_id/status/date_from/date_to/ordering`（workspace `:15,21-45,55-73`；API `training.ts:26-29,74-88`） | 筛选、刷新、empty、进入 ADM34；无写动作。 |
| ADM34 | `mode=detail` → 并行 GET `class-records/{id}/` 与 `class-records/{id}/media/`（workspace `:32-45,76-81`） | 展示档案与媒体，只读；当前没有读取或展示该档案的学员反馈，也未完整显示来源模板/关联规划事实。 |
| ADM35 | `AdminClassTemplatesWorkspace mode=list` → GET `class-templates/?scope=company_shared`，可加 `status/course_template_id`（workspace `:20,28-40,63-67`） | 门店经理只读；超级/公司管理员显示新建、编辑，disabled 项显示删除。 |
| ADM36 | `mode=editor` → super 可 GET companies，所有可写角色 GET active course templates，编辑再 GET class template；保存 POST/PATCH，删除只发生在 ADM35（workspace `:22-55,70-72`） | super/company admin 可维护共享模板；store_manager 直接挂载显示不可编辑且不读取模板。 |
| ADM37/38 | `AdminFeedbackReportsWorkspace feedback-list/detail` → GET `student-feedbacks/` 或 `student-feedbacks/{id}/`（workspace `:10-17,19`；API `feedback.ts:20-43`） | 只读文本/感受/私有照片，无 create/update/delete。列表未使用合同筛选参数。 |
| ADM39/40 | 同组件 report-list/detail → GET `stage-reports/` 或 `stage-reports/{id}/`（workspace `:10-17,19`；API `reports.ts:23-34`） | 列表保留每个返回版本与 draft/published 状态；详情只读已保存 snapshot，published 时仅 `window.print()`。无 preview/create/update/refresh/publish。 |
| T11 | `RecordList` → GET `class-records/`，草稿链接 T12，完成链接 T13（`RecordList.vue:10-38,41-51`） | 合同筛选存在；不主动附 trainer_id，依赖 JWT 后端范围。 |
| T12 | `RecordForm` → GET active class templates；编辑再 GET record；创建 POST `{attendance_id, theme, source_template_id?, pose_sequence, trainer_notes, homework, completion_rating, improvement_tags, next_focus, status}`，编辑 PATCH 可变字段；保存后逐文件 POST record media（`RecordForm.vue:15-87,90-116`） | draft→completed；若原状态 completed，函数强制继续提交 completed，不退回草稿。create/batch 辅助入口分别用单条 attendance 和 schedule 派生名单。 |
| T13 | `RecordDetail` → 顺序 GET record、media、`student-feedbacks/?class_record_id=`；仅 `role=trainer && record.trainer_id===auth.user.id` 时显示修订、媒体改/删和复制个人模板（`RecordDetail.vue:13-66,69-75`） | 反馈只读；复制模板 POST personal；不提供档案删除/退回草稿。 |
| T14 | `ClassTemplateList` → GET class templates，trainer 可见个人及 active 共享；UI 只让本人 personal 项编辑、启停、disabled 后删除（`ClassTemplateList.vue:10-20,23-27`） | shared 显示只读；筛选合同字段为 scope/status/course_template_id。 |
| T15 | `ClassTemplateForm` → GET active course templates，编辑再 GET template；create 固定 `scope=personal`，update 不传 scope/company（`ClassTemplateForm.vue:13-21,24-25`） | 编辑时仅本人 personal 被判 editable；创建页本身没有角色函数硬门槛，依赖 trainer 路由和后端。 |

### 三、精确 API 与请求体

- `openapi/backend-v2.json` 的字面路径均为 `/api/...`，没有 `/api/v2/`。当前客户端通过统一 base 调用相对路径 `training-plans/`、`class-records/`、`class-templates/`、`student-feedbacks/`、`stage-reports/`，路径一致。
- ADM32 GET 只传 `student_id/trainer_id/status`；详情只传 `linked_records_limit/linked_records_offset`（`trainingPlans.ts:59-63`），与 OpenAPI 一致。管理页面不调用该模块的 create/update/pause/resume/complete/delete。
- ADM33/T11 的 `ClassRecordListFilters` 封闭为 `student_id/schedule_id/trainer_id/status/date_from/date_to/ordering`（`training.ts:26-29,74-78`），与 OpenAPI 一致。
- T12 单条 create 类型当前漏掉 OpenAPI 允许的 `plan_id`（`training.ts:31-35`），update 类型也漏 `plan_id`（`:37-40`）；这不会越权多传字段，但无法完成规划关联/变更。batch 类型把 `common_data/student_overrides` 放宽为任意 `Record<string,unknown>`（`:42-45`），页面当前构造的字段符合合同，但类型层不能阻止内部拼错或额外字段。
- 共享模板 create exact body 当前为 `{company_id?（仅 super）,name,scope:'company_shared',course_template_id,pose_sequence,notes_template}`；update 为 `{name,course_template_id,pose_sequence,notes_template,status}`（`AdminClassTemplatesWorkspace.vue:41-48`）。这些字段均在 OpenAPI `ClassTemplateWriteRequest/ClassTemplateUpdateRequest` 白名单内，没有 owner/store/client id；权威枚举字面值是 `company_shared`，不是 `company`。
- T15 personal create body为 `{name,scope:'personal',course_template_id,pose_sequence,notes_template}`，update 与上述 update 相同（`ClassTemplateForm.vue:20`）。
- ADM37–40 只调用 GET。`studentFeedbacksApi` 和 `stageReportsApi` 虽对 trainer/student 页面暴露写方法（`feedback.ts:38-43`、`reports.ts:26-34`），管理组件没有调用。T18/T19 才调用 report preview/create/update/refresh/publish（`ReportForm.vue:15-19`、`ReportDetail.vue:10-18`），与管理端边界分离。

### 四、17 条必须流程逐项结论

1. **部分成立。** ADM32–40 请求本身没有 company/store override，也未在客户端跨页聚合扩大范围；后端 JWT 范围真实存在。路由覆盖三管理角色。不过当前页面没有三角色真实响应范围自动化，纵深主要依赖后端。
2. **部分成立。** ADM32 有合同三筛选、列表/内联详情和零写动作，直接消费 `progress`。但详情把“关联课时”在缺少 `linked_records` 时回退为 `progress.completed_sessions`（`AdminTrainingPlansWorkspace.vue:15`），属于用另一指标替代服务端关联总数；页面不展示 linked record 的 `session_number`，也不展示 plan 的 `next_session_number`，无详情 loading/latest-wins。
3. **不成立。** ADM33 参数正确且首次 loading/empty 存在，失败赋值前不会主动清 records；但每次筛选/刷新都用全屏 `loading` 隐藏旧列表，没有 request generation/latest-wins，旧请求可覆盖新筛选；没有清筛选，错误通过通用 helper 可能透传动态服务端文本。
4. **部分成立。** ADM34 对档案正文、评分、标签、备注、作业和媒体只读且没有任何写入口；但不显示 `source_template_id/course template`、`plan` 关联，也不 GET/展示反馈。record 与 media 用 `Promise.all`，媒体失败会连同已成功档案一起阻断，未分区。
5. **部分成立。** 课时媒体消费后端短期 `access_url/thumbnail_access_url`，不显示技术引用、存储键或 URL 文本框；服务端按 `sort_order,id` 返回，页面保持顺序并区分图片/视频/storage state（admin workspace `:18-19,80`；后端 `class_record_views.py:279-318`）。但 URL 加载失败没有单项错误/重签按钮，available 项缺 URL 时只得到空媒体；媒体 GET 失败会隐藏整个档案。反馈照片使用 `PrivateMediaImage` 每个 reference 独立重签/重试（`PrivateMediaImage.vue:13-31,35-40`），这一分支成立。
6. **部分成立。** 正常路由只允许 trainer，后端最终校验本人授课/原创建者；T12 对 completed 强制保持 completed，T13 的编辑/媒体/复制动作有 `canEdit` 纵深。缺口是 T11/T12/BatchRecord 没有函数级 role/ownership 门槛，直接挂载并调用仍会 GET/POST；T12 只有服务端在 create/update 时最终拦截。
7. **部分成立。** ADM35 请求固定 `scope=company_shared`，store_manager 没有 UI 写入口且 `remove/save` 有角色检查。若服务端/fixture 意外返回 personal，页面标题与卡片不会显示真实 scope，仍会把它置于“公司共享”语境；company admin 的 canManage 也不会逐项验证 scope，缺防御测试。
8. **部分成立。** 路由与 `canManage` 只允许 super/company；store/trainer/student 直接挂载 editor 时不 GET template 且 save/remove 零写。company admin 不传 company_id。super UI 要求公司，但 `save()` 只硬校验姓名，直接调用可把空公司转换成 `company_id:0`，也未验证公司来自已加载合法选项；因此“显式合法公司”仅靠 HTML required，不满足函数纵深。
9. **部分成立。** 当前 create/update body 字段精确，scope 使用 OpenAPI 的 `company_shared`，disabled 才显示/允许 delete；有历史引用时后端 409，不会在请求前乐观移除。但 ADM35 没有启用/停用动作，状态只能随 ADM36 普通 PATCH；删除成功后才重读，冲突时不重读权威事实。
10. **不成立。** save 有 `submitting` 防重复，delete 也在确认后使用同一 flag；但确认框打开前未占锁，删除/保存/刷新之间没有完整共享锁。引用数据 `Promise.all` 任一失败使编辑器整体失败；无分区重试、dirty/beforeunload、pose/name 完整函数硬校验、400 字段白名单或 409 权威重读。`toAdminHttpFeedback()` 会把 `error.message/detail` 直接放入 DOM（`httpFeedback.ts:10-32`），现有测试甚至断言动态 403/409 文案（`admin-phase8-workspaces.test.ts:105-114`），与本任务的未知技术信息隔离要求冲突。
11. **部分成立。** ADM37/38 只读并逐条显示后端单份反馈，不合并、不写；照片逐 reference 私有重签。缺口是 `feeling` 直接显示 `easy/moderate/hard` 英文枚举（`AdminFeedbackReportsWorkspace.vue:19`），列表无服务端筛选，loading/error/latest-wins 与详情缺失 ID 防御不完整。
12. **基本成立但状态能力不足。** ADM39 不按学员去重，逐条显示版本和 draft/published，未调用 preview，所以不会把实时预览冒充保存报告。缺少合同 status/student/trainer 筛选、后台刷新和 latest-wins，列表读取失败后没有保留/区分旧数据的明确状态。
13. **基本成立但快照展示不完整。** ADM40 只 GET 保存的 report，管理端没有生成、刷新、编辑、发布、撤回或公开链接；published 只调用浏览器 print。当前只展示总课次、出勤率、评分记录数、训练师总结和建议，没有展示冻结快照中的体测对比、反馈分布、训练师/学员摘要或 generated_at，因此不能完整监督保存时事实。
14. **成立。** 列表展示草稿和已发布返回项；详情展示服务端状态，打印仅针对当前已发布只读 DOM，`window.print()` 不上传 PDF、不生成/持久化 URL。页面未展示技术 ID、HTTP/OpenAPI 字样。反馈页的英文 feeling 是业务枚举本地化缺口，但不是技术 ID。
15. **不成立。** ADM37–40 的 404 使用“不存在或不在当前管理范围”的安全文案，网络与其他失败也使用固定兜底；但没有 403/409/5xx 分区或 latest-wins。ADM32 详情与列表共用 error；ADM33/34 的 helper 会透传动态消息，且 ADM34 的两个 GET 无分区。所有这些页面旧请求都可能覆盖新筛选/新详情。
16. **成立。** 本次未改 maturity；ADM33–36/T11–15 保持 LIVE，ADM32/37–40/T16–19 保持 PARTIAL。
17. **不成立。** 现有自动化只覆盖基本渲染、路径、部分 body 和 UI 隐藏，未覆盖要求的三管理角色 JWT 事实、latest-wins、媒体单项失败、共享模板全角色函数纵深/共享锁/字段错误/冲突重读、反馈单份异常、报告多版本冻结快照、未知技术信息隔离等完整矩阵。

### 五、现有自动化证据与独立运行

- `frontend/tests/admin-phase8-workspaces.test.ts:48-115` 共 7 项：ADM33 exact filters/只读、ADM34 基本事实与短期 URL、ADM35 store manager 只读、company admin 路由、ADM36 company/super create body、store manager editor 零 GET，以及动态 403/409 文案。它没有覆盖竞态、字段错误、函数绕过、冲突重读或媒体失败隔离。
- `frontend/tests/trainer-phase8-pages.test.ts:44-124` 共 5 项：T12 attendance-only create、completed 保持 completed、batch 无 `attendance_ids` 且整批语义、媒体分请求/MIME、T14 disabled 后删除与 shared 只读。没有覆盖 T11/T13 的请求竞态/错误/全部 ownership，也没有 T15 exact body与函数纵深。
- `frontend/tests/class-record-api.test.ts:8-47` 共 4 项：class record/batch/template 字面路径、batch/immutable 字段编译负例、单文件 multipart、fresh pose structure。
- `frontend/tests/reports-api.test.ts:6-28` 共 2 项：stage report GET/preview/create/update/refresh/publish 字面路径与 payload；不是 ADM39/40 只读组件行为矩阵。
- `frontend/tests/admin-workspaces.test.ts:78-88,107-118` 只证明 ADM32 空态、ADM37–40 基本渲染与 GET；`:120-130` 证明成熟度文案不泄漏。`frontend/tests/trainer-pages.test.ts` 主要是页面 inventory 和 T16–19 API 是否被调用，不足以证明本流程纵深。
- 2026-08-27 独立运行：`admin-workspaces + admin-phase8-workspaces + trainer-phase8-pages + class-record-api + reports-api + trainer-pages` → **6 files / 37 tests passed**。运行仅出现既有的 `van-loading` stub 与直接 mount route injection/leave-guard warning，无失败。
- 本轮为只读交接，没有运行全量、typecheck 或 build，也没有用通过的 37 项测试替代缺失的逻辑覆盖。

### 六、P1 / P2 缺口汇总

**P1（权限纵深、错误写入或事实错误）**

1. ADM36 super 创建只靠 HTML required，函数可提交 `company_id:0`；未验证目标公司来自合法参考集合。
2. T11/T12/BatchRecord 及 T14/T15 的部分写函数没有完整角色/归属纵深；T14 的 `setStatus/remove` 直接调用时也不复验 `mayManage`。后端会最终授权，但前端不满足零越权请求要求。
3. 共享模板缺确认前共享锁、400 白名单、稳定冲突映射和 404/409 权威重读；通用错误 helper 可把未知 message/detail/HTML 送进 DOM。
4. ADM32 用 `completed_sessions` 回退“关联课时”总数，可能把不同服务端指标显示为同一事实。
5. ADM33/34/37–40 均无 latest-wins；旧请求可能覆盖新筛选或新详情。ADM34 的 record/media `Promise.all` 还会因辅助媒体失败抹掉核心档案展示。

**P2（信息完整性、恢复与体验）**

1. ADM32 不展示 `next_session_number` 和 linked record 的 `session_number`；详情无独立 loading/error。
2. ADM34 缺来源模板、训练规划关联和反馈；课时媒体 URL 失败无单项重签/错误态。
3. ADM35 不防御异常 personal 响应被置于共享语境；ADM35/36 无 dirty/beforeunload、引用数据分区和安全字段错误。
4. ADM37/38 直接显示英文 feeling，缺筛选/latest-wins/细分错误。
5. ADM39 无合同筛选、后台刷新/latest-wins；ADM40 冻结 snapshot 只展示一小部分指标。
6. T11/T12/T14/T15 多处会直接显示后端动态 error.message；T12 缺 `plan_id` 客户端类型能力，batch 内部 body 类型过宽；trainer 表单普遍缺 dirty 与完整字段错误回填。

### 七、整改前成熟度判断

- **执行映射事实**：ADM33–36、T11–15 仍标 `LIVE-V2`；ADM32、ADM37–40、T16–19 仍标 `PARTIAL-LIVE-V2`。本轮没有修改。
- **审查判断**：已有 API、页面和基础测试证明主链存在，但当前实现不能通过本任务 17 条逻辑验收。P1 集中在共享模板函数纵深/冲突处理、列表竞态、错误泄漏和 ADM32 指标替代；P2 集中在监督信息完整性和错误分区。应等待总控明确整改边界后再修改，不能因本次 37/37 通过而提升任何 maturity。

## Comments

- 2026-08-27：F-ADMIN-07 独立复验通过并封存，开始 F-ADMIN-08；已从权威流程、页面映射与 OpenAPI 路径记录审查边界，等待前端只读交接。
- 2026-08-27：完成 F-ADMIN-08 只读现状交接；相关 6 files / 37 tests passed。确认主调用链存在且 maturity 与基线一致，但 17 条逻辑条件尚未闭环；未修改业务代码、测试或 maturity，等待总控审查。

## 总控第一次审查（2026-08-27）

结论：**不通过，只整改 F-ADMIN-08**。用户手机稿仅作为移动端信息层级参考；权限、字段与状态机继续以权威合同为准。不得进入下一功能或自行修改 maturity。整改边界如下：

1. 移除 ADM32、ADM33、ADM35 可见 UI 中的“学员 ID/编号、训练师 ID/编号、场次编号、关联课程编号”等内部数字输入。使用 JWT 可见范围内的姓名/手机号、课程+日期+门店、课程模板名称等可搜索选择器；请求仍只发送 OpenAPI 声明的对应 ID 筛选参数。参考数据读取必须与主列表分区，失败不能抹掉主列表，非法/隐藏选择应清空。
2. ADM32 列表和详情分别建立 generation/latest-wins、首次 loading/后台刷新/error/empty；新筛选保留旧内容直至成功。详情不得用 `progress.completed_sessions` 冒充 `linked_records.total`；缺少服务端事实显示“暂无数据”。展示 `next_session_number`、关联课时的服务端 `session_number` 与分页/总数，绝不本地推算。
3. ADM32 继续严格只读：三管理角色仅按 JWT 范围读取，组件函数不得调用 create/update/pause/resume/complete/delete；补 trainer/student/未知角色直接挂载的安全行为测试，不扩大管理范围。
4. ADM33 增加 list latest-wins、后台刷新、清空筛选、稳定错误分区与保留旧数据；筛选函数验证当前选择确属已加载 JWT 可见参考集合，日期范围合法。未知后端 message/details/HTML 不进入 DOM。
5. ADM34 将核心档案、媒体、反馈拆成独立 generation/loading/error/retry。核心成功不得被媒体或反馈失败遮蔽；显示来源模板名称/安全缺省、训练规划关联和服务端课次序号，并读取 `student-feedbacks/?class_record_id=` 展示单份反馈。管理端仍零编辑、完成、解绑、上传、删除或复制动作。
6. ADM34 媒体保持服务端顺序并只消费短期地址。图片与视频逐项显示 loading/失败/重试；available 但缺少可用 URL 时显示安全失败态，不渲染空 `src`。重试重新取得短期地址，不显示 reference、存储键、永久 URL 文本框或技术状态。
7. ADM35 固定 `scope=company_shared`，并防御异常 personal/unknown scope 响应：不得放进公司共享列表或给予写入口，应显示安全范围错误。门店经理及非管理角色直接调用 save/remove/status 仍零写；列表刷新与筛选 latest-wins。
8. ADM36 的 super_admin 创建必须在 `save()` 函数中验证非空 company_id 且来自成功加载的合法公司选项；关联课程必须属于该公司且为可用选项。company_admin 不传 company_id，固定 JWT 公司。编辑时还要核对返回模板是 `company_shared` 且属于可管理范围；不符零写并安全返回列表。
9. 共享模板 create/update 保持 exact OpenAPI body；不得发送 owner/store/client ID 或多余字段。模板名、体式结构、课程选项、状态在函数层硬校验；400 字段错误只映射白名单字段，保留用户输入。
10. ADM35/36 保存、状态变更、删除和刷新使用一致的共享写锁；删除确认打开前占锁，取消确认释放。404/409 后重读当前模板/列表，写成功与重读失败分区；有历史引用的删除冲突不得显示成功。不得复用会透传动态 message/detail 的 `toAdminHttpFeedback` 来显示未知服务端文本。
11. ADM36 增加干净基线与离开保护；初始引用读取拆分为公司、课程、模板核心，任一辅助失败提供独立重试，不能把已有模板内容清空。创建/编辑路径和 store_manager 受限路径补真实组件回归。
12. T11/T12/BatchRecord/T14/T15 增加函数级角色纵深：非 trainer 直接挂载时零业务读取/写入；T12 编辑只允许返回档案 `trainer_id` 为本人，completed 永不退回 draft；T13/T14/T15 所有媒体、复制、启停、删除、保存函数再次验证本人 ownership/personal scope，不能只靠模板隐藏。后端继续最终授权。
13. 补齐 T12 create/update 的 `plan_id` 合同能力；只有服务端可见合法规划可选，草稿可关联/解除、completed 不可解除。将 batch request 的 `common_data/student_overrides` 从任意字典收紧到精确类型，仍不得发送 `attendance_ids`，不得改变已经封存的原子批量语义。
14. ADM37/38 增加合同筛选、后台刷新、latest-wins、详情独立错误与重试；`easy/moderate/hard` 只显示“轻松/适中/吃力”等本地化语义。每条反馈保持单份事实和私有图片独立失败，不提供任何管理写动作。
15. ADM39 增加 status/student/trainer 合同筛选、清空、后台刷新和 latest-wins；每个版本独立保留，明确草稿/已发布，不以最新版本覆盖历史，也不调用 preview/create/update/refresh/publish。
16. ADM40 展示完整冻结 snapshot：生成时间/周期、四种出勤、评分趋势、体测前后对比、反馈分布、训练师评语摘要、学员反馈摘要，以及训练师总结/下一阶段建议；枚举全部本地化，技术 ID 不显示。管理端仍仅 published 可打印当前 DOM，零生成/刷新/编辑/发布/撤回/公开链接。
17. ADM37–40 的核心/列表/详情统一安全 401/403/404/409/network/5xx 文案和不可泄漏 404；未知 code/message/details/HTML 不进 DOM。旧请求不得覆盖新筛选/新详情，失败时保留已成功事实。
18. 浏览器视觉回归至少覆盖 company_admin 和 store_manager 的 375px ADM33–ADM40：顶部栏/抽屉、无横向滚动、筛选不使用内部编号、只读与可写层级清楚。用户参考图用于卡片密度、标题层级和移动阅读节奏，不照抄其权限按钮。自动化补齐本任务矩阵后跑专项、相关、全量、typecheck、build并写回；ADM33–36/T11–15 维持 LIVE，ADM32/37–40/T16–19 维持 PARTIAL，待总控独立复验。

### 浏览器整改前基线

- 使用 company_admin 本地预览账号在 375×812 检查 `/admin/class-records`、`/admin/class-templates`、`/admin/training-plans`、`/admin/feedback`、`/admin/reports`。顶部栏与管理抽屉入口存在，`/admin/reports` 的 `document.scrollWidth === 375`，未发现横向溢出。
- 明确缺口：ADM33 可见“学员编号/场次编号/训练师编号”，ADM32 可见“学员 ID/训练师 ID”，ADM35 可见“关联课程编号”；与用户参考稿的任务型信息层级及全局“内部 ID 不进入可见 UI”要求不符。
- 当前范围为空，无法从该账号浏览器验证 ADM34/38/40 有数据详情、媒体失败、报告冻结快照；这些必须由真实组件自动化与后续可用数据浏览器验收补足，不能据空态宣称通过。
- 截图证据：`.scratch/frontend-flow-review/evidence/12-admin-teaching-results/01-class-records-mobile.png`、`02-shared-templates-mobile.png`、`03-reports-mobile.png`。全页截图曾出现拼接重复影像；DOM 计数与元素坐标复核确认实际空态仅一份，未将截图伪影记为产品缺陷。

## 前端第一次整改交接（2026-08-27）

本轮只整改 F-ADMIN-08，没有进入下一功能，没有修改 pageRegistry、路由 maturity 或 `docs/domain/**`。当前结论为 `ready-for-human / resolved`，等待总控独立复验；ADM33–ADM36、T11–T15 维持 LIVE，ADM32、ADM37–ADM40、T16–T19 维持 PARTIAL。

### 实现证据

1. `frontend/src/components/admin/AdminTrainingPlansWorkspace.vue` 将 ADM32 的学员/训练师内部编号改为 JWT 范围内姓名与手机号选择器；参考数据与主列表独立 loading/error/retry。列表与详情分别使用 generation/latest-wins，首次加载、后台刷新、失败保留旧事实和安全错误分区成立。
2. ADM32 详情只消费 `next_session_number`、`linked_records.total/results/limit/offset` 和服务端 `session_number`，缺失时显示“暂无数据”，不再用完成记录数替代关联总数。三管理角色只读，trainer/student 直接挂载零业务请求。
3. 最新复验缺口已收口：`AdminTrainingPlansWorkspace.vue:24,29` 在已有 `selected` 时仍显示“正在刷新详情”；失败保留旧详情并显示稳定错误和“重试详情”。详情 generation 防止旧响应覆盖新选择。
4. `frontend/src/components/admin/AdminClassRecordsWorkspace.vue` 将 ADM33 的学员、训练师、场次改为合法参考选择器；列表支持清筛选、后台刷新、latest-wins、日期硬校验和安全错误，失败保留旧结果。
5. ADM34 将档案核心、媒体、反馈拆为独立读取代次、loading、error 和 retry。核心显示来源模板名称、规划关联、服务端课次号；反馈按 `{class_record_id}` 读取单份事实。媒体保持服务端顺序，图片/视频逐项处理短期 URL 与失败重试，管理端零写动作。
6. `frontend/src/components/admin/AdminClassTemplatesWorkspace.vue` 固定公司共享 scope 并过滤异常 personal/unknown 响应；store_manager 和非管理角色函数级零写。super_admin 公司、课程合法集合和模板 scope/company 均在函数内复核。
7. 共享模板 create/update 仅提交 OpenAPI 白名单字段；保存、状态、删除、刷新共用写锁，删除确认阶段即占锁。400 仅白名单字段回填；404/409 权威重读；未知动态 message/details/HTML 不进入 DOM。编辑器有 baseline、dirty、route leave/beforeunload，引用数据分区失败可重试且不抹除核心。
8. `frontend/src/api/modules/training.ts` 补齐草稿档案 `plan_id` create/update 类型，收紧 batch `common_data/student_overrides`，继续禁止 `attendance_ids`。
9. `frontend/src/views/trainer/RecordList.vue`、`RecordForm.vue`、`BatchRecord.vue`、`RecordDetail.vue`、`ClassTemplateList.vue`、`ClassTemplateForm.vue` 和 `ClassRecordMediaUploader.vue` 增加 trainer/本人 ownership/personal scope 的函数纵深；非 trainer 直接挂载零业务读写。草稿可关联或解除合法可见规划，completed 不提交 plan 变更。
10. `frontend/src/components/admin/AdminFeedbackReportsWorkspace.vue` 为 ADM37–ADM40 增加命名参考筛选、清空、后台刷新、列表/详情 latest-wins、旧事实保留和安全错误。感受、状态等枚举本地化；反馈保持单份事实及私有图片，无管理写动作。
11. ADM39 保留每个服务端版本及草稿/已发布状态，不做“最新版本”覆盖；ADM40 只读完整冻结快照，published 仅打印当前 DOM，不调用生成、刷新、编辑、发布或撤回接口。
12. ADM40 体测前后对比现在显示日期、身高、体重、脊柱/骨盆/肩部体态、柔韧、核心、备注和私有照片。照片由 `PrivateMediaImage` 重新鉴权短期地址，不显示媒体引用或永久 URL。

### 自动化与复验

- 新增/扩展 `frontend/tests/admin-teaching-results-flow.test.ts`：ADM32 列表与详情 latest-wins、旧详情后台刷新、失败保留与安全重试；ADM34 分区；ADM37 latest-wins；ADM40 完整非空体测前后值、两张私有照片 `src/alt`；trainer/student 纵深零请求。
- 扩展 `frontend/tests/admin-phase8-workspaces.test.ts`：共享模板范围、三管理角色权限、exact body、非法公司、共享写锁和安全错误。
- 扩展 `frontend/tests/trainer-phase8-pages.test.ts`：plan 精确请求、batch 精确 body、媒体 ownership、非 trainer 零读写和个人/共享模板状态。
- 定向红灯证据：新增 ADM32 旧详情测试在修复前因缺少“正在刷新详情”失败；实现后转绿。
- 定向：`3 files / 26 tests passed`。
- 全量：`38 files / 444 tests passed`。
- `npm run typecheck`：通过。
- `npm run build`：通过，Vite `671 modules transformed`。

### 375px 浏览器证据与明确遗留

- company_admin 已在 375×812 实测 ADM33、ADM35、ADM32、ADM37、ADM39 及 ADM34/38/40 安全缺失详情；页面宽度均未超过视口，顶部栏/管理抽屉可用，筛选不再显示内部编号，管理只读页没有业务写按钮。详情有数据分支由上述真实组件自动化覆盖。
- 已向窗口 1、窗口 2 和审查窗口请求复用现有 store_manager 会话；三方均没有可接管的已登录 store_manager 页面。遵守凭据与会话安全边界，本轮没有擅自退出 company_admin、输入敏感凭据或伪造 store_manager 浏览器证据。store_manager 的函数权限、路由与组件行为已有自动化覆盖，但其 375×812 真实会话视觉仍需总控/人工在可用账号会话下复核。
- 浏览器临时 375×812 viewport 已在检查完成后恢复。

## Comments（整改）

- 2026-08-27：完成 F-ADMIN-08 第一次整改与最新两项复验补漏；相关、全量、typecheck、build 全部通过。maturity 未修改。唯一未伪造的遗留是缺少可接管 store_manager 登录会话，等待总控人工补充该角色 375px 浏览器视觉证据。

## 总控独立复验（2026-08-27）

结论：**通过并封存 F-ADMIN-08 的逻辑整改**。保持 `Status: ready-for-human`、`Progress: resolved`，不修改任何页面 maturity。

- 独立复核 ADM32 的详情刷新实现：已有详情会在后台请求期间继续显示，同时出现“正在刷新详情”；失败保留旧事实、显示稳定错误和“重试详情”；generation 只接纳最后一次请求。新增测试先在旧实现上稳定失败，修复后通过。
- 独立复核 ADM40 的非空体测快照测试：前后体测覆盖身高、体重、脊柱/骨盆/肩部体态、柔韧、核心、备注和两张私有照片短期地址及替代文本，不再用 `before/after: null` 代替分支证据。
- 相关回归独立执行：`7 files / 50 tests passed`；新增定向文件独立执行：`1 file / 7 tests passed`。
- 全量独立执行：`38 files / 444 tests passed`；`npm.cmd run typecheck` 通过；production build 通过，Vite 6.4.3、671 modules transformed。
- 静态复核确认 ADM32–ADM40 未出现 `/api/v2`，ADM32/ADM33/ADM35 已移除可见内部编号筛选；pageRegistry 仍为 ADM33–36、T11–15 LIVE，ADM32、ADM37–40、T16–19 PARTIAL。
- 浏览器证据边界保持诚实：company_admin 的 375×812 检查和截图有效；store_manager 没有可接管的已登录会话，未擅自登出、输入凭据或伪造实机结果。其路由、组件和函数级只读权限由自动化覆盖，375×812 真实账号视觉作为人工补充证据，不阻断本次逻辑封存。
- 后续全局可见术语审查需继续关注 T11 训练师列表仍使用“学员编号/场次编号/训练师编号”筛选；它不属于本任务第 1 条指定的 ADM32/33/35 整改边界，未在本轮越界修改，将在训练师对应流程审查时处理。
