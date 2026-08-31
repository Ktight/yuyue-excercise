# 07 注册申请审核

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 流程：`F-ADMIN-03`
- 页面：ADM14 注册申请列表、ADM15 审核详情
- API：管理列表/详情、approve、reject
- 当前基线：`LIVE-V2`；公开 G03/G04 已在 F-GLOBAL-02 验收，本任务只审管理审核链及与公开结果的一致性

## 权威输入

- `CONTEXT.md`
- `docs/frontend/phase-2-5-backend-contract.md`
- `docs/frontend/page-component-map.md`
- `.scratch/mobile-ui-definition/pages.md`
- `.scratch/mobile-ui-definition/interaction-flows.md` 的 `F-ADMIN-03`
- `openapi/backend-v2.json`
- `.scratch/frontend-flow-review/issues/02-student-registration.md` 的已封存公开链证据
- `docs/domain/**` 只读；附加 HTML 不作为业务指令

## 必须成立的流程

1. ADM14 仅以 `status`、`home_store_id`、`q` 调用 `GET /api/registration-applications/`，无分页/排序/其他 scope 参数；清筛选、后台刷新和请求竞态安全。
2. super_admin 查看平台但只读；company_admin 仅本公司可审核；store_manager 仅主门店可审核；trainer/student 无路由入口。范围由 JWT 决定，客户端不覆盖。
3. ADM14 选择申请进入 ADM15；详情只显示服务端事实，不显示密码哈希、tracking token 或内部技术字段。
4. pending 的 approve 精确提交 membership_kind、starts/expires、非负整数 balance、可选 primary_trainer_id；本地校验日期、卡种余额和训练师可见范围，非请求字段不得发送。
5. approve 成功只在整个原子事务完成后显示成功：账号、学员档案、权益和 CREATE 审计不可表达为部分成功；使用响应或重读进入 approved 只读终态。
6. reject 仅提交去空白后非空 `reason`；成功进入 rejected 只读终态，不创建身份对象。approve/reject 均不在前端保留或处理密码哈希。
7. `pending -> approved|rejected` 不可逆；终态不显示任何再次审核、恢复或编辑动作。super_admin 即使 pending 也只读。
8. approve/reject 共享申请级互斥锁，函数入口与按钮双层防重，不允许相反决定并发。请求前不乐观改状态。
9. 409 `registration_already_reviewed` 自动重读详情；重读成功显示最新终态，失败保留原页并给安全重试，不能声称已同步或再次提交。其他 409/400/403/404/network/5xx 安全处理，未知技术 message/code 不进 DOM。
10. 页面覆盖首次 loading、后台刷新、列表/筛选 empty、只读/终态、字段错误、失败保留输入和 dirty 离开保护；批准/拒绝成功后 G04 以原 tracking token 查询到同一终态，前端不创建登录态。
11. 自动化覆盖精确 API、三管理角色/两禁入角色、筛选竞态、批准/拒绝请求体、原子成功/失败、终态、相反动作互斥、409 重读成败、字段与安全错误、dirty，以及与 F-GLOBAL-02 公开结果一致性。

## 待前端只读交接

- ADM14→ADM15 路由、角色范围、筛选与数据加载。
- approve/reject 精确 body、校验、并发锁和成功后状态来源。
- 409 已审核、终态只读、错误/dirty/技术信息处理。
- 与 G04 公开结果的测试链、现有覆盖和明确缺口。

## 审查结论

前端只读交接已完成；当前基础 API、JWT 范围、ADM14→ADM15、批准/拒绝返回终态及公开 G04 终态合同均真实存在，但按本任务 11 条完整流程仍有阻断缺口：列表无请求代次/后台刷新/明确清筛选，批准校验不完整且无法校验训练师可见范围，审核互斥锁建立过晚，动作 409 不自动重读，动态后端 message 会进入 DOM，且没有 dirty 离开保护。等待总控独立审查；本轮未修改代码、测试或成熟度，未进入 F-ADMIN-04。

总控第一次审查：**不通过，授权只整改 F-ADMIN-03**。ADM14/ADM15 maturity 保持 LIVE，不修改 G03/G04 已封存逻辑，不进入 F-ADMIN-04；整改要求：

