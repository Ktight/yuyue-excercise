# 49 媒体存储补偿事实与状态机持久化

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 48

## 目标

只在 training 持久化边界为既有媒体增加最小存储状态，并增加数据库/对象存储非原子副作用所需的基础设施事实 `MediaStorageOperation`、迁移、纯状态规则和 selector。operation 不是业务对象，不改变一课一档；本任务不访问文件、不实现命令/API/worker。

## 必读上下文

- `.scratch/backend-v1/issues/48-plan-production-media-storage.md`
- `.scratch/backend-v1/issues/37-training-record-media-persistence.md`
- `.scratch/backend-v1/issues/38-training-record-rules-selectors.md`
- `docs/architecture/data-model.md`
- `docs/architecture/testing-and-environments.md`
- `backend/apps/training/models.py`、`rules.py`、`selectors.py` 及现有迁移/模型测试

## 允许修改范围

- `backend/apps/training/models.py`
- `backend/apps/training/rules.py`
- `backend/apps/training/selectors.py`
- `backend/apps/training/migrations/0003_media_storage_operations.py`
- `backend/tests/test_media_storage_operation_models.py`
- `backend/tests/test_media_storage_operation_rules.py`
- `backend/tests/test_media_storage_operation_selectors.py`
- `backend/tests/test_training_record_models.py`（总控追加授权：仅同步新增 `storage_state` 后必然过时的媒体字段全集断言，保留原约束覆盖与其他语义）
- 本任务文件的 Progress、Answer、Comments

不得修改 application、API、配置、requirements、Compose、其他 app、map 或 docs。

## 冻结持久化事实

- `TrainingRecordMedia.storage_state` 仅 `ready` / `pending_delete`，默认 ready；这是文件可见性技术状态，不是新媒体业务类型。
- `MediaStorageOperation.operation_type` 仅 `upload_cleanup` / `delete`；`state` 仅 `pending` / `processing`。
- 保存可空 `record(PROTECT)` / `media(PROTECT)`、不可变 `storage_key`、非负 `attempts`、可空 `next_attempt_at`、稳定内部 `last_error`、created/updated。processing 时 `next_attempt_at` 同时是有限处理租约截止；过期才可重领。不得保存文件内容、永久 URL、密钥或业务审核字段。
- 数据库只承担本行可表达的不变量：upload_cleanup 的 record 非空、delete 的 record/media 非空、枚举、非负 attempts、`(operation_type, storage_key)` 唯一及每个 media 最多一个 delete operation。数据库 CHECK 不读取关联表。
- `delete.operation.record_id == media.record_id`、`operation.storage_key == media.storage_key`、media 为 pending_delete，以及这些事实在等待锁后仍成立，全部留给任务51在固定锁序内重校验并由 application/PG 竞争测试冻结；不得伪造跨表 CHECK 或 trigger。
- 成功终态不长期占行：对象清理或媒体最终删除与 operation 行删除在同一数据库事务完成。崩溃恢复只依靠未删除行，不新增通用 workflow/event/outbox 引擎。
- selector 按 `next_attempt_at/created_at/id` 选择到期工作，并对 operation ID 去重升序 `select_for_update(skip_locked=True)`（PostgreSQL）；SQLite 兼容路径仍立即求值，但不得冒充 skip-locked 并发证明。

## 红 → 绿 seam 与反例

1. 红：模型导入失败；绿：迁移后字段、枚举、索引、仅本行 null/type/state/attempt CHECK、delete media 条件唯一和 PROTECT 精确存在。
2. 红：非法 storage_state/type/state、upload 无 record、delete 无 media、负 attempts、重复 delete/type+key 可保存；绿：两库分别命中精确约束身份。跨 record、非 pending_delete、key 不一致明确不在数据库约束测试中冒充可拒绝。
3. 红：未到期 processing 被领取、重复 ID 或惰性 queryset；绿：纯规则冻结 pending 到期、expired processing 重领，selector 固定 ID 升序且 tuple 立即求值。
4. 反例：硬删唯一 operation 后仍称可恢复；把 operation 当媒体返回；给 TrainingRecordMedia 增加业务上传状态；用 SQLite 声称 `skip_locked` 安全。

## 验收

