# 50 S3-compatible 私有存储 Adapter 与真实 MinIO

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 48

## 目标

把既有假设性的删除端口深化为一个小型文件存储 Interface，并提供官方 Python S3 SDK 的生产 Adapter、严格配置和本地真实 MinIO。图片/视频共用一个私有 bucket；不实现业务命令、数据库状态机、HTTP、转码、CDN、分片或后台调度。

## 必读上下文

- `.scratch/backend-v1/issues/48-plan-production-media-storage.md`
- `.scratch/backend-v1/issues/41-training-media-commands-storage-port.md`
- `.scratch/backend-v1/issues/47-backend-v1-closure-review.md`
- `docs/architecture/backend-boundaries.md`
- `docs/architecture/testing-and-environments.md`
- `backend/application/ports.py`、`backend/config/settings.py`、requirements、Compose、`.env.example`

## 允许修改范围

- `backend/application/ports.py`
- `backend/infrastructure/storage/**`（可新增）
- `backend/config/media_storage.py`（可新增）与 `backend/config/settings.py`（仅读取媒体配置）
- `backend/tests/test_file_storage_port.py`
- `backend/tests/test_media_storage_config.py`
- `backend/tests/test_s3_storage_adapter.py`
- `requirements/base.txt`、`requirements/resolved.txt`
- `compose.yaml`
- `.env.example`
- `scripts/verify_backend_v1_suite.ps1`（仅同步安全精确锁验证，不改业务验收矩阵）
- `scripts/verify_backend_v1_runtime.ps1`（仅同步安全精确锁验证，不改运行 smoke）
- 本任务文件的 Progress、Answer、Comments

不得修改 training 模型/迁移、命令/查询、API、OpenAPI、runbook、map 或 docs。

## 冻结 Interface、配置与 Adapter

- 深 Interface 只暴露调用方所需的 `put(key, stream, size, content_type)`、幂等 `delete(key)`、`temporary_get_url(key, ttl_seconds) -> TemporaryAccess(access_url, expires_at)`；可观察 fake 与真实 Adapter 均满足相同契约。调用方生成 key，Adapter 不接收原始文件名。
- 官方 SDK 采用 `boto3`，同时更新直接依赖与 CPython 3.12 洁净精确锁；不得用 MinIO 非官方客户端替代生产 Interface。
- requirements 与两个任务47发布脚本必须在同一提交切片同步：删除 `expectedPins.Count == 25` 固定总数，保留“创建 TEMP/venv 前拒绝 URL/editable/path/非精确/规范名重复”的安全解析，并在安装后用规范化 `pip freeze` 与当前完整锁集合全等比较。不得改成新的 boto3 相关硬编码包数；脚本输出实际 `locked_packages=<动态数量>`。
- 配置真实读取并严格验证：内部 endpoint、对客户端可达且允许签名的 public endpoint、region、access key、secret、私有 bucket、allowed MIME、单文件 byte 上限、每记录数量上限、GET URL TTL。保守默认：JPEG/PNG/WebP/MP4/QuickTime、100 MiB、20 项、300 秒；凭证/bucket/endpoint 无生产默认。
- key 只能匹配 `training-records/<正整数record_id>/<32位小写hex>`，无原始文件名、`..`、反斜杠、重复斜杠或用户片段。
- bucket 必须私有；本地 Compose 增加 MinIO 健康检查和一次性初始化容器，只创建同一 bucket 并保持匿名访问关闭。不得自行选择云厂商。
- Adapter 将超时、连接、认证、bucket、上传/删除/签名异常转换为少量中性存储异常；delete 对不存在对象视为成功。日志/异常不得含 secret、签名 URL 或文件内容。

## 红 → 绿 seam 与反例

