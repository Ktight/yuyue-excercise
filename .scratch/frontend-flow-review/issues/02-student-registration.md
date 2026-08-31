# 02 学员注册申请与凭据化结果查询

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 流程：`F-GLOBAL-02`
- 页面：`G03`、`G04`，以及 G02 对租户注册链接的引导
- 路由：`/register/:registrationSlug`、`/register/result/:applicationId`
- API：公开注册入口、申请提交、凭据化结果查询

## 权威上下文

- `docs/domain/系统范围.md`
- `docs/domain/业务规则.md`“学员注册审核”
- `docs/frontend/phase-2-5-backend-contract.md`“学员注册申请精确合同”
- `docs/frontend/page-component-map.md`
- `.scratch/mobile-ui-definition/pages.md`
- `.scratch/mobile-ui-definition/interaction-flows.md`
- `openapi/backend-v2.json`
- `yoga-app-ui-guide (1).html` 仅作视觉参考
- `分步开发实施方案 (2).html` 仅作历史实现参考

## 必须成立的流程

1. 只从不可变 `registration_slug` 读取租户入口；先展示公司名称与后端返回的正常门店，不出现 `company_id` 输入或客户端覆盖。
2. G03 只提交 `registration_slug`、`home_store_id`、`name`、`mobile`、`password`；本地校验失败保留输入并定位字段。
3. 提交期间函数级防重复；HTTP 202 后只保存本次返回的 `id + tracking_token` 到注册结果流程的受控状态，不能记录到日志、分析事件或 URL。
4. 202 后进入 G04，不创建前端登录态、不自动登录、不把待审核申请伪装为账号。
5. G04 查询必须使用路由中的 `application_id` 和请求头 `X-Registration-Token`；不得使用手机号查询或回退枚举。
6. 错误/丢失 tracking token 与不存在申请统一按不可恢复的 404 结果处理；不得泄漏申请是否存在。
7. `pending` 只展示等待；`rejected` 展示后端拒绝原因但不提供登录；`approved` 且 `can_login=true` 才显示返回登录。
8. `pending -> approved | rejected` 终态不可逆；页面刷新必须以服务端结果为准，不本地伪造状态。
9. 409 `account_already_exists`、`registration_already_pending` 等必须展示具体业务原因；400、404、网络失败分别可恢复或明确不可恢复。
10. 注册密码不可回显、持久化或进入日志；审核通过后应能使用原密码登录，但注册页面本身不保存密码用于自动登录。
11. 公司不可运营、门店停用/不可运营、空门店等入口状态必须阻止提交并给出用户可理解的结果。
12. 页面需覆盖首次加载、加载失败、空门店、字段错误、提交中、202 成功、pending、approved、rejected、凭据丢失/错误、409 和网络失败。

## 待前端交接

- G02 到租户注册链接、G03 入口加载/表单提交、G04 凭据保存与查询的真实调用链。
- tracking token 的实际存储位置、生命周期、刷新/新标签页行为及清理时机。
- 各状态、错误码、防重复和隐私边界对应的源码与测试证据。
- 当前已知偏差、未覆盖分支及 maturity 判断。

## 审查结论

第一次审查不通过。公开入口、精确提交体、202 后不创建登录态、凭据请求头查询等主链已经真实接入，但以下逻辑必须闭环后才能通过：