- SQLite：check、迁移漂移、迁移到空隔离库、上述三份专项。
- PostgreSQL：同样的模型/约束/selector 专项；用两个独立连接证明到期 job 的 `skip_locked` 互不重复领取，有限 lock/statement timeout、无 sleep。
- 真实 MinIO：本任务明确不调用网络；测试注入“任何存储调用即失败”的哨兵并证明纯持久化任务零调用。真实对象行为由任务 50/54 验收。

## 必读路径存在性核对

规划窗口已逐项以 `Test-Path -LiteralPath` 核对：任务48、任务37、真实文件名 `38-training-record-rules-selectors.md`、两份架构文档、training models/rules/selectors，以及三份既有 record 模型/规则/selector 测试均存在。不存在的 `38-training-record-media-rules-selectors.md` 不得写入必读清单。

## Answer

### 结果摘要

已按红→绿完成 training 持久化边界的最小媒体存储补偿事实，未实现 application command、API、worker、对象存储端口或任务50内容，未修改 map/docs/config/requirements/Compose。

### 实现

- `TrainingRecordMedia` 新增 `storage_state`，仅允许 `ready | pending_delete`，默认 `ready`；公开媒体 scope selector 只返回 ready，pending_delete 在 list/detail selector 中立即隐藏。
- 新增基础设施模型 `MediaStorageOperation`：
  - `operation_type`: `upload_cleanup | delete`
  - `state`: `pending | processing`
  - nullable `record/media`（均 `PROTECT`）、`storage_key`、非负 `attempts`、nullable `next_attempt_at`、`last_error`、created/updated
  - `(operation_type, storage_key)` 唯一、每个 media 最多一个 delete operation
  - `training_op_due_idx(state, next_attempt_at, created_at, id)`
- 数据库 CHECK 只表达本行事实。`training_op_required_refs` 对未知 operation type 保持中立，由独立类型 CHECK 精确拒绝，避免PG错误身份被组合约束抢先命中；upload_cleanup要求record，delete要求record+media。
- 明确保留给任务51的跨表反例可保存：delete operation 的 record/media record不一致、storage_key不一致、media仍ready。未增加跨表CHECK、trigger或通用workflow/outbox。
- 纯规则 `media_storage_operation_is_due`：pending在无计划时间或到期时可领；processing只有租约到期才可重领；naive时间和未知状态拒绝。
- selector：
  - operation IDs 去重、升序、`select_for_update()`、tuple立即求值；
  - 到期工作按 `next_attempt_at NULLS FIRST, created_at, id`，PostgreSQL使用 `select_for_update(skip_locked=True)`，SQLite仅兼容立即求值，不声称并发安全。
- 总控追加授权后，仅在既有 `test_training_record_models.py` 字段全集断言中加入 `storage_state`，其余既有测试语义未改。

### TDD证据

1. 模型红测首先因 `MediaStorageOperation` 无法导入失败；实现模型/迁移后转绿。
2. 规则/selector红测首先因三个公开函数无法导入失败；逐项实现后转绿。
3. PostgreSQL首次反例发现非法type同时触发required_refs，实际先报 `training_op_required_refs`；收窄组合CHECK职责后，非法type精确命中 `training_op_type_valid`，其余约束身份保持精确。
4. 对象存储零调用由网络存储哨兵覆盖：持久化创建与到期selector执行期间，任何socket connect都会立即失败，专项仍通过。本任务生产代码未导入或调用 storage port。

### 验证

- SQLite空隔离库 `C:\Users\82759\AppData\Local\Temp\newyoga-task49-46782f40c45d468190bd6d7964b9d968.sqlite3`：真实 `migrate --noinput` 应用 `training.0003_media_storage_operations`；`manage.py check` 0 issues；`makemigrations --check --dry-run` 为 `No changes detected`；初次专项 `40 passed, 1 skipped`。
- SQLite最终受影响回归：三份新增专项 + 既有record model/rules/selectors + media commands/queries，`125 passed, 1 skipped in 28.48s`；跳过仅为PG skip_locked证明。
- PostgreSQL最终随机隔离库 `ny49_24fc6fa09da54b7d89dc0f65069a0c90`：真实迁移、check、漂移通过；`43 passed, 1 skipped in 4.08s`，跳过仅为SQLite兼容声明；随机主库及Django派生测试库均清理。
- PG并发专项使用两个独立连接、真实事务、Event协调、`lock_timeout=2s`、`statement_timeout=5s`、future timeout 8s、无sleep：第一worker持有首个到期operation行锁时，第二worker通过真实skip_locked只领取第二行，结果分别为 `(first.id,)` 与 `(second.id,)`，无重复领取。
- 约束测试在两库分别精确断言命名CHECK或SQLite精确唯一列；并通过数据库内省确认全部CHECK、两个唯一约束和due索引的真实列。

