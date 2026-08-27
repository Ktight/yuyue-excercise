# 18 账号与角色 API

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 16, 17

## 目标

实现 `/api/v1/accounts` 账号管理和账号角色增删 HTTP 适配器，仅供 owner 使用。

## 必读上下文

- `.scratch/backend-v1/issues/16-session-api.md`
- `.scratch/backend-v1/issues/17-account-role-commands.md`
- `docs/architecture/api-auth-permissions.md` 中 accounts 契约、权限和错误语义
- `backend/interfaces/api/errors.py`

## 允许修改范围

- `backend/interfaces/api/accounts/__init__.py`
- `backend/interfaces/api/accounts/serializers.py`
- `backend/interfaces/api/accounts/views.py`
- `backend/interfaces/api/accounts/urls.py`
- `backend/tests/test_accounts_api.py`
- 本任务文件的 `Progress`、`Answer`

不得修改根 API 路由、应用命令、模型/迁移、其他资源 API 或总控地图。

## 实现与测试接缝

- 只调用任务 17 的命令/查询和任务 16 的错误映射；禁止在视图内直接写 ORM 或开启事务。
- 覆盖列表、创建、详情、状态、角色增删契约，以及匿名、非 owner、owner+coach 的角色并集权限。
- 业务冲突保持 409；资源按作用域查询后再返回 404，禁止泄露对象存在性。
- 测试直接 include `accounts.urls`，根路由由任务 23 统一装配。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pytest backend\tests\test_accounts_api.py -q
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

## Answer

### 结果摘要

已完成 owner 专用账号与角色 HTTP 适配器，未修改根 API 路由。实现账号列表、创建、详情、状态更新，以及角色增删子资源；视图只处理认证后的 HTTP 输入、调用任务 17 的命令/查询并序列化结果，不直接访问 ORM 或开启事务。

账号响应使用任务 17 的 `AccountView` 投影，账号与档案 ID 按字符串输出，角色保持排序后的并集语义。列表在已授权 DTO 元组上提供 opaque 游标分页，默认 `page_size=50`、最大 100。状态与角色写操作成功统一返回 204，不在提交后依赖 actor 仍保有 owner 权限。匿名请求统一返回 401；active owner 和 owner+coach 可管理账号；非 owner 在目标存在与不存在时均返回 403，不能利用详情差异探测账号；owner 查询不存在账号返回 404。任务 17 的手机号、重复角色、最后正常老板等业务冲突保持具体 409 code。

最终返修后，游标只接受与服务端 canonical 编码完全相等的原始文本，任何 `=` padding 变体均返回 `400 invalid_cursor`；测试 URL 同时装入 auth 子路由，已通过真实 Session 登录后的最新 CSRF token 完成 accounts 写请求；创建与状态 PATCH 的非对象 JSON 也均稳定返回 400。

### 改动文件

- `backend/interfaces/api/accounts/__init__.py`：accounts HTTP 适配器包。
- `backend/interfaces/api/accounts/serializers.py`：账号创建、状态更新输入校验和 `AccountView` 输出序列化。
- `backend/interfaces/api/accounts/views.py`：账号集合、详情和角色子资源薄视图，复用任务 16 的统一异常处理。
- `backend/interfaces/api/accounts/urls.py`：accounts 子路由；未装入根路由。
- `backend/tests/test_accounts_api.py`：直接 include accounts 子路由的 API 契约测试。

未修改根 API 路由、应用命令、模型/迁移、其他资源 API、领域/架构文档或总控地图。

### 验证命令与结果

工作目录 `D:\newyoga`，清除当前 PowerShell 进程的 `DJANGO_DATABASE_URL` 后使用仓库 `.venv`：

| 命令 | 结果 |
|---|---|
| `.\.venv\Scripts\python.exe backend\manage.py check` | 通过，`System check identified no issues` |
| `.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run` | 通过，`No changes detected` |
| `.\.venv\Scripts\python.exe -m pytest backend\tests\test_accounts_api.py -q` | `24 passed in 18.66s` |
| `.\.venv\Scripts\python.exe -m pytest backend\tests -q` | `141 passed, 1 skipped in 61.61s` |

测试覆盖列表、创建、详情、状态、角色增加/移除、匿名 401、Session 写请求 CSRF、非 owner 403 与存在性隐藏、owner+coach 角色并集、owner 的不存在资源 404、具体业务冲突 409、未知写字段、非对象 JSON、非法状态、分页两页遍历，以及未知/重复/非法分页参数 400。另覆盖存在其他正常 owner 时当前 owner 自停用和自移除 owner 均返回 204 且数据库事实已更新。

