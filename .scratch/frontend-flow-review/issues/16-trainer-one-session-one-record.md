# 16 教练一人一课一档与媒体

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 流程：`F-TRAINER-04`
- 页面：T11 课时档案列表、T12 单人/批量建档与修订、T13 已保存档案/媒体/反馈区
- 主链：`T11 草稿 -> T12 编辑/完成 -> T13 只读详情与修订入口`；单人创建只从本人已开始场次的 present/late attendance 进入；批量创建覆盖整场全部 eligible attendance
- 当前基线：T11–T13 课时档案与媒体为 `LIVE-V2`；T13 反馈区仍按现有文档成熟度，不在本任务擅自升级
- 不在本任务：T14–T15 模板生命周期、T16–T19 反馈/阶段报告完整流程、ADM/S 端复审、修改 pageRegistry/maturity/docs/domain

## 权威输入

- `CONTEXT.md`
- `docs/frontend/phase-2-5-backend-contract.md` 的“课时档案、课时媒体与课时模板”及错误合同
- `docs/frontend/page-component-map.md`
- `.scratch/mobile-ui-definition/pages.md`
- `.scratch/mobile-ui-definition/interaction-flows.md` 的 `F-TRAINER-04`
- `.scratch/mobile-ui-definition/interaction-map.md`
- `openapi/backend-v2.json`
- 已封存 task 13 的 F-TRAINER-01 课时履约结论、task 15 的训练规划关联事实；必须重新核对当前源码，不能仅引用旧结论替代本流程验收
- 用户手机稿仅作 375px 视觉层级参考，不作权限、状态机或 API 合同

## 必须成立的流程

1. T11 仅 trainer 且 JWT 本人范围读取；响应中异常他人档案不进 DOM。待填写、draft、completed 的入口语义明确：draft 进 T12，completed 进 T13，不允许 completed 回草稿。
2. T11 核心列表与筛选引用分区 loading/background/error/retry，路由和快速筛选 latest-wins；辅助读取失败不抹掉已成功档案，内部页面 ID/API/HTTP/OpenAPI/技术字段不进入可见文案。
3. T12 新建只接受可信 attendance_id；首次及保存前重读 schedule、attendance、既有 records，必须本人授课、场次已开始、attendance 为 present/late、尚无档案。query 注入、他人场次、未开始、absent/leave、已有档案均零 POST。
4. 单人创建 body 只含合同允许字段和合法 attendance 绑定；主题 trim 后必填，评分/标签/体式/评语/作业/下次重点按合同硬校验。来源模板与训练规划只能从当前可见服务端选项选择，隐藏/注入值不得提交。
5. T12 编辑只允许原授课训练师，不能更换 attendance/student/schedule/source template；PATCH 至少一个变化字段并只发白名单。completed 只能进入明确修订模式且仍保持 completed，不得退回 draft。
6. 批量建档只允许本人已开始且可建档场次；eligible 集合完全来自服务端 present/late 且排除已有档案。请求不得发送 `attendance_ids`，公共内容和逐人 overrides 精确，失败必须显示整批未创建，不制造部分成功。
7. 创建 draft 与 complete、编辑 draft 与完成、completed 修订的状态按钮和函数门槛一致；所有写共享防重复锁。409/404 后重读 schedule/attendance/record 并收敛权威状态，失败保留输入。
8. T13 详情按本人授课/后端 JWT 权限读取；completed 明确不可逆、无删除/退草稿。原授课训练师可进修订；无权、取消场次或对象不可访问转只读/稳定错误。
9. T13 核心档案、媒体、反馈至少分区 loading/background/error/retry/latest-wins；核心成功不被辅助失败抹掉。快速 record A→B 不得将旧媒体/反馈挂到新档案。
10. 图片/视频单文件逐项上传，10MiB、每档案最多 20 项、MIME 白名单、临时 URL 与失败项独立保留；不出现永久 URL 文本框。上传/删除/重排/重试共享合理锁并消费服务端结果，不制造假成功。
11. 媒体处理中、成功、失败、存储不可用、数量上限、413/503 均有稳定恢复；失败项可单独重试，成功项不因另一项失败消失。临时 URL 不写回业务持久字段或日志。
12. T13 结构按课程与学员身份、主题、体式、评分、训练师评语、作业、标签、下次重点、媒体分区；团课编辑必须持续显示当前 schedule + student，避免错人。
13. 表单和媒体覆盖 dirty/离开保护、成功清 dirty、失败保留；401/403/404/409/413/network/5xx 和稳定 code 使用安全中文，未知 message/details/HTML、内部 ID 不进 DOM。
14. 375×812 真实训练师有数据浏览器覆盖 T11→T12→T13、团课身份、draft/完成/修订、媒体成功与失败重试、返回链和无横向滚动。无可接管会话时只列人工补证，不登出/切换现有账号、不输入凭据、不用空态或源码冒充。
15. 自动化至少覆盖：non-trainer 零读写、本人/他人范围、T11 三状态路由、latest-wins、单人创建全部 preflight 与 exact body、注入 template/plan 拒绝、draft/complete/修订不可逆、changed PATCH、批量 exact body 无 attendance_ids/原子失败、A→B详情竞态、核心/媒体/反馈分区、媒体 MIME/10MiB/20项/失败重试/并发锁、404/409/413/503收敛、dirty/防重/技术信息隔离；最后跑专项、相关、全量、typecheck、build。

