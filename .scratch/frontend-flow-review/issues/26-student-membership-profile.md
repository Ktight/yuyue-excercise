# 26 学员会员权益与个人资料

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 功能范围

- 页面：S13 `/student/membership`；G05 `/{admin|trainer|student}/profile`
- 能力：学员只读查看本人当前会员权益及不可变审计；五角色维护本人账号姓名/单张私有头像，学员另维护允许自改的业务字段并只读查看专业健康字段
- 当前基线：S13、G05 均为 `LIVE-V2`
- 不在本任务：G06 账号安全、G07 提醒、购买/续费/退款/转赠、管理员 ADM22 权益调整、训练师代改专业字段、修改 maturity/pageRegistry/docs/domain

## 权威输入

- `.scratch/mobile-ui-definition/pages.md:73,94,106,250,261,263,306`
- `.scratch/mobile-ui-definition/backend-ui-input.md:93-103,149-150`
- `docs/frontend/page-component-map.md:61,98,149,155`
- `docs/frontend/phase-2-5-backend-contract.md:33,84-94,119`
- `openapi/backend-v2.json` 的 `/api/auth/profile/`、`/api/students/`、`/api/students/{student_id}/`、`/api/students/{student_id}/membership-changes/`、私有媒体合同
- 已封存 task01 的会话/来源恢复、task20 的本人 StudentProfile 身份模型、task23/24 的私图与 runtime 防御；不得用其它页面测试替代 G05/S13 真实组件复验

## 冻结验收要求

1. S13 mount/load/retry 具有 active student 函数硬门槛；其余四角色或 disabled student 直挂/直调对 students/membership-changes 零请求。
2. S13 先完整解析唯一 active 本人 StudentProfile：account id 等于登录账号、company 一致、profile/account 均 active；账号 id 不等于 StudentProfile id，审计查询只使用确认后的 profile id。
3. 当前权益 runtime 验证 kind、真实 starts_on/expires_on、顺序、非负整数 balance、validity_status；状态与上海今天及合同口径一致，不能只信任字符串。
4. 余额展示严格按 kind：count 为次数、stored_value 为人民币分、月/季/年卡 balance 必须为 0 并显示按有效期使用；未知/不一致事实不得进入正常卡片。
5. membership changes 完整消费分页；逐项验证 id/company/student/change_type/reason/operator/changed_at/before/after snapshot，重复与异常隔离，稳定倒序；不显示内部 id、技术枚举或后端动态错误。
6. 审计创建/前后快照需和当前 student/company 交叉一致；当前权益必须能与最新合法审计 after snapshot 收敛，矛盾时不得把两者都当正常事实。
7. S13 profile 与审计分区独立 loading/error/retry/generation/single-flight；辅助失败不抹掉合法权益，后台失败/非空全异常保留旧合法审计，权威空才显示真实空。
8. S13 全程只读：没有购买、续费、退款、转赠、权益编辑、审计编辑/删除或任何业务写请求；不得客户端推算预约预占或可用余额。
9. G05 五角色 mount/load/retry/save 均校验当前 active actor；账号区只调用 GET/PATCH `/api/auth/profile/`，响应 runtime 验证 id/company/role/status 与当前会话一致。
10. G05 账号编辑仅 name 与单张 avatar；name 去空白非空、长度与安全字符函数校验；PATCH changed-only，零变化零请求，提交 single-flight，写前重读当前 profile 并拒绝身份/角色/company/status 变化。
11. 头像必须使用 `purpose=avatar` 私有上传；单图、MIME/大小/临时引用、失败保留、删除/替换、busy 锁、写成功 markBound；永久 URL/自由文本框/技术 reference 不可见。
12. G05 PATCH 2xx 响应纵深验证同一 active actor及精确变更；异常响应不得写 Pinia/DOM/baseline、不得提示成功；404/409/network 安全收敛并保留草稿。
13. 非 student 的 G05 不请求 students、不显示学员字段；student 先验证唯一本人 profile 后才显示业务区。
14. 学员可写字段仅 gender、birth_date、emergency_contact、training_goal、preferred_style；health_notes/injury_history/contraindications 只读，company/home_store/primary_trainer/membership/account/status 等不得提交。
15. 学员字段具备真实日期、枚举、长度/安全文本校验；PATCH changed-only，零变化零请求，函数防重；写前 GET 重读本人 profile/权限/status，冲突或身份漂移零写。
16. 学员 PATCH 2xx 响应完整验证同一 id/account/company 与只读专业/归属/权益事实未越权变化；仅成功后更新 baseline。异常 2xx、400 fields、403/404/409/network 均不得假成功并保留草稿。
17. G05 账号与学员分区独立 loading/error/retry/save；账号成功不被学员失败误报，反之亦然。route reuse/角色变化清理旧身份、旧草稿、错误与迟到响应。
18. 两个保存分区共用明确页面 dirty/离开保护；保存中、媒体 busy、重读期间锁相应控件，旧 finally 不得解锁新操作。
19. 400 字段错误只按白名单映射到字段；403/404/409/network/5xx 使用稳定中文，动态 message/code/details/HTML、HTTP/API/OpenAPI/V1/V2、G05/S13、内部 id 不进入 DOM。
20. 自动化覆盖五角色、本人身份、权益种类/状态/审计 parser、分页/重复/异常/空/竞态、G05 exact changed-only payload、写前事实、异常 2xx、route reuse、私有头像、独立分区、无越权字段和零额外写。
21. 375×812 有数据 student 人工验收：顶部/底栏、权益卡与长审计、账号/学员分区、头像上传、键盘/触控、dirty 离开确认、partial/error/empty、无横向滚动。无合法 student 会话时明确待人工补证，不切号、不输入凭据、不用空态冒充。

