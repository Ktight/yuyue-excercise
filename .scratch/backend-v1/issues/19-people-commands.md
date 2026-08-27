# 19 人员档案与当前教练命令

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 17

## 目标

实现教练/会员档案管理、查询和会员当前教练指派/改派/解绑命令，并为尚未进入本阶段的课程依赖建立显式 fail-closed 接缝；不创建 HTTP API。

## 必读上下文

- `.scratch/backend-v1/issues/13-people-persistence.md`
- `.scratch/backend-v1/issues/17-account-role-commands.md`
- `docs/architecture/backend-boundaries.md` 中 people 命令边界
- `docs/architecture/transactions-concurrency.md` 中锁顺序
- `docs/domain/业务规则.md` 中档案、当前教练、停用和未完成课程规则
- `docs/domain/权限矩阵.md` 中教练与会员权限

## 允许修改范围

- `backend/apps/accounts/selectors.py`
- `backend/apps/people/selectors.py`
- `backend/application/pre_course_guard.py`
- `backend/application/commands/people.py`
- `backend/application/queries/people.py`
- `backend/tests/test_people_commands.py`
- `backend/tests/test_people_queries.py`
- 本任务文件的 `Progress`、`Answer`

不得创建课程模型/查询、API、迁移，或修改 accounts/people 模型、总控地图及领域/架构文档。

## 实现与测试接缝

- owner 可管理全部档案和当前教练；coach/member 查询只返回权限矩阵允许的自身或关联档案。
- 当前教练写入锁定相关账号/角色/教练/会员事实，验证双方 active、角色/档案绑定和固定锁序；重复操作应幂等或返回设计规定的稳定冲突。
- 课程模型尚不存在时，首次指派可按现有事实完成；改派/解绑以及教练、会员停用中依赖“未完成课程”的判断必须集中经过 `pre_course_guard.py`。
- 过渡守卫必须显式检测 `scheduling.Course`：模型一旦出现而真实课程选择器尚未接入，这些操作统一 fail closed 并返回稳定冲突，禁止默认为“无课程”。未来课程任务替换此接缝。
- 测试覆盖权限、状态、绑定、事务回滚、当前教练变更，以及通过测试 app/model 模拟 Course 出现后的 fail-closed 行为。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pytest backend\tests\test_people_commands.py backend\tests\test_people_queries.py -q
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

## Answer

### 结果摘要

已完成教练/会员档案创建、修改、启停，会员训练资料维护，当前教练首次指派、改派与解绑，以及按老板/教练/会员可见范围返回不可变 DTO 的人员查询；未创建 HTTP API、课程模型或迁移。

所有公开写命令均直接拥有明确事务边界。账号、角色、教练和会员锁全部复用事实所属 app 的显式锁定 selector，命令模块不直接出现 `select_for_update()`。当前教练变更先基于只读快照确定相关账号，再依次锁定账号、固定角色、原/新教练（按 ID 升序）和会员，并在锁内重新校验操作者、绑定、角色、账号状态、档案状态与当前归属。首次指派在当前无课程模型时可完成；改派、解绑和人员停用统一经过过渡课程守卫。

`pre_course_guard.py` 显式查询 Django app registry 中的 `scheduling.Course`。当前模型不存在时允许既定过渡操作；一旦模型出现但真实未完成课程 selector 尚未接入，统一抛出 `unfinished_course_check_unavailable` 冲突并回滚，绝不把“尚无 selector”解释为“没有课程”。调用同时携带目标类型与 ID，未来真实 selector 可以把查询限定到目标教练或会员参与的未取消且未结束课程。

### 改动文件

- `backend/application/pre_course_guard.py`：课程模型出现检测和 fail-closed 稳定冲突接缝。
- `backend/application/commands/people.py`：档案创建/修改/启停、当前教练变更和训练资料维护命令。
- `backend/application/queries/people.py`：`CoachView`、`MemberView` 及老板/教练/会员范围查询。
- `backend/tests/test_people_commands.py`：权限、状态、绑定、角色、归属变更、幂等、事务回滚和课程模型出现后的 fail-closed 测试。
- `backend/tests/test_people_queries.py`：列表/详情共享可见语义、不可见 404 与停用操作者拒绝测试。
- `.scratch/backend-v1/issues/19-people-commands.md`：进度和本交接记录。

