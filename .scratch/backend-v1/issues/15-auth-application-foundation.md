# 15 认证应用层基础

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 13, 14

## 目标

建立稳定应用错误、认证 DTO、账号授权/查询，以及 Session 登录、当前身份、登出和改密用例；不创建 HTTP 端点。

## 必读上下文

- `.scratch/backend-v1/issues/09-auth-model-first-migration.md`
- `.scratch/backend-v1/issues/13-people-persistence.md`
- `.scratch/backend-v1/issues/14-venue-persistence.md`
- `docs/architecture/backend-boundaries.md` 中应用层边界
- `docs/architecture/api-auth-permissions.md` 中认证、身份响应、错误语义
- `docs/domain/权限矩阵.md` 中登录后基础权限
- `backend/apps/accounts/models.py`
- `backend/config/settings.py`

## 允许修改范围

- `backend/apps/accounts/policies.py`
- `backend/apps/accounts/selectors.py`
- `backend/application/errors.py`
- `backend/application/dto.py`
- `backend/application/commands/auth.py`
- `backend/application/queries/auth.py`
- 上述目录为导出符号所必需的 `__init__.py`
- `backend/tests/test_account_policies.py`
- `backend/tests/test_auth_use_cases.py`
- 本任务文件的 `Progress`、`Answer`

不得创建 API、修改模型/迁移、实现账号管理命令或修改总控地图。

## 实现与测试接缝

- 登录使用 Django 认证和 Session，不自行签发令牌；只允许 active 账号登录。
- 当前身份 DTO 包含账号、角色集合和已绑定的 coach/member 档案 ID，角色并集语义不靠前端推断。
- 改密验证旧密码并使用 Django 密码哈希；成功后的 Session 是否保留必须按认证设计实现并测试。
- 应用层只抛稳定的认证、授权、不可见、校验、冲突错误，不含 HTTP 响应对象。
- 用 RequestFactory/SessionMiddleware 或等价服务测试接缝验证用例，不经 URL 路由。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pytest backend\tests\test_account_policies.py backend\tests\test_auth_use_cases.py -q
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

## Answer

### 结果摘要

已完成认证应用层基础，不创建 HTTP 端点：建立稳定应用错误、认证身份 DTO、账号纯 policy 与 selector，以及 Session 登录、当前身份、幂等登出和改密用例。

登录使用 Django 默认认证后端，只允许 active 账号；不存在账号、密码错误和停用账号统一抛出 `invalid_credentials`，不泄露内部原因。当前身份包含账号 ID、登录名、按编码排序的角色集合，以及可空的教练/会员档案 ID。登录由 Django 轮换 session；改密验证当前密码、使用 Django 密码哈希并调用 `update_session_auth_hash` 保留当前会话，其他旧会话因认证哈希变化失效。

### 改动文件

- `backend/application/errors.py`：稳定的认证、授权、不可见、校验和冲突错误层级。
- `backend/application/dto.py`：不可变 `AuthenticatedIdentity` DTO。
- `backend/apps/accounts/policies.py`：账号 active、角色、老板管理账号及本人改凭证纯 policy。
- `backend/apps/accounts/selectors.py`：登录账号、身份账号、角色集合和 active 账号查询。
- `backend/application/commands/auth.py`：登录、登出、改密命令。
- `backend/application/queries/auth.py`：账号身份与当前 Session 身份查询。
- `backend/application/commands/__init__.py`、`backend/application/queries/__init__.py`：应用层包边界。
- `backend/tests/test_account_policies.py`：账号 policy 矩阵。
- `backend/tests/test_auth_use_cases.py`：Session 认证用例测试。

未修改模型、迁移、HTTP API、账号管理命令、根路由、领域文档或其他业务对象。

### 验证命令与结果

工作目录 `D:\newyoga`，清除当前进程的 `DJANGO_DATABASE_URL` 后使用仓库 `.venv`：

| 命令 | 结果 |
|---|---|
| `.\.venv\Scripts\python.exe backend\manage.py check` | 通过，`System check identified no issues` |
| `.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run` | 通过，`No changes detected` |
| `.\.venv\Scripts\python.exe -m pytest backend\tests\test_account_policies.py backend\tests\test_auth_use_cases.py -q` | `15 passed` |
| `.\.venv\Scripts\python.exe -m pytest backend\tests -q` | `81 passed, 1 skipped` |

测试覆盖角色并集 policy、本人改凭证条件、登录 session 轮换、完整身份 DTO、三类泛化登录失败、未登录与停用账号旧 session、幂等登出、旧密码校验、密码哈希更新、当前会话保留和其他旧会话失效。

### 设计决定

- 应用层错误只携带稳定 `code`、安全 `message` 和对象型 `details`；HTTP 状态映射留给任务 16。
- Session 用例显式接收 `HttpRequest`，复用 Django `authenticate/login/logout/update_session_auth_hash`，不复制认证或会话算法。
- `current_identity` 每次从 Session 重新取得账号并再次查询 active 状态，防止停用账号继续使用旧会话。
- DTO 只暴露认证与后续授权所需的最小身份事实，不返回密码、session ID 或 ORM 对象。

### 遗留问题

- CSRF 和 JSON 错误外壳属于 HTTP 适配器，由任务 16 验证。
- 账号创建、角色组合、最后正常老板、档案绑定和账号状态命令属于任务 17。
- 本任务没有并发写流程；PostgreSQL 锁与并发验收仍按阶段 2 后续任务执行。

## Comments

### 2026-08-10 独立审查（窗口 2）

结论：通过，未发现任务 15 验收范围内的阻塞或非阻塞问题。

- 稳定错误：应用层错误提供稳定 `code`、安全默认 `message` 和始终为对象的 `details`，认证、授权、不可见、校验、冲突类别齐全，且不包含 HTTP 响应对象。
- 身份 DTO：`AuthenticatedIdentity` 为不可变、带 slots 的 DTO，包含账号 ID、登录标识、按编码排序的角色并集，以及可空的 coach/member 档案 ID；未暴露 ORM、密码或 Session 标识。
- Session 语义：登录复用 Django `authenticate`/`login` 并轮换 Session；账号不存在、密码错误、账号停用统一为 `invalid_credentials`；当前身份每次从 Session 重新验证并拒绝已停用账号；登出幂等。
- 改密语义：先验证当前身份和旧密码，使用 Django 密码校验器与哈希，调用 `update_session_auth_hash` 保留当前 Session；其他旧 Session 因认证哈希变化而失效。相关行为均有服务层测试。
- 边界：未在任务 15 实现中发现 HTTP 端点、模型/迁移或账号管理命令越界。

独立复验（清除 `DJANGO_DATABASE_URL`，使用仓库 `.venv`）：`manage.py check` 通过；`makemigrations --check --dry-run` 为 `No changes detected`；任务定向测试 `15 passed`；全量后端测试 `89 passed, 1 skipped`。首次沙箱内启动因虚拟环境基础解释器不可访问失败，按批准流程以同一虚拟环境重跑后全部退出 0。