## 执行边界

先只读交接当前真实逻辑、后端合同、已有测试与 P0/P1/P2；禁止修改业务代码/测试/maturity/pageRegistry/docs/domain，禁止进入 G06/G07 或管理员/训练师其它功能。交接必须写回本文件后停止，等待总控独立审查与定向整改边界。

## 前端只读现状交接（2026-08-28）

### 审查范围与结论

- 本轮只读检查了 S13、G05、相关 API 包装器、共享头像上传器、路由、后端实现、OpenAPI 和现有测试；未修改业务代码、测试、maturity、pageRegistry 或 `docs/domain/**`。
- 当前注册表与路由均把 G05、S13 标为 `live`：`frontend/src/router/pageRegistry.ts:23,107`，G05 三工作区子路由在 `frontend/src/router/index.ts:169-173`，S13 组件映射在 `frontend/src/router/index.ts:111`。权威总览也写为 `LIVE-V2`：`.scratch/mobile-ui-definition/pages.md:73,106,250`、`docs/frontend/page-component-map.md:98`。
- 只读成熟度判断：路由和基础调用已真实接入，但按本任务 21 条冻结验收，**当前实现不满足 LIVE-V2 的纵深质量门槛**。S13 缺本人/权益/审计 runtime、安全分区和竞态；G05 缺 actor/响应纵深、changed-only、写前重读和 route generation。建议保持现有 maturity 不动，等待总控下发定向整改后再独立封存。

### 权威后端与 OpenAPI 合同

1. `GET /api/auth/profile/` 返回 `V2User`；`PATCH /api/auth/profile/` 只接受可选 `name`（1–100）和 `avatar`（最多 1024），返回 `V2User`。`V2User` 必含 `id/mobile/name/avatar/role/company_id/primary_store_id/status` 且 `additionalProperties=false`。后端实现见 `backend/interfaces/api/v2/auth_views.py` 的 `V2ProfileView`，序列化见 `backend/interfaces/api/v2/auth_serializers.py` 的 `serialize_v2_user`。
2. `GET /api/students/` 的查询参数仅 `q/home_store_id/primary_trainer_id/membership_status/page`；学员角色后端按 `account_id=actor.id` 限定范围，证据为 `backend/application/queries/v2_students.py:17-67`。`GET/PATCH /api/students/{student_id}/` 为详情与部分更新；更新 serializer 允许的字段比学员自助范围更宽，前端仍必须按权限矩阵只发五个自助字段。
3. StudentProfile 序列化包含 `id/company_id/account/home_store/primary_trainer/status/membership` 等；权益包含 `kind/starts_on/expires_on/balance/validity_status`。后端派生顺序为 expired、not_started、7 日内 expiring、active，代码见 `backend/interfaces/api/v2/student_views.py:24-31,50-87`；领域冻结顺序和上海自然日口径见 `docs/domain/业务规则.md:58-65`。
4. `GET /api/students/{student_id}/membership-changes/` 只允许 `page`，后端先以 `visible_students()` 鉴权，再分页返回审计。当前响应字段是 `id/kind/before_snapshot/after_snapshot/reason/actor/operated_at`，见 OpenAPI `V2MembershipChange` 和 `backend/interfaces/api/v2/student_views.py:160-178`。后端查询目前按 `operated_at,id` **升序**，见 `backend/application/queries/v2_students.py:70-75`。
5. 本任务第 5 条使用的 `company/student/change_type/operator/changed_at` 与当前字面 OpenAPI 不一致：当前 API 没有逐条 `company_id/student_id`，名称是 `kind/actor/operated_at`。前端可以验证 endpoint 所属的已确认 student、快照和值域，但无法仅凭当前响应逐条验证缺失的 company/student 字段。若该项仍是硬验收，需后端合同先补字段；前端不能自行发明。
6. 私有头像：`POST /api/media/images/` 接受单图、`purpose=avatar`，JPEG/PNG/WebP，文件大于 0 且不超过 10 MiB；`GET /api/media/access/?reference=...` 返回短期地址；`DELETE /api/media/images/?reference=...` 只放弃当前上传者尚未绑定的引用。客户端不得传 `object_id`。

