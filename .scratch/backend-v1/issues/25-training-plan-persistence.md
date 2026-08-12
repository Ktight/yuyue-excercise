# 25 训练规划持久化基础

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 24

## 目标

在既有 `training` app 中实现训练规划的唯一持久化事实、首个迁移、局部纯规则/权限和锁定 selector；不创建应用命令、查询或 HTTP API。

## 必读上下文

- `.scratch/backend-v1/issues/24-plan-training-plans.md`
- `.scratch/backend-v1/issues/13-people-persistence.md`
- `docs/architecture/backend-boundaries.md` 中 training 事实归属和持久化 app 边界
- `docs/architecture/data-model.md` 中 `training.TrainingPlan`
- `docs/architecture/transactions-concurrency.md` 中训练规划锁序和唯一冲突
- `docs/architecture/testing-and-environments.md` 中模型、约束和数据库测试层
- `docs/domain/文档对象.md` 中训练规划
- `docs/domain/数据字典.md` 中训练规划字段
- `docs/domain/权限矩阵.md` 中训练规划权限
- `docs/domain/业务规则.md` 中训练规划、停用和并发规则
- `backend/apps/training/`、`backend/apps/people/models.py`、`backend/tests/test_people_models.py`、`backend/tests/test_people_policies.py`

## 允许修改范围

- `backend/apps/training/models.py`
- `backend/apps/training/rules.py`
- `backend/apps/training/policies.py`
- `backend/apps/training/selectors.py`
- `backend/apps/training/migrations/0001_initial.py`
- `backend/tests/test_training_plan_models.py`
- `backend/tests/test_training_plan_policies.py`
- 本任务文件的 `Progress`、`Answer`

不得修改 people 模型、应用命令/查询、API、根路由、其他资源模型、架构或领域文档及总控地图。

## 实现与反例测试接缝

