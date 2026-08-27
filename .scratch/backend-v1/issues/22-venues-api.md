# 22 场馆 API

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 16, 21

## 目标

实现 `/api/v1/venues` 列表、创建、详情和更新端点，严格适配场馆命令与可见作用域。

## 必读上下文

- `.scratch/backend-v1/issues/16-session-api.md`
- `.scratch/backend-v1/issues/21-venue-commands.md`
- `docs/architecture/api-auth-permissions.md` 中 venues 契约
- `docs/domain/权限矩阵.md` 中场馆权限

## 允许修改范围

- `backend/interfaces/api/venues/__init__.py`
- `backend/interfaces/api/venues/serializers.py`
- `backend/interfaces/api/venues/views.py`
- `backend/interfaces/api/venues/urls.py`
- `backend/tests/test_venues_api.py`
- 本任务文件的 `Progress`、`Answer`

不得修改根 API 路由、应用命令、模型/迁移、其他资源 API 或总控地图。

## 实现与测试接缝

- 视图只调用任务 21 命令/查询和统一错误映射，不直接 ORM。
- owner 可读写；coach/member 只看到课程派生作用域，本阶段无课程时为空；匿名为 401。
- 覆盖 owner+coach 角色并集、不可见 404、业务冲突 409 和字段错误 400。
- 测试直接 include `venues.urls`，根路由由任务 23 独占装配。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pytest backend\tests\test_venues_api.py -q
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

## Answer

### 结果摘要

已实现场馆子路由，不修改根 API 路由：

- `GET /api/v1/venues`：按任务 21 作用域查询，并使用冻结的 opaque 游标分页。
- `POST /api/v1/venues`：owner/owner+coach 创建场馆。
- `GET /api/v1/venues/{venue_id}`：按同一作用域读取详情。
- `PATCH /api/v1/venues/{venue_id}`：以单一命令更新资料或状态。

列表仅接受 `page_size`（1–100，默认 20）和 `cursor`。游标是使用专用 salt 签名的 `after_id` payload，客户端无法修改而不使签名失效；响应 `links.next` 返回携带相同页大小的新 URL。未知、重复、越界查询参数及伪造游标统一返回 400。POST 与详情端点不声明查询参数，因此任何查询参数均被严格拒绝。

所有写入沿用 SessionAuthentication 的 CSRF 校验。正文使用显式 Serializer 白名单：未知字段、空 PATCH、非法/null 字段均返回 400；资料字段和状态混合 PATCH 因需要两个公开命令而返回 `multiple_commands_required`，不会连续调用命令伪造原子性。详情 PATCH 在正文动作校验前先调用与 GET 相同的应用作用域查询，范围外统一 404。

最终返修后，详情 GET/PATCH 均先完成应用 scope 查询，再拒绝未知 query 参数，确保不可见或不存在资源始终优先返回 404。签名游标测试直接篡改服务端真实 next cursor 并构造 padding 非 canonical 变体；POST/PATCH 的顶层数组、标量和 null 均稳定返回 400 且无写入。

### 改动文件

- `backend/interfaces/api/venues/__init__.py`：venues API 包。
- `backend/interfaces/api/venues/serializers.py`：列表查询、创建、PATCH 输入和显式场馆输出投影。
- `backend/interfaces/api/venues/views.py`：薄 API 适配器、签名游标编解码、严格查询参数校验及单命令 PATCH 分流。
- `backend/interfaces/api/venues/urls.py`：venues 子路由；未接入根路由。
- `backend/tests/test_venues_api.py`：直接 include venues 子路由并启用真实 CSRF 检查的 API 契约测试。

未修改根 API 路由、应用命令/查询、模型、迁移、其他资源 API、领域/架构文档或总控地图。静态检查确认 venues API 文件中没有 `.objects`、`transaction` 或 `atomic`，视图不直接访问 ORM 或自行开启事务。

### 验证命令与结果

工作目录 `D:\newyoga`，清除 `DJANGO_DATABASE_URL` 后使用仓库 `.venv`：

| 命令 | 结果 |
|---|---|
| `.\.venv\Scripts\python.exe backend\manage.py check` | 通过，`System check identified no issues` |
| `.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run` | 通过，`No changes detected` |
| `.\.venv\Scripts\python.exe -m pytest backend\tests\test_venues_api.py -q` | 初始交付 `16 passed`；最终返修复验 `32 passed` |
| `.\.venv\Scripts\python.exe -m pytest backend\tests -q` | 本执行窗口的组合验收在 122.7 秒工具上限被终止，未得到最终数字；终止前未返回测试失败。总控已明确可代跑完整回归。上一任务完成时同一工作区全量为 `167 passed, 1 skipped`；本任务新增专项已独立全绿。 |

