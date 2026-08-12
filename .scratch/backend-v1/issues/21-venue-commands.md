# 21 场馆应用命令与查询

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 17, 19

## 目标

实现场馆创建、更新、停用/启用和按角色可见性查询，并复用课程前置守卫；不创建 HTTP API。

## 必读上下文

- `.scratch/backend-v1/issues/14-venue-persistence.md`
- `.scratch/backend-v1/issues/17-account-role-commands.md`
- `.scratch/backend-v1/issues/19-people-commands.md`
- `docs/architecture/backend-boundaries.md` 中 venues 命令边界
- `docs/domain/业务规则.md` 中场馆停用
- `docs/domain/权限矩阵.md` 中场馆可见性和管理权限

## 允许修改范围

- `backend/apps/venues/selectors.py`
- `backend/application/commands/venues.py`
- `backend/application/queries/venues.py`
- `backend/tests/test_venue_commands.py`
- `backend/tests/test_venue_queries.py`
- 本任务文件的 `Progress`、`Answer`

不得创建课程代码、API、模型/迁移，或修改任务 19 的守卫、总控地图及领域/架构文档。

## 实现与测试接缝

- 只有 owner 可写场馆；写命令拥有事务，锁后重校验状态。
- 场馆停用必须调用任务 19 的课程前置守卫；`scheduling.Course` 一旦出现但未接真实选择器时必须 fail closed。
- owner 查询全部场馆；coach/member 的场馆可见性是课程派生事实。本阶段没有 Course，因此结果明确为空；Course 一旦出现但派生选择器尚未接入，查询也必须 fail closed，禁止返回全部场馆。
- 测试覆盖角色并集、状态、回滚、空派生作用域和 Course 出现后的 fail-closed 行为。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pytest backend\tests\test_venue_commands.py backend\tests\test_venue_queries.py -q
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

## Answer

### 结果摘要

已完成场馆创建、资料更新、停用/启用，以及按角色可见性的应用查询；未创建 HTTP API、课程模型或迁移。

所有公开写命令各自拥有最外层事务，按账号 → 固定角色 → 场馆的类型顺序加锁，并在锁后重新校验 active owner、目标存在性、状态和课程前置条件。owner 与 owner+coach 可创建和管理场馆；名称、地址会去除首尾空白且不能为空，场馆创建默认 active；重复状态变更返回稳定 `venue_status_unchanged` 冲突。

场馆停用统一调用任务 19 的 `require_unfinished_course_selector`，携带 `disable_venue`、`venue` 和目标 ID。当前没有 `scheduling.Course` 时允许停用；Course 一旦出现但真实未完成课程 selector 尚未接入，则稳定返回 `unfinished_course_check_unavailable` 并回滚。重新启用不依赖课程守卫。

查询返回不可变 `VenueView`：owner 与 owner+coach 查看全部 active/disabled 场馆；当前没有 Course 时，coach/member 的课程派生作用域明确为空，详情统一不可见；Course 一旦出现而真实派生 selector 未接入，coach/member 查询稳定 fail closed 为 `venue_visibility_check_unavailable`，不会误返回全部场馆。

### 改动文件

- `backend/apps/venues/selectors.py`：新增按 ID 去重、排序并立即求值的最小 `locked_venues` 行锁接缝；事务仍由命令拥有。
- `backend/application/commands/venues.py`：场馆创建、更新和状态变更命令，以及 owner 授权、校验和课程守卫协调。
- `backend/application/queries/venues.py`：不可变 `VenueView`、owner 全量范围和 coach/member 课程派生 fail-closed 查询。
- `backend/tests/test_venue_commands.py`：写权限、角色并集、字段/状态、启停和 Course 守卫回滚测试。
- `backend/tests/test_venue_queries.py`：owner 全量范围、停用历史可见、空派生作用域、详情不可见和 Course 出现后的 fail-closed 测试。
- `.scratch/backend-v1/issues/21-venue-commands.md`：记录总控确认的 selector 范围扩展、进度和本交接。

未创建或修改课程代码、API、模型/迁移、任务 19 守卫、领域/架构文档或总控地图。

### 验证命令与结果

工作目录 `D:\newyoga`，清除当前 PowerShell 进程的 `DJANGO_DATABASE_URL` 后使用仓库 `.venv`：

| 命令 | 结果 |
|---|---|
| `.\.venv\Scripts\python.exe backend\manage.py check` | 通过，`System check identified no issues` |
| `.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run` | 通过，`No changes detected` |
| `.\.venv\Scripts\python.exe -m pytest backend\tests\test_venue_commands.py backend\tests\test_venue_queries.py -q` | `11 passed in 4.35s` |
| `.\.venv\Scripts\python.exe -m pytest backend\tests -q` | `166 passed, 1 skipped in 72.46s` |

