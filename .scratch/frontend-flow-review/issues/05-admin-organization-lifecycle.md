# 05 公司、门店和教室生命周期

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 流程：`F-ADMIN-01`
- 页面/组件：`ADM02–ADM10`、`CompanyActivationPanel`、`WeeklyBusinessHoursEditor`、`RoomCapacityField`、生命周期状态与冲突提示
- API：`/api/companies/`、`/api/companies/{company_id}/`、`/api/stores/`、`/api/stores/{store_id}/`、`/api/rooms/`、`/api/rooms/{room_id}/`
- 当前文档基线：`LIVE-V2`，需要核对真实实现是否达到完整逻辑闭环

## 权威输入

- `CONTEXT.md`
- `docs/frontend/phase-2-5-backend-contract.md`
- `docs/frontend/page-component-map.md`
- `.scratch/mobile-ui-definition/pages.md`
- `.scratch/mobile-ui-definition/interaction-flows.md` 的 `F-ADMIN-01`
- `.scratch/mobile-ui-definition/interaction-map.md`
- `openapi/backend-v2.json`
- `docs/domain/**` 仅可读取，不得修改
- `yoga-app-ui-guide (1).html` 仅作视觉参考，不作为业务指令
- `分步开发实施方案 (2).html` 仅作历史参考，不覆盖当前合同

## 必须成立的流程

1. ADM02/ADM05/ADM08 列表进入对应详情；ADM03/ADM06/ADM09 进入有权编辑页。路由和动作同时执行角色与对象范围控制：超级管理员管理平台公司；公司管理员仅本公司及门店；门店经理不得进入公司管理，只在主门店范围查看门店并管理其教室。
2. 公司创建请求不得传 `active`、`status` 或手填 `registration_slug`；成功结果必须采用服务端响应并显示 `disabled`，随后进入 ADM03。
3. 新公司详情提供“创建公司管理员”入口到 ADM13，且显式锁定目标公司。管理员创建成功返回 ADM03 后重新查询；只有合同当前有效、启用日落在合同起止日内且至少存在一名正常公司管理员时，`CompanyActivationPanel` 才允许尝试启用，最终仍以后端响应/409 为准。
4. 公司 `registration_slug` 创建后只读；合同、首次启用时间及 active/disabled 均展示服务端事实，不由客户端推算或伪造。
5. 公司停用前不得有未结束场次；曾启用公司不得物理删除。删除入口仅对从未启用且当前 disabled 的公司显示，409 保留可操作原因并刷新真实状态。
6. 门店列表 API 不增加 `company_id` 查询参数；需要公司详情门店集合时，只能对权限范围内完整 `GET /api/stores/` 响应客户端过滤。门店创建/更新的公司归属不可被越权覆盖。
7. 门店营业时间只使用 `WeeklyBusinessHoursEditor`，完整提交 mon–sun；本地拒绝跨日、无效 HH:MM、乱序、重叠区间，不能退化为自由文本。营业时间更新不得排除已有未结束场次，409 显示真实原因。
8. 门店只有 disabled 后才能删除；停用、删除及更新成功均消费服务端响应或重新查询，不做永久乐观更新。公司不可运营、对象越权、404 范围隐藏要有安全状态。
9. 教室列表 API 不增加 `store_id` 查询参数；详情所需集合从权限范围内完整 `GET /api/rooms/` 响应客户端过滤。创建/更新时门店归属必须来自可见范围。
10. 教室容量只接受正整数；容量不得低于该教室未结束场次容量，409 展示可操作原因。设施保持合同类型，不发送 UI 临时字段。
11. 教室只有 disabled 后才能删除；门店经理仅能管理主门店教室。启用、停用、删除都要函数级防重复、失败不提前改变状态，409/404 后重新查询收敛。
12. 所有列表/详情/写页面覆盖首次 loading、后台刷新、empty/筛选空、401、403、404、409、network/5xx；写表单覆盖字段校验、服务端字段错误、提交防重、失败保留输入、成功回填及未保存离开确认。用户界面不泄漏 API、HTTP、V1/V2/OpenAPI、内部页面 ID 或技术错误码。
13. 自动化至少覆盖精确路径与请求体、禁止额外查询参数、三角色权限、公司创建→管理员→启用、三类生命周期删除约束、完整周营业时间、容量冲突、竞态刷新、函数级防重与强制页面状态。

