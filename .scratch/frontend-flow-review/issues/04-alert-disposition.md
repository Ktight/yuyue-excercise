# 04 提醒中心与回执处置

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 流程：`F-GLOBAL-04`
- 页面/组件：`G07` 提醒中心、各工作区提醒入口与未读徽标/横幅
- API：`GET /api/alerts/`、`POST /api/alerts/{alert_key}/read/`、`POST /api/alerts/{alert_key}/ignore/`、`POST /api/alerts/read-all/`
- 当前基线：`LIVE-V2`；真实 API、页面、三套工作区入口与提醒横幅、路由守卫及交互回归均已由总控验收

## 权威上下文

- `docs/domain/系统范围.md`
- `docs/domain/业务规则.md`
- `docs/frontend/phase-2-5-backend-contract.md`
- `docs/frontend/page-component-map.md`
- `.scratch/mobile-ui-definition/pages.md`
- `.scratch/mobile-ui-definition/interaction-flows.md` 的 `F-GLOBAL-04`
- `openapi/backend-v2.json`
- `yoga-app-ui-guide (1).html` 仅作视觉参考
- `分步开发实施方案 (2).html` 仅作历史实现参考

## 必须成立的流程

1. 五角色从各自工作区或“我的”进入同一 G07 责任页；保持原工作区 Layout、角色守卫与安全返回路径，跨区访问回角色首页。
2. 列表只调用 `GET /api/alerts/`，可选筛选仅为 `disposition=all|unread|read`；不增加分页、排序、类型或范围覆盖参数。响应直接使用 `results/unread_count`。
3. 服务端提醒 `message` 按纯文本渲染，不使用 `v-html`；severity 只映射 danger/warning/info 视觉，不自行升级或重写业务含义。
4. `link` 只接受应用内已注册的相对路径，导航仍经过全局角色守卫；拒绝 scheme-relative、绝对 URL、反斜杠、控制字符和未注册路径，不得开放重定向。
5. 单条 read/ignore 只对 URL 路径段 `encodeURIComponent(alert_key)`，POST 请求体为空；不得从 subject/type/message 自行拼提醒键。
6. 未读可标记 read 或 ignored；read 仍可转 ignored；ignored 服务端始终隐藏且没有恢复动作。重复处置按服务端幂等响应收敛。
7. 单条处置成功后以重新读取或合同响应校准列表/未读数；不能在请求前乐观删除。ignore 成功后隐藏，read 成功后在 all/read 中保留并在 unread 过滤下消失。
8. read-all 请求体必须为空，只处理当前用户所有可见未读回执；成功使用返回的 `results/unread_count/updated_count`，不影响 ignored，也不删除业务对象。
9. 后端派生提醒事实消失时，下次读取自然移除；前端不持久化提醒快照、不伪造提醒、不删除 subject 对象。
10. 每条提醒与 read-all 都有独立函数级防重复；单条失败只恢复该条动作，其他提醒保持可操作，不宣称批量部分成功或提前修改未读数。
11. 首次 loading、后台刷新、empty、筛选空、401、403、400 非法筛选、404/409 处置竞态、network/5xx 均有安全用户态；技术 code/API/V2/HTTP 字样不进 DOM。
12. 未读徽标/横幅与 G07 使用同一服务端 `unread_count` 事实；处置后同步刷新，计数为 0 时隐藏徽标，不以客户端数组长度替代服务端计数。
13. 页面不得显示内部 alert key、subject type/id、英文枚举或开发成熟度；链接不可达时仍能阅读和处置提醒。
14. 自动化覆盖五角色路由、精确 API/空请求体/键编码、三筛选、纯文本与安全链接、read→ignore 状态机、幂等/竞态、单飞、失败隔离、read-all、未读计数及所有强制页面状态。

## 待前端交接

- 五角色进入 G07、徽标/横幅与返回的真实路由链。
- alerts API 模块的精确路径、参数、空请求体和 alert_key 编码位置。
- all/unread/read、read/ignore/read-all 的真实状态更新策略与并发行为。
- 后端 message/link/severity 的渲染和导航安全边界。
- loading/empty/error、计数同步、现有测试、已知偏差及 maturity 判断。

## 审查结论

