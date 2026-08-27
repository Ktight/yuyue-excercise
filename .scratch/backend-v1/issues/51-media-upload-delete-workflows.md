# 51 媒体上传、删除与持久补偿重试用例

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 49, 50

## 目标

通过现有 training application 公开边界实现上传、删除和补偿重试的事务协调。只 mock 对象存储系统 seam，不 mock 自有 command/selector/ORM；不实现 HTTP、OpenAPI 或生产调度器。

## 必读上下文

- 任务 48、49、50
- 任务 39、41、43
- `docs/architecture/backend-boundaries.md`
- `docs/architecture/testing-and-environments.md`
- 当前 training command/selector、storage Interface 与 operation 模型

## 允许修改范围

- `backend/application/commands/training.py`
- `backend/application/media_storage_workflows.py`（可新增）
- `backend/apps/training/management/commands/retry_media_storage.py`（可新增）
- `backend/tests/test_training_media_commands.py`
- `backend/tests/test_media_storage_workflows.py`
- `backend/tests/test_media_storage_retry_command.py`
- 本任务文件的 Progress、Answer、Comments

不得修改模型/迁移、查询、API、配置、Adapter、Compose、requirements、map 或 docs。

## 精确工作流

### 上传

1. 第一事务按既有 Account→Course→Coach→TrainingRecord 锁序重校验 writer/status；在记录锁下校验全部 media（含 pending_delete）+ 未完成 upload intent 小于配置数量，生成 UUID key，创建 `upload_cleanup/processing` operation 与有限 `next_attempt_at` 租约，提交。
2. 事务外用 storage.put 流式写对象。
3. 第二事务重新锁定 operation→账号/课程/教练/记录，重校验绑定/状态和数量，创建唯一 TrainingRecordMedia，并删除 operation；只有该事务提交后返回成功。
4. put 失败：operation 回到 pending、增加 attempts/next_attempt_at；上层唯一稳定结果为 HTTP 503 / `media_storage_unavailable`。put 成功但第二事务发生任何数据库 finalize `DatabaseError`：operation 不丢，统一转换为 503 / `media_persistence_unavailable`；到期恢复器删除前必须先查询该 key 是否已被 ready/pending_delete Media 有效引用：已引用则只完成 operation，未引用才幂等 delete 对象。不得误删有效媒体，也不得返回 201/500 或创建假媒体行。

### 删除

1. 第一事务按既有固定锁序及 media ID 升序重校验，在同一事务把 media 标为 pending_delete 并创建唯一 `delete/processing` operation，保留行/key，提交；随后所有 scope 查询立即隐藏该 media。
2. 事务外幂等 storage.delete，`NoSuchKey` 视成功。失败则 operation 回 pending 并记录 attempts/next_attempt_at，媒体仍 pending_delete 且 key 不变，返回 `media_storage_unavailable`，不得返回 204。
3. 对象删除成功后，新事务删除 operation 再删除 media。最终事务发生任何数据库 finalize `DatabaseError` 时唯一稳定结果为 503 / `media_persistence_unavailable`；processing 租约到期可重试幂等 delete（NoSuchKey 成功）并再次 finalize，不得返回 204/500。
4. 同媒体并发 DELETE 只有一个 storage 调用；另一方得到精确 `media_operation_in_progress`，或在首方完成后 scope 404。不得宽泛接受双方成功。

### Worker

- 每批有限条数，claim lease 后事务外调用存储；过期 processing 可重领，未过期不可；失败增加 attempt、保存中性 error code、指数退避有上限；单 job 失败不阻断同批其他 job。
- upload_cleanup 的 pending/expired processing 先查有效 media key 引用再决定只完成或幂等 delete；delete pending/expired processing 做幂等 delete 后数据库 finalize。进程崩溃后事实仍可重放。

## 红 → 绿 seam 与反例