## 首轮请求

请前端窗口先只读核对，不修改业务代码、测试、pageRegistry、maturity 或 `docs/domain/**`，逐项写明：

- T11/T12/T13 的组件、路由、API 字面路径、query/body、页面成熟度与从 T11 到 T12/T13 的真实分流；
- 单人创建、草稿编辑、完成、completed 修订、批量建档的首次/写前权限事实、状态门槛、exact payload、防重复和冲突重读；
- schedule/attendance/record/template/plan 的可信来源与注入防御；
- 核心/媒体/反馈的 loading/empty/background/error/retry/latest-wins、dirty 与安全错误；
- 媒体 MIME/10MiB/20项、逐项状态、临时 URL、失败重试和锁的真实证据；
- 现有测试能证明与不能证明的分支，以及 375px 浏览器当前是否存在可接管的真实有数据训练师会话。

## Comments

- 2026-08-27：F-TRAINER-03 经两轮整改和总控独立复验通过并封存；开始 F-TRAINER-04，只授权只读交接，未授权修改代码或成熟度。

## 前端只读现状交接（2026-08-27）

### 结论

- 当前 `T11/T12/T13` 的 registry 成熟度均为 `live`，课时档案与课时媒体已接真实 `/api/...` 合同；本轮未修改任何成熟度。T13 的反馈区只按既有只读能力核对，没有擅自升级反馈业务。
- 现有实现已经覆盖本人授课的基本读取、单人/批量建档、草稿与完成状态、completed 修订、媒体逐文件上传和三分区详情；但按本任务 15 条严格验收仍为**不通过**。核心阻断集中在保存前权威事实未重读、编辑 PATCH 非 changed-only、团课建档缺少持续可见的 schedule + student 身份、批量响应防御及媒体状态/dirty 生命周期。
- 本轮严格只读：未修改 `frontend/src/**`、`frontend/tests/**`、`pageRegistry`、maturity 或 `docs/domain/**`；仅补写本任务文件。

### 路由、组件、成熟度与 API 字面路径

| 页面 | 路由与组件 | 当前分流/成熟度 |
|---|---|---|
| T11 | `/trainer/records` → `frontend/src/views/trainer/RecordList.vue`；registry 仅 `trainer` | `live`。`draft` 行进入 T12 编辑，`completed` 行进入 T13；页面用说明文案把“待填写”导向点名/履约入口，本列表本身不生成未建档 attendance 行。 |
| T12 | `/trainer/records/create`、`/trainer/records/:id/edit` → `RecordForm.vue`；`/trainer/batch-record/:scheduleId` → `BatchRecord.vue` | `live`。单人新建依赖可信 `attendance_id` query；编辑依赖 route `id`；批量由 schedule id 进入。 |
| T13 | `/trainer/records/:id` → `RecordDetail.vue` | `live`。completed 无删除/退草稿；原记录训练师可进入修订和媒体操作。 |

真实调用合同（`frontend/src/api/modules/training.ts:31-86`、`openapi/backend-v2.json`）：

- `GET/POST /api/class-records/`；GET 只使用 `date_from/date_to/ordering/schedule_id/status/student_id/trainer_id` 中的合同参数。
- `GET/PATCH /api/class-records/{record_id}/`。
- `POST /api/class-records/batch/`，body 仅 `schedule_id/common_data/student_overrides`，没有 `attendance_ids`。
- `GET/POST /api/class-records/{record_id}/media/`；`PATCH/DELETE /api/class-records/{record_id}/media/{media_id}/`。
- `POST /api/class-records/{record_id}/unlink-plan/` 已有 API 封装，但本流程 UI 没有虚构解绑动作。
- 单人 create 必填 `attendance_id/theme`，可选 `plan_id/source_template_id/pose_sequence/trainer_notes/homework/completion_rating/improvement_tags/next_focus/status`；update 不允许更换 attendance/source template。OpenAPI `additionalProperties=false`。

### 1. T11 本人范围与三状态入口

证据：`RecordList.vue:17-26` 定义可见学员/场次、合同筛选和加载；`:28` 起渲染列表。组件以 `canRead` 限制 trainer，筛选器不允许公司、门店或自由 trainer 覆盖；学员/场次引用在客户端收口到当前训练师关系。`draft` 进入 T12，`completed` 进入 T13，页面没有 completed→draft 动作。

偏差：列表响应直接赋值 `records.value = result`，没有再次过滤 `record.trainer_id === auth.user.id`；异常他人档案会进入 DOM。现有测试也未证明 non-trainer 零请求、异常他人响应隔离、未知状态安全分流。此项为 **P1**。

### 2. T11 loading、错误、后台刷新与 latest-wins

核心列表与筛选引用使用独立 loading/error；核心后台刷新保留已成功行，列表请求有 generation 防旧响应覆盖，错误为固定中文且不直显后端 message/details。筛选重置只构造声明参数。

