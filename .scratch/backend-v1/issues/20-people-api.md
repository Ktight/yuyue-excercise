# 20 教练、会员与当前教练 API

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 16, 19

## 目标

实现教练、会员和会员当前教练端点，保持资源作用域、角色并集和单命令事务边界。

## 必读上下文

- `.scratch/backend-v1/issues/16-session-api.md`
- `.scratch/backend-v1/issues/17-account-role-commands.md`
- `.scratch/backend-v1/issues/19-people-commands.md`
- `docs/architecture/api-auth-permissions.md` 中 coaches、members、current-coach 契约
- `docs/domain/权限矩阵.md` 中人员资源权限

## 允许修改范围

- `backend/interfaces/api/people/__init__.py`
- `backend/interfaces/api/people/serializers.py`
- `backend/interfaces/api/people/views.py`
- `backend/interfaces/api/people/urls.py`
- `backend/tests/test_people_api.py`
- 本任务文件的 `Progress`、`Answer`

不得修改根 API 路由、应用命令、模型/迁移、账号/场馆 API 或总控地图。

## 实现与测试接缝

- 视图只解析/调用/序列化，不直接 ORM 或自行拼事务。
- 档案 PATCH 若包含账号绑定字段，只能调用任务 17 的绑定命令；档案字段与绑定字段混合提交若无法由一个公开命令原子完成，返回 400，禁止连续调用两个写命令伪造原子性。
- 覆盖 owner、coach、member、owner+coach 的列表/详情/写入权限与 401/403/404/409。
- 当前教练 PUT/DELETE 必须调用任务 19 的单一事务命令；测试直接 include `people.urls`。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pytest backend\tests\test_people_api.py -q
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

## Answer

### 结果摘要

已实现教练、会员、会员训练资料与当前教练子路由，不修改根 API 路由：

- `GET, POST /api/v1/coaches`
- `GET, PATCH /api/v1/coaches/{coach_id}`
- `GET, POST /api/v1/members`
- `GET, PATCH /api/v1/members/{member_id}`
- `PATCH /api/v1/members/{member_id}/training-profile`
- `PUT, DELETE /api/v1/members/{member_id}/coach-assignment`

视图只负责传输校验、调用任务 17/19 的应用命令或查询及序列化；静态检查确认 people API 中没有 ORM `.objects`、`transaction` 或 `atomic`。所有详情及嵌套写入在解析动作输入前先调用与 GET 相同的作用域查询，不可见资源统一 404；可见但动作不允许返回 403，业务状态冲突返回 409。

返修后 coaches/members 两个列表均在已授权、按 ID 排序的 DTO 元组上实现默认 50、最大 100 的 opaque canonical cursor 分页；所有详情与嵌套路由严格拒绝未知 query parameter。全部写端点对非对象 JSON 稳定返回 400，coach-assignment DELETE 只接受无正文或空对象。

PATCH 被划分为普通档案字段、状态、账号绑定三类单命令动作。跨类别混合提交返回 `400 invalid_request / multiple_commands_required`，不会连续调用两个写命令伪造原子性。账号绑定只调用任务 17 的四个专用命令；更换已绑定账号必须先单独解绑。当前教练 PUT/DELETE 分别只调用任务 19 的指派与解绑命令。

### 改动文件

- `backend/interfaces/api/people/__init__.py`：people API 包。
- `backend/interfaces/api/people/serializers.py`：显式创建、部分更新、训练资料和当前教练输入 serializer，以及稳定输出投影。
- `backend/interfaces/api/people/views.py`：薄 HTTP 适配器、统一列表外壳、未知筛选拒绝、单命令 PATCH 分流与资源隐藏顺序。
- `backend/interfaces/api/people/urls.py`：people 子路由；未装配根路由。
- `backend/tests/test_people_api.py`：直接 include people 子路由的 API 契约测试。

未修改根 API 路由、应用命令、查询、模型、迁移、账号/场馆 API、领域/架构文档或总控地图。

### 验证命令与结果

工作目录 `D:\newyoga`，清除 `DJANGO_DATABASE_URL` 后使用仓库 `.venv`：

| 命令 | 结果 |
|---|---|
| `.\.venv\Scripts\python.exe backend\manage.py check` | 通过，`System check identified no issues` |
| `.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run` | 通过，`No changes detected` |
| `.\.venv\Scripts\python.exe -m pytest backend\tests\test_people_api.py -q` | 初始交付 `10 passed`；最终返修复验 `45 passed` |
| `.\.venv\Scripts\python.exe -m pytest backend\tests -q` | 最终返修复验 `202 passed, 1 skipped` |

测试覆盖匿名 401、非 owner 创建 403、作用域外详情/动作 404、可见资源禁止动作 403、状态冲突 409、未知字段与未知筛选 400、绑定冲突 409、owner 创建/绑定/解绑/状态、coach/member 本人修改、当前教练训练资料、owner+coach 角色并集列表，以及当前教练 PUT/DELETE。响应资源 ID 均按字符串输出，列表包含 `meta.page_size` 和可空 `links.next`。

