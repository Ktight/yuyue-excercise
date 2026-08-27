# 54 阶段 7 生产媒体三系统整体验收

Status: ready-for-agent
Progress: resolved
Type: integration
Blocked by: 53

## 目标

独占验收真实 PostgreSQL、真实 MinIO 与 Django HTTP 的生产媒体闭环、崩溃恢复和发布交付。不得修改业务实现；发现缺陷写 Comments 并退回所属任务。

## 必读上下文

- 任务 48–53
- 任务 43、46、47
- `docs/architecture/testing-and-environments.md`
- `.env.example`、Compose、runbook、发布验证脚本
- 阶段7全部实现与测试

## 允许修改范围

- `backend/tests/test_stage7_media_integration.py`（可新增）
- `backend/tests/test_stage7_media_postgres_concurrency.py`（可新增）
- `backend/tests/test_stage7_media_minio.py`（可新增）
- `scripts/verify_backend_v1_suite.ps1`（仅纳入 MinIO/新锁/阶段7）
- `scripts/verify_backend_v1_runtime.ps1`（仅媒体配置 readiness，不上传业务 fixture）
- `scripts/verify_stage7_media.ps1`（可新增，唯一 TEMP/隔离 PG/唯一 bucket prefix/清理）
- `docs/runbook/local-development.md`
- 本任务文件的 Progress、Answer、Comments

不得修改模型/迁移、application、API、Adapter/config、requirements、Compose、OpenAPI、map、架构或领域文档。

## 必验矩阵

- 真实根 Session/CSRF：课程 coach 上传图片/视频、owner/coach/member 短 URL GET、coach 删除；owner+coach 只在本人课程写，outsider 404，停用/取消及错误顺序不回退。
- 内容/资源：同私有 bucket、无匿名 GET、无 storage_key DTO、key 无文件名/穿越、大小/类型/数量边界、URL TTL、图片视频最终字节一致。
- 上传故障状态：put 前失败、put 中断、put 成功后 DB finalize 失败、进程在 put 后退出；逐项断言 API、MediaStorageOperation、media 行、对象和 worker 重试最终事实。
- 删除故障状态：pending_delete+operation 原子提交、存储失败、存储成功后最终 DB 删除失败、worker 崩溃/processing 租约过期；逐项断言查询立即隐藏、不得丢 key、不得假 204、最终对象/媒体/operation 精确。
- 对象存储三条外部调用逐项冻结：
  - `put` 超时/连接/认证/bucket/SDK 失败：HTTP 503，`error.code == media_storage_unavailable`；无 ready media，upload_cleanup 可重试事实与对象终态精确。
  - `delete` 超时/连接/认证/bucket/SDK 失败：HTTP 503，`error.code == media_storage_unavailable`；不得返回204，pending_delete media/key/delete operation 保留且查询继续隐藏。NoSuchKey 单独仍是幂等成功，不属于失败。
  - `temporary_get_url`/presign 失败：media list、detail 与 record 内嵌媒体均整体返回 HTTP 503，`error.code == media_storage_unavailable`；不得返回半列表、空 URL、裸 key 或 SDK 细节。
- 上述三条都必须有真实 Adapter/MinIO 可达成功对照和故障注入反例：成功 put 必须可到达201、成功 delete 必须可到达204、成功 presign 必须返回有限 URL。不得把当前“无条件 POST/DELETE 503”的旧 fail-closed 占位文案或行为当成新生产错误处理证据；任一路径回退500、其他503 code或旧无条件503均失败。
- PostgreSQL 竞争：同记录最后一个名额双上传只能一胜；同 media 双 DELETE 只有一次有效 port 调用且另一方精确 409/404；DELETE vs reorder 不能把 pending_delete 重新纳入排序；上传数量上限不可穿透；恢复器 vs 用户重试同一 operation 只能一方执行存储；上传 finalize 与账号/教练停用；两个 worker `skip_locked` 不重复处理。独立 PID/连接、屏障、`pg_blocking_pids` 或真实 blocker、有限 timeout、无 sleep/mock lock。
- 每个场景断言完整有序 media tuple（含 storage_state）、operation tuple、对象 key 集合、port 次数和双方结果，不能只 count。恢复 upload_cleanup 前必须构造“key 已被有效 media 引用”反例并证明不会误删。

## 发布与清理

- `.env.example` 与配置读取双向一致；Compose MinIO 健康/init 私有 bucket；runbook 只记录本任务真实成功命令。
- 任务50必须已经同步修复 suite/runtime 的动态精确锁读取；本任务只复验两入口在 boto3 新锁下安全预检、pip check/freeze 全等和实际动态包数，不得在任务54首次修复固定25包。
- clean venv 锁全等；SQLite 全量、PG 全量+阶段2–7并发、OpenAPI 双生成；真实 MinIO 专项至少连续两轮。
- 唯一 TEMP、随机隔离 PG 库、唯一 MinIO prefix。finally 精确停止 PID、drop 主/派生 PG 库、删除所有 prefix 对象和 TEMP、恢复全部环境变量；任一残留非零退出。
- 结论必须写“生产图片/视频原文件存储已验收”的准确范围，同时继续声明未交付转码、封面、CDN、分片上传、病毒扫描和云厂商部署认证。

