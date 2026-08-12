# 39 训练记录命令与查询

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 38

## 目标

实现训练记录创建/修改的唯一公开事务命令与按角色查询 DTO；不实现媒体写命令、课程守卫替换、文件 I/O 或 HTTP API。

## 必读上下文

- `.scratch/backend-v1/issues/36-plan-training-records-media.md`
- `.scratch/backend-v1/issues/38-training-record-rules-selectors.md`
- `.scratch/backend-v1/issues/32-course-commands-queries.md`
- `docs/architecture/backend-boundaries.md` 中 training 命令所有权
- `docs/architecture/api-auth-permissions.md` 中记录 scope、写权限和隐藏顺序
- `docs/architecture/transactions-concurrency.md` 中创建/修改记录事务
- `docs/domain/权限矩阵.md`、`docs/domain/业务规则.md` 中训练记录
- `backend/application/commands/training.py`、`queries/training.py` 及所调用 selector/policy

## 允许修改范围

- `backend/application/commands/training.py`
- `backend/application/queries/training.py`
- `backend/tests/test_training_record_commands.py`
- `backend/tests/test_training_record_queries.py`
- 本任务文件的 `Progress`、`Answer`、`Comments`

不得修改模型/迁移、API、课程命令、媒体端口/命令、其他 application 文件、根路由、领域/架构文档或总控地图。

## 实现与反例测试接缝

