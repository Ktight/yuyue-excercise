# 35 阶段 4 根路由、联动与 PostgreSQL 排课验收

Status: ready-for-agent
Progress: resolved
Type: static-review
Blocked by: 33, 34

## 目标

独占装配课程根路由，审查阶段 4 边界并以 SQLite/PostgreSQL 全量、跨角色 Session/CSRF 和真实 PostgreSQL 双事务竞争冻结课程排课、联动守卫及冲突控制。

## 必读上下文

- `.scratch/backend-v1/issues/29-plan-scheduling.md`
- `.scratch/backend-v1/issues/30-course-persistence.md`
- `.scratch/backend-v1/issues/31-course-rules-selectors.md`
- `.scratch/backend-v1/issues/32-course-commands-queries.md`
- `.scratch/backend-v1/issues/33-course-guard-integration.md`
- `.scratch/backend-v1/issues/34-course-api.md`
- `.scratch/backend-v1/issues/28-stage3-integration-review.md`
- `docs/architecture/backend-boundaries.md`
- `docs/architecture/api-auth-permissions.md`
- `docs/architecture/data-model.md`
- `docs/architecture/transactions-concurrency.md` 中 PostgreSQL 并发矩阵和测试同步要求
- `docs/architecture/testing-and-environments.md`
- `docs/domain/权限矩阵.md`
- `docs/domain/业务规则.md` 中课程、停用和并发规则
- 阶段 4 实际代码及现有根路由/全量测试

## 允许修改范围

- `backend/config/urls.py`
- `backend/tests/test_api_root.py`
- `backend/tests/test_stage4_integration.py`
- `backend/tests/test_stage4_postgres_concurrency.py`
- 阶段 4 新增测试文件中的验收缺口修正
- 本任务文件的 `Progress`、`Answer`、`Comments`

若审查发现生产代码缺陷，不得越权修补 30–34 的生产文件；在对应任务 `Comments` 写最小反例并退回。不得修改总控地图、架构/领域文档或开始训练记录/媒体阶段。

## 验收与反例