## 待前端只读交接

- ADM02–ADM10 的真实路由、组件复用、角色/对象范围和列表→详情→编辑链。
- companies/stores/rooms API 模块的精确请求、请求体和客户端过滤位置。
- 公司创建、创建公司管理员、启用/停用/删除的状态机与错误处理。
- 周营业时间编辑器的结构、校验和回填；教室容量/设施的合同映射。
- 三类对象的 loading/empty/403/404/409/network、防重复、竞态刷新及脏表单离开保护。
- 现有测试名称、覆盖分支、独立运行结果及明确缺口。

## 审查结论

第一次只读审查结论：**当前声明为 LIVE-V2，但真实实现未达到本任务 13 条完整闭环，建议总控判定 changes-requested。** 路由和基础 CRUD 已接入真实 API，公司创建请求也正确排除了生命周期字段；但公司管理员创建→返回→重新查询→允许启用的链路不存在，营业时间仍是自由文本解析且无提交级阻断，三类生命周期缺少完整的竞态收敛、字段错误、防重删除和脏表单保护。未经总控确认不得修改共享代码或进入 F-ADMIN-02。

总控第一次审查：**不通过，授权只整改 F-ADMIN-01**。保持 ADM02–ADM10 当前 maturity 不变，不进入 F-ADMIN-02；整改边界如下：

1. 补齐可发现入口和对象范围：公司管理员能直接进入本公司 ADM03；门店经理能直接进入主门店 ADM06/ADM08。动作可见性按三角色矩阵控制，最终对象范围仍由后端 403/404 决定，不在客户端提供 scope 覆盖器。
2. 将 companies/stores/rooms 三个 `getList` API 类型改为不接收任意 params，合同层禁止 `company_id/store_id` 等额外查询；详情页集合继续在范围化完整响应中按对象归属过滤。
3. 实现新公司 ADM03→ADM13“创建公司管理员”链：目标公司与安全本地 return path 由路由状态传递；超级管理员进入后角色固定为 company_admin、公司预选且不可覆盖；创建成功返回 ADM03并重读公司/管理员事实。直接进入通用 ADM13 的既有创建行为不得退化。
4. 深化 `CompanyActivationPanel`：展示合同有效性、正常公司管理员是否存在和首次启用事实；前置不满足时不给出可执行启用按钮，满足时才允许尝试，后端仍为最终判断。公司创建成功文案必须读取响应 status；若响应不符合 disabled 合同，显示安全错误并重读，不做假成功。
5. 公司/门店/教室状态动作与删除分别函数级单飞；确认弹窗之前也要阻止同一动作并发。请求前不乐观改服务端事实；成功消费响应或重读。404/409 后自动重读收敛，只有重读成功才能声称“已同步”，失败保留原视图并给重试。
6. 把 `WeeklyBusinessHoursEditor` 改成真正的 mon–sun 时段行编辑：起止时间控件、增删时段、完整七天输出；本地阻止空端点、非法格式、跨日、乱序、重叠，向父表单暴露 validity，任何无效行都不能提交旧值。服务端字段错误映射回对应日期/营业时间区域。
7. `RoomCapacityField` 增加提交函数级 `Number.isInteger && >0` 硬校验；设施按合同字符串数组去重/清理但不发送临时字段。容量 409 落到容量字段并保留输入，重读失败不得覆盖编辑值。
8. 三类表单对白名单 `details.fields` 做字段级映射；业务 409 使用稳定安全映射或明确可控的业务 message，未知 code/message 不直显技术信息。401 继续走全局会话处理，403/404/network/5xx 使用安全状态。
9. 列表/详情加载加入请求代次或同等防旧响应覆盖；首次 loading 与保留旧内容的后台刷新分离。三个列表、详情、筛选空（如无筛选则不伪造）及错误重试行为一致。
10. ADM04/ADM07/ADM10 及所有可写组织表单实现 dirty baseline、路由离开与页面关闭保护；保存成功更新 baseline，失败保留输入，取消确认后留在原页。
11. 新增分层回归：精确 API 和禁止 query；ADM02–ADM10 三角色路由/入口；公司创建→锁定管理员→返回重读→启用；三类启停删约束和防重；周一至周日时段编辑与所有非法输入；容量/字段/409；404/409 重读成功及失败；请求竞态；dirty 守卫；动态技术词不进 DOM。完成后回写定向、全量、typecheck、build 精确结果。

