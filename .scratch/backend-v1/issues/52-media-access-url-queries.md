# 52 媒体短期访问 URL 查询

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 49, 50

## 目标

在既有 owner/课程 coach/课程 member scope 查询上动态生成短期 GET URL，并从公开 DTO 移除裸 `storage_key`。不实现写命令、HTTP、OpenAPI 或持久 URL。

## 必读上下文

- 任务 48、49、50
- 任务 38、39、41、42
- `docs/domain/权限矩阵.md`、`docs/domain/业务规则.md`
- 当前 training query/selector、DTO serializer 和 storage Interface

## 允许修改范围

- `backend/application/queries/training.py`
- `backend/tests/test_training_media_queries.py`
- `backend/tests/test_training_record_queries.py`
- 本任务文件的 Progress、Answer、Comments

不得修改命令、模型/迁移、API serializer/view、Adapter/config、map 或 docs。

## 查询契约

- list/detail/记录内嵌媒体继续复用唯一 record/media scope：owner 全部，课程 coach/member 自己课程，停用档案只保留既有历史规则，范围外 404。
- 只对 `storage_state=ready` 的可见 media 调用 `temporary_get_url(storage_key, configured ttl)`；pending_delete 从记录内嵌/list 立即排除，详情统一 404。公开 `TrainingRecordMediaView` 只返回 `access_url` 与 UTC `expires_at`，不返回 `storage_key` 或内部状态。
- URL 签名失败映射稳定 `media_storage_unavailable`，不返回半个列表。
- URL 不持久化、不缓存进 DB；每次查询有效期有限。应用 DTO/错误不包含 secret、内部 endpoint、SDK 异常或永久 ACL。

## 红 → 绿 seam 与反例

- 红：owner/coach/member DTO 仍含 key、无 URL；绿：三角色真实 query 获得 URL，范围外 port 零调用且 404。
- 红：停用历史 scope、owner+coach 并集或跨 record media ID 回退；绿：完全复用 selector，逐角色精确。
- 红：pending_delete 仍签 URL、签名失败返回部分列表/泄露 endpoint；绿：查询立即隐藏、port 零调用和整体错误精确。
- 红：同一次列表无限 TTL/写 DB；绿：fake 观察每项 TTL，刷新查询产生新短期 URL，数据库字段集不变。

## 验收

- SQLite/PostgreSQL：同一 query 专项，fake 只替换对象存储 seam；真实 ORM/scope/DTO 不 mock。
- 真实 MinIO：上传两个对象后 owner/coach/member 通过 query URL 实际 GET 字节一致，outsider 404 且无签名调用；过短 TTL 到期由 SDK/MinIO 真实拒绝（测试可用保守有限等待，不能用于并发锁证明）。
- 反例必须证明 API 尚未在本任务改变，避免与任务53文件冲突。

## Answer

### 结果摘要

已按TDD完成媒体短期访问URL的application查询切片。仅修改查询实现、两份允许的查询测试与本任务文件；未修改commands、模型/迁移、API serializer/view、OpenAPI、存储Adapter/config、任务51或总控地图。

### 实现

- `TrainingRecordMediaView` 删除公开 `storage_key`，以 `access_url` 和UTC `expires_at`替代；其他既有媒体元数据保持不变，内部key仅在query内传给对象存储端口。
- record list/detail/course singleton的内嵌媒体，以及media list/detail，统一只对selector返回的`ready`媒体逐项调用`temporary_get_url`；`pending_delete`在内嵌/list中立即隐藏，detail为统一404且端口零调用。
- 所有query先完成既有真实ORM selector与角色scope，再触发对象存储。media list现在自身校验父record scope，因此不存在或范围外record精确404，不再依赖API view预调用；跨record media ID同样先404且零签名调用。
- URL TTL默认读取真实`settings.MEDIA_STORAGE.get_url_ttl_seconds`，也保留显式query参数测试接缝；端口返回的aware时间统一转换为UTC，不持久化URL。重复查询会重新签名并得到新URL。
- presign的中性`StorageUnavailableError`统一转换为安全application错误`media_storage_unavailable`，不链出底层异常。列表中任一项失败即整个query抛错，不返回半列表；后续任务53只需把该稳定code映射为HTTP 503。
- owner、课程coach、课程member、owner+coach权限并集、停用coach/member的已结束历史scope均复用唯一selector并获得短URL；outsider、跨record和pending_delete没有存储调用。

### 红→绿证据