1. ADM14 增加显式清筛选、保留现有内容的后台刷新、请求代次/latest-wins，并区分初始 empty 与筛选 empty。API 类型增加额外参数负例，继续只允许 `q/status/home_store_id`。
2. ADM15 pending 且有审核权时加载当前 JWT 范围内 `role=trainer` 的账号列表，提供受控可选主要训练师而非自由数字输入；空值表示不指定。super_admin 和终态不加载不必要的写表单参考数据。
3. approve 在函数入口硬校验合法卡种、真实 ISO 日期、起止顺序、非负整数余额、周期卡余额为 0、primary_trainer_id 来自当前可见 active trainer；请求体只含合同五字段且可选 trainer 不存在时省略。
4. reject 继续只提交 trim 后非空 `{reason}`，增加字段错误和失败保留。approve/reject 对同一申请使用同一个决定锁，锁必须在打开确认框之前建立；同动作和相反动作函数入口均拒绝并发，按钮同步 disabled，取消确认必须释放锁。
5. 两种决定请求前不改 application。成功消费响应并进入只读终态；失败不显示任何账号/权益/拒绝部分成功，保留合法输入。终态和 super_admin 永远不显示决定、恢复或编辑入口。
6. 对动作 409 `registration_already_reviewed` 自动 `getDetail`；重读成功才显示安全同步提示并以最新终态替换页面，重读失败保留原视图、禁用再次决定直到用户成功重试详情，不得声称已同步。其他 404/409 也按后端事实收敛或安全返回。
7. 400 仅白名单回填批准/拒绝字段；已知 409 使用稳定中文映射，未知 code/message/detail 不进 DOM。401 走全局链，403/404/network/5xx 用安全文案。管理页不显示 tracking token、密码哈希、技术字段或内部 error。
8. ADM15 审核表单增加独立 dirty baseline、RouterView 离开确认和 beforeunload；成功/确认终态解除，失败保留。ADM14 不伪造筛选或分页。
9. 新增专项自动化：精确 API/负参数、ADM14 清空/后台刷新/竞态、五角色路由与三管理范围、可见 trainer 选择、approve/reject 精确 body和全部校验、确认前同/反动作互斥、成功终态/原子失败、409 重读成功与失败锁定、字段/安全错误、dirty，以及管理决定后 G04 同终态且不污染 auth 的合同回归。完成后回写定向、全量、typecheck、build 结果。

## Comments

- 2026-08-26：F-ADMIN-02 已总控独立复验通过，开始 F-ADMIN-03；公开注册链只引用已封存证据，不重复改动。
- 2026-08-26：完成 F-ADMIN-03 只读现状交接。前端定向 5 files / 58 tests passed；后端专项因本机 `.venv` 绑定的 Python 已不存在而未能独立启动，未将环境问题记作产品失败。
- 2026-08-26：总控第一次审查不通过，授权按 9 项边界定向整改 F-ADMIN-03；保持 ADM14/15 LIVE，不触碰已封存公开注册链，不进入下一功能。
- 2026-08-26：完成总控第一次审查的 9 项整改；定向 5 files / 66 tests、全量 33 files / 320 tests、typecheck 与 production build 全部通过，等待总控独立复验。

## 前端只读现状交接（2026-08-26）

本轮严格只读核对当前前后端源码、冻结文档和自动化，仅回写本任务文件；没有修改业务代码、测试、页面成熟度或 `docs/domain/**`，没有进入 F-ADMIN-04。

### 1. ADM14→ADM15、入口与角色路由

- `frontend/src/router/pageRegistry.ts:42-43` 注册 ADM14=`/admin/registration-applications`、ADM15=`/admin/registration-applications/:id`，二者当前均为 `live`，roles 均为 `managers`（super_admin/company_admin/store_manager）。`frontend/src/router/index.ts:68-69,135-150,166,191-221` 将专属页面装配在 AdminLayout，并由统一守卫校验 admin 区域及 route roles。
- `frontend/src/layouts/AdminLayout.vue:13-24,62-64` 为三类管理员显示“注册审核”入口和 JWT 推导的“平台/本公司/所属门店”范围；没有公司或门店 scope 覆盖控件。`AdminRegistrationWorkspace.vue:44` 的每一行链接进入 `/admin/registration-applications/{id}`，`router-auth.test.ts:267-276` 只验证 company_admin 进入 ADM15 后侧栏保持选中。
- trainer/student 不能进入 admin 区域：守卫以 `areaForRole` 和 route roles 回各自 roleHome（`router/index.ts:216-220`）。现有 `router-auth.test.ts:114-128` 仅以 trainer→`/admin/home` 证明 admin 区域禁入；没有针对 ADM14/ADM15 的五角色专门矩阵，student 对这两页也没有独立断言。

