# 11 PostgreSQL 验证环境与本地运行手册

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 10

## 目标

建立可重复启动的 PostgreSQL 验证环境，使现有迁移和测试能明确选择 SQLite 或 PostgreSQL，并只把实际执行成功的命令写入本地运行手册。

## 必读上下文

- `.scratch/backend-v1/issues/07-python-toolchain.md`
- `.scratch/backend-v1/issues/08-django-skeleton.md`
- `.scratch/backend-v1/issues/09-auth-model-first-migration.md`
- `.scratch/backend-v1/issues/10-first-owner-bootstrap.md`
- `docs/architecture/testing-and-environments.md`
- `docs/architecture/data-model.md`
- `docs/architecture/transactions-concurrency.md`

## 允许修改范围

- `compose.yaml` 及仅用于本地 PostgreSQL 验证的容器配置
- `backend/config/` 中数据库与安全环境配置
- `backend/tests/` 中配置选择和迁移烟雾测试；不得增加尚无业务命令可支撑的并发测试
- `.env.example`、`.gitignore`、pytest 配置和依赖清单，仅与本任务真实配置/驱动需求同步
- `docs/runbook/local-development.md`
- 与 PostgreSQL 主版本/本地验证方式直接相关的新 ADR（若形成长期选择）
- 本任务文件的 `Progress`、`Answer`

不得创建业务模型、命令、查询或 API，不得修改 `docs/domain/` 或 `map.md`。

## 实施要求

- PostgreSQL 主版本必须被 Django 5.2 官方支持并在 `compose.yaml` 中固定；选择依据和实际镜像版本写入 Answer，若形成长期部署兼容决定则写 ADR。
- Django 通过代码实际读取的环境变量选择 SQLite 或 PostgreSQL；`.env.example` 与读取入口双向一致，不包含尚未使用的媒体、云或部署变量。
- Docker Compose 中的凭证只使用本地非生产示例；真实秘密不得提交。服务必须有健康检查，数据库名、用户和端口与 `.env.example`/运行手册一致。
- 使用真实 PostgreSQL 执行现有迁移、`check` 和当前测试；当前尚无排课命令，不得把迁移成功表述为并发规则已验收。
- 在 Windows PowerShell、`D:\newyoga` 中实际验证 `.venv`、SQLite 迁移/测试、首老板命令帮助、开发服务器启动，以及 PostgreSQL 启动/健康/迁移/测试后，才创建或更新运行手册。
- 当前检测到 Docker CLI 29.6.2，但默认沙箱无法访问 Docker daemon。若获得必要批准后仍不能连接 daemon 或下载固定镜像，将任务标记为 `blocked`，唯一阻塞条件写清，不得伪造 PostgreSQL 成功记录。

## 交付物

- 可启动且带健康检查的本地 PostgreSQL Compose 配置。
- SQLite/PostgreSQL 可显式选择的 Django 配置和配置测试。
- 与真实读取一致的 `.env.example`。
- 只包含实际成功命令的 `docs/runbook/local-development.md`。

## 验收命令

在 PowerShell、工作目录 `D:\newyoga` 执行并记录退出码：

