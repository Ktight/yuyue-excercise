# 08 Django 项目骨架与基础配置

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 07

## 目标

在固定的 `backend/` 源码根目录建立 Django 项目、五个持久化应用和两个无模型外围包，并让配置、Session/CSRF 中间件和测试入口可加载；本任务禁止首次迁移。

## 必读上下文

- `.scratch/backend-v1/issues/07-python-toolchain.md`
- `docs/architecture/backend-boundaries.md`
- `docs/architecture/api-auth-permissions.md`
- `docs/architecture/testing-and-environments.md`
- `docs/adr/0001-separate-persistence-apps-from-use-case-coordination.md`
- `docs/adr/0002-use-server-side-session-authentication.md`
- `docs/adr/0003-python-312-django-52-pip-toolchain.md`

## 允许修改范围

- `backend/manage.py`
- `backend/config/`
- `backend/application/`，仅包结构，不得实现业务用例
- `backend/interfaces/api/`，仅 URL/DRF 装配，不得实现业务端点
- `backend/apps/accounts/`、`people/`、`venues/`、`scheduling/`、`training/`，仅 AppConfig、空包与空迁移包
- `backend/tests/` 中仅项目加载和配置烟雾测试
- `pytest.ini` 或等价 pytest 配置
- `.env.example`、`.gitignore`，仅与本任务真实读取配置同步
- 本任务文件的 `Progress`、`Answer`

不得创建任何业务模型、迁移、命令、查询或 API；不得修改 `docs/domain/` 或 `map.md`。

## 实施要求

- 源码布局必须与 `backend-boundaries.md` 一致，五个业务应用使用明确的完整 app label/path。
- 配置必须包含 Django auth、contenttypes、sessions 和 CSRF/auth/session 中间件；DRF 默认认证使用 SessionAuthentication，不引入 JWT。
- 设置必须实际读取最小环境变量并同步 `.env.example`；数据库选择变量固定为 `DJANGO_DATABASE_URL`，未设置时使用项目内 SQLite。生产 Cookie 安全行为不能与 ADR 0002 冲突。
- 此时尚无 `accounts.UserAccount`。为保证自定义用户在首次迁移前落地，本任务不得执行 `makemigrations`、`migrate`、`createsuperuser`，不得生成或提交 `db.sqlite3`，也不得把迁移命令写入运行手册。
- `manage.py check` 和 pytest 只证明配置可加载，不代表认证持久化已完成。

## 交付物

- 可导入的 Django 项目与约定包结构。
- SQLite 本地配置、Session/CSRF/DRF 基础配置和配置烟雾测试。
- 与真实配置读取一致的 `.env.example`。

## 验收命令

在 PowerShell、工作目录 `D:\newyoga` 执行：

```powershell
.\.venv\Scripts\python.exe -m compileall backend
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe -m pytest backend\tests -q
Test-Path backend\db.sqlite3
```

前三条必须退出 0；最后一条必须输出 `False`。另用文件检查确认五个应用已注册、`application` 与 `interfaces/api` 未注册为 Django app，且没有任何业务迁移文件。

## Answer

### 结果摘要

- 在固定 `backend/` 源码根目录建立可导入的 Django 5.2 项目骨架。
- 注册 `accounts`、`people`、`venues`、`scheduling`、`training` 五个空持久化应用；每个应用只有 `AppConfig`、包文件和空迁移包。
- 建立不注册为 Django app 的 `application`、`interfaces` 和 `interfaces/api` 包，并装配空的 `/api/v1/` URL 前缀。
- 配置 Django auth、contenttypes、sessions，Session/CSRF/auth 中间件，以及 DRF `SessionAuthentication` 和默认已认证权限。
- 配置项目内 SQLite 默认数据库、Session/CSRF Cookie 安全派生行为，并以烟雾测试证明项目、应用、配置和 URL 可加载。
- 未创建业务模型、业务迁移或 `db.sqlite3`，未执行 `makemigrations`、`migrate` 或 `createsuperuser`，未修改 `map.md` 或 `docs/domain/`。

### 改动文件

