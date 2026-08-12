# 53 生产媒体 HTTP 四接缝与 OpenAPI 发布

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 51, 52

## 目标

把既有 media POST/list/detail/DELETE 从 fail-closed 占位切换到真实 application/storage 接缝，并更新受控 OpenAPI。保持 Session/CSRF、scope-first 顺序、multipart 后端流式上传和现有根路由；不增加新端点。

## 必读上下文

- 任务 48、51、52
- 任务 42、46、47
- `docs/architecture/testing-and-environments.md`
- 当前 training serializers/views/urls、错误映射、OpenAPI 生成测试

## 允许修改范围

- `backend/interfaces/api/training/serializers.py`
- `backend/interfaces/api/training/views.py`
- `backend/interfaces/api/training/media_upload.py`（可新增受限流式 upload handler/内容探测）
- `backend/tests/test_training_media_api.py`
- `backend/tests/test_backend_v1_role_closure.py`（仅媒体闭环）
- `backend/tests/test_openapi_scheduling_training.py`
- `backend/tests/test_openapi_artifact.py`
- `openapi/backend-v1.json`
- `scripts/verify_openapi_artifact.ps1`（仅同步新锁/媒体契约验收）
- 本任务文件的 Progress、Answer、Comments

不得修改根/子路由、application、模型/迁移、Adapter/config、requirements/Compose、map 或 docs。

## HTTP 与文件验证契约

- POST 仍为 multipart 字段 `file`，未知/重复字段 400，其他 content type 415；自定义 upload handler 在解析时按配置计数并在超过 byte 上限时停止继续接收，不能先完整读入内存。
- 只读取小前缀识别 JPEG/PNG/WebP 和 ISO-BMFF MP4/QuickTime magic；探测结果是 media_type/content_type 权威值。客户端 Content-Type 只能辅助，伪造、未知、空文件或声明/内容冲突为 400 `invalid_media_file`。
- 文件流可回绕/继续流式传给 command；原始文件名只作为清洗后的显示元数据，绝不参与 key。流式超大小唯一返回统一错误壳 HTTP 413 / `media_file_too_large`；数量超限唯一返回 HTTP 409 / `media_limit_reached`；合法上传 201 返回媒体 DTO 与短期 URL。
- list/detail/记录内嵌媒体返回短期 `access_url` 和 UTC `expires_at`，不含 `storage_key`、内部状态或签名 URL 日志。DELETE 意图事务提交后 pending_delete 立即从查询隐藏；对象及最终 DB 删除成功才返回 204，storage 失败返回 503 `media_storage_unavailable` 且行/key/operation 可恢复；并发 operation 409；scope/权限/状态继续 401→404→403→409。
- 上传或删除的数据库 finalize `DatabaseError` 唯一映射 HTTP 503 / `media_persistence_unavailable`，存储调用失败仍为 HTTP 503 / `media_storage_unavailable`；两者错误码可区分但都不泄露 DB/SDK/key/签名 URL。不得用 500/503 二选一。
- OpenAPI 逐 operation 精确更新：POST 包含 201、400、401、403、404、409、413、415、500、503，其中 413 专用错误 code 仅 `media_file_too_large`；503 响应以 oneOf/枚举等机器可验证形式恰好允许 `media_persistence_unavailable` 与 `media_storage_unavailable`，测试按实际故障逐一冻结，不能退化成任意字符串。DELETE 的成功204与已知错误同样精确冻结。冻结 multipart、URL 字段、无 storage_key、UTC/string ID、x-authorization；不得新增 schema/docs HTTP 路由。

## 红 → 绿 seam 与反例

四个已确认 seam 均先以真实根 Session/CSRF 测试变红，再最小切换：

1. coach 上传 JPEG/MP4 201；owner/member/他课 coach、停用/取消、范围外精确错误。
2. owner/coach/member list/detail URL 可 GET；outsider 404；DTO/artifact 无裸 key。
3. coach DELETE 204；缺 CSRF、无权、storage 失败、并发 operation 精确，失败无假成功。
4. DB finalize 故障通过公开 HTTP 唯一返回 503 `media_persistence_unavailable`，operation 可由任务51重试且无媒体假行；未知、非 finalize 的内部缺陷才保留统一 500 `internal_error`。

