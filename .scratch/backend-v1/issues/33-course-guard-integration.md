# 33 真实课程守卫与场馆派生可见性

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 32

## 目标

用 scheduling 的真实课程 selector 替换阶段 2 fail-closed 接缝，使人员当前教练改派/解绑、人员/场馆停用及场馆派生可见性获得真实课程语义；不修改课程 HTTP API 或根路由。

## 必读上下文

- `.scratch/backend-v1/issues/19-people-commands.md`
- `.scratch/backend-v1/issues/21-venue-commands.md`
- `.scratch/backend-v1/issues/23-stage2-integration-review.md`
- `.scratch/backend-v1/issues/32-course-commands-queries.md`
- `docs/architecture/backend-boundaries.md` 中跨 app selector 规则
- `docs/architecture/api-auth-permissions.md` 中场馆派生可见性和停用历史范围
- `docs/architecture/transactions-concurrency.md` 中对象停用、当前教练变更和排课锁序
- `docs/domain/业务规则.md` 中改派/解绑、停用和历史可见性
- `backend/application/pre_course_guard.py`、`backend/application/commands/people.py`、`backend/application/commands/venues.py`、`backend/application/queries/venues.py` 及对应测试

## 允许修改范围

- `backend/application/pre_course_guard.py`（可删除或收缩为真实 selector 适配；不得保留 fail-closed 探测）
- `backend/application/commands/people.py`
- `backend/application/commands/venues.py`
- `backend/application/queries/venues.py`
- `backend/tests/test_people_commands.py`
- `backend/tests/test_venue_commands.py`
- `backend/tests/test_venue_queries.py`
- `backend/tests/test_people_api.py`
- `backend/tests/test_venues_api.py`
- 本任务文件的 `Progress`、`Answer`、`Comments`

不得修改 scheduling 命令/查询、课程 API、模型/迁移、根路由、架构/领域文档或总控地图。

## 实现与反例测试接缝