- `backend/manage.py`
- `backend/config/`：项目设置、根 URL、ASGI/WSGI。
- `backend/application/`：空的用例协调包。
- `backend/interfaces/`、`backend/interfaces/api/`：空 HTTP 适配器包与 V1 URL 装配。
- `backend/apps/accounts/`、`people/`、`venues/`、`scheduling/`、`training/`：五个 `AppConfig` 和空迁移包。
- `backend/tests/test_project_smoke.py`：6 个项目加载与配置烟雾测试。
- `pytest.ini`：pytest-django 设置模块和源码路径。
- `.env.example`：与设置实际读取完全一致的五个环境变量。
- `.scratch/backend-v1/issues/08-django-skeleton.md`：任务状态和本交接记录。

`.gitignore` 已在任务开始前包含 `.venv/`、Python/pytest 缓存、`.env` 和 SQLite 数据库忽略规则，因此未重复修改。

### 验收命令与结果

工作目录均为 `D:\newyoga`，Python 命令使用仓库 `.venv`。受限沙箱第一次调用 `.venv` 时无法访问用户级 CPython 3.12 基础解释器，随后严格按批准流程用相同 `.venv` 重跑，没有改用其他运行时。

| 命令 | 退出码 | 结果 |
|---|---:|---|
| `.\.venv\Scripts\python.exe -m compileall backend` | 0 | 所有骨架、配置和测试 Python 文件编译成功 |
| `.\.venv\Scripts\python.exe backend\manage.py check` | 0 | `System check identified no issues (0 silenced).` |
| `.\.venv\Scripts\python.exe -m pytest backend\tests -q` | 0 | `6 passed in 0.27s` |
| `Test-Path backend\db.sqlite3` | 0 | 输出 `False` |

额外验证：

- 对比 `settings.py` 与 `.env.example`：两侧变量完全一致，均为 `DJANGO_SECRET_KEY`、`DJANGO_DEBUG`、`DJANGO_ALLOWED_HOSTS`、`DJANGO_CSRF_TRUSTED_ORIGINS`、`DJANGO_DATABASE_URL`。
- 文件检查确认五个迁移目录仅有 `__init__.py`，业务迁移文件为 `NONE`，`models.py` 为 `NONE`。
- 在 `DJANGO_DEBUG=false` 且提供非默认 secret 的独立进程加载设置，输出 `PRODUCTION_COOKIE_CHECK=PASS`；生产 Session/CSRF Cookie 均为 Secure，Session Cookie 为 HttpOnly，CSRF Cookie 保持可供 Vue 读取。
- 最终再次确认 `backend/db.sqlite3` 不存在。

### 设计决定

- Django 项目模块为 `config`，源码根固定为 `backend/`；pytest 通过 `pythonpath = backend` 加载同一设置。
- 五个持久化应用使用完整配置路径 `apps.<name>.apps.<Name>Config`，明确 app label；`application` 与 `interfaces/api` 不进入 `INSTALLED_APPS`。
- `DJANGO_DATABASE_URL` 未设置时指向 `backend/db.sqlite3`；本任务只加载配置，不触发数据库创建。
- Session 与 CSRF Cookie 的 Secure 属性由 `not DEBUG` 派生；生产模式若仍使用开发默认 secret，设置直接拒绝启动。
- 当前没有 `accounts.UserAccount`，因此暂时保留 Django 默认 `auth.User` 且明确注释。后续账号模型任务必须在任何首次迁移前设置 `AUTH_USER_MODEL`。
- API 只装配 `/api/v1/` 空前缀，不创建认证或业务端点。

### 遗留问题

- 当前项目没有业务模型和任何迁移；Django 内置 session/auth 表也尚未创建，`manage.py check` 只证明配置可加载，不代表认证持久化完成。
- 下一项涉及账号模型的任务必须先实现自定义用户并设置 `AUTH_USER_MODEL`，之后才允许生成首次迁移和执行迁移。
- 本任务未获授权修改运行手册；真实迁移、启动和数据库命令应由后续任务成功执行后再写入 `docs/runbook/local-development.md`。
- PostgreSQL 配置虽可通过 `DJANGO_DATABASE_URL` 解析，但本任务没有建立或验证 PostgreSQL 环境。
