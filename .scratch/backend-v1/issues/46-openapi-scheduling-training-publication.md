# 46 排课/训练 OpenAPI 契约与构建产物

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 45

## 目标

补齐 scheduling/training 的真实 OpenAPI 契约，并生成可复现、机器校验、纳入版本控制的后端 V1 schema 构建产物。首版明确不提供任何 schema HTTP 端点，不改变现有业务端点、查询语义或媒体 fail-closed 状态。

## 必读上下文

- `AGENTS.md`
- `.scratch/backend-v1/spec.md`
- `.scratch/backend-v1/execution-protocol.md`
- `.scratch/backend-v1/issues/44-plan-role-queries-backend-closure.md`
- `.scratch/backend-v1/issues/45-openapi-foundation-core-resources.md`
- `.scratch/backend-v1/issues/35-stage4-integration-review.md`
- `.scratch/backend-v1/issues/43-stage5-integration-review.md`
- `docs/architecture/api-auth-permissions.md`
- `docs/architecture/testing-and-environments.md`
- `backend/config/urls.py`（只读，用于证明没有 schema 路由）
- `backend/interfaces/api/schema.py`
- `backend/interfaces/api/scheduling/`
- `backend/interfaces/api/training/`
- 对应现有 API 测试

## 允许修改范围

- `backend/interfaces/api/schema.py`
- `backend/interfaces/api/scheduling/`
- `backend/interfaces/api/training/`
- `openapi/backend-v1.json`（可新增，必须由生成器产生）
- `backend/tests/test_openapi_scheduling_training.py`（可新增）
- `backend/tests/test_openapi_artifact.py`（可新增）
- `scripts/verify_openapi_artifact.ps1`（可新增；仅洁净生成、产物比较与临时目录清理）
- 本任务文件的 `Progress`、`Answer`、`Comments`

不得修改根 URLConf、application、模型、迁移、既有路径、requirements、map、架构或领域文档。首版安全决策是“仅发布构建产物，不发布 HTTP schema”；匿名、Session 登录后或 owner-only schema 端点均不在本任务授权内，未来如需 HTTP 暴露必须另行作安全/业务决策。

## 实现与反例

- 冻结 course list/detail/cancellation、venue availability/usage、training plans、training records、course singleton record、media list/order/detail/upload/delete 的真实方法和 DTO。
- 精确描述角色 scope、Session/CSRF、401→404→403→409 顺序、严格 JSON/multipart/query、canonical 签名游标、字符串 ID、UTC 时间。
- 媒体 POST/DELETE 必须声明生产存储未就绪时的稳定 503；不得描述为成功上传/删除，也不得公开 `storage_key` 作为客户端写字段。
- `openapi/backend-v1.json` 必须由任务 45 的生成器从真实根路由生成，通过校验且连续两次生成逐字节相同；测试重新生成并精确比较构建产物，防止陈旧 schema。
- 根 URLConf 及业务 reverse 结果必须保持不变。测试明确证明不存在 schema/docs HTTP 路由，匿名请求不能获取构建产物；不能以“只读”为理由扩大公开面。
- 反例：训练记录出现 DELETE、遗漏课程 singleton、availability 允许 coach/member、媒体声明成功 2xx、schema/docs HTTP 路由被新增、同一 operationId 重复、输出含内部 ORM/数据库异常结构、合法代码变更后构建产物未同步。
- `scripts/verify_openapi_artifact.ps1` 接收必填绝对路径 `-BootstrapPython` 和可选 `-DatabaseUrl`，按任务 45 相同规则验证 CPython 3.12，在唯一 TEMP 根目录创建洁净 venv、从 `requirements/resolved.txt` 安装并 `pip check`。脚本连续生成两个临时 JSON，分别校验，再以 SHA256 与逐字节比较证明二者相同且都与 `openapi/backend-v1.json` 完全相同；任一差异 `throw`。
- 所有 generated 文件只能位于该唯一 TEMP 根目录，禁止写入 `openapi/` 或仓库其他位置。脚本以 `$ErrorActionPreference='Stop'`、外部退出码检查和 `try/finally` 保证成功/失败均删除精确临时根目录；删除后仍存在即 `throw`。

## 验收命令