只读交接已完成。当前 G07 在三套工作区 Layout 中具有专属路由并由五角色守卫保护，但页面仍是明确的 TARGET 占位页；前端没有 alerts API 模块、列表状态、回执动作、未读计数、徽标/横幅或安全内部链接实现。因此当前准确成熟度仍是 **LIVE-BACKEND / TARGET-UI**，不能宣称提醒中心已上线。

第一次审查：不通过。请只实现 F-GLOBAL-04，边界如下：

1. 新增 alerts API 模块与精确类型：列表只传可选 `disposition`；read/ignore 对 `alert_key` 做一次路径段编码且 POST `{}`；read-all POST `{}`。新增 API 合同测试，禁止额外参数和 `/api/v2`。
2. 建立真正有消费者的共享提醒状态（可用 Pinia）：只缓存当前登录会话需要的 `unread_count` 与横幅数据，不持久化 storage。三套 Layout 从同一状态显示提醒入口、0 时隐藏的数字徽标和可关闭/可进入 G07 的未读横幅；不得用数组长度计算计数。现在出现了真实登录态业务缓存，主动 logout、改密 logout、401 logout 都必须 reset 它，但不得清注册查询 sessionStorage。
3. G07 实现 all/unread/read 三筛选、首次 loading、后台刷新、列表 empty 与筛选 empty；筛选切换只发合同参数。页面保留原 Layout 与五角色守卫。
4. 列表只用插值渲染 message；severity 白名单映射 danger/warning/info。内部导航 helper 必须拒绝绝对/scheme-relative、反斜杠、控制字符和未注册 route，再交给 router 守卫；不可达链接只隐藏“查看详情”，提醒仍可阅读/处置。
5. 未读显示“标为已读/忽略”，已读只显示“忽略”；ignored 不渲染且无恢复。每条 action 以 key+action 独立单飞，read-all 单独单飞。请求前不改数组/计数；单条成功后重读当前筛选并同步共享计数，read-all 使用返回的 `results/unread_count/updated_count`，随后确保当前筛选与合同响应一致。
6. 404/409 处置竞态显示“提醒状态已变化”并重读；其他单条失败只给该条安全错误，不影响其他条。400/403/network/5xx、首次加载失败和后台刷新失败分别可重试；技术 code/message/内部 key/subject/英文枚举不进 DOM。
7. 派生事实只以后端刷新结果为准，不保存快照、不构造提醒、不调用 subject 删除。重复 read/ignore/read-all 按服务端幂等结果收敛，不显示虚构的部分成功。
8. 补齐五角色路由、三 Layout 徽标/横幅、精确 API、筛选、纯文本/XSS、安全链接、read→ignore、read-all、幂等/竞态、单飞、失败隔离、计数和缓存 reset 自动化。先保持 pageRegistry/docs 为 TARGET；完成实现和定向/全量/typecheck/build 后交总控复核，未确认前不得改称 LIVE 或进入 F-ADMIN-01。

## 真实路由、入口与返回链

`frontend/src/router/index.ts` 的 `workspaceCommonRoutes()` 将同一个 `AlertsView.vue` 注册为三个受保护的子路由：

| 角色 | G07 路径 | Layout | 路由角色范围 | 真实入口/返回 |
| --- | --- | --- | --- | --- |
| super_admin | `/admin/alerts` | `AdminLayout` | admin 三角色 | 侧栏账号导航始终可见；返回依赖原管理侧栏 |
| company_admin | `/admin/alerts` | `AdminLayout` | admin 三角色 | 同上 |
| store_manager | `/admin/alerts` | `AdminLayout` | admin 三角色 | 同上 |
| trainer | `/trainer/alerts` | `TrainerLayout` | trainer | 先由底部“我的”进入 profile，再从账号导航进入；返回依赖底部导航 |
| student | `/student/alerts` | `StudentLayout` | student | 先由底部“我的”进入 profile，再从账号导航进入；返回依赖底部导航 |

- 三条路由均为 `pageId=G07`、`maturity=target`、`depth=1`，共享 `pageComponents.G07`。
- 全局守卫按当前单一角色限制 admin/trainer/student 区域，跨区访问回 `roleHome()`；未登录访问受保护路由会回登录。
- Admin 的入口文案和 trainer/student 账号导航均明确显示“提醒中心 · 开发中”。trainer/student 的提醒链接只在 profile/security/alerts 账号区域顶部出现；工作台没有提醒横幅或快捷入口。
- 三个 Layout 均没有读取 `unread_count`，没有未读徽标；现有 tabbar 上的“开发中” badge 属于首页/数据等 TARGET 标签，并非提醒未读数。

