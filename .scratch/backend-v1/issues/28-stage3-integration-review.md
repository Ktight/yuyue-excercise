# 28 阶段 3 根路由、联动与 PostgreSQL 验收

Status: ready-for-agent
Progress: resolved
Type: verification
Blocked by: 27

## 目标

独占装配 training 子路由，并完成阶段 3 的跨角色、当前教练联动、SQLite 全量和真实 PostgreSQL 并发验收；不扩展到课程、训练记录或媒体。

## 必读上下文

- `.scratch/backend-v1/issues/23-stage2-integration-review.md`
- `.scratch/backend-v1/issues/25-training-plan-persistence.md`
- `.scratch/backend-v1/issues/26-training-plan-commands-queries.md`
- `.scratch/backend-v1/issues/27-training-plan-api.md`
- `docs/architecture/api-auth-permissions.md` 中训练规划和根 API 契约
- `docs/architecture/transactions-concurrency.md` 中训练规划锁序、唯一竞争和真实并发测试
- `docs/architecture/testing-and-environments.md`
- `docs/runbook/local-development.md`
- `backend/interfaces/api/urls.py`
- `backend/tests/test_stage2_api_integration.py`
- `backend/tests/test_stage2_postgres_transactions.py`
- 阶段 3 新增的全部测试

## 允许修改范围

- `backend/interfaces/api/urls.py`
- `backend/tests/test_stage3_api_integration.py`
- `backend/tests/test_stage3_postgres_transactions.py`
- 本任务文件的 `Progress`、`Answer`
- 若发现缺陷，仅在所属任务文件 `Answer` 末尾追加返工说明，不得越权修改其业务源码

不得修改模型、迁移、应用命令/查询、资源 API、架构或领域文档及总控地图。

## 验收与反例测试接缝

- 根 `/api/v1/` 仅新增 training 子路由，保持 auth/accounts/people/venues 现有契约；验证匿名、owner、coach、member、owner+coach 的真实 Session/CSRF 和 401/403/404/409。
- 集成场景覆盖规划首次 PUT、后续完整更新、owner/member 只读、owner 不代写、停用会员本人保留只读，以及改派/解绑后旧 coach 立即失去训练资料与规划访问、新 coach 获得访问。
- PostgreSQL 使用独立线程连接、屏障、有限 timeout 和 `transaction=True`：同一会员并发首次 PUT 最终至多一份且失败方为稳定 `training_plan_already_exists`；规划 PUT 与改派/解绑竞争时，锁后当前教练重校验，旧 coach 不得在失去归属后提交成功。
- 并发测试断言最终数据库事实、无部分写、无未解释死锁/超时；不得用 sleep、同一连接或 mock 锁调用代替真实竞争。
- SQLite 和 PostgreSQL 均执行全量套件；Django check 与迁移漂移检查均通过。PostgreSQL pytest 只能使用隔离测试库，不得误迁移本地开发数据库。
- 不声称课程、训练记录、媒体或未完成课程守卫已实现；这些仍属于后续阶段。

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
.\.venv\Scripts\python.exe -m pytest backend\tests\test_stage3_postgres_transactions.py -q
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

## Answer（阻塞期间记录，已由文末最终 Answer 取代）

### 当前结果

已确认任务 27 为 `resolved`，并完成任务 28 在当前业务实现下能够独立完成的工作：

- 根 `/api/v1/` 独占新增 `interfaces.api.training.urls`，保留 auth/accounts/people/venues 原装配。
- 新增真实根路由 Session/CSRF 跨角色集成测试，覆盖匿名、owner、coach、member、owner+coach、首次 PUT、完整更新、只读动作、改派、解绑、停用会员保留只读、训练资料/规划联动、401/403/404/409 和失败无部分写。
- 新增真实 PostgreSQL 并发专项，使用 `transaction=True`、独立线程连接、Barrier、连接级 10 秒 `statement_timeout`/`lock_timeout` 和 future 20 秒上限；没有 sleep，也没有用 mock 代替行锁。
- PostgreSQL 同会员并发首次 PUT 得到一个成功、一个稳定 `training_plan_already_exists`，最终仅一份规划。
- PostgreSQL PUT 与改派、PUT 与解绑的两个受控竞态均证明：归属变更先提交后，旧 coach 在锁后得到 `member_assignment_changed`，规划内容无部分写，最终归属和规划事实一致。

### 改动文件

- `backend/interfaces/api/urls.py`
- `backend/tests/test_stage3_api_integration.py`
- `backend/tests/test_stage3_postgres_transactions.py`
- `.scratch/backend-v1/issues/26-training-plan-commands-queries.md`：仅在 Answer 末尾追加所属业务缺陷返工请求。
- `.scratch/backend-v1/issues/28-stage3-integration-review.md`

未修改模型、迁移、应用命令/查询、资源 API、架构/领域文档、总控地图，也未扩展课程、训练记录或媒体。

### TDD 与验证证据

