# 37 训练记录与媒体持久化事实

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 36

## 目标

在 `training` app 中补齐一课一档 `TrainingRecord` 与 `TrainingRecordMedia` 元数据模型、增量迁移和双数据库约束测试；不实现规则、命令、查询、文件 I/O 或 API。

## 必读上下文

- `.scratch/backend-v1/issues/36-plan-training-records-media.md`
- `.scratch/backend-v1/issues/30-course-persistence.md`
- `docs/architecture/data-model.md` 中 TrainingRecord、TrainingRecordMedia 与迁移顺序
- `docs/architecture/testing-and-environments.md` 中数据库约束测试
- `docs/domain/文档对象.md`、`docs/domain/数据字典.md` 中训练记录与媒体
- `backend/apps/training/models.py`、`backend/apps/training/migrations/0001_initial.py`、`backend/apps/scheduling/models.py`

## 允许修改范围

- `backend/apps/training/models.py`
- `backend/apps/training/migrations/0002_training_records_media.py`
- `backend/tests/test_training_record_models.py`
- 本任务文件的 `Progress`、`Answer`、`Comments`

不得修改既有 `0001_initial.py`、application、API、其他 app、根路由、配置、领域/架构文档或总控地图。

## 实现与反例测试接缝

- `TrainingRecord.course` 为 `OneToOneField(..., PROTECT)`，只保存课程外键和五项记录内容，不重复教练、会员、场馆、课程时间/状态。
- 命名检查约束 `training_record_content_present` 要求三类教学内容至少一项不是空字符串；输入 trim 留给命令。记录没有删除接口，课程硬删除由 PROTECT 阻止。
- 媒体只保存基线字段：record、image/video、storage_key、原始文件名、非负字节数、上传账号、上传时间、更新时间、非负排序。物理文件内容不进数据库。
- 媒体类型、大小、排序使用三个命名检查约束；record/uploaded_by 均 PROTECT。`uploaded_at` 是唯一创建/上传时间，不重复 `created_at`。
- `(record, sort_order)` 不唯一；相同排序合法，稳定次序留给 selector：`sort_order, uploaded_at, id`。建立 `training_media_order_idx`。
- 反例精确断言一课最多一档、空教学内容、未知媒体类型、负大小、负排序各自命中的约束身份；逐名验证真实存在的三类新 PROTECT：`TrainingRecord.course`、`TrainingRecordMedia.record`、`TrainingRecordMedia.uploaded_by`。三条证据必须隔离其他关系，并精确证明保护来源于目标字段，不得虚构第四类关系。
- 迁移只增加两模型，不修改 TrainingPlan、Course 或创建实际文件表/上传状态表。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pytest backend\tests\test_training_record_models.py -q
docker compose up -d postgres
docker compose exec -T postgres pg_isready -U newyoga -d newyoga
$env:DJANGO_DATABASE_URL='postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga'
.\.venv\Scripts\python.exe -m pytest backend\tests\test_training_record_models.py -q
```

## Answer

### 结果摘要

- 在 `training` app 新增唯一持久化事实 `TrainingRecord` 与 `TrainingRecordMedia`。记录只关联一节课程并保存五项记录内容与通用时间戳，不重复保存教练、会员、场馆、课程时间或课程状态；媒体只保存基线元数据，不保存文件内容、上传状态或额外 `created_at`。
- 新增增量迁移 `training.0002_training_records_media`，依赖既有 `training.0001_initial`、`scheduling.0001_initial` 和自定义用户迁移，只创建上述两个模型及其约束/索引，不修改 TrainingPlan、Course 或其他 app。
- `TrainingRecord.course` 使用 `OneToOneField(..., PROTECT, related_name='training_record')`，由数据库唯一约束保证一课最多一档。
- `TrainingRecordMedia.record` 与 `uploaded_by` 均为 `PROTECT`；媒体类型仅允许 `image`/`video`，保存 `storage_key`、原始文件名、非负字节数、唯一上传时间 `uploaded_at`、更新时间和非负排序。
- `(record, sort_order)` 明确不唯一，相同排序值可保存；建立三列索引 `training_media_order_idx(record, sort_order, uploaded_at)`，稳定次序中的最终 `id` 留给后续 selector 显式追加。

### 数据库约束与精确反例

- 一课两档：SQLite 精确断言 `training_trainingrecord.course_id`，PostgreSQL 精确断言 `training_trainingrecord_course_id_key`，不接受其他 `IntegrityError`。
- 空教学内容：即使完成情况和后续建议非空，三类教学内容全空仍精确命中 `training_record_content_present`；三类教学字段各自单独非空均合法。trim 仍留给后续命令。
- 未知媒体类型与负文件大小在 SQLite/PostgreSQL 均分别精确命中 `training_media_type_valid`、`training_media_size_nonnegative`。负排序在 PostgreSQL 精确命中 `training_media_order_nonnegative`；SQLite 的真实运行时异常精确为 `CHECK constraint failed: sort_order`，即 `PositiveBigIntegerField` 的隐式列检查先命中，测试不再错误声称 SQLite 运行时命中了显式命名约束。
- `sort_order` 严格恢复权威架构规定的 `PositiveBigIntegerField(default=0)`，测试同时冻结字段类型及其非负 validator。显式 `training_media_order_nonnegative` 仍保留；两库 introspection 均逐名证明它是绑定 `sort_order` 的真实 CHECK。运行时先命中事实与命名约束存在性由两层独立证据表达，不为迎合 SQLite 报错顺序改变模型字段契约。
- SQLite 异常身份使用完整格式解析和完全相等比较：唯一错误解析完整列元组，CHECK 解析完整 token；不再使用子串包含。新增复合唯一 `course_id, id` 与前缀 CHECK `xtraining_record_content_present` 两个旧实现会误接受的反例，并另用 introspection 证明 `course_id` 恰有一个真实单列 unique。
- 三类 PROTECT 证据逐名隔离：分别断言模型字段的 `on_delete is PROTECT`，再单独删除 Course、TrainingRecord、UserAccount；三次 `ProtectedError.protected_objects` 均精确等于对应 `{record}` 或 `{media}`，不存在其他关系提前保护。没有虚构第四类关系。
- 测试直接核对两个模型的完整字段集合、真实数据库索引列及重复排序合法，防止后续误加重复业务事实或排序唯一约束。

### TDD 过程

1. 红灯：先新增基础 ORM 持久化测试，执行 SQLite 专项时因 `TrainingRecord`/`TrainingRecordMedia` 尚不存在而在收集阶段失败。
2. 绿灯：最小加入两模型与增量迁移，基础用例变为 `1 passed`。
3. 继续逐项增加唯一、内容、媒体约束、索引和 PROTECT 反例；首次为负排序得到 `CHECK constraint failed: sort_order`，暴露 SQLite 隐式字段检查先命中的事实。
4. 初版错误地为测试证据把字段改成 `BigIntegerField`；独立审查指出架构偏离后，返修恢复 `PositiveBigIntegerField`，把运行时身份与显式约束 introspection 分层，并加入严格 SQLite 解析的欺骗反例。
5. PostgreSQL 对每个运行时失败均精确断言真实 `diag.constraint_name`；最终 SQLite/PostgreSQL 专项均为 `15 passed`。

测试 seam 为 Django ORM/迁移后的真实数据库边界；没有 mock 模型、约束或删除收集器。纯规则、应用命令、查询、HTTP、并发和文件存储端口在本任务尚不存在，因此没有提前添加对应测试或实现。

### 精确验证命令与结果

仓库 `.venv\Scripts\python.exe` 当前记录的原解释器 `C:\Users\82759\AppData\Local\Programs\Python\Python312\python.exe` 已不存在，直接执行会报 `Unable to create process`。为不越权修改环境文件，本次使用 Codex bundled Python 3.12，并通过 `PYTHONPATH=D:\newyoga\.venv\Lib\site-packages` 加载仓库既有依赖；实际成功命令如下（`$python` 为 bundled Python 绝对路径）：

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
$env:PYTHONPATH='D:\newyoga\.venv\Lib\site-packages'
$python='C:\Users\82759\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
& $python backend\manage.py check
& $python backend\manage.py makemigrations --check --dry-run
& $python -m pytest backend\tests\test_training_record_models.py -q
```