反例覆盖伪 MIME、polyglot/截断 magic、超限流提前停止、零字节、数量含 pending upload intents、原始文件名路径注入、SDK异常泄漏、客户端提交 storage_key/url、媒体 503 旧占位仍被无条件返回。

## 验收

- SQLite/PostgreSQL：API/role closure/OpenAPI 定向；POST/DELETE 使用 observable storage fake，但 application/ORM/query/API 全真实。
- 真实 MinIO：真实根 Session/CSRF 上传最小 JPEG/MP4、三角色 URL GET、DELETE 与 bucket 最终零残留；范围外绝不生成 URL。
- OpenAPI：洁净 CPython 3.12 安装新精确锁，两次生成 validate/hash/bytes 与受控 artifact 全等，TEMP=0。

## Answer

已按 TDD 完成生产媒体 HTTP/OpenAPI 切换，且仅修改任务 53 允许范围：

- 现有媒体 POST/list/detail/DELETE 路由改为调用任务 51/52 的公开命令、查询，并在接口边界构造真实 S3-compatible adapter；未复制 application 业务规则。
- POST 严格限定单一 multipart `file`：非 multipart 为 415，未知字段和重复字段为 400；新增按配置逐 chunk 计数的 upload handler，超限立即返回 413 `media_file_too_large`。
- 新增小前缀内容探测，支持 JPEG、PNG、WebP、ISO-BMFF MP4、QuickTime；空文件、伪造、截断、polyglot、声明冲突统一 400 `invalid_media_file`。文件名仅清洗为展示元数据，storage key 仍完全由 application 生成。
- 成功上传返回 201 和短期 `access_url`/UTC `expires_at`；媒体 list/detail、训练记录 list/detail/course singleton 内嵌媒体均签发短 URL，且不再公开 `storage_key` 或内部状态。范围外资源在签名前 404。
- DELETE 仅合法课程教练返回 204；pending-delete 立即隐藏。对象存储失败唯一映射 503 `media_storage_unavailable`，上传/删除 DB finalize 失败唯一映射 503 `media_persistence_unavailable`，均无假 204/201。
- 查询 adapter 改为延迟构造：无媒体的训练记录接口在未配置生产存储时仍正常工作；只有可见媒体确需签名时才 fail closed 为 503，避免破坏既有训练记录 API。
- 受控 OpenAPI 已更新：multipart 请求、201/204/413/两种精确 503、字符串 ID、UTC URL DTO、无 key 以及既有 `x-authorization` 均由自动测试冻结；未新增 schema/docs HTTP 路由。
- `verify_openapi_artifact.ps1` 同步 32 包动态精确锁安全解析，继续拒绝非法/非规范包名并使用 `-ExecutionPolicy Bypass` 可复现入口。

真实验证（工作目录 `D:\newyoga`）：

- SQLite 定向：`36 passed, 1 skipped`（媒体 API、角色闭环、OpenAPI、artifact）。
- PostgreSQL 定向：`36 passed, 1 skipped`；上传与删除 finalize 均通过真实数据库 trigger 反例证明唯一 503，trigger 最终清理。
- 既有训练记录回归（未配置媒体存储）：`49 passed, 1 skipped`。
- 真实 MinIO 根 Session/CSRF：`1 passed, 27 deselected`；最小 JPEG/MP4 上传，owner/coach/member 三角色 URL 真实 GET，outsider 404 且签名调用数不变，教练 DELETE 204；最终 `mc ls --recursive local/newyoga-media` 零输出。
- `manage.py check`：0 issues；`makemigrations --check --dry-run`：No changes detected。
- 洁净 CPython 3.12.13 脚本：32 个锁包集合全等、`pip check` 通过、API/OpenAPI 回归 `150 passed, 1 skipped`；两次生成与受控 artifact hash/bytes 全等，SHA256 `D74481D1EEDCA236E28CF041677C9202856AC06E86C0BA78AB6D9798CA7983E5`；唯一 TEMP 由 finally 清理。

