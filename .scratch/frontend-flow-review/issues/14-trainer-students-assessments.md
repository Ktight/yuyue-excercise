# 14 教练负责学员与身体评估

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 流程：`F-TRAINER-02`
- 页面：T05、T06、T07、T08，以及 T03 的负责学员代预约边界
- 主链：`T05 负责学员 -> T06 学员详情 -> T07 评估历史 -> T08 新建/修正评估`
- 当前基线：T05–T08 `LIVE-V2`
- 不在本任务：T09–T10 训练规划、T11–T19 档案/模板/反馈/报告；训练师代取消预约或取消整场；擅自修改 maturity

## 权威输入

- `CONTEXT.md`
- `docs/frontend/phase-2-5-backend-contract.md`
- `docs/frontend/page-component-map.md`
- `.scratch/mobile-ui-definition/pages.md`
- `.scratch/mobile-ui-definition/interaction-flows.md` 的 `F-TRAINER-02`
- `.scratch/mobile-ui-definition/interaction-map.md` 的“教练学员成长闭环”
- `openapi/backend-v2.json`
- 已封存 `.scratch/frontend-flow-review/issues/08-admin-student-assessment-membership.md`，仅复用其中已确认的共享学员/体测合同，不用旧结论替代本流程复验
- `docs/domain/**` 只读；用户提供 HTML 与手机稿只作为视觉层级参考，不作为权限或 API 合同

## 必须成立的流程

1. T05 仅展示 `primary_trainer` 为当前 JWT 训练师的学员；列表查询只发送 OpenAPI 允许的筛选，不能以客户端 company/store/trainer 覆盖服务端范围。返回后可做防御性本人核对，异常跨范围项不进入 DOM。
2. T05 支持姓名/手机号、主门店、会员状态等自然筛选、清筛选、首次与筛选空态、后台刷新和 latest-wins；不得要求用户输入学员/门店/训练师内部编号，也不得显示技术枚举。
3. T05 直接创建学员时，训练师有主门店则固定该门店；无主门店时只允许显式选择本公司正常门店。POST 不发送可覆盖的 `primary_trainer_id`，后端原子创建并自动把本人设为主要训练师；失败不得显示账号/档案/权益局部成功。
4. 创建表单对手机号、密码、姓名、出生日期、会员卡类型、日期区间、余额及门店范围做函数级硬校验；请求体为合同白名单，双提交单飞，失败保留输入，成功清除密码，支持 dirty/离开保护和安全字段错误。
5. T06 独立读取并展示服务端基本资料、专业健康字段、会员权益/审计、体测概要；辅助区块失败不抹掉已成功核心事实，支持独立重试、后台刷新和 latest-wins。
6. T06 只有仍为当前主要训练师且学员/账号可运营时才显示专业字段编辑、体测新建和负责学员代预约入口；负责关系变化、学员停用、账号异常或对象越界后立即转只读并重读权限，不能依赖旧客户端缓存继续写。
7. 训练师专业资料 PATCH 只允许合同中的健康/目标/偏好字段，不得迁移公司、主门店、主要训练师、账号或档案状态；函数级防重、dirty、400 白名单、404/409 权威重读及失败保留完整。
8. T07 只显示该学员的服务端体测时间线、录入人、日期、指标、备注和私有照片事实；列表/详情请求竞态 latest-wins，未知枚举和动态技术内容不进 DOM。所有训练师页面均无体测删除入口或调用。
9. T08 新建仅允许当前主要训练师；修正还必须由当前 JWT 训练师本人录入且学员仍由本人负责。路由/DOM 注入的 student、assessment、recorder/company 关系不可信，写前必须以最新服务端事实复核。
10. 负责关系、学员/账号状态在表单打开后变化时，保存函数必须零写并转只读；403/404/409 后重读学员与评估权威事实，不能继续显示可编辑成功态或乐观覆盖。
11. 体测函数硬校验评估日期不晚于上海今日，同一学员同日唯一性交后端 409；身高/体重大于 0，柔韧与核心为 1–10 整数。更新不得迁移 student/company/recorder，字段错误只映射白名单中文。
12. 体测图片最多 9 张，只接受大于 0 且不超过 10 MiB 的 JPEG/PNG/WebP，`purpose=body_assessment`；每个文件独立上传/失败/重试，创建或更新只提交成功稳定引用，不持久化或显示短期 URL、reference、storage key。
13. 业务写绑定失败时，未绑定引用留在当前表单供重试/显式放弃；确认离开才清理未绑定 session 引用。成功后先 `markBound` 再导航；已绑定照片只通过体测 PATCH 移除，页面卸载不通用 DELETE，体测记录本身不可删除。
14. T03 代预约候选只来自当前负责且可运营学员；训练师可为其创建 Booking，但无代取消单个预约、无整场取消入口或函数调用。容量、权益、截止、冲突失败不得制造假成功，成功后重读场次/名单权威事实。
15. 所有读取/写入覆盖 loading/background/empty/401/403/404/409/network/5xx、安全重试、失败保留、latest-wins 与函数级共享锁；未知 code/message/details/HTML、HTTP/OpenAPI、内部页面 ID/数字 ID 不进入可见 UI。
16. 375×812 真实浏览器至少覆盖 T05–T08 的顶部/底栏、返回链、列表筛选、学员卡片、详情分区、体测时间线与表单，无横向滚动；无可接管训练师会话时必须明确列为人工补证，不得登出其他账号、输入凭据或用空态冒充有数据主链。
17. 自动化至少覆盖本人/非本人、防御性列表范围、有/无主门店创建、精确 body/原子失败、关系和状态变化转只读、专业字段白名单、体测新建/本人 recorder 修正/他人只读、日期数值校验、同日冲突、9 图生命周期、无删除、代预约但不可代取消、竞态、防重复和技术信息隔离；最后运行专项、相关、全量、typecheck、build并写回。

