# 42 训练记录与媒体薄 HTTP 子路由

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 40, 41

## 目标

扩展已经挂载到 `/api/v1/` 的 training 子路由，实现训练记录与媒体的薄 HTTP 路由、严格传输校验和 Session/CSRF 契约；只调用任务 39/41 的公开命令与查询，不修改根 URLConf，不伪造生产文件存储可用性。

## 必读上下文

- `.scratch/backend-v1/issues/36-plan-training-records-media.md`
- `.scratch/backend-v1/issues/39-training-record-commands-queries.md`
- `.scratch/backend-v1/issues/40-course-training-record-guard.md`
- `.scratch/backend-v1/issues/41-training-media-commands-storage-port.md`
- `.scratch/backend-v1/issues/34-course-api.md`
- `docs/architecture/api-auth-permissions.md` 中记录/媒体端点、错误与分页契约
- `docs/architecture/testing-and-environments.md` 中 API 测试
- `docs/domain/权限矩阵.md`、`docs/domain/业务规则.md` 中记录/媒体权限
- `backend/interfaces/api/training/`、`backend/interfaces/api/errors.py` 与现有 API 测试写法

## 允许修改范围

- `backend/interfaces/api/training/serializers.py`
- `backend/interfaces/api/training/views.py`
- `backend/interfaces/api/training/urls.py`
- `backend/application/commands/training.py`（仅新增媒体上传无副作用写前校验边界）
- `backend/application/queries/training.py`（仅新增按 `course_id` 的 scope-aware 训练记录单例查询）
- `backend/tests/test_training_record_api.py`
- `backend/tests/test_training_media_api.py`
- `backend/tests/test_training_record_queries.py`（仅覆盖新增课程单例查询）
- `backend/tests/test_training_media_commands.py`（仅覆盖新增无副作用写前校验）
- 本任务文件的 `Progress`、`Answer`、`Comments`

除上面精确开放的两个 application 公共边界及其定向测试外，不得修改其他 application、模型/迁移、课程/人员守卫、`backend/interfaces/api/urls.py`、`backend/config/urls.py`、配置/存储适配器、领域/架构文档或总控地图。真实根 URLConf 已 include `interfaces.api.training.urls`，本任务修改子路由后端点立即从 `/api/v1/` 可达。

## 实现与反例测试接缝