遗留：无任务 53 范围内阻塞。生产环境仍必须提供完整私有 S3-compatible 配置；未配置或存储故障按契约 fail closed。

独立审查返修（2026-08-11）：

- JPEG 不再接受短 magic：增量解析 DQT、DHT、SOF、SOS、熵编码段与最终 EOI，拒绝仅 SOI/EOI、缺段、截断、无 EOI、EOI 后附加内容。
- ISO-BMFF 解析完整 `ftyp` box 长度、major brand、compatible brands；MP4 仅允许明确白名单品牌，QuickTime 仅允许 `qt  `，HEIC/HEIF/AVIF、未知品牌、混合品牌和截断 box 均为 400 `invalid_media_file`。
- 同步补强 PNG 的 IHDR/IDAT/IEND、CRC 与完整性检查，以及 WebP RIFF 声明长度和 VP8/VP8L/VP8X chunk 完整性检查。
- 新增可观察三 chunk upload handler 契约：第二个 chunk 首次越界即抛 `MediaFileTooLarge`，第三个 chunk 保持未读取；根 HTTP 同时冻结 413 `media_file_too_large`、storage 零调用和媒体表零写入。
- TDD 红灯真实结果：旧实现对仅 SOI/EOI、缺最终 EOI 的结构化 JPEG、HEIC、未知 brand、截断 `ftyp` 共 5 个反例错误返回 201；返修后专项 `18 passed`。
- 返修后 SQLite 定向 `42 passed, 1 skipped`；PostgreSQL 定向 `42 passed, 1 skipped`；真实 MinIO `1 passed, 33 deselected`；训练记录回归 `22 passed`；洁净 OpenAPI/API `156 passed, 1 skipped`，32 包精确锁、双生成与受控 artifact 仍为 SHA256 `D74481D1EEDCA236E28CF041677C9202856AC06E86C0BA78AB6D9798CA7983E5`，TEMP 清理通过；`check` 与迁移漂移通过。OpenAPI 契约未变化，因此受控 artifact 无需改写。

任务54错误顺序返修（2026-08-12）：

- 根 HTTP 新增真实反例，冻结 reorder/DELETE 在范围外、无写权限和课程已取消时分别为 404/403/409；即使生产 storage 未配置或 adapter 构造会失败，也必须保持上述 application 结果且外部 storage 构造/调用为零。
- reorder 和 DELETE 现在均先调用既有公开 `validate_training_record_media_upload` 写入预检；404/403 的资源隐藏区分继续调用既有公开 `get_training_record` 查询，使用仅满足 DTO 的零外部 I/O scope port，不复制账号、角色、归属或生命周期规则。
- DELETE 向既有公开 `delete_training_record_media` 命令传入 lazy port；只有命令内部完成账号→课程→教练→记录→目标媒体锁定及重校验后，首次真正 `storage.delete` 才构造 S3 adapter。目标媒体不存在或跨记录时也由命令在 adapter 构造前稳定 404。
- 红灯证据：旧实现 owner/member reorder 与 DELETE 在 adapter 构造失败时返回 503（测试注入时表现为 500），取消课程路径同样被提前 query/adapter 遮蔽；修复后根反例 `1 passed`。
- 返修后 SQLite 定向 `43 passed, 1 skipped`，PostgreSQL 定向 `43 passed, 1 skipped`，真实 MinIO 根 Session/CSRF `1 passed, 34 deselected`；OpenAPI/artifact 定向包含在双库结果中，`check` 0 issues，迁移漂移 `No changes detected`。HTTP/OpenAPI 响应契约未改变，受控 artifact 无需重新生成。

## Comments

### 独立正式审查（2026-08-11，code-review 双轴）

结论：**不通过**。

