# 09 课程模板与排课创建

Status: ready-for-human
Progress: resolved
Blocked by: 无（共享 ADM01 旧断言造成的全量失败已确认与本任务无关，转由对应流程处理）

## 功能范围

- 流程：`F-ADMIN-05`
- 页面：ADM23–ADM29，以及复用的 T02–T03 排课只读边界
- 能力：课程模板列表/详情/维护/私有封面、排课日历、场次详情、单次新建、周期排课创建
- 当前基线：ADM23–ADM27、ADM29 `LIVE-V2`；ADM28 `PARTIAL-LIVE-V2`
- 不在本任务：已有场次修改/发布/整场取消/完成（F-ADMIN-06），代预约与签到（F-ADMIN-07）

## 权威输入

- `CONTEXT.md`
- `docs/frontend/phase-2-5-backend-contract.md`
- `docs/frontend/page-component-map.md`
- `.scratch/mobile-ui-definition/pages.md`
- `.scratch/mobile-ui-definition/interaction-flows.md` 的 `F-ADMIN-05`
- `openapi/backend-v2.json`
- `docs/domain/**` 只读；附加 HTML 仅作视觉参考，不覆盖合同

## 必须成立的流程

1. ADM23 课程模板列表只提交 `q/category/status`，支持初始加载、后台刷新、清筛选、latest-wins、初始/筛选 empty；三管理角色按 JWT 范围读取，门店经理只看本公司启用模板且无写入口。
2. ADM24 显示服务端模板事实：公司、名称、类别、难度、默认时长、默认容量、两种正整数费用、状态、说明和稳定封面引用；无封面及临时地址重新签发状态明确，不伪造公开 URL。
3. ADM25 仅 super_admin/company_admin 可创建、编辑、启用、停用、条件删除；super_admin 新建必须显式选择可见正常公司，company_admin 固定本公司。更新不能迁移 company。
4. 模板硬校验：名称非空；`default_duration_minutes` 为大于 0 的整数；`private` 容量强制 1，`small_group/group` 容量为大于 1 的整数；`count_cost`、`stored_value_cost` 均为最小 1 的正整数，储值费用单位为人民币分，不接收小数元。
5. 模板封面最多 1 张大于 0 且不超过 10 MiB 的 JPEG/PNG/WebP，`purpose=course_template_cover`；逐项状态复用私有图片组件，只提交稳定引用，不提供 URL 文本框、不持久化短期 URL。绑定失败留页重试/放弃；成功 `markBound` 后卸载不 DELETE；已绑定封面通过 PATCH 移除。
6. 模板必须先停用再尝试删除；有历史引用时后端 409 保留模板并展示稳定可操作原因。状态/删除动作不乐观、函数互斥，成功响应或重读后同步；门店经理/训练师无动作。
7. ADM26 日历只使用 schedules 合同支持的筛选参数；日/周范围、门店、训练师、类别、状态和排序准确，初始/筛选 empty、后台刷新、latest-wins成立；三管理角色 JWT 范围，store_manager 不能越主门店。
8. ADM27 在本任务只核对场次服务端事实及通往后续功能的入口边界；不得把单个 Booking 取消与整场取消混为同一动作，也不得在本任务提前宣称 F-ADMIN-06/07 已验收。
9. ADM28 单次新建精确提交 `mode=single`、课程模板/门店/教室/训练师/容量/预约截止及带 `+08:00` 的 `starts_at/ends_at`；开始早于结束、未来时间、正整数容量、范围内 active 引用等函数硬校验。已有场次回填仍按权威基线明确为未开放部分，不制造假编辑成功。
10. ADM29 周期创建精确提交 `mode=recurring` 与 `recurrence={start_date,weekdays,weeks,start_time,end_time,booking_deadline_minutes?}`；weekdays 为 1–7 去重升序，weeks 为 1–52，任一候选冲突时明确“整批未创建”，不得展示部分成功或伪造永久系列。
11. 单次/周期创建可选 `publish` 必须与 UI 意图一致；成功只使用响应 `created_count/schedules`，周期结果展示独立场次，不提供整系列永久编辑/批量回滚。排课稳定冲突按 code 映射营业时间、合同期、过去时间、教室/训练师冲突等可操作中文。
12. 所有真实页覆盖 loading/background/empty/400/401/403/404/409/network/5xx、函数防重、失败保留、dirty/beforeunload、请求竞态；动态技术 code/message、API/V2、ADM/T 页面 ID、英文枚举不进入 DOM。未知业务错误遵守冻结合同回退策略。
13. 自动化覆盖精确 API 路径/筛选/请求体、三管理角色模板权限、模板校验与状态删除、封面绑定生命周期、日历范围/latest-wins、单次/周期精确 body、周期整批失败、ADM28 partial 边界、T02/T03 只读复用及无越权入口；完成后跑定向、相关回归、全量、typecheck、build。