1. 红：Interface fake 缺 put/presign；绿：同一契约覆盖流式 put、幂等 delete、有限 TTL URL。
2. 红：缺失/非法 endpoint、bucket、TTL、大小、数量、MIME 被接受；绿：配置模块在网络调用前 fail closed，`.env.example` 与真实读取双向一致。
3. 红：key 含文件名、路径穿越或错误 record prefix；绿：Adapter 在 SDK 前拒绝。
4. 红（真实 MinIO）：bucket 可匿名 GET、图片/视频不能共桶、删除不存在报错、URL 永久有效或泄露内部 endpoint；绿：真实 put→短期 GET→delete→404，匿名无签名拒绝，public endpoint 正确，secret 不出现在响应/日志。
5. 反例：fake 通过就宣称生产上线；SDK 在导入时联网；自动公开 bucket；为视频增加转码/分片接口。
6. 红：加入 boto3 后 suite/runtime 因固定25包稳定失败；绿：两脚本动态读取同一精确锁，非法锁仍在创建 TEMP 前拒绝，合法新锁 clean venv/freeze 全等。

## 验收

- SQLite/PostgreSQL：配置和端口专项均运行且不得访问数据库，证明数据库选择不改变 Adapter Interface。
- 真实 MinIO：Compose 健康后用唯一 key 分别上传最小 JPEG 与 MP4 fixture，验证私有匿名拒绝、presigned GET、幂等双删和最终 bucket 前缀零残留。
- 洁净环境：任务 47 的 suite/runtime 两个入口都用新锁真实运行；`pip check`、freeze 全等、实际动态包数、成功/故意非法锁路径 TEMP=0。任务50未同时修好两个入口不得 resolved，不能把工具链破坏留给任务54。

## Answer

已按 TDD 完成 S3-compatible 私有存储基础设施切片，未修改业务命令、API、模型、迁移、任务49或总控地图。

实现：

- 深化 `FileStoragePort`：冻结流式 `put`、幂等 `delete`、有限期 `temporary_get_url`、`TemporaryAccess` 和不泄密的中性 `StorageUnavailableError`；可观察 fake 与真实 Adapter 共用协议。
- 新增严格、无网络副作用的媒体配置读取：必需的 internal/public endpoint、region、凭证、私有 bucket 必须成组提供；MIME、100 MiB、20项、300秒有保守默认；非法/部分配置在 SDK 调用前 fail closed，敏感字段不进入 repr。
- 新增官方 boto3 `S3FileStorage`：使用私有 bucket、SigV4 path-style、独立 internal/public client、有限连接/读取超时和重试；严格拒绝非 `training-records/<正整数>/<32位小写hex>` key；流式 put、短期 GET 签名、幂等 delete 与 NoSuchKey、连接/认证/bucket/SDK 异常的稳定安全映射均有专项证据。
- Compose 新增版本固定的 MinIO、健康检查和一次性 `mc` 初始化，仅创建 `newyoga-media` 并显式关闭匿名访问；`.env.example` 与配置真实读取字段双向一致，图片/视频共用该私有 bucket。
- 直接依赖加入 `boto3>=1.40,<1.41`，CPython 3.12 洁净解析为 32 个精确包；两个任务47脚本均删除固定25包假设，继续在 TEMP 创建前安全解析 exact pins，并在安装后规范化比较完整 `pip freeze` 集合。suite 增加仅供锁验收的 `-RequirementsPath` 接缝，未改变业务验收矩阵。

红→绿证据：

- 红：三个专项首次收集即因 `TemporaryAccess`、`config.media_storage`、`botocore` 缺失失败。
- 绿（SQLite选择）：`20 passed, 1 skipped`；绿（未连接的 PostgreSQL URL 选择）：`20 passed, 1 skipped`，证明配置/端口专项不访问数据库且数据库选择不改变 Interface。
- 真实 MinIO：固定镜像成功拉取，服务 healthy、初始化容器成功；最小 JPEG 与 MP4 在同一私有 bucket 分别完成 put→匿名 GET 401/403→presigned GET 字节全等→幂等双删→404，最终 `KeyCount == 0`；专项 `11 passed`。
- 洁净锁普通路径：任务47 suite（SQLite）成功，`pip check`、freeze 全等、迁移、check、漂移、OpenAPI 确定性与全量均通过，`727 passed, 59 skipped`，`locked_packages=32`，`suite_cleanup=complete`，开发 SQLite 指纹不变；runtime 成功完成真实迁移/WSGI/有限 runserver/401 Session smoke，`locked_packages=32`，PID与TEMP清理完成，开发 SQLite 指纹不变。
- 故意非法锁：suite/runtime 均在创建 TEMP 前非零拒绝；验收前后 `newyoga-task47-*` 目录均为0。合法 suite/runtime 均通过 `powershell.exe -NoProfile -ExecutionPolicy Bypass` 入口运行。

