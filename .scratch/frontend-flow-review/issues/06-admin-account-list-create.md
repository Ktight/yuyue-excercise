# 06 账号列表与创建

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 流程：`F-ADMIN-02`
- 页面：ADM11 账号列表、ADM12 目标态详情、ADM13 创建页
- API：`GET/POST /api/users/`；当前无账号详情、编辑、停用或恢复端点
- 当前基线：F-ADMIN-02 为 `LIVE-V2`；ADM12 仍 `TARGET-V2`，ADM13 仅创建部分 LIVE

## 权威输入

- `CONTEXT.md`
- `docs/frontend/phase-2-5-backend-contract.md`
- `docs/frontend/page-component-map.md`
- `.scratch/mobile-ui-definition/pages.md`
- `.scratch/mobile-ui-definition/interaction-flows.md` 的 `F-ADMIN-02`
- `.scratch/mobile-ui-definition/interaction-map.md`
- `openapi/backend-v2.json`
- `docs/domain/**` 只读，不得修改
- 两份附加 HTML 仅分别作为视觉参考和历史参考，不覆盖当前合同

## 必须成立的流程

1. ADM11 只调用 `GET /api/users/`，查询参数白名单仅 `q`、`role`；不显示或发送分页、排序、状态、公司、门店等未支持筛选。清空筛选后不残留旧参数，旧请求不得覆盖新结果。
2. 列表范围完全由 JWT 推导：super_admin 平台、company_admin 本公司、store_manager 主门店；页面持续显示当前范围，不提供客户端 scope 覆盖器，不泄漏越权对象。
3. ADM13 只做创建；角色为单一 V2 枚举且选项受创建者权限限制。无详情/编辑/停用/恢复端点的 ADM12 和相关动作必须隐藏或明确“暂未开放”，不得发假请求或制造假成功。
4. super_admin 创建自身平台账号时 company_id、primary_store_id 均为空；创建任一租户角色时必须从可见公司显式选择 `company_id`，不可从当前页面上下文暗中猜测（F-ADMIN-01 受约束公司管理员入口除外）。
5. company_admin 和 store_manager 的 company 范围由 JWT 推导，前端不得显示可编辑公司选择器或发送 company_id 覆盖。store_manager 只能创建合同允许的本门店角色，主门店不得越权覆盖。
6. 角色字段矩阵严格成立：company_admin 有公司且无主门店；store_manager 有公司且必须同公司主门店；trainer 有公司且主门店可空；student 有公司和同公司主门店；super_admin 无公司/门店。切换角色必须清除不再合法的隐藏值。
7. student 创建还必须精确提交初始权益字段并由后端原子创建账号、学员档案、权益和新建审计；失败不得显示账号或权益局部成功。非 student 请求不得携带学生权益字段。
8. 手机号、姓名、密码、角色、公司、门店及 student 权益做函数级本地校验；HTTP 400 白名单字段错误定位对应字段。提交函数级防重，失败保留输入，成功使用响应并回列表/安全 return path。
9. 409 手机号/角色/范围等业务冲突显示安全、可操作原因；未知后端 code/message 不进入 DOM。401 走全局会话，403/404 不暴露他租户，network/5xx 可重试且不制造成功。
10. 列表/创建覆盖首次 loading、后台刷新、初始 empty、筛选 empty、错误重试和脏表单离开保护；用户界面不显示 API/HTTP/V1/V2/OpenAPI、内部页面 ID、枚举或技术码。
11. 自动化覆盖精确 GET params/POST body、三管理角色范围和选项、五种目标角色矩阵、角色切换清值、student 原子请求、F-ADMIN-01 受约束入口兼容、无详情/编辑假接口、防重、字段/409/网络错误、请求竞态和 dirty 守卫。

## 待前端只读交接

- ADM11–ADM13 真实路由、角色范围、列表筛选和创建完成后的导航。
- users API 精确类型、参数与创建体；五角色分支实际如何构造。
- student 账号/档案/权益原子创建的前端请求和失败表达。
- ADM12/编辑/停用/恢复当前 UI 边界。
- loading/empty/错误/防重/竞态/dirty、安全文案与现有测试缺口。