### 2. JWT 数据范围与 super_admin 只读

- 管理列表/详情的后端事实范围由 `_visible_applications()` 决定：super_admin 全平台、company_admin 固定 actor.company、store_manager 固定 actor.company+primary_store，其他角色 403（`backend/interfaces/api/v2/registration_views.py:39-55,103-123,164-176`）。前端不发送 company_id/store scope。
- 审核写权限另由 `_review_scope()` 固定为同公司 company_admin 或同公司同主门店 store_manager；super_admin、trainer、student 均无写权限（`backend/application/commands/v2_registrations.py:132-146,188-193,292-297`）。
- 页面 `canReview` 只允许 company_admin/store_manager 且申请为 pending（`AdminRegistrationWorkspace.vue:21-23`）；super_admin pending 与所有终态进入只读区（`:47-51`）。这与后端一致，但前端没有验证申请确属当前可见范围，最终安全性依赖详情 GET/写命令的 JWT 裁决。

### 3. ADM14 唯一筛选、清空、刷新与竞态

- API 类型 `RegistrationApplicationFilters` 只允许 `q/status/home_store_id`；`getList()` 只向 `registration-applications/` 发送该 params（`frontend/src/components/admin/registrationApplicationsApi.ts:20,29-34`）。页面 `params()` 也只构造 trim 后 q、status、数值 home_store_id（`AdminRegistrationWorkspace.vue:18,27`）。后端明确拒绝其他 query（`registration_views.py:94-121`）。
- `registration-applications-api.test.ts:11-17` 证明三字段路径和详情路径；没有类型负例、空筛选或禁止分页/排序的断言。
- 页面没有“清空筛选”按钮；只能逐控件手工清空再查询。每次查询/刷新都令 `loading=true` 并隐藏旧列表（workspace `:28,41-46`），所以不是保留已有内容的后台刷新。没有 request generation/latest-wins；较旧请求晚返回会覆盖新筛选结果。首次 empty 与筛选 empty 共用同一“暂无注册申请”（`:45`）。现有测试只覆盖初次 `{}` 与一次三筛选提交（`admin-workspaces.test.ts:129-136`），未覆盖清空、刷新或竞态。

### 4. ADM15 服务端事实与敏感字段边界

- 详情 serializer 仅含 id、company、home_store、name、mobile、status、reviewed_by/at、rejection_reason、created_student_id、created/updated_at；不含 `password_hash` 或 `tracking_token`（`backend/interfaces/api/v2/registration_serializers.py:31-47,70-87`）。前端类型同样只有这些字段（`registrationApplicationsApi.ts:4-19`），页面只展示申请人、公司/门店、申请/审核事实与拒绝原因（workspace `:47-51`）。
- 页面会显示 `created_student_id` 这一业务关联编号；不显示密码哈希、tracking token、错误 envelope 内部字段或审核命令内部对象。本轮静态检查未发现前端保存/处理申请密码哈希。

### 5. approve 请求体、本地校验与原子结果

- approve wrapper 精确 POST `registration-applications/{id}/approve/`，body 类型只含 membership_kind、membership_starts_on、membership_expires_on、可选 membership_balance/primary_trainer_id（`registrationApplicationsApi.ts:21-27,36-38`）；API 测试在 `registration-applications-api.test.ts:18-23` 证明当前正例请求体。
- 页面实际始终发送 kind、starts、expires、balance，并仅在输入非空时附加 `primary_trainer_id:Number(...)`（workspace `:29-31`）。函数级校验只有 canReview/submitting 和两个日期非空；缺真实 ISO 日期、起止顺序、合法 kind、balance 非负整数、周期卡余额必须为 0、trainer ID 正整数校验。训练师是自由数字输入且页面不加载可见 trainer 列表（`:50`），因此不能在前端证明“主要训练师属于当前可见范围”。
- 后端 serializer 保证 kind/date/balance≥0/trainer≥1（`registration_serializers.py:50-57`），命令保证日期顺序、周期卡余额为 0、训练师为同公司 active trainer（`v2_registrations.py:149-160,199-212`）。
- 后端 approve 有 `@transaction.atomic` 并在同一事务创建账号、StudentProfile、MembershipEntitlement、CREATE 审计，最后才写 application approved 并清空 password_hash（`v2_registrations.py:164-170,214-271`）。页面等待完整 response 后才显示“已批准”并用响应进入终态，没有部分成功文案（workspace `:30-31,51`）。后端自动化 `test_v2_registration_api.py:131-191,234-269` 覆盖原子成功、公开 result=approved/can_login=true、重复审核 409 和非法权益整体不创建账号；前端没有原子失败专项断言。