## 红 → 绿 seam 与反例

- 本任务测试先对故障注入/真实 MinIO/PG 竞争形成红灯；若红灯属于49–53实现，不得在本任务越权修源码。
- 最小反例：fake storage 全绿但 MinIO 私有/URL/幂等失败；on_commit 吞错；DB 失败后孤儿对象无 operation；DELETE 503 后行/key消失；worker 双处理；cleanup 漏对象/库/PID仍报告成功；put/delete/presign 任一异常被500、泛化503或旧 fail-closed 占位吞掉。
- HTTP 错误矩阵必须精确：超大小=413 `media_file_too_large`，超数量=409 `media_limit_reached`，DB finalize=503 `media_persistence_unavailable`，对象存储 put/delete/presign 失败全部且仅为503 `media_storage_unavailable`；任一返回规划外替代状态/code 即失败。

## 验收

执行 `verify_stage7_media.ps1` 的 SQLite、PostgreSQL+MinIO 两模式；分别记录数据库名、bucket/prefix、双方竞争结果、全量数、OpenAPI hash、TEMP/PG/object/PID 零残留。Docker/MinIO/PG 无法真实启动则 blocked，严禁用 fake 代替。

## Answer

2026-08-12 验证器最终补充：Stop/Wait现冻结根PID与全部后代并在有限deadline内逐项确认不可见；真实挂起cleanup合约在同一运行持有随机PG主/测试库和唯一MinIO prefix，超时后继续清零其他自有资源、最终非零且保留外部哨兵。洁净合约连续两轮分别 `5 passed in 142.31s`、`5 passed in 141.19s`；最终PG/TEMP/prefix残留均为0，check/迁移漂移通过，任务保持resolved。

2026-08-12 最终复审返修结论：统一入口的正常阶段与 finally 清理阶段现均有有限 deadline 和精确 PID 树清理；真实资源合约 `3 passed in 97.93s`，证明仅清本次登记的 PG 主/测试库与唯一 MinIO prefix、保留并行外部资源并恢复 TEMP/环境。最终真实 PostgreSQL `ny54_9a2bf5e72a444c33a70b78c074402e07` + Django HTTP/ORM + MinIO 连续两轮均 `3 passed`，`check` 为 0 issues、迁移漂移为 `No changes detected`，入口 `81.6s` 正常结束并输出 `stage7_cleanup=complete`。最终 PG/TEMP/合约TEMP残留均为0，Compose PostgreSQL/MinIO保持healthy。完整证据与设计决定见 Comments 最新条目。

按用户要求暂停，尚未开始任务54验收。未运行 SQLite/PostgreSQL/MinIO/OpenAPI/发布脚本或 HTTP smoke，未创建任务54测试、进程、容器、临时数据库、对象前缀或 TEMP 环境，不能作任何阶段7发布签字。Progress 保持 `open`。

暂停清理核对：本窗口在收到停止指令前尚未执行任何任务54工具命令；只读检查未发现名称匹配 `newyoga-task54-*` 或 `newyoga-stage7-*` 的 TEMP 目录。本轮没有需终止的任务54 PID，也没有由本轮创建的 PostgreSQL 库、MinIO对象或服务状态变更。此前任务51的随机数据库与生成缓存已在上一任务结束时确认清理。

### 2026-08-12 历史环境阻塞（已解除）

任务53 已确认 `resolved`，任务54 已恢复并认领。当前唯一阻塞是本机 Docker daemon 无法启动；本任务明确规定 PostgreSQL/MinIO 无法真实启动时必须 blocked，严禁以 fake 代替，因此未进入发布签字。

真实证据：`docker compose ps --format json` 退出 1，无法连接 `npipe:////./pipe/docker_engine`；启动 `com.docker.service` 失败且服务保持 `Stopped`；请求启动 `D:\Program Files\Docker\Docker\Docker Desktop.exe` 后，有限 45 秒轮询 `docker info --format '{{.ServerVersion}}'` 始终非零。

已终止本轮启动的 Docker Desktop/backend/build 进程并有限等待；最终 `docker_processes_remaining=0`、`docker_service=Stopped`，恢复启动前状态。未创建 `newyoga-task54-*` / `newyoga-stage7-*` TEMP、PostgreSQL 主库/测试库、MinIO object prefix 或 runserver PID；未修改业务源码、map 或任务54以外文件。

上述为当时的阻塞记录；后续总控已恢复 Docker，最终验收结果以下文“2026-08-12 最终验收结论”为准。

### 2026-08-12 环境解除后的业务红灯

已用 Engine `29.6.2` 复核 Compose PostgreSQL/MinIO 均为 `running/healthy`。随后用 bundled CPython `3.12.13` 执行洁净 SQLite 发布入口 `verify_backend_v1_suite.ps1 -Database sqlite`：32 个锁定包安装成功，`pip check`、隔离迁移、`check`、迁移漂移、OpenAPI 双生成均通过；全量为 `793 passed, 72 skipped, 1 failed in 419.95s`。