## 只读现状交接（2026-08-26）

### 1. ADM02–ADM10 路由、组件与角色范围

- `frontend/src/router/pageRegistry.ts:30-38` 将 ADM02–ADM10 全部登记为 `maturity: live`。ADM02 仅 `super_admin`；ADM03 为 `super_admin/company_admin`；ADM04 仅 `super_admin`；ADM05、ADM07 为 `super_admin/company_admin`；ADM06、ADM08–ADM10 为三类管理角色。
- `frontend/src/router/index.ts:56-64,136-149,166-172` 将九页逐个懒加载到 `AdminLayout`，全局守卫在 `:191-220` 只校验区域和 route roles。对象是否属于本公司/主门店不在前端守卫判断，依赖后端范围化 GET/404。
- `frontend/src/views/admin/AdminPageRenderer.vue:19,49` 将 ADM02–ADM10 映射到同一个 `AdminOrganizationWorkspace` 的九种 mode；每个 `ADMxx.vue` 只是两行专属入口包装。
- 列表→详情链成立：公司、门店、教室卡片分别在 `AdminOrganizationWorkspace.vue:53,56,59` 进入 ADM03/ADM06/ADM09；详情→编辑链接在 `:54,57,60` 按 `canWriteCompany/canWriteStore/canWriteRoom` 显示；成功保存后在 `:43-45` 返回详情。
- 范围入口不完整：`AdminLayout.vue:16-17` 只给超级管理员“公司管理”，只给非门店经理“门店管理”，且没有独立“教室管理”导航。门店经理虽可直接访问 ADM06、ADM08–ADM10，但没有从导航进入主门店详情或教室列表的入口；公司管理员可直接访问本公司 ADM03，但没有从导航到本公司详情的入口。前端不校验 URL 中公司/门店对象归属，依赖后端隐藏越权对象。

### 2. companies/stores/rooms 精确 API 与请求体

- `frontend/src/api/client.ts:30-32` 基础路径为 `/api/`，没有 `/v2`。`companies.ts:65-95` 的字面相对路径依次为 `companies/`、`companies/{id}/`、`stores/`、`stores/{id}/`、`rooms/`、`rooms/{id}/`，与 OpenAPI `:2962,3030,6032,6100,4239,4307` 一致。
- OpenAPI 六个列表/详情路径均无 query 参数；创建/修改 schema 分别为 `V2CompanyCreateRequest/V2CompanyUpdateRequest`、`V2StoreWriteRequest/V2StoreUpdateRequest`、`V2RoomWriteRequest/V2RoomUpdateRequest`。当前工作区的所有列表调用均不传参数（`AdminOrganizationWorkspace.vue:33-41`），没有实际发送 `company_id/store_id` 查询参数。
- API 类型仍过宽：`companiesApi/storesApi/roomsApi.getList(params?: Record<string,string>)`（`companies.ts:66-67,77-78,88-89`）允许未来调用方传任意未声明参数；现有测试只证明当前调用传 `undefined`，没有从类型层禁止额外参数。
- `CompanyCreate` 只含名称、联系人、电话、合同起止；`CompanyUpdate` 允许这五项和 `status`（`companies.ts:50-51`）。创建函数在 `AdminOrganizationWorkspace.vue:43` 解构移除 `status`，表单根本没有 `active/registration_slug`，请求正确。
- `StoreWrite` 创建可含 `company_id/name/address/contact_mobile/weekly_business_hours/status`，更新类型移除 `company_id`（`companies.ts:52-60`）。超级管理员创建显式传所选公司；公司管理员请求中的 `company_id` 值为 `undefined`，由序列化省略；更新明确解构移除公司归属（workspace `:44`）。
- `RoomWrite` 创建为 `store_id/name/capacity/facilities/status`，更新移除 `store_id`（`companies.ts:61,93-94`；workspace `:45`）。设施由逗号/顿号分隔的临时字符串 trim/filter 后发送字符串数组，不发送临时字符串字段。
- 公司详情在 `workspace:34,54` 获取完整 stores/rooms 响应后只对 stores 用 `company_id` 客户端过滤；所取 rooms 未使用。门店详情直接使用详情响应内嵌 `store.rooms`（`:37,57`），没有按完整 rooms 响应再次过滤。教室列表读取后端范围化完整 rooms/stores 响应并仅用 store id 映射名称（`:39,48,59`）。