## 首轮请求

请前端窗口先只读核对，不修改业务代码、测试、pageRegistry、maturity 或 `docs/domain/**`，逐项写明：

- T05–T08 与 T03 代预约边界的组件、路由、API 字面路径、query/body，以及服务端与前端各自的权限门槛；
- 当前负责关系、学员/账号状态、recorder 归属在首次进入、后台变化、写前与 403/404/409 后如何重读和收敛；
- 有/无主门店创建的精确请求、原子失败、字段错误、密码/dirty 生命周期；
- 体测九图上传、绑定失败、显式放弃、成功 markBound、已绑定移除、短期 URL 与无删除的真实链路；
- loading/empty/background/latest-wins、防重复、失败保留、安全错误及现有自动化逐项证据；
- 375px 真实浏览器能证明与不能证明的内容，尤其不要用空态替代负责学员与体测有数据主链。

## Comments

- 2026-08-27：F-TRAINER-01 经两轮整改与总控独立复验通过并封存；开始 F-TRAINER-02，只请求只读交接，未授权修改代码或 maturity。

## 前端首轮只读交接（2026-08-27）

### 结论

- 本轮仅审查并回写本任务文件；未修改业务代码、测试、`pageRegistry`、maturity 或 `docs/domain/**`。
- 当前登记成熟度仍为 T05–T08 `LIVE-V2`：`frontend/src/router/pageRegistry.ts:76-79`；路由装配分别为 `Students.vue`、`StudentDetail.vue`、`AssessmentHistory.vue`、`AssessmentForm.vue`（`frontend/src/router/index.ts:84-87`），评估详情/修正辅助路由复用 T08（`:174-175`）。
- 只读逻辑结论为**不满足本任务完整流程，需总控审查后定向整改**。主要 P1 缺口是：T05 仍发送客户端 `primary_trainer_id` 且不防御过滤响应；T06 三类辅助事实未分区；T06/T08 不做写前权威复核；学员/账号停用与负责关系变化不会可靠收口；T07/T08 缺少完整竞态和稳定错误收敛。登记 maturity 本轮未擅自调整。

### 路由、组件与字面 API

| 页面 | 路由 / 组件 | 当前调用 | 服务端权限事实 | 前端纵深现状 |
| --- | --- | --- | --- | --- |
| T05 | `/trainer/students` / `views/trainer/Students.vue` | `GET /api/students/`；`POST /api/students/`；参考数据 `GET /api/stores/` | 后端 `_visible_students` 以 JWT 的 company 与 `primary_trainer_id=actor.id` 限定训练师范围；创建命令固定公司，并自动把训练师本人设为主要训练师 | 路由仅允许 trainer，但组件函数没有再次校验角色；列表仍显式传当前用户 `primary_trainer_id`，且响应直接进入 DOM |
| T06 | `/trainer/students/:id` / `views/trainer/StudentDetail.vue` | `GET/PATCH /api/students/{id}/`；`GET /api/students/{id}/assessments/`；`GET /api/students/{id}/membership-changes/` | detail 也通过 JWT 可见范围；trainer PATCH 仅允许五个健康/目标字段 | `canEditProfile` 只检查 trainer 与缓存中的主要训练师关系，未检查 student/account active，也无写前 GET |
| T07 | `/trainer/students/:id/assessments` / `views/trainer/AssessmentHistory.vue` | `GET /api/students/{id}/`；`GET /api/students/{id}/assessments/` | 通过目标学员的 JWT 可见范围读取 | `canCreate` 只检查 student active 与主要训练师 id，未检查账号状态和组件角色；无后台重读/latest-wins |
| T08 | `/trainer/students/:id/assessments/new`、`/trainer/students/:id/assessments/:assessmentId` / `views/trainer/AssessmentForm.vue` | 新建 `POST /api/students/{id}/assessments/`；修正 `PATCH /api/students/{id}/assessments/{assessmentId}/`；图片 `POST /api/media/images/`、`GET /api/media/access/`、未绑定放弃 `DELETE /api/media/images/?reference=...` | 新建须当前主要训练师；修正还须当前训练师为 recorder；无体测 DELETE | 初次用缓存事实判断，但保存前不重读 student/assessment；状态或关系在打开后变化会先发写请求，403/404/409 后也不权威收口 |
| T03 边界 | `/trainer/schedules/:id` / `views/trainer/Booking.vue` | `GET /api/students/`；`POST /api/bookings/` body `{schedule_id, student_id}` | 后端 JWT 限定负责学员，训练师只可代预约、不可代取消 | 当前无 client scope params；候选再过滤 student/account active 与当前 primary trainer；提交前从当前 candidates 重验；训练师不具备单条/整场取消分支 |