唯一失败为 `backend/tests/test_stage5_integration.py::test_cancelled_course_media_commands_are_plain_rejections_not_a_fake_race`：已取消课程的媒体 POST/reorder/DELETE 预期 `[409, 409, 409]` 且 code 均为 `course_cancelled`，实际为 `[409, 503, 503]`。原因定位于任务53 HTTP 适配层：`TrainingRecordMediaOrderView.put` 和 `TrainingRecordMediaDetailView.delete` 在写命令的生命周期校验之前，先经 `_media_query_args()` / `_storage()` 执行需要存储的查询，因而用 `503 media_storage_unavailable` 遮蔽了应先返回的 `409 course_cancelled`。

这违反任务53/54冻结的 scope/权限/状态错误顺序，应回退任务53。按任务54规则，已停止 PG/MinIO 签字，未越权修改业务源码。脚本 `finally` 输出 `suite_cleanup=complete`，开发 SQLite 指纹前后一致，未留下该次 TEMP。

### 2026-08-12 最终验收结论

任务53错误顺序返修经独立复审后，任务54已完成冻结范围的发布验收，无新业务红灯。本任务只新增 `scripts/verify_stage7_media.ps1`、更新 runbook 与任务记录；未修改业务实现、模型/迁移、OpenAPI、requirements、Compose 或 map。

- 洁净 SQLite：`795 passed, 72 skipped in 311.16s`；原失败的已取消课程媒体错误顺序已转绿。32个精确锁包、`pip check`、migrate、`check`、`makemigrations --check --dry-run`、OpenAPI validate/双生成/bytes 全等均通过。
- 隔离 PostgreSQL：随机库 `ny47_8a72d7ee00544f13abb5695a8b882a35_newyoga`；全量 `863 passed, 4 skipped in 315.30s`，阶段2–5与媒体并发专项 `56 passed in 51.35s`。包含任务51 advisory 单飞、过期租约、恢复 worker、双 delete、delete/reorder、数量上限与停用竞争回归。主库/测试库最终删除。
- 首次 PG 尝试在工具外层 `904s` 超时，无 pytest 失败输出；精确终止 pytest PID `24772`，父 suite PID `21692` 随后退出并清理 TEMP。Docker 恢复后查得仅随机主/测试库、无 active/blocking session，两库精确 drop 后 `count=0`。后续在 1200s 有限上限内同一入口完整通过，确认为外层超时/输出缓冲，不是测试失败或死锁。
- 真实 MinIO 连续两轮：每轮 `3 passed, 52 deselected`（`6.46s` / `6.21s`）。真实 Adapter 私有桶 put/presign/幂等 delete、owner/coach/member 短 URL 真实字节读取、outsider 零签名、根 Session/CSRF JPEG/MP4 上传与 coach DELETE 全部通过；每例 finally 机器确认测试 prefix 对象为0。故障 400/409/413、put/delete/presign `503 media_storage_unavailable`、DB finalize `503 media_persistence_unavailable`、补偿/恢复最终事实已由全量中的任务49–53真实 ORM/API 测试复验。
- runtime：SQLite runserver PID `9568`、端口 `51009`，PG runserver PID `32720`、端口 `53173`；两者 WSGI import 均为 `WSGIHandler`，匿名 `/api/v1/auth/session` 均返回 401 / `authentication_required`、Session challenge、CSRF cookie 与 request-id。两 PID 均 Stop/Wait/不存在，runtime TEMP 与 PG 随机库均为0。
- OpenAPI artifact SHA256 `D74481D1EEDCA236E28CF041677C9202856AC06E86C0BA78AB6D9798CA7983E5`；新统一入口 PowerShell AST 解析 `ok`。最终 TEMP residue `0`，随机 PG 库 residue `0`，实际 runserver PID residue `0`（首次计数1是查询命令自身的 command-line 字符串匹配，精确查看证明仅为当前 PowerShell），PostgreSQL/MinIO 最终保持 `running/healthy`。开发 `backend/db.sqlite3` 指纹全程不变：`143360|A8E33691...D4B9FF`。

结论：**生产图片/视频原文件存储已在本地 S3-compatible MinIO + PostgreSQL 16 + Django 根 HTTP 范围内验收。** 未交付且不声称完成：转码、封面、CDN、分片上传、病毒扫描、云厂商部署与生产凭证认证。等待窗口1最终独立审查。

## Comments

### 2026-08-12 最终验证器两项返修