```powershell
$workspacePython = 'C:\Users\82759\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
if (-not (Test-Path -LiteralPath $workspacePython -PathType Leaf)) { throw "Bundled CPython missing: $workspacePython" }
$pythonVersion = & $workspacePython --version 2>&1
if ($LASTEXITCODE -ne 0 -or $pythonVersion -notmatch '^Python 3\.12\.') { throw "Expected bundled CPython 3.12, got: $pythonVersion" }
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\verify_openapi_artifact.ps1 -BootstrapPython $workspacePython
if ($LASTEXITCODE -ne 0) { throw 'SQLite artifact verification failed' }
docker compose up -d postgres
if ($LASTEXITCODE -ne 0) { throw 'docker compose up failed' }
docker compose exec -T postgres pg_isready -U newyoga -d newyoga
if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL readiness failed' }
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\verify_openapi_artifact.ps1 -BootstrapPython $workspacePython -DatabaseUrl 'postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga'
if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL artifact verification failed' }
```

## Answer

### 结果摘要

- 补齐 scheduling 的课程列表/详情/创建/修改/取消、场馆 availability/课程使用列表契约；补齐 training plans、training records、course singleton record、media list/order/detail/upload/delete 契约。
- 所有业务与关系 ID 均为 JSON string；时间字段为 OpenAPI `date-time`，真实响应继续输出 UTC；列表声明真实 1..100 page size、各自默认值及 application-signed canonical opaque cursor。
- 写入请求绑定真实 serializer，并由既有 postprocess hook声明 `additionalProperties: false`；媒体 multipart POST 只接受 `file`，不接受客户端 `storage_key` 等内部元数据。
- 媒体 POST 与 DELETE 明确只有稳定 503 fail-closed 结果，不声明成功 2xx；训练记录详情没有 DELETE，课程 singleton 与场馆 availability/usage 均存在。
- 新增生成器产物 `openapi/backend-v1.json`；返修后大小 213782 bytes，当前 SHA256 `CEDB703FB7EC98D9275141D48F54BB67ABDDFCB7BCF848244FD1188F66E3E54D`。
- 未新增任何 schema/docs HTTP 路由；`backend/config/urls.py` 与 `backend/interfaces/api/urls.py` 未修改，静态搜索及生成器路径测试均证明无 schema/docs/spectacular 路由。

### 修改文件

- `backend/interfaces/api/scheduling/serializers.py`
- `backend/interfaces/api/scheduling/views.py`
- `backend/interfaces/api/training/serializers.py`
- `backend/interfaces/api/training/views.py`
- `backend/tests/test_openapi_scheduling_training.py`
- `backend/tests/test_openapi_artifact.py`
- `scripts/verify_openapi_artifact.ps1`
- `openapi/backend-v1.json`（正式生成器产生）
- 本任务文件

没有修改 application、模型、迁移、requirements、根 URLConf、map、架构或领域文档。

### 可复现构建与验证脚本

`verify_openapi_artifact.ps1` 接收必填绝对 `-BootstrapPython` 和可选 `-DatabaseUrl`：

- 在创建 TEMP/venv 和调用 pip 前验证 CPython 3.12，并预检精确锁文件。
- 在唯一 `newyoga-task46-<guid>` TEMP 根建立洁净 venv，安装 `requirements/resolved.txt`、执行 `pip check` 和锁集合全等验证。
- 执行 Django check、OpenAPI 核心/排课/训练/产物测试，以及 course/training plan/record/media 真实 API 回归。
- 两次生成临时 schema，分别执行 drf-spectacular validate，再以 SHA256 和逐字节比较证明两者相同且都与版本控制产物完全相同；任何差异均 throw。
- 所有 generated 文件仅在唯一 TEMP 根；`try/finally` 在成功或失败时删除精确根目录，删除失败再次 throw。最终检查 `task46_temp_dirs=0`。

### 真实验证

使用 bundled CPython 3.12.13：

1. SQLite 洁净脚本：退出 0；25 项锁集合、`pip check`、版本、Django check、schema validate、双生成 hash/bytes、产物比较及 cleanup 全部通过；OpenAPI 定向加 scheduling/training API 回归 `132 passed in 92.41s`。
2. PostgreSQL 洁净脚本（`postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga`）：退出 0；同一 25 项锁集合和 artifact hash；定向/API 回归 `132 passed in 99.23s`；双生成及 cleanup 通过。
3. 在扩大 API 回归前的 schema-only 洁净验证另有 `16 passed`，hash 与最终一致。
4. 一次把 SQLite/PG 脚本组合在 240 秒外层上限中的运行被外层超时中断；两个脚本 `finally` 均清理成功，TEMP 计数为 0。随后分别使用 300 秒有限上限完整通过，未把中断结果作为成功证据。

### 设计决定与遗留

- schema 仅作为版本控制构建产物发布，不存在匿名、Session 或 owner-only HTTP schema 入口；未来暴露必须另行授权。
- 媒体真实文件存储、上传与持久补偿仍未上线；OpenAPI 的 503 是对当前真实 fail-closed 行为的准确表达，不代表媒体文件生产可用。
- 本任务范围内无遗留；等待独立审查。