`frontend/src/api/modules/members.ts:117-129` 只提供评估 list/detail/create/update，没有删除；OpenAPI 中学生列表仅允许 `q/home_store_id/primary_trainer_id/membership_status`。客户端基础路径为 `/api/`，没有 `/v2`。

### 17 条流程逐项核对

1. **T05 范围：不通过。** `Students.vue` 的 params 始终加入 `primary_trainer_id: auth.user.id`；该参数虽在 OpenAPI 内，但本流程要求范围只由 JWT 后端决定，客户端不可用 trainer 参数覆盖范围。响应 `results` 直接赋值，没有 `primary_trainer.id === auth.user.id` 的防御过滤。现有 `frontend/tests/trainer-pages.test.ts:125` 反而固化了旧 query。
2. **T05 筛选/状态：部分通过。** 已有姓名/手机、门店名称、中文会员状态、清筛选、首次/筛选空态、后台刷新与 generation latest-wins；没有用户输入数字 ID。门店参考读取也有 generation，但参考数据加载态不独立，参考失败仅以通用文案呈现。
3. **训练师创建：主体通过。** 有主门店时仅允许对应 active 门店；无主门店时只允许本人公司 active 门店。POST 当前精确发送 `mobile/password/name/home_store_id/gender/training_goal/health_notes/membership_kind/membership_starts_on/membership_expires_on/membership_balance`，不发送 `company_id` 或 `primary_trainer_id`；后端命令原子创建账号、档案、权益和审计并自动绑定本人。失败文案明确整笔未创建。
4. **创建校验/生命周期：部分通过。** 有姓名、11 位手机号、密码至少 8 位、门店范围、日期格式/先后、余额非负整数、周期卡余额为 0 的函数校验，saving 单飞、失败保留、成功清密码、dirty/beforeunload。缺出生日期字段与校验；`membership_kind`/gender 没有函数级白名单防注入，日期正则不验证真实日历日期；HTTP 400 未按白名单字段回填，动态失败统一成通用错误。弹窗取消/遮罩关闭未证明会尊重 dirty。
5. **T06 分区读取：不通过。** `StudentDetail.vue` 用一个 `Promise.all` 同时读取 student、assessments、membership changes；任一辅助失败导致整体错误并不落已成功事实。没有核心/专业、权益审计、体测概要独立 loading/error/retry，也没有后台保留或 generation latest-wins。
6. **T06 可写门槛：不通过。** `canEditProfile` 仅看角色与缓存中的主要训练师 id；未检查 `student.status==='active'`、`student.account.status==='active'`，也没有负责关系变化后的自动/写前重读。体测新建沿用同一不完整门槛；T06 当前没有“负责学员代预约”入口。
7. **专业字段 PATCH：部分通过。** 请求体确实只含 `health_notes/injury_history/contraindications/training_goal/preferred_style` 五字段，具有 saving 锁、dirty baseline、失败保留。缺保存前权威 GET、400 字段白名单、404/409 重读；服务端拒绝后页面仍可依据旧关系显示编辑态。
8. **T07 时间线：部分通过。** 展示录入人、日期、身高、体重、柔韧、核心、备注和私有照片；无删除入口/API。没有展示 spine/pelvis/shoulder 三个姿态指标；student + assessments 使用单个 `Promise.all`，无独立失败、retry、后台刷新或 latest-wins。未知枚举缺显式安全 fallback。
9. **T08 权限与注入：不通过。** 新建/修正初次 editable 检查 trainer、主要训练师、本人 recorder，body 类型自身不包含 student/company/recorder 迁移字段；但未检查 student/account active，路由 id 只在 setup 捕获一次，写前不重新获取学员与评估权威事实。
10. **打开后关系/状态变化：不通过。** save 会依据缓存直接 POST/PATCH；关系或状态变化不能做到零写转只读。403/404/409 没有权威重读，失败只保留表单并显示 toast。
11. **评估字段校验：部分通过。** 已硬校验日期格式且不得晚于上海今日、身高/体重 > 0、柔韧与核心为 1–10 整数；请求只含合同字段。同日冲突 `assessment_date_conflict` 有稳定中文提示。缺 HTTP 400 白名单字段映射以及 403/404/409 后的事实收敛。
12. **九图上传：实现主体通过。** T08 向 `PrivateImageUploader` 传 `purpose=body_assessment`、`max-count=9`。共享组件只接受 >0 且 <=10 MiB 的 JPEG/PNG/WebP，每文件单独 upload/失败/retry，只将 `available` 的稳定 reference 更新到表单；短期 URL 只用于显示并可在失败/到期后重签。生产 UI 不展示 reference/storage key。缺少专门证明 T08 第 10 张被阻断及稳定 reference 注入防御的组件回归。
13. **绑定生命周期：主体通过。** 业务 PATCH 失败不会 `markBound`，session 引用留在页内；显式移除未绑定项才 DELETE；确认离开/卸载会清未绑定 session 引用；成功响应后先 `markBound(response.photos)` 再导航。已有绑定媒体移除只改 v-model 并随评估 PATCH 提交，卸载不 DELETE；无体测删除。P2 文案问题：共享预览错误仍写“头像暂时无法显示”，用于体测时语义不准确。
14. **T03 代预约：基本通过。** `Booking.vue:75` 无参数获取学生，候选按当前主要训练师、student/account active 防御过滤；`proxyBook():89` 从当前 candidates 再校验，验证 published、开课/截止、容量和共享 roster 锁，POST exact `{schedule_id,student_id}`。成功先消费响应再重读名单；容量、权益、截止、冲突走稳定安全映射。trainer 的单 Booking/整场 cancel 函数门槛均关闭。T03 `loadCore():77` 仍对场次列表传 trainer_id，这是排课本人范围问题，不属于本项学生候选 query，但应继续由 F-TRAINER-01 已封存合同约束。
15. **状态/并发/安全错误：整体不通过。** T05 和 T03 有 generation/latest、后台刷新、函数锁；T06/T07/T08 的关键读取无 latest-wins/分区 retry，T06/T08 写入缺写前事实确认和 404/409 收敛。401 依赖全局会话处理；页面多数使用固定中文兜底，未见把后端 HTML/code 直接插入 DOM，但缺完整 technical-secret 自动化证明。
16. **375×812 浏览器：人工补证。** 本轮没有可确认、可接管的训练师有数据会话，因此未登出其他角色、未输入预览凭据，也没有以空态冒充 T05–T08 主链。待人工补证：底栏/返回链、筛选器与卡片、T06 分区、T07 有照片时间线、T08 九图及错误态、横向溢出。
17. **自动化矩阵：不足。** 现有测试覆盖部分主链，但没有覆盖本人/跨范围响应防御、non-trainer 组件纵深、T06 分区/latest/关系状态变化、T07 三姿态与竞态、T08 写前复核与 403/404/409 收敛、完整 400 字段白名单和技术信息隔离。