- 初始红测：新增公开参数尚不存在，SQLite定向为`6 failed, 5 passed`，六个失败均精确为query不接受`storage`接缝。
- 绿后覆盖：三角色list/detail、稳定排序、DTO字段、配置TTL、UTC归一化、刷新签名、owner+coach并集、停用历史scope、范围外/跨record 404与零调用、pending_delete隐藏、列表第二项presign失败整体`media_storage_unavailable`、DB只保留原key。

### 验证

- SQLite：`pytest backend/tests/test_training_media_queries.py backend/tests/test_training_record_queries.py -q -p no:cacheprovider` → `14 passed, 1 skipped`。
- PostgreSQL 16：相同专项，真实ORM/selector、仅fake对象存储边界 → `14 passed, 1 skipped`。唯一skip为显式opt-in真实MinIO测试。
- 真实MinIO：上传最小JPEG/MP4两个对象后，owner/coach/member均通过公开query获得1秒短URL并GET字节全等；pending_delete不签名；outsider为404且wrapper记录零签名调用；有限等待2秒后旧URL由MinIO真实拒绝（HTTP 400/403）。专项`1 passed, 7 deselected`，结束后机器查询`training_record_object_residue=0`。
- `py_compile`：query与两份测试通过。

返修补充：公开`list_training_records`与`get_training_record_for_course`的内嵌媒体契约现已被独立反例冻结。多record/多media夹具同时包含ready与pending_delete，精确断言record顺序、每个record内媒体顺序、每个DTO均有新签`access_url`与UTC `expires_at`且无`storage_key`，并逐项冻结TTL与port调用顺序。record list第三次presign失败、course singleton第二次presign失败均只抛稳定`media_storage_unavailable`，赋值哨兵证明没有部分records/media返回；course范围外仍404且port零调用。现有生产实现已满足，无需修改query源码。返修后SQLite/PostgreSQL同一专项均为`18 passed, 1 skipped`。

### 设计决定与遗留

- 本任务只冻结application DTO与query seam，不越权装配HTTP serializer/view；因此HTTP 503映射、API响应字段和OpenAPI产物仍由已规划任务53独占完成。现有API文件在本任务中未改动。
- URL不缓存、不写数据库；真实MinIO仅用于验收，生产厂商仍由S3-compatible配置决定。

## Comments

### 最终独立审查签字（窗口 1，2026-08-11）：通过

- record list 以多 record、多个 ready media 和 pending_delete media 精确冻结：record/media 稳定顺序、仅 ready 逐项签名、TTL、调用次数、UTC expiry，以及公开 DTO 无 `storage_key`；后项 presign 失败时只抛稳定 `media_storage_unavailable`，结果哨兵保持不变，不产生部分 records/media。
- course singleton 同样冻结多个 ready 全部签名、pending_delete 不签、TTL/顺序/调用数、UTC/no-key；范围外 course 即使存在 ready media 也先返回 404 且 port 零调用；第二项签名失败时无部分 DTO。
- 返修仅修改任务52授权测试，未触碰 commands、API serializer/view、OpenAPI、任务51或总控地图。本窗口 SQLite 定向复跑 `18 passed, 1 skipped`，退出 0；跳过仅 opt-in MinIO。

前次唯一 finding 已完整关闭，正式签字通过。

### 独立审查结论（窗口 1，2026-08-11）：暂不通过

发现 1 项确定的测试覆盖缺口：

1. **[P1] record list 与 course singleton 的内嵌媒体签名契约未被反例冻结。** 生产 `list_training_records` 与 `get_training_record_for_course` 当前都会经 `_record_view` 为内嵌 ready media 生成短期 URL，但现有 `test_training_record_queries.py` 仅充分覆盖单条 `get_training_record`；list/course singleton 的夹具没有 ready media，也没有后项 presign 失败反例。最小回退是这两个公开 query 漏签、仍返回旧媒体 DTO、使用错误 TTL，或多 record/多 media 列表后项签名失败时返回部分结果，现有专项仍可能全绿。请分别为 record list 与 course singleton 加入 ready + pending_delete media，精确断言无 `storage_key`、TTL、UTC、port 调用顺序与隐藏语义；并至少在多 record/多 media list 构造后项签名失败，断言整个 query 只抛稳定 `media_storage_unavailable`、不产生部分返回。

其余核对通过：application `TrainingRecordMediaView` 已移除 `storage_key`；所有 query 均先完成真实 ORM scope 再 presign，范围外、跨 record 与 pending_delete 均为 404/零调用；URL 不持久化且每次刷新、UTC expiry 与稳定错误映射正确；owner/coach/member/owner+coach及停用历史 scope 有反例；真实 MinIO 测试覆盖三角色 GET 字节、outsider 零签名和 TTL 到期拒绝，并 finally 清理对象。按任务52明确边界，API serializer/view/OpenAPI 留给任务53，本任务未越界修改。