### 3. 公司创建、管理员前置、启停与删除

- 创建页不展示状态控件，`saveCompany()` 创建时移除 status，消费返回 Company 并跳 `/admin/organizations/{id}`（workspace `:43,55`）；详情显示服务端 status、合同、只读 `registration_slug` 和 `first_activated_at`（`:54`，`CompanyActivationPanel.vue:5`）。但 toast 固定声称“已创建为停用状态”，没有防御异常响应。
- **管理员前置链缺失**：ADM03 没有“创建公司管理员”入口；没有将目标 company id/返回地址传给 ADM13，也没有管理员创建成功返回 ADM03 后重新查询。`AdminAccountsWorkspace.vue:14-23,29-30` 仅提供通用账号创建，超级管理员需手动选择公司，成功固定返回 `/admin/users`。
- `CompanyActivationPanel.vue:1-5` 只是说明面板，不读取公司管理员列表、不判断合同当日有效，也不控制启用动作。ADM04 只是一个 status 下拉框（workspace `:55`）；可直接尝试 active，最终依赖后端 409，未实现任务要求的前端允许条件。
- 合同、首次启用时间和状态均来自响应，没有本地伪造。状态更新提交整个 companyForm 并消费 PATCH 响应后回详情（`:35,43`）。停用前未结束场次和首次启用写入均由后端最终校验。
- 公司删除按钮仅在 `disabled && !first_activated_at` 显示（`:55`），符合可见性下限；但不核对账号/子对象，交由后端。409 只显示服务端消息和手动“刷新重试”，不会自动重新查询当前状态。

### 4. WeeklyBusinessHoursEditor

- `WeeklyBusinessHoursEditor.vue:9-14` 固定 mon–sun 七天，`:17-18` 将服务端数组完整回填，`:23-38` 解析格式并拒绝无效 `HH:MM`、开始不早于结束（含跨日）、输入乱序和重叠。
- **不符合结构化录入边界**：每一天仍是一个自由文本 `<input>`（`:42-50`），用户手输 `09:00-12:00, 13:00-18:00`，不是分离的时间控件/时段行。
- 校验只在 input `change` 时执行；错误只留在子组件，未向父表单暴露 validity。无效文本不会更新父 model，但父表单仍可提交旧的 `weekly_business_hours`，因此不是函数级/提交级阻断。没有独立测试覆盖七天回填、跨日、格式、乱序、重叠或无效输入时禁止请求。
- 门店保存只提交 `weekly_business_hours`，不提交兼容 `business_hours`（workspace `:44`；测试 `admin-workspaces.test.ts:213-225`）。409 通过通用 feedback 展示后端 message，但没有保存后自动重读或竞态收敛。

### 5. 教室容量、设施与容量冲突

- `RoomCapacityField.vue:1-5` 使用 `type=number/min=1/step=1/required` 并展示容量冲突；详情只读复用该组件（workspace `:60-61`）。浏览器正常交互会阻止小于 1/小数提交。
- **缺少函数硬校验**：组件直接 `Number(input.value)`，`saveRoom()` 不验证 `Number.isInteger/capacity>0`；程序触发、NaN 或绕过原生 constraint 时仍可能发请求。
- 设施按顿号或中英文逗号拆分为字符串数组（workspace `:45`），但没有单项长度、重复值或服务端字段错误映射。409 在容量控件和顶部同时显示通用服务端 message；404/409 后不自动重读详情。

### 6. 生命周期、页面状态、并发与表单保护