- Stop/Wait竞态：旧实现只在 `taskkill /T` 后检查根PID，不能冻结后代是否已退出。新增无WMI权限依赖的 Windows Toolhelp 进程快照，在停止前冻结根PID及全部后代集合；`taskkill /T` 后再对登记集合逐个Stop，并在 `min(10s, CleanupTimeoutSeconds)` 有限deadline内poll，只有全部PID不可见才返回，否则记录 `Owned processes remain after bounded Stop/Wait` 并非零。进程树合约连续三次，每次均要求登记集合至少包含根+后代，并逐PID证明不可见；不用sleep作同步。
- 挂起cleanup资源闭环：真实资源合约现于同一次运行创建随机PG主库、登记派生测试库、迁移/check/漂移检查、运行两轮真实MinIO并产生唯一prefix，然后故意让cleanup命令挂起。断言精确 `cleanup_timeout:deadline-probe:2s`、入口最终非零且不得输出假 `stage7_cleanup=complete`；同时其余PG主/测试库和本次prefix清零、TEMP/环境恢复。预置的并行 `ny54_external_<uuid>` 和 `external-stage7/<uuid>/sentinel` 保持存在，最后仅由测试自身finally删除。
- 洁净临时venv连续两轮：第1轮 `5 passed in 142.31s`，第2轮 `5 passed in 141.19s`；`contract_round_1=passed`、`contract_round_2=passed`、`contract_temp_exists=False`。两轮资源场景均到达 `vendor=postgresql` 身份输出，因此真实migrate、`check`与`makemigrations --check --dry-run` 已通过后才注入cleanup故障。
- 最终机器核验：`stage7_pg_residue=0`、`stage7_temp_residue=0`，合约唯一MinIO prefix为0；外部哨兵未误删且测试finally已清；Compose PostgreSQL/MinIO继续 `running/healthy`；PowerShell AST为0错误。

结论：验证器剩余两项已最小闭环，任务54保持 `resolved`。未改业务源码或map。

### 2026-08-12 最终复审三项返修完成

本轮只修改任务54允许的统一验收脚本、stage7验收测试、runbook和本任务记录；未修改业务源码、模型、迁移、API/OpenAPI、requirements、compose或map。

- Standards P1：`verify_stage7_media.ps1` 的正常阶段和 finally 外部清理均改为可观察的 `Start-Process -PassThru` 子进程。正常阶段受总 deadline 与阶段 deadline 约束；每个 terminate/drop/verify PostgreSQL 和 MinIO prefix 清理受独立 `CleanupTimeoutSeconds` 约束。超时使用有界 `taskkill /T` 后精确 Stop/Wait 根 PID，记录非零 cleanup error，并继续清理其他登记资源。故意 30 秒正常阶段/cleanup 阶段在 6 秒/2 秒上限下均非零；旧的无界/CIM实现会被新增合约杀死。
- Standards P2：`test_stage7_media_integration.py` 现覆盖根与后代进程树、cleanup deadline、TEMP和环境恢复，并以真实并行资源反例预置 `ny54_external_<uuid>` PostgreSQL 库及 `external-stage7/<uuid>/sentinel` MinIO 对象。统一入口结束后仅登记的 `ny54_<uuid>`/`test_ny54_<uuid>` 与唯一 `training-records/<id>/` prefix 为零；外部库/对象仍存在，随后由测试自身 finally 精确清理。洁净临时 venv结果：`3 passed in 97.93s`，`contract_temp_exists=False`。
- Spec P1：统一入口在真实 MinIO 阶段创建并登记随机 PostgreSQL 主/测试库，设置隔离 `DJANGO_DATABASE_URL`，真实 migrate/check/migration-drift，然后输出数据库身份。最后一次入口结果：数据库 `ny54_9a2bf5e72a444c33a70b78c074402e07`，`vendor=postgresql`；`System check identified no issues (0 silenced)`；`No changes detected`；同一 PostgreSQL + Django HTTP/ORM + MinIO 组合连续两轮均 `3 passed`，入口总耗时 `81.6s`，`stage7_cleanup=complete`。
- 前一轮同样的真实三系统入口使用 `ny54_38020d18442f42788a0fac1c348f4b2d`，两轮分别 `3 passed in 3.13s` / `3 passed in 3.05s`；这与最终轮共同证明两轮机制可重复。此前真实缺桶 presign `503 media_storage_unavailable`、put/delete/presign故障与DB finalize/processing租约崩溃恢复矩阵保持通过。
- 最终残留核验：`stage7_pg_residue=0`，`stage7_temp_residue=0`，`stage7_contract_temp_residue=0`；统一入口与合约测试的唯一 MinIO prefix 均由机器断言为空；外部资源反例未被误删并由测试 finally 清除。Compose PostgreSQL 与 MinIO 均保持 `running/healthy`。PowerShell AST：`powershell_ast_errors=0`。

结论：最终复审剩余三项均已闭环，任务54恢复 `resolved`，等待窗口1独立复审。生产图片/视频原文件存储的验收范围不变；仍不包含转码、封面、CDN、分片上传、病毒扫描、云厂商部署和生产凭证认证。

### 2026-08-12 任务50/52修复后最终返修验收