## 待前端只读交接

请前端窗口只读回答当前真实逻辑、源码/测试证据、每条缺口及成熟度判断；未经总控审查不得修改代码或进入 F-ADMIN-06。

## 第一次只读审查结论（整改前）

整改前 registry/catalog 的名义成熟度与基线一致：ADM23–ADM27、ADM29、T02–T03 为 LIVE，ADM28 为 PARTIAL；该次只读核对没有修改这些标记。当时按本任务 13 条流程逐项核对，旧实现不能通过 F-ADMIN-05 逻辑验收。课程模板写入校验、封面绑定确认、列表竞态，排课日历的服务端范围筛选，以及单次/周期创建硬校验和结果呈现均有阻断缺口。下方保留整改前证据，最终实现见“第一次审查整改交接”。

## Comments

- 2026-08-27：F-ADMIN-04 次日跨日回归修复并独立复验 4 files / 82 tests 通过，开始 F-ADMIN-05。
- 2026-08-27：总控第一次审查不通过，授权只整改 F-ADMIN-05；保持现有 maturity，不进入 F-ADMIN-06。
- 2026-08-27：F-ADMIN-05 第一次审查整改完成；专项 3 files / 34 tests、相关 6 files / 60 tests、全量 35 files / 381 tests、typecheck、production build（661 modules）全部通过，等待总控独立复验。
- 2026-08-27：总控独立复验专项 3 files / 34 tests 通过，但发现 3 个未覆盖的 dirty/参考数据恢复缺口，退回第二轮定向整改。
- 2026-08-27：第二轮独立复验通过，F-ADMIN-05 封存；共享 ADM01 旧断言不作为本任务阻塞。

## 总控第二次审查（2026-08-27）

结论：**暂不通过，仅补下列 F-ADMIN-05 缺口**。现有专项 3 files / 34 tests 独立运行通过，但测试没有覆盖以下真实分支：

1. `AdminCourseTemplatesWorkspace.vue` 的 super_admin 新建路径不会设置 `baseline`：`load()` 只对 `!isSuper` 的新建编辑器赋 baseline，而 `dirty` 又要求 baseline 非空。因此 super_admin 选择公司或修改任何字段后，`dirty` 始终为 false，route leave / beforeunload 不会提示。新建编辑器无论角色都应在参考数据首次加载完成后建立一次初始 baseline，并补 super_admin 真实组件回归。
2. 同一页面 super_admin 新建时若公司参考读取失败，`loadCompanies()` 只写 `companyFeedback`，但模板仅在 detail 分支渲染该反馈；editor 会出现空公司下拉，却没有失败原因或重试入口。应在编辑器分区显示安全错误和重试，禁止把技术异常带入 DOM，并补失败→重试→恢复选项测试。
3. `ScheduleForm.vue` 每次 `load()`（包括用户点击“重试选项”）都会执行 `baseline=snapshot()`。用户在首次加载后已填写内容，再重试参考数据时，现有输入被重新定义为“未修改”，`dirty` 错误归零，离页保护失效。baseline 只能在表单首次初始化时建立；重试必须保留输入且不得重置 dirty。补真实组件测试：填值→参考重试→dirty 仍为 true，并核对请求失败时同样保留。

保持 ADM28 `partial` 和其余 maturity；不要进入 F-ADMIN-06/07。完成后先跑专项、相关、全量、typecheck、build并写回本节下方，等待再次独立复验。

### 第二次审查定向整改交接（2026-08-27）

本轮严格只修上述三项，没有修改 registry/catalog maturity；`frontend/src/router/pageRegistry.ts` 中 ADM28 仍为 `partial`，也没有修改 F-ADMIN-06/07 的发布、取消、完成、预约或签到逻辑。

1. **super_admin 新建 baseline。** `frontend/src/components/admin/AdminCourseTemplatesWorkspace.vue:43` 在新建 editor 首次参考数据读取完成后，不分管理员角色、仅当 baseline 尚未建立时保存初始快照。super_admin 选择公司或修改字段后 `dirty=true`，route leave / beforeunload 恢复保护；后续公司选项重试不会覆盖 baseline。
2. **公司参考错误分区。** `AdminCourseTemplatesWorkspace.vue:41,64` 对 super_admin 新建的公司参考失败显示安全的“公司选项暂时无法读取”状态和“重试公司选项”按钮；技术异常不进入 DOM。重试成功后恢复 active 公司名称选项并清除错误，模板 editor 保持可用。
3. **排课重试保留 dirty。** `frontend/src/views/trainer/ScheduleForm.vue:31` 将 baseline 改为仅首次初始化。用户填写后无论参考重试失败还是成功，输入与 `dirty=true` 均保留；失败仍显示安全、可重试的参考数据错误。
4. **TDD 回归。** `frontend/tests/admin-course-scheduling-flow.test.ts:76-87,194-200` 新增三个真实路由/组件用例。修复前独立运行为 **18 passed / 3 failed**，分别命中三个缺口；修复后该文件 **21/21 passed**。

