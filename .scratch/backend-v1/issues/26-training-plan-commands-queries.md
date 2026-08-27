# 26 训练规划应用命令与角色查询

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 25

## 目标

实现训练规划的单一事务 PUT 命令和 owner、当前 coach、member 视角查询；确保改派、解绑和停用后访问立即按最新 people 事实变化，不创建 HTTP API。

## 必读上下文

- `.scratch/backend-v1/issues/19-people-commands.md`
- `.scratch/backend-v1/issues/25-training-plan-persistence.md`
- `docs/architecture/backend-boundaries.md` 中 training 命令边界
- `docs/architecture/api-auth-permissions.md` 中训练规划作用域、动作权限和错误顺序
- `docs/architecture/transactions-concurrency.md` 中训练规划命令、锁序、锁后重校验和异常转换
- `docs/domain/权限矩阵.md` 中训练规划权限
- `docs/domain/业务规则.md` 中训练规划、当前教练变更、停用和并发规则
- `backend/apps/accounts/selectors.py`
- `backend/apps/people/models.py`、`backend/apps/people/selectors.py`
- `backend/apps/training/`
- `backend/application/errors.py`、`backend/application/commands/people.py`、`backend/application/queries/people.py`
- `backend/tests/test_people_commands.py`、`backend/tests/test_people_queries.py`

## 允许修改范围

- `backend/apps/training/policies.py`
- `backend/apps/training/selectors.py`
- `backend/application/commands/training.py`
- `backend/application/queries/training.py`
- `backend/tests/test_training_plan_commands.py`
- `backend/tests/test_training_plan_queries.py`
- 本任务文件的 `Progress`、`Answer`

不得修改模型/迁移、people 命令、HTTP API、根路由、课程/记录/媒体代码、架构或领域文档及总控地图。

## 实现与反例测试接缝

- 一个公开 PUT 命令表达“尚无则创建、已有则完整更新”；禁止另建无事务的 create/update 路径。命令拥有最外层 `atomic()`。
- 固定锁序为账号 → 当前教练 → 会员 → 已有训练规划。事务前快照只用于确定候选锁；取得锁后必须重校验账号正常、coach 角色、教练在职、会员正常、会员仍归属该教练及规划仍属于会员。
- 创建时以会员行串行“不存在”事实，并保留 `member_id` 唯一约束最终防线；只识别对应唯一约束，将竞争转换为稳定 `training_plan_already_exists`，不能泄露 `IntegrityError`，也不能在已破坏事务中继续查询。
- owner 可查询全部，正常且当前归属 coach 可查询自己当前会员，member 可查询自己的保留规划；停用 coach 不再查看当前规划，停用 member 本人在账号正常时仍可只读查看，owner 始终可读。
- 改派或解绑后旧 coach 的列表和详情立即隐藏为 404 语义；新 coach 立即获得读写分支。owner 角色不得赋予写权限，owner+coach 只能通过真实当前 coach 分支写。
- 测试反例覆盖无当前教练、错误教练、账号/教练/会员停用、锁等待期间归属变化、空或非法 content、回滚无部分写，以及无规划详情。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pytest backend\tests\test_training_plan_commands.py backend\tests\test_training_plan_queries.py -q
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

本任务只签普通事务和权限语义；真实 PostgreSQL 的并发唯一性及改派竞态由任务 28 独占验收。

## Answer

### 结果摘要

已实现训练规划的唯一公开 PUT 命令 `put_training_plan`，以及 `list_training_plans` / `get_training_plan` 角色作用域查询。PUT 在单一最外层事务中表达“尚无则创建、已有则完整替换”，没有创建独立 create/update 命令、HTTP API 或任务 27 内容。

命令按账号 → 当前教练 → 会员 → 已有训练规划取得所属 app 的锁定 selector，并在锁后重校验操作者账号、coach 角色、教练档案状态、会员状态、当前归属和已有规划归属。事务前快照只用于确定候选锁；归属变化返回稳定 `member_assignment_changed`，并发创建命中会员唯一约束时只转换该约束为 `training_plan_already_exists`。

查询返回不可变 `TrainingPlanView`：owner 查看全部；active 当前 coach 只看 active 当前会员；member 查看自己的保留规划，包括停用会员的只读场景；owner+coach 权限取并集。改派或解绑后旧 coach 立即得到不可见的 NotFound 语义，新 coach 立即获得作用域。

### 改动文件