未修改 accounts/people 模型、迁移、API、课程实现、领域/架构文档或总控地图。

### 验证命令与结果

返修验收在工作目录 `D:\newyoga` 清除 `DJANGO_DATABASE_URL` 后，直接使用仓库 `.venv\Scripts\python.exe` 执行；没有覆盖项目设置、密码哈希器或数据库配置。

| 验证 | 结果 |
|---|---|
| Python 3.12 `py_compile`：本任务 5 个 Python 文件 | 通过 |
| `backend/manage.py check` | 通过，`System check identified no issues (0 silenced)` |
| `backend/manage.py makemigrations --check --dry-run` | 通过，`No changes detected` |
| `.\.venv\Scripts\python.exe -m pytest backend\tests\test_people_commands.py backend\tests\test_people_queries.py -q` | `13 passed in 0.24s` |
| `.\.venv\Scripts\python.exe -m pytest backend\tests -q` | `140 passed, 1 skipped in 65.73s` |

### 设计决定

- 档案创建保持未绑定，账号与档案绑定继续由任务 17 的唯一命令入口负责，避免复制角色组合规则。
- 教练和会员只有在对应本人档案 active 时才可修改本人资料；老板可管理包括停用档案在内的全部人员基础档案和状态。训练目标、当前情况和注意事项只允许正常的当前教练维护，老板不代替教练写训练资料。
- 列表与详情使用同一可见范围语义：老板查看全部；active 教练档案对应的教练账号查看本人教练档案及 active 当前会员；active 会员查看本人会员档案。停用教练不能继续通过当前会员入口读取会员，停用会员不再通过当前档案入口读取自己；未来历史课程/记录入口另行提供。范围外详情统一 `resource_not_found`。
- 同一当前教练的重复指派和未指派状态的重复解绑保持幂等。等待锁后若当前归属与快照不同，则返回 `member_assignment_changed`，不覆盖并发变更。
- Course 模型出现后的过渡冲突由单一守卫集中产生，未来课程任务只需用真实“未取消且未结束课程”选择器替换该接缝。

### 遗留问题

- 当前尚无 `scheduling.Course`，因此不能判断真实未完成课程；模型出现后，在真实 selector 接入前，改派、解绑和人员停用会按设计 fail closed。
- SQLite 测试验证普通事务、回滚和锁后重校验分支；当前教练变更与排课、停用竞争的 PostgreSQL 最终证明仍留给阶段并发验收任务。
- 本任务不提供 HTTP 路由、serializer 或分页；由后续人员 API 任务完成。

## Comments

### 2026-08-10 独立审查（窗口 1）

结论：未通过，存在 3 项阻塞问题。Course 过渡守卫的“模型出现即统一 fail closed”行为正确；当前教练命令的类型锁序在现有实现中也按账号 → 角色 → 教练 → 会员排列，但锁接缝和部分业务重校验不符合任务要求。

1. **全部锁查询仍直接位于命令模块，没有下沉到所属 app selector。** `application/commands/people.py` 的 `_locked_accounts`、`_locked_roles`、`_profile` 以及 `update_member_training`、`assign_current_coach`、`unassign_current_coach` 内均直接调用 `select_for_update()`。这违反 `transactions-concurrency.md` 第 38–48、270–280 行关于锁定 selector 位于事实所属应用、命令只调用 selector 的明确约束，也没有复用任务 17 已提供的 `accounts.locked_accounts`、`accounts.locked_roles`、`people.locked_coaches`、`people.locked_members`。应下沉/复用 selector，并保证输入去重、同类型按 ID 排序、立即求值。
2. **两个公开状态命令没有独占最外层事务边界。** `set_coach_status` 和 `set_member_status` 本身既无 `@transaction.atomic` 也不建立事务，而是调用内部 `_set_profile_status`，由该 helper 在函数体内开启事务。架构要求每个公开写命令自己作为唯一最外层事务接口，私有共享 helper 不应拥有事务边界。应把 helper 改成无事务的私有实现，并让两个公开入口各自使用 `@transaction.atomic`。
3. **停用档案仍能通过本人分支修改。** `update_coach` 只校验操作者账号 active、角色和本人绑定，不检查 `coach.status`；`update_member_personal` 同样不检查 `member.status`。因此已停用教练可继续修改本人档案，已停用会员可继续修改本人姓名/头像/联系方式，违反权限基线“正常会员可以修改自己的个人资料；停用会员只能只读查看历史数据”以及停用档案只保留历史查看的语义。owner 管理分支仍应允许修改/重新启用，但 coach/member 本人分支必须要求目标档案 active，并补两类回归测试。

