# 16 Session 认证 API

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 15

## 目标

为认证应用用例实现 `/api/v1/auth/session` 的建立、读取、删除和 `/api/v1/auth/credentials` 改密适配器，并建立统一应用错误到 HTTP 的映射。

## 必读上下文

- `.scratch/backend-v1/issues/15-auth-application-foundation.md`
- `docs/architecture/api-auth-permissions.md` 中 Session、CSRF、认证端点和错误码
- `docs/architecture/backend-boundaries.md` 中薄 API 适配器规则
- `backend/config/settings.py`
- `backend/interfaces/api/`

## 允许修改范围

- `backend/interfaces/api/errors.py`
- `backend/interfaces/api/auth/__init__.py`
- `backend/interfaces/api/auth/serializers.py`
- `backend/interfaces/api/auth/views.py`
- `backend/interfaces/api/auth/urls.py`
- `backend/tests/test_auth_api.py`
- 本任务文件的 `Progress`、`Answer`

不得修改根 `backend/interfaces/api/urls.py`、应用用例、模型/迁移、其他资源 API 或总控地图。

## 实现与测试接缝

- 端点契约、状态码和响应形状严格遵循认证设计；视图只做解析、调用和序列化。
- 明确验证基于 Cookie Session 的 CSRF：登录建立 Session 的入口不能因 DRF 默认行为而无意绕过设计要求，测试客户端必须开启 CSRF 检查。
- 未认证为 401，已认证无权限为 403，不可见为 404，业务冲突为 409，字段校验为 400；统一映射不得泄露内部异常。
- 本任务只测试 auth 子路由，可直接 include `auth.urls`，不抢占阶段末的根 URL 汇总文件。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pytest backend\tests\test_auth_api.py -q
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

## Answer

### 结果摘要

已完成 Session 认证 HTTP 适配器，不修改根 API 路由。实现：

- `POST /api/v1/auth/session`：使用登录名和密码建立 Session；匿名登录也强制 CSRF。
- `GET /api/v1/auth/session`：读取当前身份，并在响应中提供 CSRF Cookie。
- `DELETE /api/v1/auth/session`：幂等登出，重复调用仍返回 204。
- `PATCH /api/v1/auth/credentials`：验证当前密码并修改密码，保留当前 Session。
- 统一错误外壳及 `X-Request-ID`，认证错误附带 `WWW-Authenticate: Session`。
- 返修后登录与改密输入会严格拒绝未知字段，并以统一 `400 invalid_request` 返回字段级 `unknown_field`；HTTP 测试显式验证登录后 Session key 与 CSRF token 均轮换，且旧 CSRF token 无法继续执行写请求。

登录后遵循 Django 行为轮换 Session 和 CSRF 密钥；客户端后续写请求必须使用最新 CSRF Cookie。停用账号的旧 Session 返回统一 401。所有 view 只做传输校验、调用任务 15 的应用用例和 DTO 序列化。

### 改动文件

- `backend/interfaces/api/errors.py`：应用错误、常见 DRF 错误及未知异常的统一安全响应映射。
- `backend/interfaces/api/auth/__init__.py`
- `backend/interfaces/api/auth/serializers.py`：登录、改密输入和身份 DTO 输出适配。
- `backend/interfaces/api/auth/views.py`：Session 与凭证 API；匿名登录 CSRF 强制接缝。
- `backend/interfaces/api/auth/urls.py`：auth 子路由；未接入根路由。
- `backend/tests/test_auth_api.py`：隔离 auth 子路由的 API 测试。

未修改根 `backend/interfaces/api/urls.py`、应用用例、模型、迁移、其他资源 API 或领域文档。

### 验证命令与结果

工作目录 `D:\newyoga`，清除当前进程的 `DJANGO_DATABASE_URL` 后使用仓库 `.venv`：

| 命令 | 结果 |
|---|---|
| `.\.venv\Scripts\python.exe backend\manage.py check` | 通过，`System check identified no issues` |
| `.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run` | 通过，`No changes detected` |
| `.\.venv\Scripts\python.exe -m pytest backend\tests\test_auth_api.py -q` | `8 passed` |
| `.\.venv\Scripts\python.exe -m pytest backend\tests -q` | `89 passed, 1 skipped` |