## 审查结论

等待前端只读现状交接；未经总控确认不得修改代码或进入 F-ADMIN-03。

总控第一次审查：**不通过，授权只整改 F-ADMIN-02**。保持 ADM11=`LIVE`、ADM12=`TARGET`、ADM13=`PARTIAL` 的现有准确边界，不进入 F-ADMIN-03；整改要求：

1. 将 `usersApi.getList` 参数收紧为只允许可选 `q/role` 的显式类型；列表增加明确清空/刷新，空参数不残留。用请求代次阻止旧响应覆盖新筛选，并区分首次 loading、保留旧内容的后台刷新、初始 empty 与筛选 empty。
2. 完成三种创建者权限下的目标角色选项：super_admin 可创建 super_admin 及四类租户角色；company_admin 仅本公司合法角色；store_manager 仅主门店 trainer/student。F-ADMIN-01 受约束入口继续只锁 company_admin，不改变通用 ADM13。
3. 在构造请求前执行完整函数级字段矩阵：super_admin 目标不发送 company_id/primary_store_id；super_admin 创建租户账号必须显式公司；company_admin/store_manager 不发送 company_id；company_admin 无主门店；store_manager/student 必须合法主门店；trainer 主门店可空。切换目标角色/公司时主动清除所有不再合法的隐藏值。
4. student 初始权益增加函数级校验：合法卡种、起止日期顺序、余额非负整数及卡种对应余额语义；监听 `membership_kind` 本身，在周期卡切换时清零余额。四个权益字段只进入 student 的同一 POST；失败只表达整个创建未完成，不出现部分成功。
5. 手机号、姓名、密码、角色、公司、门店和权益统一硬校验；400 `details.fields` 仅按字段白名单回填。已知 409 code 映射为安全可操作中文，未知后端 code/message/detail 不进入 DOM；401 继续全局处理，403/404/network/5xx 使用安全状态。
6. 创建成功消费返回账号事实后再导航列表或严格验证的 F-ADMIN-01 return path；函数入口和按钮双层防重。创建失败保留所有合法输入；敏感密码不得写 storage/log，成功离开时从内存表单清除。
7. 通用 ADM13 增加 dirty baseline、真实 RouterView 离开确认和 beforeunload；保存成功更新/解除 baseline。`/admin/users/:id/edit` 明确未开放时不加载 companies/stores，也不触发创建、详情或写请求。
8. ADM11 持续显示 JWT 数据范围；不增加公司/门店 scope 控件。ADM12 与账号编辑/停用/恢复继续无假动作、无假成功和无不存在的 API。
9. 新增专项自动化：q/role/空筛选和类型负例、旧请求竞态/后台刷新、三创建者选项、五目标角色精确请求体、切换清值、student 权益与原子失败、受约束 state 兼容、blocked editor 零请求、函数防重、字段/409/网络安全、dirty/beforeunload，以及用户 DOM 技术词隔离。完成后回写定向、全量、typecheck、build 精确结果。

## Comments

- 2026-08-26：F-ADMIN-01 总控最终复验通过，开始 F-ADMIN-02；已记录 11 条当前合同验收边界。
- 2026-08-26：总控第一次审查不通过，授权按 9 项边界定向整改 F-ADMIN-02；成熟度保持 ADM11 LIVE、ADM12 TARGET、ADM13 PARTIAL，禁止进入下一功能。

## 前端只读现状交接（2026-08-26）

本轮只读取当前代码、OpenAPI、领域基线与测试并运行定向回归；未修改业务代码、测试、页面成熟度或 `docs/domain/**`，未进入 F-ADMIN-03。

### 1. ADM11–ADM13 路由、入口和三管理角色范围

