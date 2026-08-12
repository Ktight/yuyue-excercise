# 13 教练与会员持久化基础

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 12

## 目标

实现 `people` 应用拥有的 `Coach`、`Member` 模型、首迁移，以及只依赖单个档案事实的规则、策略和选择器；不实现跨对象命令或 HTTP API。

## 必读上下文

- `.scratch/backend-v1/issues/12-plan-accounts-people-venues.md`
- `docs/architecture/data-model.md` 中 Coach、Member
- `docs/architecture/backend-boundaries.md` 中持久化应用边界
- `docs/domain/数据字典.md` 中教练、会员
- `docs/domain/业务规则.md` 中档案绑定和状态独立规则
- `backend/apps/accounts/models.py`
- `backend/apps/people/`

## 允许修改范围

- `backend/apps/people/models.py`
- `backend/apps/people/rules.py`
- `backend/apps/people/policies.py`
- `backend/apps/people/selectors.py`
- `backend/apps/people/migrations/0001_initial.py`
- `backend/tests/test_people_models.py`
- `backend/tests/test_people_policies.py`
- 本任务文件的 `Progress`、`Answer`

不得修改 `application`、API、账号模型、场馆、总控地图或领域/架构文档。

## 实现与测试接缝

- 字段、空值、唯一性、外键删除语义和状态值严格采用数据模型设计；账号绑定允许为空，并在数据库层保证一个账号至多绑定一个教练档案、一个会员档案。
- 模型只表达本应用事实；“账号必须有对应角色”“会员不能兼任”“停用前检查课程”等跨行规则留给应用命令。
- `rules.py` 只放纯判断，`policies.py` 只表达角色对档案用例的授权，`selectors.py` 只查询 people 拥有的数据。
- 测试覆盖迁移可应用、约束、删除语义、状态独立性和策略矩阵；测试数据库必须隔离，不得运行仓库本地 SQLite 的 `migrate`。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe backend\manage.py sqlmigrate people 0001
.\.venv\Scripts\python.exe -m pytest backend\tests\test_people_models.py backend\tests\test_people_policies.py -q
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

## Answer

### 结果摘要

已完成 `people` 持久化基础：实现 `Coach`、`Member`、`people.0001_initial`，以及 people 应用内的纯状态规则、档案授权 policy 和局部 selector。

模型严格按设计保存人员事实：账号绑定可空且每类档案一对一唯一；同一账号在数据库层可分别绑定最多一个教练档案和一个会员档案，合法角色组合留给后续账号命令；会员当前教练可空且多个会员可指向同一教练；账号与当前教练删除均使用 `PROTECT`；教练和会员状态使用独立的 `active`/`disabled` 检查约束。没有实现角色绑定前置、当前教练改派、停用前课程检查、application 命令或 API。

SQLite 与 PostgreSQL 16 均通过迁移应用和测试。pytest 只创建隔离测试数据库：SQLite 运行前后 `backend/db.sqlite3` SHA-256 相同；PostgreSQL 开发库中 people 两张表仍不存在，pytest 临时测试数据库已销毁。

### 改动文件

- `backend/apps/people/models.py`：`Coach`、`Member`、状态枚举、字段、关系、约束和索引。
- `backend/apps/people/rules.py`：无 ORM 的档案 active 状态纯判断。
- `backend/apps/people/policies.py`：老板、教练本人、会员本人的档案更新授权纯函数。
- `backend/apps/people/selectors.py`：按账号查 people 档案、按当前教练查会员的局部查询。
- `backend/apps/people/migrations/0001_initial.py`：people 首迁移，依赖可交换账号模型。
- `backend/apps/people/migrations/__init__.py`：迁移包说明更新。
- `backend/tests/test_people_models.py`：迁移/模型、字段默认值、关系、约束、`PROTECT`、状态独立和 selector 测试。
- `backend/tests/test_people_policies.py`：角色矩阵和状态纯规则测试。
- `.scratch/backend-v1/issues/13-people-persistence.md`：任务状态和本交接记录。

未修改 `application`、API、账号模型、场馆或其他资源模型、`map.md`、`docs/domain/` 或架构设计。

### 模型与迁移决定

- `Coach.account`、`Member.account` 使用可空 `OneToOneField(settings.AUTH_USER_MODEL, on_delete=PROTECT)`，数据库分别保证一账号至多一个同类档案。
- 数据库允许同一账号各绑定一个 Coach 和一个 Member；“会员不能兼任”、绑定前必须有对应角色等跨行/跨角色规则明确留给后续账号应用命令。
- `Member.current_coach` 使用可空普通外键和 `PROTECT`，`related_name='current_members'`；不保存分配历史，不用 `SET_NULL` 隐式解除业务关系。
- Coach 状态索引为 `people_coach_status_idx`；Member 当前教练/状态复合索引为 `people_member_coach_status_idx`，不重复声明一对一和外键自带的单列索引。
- 检查约束分别命名为 `people_coach_status_valid`、`people_member_status_valid`。
- `people.0001_initial` 使用 `migrations.swappable_dependency(settings.AUTH_USER_MODEL)`，未对本地开发数据库执行 `migrate`。