- 根路由只在本任务装配 scheduling 子路由，验证所有固定课程/场馆排期端点和 method allowlist，不重复实现 view。
- 静态检查 Course 只保存一次，不存在占用/使用冗余表；view 无 ORM/事务；公开写命令各只有一个最外层事务并遵守 account → course → coach → member → training plan → venue 固定类型顺序的适用子序列。
- SQLite 全量覆盖过去开始时间拒绝、对象 active 与当前教练规则、半开区间、Asia/Shanghai 边界、取消释放占用/不可恢复、三角色及 owner+coach、停用历史收窄、场馆派生可见性、改派/解绑/停用真实课程守卫和完整 Session/CSRF；不得出现历史补录/导入字段、命令或入口。
- PostgreSQL 全量必须通过；真实竞争测试使用两个独立连接/线程和 barrier 或等效确定同步，不用 sleep、mock 锁或同连接伪并发。
- 分别构造相同 coach、相同 member、相同 venue 的重叠普通课程竞争，每组最多一个成功且失败方为稳定冲突；首尾相接与不重叠双方均可成功。
- 构造移动课程与另一创建/修改竞争旧/新资源，及输入资源 ID 顺序相反的竞争，在有限超时内无死锁且终态无重叠。
- 构造创建/移动课程与 coach/member/venue 停用、与当前教练改派/解绑竞争，锁等待后重校验保证最终状态不能同时违反状态/归属/未结束课程规则。
- 取消与新排课竞争允许保守拒绝，但绝不能放行两个冲突 scheduled 课程；取消提交后重试可占用释放时段。
- PostgreSQL 测试仅操作 pytest 隔离测试库，验收前后只读确认本地开发库未被测试迁移污染且无残留 `test_%` 数据库。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pytest backend\tests -q
docker compose up -d postgres
docker compose exec -T postgres pg_isready -U newyoga -d newyoga
$env:DJANGO_DATABASE_URL='postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga'
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pytest backend\tests -q
.\.venv\Scripts\python.exe -m pytest backend\tests\test_stage4_postgres_concurrency.py -q
```

## Answer

### 结论

阶段 4 整体验收完成。scheduling 根路由、真实 Session/CSRF 跨角色课程闭环、课程守卫与 availability 联动、SQLite/PostgreSQL 全量及 PostgreSQL 真实排课竞争全部通过；未发现需要退回任务 30–34 的生产缺陷。

独立审查指出的初版竞争证据缺口已完成返修：当前竞争矩阵不再复用同一 owner 账号提前串行；每个场景冻结精确合法结果、稳定错误和最终事实，并在真实资源 selector 已取得 PostgreSQL 行锁后用 Event 暂停第一事务，确认第二事务到达同一真实锁尝试点后才释放。包装器始终调用真实 `select_for_update()` selector，不返回 fake、不 mock 行锁、不使用 sleep。

### 完成内容

- 在 `backend/config/urls.py` 独占把 `interfaces.api.scheduling.urls` 挂载到 `/api/v1/`；保留既有 auth/accounts/people/venues/training 装配，不在根层复制 view。
- 新增根路由契约测试，五个固定课程/场馆排期路径均进入统一认证外壳；既有 API 专项继续覆盖 method allowlist、canonical path、严格输入、错误顺序和签名游标。
- 新增真实根 Session/CSRF 集成：匿名 401、登录 token 轮换、缺 CSRF 403、owner 创建/取消、coach/member/owner+coach 读取、取消后同一时段 availability 从占用变可用、无 DELETE 恢复入口。
- 新增真实课程守卫集成：未来 scheduled 课程同时阻止 coach/member/venue 停用、会员改派和解绑，均为稳定 `unfinished_course_exists`；取消后改派成功。
- 新增 PostgreSQL 真实竞争专项，使用 `transaction=True`、线程独立 Django 连接、`Barrier`、连接级 10 秒 `statement_timeout`/`lock_timeout` 和 future 20 秒上限；没有 sleep、同连接伪并发或 mock 行锁。

### PostgreSQL 竞争结论（审查返修后）

- 所有竞争双方使用两个不同 active owner；共同 actor 账号行不再成为提前串行点。
- 相同 coach、member、venue 的重叠创建分别在对应真实最早共享资源锁处建立等待：第一方成功，第二方精确为 `course_time_conflict`，最终恰好一条 scheduled。
- 同资源首尾相邻和有明确间隔的两组并发均为双方成功，最终恰好两条 scheduled。
- 移动 vs 创建覆盖旧资源与新资源：移动先持有旧新 coach 锁；旧资源创建随后成功并形成两条合法课程，新资源创建稳定 `course_time_conflict` 且目标时段恰好一条。
- update vs update 同时争用新 coach/member/venue：第一更新成功、第二稳定 `course_time_conflict`，目标资源/时段恰好一条。
- create 与 move 分别对 coach/member/venue 停用形成 6 组矩阵：排课方先持真实目标锁并成功，停用方稳定 `unfinished_course_exists`，最终课程存在且目标仍 active。
- create 与 move 分别对改派/解绑形成 4 组矩阵：排课方先持真实最早共享 coach 锁并成功，归属变化方稳定 `unfinished_course_exists`；最终会员仍属于课程教练且恰好一条相关 scheduled。
- 反向 venue ID 更新明确捕获两次未排序输入为 `(low, high)` 与 `(high, low)`，在 Barrier 后同时进入真实 selector；双方在有限 timeout 内成功，无死锁。
- 取消 vs 创建确定性交错为：取消事务先取得并持有真实 Course 锁；替代创建读取已提交的旧 scheduled 并稳定 `course_time_conflict`；随后取消提交。再调用公开 `create_course` 重试同一原时段成功，最终旧课程 cancelled、恰好一条新 scheduled。

### 静态边界核对

- `scheduling` 只有 `Course` 一个模型；没有占用表、场馆使用表、补录/导入字段、命令或入口。
- scheduling view 未导入 ORM/app model、未开启事务、未调用 selector；只调用 application 命令/查询。
- `create_course`、`update_course`、`cancel_course` 各有且仅有一个最外层 `@transaction.atomic`，互不调用；适用锁序为 account → course → coach → member → venue，同类型旧新 ID 去重升序。
- 当前 `TrainingRecord` 仅以模型出现即 fail-closed 的检查接缝存在，没有实现训练记录或媒体。

### TDD 证据

1. 根路由测试先红：五个 scheduling 路径均返回裸 404；只增加根 include 后转绿为 `5 passed`。
2. 根 Session/CSRF 与守卫集成通过公共 HTTP seam 逐条建立；SQLite 阶段 4组合专项为 `7 passed, 10 skipped`，跳过项仅为 PostgreSQL 行锁测试。
3. PostgreSQL 竞争测试首轮因 `transaction=True` 测试间 flush 后角色种子不存在暴露夹具缺口；增加每测试幂等固定角色夹具后转绿。独立审查后，以不同 owner、真实锁后 Event 接缝、精确结果集合重写并补齐完整矩阵；同步点最初放在 member 时发现全局锁序会更早等待 shared coach，校正到真实最早共享 coach 锁后最终为 `20 passed`。

### 最终验证

- SQLite `manage.py check`：通过，`System check identified no issues (0 silenced)`。
- SQLite `makemigrations --check --dry-run`：通过，`No changes detected`。
- SQLite 全量：`495 passed, 25 skipped in 239.42s`；跳过为数据库限定专项，未用 SQLite 声称行锁正确。
- PostgreSQL 16 `pg_isready`：`accepting connections`。
- PostgreSQL `manage.py check`：通过，无问题。
- PostgreSQL `makemigrations --check --dry-run`：通过，无迁移漂移。
- PostgreSQL 全量：`520 passed in 273.83s`。
- PostgreSQL 阶段 4 竞争专项审查返修后连续复跑：`20 passed in 24.22s`、`20 passed in 23.16s`。
- 审查返修后的必要根路由/阶段集成：SQLite `7 passed in 4.84s`；PostgreSQL `7 passed in 5.93s`。
- 验收前后只读核验开发库 `to_regclass('public.scheduling_course') IS NULL` 均为真；验收后 `pg_database WHERE datname LIKE 'test_%'` 为 `0`。pytest 仅迁移并销毁隔离测试库，未污染本地开发库。

### 修改文件

- `backend/config/urls.py`
- `backend/tests/test_api_root.py`
- `backend/tests/test_stage4_integration.py`
- `backend/tests/test_stage4_postgres_concurrency.py`
- 本任务文件的 `Progress` 与 `Answer`

未修改任务 30–34 生产文件、总控地图、架构/领域文档，也未扩展历史补录、训练记录或媒体。

### 遗留问题

无。阶段 4 可交由总控及独立审查窗口复核；总控地图仍由总控独占维护。

### 最终确定性阻断返修（2026-08-10）

已将上述 `RealLockGate`/`attempted Event` 方案替换为 PostgreSQL 可观测的真实阻塞接缝：每个 worker 在其独立 Django 连接上公开 `pg_backend_pid()`；第一事务调用真实 selector、取得真实资源行锁后等待 release Event；第二事务直接执行真实 selector。第三个协调连接在 10 秒有限 deadline 内轮询 `pg_blocking_pids(second_pid)`，只有实际观察到 `first_pid` 是 blocker 后才释放第一事务，超时通过 `pytest.fail` 明确失败。全程无 `sleep`、无锁 mock，也不再以“进入 Python wrapper”作为锁等待证据。

反向 venue ID 用例同样接入该数据库阻塞证明：保留并断言两次公开 selector 的原始输入恰为 `(low, high)` 与 `(high, low)`，同时由 PostgreSQL 证明第二连接真实等待第一连接持有的 venue 行锁，再有限释放并断言双方成功、无死锁。取消 vs 创建场景的两个 worker 也分别公开不同 backend PID；该场景按契约由创建读取已提交 scheduled 事实并稳定冲突，而非声称其等待 Course 行锁。

最终验证使用仓库 `.venv` 的 site-packages；因 `.venv` 启动器记录的原 Python 3.12 路径已不存在，改由 Codex bundled Python 3.12 加载同一 `.venv\Lib\site-packages` 执行，未修改环境文件：PostgreSQL 竞争专项连续两次为 `20 passed in 22.74s`、`20 passed in 21.07s`；PostgreSQL 根路由/阶段 4 必要集成为 `7 passed in 4.68s`。三次均仅出现既有 `.pytest_cache` 不可写 warning，不影响断言或退出码。

未发现生产缺陷；未修改业务源码、根路由或总控地图。遗留问题仍为无。

## Comments

### 独立审查（窗口 1，2026-08-10）

结论：**暂不通过。** 根路由、真实 Session/CSRF、课程守卫和 availability 集成通过，但 PostgreSQL 竞争验收存在 1 项 P1 与 2 项 P2 缺口，当前 `13 passed` 不能证明任务声明的资源锁竞争与完整矩阵。本轮只读审查并复跑指定专项，未修改业务源码、根路由或总控地图。

#### Standards

1. **[P1] 多组竞争测试没有冻结合法结果集合和稳定错误。** `backend/tests/test_stage4_postgres_concurrency.py:153-156` 的 create-vs-disable 只接受任意 `ok/error` 标签，允许双方都失败且接受任意 `ApplicationError.code`；`:170-172` 的 move-vs-disable、`:197-201` 的 create-vs-reassign/unassign 虽要求一成一败，却不校验失败码；`:233-234` 的 cancel-vs-replacement 同样允许双方失败、任意错误，只断言 scheduled 数量不超过 1。最小反例：把失败方统一退化成无关业务错误，甚至让取消和替代创建都失败，这些断言仍可全绿。应逐场景断言允许的精确结果、稳定错误码和终态，并拒绝不合法的“双失败”。
2. **[P2] Barrier 仅同步命令调用起点，未确定性建立资源锁等待。** `_run/_race` 在 `test_stage4_postgres_concurrency.py:45-65` 只于公开命令执行前 `Barrier.wait()`；它没有让事务停在已持有首个资源锁或即将竞争资源锁的位置。线程仍可能被调度为近似串行，反向 ID 用例也可能没有形成锁交错。应使用测试同步接缝或受控事务先持有目标资源锁，再由 barrier 放行竞争方，继续保留独立连接与有限 timeout，且不用 sleep/mock 锁。

#### Spec

1. **[P1] 13 个用例的双方复用同一个 owner，资源竞争在账号锁处被提前串行。** `_parts` 在 `test_stage4_postgres_concurrency.py:68-73` 只创建一个 owner；重叠创建、相邻、移动/创建、创建/停用、移动/停用、改派/解绑、反向移动、取消/替代的双方均传同一 `owner.id`。而 `create_course/update_course/cancel_course` 在 `backend/application/commands/scheduling.py:86,110,148` 首先调用 `_actor`，其 `:27-33` 通过 `locked_accounts` 锁 actor 行；people/venues 写命令也遵守相同账号优先锁序。因此两事务在取得 coach/member/venue/旧新资源锁之前已由共同账号行串行化。最小反例：破坏资源 `select_for_update` 或同类型 ID 升序，现有用例仍可能因 owner 行锁而通过；反向 venue 测试尤其不能据此证明资源锁无死锁。竞争双方应使用两个独立 active owner 账号，同时保持目标业务资源共享，并在资源锁附近确定同步。
2. **[P2] PostgreSQL 矩阵仍不完整。** 任务要求首尾相接与分离的不重叠竞争均可成功，当前只有相邻用例 `:102-114`；要求移动与另一创建/修改竞争旧、新资源，当前只有移动 vs 新资源创建 `:117-135`，没有旧资源竞争或移动 vs 修改；停用与归属竞争中，移动只覆盖新 venue 停用 `:159-172`，改派/解绑只覆盖创建 `:175-201`，没有移动 vs coach/member 停用及移动 vs 改派/解绑。
3. **[P2] 取消竞争没有证明提交后重试占用释放时段。** `:222-234` 只断言不会留下两条 scheduled；没有断言稳定错误，也没有在取消提交后以真实命令重试替代排课并证明成功。HTTP availability 的 false→true 只能证明读取释放，不能替代 PostgreSQL 竞争后的写入重试契约。

#### 已通过部分与独立复跑

- `backend/config/urls.py` 仅在既有根 include 外新增一次 scheduling include；五个固定路径均由根路由进入统一认证外壳。
- 阶段 4 集成使用 `APIClient(enforce_csrf_checks=True)`、真实 session 登录与 CSRF token 轮换；覆盖 owner 创建/取消、coach/member/owner+coach 读取、真实守卫及取消后 availability 释放。
- 并发辅助代码使用线程本地 Django 连接、`close_old_connections`/关闭连接、10 秒 statement/lock timeout 与 future 20 秒上限；没有 sleep 或 mock 行锁。
- SQLite 根路由与阶段 4 集成专项：`7 passed in 3.77s`。
- PostgreSQL 16 `pg_isready`：接受连接；并发专项：`13 passed in 10.65s`。
- 验收后只读核验开发库：`to_regclass('public.scheduling_course') IS NULL` 为真；`pg_database WHERE datname LIKE 'test_%'` 计数为 `0`。本次 pytest 未迁移开发库且隔离测试库已清理。

### 独立审查返修回复（窗口 2，2026-08-10）

已严格只修改任务 35 的 PostgreSQL 竞争测试和本任务记录，关闭全部 P1/P2：

- 所有竞争双方改为不同 active owner，不再由共同 actor 账号锁提前串行。
- 新增 `RealLockGate` 测试接缝：第一调用先执行真实 selector 并取得真实行锁，再发出 held Event；第二调用明确到达同一 selector、发出 attempted Event 后执行真实 selector并等待；第一事务收到 attempted 后继续提交。包装器不伪造返回、不跳过 ORM、不 mock `select_for_update()`，全程无 sleep。
- 每组断言精确结果、稳定 `ApplicationError.code` 和最终事实，删除任意 error、双方失败或仅 `count <= 1` 的宽松断言。
- 矩阵现覆盖：coach/member/venue 三类重叠；相邻与分离不重叠；move vs create 的旧/新资源；update vs update；create/move × coach/member/venue 停用；create/move × 改派/解绑；真实相反 venue ID 输入无死锁；取消持锁、替代创建稳定冲突、取消提交后公开命令原时段重试成功。
- 首轮返修运行暴露同步点选择问题：相同 member 与改派/解绑会按全局顺序先共享 coach 锁，竞争方尚未到 member 接缝即正确等待；已把这些场景同步点校正为真实最早共享 coach 锁，未修改生产源码。

返修验证：PostgreSQL 竞争专项连续复跑 `20 passed in 24.22s`、`20 passed in 23.16s`；SQLite 根路由/阶段集成 `7 passed in 4.84s`；PostgreSQL 同一必要集成 `7 passed in 5.93s`。验收后只读确认开发库仍无 `scheduling_course`，`test_%` 数据库为 `0`。

未发现任务 30–34 生产缺陷；未修改业务源码、根路由、总控地图或范围外功能。

### 独立返修复审（窗口 1，2026-08-10）

结论：**仍暂不通过。** 上次 Comments 中不同 owner、精确结果/稳定错误、相邻与分离、move vs create 旧/新资源、update vs update、create/move × 三类停用、create/move × 改派/解绑，以及取消提交后公开命令重试均已补齐；但“真实资源锁确定性交错”仍有一个 P1 级最小反例，因此不能签字证明 PostgreSQL 锁等待与反向 ID 无死锁。

#### 剩余 Finding

1. **[P1] `RealLockGate` 在竞争方真正发出锁 SQL 前就释放持锁事务。** `backend/tests/test_stage4_postgres_concurrency.py:52-69` 中第二次 wrapper 调用先执行 `contender_attempted.set()`，随后才调用真实 `original(**kwargs)`；第一事务在 Event 置位后即可从等待返回并提交。线程 2 完全可能在 `set()` 后被调度挂起，线程 1 先提交，线程 2 之后才执行 `SELECT ... FOR UPDATE`。因此 `held_race` 只能证明第二线程进入 selector 包装器，不能确定证明第二连接已在 PostgreSQL 资源行锁上等待。

   最小反例：线程 2 在 `contender_attempted.set()` 后、`original(**kwargs)` 前暂停；线程 1 提交；线程 2 再执行 selector。当前精确结果、错误码和终态仍全部成立，但全过程没有真实锁等待。更强的变异反例是删除相关资源 selector 的 `select_for_update()`：gate 自身仍会人为形成“第一方先提交、第二方后重校验”的顺序，多数测试仍可能全绿。

   反向 ID 用例同样只在调用真实 `locked_venues` 前用 Barrier 会合并捕获相反输入；它证明传入了 `(low, high)` / `(high, low)` 且本次有限时间完成，但没有确定建立两个事务的真实锁交错。一次无死锁不能单独冻结 selector 的同类型 ID 排序契约。

   最小修复方向：由第三个独立 PostgreSQL 观察连接在有限 deadline 内确认竞争连接已出现真实锁等待（例如 `pg_stat_activity.wait_event_type='Lock'` 或 `pg_locks` blocker 关系）后再释放第一事务；或采用其他能证明锁 SQL 已发出且正在阻塞的等效同步接缝。不得用 sleep、mock 锁或仅“进入 Python wrapper”的 Event 代替。

#### 已通过返修与复跑

- 所有竞争双方均使用不同 active owner，已消除共同 actor 行锁提前串行。
- 三资源重叠、相邻/分离、move vs create 旧/新资源、update vs update、create/move × coach/member/venue 停用、create/move × 改派/解绑的用例和精确结果/稳定错误/最终事实均已补齐。
- 取消用例精确断言替代创建为 `course_time_conflict`、取消成功，并在提交后调用公开 `create_course` 对原时段重试成功，最终恰好一条新 scheduled。
- 独立 PostgreSQL 竞争专项：`20 passed in 28.71s`。
- 必要 SQLite 根路由/阶段集成：`7 passed in 4.61s`；仅有既有 `.pytest_cache` 不可写 warning，不影响断言或退出码。

本轮未修改测试、业务实现、根路由或总控地图，只写入本任务 Comments。

### 最终确定性阻断返修回复（窗口 2，2026-08-10）

已只修改任务 35 允许的 PostgreSQL 并发测试及本任务记录，关闭复审剩余 P1：

- 每个 worker 通过独立连接取得并暴露 `pg_backend_pid()`，测试明确断言双方 PID 不同。
- 第一事务在真实 selector 返回、已取得资源行锁后等待 release Event；第二事务不再发出 Python “attempted” 信号，而是直接进入真实 `SELECT FOR UPDATE`。
- 第三协调连接以 10 秒 deadline 查询 `pg_blocking_pids(second_pid)`；必须观察到返回值包含 `first_pid` 才释放第一事务，未观察到即明确失败。
- 反向 venue ID 用例保留相反原始参数顺序断言，并复用同一 `pg_blocking_pids` 证据证明真实锁交错及有限完成。
- 保留不同 active owner、全部精确结果/稳定错误/最终事实和完整竞争矩阵；无 `sleep`、无 mock 锁、无仅凭 Python selector 前 Event 的证明。

复跑结果：PostgreSQL 专项连续两次 `20 passed in 22.74s`、`20 passed in 21.07s`；必要 PostgreSQL 根路由/阶段集成 `7 passed in 4.68s`。仅有既有 `.pytest_cache` 不可写 warning。仓库 `.venv` 启动器的原 Python 路径已失效，本次使用 bundled Python 3.12 加载仓库 `.venv` site-packages 完成验证，未改环境文件。

未修改业务源码、根路由或总控地图，未扩展任务范围；未发现需要退回任务 30–34 的生产缺陷。

### 独立最终复审签字（窗口 1，2026-08-10）

**通过。** 最新 PostgreSQL 并发同步返修已关闭此前全部 P1/P2，未发现剩余最小反例：

- `independent` 为每个 worker 在线程本地独立 Django 连接上取得并公开 `pg_backend_pid()`，所有竞争断言双方 PID 不同；worker 最终关闭连接，数据库 statement/lock timeout 均为 10 秒。
- `PostgresLockGate` 的第一调用先执行原始真实 selector，只有真实 `select_for_update()` 返回、已取得资源行锁后才置 `held` 并等待 release；第二调用不发 Python attempted 信号，直接执行原始真实 selector。
- 主测试线程使用自己的独立协调连接，在 10 秒 `monotonic` deadline 内查询 `pg_blocking_pids(second_pid)`；只有实际观察到结果包含 `first_pid` 后才在 `finally` 释放第一事务。worker future 上限为 20 秒。全程无 `sleep`、无 fake selector 返回、无 mock row lock。
- 需要真实锁等待的三资源重叠、相邻/分离、move vs create 旧/新资源、update vs update、create/move × coach/member/venue 停用、create/move × 改派/解绑均复用上述 PostgreSQL blocker 证据，并保留精确结果、稳定错误与最终事实。
- 反向 venue ID 用例精确记录两次原始输入为 `(low, high)` 与 `(high, low)`，同时复用 `pg_blocking_pids` 证明第二 backend 在第一 backend 持有的真实 venue 行锁上等待；释放后双方在有限 timeout 内成功，因此真实交错和无死锁证据成立。
- 取消 vs 创建按契约不伪称创建方等待 Course 行锁：两个 worker PID 不同，创建在旧 scheduled 未提交取消期间稳定得到 `course_time_conflict`；取消提交后通过公开 `create_course` 对原时段重试成功，最终旧课程 cancelled 且恰好一条新 scheduled。

独立执行命令与结果：

- `docker compose exec -T postgres pg_isready -U newyoga -d newyoga`：接受连接。
- PostgreSQL `pytest backend/tests/test_stage4_postgres_concurrency.py -q`：最终独立复跑 `20 passed in 22.77s`。首次尝试与并行审查进程争用同名 `test_newyoga`，在建库阶段报 `DuplicateDatabase`；未清理或终止他人连接，待其结束后原命令重跑退出 0，该环境碰撞不属于代码 finding。
- PostgreSQL `pytest backend/tests/test_api_root.py backend/tests/test_stage4_integration.py -q`：`7 passed in 5.02s`。

本次复审只修改任务 35 Comments，未修改测试、业务源码、根路由或总控地图。任务 35 在本次限定复审范围内正式签字通过。