验证：

- 专项：3 files / **37 tests passed**。
- 相关回归：6 files / **64 tests passed**。
- 类型检查：`npm.cmd run typecheck` → **passed**。
- 生产构建：`npm.cmd run build` → **passed，Vite 6.4.3，665 modules transformed**。
- 全量：35 files / 384 tests 中 **34 files、383 tests passed；1 test failed**。唯一失败为 `tests/admin-workspaces.test.ts:95` 仍要求 ADM01 的旧 `data-target-layout="ADM01"`，而共享工作树中的 ADM01 已渲染真实 `ManagementDashboard`。单独重跑该文件仍为 12/13，证明是稳定的共享成熟度/旧测试冲突；本轮按范围没有修改 ADM01 或其测试。

### 总控第二轮独立复验结论（2026-08-27）

结论：**通过并封存 F-ADMIN-05**。源码复核确认三个退回项均按边界修复：super_admin 新建 baseline 成立；editor 公司参考失败可见、可安全重试；排课参考重试不再覆盖已有 baseline。新增真实组件测试与实现一致，未改 ADM28 `partial`，未进入 F-ADMIN-06/07。

- 独立专项：3 files / **37 tests passed**。
- 独立相关回归：6 files / **64 tests passed**。
- 独立 typecheck：**passed**。
- 独立 production build：**passed，Vite 6.4.3，665 modules transformed**。
- 独立复现共享失败：`tests/admin-workspaces.test.ts` 为 **12/13**，唯一失败仍是 ADM01 已渲染真实 `ManagementDashboard` 后旧断言要求 `data-target-layout="ADM01"`；失败 DOM、文件和断言均不涉及 F-ADMIN-05。本任务不越界修复，后续归入对应 ADM01 流程审查。

## 总控第一次审查（2026-08-27）

结论：**不通过，授权只整改 F-ADMIN-05**。按以下边界实施，保持 ADM28 `partial` 及其它既有 maturity，不进入已有场次生命周期、预约或签到逻辑：

1. 收紧 `courseTemplatesApi.getList` 为 `q/category/status` 白名单类型；create/update 类型分别对应 OpenAPI，update 不能携带 `company_id`。补编译期/运行期 exact API 回归。
2. ADM23 实现清筛选、后台刷新、latest-wins、初始/筛选 empty和固定安全读取错误；store_manager 请求必须固定 `status=active`，不得被 UI 覆盖。筛选使用名称选项，不要求用户填写内部 ID。
3. ADM24 补公司自然名称和完整服务端模板事实；公司名称读取失败与模板核心详情分区，不隐藏已成功内容。封面继续使用稳定引用和短期访问重签。
4. ADM25 仅 super/company 写；super 新建只列可见 active 公司，company 固定本公司，编辑绝不迁移 company。函数硬校验 trim 名称、时长/容量/两种费用的有限正整数；private 容量强制 1，其余容量整数 >1；费用单位明确为次/人民币分，不接受小数。400 只白名单映射已知字段，输入失败保留并有 dirty/beforeunload。
5. 模板封面持有真实 uploader ref，POST/PATCH 成功消费响应后立即 `markBound()` 再导航；失败留页重试/显式放弃，确认离开清未绑定，成功绑定卸载不 DELETE，已有封面移除只通过模板 PATCH。新增真实组件生命周期测试。
6. 将启用/停用和条件删除做成受控确认动作：共享函数互斥、不乐观，成功响应或重读同步；删除只对真实 disabled 开放。稳定映射 `course_template_must_be_disabled/course_template_has_history/course_template_name_conflict`，404/409 后权威重读；门店经理与 trainer 无动作。
7. ADM26 按上海自然日计算月/周 `starts_from/starts_before` 并提交服务端；增加范围内门店、训练师、类别、状态名称筛选、清筛选、后台刷新、latest-wins、初始/筛选 empty。store_manager 门店锁定主门店；super/company 仅用 JWT 可见参考。不得暴露“门店 ID”。
8. T02 最终口径按 `interaction-flows.md` 的 F-TRAINER-01 冻结为 **仅当前训练师本人授课场次**，始终提交 `trainer_id=auth.user.id`；不要扩成其他训练师的“本公司已发布场次”。T02/T03 不显示管理端创建、编辑或整场动作；本轮只补真实只读事实和回归。
9. ADM27 在不修改 F-ADMIN-06/07 动作逻辑的前提下补齐模板快照、类别、训练师、预约截止、mode、状态/取消原因等服务端事实；单 Booking 与整场边界保持不同端点/文案。本任务测试只冻结只读事实与入口隔离。
10. ADM28 的 `/admin/schedules/:id/edit` 必须安全显示“已有场次编辑尚未开放”且绝不 GET/PATCH/POST；只允许 `/admin/schedules/edit` 进入单次新建，并锁定 `mode=single`、隐藏周期切换。保留 registry `partial`，不得制造假编辑成功。
11. ADM29 路由锁定 `mode=recurring`、隐藏单次切换。单次/周期共同硬校验真实上海日期时间、未来开始、结束晚于开始、正整数容量且不超过 active 教室容量、booking deadline 非负整数、模板/门店/教室/训练师仍在可见 active 且公司/门店一致。周期 weekdays 必须非空、1–7、去重升序，weeks 整数 1–52。
12. single/recurring 分别构造 exact body；任一周期候选冲突显示“整批未创建”，不得部分成功。成功消费 `created_count/results` 并在页面显示实际独立场次后由用户返回日历，不创建永久系列、批量回滚或系列编辑入口。`publish` 与 UI 字面一致。
13. 排课稳定 code 使用白名单可操作中文；未知业务错误按冻结合同只把后端 `error.message` 作为纯文本回退，绝不展示 code/details/HTML。400/401/403/404/409/network/5xx、函数防重、失败保留、dirty、参考数据分区失败和请求竞态完整。
14. 新增 F-ADMIN-05 专项测试覆盖三管理角色、模板 exact body/校验/状态删除/封面生命周期、ADM26 服务端日期范围/latest-wins、T02 本人范围、ADM27 事实、ADM28 partial 安全阻断、单次/周期 exact body与模式锁定、参数硬校验、整批失败和结果列表。完成后跑定向、相关回归、全量、typecheck、build并写回；逻辑验收前不得修改 maturity。