### 当前真实调用链

#### S13 `/student/membership`

1. 路由只允许 `student`，组件为 `frontend/src/views/student/Membership.vue`。
2. `onMounted(load)` → `useCurrentStudent().loadCurrentStudent()` → `studentsApi.getList()` → `getAllPages('students/')`；只检查结果数组长度恰好为 1，随后直接把第一项当本人档案。
3. 取得 profile 后调用 `membershipChangesApi.getList(profile.id)` → `getAllPages('students/{profile.id}/membership-changes/')`，因此确实使用 StudentProfile id 而非账号 id，且包装器会沿分页读取完所有页。
4. 页面直接以类型表显示卡种/状态；次卡显示次数，储值卡按分除以 100 后格式化人民币，期限卡显示“按有效期使用”。审计由 `MembershipChangeTimeline.vue` 原顺序渲染。
5. 页面没有任何表单、购买、续费、退款、转赠、编辑或删除请求；明确说明不推算预约预占。

#### G05 `/{admin|trainer|student}/profile`

1. 五角色分别由三工作区子路由进入同一 `ProfileView.vue`。路由守卫限定工作区角色，但组件函数自身没有 active actor 门槛。
2. `onMounted(load)` 先执行 `auth.fetchProfile()` → `GET auth/profile/`；store 在任何组件校验前直接以响应覆盖 `auth.user`。随后填充账号表单和 baseline。
3. 只有 profile 响应的 role 为 student 时才执行 `studentsApi.getList()`。列表必须恰好 1 条且 `row.account.id===profile.id`；否则只把学员区置 error，账号区仍 ready。
4. 账号保存：只校验 trim 后非空；总是 `PATCH auth/profile/`，body 固定同时发送 `{name, avatar}`，即使零变化。成功响应直接写入 Pinia、DOM、baseline，再对当前头像 `markBound()`。
5. 学员保存：只硬校验出生日期字符串不晚于页面 `today`；总是 `PATCH students/{id}/` 并同时发送五字段 `gender/birth_date/emergency_contact/training_goal/preferred_style`。健康说明、伤病史、禁忌事项仅展示，不进入 payload。
6. `savingAccount`、`savingStudent` 提供各自函数防重；账号按钮还受 `mediaBusy` 限制。`accountDirty/studentDirty/pageDirty` 配合 `useUnsavedChangesGuard()` 提供 route leave 与 `beforeunload`，保存成功更新对应 baseline。

### 21 条冻结验收逐项核对