### 现有自动化证据

- `frontend/tests/student-management-flow.test.ts`：训练师无主门店时 active 公司门店 + exact POST；创建硬校验/原子失败/密码保留；评估成功 markBound、绑定失败保留、确认离开清未绑定、成功绑定后不清、已绑定移除仅 PATCH；本人 recorder 可修正、历史训练师只读。关键位置为 `:190`、`:304-352`、`:393-405`。
- `frontend/tests/trainer-pages.test.ts:125`：T05 主门店创建和当前列表 query，但其对 `primary_trainer_id` 的期待与本任务 JWT-only 范围要求冲突。
- `frontend/tests/trainer-scheduling-pages.test.ts`：T03 候选、代预约、终态无写、训练师不可取消等既有覆盖。
- `frontend/tests/private-media-uploader.test.ts`：逐张上传、短期访问、重签、markBound、未绑定 discard、413/503/network 与文件类型/大小边界。
- `frontend/tests/student-api.test.ts`：学生/评估字面 API 与无评估删除合同；`frontend/tests/media-api.test.ts`：媒体字面 API。
- `frontend/tests/router-auth.test.ts`：角色路由守卫与训练师落点。

只读定向运行：

```text
cd D:\newyoga\frontend
npm.cmd test -- --run tests/student-management-flow.test.ts tests/trainer-pages.test.ts tests/trainer-scheduling-pages.test.ts tests/private-media-uploader.test.ts tests/media-api.test.ts tests/student-api.test.ts tests/router-auth.test.ts
```

结果：`7 files / 130 tests passed`。本轮没有修改产品代码，未运行全量、typecheck 或 build；这些应在获准整改并补齐失败测试后统一执行。

### 缺口优先级与成熟度判断