## 前端只读现状交接（2026-08-27）

本节仅记录当前工作树事实；未修改业务代码、路由、成熟度或 `docs/domain/**`，未进入 F-ADMIN-06。

### 一、页面装配、路由和角色

- `frontend/src/router/pageRegistry.ts:51-57`：ADM23 `/admin/course-templates`、ADM24 `/admin/course-templates/:id`、ADM25 `/admin/course-templates/:id?/edit`、ADM26 `/admin/schedules`、ADM27 `/admin/schedules/:id`、ADM28 `/admin/schedules/:id?/edit`、ADM29 `/admin/schedules/recurring/new`。ADM23/24/26/27/28/29 对三类管理角色开放，ADM25 仅 super_admin/company_admin；ADM28 保持 `partial`，其余为 `live`。
- `frontend/src/router/index.ts:77-82,113-116`：ADM23–25 进入独立 admin page/`AdminCourseTemplatesWorkspace`；ADM26 和 T02 共用 `views/trainer/Schedule.vue`，ADM27 和 T03 共用 `views/trainer/Booking.vue`，ADM28/29 共用 `views/trainer/ScheduleForm.vue`。T02/T03 路由只允许 trainer（`pageRegistry.ts:73-74`）。
- `frontend/src/views/admin/AdminPageRenderer.vue:22,31-33,43,52` 声明相同复用关系，但 ADM26–29 的最终 router 映射直接加载 trainer view，因此 catalog 的说明卡并不是这些路由的运行时纵深保护。
- 路由守卫按单一角色、管理/训练师区域和 route meta 拦截（`frontend/src/router/index.ts:191-221`）。前端不附加 company/store scope；租户和门店最终范围依赖 JWT 后端裁剪。

### 二、精确 API 表面

| 能力 | 当前客户端 | OpenAPI 字面合同 | 只读结论 |
|---|---|---|---|
| 模板列表 | `courseTemplatesApi.getList(params?: Record<string,string>)` → GET `course-templates/`（`courses.ts:26-30`） | `/api/course-templates/` 仅 `q/category/status` | 运行路径正确，但类型允许任意 query，是合同层缺口。 |
| 模板详情/创建/更新/删除 | GET/POST/PATCH/DELETE `course-templates/{id}/`（`courses.ts:31-34`） | `/api/course-templates/`、`/api/course-templates/{template_id}/` | 路径正确；`CourseTemplateWrite` 把 status 变成必填且 update 类型仍可携带 company_id，均比 OpenAPI 不精确；页面更新时虽手工剔除了 company_id。 |
| 场次列表 | `schedulesApi.getList(ScheduleListParams)`（`courses.ts:39-47,120-123`） | `available/category/ordering/starts_before/starts_from/status/store_id/trainer_id` | 当前类型漏 `available`；本流程页面实际仅提交 ordering，T02 再加 trainer_id。 |
| 场次创建/详情/更新 | POST/GET/PATCH `schedules/`（`courses.ts:74-99,124-130`） | `ScheduleWriteRequest` / `ScheduleUpdateRequest` | 路径和 single/recurring 联合类型基本一致；周期响应真实字段为 `created_count/results`。客户端 `CourseSchedule` 漏 OpenAPI 已要求的课程说明、封面、难度、训练师头像、viewer booking 和 availability 字段。 |

