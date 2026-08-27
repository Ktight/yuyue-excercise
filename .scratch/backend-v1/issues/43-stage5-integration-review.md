# 43 阶段 5 训练记录与媒体整体验收

Status: ready-for-agent
Progress: resolved
Type: integration
Blocked by: 42

## 目标

独占阶段 5 跨角色、跨资源、真实 PostgreSQL 并发及文件端口验收；training 子路由在任务 42 完成时已通过既有 include 从 `/api/v1/` 可达，本任务只验证真实根路由单次挂载，不修改或重新装配根 URLConf。

## 必读上下文

- `.scratch/backend-v1/issues/36-plan-training-records-media.md`
- `.scratch/backend-v1/issues/37-training-record-media-persistence.md` 至 `42-training-record-media-api.md`
- `.scratch/backend-v1/issues/35-stage4-integration-review.md`
- `docs/architecture/api-auth-permissions.md`
- `docs/architecture/transactions-concurrency.md`
- `docs/architecture/testing-and-environments.md`
- 五份 `docs/domain/` 业务基线
- `backend/interfaces/api/urls.py`、`backend/config/urls.py`（只读核对既有挂载）、阶段 4 集成/并发测试及阶段 5 全部实现

## 允许修改范围

- `backend/tests/test_stage5_integration.py`
- `backend/tests/test_stage5_postgres_concurrency.py`
- `backend/tests/test_stage5_file_storage_seam.py`
- 本任务文件的 `Progress`、`Answer`、`Comments`

若验收发现所属任务业务缺陷，只在 Comments 记录最小反例并报告总控，不越权修改其源码。不得修改 `backend/interfaces/api/urls.py`、`backend/config/urls.py`、总控地图、生产适配器、领域/架构文档或扩展其他业务。

## 集成与 PostgreSQL 反例