- **P1**：T05 移除客户端 trainer scope 覆盖并防御过滤响应；T06 核心/权益审计/评估事实分区；T06/T08 学员与账号状态、负责关系、recorder 的写前权威复核；403/404/409 重读收敛；T07/T08 latest-wins；补 T06 代预约入口或由总控明确其产品入口归属。
- **P1**：创建补出生日期和全部枚举/范围函数校验、400 字段白名单；T07 补三姿态事实；T08 关系/状态变化必须零写并转只读。
- **P2**：T05 弹窗 dirty 关闭边界、参考数据独立状态；T07 未知值 fallback；T08 第 10 张/稳定 reference 防注入测试；共享上传器体测场景错误文案。
- **成熟度判断**：权威登记仍是 T05–T08 `LIVE-V2`，本轮按授权保持不变；但按本任务 17 条验收口径，当前实现只能判定为“已接真实 API、逻辑待整改”，不能据此宣称本流程已完成总控验收。

## 总控第一次审查（2026-08-27）

结论：**不通过，只整改 F-TRAINER-02。** 不得进入 F-TRAINER-03，不得修改 T05–T08 maturity、pageRegistry 或 `docs/domain/**`。总控独立定向基线为 `student-management-flow + trainer-pages + trainer-scheduling-pages + private-media-uploader + student-api` 共 `5 files / 113 tests passed`；这些既有绿灯没有覆盖下面的关键竞态与写前授权。

1. T05 增加组件函数级 trainer 门槛；非 trainer 直接挂载时对 students/stores 零请求、无创建。列表请求移除客户端 `primary_trainer_id` 范围覆盖，仅发送用户实际选择的 OpenAPI 业务筛选；响应进入状态前再次过滤 `primary_trainer.id === auth.user.id`，跨范围异常项不进 DOM。更新反向固化旧 query 的测试。
2. T05 保持姓名/手机号、门店、会籍自然筛选、清筛选、两类空态和列表 latest-wins；将门店参考的首次 loading、后台刷新、失败与重试独立表达。列表成功不能被参考失败遮蔽；创建门店仍只消费本人公司 active 集合，历史筛选项与创建候选不能混用。
3. T05 创建补足函数层白名单：`gender`、`membership_kind`、真实日历日期、上海今日出生日期边界（新增可选 birth_date 输入并只在填写时发送）、日期先后、余额与门店范围。400 只映射允许字段的稳定中文；未知 code/message/details 不显示。精确 body 不含 company/primary trainer 或 UI 临时字段。
4. T05 弹窗关闭、遮罩关闭和路由离开统一尊重 dirty；确认放弃后重置或保留策略必须明确。继续保留保存单飞、失败输入与密码，原子失败不声称部分成功，成功后清密码并以后端响应/权威列表校准。
5. T06 将核心 student、membership changes、assessments 至少拆为三个 generation/loading/background/error/retry 分区。核心成功永不因任一辅助失败消失；同学员后台刷新保留旧事实，路由切换不显示上一学员事实，所有旧响应 latest-wins。
6. T06 的所有可写入口统一要求：当前角色 trainer、student active、account active、当前主要训练师为本人。资料编辑、新建体测均使用同一权威门槛；状态或负责关系后台变化后立即关闭/禁用编辑并提示只读。T03 是代预约正式入口，本轮不要求在 T06 重复新增入口。
7. T06 `saveProfile()` 在写前重新 GET 当前 student，并以返回事实复核 active account/student 与负责关系；失败或关系变化零 PATCH、保留输入并转只读。PATCH 继续只发五个专业字段；400 白名单，403/404/409 后重读核心事实，写成功与辅助刷新失败分区，不乐观覆盖。
8. T07 拆分 student 核心与 assessment timeline 读取，加入 generation、后台刷新、失败保留、独立重试与跨路由 latest-wins；`canCreate` 同时检查 trainer、student/account active 和当前负责关系。补齐脊柱、骨盆、肩颈三类姿态以及身高/体重、柔韧、核心、备注、录入人、照片；未知值用安全缺省。
9. T08 不在 setup 固化 route id；监听 student/assessment 路由参数变化并按代次读取。新建与修正的核心/学员事实分区，旧学员、旧评估或旧表单不得覆盖新路由。非 trainer 直接挂载零写，student/assessment/company/recorder 仅来自最新服务端事实。
10. T08 保存前重新 GET student；编辑时同时重新 GET assessment，复核 student/account active、当前负责关系、assessment 属于路由 student 且 recorder 为本人。任一失败或变化零 POST/PATCH，保留草稿并转只读；不能仅依赖打开时的 computed cache。
11. T08 对 400 仅映射 `assess_date/height/weight/posture_spine/posture_pelvis/posture_shoulder/flexibility_score/core_strength_score/photos/notes` 白名单。403/404/409（含同日冲突）后分区重读 student/assessment；业务写未成功不得 markBound，重读失败不制造成功或继续开放写入口。
12. T08 保留上海日期、正数、1–10 整数和 9 图规则；增加 posture 合同值/允许文本边界、photos 只接受当前 uploader 已成功集合的稳定引用，拒绝 DOM 注入第十项或陌生 reference。不得把 reference/storage key/动态错误渲染到 DOM。
13. 维持并用真实组件回归冻结媒体生命周期：逐图 >0/≤10MiB JPEG/PNG/WebP、`purpose=body_assessment`、失败留页、显式放弃、确认离开清未绑定、成功先 markBound 再导航、已绑定移除只随 assessment PATCH、所有角色无 assessment DELETE。将共享预览的“头像”错误文案改为适合任意私有图片的通用表述，避免体测语义错误。
14. T03 保留当前正式代预约入口：候选从服务端读取后按 trainer/current relationship/student+account active 防御过滤，提交函数再次核对。候选会籍状态必须中文白名单，不把 `validity_status` 原值显示给用户。训练师的 cancelBooking/cancelSchedule 在函数层继续零请求；成功与冲突后权威刷新名单/容量。
15. 为 T05–T08/T03 新增本任务真实组件专项，至少覆盖：非 trainer 零请求、JWT-only 列表与跨范围响应、防御筛选、参考失败隔离、出生日期/枚举/真实日期/精确创建体、弹窗 dirty、T06 三分区与 A→B 竞态、写前关系/状态变化零写、T07 三姿态、T08 路由竞态和写前 recorder 复核、400/403/404/409 收敛、陌生媒体引用/第十项、T03 中文会籍与不可取消、technical-secret 隔离。
16. 完成后运行本任务专项、相关 API/路由/媒体回归、前端全量、typecheck、production build 并写回精确数字。没有可接管训练师会话时，375×812 继续列为人工补证；不得登出其他账号、输入凭据或用空态冒充有数据视觉验收。