1. **P0 不通过**：S13 仅依赖路由 meta；`load()` 与 `loadCurrentStudent()` 没有函数级 active student 门槛。四个非学员角色或 disabled actor 直接挂载/直调仍会发 students 请求。
2. **P0 不通过**：`useCurrentStudent.ts:10-20` 只验 cardinality，不验 actor role/status、profile/account active、account id、company。profile/account disabled 和错租户对象可进入 DOM。
3. **P0 不通过**：没有权益 runtime；未知 kind/status、伪日期、逆序日期、负数/小数余额均可进入正常卡片，也没有按上海今天复算并核对 `validity_status`。
4. **P0 部分通过**：正常合法值的三类显示方式正确；但期限卡余额非 0、未知 kind、非整数余额不会被拒绝，未知 kind 甚至可能显示空标签并仍正常渲染。
5. **P0/P1 不通过且有合同缺口**：分页包装器会读完各页，但没有 envelope/item runtime、重复隔离、稳定倒序或异常项隔离；服务端当前升序，组件也不排序。内部 id 不显示，但未知枚举以“未知类型”呈现，动态 reason/operator 名称原样进入 DOM。当前 API 缺逐条 company/student 字段，详见上方合同差异。
6. **P0 不通过**：不验证快照 schema、日期/余额/card 规则，也不将最新合法 after snapshot 与当前权益收敛；矛盾事实会同时作为正常卡片和正常审计出现。
7. **P0 不通过**：profile 与审计用一个合并 loading/error 显示；审计失败会隐藏已合法加载的权益。无 retry、generation、single-flight、后台保旧、权威空与全异常区分。`load()` 再次执行前也不清 `changeError`。
8. **通过**：S13 只读，零业务写，不推算预约预占或可用余额。现有测试仅证明 DOM 无 button/form 和说明文案。
9. **P0 不通过**：G05 没有函数级 active actor 校验。`auth.fetchProfile()` 先覆盖缓存 actor，使组件无法比较响应与原会话 id/role/company；异常或 disabled 2xx 可进入表单。
10. **P0 不通过**：name 只有 trim 非空和 HTML maxlength，无函数级长度/字符校验；不是 changed-only，零变化也 PATCH；没有写前 GET 与 actor 漂移拒绝。账号保存单飞已实现。
11. **基本通过但需回归**：`purpose=avatar`、max 1、MIME/0–10 MiB、临时引用、失败保留、显式放弃未绑定引用、成功 markBound、已绑定移除不通用 DELETE 都已实现；无永久 URL 文本框或 reference 展示。共享上传器 `resolvePreview()` 仍只信 access 响应字段且可能为异常 expiry 建 timer，但该共享纵深不宜在本任务擅改。账号 fieldset 在媒体 busy 时未整体 disabled，不过上传器自身通过 busy/disabled 与按钮锁住保存。
12. **P0 不通过**：账号 PATCH 2xx 未验证 id/company/role/status、精确字段和 avatar；直接写 Pinia/DOM/baseline并提示成功。404/409/network 会保留草稿并显示安全状态文案，但没有权威收敛。
13. **部分通过**：非 student 的合法 profile 响应不会请求 students，模板不显示学员区；student 只检查唯一且 account id 相同，未完整验证 profile。
14. **通过（payload 边界）**：学员只发送冻结五字段；健康三字段只读；归属、权益、状态等未提交。
15. **P0 不通过**：gender 依赖 select，日期只做字符串未来比较；无真实日历、上海 today、字段长度/安全文本函数校验；非 changed-only，零变化会写；有函数单飞但没有写前 GET/身份权限/status 复核。
16. **P0 不通过**：学员 PATCH 2xx 没有校验 student/account/company、只读专业字段/归属/权益不变，直接替换对象和 baseline并提示成功。400 只映射白名单字段，但会原样显示后端字段 message；403/404/409/network 保草稿且状态文案安全。
17. **P1 部分通过**：student 读取失败不会抹掉账号 ready；但首次 account 失败导致 student 分区不加载，账号/学员没有独立 retry 按钮，student error 区也没有 retry。无 route reuse/角色变化 watch、generation 或迟到响应废弃，旧身份/草稿可跨角色复用。
18. **P1 部分通过**：两个 baseline 共同驱动离开保护，两个保存各自单飞；媒体 busy 阻止账号保存。缺写前重读锁与 generation，旧 `finally` 可错误释放新一代操作；保存期间并非所有相关控件都按完整事实锁定。
19. **P1 部分通过**：403/404/409/network/5xx 页面级文案固定且不展示 code；但 400 字段 message 在 `profileSecurityError.ts:17-24` 原样进入 DOM，可泄漏动态技术字符串/HTML 文本。S13 的审计 reason/operator 也未做 runtime/安全边界。
20. **P1 不通过**：现有 G05 测试覆盖基础五角色路由、0/1/多/错配、分区 loading、保存防重、精确五字段、基础错误、头像生命周期和 dirty；S13 只有一个基础 smoke。缺 actor/响应 runtime、权益五种卡/派生状态、分页/重复/异常/收敛、latest-wins、changed-only、写前事实、异常 2xx、route reuse、disabled/四非学员零请求等真实组件回归。
21. **P2 人工待验**：当前没有可接管的 student 有数据会话；遵守边界未登出 company_admin、未切号、未输入凭据。375×812 的长审计、头像、键盘/触控、dirty、partial/error/empty 和横向滚动仍需合法 student 会话人工补证，不能用空态代替。