### Policy、规则与 selector 边界

- `profile_is_active(status)` 是纯判断，只认 `active`，不读取账号或数据库。
- `can_update_coach_profile` 允许老板分支，或具有 coach 角色且为本人档案的分支。
- `can_update_member_personal_profile` 允许老板分支，或具有 member 角色且为本人档案的分支。
- policy 不判断当前教练、课程、停用前置或账号角色绑定一致性；后续 application 命令组合这些跨对象事实。
- selector 只访问 `Coach`、`Member` 及其 people 自有关系，不做权限授权、不查询课程，也不隐式排除停用档案。

### TDD 证据

测试接缝由任务预先确认：真实 ORM/迁移、纯 policy/rule、people selector；没有 mock 内部协作者。

1. Coach 测试先因 `apps.people.models` 不存在而退出 1；实现 Coach 与首迁移后转为 1 passed。
2. Member 测试先因无法导入 `Member` 而退出 1；扩充模型与同一首迁移后转为 2 passed。
3. policy 测试先因 `apps.people.policies` 不存在而退出 1；实现纯 policy/rule 后转为 13 passed。
4. selector 测试先因 `apps.people.selectors` 不存在而退出 1；实现局部 selector 后 people 专项合计 21 passed。

模型约束、删除语义和状态独立测试使用已经建立的真实模型接缝补充覆盖，全部直接通过。

### 验收命令与结果

工作目录为 `D:\newyoga`，全部 Python 命令使用仓库 `.venv`。

#### 结构验收（默认 SQLite 配置，不应用迁移）

| 命令 | 退出码 | 结果 |
|---|---:|---|
| `Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue` | 0 | 清除当前进程数据库覆盖 |
| `.\.venv\Scripts\python.exe backend\manage.py check` | 0 | `System check identified no issues` |
| `.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run` | 0 | `No changes detected` |
| `.\.venv\Scripts\python.exe backend\manage.py sqlmigrate people 0001` | 0 | 成功渲染 Coach/Member 表、两个状态约束及指定索引 SQL；未执行 SQL |

#### SQLite 隔离测试

| 命令 | 退出码 | 结果 |
|---|---:|---|
| `.\.venv\Scripts\python.exe -m pytest backend\tests\test_people_models.py backend\tests\test_people_policies.py -q` | 0 | `21 passed in 0.18s` |
| `.\.venv\Scripts\python.exe -m pytest backend\tests -q` | 0 | `66 passed, 1 skipped in 6.54s` |

SQLite 专项测试前后 `D:\newyoga\backend\db.sqlite3` 的 SHA-256 均为 `A8E33691C6BA2280DD88580269DBA1526BC1EE4A90270B57BB3B5A2992D4B9FF`；全量测试也输出 `local-db-unchanged=True`。

#### PostgreSQL 16 隔离测试

项目 `postgres:16-alpine` 服务状态为 healthy。只在 pytest 进程设置既有本地开发连接 URL，由 pytest-django 创建和销毁测试数据库。

| 命令 | 退出码 | 结果 |
|---|---:|---|
| people 两个测试文件，显式 PostgreSQL URL | 0 | `21 passed in 0.74s` |
| 完整 `backend\tests`，显式 PostgreSQL URL | 0 | `67 passed in 7.29s` |
| 只读查询开发库 people 表及 `test_%` 数据库 | 0 | `people_coach=absent`、`people_member=absent`、临时测试数据库数量 `0` |

测试覆盖迁移可应用、字段/空值/默认值、一个账号每类档案唯一、同一账号可各绑定一个档案、多个会员共享当前教练、未分配会员、非法状态拒绝、账号和当前教练 `PROTECT`、账号/档案状态独立、selector 关系，以及老板/教练/会员/老板加教练 policy 矩阵。

### 遗留问题

- 账号必须先有对应角色、会员不能兼任、档案解绑、当前教练分配/改派、停用前未完成课程检查均是跨对象事务规则，按任务范围留给后续 application 命令。
- 本任务在 PostgreSQL 证明迁移和普通约束可应用，但没有并发写流程，也未声明当前教练改派或停用竞争已验证。
- Coach 状态单列索引为设计指定索引；是否长期保留仍应在产生真实后台查询后用 PostgreSQL 查询计划复核。