### 设计决定

- 原任务允许范围未包含 venues 锁定 selector，但实现要求与应用边界明确要求行锁查询位于事实所属 app。总控确认把 `backend/apps/venues/selectors.py` 加入任务 21 范围后，新增最小 `locked_venues`；命令模块不直接调用 `select_for_update()`。
- 创建命令只需锁操作者账号和 owner 固定角色，随后创建新场馆；更新与状态命令再锁目标 Venue。账号角色关系跟随已锁账号串行读取，固定 owner 角色行按既定类型顺序锁定。
- coach/member 当前没有可用于推导场馆范围的课程事实，因此列表返回空、详情 404；但模型出现代表依赖阶段已变化，此时没有真实 selector 就抛稳定冲突，避免永久把所有课程关联范围解释为空。
- owner 分支不依赖课程派生 selector，始终可以查看包括 disabled 在内的全部场馆，符合历史数据可见性。

### 遗留问题

- 当前没有 `scheduling.Course`，无法查询真实的未取消且未结束课程，也无法推导 coach/member 可见场馆；课程任务引入模型时必须同步以真实 scheduling selector 替换两个 fail-closed 接缝。
- SQLite 测试只证明普通事务、授权、规则和回滚；场馆停用与排课并发的 PostgreSQL 行锁证明留给阶段并发验收任务。
- 本任务不提供 HTTP serializer、路由或分页；由后续场馆 API 任务完成。

## Comments

### 2026-08-10 独立审查（窗口 1）

结论：通过，未发现任务 21 验收范围内的阻塞或非阻塞问题。

- **venue 行锁 selector：** `locked_venues` 位于事实所属的 `apps/venues/selectors.py`，对输入 ID 去重，SQL 按 `id` 排序并通过 tuple 立即求值；命令模块没有直接使用 `select_for_update()`。不存在的目标在命令中转换为稳定 `NotFoundError`。
- **事务、固定锁序与重校验：** `create_venue`、`update_venue`、`set_venue_status` 三个公开入口各自直接使用 `@transaction.atomic`，没有把事务藏进共享 helper，也没有公开命令互调。更新/状态路径实际顺序为账号 → owner 固定角色 → venue，并在锁后重新检查操作者 active、owner 角色、目标存在、字段/状态及当前状态；未发现逆序补锁。
- **owner 权限与角色并集：** 所有写命令仅 active owner 可执行；owner+coach 因角色并集走完整 owner 分支。不存在或停用操作者、coach/member 单角色均不能获得写权限。创建不会接受调用方传入状态，始终建立 active 场馆。
- **停用、启用与 Course 守卫：** 只有从当前状态变更到 disabled 的路径在 venue 行锁内调用任务 19 守卫，并携带 `operation=disable_venue`、`target_type=venue`、目标 ID。Course 不存在时允许停用；模型出现而真实 selector 未接入时返回稳定 `unfinished_course_check_unavailable` 且事务回滚。重新启用不调用课程守卫，符合停用约束只阻止 disable 的范围。
- **coach/member 派生可见性：** owner/owner+coach 始终查看全部 active/disabled 场馆，不依赖课程派生接缝。coach/member 在当前无 Course 时列表为空、详情 404；Course 一旦出现而派生 selector 未接入，列表和复用列表作用域的详情均返回稳定 `venue_visibility_check_unavailable`，不会误返回全部场馆或永久解释为空。未知角色被权限拒绝，停用账号也被拒绝。
- **查询 scope 与错误语义：** `get_venue` 从 `list_venues` 的同一作用域按 ID 取值，目标不存在和范围外统一 NotFound。输入字段/状态错误使用 ValidationError，重复状态变更使用 `venue_status_unchanged`，课程依赖缺失使用两个语义明确的 ConflictError；未发现数据库异常或 ORM 对象作为公开查询结果泄露。
- **范围：** 未发现课程代码、HTTP API、模型/迁移、任务 19 守卫、领域/架构文档或总控地图越界修改。

独立复验（清除 `DJANGO_DATABASE_URL`，使用仓库 `.venv`）：`manage.py check` 通过；`makemigrations --check --dry-run` 为 `No changes detected`；任务定向测试 `11 passed in 4.68s`；全量后端测试 `167 passed, 1 skipped in 74.33s`。PostgreSQL 停用/排课竞争证明按任务范围留给后续并发验收，本审查没有以 SQLite 结果替代该结论。
