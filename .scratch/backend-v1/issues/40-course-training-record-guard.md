# 40 课程与训练记录真实守卫联动

Status: ready-for-agent
Progress: resolved
Type: integration
Blocked by: 39

## 目标

用真实 TrainingRecord selector 替换课程修改/取消的 fail-closed 模型探测，使“已有记录不可修改/取消”和记录创建互斥落到同一课程锁；不修改训练命令或 API。

## 必读上下文

- `.scratch/backend-v1/issues/36-plan-training-records-media.md`
- `.scratch/backend-v1/issues/32-course-commands-queries.md`
- `.scratch/backend-v1/issues/39-training-record-commands-queries.md`
- `docs/architecture/backend-boundaries.md` 中跨 app 协调边界
- `docs/architecture/transactions-concurrency.md` 中课程取消/修改与记录创建
- `docs/domain/业务规则.md` 中课程状态、训练记录和固定锁序
- `backend/application/commands/scheduling.py`、`backend/apps/training/selectors.py`、相关课程命令测试

## 允许修改范围

- `backend/application/commands/scheduling.py`
- `backend/tests/test_course_commands.py`
- `backend/tests/test_course_training_record_guard.py`
- 本任务文件的 `Progress`、`Answer`、`Comments`

不得修改 training 命令/查询/模型/selector、其他课程文件、API、根路由、领域/架构文档或总控地图。

## 实现与反例测试接缝

- 删除 `apps.get_model`/`training_record_check_unavailable` 过渡探测；课程锁取得后通过 training 所属 selector 检查该课程真实记录事实。
- 保持既有账号 → 课程 → 教练/会员/场馆锁序，不为只读存在性检查逆序补锁记录；课程行同时是取消/修改与记录创建的互斥锚点。
- scheduled、待开始但已有记录（包括绕过命令制造的记录）必须稳定 `course_not_editable`，不得泄漏模型或 selector 细节；无记录路径保持原课程行为。
- 反例证明有记录时 update/cancel 均拒绝且课程、记录不变；无记录可更新/取消；训练模型安装后不再所有修改/取消都 fail closed。
- 真 PostgreSQL 创建记录分别与修改、取消课程的两类竞争由任务 43 用独立连接签字；本任务不得用 mock 锁调用次数冒充并发证据。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe -m pytest backend\tests\test_course_commands.py backend\tests\test_course_training_record_guard.py -q
docker compose up -d postgres
docker compose exec -T postgres pg_isready -U newyoga -d newyoga
$env:DJANGO_DATABASE_URL='postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga'
.\.venv\Scripts\python.exe -m pytest backend\tests\test_course_commands.py backend\tests\test_course_training_record_guard.py -q
```

## Answer

### 结果摘要

- 删除 `application.commands.scheduling` 中基于 `apps.get_model()` 的 fail-closed 过渡探测及 `training_record_check_unavailable` 错误。
- scheduling 命令现在调用 training 事实所属 selector `has_training_record(course_id=...)`；若真实记录存在，统一沿用课程既有 `course_not_editable`，不泄露模型、selector 或内部状态。
- `update_course` 与 `cancel_course` 的事务入口、所有权及既有账号 → 课程 → coach/member/venue 固定锁序保持不变。记录检查发生在真实课程行锁取得后；只读取记录存在性，不逆序补锁 TrainingRecord 行。
- 课程行继续同时作为“课程可变”与“记录不存在”的串行锚点，与任务 39 的 `create_training_record` 使用同一 Course 行；真实 PostgreSQL create-record vs update/cancel 阻塞和合法终态仍严格留给任务 43。

### 业务反例与回滚

- 通过 ORM 绕过训练命令，为 scheduled、待开始课程创建真实 TrainingRecord；公开 update/cancel 均稳定返回 `course_not_editable`。
- update 失败后 coach/member/venue、起止时间、安排状态和全部取消字段保持不变；cancel 失败后同样不写取消原因、取消人或取消时间。关联 TrainingRecord 的 course、内容和 `updated_at` 也完全不变。
- 无记录课程恢复既有行为：未来 scheduled 课程可以按原规则修改；另一未来 scheduled 课程可以正常取消并保存既有取消事实。训练模型安装后不再让所有 update/cancel fail closed。
- 真实 selector 接缝测试包装并调用真正的 `locked_courses` 与 `has_training_record`，确认二者均在公开命令事务内，且记录事实检查严格发生在目标课程锁返回之后。该测试没有 mock 行锁、伪造 selector 返回或声称 PostgreSQL 并发正确性。

### TDD 证据

预先确认 seam 为公开 `update_course` / `cancel_course` 与真实数据库终态。

1. 红灯：先加入“真实记录阻止未来 scheduled 课程修改/取消”两条测试；旧实现均返回 `training_record_check_unavailable`，与期望 `course_not_editable` 精确不符，`2 failed`。
2. 绿灯：最小移除动态模型探测，改用 `has_training_record(course_id=...)` 后两条变为 `2 passed`。
3. 加入无记录 update/cancel 正常路径、事务内课程锁后真实 selector 接缝；与完整既有课程命令回归合计 `43 passed`。
4. SQLite/PostgreSQL 正式复跑同一 43 条课程测试均通过。

### 修改文件

- `backend/application/commands/scheduling.py`
- `backend/tests/test_course_training_record_guard.py`
- 本任务文件的 `Progress`、`Answer` 与 `Comments`

没有修改 `backend/tests/test_course_commands.py`；它仅作为既有课程回归执行。未修改 training 命令/查询/模型/selector、其他课程文件、API、根路由、领域/架构文档或总控地图。

### 精确验证命令与结果

仓库 `.venv\Scripts\python.exe` 仍指向不存在的原 Python 3.12 路径；未越权重建环境。本次继续使用 bundled CPython 3.12，并以 `PYTHONPATH=D:\newyoga\.venv\Lib\site-packages` 加载仓库依赖：

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
$env:PYTHONPATH='D:\newyoga\.venv\Lib\site-packages'
$python='C:\Users\82759\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
& $python backend\manage.py check
& $python -m pytest backend\tests\test_course_commands.py backend\tests\test_course_training_record_guard.py -q
```