- 四个用户可观察 seam 中先完成 application 层上传成功 DTO、删除成功、稳定失败与重试最终事实。
- 红：DB finalize 失败后对象无 key 可追；绿：operation 保留，重试删除后对象/operation/media 终态精确。
- 红：delete 存储失败先删行或吞 on_commit；绿：行/key/排序原样、storage_state=pending_delete、operation pending、查询隐藏、错误精确。
- 红：两个并发上传绕过数量、双 delete 双调 port、等待锁后账号/教练/课程变化仍写；绿：真实锁后重校验和精确双方结果。
- 红：delete operation 指向跨 record media、media 非 pending_delete 或 operation key 与 media key 不一致仍调用存储；绿：固定锁序后逐项重校验，稳定拒绝且 port 零调用。这些是应用不变量，不声称由数据库 CHECK 保证。
- 即使 HTTP upload handler 已流式限流，application 仍对传入的实际 file_size 做防御校验：ValidationError code `media_file_too_large`（HTTP 明确映射413），且不得创建 intent/调用 port。数量超限冻结为 ConflictError `media_limit_reached`（HTTP 409）；数据库 finalize 使用安全 ApplicationError/ConflictError code `media_persistence_unavailable`（HTTP 明确映射503，与普通409分开）。不得接受同场景二选一，也不得为此扩张通用错误层。
- 反例：把原始文件名放 key；用客户端 media_type；unknown IntegrityError 转成业务冲突；worker 无限循环/无 lease；测试 mock ORM 或 selector。

## 验收

- SQLite：公开命令、补偿状态和 worker 普通失败/回滚专项。
- PostgreSQL：独立连接、真实锁、屏障和有限 timeout 验证同记录数量竞争、同 media 双删、上传 finalize vs 停用、worker 双领取；断言两方结果、port 次数和完整 DB 终态。
- 真实 MinIO：本任务不以 fake 代替最终证据；另跑最小 upload→DB 故障→worker cleanup、delete 首次失败（可控代理/adapter seam）→重试、bucket 前缀零残留。若不能真实制造 MinIO 失败，保留给任务54，不得伪造通过。

## Answer

### 结果摘要

已按任务冻结 seam 完成媒体上传、删除、持久补偿重试和有限管理命令。对象存储只在 `FileStoragePort` 边界以 fake 替换；未修改模型/迁移、query、API、OpenAPI、配置、Adapter、Compose、requirements、任务52、docs 或总控地图。

### 实现

- `upload_training_record_media`：严格校验实际 `file_size`、配置 MIME 白名单、JPEG/PNG/WebP/MP4/QuickTime magic 与声明一致、非空原始文件名；key 仅为 `training-records/<record_id>/<uuid4.hex>`，不含原始文件名。第一事务按既有 Account→Course→Coach→TrainingRecord 锁序重校验并在记录锁下计算全部媒体（含 pending_delete）和未完成 upload intent，创建 processing cleanup intent；事务外 `put`；第二事务锁 operation 后重新走 writer/status/数量校验，创建 ready media 并删除 intent。
- put 失败稳定 `media_storage_unavailable`，intent 转 pending、attempts+1、保存中性 code 和有上限指数退避；DB finalize `DatabaseError` 稳定 `media_persistence_unavailable`，对象 key 仍由 processing intent 持久追踪，绝不返回假成功。
- `delete_training_record_media`：第一事务锁后将 media 改为 `pending_delete` 并创建 processing delete operation；事务外幂等 delete；成功后同一最终事务先删 operation 再删 media。存储失败稳定 `media_storage_unavailable` 且行/key/order与 pending operation 保留；finalize DB 失败稳定 `media_persistence_unavailable` 并保留可重放事实。
- 原请求保存初始 `next_attempt_at` 租约值，finalize 必须匹配；worker 续租后迟到请求不能再写，关闭 upload/delete 与恢复器之间的 TOCTOU。既有 metadata 写入口也拒绝占用 active cleanup key，避免有效 key 被补偿误删。
- `retry_due_media_storage_operations` 每批有限领取；复用任务49的 due/skip_locked selector，续 processing 租约后在事务外调用存储。upload_cleanup 先检查 ready/pending_delete 的有效 key 引用：有引用只删 operation、零存储调用；无引用才幂等删除。delete 在存储调用前锁后精确重校验 record/media/key/pending_delete，任一不一致记录 `media_operation_invalid` 且 port 零调用。单 job 存储失败增加 attempts/退避但不阻断同批后续 job。
- 新增 `retry_media_storage --batch-size`；参数和未配置路径在构造 S3 Adapter 前 fail closed，Adapter 惰性导入。管理命令测试通过外部存储 port fake 调用真实 workflow/ORM，不 mock 自有命令、selector 或 ORM。