### 三、按 13 条流程逐项核对

1. **ADM23 列表：不通过。** `AdminCourseTemplatesWorkspace.vue:23,30-31` 确实只从 UI 构造非空 `q/category/status`，并有首次 loading 和统一 empty；三角色路由成立，门店经理因 `canWrite=false` 无写入口（`:19,31`）。但没有清筛选、后台刷新、request generation/latest-wins，也不区分初始 empty 与筛选 empty。门店经理默认请求未强制 `status=active`，可看到 JWT 返回中的停用模板，违反“只看本公司启用模板”。API 类型仍可传任意 query。
2. **ADM24 事实：部分成立。** `AdminCourseTemplatesWorkspace.vue:22-23,32` 读取服务端详情并展示名称、类别、难度、时长、容量、两类整数费用、状态、说明、稳定 cover；无封面有明确占位。`PrivateMediaImage.vue:13-31,35-40` 通过 media access 解析短期地址、失败可重试且会重新签发，不保存/拼接永久 URL。但页面没有展示公司事实；`CourseTemplate` 响应只有 company_id，当前详情既不展示 ID 也不加载公司名称。
3. **ADM25 权限和租户：部分成立。** 路由与 `canWrite` 只允许 super/company；super 新建显示目标公司且创建 payload 带 company_id，编辑时 company selector 禁用并在 update 前剔除 company_id（workspace `:19,23-24,33`）。company_admin 不主动发送公司范围。缺口是 super 的公司列表没有客户端过滤 active 公司（`companiesApi.getList()` 完整结果直接使用），模板状态通过通用编辑 select 保存，没有独立确认/状态动作和权威重读。
4. **模板硬校验：不通过。** UI 有 required/min/step，私教保存前强制容量 1，小班/团课只检查 `<2`（workspace `:24,33`；`CourseCostFields.vue:1-5`）。`save()` 未函数校验 trim 后名称、时长/容量/两类费用的有限正整数；小数、NaN、空白名和非法费用可绕过 HTML 直接进入 API。没有字段级 400 白名单回填。
5. **私有封面生命周期：不通过集成闭环。** 页面正确使用 `purpose=course_template_cover`、max-count=1、稳定 reference、无 URL 输入（workspace `:21,33`）。共享 uploader 对 MIME、>0、≤10 MiB、短期地址重签、未绑定显式/卸载放弃和 `markBound()` 均有实现（`PrivateImageUploader.vue:22-29,56-68,76-169`）。但课程模板 workspace 没有取得 uploader ref，也从未在 POST/PATCH 成功后调用 `markBound()`；成功导航卸载时会尝试把刚绑定的 session reference 走通用 DELETE（后端应以 409 拒绝，组件吞掉错误）。保存失败能留页和显式放弃；已绑定封面移除会只改 cover 后 PATCH，这一分支逻辑成立，但没有课程模板真实组件回归。dirty 离开确认也不存在。
6. **模板状态/删除：不通过完整闭环。** 删除按钮只在服务端 item 为 disabled 时出现，`remove()` 也再次检查 disabled（workspace `:25,33`），符合“先停用”。但状态变更与删除没有函数级共享互斥（删除在确认框前不加锁），没有 404/409 后权威重读；409 仅进入通用 feedback。`toAdminHttpFeedback()` 会把后端 message/detail 直接放进 DOM（`httpFeedback.ts:10-32`），既未稳定映射 `course_template_must_be_disabled/course_template_has_history/course_template_name_conflict`，也可能泄漏技术动态内容。训练师不在 ADM 路由，门店经理无动作。
7. **ADM26 日历：不通过。** `Schedule.vue:40-49` 管理端只 GET `{ordering:'starts_at'}`，日期月/周、自由文本门店 ID、类别全部在客户端过滤（`:15-38,75-80`）；没有向服务端提交 `starts_from/starts_before/store_id/category`，完全没有训练师、状态筛选。没有门店名称参考数据、后台刷新、latest-wins或独立错误 UI，初始/筛选 empty 使用同一提示。`selectedDate` 使用 UTC `toISOString()`（`:17`），不保证上海自然日。store_manager 无法借客户端 ID 扩大后端结果，但 UI 没有锁定主门店。
8. **ADM27/T03 事实与边界：部分成立。** `Booking.vue:63-82,144-180` 详情路由读取 `GET schedules/{id}`、预约名单和当前 JWT 范围学员；训练师再按 trainer_id 客户端收紧。页面显示课程、时间、门店、教室、容量和完整 booked/cancelled 名单，单条取消与整场取消是不同按钮/端点（`:96-138,158-178`）；T03 明确不可代取消并可进入签到。当前详情没有完整显示模板快照、类别、训练师、预约截止、mode、场次状态/取消原因等服务端事实。组件同时包含 F-ADMIN-06/07 的发布、完成、整场取消和代预约动作；这些已有旧测试，但本轮不把它们计作 F-ADMIN-05 验收。
9. **ADM28 单次创建：不通过。** `ScheduleForm.vue:31-40` 拉 active 模板，并将门店/教室/训练师完整 JWT 响应在客户端过滤 active；选择模板后按同公司联动并带入默认容量（`:21-29`）。single payload 确实提交 `mode=single`、四个数值引用、capacity、publish、`starts_at/ends_at` 的 `+08:00` 和 booking_deadline（`:42-61`）。但函数只检查非空：不校验未来、真实日期时间、整数容量、房间容量、引用仍在 active 可见集合、门店/教室/训练师一致性；结束时间依赖浏览器本地 Date。更严重的是 `/admin/schedules/:id/edit` 完全忽略 id、不 GET 回填也不阻断，仍显示“新建排课”并执行 POST，用户可能把“编辑”误操作成新建；PARTIAL 边界没有在真实页面显示。
10. **ADM29 周期创建：不通过。** 初始 route mode 能设 recurring，payload 结构为 `mode=recurring + recurrence`，weekdays 排序、weeks/start/end/deadline 字段名正确（ScheduleForm `:12,62-69`）。但 weekdays 不去重、不硬校验 1–7/非空，weeks 不硬校验整数 1–52，也不校验候选日期、跨日或最多 366。ADM29/ADM28 的 radio 可互相切换，因此 ADM29 可提交 single、ADM28 也可提交 recurring，页面 ID 语义不牢固。
11. **publish、结果和冲突：不通过。** `publish` checkbox 与请求布尔一致；`saving` 在请求前置位，失败保留表单（ScheduleForm `:42-78`）。成功只从响应读取 created_count 并 toast 后立即返回日历，完全丢弃周期响应 `results`，未展示独立场次；没有永久系列/回滚入口。所有失败统一为“检查营业时段、合同期或时间冲突”，没有按稳定 code 区分 `schedule_time_conflict/schedule_outside_business_hours/company_contract_inactive/schedule_start_in_past`，也没有 400/403/404/5xx 的可操作状态。
12. **通用状态、竞态、dirty：不通过。** 模板页只有整体 loading/empty/error，排课日历只有 loading/empty/toast，创建页没有 loading/empty/error 区域；均无后台刷新/latest-wins。模板 `save()` 和排课 `submit()` 有函数防重复，模板删除确认前、日历/详情选择等没有完整同资源互斥/请求代次。ADM25/28/29 均无 dirty baseline、`onBeforeRouteLeave` 或 `beforeunload`。模板通用 feedback 会透传动态后端 message/detail；Booking 的 `businessError()` 也会回退后端 message（`Booking.vue:33-44`）。页面中文枚举基本成立，但 ADM26 直接要求用户输入“门店 ID”，暴露内部标识概念。
13. **自动化：明显不足。** 当前测试证据如下，但没有达到任务要求的完整矩阵。