### 现有自动化证据

- `frontend/tests/profile-security-flow.test.ts:58-154,185-213`：覆盖首次 profile、学生 cardinality/account 匹配、两个 loading、基础安全错误、账号/学员单飞、固定全字段 payload、头像未绑定/已绑定生命周期、dirty 和五角色路由。若干断言反而固化了当前“总是发送完整 name/avatar 或五个学员字段”的行为，不是本任务要求的 changed-only。
- `frontend/tests/student-pages.test.ts:212-223`：S13 只证明读取当前学员、调用审计、显示 `18 次`、只读文案及无按钮/表单；没有 S13 专项 runtime/错误/竞态测试。
- `frontend/tests/private-media-uploader.test.ts`：覆盖逐图部分成功、临时地址、markBound、放弃未绑定、文件类型/大小、图片错误重签。
- `frontend/tests/media-api.test.ts`：覆盖 `/api/media/images/`、`/api/media/access/`、discard 的字面合同。
- `frontend/tests/router-auth.test.ts:130-140,163-184,284-290`：覆盖 G05/S13 路由、角色与 maturity，但不替代组件函数纵深。
- 本轮独立命令：`npm.cmd test -- --run tests/profile-security-flow.test.ts tests/student-pages.test.ts tests/private-media-uploader.test.ts tests/media-api.test.ts tests/router-auth.test.ts --reporter=dot`。
- 结果：**5 files / 70 tests passed**。有 Vue Router 的 direct-mount `onBeforeRouteLeave` warning 和部分 Vant stub warning，但无失败；这些 warning 也说明部分测试并未通过真实 `<router-view>` 验证离开守卫。

### 缺口分级汇总

- **P0**：S13 active student/本人 runtime、权益 runtime、审计 parser/倒序/收敛、独立状态与竞态；G05 actor/响应 identity、changed-only、写前 GET、字段函数校验、异常 2xx；学员 PATCH 只读事实不变验证。另有审计 API 缺逐条 company/student 字段的合同阻塞。
- **P1**：route reuse/generation、独立 retry、后台保旧、旧 finally、400 动态字段 message、安全审计文本和完整自动化。
- **P2**：375×812 student 有数据人工视觉与交互验收。

### 本轮遗留与交接边界

- 未运行或修改业务实现；未改任何 maturity、pageRegistry、权威文档或测试。
- 未进入 G06/G07 或其它功能。
- 等待总控独立审查后下发 task26 的定向整改范围；若要求审计逐条验证 company/student，需先明确是扩展 OpenAPI/后端响应，还是把前端验收改为 endpoint-scope + 已确认 profile 的交叉验证。

## 总控第一次整改边界（2026-08-28）

只读结论成立，授权仅整改 task26 的 S13 与 G05；不得修改后端/OpenAPI，不得进入 G06/G07、ADM22 或训练师其它功能，不改 maturity/pageRegistry/docs/domain。

第 5/6 条按当前真实合同收敛：`V2MembershipChange` 没有逐条 `company_id/student_id`，前端不得发明字段；以“已确认本人 StudentProfile id 的嵌套 endpoint + 审计 id/kind/actor/operated_at/before/after runtime + 当前权益与按 operated_at/id 确认的最新合法 after snapshot 一致”作为纵深证据。自由业务 reason 与 actor name 只有通过长度/字符安全 parser 后才可显示。

实现需完整收口：

- S13 active student/本人 profile/权益/审计 runtime；五类卡与上海状态口径；完整分页后的重复/异常隔离与稳定倒序；当前权益和最新审计收敛；profile/审计独立 loading/error/retry/generation/single-flight，后台保旧与权威空；严格零业务写。
- G05 保持五角色共享页面，但增加 active actor 与 GET/PATCH 响应 identity 防御；账号、学员两分区独立 generation/retry，route/actor reuse 清旧；账号和学员均 changed-only、零变化零写、函数校验、写前权威重读、2xx 纵深验证、异常/冲突保草稿；不得让 `auth.fetchProfile()` 在校验前污染当前 actor。
- 头像继续复用既有 `PrivateImageUploader` 的 avatar 单图生命周期，只补本页对 media busy、提交 identity、异常响应、markBound 时机和真实组件回归；不要借 task26 扩改共享媒体模块。
- 先以真实组件补 RED，再实现 GREEN；旧测试若固化“每次整包 PATCH”，应改为精确 changed-only 语义。完成后运行专项、相关、全量、typecheck、build并停止等待独立复验。

