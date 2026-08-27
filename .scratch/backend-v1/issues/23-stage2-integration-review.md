# 23 阶段 2 API、权限与 PostgreSQL 验收

Status: ready-for-agent
Progress: resolved
Type: verification
Blocked by: 18, 20, 22

## 目标

独占装配阶段 2 根 API 路由，并完成跨角色、Session/CSRF、错误语义和 PostgreSQL 事务并发验收；不扩展业务范围。

## 必读上下文

- `.scratch/backend-v1/issues/18-accounts-api.md`
- `.scratch/backend-v1/issues/20-people-api.md`
- `.scratch/backend-v1/issues/22-venues-api.md`
- `docs/architecture/api-auth-permissions.md`
- `docs/architecture/transactions-concurrency.md` 中账号、角色、人员锁序
- `docs/architecture/testing-and-environments.md`
- `docs/runbook/local-development.md`
- `backend/interfaces/api/`
- `backend/tests/` 中阶段 2 测试

## 允许修改范围

- `backend/interfaces/api/urls.py`
- `backend/tests/test_stage2_api_integration.py`
- `backend/tests/test_stage2_postgres_transactions.py`
- 本任务文件的 `Progress`、`Answer`
- 若发现缺陷，仅可在对应任务文件 Answer 末尾追加返工说明，不得直接修改其业务源码

不得修改模型、迁移、应用命令、资源适配器、总控地图或领域/架构文档。

## 验收接缝

- 根路由统一挂载 auth、accounts、people、venues，不更改各资源实现。
- 跨角色覆盖匿名、owner、coach、member、owner+coach；验证 Session 建立/读取/删除、真实 CSRF、401/403/404/409 和资源作用域。
- SQLite 全量回归；PostgreSQL 验证最后 active owner 的并发停用/移除角色、角色/档案绑定竞争、当前教练竞争和启动 owner 并发，断言锁后重校验与稳定结果。
- 验收教练/会员/场馆普通状态命令，但不得声称已验证“未完成课程阻止操作”；应验证 Course 未实现时的阶段契约，并保留任务 19/21 的 fail-closed 接缝，交由课程阶段接入。
- 任一设计或实现不一致必须记录到所属任务形成返工，不得在验收任务中静默猜测或越权修复。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pytest backend\tests -q
docker compose up -d postgres
docker compose exec -T postgres pg_isready -U newyoga -d newyoga
$env:DJANGO_DATABASE_URL='postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga'
.\.venv\Scripts\python.exe backend\manage.py migrate --noinput
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

## Answer

### 结果摘要

阶段 2 已完成总体验收。根 `/api/v1/` 路由现统一挂载 auth、accounts、people 和 venues；未更改各资源业务实现。根路由集成测试使用真实 Session 和 CSRF，覆盖匿名、owner、coach、member、owner+coach、登录/身份/登出、401/403/404/409 以及账号、人员和场馆资源作用域。

PostgreSQL 并发测试使用独立线程连接、`transaction=True`、Barrier 同步和有限 timeout，覆盖八类竞争：最后 active owner、同账号双档案、同档案双账号、移除角色与绑定、改派与解绑、双指派、交叉改派固定锁序，以及并发初始化首个 owner。所有竞争均得到预期的单一成功/稳定失败或双成功无死锁结果，最终数据库事实一致且无部分写。

### 改动文件

- `backend/interfaces/api/urls.py`：装配 auth、accounts、people、venues 根 API 子路由。
- `backend/tests/test_stage2_api_integration.py`：根路由、真实 Session/CSRF、跨角色作用域和错误语义集成测试。
- `backend/tests/test_stage2_postgres_transactions.py`：八类真实 PostgreSQL 并发事务测试；事务测试每例显式恢复固定角色种子。
- `.scratch/backend-v1/issues/23-stage2-integration-review.md`：任务交接和验收证据。

未修改模型、迁移、应用命令、资源适配器、领域或架构文档。

### 验证命令与结果

#### SQLite

| 命令 | 结果 |
|---|---|
| `.\.venv\Scripts\python.exe backend\manage.py check` | 通过，`System check identified no issues` |
| `.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run` | 通过，`No changes detected` |
| `.\.venv\Scripts\python.exe -m pytest backend\tests -q` | `237 passed, 9 skipped`；8 个 PostgreSQL 专项及 1 个既有 PG 专项按设计跳过 |

#### PostgreSQL 16

| 命令 | 结果 |
|---|---|
| `docker compose up -d postgres` | 容器运行 |
| `docker compose exec -T postgres pg_isready -U newyoga -d newyoga` | `accepting connections` |
| `manage.py migrate --noinput`（显式 PostgreSQL URL） | 成功应用尚缺的 `people.0001_initial`、`venues.0001_initial` |
| `pytest backend/tests/test_stage2_postgres_transactions.py -q` | `8 passed` |
| `manage.py check`、`makemigrations --check --dry-run`（PostgreSQL） | 通过，无迁移变化 |
| `pytest backend/tests -q`（PostgreSQL） | `246 passed` |

PostgreSQL 专项首轮出现 7 个测试夹具失败：`transaction=True` 用例间 flush 会删除数据迁移生成的固定角色。已在该专项文件添加 autouse fixture，使每例显式幂等恢复 owner/coach/member 三个固定角色；修正后专项 8 项及 PostgreSQL 全量全部通过。这是测试隔离修正，不是业务源码缺陷。

### 验收结论

- 阶段 2 账号、角色、教练、会员、当前教练和场馆最小闭环通过。
- Session、CSRF、角色并集、资源隐藏和稳定错误语义通过根路由集成验证。
- 最后老板、档案绑定、角色绑定竞争、当前教练竞争及首老板初始化已在 PostgreSQL 真实行锁环境通过。
- 当前没有 `scheduling.Course`，因此本阶段没有声称“未完成课程阻止停用/改派”已得到真实课程验证；任务 19/21 的 Course 出现即 fail-closed 接缝继续保留，交由课程阶段替换。

### 遗留问题

- 根资源列表的首版分页中，accounts/people 在已授权 DTO 元组上切片；契约正确，但规模增长后应下沉数据库游标查询。
- PostgreSQL 容器仍在运行，供下一阶段继续开发与验证。
- 下一阶段需先拆分训练规划及当前教练联动任务，不应直接跳到课程或训练记录实现。
