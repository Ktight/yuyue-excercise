# 47 后端 V1 三角色闭环与发布前验收

Status: ready-for-agent
Progress: resolved
Type: verification
Blocked by: 46

## 目标

以真实根 URLConf 完成三角色业务闭环、OpenAPI 构建产物、双数据库全量、必要 PostgreSQL 并发与隔离运行交付复验；只记录真实通过结果，不扩展业务范围，不迁移开发数据库，不把媒体元数据/fail-closed 误报为生产文件功能上线。

## 必读上下文

- `AGENTS.md`
- `.scratch/backend-v1/spec.md`
- `.scratch/backend-v1/execution-protocol.md`
- `.scratch/backend-v1/issues/44-plan-role-queries-backend-closure.md`
- `.scratch/backend-v1/issues/45-openapi-foundation-core-resources.md`
- `.scratch/backend-v1/issues/46-openapi-scheduling-training-publication.md`
- `.scratch/backend-v1/issues/23-stage2-integration-review.md`
- `.scratch/backend-v1/issues/28-stage3-integration-review.md`
- `.scratch/backend-v1/issues/35-stage4-integration-review.md`
- `.scratch/backend-v1/issues/43-stage5-integration-review.md`
- `docs/architecture/testing-and-environments.md`
- `.env.example`
- `docs/runbook/local-development.md`
- 根 URLConf、全部现有 API/queries 与阶段 2–5 集成测试

## 允许修改范围

- `backend/tests/test_backend_v1_role_closure.py`（可新增）
- `backend/tests/test_backend_v1_contract_closure.py`（可新增）
- `scripts/verify_backend_v1_runtime.ps1`（可新增；仅隔离迁移、有限启动、HTTP smoke 与清理）
- `scripts/verify_backend_v1_suite.ps1`（可新增；仅洁净锁安装、双库测试/check/迁移漂移与临时环境清理）
- `.env.example`（仅在代码真实读取变量与当前清单不一致时）
- `docs/runbook/local-development.md`（仅写入本任务实际成功复跑的命令和结果，删除已被真实实现推翻的陈述）
- 本任务文件的 `Progress`、`Answer`、`Comments`

发现业务源码、schema、路由、迁移或配置缺陷时不得越权修复；记录最小反例并报告总控。不得修改业务源码、迁移、配置、map、架构或领域文档。

## 集成矩阵、运行隔离与反例

- owner、coach、member 的既有业务闭环、前端可组合证据、Session/CSRF、scope-first 404、403/409/503、统一错误外壳、字符串 ID、UTC、游标和 OpenAPI operation 完整性均须由真实根路径覆盖；不得引入 dashboard/Tab endpoint 或持久化聚合结果。
- OpenAPI 只验收 `openapi/backend-v1.json` 构建产物及其可复现性；明确证明根 URLConf 没有匿名或认证后的 schema/docs HTTP 端点。
- PostgreSQL 复跑阶段 2–5 已签字的必要竞争专项；不得用 SQLite、mock lock 或 sleep 重签并发结论。
- 新建唯一临时 SQLite 文件数据库，执行真实 `migrate --noinput`、WSGI import、有限时长 `runserver --noreload`，再对真实 `/api/v1/auth/session` 发起未认证请求并断言精确认证状态/错误外壳。绝不使用或覆盖仓库 `backend/db.sqlite3`。
- PostgreSQL 通过管理员连接创建仅供本次验收的唯一数据库名，在该隔离库执行同样的真实 migrate、WSGI import、有限 runserver 与认证入口请求；禁止使用 `newyoga` 开发库，结束后必须 drop 临时库。
- `scripts/verify_backend_v1_runtime.ps1` 必须对 SQLite 路径、PostgreSQL 数据库名和进程 PID 做精确校验；使用 `try/finally`，启动 deadline 与 HTTP timeout 均有限，`Start-Process` 使用隐藏窗口并重定向日志；无论成功或失败均停止且等待子进程退出、删除临时 SQLite/日志并删除临时 PG 数据库。不得启动无界守护进程，不得留下环境变量或进程。
- 两个脚本都接收必填绝对路径 `-BootstrapPython`，验证其存在且为 CPython 3.12；不得调用 `py`、PATH `python` 或仓库 `.venv`。suite 脚本在唯一 TEMP venv 从 `requirements/resolved.txt` 安装、`pip check`；SQLite 模式使用唯一 TEMP 文件库，PostgreSQL 模式必须创建唯一随机验收库而非 `newyoga` 开发库，然后执行 check、迁移漂移、全量/PG 并发测试，并在 `finally` 删除临时 SQLite 或 drop 临时 PG 库、清除环境变量和 venv。runtime 脚本同样自建洁净 venv，且在 `finally` 精确停止自己启动的 PID：若仍运行则 `Stop-Process -Id $pid -Force`，随后 `Wait-Process -Id $pid -Timeout 5`；进程仍存在、临时 DB/dropdb/文件/目录任一清理失败均 `throw` 并返回非零。
- runtime 脚本结束前必须用保存的精确 PID 做残留断言；不得以模糊进程路径扫描替代所有权清理。外层验收另执行带 `throw` 的残留扫描作为附加证据，发现匹配进程必须非零退出。
- 反例：空库 migration/import 失败而全量测试仍绿；请求实际落到开发库；runserver 启动后未清理；只做 WSGI import 不发 HTTP；只检查任意响应而不验证认证入口；临时 PostgreSQL 库复用固定名称或 cleanup 失败仍报告通过。
- `.env.example` 必须与实际配置读取双向一致；runbook 只能记录本任务真实成功的隔离命令和结果，且继续声明生产媒体存储未交付。
- 明确排除：前端、生产媒体存储/格式容量、财务课包、通知、预约、历史导入、动作库、操作日志。