- `frontend/src/router/pageRegistry.ts:39-41`：ADM11=`/admin/users`、`live`；ADM12=`/admin/users/:id`、`target`；ADM13=`/admin/users/:id?/edit`、`partial`。三者 roles 均为 `managers`，即 super_admin/company_admin/store_manager。
- `frontend/src/router/index.ts:65-67,136-220` 将三页装配到 `AdminLayout`，统一守卫恢复会话、校验 admin 区域和 roles。对象范围未由 URL 参数在前端扩大，最终由后端 JWT 范围化。
- `frontend/src/layouts/AdminLayout.vue:21` 对三类管理员持续提供“用户管理”入口；`router/index.ts:16` 还把 company_admin/store_manager 登录落点设为 `/admin/users`。Layout 的范围文案分别为平台/本公司/所属门店（`AdminLayout.vue:62,73`）。
- `frontend/src/views/admin/AdminPageRenderer.vue:20,36,50`：ADM11 和 ADM13 使用 `AdminAccountsWorkspace`；ADM12 使用 `AdminTargetWorkspace`。ADM11 的“新建账号”进入 `/admin/users/edit`（`AdminAccountsWorkspace.vue:33`）。列表行不是链接，因此 ADM12 没有当前可发现入口，只能直接访问 URL。
- 权威后端范围在 `backend/interfaces/api/v2/account_views.py:38-56`：super_admin 平台全部；company_admin 仅 `company_id=actor.company_id`；store_manager 同时固定 company 和 `primary_store_id=actor.primary_store_id`。训练师/学员 GET 被拒绝。前端没有公司/门店 scope 覆盖器。

### 2. GET users 的真实参数、清筛选和竞态

- `frontend/src/api/modules/auth.ts:54-56` 的 `usersApi.getList(params?: Record<string,string>)` 调用 `GET users/`，实际基础路径由 client 固定为 `/api/`。OpenAPI `/api/users/` GET 只声明 `q`、`role`；后端也会拒绝其他 query（`account_views.py:27-43`）。
- Workspace 当前实际只从 `{q,role}` 中删除空字符串后传给 getList（`AdminAccountsWorkspace.vue:26`），没有发送分页、排序、status、company 或 store。手工把两个控件都清空再提交会传 `{}`，所以不会保留上一次 params；但页面没有“清空筛选”按钮，也没有对应自动加载动作。
- API 类型过宽，任何字符串 query 都能通过 TypeScript；没有从类型层限制为 `q/role`。
- `load()` 没有请求代次或单飞。两个筛选请求并发时，较旧请求可以在较晚返回后覆盖新结果。每次查询都把 `loading=true`，会移除旧表格；没有保留内容的后台刷新、独立 refreshing 状态或刷新按钮。
- 首次空与筛选空共用 `EmptyState`，标题“暂无账号”、说明“当前数据范围和筛选下没有结果”（`:33`）；可理解但无法区分初始无数据与筛选无匹配。

### 3. POST users 五角色请求体与创建者选项

- `frontend/src/api/modules/auth.ts:17-29,57-59` 的 `UserCreate` 允许五角色、company/store、status 和学员权益，`POST users/` 返回 `AuthenticatedUser`。OpenAPI `V2UserCreateRequest` 必填 mobile/password/name/role，company/store 和学员权益为条件字段，`additionalProperties=false`。
- `AdminAccountsWorkspace.vue:22` 当前角色选项：
  - super_admin 创建者：company_admin/store_manager/trainer/student，**缺少 super_admin**；
  - company_admin：store_manager/trainer/student；
  - store_manager：trainer/student；
  - F-ADMIN-01 受约束入口：仅 company_admin。