- 三类列表有首次 `LoadingSpinner` 和列表 empty；详情/编辑也有首次 loading 与通用错误提示（workspace `:32-42,52-61`）。公司列表有刷新中文字样；门店/教室刷新按钮直接 `load()`，三者都会重新进入全屏 loading，不是保留旧内容的后台刷新。没有筛选 UI，符合后端无筛选合同。
- `toAdminHttpFeedback()`（`httpFeedback.ts:10-32`）覆盖 network、400、401、403、404、409、5xx 等通用态；401 的按钮不在 `AdminErrorNotice.vue:7-12` 渲染，实际依赖全局 API client 跳登录。403/404 提供返回，409/network/5xx 提供重试。
- 400 不解析 `details.fields`，三类表单都没有字段级服务端错误白名单回填。失败时 reactive 输入会保留；成功时消费响应并导航详情。
- `saveCompany/saveStore/saveRoom` 有函数入口 `submitting` 短路和 disabled 按钮（workspace `:43-45,55,58,61`）。`remove()` **没有** `submitting` 入口短路，且在异步确认弹窗完成后才设锁（`:46`），并发函数触发可发多次 DELETE。刷新 `load()` 也没有单飞或请求代次，后返回的旧请求可覆盖新请求。
- 启用/停用作为通用 PATCH 表单提交，失败前不乐观改服务端对象；删除失败不导航。但 404/409 不自动重读，删除和状态冲突均不能自动收敛；门店/教室删除只按 disabled 显示，引用约束交给后端。
- `AdminOrganizationWorkspace.vue` 没有 `onBeforeRouteLeave`、`beforeunload`、dirty baseline 或保存后 baseline 更新。任一公司/门店/教室编辑页离开都会无提示丢弃未保存内容。

### 7. 用户可见技术信息

- 组织页面自身使用自然中文，没有硬编码 API、HTTP、V1/V2、OpenAPI、内部页面 ID 或错误 code；`admin-workspaces.test.ts:116-127` 仅对静态页头/框架执行技术词扫描。
- `httpFeedback.ts:10-13,21-32` 会把任意后端 `error.message/detail` 原样显示，未区分稳定业务文案与技术字符串，也不解析/屏蔽 `error.code`；因此动态错误仍存在技术信息泄漏风险，现有静态测试无法证明安全。

### 8. 13 条流程逐项结果

| # | 结果 | 当前证据/缺口 |
|---|---|---|
| 1 | 部分成立 | 九页路由和卡片链存在；角色 meta 基本符合矩阵，但公司管理员/门店经理缺少到本公司/主门店的可发现入口，对象范围全依赖后端。 |
| 2 | 基本成立 | 创建 body 排除 status/active/slug，消费返回并到 ADM03；未防御异常非 disabled 响应且 toast 固定。 |
| 3 | 不成立 | ADM03→ADM13 锁定公司→返回重读链不存在；ActivationPanel 不计算/控制合同和管理员前置。 |
| 4 | 成立 | slug、合同、first_activated_at、status 均只读服务端事实；编辑不含 slug。 |
| 5 | 部分成立 | 删除入口以 disabled + 从未启用限制；停用约束交后端；409 不自动重读。 |
| 6 | 基本成立 | 当前不传 company_id query；store 创建/更新不允许普通角色迁移公司；API getList 类型仍允许任意参数。 |
| 7 | 不成立 | 七天、格式/跨日/顺序/重叠解析存在，但 UI 仍是自由文本，且无效子状态不能阻止父表单提交旧值；409 不自动收敛。 |
| 8 | 部分成立 | store 仅 disabled 显示删除；不做永久乐观状态；越权/404 有通用态，但冲突需手动重试且无竞态保护。 |
| 9 | 基本成立 | 当前不传 store_id query，room 更新不能迁移门店；列表取后端范围化完整响应，详情主要使用嵌套 rooms 而非明确过滤。 |
| 10 | 部分成立 | HTML 正整数约束和 facilities 数组映射存在；无函数硬校验、字段错误和完整容量冲突回归。 |
| 11 | 不成立 | room disabled 后显示删除，状态不乐观；save 有单飞但 delete 无函数单飞，404/409 不自动重读；主门店范围只依赖后端。 |
| 12 | 不成立 | 有 loading/empty/通用错误和失败保留输入；缺后台刷新、字段错误、竞态、脏表单、删除防重和动态技术信息过滤。 |
| 13 | 不成立 | 现有自动化只覆盖少量路径/请求体和静态 DOM，未覆盖规定的生命周期、权限、校验、并发、错误和离开保护矩阵。 |

### 9. 当前自动化与独立运行