## 第一次整改交接（2026-08-28）

### TDD 证据

- 公开测试接缝按任务冻结为 S13/G05 真实组件、现有 API 包装器和用户可见状态；没有对组件私有函数做实现耦合断言。
- RED：新增 `frontend/tests/student-membership-profile-flow.test.ts` 后首次运行得到 **1 file / 14 tests failed**。失败覆盖非学员/disabled 零请求、本人身份、权益/审计 parser、审计失败保留权益、审计收敛、账号/学员 changed-only、写前事实、异常 2xx 和函数校验；失败均来自整改前真实组件行为。
- GREEN：逐条实现后扩展到 **1 file / 21 tests passed**，补齐五类权益及上海派生状态、后台审计失败保旧、权威空清旧、四非 student 的 G05 零 students 请求、actor reuse 与迟到响应隔离。

### 修改文件

- `frontend/src/utils/profileMembershipRuntime.ts`（新增）：task26 局部 runtime。包含 active actor identity、真实日期/上海今天、StudentProfile/权益/审计/snapshot parser、重复隔离和倒序、当前权益与最新合法 after 收敛、账号/学员 changed-only payload、函数字段校验及学员不可变事实比较。
- `frontend/src/views/student/Membership.vue`：S13 改为函数级 student 门槛；profile/audit 独立状态、single-flight、generation、retry/refresh；合法旧事实后台保留，权威空清除；权益变化时不复用旧审计；异常/重复审计隔离且零业务写。
- `frontend/src/views/common/ProfileView.vue`：不再调用会先污染 Pinia 的 `auth.fetchProfile()`；GET 响应先按当前 actor identity 验证。账号/学员分区具有独立 load/retry/generation；actor 变化清旧并废弃迟到响应；两种保存均 changed-only、零变化零写、写前权威 GET、异常 2xx 防假成功、草稿保留、generation-safe finally。
- `frontend/tests/student-membership-profile-flow.test.ts`（新增）：task26 真实组件专项。
- `frontend/tests/profile-security-flow.test.ts`：把旧“每次整包 PATCH/直接显示后端字段 message”断言更新为 changed-only 与固定安全字段文案，并为学员写前详情 GET 提供权威 fixture。
- `frontend/tests/student-pages.test.ts`：S13 基础测试允许只读 GET 刷新按钮，继续断言无 form。

### S13 整改结果

1. `loadProfile/loadAudit` 都先验证 `auth.user` 是 active student；四个非学员角色和 disabled actor 直接挂载零 students/audit 请求。
2. 唯一本人 StudentProfile 同时验证 profile id、actor account id、company、profile/account active、归属/基本字段和权益 runtime；审计只使用确认后的 profile id。
3. 权益验证五类 kind、真实日期/顺序、非负整数 balance、期限卡 balance=0，并按上海 today 与后端 `< today+7` 口径复核 `validity_status`。未知/矛盾事实不进入正常卡片。
4. 审计沿既有 `getAllPages` 完整分页；当前合同下验证唯一正整数 id、kind、safe reason、actor、operated_at、before/after snapshot。重复 id 的所有副本均隔离，不任取一个；合法记录按 operated_at/id 稳定倒序。
5. 当前权益必须等于最新合法审计 after；不一致时审计进入不可确认错误，正常审计卡不展示。权威 `[]` 才清空；后台网络失败或非空全异常保留与当前权益绑定的旧合法审计并提供重试。
6. profile/audit loading、refreshing、error、retry 与 generation 分离；actor 变化清除旧身份，旧 promise/finally 不能写入或解锁新一代。
7. S13 仍只有 GET：无购买、续费、退款、转赠、权益/审计写入口，不推算预占或可用余额。

### G05 整改结果