## 当前页面与 API 真实实现

`frontend/src/views/common/AlertsView.vue` 只渲染标题和 `FeaturePendingNotice`：页面文案为“提醒功能开发中”“当前暂不可查看或操作”。该组件没有 script 状态、生命周期加载、筛选、列表、动作、路由跳转或错误处理。

`frontend/src/api/modules/` 当前只有 auth、companies、courses、media、members、registration、training、attendance 等模块，没有 alerts 模块。对 `frontend/src` 和 `frontend/tests` 的只读扫描没有发现 `/api/alerts/`、`alertsApi`、`AlertBanner` 或 `AlertReceiptActions` 调用。因此：

- 没有调用 `GET /api/alerts/`，也没有传唯一允许的 `disposition=all|unread|read`；`results/unread_count` 未消费。
- 没有 `POST /api/alerts/{alert_key}/read/`、`.../ignore/` 或 `/api/alerts/read-all/`；不存在路径段 `encodeURIComponent()`、空请求体断言或从错误字段拼 key 的风险实现。
- 没有 unread→read→ignored、ignored 终态、幂等响应、事实消失后重读、read-all `updated_count` 或成功后服务端计数校准逻辑。
- 没有在客户端持久化或伪造提醒快照，也没有删除 subject 对象；原因是业务功能尚未接入，而不是相应规则已经由实现证明。
- 当前所有实际 API 均遵循项目 `/api/...` 字面基线；G07 本身没有请求，因此不能以“没有 `/v2`”替代精确路径验收。

OpenAPI 当前已冻结后端能力：列表只允许 `disposition=all|read|unread` 并返回 `AlertList { results, unread_count }`；单条回执返回 `AlertReceipt { alert_key,status,disposed_at }`；read-all 返回 `AlertReadAll { results,unread_count,updated_count }`。这些是后端合同事实，不是当前前端已实现行为。

## 内容、安全导航与页面状态

- 当前不渲染任何服务端 `message`，也没有 `v-html`；但尚未实现“message 以纯文本显示”的正向行为。
- 当前没有 severity 映射，danger/warning/info 均不会形成视觉层级。
- 当前没有消费后端 `link`，也没有验证相对路径、注册路由、scheme-relative、绝对 URL、反斜杠、控制字符或未注册路径的 helper/guard；全局角色守卫只能保护实际发起的内部 router 导航，不能替代导航前输入校验。
- 页面不会显示 alert key、subject/type/id 或 disposition 枚举，因为它完全不显示提醒；这不能证明未来真实列表不会泄漏内部字段。
- 只有静态 TARGET 状态。首次 loading、后台刷新、列表 empty、筛选 empty、400 非法筛选、403、404/409 处置竞态、network/5xx 都未实现。401 的全局会话处理存在于共享 API client/router，但 G07 没有请求，尚无本流程回归证据。
- 没有单条 action 状态、read-all 状态或函数级防重；也没有单条失败隔离、禁止乐观修改、重试和计数恢复策略。

## 14 条逐项核对

| # | 结果 | 当前代码证据与偏差 |
| --- | --- | --- |
| 1 | 部分成立 | 五角色经三套受保护路由到同一 G07，跨区守卫成立；只有账号导航占位入口，无工作台横幅/徽标，返回仅依赖 Layout。 |
| 2 | 不成立 | 没有 alerts API 模块或列表请求，三筛选与 `results/unread_count` 均未实现。 |
| 3 | 不成立 | 没有服务端 message 或 severity 渲染；仅能确认占位页未使用 `v-html`。 |
| 4 | 不成立 | 未消费 link，也没有内部已注册相对路径校验。 |
| 5 | 不成立 | 无 read/ignore 请求、键编码或空请求体实现。 |
| 6 | 不成立 | 无 unread/read/ignored 状态机、幂等收敛或终态保护。 |
| 7 | 不成立 | 无处置后重读/响应校准，列表与计数不存在。 |
| 8 | 不成立 | 无 read-all 请求及 `results/unread_count/updated_count` 消费。 |
| 9 | 尚无违规实现 | 没有前端提醒持久化、伪造或 subject 删除，但也没有“事实消失后刷新移除”的实现。 |
| 10 | 不成立 | 无单条/read-all 函数级防重、失败隔离或非乐观更新。 |
| 11 | 不成立 | 仅有静态开发中状态；所有强制异步与错误状态缺失。 |
| 12 | 不成立 | Layout 和页面均不读取服务端 `unread_count`，无徽标/横幅及同步刷新。 |
| 13 | 部分成立 | 占位页未泄漏内部字段或技术字样；真实提醒字段与不可达链接尚无实现可验。 |
| 14 | 不成立 | 现有测试只覆盖路由骨架和 TARGET 文案，没有任何提醒交互合同回归。 |