偏差：学员与场次引用由一个 `Promise.all` 耦合，任一失败会让两类引用一起不可用；组件只在 mount 和显式筛选时加载，没有 route watch，未证明快速路由/route query 切换。专项只覆盖核心刷新保留与 latest-wins，没有覆盖引用局部失败、路由竞态。此项为 **P2**。

### 3. T12 单人创建可信 attendance 与首次/保存前 preflight

证据：`RecordForm.vue:27-29` 解析 route id/query；`:52-58` 分别读取模板、计划、schedule、attendance、existing records；首次加载会验证：route attendance 必须出现在服务端返回的当前场次签到事实中、场次训练师为本人、已开始、状态为 `published/completed`、attendance 为 `present/late` 且属于该场次、该 attendance 尚无记录。query 注入、他人场次、未开始、absent/leave、已有档案会阻断首次 POST。

偏差：`save()`（`:104-136`）保存前**不会重读** schedule、attendance、existing records，直接使用首次加载形成的 `authorized`。页面打开后若授课人/状态/attendance/已有档案发生变化，前端仍会发 POST，只依赖后端拒绝，不满足“保存前权威重读、非法情况零 POST”。这是 **P0**。

### 4. 单人 create exact body、硬校验与模板/计划注入

证据：`RecordForm.vue:100-119` 构造白名单 body；create 只绑定 `attendance_id`，不发送 schedule/student。主题 trim 必填、评分整数 1–5、体式名称/时长、标签 trim/去重均有函数校验。模板和 plan 必须能在已加载选项中找到，直接注入未知 id 不提交。现有测试证明 attendance 精确绑定、无 schedule_id、未知 template/plan 拒绝。

偏差：theme 最大 200、next_focus 最大 500 目前主要依赖 HTML `maxlength`，函数入口没有同等硬校验；plan 响应没有再校验返回项确属当前 student/合法状态，模板响应也没有对异常个人模板 creator 或共享范围做纵深响应过滤。此项为 **P1**。

### 5. 草稿编辑、完成与 completed 修订

证据：编辑先 GET record，并要求 `record.trainer_id` 为本人；completed 会锁定为 completed，页面没有退回 draft；attendance/student/schedule/source template 没有可编辑控件。`saving` 是共享写锁。状态按钮区分保存草稿、完成档案和 completed 修订。

偏差：

- `updatePayload()`（`:100`）每次发送全部允许内容字段，不是 changed-only；零变化也能 PATCH，不满足“至少一个变化字段并只发变化白名单”。**P0**。
- 保存前不重读 record 所有权/状态，也不重读 schedule/attendance；转交、取消或状态并发变化时仍可能先发 PATCH。**P0**。
- 编辑授权仅凭 record，不读取 schedule，无法在前端收口取消场次。**P1**。

### 6. 批量原子建档

证据：`BatchRecord.vue:27-49` 分区读取 schedule/attendance/records；仅 trainer、本人成为授课训练师、已开始且状态 `published/completed` 时可写。eligible 只取 `present/late`，已有任一 eligible record 时 `hasExistingRecords` 阻断整批。`:49-76` 调用 batch create，body 精确为 `schedule_id/common_data/student_overrides`，不发送 `attendance_ids`；成功消费返回 created 数量，失败明确“整批未创建”，不制造部分成功。

偏差：

- attendance 响应只按状态过滤，没有再验证每项 `schedule_id === route scheduleId`，异常跨场 attendance 可进入 eligible/overrides。**P1**。
- 保存前不重读 schedule/attendance/records；已有档案、转交、状态或 attendance 并发变化时不能做到零 POST。**P0**。
- 404/409 后没有权威三事实重读；route `scheduleId` 在 setup 时固定且无 route watch，同组件复用到另一场次不会重载。**P1**。

### 7. 状态按钮、共享锁、冲突收敛与输入保留

单人写共用 `saving`，批量写也共用自身 `saving`；函数入口均有防重复。单人 404/409 会保存 plain draft、重载事实后恢复输入；若权限已失则授权保持锁定。媒体上传失败与数据库档案保存分开表达：档案成功但外部媒体失败会提示已保存档案及失败件数，这是外部存储边界，不冒充数据库部分成功。

偏差：单人冲突重读不等于保存前 preflight；批量没有 404/409 重读。批量失败后重试事实读取会把当时用户输入设成新 baseline，可能错误清除 dirty。现有测试未证明同一写函数的 Promise 并发只发一次、批量冲突收敛、create-completed/update-completed exact status。此项 **P1**。

### 8. T13 权限、不可逆与取消场次

证据：`RecordDetail.vue:24-25` 只允许 trainer 读取，并仅原 `trainer_id` 可编辑；页面没有删除、退回 draft或改 attendance。completed 只显示完成并提供修订入口。

偏差：核心响应没有防御性过滤异常他人 record，因此后端异常返回时会只读显示；T13 不读取 schedule，`canEdit` 只检查原训练师，无法在前端识别取消场次并隐藏修订/媒体动作。后端仍会终审，但不满足本任务的页面纵深收口。此项 **P1**。

### 9. T13 核心/媒体/反馈分区与 A→B 竞态