- `create_training_record` 和 `update_training_record` 各自只有一个最外层 `transaction.atomic()`；不互调公开命令。
- 固定锁序：账号 → 课程 → 课程教练 → 训练记录；创建时记录不存在，课程行是同课双创建的串行锚点。时钟在必要锁后采样且必须 aware。
- 锁后重校验账号正常、coach 角色与绑定、操作者确为课程教练、教练在职、课程未取消；创建还要求 `now >= starts_at` 且记录仍不存在。修改不设结束期限。
- 冻结并直接测试并发验收所需稳定 code：未到开始时间为 `course_not_started`，课程已取消为 `course_cancelled`，账号不可用/非课程教练为 `permission_denied`，教练档案停用为 `profile_inactive`，已有记录为 `training_record_already_exists`。不得让任务 43接受同类任意 ApplicationError。
- 内容输入严格字段、trim 后整体验证，PATCH 只更新出现字段；任意失败无部分写。
- 一对一唯一冲突只精确转换为稳定 `training_record_already_exists`；SQLite 复合/其他唯一错误和 PostgreSQL 其他 constraint 必须原样传播并回滚。
- 查询统一构造记录 scope，返回显式 DTO（含课程关系事实和有序媒体元数据但不重复持久化）；owner 全量，coach/member 自己课程，停用档案仅 finished/cancelled 历史，范围外详情 404。
- 反例覆盖 future 精确边界、cancelled、finished 可改、原课程教练仍可改历史、非课程 coach、owner-only、owner+coach 自己/他人课程、账号/档案在等待锁后停用、未知 IntegrityError 与回滚。
- PostgreSQL 同课双创建和与取消竞争留给任务 43 真并发签字；本任务用普通双数据库服务测试验证命令终态与错误转换。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe -m pytest backend\tests\test_training_record_commands.py backend\tests\test_training_record_queries.py -q
docker compose up -d postgres
docker compose exec -T postgres pg_isready -U newyoga -d newyoga
$env:DJANGO_DATABASE_URL='postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga'
.\.venv\Scripts\python.exe -m pytest backend\tests\test_training_record_commands.py backend\tests\test_training_record_queries.py -q
```

## Answer

### 结果摘要

已在现有 training application 边界新增四个唯一公开接口：

- `create_training_record`：创建一课一档记录。
- `update_training_record`：PATCH 语义修改记录，只更新调用方实际提供的字段。
- `list_training_records`：按统一角色 scope 返回显式只读 DTO。
- `get_training_record`：按同一 scope 返回详情，范围外统一 `resource_not_found`。

没有实现媒体写命令、课程守卫替换、文件端口、HTTP API 或删除记录入口。

### 命令、事务与错误契约

- 两个公开写命令各自拥有一个最外层 `@transaction.atomic`，互不调用；创建只在捕获数据库唯一冲突的最窄区域使用内部 savepoint，使预期异常可安全转换且未知异常可让外层整体回滚。
- 创建锁序为账号 → 课程 → 课程教练，随后在真实锁后采样 aware 时钟；课程行是“记录尚不存在”的串行锚点。修改先锁账号，再用只读 snapshot 定位课程，随后按账号 → 课程 → 课程教练 → TrainingRecord 锁定，并锁后确认记录仍属于该课程。
- 锁后重新校验：账号正常且具有 coach 角色、该账号仍绑定课程 Coach、操作者确为课程教练、教练档案在职、课程未取消。创建额外校验 `now >= starts_at` 和记录仍不存在；开始点精确允许，已结束记录仍可持续修改，会员改派不改变历史 Course.coach 的维护权。
- 稳定错误冻结为：未来课程 `course_not_started`、取消课程 `course_cancelled`、账号停用/owner-only/member/其他 coach/owner+coach 他人课程 `permission_denied`、教练停用 `profile_inactive`、已有记录或真实同课唯一冲突 `training_record_already_exists`。
- 内容严格限于五个显式关键字参数；所有出现值必须为字符串并 trim。创建整体验证三项教学内容至少一项非空；PATCH 合并数据库当前值后整体验证，只保存出现字段。空 PATCH、非字符串或合并后教学内容全空均为 `invalid_training_record_content`，失败不产生部分写。naive clock 为 `invalid_training_record_time`。
- 一对一冲突只转换真实目标：SQLite 错误文本必须完全等于 `UNIQUE constraint failed: training_trainingrecord.course_id`；PostgreSQL 必须同时满足 SQLSTATE `23505`、目标表和 `training_trainingrecord_course_id_key`。SQLite 复合唯一文本和 PostgreSQL 同表其他 constraint 的 `23505` 均原样传播；普通未知 `IntegrityError` 也原样传播并回滚。

### 查询与 DTO

- 查询身份统一要求账号存在且正常，并解析角色、Coach/Member 档案；随后只调用任务 38 的 `training_records_for_scope` / `training_record_for_scope`，没有复制 owner/coach/member/停用历史授权条件。
- owner 查看全部；active coach/member 只看自己 Course；owner+coach 读取按角色并集可看全部，但写入仍必须完整通过课程 coach 分支。停用 coach/member 只保留 finished/cancelled 历史；账号停用直接 `permission_denied`。原课程教练的历史关系来自 Course，不依赖当前会员归属。
- `TrainingRecordView` 显式返回记录 ID、Course 的 coach/member/venue/起止时间/安排状态/基于调用方显式 aware `now` 的显示状态、五项内容、时间戳及媒体元数据 tuple；没有重复持久化课程事实。
- `TrainingRecordMediaView` 只含媒体基线元数据；每份记录按 `sort_order, uploaded_at, id` 读取，重复排序仍稳定。查询不提供媒体写入或文件行为。
- 列表与详情共用 scope，越权详情和不存在详情统一 404，不泄露他人记录。

### TDD 证据

预先确认 seam 为四个公开 application 接口；测试通过公开返回对象/DTO和稳定 ApplicationError 观察行为，真实数据库负责事务、约束与回滚。

1. 创建切片先红灯：测试收集时报 `ImportError: cannot import name 'create_training_record'`。最小实现后开始边界和 trim 用例转为 `1 passed`。
2. 逐项加入未来、取消、角色组合、账号/教练停用、已有记录、历史原教练 PATCH、失败回滚，命令专项与查询初版合计 `16 passed`。
3. 加入真实同课唯一冲突转换、未知 IntegrityError、固定锁序/锁后时钟、锁后账号/教练停用、naive 时钟和 query scope/DTO/媒体顺序反例后为 `23 passed`。
4. 静态复核后把修改命令的账号锁提前到 snapshot 之前，关闭无效操作者观察记录存在性的错误顺序；补 owner+coach 本人写、取消 PATCH 回滚、停用档案 cancelled 历史后为 `24 passed`。
5. 最后补 SQLite 复合唯一与 PostgreSQL 同表其他 unique constraint 的精确不误转反例；双数据库最终均为 `25 passed`。

测试中的 selector 包装器始终调用真实 selector，仅记录公开命令可观察到的锁类型顺序或在返回锁后对象中注入状态变化，以冻结任务要求的锁后重校验；未伪造 ORM 返回、未跳过真实保存或把普通 SQLite 测试声称为并发签字。真实 PostgreSQL 同课双创建及 create-record vs update/cancel 竞争仍按任务边界留给任务 43。

### 修改文件

- `backend/application/commands/training.py`
- `backend/application/queries/training.py`
- `backend/tests/test_training_record_commands.py`
- `backend/tests/test_training_record_queries.py`
- 本任务文件的 `Progress` 与 `Answer`

未修改模型/迁移、API、课程命令、媒体端口/命令、其他 application 文件、根路由、领域/架构文档或总控地图。

### 精确验证命令与结果

仓库 `.venv\Scripts\python.exe` 仍指向不存在的原 Python 3.12 路径。未越权重建环境；继续使用 Codex bundled CPython 3.12，并通过 `PYTHONPATH=D:\newyoga\.venv\Lib\site-packages` 加载仓库依赖：

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
$env:PYTHONPATH='D:\newyoga\.venv\Lib\site-packages'
$python='C:\Users\82759\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
& $python backend\manage.py check
& $python -m pytest backend\tests\test_training_record_commands.py backend\tests\test_training_record_queries.py -q
```