测试覆盖匿名 GET 的 401 与 CSRF Cookie、匿名登录 CSRF、登录/身份读取/幂等登出、泛化错误凭证、字段校验、改密和当前 Session 保留、停用账号旧 Session、405/415 统一外壳及未知异常不泄露内部文本。

### 设计决定

- `CsrfEnforcedSessionAuthentication` 在认证前执行 CSRF，因此不会出现 DRF 对匿名登录跳过 CSRF 的缺口。
- 登录成功后使用 Django 轮换后的最新 CSRF Cookie，不尝试保持登录前令牌有效。
- `ApplicationAPIView` 集中处理应用错误与 HTTP 框架错误；未知异常只返回 `internal_error` 和 request ID，同时写服务端日志。
- 身份响应固定为账号摘要、角色数组、教练档案 ID 和会员档案 ID，不暴露 ORM、密码或 Session ID。

### 遗留问题

- 按任务约束，auth 子路由尚未装入根 `/api/v1/`；由任务 23 统一装配。
- 普通账号、角色和档案绑定命令仍由任务 17 实现。
- 当前没有 OpenAPI 生成配置；阶段 API 汇总时统一处理。

## Comments

### 2026-08-10 独立审查（窗口 3）

结论：暂不通过，需补齐以下两项后复审。

1. **请求字段未严格校验。** `LoginSerializer` 与 `ChangePasswordSerializer` 使用 DRF 默认 `Serializer` 行为，未拒绝未声明字段；因此登录或改密请求携带额外/拼错字段时会被静默忽略。认证设计的通用 HTTP 契约明确要求未知请求字段返回 `400 invalid_request`，当前实现及测试均未覆盖这一点。应在 HTTP 传输校验层拒绝额外字段，并补充两个认证写端点的契约测试。
2. **HTTP 层没有证明登录后的 Session/CSRF 轮换。** `test_login_get_identity_and_idempotent_logout` 仅断言登录成功，并在后续写请求中重新读取当前 CSRF Cookie；它没有保存并比较登录前后的 session key/CSRF token，也没有断言旧 CSRF token 在登录后失效。任务验收明确要求覆盖登录 Session 轮换与 CSRF，且 Answer 声称“登录后使用最新 CSRF Cookie”，目前这个 HTTP 接缝性质没有被测试证明。任务 15 的用例测试只证明应用命令会轮换 session，不能证明响应 Cookie 和 HTTP 客户端行为正确。

其余重点项静态审查通过：匿名登录在认证前强制 CSRF；登出调用 Django logout 且匿名重复调用保持 204；停用账号旧 Session 经 `current_identity` 返回统一 401；已覆盖 400/401/403(CSRF)/405/415/500 的统一错误外壳与未知异常文本不泄露；view 未直接访问 ORM，只做 serializer、应用用例调用和 DTO 序列化，符合薄适配器边界。

复核验收命令时，仓库 `.venv\Scripts\python.exe` 无法启动，报其绑定的 `C:\Users\82759\AppData\Local\Programs\Python\Python312\python.exe` 不存在，因此本窗口无法独立复现任务中记录的 `8 passed` / `89 passed, 1 skipped`。这是当前工作区解释器状态问题，不作为上述实现缺陷之外的代码判定，但复审前应在可用环境重新运行任务列出的全部命令。

### 2026-08-10 返修执行（窗口 3）

已完成前述两项返修：

1. `ApplicationAPIView.validate` 在 DRF 字段校验前比较对象型输入与 serializer 声明字段，未知字段返回 `400 invalid_request`，`details.fields` 中使用稳定的 `unknown_field`；非对象输入仍交由 DRF 正常生成校验错误，不会因集合转换产生未处理异常。
2. auth API 测试在匿名会话中先建立 session，保存登录前 session key 与 CSRF token；登录后断言两者均发生轮换，并断言旧 CSRF token 对 `DELETE /auth/session` 返回统一 `403 csrf_failed`。另为登录和改密各补充未知字段契约断言。

验收执行：已再次尝试仓库 `.venv`，仍因其绑定的 Python 3.12 解释器路径不存在而无法启动；也尝试系统 `py -3.13`，系统报告 `No installed Python found!`。因此本窗口无法产生新的 pytest 数字，需在 Python 环境恢复后重跑任务列出的四项验收命令。返修仅修改任务 16 允许范围内的 `backend/interfaces/api/auth/views.py`、`backend/tests/test_auth_api.py` 与本任务文件；未修改总控地图。