证据：`RecordDetail.vue:41-82` 分开 `loadCore/loadMedia/loadFeedback/loadAll`，各自 generation、loading/error/retry，辅助失败不抹掉核心。`:138` watch record id；切换时先清媒体/反馈，旧请求不能覆盖 B，专项测试已证明 A→B 旧媒体/反馈不挂到新档案。核心后台刷新保留旧事实并显示刷新态。

偏差：A→B 时旧核心 record 在 B 请求完成前仍显示，页面没有明确标记“上一条事实”；现有测试甚至把保留旧核心作为预期。虽然第 9 条明确禁止的是旧媒体/反馈，仍存在身份归属 UX 风险。反馈响应若恰有一条，没有再验证其 `class_record_id`。此项 **P2**。

### 10–11. 媒体逐项状态、限制、临时 URL、重试与锁

证据：`ClassRecordMediaUploader.vue:18-97`：

- 仅 JPEG/PNG/WebP/MP4/QuickTime；文件必须 `>0` 且 `<=10 MiB`，已有+队列最多 20 项。
- 每文件独立上传，队列状态为 pending/uploading/success/failed；单项失败可重试，已成功项不因另一项失败消失。
- `uploadAll/retry` 先 GET record 复核 ownership；共享 `writing` 防上传/重试并发。
- 不存在永久 URL 文本框；短期 URL 只用于渲染，不写回 record、路由、日志或登录态。

`RecordDetail.vue:54-82,87-136` 将核心/媒体/反馈分区；caption/delete/refresh 共用 `mediaWriting`，写前重新核对 record 所有权，删除失败保留原项。短链缺失或过期可重新拉媒体列表，不自行拼 URL。413/503 使用固定安全提示。

偏差：

- 服务端 `uploading/pending_delete/upload_failed` 当前统一显示为“媒体地址已失效，重新获取”，没有处理中、待删除、上传失败的独立中文与正确恢复动作。**P1**。
- API 支持 `sort_order` PATCH，但页面没有媒体重排交互。**P1**。
- uploader ownership 复核失败时只是返回，失败项没有新的稳定原因；缺少 413/503 单项恢复、混合成功失败的真实组件覆盖。**P2**。
- 媒体写前不读取 schedule，取消场次仍只依赖后端阻断。**P1**。

### 12. 档案结构与团课身份防错

T13 展示学员、主题、课日/门店/训练师、状态/评分、体式、训练师评语、作业、标签、下次重点、媒体和反馈。T12 create 的 preflight 能用 attendance 找到当前 schedule/student。

偏差：授权成功后的 T12 表单没有持续显示当前 schedule + student；edit 模式也没有显式课程/学员身份块。团课快速逐人建档时无法靠页面持续核对“正在给哪一场、哪位学员建档”。T13 有 student 但没有课程/场次名称，仅日期/门店/训练师。这是错人风险，列为 **P0**。

### 13. dirty、错误、防重与技术信息隔离

单人表单 baseline 覆盖业务字段、plan/template；route leave 与 beforeunload 会阻止未保存业务表单离开，保存成功更新 baseline，失败保留输入。核心错误均使用固定中文，没有把未知 message/details/HTML、HTTP/API/OpenAPI 或内部 key 注入 DOM。批量也有业务字段 baseline 与离开保护。

偏差：单人页面的媒体队列没有纳入父级 dirty；选文件或移除队列不会触发离开确认。批量事实失败后用户填写、再成功重试会重设 baseline，可能把未保存输入误判为干净。函数最大长度硬校验和多类 401/403/404/409/413/network/5xx 真实组件测试不完整。此项 **P1**。

### 14. 375×812 浏览器证据

本轮没有可确认可接管且含真实训练师有数据会话的浏览器证据；未登出现有账号、未输入预览凭据，也没有用空态或源码冒充 T11→T12→T13 主链。仍需人工补证：团课身份块、draft/完成/修订、媒体混合成功失败与单项重试、返回链、键盘/确认框、横向滚动和 375×812 长内容布局。

### 15. 自动化现状与本轮验证

本轮只读运行：

`npm.cmd test -- --run tests/class-record-api.test.ts tests/trainer-record-fulfillment.test.ts tests/trainer-record-detail-media.test.ts tests/trainer-phase8-pages.test.ts --reporter=dot`

结果：**4 files / 32 tests passed**。

已有证明：API exact body 与 batch 无 `attendance_ids`、基本创建 preflight、未知 plan/template 注入阻断、评分校验、冲突后草稿保留、批量 records 分区重试、MIME/空文件/恰好 10 MiB/超过上限/20 项、ownership、upload-all 防并发、T13 三分区、A→B 媒体/反馈隔离、短链重读、caption/delete 共享锁。

未被现有自动化证明：

- non-trainer 零读写、异常他人 record 响应不进 DOM、T11 所有状态分流和引用失败隔离；
- 单人/批量保存前二次 preflight、跨 schedule attendance 响应防御、批量 404/409 权威收敛；
- create draft/completed、draft→completed、completed revision 的全套 exact body 与 changed-only PATCH；
- route 快速切换 T11/T12/batch、同一 Promise 写防重、取消场次零写；
- 团课 schedule + student 持续身份、theme/next_focus 函数长度硬校验；
- media `uploading/pending_delete/upload_failed`、413/503 单项恢复、混合成功失败、重排、媒体队列 dirty；
- 375×812 真实有数据训练师浏览器主链。