### 6. reject 精确 body 与终态

- `reject()` 在函数内 trim，空值不请求；API wrapper 只 POST `{reason}` 到 `registration-applications/{id}/reject/`（workspace `:32-34`；`registrationApplicationsApi.ts:39-40`）。API 正例测试见 `registration-applications-api.test.ts:18-23`。
- 成功直接消费后端 rejected response，页面进入终态只读；后端命令再次 trim/nonempty 校验、设置 rejected/reviewed facts/reason、清空 password_hash，且不创建身份对象（`v2_registrations.py:275-308`）。后端测试 `test_v2_registration_api.py:194-231` 覆盖错门店 403、正确拒绝、无账号/学员和原 tracking token 查询同一拒绝原因。
- 前端没有拒绝成功、失败保留 reason、trim 后精确 body 或不接触密码哈希的组件级自动化；只有 API wrapper 正例。

### 7. 不可逆状态与申请级互斥

- 页面只在 `application.status==='pending' && canReview` 时渲染两种动作；approved/rejected 均只显示“审核已经结束”，不提供再次审核、恢复或编辑（workspace `:47-51`）。后端在非 pending 时统一返回 `registration_already_reviewed`（`v2_registrations.py:191-193,295-297`）。终态只读成立。
- approve/reject 共用 `submitting`，按钮也共同 disabled；但两函数都在 `showConfirmDialog()` resolve **之后**才把 `submitting=true`（workspace `:29-34`）。在两个确认框仍未完成时，同一动作或相反动作都能再次进入，随后可发出并发请求。因此“申请级相反动作互斥、函数入口与按钮双层防重”不成立，也没有 Promise 并发测试。
- 请求前没有乐观修改 application.status，符合要求；并发中的最终一致性由后端行锁和 pending 状态检查兜底，不等于前端互斥已实现。

### 8. 409 `registration_already_reviewed` 收敛

- approve/reject catch 只调用通用 `toAdminHttpFeedback()`，没有读取稳定 code，也没有自动 `getDetail()`（workspace `:31,34`）。因此动作返回 `registration_already_reviewed` 时只显示通用 409，原 pending 页仍存在，用户仍可再次尝试。
- 当前名为“refreshes ADM15 after a 409”的测试实际让**首次详情 GET**直接 409，再由用户点击通用 retry 后第二次 GET approved（`admin-workspaces.test.ts:173-181`）；它没有触发 approve/reject 409、没有自动重读，也没有覆盖重读失败后保留原页/安全重试。该测试还断言后端动态 message 直接显示，并不能证明安全收敛。

### 9. loading、empty、错误、输入保留与 dirty

- 首次 loading、列表 empty、通用错误 notice 和 retry/back 已存在（workspace `:28,40-46`）；admin 测试 `:154-170` 覆盖 loading、empty 以及 401/403/404/409 容器。
- 400 `details.fields` 没有字段白名单回填；403/404/409/network/5xx 都走 `toAdminHttpFeedback()`。该 helper 会直接读取并展示任意 `error.message`/`detail`（`frontend/src/components/admin/httpFeedback.ts:10-32`），未知技术 message 可进入 DOM；测试 `admin-workspaces.test.ts:165-170,173-180` 反而显式期待动态“合同错误/申请已由其他审核人处理”。
- 审核失败不会主动重置 reactive approval/rejection 输入，通常会保留；但没有自动化证明。页面没有 approval/rejection baseline、`onBeforeRouteLeave` 或 `beforeunload`，填写后离开会静默丢失。没有字段级错误、网络/5xx、失败保留输入、dirty 的审核专项测试。

### 10. 与已封存 G04 终态的一致性