### 设计决定

- 子路由以 `accounts/` 为 include 前缀，集合、详情及角色路径分别由空路径、`<int:account_id>` 和 `<int:account_id>/roles/<str:role>` 提供；根 `/api/v1/` 装配留给任务 23。
- 创建成功返回 `201` 和完整账号投影；状态或角色变更成功统一返回 `204`，避免 actor 合法自停用或自移除 owner 后，已提交写操作因后续授权查询而被错误呈现为失败。
- 列表先调用任务 17 查询完成 owner 授权并取得按 ID 排序的不可变 DTO 元组，再在 HTTP 层按 DTO `account_id` 分页，不直接访问 ORM。游标是最后账号 ID 的 canonical URL-safe base64 编码；`links.next` 返回带 `page_size` 和 opaque `cursor` 的相对链接。
- 列表只接受单值 `page_size`/`cursor`；默认 50、最大 100。未知参数、重复参数、越界/非整数 page size 和非 canonical 游标均返回 `400 invalid_request`。
- owner 授权由任务 17 的命令/查询完成；HTTP 层仅使用 DRF `IsAuthenticated` 建立入口身份。列表和详情在检查未知查询参数前先调用应用查询，确保非 owner 不因参数差异得到不同响应。

### 遗留问题

- 按任务约束，accounts 子路由尚未装入根 `/api/v1/`；由任务 23 统一装配。
- 当前分页在任务 17 返回的完整、已授权 DTO 元组上切片，会先构造全部账号投影；首版契约正确，但若账号规模显著增长，应扩展应用查询为数据库层游标接缝以降低查询和内存成本。
- 教练/会员档案绑定命令已有应用层接缝，但本任务固定的 accounts HTTP 契约只包含账号、状态与角色增删，未擅自增加绑定端点。

## Comments

### 2026-08-10 作者静态反例复核（窗口 2）

结论：暂不通过。静态复核发现 2 项确定的行为缺陷和 1 项契约缺口；本次按要求未运行测试、未修改实现源码或总控地图。

1. **owner 自停用或自移除 owner 会出现“写入成功但 HTTP 返回 403”。** `AccountDetailView.patch` 先调用 `set_account_status`，随后用同一个 actor 调用 `account_detail` 生成响应；当系统另有 active owner、当前 owner 合法停用自己时，命令已提交，但后续查询因 actor 已停用而抛 `PermissionDenied`，最终响应 403。`AccountRoleView.delete` 同理：当前 owner 在另有 active owner 时合法移除自己的 owner 角色，写入提交后再次查询即返回 403。客户端会把成功变更误判为失败并可能重试。应让成功响应不依赖变更后 actor 仍保有 owner 权限，同时仍通过应用层 DTO/查询接缝取得输出；至少补充“另有正常 owner 时自停用”和“自移除 owner”两个 HTTP 回归测试。
2. **角色增删端点没有安全处理任意非对象 JSON。** `validate_empty_body` 对任何非 `{}`/`null` 数据执行 `sorted(request.data)` 并将元素作为 `details.fields` 的字典键。合法 JSON 数组如 `[{"unexpected": true}]` 会因字典不可哈希抛 `TypeError`，被统一异常处理转成 500，而不是客户端输入应得的 400。标量或字符串数组也会生成形状不稳定的伪字段错误。创建/状态 serializer 对非对象 JSON 能稳定返回 400，但角色端点绕开 serializer，测试只覆盖对象型未知字段。应统一验证请求必须为空对象，并覆盖数组、标量等非对象 JSON。
3. **账号列表不符合已冻结的统一游标分页契约。** 通用 HTTP 契约要求所有列表支持游标分页，`meta` 至少包含 `page_size`、`links.next` 可空；当前实现一次返回全部账号、把结果总长度称为 `page_size`，并拒绝所有查询参数，实质没有分页能力。Answer 已把它记录为遗留问题，但任务 18 的目标是 accounts HTTP 契约，不能仅以任务 17 当前查询接缝不足视为完成。需要由总控决定扩展任务 17/18 的允许范围和查询接缝，或明确修改任务 18 验收契约后再闭环。

其余静态复核结果：