### TDD 与反例

- 首轮上传/删除/worker 服务测试 9 项转绿；管理命令红测发现模块导入时提前加载 boto3，改为配置校验后惰性导入后转绿。
- 覆盖：上传成功、put失败、上传/删除 DB finalize 失败、MIME伪造、大小和数量前置拒绝、删除失败隐藏事实、delete重试最终化、有效key防误删、跨表 record/key/state 反例零port、过期/未过期租约、批内首job失败不阻断后续、管理命令真实 workflow。
- PostgreSQL 四项真实并发：同记录数量上限竞争只有一个 put/一条 media；同 media 双删只有一个 storage 调用且另一方 `media_operation_in_progress`；两个 worker 通过真实 `skip_locked` 只领取一次；上传 put 后 finalize 与公开账号停用竞争，以独立 backend PID、`pg_blocking_pids`、Event、`lock_timeout=5s`、`statement_timeout=8s` 和 future timeout 证明 finalize 真等待并在锁后得到 `permission_denied`，对象 cleanup intent 保留。无 sleep、无 mock 行锁。

### 修改文件

- `backend/application/commands/training.py`
- `backend/application/media_storage_workflows.py`
- `backend/apps/training/management/__init__.py`
- `backend/apps/training/management/commands/__init__.py`
- `backend/apps/training/management/commands/retry_media_storage.py`
- `backend/tests/test_media_storage_workflows.py`
- `backend/tests/test_media_storage_retry_command.py`
- 本任务文件

### 验证

- SQLite：任务51专项 + 既有任务41媒体命令回归，`61 passed, 4 skipped in 23.66s`；跳过仅四项 PostgreSQL 并发。`manage.py check` 为 0 issues；`makemigrations --check --dry-run` 为 `No changes detected`。
- PostgreSQL 16 唯一隔离库 `ny51_c43ef95656d4463eb392caedfb8db9ed`：相同组合 `65 passed in 29.73s`；check 0 issues；迁移漂移为 `No changes detected`。
- PostgreSQL 并发专项在最终组合中全部执行，无 skip；此前单独复跑 workflow 为 `13 passed`，修正测试隔离前提后稳定通过。

### 遗留

- 本任务未用 fake 冒充真实 MinIO 故障。真实 upload→DB故障→cleanup、可控 delete 首败→重试和 bucket prefix 零残留仍按任务冻结留给任务54三系统验收。
- HTTP multipart 流式 upload handler、Session/CSRF、错误状态映射与 OpenAPI 属于任务53；本任务仅在 application 对已传入的实际 file_size 再做防御校验。

## Comments

### 最终独立审查签字（窗口 1，2026-08-11）：通过

- `_media_operation_advisory_key` 仅接受真实 `int` 且范围为 `1..2^63-1`，映射为 `-operation_id`；该映射在完整正 BigAutoField/signed-bigint ID 范围内单射、不溢出，并在执行 SQL 前拒绝 bool、零、负数、`2^63`、字符串和浮点。
- PostgreSQL SQL 已完全移除 `hashtextextended`，取得、尝试与释放均使用同一精确 bigint key 调用 `pg_advisory_lock` / `pg_try_advisory_lock` / `pg_advisory_unlock`；仓库中未发现其他 advisory-key 域占用该负 ID 映射。
- 真实 PG 反例创建两个实际 operation 并使用独立连接证明：持有 first 时 second 可立即取得、同一 first 不可取得；释放后 first 可重新获取，并精确断言两个 operation 的 key 不同。前次 key 碰撞 finding 已关闭，既有完整 in-flight fencing、同连接 finally 与连接关闭恢复证据未回退。
- 独立 SQLite 定向复跑 `76 passed, 11 skipped`，退出 0；11项 skip 均为 PostgreSQL-only。`manage.py check` 为 0 issues；`makemigrations --check --dry-run` 为 `No changes detected`。PostgreSQL最新执行数字与真实测试结构已静态核对，本窗口仍未冒充不可访问 Docker 环境的复跑。

任务51所有独立审查 finding 均已关闭，正式签字通过。仅更新本任务 Comments，未修改源码、测试或 map。

