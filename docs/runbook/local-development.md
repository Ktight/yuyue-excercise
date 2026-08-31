# 本地开发运行手册

本文命令均已在 Windows PowerShell、工作目录 `D:\newyoga` 中实际执行成功。
项目要求 Python 3.12。当前工作副本的 `.venv/pyvenv.cfg` 可能仍指向已经删除的系统
Python；不要静默重建或覆盖用户环境。PostgreSQL 仅使用下述本地示例凭证，不能用于生产环境。

当前本地 SQLite 后端的一条可重复启动命令为：

```powershell
.\scripts\start_local_preview.ps1
```

脚本优先使用可启动的 `.venv`；若其解释器断链，则明确使用 Codex bundled Python 并复用
`.venv\Lib\site-packages`，随后执行 `check`、`migrate` 和前台 `runserver --noreload`。
它不创建、删除或覆盖虚拟环境。五角色预览账号只在显式传入 `-SeedPreviewAccounts` 时初始化。

## 环境变量

Django 实际读取以下变量，示例值见根目录 `.env.example`：

- `DJANGO_SECRET_KEY`
- `DJANGO_DEBUG`
- `DJANGO_ALLOWED_HOSTS`
- `DJANGO_CSRF_TRUSTED_ORIGINS`
- `DJANGO_DATABASE_URL`

未设置 `DJANGO_DATABASE_URL` 时使用 `backend/db.sqlite3`。设置为
`postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga` 时使用本地
PostgreSQL。

## SQLite 验证与运行

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py migrate --noinput
.\.venv\Scripts\python.exe -m pytest backend\tests -q
.\.venv\Scripts\python.exe backend\manage.py bootstrap_owner --help
.\.venv\Scripts\python.exe backend\manage.py runserver --noreload
```

开发服务器显示 `http://127.0.0.1:8000/` 后即可访问；在前台按 `Ctrl+C`
停止。

## PostgreSQL 验证与运行

先确保 Docker Desktop 已启动，再启动固定为 PostgreSQL 16 主版本的本地服务：

```powershell
docker compose config
docker compose up -d postgres
docker compose ps
docker compose exec -T postgres pg_isready -U newyoga -d newyoga
docker compose exec -T postgres postgres --version
```

服务应显示 `healthy`，并监听宿主机 `127.0.0.1:54329`。然后选择 PostgreSQL
并验证 Django：

```powershell
$env:DJANGO_DATABASE_URL = 'postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga'
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py migrate --noinput
.\.venv\Scripts\python.exe -m pytest backend\tests -q
.\.venv\Scripts\python.exe backend\manage.py runserver --noreload
```

这些命令仅用于日常开发。后端 V1 的发布验收必须使用下方隔离脚本，不能迁移
`backend/db.sqlite3` 或 `newyoga` 开发库。

## 后端 V1 隔离发布验收

以下命令已于 2026-08-11 使用 bundled CPython 3.12.13 实际成功执行：

```powershell
$workspacePython = 'C:\Users\82759\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\verify_backend_v1_suite.ps1 -BootstrapPython $workspacePython -Database sqlite
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\verify_backend_v1_suite.ps1 -BootstrapPython $workspacePython -Database postgres
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\verify_backend_v1_runtime.ps1 -BootstrapPython $workspacePython -Database sqlite -StartupTimeoutSeconds 20 -RequestTimeoutSeconds 5
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\verify_backend_v1_runtime.ps1 -BootstrapPython $workspacePython -Database postgres -StartupTimeoutSeconds 20 -RequestTimeoutSeconds 5
```

结果为 SQLite 683 passed/57 skipped、PostgreSQL 740 passed，并额外复跑 56 个
PostgreSQL 并发专项；两库均完成真实迁移、系统检查、迁移漂移和 OpenAPI 字节确定性。
runtime smoke 在隔离 SQLite/PG 上完成 WSGI import、有限 runserver，并精确断言匿名
`GET /api/v1/auth/session` 返回 401、`WWW-Authenticate: Session`、CSRF cookie 和统一错误外壳。
脚本无论成功或故意失败都会清理 TEMP、精确 PID、随机主库及 Django `test_` 派生库，
并验证开发库指纹不变。

生产媒体存储仍未交付；媒体上传稳定返回 `media_storage_unavailable`（503）。这仍是上线
阻塞，不能把媒体元数据和 fail-closed API 视为生产文件能力已经完成。

## 阶段7生产媒体验收（Windows PowerShell）

2026-08-12 已使用 bundled CPython 3.12.13、Docker Engine 29.6.2、PostgreSQL 16 和 Compose MinIO 通过任务54的分阶段验收。统一入口为：

```powershell
powershell.exe -ExecutionPolicy Bypass -File .\scripts\verify_stage7_media.ps1 `
  -BootstrapPython C:\Users\82759\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe `
  -Database all -TotalTimeoutSeconds 3600 -StageTimeoutSeconds 1200
```

入口为每个子阶段注册精确 PID，并在终止前用 Windows Toolhelp 快照登记根 PID 及全部后代；总 deadline 或阶段 deadline 到达时，通过有界 `taskkill /T`、精确 PID Stop 和有限 poll 确认登记进程全部不可见，仍可见即非零。`finally` 中每个 Docker/PostgreSQL/MinIO 外部命令也受 `CleanupTimeoutSeconds` 限制：单项失败会记录非零清理错误，但不会阻止继续尽力清理其余自有资源。故障合约会在已创建随机 PostgreSQL 主/测试库及唯一 MinIO prefix 后故意挂起一个 cleanup 命令，要求最终非零但其余自有资源仍清零，并行外部哨兵保持不变。`finally` 不清空整个 bucket。

真实 MinIO 两轮不是 SQLite 回落测试：统一入口会创建 `ny54_<随机值>` PostgreSQL 数据库并登记 Django 派生的 `test_ny54_<随机值>`，设置 `DJANGO_DATABASE_URL` 后真实迁移，再输出并断言 `stage7_media_database_vendor=postgresql` 和精确数据库名。仅在该 PostgreSQL + Django HTTP/ORM + MinIO 三系统组合下执行媒体矩阵，结束后逐库终止连接、删除并查询残留为零。