1. G03 入口确认/提交与 G04 查询均增加函数级防重复，自动化证明并发触发只产生一次请求。
2. G03 建立明确的 `loading / ready / empty / unavailable` 入口状态；空门店、公司不可运营、入口 404 均阻断提交，不显示仍可操作的空表单。
3. 只对白名单注册字段解析后端 `details.fields` 并回填字段错误；已知 409 展示具体业务原因；网络、5xx、未知错误使用安全兜底，技术 code 不得进入 DOM。
4. 继续使用隐私优先的 `sessionStorage`，不得改为长期 `localStorage`：G04 的 application id 固定取路由，tracking token 仅内部读取，不提供可编辑输入。凭据丢失、错误凭据与不存在申请显示相同的不可恢复结果，不提供 ID/token/手机号枚举入口。
5. tracking token 生命周期必须明确并测试：pending 与可重试网络/5xx 保留；approved/rejected 终态或 404 凭据失败后主动删除。提交成功后清除页面内密码；token/password 不进入 URL、日志、分析或 auth store。
6. 登录入口必须同时满足 `status === 'approved' && can_login === true`；pending/rejected 即使收到不一致的 `can_login=true` 也不得显示登录。
7. 管理端“预览正式注册链接”需使用显式只读预览模式：已登录管理员能看到真实入口内容但不能提交；复制给学员的正式链接保持 `/register/{slug}`，不得放宽全部 public 路由守卫。
8. 补齐空门店、400 字段错误、两个主要 409、网络/5xx、pending/rejected/approved、矛盾 can_login、凭据丢失/错误、存储清理、隐私、防重复及管理员预览回归；完成后运行定向、全量、typecheck、build，并把精确证据写回本文件。

本轮不要求前端额外断言 Axios 响应字面 `status === 202`；202 已由后端/OpenAPI 合同固定，前端只需确保成功分支只消费合同响应且不接受伪造登录态。

总控最终审查：通过。两轮整改后的主链、错误状态、凭据生命周期、管理员只读预览和权限纵深均有源码与自动化证据，允许进入 F-GLOBAL-03。

## Comments

- 2026-08-26：F-GLOBAL-01 已通过，开始 F-GLOBAL-02；当前仅建立验收记录，尚未修改业务代码。
- 2026-08-26：收到只读现状交接并完成第一次审查。主链存在但严格闭环不通过，已冻结上述八项整改边界；只处理 F-GLOBAL-02，未授权进入下一功能。
- 2026-08-26：F-GLOBAL-02 整改完成，未进入 F-GLOBAL-03。G03 已建立 `loading / ready / empty / unavailable` 四态，入口确认和提交均函数级单飞；空门店、入口 404、公司不可运营及提交时门店停用均阻断表单。注册错误仅解析 `home_store_id/mobile/name/password` 白名单字段，两个主要 409 使用稳定业务文案，网络、5xx 和未知错误不展示技术 code/message。
- 2026-08-26：G04 已移除申请编号和 tracking token 输入。申请编号固定读取路由，token 只从 `sessionStorage` 内部读取并放入 `X-Registration-Token` 请求头；刷新同一标签页可继续查询，新标签页没有该 tab 的凭据时进入与错误 token/404 相同的不可恢复结果。pending、网络和 5xx 保留 token；approved、rejected 与 404 主动删除。登录入口严格为 `approved && can_login`。
- 2026-08-26：ADM03 复制内容仍为正式 `/register/{slug}`，预览入口改为 `?preview=1`；只有已登录三类管理员可通过 public 守卫进入，页面显示真实入口但 fieldset 禁用、提交按钮隐藏、submit 函数再次硬阻断。训练师和普通已登录访问仍回各自 role home。
- 2026-08-26：总控第二次审查退回。定向 53 项虽通过，但发现两个运营态竞态 code、真实 400 用例和冷启动 preview 保护仍未闭环。
- 2026-08-26：第二次审查三项补充整改完成，未进入 F-GLOBAL-03。提交竞态 `home_store_disabled`、`home_store_not_operational`、`company_not_operational` 均进入 unavailable 并分别显示准确门店/公司文案；真实 HTTP 400 `details.fields` 白名单回填已建立独立测试；显式 preview 冷启动会先恢复持久会话，只允许三类管理员，未登录进入登录页、非管理员回角色首页，页面层对任意 `preview=1` 始终只读。
- 2026-08-26：总控独立复验通过：定向 5 files / 57 tests、全量 26 files / 218 tests、typecheck、production build 全部成功，Vite 7.3.6 / 649 modules。F-GLOBAL-02 正式通过。