### Advisory-lock 唯一 finding 最终复审（窗口 1，2026-08-11）：仍不通过

仍剩 1 个最小问题：

1. **[P2] PostgreSQL advisory lock key 不是无碰撞映射。** `_media_operation_barrier` 将唯一 `operation_id` 拼成 `newyoga-media-storage-operation:<id>` 后再用 `hashtextextended(..., 0)` 压缩为 64-bit key；哈希不是单射，不同 operation ID 理论上可落到同一 session advisory lock，导致无关任务互相阻塞或错误返回 `media_operation_in_flight`。现有三个 PG 反例都只围绕单个 operation，不能证明不同 ID 隔离。请直接使用对正 BigAutoField ID 的可逆、无碰撞 bigint 映射（并确认仓库没有占用同一 advisory-key 域），或提供可证明不重叠的命名空间设计，并补不同 operation 同时执行互不阻塞的 PG 反例。

除此之外，前次唯一 fencing finding 已闭合：session advisory lock 由同一 Django 底层连接在 claim/续租前取得，贯穿事务外 storage 调用、finalize 或失败回写，finally 在同 raw connection 解锁；第二执行者 `try` 失败后不改租约、不调 port；持有连接关闭时 PostgreSQL 自动释放，后续 worker 可恢复。三个真实 PG 反例分别覆盖原 upload in-flight、worker in-flight 与连接关闭恢复。SQLite 只使用进程内 keyed lock 作为开发兼容，未冒充跨进程证明。

独立验证：SQLite 定向 `66 passed, 10 skipped`，退出 0；10项 skip 均为 PostgreSQL-only；`manage.py check` 为 0 issues；`makemigrations --check --dry-run` 为 `No changes detected`。本窗口仍无 Docker API 权限，未冒充作者 PostgreSQL结果。

结论：**仍不通过**。仅更新任务51 Comments，未修改源码、测试或 map。

### 四项返修最终独立复审（窗口 1，2026-08-11）：仍不通过

前三项以外只剩 1 个确定 P1：

1. **[P1] 租约 fencing 尚未覆盖“已进入外部副作用后到完成/失败”的整个区间，原请求与 worker 仍可双调用 port。** 当前 claim token 会在 `_retry_one` / cleanup helper 调用 storage 前锁后校验，并在 finalize/失败回写时再次校验；但校验事务提交后才调用 `storage.delete`，外部调用期间 operation 行未锁定且租约可到期。最小反例：A（原同步 delete 请求或 worker）已进入并阻塞在 `storage.delete`；租约到期后 B 重领并对同 key 调用 delete、完成 operation/media；A 恢复后已经产生第二次 port 副作用，事后 `media_lease_lost`/finalize 校验无法撤销，且 operation 已不存在时还可能出现非稳定异常。upload 的 prepare→put 窗口同理。新增 PG stale-worker 测试只让 A 停在 `_retry_one` 之前，证明“调用 port 前已经丢租约”会零调用，不能杀死“port 已进入后被重领”的竞态。请让 claim 所有权在外部调用的整个执行区间不可被重领，或采用存储端可执行的 fencing；补真实 PG 原请求↔worker及 worker↔worker的 in-flight 反例，冻结 port 恰一次、迟到方稳定 `media_lease_lost`、失败回写不覆盖新 owner、最终 operation/media 精确。

其余三项已闭环：

- cleanup 已按 key 全局检查所有 record 的 ready/pending_delete 引用，并有跨 record 两状态零 port 调用反例。
- reorder 锁后发现任一 pending_delete 即稳定 `media_operation_in_progress` 且完整事实不变；DELETE↔reorder 两向 PG 用例保留稳定结果、真实反向等待证据、精确终态和 port 次数。
- delete operation 仅精确识别 PostgreSQL `23505` + 目标表/目标约束或 SQLite 完整目标唯一列；未知 `IntegrityError` 原样抛出，media 状态/key/order整体回滚且零 operation/port。

独立验证：SQLite 定向 `66 passed, 7 skipped`，退出 0（skip 均为 PG-only）；`manage.py check` 为 0 issues；`makemigrations --check --dry-run` 为 `No changes detected`。本窗口仍无 Docker API 权限，未冒充作者 PostgreSQL结果。