- 真实根 URLConf 中既有 training include 只出现一次、无重复/遮蔽；任务 42 新端点已经可达。用真实 Session/CSRF 串联 owner、coach、member、owner+coach 的记录创建/修改/读取与媒体可见性，验证 401/404/403/409/503 顺序。
- 真实 PostgreSQL 使用独立连接、屏障/数据库级锁等待观测、有限 `lock_timeout`/测试 timeout；不得 sleep 猜序、同连接模拟或 mock `select_for_update()`。
- 同一课程双创建记录：最多一个成功、最终一档，失败方稳定 `training_record_already_exists`，无裸 IntegrityError。
- **创建记录 vs 取消课程**：两个 actor/独立 backend PID 竞争同一 Course 行，必须用 `pg_blocking_pids` 或等价数据库证据观察等待。取消先提交时：取消成功，创建精确返回 `course_cancelled`，最终 cancelled 且无记录；创建先提交时：创建成功，取消精确返回 `course_not_editable`，最终 scheduled 且恰有一档。绝不允许 cancelled 且有记录。
- **创建记录 vs 修改课程**：两个 actor/独立 PID 竞争同一 Course 行并观察真实 blocker，修改操作明确把课程改为“另一名正常教练 + 当前归属该教练的另一名正常会员”的合法组合，并保持场馆/新时段无冲突。记录先提交时：创建成功，update 精确返回 `course_not_editable`，课程保持旧安排且有记录。update 先提交时：update 成功，原教练的记录创建等待后重读新课程教练并精确返回 `permission_denied`，最终课程使用新教练/新会员且无记录。这样直接禁止“课程已改、记录仍由旧教练按旧安排语义创建”；不接受含糊的任意 permission/state 错误或未检查记录内容的双成功。
- **媒体写 vs 课程取消不作为真并发签字**：合法媒体操作要求记录已存在，而公开取消只允许待上课且无记录，双方没有共同的合法成功起点；不得用非法 ORM 状态、矛盾时钟或“双成功”候选伪造竞争。已取消课程的 add/sort/delete-request 在普通锁后测试中均精确返回 `course_cancelled`，元数据、行/键和端口调用均无变化。
- **媒体写 vs 账号停用矩阵（3×1）**：add、完整 sort、delete-request 各与停用课程教练账号竞争。每例使用两个 actor/独立 PID，最早共享锁为该教练账号行，并用数据库 blocker 证明等待。媒体先锁：add/sort 可成功后账号停用成功；delete-request仍稳定 `media_storage_unavailable`、行/键保留、端口零调用，随后停用成功。停用先锁：停用成功，三种媒体命令等待后均稳定 `permission_denied`，无元数据变化/端口调用。
- **媒体写 vs 教练停用矩阵（3×1）**：使用已结束课程避免 unfinished-course 守卫，add、完整 sort、delete-request 各与停用课程教练竞争。两个 actor/独立 PID，最早共享业务锁为 Coach 行，必须观察真实 blocker。媒体先锁：add/sort 成功后教练停用成功；delete-request精确返回 `media_storage_unavailable` 且行/键保留/零调用，随后停用成功。停用先锁：停用成功，三种媒体命令精确返回 `profile_inactive`，无元数据变化/端口调用。
- **同课程公共媒体命令的实际可达竞争**：add×add、sort×sort、sort×delete-request、delete-request×delete-request 都只能由同一课程教练账号合法执行，因此两事务最早共享锁必为该 Account 行。每例使用独立 PID并以 `pg_blocking_pids` 证明第二方实际阻塞在 Account 行；不得声称它们形成 TrainingRecord/Media 锁交错。释放后精确断言：add×add 两条元数据均保留；sort×sort 后提交者锁后重读并形成其完整顺序、无部分排序；sort 成功且 delete-request 为 `media_storage_unavailable`、不删行；两个 delete-request 均同一稳定失败、行/键保留、端口总调用零次。
- **TrainingRecord 添加锚点的真实可达证明**：测试事务 A 在独立连接中通过 training 所属锁定 selector 持有目标 TrainingRecord 行，不持有 actor Account/Course/Coach；事务 B 调用公开 add 命令，完成上游锁后必须由数据库证据显示阻塞于 A 的 TrainingRecord 行。A 提交且不改事实后，B 精确成功新增一条媒体；最终旧记录存在、新媒体恰一条、无其他变化。若 B 未在目标记录阻塞，测试失败。
- **Media 行锁与 ID 升序的真实证明**：其一，测试事务 A 通过锁定 selector 持有目标媒体行且不持有上游对象，事务 B 调用公开 sort（另例为 delete-request），必须观察 B 在真实 Media 行等待；释放后 sort 原子成功，delete-request 精确 `media_storage_unavailable` 且行/键保留。其二，两个独立 selector 事务对同一至少两条媒体分别传入正序和反序 ID；selector 必须在 SQL 求值前去重升序，观察后发事务真实阻塞于 Media 行，释放后两方均在有限 timeout 内返回相同 ID 升序且无死锁、无数据变更。该 selector 级测试只证明媒体锁排序，不伪装成两个合法业务 actor。
- 固定类型顺序账号→课程→教练→记录→媒体由公共命令的静态/服务测试与上述目标锁可达测试共同覆盖；同类 Media ID 升序由真实 selector 事务覆盖。每个参与方都断言精确返回值或稳定错误 code、最终数据库事实及文件端口调用次数，不能只接受任意 ApplicationError，也不能用 Account blocker 替代 TrainingRecord/Media blocker。
- 文件 seam 只对中性端口/fake 签字：当前删除 fail-closed 时行/键保留且端口零调用；未选生产适配器和持久补偿事实时不得把 fake 结果写成“媒体正式上线通过”。