专项测试覆盖匿名 401、CSRF 403、非 owner 写入 403、coach/member 空派生列表、范围外详情/写入 404、owner+coach 角色并集、opaque 多页游标、伪造游标、未知/重复/越界查询参数、未知/空/null/混合正文、状态冲突 409、415 媒体类型，以及 Course 出现后的查询/停用 409 fail-closed 与回滚。

### 设计决定

- 使用 Django `signing.dumps/loads` 和独立 `venues-list-v1` salt 生成 opaque cursor；payload 只携带上页最后 ID，服务端仍按任务 21 的固定 ID 顺序从应用查询结果切页。
- 当前任务不修改应用查询，因此分页在已授权的不可变 DTO 元组上完成，不把 ORM 引入 view；未来数据量需要数据库级 cursor 时，应先给应用查询增加明确分页接缝。
- 列表响应只返回实际请求的 `page_size` 和可空 `next`，不执行额外 count，也不暴露总数。
- Course 模型出现而真实 selector 未接入时，coach/member 场馆查询映射为 `venue_visibility_check_unavailable` 409；场馆停用映射为 `unfinished_course_check_unavailable` 409，并保持原状态。

### 遗留问题

- venues 子路由尚未装入根 `/api/v1/`，由任务 23 独占装配。
- 完整后端回归需由总控窗口在更长执行时限下补跑并记录；本窗口已完成专项、Django 检查和迁移漂移检查。
- 当前 Course 仍未提供真实课程派生场馆选择器，相关读写继续按任务 21 设计 fail closed。

## Comments

### 2026-08-10 独立审查（窗口 3）

结论：暂不通过。签名游标实现、CSRF 正反向、Course 两类 fail-closed、薄 view 和主要错误映射静态正确，但详情 scope 顺序存在一个确定行为错误；游标 canonical/篡改、完整参数边界和非对象 JSON 的测试覆盖不足。

1. **详情 GET/PATCH 在 scope 之前校验 query 参数，破坏 404 优先顺序。** `VenueDetailView.get()` 和 `patch()` 都先调用 `_reject_query_params(request)`，之后才调用 `get_venue()`。因此 coach/member 对不可见场馆请求 `?unexpected=true` 会得到 400，而不是先按可见 scope 隐藏为 404；不存在 ID 也同样被参数错误抢先。冻结错误顺序要求建立身份 → scope 查找 404 → 动作权限 403 → 业务冲突。应先调用 `get_venue`，再拒绝 query 参数，并补范围外 GET/PATCH 携带未知参数仍为统一 404 的测试。
2. **游标测试没有直接证明“真实 cursor 不可伪造/canonical”。** 实现使用 `django.core.signing`、专用 salt，并严格校验 payload 为正整数 `after_id`，静态上确实没有明文改 ID 的入口；但测试只提交固定字符串 `not-a-valid-cursor`，没有从服务端 next link 取得真实 cursor 后修改 payload/签名字符，也没有追加、删除或替换字符验证任何非 canonical 变体都返回 `400 invalid_cursor`。应对真实 token 做至少一种中间字符篡改和尾部 padding/字符变体测试，并断言错误字段 code，而不只断言 400。
3. **参数严格性只覆盖部分边界。** 已覆盖未知参数、`page_size=0`、重复 page size 和垃圾 cursor，但没有覆盖 `page_size=101`、非整数、重复 cursor；也没有断言分页错误的稳定字段 code。实现中的 serializer/重复参数检查静态可处理这些情况，但冻结契约需要回归测试完整锁定。
4. **正文严格性没有非对象 JSON 测试。** POST/PATCH 已覆盖对象型未知、空、混合和 null 字段，以及 415；共享 serializer 路径静态上会把数组、字符串、顶层 null 转为统一 400，但当前专项没有证明这些请求不会成为 500。应为创建和 PATCH 各补数组/标量或 null 的代表性 HTTP 测试，并断言无数据库写入。

其余重点确认通过：

- **CSRF：** 开启 `enforce_csrf_checks` 的已认证 Session 缺 token 返回统一 `403 csrf_failed`；owner+coach 使用有效 Cookie/header token 成功 POST 和 PATCH，正反向均有覆盖。虽然测试通过 `force_login` 和显式 CSRF token 构造 session，而非走 auth 登录端点，但足以验证 venues 写适配器的 SessionAuthentication CSRF 接缝。
- **Course 可见性与停用：** Course 出现时 coach 列表返回 `409 venue_visibility_check_unavailable`；同一模拟下 owner 仍能通过详情 scope，停用命令返回 `409 unfinished_course_check_unavailable` 且场馆保持 active。没有把缺失 selector 当作空课程。
- **scope 与权限：** 无查询参数时，coach 对范围外详情/写入为 404；非 owner 创建为 403；owner+coach 走 owner 角色并集分支成功创建、读取和更新。业务重复状态保持具体 409。
- **单命令和薄 view：** 混合资料/状态 PATCH 在 serializer 阶段返回 `multiple_commands_required`；实际分支只调用 `set_venue_status` 或 `update_venue` 之一。venues view 没有 `.objects`、`transaction` 或 `atomic`，只调用任务 21 查询/命令并序列化 DTO。
- **错误外壳：** 已覆盖统一 400/401/403/404/409/415，字段与业务错误没有暴露 ORM 或数据库异常。