## 验收命令

```powershell
$workspacePython = 'C:\Users\82759\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
if (-not (Test-Path -LiteralPath $workspacePython -PathType Leaf)) { throw "Bundled CPython missing: $workspacePython" }
$pythonVersion = & $workspacePython --version 2>&1
if ($LASTEXITCODE -ne 0 -or $pythonVersion -notmatch '^Python 3\.12\.') { throw "Expected bundled CPython 3.12, got: $pythonVersion" }
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\verify_backend_v1_suite.ps1 -BootstrapPython $workspacePython -Database sqlite
if ($LASTEXITCODE -ne 0) { throw 'SQLite full-suite verification failed' }
docker compose up -d postgres
if ($LASTEXITCODE -ne 0) { throw 'docker compose up failed' }
docker compose exec -T postgres pg_isready -U newyoga -d newyoga
if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL readiness failed' }
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\verify_backend_v1_suite.ps1 -BootstrapPython $workspacePython -Database postgres
if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL full-suite verification failed' }
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\verify_backend_v1_runtime.ps1 -BootstrapPython $workspacePython -Database sqlite -StartupTimeoutSeconds 20 -RequestTimeoutSeconds 5
if ($LASTEXITCODE -ne 0) { throw 'SQLite runtime smoke failed' }
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\verify_backend_v1_runtime.ps1 -BootstrapPython $workspacePython -Database postgres -StartupTimeoutSeconds 20 -RequestTimeoutSeconds 5
if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL runtime smoke failed' }
$residual = @(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like 'python*' -and $_.Path -like (Join-Path $env:TEMP 'newyoga-task47-*') })
if ($residual.Count -ne 0) { throw "Task 47 left Python processes: $($residual.Id -join ',')" }
```

## Answer

已完成后端 V1 发布前闭环验收，未修改业务源码、模型、迁移、schema、根路由或总控地图。

实现：

- 新增 `backend/tests/test_backend_v1_role_closure.py`，以真实 Session/CSRF 覆盖 owner、coach、member 的课程/训练记录闭环、401/403/404/409、scope-first 隐藏、字符串 ID、UTC，以及合法媒体写请求稳定 503 且零持久化。
- 新增 `backend/tests/test_backend_v1_contract_closure.py`，验证根 URLConf 生成物与 `openapi/backend-v1.json` 字节一致、operationId 唯一、无 schema/docs HTTP 路由、业务 ID 为 string、时间为 date-time、错误外壳统一。
- 新增 `scripts/verify_backend_v1_suite.ps1` 和 `scripts/verify_backend_v1_runtime.ps1`。二者只接受显式 bundled CPython 3.12，安装前精确解析锁文件，使用唯一 TEMP 根容纳 venv/db/log/schema，执行 `pip check`/精确 25 包 freeze；所有成功/失败路径均在 finally 恢复环境、清理 TEMP，并验证开发 SQLite 指纹不变。PG 清理会终止连接、分别 drop 主库与 `test_` 派生库，再查询 `pg_database` 断言二者不存在。
- 更新 `docs/runbook/local-development.md`，仅在真实成功后记录带 `-ExecutionPolicy Bypass` 的隔离发布命令和结果，并明确生产媒体存储仍未交付。