本轮是只读审查，未运行全量、typecheck、build，也未以专项通过替代流程验收。

## 缺口优先级汇总

### P0（必须先修）

1. T12 单人和批量保存前不重读 schedule/attendance/records，无法在转交、状态、点名或并发建档变化时做到非法零写。
2. T12 编辑不是 changed-only，零变化也会发送整份 PATCH；保存前也不重读 record 权限/状态。
3. T12 单人/团课建档没有持续显示当前 schedule + student，存在错人建档风险。

### P1（正式验收前补齐）

1. T11/T13 对异常他人 record 响应无 DOM 防御；batch attendance 无同场次响应防御；plan/template/feedback 响应防御不完整。
2. Batch 无 route watch、无冲突权威重读；批量事实重试可能错误清 dirty。
3. T13/T12 不读取取消场次事实来收口修订/媒体动作。
4. theme/next_focus 仅 HTML 长度约束；媒体队列不计 dirty。
5. 媒体状态语义混淆，缺重排和 413/503/混合结果的组件闭环。

### P2（体验和证据补强）

1. T11 两类引用读取被 `Promise.all` 耦合，缺独立失败恢复。
2. T13 A→B 暂留旧核心而无清晰归属提示。
3. uploader 权限复核失败缺稳定的单项反馈。
4. 自动化和 375×812 有数据人工链路仍有上述空白。

## 总控第一次审查（2026-08-27）

结论：**不通过，只整改 F-TRAINER-04。** 现有 `4 files / 32 tests passed` 只能证明基础合同与部分媒体边界，不能抵消写前事实、changed-only、错人识别和媒体生命周期缺口。不得进入 F-TRAINER-05，不得修改 T11–T13 maturity、pageRegistry 或 `docs/domain/**`。

1. T11 增加组件函数级 trainer 门槛与响应纵深：非 trainer 零 records/引用请求；records 落状态前只保留 `trainer_id===auth.user.id`。draft 只进 T12、completed 只进 T13，未知状态只读且不猜路由。
2. T11 学员引用、场次引用拆成独立 loading/background/error/retry/generation；一类失败不清另一类。列表、引用、route/query/筛选快速变化 latest-wins；后台失败保留已成功列表。
3. T12 新建首次和每次保存前都重读 schedule、该场 attendances、该场 existing records；只在本人授课、场次已开始且为允许状态、目标 attendance 同场且 present/late、没有已有档案时写。任一读取失败、转交、取消/不可用、点名变化、已有档案均零 POST。
4. 单人 preflight 必须把 route attendance 解析为服务端实体，并持续显示不可编辑的“课程/场次 + 学员”身份块；create/edit/completed 修订全过程都显示，切换 route 时旧身份先清除或明确标记刷新，不能把 A 身份留在 B 表单。
5. 单人 create 函数硬校验 theme trim 后非空且长度合同、next_focus 等文本长度、评分整数 1–5、pose/tags 合法；body 只发合同白名单。plan 只接受同 student 且可用的响应项，template 只接受当前本人或可用公司共享项；异常注入/跨域响应零写。
6. T12 编辑首次及每次保存前重读 record + schedule + attendance，校验原授课训练师、绑定不变、场次未取消/可维护、attendance 仍合法。completed 仅明确修订模式且 status 永远 completed；draft 才可保存 draft/完成。
7. 编辑建立服务端 baseline；PATCH 只发送相对最新写前 record 发生变化的允许字段，至少一项。零变化零 PATCH；attendance/student/schedule/source_template/status 非法变化不得进入 payload。
8. create draft、create completed、draft update、draft→completed、completed revision 的按钮/函数状态矩阵一致，共享单飞锁。成功清 dirty；失败保留输入。404/409 后重读 record/schedule/attendance/records，若对象消失、转交、取消或已有档案，锁定旧写态。
9. Batch 首次及保存前重读 schedule/attendances/records；attendance 落状态前必须同时满足 `schedule_id===route scheduleId` 与 present/late，existing records 以 attendance_id 防御过滤。保存前事实变化或任一读取失败零 batch POST。
10. Batch exact body 继续只有 `schedule_id/common_data/student_overrides`，绝不发送 `attendance_ids`。overrides 只能来自保存前服务端 eligible 全集，不允许客户端漏人/加人。响应必须核对整批成功；异常部分响应或失败统一显示“整批未创建”并重读，不渲染部分成功。
11. Batch 增加 route schedule watch/latest-wins；A→B 先清 A 的 schedule/attendance/records 身份与 eligible。404/409 后分区重读三事实，保留输入但不把重试后的事实加载误写为新 baseline，dirty 仍准确。
12. T13 核心 record 落状态前校验原训练师/route id；异常他人或错 id 不进 DOM。读取 schedule 并显示课程/场次名称与学员身份；取消/不可维护场次隐藏修订和媒体写动作，核心仍按后端授权只读。
13. T13 core/media/feedback 保持独立 generation，并补 feedback `class_record_id===route id` 防御。A→B 时旧核心不能以 B 身份展示：清除或明确“正在切换”且禁用全部动作；旧媒体/反馈继续不得覆盖。
14. T13 内容按身份、主题、体式、评分、评语、作业、标签、下次重点、媒体分区；不得显示内部 record/attendance/schedule ID。completed 明确不可逆、无删除/退草稿；原授课训练师在仍可维护时才进入修订。
15. 媒体服务端状态分别映射 `uploading/pending_delete/upload_failed/available` 的稳定中文与正确恢复动作；不得把处理中/失败统一误报“地址失效”。413/503、limit reached、storage unavailable、operation in progress 都保留成功项与失败项，可单项重试。
16. 媒体上传/重试/caption/删除/重排使用共享写事实门槛：写前重读 record + schedule，原训练师且场次可维护；取消/转交/读取失败零媒体写。实现服务端 `sort_order` 重排，不做仅本地排序；响应失败不乐观变更。
17. 媒体选择队列纳入父表单 dirty/离开保护：待上传、上传中、失败待重试、从队列移除均有准确 dirty 生命周期；成功绑定或明确放弃后清理。临时 URL 只渲染，不持久化、不打印；无永久 URL 输入。
18. 两页和 uploader 使用稳定安全错误：400 白名单字段，401/403/404/409/413/503/network/5xx 固定中文，unknown code/message/details/HTML、HTTP/API/OpenAPI、T11/T12/T13、内部 ID 不进 DOM。权限复核失败给每个受影响媒体项稳定原因。
19. 新增真实组件专项覆盖：non-trainer 零请求、他人响应隔离、T11 状态分流/引用独立失败；单人保存前全部竞态零写、身份块、exact create 五状态、changed-only PATCH/completed revision；batch 同场过滤/保存前重读/route A→B/无 attendance_ids/全量 overrides/原子失败；T13 core/media/feedback A→B、取消场次只读；媒体四状态/MIME/10MiB/20项/混合失败/单项重试/413/503/重排/共享锁/dirty；安全文案与重复提交。跑专项、相关、全量、typecheck、build并写回。
20. 375×812 仍在有真实训练师有数据会话时补 T11→T12→T13、团课身份、draft/完成/修订、媒体混合结果/重试/重排、返回链与无横向滚动；没有会话继续人工待验，不切换账号、不输入凭据、不用空态/源码冒充。逻辑整改不得擅自改变当前 maturity。

