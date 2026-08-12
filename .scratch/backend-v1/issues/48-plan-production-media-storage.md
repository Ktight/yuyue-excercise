# 48 阶段 7 生产图片/视频存储接入与任务拆分

Status: ready-for-agent
Progress: resolved
Type: planning
Blocked by: 47

## 目标

在不增加视频转码、封面、CDN、分片上传或新业务对象的前提下，将现有训练记录媒体的 `503 media_storage_unavailable` 接缝规划为可上线的最小图片/视频闭环：课程教练上传、三角色按既有 scope 查看临时访问地址、课程教练删除，以及对象存储或数据库失败时可恢复且不报告假成功。

## 已确认公开接缝（TDD）

用户已经确认以下四个用户可观察接缝；后续任务只在这些接缝做红→绿垂直切片：

1. 课程教练通过既有 multipart 媒体 POST 上传受支持图片或视频，成功返回媒体 DTO。
2. 老板、所属课程教练和课程会员通过既有媒体 list/detail 获得短期访问 URL；范围外资源继续 404。
3. 课程教练通过既有 DELETE 删除媒体；无权限、存储失败和并发变化保持稳定错误且不得假成功。
4. 上传后的数据库失败、删除后的存储失败及进程重试必须保留可恢复事实；测试只 mock 对象存储这个系统边界，不 mock 自有 command/query/API。

## 技术方向

- 图片和视频共用一个私有 S3-compatible bucket；本地/测试用 Compose MinIO，部署通过环境变量切换兼容服务。
- 首版沿用现有 Django multipart POST，由后端流式上传；不要求前端实现 presigned 直传。
- 数据库继续只保存 `storage_key` 等事实，不保存永久公开 URL；list/detail 动态生成短期 GET URL。
- 使用官方 Python S3 SDK，版本必须写入精确锁并通过现有洁净环境验证。
- 必须设计最小持久化补偿/重试接缝，处理数据库事务与对象存储外部副作用无法原子提交的问题；不得只用 `transaction.on_commit()` 后吞掉删除失败，也不得让已上传对象在数据库失败时永久失去追踪。
- 支持类型、单文件大小、每课媒体数量和访问 URL 有效期必须由环境变量配置并提供保守默认值；只以 MIME 白名单接受常用 JPEG/PNG/WebP、MP4/QuickTime，拒绝伪造或未知类型。

## 必读上下文

- `AGENTS.md`
- `.scratch/backend-v1/spec.md`
- `.scratch/backend-v1/execution-protocol.md`
- `.scratch/backend-v1/issues/37-training-record-media-persistence.md`
- `.scratch/backend-v1/issues/38-training-record-media-rules-selectors.md`
- `.scratch/backend-v1/issues/39-training-record-commands-queries.md`
- `.scratch/backend-v1/issues/41-training-media-commands-storage-port.md`
- `.scratch/backend-v1/issues/42-training-record-media-api.md`
- `.scratch/backend-v1/issues/43-stage5-integration-review.md`
- `.scratch/backend-v1/issues/46-openapi-scheduling-training-publication.md`
- `.scratch/backend-v1/issues/47-backend-v1-closure-review.md`
- `docs/architecture/backend-boundaries.md`
- `docs/architecture/data-model.md`
- `docs/architecture/testing-and-environments.md`
- `docs/domain/权限矩阵.md`
- `docs/domain/业务规则.md`
- 当前 `training` model/selector、application training command/query、storage port、HTTP API、OpenAPI、requirements、Compose、环境配置与测试

## 允许修改范围

- `.scratch/backend-v1/issues/` 中新增阶段 7 实施任务文件
- 本任务文件的 `Progress`、`Answer`、`Comments`

不得修改总控地图、业务源码、迁移、requirements、Compose、环境、架构或领域文档。规划完成后由总控独占更新地图。

## 必须关闭的设计问题

