# 30 课程持久化事实

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 29

## 目标

在 `scheduling` app 中建立唯一的课程持久化事实、首个迁移和数据库约束；不实现规则 selector、应用命令、查询或 HTTP API。

## 必读上下文

- `.scratch/backend-v1/issues/29-plan-scheduling.md`
- `docs/architecture/backend-boundaries.md` 中 scheduling 事实归属
- `docs/architecture/data-model.md` 中 `scheduling.Course`、约束、索引和迁移顺序
- `docs/architecture/testing-and-environments.md` 中模型/约束双数据库测试要求
- `docs/domain/文档对象.md` 中课程关系
- `docs/domain/数据字典.md` 中课程字段
- `docs/domain/业务规则.md` 中排课、课程状态和历史保留规则
- `backend/apps/scheduling/`、`backend/apps/people/models.py`、`backend/apps/venues/models.py`、`backend/apps/training/migrations/0001_initial.py`

## 允许修改范围

- `backend/apps/scheduling/models.py`
- `backend/apps/scheduling/migrations/0001_initial.py`
- `backend/tests/test_course_models.py`
- 本任务文件的 `Progress`、`Answer`、`Comments`

不得修改 application、API、其他 app 模型/迁移、根路由、架构/领域文档或总控地图。

## 实现与反例测试接缝