## 现有自动化证据

本轮只读运行 `npm test -- --run tests/router-auth.test.ts tests/global-ui-foundation.test.ts`，结果为 **2 files / 29 tests passed**。

- `router-auth.test.ts` 的 `keeps profile, security and alerts inside every role workspace layout` 只验证 admin/trainer/student 三个区域的 `/alerts` 匹配相应 Layout 和 `pageId=G07`；未逐角色运行真实页面，也未验证提醒数据或动作。
- `global-ui-foundation.test.ts` 的 `keeps TARGET alerts reachable from each role account area with a maturity label` 明确冻结三个 Layout 的“提醒中心 · 开发中”入口；`keeps technical acceptance wording out...` 只验证占位文案不含 V1/V2/REST/OpenAPI 等技术字样。
- 没有 alerts API 客户端测试、AlertsView 行为测试、未读徽标/横幅测试、安全 link 测试或浏览器闭环。

## 明确偏差与 Maturity

后端四个提醒端点和状态语义已进入当前 OpenAPI，但前端只具备受保护的 TARGET 路由与占位入口。缺失项覆盖本流程的全部核心交互：API 客户端、三筛选、列表与计数、纯文本/severity、安全内部链接、read/ignore/read-all、状态机、单飞与失败隔离、强制页面状态、工作台徽标/横幅及自动化。

因此当前成熟度必须保持 **LIVE-BACKEND / TARGET-UI**。G07 不是路由缺失，也不能因后端已 LIVE 或页面可达而升级为 `LIVE-V2`。

## 整改后交接（覆盖前述只读现状）

前述“当前页面与 API 真实实现”“14 条逐项核对”“明确偏差”记录的是第一次审查前的历史现状。2026-08-26 本轮整改后，八项实现边界与原 14 条流程均已由真实 API、共享状态、页面/Layout 行为及自动化覆盖；源码不再是占位实现。成熟度仍严格保持 **LIVE-BACKEND / TARGET-UI**，仅因为独立审查尚未确认，不能由执行窗口自行冻结为 LIVE。

当前主要源码证据：

- `frontend/src/api/modules/alerts.ts`：四个精确请求与 OpenAPI 类型。
- `frontend/src/stores/alerts.ts`：非持久化服务端计数、横幅数据、刷新单飞、会话代次隔离与 reset。
- `frontend/src/views/common/AlertsView.vue`：三筛选、完整页面状态、安全渲染与处置状态机。
- `frontend/src/utils/safeAlertLink.ts`：内部已注册相对路由校验。
- `frontend/src/components/common/AlertWorkspaceNotice.vue` 与三个 Layout：共享徽标、横幅、关闭和工作区入口。
- `frontend/src/stores/auth.ts`：登录切换与 logout 的提醒缓存 reset；主动退出、改密成功、401 均复用该出口。

## 第二次审查补充

第一次实现已覆盖主链，但总控源码审查发现两项并发/反馈缺口，当前不能冻结 LIVE：

1. `pendingActions` 以 `key+action` 锁定，导致同一提醒的 read 与 ignore 可以同时发出；read-all 也可与任一单条动作并发。需建立互斥层：同一 alert key 任一动作进行中时禁用并阻止该条所有动作；read-all 进行中时阻止全部单条动作，存在任一单条动作时阻止 read-all。仍保留不同提醒之间的失败隔离与可并行性。补跨动作并发测试，证明不会产生顺序竞态。
2. 404/409 分支在重读前就显示“列表已刷新”；若随后的 GET 失败会产生虚假成功文案。让 `load()` 返回是否成功，或使用不预宣称成功的文案；只有重读成功后才显示已同步，重读失败应显示安全可重试错误并保留服务端未确认前的原列表/计数。

完成这两项后重跑提醒定向、全量、typecheck、build并回写数字。maturity 仍保持 TARGET，等待总控最终确认。