- `backend/application/commands/training.py`：单一事务 PUT、固定锁序、锁后重校验、输入/权限/状态错误和精确唯一约束转换。
- `backend/application/queries/training.py`：训练规划 DTO、owner/coach/member 作用域列表与会员单例详情。
- `backend/tests/test_training_plan_commands.py`：创建/完整替换、角色分支、停用状态、空内容、归属变化、唯一约束转换和回滚反例。
- `backend/tests/test_training_plan_queries.py`：角色并集、改派/解绑联动、停用 coach、停用 member 保留只读、无规划和停用账号反例。
- `.scratch/backend-v1/issues/26-training-plan-commands-queries.md`：状态和交接记录。

未修改 training 模型/迁移、people 命令、HTTP API、根路由、课程/记录/媒体、架构/领域文档或 `.scratch/backend-v1/map.md`。

### 设计决定

- PUT 先读取会员、当前教练和规划快照确定锁集合，再锁账号、当前教练和会员；锁住会员后重新读取规划。若事务开始时无规划、锁后已有规划，返回 `training_plan_already_exists`，不会静默把并发首次创建变成更新。
- 已有规划只在会员锁之后锁定，并验证规划仍属于目标会员；规划不提供删除，因此无需为删除竞态增加新业务入口。
- 创建使用内层 savepoint 捕获 `IntegrityError`，外层事务仍保持可控；SQLite 精确匹配 `training_trainingplan.member_id` 唯一错误，PostgreSQL 同时匹配 SQLSTATE `23505`、目标表和 schema introspection 定位的单列唯一约束名。未知完整性错误继续抛出。
- owner 身份本身不授予写权限；owner+coach 只有在其绑定的 active 教练档案确为会员当前教练时，才能通过 coach 分支 PUT。
- 查询作用域实时连接 people 当前事实，不复制或缓存教练会员分配，因此改派、解绑和停用立即生效。

### TDD 证据

1. 先建立命令与查询公开接缝测试；首次专项收集按预期因 `application.commands.training` / `application.queries.training` 不存在而失败（2 errors）。
2. 实现最小命令和查询后，首轮为 `11 passed, 1 failed`；失败揭示同事务模拟竞争方也会随外层事务回滚，修正为只断言本事务无部分写。
3. 专项转绿为 `12 passed`。
4. 最后通过公开 PUT 和真实数据库唯一约束补强稳定错误转换，专项再次为 `12 passed`；没有 mock ORM 保存或数据库约束。

### 验证命令与结果

任务规定的 `\.venv\Scripts\python.exe` 启动器仍指向缺失的 `C:\Users\82759\AppData\Local\Programs\Python\Python312\python.exe`；原样专项命令退出 1，输出 `Unable to create process`。该环境不在任务允许修改范围，未改写 `.venv`。

成功验收使用 Codex bundled CPython 3.12 和仓库 `.venv\Lib\site-packages` 中的既有依赖，清除 `DJANGO_DATABASE_URL` 后执行：

| 验证 | 结果 |
|---|---|
| `backend\manage.py check` | 退出 0；`System check identified no issues` |
| `backend\manage.py makemigrations --check --dry-run` | 退出 0；`No changes detected` |
| 任务 26 专项 pytest | 退出 0；最终 `12 passed in 0.24s` |
| `python -m pytest backend\tests -q` | 退出 0；`275 passed, 9 skipped in 86.68s` |

全量运行发生在最后一个仅补强唯一约束测试接缝之前；实现代码未在该补强后变化，最终专项已覆盖新增接缝并通过。所有成功 pytest 仅有既有 `.pytest_cache` 无写权限警告，不影响断言或退出码。

### 遗留问题

- 真实 PostgreSQL 独立连接的同会员并发首次 PUT、PUT 与改派/解绑竞态仍按任务边界留给任务 28；本任务未用 SQLite 声称生产并发安全。
- 仓库 `.venv` 启动器路径失效仍需由获授权的环境维护任务处理。
- HTTP serializer、Session/CSRF、游标和路由属于任务 27，本任务未创建。

### 独立审查返工（窗口 1，2026-08-10）

已只修复审查指出的 SQLite 唯一冲突误识别问题。`_training_plan_unique_conflict()` 的 SQLite 分支现要求原生错误文本精确等于 `UNIQUE constraint failed: training_trainingplan.member_id`；包含 `member_id, content` 的复合唯一错误、其他表/列错误以及未知 `IntegrityError` 均不会转换，原异常继续向上抛出并由外层事务回滚。PostgreSQL 的 SQLSTATE `23505`、目标表和 schema introspection 单列约束名精确分支未改动，也没有增加跨 vendor 回退。