- 上传顺序、数据库失败后的对象补偿，以及补偿再次失败时的持久化重试事实。
- 删除顺序、存储删除幂等、失败重试和用户查询可见性。
- 对象 key 生成与租户/记录隔离、防路径注入、原始文件名不得进入 key。
- 私有 bucket 与短期 GET URL；API 不泄露密钥、内部 endpoint 或永久公开权限。
- MIME、大小、数量限制是在读取完整文件前执行还是流式执行；不能依赖客户端声明的 `Content-Type` 作为唯一真实性证据。
- MinIO/S3 配置、bucket 启动准备、健康检查、SDK 异常到稳定应用错误的映射。
- SQLite 普通行为、PostgreSQL 并发、MinIO 真存储集成和最终三系统残留清理如何分层验收。

## 验收标准

- 形成“用户动作 → DB事实 → 存储副作用 → 失败补偿/重试 → API结果”的精确状态表。
- 任务按最小垂直切片拆分，依赖无环；并行任务不共享生产文件。
- 每个任务列出必读上下文、允许文件、红→绿公开测试 seam、双数据库/真实 MinIO 验收和反例。
- 明确哪些新增事实仅是基础设施补偿事实而非业务对象，并保持一课一档、权限和现有媒体事实不变。
- 阶段末更新 OpenAPI、`.env.example`、Compose、runbook 和发布验证；不得把 fake storage 测试当作生产接入证据。

## Answer

### 结果摘要

已基于当前真实代码把阶段 7 拆成六张最小任务：49/50 可并行，51/52 在两个基础任务后可并行，53 汇合公开 HTTP/OpenAPI，54 独占三系统验收。依赖图无环：

```text
48
├─ 49 媒体状态与补偿事实 ─┬─ 51 上传/删除/恢复用例 ─┐
└─ 50 S3 Adapter/MinIO ───┴─ 52 短期 URL 查询 ────┤
                                                  53 HTTP/OpenAPI
                                                        │
                                                  54 阶段整体验收
```

新增任务文件：

- `49-media-storage-operation-persistence.md`
- `50-s3-storage-adapter-minio.md`
- `51-media-upload-delete-workflows.md`
- `52-media-access-url-queries.md`
- `53-production-media-api-openapi.md`
- `54-stage7-production-media-integration-review.md`

并行任务不共享生产文件：49 只拥有 training persistence/rule/selector；50 只拥有 port/Adapter/config/requirements/Compose/env；51 只拥有 commands/workflow/management command；52 只拥有 queries；53 才拥有 HTTP/OpenAPI；54 只拥有新增整体验收、发布脚本和真实成功后的 runbook。

锁文件是例外但不留破窗期：任务50在增加 boto3 的同一切片独占同步 `verify_backend_v1_suite.ps1` 与 `verify_backend_v1_runtime.ps1`，移除固定 `25` 包总数，保留安装前安全精确锁解析和安装后当前完整 freeze 集合全等。任务54只复验，不首次修复工具链。

### 深 Module 与 Interface

- 外部 seam 仍只有对象存储。`FileStoragePort` 深化为三个能力：流式 `put`、NoSuchKey 成功的幂等 `delete`、返回 `access_url + expires_at` 的短期 GET 签名。业务命令、selector、ORM 和 HTTP 测试不得被 mock。
- 真实 Adapter 使用官方 `boto3`，图片和视频共用一个私有 S3-compatible bucket。本地以 Compose MinIO 健康检查和一次性私有 bucket 初始化作真实证据；没有选择任何云厂商。
- 配置区分内部对象操作 endpoint 与客户端可达的签名 public endpoint，避免把容器内部地址返回客户端。URL/secret/SDK exception 不进日志；DB 只保存不可变 `storage_key`，不保存 URL。
- object key 唯一由后端生成：`training-records/<record_id>/<uuid4.hex>`。原始文件名、MIME、账号输入均不能参与 key，路径穿越和非 canonical key 在 SDK 调用前拒绝。
- 不引入通用 workflow/outbox/event engine。`MediaStorageOperation` 只是 training 文件副作用的基础设施补偿事实。

### 最小持久状态

`TrainingRecordMedia.storage_state`：`ready | pending_delete`。公开查询只返回 ready；pending_delete 立即隐藏，但媒体行/key 在物理删除和最终 DB 删除完成前始终保留。

`MediaStorageOperation`：

