# 01 启动、令牌恢复与五角色登录落点

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 流程：`F-GLOBAL-01`
- 页面：`G01`、`G02`
- 路由：`/login` 及五角色登录后首个 `LIVE-V2` 落点
- API：`POST /api/auth/login/`、`GET /api/auth/profile/`、`POST /api/token/refresh/`

## 权威上下文

- `docs/domain/系统范围.md`
- `docs/domain/业务规则.md`
- `docs/domain/权限矩阵.md`
- `docs/frontend/phase-2-5-backend-contract.md`
- `.scratch/mobile-ui-definition/pages.md`
- `.scratch/mobile-ui-definition/interaction-flows.md`
- `openapi/backend-v2.json`
- `yoga-app-ui-guide (1).html` 仅作视觉参考
- `分步开发实施方案 (2).html` 仅作历史实现参考

## 必须成立的流程

1. 启动时先恢复会话；访问令牌失效则轮换刷新令牌，刷新失败才进入登录页。
2. 登录仅使用手机号和密码，不展示没有后端合同的短信登录。
3. 登录成功后按互斥角色落到：
   - `super_admin` → `/admin/organizations`
   - `company_admin`、`store_manager` → `/admin/users`
   - `trainer` → `/trainer/students`
   - `student` → `/student/profile`
4. 账号停用、凭证错误、网络失败必须分别提示。
5. 运行中并发 401 只能触发一个刷新请求；刷新成功保存轮换后的刷新令牌并重放等待请求。
6. 刷新失败必须清空令牌及租户/角色相关业务缓存，再进入 `/login`。
7. API 字面路径使用 `/api/`，不得添加 `/v2`。
8. 访问令牌 30 分钟、刷新令牌 7 天等技术倒计时不得泄漏到可见 UI。
9. 所有提交需防重复；后端业务错误应保留具体信息，不统一改写为“操作失败”。

## 待前端交接

- 当前启动初始化、路由守卫、登录、刷新队列和退出清理的真实调用链。
- 上述九项各自对应的源码位置和自动化/浏览器证据。
- 已知偏差、未覆盖分支和当前成熟度判断。

## 审查结论

第一次审查：不通过。

最终审查：通过。九项必需流程均有当前源码与自动化证据，允许进入 `F-GLOBAL-02`。

### 已确认符合

- `/api/` 字面路径正确，未发现 `/api/v2`。
- 五角色落点与当前 `LIVE-V2` 页面一致。
- 运行中并发 401 已通过共享 `refreshPromise` 单飞刷新、轮换令牌并重放等待请求。
- G01/G02 未向用户展示令牌有效期或技术倒计时。
- 凭证错误与网络失败已有不同文案。

### 必须修复

1. `refresh-only` 启动恢复：只有 refresh、没有 access 时必须先刷新，再取 profile；失败后清理完整会话。
2. 登录硬防重复：`submit()` 必须有函数级短路，按钮同时显式禁用，并补并发提交测试。
3. 401 后来源恢复：运行中会话失效转登录时保存来源；重新登录成功后仅在目标路由仍符合当前角色权限时恢复，否则回角色首页。
4. 启动刷新必须与运行中单飞刷新共用一个协调入口，避免两套刷新逻辑在异常时序下竞争或重复使用已轮换令牌。
5. 补齐恢复与清理分支测试：expired access、refresh-only、轮换、失败清理、skip refresh、重放后再次 401、五角色真实登录落点、Splash 成功恢复。

### 后端合同状态

- 后端阻塞已于 2026-08-26 解除：登录 401 通过稳定 `error.code` 区分 `invalid_credentials` 与 `account_disabled`，并已进入 OpenAPI。前端已按白名单接入；不得根据手机号、HTTP 状态或后端自由文本猜测。

## Comments

- 2026-08-26：后端登录阻塞已解除。`POST /api/auth/login/` 的 401 已冻结为统一 `{error:{code,message,details,request_id}}` 信封；正确密码的停用账号返回 `account_disabled`，未知手机号、正常账号错误密码、停用账号错误密码均返回 `invalid_credentials`。OpenAPI 已声明专用 401 schema，后端定向回归 17 passed。任务仍需前端接入 code 并完成真实浏览器复核后才能 `resolved`。