## 前端第一次整改交接（2026-08-27）

### 范围与 TDD 证据

- 仅整改 F-TRAINER-02；未修改 T05–T08 maturity、`pageRegistry`、`docs/domain/**`，未进入 F-TRAINER-03。
- 新增真实组件回归 `frontend/tests/trainer-students-assessments-flow.test.ts`，通过组件 DOM、表单提交、路由切换和 API 模块 seam 验证。
- 红灯记录：T05 首轮 `2 failed`（非 trainer 仍请求、列表仍发 trainer query）；T06 增量 `2 failed`（辅助失败抹掉核心、无写前复核）；T07 增量 `1 failed`（三姿态未显示）；T08 增量 `1 failed`（负责关系变化后仍 POST）。各切片随后转绿。

### 16 项整改结果

1. `Students.vue:16,36-42` 增加函数级 trainer 门槛；非 trainer 直接挂载对 students/stores 零请求且无创建。列表不再发送 `primary_trainer_id`，只发送实际选择的 `q/membership_status/home_store_id`，响应落状态前按当前 JWT trainer 再过滤。
2. `Students.vue:45-56,106-110` 将门店参考拆成首次 loading、后台 refreshing、独立 error/retry；参考失败不抹列表。保留自然筛选、清筛选、两类空态和列表 latest-wins；创建门店只消费本人公司 active 集合。
3. `Students.vue:59-88` 补真实日历、上海今日 birth_date、gender、membership kind、日期区间、余额和门店函数校验；可选 birth_date 只在填写时发送。精确 POST 不含 company、primary trainer 或 UI 字段；400 白名单及 409/403/network/5xx 均为固定中文。
4. `Students.vue:71-98` 保留 saving 单飞；取消按钮与 overlay 统一进入确认放弃，确认后恢复 baseline，拒绝则保留。失败保留密码和输入并明确四类事实均未创建；成功清密码并权威刷新。
5. `StudentDetail.vue:39-42` 将 student core、assessments、membership changes 拆成三套 generation/loading/background/error/retry。辅助失败不抹核心；路由切换先清 A，旧响应不得覆盖 B。
6. `StudentDetail.vue:24-25,35,39` 的资料编辑、体测新建/编辑统一要求 trainer、student/account active 和当前主要训练师本人；后台事实变化关闭编辑并提示只读。按总控边界，T03 仍是唯一代预约正式入口。
7. `StudentDetail.vue:43-44` 保存前重新 GET student；关系/状态变化零 PATCH、保留草稿并转只读。PATCH 只构造五个专业字段；400 只映射允许字段，403/404/409 重读核心事实且不乐观覆盖。
8. `AssessmentHistory.vue:14-30` 拆 student/timeline 两分区，加入 generation、后台刷新、独立 retry 和跨路由 latest-wins；创建门槛包含完整角色/状态/关系。卡片补齐三姿态、身高体重、两评分、备注、录入人和私有照片，空值安全缺省且无删除。
9. `AssessmentForm.vue:13,36-39,58` 使用 computed route ids + watch；切换时递增两类代次并清旧 student/assessment/form/media。旧路由响应不能覆盖新路由；非 trainer 函数层零写。
10. `AssessmentForm.vue:25,41-53` 保存前重新 GET student，修正时再 GET assessment，复核 student/account active、负责关系、student_id 与 recorder；变化时零 POST/PATCH并转只读。请求体显式只含合同字段。
11. `AssessmentForm.vue:33,36-39,54` 对 400 仅映射十个允许字段；403/404/409（含同日冲突）分区重读，重读失败锁写。业务写未成功绝不 markBound，动态技术信息不进 DOM。
12. `AssessmentForm.vue:29-32` 保留上海日期、正数、1–10 整数和九图规则；新增 posture 100 字符边界与稳定 `media:` reference 校验。表单只接受当前 uploader 集合，保存时再用 uploader managed-reference seam 拒绝陌生 reference/第十项。
13. `PrivateImageUploader.vue:52-163` 保持逐图 >0/≤10 MiB JPEG/PNG/WebP、`purpose=body_assessment`、失败留页、显式放弃、离开清未绑定、成功 markBound、已绑定移除只随 assessment PATCH。新增 `managedReferences()`；已绑定引用不因短期预览失败失去可信度。预览错误由“头像”改为通用“私有图片”。项目仍无 assessment DELETE。
14. `Booking.vue:45-46,90-91` 保留负责且可运营候选、提交时 candidates 重验及成功/冲突后权威刷新；候选会籍改成中文白名单。trainer 的 `cancelBooking`/`cancelSchedule` 函数门槛继续零请求。
15. 新专项 15 项覆盖角色零请求、JWT-only/越界响应、参考隔离、birth_date exact body、dirty、T06 三分区/A→B/写前转交/400、T07 三姿态/A→B、T08 关系/recorder/角色/400/媒体/路由竞态。相关旧测试同步 JWT-only 与中文会籍，媒体生命周期和不可代取消回归保持。
16. 自动验证全部通过；没有可确认、可接管的训练师有数据会话，本轮未登出其他账号、输入凭据或用空态冒充主链。375×812 继续人工补证。