- `operation_type`: `upload_cleanup | delete`
- nullable `record/media` 关系、不可变 `storage_key`
- `state`: `pending | processing`
- `attempts`、`next_attempt_at`、`last_error`、created/updated
- processing 的 `next_attempt_at` 同时充当有限租约截止；过期可重领
- 所有行都是未完成工作，因此 `(operation_type, storage_key)` 唯一；每个 media 最多一个 delete operation
- 成功后在同一数据库最终事务删除 operation，不长期保存完成历史

数据库只约束本行可表达的枚举、null 组合、非负 attempts 和唯一性。operation 与 media 的同 record、相同 key、pending_delete 状态属于跨表应用不变量，必须由任务51按固定锁序锁后重校验；禁止用不可执行的跨表 CHECK 或 trigger 冒充。

这些字段是基础设施恢复事实，不是新业务对象，不改变一课一档、课程权限或媒体类型。

### 用户动作、事实、副作用与恢复状态表

| 用户动作/阶段 | 已提交 DB 事实 | 存储副作用 | 公开结果 | 恢复/最终事实 |
|---|---|---|---|---|
| 上传权限/scope/课程或教练状态失败 | 无 operation、无 media | 零调用 | 精确 403/404/409 | 无需恢复 |
| 空文件、未知/伪造 MIME | 无 operation、无 media | 零调用 | 400 `invalid_media_file` | 无需恢复 |
| 流式读取超过单文件上限 | 无 operation、无 media | 零存储调用 | 413 `media_file_too_large` | upload handler 停止继续接收并进入统一错误壳 |
| 记录媒体数量达到上限（含 pending_delete 与 upload intents） | 无新 operation、无 media | 零调用 | 409 `media_limit_reached` | 无需恢复 |
| 上传准备成功 | `upload_cleanup/processing`，保存 record/key/有限租约 | 尚无对象 | 请求继续 | 崩溃后租约过期可领取 |
| put 失败/中断 | operation 回 `pending`，attempts+1、next retry | 对象可能不存在或不完整 | 503 `media_storage_unavailable`，无 media | 恢复器先查有效 media key 引用；无引用才幂等 delete，完成后删 operation |
| put 成功、metadata 事务成功 | `TrainingRecordMedia(ready)` 创建且 operation 在同一事务删除 | 对象存在 | 201 媒体 DTO | 无补偿 |
| put 成功、metadata finalize 事务发生 DatabaseError | operation 仍在；通常无 media | 对象存在 | 503 `media_persistence_unavailable`，绝不返回 201/500 | 恢复器必须先查 key 是否已被 ready/pending_delete media 有效引用；有引用只完成意图，无引用才删对象，防误删 |
| DELETE 写前失败 | ready media 不变，无 operation | 零调用 | 精确 403/404/409 | 无需恢复 |
| DELETE 准备成功 | 同事务 media→`pending_delete` + `delete/processing` | 尚未删除 | 请求继续；查询立即隐藏 | key/行仍是恢复锚点 |
| delete 对象存储失败 | pending_delete + operation pending/attempts | 对象可能仍存在 | 503 `media_storage_unavailable`，不得假 204/500 | 用户重试或恢复器竞争领取；只有一方调用存储 |
| delete 成功且最终 DB 成功 | operation 先删、media 后删（同事务） | 对象不存在；NoSuchKey 也算成功 | 204 | 对象/media/operation 均无残留 |
| delete 成功但最终 DB finalize 发生 DatabaseError | pending_delete + processing operation 仍在 | 对象已不存在 | 503 `media_persistence_unavailable`，不得假 204/500 | 租约过期后再次幂等 delete（NoSuchKey 成功）再 finalize |
| 同 media 双删/恢复器 vs 用户重试 | 唯一 operation + processing 租约 | 最多一个当前执行者 | 另一方精确 409，完成后可为 scope 404 | 不允许双方成功或重复有效副作用 |

删除准备提交后查询立即隐藏是已确认契约；即使物理删除失败，也不重新暴露 pending_delete。恢复失败不会丢失 media 行或唯一 key。

### 文件读取、MIME 与限制