- missing-bucket 真实 presign 反例已从 `200` 转绿为精确 `503 media_storage_unavailable`：`1 passed in 1.43s`。
- 新增真实 MinIO 三系统矩阵 `test_stage7_media_minio.py`：真实 missing bucket 下 put/delete/presign 精确 503；put/delete 失败后 media/operation/key/隐藏状态完整，恢复正确 bucket 后公开 worker 完成最终化；put 成功后 DB INSERT finalize 失败保留 upload_cleanup 与孤儿对象并由 worker 清理；显式构造 put 后进程退出的过期 processing operation，worker 恢复；delete 对象后 DB DELETE finalize 失败保留 pending_delete/operation，NoSuchKey 重放后完成。首轮 `3 passed in 2.67s`，唯一 prefix 连续两轮为 `3 passed in 2.64s` / `3 passed in 2.46s`。
- 脚本合约 `test_stage7_media_integration.py`：`1 passed in 9.61s`。故意 30s sleeper 在 6s 阶段 deadline 失败，精确 PID 不存在、子 TEMP 不存在、随机 PG 库为0；1s sleeper/10s deadline 成功路径退出0。PowerShell AST 解析通过。
- `verify_stage7_media.ps1` 现有总/阶段 deadline、可观察 PID 登记、子孙树 Stop/Wait、退出码 marker、本次日志登记的 PG 库白名单清理、唯一 `training-records/<random-record-id>/` prefix 清理及容器内 `test ! -s` 精确断言，且 finally 恢复环境变量/TEMP。不扫描或删除其他任务随机库，不清整 bucket。
- 洁净 SQLite 全量（含新脚本合约，MinIO opt-in 保持跳过）：`799 passed, 78 skipped in 243.62s`；32包、`pip check`、migrate/check/migration drift、OpenAPI 双生成与 artifact bytes、开发 DB 指纹和 cleanup 均通过。
- 本轮隔离 PG 最小充分回归：随机库 `ny54_39d1b90a994848b3a2bd7e24a5c9bc3c`，真实 MinIO 新矩阵 + media query + advisory/媒体并发 `51 passed in 40.14s`，`check` 0 issues，迁移无漂移，主/测试库最终为0。本轮只变更任务54测试/脚本；既有 PG 全量 `863 passed, 4 skipped` 与并发 `56 passed` 证据仍是近期完整结果，未将其冒充为本轮重跑。
- 最终机器核对：两个唯一 prefix 的 `mc find` 结果文件均为空，`ny54/test_ny54` 数据库 count `0`，`newyoga-stage7-*` TEMP `0`，PostgreSQL/MinIO 均 `running/healthy`。

结论：**生产图片/视频原文件存储已在本地 S3-compatible MinIO + PostgreSQL 16 + Django 根 HTTP/恢复 worker 范围内验收。** 未交付转码、封面、CDN、分片上传、病毒扫描、云厂商部署与生产凭证认证。Progress 改为 `resolved`，未修改 map，等待最终复审。

### 2026-08-12 正式审查返修结果：真实 MinIO presign 业务红灯

已按审查意见仅在任务54范围内增加 deadline/子进程/唯一 prefix 接缝和真实 MinIO 红测，但真实故障矩阵暴露了属于任务50/52的确定业务缺陷，因此任务54停止签字并改为 `blocked`：

- 新增 `test_stage7_media_minio.py::test_real_minio_missing_bucket_presign_is_not_reported_as_a_usable_url`。测试在真实 MinIO 正确私有 bucket 中 put 有效 JPEG 对象，建立真实 ready media/ORM scope，然后把真实 `S3FileStorage` 指向不存在的唯一 bucket `missing-stage7-9876543210123`。
- 冻结预期：媒体 list 整体返回 HTTP 503 / `media_storage_unavailable`，media/key 持久事实不变，不返回空/不可用 URL。
- 真实结果：HTTP `200`。`boto3.generate_presigned_url` 是纯本地签名，不访问 MinIO/bucket；因此不存在 bucket 的真实故障被当成成功 URL 返回。这个反例证明“真实 MinIO happy-path + fake presign exception”不足以验收真实 presign 故障。
- 红测结果：`1 failed in 1.50s`，失败点精确为 `assert 200 == 503`。测试 `finally` 使用正确真实 Adapter 删除对象，洁净 venv TEMP 也已删除。
- 最小回退范围：任务50/52需决定并实现“签发前真实 bucket/object readiness 验证”或等效能严格满足任务54现有 503 契约的方案，并补真实 MinIO 不存在 bucket/服务/凭证反例。任务54未越权修改 Adapter、query、API 或配置。

Standards 返修进度：`verify_stage7_media.ps1` 已增加总 deadline、每阶段 deadline、`Start-Process -PassThru` PID 登记、子孙进程树精确 Stop/Wait、finally 恢复环境变量/删 TEMP/清随机 PG 主测试库/删唯一 MinIO prefix。故意 sleeper 反例稳定返回 `stage_timeout:deadline-probe:2s`，精确子 PID `34224` 最终不存在，TEMP `False`，随机 PG 库 `0`。新增 pytest 脚本合约测试可杀死无 deadline/留 PID 回归。因业务 P1 已确认，本轮不继续将未完成的 put/delete 真实故障矩阵冒充为通过，也不更新 runbook 声称返修成功。

2026-08-12 再恢复：总控确认任务50/52真实 presign 缺陷已修复并经窗口1独立复审签字；任务54 恢复 `claimed`，首先重跑 missing-bucket 真实反例。