## 第一次整改交接（2026-08-27）

### 结果

- 20 项逻辑整改已完成，`T11/T12/T13` maturity、`pageRegistry`、`docs/domain/**` 均未修改；未进入 F-TRAINER-05。
- 375×812 真实有数据训练师浏览器主链仍为人工待验：本轮没有可确认可接管的真实训练师会话，因此未登出、未切换账号、未输入凭据，也未以空态或源码冒充视觉证据。

### TDD 红绿证据

- 新增真实组件测试前，`trainer-one-session-record-hardening.test.ts` 首轮 **3/3 failed**，稳定复现：T11 他人响应进入 DOM、T12 不显示课程/学员身份且保存前不重读、编辑发送整份 PATCH。
- 完成最小切片后该文件转绿，并继续扩展批量、详情和媒体回归。
- 最终 F-TRAINER-04 专项：**6 files / 43 tests passed**。
- 全量前端：**45 files / 532 tests passed**。
- `npm.cmd run typecheck`：通过。
- `npm.cmd run build`：通过，Vite 6.4.3，**672 modules transformed**。

### 20 项整改落点

1. `RecordList.vue` 在函数入口保持 trainer-only，records 落状态前按当前 `trainer_id` 过滤；draft/completed 精确分流，未知状态渲染“状态待确认”且没有链接。
2. T11 学员与场次引用拆成两套 loading/error/retry/generation；任一失败不清另一类，核心列表独立 latest-wins、后台刷新保留旧列表；route fullPath 变化重读。
3. `RecordForm.vue` create 首次及每次保存前都重读 schedule/attendances/records；转交、未开始、取消/非法状态、attendance 非同场或非 present/late、已有档案、任一读取失败均零 POST。
4. route attendance 只从服务端同场 attendance 实体解析；表单持续显示不可编辑的课程、门店/教室/时间、学员、授课训练师和签到状态。route 变化先清旧身份再加载。
5. create 函数硬校验 theme 非空且 ≤200、next_focus ≤500、评分整数 1–5、pose 名称/正时长、tags 清洗；plan 只保留同公司同 student 且可用项，template 只保留本人 personal 或本公司 shared active 项；payload 保持 OpenAPI 白名单。
6. 编辑首次及每次保存前重读 record + schedule + attendance + records，校验 route id、原训练师、不可变绑定、场次可维护、attendance 合法；completed 强制保持 completed，draft 才能存草稿或完成。
7. 编辑建立独立服务端 baseline，PATCH 只发送相对最新 record 发生变化的允许字段；零变化零 PATCH；attendance/student/schedule/source_template 不会进入 update body。
8. create draft/create completed/draft update/draft→completed/completed revision 共用 `saving` 函数锁和按钮锁。成功更新 baseline；失败保留输入；404/409 会重读权威事实，消失、转交、取消或冲突后锁住旧写态。
9. `BatchRecord.vue` 首次及每次保存前重读三事实；attendance 必须同 route schedule 且为 present/late；records 只按当前 eligible attendance id 收口，事实变化或失败零 batch POST。
10. batch body 仍只有 `schedule_id/common_data/student_overrides`，无 `attendance_ids`；overrides 为保存前服务端 eligible 全集且不能加人/漏人。响应按数量、schedule 和 attendance 集合核对；异常部分响应按整批未确认处理并重读，不展示部分成功。
11. Batch 监听 route schedule，generation 阻止 A 响应覆盖 B；切换先清 A schedule/eligible/records 身份。404/409 重读三事实，重试不重设已存在表单 baseline，输入和 dirty 保留。
12. `RecordDetail.vue` 核心响应先校验 route id 与原训练师；异常他人/错 id 不进 DOM。新增 schedule 读取和课程/场次名称；取消或事实读取失败时档案保留只读，修订和媒体写动作隐藏。
13. T13 core/schedule/media/feedback 各自 generation；feedback 额外校验 `class_record_id`。A→B 立即清旧 core/schedule/media/feedback，全部写动作关闭，旧响应不可挂到 B。
14. 详情显示课程+学员、主题、体式、评分、评语、作业、标签、下次重点和媒体；用户 DOM 不展示内部 record/attendance/schedule id。completed 无删除或退草稿。
15. 媒体服务端 `uploading/pending_delete/upload_failed/available` 分别显示“处理中/等待删除/上传失败/可查看”；短链失效另走重新获取。413/503、数量和 MIME 错误均为固定安全中文，混合结果保留成功项和失败项。
16. uploader 的 upload/retry，以及 T13 caption/delete/reorder 均在共享写锁内；写前重读 record + schedule，校验原训练师和可维护状态。重排通过两条 `sort_order` PATCH 消费服务端响应，失败不乐观排序并重读媒体事实。
17. uploader 通过 `dirty-change` 将 pending/uploading/failed 队列纳入 RecordForm dirty；上传成功或显式移除/放弃后清除对应 dirty。临时 URL 只用于 DOM 渲染，无永久 URL 输入、持久化或日志。
18. 页面与 uploader 只使用字段白名单和 401/403/404/409/413/503/network/5xx 固定中文；未知 message/details/HTML 和技术 code 不进 DOM。媒体权限复核失败会给受影响队列项固定原因。
19. 新增 `trainer-one-session-record-hardening.test.ts`、`trainer-one-session-record-media-hardening.test.ts`，并同步既有三组真实组件夹具；覆盖他人隔离、引用独立失败、写前重读、身份块、changed-only/status-only PATCH、媒体 dirty、批量同场/全量/部分响应、取消场次只读、四媒体状态、重排、混合 503。既有 non-trainer、exact API、MIME/10MiB/20项、锁和 A→B 测试继续全绿。
20. 375×812 仅保留上述人工补证，不改变成熟度。