- 通用 super_admin 分支在 `create():27` 对所有目标角色都强制 `company_id`，且 `roleOptions` 不含 super_admin；因此当前 UI 无法创建“company_id/primary_store_id 均为空”的平台 super_admin，未达到五种目标角色矩阵。
- company_admin/store_manager 不展示公司选择器（模板 `:34`），也不发送 company_id；`account_views.py:73-75` 从 JWT 注入 actor company，不能由前端覆盖，符合合同。
- store_manager 只能看到后端范围化 `storesApi.getList()` 返回的主门店；student/store_manager 目标角色由 `storeRequired` 要求主门店。company_admin 可在本公司门店中选；super_admin 选择公司后，`visibleStores` 按 company_id 客户端过滤，company watcher 会清除不属于新公司的 store（组件 `:23-24`）。
- payload 基础字段固定为 mobile/password/name/role/status=active。super_admin 分支添加 Number(company_id)；除 company_admin 外都会发送 `primary_store_id`（未选时 null）；student 追加四个权益字段（`:27`）。创建成功只等待 promise、toast 并导航，没有消费/展示返回账号事实。
- 函数没有针对手机号、姓名、密码、角色、company/store 做硬校验，主要依赖 HTML required/minlength/select。直接调用 `create()` 可绕过原生约束并发送空值或 `NaN`。

### 4. 五角色字段矩阵与切换清值

| 目标角色 | 当前前端行为 | 结论 |
|---|---|---|
| super_admin | 不在任何 roleOptions；通用超管创建还无条件要求公司 | 不成立 |
| company_admin | 超管可创建；显式公司，role watcher 清 primary_store；受约束入口锁公司 | 基本成立 |
| store_manager | 超管显式公司、公司管理员由 JWT 注入公司；主门店 required | 基本成立，只有 HTML 级校验 |
| trainer | 公司必需由超管选择或 JWT 注入；主门店可空 | 基本成立 |
| student | 公司和主门店按上述来源；追加完整初始权益 | 请求形状基本成立，本地校验不完整 |

- role watcher 只在切到 company_admin 时清主门店；从 student 切到非 student 后，权益值仍留在内存，但 `create()` 不会把权益字段放进非 student payload，因此网络请求不会污染。
- 周期卡余额清零逻辑写在 role watcher 内，却读取 `membership_kind`；用户在保持 student 角色时从 count/stored_value 切换到 month/quarter/year不会触发该 watcher，可能发送非零余额并由后端 400 拒绝。
- store_manager→trainer 保留主门店属于合法可选值；任意租户角色→company_admin 会清主门店。super_admin 目标分支不存在，因此没有租户字段清空逻辑。

### 5. student 初始权益和原子失败表达

- student POST 会在同一个 `/api/users/` 请求中提交 `membership_kind`、`membership_starts_on`、`membership_expires_on`、`membership_balance`（组件 `:27`），非 student 请求不包含四字段。
- 后端 `create_v2_account()` 带 `@transaction.atomic`（`backend/application/commands/accounts.py:46`）；student 分支在同一事务创建 UserAccount、StudentProfile、MembershipEntitlement、CREATE 类型权益审计（`:160-187`），任一异常整体回滚。
- 前端只在 POST resolve 后显示“账号已创建”并导航；reject 时只设置 error feedback，没有账号或权益“部分成功”文案，因此没有伪造局部成功。
- 本地仅有 date input required、balance min=0；没有函数级日期完整性/先后顺序、整数、卡种与余额规则校验，也没有专门的“账号与初始权益原子失败，未创建任何对象”说明。失败由通用错误块呈现。

### 6. F-ADMIN-01 受约束 ADM13 与通用 ADM13 兼容

- `AdminOrganizationWorkspace.vue:33,103` 只对 disabled 公司生成 `/admin/users/edit` history state：`organizationSetup=true`、目标 companyId、精确 `/admin/organizations/{id}` returnTo。
- `AdminAccountsWorkspace.vue:18-22` 只接受字符串纯数字 companyId、完全相等的本地 return path，并要求当前 actor 为 super_admin；满足后锁 role=company_admin、company_id=目标公司、primary_store 为空。创建函数再次硬检查锁定值（`:27`），成功回安全 return path。
- 无有效 state 的通用 ADM13 保持普通角色/公司选择。`organization-lifecycle-flow.test.ts:66-93` 已覆盖受约束链和无 state 通用表单不锁定。
- 已知局限：state 来自 history 而非持久上下文，刷新/新标签页会失去受约束模式并退回通用创建；不过不会暗中沿用 companyId 或不安全 return path。

### 7. ADM12、编辑、停用、恢复的真实边界