结论：**仍不通过**。仅更新任务51 Comments，未修改源码、测试或 map。

### 正式独立审查结论（窗口 1，2026-08-11）：不通过

发现以下确定问题：

1. **[P1] worker claim 未携带/校验租约所有权，迟到 worker 可在 operation 已被重领后继续执行存储副作用。** `_claim_due_operations` 只返回 operation ID；`_retry_one` 重新锁行后不比对本次 claim 写入的 `next_attempt_at` 或其他 lease token。最小反例：worker A claim 提交后暂停超过租约，worker B 重领并续租；A 随后仍可 `delete`，B也可再次调用/最终化。现有 PG worker 测试只覆盖 A 的 claim 事务尚未提交时 B `skip_locked`，不能排除已提交、过期、重领后的迟到执行。应让 claim 返回并在每次外部副作用前锁后精确校验租约版本，增加真实 PG 过期重领反例，冻结 port 仅一次、双方精确结果与最终事实。

2. **[P1] upload cleanup 的有效 key 防误删检查错误地限制在 operation.record。** `_upload_cleanup_has_valid_reference` 使用 `record_id=operation.record_id, storage_key=operation.storage_key`；任务要求删除前确认该 key 没有任何 ready/pending_delete Media 有效引用。最小反例：另一 record 已有 ready media 使用同一 key，当前 record 的 cleanup operation 到期后仍会判无引用并删除该共享对象。请按 key 全局检查所有有效媒体引用，并补跨 record ready 与 pending_delete 两个零 port 调用反例；不能依赖 UUID 常规生成规避恢复安全不变量。

3. **[P1] pending_delete 媒体仍被公开 reorder 当作完整排序成员并可改写，且缺少 DELETE-vs-reorder PG 竞争闭环。** `reorder_training_record_media` 读取 record 下全部媒体，不按 ready 集合工作，也不稳定拒绝 pending_delete；删除存储失败后，以缓存 ID 提交 `[ready, pending_delete]` 仍会成功并修改隐藏媒体排序。现有 PG 专项只有数量上限、双删、双 worker、upload-finalize vs disable，没有用户要求的 delete-vs-reorder 双向竞争、精确结果/完整终态/port 次数。请修正锁后排序事实并补真实竞争反例。

4. **[P2] `_prepare_media_delete` 宽泛吞掉所有 `IntegrityError`。** operation create 的任何 `IntegrityError` 都被转换成 `media_operation_in_progress`，会把未知/新增约束或数据库缺陷误报为稳定业务冲突。应仅精确识别目标 delete-media/type-key 唯一冲突（PostgreSQL diag、SQLite完整列身份）；其他 `IntegrityError` 原样抛出并验证 media 状态回滚。

其余核对通过：上传 intent 在 put 前提交；原请求 finalize 有 expected lease 重校验；put/delete 与 DB finalize 的既定错误映射、两阶段删除隐藏、失败保留行/key/op、有限 batch/退避/懒 adapter、MIME magic/大小/数量前置校验、固定 application 锁序及无 API/query/OpenAPI/任务52越界均未见回退。presign 属任务52，不在任务51实现范围。

独立验证命令与结果：

- SQLite 定向：`pytest test_media_storage_workflows.py test_media_storage_retry_command.py test_training_media_commands.py` → `61 passed, 4 skipped`，退出 0；4项 skip 均为 PostgreSQL 专项。
- `manage.py check` → `0 issues`，退出 0。
- `manage.py makemigrations --check --dry-run` → `No changes detected`，退出 0。
- 当前窗口 Docker API 权限被拒，未能独立复跑 PostgreSQL；没有将 Answer 中作者记录的 `65 passed` 冒充本轮结果。

结论：**不通过**。仅写入本任务 Comments，未修改实现、测试或总控 map。

执行窗口自检完成，等待独立审查。重点请复核两阶段事务之间的租约版本、worker 对有效 key/跨表不变量的锁后重校验、未知异常未在用户命令中误转，以及四项 PostgreSQL 竞争的双方结果、port 次数和最终 DB 事实。

### 独立审查四项返修（窗口 2，2026-08-11）

已仅在任务51允许范围内关闭全部 finding，任务保持 `resolved`：