- 按契约提供记录 list/detail、课程单例 GET/POST、记录 PATCH；媒体 list/detail、完整 order PUT 和 DELETE。训练记录绝无 DELETE。
- 严格 JSON/query：未知/重复字段、非法 null/类型、空白三类教学内容、非 canonical 签名游标均 400；UTC RFC3339 与字符串 ID；列表稳定分页无重复/遗漏。
- 认证 → scope/404 → 动作权限/403 → 状态冲突/409 顺序保持；owner/member 只读，coach 只写自己课程，owner+coach 不因 owner 角色越权写他人记录。
- 所有非安全方法真实 Session + CSRF；view/serializer 不访问 ORM、不复制 policy、事务或存储逻辑，一个请求只调用对应公开命令/查询。
- 媒体 `POST` 只接受 `multipart/form-data` 且不接受客户端 storage_key/file_url/uploader/uploaded_at。生产上传适配器未就绪时必须稳定 fail closed（例如映射为 `503 service_unavailable`），不得把客户端路径写入元数据或使用临时本地目录冒充生产存储。
- 媒体已有元数据的 GET/排序仍按公开用例契约测试；DELETE 在生产补偿未就绪时稳定映射为 `503 service_unavailable`，并断言媒体行、`storage_key` 保留且文件端口零调用，不泄漏内部路径或异常。
- API 测试必须通过项目真实根 URLConf 请求这些端点，直接证明扩展后的 training 子路由已经可达且只挂载一次；不得把可达性推迟到任务 43。
- 反例覆盖不存在子资源、跨记录 media ID、disabled coach/member 历史 scope、cancelled 后写拒绝、owner+coach 分支、列表同次键跨页、CSRF 缺失、错误 content-type 和未知字段。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe -m pytest backend\tests\test_training_record_api.py backend\tests\test_training_media_api.py -q
docker compose up -d postgres
docker compose exec -T postgres pg_isready -U newyoga -d newyoga
$env:DJANGO_DATABASE_URL='postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga'
.\.venv\Scripts\python.exe -m pytest backend\tests\test_training_record_api.py backend\tests\test_training_media_api.py -q
```

## Answer

### 返修最终结果（2026-08-11；取代下方初次执行结果）

独立审查列出的四组问题已全部关闭：

1. 按总控精确开放的范围，在 `application.commands.training` 新增 `validate_training_record_media_upload`。该公开用例复用任务 41 的账号→课程→教练→记录固定锁序、写权限与锁后状态重校验，但不创建或修改任何媒体元数据。HTTP 上传先用公开 query 固定 scope/404，再调用该用例：不可见记录 404，owner/member/非课程 coach（含 owner+coach 他课）403，停用课程 coach 与已取消课程分别稳定 409；只有合法课程 coach 才到达 `503 media_storage_unavailable`，且零持久化。
2. 在 `application.queries.training` 新增 `get_training_record_for_course`，直接复用既有 `training_record_for_course_scope`，统一不存在/不可见为 404。课程 singleton GET 已改为只调用该 query，不再在 view 加载并筛选全部 DTO。
3. record/media 游标解码增加时间文本 round-trip：解析后的 aware datetime 必须精确满足 `_utc_z(value) == 原载荷文本`。因此有效签名但使用 `+00:00`、等价非 UTC offset 或冗余 `.000000Z` 的载荷也稳定 400；payload、signature、padding 篡改及非 canonical page/query 同样冻结。
4. API 反例扩充并收紧为精确断言：角色联合与他课 scope、disabled profile 历史可见/未来隐藏、cancelled 写拒绝、真实 Session/CSRF（缺失拒绝且真实 cookie/token 成功到达业务结果）、POST/PATCH 非对象/null/类型/未知/重复 JSON、multipart 未知/重复字段、列表/详情未知及重复 query、默认/最大分页、同次键跨页、稳定错误外壳与字符串 ID/UTC DTO。

本轮新增允许范围文件：

- `backend/application/commands/training.py`
- `backend/application/queries/training.py`
- `backend/tests/test_training_media_commands.py`
- `backend/tests/test_training_record_queries.py`

其余修改仍严格限于原任务 42 的 training serializer/view/urls、两份 API 测试和本任务文件；未修改模型、迁移、根 URLConf、其他 application、存储适配器、map、docs 或 `docs/domain`。

最终验证（bundled CPython 3.12 + 仓库 `.venv/Lib/site-packages`）：

- SQLite：`manage.py check` 通过；API＋application 定向四文件 `85 passed`（其中任务 42 API 专项 `33 passed`）。
- PostgreSQL：相同四文件 `85 passed`。
- SQLite 必要 API 回归：training-plan/course/auth 三文件 `92 passed`。
- 五个生产 Python 文件 `py_compile` 通过。
- 唯一 warning 为既有 `.pytest_cache` 无写权限，不影响结果。

遗留仅为规划已知的生产媒体存储适配器与持久补偿尚未上线；任务 42 范围内无遗留。

### 结果

已完成训练记录与媒体薄 HTTP 子路由，并通过真实项目根 URLConf 从 `/api/v1/` 可达；未修改根 URLConf、application、模型、迁移、领域文档或总控地图。

- 训练记录：实现角色作用域列表/详情、课程单例 GET/POST 和记录 PATCH；响应 ID 均为字符串，时间为 UTC RFC3339，详情包含稳定课程事实、内容与媒体 DTO。
- 媒体：实现列表/详情、完整顺序 PUT、multipart POST 和 DELETE。上传适配器未就绪时 POST 稳定返回 `503 media_storage_unavailable` 且不写元数据；删除复用任务 41 的 fail-closed 命令，稳定映射 503，媒体行与唯一 `storage_key` 保留，文件端口零调用，错误响应不泄漏键或内部异常。
- 传输边界：正整数 canonical 路由；严格 JSON parser 拒绝重复键、非标准常量和畸形 JSON；serializer 拒绝未知字段、非对象、null、错误标量类型与字符串冒充整数；query 拒绝未知/重复参数和非 canonical page_size。
- 分页：记录使用 `starts_at DESC, id DESC`，媒体使用 `sort_order, uploaded_at, id`；游标使用 `SECRET_KEY`、独立 salt、无时间戳确定性签名，并验证 canonical 原文，篡改稳定 400。
- 顺序：写入前先经公开 query 固定 scope/404，再做传输校验并调用任务 39/41 公开命令；Session/CSRF 由现有统一 API 认证契约执行。

### 修改文件

- `backend/interfaces/api/training/serializers.py`
- `backend/interfaces/api/training/views.py`
- `backend/interfaces/api/training/urls.py`
- `backend/tests/test_training_record_api.py`
- `backend/tests/test_training_media_api.py`
- 本任务文件的 `Progress`、`Answer`、`Comments`

### 验证

仓库 `.venv` 启动器在当前窗口不可执行，以下命令使用项目 `.venv/Lib/site-packages` 配合 Codex bundled Python 3.12，测试依赖仍来自仓库 `.venv`：

1. SQLite `manage.py check`：通过，`System check identified no issues (0 silenced)`。
2. SQLite 专项：`pytest backend/tests/test_training_record_api.py backend/tests/test_training_media_api.py -q`：`16 passed`。
3. PostgreSQL 专项（`DJANGO_DATABASE_URL=postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga`）：同命令 `16 passed`。
4. SQLite 现有 API 回归：`pytest backend/tests/test_training_plan_api.py backend/tests/test_course_api.py backend/tests/test_auth_api.py -q`：`92 passed`。
5. `py_compile` serializers/views/urls：通过。

所有 pytest 运行仅有既有 `.pytest_cache` 无写权限警告，不影响测试结果。

### 设计决定与遗留

- 未配置生产上传适配器、访问 URL 与持久补偿事实，因此本任务不伪造本地存储，也不调用 `add_training_record_media` 制造无真实文件的元数据；上传与删除按规划保持上线阻塞并 fail closed。
- 无本任务范围内遗留；真实媒体上线仍依赖规划中后续独立存储适配器与补偿设计。

## Comments

### 返修完成（执行窗口 2，2026-08-11）

总控已精确开放两个 application 边界后，本窗口完成红—绿返修并逐项关闭最新独立审查的 P1/P2。上传现严格保持 scope 404→动作 403→状态 409→合法请求存储不可用 503，singleton GET 不再全量筛选，游标时间文本执行 canonical round-trip，缺失的角色/停用/CSRF/严格传输/游标边界反例均已补齐。SQLite/PostgreSQL 四文件各 85 passed，必要 API 回归 92 passed，任务重新设为 resolved，等待独立复审签字。

### 返修范围阻塞（执行窗口 2，2026-08-11）

完整复核最新独立审查后，确认其中两项不能在任务 42 当前允许范围内正确关闭：

1. application 当前没有“媒体上传写前校验但不持久化”的公开用例。现有 `get_training_record` 只证明读 scope；`add_training_record_media` 会在合法请求中直接创建元数据；`reorder_training_record_media`/`request_delete_media` 不是上传校验且可能改变事实。要满足非法请求精确 403/404/409、只有合法请求 503 且零持久化，最小必要变更是在 application 层新增复用任务 41 锁序、写权限和状态重校验的公开 preflight/prepare 边界。任务 42 明确禁止修改 application，view 内查询角色/profile/course 或复制 policy 也明确被禁止。
2. application 当前只有 `list_training_records` 与按 `record_id` 的 `get_training_record`，没有按 `course_id` 的 scope-aware singleton query。消除 view 全量 DTO 筛选的最小必要变更是在 `backend/application/queries/training.py` 增加按课程读取单例并统一 404 的公开 query；该文件同样不在任务 42 允许范围。

因此不能把任务 42 在当前权限下重新标为 resolved，也不会用 view 层 ORM/policy 或有副作用命令伪造关闭。请总控先授权一个精确的 application 边界返工任务（或扩展任务 42 允许范围）后再继续完整角色矩阵/API 验收。游标 canonical round-trip 属于现有允许范围，可在依赖解除后随 API 返修一并完成。

执行窗口 2（2026-08-11）：实现完成，已按上述 SQLite/PostgreSQL 专项和现有 API 回归验收，等待独立审查。
### 独立审查结论（窗口 1，2026-08-11）：暂不通过

现有双库测试为绿，但仍存在以下确定实现缺陷与验收缺口：

1. **[P1] 媒体上传 POST 跳过动作权限与课程生命周期校验。** `TrainingRecordMediaListView.post` 只调用读取用的 `get_training_record` 建立 scope，随后校验 multipart 并直接返回 `503 media_storage_unavailable`，没有经过任务41写权限/状态边界。最小反例：owner-only、member、owner+coach 但非该课程 coach 对其可见记录提交合法 multipart，当前均返回 503，按 401→404→403→409 顺序应为 `403 permission_denied`；真实课程 coach 档案停用或课程 cancelled 也会错误返回 503，而非 `409 profile_inactive` / `course_cancelled`。存储未就绪不能跳过动作权限和锁后状态判断，也不得在 view 复制 policy；需提供/调用合适的 application 写前用例边界。
2. **[P1] record/media 游标接受有效签名但时间文本非 canonical 的载荷。** `_unsigned_json` 只证明原始 data 可重签，`_decode_record_cursor` / `_decode_media_cursor` 解析后只要求 aware datetime，没有要求原字符串精确等于 `_utc_z(parsed)`。最小反例：用项目 `_RECORD_CURSOR_SIGNER` 签出 `{"id":1,"starts_at":"2026-08-11T08:00:00+00:00"}`，当前可成功解码，尽管编码器唯一 canonical 输出为 UTC `Z`；media 的 `uploaded_at` 同样。其他 offset 或非规范小数形式也可被接受。需对解析后的时间重新 canonical 化并与载荷原文精确比较，同时增加“有效签名但 noncanonical payload”反例，而不只是破坏签名末位。
3. **[P2] 课程 singleton GET 在 view 内执行全量选择逻辑。** `CourseTrainingRecordView.get` 调用 `list_training_records` 构造当前 scope 的全部 DTO（包括媒体），再用 `next(...course_id...)` 决定单例和 404；这是应用选择逻辑与不必要的全量扫描，不符合薄适配器要求。最小回退：数据量增长后单例 GET 仍加载全部记录/媒体，且列表实现变化会影响单例语义。应由 application 层公开 course-scoped 单例查询并统一 404；任务42 view 只调用该边界，不能自己筛选 ORM 或 DTO 集合。
4. **[P2] API 反例不足且存在宽松断言。** owner/member 写媒体目前接受 `403 or 404`，无法冻结“可见资源先通过 scope、动作权限再精确 403”；缺 owner+coach 本人/他人及 disabled coach/member、cancelled 的完整读写矩阵。真实 CSRF 只覆盖 record POST 与 media DELETE，未覆盖 record PATCH、media POST、media-order PUT。record/media cursor 未分别覆盖 payload、签名、padding 与有效签名 noncanonical 变体；PATCH 非对象/未知/重复键、multipart 未知/重复字段、列表/详情未知及重复 query、默认/最大页和稳定错误外壳也未形成完整反例。

其余核对通过：改动限于 training serializers/views/urls 与测试；生产 view 无 ORM/model/transaction/atomic，根 URLConf 未修改且真实 `/api/v1/` 路径可达；canonical 正整数路径、字符串 ID 与 UTC `Z` 输出存在；DELETE 仍调用公开 fail-closed 命令并精确映射 503，媒体行/`storage_key` 保留，错误体不泄漏 key；上传没有调用 add 命令或伪造本地/生产存储成功。

独立验证使用 bundled CPython 3.12 与仓库 `.venv` site-packages：SQLite 运行任务42专项及 training-plan/course/auth API 必要回归，`108 passed in 74.41s`；PostgreSQL 16 运行任务42专项，`16 passed in 13.43s`；均退出 0，仅有既有 `.pytest_cache` 无写权限 warning。绿测不能排除上述最小反例，故不签字。审查仅修改本 Comments，未修改实现、测试或总控地图。
### 独立审查最终签字（窗口 1，2026-08-11）

**结论：通过。** 上轮 Comments 的实现缺陷与验收缺口均已真实关闭，Standards 与 Spec 两轴无剩余 finding。

- 媒体上传按 scope query → application 无副作用 preflight → 严格 query/form/parser → 合法请求 503 执行。preflight 复用完整事务锁后 writer/status 边界，不创建或修改媒体；测试精确冻结未知/越界记录 404、owner/member/owner+coach 他人课程 403、disabled coach 与 cancelled course 409，且所有失败均零媒体写。只有真实课程教练通过权限和生命周期后才得到 `503 media_storage_unavailable`。
- 课程 singleton 已由 scope-aware `get_training_record_for_course` application query 负责；view 只调用公开 query 并序列化，不再读取全量列表或筛选 DTO。
- record/media cursor 在签名与 canonical JSON 校验之外，进一步要求解析后的时间 `_utc_z(...)` 与载荷原文本精确相等；有效签名的 `+00:00`、其他 offset、非规范小数时间均稳定 400。payload、signature、padding、有效签名 noncanonical 变体以及同次键稳定跨页、默认页和最大页均有反例。
- 严格 JSON 覆盖非对象、未知字段、重复键、null/类型、空 PATCH；multipart 覆盖 content type、未知字段和重复字段；列表/详情 query 覆盖未知、重复与非 canonical 参数。record PATCH、media POST/order PUT/DELETE 全部非安全入口均有真实 Session/CSRF 缺失 403 和真实 token 到达预期结果的证据。
- owner/coach/member/owner+coach 本人/他人、disabled account/coach/member 及 finished/cancelled 历史 scope 均已精确冻结；可见资源动作错误不再以 `403 or 404` 宽松接受。真实根 `/api/v1/` 可达、字符串 ID、UTC `Z` 与稳定错误外壳未回退。
- training view/serializer/urls 仍无 ORM/model/transaction/atomic 或 policy 复制；新增 application preflight 和 course singleton query 是明确的深边界。上传不伪造文件或元数据成功；DELETE 仍调用公开 fail-closed 命令，误调用端口会立即失败，503 后媒体行及 `storage_key` 保留且响应不泄漏 key。

独立验证使用 bundled CPython 3.12 与仓库 `.venv` site-packages：SQLite 运行任务42专项及 training-plan/course/auth API 必要回归，`125 passed in 83.33s`；PostgreSQL 16 运行任务42 API、任务39记录命令/查询及任务41媒体命令/查询/端口定向集，`108 passed in 63.60s`；两次退出码均为 0，仅有既有 `.pytest_cache` 无写权限 warning。审查仅修改本 Comments，未修改实现、测试或总控地图。