### 四、现有自动化与独立运行

- `frontend/tests/course-template-api.test.ts:6-24`：1 项，只证明模板 GET/POST/PATCH/DELETE 相对路径；没有 query 类型负例或 exact 完整 body。
- `frontend/tests/admin-workspaces.test.ts:229-238`：1 项，只证明费用 input 的 min=1、无 URL 输入和 uploader 文案。
- `frontend/tests/phase35-views.test.ts:57-71`：旧 `views/admin/CourseTemplates.vue` 的 1 项视觉测试；该组件不是 ADM23–25 最终 router 入口，不能证明当前 workspace 业务逻辑。
- `frontend/tests/private-media-uploader.test.ts:23-115`：9 项共享媒体测试，覆盖部分成功、临时缩略图、通用 markBound/放弃、安全上传错误、格式大小和重签；markBound 用例是 avatar，不是课程模板保存集成。
- `frontend/tests/scheduling-attendance-api.test.ts:7-28`：1 项涉及排课路径和一个宽松 recurring body；没有单次/周期 exact body、筛选类型负例或创建结果断言。
- `frontend/tests/trainer-scheduling-pages.test.ts:110-250`：T02 trainer_id、管理端新建入口、四状态 badge、ScheduleForm 初始 mode、T03 权限及 F-ADMIN-06/07 动作；ScheduleForm 只有“初始 radio”断言，没有实际 submit/create、硬校验、整批失败或响应结果测试。
- 2026-08-27 独立运行：`course-template-api + scheduling-attendance-api + private-media-uploader + phase35-views + trainer-scheduling-pages + admin-workspaces` → **6 files / 42 tests passed**。日志仅有既有的直接 mount `onBeforeRouteLeave` warning，无测试失败。
- 明确缺测：三管理角色模板实际 DOM/范围、store_manager active-only、模板 exact body和全部硬校验、状态/删除竞态与409重读、课程封面 create/update markBound/失败/已绑定移除、ADM26 服务端范围与 latest-wins、日/周边界、ADM28 partial 阻断、single/recurring exact body、route mode 锁定、weekdays 去重、未来/容量/引用硬校验、稳定错误矩阵、dirty、周期结果列表、T02 公司已发布+本人授课组合边界。