## 完整验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pytest backend\tests -q
docker compose up -d postgres
docker compose exec -T postgres pg_isready -U newyoga -d newyoga
$env:DJANGO_DATABASE_URL='postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga'
.\.venv\Scripts\python.exe -m pytest backend\tests\test_stage5_postgres_concurrency.py -q
.\.venv\Scripts\python.exe -m pytest backend\tests -q
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
```

## 完成门槛与遗留阻塞

- 训练记录核心可在 SQLite/PostgreSQL 全量、迁移漂移、Session/CSRF 和全部真实竞争通过后签字。
- 媒体元数据与中性端口可单独签字；媒体文件功能正式上线必须等待任务 41 所列厂商/部署、配置、格式、大小、数量、访问授权和失败补偿决定，另行实现并真实验收适配器。
- 不得用“生产存储待定”掩盖数据库元数据、权限、锁序或 fake 端口测试失败；也不得因这些核心测试通过而宣称实际图片/视频上传已可生产使用。

## Answer

### 结果摘要

阶段 5 整体验收已完成。只新增三份任务 43 测试，未修改任何生产源码或根 URLConf：

- `test_stage5_integration.py`：通过真实 `/api/v1/` 根路由核对 training include 单次挂载；使用真实 Session 与轮换后的 CSRF cookie 串联 owner、coach、member、owner+coach 的记录创建、读取与越权修改。另以普通服务/API 事实证明 cancelled 课程的 add/order/delete-request 均精确 `course_cancelled`，不构造非法 media-vs-cancel 双成功竞争。
- `test_stage5_postgres_concurrency.py`：全部参与方使用独立 Django 连接和不同 PostgreSQL backend PID，设置 `lock_timeout=8s`、`statement_timeout=10s`，以 `pg_blocking_pids` 观察真实 blocker；没有 sleep、同连接模拟或 mock `select_for_update`。
- `test_stage5_file_storage_seam.py`：中性 fake 直接证明删除 fail closed 时媒体行与唯一 `storage_key` 保留，文件端口零调用。

### PostgreSQL 精确竞争结论

- 同课双创建：真实 Course 行等待后恰好一个成功，失败方 `training_record_already_exists`，最终一课一档。
- create record vs cancel/update course：双向先后均观察 Course blocker。记录先提交时 transition 为 `course_not_editable`，课程保持原安排且一档；cancel 先提交时记录为 `course_cancelled` 且无档；update 先提交到另一正常教练和其当前会员时，旧教练记录创建为 `permission_denied`，最终新安排且无档。
- TrainingRecord/Media 目标锁：持锁事务只通过真实 training selector 锁目标行，公开 add/order 在完成上游锁后由数据库证明等待目标记录/媒体；释放后精确成功。
- Media selector：正序与含重复反序输入在独立事务中真实等待，均按去重 ID 升序完成且无死锁、无数据变化。
- 媒体命令 vs 账号/教练停用：add/order/delete-request × account/coach × 双向先后共 12 例。媒体先锁时 add/order 成功、delete 稳定 `media_storage_unavailable`，随后停用成功；停用先锁时分别精确 `permission_denied` / `profile_inactive`，元数据不变，端口零调用。教练矩阵使用已结束课程。
- 同课程公共媒体命令：add×add、order×order、order×delete-request、delete-request×delete-request 均以不同 PID 和 `pg_blocking_pids` 证明最早在真实 Account 行串行；最终分别为两条新增均保留、后提交完整顺序生效、排序成功且删除 fail closed、双方同一稳定删除失败。媒体行/键保留，端口总调用零次。

### 验证

使用 bundled CPython 3.12 和仓库 `.venv/Lib/site-packages`：

- SQLite `manage.py check`：0 issues。
- SQLite `makemigrations --check --dry-run`：`No changes detected`。
- SQLite 全量：`660 passed, 52 skipped`；随后最终阶段 5 文件定向复跑：`3 passed, 24 skipped`（24 项为 PostgreSQL-only）。
- PostgreSQL 阶段并发最终专项：`24 passed`。
- PostgreSQL 全量（最终四个公共媒体配对参数加入前）：`712 passed`；新增四例随后包含在上述最终 `24 passed` 专项中，未伪装成再次执行全量。
- PostgreSQL `manage.py check`：0 issues。
- PostgreSQL `makemigrations --check --dry-run`：`No changes detected`。
- 所有运行仅有既存 `.pytest_cache` 无写权限 warning。SQLite 全量首次 120 秒外层超时被中断，随后以 300 秒有限上限完整通过。

### 范围与遗留

未修改 `interfaces/api/urls.py`、`config/urls.py`、任何业务实现、模型/迁移、map、架构或五份领域基线。训练记录核心、媒体元数据和中性文件端口通过本阶段验收。生产媒体文件功能仍未上线：厂商/部署、真实适配器、格式与容量限制、访问授权、上传失败补偿以及持久幂等可重试删除事实仍是明确上线阻塞，不能把 fake 通过解释为图片/视频生产可用。

### 最终复审返修（2026-08-11）

- 同课双创建已改为两个线程都只调用公开 `create_training_record`；同步包装始终调用真实 `training_commands.locked_courses`，首个公开命令取得 Course 锁后才设置 gate，协调连接在释放前以 `pg_blocking_pids` 证明第二公开命令 PID 被第一公开命令 PID 阻塞。最终精确一胜、一方 `training_record_already_exists`，且唯一记录内容为预期值。
- worker 结果不再把 tuple 压成 `None`，会保留 tuple 及其中模型 ID。反向 Media selector 用例精确断言正序输入和含重复反序输入双方均返回同一个升序 ID tuple，同时保持真实 Media blocker、有限 timeout、无死锁和零数据变化。
- 目标行用例现分别覆盖公开 add、order、delete-request。delete holder 只通过真实 selector 持有目标 Media 行；公开删除完成上游锁后被数据库证明等待该 PID，释放后精确 `media_storage_unavailable`，行、`storage_key`、`sort_order` 保留且 port 零调用。
- 所有媒体竞争改为精确最终事实：完整按 ID 的 `(storage_key, sort_order)`、公开 order 返回 ID tuple、新增指定 key、删除保留事实、Account/Coach 刷新后确为 disabled、所有 storage fake 调用次数均为零；移除了自等式断言。
- 返修未修改生产实现。PostgreSQL 专项返修首轮 `25 passed`，随后连续复跑两轮均为 `25 passed`；必要真实根路由 Session/CSRF 与文件 seam 集成为 `3 passed`。所有运行仅有既存 `.pytest_cache` warning。

### 最后终态反例返修（2026-08-11）

- 同课程 add×add、order×order、order×delete-request、delete-request×delete-request 四类竞争统一读取按 ID 排序的完整 `(id, storage_key, sort_order)` tuple，并分别断言精确总行数，不再使用集合超集、仅 ID 顺序或 `count` 局部证据。
- add×add 将两个公开命令返回的新媒体 ID 分别绑定到 `new-a`、`new-b`，最终恰五行；三条原行的 ID、key、order 也必须原样存在。order×order 冻结后提交顺序对应的每个 ID/key/order；order×delete 冻结首方完整排序且删除方不能篡改；双 delete 冻结三条原始 tuple 完全不变。四类场景继续断言两个 storage fake 均零调用。
- 该证据可杀死额外插行、失败前篡改 key/order、错误排序及静默覆盖。PostgreSQL 专项连续两轮均 `25 passed`；必要 Session/CSRF 与文件 seam 集成 `3 passed`。任务仍为 `resolved`，未修改生产源码、map 或 docs。

## Comments

### 执行窗口交接（窗口 3，2026-08-11）

任务 43 已按精确矩阵完成并保持范围纯净，`Progress: resolved`。审查时请重点核对三份新增测试中的独立 PID、`pg_blocking_pids`、有限数据库/线程 timeout、双方稳定结果和最终事实；测试中的 selector 包装始终调用真实 selector，仅用于在真实事务持锁后设置屏障，不替换 ORM 锁。媒体生产存储仍为上线阻塞，不属于本次通过范围。
### 独立最终审查结论（窗口 1，2026-08-11）：暂不通过

PostgreSQL 并发专项与必要集成当前均为绿，但以下最小反例证明部分并发签字仍可假阳性：

1. **[P1] 同课双创建没有证明两个公开 `create_training_record` 命令在 Course 行真实竞争。** 当前第一线程先在单独 `transaction.atomic` 中手工 `Course.objects.select_for_update()`，释放并提交后才调用公开创建命令；`pg_blocking_pids` 观察到的是测试手工 holder 对第二个公开命令的阻塞，而不是首个公开创建命令自身持有的锁。最小反例：删除/破坏 `create_training_record` 的 Course `select_for_update`，第二方仍会先被手工 holder 阻塞，随后数据库一对一唯一约束仍可能产生一胜一 `training_record_already_exists`，现有测试继续全绿，却不能证明公共命令的共同串行锚点。应像 transition race 一样包装并始终调用真实 `training_commands.locked_courses`，只在首个公开 create 已实际取得 Course 锁后设置 gate，再由协调连接确认第二个公开 create 的 PID 被第一公开命令 PID 阻塞后释放。
2. **[P1] 通用 `independent()` 丢弃 tuple 返回值，反向 Media ID selector 未证明双方返回相同的去重升序 ID。** helper 只保留 `getattr(operation_result, "id", None)`；selector 返回的 ID tuple 被压成 `None`。反向测试因此只断言双方 `ok` 和数据库未变化。最小反例：让 `locked_training_record_media` 按输入逆序或固定降序返回，当前测试仍会真实阻塞、无死锁并全绿。需让 worker 保留可比较的返回值，精确断言正序输入和含重复反序输入两方都返回同一个 `[low_id, high_id]`，并保持真实 PID/blocker、bounded timeout 与无数据变化。
3. **[P2] 缺少公开 delete-request 等待真实 Media 行锁的独立证据。** target-row 用例的 Media 分支只调用 reorder。最小反例：`request_delete_media` 不再锁目标 Media、完成上游校验后直接抛 `media_storage_unavailable`，现有 target lock 专项仍全绿。需由独立 holder 只持真实目标 Media selector 锁，不持 Account/Course/Coach/Record，上游完成后的公开 delete-request 必须由协调连接证明阻塞于 holder PID；释放后精确返回 `media_storage_unavailable`，媒体行/`storage_key` 保留且 port 零调用。
4. **[P2] 若干“精确结果/终态”仍只断言数量。** target-row 的 record/add 只断言原 record 存在，未证明恰新增指定 key 的一条媒体且无其他变化；Media/reorder 未冻结精确返回和最终顺序。media-first vs account/coach disable 中，sort 只断言长度为 2，add 只断言长度为 3，且非 delete 分支包含自等式 `results[0] == results[0]`，没有冻结指定反转顺序、指定新增 key及完整原事实；也未显式刷新并断言目标 Account/Coach 最终确为 disabled。破坏 sort 内容或写入错误 key 的实现仍可能全绿。应逐场景保留公开命令返回并断言精确最终媒体集合/顺序、停用终态及 port 次数。

其余静态核对通过：worker 使用独立 Django 连接和不同 backend PID；协调连接在释放首事务前以 `pg_blocking_pids` 确认 blocker，monotonic、数据库、Event 和 future 均有有限 deadline；无 sleep、同连接模拟或 mock row lock，selector wrapper 始终调用真实 selector。create-record vs cancel/update 双向合法终态、媒体与账号/教练停用双向矩阵的稳定错误骨架、已取消课程普通 `course_cancelled` 拒绝、真实根路径 Session/CSRF、文件 seam 的行/key保留与 port 零调用及“fake 不代表生产上线”边界均未见回退。

独立复跑使用 bundled CPython 3.12 与仓库 `.venv` site-packages、PostgreSQL 16：`backend/tests/test_stage5_postgres_concurrency.py` 为 `24 passed in 21.58s`；`test_stage5_integration.py` 与 `test_stage5_file_storage_seam.py` 为 `3 passed in 4.57s`；均退出 0，仅有既有 `.pytest_cache` 无写权限 warning。绿测无法排除上述最小反例，故不作最终签字。审查仅修改本 Comments，未修改实现、测试或总控地图。

### 执行窗口最终返修交接（窗口 3，2026-08-11）

已逐项关闭本轮四个假阳性缺口：公开双 create 自身 Course blocker、worker tuple 结果保真与双方升序返回、公开 delete-request 真实目标 Media blocker、全部媒体竞争的完整元数据/停用状态/port 精确终态。PostgreSQL 专项连续复跑两次均 `25 passed`（另有返修首轮同样通过），必要集成 `3 passed`。任务保持 `resolved`，等待独立最终签字。
### 独立最终返修复审（窗口 1，2026-08-11）：仍暂不通过

上轮前三类核心缺陷已经真实关闭：

- 同课双创建现在由两个公开 `create_training_record` 共同执行，gate 包装并始终调用真实 `training_commands.locked_courses`；不同 backend PID 的第二命令在协调连接确认 `pg_blocking_pids(second)` 包含第一命令 PID 后才释放，最终精确一胜一 `training_record_already_exists`、恰一档且内容正确。
- worker 已保留 tuple payload；正序与含重复反序 Media ID 的两个独立 selector 事务真实阻塞、有限完成，双方精确返回同一个 ID 升序 tuple，数据库无变化。
- add/sort/delete 三条公开媒体命令均已有独立目标 Record/Media holder、不同 PID 与真实 blocker 证据。公开 delete-request 等待目标 Media 行后精确 `media_storage_unavailable`，行、`storage_key`、`sort_order` 保留且 port 零调用。media-vs-disable 矩阵也已冻结 add key、sort 返回与顺序、delete 保留、Account/Coach 最终 disabled 及 port 次数。

但仍剩一个用户明确点名的终态反例未关闭：

1. **[P2] 同课程四类公共媒体竞争仍未精确冻结完整媒体终态。** `add×add` 只断言两个命令成功且 `storage_key` 集合是 `{"new-a", "new-b"}` 的超集，允许额外插行、错误 sort_order 或旧行被改；`sort×sort`、`sort×delete-request` 只断言按 sort_order 得到的 ID 序列，未冻结每个 ID 对应的 `storage_key` 和精确 `sort_order`；`delete×delete` 只断言两个稳定错误和三个原 ID 仍存在，不能排除 key/order 被修改或新增额外行。最小反例：add 除 `new-a/new-b` 外意外再插入 `extra`，或 delete-request 在抛错前篡改目标 `storage_key/sort_order`，现有专项仍全绿。需对四个 pair 统一读取并精确等于完整预期 `(id, storage_key, sort_order)` tuple 和总行数；add×add 还应把两个公开命令返回的新 ID 分别绑定到 `new-a/new-b`，确保恰五行；同时保留现有不同 PID、真实 Account blocker、精确返回和 port 零调用断言。

并发基础设施核对通过：协调连接只在观察真实 `pg_blocking_pids` 后释放；Event、lock/statement/future 与 monotonic deadline 均有限；无 sleep、同连接模拟或 mock 行锁，所有 wrapper 都调用真实 selector。

独立复跑 PostgreSQL 16：`backend/tests/test_stage5_postgres_concurrency.py` 为 `25 passed in 18.77s`；必要集成与文件 seam 为 `3 passed in 4.18s`；均退出 0，仅有既有 `.pytest_cache` 无写权限 warning。绿测仍不能排除上述完整终态反例，因此本轮不作最终签字。审查仅修改本 Comments，未修改测试、实现或总控地图。

### 执行窗口最后返修交接（窗口 3，2026-08-11）

已关闭唯一剩余反例：同课程四类公共媒体竞争均精确断言最终总行数和完整有序 `(id, storage_key, sort_order)` tuple；add 新 ID 与各自 key 绑定，排序和失败删除不能额外插行、篡改或覆盖。PG 专项连续两轮各 `25 passed`，必要集成 `3 passed`。任务保持 `resolved`，等待最终签字。
### 独立审查正式最终签字（窗口 1，2026-08-11）

**结论：通过。任务43阶段5整体验收正式签字。** 最后一个同课程媒体竞争终态反例已关闭，Standards 与 Spec 两轴均无剩余 finding。

- 四类 pair 均继续通过不同 backend PID、真实 Account selector gate 和协调连接 `pg_blocking_pids(second_pid)` 包含 first PID 后才释放的数据库证据运行；Event、数据库与 future timeout 有界，无 sleep、同连接模拟或 mock 行锁，文件端口双 fake 调用总数精确为零。
- `add×add` 将两个公开命令返回的新 ID 分别绑定 `new-a/new-b`，精确断言最终总计 5 行以及完整按 ID `(id, storage_key, sort_order)`；额外插行、错误 key/order 或旧行覆盖都会失败。
- `sort×sort` 精确冻结两方公开返回的完整 order tuple，并断言后提交者形成的三条完整按 ID 事实；静默覆盖、key 篡改或错误 sort_order 都会失败。
- `sort×delete-request` 精确冻结 sort 返回、delete 的 `media_storage_unavailable`、总计 3 行及完整 key/order；`delete×delete` 精确冻结双方稳定错误、总计 3 行及全部原始 tuple。失败前误改 key/order、额外插行或删除均无法再绿测。
- 前序已签证据未回退：双公开 create 的真实 Course blocker与一胜一终态、worker tuple 保真和反向 Media ID 升序、公开 delete-request 的真实目标 Media blocker、media-vs-disable 精确媒体/停用终态、Session/CSRF 根路径、cancelled 普通拒绝，以及 fake 不代表生产媒体上线。

独立复跑使用 bundled CPython 3.12、仓库 `.venv` site-packages 与 PostgreSQL 16：并发专项 `25 passed in 21.13s`；必要集成与文件 seam `3 passed in 4.81s`；均退出 0，仅有既有 `.pytest_cache` 无写权限 warning。审查仅修改本 Comments，未修改测试、实现或总控地图。