- 环境配置真实读取 allowed MIME、单文件上限、每记录数量、URL TTL；默认 JPEG/PNG/WebP/MP4/QuickTime、100 MiB、20 项、300 秒。
- Django multipart 使用受限 upload handler 在解析过程中计数，超过上限即停止继续接收；不会先把超限文件完整读入内存。合法文件只读取有界前缀识别 JPEG/PNG/WebP magic 与 ISO-BMFF MP4/QuickTime brand，随后回绕/继续流式上传。
- 客户端 `Content-Type` 不是真实性来源；声明与探测冲突、未知/截断/空文件均拒绝。数量校验在 record 锁下计算全部 media（含 pending_delete）加未完成 upload intents，关闭并发穿透。
- 不包含转码、封面、CDN、分片上传、病毒扫描或总容量计费。

### 查询和公开 DTO

- owner、课程 coach、课程 member 继续复用现有唯一 scope；范围外先 404，写权限/状态顺序不变。
- 当前公开 DTO 泄露的 `storage_key` 必须移除，替换为 `access_url` 与 UTC `expires_at`；pending_delete 不进入列表、详情或记录内嵌媒体。
- URL 每次 scope 校验后动态签发，不持久化；签名失败整体返回稳定存储错误，不能返回半列表，也不能把签名 URL、key、内部 endpoint 或 SDK 异常写入错误/日志/OpenAPI 示例。

### TDD 与验收分层

- 每张任务均写明先红后绿的公开 seam、反例、SQLite/PostgreSQL 命令和 MinIO适用性。
- 49 证明数据库约束、状态规则和 PG skip-locked；50 用真实 MinIO 证明私有 bucket、图片/视频同桶、presigned GET 与幂等 delete；51 证明 command/恢复器及 DB/存储故障；52 证明 scope 后短 URL；53 证明四个真实 Session/CSRF HTTP seam 和 OpenAPI；54 用隔离 PG+MinIO 完成崩溃/竞争/残留签字。
- PG 必验同媒体双删、DELETE vs reorder、上传数量上限穿透、恢复器 vs 用户重试、worker 双领取以及上传 finalize vs 账号/教练停用。使用独立连接、真实 blocker、有限 timeout，无 sleep/mock lock；每项断言双方精确结果、完整 media/operation tuple、对象 key 集合和 port 次数。
- 阶段末 clean venv 安装新精确锁，SQLite 全量、PG 全量及阶段并发、OpenAPI 双生成、真实 MinIO 连续复跑；唯一 TEMP/隔离 PG/唯一对象 prefix 最终全部为零残留。fake storage 永远不能作为生产上线证据。
- HTTP 错误矩阵没有可选分支：超大小固定 413 `media_file_too_large`，超数量固定 409 `media_limit_reached`，已知 DB finalize 固定 503 `media_persistence_unavailable`；存储失败固定 503 `media_storage_unavailable`。只有不属于已知 finalize 路径的未知内部缺陷使用 500 `internal_error`。

### 验证与遗留

本规划任务只创建 Markdown 任务文件，没有执行或修改业务源码、迁移、requirements、Compose、配置、OpenAPI、runbook、map 或 docs。通过只读搜索核对了当前事实：媒体模型只有 metadata、port 只有 delete、POST/DELETE 仍 503、查询/API DTO 仍公开 storage_key、requirements 无 boto3、Compose 无 MinIO；六张后续任务逐项拥有这些缺口且没有遗漏或文件冲突。

路径复核使用 `Test-Path -LiteralPath` 逐项完成。任务49现引用的真实文件是 `.scratch/backend-v1/issues/38-training-record-rules-selectors.md`；当前仓库不存在 `38-training-record-media-rules-selectors.md`。任务49列出的任务48/37/38、两份架构文档、training models/rules/selectors 和三份既有测试均存在。

遗留仅为后续实现与真实 MinIO/PG 验收；技术与产品边界已闭合，无待用户选择的生产厂商决定。

## Comments

### 唯一返修最终独立审查签字（窗口 1，2026-08-11）：通过