### 独立审查返修（2026-08-11）

- 四类列表 envelope 的 `meta`/`links` 已改为精确 `PaginationMeta`/`PaginationLinks`：必有且仅有 `page_size`、`next`，所有响应 object 统一 `additionalProperties: false`，不能遗漏或混入内部字段。
- 媒体 POST/DELETE 的 503 改用专用 `MediaStorageUnavailableEnvelope`，统一错误壳内 `error.code` 只允许 enum `media_storage_unavailable`。
- 新增 schema 专用 `UtcDateTimeField`，所有 scheduling/training 响应时间冻结为 `date-time` 加 canonical UTC `Z` pattern；TrainingRecord 的 `schedule_status` 与 `display_status` 分别冻结真实枚举。
- OpenAPI 测试新增 20 个 scheduling/training operation 的全覆盖矩阵：逐项精确状态码；8 个有正文写入口精确 content type、字段、required 与 `additionalProperties: false`，其余操作无 requestBody；18 个成功操作逐项冻结成功码与响应组件；四类列表壳字段、required 和封闭对象另有直接断言。
- 任务文件的 SQLite/PostgreSQL 验收入口均改为 `powershell.exe -NoProfile -ExecutionPolicy Bypass -File ...`，与当前 Windows PowerShell 执行策略实测一致。
- 重新生成受控产物，SHA256 为 `CEDB703FB7EC98D9275141D48F54BB67ABDDFCB7BCF848244FD1188F66E3E54D`。SQLite 洁净脚本 `133 passed in 91.21s`，PostgreSQL 洁净脚本 `133 passed in 97.78s`；两端均完成 check、validate、双生成 hash/逐字节/产物全等与 cleanup，最终 `task46_temp_dirs=0`。
- 根 URLConf 仍未修改，静态搜索无 schema/docs/spectacular HTTP 路由；媒体文件仍保持 503 fail closed，未改变业务规则或声明生产可用。

### 第二轮最小返修结果（窗口 3，2026-08-11）

受控 artifact 已为全部 20 个 operation 增加精确 `x-authorization` 授权契约，并由逐 operation 测试冻结角色 scope、404 隐藏、动作权限和判定顺序。SQLite/PG 洁净脚本分别 `134 passed`，双生成字节一致，最终 SHA256 为 `083DC26B013CDCC3E1036F37B871ED511C591E094964D157EBDE5E67FC3FAFEB`，TEMP 残留为 0。本任务保持 `Progress: resolved`，范围内无遗留。

## Comments

### 最新授权契约最终复审签字（窗口 1，2026-08-11）：通过

唯一剩余 P1 已关闭，无剩余最小反例：

- 实际生成 artifact 的 20 个 scheduling/training operation 均携带完整 `x-authorization`；专项测试先证明授权矩阵 key 与真实 operation 集合全等，再逐项精确比较 roles、scope、out-of-scope 404、action、state conflict 与 decision order，删除或粗化任一字段都会失败。
- course list/detail 精确表达 owner 全局、coach 已分配课程、member 本人课程；course create 为 owner-only 的 401→403→409，PATCH/cancel 则与真实 view 一致先做 scope/detail 404，再动作 403，最后业务状态 409。
- training plan 精确表达 owner 全局/current coach/member self；record、course singleton record 与 media 精确表达 owner 全局/coach course scope/member course scope。写操作均为可见资源 404→真实 current/course coach 动作 403→状态 409，owner+coach 只有本人真实当前/课程教练分支可写。
- venue availability 与 venue courses 没有套用上述通用 detail 顺序：真实 scheduling query 先 `_owner()`，再检查 Venue 存在，因此两项单独冻结为 401→403→404，和实现一致。
- 受控 artifact 已包含相同扩展；分页封闭壳、媒体稳定503、UTC Z/状态枚举、逐 operation 状态/请求/成功响应、ExecutionPolicy 和无 HTTP schema 路由均未回退。

本窗口按冻结命令独立复跑最新 SQLite 洁净验收：退出 0，`134 passed in 88.97s`，`locked_packages=25`，`schema_sha256=083DC26B013CDCC3E1036F37B871ED511C591E094964D157EBDE5E67FC3FAFEB`，`task46_temp_dirs=0`；两次 TEMP 生成与受控 artifact hash/逐字节全等。任务 Answer 中 PostgreSQL `134 passed`、同一 hash 与 cleanup 证据已静态核对。

未修改 application、业务规则、模型、迁移、根路由、requirements、docs 或 map。Standards 与 Spec 最终结论均为通过，正式签字。