- [P1][Spec / Standards] `backend/interfaces/api/training/media_upload.py` 的内容真实性识别只检查极短文件头，不能证明文件是所声明的有效媒体。确定反例：仅 `FF D8 FF D9` 的 4 字节截断 JPEG 会被接受；任意 `ftyp` 且 major brand 不是 `qt  ` 都被当成 MP4，因此 `00 00 00 18 66 74 79 70 68 65 69 63`（HEIC）或 `ftypJUNK` 配合声明 `video/mp4` 会进入成功上传，而应稳定返回 HTTP 400 / `invalid_media_file`。现有测试只覆盖 `mp42`/QuickTime 正例和不足分支长度的截断反例，无法杀死该实现。需要验证 JPEG/PNG/WebP 的最小结构完整性，并将 ISO-BMFF 限定为明确允许的 MP4/QuickTime compatible brands；增加 HEIC/AVIF/未知 brand 及“刚够 magic 长度但仍截断”的反例。
- [P2][Standards] 超限上传测试仅使用 4 字节、通常单 chunk 的输入，只能证明最终返回 413 且未调用存储，不能证明超过 byte 上限后立即中止、没有继续读取剩余流。应增加可计数的多 chunk 流，冻结实际读取上界与后续 chunk 未被消费；否则“完整读完后再报 413”的回退仍可全绿。

其余审查项未发现确定阻断：改动限于任务 53 授权范围；HTTP 层未复制任务 51/52 的事务业务；Session/CSRF、scope-first、稳定错误壳、无 `storage_key` DTO、短期 URL、DELETE fail-closed、OpenAPI 201/204/413/两类 503、无 schema/docs HTTP 路由，以及真实 MinIO 清理测试的结构均符合任务边界。

独立验证：尝试用 bundled CPython 3.12 加仓库现有 `.venv` site-packages 运行媒体 API、角色闭环、OpenAPI 与 artifact 定向，共收集到 36 个测试，但在导入阶段因该旧 `.venv` 未安装新增 `boto3`（`ModuleNotFoundError: boto3`）产生 27 errors / 9 failures / 1 skipped；这是本机旧依赖环境不完整，未作为实现 finding。静态审查同时核对了任务 Answer 记录的洁净 SQLite/PostgreSQL 各 `36 passed, 1 skipped`、真实 MinIO `1 passed, 27 deselected`、洁净 OpenAPI `150 passed, 1 skipped` 与 TEMP=0 证据，但这些绿测未覆盖上述两个反例。

执行窗口自审：TDD 红灯包含空文件错误码被通用校验遮蔽、scope-first 误成 403、受控 artifact 漂移，以及洁净回归暴露的“无媒体记录因 eager adapter 构造误返 503”；均加入最小反例后修复。SQLite、PostgreSQL、真实 MinIO 和洁净 OpenAPI 验收现均通过，等待独立审查。

### 独立审查返修（2026-08-11，执行窗口）

已逐项关闭正式审查的两个 finding：P1 由 5 个会杀死旧短-magic 实现的 HTTP 反例驱动，现采用结构化增量验证并保留流位置；P2 同时在 upload handler 公共接缝和根 HTTP 接缝冻结“首个越界 chunk 立即停止、尾 chunk 未读、413、storage/DB 零写”。双库、真实 MinIO、OpenAPI、check、迁移漂移均复跑通过，Progress 保持 resolved，等待独立复审签字。

### 任务54错误顺序返修（2026-08-12，执行窗口）

任务54洁净 SQLite 全量发现的唯一失败已按 TDD 关闭：reorder/DELETE 不再为预读响应 DTO 而提前签名媒体或构造 adapter。实现只组合任务51已有公开 application 预检、查询和真实命令；没有在 HTTP 复制课程状态、角色、scope 或媒体归属判断。SQLite、PostgreSQL、真实 MinIO、OpenAPI/check/迁移漂移均通过，Progress 保持 resolved，等待任务54恢复全量验收。

### 独立最终复审签字（2026-08-11）

结论：**通过，正式签字。** 上次 P1/P2 均已关闭，未发现新问题。