- ADM12 是 `AdminTargetWorkspace.vue:16-19` 的专属只读目标态骨架，字段均为“—”，底部明确“暂未开放”，只有返回账号列表；不调用 users 详情 API，也没有编辑/停用/恢复按钮。
- `/admin/users/:id/edit` 仍路由到 ADM13。`existingId` 存在时显示“账号编辑暂未开放”，创建函数入口直接 return（组件 `:16,27,34`），没有 PATCH/DELETE 或伪成功。
- 但 editor 的 `load()` 在判断 existingId 之前仍会 GET companies/stores 参考数据（`:26`）；这些不是账号详情/编辑假接口，却是 blocked 页面不必要请求。
- ADM11 列表没有详情、编辑、停用或恢复动作，只有新建入口。当前 `usersApi` 也只有 GET collection/POST collection。

### 8. loading、错误、防重、dirty 与技术信息

- 有首次 `LoadingSpinner`、通用 retry/back notice、列表 empty 和创建按钮 submitting disabled。`create()` 开头有 `submitting` 硬短路，因此单次挂载内可防重复 POST（`:27,34`）；现有测试未证明并发只发一次。
- 没有后台刷新或请求代次；没有 dirty baseline、`onBeforeRouteLeave` 或 `beforeunload`，创建页离开会直接丢失输入。
- 创建失败 reactive form 会保留；成功跳 `/admin/users` 或安全 return path。但成功响应没有写入局部/列表状态，返回列表后依赖重新挂载 GET。
- 400 不解析 `details.fields`，没有字段级白名单定位。409 没有 account_mobile_conflict 等安全业务映射。
- `frontend/src/components/admin/httpFeedback.ts:9-31` 会把任意 `error.message` 或 `detail` 原样显示到 400/401/403/404/409/5xx；动态技术字符串可能进入 DOM。network 文案安全；401 的最终跳登录依赖全局 API client，而非本组件。
- 静态页面用中文 role/card labels，不显示 API/HTTP/V1/V2/OpenAPI；但当前动态错误没有技术词隔离测试。

### 9. 11 条流程逐项判断

| # | 结果 | 当前证据或缺口 |
|---|---|---|
| 1 | 部分成立 | 实际只传 q/role，手工清空可得到 `{}`；API 类型过宽，无清空按钮、后台刷新和竞态保护。 |
| 2 | 基本成立 | JWT 后端范围正确，Layout 显示范围且无 scope 覆盖器；前端没有对象二次扩权。 |
| 3 | 部分成立 | ADM13 只创建、ADM12/编辑明确未开放且无假账号写请求；超管角色选项缺 super_admin。 |
| 4 | 不成立 | 通用 super_admin 创建器不能创建平台 super_admin，并对所有可选角色强制公司。租户角色显式公司成立。 |
| 5 | 基本成立 | company/store manager 不显示或发送 company override；store manager 只可选 trainer/student，门店来自后端主门店范围。函数级校验不足。 |
| 6 | 部分成立 | 四类租户角色大体符合；super_admin 目标缺失，隐藏值清理不完整，周期卡余额 watcher 错位。 |
| 7 | 基本成立 | student 四权益字段同一 POST，后端事务原子，非 student 不发送；本地权益校验和原子失败说明不足。 |
| 8 | 不成立 | 仅 super company 和 organization state 有函数校验；缺其余字段硬校验、字段错误映射、响应消费和 dirty。提交单飞有实现但无并发测试。 |
| 9 | 不成立 | 网络失败安全且失败不成功；400/403/404/409/5xx 可能直显未知后端 message，无稳定冲突映射。 |
| 10 | 不成立 | 有首次 loading/empty/重试；无后台刷新、明确清筛选、筛选空区分、竞态和脏表单保护。 |
| 11 | 不成立 | 现有测试没有五角色 body、三创建者矩阵、切换清值、student 原子失败、错误矩阵、竞态和 dirty 回归。 |

### 10. 现有自动化与独立结果