2026-08-11：按用户明确要求立即停止，不继续任务54。当前尚未验收，不得设为 `resolved`，也不得据此宣称生产媒体闭环通过。除本任务 Answer/Comments 外未修改任何文件，未修改业务源码或总控地图。

2026-08-12：用户明确恢复任务54；已重新确认任务53 `Progress: resolved`，本任务正式认领。

2026-08-12 阻塞：Docker daemon 在已安装 Docker Desktop 下仍无法启动，45 秒有限就绪等待后 `docker info` 仍失败。根据本任务验收条款，停止签字且不使用 fake。已清理本轮 Docker Desktop 进程，确认进程零残留、服务恢复 `Stopped`，且未产生 TEMP/数据库/对象/PID 残留。唯一解除条件：使本机 Docker daemon 可用，以便真实启动 Compose PostgreSQL 16 与 MinIO。

2026-08-12 恢复：总控确认 Docker Desktop/Engine 29.6.2 已运行，Compose PostgreSQL/MinIO healthy；任务54 从 `blocked` 恢复为 `claimed`，继续真实验收。

2026-08-12 业务阻塞（回退任务53）：洁净 SQLite 全量发现已取消课程的媒体 reorder/DELETE 从预期 `409 course_cancelled` 回退为 `503 media_storage_unavailable`。任务54 保持 blocked；需任务53修复 HTTP 错误顺序并经独立复审后才能恢复。

2026-08-12 再恢复：总控确认任务53错误顺序返修已通过窗口1独立复审；任务54 恢复 `claimed`，从原失败的洁净 SQLite 全量重新开始。

2026-08-12 完成：SQLite/PG 洁净全量、PG 并发、MinIO 连续两轮、SQLite/PG runtime、OpenAPI/精确锁和全部清理证据已通过。Progress 改为 `resolved`，未修改 map，等待最终独立审查。

### 2026-08-12 最终独立审查（code-review 双轴）

结论：**不通过**。

#### Standards

- [P1] `scripts/verify_stage7_media.ps1` 不是任务要求的“有限、可清理统一入口”。`Invoke-Checked` 使用前台 `&` 同步调用 suite、runtime 和 MinIO pytest，统一入口没有总 deadline、没有保存子 PowerShell/pytest PID，也没有超时后的精确 Stop/Wait。内层 suite 的全量及 PG 并发 pytest同样没有可配置的总执行上限。任务 Answer 已记录首次 PG 运行只能依靠工具外层 904 秒超时终止，这正是可执行反例：若外部超时终止父入口，stage7 的 `finally` 只拥有自己的 TEMP，不能保证子 suite 的 `finally` 已运行，也不能凭自身清理/核对子脚本创建的随机 PG 主库、Django 派生测试库和进程。应由统一入口以 bounded wait 管理精确子 PID，超时精确终止并等待，再核验子资源零残留；或让每个子入口提供并传播可靠的总 deadline。当前成功运行数字不能证明挂起/外部终止路径可清理。

动态锁部分本身通过：suite/runtime 从安全精确锁动态派生集合，安装后 `pip check` 与 freeze 全等，没有固定旧 25/32 包数量。统一脚本 PowerShell AST 独立解析为 `verify_stage7_ast=ok`；以不存在 bootstrap 注入早期失败后，`newyoga-stage7-*` TEMP 为 `before=0, after=0`。该早期失败只证明父脚本自身 TEMP cleanup，不排除上述子进程已启动后的超时反例。

#### Spec

- [P1] 任务54冻结的**真实 MinIO 故障/崩溃恢复矩阵没有实现**。仓库没有任何 `test_stage7_media_*` 测试；统一脚本的两轮 MinIO 仅以 `-k 'real_private_minio or real_minio_urls or root_session_csrf_minio'` 选择三个既有 happy-path：真实 adapter put/presign/幂等 delete、三角色短 URL、根 Session/CSRF JPEG/MP4 上传删除与清理。它们不覆盖真实 MinIO 下的 put 前失败、put 中断、put 后 DB finalize 失败/进程退出后 worker cleanup，或 delete失败、最终 DB 失败、worker崩溃与租约恢复后的对象/media/operation完整终态。相关 API 故障测试使用 `ObservableStorage`，workflow 使用 fake storage，adapter 故障测试也使用 observable fake；因此 Answer 用“两轮真实 MinIO + 全量 fake 故障测试”组合宣称任务54真实三系统故障恢复矩阵通过，不能满足本票明文要求。最小反例：真实 MinIO put 成功后 DB finalize 失败时，生产 adapter/worker若不能清除孤儿对象，现有两轮三个测试和全部 fake 回归仍会全绿。
- [P2] 统一入口没有创建或传递唯一 MinIO object prefix，只设置固定 bucket；根 HTTP 测试仍使用 `training-records/{record.id}/...`。两个并行或失败后重跑的入口可能共享测试数据库产生的相同 record ID/key空间，互相观察或清理对象，未兑现任务要求的“唯一 MinIO prefix”和可归属零残留证明。