结果：`System check identified no issues (0 silenced)`；最终专项 `25 passed in 10.70s`。修改共享 training command/query 后另跑既有训练规划必要回归与当时任务专项：`41 passed in 10.15s`。

```powershell
docker compose up -d postgres
docker compose exec -T postgres pg_isready -U newyoga -d newyoga
$env:DJANGO_DATABASE_URL='postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga'
& $python backend\manage.py check
& $python -m pytest backend\tests\test_training_record_commands.py backend\tests\test_training_record_queries.py -q
```

结果：PostgreSQL 16 `accepting connections`；`check` 无问题；最终专项 `25 passed in 12.48s`。两库仅有既有 `.pytest_cache` 无写权限 warning，不影响断言或退出码。pytest 使用并销毁隔离测试库，没有对开发库执行 migrate。

### 设计决定与遗留问题

- DTO 的显示状态只由调用方显式 aware `now` 推导，避免读取路径隐式采样造成列表/详情边界不一致。
- 写权限只认历史 Course.coach 与其当前绑定账号，不使用 Member.current_coach；因此会员改派后原课程教练仍能维护历史记录，owner/owner+coach 不获得代填权。
- 预读 record→course 只用于决定后续锁定目标，不作为授权或保存依据；账号先锁，课程/coach/record 均在锁后重校验。
- 遗留仅为仓库 `.venv` 启动器基础 Python 路径失效；本任务实现和双数据库验收已用等价 Python 3.12 + 仓库 site-packages 完成。媒体写入、课程守卫与真实竞争按依赖留给任务 40、41、43。

## Comments

### 执行窗口交接（窗口 2，2026-08-11）

任务 39 已按 TDD 完成并设为 resolved。请独立审查重点核对：两个公开命令的唯一最外层事务、账号→课程→coach→record 锁序与 snapshot 非授权边界；锁后状态/绑定/课程状态重校验；目标一对一约束的精确转换及复合/其他唯一和未知 IntegrityError 原样传播；owner+coach 写权限不借 owner 分支；停用档案历史 scope、范围外 404、显式 now DTO 和媒体稳定次序。最终 SQLite/PostgreSQL 专项均为 `25 passed`，完整命令与环境说明见 Answer。
### 独立审查最终签字（窗口 1，2026-08-11）

**结论：通过。** Standards 与 Spec 两轴均未发现阻断项或剩余最小反例。

- 两个训练记录公开写命令各自只有一个最外层 `transaction.atomic`，互不调用；创建按账号 → 课程 → 课程教练锁定，修改先锁账号、只读定位课程，再按课程 → 课程教练 → TrainingRecord 锁定，并在锁后确认记录仍属于该课程。状态、绑定、角色、取消状态及创建时间边界均基于锁后事实重校验。
- 无效/停用账号在读取记录 snapshot 前即稳定拒绝；列表与详情复用同一 scope，范围外详情与不存在详情统一 `resource_not_found`。owner+coach 读取按角色并集，但写入仍必须完整通过本人为历史 `Course.coach` 的 coach 分支；会员后续改派不撤销原课程教练对历史记录的维护权。
- PATCH 只收集实际出现字段，与锁后当前五项内容合并后统一 trim 和“至少一项教学内容”校验，只保存出现字段；空 PATCH、类型错误、合并后非法及课程取消等失败均无部分写。
- 同课唯一冲突转换精确：SQLite 只接受完整单列 `course_id` 唯一错误文本；PostgreSQL 同时校验 SQLSTATE、目标表和目标 constraint。复合唯一、同表其他唯一及未知 `IntegrityError` 原样传播，savepoint/外层事务保证回滚。
- DTO 只派生课程关系事实；列表/详情 scope 一致，媒体严格按 `sort_order, uploaded_at, id` 稳定排序。未发现任务 40 的课程守卫、任务 41 的媒体写/存储端口、任务 42 的 HTTP API 或其他越界实现。

独立验证使用 bundled CPython 3.12 与仓库 `.venv` site-packages：SQLite 与 PostgreSQL 均运行任务39专项及共享 training plan 命令/查询回归。SQLite：`43 passed in 10.81s`；PostgreSQL 16：`43 passed in 11.99s`；两次退出码均为 0，仅有既有 `.pytest_cache` 无写权限 warning。审查仅修改本 Comments，未修改实现、测试或总控地图。