新增公开 `put_training_plan` 参数化反例，在数据库写边界分别注入复合唯一和未知 SQLite 原生错误，断言抛出的仍是同一个 Django `IntegrityError` 对象，且数据库没有规划写入。TDD 首轮按预期由复合唯一用例失败（被错误转换为 `ConflictError`），精确相等修复后两类反例均通过。

返工验证（清除 `DJANGO_DATABASE_URL`，bundled CPython 3.12 + 仓库既有 site-packages）：

| 验证 | 结果 |
|---|---|
| 任务 26 专项 pytest | 退出 0；`14 passed in 0.21s` |
| `backend\manage.py check` | 退出 0；无问题 |
| `backend\manage.py makemigrations --check --dry-run` | 退出 0；`No changes detected` |
| SQLite 后端全量 | 首轮仅因 120 秒命令上限在约 42% 超时，无失败输出；提高命令上限后退出 0，`277 passed, 9 skipped in 150.28s` |

唯一警告仍为既有 `.pytest_cache` 不可写，不影响断言或退出码。返工未修改 PostgreSQL 分支、查询、模型/迁移、API、根路由、总控地图或任务 27 内容。

### 阶段 3 整体验收返工请求（任务 28，窗口 3，2026-08-10）

真实根 API 联动发现动作权限错误顺序缺陷：一个账号正常、具有 member 角色、可读取自己保留训练规划的会员，在当前教练已解绑且会员档案随后停用后，`PUT /api/v1/members/{member_id}/training-plan` 返回 `409 member_current_coach_required`，而不是冻结契约要求的 `403 permission_denied`。同理，可见目标的纯 owner 在无当前教练时也会先命中该 409。

根因位于 `put_training_plan`：锁后在确认 `coach_id is None` 时立即抛 `member_current_coach_required`，尚未先确认操作者具有 coach 角色/写动作权限。任务 27 要求错误顺序为认证 → 作用域 → 动作权限 → 业务冲突；owner/member 是可读但不可写，应始终先得到 403，不能因目标是否已分配教练而泄露不同 409。

最小返工：在锁后、业务状态/归属冲突前先执行 coach 写动作角色授权；保留真实当前 coach、owner+coach 当前分支、错误教练和归属变化的既有语义，并补“可见 owner/member＋无当前教练”稳定 403 反例。任务 28 未越权修改任务 26/27 业务源码，当前阶段 3 API 集成测试保留该失败断言。

### 阶段 3 动作权限顺序返工（窗口 1，2026-08-10）

已修复任务 28 发现的唯一阻塞：`put_training_plan` 在锁定并确认操作者账号正常后，立即从该已锁账号读取角色并判定是否具有 coach 写动作分支；纯 owner 和 member 在进入当前教练、档案状态及归属业务冲突判断前统一抛 `PermissionDenied`。因此 API 对可见但只读资源稳定映射为 403，不再因无当前教练、解绑或停用会员保留规划而泄露 409。

该调整不改变锁集合或成功写入路径：具有 coach 角色的操作者仍按账号 → 候选当前教练 → 会员 → 已有规划取得锁，并在锁后重校验当前归属、教练/会员状态和规划归属。owner+coach 只有其绑定档案确为真实 active 当前教练时可写；错误 coach 仍为权限拒绝，真实 coach 面对无当前教练仍为 `member_current_coach_required`，停用 coach/member 仍为 `profile_inactive`，锁等待期间改派仍为 `member_assignment_changed`。

新增应用层参数化反例覆盖纯 owner/member × active/disabled member 的已解绑保留规划：四种组合均从公开 `put_training_plan` 得到 `PermissionDenied`，并刷新规划断言内容无变化。既有测试同时继续覆盖错误 coach、owner+coach 当前分支、停用事实、锁后归属变化、唯一冲突和事务回滚。

TDD 与验证（清除 `DJANGO_DATABASE_URL`，bundled CPython 3.12 + 仓库 `.venv\Lib\site-packages`）：

| 验证 | 结果 |
|---|---|
| 新增反例、修改实现前命令专项 | 退出 1；`4 failed, 10 passed`，四例均错误得到 `member_current_coach_required` |
| 任务 26 命令/查询专项 | 退出 0；`18 passed in 0.25s` |
| `backend\manage.py check` | 退出 0；无问题 |
| `backend\manage.py makemigrations --check --dry-run` | 退出 0；`No changes detected` |
| SQLite 后端全量 | 退出 0；`320 passed, 12 skipped in 117.03s`；包含任务 28 根 API 集成回归 |