真实验证（工作目录 `D:\newyoga`，bootstrap 为 `C:\Users\82759\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe`，`Python 3.12.13`）：

- `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\verify_backend_v1_suite.ps1 -BootstrapPython <bundled-python> -Database sqlite`：成功；随机文件 `C:\Users\82759\AppData\Local\Temp\newyoga-task47-suite-d300e15af645411497e2f224095dbe75\db.sqlite3`；真实 migrate、`check`、`makemigrations --check --dry-run`、两次 OpenAPI 字节比较均通过；`683 passed, 57 skipped in 265.28s`；`locked_packages=25`；TEMP 清理完成。
- `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\verify_backend_v1_suite.ps1 -BootstrapPython <bundled-python> -Database postgres`：成功；随机主库 `ny47_e205f0dd7ae84c21bba4f797ec324901_newyoga`，派生测试库 `test_ny47_e205f0dd7ae84c21bba4f797ec324901_newyoga`；真实 migrate/check/漂移/OpenAPI 通过；全量 `740 passed in 343.40s`，必要并发专项 `56 passed in 63.65s`；两库删除后系统目录计数均为 0，TEMP 清理完成。
- SQLite runtime：随机文件 `C:\Users\82759\AppData\Local\Temp\newyoga-task47-runtime-20e072b467ea4477a2d0adcd707735f9\runtime.sqlite3`；migrate 成功；WSGI=`WSGIHandler`；隐藏 runserver PID `15648`、端口 `51011`；启动 791ms；匿名 session HTTP=401，code=`authentication_required`，并断言 `WWW-Authenticate: Session`、`csrftoken`、`details={}`、非空 `request_id`；PID 等待退出且 TEMP 清理完成。
- PostgreSQL runtime：随机主库 `newyoga_task47_runtime_e723faa2fb064e0298aa055144a23279`；migrate 成功；WSGI=`WSGIHandler`；隐藏 runserver PID `35536`、端口 `58092`；启动 1325ms；相同 401 认证入口契约通过；PID、主库、派生测试库和 TEMP 全部清理。
- 故意失败路径：suite 在创建 `ny47_bd73b58cbd1d43c3a3eb87d25c60eab5_newyoga` 后按预期非零退出，但主库/派生库/TEMP 均清理；runtime 在启动 PID `33780` 后按预期非零退出，PID 被精确停止等待，主库/派生库/TEMP 均清理。两次均输出 cleanup complete，未遗留任务 Python 进程。
- 开发库 `backend/db.sqlite3` 全程保持 `present|143360|639214319787534151|A8E33691C6BA2280DD88580269DBA1526BC1EE4A90270B57BB3B5A2992D4B9FF`，长度、mtime 与 SHA-256 前后完全一致；未连接或迁移 `newyoga` 开发 PG 库。

遗留上线阻塞：生产媒体对象存储仍未交付。合法上传仅完成权限/状态/scope 校验后稳定返回 `media_storage_unavailable`（503）且零持久化；不得宣称生产文件功能完成。

独立审查返修（2026-08-11）：