```powershell
docker compose config
docker compose up -d postgres
docker compose ps
docker compose exec -T postgres pg_isready -U newyoga -d newyoga
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py migrate --noinput
.\.venv\Scripts\python.exe -m pytest backend\tests -q
$env:DJANGO_DATABASE_URL = 'postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga'
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py migrate --noinput
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

Compose 配置必须使用上述仅限本地的数据库名、用户、密码和宿主端口，使验收命令与 `.env.example` 精确一致。还必须用 `backend\manage.py runserver --noreload` 实际观察开发服务器成功启动后再停止进程，并双向搜索环境变量读取入口与 `.env.example`。Answer 必须记录实际使用的变量名、数据库类型和安全脱敏后的连接目标。

## Answer

### 决策与实现

- PostgreSQL 本地验证主版本固定为 16，Compose 镜像为 `postgres:16-alpine`；容器内实际版本为 PostgreSQL 16.14。Django 5.2 官方支持 PostgreSQL 14 及以上，PostgreSQL 16 因而处于支持范围。最初尝试的 PostgreSQL 17 官方标签被当前 Docker Hub 端点返回为 `not found`，随后使用本机已有的官方 PostgreSQL 16 镜像完成真实验证。
- 新增 `compose.yaml`：本地数据库/用户为 `newyoga`，仅本地密码为 `newyoga-local`，宿主端口绑定 `127.0.0.1:54329`，包含 `pg_isready` 健康检查和命名数据卷。
- 新增 `backend/config/database.py`，`DJANGO_DATABASE_URL` 未设置时明确选择项目内 SQLite，设置时通过 URL 明确选择 PostgreSQL；`backend/config/settings.py` 使用该入口。
- 增加 SQLite/PostgreSQL 配置选择、迁移叶节点已应用和 PostgreSQL 主版本烟雾测试；调整原项目烟雾测试以兼容 pytest-django 的 `test_newyoga` 测试库命名。
- `.env.example` 与代码真实读取保持一致，并列出 SQLite 默认 URL 与本地 PostgreSQL 备选 URL。
- 新增 `docs/runbook/local-development.md`。手册只收录本任务中实际执行成功的命令，并明确普通测试不等于业务并发验收。
- 本任务没有形成生产部署兼容性决定，因此没有新增 ADR；未修改 `map.md` 或 `docs/domain/`。

版本选择依据：

- Django 5.2 发布说明：<https://docs.djangoproject.com/en/5.2/releases/5.2/#dropped-support-for-postgresql-13>
- PostgreSQL 官方版本策略：<https://www.postgresql.org/support/versioning/>

### 实际环境变量与连接目标

代码和 `.env.example` 双向搜索得到同一组变量：

- `DJANGO_SECRET_KEY`
- `DJANGO_DEBUG`
- `DJANGO_ALLOWED_HOSTS`
- `DJANGO_CSRF_TRUSTED_ORIGINS`
- `DJANGO_DATABASE_URL`

数据库类型和目标：

- SQLite：`D:\newyoga\backend\db.sqlite3`
- PostgreSQL：`postgresql://newyoga:***@127.0.0.1:54329/newyoga`

### 验证结果

- `docker compose config`：退出码 0。
- `docker compose up -d postgres`：退出码 0；创建并启动 `newyoga-postgres-1`。
- `docker compose ps`：退出码 0；服务状态 `healthy`，端口为 `127.0.0.1:54329->5432/tcp`。
- `docker compose exec -T postgres pg_isready -U newyoga -d newyoga`：退出码 0，数据库接受连接。
- `docker compose exec -T postgres postgres --version`：退出码 0，实际版本 `16.14`。
- 仓库 `.venv`：Python 3.12.10。
- SQLite `manage.py check`：退出码 0，无问题。
- SQLite `manage.py migrate --noinput`：退出码 0，无待应用迁移。
- SQLite `pytest backend\tests -q`：退出码 0，`22 passed, 1 skipped`；跳过项为 PostgreSQL 专用版本检查。
- PostgreSQL `manage.py check`：退出码 0，无问题。
- PostgreSQL 首次 `manage.py migrate --noinput`：退出码 0，完整应用 `contenttypes`、`auth`、`accounts`、`sessions` 迁移；最终复跑无待应用迁移。
- PostgreSQL 最终 `pytest backend\tests -q`：退出码 0，`23 passed`。
- `manage.py bootstrap_owner --help`：退出码 0，帮助正常显示。
- SQLite 和 PostgreSQL 下均实际观察到 `manage.py runserver --noreload` 在 `http://127.0.0.1:8000/` 成功启动，随后用 `Ctrl+C` 主动停止；主动中断的进程退出码为 1，不作为启动失败。
- `manage.py makemigrations --check --dry-run`：退出码 0，`No changes detected`。

当前验证只证明 SQLite/PostgreSQL 配置选择、连接、迁移和现有普通测试通过。排课业务命令尚未实现，因此业务并发规则仍未实现、也未被本任务验收。