### 五、P1 / P2 偏差

**P1（会造成错误写入、合同越界或生命周期错误）**

1. `courseTemplatesApi.getList` 接受任意 Record query，update 类型允许 company_id；缺少合同层封闭类型。
2. 模板 `save()` 缺名称、时长、容量、费用的函数硬校验，HTML 可绕过；store_manager 也未强制 active-only。
3. 课程封面业务保存成功不 `markBound()`，成功离页仍触发未绑定通用删除尝试；课程模板绑定生命周期未闭环。
4. `/admin/schedules/:id/edit` 忽略 id 并执行创建 POST，PARTIAL 编辑入口可能把用户编辑意图变成新增。
5. ADM28/ADM29 mode 仅初始化、不锁定；周期 weekdays 不去重且无函数范围校验，单次/周期缺未来时间、整数容量和引用范围硬校验。
6. ADM26 未按日/周范围调用服务端筛选，缺 trainer/status，且没有 latest-wins；大数据或并发刷新时不能保证当前筛选事实。
7. 周期成功不消费/展示响应 `results`，无法证明实际独立场次；稳定冲突码也未区分。

**P2（信息完整性、错误恢复和体验缺口）**

1. ADM24 不显示公司；ADM27 场次服务端事实展示不完整。
2. ADM23/26 缺清筛选、后台刷新和初始/筛选 empty 区分；ADM26 使用自由“门店 ID”而非范围内门店名称。
3. super 新建模板的公司选项未过滤 active；模板状态/删除缺确认前互斥和404/409权威重读。
4. ADM25/28/29 均无 dirty/beforeunload；创建基础参考数据失败只 toast，页面没有稳定可重试状态。
5. 模板和 Booking 错误路径会展示动态后端 message/detail；模板字段错误没有白名单回填。
6. T02 当前仅请求本人所有状态场次，没有实现 page-component-map 所述“本公司已发布及本人授课场次”的组合展示；需总控确认最终产品入口口径后再改。

### 六、整改前成熟度判断

- **执行映射事实**：ADM23–27、ADM29、T02–T03 当前仍标 `live`，ADM28 标 `partial`；本轮没有改动。
- **审查判断**：ADM28 的 `partial` 名义边界与文档一致，但真实页面没有安全阻断编辑；ADM23–27/29 虽已接 API 和路由，也没有满足本任务的完整逻辑验收条件。建议保持现有 maturity 不动，待总控下发整改边界后再逐项修复并独立复验，不能依据本次 42/42 把流程判定为已闭环。

## 第一次审查整改交接（2026-08-27）

本节覆盖总控 14 项整改；仅修改 F-ADMIN-05 的 API 类型、课程模板 workspace、排课日历/创建页、ADM27 只读事实和对应测试。没有修改 registry/catalog maturity；ADM28 仍为 `partial`。没有修改发布、整场取消、完成、代预约、单条预约取消或签到等 F-ADMIN-06/07 动作逻辑。