### 修改文件

- `frontend/src/views/trainer/Students.vue`
- `frontend/src/views/trainer/StudentDetail.vue`
- `frontend/src/views/trainer/AssessmentHistory.vue`
- `frontend/src/views/trainer/AssessmentForm.vue`
- `frontend/src/views/trainer/Booking.vue`（仅 T03 会籍中文）
- `frontend/src/components/common/PrivateImageUploader.vue`
- `frontend/tests/trainer-students-assessments-flow.test.ts`（新增）
- `frontend/tests/trainer-pages.test.ts`
- `frontend/tests/trainer-scheduling-pages.test.ts`
- `frontend/tests/student-management-flow.test.ts`（同步只读文案断言）

### 最终验证

```text
cd D:\newyoga\frontend
npm.cmd test -- --run tests/trainer-students-assessments-flow.test.ts tests/student-management-flow.test.ts tests/trainer-pages.test.ts tests/trainer-scheduling-pages.test.ts tests/private-media-uploader.test.ts tests/media-api.test.ts tests/student-api.test.ts tests/router-auth.test.ts
=> 8 files / 145 tests passed

npm.cmd test -- --run
=> 41 files / 485 tests passed

npm.cmd run typecheck
=> passed

npm.cmd run build
=> passed; Vite 6.4.3, 671 modules transformed
```

### 遗留

- 仅剩真实训练师有数据会话的 375×812 人工视觉验收：T05 筛选与卡片、T06 三分区/只读收口、T07 含照片和三姿态时间线、T08 九图/错误/返回链及横向溢出。本轮按约束未伪造证据。

## 总控第二次审查（2026-08-27）

结论：**暂不通过，只需一项定向修复。** 总控独立运行相关 `8 files / 145 tests`、全量 `41 files / 485 tests`、typecheck 与 production build（671 modules）全部通过；T05 JWT-only、T06 分区/写前复核、T07 三姿态、T08 写前 student+recorder、媒体引用门槛和 T03 不可取消的主体证据成立。但 T08 仍有读取失败后的权限恢复漏洞：

- `AssessmentForm.vue` 的 `loadStudent()` 或 `loadAssessment()` 失败时会把 `writeLocked=true`；用户随后点击页面内“重试学员资料/重试评估资料”，即使请求成功且最新 student/account active、负责关系和 recorder 均合法，成功分支只更新事实，不会清除旧 `writeLocked`。
- `editable` 把 `!writeLocked` 作为前置，所以成功重试后仍永久只读；`reconcile()` 也先调用两次 load，再以仍为 true 的旧锁判断 `editable`，因此不能自行恢复。用户必须整页重载，这与 task 14 的独立重试和安全恢复要求冲突。
- 定向要求：将“服务端事实是否允许写”集中为不依赖旧锁的纯判断；只有 student 与（编辑模式下）assessment 必要事实均成功、归属合法时，显式清除读取失败产生的锁和旧提示。权限确实变化、403/404/409 后事实不完整或任何必要分区仍失败时继续锁写。不得因单独重试 student 成功却 assessment 仍失败而提前解锁编辑模式。
- 补真实组件回归：①新建模式首次 student 失败→重试成功恢复可写；②编辑模式首次 assessment 失败→只重试 assessment 成功且 student 事实有效后恢复；③编辑模式 student 成功但 assessment 仍失败保持锁；④重试拿到转交/停用/他人 recorder 事实仍只读、零写。随后重跑专项、相关、全量、typecheck、build。

