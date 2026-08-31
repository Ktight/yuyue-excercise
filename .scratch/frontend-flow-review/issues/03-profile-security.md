# 03 个人资料、头像与账号安全

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 流程：`F-GLOBAL-03`
- 页面：`G05` 我的资料、`G06` 账号安全，以及各工作区到共享页面的入口
- API：`GET/PATCH /api/auth/profile/`、`PATCH /api/auth/password/`、`GET/PATCH /api/students/{student_id}/`、私有图片上传/访问/未绑定清理

## 权威上下文

- `docs/domain/系统范围.md`
- `docs/domain/业务规则.md`
- `docs/frontend/phase-2-5-backend-contract.md`
- `docs/frontend/page-component-map.md`
- `.scratch/mobile-ui-definition/pages.md`
- `.scratch/mobile-ui-definition/interaction-flows.md` 的 `F-GLOBAL-03`
- `openapi/backend-v2.json`
- `yoga-app-ui-guide (1).html` 仅作视觉参考
- `分步开发实施方案 (2).html` 仅作历史实现参考

## 必须成立的流程

1. 五角色从各自工作区进入同一 G05/G06；路由守卫和返回入口保持原角色工作区，不泄漏其他角色页面。
2. G05 首次读取 `/api/auth/profile/`，账号区只允许维护姓名与头像稳定引用；手机号、角色、公司、主门店等范围字段只读或不出现写入口。
3. 姓名/头像账号区与学员业务区分区保存；两个接口不是事务，必须分别显示提交中、成功、失败，不能宣称一次原子保存。
4. 学员登录后通过 `/api/students/` 解析本人档案，结果必须恰好一条；0 条或多条显示数据异常并禁止学员业务字段写入，不得擅自选第一条。
5. 学员只可保存性别、出生日期、紧急联系人、训练目标、偏好风格；健康说明、伤病史、禁忌事项只读，其他会员/归属/主要训练师/状态字段不可提交。
6. 出生日期不得晚于当前日期；400 字段错误回填对应分区并保留输入；403/404/409、网络和 5xx 使用安全、可理解的状态。
7. 头像仅允许 `purpose=avatar` 的单张私有图片上传，0 字节、类型、10 MiB、413、503 和网络失败有明确反馈；页面只提交稳定媒体引用，不提供永久 URL 文本框。
8. 头像上传成功但 profile 绑定失败时保留表单并允许放弃未绑定引用；放弃只调用通用 DELETE 清理当前用户尚未绑定的引用。绑定成功后的旧头像或移除头像必须通过 profile PATCH，不能调用通用删除端点。
9. 私有头像显示使用临时访问 URL；刷新/过期后可重新解析，技术引用和临时 URL 不泄漏为可编辑文本或日志。
10. 账号区保存成功后使用响应同步 auth store/global name/avatar；失败不得提前更新全局身份或伪造成功。
11. G06 修改密码需本地校验旧密码、新密码、确认密码，函数级防重复；失败保留页面与错误，成功后明确会话策略，不在日志/storage 中保存密码。
12. 退出登录清空 access/refresh、auth user 和业务缓存，回到 G02；并发 401 的全局处理仍保留来源，主动退出无需伪造来源恢复。
13. 所有写操作支持防重复、失败保留输入、离开前未保存确认；无伪数据、无技术 code/API/V2/HTTP 文案泄漏。
14. 自动化覆盖五角色入口、账号/学员分区、0/1/多档案、字段白名单、头像上传/绑定/放弃/移除、密码成功失败防重、退出清理及网络/权限/校验状态。

## 待前端交接

- 五角色进入 G05/G06、返回与退出的真实路由链。
- profile、student profile、avatar media、password 的实际 API 调用与精确请求体。
- 头像引用从选择、校验、上传、预览、绑定、放弃到移除的真实生命周期。
- auth store/global name 同步、学员档案 0/1/多条处理、分区保存和错误状态的源码/测试证据。
- 当前已知偏差、未覆盖分支及 maturity 判断。

## 审查结论

只读交接已完成。G05/G06 当前确实使用 LIVE-V2 端点并处于真实工作区路由中，但严格按本任务 14 条流程核对，尚不能判定验收通过。路由、基础请求体、学员档案唯一性判断和 auth store 成功同步已经存在；首次 profile 强制读取、分区错误状态、出生日期校验、头像绑定后的清理归属、密码函数级防重、未保存离开确认、业务缓存清理及完整自动化仍有明确缺口。