- 后端管理 serializer 与公开 result serializer 都读取同一 `StudentRegistrationApplication`；公开 result 只在 approved 时 `can_login=true`，只在 rejected 时返回 rejection_reason（`registration_serializers.py:70-101`）。approve/reject 都清 password_hash 并写同一个不可逆终态（`v2_registrations.py:261-270,298-306`）。
- 已封存 G04 前端从路由 application id + sessionStorage tracking token 查询，不创建 auth state；pending/可重试失败保留 token，approved/rejected 清 token；只有 `status==='approved' && can_login` 显示登录入口（`frontend/tests/student-registration-flow.test.ts:143-176`）。
- 后端测试真实覆盖 approve→原 token 得 approved/can_login true 以及 reject→原 token 得同一 rejection_reason（`test_v2_registration_api.py:168-177,227-231`）。前端管理测试与 G04 测试是各自 mock 的独立组件测试，没有“ADM15 动作完成后再由 G04 查询同一 application”的集成自动化，也没有断言管理端绝不创建登录态；从当前管理组件代码看它未导入/写入注册 token 或登录 action。

### 11. 自动化、独立运行与成熟度判断

- `frontend/tests/registration-applications-api.test.ts:9-24`：2 项，覆盖声明筛选/详情路径、approve/reject 正例 body。
- `frontend/tests/admin-workspaces.test.ts:129-181`：3 项相关，覆盖基础筛选、super_admin 只读、company_admin 表单、首次 loading/empty/通用错误，以及“首次 GET 409→手动 retry→终态”；不覆盖实际审核请求与本任务关键竞态。
- `frontend/tests/router-auth.test.ts:114-128,163-169,194-209,267-276`：通用 trainer 禁 admin、80 页装配、ADM 页面非 Placeholder、company_admin ADM15 导航；无 ADM14/15 五角色矩阵。
- `frontend/tests/student-registration-flow.test.ts:143-176`：公开 G04 token/终态矩阵；`public-auth-pages.test.ts` 另有公开页面基础渲染。没有管理审核→公开结果的同对象跨页测试。
- 本轮独立前端定向命令：`npm.cmd test -- --run tests/registration-applications-api.test.ts tests/admin-workspaces.test.ts tests/router-auth.test.ts tests/student-registration-flow.test.ts tests/public-auth-pages.test.ts`，结果 **5 files / 58 tests passed**。日志只有既有的精简 mount RouterView warning，无断言失败。
- 尝试独立运行后端 `backend/tests/test_v2_registration_api.py`：全局无 `python`；工作区依赖 Python 无 pytest；项目 `.venv` 的 launcher 仍绑定已不存在的 `C:\Users\82759\AppData\Local\Programs\Python\Python312\python.exe`，故本轮未启动后端测试。后端测试源码本身在 `:131-269` 提供上述事实证据；这是一项本地测试运行环境遗留，不是产品逻辑失败。
- 当前 registry/docs 将 ADM14/ADM15 标为 LIVE（`pageRegistry.ts:42-43`；`docs/frontend/page-component-map.md:12-13,61-62`；`interaction-flows.md:145-153`），本轮按要求未改成熟度。以本任务 11 条严格流程验收，当前实现应判 **PARTIAL / changes required**：真实 CRUD 路径、范围、基本终态和 G04 后端一致性成立，但筛选 latest-wins/后台刷新、完整函数校验、可见 trainer 选择、审核级互斥、动作 409 自动收敛、安全错误、dirty 和相应自动化仍未闭环。

## 总控第一次审查整改交接（2026-08-26）

本次修改严格限制在 F-ADMIN-03。ADM14/ADM15 在 `frontend/src/router/pageRegistry.ts:42-43` 继续保持 LIVE；未修改已封存的 G03/G04 业务实现、`docs/domain/**` 或其他功能成熟度，未进入 F-ADMIN-04。

### 9 项整改结果