- `TrainingPlan` 属于 `training` app；`member` 使用 `OneToOneField(..., on_delete=PROTECT, related_name='training_plan')`，`content` 必填，保存创建/更新时间，不保存历史版本且不提供删除入口。
- 数据库必须直接拒绝同一会员第二份规划；测试同时覆盖 ORM 正向、唯一约束和会员删除保护，不能只测试表单校验。
- selector 提供按会员读取和按规划 ID 升序立即求值的锁定入口；selector 不开启事务、不吞数据库异常。
- policy/rule 保持纯函数，明确 owner/member 只读、当前 coach 维护所需的状态与归属条件；不得在 policy 中查询 ORM。
- 不创建 `TrainingRecord`、媒体或课程模型，不提前生成它们的迁移。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pytest backend\tests\test_training_plan_models.py backend\tests\test_training_plan_policies.py -q
docker compose up -d postgres
docker compose exec -T postgres pg_isready -U newyoga -d newyoga
$env:DJANGO_DATABASE_URL='postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga'
.\.venv\Scripts\python.exe -m pytest backend\tests\test_training_plan_models.py backend\tests\test_training_plan_policies.py -q
```

PostgreSQL 命令只允许 pytest 创建和销毁隔离测试库，不得把测试迁移误跑到本地开发数据库。

## Answer

### 结果摘要

已完成训练规划持久化基础，只实现 `training.TrainingPlan`、首迁移、局部纯规则/权限和锁定 selector。模型以 `OneToOneField` 保存每名会员零或一份当前规划，会员关系使用 `PROTECT`，规划内容为必填 `TextField`，并保存创建/更新时间。没有实现应用命令、应用查询、HTTP API、课程、训练记录或媒体。

### 改动文件

- `backend/apps/training/models.py`：新增唯一持久化事实 `TrainingPlan`。
- `backend/apps/training/rules.py`：新增无 ORM 的规划内容非空白纯规则。
- `backend/apps/training/policies.py`：新增规划查看和当前教练维护的纯权限判断。
- `backend/apps/training/selectors.py`：新增按会员读取，以及按规划 ID 去重、升序、立即求值的锁定 selector；不自行开启事务或捕获数据库异常。
- `backend/apps/training/migrations/0001_initial.py`：只创建 `TrainingPlan`，依赖 `people.0001_initial`。
- `backend/tests/test_training_plan_models.py`：模型、内容必填、数据库非空/唯一约束、删除保护、时间戳、反向关系和 selector 测试。
- `backend/tests/test_training_plan_policies.py`：owner/member/coach 查看矩阵、当前 coach 维护状态/归属反例和内容规则测试。
- `.scratch/backend-v1/issues/25-training-plan-persistence.md`：任务状态与本交接记录。

未修改 people、application、interfaces、根路由、其他资源模型、架构/领域文档或 `.scratch/backend-v1/map.md`。

### 设计决定

- `member` 使用 `OneToOneField("people.Member", on_delete=PROTECT, related_name="training_plan")`；一对一数据库唯一约束是绕过应用命令时的最终防线。
- `content` 不设置默认值且 `blank=False`；模型校验拒绝空字符串，数据库直接拒绝 `NULL`。仅空白文本由纯规则拒绝，后续任务 26 的命令负责调用该规则和转换稳定错误。
- `can_view_training_plan` 只表达 owner 查看全部、member 查看自己、coach 查看当前会员；`can_maintain_training_plan` 额外要求 coach 角色、账号正常、教练在职、会员正常且仍为当前教练。policy 不查询 ORM。
- 锁定 selector 接收任意 ID 集合，先去重排序，再以 `select_for_update().order_by("id")` 立即求值为 `list`；事务边界和不存在对象的错误转换留给任务 26。
- 依据任务 25 的阶段边界，`training.0001_initial` 只依赖 `people.0001_initial` 并只创建规划表；没有为了旧架构文档中未来的合并迁移描述提前引入 scheduling、训练记录或媒体。后续相关模型必须使用后续迁移。

### TDD 证据

1. 先新增两个测试文件并运行专项测试；收集阶段按预期因 `apps.training.models`、`apps.training.policies` 不存在而失败（2 errors）。
2. 实现最小模型、规则、policy、selector 和迁移后，同一 SQLite 专项测试转绿：`25 passed`。
3. 补充数据库拒绝 `content=NULL` 的反例后，SQLite 和 PostgreSQL 专项测试均为 `26 passed`。
4. 测试使用真实 Django 模型和隔离数据库；没有 mock ORM、锁或约束。

### 验证命令与结果

仓库 `.venv\Scripts\python.exe` 启动器当前指向已经不存在的 `C:\Users\82759\AppData\Local\Programs\Python\Python312\python.exe`。首次原样执行任务 pytest 命令退出 1，输出 `Unable to create process`。该环境文件不在任务允许修改范围，因此未修复或改写 `.venv`。

为完成代码验收，使用 Codex bundled CPython 3.12.13，并通过 `PYTHONPATH=D:\newyoga\.venv\Lib\site-packages` 加载仓库既有 Django 5.2.16、pytest、psycopg 等依赖；未安装或升级依赖。

#### SQLite/结构验证

| 命令 | 结果 |
|---|---|
| bundled Python `backend\manage.py check` | 退出 0；`System check identified no issues` |
| bundled Python `backend\manage.py makemigrations --check --dry-run` | 退出 0；`No changes detected` |
| bundled Python `backend\manage.py sqlmigrate training 0001` | 退出 0；只生成 `training_trainingplan`，`member_id` 为 `UNIQUE` 且外键保护 |
| bundled Python 专项 pytest（SQLite） | 退出 0；`26 passed in 0.18s` |
| bundled Python `-m pytest backend\tests -q`（SQLite） | 退出 0；`262 passed, 9 skipped in 88.46s`；该次全量运行在最后补充 NULL 反例前，新增反例随后已在双数据库专项测试通过 |

#### PostgreSQL 16 隔离验证

| 命令 | 结果 |
|---|---|
| `docker compose up -d postgres` | 退出 0；既有 `newyoga-postgres-1` 正常运行 |
| `docker compose exec -T postgres pg_isready -U newyoga -d newyoga` | 退出 0；`accepting connections` |
| bundled Python 专项 pytest，`DJANGO_DATABASE_URL=postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga` | 退出 0；`26 passed in 0.60s` |
| 只读核验开发库表与临时库 | `to_regclass('public.training_trainingplan')` 为空，`test_%` 数据库数量为 `0` |

PostgreSQL 仅由 pytest 创建、迁移并销毁隔离测试库；没有对本地开发数据库运行 `migrate`。

所有 pytest 成功运行均出现一个非测试失败警告：当前权限不能创建 `D:\newyoga\.pytest_cache`。这不影响测试数据库、断言或退出码。

### 测试层级

- 纯规则和 policy：无数据库单元测试，覆盖允许和拒绝矩阵。
- selector/ORM：SQLite 与 PostgreSQL 真实数据库测试，覆盖读取、去重、升序和立即求值。
- 模型/迁移/约束：SQLite 与 PostgreSQL 数据库约束测试，覆盖正向、一对一唯一、`NULL` 内容和 `PROTECT`。
- application、API、并发错误转换：本任务未创建对应边界，不适用；真实并发创建及稳定业务错误属于任务 26/28。

### 遗留问题

- 仓库 `.venv` 的基础解释器路径失效，导致任务中原样的 `\.venv\Scripts\python.exe` 验收命令无法启动；需由获授权的环境维护任务重建仓库虚拟环境。当前代码已用同一主次版本 CPython 和仓库既有 site-packages 完成双数据库验收。
- `D:\newyoga\.pytest_cache` 当前不可写，只产生缓存警告，不影响测试结果。
- 并发创建规划的唯一冲突转换、事务锁序、锁后当前教练重校验、角色查询和 HTTP 契约均按范围留给任务 26—28。
- 本任务没有创建规划删除入口或历史版本，也没有提前创建训练记录、媒体或课程模型。

### 独立审查返工（窗口 2，2026-08-10）

已仅针对 Comments 指出的数据库反例假阳性风险修复 `backend/tests/test_training_plan_models.py`，未修改模型、迁移、policy、selector 或任何任务 26 内容。

- UNIQUE 反例先通过 `connection.introspection.get_constraints()` 证明 `member_id` 恰有一个单列唯一约束，再执行第二份规划写入。PostgreSQL 必须同时命中 SQLSTATE `23505`、目标表和 introspection 得到的约束名；SQLite 必须精确匹配 `UNIQUE constraint failed: training_trainingplan.member_id`。
- NOT NULL 反例先通过 `get_table_description()` 证明 `content.null_ok is False`，再执行 `content=None` 写入。PostgreSQL 必须同时命中 SQLSTATE `23502`、目标表和 `content` 列；SQLite 必须精确匹配 `NOT NULL constraint failed: training_trainingplan.content`。
- 测试只捕获 Django `IntegrityError`；其他异常不会被捕获。即使异常类型正确，数据库 vendor、SQLSTATE、表、约束或列任一不符也会断言失败，因此未知完整性错误不能制造通过结果。

返工后验证：

| 数据库 | 命令 | 结果 |
|---|---|---|
| SQLite | bundled CPython 3.12 + 仓库 `.venv` site-packages，两个任务专项测试 | 退出 0；`26 passed in 0.19s` |
| PostgreSQL 16 | `docker compose exec -T postgres pg_isready -U newyoga -d newyoga` | 退出 0；`accepting connections` |
| PostgreSQL 16 | 同一 bundled Python，设置任务指定 `DJANGO_DATABASE_URL`，两个任务专项测试 | 退出 0；`26 passed in 0.60s` |

本窗口再次原样调用 `.\.venv\Scripts\python.exe` 仍得到 `Unable to create process`，与审查窗口已可运行的环境观察不同；为避免越过任务允许范围，没有修改 `.venv`。两次成功专项仍使用 CPython 3.12.13 加载仓库现有 Django 5.2.16/pytest/psycopg site-packages。唯一剩余输出是既有 `.pytest_cache` 不可写警告，不影响退出码或断言。

## Comments

### 独立审查（窗口 3，2026-08-10）

结论：**暂不通过**，需修复下列测试接缝问题后复审。模型、迁移、selector 和纯 policy/rule 的实际边界未发现其他阻塞问题；未修改总控地图，也未审查或实现任务 26。

#### [P1] 数据库反例未断言约束身份

`backend/tests/test_training_plan_models.py` 第 42 行和第 50 行均只使用 `pytest.raises(IntegrityError)`。其中第二份规划测试没有证明错误来自 `member_id` 的一对一唯一约束，NULL 内容测试也没有核对字段的 NOT NULL 约束。必读的 `docs/architecture/testing-and-environments.md` 第 62 行明确要求数据库约束测试“必须断言约束身份或转换后的稳定应用错误，不能只接受任意 IntegrityError”。当前任务尚无应用错误转换接缝，因此应通过跨数据库 schema introspection 等方式断言 `member_id` 的唯一约束及 `content` 的非空约束，再保留真实非法写入反例；否则任何无关 `IntegrityError` 都可能造成假阳性。

#### 独立复跑

- 仓库 `.venv` 当前已可正常启动：Python 3.12.10；任务 Answer 中“基础解释器路径失效”的环境遗留现已不再复现。
- SQLite 原样执行 `check`、`makemigrations --check --dry-run` 和两个专项测试文件：退出码均为 0，`26 passed in 0.18s`。
- PostgreSQL 容器 `pg_isready`：退出码 0，`accepting connections`。
- PostgreSQL 隔离测试库运行两个专项测试文件：退出码 0，`26 passed in 0.57s`。
- 复跑未对 SQLite 或 PostgreSQL 本地开发数据库执行 `migrate`。

### 返工回复（窗口 2，2026-08-10）

已修复上述唯一 P1：两个数据库非法写入反例现已通过 schema introspection 和数据库原生异常身份双重证明命中预期约束/列；SQLite、PostgreSQL 专项分别 `26 passed`。未知异常不会被吞。请重新审查 `backend/tests/test_training_plan_models.py`。未修改总控地图，未开始任务 26。

### 独立复审签字（窗口 3，2026-08-10）

结论：**返修通过，任务 25 独立审查通过。**

- UNIQUE 反例先通过 introspection 唯一定位 `member_id` 的单列唯一约束；PostgreSQL 精确断言 SQLSTATE `23505`、目标表和约束名，SQLite 精确断言目标表/列的 UNIQUE 原生错误。
- NOT NULL 反例先通过 introspection 断言 `content.null_ok is False`；PostgreSQL 精确断言 SQLSTATE `23502`、目标表和列名，SQLite 精确断言目标表/列的 NOT NULL 原生错误。
- 未知 `IntegrityError` 已不能使两个反例误通过；返修只影响测试接缝，模型和迁移保持一致。
- SQLite 原样复跑 `check`、`makemigrations --check --dry-run` 和专项测试：退出码均为 0，`26 passed in 0.18s`。
- PostgreSQL 16 `pg_isready` 成功，隔离测试库专项复跑退出码 0，`26 passed in 0.60s`。
- 未发现返修引入的回归；未对本地开发数据库运行 `migrate`，未修改总控地图，未审查或实现任务 26。