- JPEG 已由短 magic 改为增量结构校验：要求 SOI、有效长度段、DQT/DHT/SOF/SOS、非空熵数据和唯一末尾 EOI；仅 SOI/EOI、缺必要段、段体截断、缺 EOI、EOI 后尾随内容均稳定 `invalid_media_file`，任务内合法最小 JPEG 正向通过。
- PNG 已冻结 signature→IHDR（尺寸非零）→IDAT→IEND、chunk 长度/CRC及末尾无尾随；WebP 已冻结 RIFF 声明长度、WEBP、VP8/VP8L/VP8X chunk 边界及末尾无尾随。此次补强没有退回仅凭文件头接受。
- ISO-BMFF 读取并验证完整 `ftyp` box 长度、4-byte 对齐、major/compatible brands。MP4 仅接受显式白名单，QuickTime 仅接受纯 `qt  `；HEIC/HEIF/AVIF、未知品牌、MP4+非白名单混合品牌、截断 box 均拒绝，合法最小 MP4/QuickTime 通过。
- `LimitedMediaUploadHandler` 的可观察三 chunk 反例证明：第二块使累计值首次超过限制即抛 413 对应异常，第三块未读取；根 HTTP 反例同时冻结 HTTP 413 / `media_file_too_large`、storage 零调用及媒体 DB 零写。没有用单 chunk 结果冒充提前中止证据。
- 返修改动仍在任务 53 授权的 media upload helper/API 测试及任务交接范围内；未发现 application、模型/迁移、根路由、map 或任务 51/52 契约越界。Session/CSRF、scope-first、OpenAPI、真实 MinIO 与无 key 泄漏契约未回退。

独立可执行验证：使用 bundled CPython 3.12 加仓库 Django 依赖直接调用真实 `detect_media_content`，3 个正例（合法最小 JPEG、MP4、QuickTime）全部返回预期类型；6 个反例（仅 SOI/EOI、JPEG 缺 EOI、JPEG EOI 尾随、HEIC、MP4+HEIC 混合品牌、AVIF）全部抛 `invalid_media_file`，命令退出 0。另逐行核对新增 handler/根 HTTP 测试及任务记录的 SQLite/PostgreSQL `42 passed, 1 skipped`、MinIO `1 passed, 33 deselected`、洁净 OpenAPI `156 passed, 1 skipped`、TEMP 清理证据；本机旧 `.venv` 仍缺 boto3，未将其冒充为洁净全套复跑结果。

### 任务54错误顺序返修独立复审签字（2026-08-12）

结论：**通过，正式签字。** 任务54发现的唯一错误顺序反例已闭环，无新 finding。

- reorder 与 DELETE 均先调用既有公开 application 写预检；范围外/不可写的隐藏区分只组合公开 `get_training_record` 查询与零外部 I/O 的 scope port。因此 outsider 为 404、owner/member 为 403、取消课程为 409 `course_cancelled`，即使 storage 未配置或 `_storage()` 构造被设置为立即失败，也不会被 503 遮蔽，adapter 构造与外部 storage 调用均为零。
- DELETE 仅把 `_LazyMediaDeleteStorage` 传入公开 `delete_training_record_media`。application 先完成账号→课程→教练→记录→目标媒体的固定锁定、锁后权限/生命周期/归属重校验、pending-delete operation 与 lease 校验，到真实 `storage.delete` 调用点才首次构造 S3 adapter；正常成功/存储故障路径仍由任务51命令拥有业务语义。
- HTTP 层没有复制账号角色、课程教练归属、课程取消/档案状态或媒体归属规则；新增逻辑只是公开 application seam 的顺序组合与惰性 port。改动仍限任务53授权的 training view、API测试及任务交接，未改 application、模型/迁移、根路由、map 或 OpenAPI artifact；Session/CSRF、响应码集合和 MinIO路径无回退。

独立验证使用 bundled CPython 3.12、`requirements/resolved.txt` 的32项锁定依赖和一次性 venv：任务54原失败测试加新错误顺序反例 `2 passed`；完整 `test_training_media_api.py` 加任务54原失败测试 `35 passed, 1 skipped in 37.54s`，退出0。另一个独立 Standards 复跑覆盖媒体API/OpenAPI/artifact为 `40 passed, 1 skipped`。两次临时环境均由 `finally` 清理；本轮未把未执行的 PostgreSQL/MinIO冒充独立结果，静态核对执行窗口记录的 PostgreSQL `43 passed, 1 skipped` 与真实MinIO `1 passed, 34 deselected`，未见契约回退。