### 修改文件

- `frontend/src/views/trainer/RecordList.vue`
- `frontend/src/views/trainer/RecordForm.vue`
- `frontend/src/views/trainer/BatchRecord.vue`
- `frontend/src/views/trainer/RecordDetail.vue`
- `frontend/src/components/trainer/ClassRecordMediaUploader.vue`
- `frontend/tests/trainer-record-fulfillment.test.ts`
- `frontend/tests/trainer-record-detail-media.test.ts`
- `frontend/tests/trainer-phase8-pages.test.ts`
- `frontend/tests/trainer-one-session-record-hardening.test.ts`
- `frontend/tests/trainer-one-session-record-media-hardening.test.ts`

### 遗留

- 仅剩任务第 20 项的真实有数据 375×812 人工浏览器证据；不阻塞自动化逻辑交接，但需总控在可接管训练师会话出现后独立验收。

## 总控第二次审查（2026-08-27）

结论：**专项 6 files / 43 tests 与 typecheck 独立通过，但路由复用仍有 P0 错人/错写风险，暂不通过。** 继续只整改 F-TRAINER-04，不改 maturity/pageRegistry/docs/domain，不进入下一功能。

1. **P0：单人 T12 从 edit A 切到 create/B 时仍保留 A 的持久化身份。** `RecordForm.vue load()` 清了 `persistedRecord`，但没有清 `persistedRecordId/originalStatus/bound state/form/templateId/planId/existingMediaCount/serverBaseline`。同一组件从 `/records/A/edit` 复用到 `/records/create?...B...` 后，`preflightForSave()` 会因旧 `persistedRecordId` 走编辑分支，可能 PATCH A；旧 completed 状态还会强制 B 保存为 completed，旧表单/模板/媒体计数也会进入 B。必须区分“route identity change”和“同 route 事实重试”：前者在加载 B 前完整清除 A 的业务/持久化/媒体/基线状态并建立 B 空白草稿，后者保留当前草稿。补 edit A→create B、create A→create B（含同一 student）和 completed A→create B 回归，断言零旧 PATCH、B exact POST、空白/正确身份与正确 status。
2. **P0：Batch A→B 会复用 A 的 common 和同 student overrides。** `BatchRecord.vue load()` 清 schedule/eligible，但不清 `common/overrides/baseline`；`ensureOverride()` 以 student_id 复用值。用户确认离开 A 后进入 B，若同一学员也在 B，A 的个人点评/作业/评分会直接出现在 B 并可提交，违反团课防错人。实际 route identity change 必须清空 common、全部 overrides、baseline/bypass 状态并建立 B 新 baseline；同 route 的 schedule/attendance/records 重试仍保留草稿且不得清 dirty。补 A→B 同学员回归，断言 B 不显示/不提交 A 内容；补同 route 事实重试仍保留 B 草稿和 dirty。
3. **P1：只读锁未覆盖体式编辑器。** `RecordForm.vue` 在 `writeLocked` 时禁用了普通字段，但 `PoseSequenceEditor` 没有收到只读/disabled 门槛，界面仍可改体式，和“当前输入只读保留”相矛盾。沿用组件现有只读能力或增加一致门槛，使事实失效后全部业务输入与媒体选择不可编辑；函数层仍保持零写。补锁定后体式控件不可改且零 PATCH/POST 的组件回归。