- 任务 54 已逐项冻结 `put`、`delete`、`temporary_get_url` / presign 失败均且仅映射为 HTTP 503 `media_storage_unavailable`；`NoSuchKey` 明确作为删除幂等成功处理。
- 三条路径均有真实 Adapter / MinIO 成功对照：`put` 返回 201、`delete` 返回 204、presign 返回有限时短期 URL；旧的无条件 503 占位、500 或其他 503 code 均被明确判为失败。
- 上述矩阵与任务 51 的 put/delete、任务 52 的 presign、任务 53 的 HTTP/OpenAPI 契约一致，未发现剩余最小反例。正式签字通过。

### 四项返修最终复审（窗口 1，2026-08-11）：仍暂不通过

四项原 finding 的主体均已关闭，但相关任务文本仍有一个最小不一致：

- **[P2] 任务54最终HTTP矩阵遗漏第四类存储失败的精确验收。** 任务54当前只明确冻结超大小=413 `media_file_too_large`、超数量=409 `media_limit_reached`、DB finalize=503 `media_persistence_unavailable`；上传/删除故障矩阵与最小反例虽泛称storage失败或DELETE 503，却没有要求真实 `put`、`delete`、`presign` 三条路径逐一断言 503 `media_storage_unavailable`。最小反例：任务54把上传存储失败映射为500，或把签名/删除失败映射为其他503 code，仍可能满足本票明文矩阵，却与任务48/51/52/53冻结的第四类契约不一致。请在任务54精确矩阵中补入“storage put/delete/presign失败=503 `media_storage_unavailable`”，并要求三路径分别冻结。

其余返修核对通过：任务50已同票拥有requirements与suite/runtime，要求移除固定25且保留TEMP前安全解析、安装后freeze全等，任务54只复验；任务49仅保留单表约束，跨record/key/pending_delete由任务51锁后重校验与PG反例保证；任务49引用的真实路径 `38-training-record-rules-selectors.md` 当前确实存在；前三类HTTP code已在48/51/53/54一致冻结。50与54对验证脚本的所有权因依赖链严格串行，不构成并行冲突，其余文件所有权无新冲突。

由于上述第四类在最终票据中仍可能回退，本轮不签字。仅修改任务48 Comments。

### 独立规划审查结论（窗口 1，2026-08-11）：暂不通过

规划的总体状态机、依赖方向和三系统验收框架合理，但存在以下确定性、可执行性缺口：

1. **[P1] boto3 新精确锁与现有发布验证脚本的硬编码25包断言没有同票所有权。** 当前 `verify_backend_v1_suite.ps1` 和 `verify_backend_v1_runtime.ps1` 均要求 `expectedPins.Count -eq 25`。任务50拥有 requirements/boto3，却禁止修改这两个脚本；任务54才获准“纳入新锁”。因此任务50一提交，任务47 clean-venv发布入口立即稳定失败，51–53也无法按规划复用该入口完成验收。应由任务50在同一锁变更切片同步所有硬编码包数入口，或更稳妥地移除错误的固定总数、保留安全精确锁解析与安装后集合全等；任务54只负责执行/汇总阶段7，不应首次修复早已破坏的工具链。
2. **[P1] 任务49把跨表归属/状态要求交给数据库 CHECK，技术上不可执行。** `delete operation.media` 属于同一 `record` 且 media 为 `pending_delete` 需要读取关联行；SQLite/PostgreSQL CHECK 及 Django `CheckConstraint` 不能可靠跨 JOIN 约束，任务又未授权 trigger。最小反例：operation创建后修改关联 media 的 record/storage_state，行内 CHECK 无法阻止。应仅把 null/type/state 等本行组合放入命名 CHECK；同record、pending_delete及不可变key归属应明确为固定锁序下的 policy/command 不变量，并用真实ORM/并发反例冻结，不能要求执行窗口伪造“两库精确约束身份”。
3. **[P1] 公开错误契约仍保留互斥选项，四个TDD seam无法形成唯一红绿预期。** 任务53把文件超限写成“413或400”，并把DB finalize故障写成“500/503”；任务48状态表也保留500/503。最小反例：实现、OpenAPI和任务54分别选择不同状态仍都能声称符合规划。应统一冻结每个已知场景的单一HTTP状态和稳定code，并区分已知可恢复存储/补偿错误与未知内部错误；尤其流式超限必须明确Django解析层如何进入统一错误壳。
4. **[P2] 任务49必读上下文路径错误。** 文件列出 `.scratch/backend-v1/issues/38-training-record-rules-selectors.md`，真实任务为 `38-training-record-media-rules-selectors.md`。按执行协议“只读取列出的上下文”，执行窗口会在认领后立即无法读取必读文件；应修正路径。