第一次审查：不通过。请只整改 F-GLOBAL-03，边界如下：

1. G05 每次首次进入都读取服务端 profile，再填账号表单；账号加载/保存与学员档案解析/保存拆成独立状态。学员列表响应必须总数恰好 1 且该条属于当前账号，0 条、多条或错配只禁用学员区，不得吞掉仍可用的账号区。
2. 账号区、学员区分别具备函数级防重、持久成功/失败提示和安全错误解析。400 `details.fields` 只对白名单字段回填；403/404/409/network/5xx 区分处理，后端 message/code 不直接进入 DOM。不要在本任务中全局改写其他页面的 `ConflictMessage` 语义，除非同步证明所有消费者兼容。
3. 学员 PATCH 继续只提交五个允许字段；展示服务端 `health_notes/injury_history/contraindications` 的只读真实内容。出生日期设置 `max=今天` 并在提交函数中硬校验不得晚于今天。
4. 三个写入口（账号、学员、密码）均加函数级硬防重并用并发测试证明单次请求；提交期间相应分区禁用。失败保留输入，成功使用响应刷新表单基线与 auth store，不做乐观伪成功。
5. 收紧头像生命周期：Uploader 必须让父页面在 profile PATCH 成功后把当前 reference 标为已绑定；已绑定头像随后移除/离开时绝不能调用通用 DELETE，只能由下一次 profile PATCH 提交空头像。PATCH 失败时未绑定引用保留并可显式放弃；放弃未绑定引用才调用 DELETE。补上传 0 字节/MIME/10 MiB、413、503、network 的安全文案，不显示后端技术 message/code。
6. 已绑定头像和新上传头像均只展示临时地址；图片加载失败或地址过期后可按 reference 重新解析。不得加入 URL/reference 文本框、日志或 storage。
7. G06 增加当前密码非空、新密码长度/确认、函数级防重和安全字段错误；成功清空页面密码、清 auth 会话并到 `/login`，失败保留页面和输入。主动退出只清登录会话与真实存在的登录态业务缓存；当前没有额外缓存时记录该事实，不得误删独立的注册查询 sessionStorage。
8. G05/G06 建立 dirty baseline、路由离开确认和 browser beforeunload 保护；保存成功后更新 baseline，主动改密成功/退出不弹未保存确认。确认离开后才清理仍未绑定的 session upload。
9. 补齐五角色共享入口/跨区拒绝、账号/学员分区、0/1/多/错配档案、精确白名单请求体、字段/权限/网络错误、头像上传绑定放弃移除与过期刷新、三写防重、密码会话策略、退出与 dirty guard 回归。完成后运行定向、全量、typecheck、build，精确证据写回本文件；不得进入 F-GLOBAL-04。

“统一业务缓存注册器”不是本轮要求：当前若确实只有 auth store，清理 access/refresh/user 即可；不要为满足文字新增无消费者的架构。

总控最终审查：通过。账号与学员非事务分区、本人档案唯一性、头像未绑定/已绑定生命周期、密码会话策略、主动退出和未保存保护均有源码与自动化证据，允许进入 F-GLOBAL-04。

## 真实路由与调用链

### 五角色入口、返回与退出

共享路由由 `frontend/src/router/index.ts` 的 `workspaceCommonRoutes()` 注册，G05/G06 都在原角色 Layout 内渲染：

| 角色 | G05 | G06 | 原工作区落点/返回入口 |
| --- | --- | --- | --- |
| super_admin | `/admin/profile` | `/admin/security` | `/admin/organizations` |
| company_admin | `/admin/profile` | `/admin/security` | `/admin/users` |
| store_manager | `/admin/profile` | `/admin/security` | `/admin/users` |
| trainer | `/trainer/profile` | `/trainer/security` | `/trainer/students` |
| student | `/student/profile` | `/student/security` | `/student/profile` |

- 三类管理员从 `AdminLayout.vue` 的账号导航进入，共享 admin 守卫和侧栏返回业务模块。
- trainer/student 从各自底部“我的”进入 G05，在账号导航中进入 G06；页面没有独立历史返回按钮，原 Layout 导航保持可用。
- 跨 `/admin`、`/trainer`、`/student` 区域访问会由全局守卫回当前角色 home，不会进入其他角色页面。
- G06 主动退出调用 `auth.logout()`，随后 `router.replace('/login')`；不保存 redirect，也不恢复主动退出前来源。