### 设计决定与遗留

- `attempts` 使用 `BigIntegerField + 显式命名非负CHECK`，避免SQLite由PositiveBigInteger隐式约束抢先命中而伪称命中了显式约束；字段和数据库仍都表达非负事实。
- operation成功终态由后续任务在同一最终数据库事务硬删；本任务不新增completed历史状态。
- `storage_key`不可变、delete跨表一致性、pending_delete写入、operation租约状态迁移和锁后重校验属于任务51 application职责，本任务未越界实现。
- 真实MinIO明确不适用；由任务50/54验收。

## Comments

### 最终独立审查签字（窗口 1，2026-08-11）：通过

- `CaptureQueriesContext` 捕获真实 SQL，并精确冻结普通 due selector 的 `ORDER BY next_attempt_at ASC NULLS FIRST, created_at ASC, id ASC`；普通 locked selector 精确冻结 `ORDER BY id ASC`，同时保留乱序重复输入、去重升序和 tuple 立即求值反例。
- PostgreSQL 两个独立 worker 分别捕获自身查询，均精确要求完整三键排序及 `FOR UPDATE SKIP LOCKED`，并继续断言持锁首行和跳锁后剩余 ID 的确定结果。
- 删除显式 `id` 排序键的等效 mutation 已稳定红灯（`1 failed`、退出码 1，失败精确显示 SQL 缺少 `id`），不再依赖复合索引碰巧排序。本窗口 SQLite 定向复跑 `5 passed, 1 skipped`，退出 0；跳过项仅 PG 专项。

前次唯一 finding 已关闭，正式签字通过。

### 唯一返修最终复审（窗口 1，2026-08-11）：仍暂不通过

`created_at` 并列反例已经可杀死删除第二排序键的回退，普通 `locked_media_storage_operations` 的乱序/重复输入、ID 升序和 tuple 立即求值也未回退；PG `skip_locked` 用例同样构造了共享 `next_attempt_at` 并精确断言持锁行与剩余行结果。SQLite 定向复跑为 `5 passed, 1 skipped`，退出 0。

仍剩 1 个最小反例：**删除显式 `ORDER BY id` 后，普通与 PG 用例仍可能因数据库覆盖索引本身为 `(state, next_attempt_at, created_at, id)` 而碰巧按 ID 升序返回，现有结果断言不能保证独立变红。** 请在保留真实结果反例的同时，用可审计 SQL 接缝精确断言普通 due 与 PostgreSQL skip-locked 查询的 `ORDER BY` 依次显式包含 `next_attempt_at`、`created_at`、`id`（或提供分别删除每个排序键必红的真实 mutation 证据）。在此之前不签字。

### 独立审查结论（窗口 1，2026-08-11）：暂不通过

发现 1 项确定的测试覆盖缺口：

1. **[P2] 到期 operation 的完整固定排序缺少可杀回归的并列反例。** 生产 selector 当前按 `next_attempt_at NULLS FIRST, created_at, id` 排序，但 `test_media_storage_operation_selectors.py` 的到期排序用例只构造了 `next_attempt_at` 各不相同的记录；删除 `created_at` 与 `id` 两个 tie-breaker 后，现有测试仍会全绿。请分别补充：相同 `next_attempt_at`、不同且与 ID 顺序相反的 `created_at`；以及相同 `next_attempt_at`/`created_at`、按 ID 决胜的最小反例，并继续精确断言 tuple 立即求值及完整顺序。

其余核对通过：模型与 `0003` 迁移一致；`ready/pending_delete` 默认和命名单表 CHECK、operation 字段/枚举/引用组合/非负 attempts、两项唯一约束、两类 PROTECT、due 索引均精确；跨表一致性明确未伪造 CHECK；公开媒体 selector 只返回 ready；锁 selector 去重升序并立即求值；PG 专项代码使用独立连接、真实事务、有限 timeout、Event 且无 sleep，冻结 skip-locked 无重复领取；未发现 command/API/storage 或其他任务越界。