总控逻辑审查：通过。独立验证为提醒定向 3 files / 27 tests、全量 30 files / 281 tests、typecheck、production build 全部成功，Vite 7.3.6 / 657 modules。现授权只做 G07 maturity 冻结：同步 pageRegistry、路由/前端成熟度文档和相关测试为 `LIVE-V2`，移除提醒入口的 TARGET/开发中断言；不得进入 F-ADMIN-01。

## 第二次整改结果

两项退回已闭环：

1. `AlertsView.vue` 现以 alert key 作为单条互斥锁。read 或 ignore 任一进行中时，同一条的两个按钮均 disabled，函数入口也拒绝另一动作；read-all 进行中时所有单条动作同时禁用并被函数入口拒绝，存在任一单条动作时 read-all 同样禁用并拒绝执行。不同 alert key 使用独立锁，仍可并行处置和独立失败。
2. `load()` 现在返回服务端重读是否成功。404/409 处置竞态不再预先宣称刷新；只有 GET 成功才显示“列表已同步”。若 GET 失败，页面保留重读前的列表和共享服务端计数，显示安全的可重试加载错误，不显示“已刷新/已同步”。

新增 Promise 并发测试覆盖同 key read/ignore、单条/read-all 双向互斥、disabled 防线及不同 key 并行；新增竞态 GET 失败测试覆盖原列表、原 `unread_count`、可重试错误与无虚假成功文案。提醒定向结果更新为 **3 files / 27 tests passed**；全量结果更新为 **30 files / 281 tests passed**；`npm run typecheck` 通过；`npm run build` 通过（Vite 7.3.6，657 modules transformed）。G07 的 pageRegistry、router 与业务文档 maturity 均继续保持 TARGET，等待总控独立复验。

## 最终成熟度冻结

总控逻辑验收通过后，G07 已正式冻结为 **LIVE-V2**。`pageRegistry.ts` 和三套工作区 `/alerts` 路由元数据均使用 `maturity: 'live'`；`pages.md`、`interaction-flows.md`、`interaction-map.md` 与 `docs/frontend/page-component-map.md` 已同步为 LIVE-V2，并明确提醒中心、未读徽标/横幅、角色守卫和交互回归已验收。用户可见入口不存在“开发中”文案。

冻结后验证结果：提醒定向 **3 files / 27 tests passed**；前端全量 **30 files / 281 tests passed**；`npm run typecheck` 通过；`npm run build` 通过（Vite 7.3.6，**657 modules transformed**）。本轮未修改 `docs/domain/**`，未进入 F-ADMIN-01。

冻结补漏：独立核对发现 `backend-ui-input.md`、`docs/frontend/README.md` 与 `phase-2-5-backend-contract.md` 的当前成熟度总览仍沿用验收前结论。三处现已从 TARGET 清单移除 G07，并明确 G07 为 **LIVE-V2**；历史审查段落继续作为过程记录，不再代表当前结论。本次补漏仅修改文档，未修改业务代码；成熟度相关定向回归 **3 files / 51 tests passed**，当前文档/registry/测试范围内的 G07 TARGET、待验收和开发中冲突扫描为 **0 命中**。上一段全量 30 files / 281 tests、typecheck 与 657 modules production build 结果不受影响。

总控最终审查：**通过**。总控在补漏落盘后独立重跑 `alerts-flow.test.ts`、`global-ui-foundation.test.ts`、`router-auth.test.ts`，结果为 **3 files / 51 tests passed**；registry、三套工作区路由及当前成熟度总览均已统一为 `LIVE-V2`。F-GLOBAL-04 至此封存，不再保留待处理偏差。

## Comments