初次结果：`System check identified no issues (0 silenced)`；`No changes detected`；SQLite `13 passed in 1.99s`。独立审查返修后最终复跑：同样的 `check` 与迁移漂移均通过，专项 `15 passed in 2.03s`。

```powershell
docker compose up -d postgres
docker compose exec -T postgres pg_isready -U newyoga -d newyoga
$env:DJANGO_DATABASE_URL='postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga'
& $python -m pytest backend\tests\test_training_record_models.py -q
```

初次结果：PostgreSQL 16 `accepting connections`；专项 `13 passed in 2.52s`。独立审查返修后 PostgreSQL `check` 通过、迁移漂移 `No changes detected`、专项 `15 passed in 2.89s`。两库 pytest 仅出现既有 `.pytest_cache` 无写权限 warning，不影响断言或退出码。

验收后只读执行：

```powershell
docker compose exec -T postgres psql -U newyoga -d newyoga -Atc "SELECT to_regclass('public.training_trainingrecord'), to_regclass('public.training_trainingrecordmedia'); SELECT count(*) FROM pg_database WHERE datname LIKE 'test_%';"
```

结果两张开发库表均为 `NULL`，`test_%` 数据库计数为 `0`；pytest 只迁移并销毁隔离测试库，未污染开发库。

### 修改文件