完成后跑新增专项、相关 6 文件、全量、typecheck、build并写回本任务；交回总控后停止。

## 第二次整改交接（2026-08-27）

### 状态

- **Status: ready-for-human**
- **Progress: resolved**
- 仅处理总控第二次审查列出的 3 项；未修改 `T11/T12/T13` maturity、`pageRegistry`、`docs/domain/**`，未进入 F-TRAINER-05。

### 三项整改结果

1. `RecordForm.vue` 现在用明确的 route identity 区分“跨目标切换”和“同目标事实重试”。从 edit/completed A 切到 create B 时，会在读取 B 前清除 A 的 `persistedRecordId`、原状态、绑定身份、业务表单、模板/计划选择、媒体计数、客户端/服务端 baseline 与字段错误；媒体 uploader 也按 route identity 重新挂载。因此 B 不会再误走编辑分支、继承 completed 状态或把 A 的草稿/媒体队列提交到 B。同 route 重试则保留当前草稿和 dirty，只更新权威事实与服务端 baseline。
2. `BatchRecord.vue` 现在仅在 route schedule identity 改变时清除 `common`、全部 `overrides`、baseline、bypass 状态和活动行；即使 A、B 含同一 student，也不会复用 A 的个人点评、作业或评分。同 route 的 schedule/attendance/records 重试不会清草稿或重置 dirty。
3. `PoseSequenceEditor.vue` 增加统一 `disabled` 门槛，按钮、输入和函数入口都拒绝修改；`RecordForm.vue` 将 `writeLocked` 传入该门槛。权威事实失效后，体式区与其它业务输入一致只读，保存函数仍保持零 POST/PATCH。

补充：`ClassRecordMediaUploader.vue` 在没有 pending/retryable 队列时直接结束批量上传，不再产生无意义的写前事实请求；该调整只收紧现有媒体动作，没有新增 API 或业务能力。

### TDD 与自动化证据

- 新增 `frontend/tests/trainer-record-route-reuse.test.ts`。红灯阶段 **1 passed / 3 failed**，分别复现旧 record 身份误用、Batch 同学员草稿串场、锁定后体式仍可编辑；完成整改后 **1 file / 4 tests passed**。
- 相关回归（class-record API、fulfillment、detail/media、Phase 8 页面、两组 hardening、新 route-reuse）：**7 files / 47 tests passed**。
- 全量前端：**46 files / 536 tests passed**。
- `npm.cmd run typecheck`：通过。
- `npm.cmd run build`：通过，Vite 6.4.3，**672 modules transformed**。

### 本轮修改文件

- `frontend/src/views/trainer/RecordForm.vue`
- `frontend/src/views/trainer/BatchRecord.vue`
- `frontend/src/components/training/PoseSequenceEditor.vue`
- `frontend/src/components/trainer/ClassRecordMediaUploader.vue`
- `frontend/tests/trainer-record-route-reuse.test.ts`

### 遗留

- 本轮未出现可确认可接管、且具备真实训练数据的训练师会话；375×812 有数据人工浏览器证据继续保留为人工补证，不以空态、源码或伪造数据替代。

## 总控最终独立复验（2026-08-27）

结论：**F-TRAINER-04 逻辑审查通过并封存。** 第二轮三项整改均经源码与真实组件回归独立确认：单人 edit/completed A → create B 会完整清除旧持久化身份、状态、业务字段、引用、媒体队列与 baseline，B 只按新 attendance 走精确 POST；Batch A → B 即使包含同一学员也不会继承 A 的 common/overrides，而同 route 事实重试仍保留草稿与 dirty；权威事实失效后体式编辑器与其余输入一致只读，函数层保持零写。

独立验证：

- F-TRAINER-04 相关回归：**7 files / 47 tests passed**。
- 前端全量：**46 files / 536 tests passed**。
- `npm.cmd run typecheck`：通过。
- `npm.cmd run build`：通过，Vite 6.4.3，**672 modules transformed**。

当前唯一未自动封闭项仍是 375×812 真实有数据训练师会话的人工视觉证据。由于没有可确认可接管的训练师会话，本轮未登出、切换账号或输入凭据，也未把源码、空态或参考图当成权限/数据证据；该人工补证不改变本次逻辑封存结论。后续不得在未建立新任务的情况下继续修改本流程。