返修补充：存储异常已彻底断开SDK异常的 cause/context/traceback链；配置在SDK前拒绝非法端口；两个发布脚本在TEMP前拒绝首尾非法的包名（含 `..==1.0`）；真实MinIO finally按本次key集合机器复查零残留，并确保主流程故障或cleanup故障均非零退出。返修专项SQLite/PostgreSQL选择均为 `22 passed, 1 skipped`，正常真实MinIO为 `11 passed`，32包锁保持不变且洁净runtime再次通过。

遗留：本任务只交付存储端口、生产可用 Adapter 和本地真实 MinIO seam；上传编排、持久化补偿/恢复器、HTTP 与 OpenAPI 仍由任务51—54交付，不能据此宣称业务媒体上传已经上线。

任务54真实 presign 返修（2026-08-12）：`generate_presigned_url` 是纯本地操作，旧实现会为不存在 bucket/key 返回不可用 URL。现 `temporary_get_url` 在签名前通过 internal S3 client 对同 bucket/key 执行 `HeadObject`；仅目标对象真实存在且当前凭证可读时才由 public client 签发短期 URL。missing bucket、missing key、错误凭证、服务不可达、timeout/connection/SDK 失败均转换为无 cause/context 的 `StorageUnavailableError(operation="presign")`，不泄漏 endpoint、凭证、key 或 SDK 细节；NoSuchKey 仅在 delete 保持幂等成功，不再是 presign 成功。

性能/一致性契约：每次媒体签发对应一次目标对象 HEAD，不下载对象；多媒体列表逐对象验证，后项 HEAD 失败时由任务52查询整体失败，不返回部分 DTO。真实 MinIO 正确 bucket/object 的短 TTL URL 仍可 GET 原字节。

TDD 与验证：旧实现专项红灯 `4 failed`（成功序列缺 HEAD，NoSuchBucket/NoSuchKey/AccessDenied 三类未报错）；返修后 adapter 单元 `13 passed, 1 skipped`，真实 MinIO adapter `15 passed`，覆盖正确 bucket 成功以及 missing bucket/key、服务不可达、错误凭证稳定失败。Progress 保持 resolved，等待独立复审。

## Comments

待独立审查。执行窗口自检未发现越界修改；生产云厂商仍未选择，Adapter 仅依赖 S3-compatible 契约。

### 独立技术审查（窗口2，2026-08-11）：暂不通过

仓库当前没有 `.git`，无法按提交基点生成三点 diff；本次以任务50允许修改文件的当前内容作只读审查，并分别核对 Standards 与 Spec。发现以下确定问题：

1. **[P1][Standards/Spec] 中性存储异常仍通过异常链泄露SDK原异常。** `backend/infrastructure/storage/s3.py:73,82,84,99` 均使用 `raise StorageUnavailableError(...) from error`。外层 `str(error)` 虽安全，但常规 traceback、`logger.exception` 或异常采集会继续输出 `__cause__`，其中可包含内部 endpoint、bucket或请求信息，违反“日志/异常不得含secret、签名URL或内部信息”。真实最小反例：令 fake 抛 `EndpointConnectionError(endpoint_url='http://sensitive-internal:9000')`，结果 `outer_safe=true` 但 `cause_leaks=true`。现有测试只检查外层字符串，属于假阴性。应禁止链出原SDK异常（或只链严格脱敏的中性内部异常），并加入 traceback/log capture 反例；put/delete/presign三条路径都要覆盖。
2. **[P1][Spec] endpoint非法端口未在配置层fail closed。** `backend/config/media_storage.py:54-60` 解析URL后从未访问/验证 `parsed.port`。internal与public endpoint设为 `http://host:99999` 时，`load_media_storage_config` 实测返回 enabled配置（`invalid_port_accepted=true`），直到后续SDK client构造才可能抛裸 `ValueError`，不符合“SDK/网络调用前严格配置拒绝”。应把缺失/越界/非canonical端口转为 `ImproperlyConfigured`，并分别覆盖internal/public endpoint。
3. **[P1][Spec] 两个发布脚本的锁名称语法仍允许路径形态越过TEMP前预检。** `scripts/verify_backend_v1_suite.ps1:27` 与 `verify_backend_v1_runtime.ps1:29` 使用 `[A-Za-z0-9_.-]+`，实测 `..==1.0`、`-local==1.0`、`.hidden==1.0` 全部 `accepted=True`。它们会进入创建TEMP/venv后才由pip拒绝，违反“安装环境创建前拒绝path/非法锁条目”。包名应冻结为首尾字母数字、内部才允许 `._-` 的规范形式，并给以上能骗过旧实现的反例；两脚本须同步。
4. **[P1][Spec] 真实MinIO失败路径没有闭环证明零残留。** `backend/tests/test_s3_storage_adapter.py:141` 只在成功主路径断言整桶 `KeyCount==0`；`finally`（142-144）仅逐key调用delete，未在清理后查询本次key/prefix确实不存在，也未独立收集cleanup错误。若put/GET/中间断言失败，测试可能留下对象；若cleanup失败，又会覆盖原始故障，均不满足成功/失败最终零残留。应使用本次唯一prefix/key集合，在finally中有限清理、独立记录清理异常并查询每个本次key不存在；不要依赖共享持久桶原本为空。