- `frontend/tests/user-api.test.ts:5-16` 仅 1 项：证明 `GET users/` 可传 `{role:'trainer'}`，以及 POST 会包含 trainer role；没有 q、空参数、类型白名单或精确五角色 body。
- `frontend/tests/organization-lifecycle-flow.test.ts:66-93` 有 2 项相关覆盖：F-ADMIN-01 锁定 company_admin/目标公司/安全返回，以及无 verified state 时通用表单不锁定。没有验证通用 ADM13 的角色权限和字段矩阵。
- `frontend/tests/admin-workspaces.test.ts:58-127` 证明 40 页库存、ADM12 专属 target 结构、ADM13 partial 用户文案及静态技术词扫描；没有挂载账号列表/创建真实交互。
- `frontend/tests/router-auth.test.ts:160-208` 证明页面注册、角色 meta 存在、页面非 Placeholder 等通用装配事实；没有 ADM11–ADM13 三角色 allow/deny 和创建范围矩阵。
- 本轮独立执行 `npm test -- --run tests/user-api.test.ts tests/admin-workspaces.test.ts tests/organization-lifecycle-flow.test.ts tests/router-auth.test.ts`：**4 files / 44 tests passed**。这些绿色断言不覆盖上述关键缺口。

### 11. 成熟度结论

- 当前 registry/docs 的事实一致：ADM11=`LIVE-V2`，ADM12=`TARGET-V2`，ADM13=`PARTIAL-LIVE-V2`（创建 LIVE，编辑/停用/恢复 TARGET）。本轮未修改任何成熟度。
- 以本任务 11 条完整流程验收，当前 F-ADMIN-02 应判为 **PARTIAL / changes required**：真实 GET/POST 和后端范围/原子事务已接通，但平台 super_admin 创建缺失，通用创建字段矩阵和校验不完整，列表竞态/后台刷新、字段与冲突安全映射、dirty 和专项自动化均未达到冻结闭环。
- 等待总控审查；未经授权不整改、不进入 F-ADMIN-03。

## 总控第一次审查整改交接（2026-08-26）

本次修改严格限制在 `F-ADMIN-02`。ADM11 保持 `LIVE`、ADM12 保持 `TARGET`、ADM13 保持 `PARTIAL`；未进入 F-ADMIN-03，未修改 `docs/domain/**`。

### 9 项整改结果