### G05 账号区与学员区

`frontend/src/views/common/ProfileView.vue` 当前调用链：

1. `onMounted(load)`。
2. `load()` 使用 `auth.user ?? await auth.fetchProfile()`；因此 auth store 已有 user 时不会再次执行 `GET /api/auth/profile/`，不满足“G05 首次必读服务端 profile”的严格要求。
3. 账号表单只包含姓名和头像；手机号、角色、公司、主门店、状态均没有写入口。
4. `saveAccount()` 调用 `authApi.updateProfile({ name: trimmedName, avatar: firstReferenceOrEmptyString })`，对应 `PATCH /api/auth/profile/`。成功响应直接赋给 `auth.user`，失败不会提前更新全局身份。
5. student 角色调用 `studentsApi.getList()`，对应无查询参数的 `GET /api/students/`；随后以前端 `item.account.id === profile.id` 过滤本人档案。
6. 匹配数恰好为 1 时填充学员表单；0 条或多条都会抛出“学员账号与档案关系异常”，不会擅取第一条。但当前会把整个 G05 置为 error，账号区也随之隐藏，而不是仅禁止学员业务区。
7. `saveStudent()` 调用 `studentsApi.update(student.id, { gender, birth_date, emergency_contact, training_goal, preferred_style })`，对应 `PATCH /api/students/{student_id}/`。请求体没有会员、归属、主要训练师、状态或健康敏感字段。
8. 健康说明、伤病史和禁忌事项只显示一条“由授权员工维护”的说明，没有展示服务端真实内容的只读视图。

账号区与学员区是两个独立 `<form>`、两个独立提交函数以及两个 submitting 状态，未伪装成数据库原子保存；但两区共用一个页面级 `error`，成功只有 Toast，尚未形成明确、持久的分区成功/失败状态。

### 头像完整生命周期

当前 `PrivateImageUploader.vue` + `media.ts` 的真实行为：

1. G05 固定传 `purpose="avatar"`、`max-count="1"`，没有永久 URL 或媒体引用文本框。
2. 文件选择后创建本地 `blob:` 预览；只接受 JPEG/PNG/WebP，拒绝 0 字节及大于 10 MiB 文件。
3. 合法文件调用 `POST /api/media/images/`，FormData 包含 `file` 与 `purpose=avatar`；G05 不传 `company_id`。
4. 上传成功后保存响应中的稳定 `reference`，预览使用响应中的临时 `thumbnail_access_url`；保存账号时只把稳定 reference 放入 profile PATCH。
5. 已有头像 reference 会调用 `GET /api/media/access/?reference=...` 解析临时缩略图。Profile 使用的 Uploader 没有按 `expires_at` 定时刷新，也没有图片加载失败后的重新解析；`PrivateMediaImage.vue` 虽具备刷新逻辑，但 G05 未使用它。
6. 上传成功、profile PATCH 失败时，reference 和表单仍保留；用户点击移除会调用通用 DELETE 放弃当前 session 上传的未绑定引用。
7. 未保存离开时 `onBeforeUnmount` 会自动尝试 DELETE 所有 `sessionUpload` 引用，没有先做未保存离开确认。
8. profile PATCH 绑定成功后，Uploader 没有把该 entry 的 `sessionUpload` 标记为 false。随后点击移除或组件卸载仍会错误尝试通用 DELETE；严格合同要求已绑定头像只能通过 profile PATCH 移除，当前生命周期未闭环。
9. 初始已绑定头像的 entry 没有 `sessionUpload`，点击移除只更新表单，后续 profile PATCH avatar 空字符串；这一条路径不会调用通用 DELETE，语义正确。

上传错误处理当前也不完整：413 有本地兜底文案，但若后端提供 `error.message` 会优先显示原始 message；503、网络失败都退化为“上传失败”，没有明确区分。上传器没有技术 reference/URL 输入框，也没有主动日志输出。

### G06 密码与主动退出