1. **ADM14 列表状态与筛选合同**：`AdminRegistrationWorkspace.vue:34,69-75,95-98,154-156` 增加 list request generation/latest-wins、保留旧内容的后台 refreshing、显式清筛选和初始/筛选 empty 区分；网络请求仍只由 `RegistrationApplicationFilters` 生成 q/status/home_store_id，不增加分页、排序或 scope。`registration-applications-api.test.ts:11-19` 新增 page/company_id 类型负例。
2. **可见训练师选择**：详情仅在当前 actor 为 company_admin/store_manager 且服务端申请仍为 pending 时调用 `usersApi.getList({role:'trainer'})`，再按响应 status 过滤 active（workspace `:77-93`）。ADM15 使用受控 select，空值为“不指定”，不再接受自由编号；super_admin 和终态不加载 trainers（`:161`）。公司/门店范围完全由 users API 的 JWT 结果决定。
3. **批准函数校验与精确 body**：`validateApproval()`（workspace `:99-108`）硬校验五种卡型、真实 ISO 日期、起止顺序、非负整数余额、周期卡余额为 0，以及 trainer 必须来自当前 active 可见列表。`approve()`（`:120-129`）只提交 kind、starts、expires、balance 和可选 trainer；空 trainer 完全省略，不发送任何额外字段。
4. **拒绝与申请级决定锁**：`reject()`（workspace `:131-140`）只提交 trim 后非空 reason。approve/reject 共享 `decisionLocked`，在打开确认框前同步加锁，函数入口和两个按钮共同拒绝同动作/相反动作并发；取消确认通过 finally 释放，且请求前不修改 application（`:18,27,120-140,161`）。
5. **成功、失败与不可逆终态**：两种动作只在完整请求 resolve 后消费服务端 response 并进入 approved/rejected 只读终态；普通失败保留合法输入，不显示账号、档案、权益或拒绝的部分成功。super_admin/pending 与所有终态仍只读，无再次审核、恢复或编辑动作（workspace `:158-162`）。
6. **`registration_already_reviewed` 收敛**：`handleDecisionError/reconcileReviewed`（workspace `:110-118`）识别稳定 code 后自动 GET detail；只有重读完整成功才替换页面、解除 `syncRequired` 并提示已同步。重读失败保留原申请和输入、显示安全重试并持续禁用两个决定，直至手工刷新成功。detail 也使用独立 generation，重复刷新不会由旧响应覆盖新事实（`:77-93`）。其他 404 安全返回；其他已知/未知 409 使用安全业务文案或通用冲突文案。
7. **字段与错误安全**：workspace `:40-67` 只从 400 details.field/details.fields 回填 membership_kind、starts/expires、balance、primary_trainer_id、reason 白名单；稳定映射 account_already_exists/company_not_operational/home_store_not_operational。未知 code/message/detail、tracking token、密码哈希不会进入 DOM；401 保留全局登录链，403/404/network/5xx 使用固定中文文案。
8. **dirty 生命周期**：审核表单以 approval+reason 独立 snapshot 建立 baseline；失败保留 dirty，成功或确认到终态更新 baseline/允许离开。`beforeunload` 与真实 RouterView `onBeforeRouteLeave` 位于 workspace `:36-39,141-145`，未保存离开需要确认。
9. **专项自动化**：新增 `frontend/tests/registration-review-flow.test.ts` 12 项（`:69-217`），覆盖 ADM14 latest-wins/清空/后台刷新、JWT trainer、完整校验/精确 body/可选省略、确认前同反动作互斥与取消、409 重读成败锁定、字段/冲突/技术信息、dirty、五角色路由，以及 approve/reject 两种管理终态与 G04 同状态/拒绝原因且 auth 不受污染。既有 admin 测试改为断言安全错误而非动态后端 message（`admin-workspaces.test.ts:129-181`）。

### 修改文件

- `frontend/src/components/admin/AdminRegistrationWorkspace.vue`
- `frontend/tests/registration-review-flow.test.ts`
- `frontend/tests/registration-applications-api.test.ts`
- `frontend/tests/admin-workspaces.test.ts`

### 验证结果

- 定向：`registration-review-flow`、`registration-applications-api`、`admin-workspaces`、`router-auth`、`student-registration-flow`，**5 files / 66 tests passed**。
- 全量：**33 files / 320 tests passed**。
- `npm.cmd run typecheck`：passed。
- `npm.cmd run build`：passed；Vite 6.4.3，**657 modules transformed**。
- 测试日志仍有既有的直接 mount `onBeforeRouteLeave` 警告；专项 dirty 用真实 RouterView 验证，断言、类型检查和生产构建均不受影响。

### 成熟度与遗留

- ADM14/ADM15 保持 LIVE，G03/G04 实现未改。当前无已知 F-ADMIN-03 功能阻断，等待总控独立复验。
- 后端仍是 JWT 数据范围、审核原子事务和不可逆终态的最终裁决者；前端未增加公司/门店 scope 参数或任何不存在的审核能力。

## 总控第二次审查

结论：**仍需两项定向修正**，其余整改认可。

