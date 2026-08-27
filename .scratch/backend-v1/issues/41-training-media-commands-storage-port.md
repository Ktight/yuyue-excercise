# 41 媒体元数据命令与文件存储端口

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 39

## 目标

实现媒体元数据添加、完整排序和安全删除边界的事务命令与查询，并建立不绑定厂商的小型文件存储端口和 fake 契约；不选择或实现生产存储适配器，不创建 HTTP API。

## 必读上下文

- `.scratch/backend-v1/issues/36-plan-training-records-media.md`
- `.scratch/backend-v1/issues/38-training-record-rules-selectors.md`
- `.scratch/backend-v1/issues/39-training-record-commands-queries.md`
- `docs/architecture/backend-boundaries.md` 中 `application/ports.py`
- `docs/architecture/data-model.md` 中媒体元数据、排序与删除
- `docs/architecture/transactions-concurrency.md` 中媒体锁序与提交后副作用
- `docs/architecture/testing-and-environments.md` 中 fake/适配器验收边界
- `docs/domain/数据字典.md`、`docs/domain/业务规则.md` 中媒体
- `backend/application/commands/training.py`、`queries/training.py`、`backend/application/` 现状

## 允许修改范围

- `backend/application/commands/training.py`
- `backend/application/queries/training.py`
- `backend/application/ports.py`
- `backend/tests/test_training_media_commands.py`
- `backend/tests/test_training_media_queries.py`
- `backend/tests/test_file_storage_port.py`
- 本任务文件的 `Progress`、`Answer`、`Comments`

不得修改模型/迁移、课程命令、API、配置、`.env.example`、真实文件系统/云适配器、根路由、领域/架构文档或总控地图。

## 实现与反例测试接缝