其余静态核对未发现新阻断：任务53取消课程错误顺序反例已纳入全量；suite/runtime 的隔离SQLite/随机PG、开发库指纹、动态精确锁、OpenAPI双生成、WSGI/runserver 401及精确PID清理逻辑仍在；runbook没有声称转码/CDN等范围；本任务实际改动限统一脚本、runbook和任务记录，未见业务源码、模型、OpenAPI、根路由或map越界。本轮因上述结构性P1可由代码直接确定，未重复执行数十分钟的全量/MinIO happy-path，避免用同一批绿测掩盖缺失矩阵。

汇总：Standards 1项P1；Spec 1项P1、1项P2。任务54目前不能获得“生产图片/视频原文件存储三系统整体验收”最终签字。

### 2026-08-12 最终返修再次独立审查（code-review 双轴）

结论：**仍不通过**。上轮“真实 MinIO 矩阵缺失”和“唯一 prefix 缺失”本体已经补齐，但仍有两个可执行 P1，不能最终签字。

#### Standards

- [P1] `scripts/verify_stage7_media.ps1` 的 deadline 只覆盖 `Invoke-Bounded` 正常子阶段，**不覆盖 finally cleanup 本身**。`Stop-OwnedProcessTree` 的 CIM查询/逐PID Wait、`Remove-StageDatabases` 中的 docker/psql/dropdb，以及 MinIO `docker run mc rm/find` 均直接同步调用且没有 bounded deadline。最小反例：令PATH中的docker命令在cleanup阶段永不退出；即使 sleeper 阶段已按6秒超时，父脚本仍会永久挂在finally，不能输出`stage7_cleanup=complete`，违反“有限统一入口、任意失败/超时均完成清理”。必须让每个cleanup外部调用也受剩余总deadline/独立短deadline约束，并在超时时非零结束且保留可诊断的精确资源信息。
- [P2] `test_stage7_media_integration.py` 只证明 sleeper 根PID与父TEMP消失。它在suite/runtime/MinIO之前失败，未创建/登记随机PG主/测试库与prefix，也未构造后代进程，因此不能冻结“子进程树、子脚本精确数据库、唯一prefix失败清理且不误删并行资源”。当前白名单数据库与单次随机prefix的静态方向正确，但这些失败路径仍缺能杀回归的合约反例。

#### Spec

- [P1] 统一入口的两轮真实 MinIO 阶段没有接入随机隔离 PostgreSQL。`verify_stage7_media.ps1` 为MinIO pytest只设置`RUN_MINIO_INTEGRATION`、S3变量和prefix；没有创建/登记该阶段专用PG库，也没有设置`DJANGO_DATABASE_URL`。前序suite/runtime是子PowerShell且会自行恢复环境，因此`test_stage7_media_minio.py`最终按`config.settings`默认回落到SQLite测试库。最小反例：在真实MinIO矩阵加入`assert connection.vendor == "postgresql"`，当前`-Database postgres/all`统一入口会失败。作者单独记录的PG定向`51 passed`不能替代统一入口中真实Adapter+MinIO+PostgreSQL+Django HTTP/worker三系统联验。

已关闭项：`test_stage7_media_minio.py`现真实使用Adapter+MinIO+ORM/API覆盖missing-bucket presign、put/delete失败及恢复、INSERT/DELETE finalize故障、过期processing worker恢复，并断言media/operation/key/隐藏/对象终态；`STAGE7_OBJECT_RECORD_ID/PREFIX`贯穿三例，脚本连续两轮及finally只清本次prefix。任务53错误顺序已纳入全量；MinIO opt-in已从普通全量隔离；动态32项锁、OpenAPI、runbook入口及允许修改范围未见业务源码/map越界。

独立复跑：使用一次性32项锁定venv、当前healthy MinIO与SQLite ORM，`test_stage7_media_minio.py + test_stage7_media_integration.py` 为`4 passed in 12.32s`；`manage.py check`为0 issues，迁移漂移为`No changes detected`；PowerShell AST `ast_errors=0`，本轮TEMP residue为0。这些绿测确认新增矩阵自身有效，但无法排除上述cleanup无限等待与MinIO阶段未连接PG的确定反例。

汇总：Standards 1项P1、1项P2；Spec 1项P1。任务54仍不得由总控最终验收为完成。

### 2026-08-12 第二轮返修最终独立复审（code-review 双轴）

结论：**不通过**。Spec轴的随机PostgreSQL三系统联验已关闭，但Standards仍有1项实际红灯和1项确定测试缺口，不能写“任务54最终通过”。

#### Standards