1. `registration_already_reviewed` 后不能以“GET 成功”作为解锁条件；只有重读结果明确为 `approved` 或 `rejected` 才能清除 `syncRequired` 并提示已同步。若异常重读仍返回 pending，必须继续锁住两种决定、保留输入并提示尚未确认终态；后续手工刷新同样仅在终态时解锁。新增“409→GET 200 pending”防御回归。
2. ADM14 的 `home_store_id` 不得要求用户手填内部门店编号。列表加载 JWT 范围内完整 stores 响应，以门店名称下拉构造同一个 `home_store_id` 参数；不增加公司/scope query。门店参考数据失败时保留申请列表与其他筛选，并给安全重试，不泄漏内部 ID。补三管理角色范围化门店筛选和空选择请求断言。

完成后重跑注册审核定向、全量、typecheck、build并回写；继续保持 ADM14/15 LIVE，不进入下一功能。

## 总控第二次审查整改交接（2026-08-26）

本轮只修复总控退回的两项，未改变 ADM14/ADM15 的 LIVE 成熟度，未修改 G03/G04、`docs/domain/**`，也未进入 F-ADMIN-04。

### 两项整改结果

1. **终态确认后才解锁**：`frontend/src/components/admin/AdminRegistrationWorkspace.vue:91-120,132-138` 将详情重读结果显式归类为终态或 pending。`registration_already_reviewed` 后，只有 GET 返回 `approved`/`rejected` 才清除 `syncRequired` 并提示“审核状态已同步”；GET 200 但仍为 `pending` 时继续锁定 approve/reject、保留原输入并显示“审核终态尚未确认”。手工刷新复用同一判断，不会因一次成功响应但未出现终态而虚假解锁。`frontend/tests/registration-review-flow.test.ts:193` 覆盖 409→GET pending、手工刷新仍 pending、动作继续被阻止，以及随后 GET rejected 才解锁并提示同步。
2. **门店名称范围筛选**：`frontend/src/components/admin/AdminRegistrationWorkspace.vue:19,78-89,112,174-186` 使用无参数 `storesApi.getList()` 读取当前 JWT 范围内的完整门店响应，并用门店名称下拉构造原有 `home_store_id`；空选择不发送该参数，未增加 company/scope 查询。门店参考数据具有独立 loading/error/retry，失败不会清空申请列表或 q/status 等筛选。`frontend/tests/registration-review-flow.test.ts:90-117` 覆盖 super_admin、company_admin、store_manager 三类角色、完整响应名称、空选择、精确请求参数及参考数据失败后安全重试；`frontend/tests/admin-workspaces.test.ts` 同步改为通过门店下拉操作。

### 修改文件

- `frontend/src/components/admin/AdminRegistrationWorkspace.vue`
- `frontend/tests/registration-review-flow.test.ts`
- `frontend/tests/admin-workspaces.test.ts`

### 最终验证

- 定向：`registration-review-flow`、`registration-applications-api`、`admin-workspaces`、`router-auth`、`student-registration-flow`，**5 files / 71 tests passed**。
- 全量：**33 files / 325 tests passed**。
- `npm.cmd run typecheck`：passed。
- `npm.cmd run build`：passed；Vite 6.4.3，**657 modules transformed**。
- 仅保留既有的 Vue Router 直接 mount 测试 warning，无断言失败、类型错误或构建错误。

### 遗留与交接

- 本轮两项退回问题均已闭环，当前无已知 F-ADMIN-03 功能阻断，等待总控独立复验。
- ADM14/ADM15 继续为 LIVE；门店和训练师范围仍由后端 JWT 授权响应裁决，前端未添加范围参数或新业务能力。

## 总控最终审查

结论：**通过**。总控独立复核列表 latest-wins、JWT 门店/训练师参考数据、批准/拒绝精确 body与完整校验、确认前申请级互斥、终态只读、`registration_already_reviewed` 重读成功/失败/pending 防御、字段与技术信息隔离、dirty 及 G04 同终态合同，未发现剩余阻断。

独立验证：定向 `registration-review-flow`、`registration-applications-api`、`admin-workspaces`、`router-auth`、`student-registration-flow` 为 **5 files / 71 tests passed**；全量 **33 files / 325 tests passed**；`npm run typecheck` 通过；production build 通过（Vite 6.4.3，**657 modules transformed**）。后端专项本轮仍受已记录的本机 Python 启动器缺失影响，未将环境问题计为产品失败；前端合同与后端测试源码事实一致。

ADM14/ADM15 保持 `LIVE-V2` 并封存；可以按顺序进入 F-ADMIN-04。