- `frontend/tests/organization-api.test.ts:27-50` 只有 1 项：覆盖 companies list/create/update、stores list/create/update、rooms create/delete 的若干字面相对路径与请求体；类型负例覆盖公司创建 lifecycle/slug、store `business_hours` 和 store update company_id。它未覆盖三个 detail GET、rooms list 无参数、companies/stores delete、room update 或 API 类型禁止额外 query。
- `frontend/tests/admin-workspaces.test.ts:184-225` 与本流程直接相关的只有 3 项：公司创建不传 status/active/slug、ADM03 注册链接预览/复制、store create/update 只传 weekly hours。没有 ADM02–ADM10 逐页行为、三角色对象范围、管理员前置启用、删除状态机、七天校验、容量冲突、错误矩阵、防重、竞态或 dirty 测试。
- `frontend/tests/router-auth.test.ts:144-150,194-208` 只证明相关路由存在、40 个 ADM 均非 Placeholder；没有逐个断言 ADM02–ADM10 三角色允许/拒绝和对象范围。
- 本轮独立执行 `npm test -- --run tests/organization-api.test.ts tests/admin-workspaces.test.ts tests/router-auth.test.ts`：**3 files / 29 tests passed**。绿色结果只证明已有断言，不能覆盖上述缺口。本轮未修改任何业务代码、测试、成熟度或 `docs/domain/**`。

### 10. 当前成熟度判断

registry、catalog 和业务文档当前均把 ADM02–ADM10 标为 `LIVE-V2`；这次只读审查未改该标识。但以本任务新增的 13 条完整流程作为验收标准，实际实现只能判为 **PARTIAL / changes required**，当前 `LIVE-V2` 声明缺少充分代码与测试证据。是否降级或整改后继续冻结 LIVE 由总控决定。

## Comments

- 2026-08-26：F-GLOBAL-04 已完成总控最终验收，开始 F-ADMIN-01。已从当前权威合同记录 13 条严格流程，先请求前端只读交接。
- 2026-08-26：完成 F-ADMIN-01 只读现状交接。确认基础路由、CRUD、创建公司请求和结构化响应已接入，但 13 条中仅第 4 条完整成立；管理员前置启用、提交级营业时间校验、删除单飞、竞态重读、字段错误、脏表单和完整自动化仍缺失。独立定向 3 files / 29 tests passed；未修改代码或成熟度，未进入 F-ADMIN-02。
- 2026-08-26：总控第一次审查不通过，授权按 11 项边界定向整改 F-ADMIN-01；ADM02–ADM10 maturity 暂不变，禁止进入下一功能。

## 总控第一次审查整改交接（2026-08-26）

整改仅覆盖 `F-ADMIN-01`；ADM02–ADM10 maturity 未修改，未进入 F-ADMIN-02，未修改 `docs/domain/**`。

### 11 项整改结果