- 根路由测试先红：未装配时 `/api/v1/training-plans` 返回 404；新增唯一 training include 后转为 401 统一认证外壳。
- 根 API 中除下述业务缺陷外的集成测试：`3 passed, 1 deselected`；覆盖真实登录后 CSRF 轮换、缺失 CSRF 拒绝、角色读写、稳定 409 和回滚。
- 根 API 完整专项：`3 passed, 1 failed`；唯一失败为下述已归属任务 26 的业务错误顺序。
- PostgreSQL 并发专项首轮 `2 passed, 1 failed`，失败为测试夹具缺少会员账号绑定；补齐合法 member 角色账号后 `3 passed in 3.88s`。
- SQLite 环境执行 PostgreSQL 专项：`3 skipped`，未用 SQLite 签并发结论。
- Django `check`：退出码 0，无问题。
- `makemigrations --check --dry-run`：退出码 0，`No changes detected`。
- PostgreSQL 16 `pg_isready`：退出码 0，接受连接。
- 所有 PostgreSQL 测试均由 pytest 创建/销毁隔离测试库；没有对本地开发数据库执行 `migrate`。

### 唯一阻塞条件

任务 26 的 `put_training_plan` 在操作者动作权限之前判断 `coach_id is None`。因此正常账号的 member 在自己的保留规划可见、但当前教练已解绑且档案停用时，真实 Session/CSRF PUT 返回 `409 member_current_coach_required`，而冻结 API 顺序要求可见但只读的 member 返回 `403 permission_denied`。纯 owner 在可见会员无当前教练时存在同类泄露。

该缺陷已按任务 28 权限写入 `.scratch/backend-v1/issues/26-training-plan-commands-queries.md` 的 Answer 末尾，包含最小返工建议；本窗口未越权修改任务 26/27 业务源码。阻塞解除前无法让阶段 3 API 专项、SQLite 全量和 PostgreSQL 全量全部通过，因此当前任务不能标记 `resolved`。

课程、训练记录、媒体及真实未完成课程守卫仍未实现，本任务没有声称这些后续能力已验收。

## 最终 Answer

### 结论

任务 26 的权限检查顺序返修已复核，原先阻塞任务 28 的真实根 API 反例已经关闭。阶段 3 的根路由、跨角色 Session/CSRF 联动、真实 PostgreSQL 并发竞态、SQLite/PostgreSQL 全量、Django check 与迁移漂移检查全部通过，任务 28 现标记为 `resolved`。

### 本任务完成内容

- 在根 `/api/v1/` 独占挂载 training 子路由，保留 auth/accounts/people/venues 原有装配。
- 新增阶段 3 根 API 集成测试，覆盖匿名、owner、coach、member、owner+coach 的真实 Session/CSRF 行为，以及 401/403/404/409。
- 覆盖训练规划首次 PUT、后续完整更新、owner/member 只读、owner 不代写、停用会员本人保留只读、改派/解绑后旧 coach 立即失去训练资料与规划访问、新 coach 立即获得访问，以及失败回滚无部分写。
- 新增真实 PostgreSQL 并发专项，使用 `transaction=True`、独立线程连接、Barrier、连接级 10 秒 `statement_timeout`/`lock_timeout` 和 future 20 秒上限；未使用 sleep，也未用 mock 替代数据库行锁。
- 同会员并发首次 PUT 的最终事实为仅一份规划：一方成功，另一方稳定得到 `training_plan_already_exists`。
- PUT 与改派、PUT 与解绑两类竞态均验证锁后重新校验：归属变更先提交后，旧 coach 得到 `member_assignment_changed`，规划无部分写，最终归属与规划事实一致。

### 任务 26 返修复核

- 已读取任务 26 最新 Answer/Comments 并核对实现：写命令在锁定有效操作账号后先判定 coach 动作权限，再进入当前教练/归属业务冲突判断。
- 此前失败的根 API 反例重新执行为 `4 passed in 6.79s`；无当前教练时，member 与纯 owner 的 PUT 现在稳定返回 403，不再泄露为 409。

### 最终验证

- SQLite `manage.py check`：通过，`System check identified no issues (0 silenced)`。
- SQLite `makemigrations --check --dry-run`：通过，`No changes detected`。
- SQLite 全量：`320 passed, 12 skipped in 253.53s`。12 个跳过为数据库限定专项，未用 SQLite 证明 PostgreSQL 并发安全。
- PostgreSQL 16 `pg_isready`：通过，接受连接。
- PostgreSQL `manage.py check`：通过，`System check identified no issues (0 silenced)`。
- PostgreSQL `makemigrations --check --dry-run`：通过，`No changes detected`。
- PostgreSQL 阶段 3 并发专项：`3 passed in 4.15s`。
- PostgreSQL 全量：`332 passed in 185.27s`。
- PostgreSQL pytest 使用框架创建和销毁的隔离测试库；未对本地开发数据库执行 `migrate`。

SQLite 全量第一次调用因外层执行器短超时在约 14 秒被终止，未形成测试结论；随后以有限 360 秒上限完整重跑并取得上述通过结果。

### 修改范围

- `backend/interfaces/api/urls.py`
- `backend/tests/test_stage3_api_integration.py`
- `backend/tests/test_stage3_postgres_transactions.py`
- `.scratch/backend-v1/issues/26-training-plan-commands-queries.md`：仅在此前阻塞阶段向 Answer 追加所属缺陷返工说明。
- `.scratch/backend-v1/issues/28-stage3-integration-review.md`