结果：`System check identified no issues (0 silenced)`；SQLite `43 passed in 1.98s`。

```powershell
docker compose up -d postgres
docker compose exec -T postgres pg_isready -U newyoga -d newyoga
$env:DJANGO_DATABASE_URL='postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga'
& $python backend\manage.py check
& $python -m pytest backend\tests\test_course_commands.py backend\tests\test_course_training_record_guard.py -q
```

结果：PostgreSQL 16 `accepting connections`；`check` 无问题；PostgreSQL `43 passed in 3.69s`。两库仅有既有 `.pytest_cache` 无写权限 warning，不影响断言或退出码；pytest 使用隔离测试库，未对开发库执行 migrate。

### 设计决定与遗留问题

- scheduling 保持课程修改/取消的唯一事务协调所有者；它只依赖 training 所属只读 selector，不直接导入 TrainingRecord 模型或反向调用训练公开命令。
- 记录存在性不锁 TrainingRecord：不存在的记录无法加锁，且 update/cancel/create-record 都先锁同一 Course 行，因此课程锁已提供正确串行锚点并保持全局类型顺序。
- 无实现遗留。真实 PostgreSQL 的创建记录 vs 修改、创建记录 vs 取消两类竞争证据按任务范围留给任务 43；本任务普通 PostgreSQL 服务测试不冒充该签字。

## Comments

### 执行窗口交接（窗口 2，2026-08-11）

任务 40 已按 TDD 完成并设为 resolved。请独立审查重点核对：动态 `apps.get_model` 和 `training_record_check_unavailable` 已完全移除；两个课程写命令只在课程锁后调用真实 `has_training_record`；有记录统一 `course_not_editable` 且课程/记录无部分变化；无记录继续保持既有 update/cancel 行为；未锁 TrainingRecord、未逆序、未用普通测试冒充任务 43 的 PostgreSQL 竞争签字。SQLite/PostgreSQL 的课程专项加完整既有课程命令回归均为 `43 passed`。
### 独立审查最终签字（窗口 1，2026-08-11）

**结论：通过。** Standards 与 Spec 两轴均未发现阻断项或剩余最小反例。

- `application.commands.scheduling` 已无 `apps.get_model`、`training_record_check_unavailable` 或“TrainingRecord 模型一出现便全部 fail-closed”的动态探测；它只依赖 training 事实所属的只读 `has_training_record` selector，未反向让 training 持有或调用课程命令。
- `update_course`、`cancel_course` 均在真实 `locked_courses` 返回目标课程后检查记录存在性。有记录时统一稳定返回 `course_not_editable`，课程关系、时间、状态、全部取消字段及关联记录内容/时间戳均不产生部分变化；无记录时原有修改、取消规则与成功终态保持不变。
- 固定锁序未被破坏：update 保持账号 → 课程 → coach/member/venue，cancel 保持账号 → 课程；记录事实只读、不锁 TrainingRecord、不逆序补锁。Course 行继续作为课程修改/取消与记录创建的共同串行锚点。
- 接缝测试始终调用真实 `locked_courses` 与真实 `has_training_record`，只证明二者位于同一事务且顺序为课程锁定后检查；未用 mock 行锁或普通服务测试冒充 PostgreSQL 并发签字。真实 create-record vs update/cancel 竞争仍明确留给任务43。
- 未修改 training 命令、查询、模型、迁移或 selector，也未出现 API、根路由或其他范围扩张。

独立验证使用 bundled CPython 3.12 与仓库 `.venv` site-packages，运行 `backend/tests/test_course_commands.py backend/tests/test_course_training_record_guard.py`：SQLite `43 passed in 2.06s`；PostgreSQL 16 `43 passed in 5.41s`；两次退出码均为 0，仅有既有 `.pytest_cache` 无写权限 warning。审查仅修改本 Comments，未修改实现、测试或总控地图。