- 改派/解绑在既有 actor → 原/新 coach 升序 → member 锁序内，锁后调用真实 selector 判断会员与原教练是否存在 `scheduled` 且 `ends_at > now` 的课程；待上课及进行中阻止，cancelled/finished 不阻止。
- 教练、会员、场馆停用在既有资源锁后调用同一 scheduling 所属语义；与对象相关的任一未取消未结束课程阻止停用，历史与取消课程不阻止。
- 不再使用 `apps.get_model()` 探测和 `unfinished_course_check_unavailable`；Course 已存在时也不能返回过渡错误。不得把课程 ORM 复制进 people/venues command。
- 场馆查询用课程作用域派生 coach/member 可见场馆：只因调用者真正可见课程而可见；停用对象仍须有历史课程关系；owner 始终可见全部。没有可见课程时列表为空、详情隐藏，不能返回 `venue_visibility_check_unavailable`。
- 保持固定锁序和锁后重校验；反例覆盖排课与停用/改派竞争所需的 selector 调用位置，但真实 PostgreSQL 双事务终态留给任务 35。
- API 回归只验证既有 people/venues 端点不再泄露过渡错误、资源隐藏和 Session/CSRF 未回退；不得新增课程路由。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe -m pytest backend\tests\test_people_commands.py backend\tests\test_venue_commands.py backend\tests\test_venue_queries.py backend\tests\test_people_api.py backend\tests\test_venues_api.py -q
docker compose up -d postgres
docker compose exec -T postgres pg_isready -U newyoga -d newyoga
$env:DJANGO_DATABASE_URL='postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga'
.\.venv\Scripts\python.exe -m pytest backend\tests\test_people_commands.py backend\tests\test_venue_commands.py backend\tests\test_venue_queries.py -q
```

## Answer

### 结果摘要

已用 scheduling 事实所属的真实 selector 完全替换阶段 2 的两个 fail-closed 过渡接缝：

- `pre_course_guard.py` 不再探测 Django app registry，也不再产生 `unfinished_course_check_unavailable`。它在调用方已经锁定目标资源后采样 aware `now`，按 coach/member/venue 目标调用 `apps.scheduling.selectors.has_unfinished_course`；存在 scheduled 且 `ends_at > now` 的课程时稳定返回 `unfinished_course_exists`，并保留 operation、target_type、target_id 详情。
- 既有 people/venues 命令的事务边界和锁序没有改变。教练/会员/场馆停用，以及会员改派/解绑，均在既有锁后通过真实课程守卫；待上课和进行中课程阻止，finished/cancelled 不阻止，无关对象不被全局课程误伤。
- `application.queries.venues` 不再产生 `venue_visibility_check_unavailable`。owner/owner+coach 仍查看全部场馆；coach/member 通过 `courses_for_scope` 的同一角色、关系和停用历史语义派生 venue ID，列表按 venue ID 稳定排序，详情继续复用列表作用域并以 `NotFoundError` 隐藏范围外场馆。
- 停用 coach/member 只会因自己的 finished/cancelled 课程保留场馆可见性；未来/进行中课程不进入停用档案历史作用域。被引用场馆即使已停用，仍可通过可见历史课程查看。
- 既有 people/venues API 回归现使用真实 Course：课程关联角色可见场馆，未结束课程导致改派/停用返回 409 `unfinished_course_exists`，不再泄露任何过渡错误。

没有修改 scheduling 核心 selector/命令/查询、课程 API、模型/迁移、根路由、架构/领域文档或总控地图。

### TDD 证据

1. 先把 people/venue command 的 monkeypatch fail-closed 测试改为真实 Course 正反例；旧实现得到 9 个失败，包括无课程也被阻止、稳定错误仍为 unavailable、finished/cancelled 无法放行。接入真实 `has_unfinished_course` 后命令专项转为 `19 passed`。
2. 再把 venue query 的模型探测测试改为 coach/member 真实课程派生、无课程空范围、范围外详情隐藏及停用档案历史收窄；旧实现 6 个失败，接入 `courses_for_scope` 后查询专项转为 `8 passed`。
3. 最后补 people/venues API 真实 Course 回归，证明现有 Session 适配层映射真实可见性和稳定 409；SQLite 五文件专项最终 `105 passed`。
4. 测试均经现有公开命令、查询或 HTTP 接缝调用，课程使用真实 Django ORM 数据；没有 mock scheduling selector、锁或事务。

### 修改文件

- `backend/application/pre_course_guard.py`
- `backend/application/queries/venues.py`
- `backend/tests/test_people_commands.py`
- `backend/tests/test_venue_commands.py`
- `backend/tests/test_venue_queries.py`
- `backend/tests/test_people_api.py`
- `backend/tests/test_venues_api.py`
- 本任务文件的 Progress 与 Answer

`backend/application/commands/people.py` 和 `backend/application/commands/venues.py` 的现有调用参数已足够限定真实守卫，本次没有改写这两个命令文件，因而其事务与锁序保持原样。

### 验证命令与结果

仓库 `.venv\Scripts\python.exe` 启动器仍指向已不存在的 `C:\Users\82759\AppData\Local\Programs\Python\Python312\python.exe`；原样执行 `--version` 退出 1，输出 `Unable to create process`。虚拟环境不在任务允许修改范围，因此未重建或修改。

实际验收使用 Codex bundled CPython 3.12.13，以 `PYTHONPATH=D:\newyoga\.venv\Lib\site-packages` 加载仓库既有 Django/pytest/psycopg 依赖：

| 环境/命令 | 结果 |
|---|---|
| SQLite `backend/manage.py check` | 退出 0；`System check identified no issues` |
| SQLite `backend/manage.py makemigrations --check --dry-run` | 退出 0；`No changes detected` |
| SQLite 任务规定五文件专项 | 退出 0；`105 passed in 70.59s` |
| `docker compose exec -T postgres pg_isready -U newyoga -d newyoga` | 退出 0；`accepting connections` |
| PostgreSQL people/venue 命令及 venue 查询专项 | 退出 0；`27 passed in 8.14s` |

PostgreSQL 只由 pytest 创建、迁移并销毁隔离测试库，没有对本地开发数据库执行 `migrate`。pytest 仅有既存 `.pytest_cache` 无写权限警告，不影响断言或退出码。

### 设计决定

- 保留 `pre_course_guard.py` 作为 people/venues 到 scheduling selector 的单一局部适配器，避免把课程 ORM 或目标类型分派复制进两个命令模块；文件名兼容既有导入，但语义已不再是“pre-Course”或 fail closed。
- 守卫只接受单一目标资源。改派/解绑以 member ID 查询即可精确表达“该会员是否有未结束课程”，不会因原教练给其他会员的课程而误阻止；停用教练/会员/场馆分别按自身 ID 查询。
- 查询层只消费 `courses_for_scope`，不导入 `Course` 或复制课程状态/停用历史规则；显式当前时间在 application 查询入口采样一次并传给 selector。
- 任务 33 只证明普通事务内的锁后调用位置和业务结果；真实排课与停用/改派双事务竞争仍按规划由任务 35 验收。

### 遗留问题

- 仓库 `.venv` 基础解释器路径仍失效，需由获授权的环境维护任务恢复；本任务已用相同 Python 3.12 主次版本和仓库既有依赖完成双数据库验收。
- 真实 PostgreSQL 锁等待、取消与守卫的保守拒绝以及排课/改派竞争终态不属于本任务，留给任务 35。

## Comments

### 独立审查签字（窗口 3，2026-08-10）

结论：通过。实现、专项测试与静态范围核对未发现任务 33 业务缺陷或越界，旧 fail-closed 语义已完全关闭。

重点核对：

- `application.pre_course_guard` 已直接依赖 `apps.scheduling.selectors.has_unfinished_course`，没有 `apps.get_model()`、Course 模型探测或 `unfinished_course_check_unavailable`。仓库 application/API 源码中也没有 `venue_visibility_check_unavailable` 残留。
- 真实守卫统一限定 coach/member/venue 其中一个目标，使用 aware `timezone.now()` 调用 `has_unfinished_course`。该 selector 的共享语义为 scheduled 且 `ends_at > now`，因此待上课和进行中阻止，finished 与 cancelled 放行；无关资源不被全局课程误伤。
- 改派/解绑在账号、角色、原/新 coach、member 已锁定并完成锁后归属重校验后才调用守卫；教练/会员停用在对应 profile 锁后调用，场馆停用在 venue 锁后调用。失败统一为 `unfinished_course_exists`，并保留 operation、target_type、target_id；失败后归属和状态均不变。
- 现有真实 Course 反例直接覆盖：未来课程阻止改派/解绑，进行中课程阻止 coach/member 停用，未来课程阻止 venue 停用，finished/cancelled 对 profile 与 venue 停用均不阻止。所有调用方复用同一守卫，没有按操作分叉的旧探测或错误码路径。
- `application.queries.venues` 只消费 scheduling 的 `courses_for_scope`，没有导入 `Course` 或复制课程状态/历史规则。owner/owner+coach 全量；coach/member 仅由自身可见课程派生 venue ID；无课程为空，范围外详情为 `NotFoundError`；停用档案只由 finished/cancelled 历史课程保留场馆可见性，场馆自身停用不抹除历史关系。
- people/venues command 中没有 scheduling ORM、事务或 API 复制；venue query 没有事务/API 越界。课程核心、课程 API、模型/迁移及根路由未被任务 33 修改。

独立复跑：

- SQLite `manage.py check`：通过，无问题。
- SQLite 任务规定五文件专项：`105 passed in 97.40s`。
- PostgreSQL `pg_isready`：接受连接。
- PostgreSQL 首次三文件调用在创建 `test_newyoga` 阶段发生瞬时测试库名称冲突，27 项均未进入测试体，不属于业务失败；随后单文件确认 `12 passed in 3.94s`，完整三文件重新运行 `27 passed in 10.47s`。
- PostgreSQL 仅使用 pytest 管理的隔离测试库，未对开发库执行 migrate。

本次仅修改任务 33 Comments；未修改实现、测试、总控地图或其他任务。