独立验证：使用真实 CPython 3.12 与仓库已安装依赖运行 SQLite 定向模型/规则/selector/旧模型回归，结果 `43 passed, 1 skipped`，退出 0；跳过项仅 PostgreSQL `skip_locked` 专项。当前窗口无法访问 Docker API，未把作者记录的 PostgreSQL 结果冒充为本轮复跑。修复上述唯一反例后再签字。

总控于执行中追加授权：允许对 `backend/tests/test_training_record_models.py` 的媒体字段全集断言做与 `storage_state` 一致的最小同步；不得修改其他既有测试语义。

执行窗口自检通过，待独立审查。任务49只交付持久化事实、纯规则和selector；跨表一致性及对象存储行为按冻结依赖留给任务51/50/54。

### 唯一 finding 返修（窗口 2，2026-08-11）

- 仅修改 `backend/tests/test_media_storage_operation_selectors.py`：到期 selector 现构造三层真正并列反例，精确冻结 `next_attempt_at → created_at → id`。其中相同 `next_attempt_at` 的记录让 `created_at` 顺序与 ID 顺序相反；相同 `next_attempt_at/created_at` 的记录再由 ID 决胜，并断言返回值为立即求值的 tuple 及完整顺序。删除 `created_at` 或 `id` 任一 tie-breaker 都会使测试失败。
- PostgreSQL `skip_locked` 入口同步使用真正并列数据：首个被锁 operation 由 `created_at` 而非较小 ID 决定，跳锁后剩余同时间记录由 ID 决胜；既有 locked 入口继续用乱序、重复 ID 输入精确冻结去重升序和 tuple 立即求值。未修改 selector 或任何生产实现。
- SQLite 定向：`pytest backend/tests/test_media_storage_operation_selectors.py -q --tb=short -p no:cacheprovider`，结果 `5 passed, 1 skipped in 0.34s`；跳过仅为 PostgreSQL 并发证明。
- PostgreSQL 随机隔离库 `ny49tie_97ff4b615b95457bbe459c5d5a45b7ea` 执行同一命令，结果 `5 passed, 1 skipped in 1.47s`；跳过仅为 SQLite 兼容声明。随机主库及 Django 派生测试库均已清理。

上述唯一 finding 已关闭；任务保持 `resolved`。

### 显式排序契约最终返修（窗口 2，2026-08-11）

- 仅修改 `backend/tests/test_media_storage_operation_selectors.py`：保留既有三层并列数据结果反例，同时用 `CaptureQueriesContext` 捕获真实数据库查询，并跨 SQLite/PostgreSQL 精确解析 `ORDER BY` 列序列。due selector 必须显式为 `next_attempt_at, created_at, id`；普通 locked selector 必须显式为 `id`。断言不接受复合索引碰巧返回相同数据顺序。
- PostgreSQL 两个真实 worker 分别返回各自连接捕获的 SQL；持锁与 `skip_locked` 查询都必须包含 `FOR UPDATE SKIP LOCKED`，且共同显式包含完整 `next_attempt_at, created_at, id` 排序构造。原有不同连接、事务、Event、有限 timeout、精确领取结果与并列反例全部保留。
- SQLite 定向：`pytest backend/tests/test_media_storage_operation_selectors.py -q --tb=short -p no:cacheprovider`，结果 `5 passed, 1 skipped in 0.37s`。
- PostgreSQL 随机隔离库 `ny49order_64053cc2aff84cafa510bf6c794d412b` 执行同一专项，结果 `5 passed, 1 skipped in 1.25s`。
- 等效 mutation 证据：临时 pytest 插件只把 due selector 的 `order_by(next_attempt_at, created_at, id)` 改为 `order_by(next_attempt_at, created_at)`，不修改仓库生产文件；并列数据仍可能受索引影响，但新增 SQL 契约断言稳定失败，结果 `1 failed, 5 deselected`、退出码 1，失败信息精确显示实际列缺少 `id`。

剩余唯一 finding 已关闭；未修改生产 selector、模型、迁移、其他任务或总控地图，任务保持 `resolved`。
