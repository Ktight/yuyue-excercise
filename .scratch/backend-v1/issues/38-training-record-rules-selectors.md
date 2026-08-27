# 38 训练记录与媒体纯规则及 selector

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 37

## 目标

在 training 所属边界建立训练记录内容、查看/维护权限纯规则，以及记录/媒体作用域和固定顺序锁定 selector；不创建应用命令、文件端口或 API。

## 必读上下文

- `.scratch/backend-v1/issues/36-plan-training-records-media.md`
- `.scratch/backend-v1/issues/37-training-record-media-persistence.md`
- `.scratch/backend-v1/issues/31-course-rules-selectors.md`
- `docs/architecture/backend-boundaries.md` 中 rule/policy/selector 边界
- `docs/architecture/api-auth-permissions.md` 中记录/媒体作用域与停用历史
- `docs/architecture/transactions-concurrency.md` 中训练锁序
- `docs/domain/权限矩阵.md`、`docs/domain/业务规则.md` 中记录与媒体规则
- `backend/apps/training/rules.py`、`policies.py`、`selectors.py` 及 scheduling 现有规则/selector

## 允许修改范围

- `backend/apps/training/rules.py`
- `backend/apps/training/policies.py`
- `backend/apps/training/selectors.py`
- `backend/tests/test_training_record_rules.py`
- `backend/tests/test_training_record_selectors.py`
- 本任务文件的 `Progress`、`Answer`、`Comments`

不得修改模型/迁移、application、API、scheduling/people/accounts 文件、根路由、领域/架构文档或总控地图。

## 实现与反例测试接缝