其余核对通过：Port精确包含流式put/幂等delete/temporary_get_url；key正则拒绝文件名、穿越、前导零、大写hex和重复斜杠；NoSuchKey幂等；配置默认范围、敏感字段repr、`.env.example`读取清单双向一致；Compose固定MinIO/mc镜像、健康检查、同一私桶且匿名关闭；requirements为32个精确包，洁净 `pip check`/freeze计数32；未修改commands/API/training模型/迁移/任务49/map。

独立实跑证据：洁净CPython 3.12临时venv中 `pip check`通过、`freeze_count=32`，端口/配置/S3专项 `20 passed, 1 skipped`；真实Compose MinIO healthy且init退出0，真实专项 `11 passed`，匿名拒绝、JPEG/MP4同桶、presigned GET字节一致、幂等双删均通过，审查结束时递归列桶为空。上述成功证据不能覆盖四个失败反例，因此本轮不签字。未修改实现或总控地图。

### 执行窗口返修（2026-08-11）

已按上述四项 P1 逐项完成最小 TDD 返修，任务保持 `resolved`：

1. SDK 的 put/delete/presign 捕获发生后先退出 `except` 边界，再抛新的中性异常，不再链出SDK原异常。三条路径反例现在同时断言 `__cause__ is None`、`__context__ is None`，并格式化完整 traceback 确认不含敏感 internal endpoint；红测曾精确显示三条路径的 cause 均为带 `internal-secret` 的 `EndpointConnectionError`，修复后转绿。
2. endpoint 配置显式读取并校验 `parsed.port`，把解析异常、0和超过65535统一转换为 `ImproperlyConfigured`；internal `:99999` 与 public `:0` 红测均已转绿，SDK构造前 fail closed。
3. suite/runtime 的包名语法同步收紧为首尾必须是字母数字、仅内部允许 `._-`。临时把真实锁加入 `..==1.0` 后，两入口均在TEMP创建前非零拒绝：`before=0 suite_exit=1 mid=0 runtime_exit=1 after=0`；随后恢复原锁。成功对照 runtime 重新以洁净CPython 3.12运行通过，`pip check`/freeze全等、`locked_packages=32`、PID/TEMP清理完成，开发SQLite指纹不变；独立洁净venv再次确认 `freeze_packages=32, diff=0`。
4. 真实MinIO测试的 `finally` 现在逐key有限删除、独立收集清理错误，并由独立 boto3 observer 按本次key集合查询残留；删除、观察或残留任一失败均使测试非零。正常路径仍为 `11 passed`。对象创建完成后注入主路径失败得到 `forced_exit=1`，finally后机器查询 `bucket_objects=0 test_prefix_objects=0`；独立注入cleanup失败得到 `cleanup_failure_exit=1`，实际删除后机器查询仍为0，证明清理故障不会被吞掉。