- 四个独立公开用例：添加媒体元数据、按完整媒体 ID 列表重排、请求删除媒体、读取媒体；写命令不互调且各自一个最外层事务。
- 固定锁序：账号 → 课程 → 教练 → 训练记录 → 涉及媒体（ID 升序）。添加以记录行为串行锚点；锁后重校验角色/绑定、账号正常、教练在职、课程未取消、记录与媒体归属。
- 冻结媒体竞争验收 code：账号不可用/非课程教练为 `permission_denied`，教练档案停用为 `profile_inactive`，课程已取消为 `course_cancelled`，生产清理不可用的删除请求为 `media_storage_unavailable`；不得返回不精确的通用冲突。
- 完整排序输入必须恰好覆盖该记录现有媒体 ID，每个 ID 一次；缺失、重复、外来 ID 均整体拒绝且无部分排序。重复 sort_order 的既有数据仍按稳定次键读取。
- 被删除媒体行是当前唯一持有 `storage_key` 的持久事实。在没有持久、幂等、可重试的清理事实前，严禁“先提交删除行、再在 `on_commit` 删除文件”：端口失败会留下无法定位的孤儿文件。
- 本阶段采用等效最小安全契约：生产清理机制未就绪时，`request_delete_media` 在完成 scope/权限/状态校验后稳定返回 `media_storage_unavailable`（服务不可用类别），媒体行和 `storage_key` 原样保留，文件端口不得被调用。排序和读取继续可用；不得声称媒体删除成功。
- 未来真实删除任务必须在删除行前引入持久、幂等、可重试且仍保存 `storage_key` 的清理事实（例如独立 cleanup job/tombstone，具体形态由获授权设计决定），或提供经真实适配器证明等价安全的契约；只有清理成功并可审计后才最终删除媒体行。该技术补偿事实不得被本任务临时虚构。
- 端口只表达未来所需能力与中性值对象，不出现厂商 URL、桶名、密钥或猜测环境变量。普通命令测试注入可观察 fake，直接证明当前删除 fail-closed 时数据库行/键保留、端口零调用、事务回滚无副作用；不得用 `on_commit` 异常冒充可回滚失败。
- 添加实际文件的“上传/暂存/提交失败补偿”不能在厂商、同步语义及补偿机制未确定时伪造为已解决。本任务可完成元数据事务、端口契约与 fake；不得声称生产上传可用。
- 反例覆盖 owner-only/member/非课程 coach、owner+coach 自己/他人、disabled account/coach、cancelled course、跨记录 media_id、排序中途失败、删除请求稳定 fail-closed、fake 端口零调用及未知数据库错误回滚。
- PostgreSQL 媒体写与账号/教练状态竞争留给任务 43；同一课程的两个合法媒体公开命令必先争用同一课程教练 Account 行，阶段验收只能把该 Account 行作为公共命令的真实 blocker。TrainingRecord 锚点与 Media ID 升序另由任务 43 用真实 selector 持锁事务使公共命令阻塞到目标行，不得以上游账号锁冒充下游锁证明。“媒体写 vs 课程取消”不是合法双成功候选：媒体要求记录已存在，而公开取消要求待上课且无记录，因此只在普通服务测试中证明已取消课程锁后稳定拒绝媒体写。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe -m pytest backend\tests\test_training_media_commands.py backend\tests\test_training_media_queries.py backend\tests\test_file_storage_port.py -q
docker compose up -d postgres
docker compose exec -T postgres pg_isready -U newyoga -d newyoga
$env:DJANGO_DATABASE_URL='postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga'
.\.venv\Scripts\python.exe -m pytest backend\tests\test_training_media_commands.py backend\tests\test_training_media_queries.py backend\tests\test_file_storage_port.py -q
```

## 上线阻塞项

- 生产存储厂商/部署形态与真实适配器；访问 URL/授权方式及配置读取。
- 图片/视频允许格式和内容识别方式、单文件大小、每记录数量与总量上限。
- 上传失败、数据库回滚、提交后写入失败，以及保留 `storage_key` 的持久可重试删除补偿机制和可观测性。关闭前删除必须 fail closed 且保留媒体行。
- 上述决定关闭后，必须另建获授权适配器任务，同步真实配置、`.env.example`、运行手册，并通过端口契约、真实上传/读取/删除和失败补偿集成测试；否则媒体正式上线保持阻塞。

## Answer

任务 41 已完成：

- 在 `application/ports.py` 建立厂商中立的 `FileStoragePort` 协议，仅表达按 `storage_key` 删除已存对象的能力；没有厂商 URL、桶名、密钥、环境变量或生产适配器。测试中的 observable fake 记录调用事实。
- 新增四个独立公开用例：添加媒体元数据、完整 ID 列表重排、fail-closed 删除请求、媒体列表/单项读取。每个写命令独立持有一个最外层 `transaction.atomic`，没有写命令互调。
- 写路径遵循 Account → Course → Coach → TrainingRecord → Media(ID 升序)；添加以 TrainingRecord 为串行锚点，重排锁定当前记录全部媒体，删除锁定真实目标媒体并重校验归属。
- 冻结权限/状态结果：无效账号或非课程教练 `permission_denied`、停用教练 `profile_inactive`、已取消课程 `course_cancelled`；owner-only、member、其他 coach、owner+非课程 coach 均不能写。
- 完整重排要求当前记录全部媒体 ID 恰好一次；缺失、重复、跨记录 ID 均以 `invalid_media_order` 整体拒绝。既有重复 `sort_order` 仍按 `sort_order, uploaded_at, id` 稳定读取。
- `request_delete_media` 在完成全部锁定、scope、权限和状态校验后稳定抛出 `media_storage_unavailable`。媒体行和唯一 `storage_key` 原样保留，存储端口零调用，不使用 `on_commit`，不声称删除成功。
- 查询复用任务 38 scope selector；owner、课程教练和课程会员可见，范围外单项稳定 404，DTO 不暴露 ORM 对象。
- 未知数据库 `IntegrityError` 不被误转换，并由真实 SQL execute wrapper 注入第二次 UPDATE 失败，证明最外层事务回滚且无部分排序写入。

真实验证（仓库 `.venv` 的解释器入口失效，因此按既有批准方式使用 bundled Python，并将 `.venv/Lib/site-packages` 作为 `PYTHONPATH`；未换依赖环境）：

- SQLite `backend/manage.py check`：通过，0 issues。
- SQLite 专项：`13 passed`。
- PostgreSQL 专项（`postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga`）：`13 passed`。
- 两次 pytest 仅有既存 `.pytest_cache` 写权限 warning，不影响测试结果。

遗留/上线阻塞保持不变：生产存储厂商和适配器、真实上传/暂存/提交补偿、格式与容量限制、持久可重试删除清理事实均未获授权，因此生产上传和删除继续 fail closed；PostgreSQL 账号/教练状态竞态及目标锁阻塞证明留给任务 43。

独立审查返修（2026-08-11）：

- 对 add、reorder、delete-request 三个公开写入口统一增加表驱动反例：owner-only、member、其他 coach、owner+coach 但非课程教练、disabled account、disabled course coach、cancelled course；逐项断言稳定错误码、媒体元数据完全不变，delete port 零调用。
- 对三个写入口增加 future、in-progress、finished 非取消课程矩阵：add/reorder 合法；delete-request 完成授权和真实目标锁定后稳定 `media_storage_unavailable`，媒体行和 `storage_key` 保留。
- 增加 owner+coach 且本人是实际 `Course.coach` 的正向链路，证明 add/reorder 合法，delete-request 只因安全删除机制未就绪而 fail closed；owner+coach 非本人课程仍为 `permission_denied`。
- 增加真实 selector 包装观察接缝：包装器始终调用原 selector，并断言 `connection.in_atomic_block`、结果立即求值为 tuple，冻结 add 的 Account → Course → Coach → TrainingRecord 以及 reorder/delete 的 Account → Course → Coach → TrainingRecord → Media 顺序。另在真实事务直接调用媒体锁 selector，证明输入去重、ID 升序与立即求值。该测试不替代任务 43 的真实 PostgreSQL 阻塞验收。
- 未发现需要修改的生产行为，本次仅增强任务 41 允许测试和任务记录。

返修后真实验证：SQLite 任务 41 命令专项 `45 passed`；SQLite 任务 41 专项加共享 training record/plan 回归 `91 passed`；PostgreSQL 同组 `91 passed`；Django check 0 issues。仅有既存 `.pytest_cache` 无写权限 warning。

## Comments

待独立审查。
### 独立审查结论（窗口 1，2026-08-11）：暂不通过

生产实现静态核对未发现现行行为错误：三个写命令各自持有最外层事务；当前锁序为 Account → Course → Coach → TrainingRecord → Media；完整重排、跨 record 隐藏、原子回滚、查询 DTO/稳定排序、删除 fail-closed、行与 `storage_key` 保留、`FileStoragePort` 零调用及厂商中立边界均符合任务要求，也未发现生产适配器、虚构配置或 API 越界。但以下验收反例尚未冻结，故不能签字：

1. **[P2] reorder/delete-request 未覆盖权限与生命周期矩阵。** 当前 owner-only/member/其他 coach/owner+coach 他人课程、disabled account/coach、cancelled course 反例都只调用 add。最小反例：让 `reorder_training_record_media` 或 `request_delete_media` 绕过 `_locked_media_context` 的 writer/status 校验，reorder 仍可成功，delete 仍可直接返回 `media_storage_unavailable`，现有专项仍可能全绿。需至少以表驱动证明三写入口均稳定得到 `permission_denied` / `profile_inactive` / `course_cancelled`，失败时元数据不变，delete 的端口调用仍为零。
2. **[P2] 未用真实 selector 观察接缝冻结固定锁序和事务内执行。** 当前测试没有分别证明 add 的 Account→Course→Coach→Record，以及 reorder/delete 的 Account→Course→Coach→Record→Media；也没有冻结媒体 ID 去重升序、selector 立即求值。最小反例：把 reorder/delete 的 Media 锁提前到 Course/Coach/Record 之前，当前普通功能测试仍可能全绿。应使用始终调用真实 selector 的包装器断言 `connection.in_atomic_block`、调用顺序和升序输入；不得把该普通接缝测试声称为任务43的真实 PostgreSQL 阻塞签字。
3. **[P2] 缺少 owner+coach 本人课程的允许反例。** 现有 owner+coach 仅作为“其他教练”被拒绝；成功路径的课程教练账号只有 COACH。最小反例：在 writer policy 中加入“角色含 OWNER 一律拒绝”，现有任务41专项仍会全绿，却错误拒绝 owner+coach 作为真实 `Course.coach` 的合法写入。需让真实课程教练账号同时绑定 OWNER，并证明 add 成功、reorder 成功以及 delete-request 经过完整授权后稳定 fail-closed。

独立复跑使用 bundled CPython 3.12 与仓库 `.venv` site-packages，覆盖任务41专项、任务39记录回归及共享 training plan 回归：SQLite `56 passed in 18.85s`；PostgreSQL 16 `56 passed in 20.43s`；均退出 0，仅有既有 `.pytest_cache` 无写权限 warning。绿测不排除上述最小回退，因此本轮不签字。审查仅修改本 Comments，未修改实现、测试或总控地图。

### 执行窗口返修说明（窗口 3，2026-08-11）

已逐项关闭上述三个测试证据缺口：三写入口权限/状态/生命周期矩阵、owner+coach 真课程教练正向路径、真实 selector 的事务内固定锁序与媒体 ID 去重升序/立即求值均已冻结；失败路径同时验证无部分写，删除保持媒体行及 `storage_key` 且 port 零调用。生产实现无需调整，任务保持 `resolved`，等待独立复审签字。
### 独立审查最终签字（窗口 1，2026-08-11）

**结论：通过。** 上轮三项反例均已真实关闭，Standards 与 Spec 两轴无剩余 finding。

- add/reorder/delete-request 三入口已用统一表驱动矩阵覆盖 owner-only、member、其他 coach、owner+coach 非本人课程、disabled account、disabled coach、cancelled course；逐项冻结 `permission_denied` / `profile_inactive` / `course_cancelled`，并断言失败后媒体 ID、`storage_key`、`sort_order` 不变且端口零调用。future/in-progress/finished 三种非取消生命周期也分别覆盖三入口的合法结果。
- 真实 selector 观察接缝始终调用原 selector，断言位于外层事务内、返回 tuple 已立即求值，并精确冻结 add 的 Account→Course→Coach→TrainingRecord 与 reorder/delete 的 Account→Course→Coach→TrainingRecord→Media 顺序。独立 selector 反例以重复、逆序 ID 证明 Media ID 去重、升序和立即求值；未把普通接缝冒充 PostgreSQL 阻塞证据。
- owner+coach 正向用例由真实 `Course.coach` 账号同时绑定 OWNER，add/reorder 成功，delete 通过完整授权后才稳定 fail closed；非本人课程的三写入口均由矩阵冻结为 `permission_denied`，已排除“含 OWNER 一律拒绝”及“借 OWNER 越权”两类回退。
- delete 行为未回退：生产命令在完整 context 与目标媒体归属锁定后只抛 `media_storage_unavailable`，不调用 `FileStoragePort`、不删除或改写媒体行；多个正向生命周期、owner+coach、权限失败和跨 record 用例均证明媒体行及 `storage_key` 保留、port 零调用。

独立复跑使用 bundled CPython 3.12 与仓库 `.venv` site-packages，覆盖任务41专项、任务39记录回归及共享 training plan 回归：SQLite `91 passed in 29.60s`；PostgreSQL 16 `91 passed in 35.68s`；两次退出码均为 0，仅有既有 `.pytest_cache` 无写权限 warning。审查仅修改本 Comments，未修改实现、测试或总控地图。