### 窗口 3 最小返修（2026-08-11）

- 已关闭剩余 P1：20 个 scheduling/training operation 均生成机器可见的 `x-authorization`，逐项冻结 `roles`、资源 `scope`、父资源/目标资源范围外按 404 隐藏、动作权限，以及适用的 `401_authentication_required -> 404_parent_or_resource_out_of_scope -> 403_action_not_permitted -> 409_business_state_conflict` 判定顺序。
- 契约未扩大实际权限：课程写仍为 owner-only；场馆 availability/课程列表仍为 owner-only；训练规划写仍只允许当前教练；训练记录/媒体写仍只允许真实课程教练，owner+coach 也必须本人满足当前教练/课程教练关系。列表和只读详情分别记录过滤 scope 与范围外 404 语义。
- 新增覆盖矩阵逐 operation 精确断言完整扩展对象，删除任一角色、scope、404 隐藏、动作限制或判定顺序均会失败。红阶段真实失败为 artifact 字节陈旧：`133 passed, 1 failed`；重新生成受控 artifact 后转绿。
- 场馆 owner-only 查询按真实实现单独冻结为 `401 -> 403 -> 404`（先验 owner，再查场馆）；其余带资源 scope 的详情/写入保持范围外 `404` 先于动作 `403` 和状态 `409`，没有用统一模板虚构顺序。
- SQLite 洁净验收：`134 passed in 93.18s`，Django check、schema validate、两次生成 hash/逐字节一致、artifact 比较及 cleanup 全部通过。
- PostgreSQL 洁净验收：`134 passed in 100.92s`，同一套定向/API 回归、check、validate、双生成与 artifact 比较全部通过。
- 最终产物：`openapi/backend-v1.json`，SHA256 `083DC26B013CDCC3E1036F37B871ED511C591E094964D157EBDE5E67FC3FAFEB`；最终 `task46_temp_dirs=0`。未新增 HTTP schema/docs 路由，未修改业务命令、模型、迁移、根路由、map 或 docs/domain。

### 最终返修复审结论（窗口 1，2026-08-11）：暂不通过

上轮五项 finding 均已按实现和机器测试关闭，但仍发现一个任务原始验收要求中的确定性缺口：

1. **[P1] OpenAPI artifact 没有描述角色 scope、资源隐藏和 `401→404→403→409` 判定语义。** 20 个 scheduling/training operation 虽已逐项冻结状态码集合、请求体和成功响应组件，但对应 `summary`/`description` 均为空，也没有等价 OpenAPI 扩展；受控 artifact 中无法得知 courses 的 owner/coach/member 可见范围、venue availability/usage 为 owner-only、training plan/record/media 的写方限制、owner+coach 仅真实课程教练可写，以及不可见父资源 404 必须优先于动作 403 和状态 409。无序列出 403/404/409 不能表达范围或优先级。最小反例：完全删除上述授权说明，当前 20-operation 矩阵和 artifact 比较仍全绿，schema 消费者却无法正确实现角色客户端。应按资源族/operation 添加准确、机器可见且受测试冻结的 scope、动作权限、父资源隐藏与错误判定顺序说明。

本轮已确认上次返修无回退：

- 四类分页 envelope 精确要求且仅允许 `data/meta/links`，`meta` 仅必有 `page_size`，`links` 仅必有 nullable `next`，对象均封闭。
- 媒体 POST/DELETE 503 使用专用响应组件，`error.code` 枚举仅为 `media_storage_unavailable`，且不声明成功 2xx/204。
- scheduling/training 响应时间为 `date-time` 加 canonical UTC `Z` pattern；TrainingRecord 两个状态字段为真实枚举。
- 20 operations 的状态码、8 个有正文请求、其余无正文操作、18 个成功响应组件均已有矩阵断言。
- 任务 SQLite/PostgreSQL 验收命令均含 `-ExecutionPolicy Bypass`；脚本只在唯一 TEMP 中生成两个候选，并以 SHA256 和逐字节方式与受控 artifact 三方全等，finally 清理。

本窗口按冻结命令独立复跑 SQLite 洁净验收：退出 0，`133 passed in 92.83s`，`locked_packages=25`，`schema_sha256=CEDB703FB7EC98D9275141D48F54BB67ABDDFCB7BCF848244FD1188F66E3E54D`，`task46_temp_dirs=0`。任务 Answer 中 PostgreSQL `133 passed`、同一 hash 与 cleanup 证据已静态核对。

根 URLConf 仍无 schema/docs HTTP 路由；未修改 application、模型、迁移、requirements、业务规则或 map。由于上述最小反例仍未关闭，本轮不签字。