1. **模板 API 封闭。** `frontend/src/api/modules/courses.ts:24-53` 新增 `CourseTemplateListParams`、分离 `CourseTemplateCreate/CourseTemplateUpdate`；列表只允许 `q/category/status`，update 类型排除 `company_id`。同文件补齐 schedules 的 `available/category` 与服务端只读事实字段。`frontend/tests/course-template-api.test.ts:6-42` 同时覆盖运行时端点/参数与编译期非法 query、update company_id。
2. **ADM23 列表状态闭环。** `AdminCourseTemplatesWorkspace.vue:27-45,61` 实现 store_manager 固定 `status=active`、清筛选、后台刷新、初始/筛选 empty、请求 generation latest-wins 和固定安全读取错误；门店经理无写入口。筛选只使用课程名称、类别、状态自然选项，不要求任何内部 ID。
3. **ADM24 服务端事实。** `AdminCourseTemplatesWorkspace.vue:29,41-43,63` 展示公司自然名称、类别、难度、时长、容量、两类费用、状态、说明及私有封面；公司名称读取错误单独呈现并可重试，不覆盖已经成功读取的模板事实。封面继续由 `PrivateMediaImage` 按稳定引用重签短期地址。
4. **ADM25 精确写入和硬校验。** `AdminCourseTemplatesWorkspace.vue:19-24,46-49,66` 只允许 super/company 写；super 新建只列 active 公司，company 固定 JWT 公司，update body 不含 company_id。函数校验 trim 名称、有限正整数时长/两种费用、private 容量 1、其它容量整数大于 1；费用文案明确“次/人民币分”。400 仅映射字段白名单，失败保留输入；dirty、route leave、beforeunload 均已接入。
5. **封面真实绑定生命周期。** `AdminCourseTemplatesWorkspace.vue:26-27,49,66` 持有真实 uploader ref，模板 POST/PATCH 成功消费服务端 cover 后立即 `markBound()` 再导航。写入失败保留未绑定引用并支持显式放弃；确认离开清未绑定；已绑定封面移除只进入模板 PATCH，成功绑定后卸载不调用通用 DELETE。
6. **状态与删除。** `AdminCourseTemplatesWorkspace.vue:48-52,63` 将启停/条件删除置于同一函数互斥锁，均受控确认、不乐观；删除仅真实 disabled 可用。成功消费响应，404/409 后权威重读；稳定映射 must-be-disabled/history/name-conflict。store_manager 与 trainer 无动作入口。
7. **ADM26 服务端上海范围。** `frontend/src/views/trainer/Schedule.vue:15-33,37` 按 Asia/Shanghai 自然月/周构造 `starts_from/starts_before`，并提交 store/trainer/category/status/ordering；门店、训练师使用 JWT 范围名称下拉，store_manager 锁主门店。清筛选、后台刷新、latest-wins、初始/筛选 empty、参考数据分区错误均已实现，DOM 不出现“门店 ID”。
8. **T02 冻结本人范围。** `Schedule.vue:25` 对 trainer 始终只请求 `{ordering:'starts_at', trainer_id:Number(auth.user.id)}`；没有扩成公司场次，也没有管理端新建/编辑/整场动作。
9. **ADM27 只读事实。** `frontend/src/views/trainer/Booking.vue:163` 新增状态、single/recurring、模板快照语义、类别/难度、训练师、起止时间、预约截止、说明、取消原因与私有封面。单条 Booking 与整场动作仍保持原端点和文案，本任务未改其 F06/07 判定函数。
10. **ADM28 partial 安全边界。** `frontend/src/views/trainer/ScheduleForm.vue:12-14,35,38,43` 对 `/admin/schedules/:id/edit` 明确显示“已有场次编辑尚未开放”，且不加载参考数据、不 GET/PATCH/POST；只有 `/admin/schedules/edit` 可新建并固定 `mode=single`，不存在模式切换控件。
11. **ADM29 与共同硬校验。** `ScheduleForm.vue:28-32,43` 将 recurring 路由锁为 `mode=recurring`；真实校验上海日期/时间、未来开始、不跨日、active 可见引用及同公司/门店关系、容量正整数且不超过教室、private 容量 1、截止分钟非负整数。weekdays 非空且 1–7、去重升序，weeks 为 1–52 整数。
12. **exact body 与结果。** `ScheduleForm.vue:32-35,43` 分别构造 single/recurring 精确请求；publish 与字面 checkbox 一致。周期冲突明确“整批未创建”；成功只消费 `created_count/results` 并展示服务端返回的独立场次，用户自行返回日历，不产生永久系列/批量回滚/系列编辑入口。
13. **错误、竞态与脏状态。** `ScheduleForm.vue:14,30,34-39` 覆盖 loading、参考数据分区失败、稳定 code 中文映射、未知 message 仅 Vue 纯文本、安全固定 HTTP 回退、函数防重、失败保留、dirty/route leave/beforeunload。模板和日历也具有同类函数锁与 request generation；code/details/HTML 不进入 DOM。
14. **新增真实组件自动化。** `frontend/tests/admin-course-scheduling-flow.test.ts:51-175` 共 18 项，覆盖三管理角色范围、模板 exact body/硬校验/400 白名单/状态删除/封面全生命周期、ADM26 上海月周范围/latest-wins、ADM27 事实、ADM28 零请求阻断与 single exact body、ADM29 recurring exact body/规范化/结果/整批失败、引用与错误状态。`trainer-scheduling-pages.test.ts:110-258` 保留 T02 本人范围、T03 权限与原 F06/07 动作回归。

### 验证证据

- 专项：`npm.cmd test -- --run tests/admin-course-scheduling-flow.test.ts tests/trainer-scheduling-pages.test.ts tests/course-template-api.test.ts` → **3 files / 34 tests passed**。
- 相关：`npm.cmd test -- --run tests/admin-course-scheduling-flow.test.ts tests/course-template-api.test.ts tests/scheduling-attendance-api.test.ts tests/trainer-scheduling-pages.test.ts tests/private-media-uploader.test.ts tests/router-auth.test.ts` → **6 files / 60 tests passed**。
- 全量：`npm.cmd test -- --run` → **35 files / 381 tests passed**。
- 类型：`npm.cmd run typecheck` → **passed**。
- 构建：`npm.cmd run build` → **passed，Vite 6.4.3，661 modules transformed**。
- 测试日志仍有既有的直接 mount `onBeforeRouteLeave()` Vue Router warning，但无失败、无产品运行时错误；本任务无剩余合同阻塞，等待总控独立复验。