- `authApi.changePassword(current, next)` 精确提交 `{ current_password, new_password }` 到 `PATCH /api/auth/password/`。
- 本地只检查新密码至少 8 位和两次一致；`current` 依赖 HTML required，`submit()` 本身没有非空硬校验。
- `submit()` 开头没有 `if (submitting) return`，只有按钮 disabled，不能证明并发触发仅一次请求。
- 失败保留三个密码输入和当前页面；成功 Toast 明确“请重新登录”，随后清除 auth 会话并进入 `/login`。
- 密码没有写入 localStorage/sessionStorage 或日志，但成功前也没有主动清空页面内 reactive 密码值，依赖页面卸载回收。
- 主动退出和改密成功都会清除 access、refresh 与 `auth.user`；目前只有 auth Pinia store，没有统一业务缓存注册/清理机制，注册查询等 sessionStorage 项也不会随主动退出清理。

## 14 条只读核对结果

| # | 结果 | 证据与偏差 |
| --- | --- | --- |
| 1 | 基本成立 | 三套 Layout 共享 G05/G06，区域守卫阻止跨角色；返回依赖 Layout，无页面级返回。 |
| 2 | 部分成立 | 账号只写 name/avatar；但已有 `auth.user` 时 G05 跳过首次 GET profile。 |
| 3 | 部分成立 | 两区独立请求和 submitting；错误共用，成功仅 Toast，分区结果不完整。 |
| 4 | 部分成立 | 0/多条拒绝且不取第一条；异常同时禁用账号区，没有 0/多条专属状态。 |
| 5 | 部分成立 | PATCH 白名单准确；三项健康信息未提交但也未展示真实只读值。 |
| 6 | 不成立 | birth_date 无“不得晚于今天”校验；无 400 字段回填，403/404/409/network/5xx 未形成安全分区状态。 |
| 7 | 部分成立 | avatar 单张、purpose、MIME、0 字节、10 MiB 已实现；413/503/network 反馈不完整且可能显示后端 message。 |
| 8 | 不成立 | 未绑定引用可放弃；绑定成功后仍可能调用通用 DELETE。 |
| 9 | 部分成立 | stable reference 与临时 access URL 已分离；G05 Uploader 不会按过期时间刷新。 |
| 10 | 成立主路径 | profile PATCH 成功后以响应更新 `auth.user`；失败不提前同步。 |
| 11 | 不成立 | 改密请求体和重登录策略正确；函数级防重及当前密码硬校验缺失。 |
| 12 | 部分成立 | access/refresh/user 清理且回 G02；没有统一业务缓存清理证明。 |
| 13 | 不成立 | 三个写函数都缺函数级硬短路；没有未保存离开确认；共享 ConflictMessage 会渲染技术 code。 |
| 14 | 不成立 | 没有覆盖完整 G05/G06 行为和关键分支的自动化。 |

## 错误呈现与技术信息

- Profile 的 load 状态只有 `loading/ready/error`，没有独立 empty/forbidden；0/多档案使用 generic error。
- `ConflictMessage.vue` 对 Axios 错误直接显示后端 `error.message`，并把 `error.code` 渲染在 `<code>` 中，违反“不泄漏技术 code/API/V2/HTTP 文案”的验收要求。
- Account 与 Student 保存没有 400 `details.fields` 白名单回填；错误输入虽通常保留，但用户无法知道具体所属字段。
- 403 和 409 有不同标题；404、network、5xx 没有完整、安全、分区明确的交互。
- `ProfileView.vue`、`SecurityView.vue` 均没有 `onBeforeRouteLeave`、`beforeunload` 或 dirty-state，因此不存在未保存离开确认。

## 现有自动化证据

本轮只读运行以下测试，结果为 5 files / 39 tests passed：

- `frontend/tests/router-auth.test.ts`：验证 G05/G06 在 admin/trainer/student Layout 内，以及 student 可进入 `/student/profile`；没有逐一验证五角色进入 G05/G06 和返回。
- `frontend/tests/global-ui-foundation.test.ts`：冻结五角色 home 和共享组件基础状态；没有 G05/G06 写流程。
- `frontend/tests/auth-store.test.ts`：覆盖 token/profile 恢复及 `logout()` 清理 access/refresh/user。
- `frontend/tests/private-media-uploader.test.ts`：仅覆盖多文件部分成功与已有 reference 获取临时缩略图；未覆盖 avatar 专用限制、绑定失败/成功、放弃、已绑定移除及过期刷新。
- `frontend/tests/student-api.test.ts`：覆盖通用 students PATCH 路径，但测试 payload 是会员余额调整，不是 G05 学员自维护白名单。

