# 14 场馆持久化基础

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 12

## 目标

实现 `venues` 应用拥有的 `Venue` 模型、首迁移，以及场馆自身规则、策略和选择器；不实现跨对象命令或 HTTP API。

## 必读上下文

- `.scratch/backend-v1/issues/12-plan-accounts-people-venues.md`
- `docs/architecture/data-model.md` 中 Venue
- `docs/architecture/backend-boundaries.md` 中持久化应用边界
- `docs/domain/数据字典.md` 中场馆
- `docs/domain/权限矩阵.md` 中场馆权限
- `backend/apps/venues/`

## 允许修改范围

- `backend/apps/venues/models.py`
- `backend/apps/venues/rules.py`
- `backend/apps/venues/policies.py`
- `backend/apps/venues/selectors.py`
- `backend/apps/venues/migrations/0001_initial.py`
- `backend/tests/test_venue_models.py`
- `backend/tests/test_venue_policies.py`
- 本任务文件的 `Progress`、`Answer`

不得修改 `application`、API、人员、账号、总控地图或领域/架构文档。

## 实现与测试接缝

- 字段、唯一性、状态值和删除语义严格采用数据模型设计。
- 模型不查询课程；教练/会员的课程派生可见性及“未完成课程阻止停用”留给后续应用命令接缝。
- `rules.py` 只放纯判断，`policies.py` 只表达场馆用例授权，`selectors.py` 只查询 venues 拥有的数据。
- 测试覆盖迁移可应用、约束、状态和策略矩阵；测试数据库必须隔离，不得运行仓库本地 SQLite 的 `migrate`。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe backend\manage.py sqlmigrate venues 0001
.\.venv\Scripts\python.exe -m pytest backend\tests\test_venue_models.py backend\tests\test_venue_policies.py -q
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

## Answer

已确认任务 12 为 `resolved`，并完成场馆持久化基础；未修改 `application`、API、其他资源、`map.md`、领域文档或架构设计。

### 结果摘要

- 新增 `Venue` 模型和 `venues.0001_initial`：名称最大 200、地址和定位信息最大 500、联系方式最大 100；定位信息和联系方式默认空字符串；名称明确不唯一。
- 场馆状态仅允许 `active`、`disabled`，数据库检查约束名为 `venues_venue_status_valid`，状态索引名为 `venues_venue_status_idx`。
- 保留数据模型约定的删除边界：本任务没有提供硬删除命令；未来历史课程引用的 `PROTECT` 由课程模型拥有，不在 venues 中反向创建课程依赖。
- `rules.py` 仅包含支持状态的纯判断。
- `policies.py` 以纯角色代码集合表达权限矩阵：老板可管理并查看全部；老板＋教练继承老板权限；教练和会员仅得到 `course_linked` 查看范围；无角色或未知角色无权限。policy 不查询账号、课程或数据库。
- `selectors.py` 只提供按 ID 获取场馆和按可选状态查询场馆，不导入或查询其他业务应用。
- 按任务预先约定的模型、纯 policy 和 selector 接缝完成红→绿测试；没有增加课程派生可见性或“未完成课程阻止停用”实现。

### 改动文件

- `backend/apps/venues/models.py`
- `backend/apps/venues/rules.py`
- `backend/apps/venues/policies.py`
- `backend/apps/venues/selectors.py`
- `backend/apps/venues/migrations/0001_initial.py`
- `backend/tests/test_venue_models.py`
- `backend/tests/test_venue_policies.py`
- `.scratch/backend-v1/issues/14-venue-persistence.md`

### 验证

所有 pytest 命令均使用 pytest-django 创建的隔离测试数据库；没有对仓库 `backend/db.sqlite3` 或本地 PostgreSQL 开发库执行 `migrate`。

SQLite（先移除 `DJANGO_DATABASE_URL`）：

- `backend\manage.py check`：退出码 0，`System check identified no issues`。
- `backend\manage.py makemigrations --check --dry-run`：退出码 0，`No changes detected`。
- `backend\manage.py sqlmigrate venues 0001`：退出码 0；SQL 包含 `venues_venue`、`venues_venue_status_valid` 和 `venues_venue_status_idx`。
- 目标测试：退出码 0，`23 passed`。
- 全量 `backend\tests`：退出码 0，`52 passed, 1 skipped`；跳过项为既有 PostgreSQL 专用版本检查。

PostgreSQL 16.14（容器状态 `healthy`，连接目标脱敏为 `postgresql://newyoga:***@127.0.0.1:54329/newyoga`）：

- `backend\manage.py check`：退出码 0。
- `backend\manage.py makemigrations --check --dry-run`：退出码 0，`No changes detected`。
- 目标测试：退出码 0，`23 passed`。
- 全量 `backend\tests`：退出码 0，`53 passed`。

PostgreSQL 测试库成功应用 `venues.0001_initial`，约束、迁移记录、状态矩阵、策略矩阵及 selector 行为均通过。无遗留阻塞；课程派生可见性、停用命令和历史课程 `PROTECT` 验收明确留给后续任务。