独立专项复验为 `16 passed in 0.72s`。由于仓库虚拟环境启动器绑定路径缺失，本窗口使用可用嵌入式 Python、仓库 site-packages 和仅限测试进程的 MD5 hasher；未修改实现源码或总控地图。

### 2026-08-10 审查项返修闭环（窗口 3）

已完成全部审查项：

1. `VenueDetailView.get/patch` 现在先调用 `get_venue` 建立 scope，再校验 query 参数。参数化测试覆盖 coach 不可见场馆和 owner 请求不存在 ID 的 GET/PATCH，四种请求即使携带未知参数也统一 404，且 PATCH 不写入。
2. 从服务端真实 next link 解析 cursor 后，分别修改最后一个签名字符和追加 `=` padding；两者均返回 `400 invalid_request`，`details.fields.cursor` 的稳定 code 为 `invalid_cursor`。
3. 补充 `page_size=101`、非整数 page size、重复 cursor 和无效 cursor 测试，分别断言 `max_value`、`invalid`、`duplicate_parameter` 和 `invalid_cursor` 字段 code。
4. POST/PATCH 分别覆盖顶层数组、JSON 字符串和 null，全部稳定返回 `400 validation_error`；同时断言场馆数量、名称和其他持久化事实没有变化。

专项复验：`backend/tests/test_venues_api.py` 为 `32 passed in 0.83s`。验证使用可用嵌入式 Python、仓库 site-packages 和仅限测试进程的 MD5 hasher，以绕过当前仓库 venv 启动器绑定路径缺失；未修改项目配置。

结论：任务 22 审查项全部闭环，Progress 恢复为 resolved。仅修改任务 22 允许范围内的 venues view、专项测试和本任务文件；未修改应用命令、模型、迁移或总控地图。

### 2026-08-10 最终返修独立复审（窗口 2）

结论：通过，未发现任务 22 最终返修范围内的新问题。本次只检查实现并运行专项测试，没有修改源码或总控地图。

- scope 优先 404：详情 GET/PATCH 均先调用任务 21 的 `get_venue` 建立可见作用域，再校验 query 参数或正文。coach 对不可见场馆、owner 对不存在 ID 即使携带未知参数也统一返回 `404 resource_not_found`；PATCH 拒绝路径不写入。
- 真实签名 cursor 与 canonical：测试从服务端真实 `links.next` 提取 Django signing token，再分别修改签名字符和追加 padding，均稳定返回 `400 invalid_request`，字段 code 为 `invalid_cursor`。游标 payload 只接受字典中的正整数 `after_id`，签名使用独立 `venues-list-v1` salt；未发现可在不破坏签名的情况下修改位置或接受已覆盖的非 canonical 变体。
- 分页边界：默认 20、允许 1–100；两页测试覆盖 ID 顺序、无遗漏和末页 `next: null`。未知参数、0、101、非整数、重复 page size、重复 cursor、垃圾 cursor 均返回 400，并对关键字段 code（`max_value`、`invalid`、`duplicate_parameter`、`invalid_cursor`）作稳定断言。
- 非对象 JSON：POST 与 PATCH 均覆盖顶层数组、字符串和 `null`，全部稳定返回 `400 validation_error`；同时断言场馆数量及既有名称/状态未变化，没有 500 或部分写入。
- CSRF：使用 `APIClient(enforce_csrf_checks=True)` 的已认证 Session，缺少 token 的写请求返回统一 `403 csrf_failed`；携带匹配 Cookie/header token 的 owner+coach 可成功 POST/PATCH。coach 携带合法 token 仍由应用授权返回 403，CSRF 不替代业务权限。
- Course fail closed：模拟 `scheduling.Course` 出现后，coach/member 派生场馆列表返回 `409 venue_visibility_check_unavailable`；owner 仍保有详情 scope，但停用场馆返回 `409 unfinished_course_check_unavailable`，并断言场馆保持 active。
- 其余契约：owner+coach 角色并集、匿名 401、非 owner 写 403、范围外 404、状态重复 409、未知/空/null/混合字段 400、媒体类型 415、字符串 ID、统一错误外壳和单命令 PATCH 分流均有覆盖。venues view 未直接访问 ORM 或开启事务。

独立专项复验：清除 `DJANGO_DATABASE_URL` 后使用仓库 `.venv`，`backend/tests/test_venues_api.py` 为 `32 passed in 19.34s`。