- [P1] 新增根PID精确清理合约在本窗口真实复跑中不稳定失败。一次性32项锁定venv、真实PG/MinIO下执行`test_stage7_media_integration.py`结果为`1 failed, 2 passed in 105.45s`；失败位于`test_stage7_script_enforces_child_deadline_and_cleans_owned_process_and_temp`：脚本已输出`stage_timeout:deadline-probe:6s`并返回，但紧随其后的`Get-Process -Id 29012`仍发现登记的根PID，返回码1。稍后进程自行消失，说明当前`taskkill /T` + 根PID Stop/Wait存在“脚本已结束但精确PID尚可见”的完成信号竞态，未稳定满足“Stop/Wait后不存在”。单独再次运行探针时PID 5840即时不存在，进一步证明是可复现性/竞态而非静态永久残留；发布合约不能接受偶发红灯。应让`Stop-OwnedProcessTree`在有界deadline内持续确认根及已知后代均不可见后才返回，并使测试稳定多次通过。
- [P2] 挂起cleanup反例仍是没有已登记PG/MinIO资源的synthetic `deadline-probe`；真实并行资源隔离测试只覆盖全成功路径。最小mutation：cleanup probe超时后跳过`Remove-StageDatabases`或MinIO prefix清理，现有三条测试仍可能通过，因为超时测试没有自有数据库/对象可断言，成功测试又不会进入该分支。需将“实际外部cleanup挂起”与已登记随机主/测试库、唯一prefix及外部哨兵合并：最终非零，但其他自有资源为0、外部资源仍在、TEMP/env恢复，并证明cleanup错误汇总不会绕过后续清理。

静态实现的进步已确认：PG terminate/drop/verify与MinIO清理均经`Invoke-CleanupBounded`独立限时；每项错误加入`cleanupErrors`后继续尽力处理其他资源，最终汇总非零；动态锁和范围无回退。上述P1来自实际合约红测，不以静态意图替代结果。

#### Spec

Spec轴：**通过，无finding。** 统一入口现创建并登记`ny54_<taskId>`及`test_`派生库，设置隔离`DJANGO_DATABASE_URL`后，在同一环境执行migrate/check/migration drift、输出`vendor=postgresql`和精确数据库名，再连续两轮执行真实Adapter+MinIO+Django ORM/API/worker矩阵。唯一`STAGE7_OBJECT_PREFIX`贯穿真实key与finally清理；资源合约证明自有PG主/测试库删除、外部PG库和MinIO sentinel保留。runbook与入口一致，未见业务源码、map或基线越界。

独立验证补充：三条合约中资源隔离及cleanup deadline两条通过；PowerShell AST/静态链路通过。失败运行的finally仍清理了TEMP；随后机器检查登记PID已消失。由于根PID合约本身红灯，本轮不重复耗时完整发布链，也不能据作者记录的成功`3 passed`覆盖本窗口实际`1 failed, 2 passed`。

汇总：Standards 1项P1、1项P2；Spec 0项。任务54仍不通过，不可由总控更新为最终完成。

### 2026-08-12 最后两项最终独立复核签字

结论：**任务54最终通过，可由总控更新54/54。** 未发现新的确定阻塞。

- A 已闭环：`Stop-OwnedProcessTree` 在发出终止前用受限环境可用的 Toolhelp32 快照冻结根PID及全部后代PID，`taskkill /T`后再逐个Stop，并在独立有限deadline内轮询确认冻结集合全部不可见才返回；否则明确非零。合约将超时反例参数化连续运行3次，每次均要求冻结树至少包含根+一个后代，并逐PID确认不存在，能够杀死此前“脚本返回而根PID短暂仍可见”的完成信号过早回归。
- B 已闭环：cleanup挂起的真实资源合约在**同次运行**创建并登记随机`ny54_*`主库及`test_`派生库、唯一`training-records/<id>/` MinIO prefix，同时预置不属于本次任务的外部PG库和MinIO sentinel。注入cleanup超时后脚本最终非零且不输出成功标志，但继续删除全部登记数据库与本次prefix、恢复TEMP/环境；外部PG/MinIO哨兵仍存在，随后才由测试自身finally清理。所有PG terminate/drop/verify及MinIO清理均经独立`CleanupTimeoutSeconds`，单项错误汇总后继续尽力清理，最终统一非零，成功探针不能绕过汇总。
- C 已闭环：独立使用bundled CPython 3.12、32项锁定依赖、当前真实PostgreSQL/MinIO复跑完整脚本合约，结果为`5 passed in 141.22s`。其中资源合约由统一入口创建随机PostgreSQL，真实migrate/check/migration-drift并输出`vendor=postgresql`及精确库名，然后在同一数据库环境连续两轮执行真实Django ORM/API/worker+MinIO矩阵；唯一prefix贯穿对象key并由脚本机器确认清零。

独立运行结束后机器核对：`stage7_temp_residue=0`，`stage7_pg_residue=0`（`ny54_*`及`test_ny54_*`），PostgreSQL与MinIO均保持`running/healthy`；一次性审查venv及环境变量已恢复。静态核对runbook与实际入口一致，返修改动仍限任务54授权的验收脚本、stage7测试、runbook和任务记录，未修改业务源码、map或业务基线。

最终签字范围维持任务原结论：生产图片/视频原文件存储已在本地S3-compatible MinIO + PostgreSQL 16 + Django根HTTP/恢复worker范围内验收；不包含转码、封面、CDN、分片上传、病毒扫描、云厂商部署及生产凭证认证。