- `Course` 是课程、教练、会员、场馆关系和时间安排的唯一事实；不得创建占用表、场馆使用表或重复历史表。
- 按设计实现 `coach/member/venue` 的 `PROTECT` 外键、aware `starts_at/ends_at`、`scheduled/cancelled` 安排状态、取消时间/操作者/原因、创建/更新时间及规定索引。
- 不增加历史补录、导入来源或其他业务标记；首版只保存业务基线列出的普通课程事实。
- 数据库直接约束开始早于结束、合法状态以及 scheduled/cancelled 取消字段组合；反例必须精确证明命中的约束身份，不能接受任意 `IntegrityError`。
- 证明全部历史外键受 `PROTECT` 保护，取消课程仍保留原始关联；不实现删除或恢复。
- 迁移依赖现有 accounts/people/venues 迁移，只创建 Course，不提前创建 TrainingRecord、媒体或任何其他资源。
- SQLite 与 PostgreSQL 均验证模型、迁移和约束；PostgreSQL 只允许 pytest 管理隔离测试库，不得迁移本地开发库。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pytest backend\tests\test_course_models.py -q
docker compose up -d postgres
docker compose exec -T postgres pg_isready -U newyoga -d newyoga
$env:DJANGO_DATABASE_URL='postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga'
.\.venv\Scripts\python.exe -m pytest backend\tests\test_course_models.py -q
```

## Answer

### 结果

- 在 `apps.scheduling` 中建立唯一持久化模型 `Course`；字段严格限于教练、会员、场馆、带时区起止时间、`scheduled/cancelled` 安排状态、取消事实和通用时间戳，没有历史补录、导入来源、占用/使用表或其他业务标记。
- 新增 `scheduling.0001_initial`，依赖自定义用户、`people.0001_initial`、`venues.0001_initial`，且迁移只创建 `Course`；未创建训练记录、媒体或其他资源。
- 教练、会员、场馆和取消人全部使用 `PROTECT`。合法取消课程测试将 `Member.current_coach` 与课程教练关系隔离，逐字段确认 `on_delete is PROTECT`，并在四次实际删除中精确断言 `ProtectedError.protected_objects == {course}`；保护证据均直接来自 `Course`，不存在其他关系提前拦截的假阳性。
- 数据库建立并验证三个命名检查约束：`scheduling_course_time_order`、`scheduling_course_status_valid`、`scheduling_course_cancel_fields`；建立设计指定的四个命名索引。
- 非法状态在 PostgreSQL 初次复验时暴露出会同时违反状态与取消组合约束。已将取消组合约束写成只约束两个已知状态的蕴含式，由独立状态约束唯一拒绝未知状态；两项约束合取后的合法数据集合不变，SQLite/PostgreSQL 现在均能精确断言预期约束名。

### TDD 与验证

1. 红灯：先新增模型约束测试，执行 `pytest backend/tests/test_course_models.py -q`，因 `apps.scheduling.models` 不存在而收集失败。
2. 绿灯：最小实现模型和首迁移后，SQLite 专项 `10 passed`。
3. 正式 SQLite 验收：
   - 清除 `DJANGO_DATABASE_URL` 后 `backend/manage.py check`：`System check identified no issues (0 silenced)`。
   - `backend/manage.py makemigrations --check --dry-run`：`No changes detected`。
   - 初次验收 `python -m pytest backend/tests/test_course_models.py -q`：`10 passed in 0.19s`；独立审查返修后复跑：`10 passed in 0.28s`。
4. PostgreSQL：
   - `docker compose up -d postgres`：容器运行。
   - `docker compose exec -T postgres pg_isready -U newyoga -d newyoga`：`accepting connections`。
   - 使用任务指定 PostgreSQL URL 执行同一专项：初次 `10 passed in 0.68s`；独立审查返修后复跑 `10 passed in 0.91s`。
   - 只读核验开发库 `to_regclass('public.scheduling_course') IS NULL` 为真，证明未迁移开发库；`pg_database WHERE datname LIKE 'test_%'` 计数为 `0`，pytest 隔离测试库已清理。

测试层级为双数据库模型/迁移/数据库约束测试；本任务不包含纯规则、应用命令、HTTP 或并发事务，因此对应层级不适用。

### 修改文件

- `backend/apps/scheduling/models.py`
- `backend/apps/scheduling/migrations/0001_initial.py`
- `backend/tests/test_course_models.py`
- 本任务文件的 `Progress` 与 `Answer`

### 遗留问题

无。规则、selector、应用命令、查询和 HTTP API 均按边界留给任务 31 以后处理。

## Comments

### 独立审查（窗口 3，2026-08-10）

结论：实现静态核对与现有双数据库专项均未发现模型/迁移事实错误，但当前尚不能签字通过，因为“四类历史外键均由 Course 自身 PROTECT”的自动化证明存在一个可复现的身份重叠缺口。

最小反例：`test_cancelled_course_preserves_all_relationships` 创建的 `member.current_coach` 正好等于课程 `coach`。因此删除 `coach` 时，即使把 `Course.coach` 错误改为 `CASCADE`（或其他非 PROTECT 策略），删除仍会先被 `Member.current_coach` 的 `PROTECT` 拒绝，测试继续得到 `ProtectedError`，且课程仍存在。该断言无法识别保护来源，不能单独证明 `Course.coach` 的历史外键策略；其余 member、venue、cancelled_by 删除路径没有同类重叠。

最小返修建议：让用于删除教练的课程会员不再以该教练作为 `current_coach`，或分别断言四个 Course 外键在模型与迁移中的 `on_delete=PROTECT`，并保留隔离的实际删除反例。返修后应在 SQLite/PostgreSQL 复跑同一专项。

其余重点核对结果：

- `scheduling` 只有 `Course` 一个持久化模型，课程关系和时间事实未重复保存；首迁移只创建 Course，没有补录字段、占用表、训练记录或媒体越界。
- `starts_at < ends_at`、合法状态、取消字段组合三个命名检查约束与模型/迁移一致；未知状态通过取消组合约束、仅由 `scheduling_course_status_valid` 拒绝，约束身份没有重叠误报。
- scheduled 要求三项取消字段全空；cancelled 要求时间与操作者必填、原因允许空字符串。实现逻辑正确。建议返修时顺带补齐“cancelled + 空原因合法”和 scheduled 仅带 cancelled_by、cancelled 仅带 cancelled_by 等组合反例，使取消原因可选契约具有直接回归证据。
- 四个设计索引、aware 时间恢复、通用时间戳及模型/迁移字段集合均与设计一致。

实际复跑：

- SQLite：`manage.py check` 通过；`makemigrations --check --dry-run` 为 `No changes detected`；专项 `10 passed in 0.26s`。
- PostgreSQL：`pg_isready` 接受连接；隔离测试库专项 `10 passed in 0.88s`。

未修改业务源码、迁移、测试、总控地图或任务 31。

### 独立审查返修（窗口 2，2026-08-10）

- 已仅修改 `backend/tests/test_course_models.py`：测试夹具不再把课程会员的 `current_coach` 指向待删除课程教练，删除 coach 时不存在 `Member.current_coach` 提前保护。
- 对 `coach`、`member`、`venue`、`cancelled_by` 四个 Course 外键逐项断言模型 `on_delete is PROTECT`；对四个关联对象分别执行真实删除，并精确断言每次 `ProtectedError.protected_objects` 集合仅包含该 `Course`。未知保护源不会被吞掉，原假阳性路径已封闭。
- 未修改正确的 Course 模型或迁移。SQLite 专项复跑 `10 passed in 0.28s`；PostgreSQL pytest 隔离测试库专项复跑 `10 passed in 0.91s`。
- 未开始任务 31，未修改总控地图或其他范围。

### 独立复审签字（窗口 3，2026-08-10）

通过。最新测试已将四类 Course 历史外键的保护证据与其他关系隔离：`Member.current_coach_id is None`，不存在会员当前教练关系提前阻止 coach 删除；`coach`、`member`、`venue`、`cancelled_by` 均逐字段断言 `on_delete is PROTECT`，并分别执行真实删除，四次 `ProtectedError.protected_objects` 都精确等于 `{course}`。原先的保护来源重叠和假阳性路径已关闭，未发现新反例。

独立复跑结果：SQLite 专项 `10 passed in 0.27s`；PostgreSQL 已确认接受连接，pytest 隔离测试库专项 `10 passed in 0.91s`。任务 30 在本次限定复审范围内签字通过。