1. **worker claim fencing**：claim 现返回不可分离的 `(operation_id, lease_until)`；每次存储副作用前、存储失败回写时及数据库完成时都在锁后校验 `state=processing` 且 `next_attempt_at` 精确等于本 claim。租约已被续租、operation 已由新 owner 完成或完成前租约变化时，迟到 worker 稳定返回 `skipped/media_lease_lost`，不调用 port、不覆盖新 owner 状态、不冒领完成结果。真实 PG 反例让 A claim 提交后暂停，B 在 A 租约过期后以独立连接重领并完成；最终 B 唯一 delete 一次，A port 零调用且精确 skipped，operation 零残留。
2. **全局有效 key 防误删**：upload cleanup 改为按 `storage_key` 全局检查所有 record 的 `ready | pending_delete` 媒体，不再限定 operation.record。跨 record 的 ready 与 pending_delete 两个反例均只完成 operation、保留媒体且 storage delete 零调用。
3. **pending_delete 与 reorder**：reorder 在锁定记录全部媒体后，只允许所有成员均为 ready；发现 pending_delete 稳定 `media_operation_in_progress`，完整 `(id,key,order,state)` 不变。PG 双向竞争已闭环：delete-first 在对象删除暂停期间，reorder 锁后稳定冲突，delete 最终成功且 port 恰一次；reorder-first 用独立 PID、真实事务、`pg_blocking_pids`、Event 和有限 timeout 证明 delete 等待 reorder，释放后 reorder 精确返回、delete 成功，最终只剩指定 ready 媒体及精确 order，operation 零残留。
4. **IntegrityError 精确转换**：`_prepare_media_delete` 仅转换 PostgreSQL SQLSTATE `23505` 且目标表/constraint 为 `training_op_delete_media_uniq | training_op_type_key_uniq`，或 SQLite 完全匹配目标唯一列身份；未知 `IntegrityError` 原样传播。注入未知约束错误的反例证明 media 从 pending_delete 整体回滚为原 ready/key/order，operation 零行、port 零调用。

返修 TDD 证据：新增 stale-claim 反例首次在 PG 得到错误的 `completed`，证明旧实现会冒领 B 的完成；修正 operation 已不存在的 claim 结果为 `skipped/media_lease_lost` 后转绿。其余新增反例分别可杀死 record-local key 查询、pending_delete 可重排和宽泛 IntegrityError 转换。

最终验证：

- SQLite：`pytest backend/tests/test_media_storage_workflows.py backend/tests/test_media_storage_retry_command.py backend/tests/test_training_media_commands.py -q --tb=short -p no:cacheprovider` → `66 passed, 7 skipped in 38.36s`；7项均为 PostgreSQL-only 并发。
- PostgreSQL 16 随机隔离库 `ny51fix_a1dc46112cae4d8099a60cb3dc95534b`：同命令 → `73 passed in 42.60s`；workflow 单独复跑 `24 passed in 13.74s`。
- SQLite/PostgreSQL 各自 `manage.py check` 均为 `System check identified no issues (0 silenced)`；`makemigrations --check --dry-run` 均为 `No changes detected`。
- 未修改 API、OpenAPI、query、模型/迁移、配置、Adapter、任务52、docs 或 map；真实 MinIO 失败与三系统残留仍如实留给任务54。

### In-flight lease reclaim 最终返修（窗口 2，2026-08-11）

已完成设计级最小修复，任务保持 `resolved`：

- 以 `MediaStorageOperation.id` 派生稳定 advisory key。PostgreSQL 使用同一 Django/数据库会话的 session-level `pg_advisory_lock` / `pg_try_advisory_lock`；原同步 upload/delete 在 intent 提交后取得阻塞式单飞屏障，worker 在读取候选后、claim/续租前尝试非阻塞屏障。屏障持续覆盖锁后租约重读、事务外 storage put/delete、finalize 或失败回写的完整区间，外部 I/O 没有被放入 `transaction.atomic()`。
- worker 不再先续租再争抢单飞权：先只读取到期候选 ID，再 `pg_try_advisory_lock`；获取失败稳定返回 `skipped/media_operation_in_flight`，port 零调用且 operation 租约完全不变。获取成功后才在新事务锁行、重读 due/lease 并续租，然后持同一 advisory lock 执行 storage 与终态事务。
- PostgreSQL unlock 只在 `connection.connection` 仍是取得锁时的同一个底层会话且未关闭时执行；释放异常会关闭连接，由 PostgreSQL清理 session lock。连接崩溃/显式 close 时不在新连接上伪释放，数据库会自动释放旧会话锁，后续 worker 可恢复。
- SQLite 使用按 operation ID 的进程内 keyed `threading.Lock`，同样覆盖外部调用和完成区间；它只作为单进程开发路径，不在任务记录中宣称跨进程或 PostgreSQL 证据。