- 2026-08-26：审查窗口依据当前 V2 基线建立首项功能记录，尚未修改业务代码。
- 2026-08-26：收到前端只读交接并独立核对 `auth.ts`、`client.ts`、`Login.vue`、`SplashView.vue`、路由与相关测试；第一次审查不通过，等待定向修复与复核。
- 2026-08-26：F-GLOBAL-01 定向整改完成，未进入下一项。启动恢复与运行中 401 现统一调用 `refreshAccessToken()` 的单飞刷新入口；refresh-only 会先刷新再读取 profile，过期 access 经拦截器轮换后会把 localStorage 中的新 access/refresh 同步回 auth store，任一恢复失败均清空完整会话。
- 2026-08-26：登录提交增加函数级 `submitting` 短路及显式 disabled。运行中 401 通过 `redirectCurrentRouteToLogin()` 保存当前 fullPath；登录后仅恢复存在、非公共且 `meta.roles` 与工作区均允许当前单一角色的目标，否则回 `roleHome`，直接访问登录仍回 `roleHome`。
- 2026-08-26：新增/扩展 `api-client.test.ts`、`auth-store.test.ts`、`login-view.test.ts`、`router-auth.test.ts`、`global-ui-foundation.test.ts`，覆盖 expired-access、refresh-only、刷新轮换、失败清理、skipAuthRefresh、重放后再次 401、五角色登录落点、运行中来源保存、安全回跳、重复提交和 Splash 成功恢复。最终定向 5 files / 56 tests 通过；全量 25 files / 193 tests 通过；`npm.cmd run typecheck` 通过；production build 通过（Vite 7.3.6，649 modules）。
- 2026-08-26：停用账号提示未改。后端当前仍将停用账号和错误凭证统一为 401，前端继续等待稳定可区分的错误合同，不根据手机号或返回文案猜测。
- 2026-08-26：审查窗口独立复核整改源码；独立运行定向 5 files / 55 tests、全量 25 files / 192 tests、`npm.cmd run typecheck` 与 production build 均通过。随后前端补充运行中 401 集成回归后自报全量 193 tests；该新增回归仍需最终合同接入后一起复核。
- 2026-08-26：任务不能标记 `resolved`，因为“停用账号、凭证错误分别提示”仍是明确未满足的必需流程。当前阻塞于后端稳定错误合同，完成后还需前端接入及端到端复核。
- 2026-08-26：窗口 2 完成管理端只读兼容审查：`views/admin/**` 与 `components/admin/**` 不自行处理 redirect、roleHome、session 清理或登录跳转，现有页面跳转均留在相同管理权限范围，与本轮安全来源恢复兼容；ADM36 的 store_manager 限制仍由共享路由 roles 守卫与组件 `canManage` 双层保护。管理页 401 唯一耦合是依赖全局 API 客户端保存来源并导航登录，本轮实现继续满足该依赖，未发现兼容风险。窗口 2 未修改共享文件。
- 2026-08-26：为固化上述管理端全局耦合，新增 `src/auth/installAuthenticationFailureHandler.ts`，由 `main.ts` 安装唯一未授权处理；`router-auth.test.ts` 增加完整集成回归，真实穿过 API client 401 → 清完整 auth session → 保存管理页 fullPath → 导航带 redirect 的 `/login`，防止未来退化为只清 session、不导航。
- 2026-08-26：后端登录错误合同最终接入完成。`Login.vue` 对 401 只读取 `response.data.error.code` 并做白名单映射：`account_disabled` →“账号已停用，请联系管理员”，`invalid_credentials` →“手机号或密码错误”；未知或缺失 code → 安全的通用登录失败文案，技术码不进入 DOM。现有 backendMessage helper 仅用于提取后端 message 且均为页面局部实现，不适合登录安全映射，因此未制造新的全局解析冲突。
- 2026-08-26：最终验证全部通过后将任务置为 `ready-for-human / resolved`：认证定向 5 files / 58 tests；前端全量 25 files / 195 tests；`npm.cmd run typecheck`；production build（Vite 7.3.6，649 modules）。网络失败、500、函数级防重复、五角色登录落点、会话恢复与运行中 401 来源恢复覆盖均保持通过。F-GLOBAL-02 未开始。
- 2026-08-26：审查窗口完成最终独立验收：后端 JWT/OpenAPI 定向 18 passed；前端认证定向 5 files / 58 tests、全量 25 files / 195 tests、typecheck、production build 全部通过。核对登录错误码白名单后未发现技术码泄漏或未知 401 被误报为凭证错误。F-GLOBAL-01 正式通过。
- 2026-08-28：375×812 浏览器复核在 `.scratch/frontend-flow-review/browser-audit-2026-08-28/01-login-375x812-viewport.png` 与 `03-login-validation.png` 发现 G02 本地校验可访问性回归：空/错误手机号提交后虽有 `role=alert`，焦点仍留在登录按钮，真实 Vant input 没有字段级 `aria-invalid/aria-describedby`。本轮仅整改 `frontend/src/views/auth/Login.vue` 与 `frontend/tests/login-view.test.ts`，没有修改登录合同、路由落点、视觉体系或其它流程。
- 2026-08-28：使用真实 Vant 组件完成 RED→GREEN。首个手机号测试在 attach 到真实 document 后稳定 RED：`document.activeElement` 仍为提交按钮；GREEN 后手机号格式失败聚焦手机号，密码为空聚焦密码。当前错误字段的原生 input 设置 `aria-invalid="true"`，`aria-describedby="login-field-error"` 指向稳定的 `role=alert` 节点；另一字段不被误标。字段使用 Vant 既有 `error` 状态，不新增视觉组件或布局。
- 2026-08-28：服务端、网络和未知错误继续使用 `login-general-error` 的通用 `role=alert`，两个 input 均不带 `aria-invalid/aria-describedby`；原有 `account_disabled/invalid_credentials/未知401/403/500/network` 安全映射、防重复提交和五角色落点回归保持通过。
- 2026-08-28：最终验证：登录专项 `tests/login-view.test.ts` **1 file / 16 tests passed**；认证相关 `login-view/api-client/auth-store/router-auth/global-ui-foundation` **5 files / 62 tests passed**；全量 **59 files / 827 tests passed**；`npm.cmd run typecheck` 通过；production build 通过（Vite 6.4.3，**692 modules transformed**）。任务继续保持 `ready-for-human / resolved`；本轮未进入其它功能。