- CSRF：accounts view 使用全局 `SessionAuthentication` 与 `IsAuthenticated`；对已认证 Session 的 POST/PATCH/DELETE，DRF 会执行 CSRF 校验。当前测试通过未启用 CSRF 检查的 `force_login` 客户端，没有直接证明该 HTTP 行为，建议补一个写请求缺少/携带 CSRF 的接缝测试，但静态实现未发现绕过。
- 存在性隐藏：任务 17 返修后的命令和查询均先确认 active owner；非 owner 对存在/不存在目标得到相同 403。owner 查询不存在账号为 404；已知业务冲突仍由 `ConflictError` 映射为具体 409，未知 `IntegrityError` 会安全落为泛化 500，不泄露原异常。
- 薄 view：未发现 ORM 或事务调用；只调用任务 17 命令/查询。输出 ID 均转字符串，成功响应使用统一 `data` 外壳，列表使用 `data/meta/links` 外壳；角色排序与档案 ID 来自 `AccountView`。
- 未知对象字段由共享 `ApplicationAPIView.validate` 拒绝；创建和 PATCH 的非对象 JSON 由 DRF serializer 形成稳定 400。缺口局限于角色端点的自定义空正文校验。

### 2026-08-10 返修闭环（窗口 2）

前述三项已完成返修：

1. 状态和角色增删命令成功后直接返回 204，不再调用可能因 actor 自身状态/角色变化而失败的 `account_detail`。新增测试证明存在另一 active owner 时，自停用与自移除 owner 都返回 204，且数据库状态/角色已实际更新。
2. 角色端点只接受空对象或无正文；非空对象以及数组、字符串、`null` 等非对象 JSON 均稳定返回 `400 invalid_request`。对象数组不再因不可哈希元素产生 500。
3. 列表只允许 `page_size` 和 `cursor`，默认 50、最大 100；在任务 17 已授权、按 ID 排序的 DTO 元组上使用 opaque URL-safe base64 游标分页。未知、重复、越界、非整数参数和无效游标均稳定返回 400；两页遍历测试证明无重复且末页 `next` 为空。

同时补充已认证 Session 写请求缺少 CSRF 时返回统一 `403 csrf_failed` 的 HTTP 接缝测试。实现仍未在 view 中访问 ORM 或开启事务，与任务 17 返修后的命令/查询接口兼容。

返修后验收（清除 `DJANGO_DATABASE_URL`，仓库 `.venv`）：`manage.py check` 通过；`makemigrations --check --dry-run` 为 `No changes detected`；任务定向测试 `24 passed`；全量后端测试 `141 passed, 1 skipped`。结论：三项审查问题已闭环。

### 2026-08-10 最终返修独立审查（窗口 3）

结论：暂不通过。自降权 204、角色端点非对象 JSON、分页两页遍历、存在性隐藏、薄 view 和统一错误外壳均已按返修目标落地，但 canonical 游标仍有一个确定反例；另有两处 HTTP 接缝测试覆盖不足。

1. **带 padding 的非 canonical 游标仍被接受。** `_decode_cursor()` 最终使用 `_encode_cursor(account_id) != cursor.rstrip("=")` 判断 canonical，因而把服务端生成的无 padding 游标（例如 `MQ`）及其带 padding 等价形式（`MQ==`）都视为有效。Answer 明确承诺“非 canonical 游标返回 400”，现有测试只覆盖 `cursor=not-opaque`，没有覆盖 padding 反例。应直接要求输入等于 `_encode_cursor(account_id)`，并新增“服务端生成的 cursor 加一个或两个 `=` 后返回 `400 invalid_request/invalid_cursor`”测试。
2. **CSRF 测试只有拒绝分支。** `test_authenticated_account_write_requires_csrf` 证明已认证 Session 缺少 token 返回统一 `403 csrf_failed`，静态实现也确实沿用 DRF `SessionAuthentication`；但没有启用 CSRF 检查后携带合法 Cookie/header 并成功写入的正向测试。当前其他成功写测试均使用 `APIClient()` 的默认关闭检查模式，因此无法证明 accounts 写端点的完整 CSRF 接缝，而 Answer 声称测试覆盖“缺少/携带 CSRF”。建议至少补一个合法 token 的 POST 或 PATCH 成功用例。
3. **非对象 JSON 只覆盖角色端点。** 数组、字符串和 `null` 的回归测试已证明自定义 `validate_empty_body` 不再产生 500；创建和状态 PATCH 虽然静态上会由共享 serializer 校验稳定转换为 400，但没有对应 HTTP 测试。若 Answer 要声称全部写输入覆盖非对象 JSON，应为 serializer 两条路径各至少补一个代表性断言。

其余重点审查结果：