1. 五角色均须 active actor 才能调用 profile；GET/PATCH 响应校验 id/mobile/role/company/primary store/status 与当前会话一致。首次 GET 验证前不写 Pinia。
2. 非 student 不调用 students；student 必须通过唯一 active 本人 profile runtime 后才显示业务区。账号与学员加载/错误/重试/保存相互独立。
3. 账号只允许安全的 1–100 字符 name 和单张 avatar；payload 仅含真正变化字段，零变化零 PATCH。写前再次 GET profile 并拒绝 identity 或服务端 baseline 漂移。
4. 账号 PATCH 2xx 必须是同一 actor，且 changed 字段等于提交值、未改字段等于 preflight；异常响应不写 Pinia/DOM/baseline、不 markBound、不提示成功。网络/404/409 等保留草稿。
5. 头像继续复用原 `PrivateImageUploader`；本页仅把 media busy 纳入 fieldset/提交锁，并把 markBound 严格放在响应验证成功之后。未修改共享媒体组件。
6. 学员字段函数校验 gender、真实出生日期与上海 today、冻结长度和不安全字符；changed-only payload 只可能含五个自助字段。
7. 学员写前先 GET actor profile，再 GET 当前 student detail；验证 identity/status、editable baseline 和全部不可变事实。PATCH 2xx 再验证 student/account/company、归属、专业健康字段、membership 未越权变化和提交字段精确一致；异常保留草稿且不更新 baseline。
8. 账号/学员保存均函数 single-flight；保存、媒体、preflight 期间锁相应控件；保存 generation 使旧 finally 不会释放新操作。actor/route identity 变化重置旧事实、草稿、错误和 generation。
9. 400 只按允许字段存在性映射为固定中文，不再直显后端 field message；403/404/409/network/5xx 使用固定中文，技术 code/details/HTML 不进 DOM。

### 验证结果

- 专项：`npm.cmd test -- --run tests/student-membership-profile-flow.test.ts --reporter=dot --silent=passed-only` → **1 file / 21 tests passed**。
- 相关：task26 专项 + profile/security + student pages + private uploader + media API + router auth → **6 files / 91 tests passed**。
- 全量：`npm.cmd test -- --run --reporter=dot --silent=passed-only` → **58 files / 792 tests passed**。
- 类型：`npm.cmd run typecheck` → 通过。
- 生产构建：`npm.cmd run build` → 通过，Vite 6.4.3，**691 modules transformed**。

### 边界与遗留

- 未修改后端/OpenAPI、maturity、pageRegistry、`docs/domain/**`、G06/G07、ADM22 或其它业务页面。
- 审计严格按当前字面合同实现 endpoint-scope + `id/kind/actor/operated_at/before/after`，未发明 company/student 字段。
- 浏览器仍没有可接管的 student 有数据会话；未登出 company_admin、未切号、未输入凭据。375×812 长审计、头像、键盘/触控、dirty、partial/error/empty 与横向滚动继续明确为人工待验。
- 等待总控独立复验；本轮不自行修改 maturity 或进入其它功能。

## 总控第二轮独立审查（2026-08-28）

第一次实现尚不能封存，确认两项真实竞态/串联缺口：

1. **P0 — S13 旧 membership audit 可在新权益下提交。** `Membership.vue` 的 `auditFlight` 是全局单飞，`loadAudit(profile)` 的提交守卫只核对 generation、actor identity 和 `student.id`，没有核对发起时的 membership key。若权益 A 的审计刷新仍在途，同时 profile 刷新得到同一 student id 的权益 B，profile 会清旧审计并调用 `loadAudit(B)`，但该调用因旧 `auditFlight` 直接复用 A；随后 A 的响应仍能通过守卫并以 A 为基准提交。页面最终可同时把权益 B 与 A 的审计显示为正常事实，绕过“当前权益与最新 after 收敛”。需要把 profile id + membership key 纳入 audit request identity/generation；权益事实改变时废弃旧 flight，并为 B 发起权威读取。旧 A 的 success/error/finally 均不得覆盖 B。
2. **P1 — G05 同页先保存账号、再保存学员会产生伪冲突。** 账号 PATCH 成功后只更新 `loadedActor/auth.user/accountBaseline`，没有同步 `student/studentFactBaseline` 内嵌的 account name/avatar。用户若同时改了账号姓名和学员训练目标，先保存账号后，学员保存的真实 `GET student detail` 会返回新 account；`immutableStudentEqual(fact, studentFactBaseline)` 因旧 account 不同而拒绝 PATCH，提示“学员资料已发生变化”。这是两个独立保存分区的合法串联，应在已验证账号保存成功后安全同步同一 student 的 account 可变投影/baseline，或采用等价的纵深比较策略；不得放宽 id/mobile/status/company/归属/专业/权益防御。

请仅补这两项真实组件回归并定向修复；保持第一次整改的其它边界，不扩改共享媒体、后端/OpenAPI、G06/G07、maturity/pageRegistry/docs/domain。修复后重跑专项、相关、全量、typecheck、build并写回第二次整改交接。

## 第二次整改交接（2026-08-28）

### TDD 红绿证据