唯一警告仍为既有 `.pytest_cache` 不可写，不影响断言或退出码。本轮只修改 `backend/application/commands/training.py`、`backend/tests/test_training_plan_commands.py` 和本任务文件；未修改 API、任务 28 测试、根路由、模型/迁移、总控地图或其他业务模块。

## Comments

### 独立审查（窗口 3，2026-08-10）

结论：**暂不通过**。单一最外层事务、内层 savepoint、所属 app 锁定 selector、账号 → 教练 → 会员 → 规划锁序、锁后归属/状态重校验、角色查询作用域和失败前无部分写入均符合任务边界；发现以下唯一阻塞问题。未修改总控地图，未审查或实现任务 27。

#### [P1] SQLite 唯一冲突使用子串匹配，会把未知约束错误伪装成规划已存在

`backend/application/commands/training.py:42-45` 使用：

```python
"UNIQUE constraint failed: training_trainingplan.member_id" in str(cause or error)
```

任务要求只转换对应的 `member_id` 单列唯一约束，未知完整性错误必须继续抛出。当前子串判断会把其他包含此前缀的错误也识别为目标约束。例如只读最小反例构造：

```text
UNIQUE constraint failed: training_trainingplan.member_id, training_trainingplan.content
```

调用 `_training_plan_unique_conflict()` 的实际结果为 `True`，因此公开 PUT 会把该未知复合唯一错误错误转换为 `training_plan_already_exists`。这与 PostgreSQL 分支对 SQLSTATE、表和 introspection 约束名的精确识别不一致，也缺少“未知 IntegrityError 原样抛出”的反例测试。

最小修复是对 SQLite 原生错误进行精确相等匹配，并补一条未知/复合唯一错误不得转换的反例；不需要改变事务、锁序或查询实现。

#### 独立复跑

- SQLite `check`：退出码 0，无问题。
- SQLite `makemigrations --check --dry-run`：退出码 0，`No changes detected`。
- SQLite 任务 26 专项：退出码 0，`12 passed in 0.21s`。
- SQLite 后端全量：退出码 0，`275 passed, 9 skipped in 182.70s`。
- PostgreSQL 16 `pg_isready`：退出码 0，接受连接。
- PostgreSQL 隔离测试库任务 26 专项：退出码 0，`12 passed in 0.89s`。
- 仓库 `.venv` 当前可正常运行 Python 3.12；Answer 中记录的启动器失效现象本窗口未复现。
- 未对 SQLite 或 PostgreSQL 本地开发数据库执行 `migrate`。

### 返工回复（窗口 1，2026-08-10）

已修复唯一 P1：SQLite 只精确识别 `training_trainingplan.member_id` 单列 UNIQUE 原生错误；复合唯一及未知 `IntegrityError` 通过公开 PUT 反例证明会原样抛出并回滚。专项 `14 passed`，SQLite 全量 `277 passed, 9 skipped`，check 与迁移漂移检查通过。PostgreSQL 精确识别分支未修改；未开始任务 27。

### 独立复审签字（窗口 3，2026-08-10）

结论：**返修通过，任务 26 独立审查通过。**

- SQLite 分支已由子串包含改为精确相等匹配，仅识别 `UNIQUE constraint failed: training_trainingplan.member_id`。
- 新增公开 PUT 反例覆盖 `member_id, content` 复合唯一错误和未知完整性错误；两者均原样抛出同一个 Django `IntegrityError`，且无规划部分写入。
- PostgreSQL 分支仍精确校验 SQLSTATE `23505`、`training_trainingplan` 表及 introspection 得到的 `member_id` 单列唯一约束名，没有引入跨 vendor 回退。
- SQLite 专项复跑退出码 0，`14 passed in 0.21s`。
- PostgreSQL 16 `pg_isready` 成功，隔离测试库专项复跑退出码 0，`14 passed in 0.92s`；既有真实唯一冲突转换用例同步证明 PostgreSQL 精确分支未退化。
- 未发现返修回归；未修改总控地图，未审查或实现任务 27。

### 阶段 3 阻塞返工回复（窗口 1，2026-08-10）

任务 28 所报动作权限顺序缺陷已闭环：纯 owner/member 对已解绑或停用会员保留规划的 PUT 现在先得到 `PermissionDenied`，四个应用层反例全部通过且无写入；coach/owner+coach 的锁序、锁后重校验和既有 409 语义保持不变。任务 26 专项 `18 passed`，SQLite 全量 `320 passed, 12 skipped`。未修改 API、任务 28、根路由或总控地图，可由任务 28 继续整体验收。