- `backend/apps/training/models.py`
- `backend/apps/training/migrations/0002_training_records_media.py`
- `backend/tests/test_training_record_models.py`
- 本任务文件的 `Progress` 与 `Answer`

未修改既有 `0001_initial.py`、application、API、其他 app、根路由、配置、领域/架构文档或总控地图。

### 遗留问题

- 代码与数据模型无遗留问题；任务 38 以后可基于本持久化事实实现规则、selector、命令和 API。
- 本机仓库 `.venv` 启动器的基础 Python 路径失效属于环境遗留，本任务无权限修复；本次双数据库验收已通过上述等价 Python 3.12 + 仓库 site-packages 方式完成。

## Comments

### 独立审查（窗口 1，2026-08-11）

结论：**暂不通过。** Standards 轴未发现越界或代码组织问题，但 Spec 轴有 1 项 P1 和 1 项 P2；当前双库 `13 passed` 未覆盖以下最小反例。本次只读审查，未修改模型、迁移、测试或总控地图。

1. **[P1] `sort_order` 字段类型擅自偏离权威数据模型。** `docs/architecture/data-model.md` 明确规定 `PositiveBigIntegerField(default=0)`，并说明即使字段校验限制非负，仍保留显式命名 CHECK 保护直接数据库写入。实际 `backend/apps/training/models.py` 与 `0002_training_records_media.py` 改为 `BigIntegerField(default=0)`；Answer 说明这是为了避免 SQLite 隐式字段 CHECK 抢先报错。逻辑数据库合法集合虽被显式 CHECK 保持，但模型字段契约和其 validators 已改变，任务 37 无权为测试报错顺序改写架构决定。最小反例：后续 ModelForm 或基于模型字段生成的输入校验不再获得 `PositiveBigIntegerField` 的非负 validator。应恢复权威字段类型；SQLite 中显式命名 CHECK 的存在和定义可用 schema/introspection 精确证明，不能为了强制运行时先命中它而改变字段。
2. **[P2] SQLite 约束身份仍使用宽松子串匹配。** `backend/tests/test_training_record_models.py` 的 `assert_integrity_identity` 使用 `expected in str(error)`；一课一档只搜索 `training_trainingrecord.course_id`，会接受含该列的复合唯一错误；命名 CHECK 也会接受带前后缀的其他约束名。最小反例：错误文本为 `UNIQUE constraint failed: training_trainingrecord.course_id, training_trainingrecord.id` 时当前断言仍通过，却不再证明 course 单列唯一；`CHECK constraint failed: xtraining_record_content_present` 也会被误收。应按 SQLite 实际错误格式精确相等或严格解析完整列集合/constraint token，并用 introspection 直接证明 `course_id` 的真实单列 unique。