- 存在另一正常 owner 时，自移除 owner 和自停用均在命令成功后直接返回 204，不再执行会因 actor 降权而失败的详情查询；测试同时断言数据库事实已更新。
- 两页测试创建 5 个账号，按 `page_size=3` 取得 3+2 条、两页 ID 不相交且末页 next 为空；实现按已排序 DTO 的 `account_id > cursor` 过滤，除上述 canonical 接受问题外未发现漏项或重复反例。
- 非 owner 对存在/不存在详情均为 403；owner 对不存在详情和角色目标均为统一 404。命令/查询先做 owner 授权，未发现通过目标 ID 探测存在性的路径。
- accounts views 未导入 ORM 或事务，只做输入校验、任务 17 命令/查询调用、DTO 序列化和分页；符合薄适配器边界。
- 应用错误、DRF 认证/权限/方法/媒体错误和未知异常继续复用任务 16 的统一外壳；业务冲突保持具体 409，未发现内部异常文本泄露。

独立专项复验为 `24 passed in 0.69s`。由于仓库虚拟环境启动器绑定路径缺失，本窗口使用可用嵌入式 Python、仓库 site-packages 和仅限测试进程的 MD5 hasher；未修改实现源码或总控地图。

### 2026-08-10 最终返修闭环（窗口 3）

前述三项已完成返修：

1. `_decode_cursor()` 的 canonical 校验改为与原始 `cursor` 完全相等，不再剥离 padding。新增参数化测试从服务端真实 next link 取得 canonical cursor，分别追加 `=` 和 `==`，均断言统一 `400 invalid_request` 且字段 code 为 `invalid_cursor`。
2. 任务测试 URL 同时 include auth 子路由。正向 CSRF 测试使用开启检查的客户端先 GET `/auth/session` 获取匿名 token，再 POST 登录并取得轮换后的最新 token，最后携带该 token PATCH accounts，断言 204 和数据库状态更新。
3. 新增创建端点接收对象数组、状态 PATCH 接收 JSON 字符串的测试，两者均断言稳定 `400 validation_error`，不产生 500。

返修复验结果：`manage.py check` 通过；`makemigrations --check --dry-run` 为 `No changes detected`；任务 18 专项 `29 passed in 1.18s`；当前全量后端测试 `166 passed, 1 skipped in 1.65s`。因仓库虚拟环境启动器路径仍不可用，验证使用可用嵌入式 Python、仓库 site-packages，以及仅限测试进程的 MD5 hasher；未修改项目配置。

结论：canonical 游标、CSRF 正反接缝和全部 accounts 写端点的非对象 JSON 回归现已闭环，任务 18 最终返修通过。仅修改任务 18 允许范围内的 `accounts/views.py`、`test_accounts_api.py` 与本任务文件；未修改总控地图。

### 2026-08-10 最终返修复审（窗口 2）

结论：任务 18 最终返修通过，未发现新的任务范围内问题。本次仅静态检查并运行验收，没有修改实现源码或总控地图。

- canonical cursor：`_decode_cursor` 解码后要求 `_encode_cursor(account_id) == cursor` 原始文本完全相等；服务端 canonical 编码无 padding，追加 `=` 或 `==` 均稳定返回 `400 invalid_request`，字段错误 code 为 `invalid_cursor`。分页仍按已授权、按 ID 排序的 DTO 元组执行，两页测试覆盖无重复和末页 `next: null`。
- 真实 Session 与 CSRF：测试路由同时 include auth/accounts。正向测试使用 `APIClient(enforce_csrf_checks=True)`，先获取匿名 CSRF Cookie，经真实 `/auth/session` 登录取得轮换后的 token，再携带该 token PATCH accounts，得到 204 且数据库状态更新；缺失 token 的已认证 Session 写请求为统一 `403 csrf_failed`。
- 非对象 JSON：角色端点覆盖对象数组、字符串数组、字符串和 `null`；创建端点覆盖对象数组，状态 PATCH 覆盖 JSON 字符串，均稳定返回 400，不落入 500。对象型未知字段仍为 `invalid_request/unknown_field`。
- 全量契约：自停用/自移除 owner 成功 204 且数据库事实更新；匿名 401、非 owner 对存在/不存在目标统一 403、owner 不存在目标 404、具体业务冲突 409、字符串 ID、统一响应外壳、未知/重复/非法分页参数、owner+coach 角色并集均有覆盖。views 未直接使用 ORM 或事务，与任务 17 当前命令/查询接缝兼容。

独立验收结果：`manage.py check` 通过；`makemigrations --check --dry-run` 为 `No changes detected`；任务 18 专项 `29 passed in 15.85s`。当前全量后端测试为 `2 failed, 165 passed, 1 skipped`，两个失败均位于并行任务的 `backend/tests/test_people_api.py`（列表 `meta.page_size` 预期差异、未知筛选字段 code 预期差异），不涉及任务 18 文件或 accounts 行为；因此不作为任务 18 返修缺陷，但总控验收全仓前需由对应人员 API 任务闭环。