当前没有 ProfileView/SecurityView 专属行为测试；未覆盖 0/1/多档案、两区精确请求体、出生日期、400/403/404/409/network/5xx、三类保存防重、auth store 姓名/头像失败边界、头像绑定生命周期、密码成功失败防重、主动退出业务缓存和未保存离开确认。

## Maturity 结论

- 文档与 page registry 当前将 G05/G06 标为 `LIVE-V2`，相关 profile/password/student/media 端点也确实 LIVE。
- 这不是 TARGET 占位页面，不能回退成“暂未开放”；但“端点 LIVE”不等于本任务 14 条交互闭环已验收。
- 当前准确结论应为：**真实 API 已接入、页面可达，但 F-GLOBAL-03 严格闭环未通过**。需要审查窗口据上述缺口发出整改项后才能维持已验收的 LIVE 页面结论。

## Comments

- 2026-08-26：F-GLOBAL-02 已经总控独立复验通过，开始 F-GLOBAL-03；当前仅记录验收合同，未授权修改业务代码或进入下一功能。
- 2026-08-26：前端总控完成只读交接并写回真实源码/测试证据；未修改业务代码，未进入 F-GLOBAL-04。相关现有测试 5 files / 39 tests passed，但严格 14 条闭环仍有明确偏差，等待审查窗口判定整改范围。
- 2026-08-26：总控第一次审查不通过，已冻结九项整改边界；明确不要求虚构业务缓存架构，也不允许主动退出误删独立注册查询凭据。
- 2026-08-26：F-GLOBAL-03 九项整改已完成，未进入 F-GLOBAL-04。`ProfileView.vue` 现在首次强制刷新 profile，并将账号区与学员区的加载、保存、成功和失败完全分离；学员响应必须总数恰好为 1 且归属当前账号，异常只阻断学员区。账号 PATCH 仅 `name/avatar`，学员 PATCH 仅五个本人可维护字段，出生日期具有 `max=今天` 与提交函数硬校验，健康说明/伤病史/禁忌事项展示为真实只读值。三个写入口均有函数级防重，400 字段错误仅按各区白名单回填，403/404/409/network/5xx 使用安全文案且不渲染后端 code/message。
- 2026-08-26：头像生命周期已闭环。`PrivateImageUploader.vue` 区分 bound 与本次 session 未绑定上传；profile PATCH 成功后由父页面调用 `markBound()`，后续移除或卸载不会调用通用 DELETE。绑定失败保留未绑定引用，只有显式放弃或确认离开后才 DELETE；已有与新上传头像均使用临时访问地址，过期定时刷新或图片加载失败时重新解析。新增 0 字节、MIME、10 MiB、413、503、network 安全反馈回归。
- 2026-08-26：`SecurityView.vue` 已增加当前密码、新密码长度和确认密码的函数硬校验与防重；失败保留输入，成功清空表单、绕过 dirty 提示、清除 access/refresh/user 并返回 `/login`。主动退出同样仅清真实 auth 会话，不删除独立注册查询 sessionStorage。G05/G06 均使用 dirty baseline、路由离开确认与 `beforeunload`；保存成功更新 baseline，主动退出和改密成功不误拦。
- 2026-08-26：新增 `frontend/tests/profile-security-flow.test.ts` 29 项与扩充 `frontend/tests/private-media-uploader.test.ts` 至 9 项，覆盖五角色入口/跨区拒绝、分区状态、0/1/多/错配档案、字段白名单、错误矩阵、三写防重、头像绑定/放弃/移除/临时地址重取、密码与退出、dirty guard。定向结果 2 files / 38 tests passed；全量结果 27 files / 254 tests passed；`npm run typecheck` 通过；`npm run build` 通过（Vite 7.3.6，647 modules transformed）。当前实现继续保持 G05/G06 `LIVE-V2`，现提交审查窗口复核。
- 2026-08-26：总控独立复验通过：定向 2 files / 38 tests、全量 27 files / 254 tests、typecheck、production build 全部成功，Vite 7.3.6 / 647 modules。直接挂载用例会产生 Vue Router 的非活动 route-record 警告，但真实 dirty 导航另有通过 RouterView 的集成用例，不影响功能结论。F-GLOBAL-03 正式通过。