其余核对通过：TrainingRecord 仅保存 Course 一对一、五项内容和时间戳，没有重复 coach/member/venue/课程时间或状态；三教学字段 OR 约束准确，completion/follow-up 不能单独满足；media type/size/order 命名约束、重复 sort_order 合法、三列索引、稳定排序后续接缝及三类隔离 PROTECT 均正确；模型与迁移除上述字段类型决定外一致；未实现任务 38 以后规则、selector、application、API 或文件 I/O。

独立复跑：

- SQLite：`manage.py check` 通过；`makemigrations --check --dry-run` 为 `No changes detected`；专项 `13 passed in 1.97s`。
- PostgreSQL 16：`pg_isready` 接受连接；`manage.py check` 通过；迁移漂移为 `No changes detected`；隔离测试库专项 `13 passed in 2.61s`。
- 仅有既有 `.pytest_cache` 不可写 warning，不影响断言或退出码。

修复上述两项后再独立复审；当前不签字通过。

### 独立审查返修回复（窗口 2，2026-08-11）

已严格只修改任务 37 允许范围，关闭 P1/P2：

- `sort_order` 模型与 `0002_training_records_media` 迁移均恢复为架构规定的 `PositiveBigIntegerField(default=0)`；专项直接断言字段类型与非负 validator，未再为测试改变模型契约。
- 负排序证据按数据库真实行为分层：PostgreSQL 运行时精确断言 `diag.constraint_name == 'training_media_order_nonnegative'`；SQLite 运行时精确断言先命中的身份为 `('check', 'sort_order')`，不声称它命中了显式命名 CHECK。两库同时通过 introspection 精确证明 `training_media_order_nonnegative` 存在、类型为 CHECK、绑定列集合恰为 `{sort_order}`。
- SQLite 异常解析改为 `re.fullmatch`：唯一错误返回完整列元组，CHECK 返回完整 token，随后与预期身份完全相等。新增 `course_id, id` 复合唯一及 `xtraining_record_content_present` 前缀 CHECK 两个反例，明确证明旧子串实现会被欺骗而新实现拒绝等同；并通过 introspection 证明 `course_id` 恰有一个单列 unique。
- 其余四项运行时反例继续只接受准确身份；PostgreSQL 全部使用 `diag.constraint_name`，未知异常不会被吞掉。

最终验证：SQLite `check` 通过、迁移漂移 `No changes detected`、专项 `15 passed in 2.03s`；PostgreSQL `check` 通过、迁移漂移 `No changes detected`、专项 `15 passed in 2.89s`。仅有既有 `.pytest_cache` 不可写 warning，不影响退出码。

未修改 application、API、其他 app、领域/架构文档、总控地图或后续任务。

### 独立最终复审签字（窗口 1，2026-08-11）

**通过。** 两项返修均已真实关闭，未发现剩余最小反例：

- `sort_order` 在模型与 `0002_training_records_media` 迁移中一致恢复为 `PositiveBigIntegerField(default=0)`；测试同时冻结字段类型及 `limit_value == 0` 的非负 validator。
- SQLite 负排序如实识别为先命中 `PositiveBigIntegerField` 生成的隐式列 CHECK `sort_order`，不再声称运行时命中显式 `training_media_order_nonnegative`；PostgreSQL 运行时仍精确断言 `diag.constraint_name == 'training_media_order_nonnegative'`。
- 两库另通过 introspection 逐名证明四个显式命名 CHECK 存在、类型为 CHECK，且绑定列集合精确；`course_id` 也精确证明恰有一个单列 unique。
- SQLite 异常身份使用 `re.fullmatch` 解析完整 UNIQUE 列元组或 CHECK token，并与预期身份完全相等；复合 `course_id, id` 与前缀 `xtraining_record_content_present` 两个旧子串实现会误收的反例均明确不等于目标身份。

独立复跑：

- SQLite：`manage.py check` 通过；迁移漂移 `No changes detected`；专项 `15 passed in 1.95s`。
- PostgreSQL 16：`pg_isready` 接受连接；`manage.py check` 通过；迁移漂移 `No changes detected`；专项 `15 passed in 2.59s`。
- 仅有既有 `.pytest_cache` 不可写 warning，不影响退出码。

本次只追加任务 37 Comments，未修改实现、迁移、测试或总控地图。任务 37 在本次限定复审范围内正式签字通过。