- 2026-08-26：F-GLOBAL-03 已经总控独立复验通过，开始 F-GLOBAL-04；当前只读核对，不授权修改代码或进入下一功能。
- 2026-08-26：完成 F-GLOBAL-04 只读交接。确认五角色受保护路由骨架存在，但 G07、三个 Layout、API modules 与测试共同证明 UI 仍为 TARGET 占位；相关现有回归 2 files / 29 tests passed。未修改任何业务代码，未进入下一功能。
- 2026-08-26：总控第一次审查不通过，要求在保持 TARGET 标识的前提下完成八项真实接入；待独立验收后才允许冻结 LIVE。
- 2026-08-26：F-GLOBAL-04 八项整改已完成，未进入下一功能，且 `pageRegistry.ts`、`router/index.ts` 的 G07 maturity 与 docs 成熟度均保持 TARGET。新增 `frontend/src/api/modules/alerts.ts`：列表只接收可选 `all|unread|read`，单条 key 仅在 API 路径构造处执行一次 `encodeURIComponent`，read/ignore/read-all 均显式 POST `{}`，所有字面路径均为 `/api/` base 下的 `alerts/...`，未增加 `/v2`。
- 2026-08-26：新增非持久化 `frontend/src/stores/alerts.ts`，唯一使用服务端 `unread_count`，只保存当前会话横幅提醒；刷新函数单飞。`auth.logout()` 与新登录切换均 reset，该公共路径覆盖主动退出、改密成功和运行中 401；不触碰注册查询 sessionStorage。另用会话 generation 阻止 logout 前的在途提醒响应重新污染新/空会话缓存。
- 2026-08-26：G07 已真实接入 all/unread/read、首次 loading、后台刷新、列表/筛选 empty、可重试错误、read/ignore/read-all。message 仅插值为纯文本，severity 运行时白名单映射为“紧急/注意/提示”视觉；`safeAlertLink.ts` 只接受已注册的内部相对路由，拒绝绝对 URL、scheme-relative、反斜杠、控制字符和未注册路径，最终导航仍经过全局角色守卫。页面不渲染 key、subject、type 或英文处置枚举。
- 2026-08-26：处置请求前不改列表或计数；每个 `key+action` 与 read-all 分别函数级单飞。单条成功重读当前筛选并以服务端响应校准共享计数；read-all 直接消费 `results/unread_count/updated_count`。404/409 显示“提醒状态已变化”并重读收敛；其他失败只落在对应提醒，不阻断其他条目，不显示后端 code/message。ignored 防御性过滤且没有恢复动作。
- 2026-08-26：新增 `AlertWorkspaceNotice.vue` 并接入 Admin/Trainer/Student 三套 Layout：共享数字徽标、0 时隐藏、纯文本未读横幅、severity 白名单样式、关闭横幅和进入当前工作区 G07；入口不再向用户显示“开发中”，但内部 maturity 仍为 target。工作区挂载只触发同一 Pinia 刷新事实。
- 2026-08-26：新增 `alerts-api.test.ts` 2 项、`alerts-store.test.ts` 3 项、`alerts-flow.test.ts` 18 项，并补 auth/profile-security/global/router 回归，覆盖精确请求、五角色、三 Layout、三筛选、XSS/安全链接、read→ignore、read-all、幂等/竞态、三类单飞、失败隔离、计数、0 徽标、主动/改密/401 reset 及在途响应隔离。提醒定向结果 3 files / 23 tests passed；全量结果 30 files / 277 tests passed；`npm run typecheck` 通过；`npm run build` 通过（Vite 7.3.6，657 modules transformed）。现提交独立审查，未经确认不冻结 LIVE。
- 2026-08-26：总控第二次审查退回；主链已接入，但同条 read/ignore、read-all/单条互斥及竞态重读失败文案仍需闭环。
- 2026-08-26：第二次整改完成并提交独立复验。函数入口与 disabled 双层互斥已覆盖，同 key 与 read-all 不再发生顺序竞态，不同 key 仍并行；404/409 的重读反馈改为以后续 GET 结果为准。定向 27/27、全量 281/281、typecheck、build 全部通过，maturity 未改。
- 2026-08-26：总控独立逻辑验收通过，授权执行 G07 的最终 LIVE-V2 maturity 冻结；此授权只包含标识、前端文档和对应断言同步。
- 2026-08-26：G07 最终成熟度冻结完成。registry、三套工作区路由、页面/流程/导图/组件映射和测试断言已统一为 LIVE-V2；定向 27/27、全量 281/281、typecheck、build 全部通过，任务转为 ready-for-human/resolved。
- 2026-08-26：完成冻结文档补漏。`backend-ui-input.md`、`docs/frontend/README.md`、`phase-2-5-backend-contract.md` 的当前 TARGET 总览均已移除 G07，并明确提醒中心为 LIVE-V2；成熟度定向 51/51、冲突扫描 0 命中。本轮没有业务代码变更，未进入 F-ADMIN-01。
- 2026-08-26：总控对补漏结果完成独立复验，成熟度定向 3 files / 51 tests 通过；F-GLOBAL-04 最终审查通过并封存。