专项核对结果：

- **固定锁序与锁后重校验：** 当前教练指派先用只读快照收集账号/原新教练 ID，再锁全部账号、固定角色、按 ID 排序的原/新教练、会员；锁后重新检查操作者、当前归属、档案及绑定账号 active、对应角色，未发现逆序补锁。训练资料更新也按账号 → 角色 → 教练 → 会员并重校验当前归属及双方状态。上述结论只证明代码顺序，SQLite 不证明 PostgreSQL 竞争行为。
- **停用教练/会员课程范围：** 状态命令只在目标状态为 disabled 时调用统一守卫；重新启用不被课程守卫阻塞，符合范围。过渡守卫当前没有真实课程查询，Course 尚不存在时放行；Course 一旦存在则对教练停用、会员停用、改派和解绑全部稳定返回 `unfinished_course_check_unavailable`，不会把 selector 缺失当作“无课程”。不过守卫目前只接收 operation、没有目标档案 ID；未来接入真实 selector 时必须扩展参数，分别限定目标教练/会员参与且“未取消且未结束”的课程，不能做全局课程存在性判断。
- **Course fail-closed：** `apps.get_model("scheduling", "Course")` 缺失时仅允许任务明确的过渡操作；能取得模型时无条件抛稳定冲突。测试模拟模型出现并覆盖改派、解绑、教练停用、会员停用及回滚，行为通过。
- **查询授权：** owner 可见全部；coach 仅本人教练档案和 `current_coach.account_id` 为本人的会员；member 仅本人会员档案；停用账号被拒绝，范围外详情返回 NotFound。查询未额外过滤停用档案，符合 owner 历史查看以及停用本人只读查看语义。

独立复验（清除 `DJANGO_DATABASE_URL`，使用仓库 `.venv`）：`manage.py check` 通过；`makemigrations --check --dry-run` 为 `No changes detected`；任务定向测试 `11 passed`；全量后端测试 `126 passed, 1 skipped`。现有测试未覆盖锁 selector 落位、公开状态命令事务所有权，以及停用 coach/member 的本人修改拒绝，因此测试全绿不消除上述问题。

### 2026-08-10 返修闭环（窗口 1）

上述审查问题及查询范围补充均已完成：

1. `commands/people.py` 的账号、角色、教练和会员行锁已全部改为调用 `apps.accounts.selectors.locked_accounts/locked_roles` 与 `apps.people.selectors.locked_coaches/locked_members`；静态检查确认命令文件不再含 `select_for_update`。任务允许范围已补充两个 selector 文件，现有接缝足够，无需扩大 selector 实现。
2. `_set_profile_status` 已改为无事务的私有复用函数；`set_coach_status` 与 `set_member_status` 各自直接使用 `@transaction.atomic`，成为唯一最外层事务入口。
3. `update_coach` 与 `update_member_personal` 在非 owner 本人分支增加档案 active 重校验；停用本人得到稳定 `profile_inactive`，owner 仍可维护停用档案。新增测试同时证明拒绝路径不写入和 owner 分支成功。
4. 当前人员查询已收紧：停用教练档案不再获得当前会员列表/详情，停用会员不再通过当前会员档案列表/详情读取自己；owner 查询仍包含停用档案。新增测试覆盖列表为空和详情 NotFound。
5. `pre_course_guard` 及所有调用现在携带 `target_type`/`target_id`；Course 出现时仍统一 fail closed，测试同时断言稳定错误详情，未来真实 selector 可按目标人员限定未完成课程。

返修后使用仓库 `.venv` 独立验收：`manage.py check` 通过；`makemigrations --check --dry-run` 为 `No changes detected`；任务定向测试 `13 passed`；当时全量后端测试 `140 passed, 1 skipped`。结论：任务 19 返修通过；PostgreSQL 竞争证明仍按范围留给阶段并发验收任务。