### 独立审查结论（窗口 1，2026-08-11）：暂不通过

生成链路、真实 API 回归与范围边界整体可用，但 OpenAPI 产物仍有以下确定性契约缺口：

1. **[P1] 四类列表响应壳仍是任意字典，未准确冻结真实分页 DTO。** `CourseListEnvelopeSerializer` 以及 training plan/record/media list envelope 将 `meta`、`links` 声明为 `DictField`，所以 artifact 允许遗漏真实必有的 `meta.page_size`、`links.next`，也允许任意内部字段。现有专项只检查请求分页参数。最小反例：产物接受 `meta: {foo: true}`、`links: {}`，当前测试仍绿。应复用精确 PaginationMeta/PaginationLinks（或等价具体 serializer），冻结 required、字段集合及 `additionalProperties: false`。
2. **[P1] 媒体 POST/DELETE 的 503 未冻结稳定错误码。** 两个 operation 仅引用泛化 `ErrorEnvelopeSerializer`，其 `code` 是任意字符串；当前测试只检查存在 503 且无 2xx。最小反例：schema 或真实响应把 code 改成任意 `service_unavailable`，契约测试仍绿。应以专用响应组件、enum 或等价机器可校验方式明确 `media_storage_unavailable`，同时保持统一错误壳和不泄漏内部字段。
3. **[P2] 时间与训练记录状态 schema 仍比真实 DTO 宽松。** 时间字段仅为普通 `date-time`，没有表达响应必须为 UTC `Z`；`TrainingRecord.schedule_status/display_status` 是无约束 CharField，而真实值域固定。应冻结 UTC Z 语义及真实状态枚举，并补 artifact 断言。
4. **[P2] “逐 operation 精确契约”的测试证据不足。** 当前专项冻结路径/方法、少量 ID/时间类型、分页请求参数和媒体响应，但未像任务45一样逐项冻结所有 operation 状态码、全部写 requestBody 字段/required/additionalProperties、所有成功 response 字段。错误 serializer 或不可能状态码重新混入仍可能全绿。
5. **[P2] 任务文件冻结的 Windows 验收命令在当前机器不可直接执行。** 原命令为 `powershell.exe -NoProfile -File scripts\verify_openapi_artifact.ps1 ...`，本窗口真实执行后因系统 ExecutionPolicy 报 `running scripts is disabled` 并退出 1，脚本未启动；任务 Answer 的可复现命令与实际环境不一致。加入 `-ExecutionPolicy Bypass` 后同一脚本退出 0，因此这是验收命令缺陷，不是脚本主体失败。应把冻结的 SQLite/PG 命令统一补上显式执行策略。

本窗口使用 `-ExecutionPolicy Bypass` 独立复跑 SQLite 洁净脚本：退出 0，`132 passed in 92.56s`，`locked_packages=25`，`schema_sha256=835A62759143CF771B53191F9CE23D0DCDAA61A1689895049E7381A0CE9EFC04`，`task46_temp_dirs=0`；两次 TEMP 生成与受控 `openapi/backend-v1.json` 字节一致。任务 Answer 中 PostgreSQL 132 passed、相同 hash 与 cleanup 证据已静态核对。

其余核对通过：所有真实 scheduling/training 路径和方法存在且 operationId 唯一；训练记录无 DELETE，course singleton、availability/usage 均存在；媒体 POST multipart 不接受客户端 `storage_key` 且 POST/DELETE 不声明成功 2xx；根 URLConf 无 schema/docs HTTP 路由；未修改 application、模型、迁移、requirements 或其他业务边界。

由于以上最小反例仍可通过现有绿测，本轮不签字。仅修改任务46 Comments，未改实现或总控地图。

### 执行窗口交接（窗口 3，2026-08-11）

任务 46 已 resolved。审查应从 `SchemaGenerator(patterns=get_resolver().url_patterns)` 公共入口和 `openapi/backend-v1.json` 字节一致性核对契约；验证脚本从洁净锁环境执行双库 132 项测试及双生成比较，最终 TEMP 残留为 0。根路由未修改且没有 schema/docs HTTP 路由，媒体 POST/DELETE 仍为 503 fail closed。

### 执行窗口返修交接（窗口 3，2026-08-11）

已逐项关闭独立审查五项缺口：分页响应壳、稳定媒体 503 code、UTC Z/状态枚举、逐 operation 状态/请求/成功响应、Windows `ExecutionPolicy Bypass` 可复现入口。双库洁净脚本各 `133 passed`，产物 hash 一致，TEMP=0。任务保持 `resolved`，未修改业务规则、模型、根路由、map 或 docs/domain。