### 设计决定

- 复用任务 16 的 `ApplicationAPIView` 与统一错误映射，保持 400/401/403/404/409、请求 ID 和 Session 认证语义一致。
- people API 不建立 ModelSerializer；输入字段显式白名单，未知 JSON 字段稳定拒绝，输出只包含契约需要的档案字段。
- 当前应用查询返回完整、已授权且按 ID 排序的 DTO 元组；HTTP 层只对该元组按 canonical opaque cursor 切片，不访问 ORM。未知、重复、越界、非整数或非 canonical 参数统一返回 `400 invalid_request`。
- 账号从一个非空绑定直接切换到另一个账号需要解绑和绑定两个命令，当前没有原子 rebind 命令，因此 API 返回 400 并要求分两次显式操作，而不是在单次 PATCH 内连续写入。

### 遗留问题

- 按任务约束，people 子路由尚未装入根 `/api/v1/`；由阶段末根路由汇总任务统一装配。
- Course 模型出现后，人员停用与当前教练改派/解绑会继续由任务 19 的过渡守卫 fail closed，直到真实未完成课程 selector 接入。

## Comments

### 2026-08-10 独立审查（窗口 3）

结论：未通过。薄 view、PATCH 单命令分流、作用域隐藏顺序和现有端点调用方向基本正确，但冻结游标分页契约尚未实现，且 CSRF、非对象 JSON、会员绑定和停用档案/角色并集的关键 HTTP 接缝覆盖不足。

1. **列表没有实现冻结的游标分页契约。** `_list_response()` 把本页完整结果数量写成 `meta.page_size` 并固定 `links.next=null`；`_reject_query_params()` 会把合法的 `page_size`、`cursor` 也当未知筛选拒绝。统一 HTTP 契约要求所有列表支持游标分页，任务 18 已证明可在已授权、按 ID 排序的 DTO 元组上完成 canonical opaque cursor 分页，因此“应用查询没有游标接缝”不能作为跳过契约的遗留问题。coaches 和 members 都应支持默认/最大 page size、canonical cursor、两页无重复无遗漏，以及未知/重复/越界/非整数/非 canonical 参数 400。
2. **没有 people API 的 CSRF 正反向测试。** 全部成功写测试都使用默认关闭 CSRF 检查的 `APIClient`；没有证明已认证 Session 缺 token 返回统一 `403 csrf_failed`，也没有通过 auth GET token → POST 登录 → 使用轮换后最新 token 成功执行 people 写请求。静态实现沿用 DRF SessionAuthentication，未发现主动绕过，但任务的 HTTP 安全接缝未被测试签字。
3. **非对象 JSON 未覆盖，且 DELETE coach-assignment 会静默忽略任意正文。** serializer 路径静态上可把数组/标量转成 400，但测试没有覆盖 POST、PATCH、PUT。更严重的是 `CoachAssignmentView.delete()` 完全不读取或校验 `request.data`，携带数组、字符串、非空对象等正文仍会实际解绑并返回 204，违反未知请求字段/非法请求形状应 400 的通用契约。应为 DELETE 建立只接受空对象或无正文的校验，并对各类写适配器补代表性非对象 JSON 测试。
4. **绑定/解绑和身份状态矩阵覆盖不完整。** 当前只测试教练档案的绑定与解绑，没有测试会员档案 `account_id` 绑定/解绑端点；当前教练 PUT/DELETE 有基本成功和拒绝覆盖。owner+coach 只通过“列表可见全部”证明 owner 分支，没有同时证明同一身份的 coach 分支（例如维护自己当前会员训练资料）；停用只覆盖停用教练后当前会员动作变为 404，没有覆盖停用会员对 owner 仍可见、本人/教练 scope 收窄及写入禁止。任务明确要求 owner、coach、member、owner+coach 与停用档案语义，应补齐这些表格边界。

已确认通过的实现性质：

- Coach/Member PATCH 在调用任何写命令前先通过 `get_coach`/`get_member` 建立可见 scope；训练资料和当前教练嵌套动作同样先查 scope。因此范围外目标先成为 404；owner 可见但无训练资料写权限时成为 403。现有测试分别覆盖会员访问他人 404、owner 代写训练资料 403、停用教练失去当前会员 scope 后 404。
- PATCH 将普通字段、状态和 `account_id` 分成互斥类别，混合类别返回 `multiple_commands_required`；实际分支为 `if/elif/else`，单次请求只调用一个任务 17/19 写命令，没有串联命令伪造原子性。
- 教练绑定/解绑只调用任务 17 专用命令；当前教练 PUT/DELETE 只调用任务 19 的 `assign_current_coach`/`unassign_current_coach`。业务冲突沿统一外壳保留 409。
- people views 中没有 ORM `.objects`、`transaction` 或 `atomic`；只做传输校验、应用查询/命令调用与 DTO 序列化，符合薄适配器边界。