- runtime 现在保存调用前 `DJANGO_SETTINGS_MODULE` 的存在状态与原值，在任何 Django 命令前强制设为 `config.settings`，finally 按“原先存在则恢复原值、原先不存在则删除变量”精确恢复。以调用前预置 `malicious.settings` 的 SQLite 成功路径验证：仅随机隔离库完成迁移，HTTP 401 smoke 通过，结束后原恶意值完整恢复；另以变量原先不存在的 `-FailAfterStart` 路径验证 finally 后仍不存在。
- runtime 与 suite 现使用同一严格锁预检：规范化包名、仅接受安全的 `name==PEP440-version` 单行、拒绝 URL/editable/本地路径/非精确版本/规范化重复，且在创建 TEMP/venv 前要求恰好 25 包。安装后均执行 `pip check`，并把 `pip freeze` 规范化集合与锁集合做全等比较。五类非法锁反例均在约 3.4 秒内稳定非零，`venv_or_runtime_temp_created=0`。
- runtime 清理精确 PID 时，无论自然退出或 `Stop-Process -Force`，均执行 `Wait-Process -Id <saved pid> -Timeout 5`，之后再由 `Get-Process` 断言不存在。SQLite 成功 PID `31476`、故意失败 PID `33932`、PG 成功 PID `4344` 均输出 `runserver_pid_cleaned`，最终任务 PID 残留为 0。
- 返修后 SQLite runtime 成功：随机库 `...\newyoga-task47-runtime-0a90ebfe5d904fd09877e0e7f564a403\runtime.sqlite3`，WSGIHandler，HTTP 401，启动 1295ms，`locked_packages=25`，恶意 settings 覆盖/恢复反例通过。SQLite `-FailAfterStart` 故障注入按预期失败后清理完成并恢复 settings“不存在”状态。共享代码影响 PG，故补跑 PG runtime：随机库 `newyoga_task47_runtime_c6033e14d67e419fb7e14e165c21334f`，PID `4344`，HTTP 401，启动 1304ms，25包全等，主库/派生库/TEMP/PID 全清理。
- 两个脚本均通过 PowerShell AST 解析；未重复无关全量测试。开发 SQLite 指纹仍为 `present|143360|639214319787534151|A8E33691C6BA2280DD88580269DBA1526BC1EE4A90270B57BB3B5A2992D4B9FF`。

## Comments

### 三项返修最终独立复审签字（窗口 1，2026-08-11）：通过

上轮三个 finding 均已关闭，无剩余最小反例：

- runtime 在任何 Django 命令前显式固定 `DJANGO_SETTINGS_MODULE=config.settings`，并保存调用前变量是否存在及原值；finally 对“原先存在”恢复原值、对“原先不存在”删除变量。不存在恶意 settings 绕过隔离库的路径。
- runtime 与 suite 均在创建 task TEMP/venv 或调用 pip 前，使用相同的严格数字 PEP 440 子集解析 exact pins，规范化包名并拒绝重复，且强制恰好25项；URL、editable、本地路径、非精确范围和规范名重复均无法进入安装。安装后两者都执行 `pip check`，再将规范化 `pip freeze` 与锁集合做全等比较。
- runtime 对保存的精确 runserver PID，在必要时 `Stop-Process -Force` 后执行 bounded `Wait-Process -Id <pid> -Timeout 5`，随后用 `Get-Process` 断言不存在；成功与 `-FailAfterStart` 路径共用同一 finally。

本窗口实际验证：

1. 预置 `DJANGO_SETTINGS_MODULE=malicious.settings` 后在同一 PowerShell 进程运行 SQLite runtime 成功：真实 migrate、WSGI、HTTP 401/Session/CSRF/request-id smoke 均通过，`locked_packages=25`；结束后 `settings_after=malicious.settings`，证明原值精确恢复。PID `25852` 已等待并清理，`runtime_temp_dirs=0`、`runtime_python_processes=0`。
2. 以包含非精确范围的 `requirements/base.txt` 注入 `-RequirementsPath`：约4秒内在创建 TEMP/venv 前非零拒绝，`temp_before=0`、`temp_after=0`。当前严格版本正则也静态排除 URL、本地路径、editable 与非版本文本，规范化重复由同一预检显式拒绝。
3. 开发 SQLite 指纹仍为 `present|143360|639214319787534151|A8E33691C6BA2280DD88580269DBA1526BC1EE4A90270B57BB3B5A2992D4B9FF`。

PostgreSQL runtime 的共享路径已由 Answer 记录真实复跑：25包全等、HTTP smoke、精确PID等待、随机主库与派生 `test_` 库终止连接/drop/系统目录0、TEMP/PID 0；库名白名单及长度均安全低于63字节。SQLite/PG suite、全量和PG并发证据未回退。runbook 继续明确生产媒体存储未交付、503 fail-closed仍为上线阻塞。

改动保持在任务47授权的测试、验证脚本、runbook与任务文件内；未修改业务源码、模型、迁移、schema、根路由或map。Standards与Spec最终结论均为通过，正式签字。