新增真实 PostgreSQL 反例：

1. 原 upload 已真实进入并阻塞于 fake `storage.put`，测试时钟推进超过租约；worker B 尝试 cleanup 时得到 `media_operation_in_flight`，delete port 零调用且租约精确不变。释放 A 后只有一次 put，正确创建 ready media 并删除 operation，禁止“先 cleanup delete、后原 put 完成”的孤儿窗口。
2. worker A 已真实进入并阻塞于 fake `storage.delete`，测试时钟推进超过租约；worker B 同样零 port、零续租。释放 A 后全局只有一次 delete，A 正确完成，operation 零残留。
3. 独立连接 A 取得 advisory barrier 后模拟连接关闭；PostgreSQL自动释放 session lock，worker B 随后成功 claim、唯一 delete 并完成，证明没有永久卡死。

最终验证：

- SQLite 定向组合：`66 passed, 10 skipped in 29.74s`；10项均为 PostgreSQL-only 并发。
- PostgreSQL 16 随机隔离库 `ny51flight_e317b07df01949a595a1d52e96029d2b`：workflow 专项 `27 passed in 16.01s`；任务51专项 + 既有任务41媒体命令回归 `76 passed in 40.14s`。
- SQLite/PostgreSQL `manage.py check` 均为 0 issues；`makemigrations --check --dry-run` 均为 `No changes detected`。
- 仍未修改 API、OpenAPI、map、任务52、模型/迁移、query、配置或 Adapter；真实 MinIO 三系统最终验收仍留给任务54。

### Advisory key 单射最终返修（窗口 2，2026-08-11）

- 删除文本与 `hashtextextended`。新增唯一映射 `_media_operation_advisory_key(operation_id) = -operation_id`：`MediaStorageOperation` 的 BigAutoField 主键只允许真实 `int` 且范围为 `1..2^63-1`，映射结果为互不重复的负 signed-bigint，并与项目常规正 advisory key 命名空间隔离。bool、零、负数、`2^63` 溢出、字符串和浮点均在任何 SQL 前稳定 `ValueError`。
- PostgreSQL SQL 直接且仅使用 `pg_advisory_lock(%s)`、`pg_try_advisory_lock(%s)`、`pg_advisory_unlock(%s)`，三处传入同一负 bigint；不再存在散列碰撞或文本 hash 依赖。同一底层会话获取/释放与连接关闭自动解锁逻辑保持不变。
- 单元反例冻结 `1→-1`、`2→-2`、最大正 bigint 的边界及全部非法输入。真实 PG 反例创建两个实际 operation：A 持有 first 时，独立连接可立即取得 second、不能取得 first；A 释放后另一独立连接可重新取得 first。测试同时精确断言两个真实主键映射不同，证明不同 operation 不误互斥、同 operation 保持互斥且 unlock 正确。

最终验证：

- SQLite 任务51定向 + 任务41媒体命令回归：`76 passed, 11 skipped in 28.36s`；11项均为 PostgreSQL-only。
- PostgreSQL 16 随机隔离库 `ny51key_8f63f7c79350483ea27f0109148c65c7`：workflow 专项 `38 passed in 14.06s`；完整定向组合 `87 passed in 38.11s`。
- SQLite/PostgreSQL `manage.py check` 均为 0 issues；`makemigrations --check --dry-run` 均为 `No changes detected`。
- `rg` 复核生产与测试范围内无 `hashtextextended`，只保留直接 bigint advisory SQL 和单射映射测试。任务保持 `resolved`，未修改 API、OpenAPI、任务52、map 或其他范围。