其余核对通过：

- 依赖图48→(49,50)→(51,52)→53→54无环；49/50及51/52并行生产文件所有权不重叠，53独占HTTP/OpenAPI，54独占整体验收与发布脚本。
- `ready/pending_delete` 加单一 `MediaStorageOperation` 足以表达最小未完成副作用事实，没有引入通用outbox/workflow引擎；upload cleanup有效key防误删、delete两阶段、NoSuchKey幂等、processing租约/过期重领/退避和崩溃点状态表总体闭合。
- `storage_key`仅保留为内部事实；任务52/53分别从application DTO与HTTP/OpenAPI移除，短期URL只在复用真实scope后生成，pending_delete立即隐藏。
- MIME以magic而非客户端声明为准，大小流式提前停止，数量在record锁下包含pending_delete与未完成upload intents；PG数量/双删/worker/停用竞争、S3中性错误映射与真实MinIO私有bucket/TTL/NoSuchKey验收均有明确反例。
- 任务54要求真实PG+MinIO、独立连接/blocker、有限timeout、两轮、完整DB/object/port终态，以及prefix/bucket对象、PG主/派生库、TEMP/PID清理；fake不作为上线证据。runbook/.env/Compose由有权任务更新，范围未扩张到转码、CDN、分片、病毒扫描或云厂商选择。

由于以上最小反例未关闭，本轮不签字。仅修改任务48 Comments，未修改49–54、业务源码或map。

### 执行窗口交接（窗口 3，2026-08-11）

任务 48 已完成并 resolved。独立审查请重点构造：上传对象成功而 metadata 失败后 operation 是否仍可追；恢复 upload_cleanup 时 key 已被有效 media 引用是否会误删；pending_delete 是否与 delete operation 同事务且查询立即隐藏；NoSuchKey 是否成功；DELETE vs reorder、数量上限、恢复器 vs 用户重试是否被任务54明确签字；DTO/OpenAPI/日志是否彻底移除裸 key/签名 URL。规划没有引入通用工作流引擎，也没有选择云厂商或扩张转码/CDN/分片。

### 最新四项返修（窗口 3，2026-08-11）

1. boto3 锁变更与发布脚本不再分票：任务50同票拥有 requirements 及 suite/runtime 两脚本，必须删除固定25包断言并保持安全 exact-pin 预检、freeze 全等和动态包数；任务54只复验。
2. 任务49数据库约束缩回单表可表达范围；同 record、相同 key、pending_delete 改由任务51固定锁序后的应用重校验和 PG 竞争反例保证。
3. 四类稳定结果已唯一冻结：413 `media_file_too_large`、409 `media_limit_reached`、503 `media_persistence_unavailable`、503 `media_storage_unavailable`；任务48/51/53/54与 OpenAPI 口径一致，不再出现 `413或400`、`500/503`。
4. 当前文件系统逐项核对证明任务49必读路径均存在；真实任务38文件名为 `38-training-record-rules-selectors.md`。不存在的 media 变体没有写入任务。

### 任务54最终存储错误矩阵补强（窗口 3，2026-08-11）

- 最终三系统验收已逐条冻结对象存储 `put`、幂等 `delete`（NoSuchKey 除外）和 `temporary_get_url`/presign 失败：三者统一且只能返回 HTTP 503，`error.code == media_storage_unavailable`。
- 每条故障都有成功对照：put 可达201、delete 可达204、presign 可返回有限 `access_url/expires_at`；因此当前无条件 POST/DELETE 503 的旧 fail-closed 占位行为不能冒充生产故障处理通过。
- 任务54明确把回退到500、其他503 code、半列表/空URL、裸key/SDK细节泄漏或旧 fail-closed 文案视为失败。该矩阵与任务51的 put/delete、任务52的 presign 及任务53/OpenAPI 的503契约一致，未改动这些任务文件。