返修最终专项在SQLite与未连接PostgreSQL URL两种选择下均为 `22 passed, 1 skipped`；真实MinIO成功、主路径故障和cleanup故障三组均按冻结结果通过外层验收。未修改commands/API/model/migration/任务49/map。

### 四项返修最终独立复审（窗口 2，2026-08-11）：通过

四项原 finding 均已关闭，本轮明确签字通过：

- put/delete/presign 三条 SDK 失败路径均在退出 `except` 后抛出中性 `StorageUnavailableError`；定向反例逐条确认 `__cause__ is None`、`__context__ is None`，完整 traceback 与外层文本均不含注入的内部 endpoint/secret。独立专项结果为 `3 passed, 8 deselected`，完整端口/配置/Adapter 专项为 `22 passed, 1 skipped in 0.24s`。
- internal/public endpoint 都会在 SDK 构造前读取并校验 `parsed.port`；解析异常、0、超过 65535 均稳定转为 `ImproperlyConfigured`，现有测试分别冻结 internal `:99999` 与 public `:0`。
- suite/runtime 两个冻结入口使用相同的首尾字母数字 exact-pin 语法，并在创建 `taskRoot`/TEMP 前解析锁文件；`..==1.0`、`-local==1.0`、`.hidden==1.0` 均被拒绝，合法规范名仍接受，两份 PowerShell 脚本 AST 解析通过。此前记录的实际故障注入证明两入口均非零且 TEMP 前后为 0，洁净成功对照仍为 32 包、`pip check` 与 freeze 全等。
- 真实 MinIO 独立复跑：正常 Adapter 文件为 `11 passed in 0.68s`；注入 `FORCE_MINIO_TEST_FAILURE=1` 时测试按预期退出 1，外部 observer 得到 `training-records/7/` 前缀 `residue_count=0`；注入 `FORCE_MINIO_CLEANUP_FAILURE=1` 时同样按预期退出 1，observer 再次得到 `residue_count=0`。finally 使用本次随机 key 集合逐项删除并机器复查，主流程故障或清理故障均不会被吞掉。

未发现四项返修引入新的 Standards/Spec 回归或范围越界；本轮除本 Comments 签字外未修改实现、测试、总控地图或其他任务。

### 任务54真实 presign 返修（2026-08-12，执行窗口）

已关闭真实 MinIO missing bucket 仍返回本地签名 URL 的 P1。修复完全位于任务50授权的 adapter 深模块及其测试，没有把对象存在性探测复制到 query/API，也未修改 application 业务规则、模型/迁移、配置、Compose、requirements 或 map。真实 MinIO 正反例和无异常链断言通过，任务保持 resolved，等待独立复审签字。

### 任务54真实 presign 返修独立复审签字（2026-08-12）

结论：**通过，正式签字。** 未发现确定反例。

- `temporary_get_url` 先经 internal client 对配置中的真实 bucket 与精确 storage key 执行 `HeadObject`；只有 HEAD 成功后才由 public endpoint client 生成带有限 `ExpiresIn` 的 GET URL。HEAD 失败时 public signer 零调用。
- missing bucket、missing key、AccessDenied/错误凭证、服务不可达，以及 HEAD/签名阶段的 `BotoCoreError`/`ClientError` 均在退出捕获边界后转换为无 cause/context 的 `StorageUnavailableError(operation="presign")`；异常文本/traceback不含内部endpoint、凭证或key。delete的NoSuchKey幂等语义未被误用于presign。
- 真实 MinIO 正向对照完成 HEAD→public presign→HTTP GET，读取字节与上传原文完全一致；missing bucket/key、不可达服务和错误凭证真实反例均稳定失败，finally删除本次对象。
- 返修改动限于任务50授权的adapter、adapter测试及任务记录；未把对象探测复制进query/API，未修改application业务规则、模型/迁移、配置契约、OpenAPI或map。

独立复跑：使用 bundled CPython 3.12、32项锁定依赖、SQLite ORM与当前 healthy MinIO，联合执行任务50 adapter及任务52 media/record query专项为 `36 passed in 44.72s`；随后 `manage.py check` 为0 issues，`makemigrations --check --dry-run` 为`No changes detected`。一次性venv及环境变量已由finally清理。