不得修改 maturity、pageRegistry、`docs/domain/**` 或进入 F-TRAINER-03；375×812 仍按既定方式留作真实会话人工补证。

## 前端第二次整改交接（2026-08-27）

Status: ready-for-human
Progress: resolved

本轮只修复总控第二次审查点名的 T08 读取失败后写锁恢复，不修改 maturity、`pageRegistry`、`docs/domain/**`，也未进入 F-TRAINER-03。

### 实现证据

- `frontend/src/views/trainer/AssessmentForm.vue:25-37` 将权限事实集中为 `studentFactsPermitWrite()`、`assessmentFactsPermitWrite()`、`factsPermitWrite()` 与 `syncWriteAccess()`。判断不再依赖旧 `writeLocked`；只有当前角色为 trainer、student/account active、主要训练师为本人，并且编辑模式的 assessment 已成功加载、属于当前 student 且 recorder 为本人时，才清除锁和旧提示。
- `frontend/src/views/trainer/AssessmentForm.vue:48-51` 的 student/assessment 读取在开始刷新时立即锁写，在当前代次完成后统一按最新完整事实重算。任一必要分区仍 loading/refreshing/error/缺失均不能解锁；`reconcile()` 改为并发重读两个必要事实，避免 student 单独成功时短暂开放编辑。
- `frontend/src/views/trainer/AssessmentForm.vue:74` 为两类页面内重试动作增加稳定的组件测试选择器，并显式声明保存按钮为 submit；用户行为与 API 合同未改变。

### TDD 与四类真实组件回归

- 红灯：增加选择器 seam 后，`trainer-students-assessments-flow.test.ts` 为 `20 passed / 2 failed`；两项失败精确证明新建 student 重试成功、编辑 assessment 重试成功后仍找不到保存入口。
- 绿灯：`frontend/tests/trainer-students-assessments-flow.test.ts:168-214` 覆盖：
  1. 新建首次 student 失败后，页面重试成功恢复可写并真实发出一次 create；
  2. 编辑首次 assessment 失败后，仅重试 assessment 成功且 student 有效时恢复并真实发出一次 update；
  3. student 有效但 assessment 持续失败时仍无保存入口、零 PATCH；
  4. 重试返回转交、student disabled、account disabled、他人 recorder 时仍只读，分别保持零 POST/PATCH。

### 最终验证

```text
cd D:\newyoga\frontend
npm.cmd test -- --run tests/trainer-students-assessments-flow.test.ts
=> 1 file / 22 tests passed

npm.cmd test -- --run tests/trainer-students-assessments-flow.test.ts tests/student-management-flow.test.ts tests/trainer-pages.test.ts tests/trainer-scheduling-pages.test.ts tests/private-media-uploader.test.ts tests/media-api.test.ts tests/student-api.test.ts tests/router-auth.test.ts
=> 8 files / 152 tests passed

npm.cmd test -- --run
=> 41 files / 492 tests passed

npm.cmd run typecheck
=> passed

npm.cmd run build
=> passed; Vite 6.4.3, 671 modules transformed
```

### 遗留

- 无新增逻辑遗留。既有真实训练师有数据会话的 375×812 人工视觉补证继续保留；本轮未输入凭据、切换他人会话或用空态替代主链证据。

## 总控最终独立复验（2026-08-27）

结论：**F-TRAINER-02 逻辑审查通过并封存。** 总控复核 `factsPermitWrite()/syncWriteAccess()` 不依赖旧锁，只有 student 与编辑模式 assessment 两类必要事实均成功且角色、状态、负责关系、student 归属和 recorder 全部合法时才解锁；任一分区仍失败或权威关系变化时继续只读。

- 本任务专项：`1 file / 22 tests passed`，四类失败→重试/仍失败/权限变化恢复矩阵成立。
- 全量前端：`41 files / 492 tests passed`。
- `npm run typecheck`：通过。
- `npm run build`：通过，Vite 6.4.3，`671 modules transformed`。
- T05–T08 保持既有 maturity，未修改 pageRegistry 或 `docs/domain/**`。

当前仍无可接管的训练师真实有数据会话，375×812 的 T05–T08 视觉主链继续作为人工补证；未登出或切换其他账号、未输入凭据，也未使用空态冒充。任务保持 `ready-for-human / resolved`，总控进入 F-TRAINER-03。