1. **入口与范围**：`AdminLayout.vue` 增加公司管理员“本公司”、门店经理“主门店”和三个管理角色的“教室管理”入口。组织工作区写权限保持公司仅 super_admin、门店仅 super_admin/company_admin、教室为三个管理角色；对象范围继续以后端 403/404 为最终事实，没有增加 scope 覆盖器。
2. **列表合同收紧**：`companies.ts` 的 companies/stores/rooms `getList()` 均改为无参数函数，调用只发对应集合 GET；公司详情和门店详情需要的子集合由范围化完整响应在客户端按 `company_id/store_id` 过滤。类型回归使用 `@ts-expect-error` 证明额外 query 不能编译。
3. **公司管理员前置链**：ADM03 使用受约束的 history state 进入 ADM13，携带 `organizationSetup=true`、数字 company id 和精确本地 return path。仅 super_admin 且三项状态完全匹配时，ADM13 锁定 `company_admin` 与目标公司；创建成功安全返回 ADM03。通用 ADM13 没有有效 state 时继续保留原有角色/公司选择行为。ADM03 重挂载后重新查询公司和 company_admin 列表。
4. **启用条件与创建响应**：`CompanyActivationPanel.vue` 显示合同有效性、正常公司管理员和首次启用事实；只有 super_admin、公司 disabled、Asia/Shanghai 当日在合同内且有正常管理员时才显示启用按钮。公司创建 body 排除 status/active/slug；正常结果读取服务端 disabled。若响应异常为非 disabled，页面显示安全核对提示、GET 重读并停留原页，不报告普通成功或自动跳转。
5. **生命周期与收敛**：公司/门店/教室状态动作和删除共享函数入口互斥锁，删除在确认框前即加锁；请求前不改服务端对象。成功消费响应；404/409 自动 GET 重读，重读成功才显示已同步，失败显示可重试同步失败并保留编辑值。
6. **营业时间**：`WeeklyBusinessHoursEditor.vue` 已改为 mon–sun 七个结构化日期行，每段使用独立开始/结束 time 控件并支持增删。空端点、格式、跨日、乱序、重叠会使 validity=false，父级 `saveStore()` 硬阻断；400 白名单字段错误回填营业时间区域。
7. **容量与设施**：`saveRoom()` 在发请求前执行 `Number.isInteger(capacity) && capacity > 0`；设施 trim、去空、去重后仅发送字符串数组。容量 409 映射到容量字段/安全业务文案，重读不覆盖当前输入。
8. **安全错误**：三类表单仅接受各自字段白名单的 `error.details.fields`；已知 409 code 映射为受控中文，未知 code/message 不进入 DOM。400/401/403/404/network/5xx 均使用安全状态，401 仍交由全局会话链处理。
9. **加载与竞态**：`load()` 使用请求代次丢弃旧响应；首次 loading 与保留现有内容的 background refresh 分离。列表、详情、空态和重试均走同一真实加载函数，不伪造后端未提供的筛选。
10. **脏表单**：公司、门店、教室编辑器各有独立 snapshot baseline；失败保留输入，保存成功更新 baseline；`onBeforeRouteLeave` 与 `beforeunload` 阻止未确认离开，成功保存/删除不误拦。
11. **分层自动化**：新增 `organization-lifecycle-flow.test.ts` 15 项，并更新 API、共享组件和管理工作区回归。覆盖角色 meta/入口、无 query、ADM03→ADM13→返回重读→启用、异常创建响应、三类删除边界与互斥、七天营业时间及非法输入、容量/设施/字段错误、404/409 重读成败、请求竞态、三类 dirty 和动态技术词隔离。

### 主要源码

- `frontend/src/api/modules/companies.ts`
- `frontend/src/components/admin/AdminOrganizationWorkspace.vue`
- `frontend/src/components/admin/AdminAccountsWorkspace.vue`
- `frontend/src/components/admin/domain/CompanyActivationPanel.vue`
- `frontend/src/components/domain/WeeklyBusinessHoursEditor.vue`
- `frontend/src/layouts/AdminLayout.vue`

### 测试与验证

- 定向：`organization-api.test.ts`、`organization-lifecycle-flow.test.ts`、`admin-workspaces.test.ts`、`router-auth.test.ts`，**4 files / 44 tests passed**。
- 全量：**31 files / 296 tests passed**。
- `npm run typecheck`：passed。
- `npm run build`：passed，Vite 6.4.3，657 modules transformed。
- 测试环境仍会输出部分 Vue Router 的缺省测试路由/直接挂载 warning；不影响断言或生产构建，没有运行时失败。

### 遗留与复验边界

- 当前无已知 F-ADMIN-01 功能阻断；等待总控独立复验。
- 后端仍是对象范围和所有生命周期约束的最终裁决者；前端未自行扩大权限或生成后端事实。

## 总控最终审查

结论：**通过**。总控独立检查受约束 ADM13 history state、公司启用前置、三套无参数列表合同、结构化七天营业时间及父表单 validity、容量硬校验、生命周期互斥、404/409 重读、竞态代次与 dirty 守卫，未发现新增阻断或越权扩面。

独立验证：定向 `organization-api.test.ts`、`organization-lifecycle-flow.test.ts`、`admin-workspaces.test.ts`、`router-auth.test.ts` 为 **4 files / 44 tests passed**；全量为 **31 files / 296 tests passed**；`npm run typecheck` 通过；production build 通过（Vite 6.4.3，**657 modules transformed**）。测试中的 Vue Router 警告来自若干直接 mount 的精简测试路由；真实 RouterView 脏表单离开用例已覆盖且通过，不构成本流程运行时失败。

F-ADMIN-01 保持文档既有 `LIVE-V2` 并封存；无遗留功能阻断，可以按顺序进入 F-ADMIN-02。

- 2026-08-26：整改完成后总控独立复验通过：定向 44/44、全量 296/296、typecheck、production build 全部成功；F-ADMIN-01 保持 LIVE-V2 并封存。