1. **users GET 合同与列表状态**：`frontend/src/api/modules/auth.ts:36-40,67-68` 新增显式 `UsersListParams`，仅允许 `q?: string` 和 `role?: UserRole`；默认请求为 `{}`，类型负例阻止 status/company/store 等 query。`AdminAccountsWorkspace.vue:66-92` 增加 active filters、清空、刷新、首次 loading/后台 refreshing、请求代次和 latest-wins；旧请求不能覆盖新筛选，后台刷新保留原表格，初始 empty 与筛选 empty 使用不同文案。
2. **三创建者权限选项**：`roleOptions`（workspace `:25`）精确为 super_admin→五角色，company_admin→store_manager/trainer/student，store_manager→trainer/student；F-ADMIN-01 verified state 继续只锁 company_admin。store_manager 主门店从 JWT 初始化并在 UI 禁用覆盖。
3. **五角色请求矩阵**：`validate()` 与 `payload()`（workspace `:96-132`）共同执行函数级边界。目标 super_admin 不发送 company/store；超管创建四类租户角色显式 company；租户创建者不发送 company；company_admin 不发送 store；store_manager/student 必须可见且合法 store；trainer store 可 null。角色、公司切换会清非法 store，离开 student 会清隐藏权益，切到平台 super_admin 会清全部租户与权益字段。
4. **student 权益与原子失败**：函数硬校验卡种、真实 ISO 日期、日期顺序、非负整数余额及周期卡余额为 0；直接监听 `membership_kind`，切到 month/quarter/year 即清零。四个权益字段只进入 student 的单次 POST；失败明确“账号、学员档案和初始权益均未创建”，不出现部分成功。
5. **字段与安全错误**：mobile/name/password/role/company/store/权益均在函数入口验证。400 只读取 `error.details.fields` 白名单并回填对应控件；409 仅映射 `account_mobile_conflict`、`company_not_operational` 等已知安全文案，未知 code/message/detail 不进 DOM。列表和创建分别使用符合上下文的 400/403/404/409/network/5xx 安全文案，401 保持全局会话处理。
6. **创建结果、防重与密码**：`create()`（workspace `:134-145`）入口以 `submitting || existingId` 硬短路，按钮同步 disabled；成功消费返回账号 name 后才提示并导航列表或严格验证的 F-ADMIN-01 return path。成功前清除内存密码并解除 dirty；失败保留合法输入且不写 storage/log。
7. **dirty 与 blocked editor**：通用创建页以完整内存表单 snapshot 建立 baseline，接入真实 RouterView `onBeforeRouteLeave` 和 `beforeunload`（workspace `:51-53,147-150`）。保存成功更新 baseline。`/admin/users/:id/edit` 在 `load()` 首行识别并返回（`:67`），零 companies/stores/users/detail/create/write 请求，只显示未开放说明。
8. **范围与未开放能力**：ADM11 顶部持续显示 JWT 推导的平台/本公司/主门店范围，不提供 company/store scope 控件。ADM12 仍为专属 TARGET 只读骨架；列表仍无详情/编辑/停用/恢复动作，API 模块未添加不存在的详情/PATCH/停用/恢复能力，也没有假成功。
9. **专项自动化**：新增 `frontend/tests/account-list-create-flow.test.ts` 11 项，并扩展 `user-api.test.ts` 类型和空参数断言。覆盖 q/role/空筛选、后台刷新与旧请求竞态、三创建者选项、五目标角色精确 body、租户 override 阻断、角色/公司/card 切换清值、student 原子失败、双层防重、400/409/未知技术词、F-ADMIN-01 state、blocked editor 零请求及 dirty/beforeunload。

### 修改文件

- `frontend/src/api/modules/auth.ts`
- `frontend/src/components/admin/AdminAccountsWorkspace.vue`
- `frontend/tests/user-api.test.ts`
- `frontend/tests/account-list-create-flow.test.ts`

### 验证结果

- 定向：`user-api`、`account-list-create-flow`、`organization-lifecycle-flow`、`admin-workspaces`、`router-auth`，**5 files / 55 tests passed**。
- 全量：**32 files / 307 tests passed**。
- `npm run typecheck`：passed。
- `npm run build`：passed；Vite 6.4.3，657 modules transformed。
- 测试日志仍包含既有的 Vue Router 直接挂载/缺省测试路由 warning；不影响断言、类型检查或生产构建。

### 成熟度与遗留

- `pageRegistry.ts:39-41` 和 `adminPageCatalog.ts:30-32` 已复核，ADM11 LIVE、ADM12 TARGET、ADM13 PARTIAL 均未改变。
- 当前无已知 F-ADMIN-02 功能阻断，等待总控独立复验；后端继续作为 JWT 范围和 student 原子事务的最终裁决者。

## 总控最终审查

结论：**通过**。总控独立检查 users 参数类型、latest-wins 列表、三种创建者选项、五种目标角色精确正/负字段、角色与公司切换清值、student 权益校验和原子失败、F-ADMIN-01 state、blocked editor 零请求、安全错误、密码清理及真实 dirty 守卫，未发现功能阻断或范围扩张。

独立验证：定向 `user-api`、`account-list-create-flow`、`organization-lifecycle-flow`、`admin-workspaces`、`router-auth` 为 **5 files / 55 tests passed**；全量 **32 files / 307 tests passed**；`npm run typecheck` 通过；production build 通过（Vite 6.4.3，**657 modules transformed**）。测试日志中的 Router 警告来自直接 mount 的精简路由，真实 RouterView 离开保护测试已通过。

F-ADMIN-02 保持 ADM11 LIVE、ADM12 TARGET、ADM13 PARTIAL 的准确成熟度并封存；可以按顺序进入 F-ADMIN-03。