## 实现证据

- `frontend/src/api/modules/registration.ts`：`parseRegistrationFailure()` 白名单错误解析、`registrationTrackingKey()` 会话键、三条公开 API 均使用 OpenAPI 字面 `/api/...` 客户端基址且 `skipAuthRefresh`。
- `frontend/src/views/auth/RegistrationView.vue`：`resolveContext()` 与 `submit()` 函数级防重、四态入口、精确五字段请求体、成功后清密码、只读管理员预览。
- `frontend/src/views/auth/RegistrationResultView.vue`：`check()` 函数级防重、路由固定申请编号、内部 token、不可恢复结果归一、终态清理和双条件登录入口。
- `frontend/src/router/index.ts`：仅 G03 `preview=1` 且当前角色为 `super_admin/company_admin/store_manager` 时允许已登录预览；其他 public 守卫行为未放宽。
- `frontend/src/components/admin/AdminOrganizationWorkspace.vue`：预览链接显式带 `preview=1`，复制仍使用不带 query 的正式注册链接。
- `frontend/tests/student-registration-flow.test.ts`：23 项覆盖四态、入口/提交/查询防重、空门店、404/409、真实 HTTP 400 白名单字段、网络/5xx/未知兜底、三类提交运营态竞态、pending/approved/rejected、矛盾 `can_login`、token 保留/清理、密码与 URL 隐私、管理员冷启动预览、未登录及非管理员拒绝。
- `frontend/tests/registration-api.test.ts`、`public-auth-pages.test.ts`、`router-auth.test.ts`、`admin-workspaces.test.ts`：精确端点/请求头/请求体、专属 G03/G04 页面、路由和 ADM03 正式复制链接回归。
- `frontend/tests/login-view.test.ts`：仅将五角色落点断言的等待上限由默认 1 秒改为 5 秒，以等待超级管理员首页冷懒加载完成；目标路径和业务断言未放宽。

## 最终验证

- 定向：5 files / 57 tests passed。
- 全量：26 files / 218 tests passed。
- `npm run typecheck`：passed。
- `npm run build`：passed，Vite 7.3.6，649 modules transformed。
- 合同冲突：无。
- 遗留：无 F-GLOBAL-02 功能缺口；按浏览器安全模型，新标签页不共享原标签页的注册查询 `sessionStorage`，因此查询凭据缺失时必须联系机构恢复。管理员预览会使用持久登录会话恢复身份，但不会读取或放宽注册查询凭据。

## 第二次审查补充

定向 5 files / 53 tests 已由总控独立复验通过，但源码审查仍发现三项明确缺口，当前不能判 resolved：

1. 提交竞态仅把 `home_store_disabled` 变为不可用入口；后端合同还会返回 `home_store_not_operational` 与 `company_not_operational`。这两个 code 目前落入可重试的通用表单错误，未按第 11 条阻断提交。
2. `student-registration-flow.test.ts` 声称覆盖 400 字段错误的用例实际构造 HTTP 409。需增加真实 HTTP 400 + `details.fields` 白名单回填测试，并保持未知字段不进 DOM。
3. 直接加载 `/register/{slug}?preview=1` 时，若 localStorage 有会话但当前 Pinia 尚未恢复 `auth.user`，public 守卫会直接放行，而页面的 `isPreview` 为 false，最终显示可提交表单。显式 preview query 在任何启动时序下都不得退化为正式提交页；应在路由守卫恢复会话并只允许三类管理员，或至少在页面层对所有 preview query 一律只读并由守卫完成登录/角色校验。需补“新标签页/冷启动 preview”回归。

完成上述三项、重跑定向/全量/typecheck/build 并更新精确数字后，再恢复 `Status: ready-for-human`、`Progress: resolved`。仍不得进入 F-GLOBAL-03。