未修改总控地图、领域基线、模型、迁移、应用命令/查询或资源 API；未扩展课程、训练记录、媒体或课程守卫，也未声称这些后续能力已完成。

## Comments

### 独立审查（窗口 2，2026-08-10）

结论：**通过。任务 28 独立审查通过。** 本次只读取任务及必读上下文、静态核对任务 28 允许范围，并复跑阶段 3 根 API 集成和 PostgreSQL 并发专项；未修改业务源码、根路由、总控地图或下一阶段内容。

#### 根路由与 HTTP 联动

- `backend/interfaces/api/urls.py` 保留 auth、accounts、people、venues 原有 include，仅新增 `path("", include("interfaces.api.training.urls"))`；没有新增其他业务路由或改变既有前缀。
- `test_stage3_api_integration.py` 通过真实根 `/api/v1/`、真实账号密码登录、`APIClient(enforce_csrf_checks=True)` 和登录后轮换的最新 CSRF Cookie 运行，不使用 `force_login` 代替集成认证。
- 集成测试覆盖匿名 training 根路由 401；缺 CSRF 的 current coach PUT 为 403 且无规划写入；owner、coach、member、owner+coach 的读写分支；首次 PUT、完整更新、改派、解绑、停用会员本人保留只读，以及训练资料与规划作用域同步变化。
- 403 错误顺序已闭环：可见规划上的 owner/member PUT 返回稳定 `permission_denied`；解绑并停用后的 member 仍可 GET 保留规划，但 PUT 先返回 403。任务 26 的公开命令测试另外覆盖纯 owner/member × active/disabled member 的无当前教练场景，均在业务冲突前返回 `PermissionDenied` 且无写。
- 范围外旧 coach 在改派/解绑后 GET 规划及 PATCH 训练资料均立即 404；新 coach 立即可以 GET/PUT/PATCH。代表性锁后归属变化映射为 409 `member_assignment_changed`，并断言会员归属与规划内容均没有部分写。

#### PostgreSQL 三个真实竞态

- 文件使用 `pytest.mark.django_db(transaction=True)`，不受测试框架外层事务掩盖真实提交和锁等待。
- 每个工作线程进入 `run_in_independent_connection()` 后调用 `close_old_connections()`，随后使用 Django 线程局部 `connection`，结束时 `connections.close_all()`；没有以同一连接模拟竞争。
- 同会员并发首次 PUT 使用双线程、`Barrier(2)` 同步两个事务到账号锁入口；结果严格断言一方成功、一方为稳定 `training_plan_already_exists`，最终该会员仅一份规划且内容来自成功方。
- PUT 与改派、PUT 与解绑为参数化的两个真实竞争：worker 在事务前快照后经两个 Barrier 暂停，主线程提交改派/解绑后再释放 worker 取得真实行锁；旧 coach 最终稳定得到 `member_assignment_changed`。测试断言最终 `current_coach_id`、原规划内容和唯一规划数量。
- 所有 Barrier 均有 10 秒 timeout；线程 future 有 20 秒 timeout；每个线程连接设置 10 秒 `statement_timeout` 和 `lock_timeout`。未使用 `sleep`，未 mock `select_for_update()` 或持久化终态。意外数据库异常、Barrier 错误、死锁或 timeout 不在 `ApplicationError` 捕获范围内，会直接使测试失败。

#### 验收记录可复现性

- 沙箱内直接启动仓库 venv 会受基础解释器可见性限制；在沙箱外只读检查确认仓库原始环境可正常运行，`D:\newyoga\.venv\Scripts\python.exe --version` 为 `Python 3.12.10`，与运行手册一致。
- 使用仓库原始 `.venv`、清除 `DJANGO_DATABASE_URL` 后复跑：`pytest backend\tests\test_stage3_api_integration.py -q` 退出 0，`4 passed in 6.51s`。
- PostgreSQL 16 容器运行，`pg_isready -U newyoga -d newyoga` 返回 `accepting connections`。
- 使用任务指定 PostgreSQL URL 和仓库原始 `.venv` 复跑：`pytest backend\tests\test_stage3_postgres_transactions.py -q` 退出 0，`3 passed in 4.06s`。
- 复跑完成后只读查询 `pg_database`，`test_%` 临时数据库数量为 0；pytest 已销毁隔离测试库，没有对本地开发数据库执行 `migrate`。
- 任务 Answer 记录的 SQLite/PostgreSQL check、迁移漂移、两个全量及专项命令与任务验收块、运行手册和当前数据库配置一致。本次按审查指令未重复两个全量；两个指定专项均由原始仓库环境独立复现，未发现需要升级为全量复跑的问题。

#### 范围结论

- 阶段 3 仅验收训练规划及其与当前教练关系的联动；没有课程、训练记录、媒体或未完成课程守卫实现，也没有把这些后续能力写成已通过结论。
- 未发现需返工问题。任务 28 可由总控按既有 `resolved` 状态验收并独占维护总控地图。