独立 SQLite 定向验证：`14 passed, 1 skipped`，退出 0；跳过项仅 opt-in 真实 MinIO。本轮不把作者记录的 PostgreSQL/MinIO结果冒充为独立复跑。修复上述唯一缺口后再签字。

待独立审查。执行窗口自检未发现范围外修改；任务49、50均已resolved后才认领本任务。

### 唯一finding返修（执行窗口3，2026-08-11）

- 仅修改`backend/tests/test_training_record_queries.py`与本任务记录，未修改生产query：现有实现已经对record list/course singleton统一走`_record_view`，新反例直接转绿。
- record list以两个可见record、三个ready媒体和一个pending_delete构造完整调用序列；精确断言`new-first → new-second → old-only`、TTL 53、UTC expiry、无key。第三个签名故障时结果变量保持哨兵值，稳定错误code为`media_storage_unavailable`。
- course singleton以两个ready和一个pending_delete冻结TTL 61、调用顺序、UTC/no-key；第二个签名故障冻结TTL 67与整体失败；另一个真实存在但范围外course含ready媒体，仍404且存储调用为0。
- SQLite：`18 passed, 1 skipped in 27.24s`；PostgreSQL 16：`18 passed, 1 skipped in 20.36s`。唯一skip仍为任务52既有opt-in真实MinIO测试。

上述测试可分别杀死漏签list、漏签singleton、错误TTL/顺序、pending_delete回退、后项失败后返回部分DTO及scope前调用存储的回归。任务保持`resolved`，等待独立复审。

### 任务54真实 presign 返修（2026-08-12）

任务50 adapter 现于签名前真实 HEAD bucket/object；任务52查询生产代码无需修改。新增真实 MinIO query 反例冻结：media list/detail 在 missing bucket 或 missing key 时整体抛稳定 `media_storage_unavailable`；record list 与 course singleton 的内嵌媒体在 missing bucket 时结果变量保持哨兵值，不返回部分 record/media DTO；正确私有 bucket/object 仍返回可真实 GET 的短 URL，范围外仍零 storage 调用。

真实验证：adapter + media query + record query（SQLite ORM + MinIO）`36 passed`；相同真实 query 在 PostgreSQL + MinIO `3 passed, 18 deselected`。不启用 MinIO 的 SQLite 联合 query/API 回归 `87 passed, 6 skipped`，PostgreSQL联合 query/API 回归 `87 passed, 6 skipped`；任务54 missing bucket 根 API 反例已转绿 `1 passed`。`check` 0 issues，迁移漂移 `No changes detected`。未修改 query 生产代码、API、application 命令、模型/迁移、配置或 map；Progress 保持 resolved，等待独立复审。

### 任务54真实 presign 返修独立复审签字（2026-08-12）

结论：**通过，正式签字。** 未发现确定反例。

- media list先完成父record scope，detail使用record/media scoped selector；record list/detail与course singleton也先取得可见record，随后仅对`ready`媒体按固定顺序逐项presign。范围外、跨record及`pending_delete`均先404/隐藏且storage零调用。
- `StorageUnavailableError`统一以`from None`映射为`media_storage_unavailable`。media list/detail、record内嵌列表和course singleton的后项失败反例均在公开query返回前整体抛错，不产生半列表/半DTO；公开`TrainingRecordMediaView`无`storage_key`，也不会泄漏SDK细节、内部endpoint或不可用URL。
- 正确private bucket/object的短期URL可真实GET原字节；真实missing bucket/key反例覆盖media list/detail、record list及course singleton。owner/coach/member、outsider零调用、TTL/UTC和刷新不持久化契约未回退。
- 本轮仅更新任务52授权的查询测试与任务记录，生产query原实现已满足；未改API serializer/view、OpenAPI、commands、模型/迁移、adapter或map，也没有重复实现HTTP错误映射。

独立复跑：使用 bundled CPython 3.12、32项锁定依赖、SQLite ORM与当前 healthy MinIO，联合执行任务50 adapter及任务52 media/record query专项为 `36 passed in 44.72s`；`manage.py check` 为0 issues，迁移漂移为`No changes detected`。一次性venv及环境变量已由finally清理。PostgreSQL本轮未重复耗时复跑，静态核对执行窗口记录的PG+MinIO `3 passed, 18 deselected`及PG联合回归`87 passed, 6 skipped`，未将其冒充本窗口独立数字。