### 独立最终审查结论（窗口 1，2026-08-11）：暂不通过

角色/API/双库结果与多数清理边界有充分证据，但运行时验收脚本仍有三个确定性缺陷：

1. **[P1] runtime 脚本未隔离 `DJANGO_SETTINGS_MODULE`，存在先污染、后发现的开发库风险。** `verify_backend_v1_runtime.ps1` 只保存/覆盖 `DJANGO_DATABASE_URL` 与 `PYTHONPATH`，没有保存并强制设置 `DJANGO_SETTINGS_MODULE=config.settings`。最小反例：调用环境预设一个忽略临时 URL 的其他 settings 模块；`manage.py` 的 `setdefault` 不会覆盖它，真实 `migrate` 可先写入非隔离数据库。事后的 `backend/db.sqlite3` 指纹比较只能报告污染，不能满足“绝不触碰”。应保存原值、运行期间显式固定 `config.settings`，并在 finally 恢复。
2. **[P1] runtime 脚本没有兑现“两脚本均精确锁定”的契约。** suite 脚本会在安装前解析 exact pins、拒绝不安全条目，并将 `pip freeze` 与锁集合全等比较；runtime 脚本仅执行 `pip install -r` 和 `pip check`，没有 exact-pin/重复规范化/URL-path-editable-options 预检，也没有 freeze 集合全等。最小反例：锁文件加入 URL、本地路径或额外可安装项，runtime 会先读取/安装且仍可能 `pip check` 通过。应在创建 venv/pip 前采用同一安全解析，并在安装后机器比较完整锁集合。
3. **[P2] 精确 PID 清理未执行任务冻结的 bounded `Wait-Process`。** runtime 在 `Stop-Process -Id <saved pid> -Force` 后用 `Get-Process` 每100ms轮询，未调用任务明确要求的 `Wait-Process -Id <saved pid> -Timeout 5`。该轮询能观察进程消失，但没有兑现指定的精确等待/退出确认接缝；应按冻结条款等待保存的精确 PID，随后再做残留断言。

本窗口实际执行 SQLite runtime `-FailAfterStart` 故障注入：按预期非零退出；真实 migrate 与 WSGI import 完成后启动 PID `26316`，finally 停止该 PID；`runtime_temp_dirs=0`、`runtime_python_processes=0`，开发 SQLite 指纹仍为 `present|143360|639214319787534151|A8E33691C6BA2280DD88580269DBA1526BC1EE4A90270B57BB3B5A2992D4B9FF`。这证明现有正常调度下的故障清理有效，但不能排除上述环境注入、非法锁和精确等待反例。

其余核对通过：suite 使用 bundled CPython 3.12、唯一 TEMP、精确锁、try/finally 与 ExecutionPolicy；SQLite/PG 隔离命名明确，PG 主库和 Django `test_` 派生库名称均安全低于63字节，白名单终止连接/drop/系统目录零残留逻辑完整；HTTP smoke 有有限启动/请求时限并断言401、Session头、CSRF cookie、request_id和空details；三角色Session/CSRF、scope顺序（含场馆 owner-only 例外）、503、字符串ID/UTC/游标/OpenAPI由新增闭环及既有全量覆盖；Answer记录SQLite 683/57 skipped、PG 740、PG并发56及开发库指纹；runbook仅记录隔离命令并继续把生产媒体存储列为上线阻塞。未发现业务源码、模型、schema、根路由或map越界修改。

由于以上三个最小反例未关闭，本轮不签字。仅修改任务47 Comments，未改实现或总控地图。

执行窗口自检通过，待独立审查。发布验收结论仅覆盖后端 V1 当前范围；生产媒体存储保持明确上线阻塞。

### 执行窗口返修说明（2026-08-11）

已逐项关闭上方三个问题：设置模块在首个 Django 命令前固定且按存在状态精确恢复；runtime/suite 均在任何 TEMP/venv 创建前验证安全且恰好25包的锁集合，并在安装后做 `pip check`/freeze全等；精确 PID 停止后使用 bounded `Wait-Process -Timeout 5`，再断言进程不存在。恶意 settings、settings 原先不存在、五类非法锁、成功启动与故意失败均有真实反例证据；共享 PG runtime 已复跑通过。待独立复审签字。生产媒体存储上线阻塞声明不变。