另有通用参数严格性缺口：详情和嵌套路由未拒绝未知 query parameter（只有列表调用 `_reject_query_params`），与“未知筛选/请求字段不得静默忽略”的冻结约定不一致，建议返修时一并统一。

独立专项复验为 `10 passed in 1.01s`。由于仓库虚拟环境启动器绑定路径缺失，本窗口使用可用嵌入式 Python、仓库 site-packages 和仅限测试进程的 MD5 hasher；未修改实现源码或总控地图。

### 2026-08-10 全量返修闭环（窗口 3）

已完成独立审查列出的全部返修：

1. coaches/members 采用同等级分页规则：默认 `page_size=50`、最大 100，仅允许单值 `page_size`/`cursor`，游标为最后资源 ID 的无 padding URL-safe base64 canonical 编码。两类资源均覆盖两页 3+2 无重复、末页 next 为空、padding 非 canonical、无效游标、重复/越界/非整数/未知参数 400。
2. 测试 URL 同时 include auth 子路由；已认证 Session 缺 CSRF 返回统一 `403 csrf_failed`，真实 GET token → POST 登录 → 使用轮换后最新 token 修改教练档案成功。
3. 教练/会员创建、详情 PATCH、训练资料 PATCH、当前教练 PUT 的数组/标量/null 输入均稳定 400。当前教练 DELETE 只接受无正文或空对象；非空对象、数组、字符串、null 均为 `400 invalid_request`，并断言会员归属没有变化。
4. 教练/会员详情及其 PATCH、训练资料、当前教练 PUT/DELETE 都在完成 scope 查询后拒绝未知 query parameter，保持范围外先 404、可见请求参数错误再 400。
5. 新增会员账号绑定/解绑测试；owner+coach 使用自己的 coach 分支维护当前会员训练资料，而 owner-only 仍为 403；停用 coach/member 对 coach/member scope 为 404，owner 仍可见并可分别启用。

实现仍保持薄适配器：people views 无 ORM `.objects`、无 `transaction/atomic`，PATCH 各分类继续只调用一个公开写命令。

最终验证：`manage.py check` 通过；`makemigrations --check --dry-run` 为 `No changes detected`；任务专项 `45 passed in 1.29s`；全量后端 `202 passed, 1 skipped in 2.40s`。仓库 venv 启动器仍不可用，验证使用可用嵌入式 Python、仓库 site-packages 和仅限测试进程的 MD5 hasher，未修改项目配置。

结论：任务 20 审查项全部闭环，Progress 恢复为 resolved。仅修改任务允许范围内的 people views、people API 测试和本任务文件；未修改应用命令、模型、迁移或总控地图。

### 2026-08-10 最终返修独立复审（窗口 2）

结论：通过，未发现任务 20 最终返修范围内的新问题。本次只检查实现并运行专项测试，没有修改源码或总控地图。

- canonical 分页：coaches/members 均只接受单值 `page_size`/`cursor`，默认 50、最大 100；游标解码后要求 `_encode_cursor(item_id) == cursor` 原始文本完全相等，padding 变体及其他非 canonical 文本稳定为 `400 invalid_request/invalid_cursor`。两类资源均覆盖两页无重复、末页 `next: null`。
- CSRF 正反向：开启 CSRF 检查的真实 Session 缺 token 返回统一 `403 csrf_failed`；正向路径经 auth GET 获取匿名 token、真实登录并确认 token 轮换，再用最新 token PATCH people 资源成功。
- 非对象 JSON：coach/member 创建与详情 PATCH、训练资料 PATCH、assignment PUT 均覆盖数组、字符串或 `null` 的代表性输入并稳定返回 `400 validation_error`；没有落入 500。
- assignment DELETE 正文：只接受无正文或空对象；非空对象、数组、字符串和 `null` 均为 `400 invalid_request`，并断言拒绝后当前教练绑定未变化。
- query 参数：列表仅允许分页参数；未知、重复、越界、非整数参数均为 400。详情、PATCH、训练资料及 assignment PUT/DELETE 在先建立资源 scope 后拒绝全部未知 query 参数，保持范围外 404 优先，避免存在性泄露。
- member 绑定解绑：会员 `account_id` 的绑定与解绑均通过任务 17 专用单命令入口测试；跨普通字段/状态/绑定类别混合 PATCH 被拒绝，不连续调用两个公开命令伪造原子性。
- 角色并集与停用矩阵：owner+coach 既通过 owner 分支查看全部，也通过本人 coach 分支维护当前会员训练资料；owner-only 代写仍为 403。停用 coach/member 后 coach/member 当前 scope 收窄为 404，owner 仍可查看并重新启用；业务状态冲突保持 409。
- 薄适配器：people views 未使用 ORM `.objects`、`transaction` 或 `atomic`，只做传输校验、任务 17/19 命令/查询调用与 DTO 序列化；字符串 ID、统一成功/错误外壳及 401/403/404/409 契约保持一致。

独立专项复验：清除 `DJANGO_DATABASE_URL` 后使用仓库 `.venv`，`backend/tests/test_people_api.py` 为 `45 passed in 57.71s`。