- RED：先在 `frontend/tests/student-membership-profile-flow.test.ts` 增加两条真实组件回归，首次专项为 **1 file / 23 tests，21 passed、2 failed**。
  - S13 红灯：权益 A 审计未完成时刷新到同一学员权益 B，`studentsApi.getList` 仍只有 1 次，证明 profile 刷新被旧 audit flight 锁住，B 未获得权威审计。
  - G05 红灯：同页先保存账号姓名、再保存已编辑的学员训练目标，`studentsApi.update` 为 0 次，证明新 account 投影被旧 `studentFactBaseline.account` 误判为学员事实冲突。
- GREEN：完成两项最小实现后，专项为 **1 file / 23 tests passed**。

### 定向实现与纵深边界

1. `frontend/src/views/student/Membership.vue`
   - 审计请求身份改为 `StudentProfile.id + membershipKey`；相同身份继续 single-flight，不同权益身份会递增 generation 并立即发起 B 的权威审计读取。
   - success、catch、finally 均同时核对 generation、审计身份、当前 actor、当前 profile id 和当前 membership key。旧 A 的成功/失败不能提交，旧 A 的 finally 不能清除 B 的 flight/refreshing。
   - profile 成功提交后不再等待审计 Promise 才释放 profile flight；profile 与 audit 仍是独立状态，因此 A 审计在途时可以刷新得到 B，随后为 B 独立重读审计。
   - 新回归实际覆盖 A profile/A audit 在途 → B profile/B audit → A 迟到 → B 完成；最终只展示 B 权益及 B 审计。
2. `frontend/src/views/common/ProfileView.vue`
   - 新增 `syncVerifiedStudentAccount()`，仅在账号 PATCH 响应已经通过 `accountResponseValid` 后，同步当前本人 student 与 `studentFactBaseline` 内嵌 account 的 `name/avatar` 可变投影。
   - 不同步或放宽 account id/mobile/status，也不改变 student/company/store/trainer/专业健康字段、membership、学员 draft/baseline；随后学员保存仍执行 actor GET、student detail GET、完整不可变事实和 changed-only 校验。
   - 新回归覆盖账号姓名与学员训练目标同时编辑 → 账号保存成功 → student preflight 返回新 account → 学员 PATCH 精确仅 `{training_goal:'增强核心'}`。

### 验证结果

- 专项：`npm.cmd test -- --run tests/student-membership-profile-flow.test.ts --reporter=dot` → **1 file / 23 tests passed**。
- 相关：task26 专项 + profile/security + student pages + private uploader + media API + router auth → **6 files / 93 tests passed**。
- 全量：`npm.cmd test -- --run --reporter=dot --silent=passed-only` → **58 files / 794 tests passed**。
- 类型：`npm.cmd run typecheck` → 通过。
- 生产构建：`npm.cmd run build` → 通过，Vite 6.4.3，**691 modules transformed**。

### 边界与遗留

- 本轮只修改 S13、G05、task26 专项测试及本任务记录；未修改共享媒体、后端/OpenAPI、G06/G07、ADM22、maturity、pageRegistry 或 `docs/domain/**`。
- 浏览器仍无可接管的 student 有数据会话；未登出、切号或输入凭据。375×812 学员有数据视觉与真实触控交互继续作为人工待验。
- task26 现交回总控独立复验，本轮停止且不进入其它功能。

## 总控最终独立复验与封存（2026-08-28）

总控已复核第二轮源码和两条新增真实组件回归。S13 的 audit request identity 现包含 `StudentProfile.id + membershipKey`，且 success/catch/finally 同时校验 generation、actor、profile 与当前 membership；权益 A 的迟到响应不能覆盖权益 B。G05 在账号 PATCH 2xx 经 identity 与精确字段验证成功后，只同步本人 student 快照中的 account name/avatar 投影，仍保留 id/mobile/status/company/归属/专业字段/权益的完整不可变防御；同页账号→学员连续保存不再伪冲突。

独立验证：

- 相关回归：**6 files / 93 tests passed**。
- 全量：**58 files / 794 tests passed**。
- `npm.cmd run typecheck`：通过。
- `npm.cmd run build`：通过，Vite 6.4.3，**691 modules transformed**。

结论：task26 的逻辑与自动化封存为 `resolved`；未发现仍需整改的 P0/P1。仅保留既有 P2 人工项：当前无合法可接管的 student 有数据会话，375×812 长审计、头像、键盘/触控、dirty、partial/error/empty 与无横向滚动待人工补证；本次未切换账号、未输入凭据、未以空态替代有数据验收。