- 内容规则 trim 五个输入，但只以动作教学/运动思路/饮食指导至少一项非空作为合法条件；完成情况或后续建议单独非空仍非法。
- 纯 policy 表达 owner 全量只读、课程 coach 与 member 的对象作用域；写入只允许正常账号、具有 coach 角色、绑定且确为课程教练、教练在职。owner+coach 只有完整 coach 分支通过才可写。
- 课程已开始才可创建记录；未取消才可创建/修改记录和管理媒体。已结束仍可长期修改；未来、取消、停用教练均拒绝写。
- 停用 coach/member 仅保留自己的 finished/cancelled 历史读取；active coach/member 按课程关系读取。媒体 scope 必须复用记录 scope，不复制另一套授权过滤。
- selector 提供按课程/记录作用域读取、课程是否已有记录、记录/媒体稳定列表，以及记录和媒体按 ID 去重升序立即求值的 `select_for_update()`；不自行开事务或采样 now。
- 媒体稳定顺序为 `sort_order, uploaded_at, id`，允许重复 sort_order；媒体详情必须同时约束 record_id，防止跨记录 ID 穿透。
- 反例覆盖 owner/coach/member/owner+coach、当前/原教练、active/disabled、future/in-progress/finished/cancelled、他人 ID 隐藏、同排序稳定次键及惰性锁回退。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe -m pytest backend\tests\test_training_record_rules.py backend\tests\test_training_record_selectors.py -q
docker compose up -d postgres
docker compose exec -T postgres pg_isready -U newyoga -d newyoga
$env:DJANGO_DATABASE_URL='postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga'
.\.venv\Scripts\python.exe -m pytest backend\tests\test_training_record_rules.py backend\tests\test_training_record_selectors.py -q
```

## Answer

### 结果摘要

已在 `training` 所属边界完成训练记录内容纯规则、记录/媒体查看与维护 policy、真实 ORM 作用域和锁定 selector；没有实现 application 命令、HTTP API、存储端口或事务协调器。

- 新增不可变 `TrainingRecordContent` 与 `normalize_training_record_content`：统一 trim 五项文本，仅动作教学、运动思路、饮食指导三项中的至少一项非空才合法；完成情况或后续建议不能单独满足规则。
- 新增记录查看 policy：正常账号前提下 owner 全量只读；coach/member 仅课程关系范围；停用教练/会员只保留 finished/cancelled 历史。owner+coach 的 owner 读取并集不改变写入边界。
- 新增记录创建/维护 policy：只有账号正常、具有 coach 角色、已绑定教练档案、档案在职且确为课程教练时可写；cancelled 永远拒绝，创建还要求 aware `now >= starts_at`，开始点精确允许，finished 仍可长期维护。owner-only、member 和 owner+coach 的非本人课程均不能借角色绕过。
- selector 提供课程单例记录存在性/读取、记录与媒体的 `select_for_update()` 锁定入口、记录列表/详情/课程子资源作用域、媒体列表/详情作用域。锁 selector 对 ID 去重、升序并返回立即求值 tuple，不开启事务或采样当前时间。
- 记录 scope 复用已验收的 Course scope：owner 全部；active coach/member 按课程关系；disabled coach/member 仅 finished/cancelled；账号停用返回空 scope。原教练在会员改派后仍因历史 Course.coach 关系保留自己课程记录作用域。
- 媒体列表和详情严格从记录 scope 派生；详情同时约束 `record_id` 与 `media_id`，范围外或跨记录 ID 返回 `None`，为 application 的统一 404 语义提供接缝。排序固定为 `sort_order, uploaded_at, id`，允许相同 sort_order。

### TDD 证据

预先确认的测试接缝是公开纯函数与真实 Django ORM selector；测试未 mock ORM、锁或内部协作者。

1. 规则切片先新增 `test_training_record_rules.py`，使用 bundled Python 执行时在收集阶段红灯：`ImportError: cannot import name 'can_create_training_record'`。最小增加内容值对象、规范化规则和三个 policy 后转绿：`23 passed`。
2. selector 切片先新增 `test_training_record_selectors.py`，在收集阶段红灯：`ImportError: cannot import name 'has_training_record'`。最小增加存在性、作用域及锁定 selector 后转绿：初次 `10 passed`；补入“会员改派后原课程教练仍有全部课程生命周期记录作用域”反例后两个专项合计 `34 passed`。
3. 反例覆盖 owner/coach/member/owner+coach，active/disabled 账号与档案，future/in-progress/finished/cancelled，当前关系变化、范围外详情、跨记录媒体 ID、重复排序及三次稳定次键。

### 修改文件

- `backend/apps/training/rules.py`
- `backend/apps/training/policies.py`
- `backend/apps/training/selectors.py`
- `backend/tests/test_training_record_rules.py`
- `backend/tests/test_training_record_selectors.py`
- 本任务文件的 `Progress` 与 `Answer`

未修改模型/迁移、application、API、scheduling/people/accounts 源码、媒体存储端口、根路由、总控地图或领域/架构文档。

### 验证命令与结果

仓库 `.venv\Scripts\python.exe` 仍指向不存在的 `C:\Users\82759\AppData\Local\Programs\Python\Python312\python.exe`；按任务原命令首次执行真实失败，退出 1，输出 `Unable to create process`。未改写或重建虚拟环境。

后续使用 Codex bundled CPython，并以 `PYTHONPATH=D:\newyoga\.venv\Lib\site-packages` 加载仓库现有 Django/pytest/psycopg 依赖：

| 环境/验证 | 结果 |
|---|---|
| SQLite `backend/manage.py check` | 退出 0；`System check identified no issues` |
| SQLite 任务专项 | 退出 0；`34 passed in 0.28s` |
| SQLite 既有训练规划回归 + 任务专项 | 退出 0；`71 passed in 0.45s` |
| `docker compose up -d postgres` | 首次受 sandbox/Docker daemon 权限阻止；按批准流程执行后退出 0，容器 Running |
| PostgreSQL `pg_isready` | 退出 0；`accepting connections` |
| PostgreSQL `backend/manage.py check` | 退出 0；无系统检查问题 |
| PostgreSQL 任务专项（pytest 隔离测试库） | 退出 0；`34 passed in 0.97s` |

pytest 仅报告既有 `.pytest_cache` 无写权限 warning，不影响断言或退出码。PostgreSQL 只由 pytest 创建/清理隔离测试库，没有在本地开发数据库上运行 migrate。

### 设计决定与遗留问题

- 记录列表稳定顺序为 `course.starts_at DESC, record.id DESC`；媒体列表严格使用架构规定的 `sort_order, uploaded_at, id`。
- training 记录 scope 以 `scheduling.courses_for_scope()` 为唯一课程可见范围来源，媒体再以记录 scope 为唯一来源，避免列表、详情和嵌套媒体复制授权条件。
- 锁 selector 只返回立即求值对象，不负责事务、授权、错误转换或隐式时钟；固定跨类型锁序由后续命令显式调用这些 selector 保证。
- 本任务双数据库测试证明普通 selector 语义、稳定排序和返回形态；不以 SQLite 或本任务普通 PostgreSQL 专项宣称真实行锁等待、竞争终态或无死锁。目标行阻塞及并发结论按规划留给任务 43。
- 唯一环境遗留是仓库 `.venv` 启动器的基础 Python 路径失效；实现和双数据库专项已通过 bundled CPython 加载仓库既有依赖完成验证。

## Comments

### 独立审查签字（窗口 1，2026-08-11）

**通过。** Standards 与 Spec 双轴均未发现确定 finding 或最小反例：

- 五项内容统一 trim；只有动作教学、运动思路、饮食指导至少一项非空才合法，完成情况/后续建议不能单独满足。
- disabled account 先整体拒绝读取；owner 全量只读，coach/member 严格按 Course 关系；owner+coach 读取取并集，但写入必须完整满足 coach 角色、账号正常、已绑定档案、档案在职、确为课程教练且课程未取消。
- 创建精确要求 aware `now >= starts_at`；future 拒绝，开始边界、in-progress、finished 可创建/维护，cancelled 拒写。会员改派后，原课程教练仍按历史 `Course.coach` 保留自己课程的记录/媒体作用域；停用 coach/member 仅保留 finished/cancelled 历史。
- record list/detail/course 子资源统一复用 `courses_for_scope()`；媒体再从 record scope 派生，详情同时约束 `record_id`/`media_id`。隐藏记录、他人 ID 和跨 record media ID 均返回 `None`，为 application 的 404 优先提供正确接缝。
- 记录排序固定为 `-course.starts_at, -record.id`；媒体排序为 `sort_order, uploaded_at, id`，重复 sort_order 与相同 uploaded_at 下仍稳定。
- `locked_training_records` 与 `locked_training_record_media` 位于 training 事实所属 app，输入 set 去重、ID 升序、SQL `order_by('id')`，并以 tuple 立即求值；不自行开启事务、不采样 now。真实 PostgreSQL 阻塞证明按规划留给任务 43，本任务没有用普通测试冒充并发签字。
- 未创建 application 命令、API、存储端口，未修改模型/迁移、其他 app 或根路由。

独立复跑：

- SQLite `manage.py check`：通过；任务专项加既有训练规划必要回归：`71 passed in 0.53s`。此前一次命令误写不存在的测试文件名而在收集前退出 1，纠正为仓库真实文件后完整通过，不属于实现 finding。
- PostgreSQL 16 `pg_isready`：接受连接；`manage.py check`：通过；任务专项：`34 passed in 1.12s`。
- 仅有既有 `.pytest_cache` 不可写 warning，不影响断言或退出码。

本次只追加任务 38 Comments，未修改实现、测试或总控地图。任务 38 在本次限定审查范围内正式签字通过。
