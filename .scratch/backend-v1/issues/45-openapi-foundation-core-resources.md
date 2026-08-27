# 45 OpenAPI 基础与核心资源契约

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 44

## 目标

建立可重复生成和机器校验的 OpenAPI 3 契约基础，并准确描述 auth、accounts、people、venues 现有端点；只表达真实 HTTP 接口，不新增业务查询、对象、页面聚合或 schema HTTP 路由。

## 必读上下文

- `AGENTS.md`
- `.scratch/backend-v1/spec.md`
- `.scratch/backend-v1/execution-protocol.md`
- `.scratch/backend-v1/issues/44-plan-role-queries-backend-closure.md`
- `docs/architecture/api-auth-permissions.md`
- `docs/architecture/backend-boundaries.md`
- `docs/architecture/testing-and-environments.md`
- `requirements/base.txt`
- `requirements/resolved.txt`
- `backend/config/settings.py`
- `backend/config/urls.py`
- `backend/interfaces/api/auth/`
- `backend/interfaces/api/accounts/`
- `backend/interfaces/api/people/`
- `backend/interfaces/api/venues/`
- 对应现有 API 测试

## 允许修改范围

- `requirements/base.txt`
- `requirements/resolved.txt`
- `backend/config/settings.py`
- `backend/interfaces/api/schema.py`（可新增）
- `backend/interfaces/api/auth/`
- `backend/interfaces/api/accounts/`
- `backend/interfaces/api/people/`
- `backend/interfaces/api/venues/`
- `backend/tests/test_openapi_core_resources.py`（可新增）
- `scripts/verify_openapi_lock.ps1`（可新增；仅洁净环境重建、锁比较、schema 确定性验证与清理）
- 本任务文件的 `Progress`、`Answer`、`Comments`

不得修改根 URLConf、application、模型、迁移、业务规则、scheduling/training、map、架构或领域文档。选择 `drf-spectacular` 作为生成器，必须在 `base.txt` 固定兼容系列、在 `resolved.txt` 固定精确版本；不得手写与代码脱离的 YAML/JSON 冒充生成契约。

## 实现、锁定与反例

- schema 模块从真实 URL/view/serializer 生成 OpenAPI 3 文档；本任务只建立生成器与核心资源注解，不增加匿名或认证后的 schema HTTP 端点。
- 冻结 Session cookie 认证与 CSRF 说明、统一错误外壳、字符串 ID、UTC RFC3339、canonical 游标参数和分页响应。
- 每个 auth/accounts/people/venues 真实路径和方法必须恰好出现一次；写请求必须有精确 request schema，响应不得自动暴露模型未授权字段。
- 反例：路径遗漏/重复、把 coach/member 可见范围描述为全局、ID 声明为 JSON number、PATCH 自动暴露模型字段、错误响应缺少 `request_id`、生成依赖数据库内容或网络、生成器新增 HTTP 路由。
- schema 测试通过生成器公共入口验证可解析文档和关键 operation，不测试内部注解调用次数。
- 依赖验收不得使用当前可能污染的 `.venv` 作为证据。先从最终 `requirements/resolved.txt` 在全新临时 venv 安装，执行 `pip check`，并精确核对 Django、DRF、drf-spectacular 及其传递依赖的已安装版本等于锁定清单；禁止 editable、本地路径、未固定版本或只在当前环境中临时安装。
- 使用隔离环境中的生成器连续生成两份核心 schema，要求字节一致且均通过生成器校验；记录 CPython、pip、Django、DRF、drf-spectacular 版本与精确命令。临时 venv 和生成文件必须在 `finally` 中按已验证的精确路径清理。
- `scripts/verify_openapi_lock.ps1` 必须接收必填绝对路径 `-BootstrapPython` 和可选 `-DatabaseUrl`；先 `Test-Path -PathType Leaf`，再执行 `--version` 并要求 CPython 3.12，否则 `throw`。不得调用 `py`、PATH 中的 `python` 或仓库 `.venv`。
- 脚本可接收仅用于安全反例的 `-RequirementsPath`；无论使用默认锁或反例锁，必须在创建 task TEMP 根目录、venv 或调用任何 pip 命令前完成全文件解析与拒绝。该参数不得改变默认验收仍使用仓库 `requirements/resolved.txt` 的事实。
- 脚本在唯一 `$env:TEMP/newyoga-task45-<guid>` 下创建 venv，以其中的 Python 安装 `requirements/resolved.txt`。它必须解析锁文件的规范化包名/精确 `==` 版本集合，拒绝重复、非精确、editable、URL/本地路径条目；解析普通 `pip freeze`（不使用会额外列出 pip/setuptools 的 `--all`）后以相同规范化规则作集合全等比较，缺项、多项、错版均 `throw`。随后执行 `pip check`、`manage.py check`、定向 pytest，并生成 `schema-a.json`/`schema-b.json`；用 `Get-FileHash -Algorithm SHA256` 加 `[IO.File]::ReadAllBytes()` 的逐字节比较双重断言一致，不一致即 `throw`。
- 脚本必须设置 `$ErrorActionPreference = 'Stop'`，检查每个外部进程 `$LASTEXITCODE`，并在 `finally` 以 `Remove-Item -LiteralPath $taskRoot -Recurse -Force` 清理；清理后若 `Test-Path -LiteralPath $taskRoot` 仍为真则 `throw`。失败路径也必须执行同一 cleanup，不能留下临时 venv/schema。

## 验收命令

```powershell
$workspacePython = 'C:\Users\82759\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
if (-not (Test-Path -LiteralPath $workspacePython -PathType Leaf)) { throw "Bundled CPython missing: $workspacePython" }
$pythonVersion = & $workspacePython --version 2>&1
if ($LASTEXITCODE -ne 0 -or $pythonVersion -notmatch '^Python 3\.12\.') { throw "Expected bundled CPython 3.12, got: $pythonVersion" }

powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\verify_openapi_lock.ps1 -BootstrapPython $workspacePython
if ($LASTEXITCODE -ne 0) { throw 'SQLite OpenAPI lock verification failed' }
docker compose up -d postgres
if ($LASTEXITCODE -ne 0) { throw 'docker compose up failed' }
docker compose exec -T postgres pg_isready -U newyoga -d newyoga
if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL readiness failed' }
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\verify_openapi_lock.ps1 -BootstrapPython $workspacePython -DatabaseUrl 'postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga'
if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL OpenAPI lock verification failed' }
```

## Answer

### 结果摘要

- 以生成器公共入口完成 auth、accounts、people、venues 真实根路径的 OpenAPI 3 核心契约；覆盖精确方法、请求 serializer、响应 DTO、分页参数、稳定错误外壳、字符串业务 ID、Session cookie 与 CSRF 说明。
- 未修改根 URLConf，未新增匿名、认证后或 owner-only schema/docs HTTP 路由；静态核对结果 `root_schema_routes=0`。
- 选择 `drf-spectacular>=0.30,<0.31`，精确锁定 `0.30.0` 及全部新增传递依赖。生成器仍会报告任务 46 所属 scheduling/training 未注解警告；本任务没有越权补齐其完整契约。
- 新增洁净验证脚本，唯一入口为实测 bundled CPython 3.12.13；脚本拒绝非精确锁、机器比较规范化 pin 集合，执行 `pip check`、版本/check/定向 pytest、双次 SHA256 与逐字节比较，并在成功/失败路径 `finally` 清理。

### TDD 证据

- Red：旧锁创建的隔离 venv 安装成功后，`pytest backend/tests/test_openapi_core_resources.py -q` 在收集阶段稳定失败：`ModuleNotFoundError: No module named 'drf_spectacular'`。
- Green：加入依赖与最小 schema/注解后，定向测试 `4 passed`；随后核心 API 回归 `120 passed`。
- 测试接缝仅为 drf-spectacular `SchemaGenerator` 公共入口与真实根 URL patterns，没有 mock 内部注解调用次数或数据库内容。

### 修改文件

- `requirements/base.txt`
- `requirements/resolved.txt`
- `backend/config/settings.py`
- `backend/interfaces/api/schema.py`
- `backend/interfaces/api/auth/views.py`
- `backend/interfaces/api/accounts/views.py`
- `backend/interfaces/api/people/views.py`
- `backend/interfaces/api/venues/views.py`
- `backend/tests/test_openapi_core_resources.py`
- `scripts/verify_openapi_lock.ps1`
- 本任务文件

### 真实验证

1. SQLite 洁净锁验证：
   `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\verify_openapi_lock.ps1 -BootstrapPython 'C:\Users\82759\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'`
   结果：退出 0；`No broken requirements found`；版本 `5.2.16 3.17.1 0.30.0`；`System check identified no issues`；`4 passed`；`bootstrap=Python 3.12.13`；`locked_packages=25`；最终复跑 `schema_sha256=8109464DFB0B4AB2641E5064067BFAFF7063A59E4B20737BA0F6376124ED8ACF`。
2. PostgreSQL 准备：
   `docker compose up -d postgres`；`docker compose exec -T postgres pg_isready -U newyoga -d newyoga`
   结果：退出 0；`/var/run/postgresql:5432 - accepting connections`。
3. PostgreSQL 洁净锁验证：
   `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\verify_openapi_lock.ps1 -BootstrapPython 'C:\Users\82759\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' -DatabaseUrl 'postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga'`
   结果：退出 0；同一 25 包锁集合、`pip check`、版本/check、4 个定向测试和双次字节比较均通过，临时根目录已删除。
4. 核心 API SQLite 回归：
   隔离 Python 执行 `pytest` 的 OpenAPI/auth/accounts/people/venues 五份测试。
   结果：`120 passed in 63.53s`，`manage.py check` 无问题。
5. 清理与路由核对：`task45_temp_dirs=0`，手工 red venv 已按精确路径删除，`root_schema_routes=0`。

### 设计决定与遗留

- 返修后真实认证 DTO 与 schema 均按架构基线返回字符串 identity/profile ID（profile nullable）；accounts/people/venues 对外 DTO 同样为字符串 ID。
- `csrfCookieAuth` 单独描述匿名登录前也强制 CSRF 的自定义 SessionAuthentication；普通 `cookieAuth` 描述其他 Session 端点，二者均使用 `sessionid` cookie。
- scheduling/training 的 serializer、operationId 与完整错误契约明确留给任务 46；当前生成器对这些路径的提示不是本任务核心路径失败。
- 无业务源码、application、模型、迁移、根路由、map 或 docs/domain 修改；无遗留任务45阻塞。

### 独立审查返修结果（2026-08-11）

- Identity HTTP 与 schema 已统一字符串业务 ID：`account.id` 必为字符串，两个 profile ID 为 nullable string；新增真实 Session GET payload 测试，并同步旧 auth 回归的既有数值断言。
- accounts/people 的原可改写 base64 游标改为基于项目稳定密钥与各自独立 salt 的确定性签名游标；venues 增加 canonical 原文复验。四类列表都拒绝 `page_size=01`，schema 分别冻结 accounts/people 默认 50、venues 默认 20、共同 minimum 1/maximum 100，以及 signed opaque canonical cursor/稳定 400 描述；真实篡改与 padding 反例均为 400 `invalid_cursor`。
- 不再复用过宽错误全集。25 个核心 operation 逐项冻结自己的成功与错误状态码；无正文读取不再声明 415，普通只读不再声明 409，scope detail 与冲突写入分别声明真实 404/409。所有错误响应继续引用统一 `ErrorEnvelope`。
- 12 个写入口逐项检查 request object 的精确字段、required/optional 和 `additionalProperties: false`；4 个无正文入口明确没有 `requestBody`。`COMPONENT_SPLIT_PATCH=False` 防止 drf-spectacular 把 credentials/account 等真实必填 PATCH 错写成全可选。
- 锁文件解析已经移动到 task TEMP/venv 创建和 `pip install` 之前。使用五份独立非法锁反例实跑 URL、editable、本地路径、非精确范围、大小写规范化重复冲突，全部非零：`url/editable/local/range/duplicate=preinstall-rejected`，前后 task TEMP 目录均为 0；因此没有安装或本地构建发生。

返修后真实结果：

- 定向 OpenAPI/真实 payload/游标测试：`12 passed in 2.47s`。
- auth/accounts/people/venues 核心 HTTP 回归：`116 passed in 60.93s`；`manage.py check` 无问题。
- SQLite 洁净脚本：退出 0，25 项锁集合全等、`pip check`、版本、12 tests、双生成 hash/bytes 与 finally cleanup 全部通过。
- PostgreSQL 洁净脚本：`pg_isready` 接受连接；脚本退出 0，同一锁集合、12 tests、双生成与 cleanup 全部通过。
- 最终独立双生成摘要：`schema_sha256=E375F866AED269AC3A7AF0DCC995A8016CDB7AB03264A7F5F8A22E01C8EC4497`；`task45_temp_dirs=0`。
- 未修改 scheduling/training、根 URLConf、application、模型、迁移、map 或 docs；任务46范围仍保持未实现。

## Comments

### 独立最终复审签字（窗口 1，2026-08-11）：通过

返修已关闭此前全部 finding，无剩余最小反例：

- Identity 的真实 Session HTTP payload 与 OpenAPI schema 均将 account/profile 业务 ID 表达为 string，profile ID 保持 nullable；对应真实响应与组件断言齐全。
- accounts、coaches、members、venues 四类列表分别冻结正确默认 page size（50/50/50/20）、1..100 范围、canonical 十进制文本和 application-signed opaque cursor；真实 `01`、签名篡改与 padding 变体均稳定 400。
- 25 个核心 operation 逐项冻结实际成功/错误状态码；12 个有正文写入口精确冻结字段、required/optional 与 `additionalProperties: false`，4 个无 schema 正文动作冻结无 `requestBody`。其中 account role POST/DELETE 与 coach assignment DELETE 虽无 schema 正文，view 会读取 `request.data` 强制空对象，因此不支持媒体类型的 415 分支真实存在。
- `verify_openapi_lock.ps1` 在创建 task TEMP、venv 或调用 pip 前完整解析锁文件；URL、editable、本地路径、非精确范围、规范化重复五类反例均非零拒绝且无目录/安装副作用。默认锁安装后的集合全等、`pip check`、版本核对、双生成 SHA256 与逐字节比较、失败/成功 finally cleanup 均保持。
- 本窗口独立复跑 SQLite 洁净命令退出 0：`12 passed in 2.43s`，`locked_packages=25`，`schema_sha256=E375F866AED269AC3A7AF0DCC995A8016CDB7AB03264A7F5F8A22E01C8EC4497`，`task45_temp_dirs=0`。任务 Answer 中 PostgreSQL 洁净退出 0、同一锁集合/12 tests/双生成/cleanup 证据与当前脚本静态一致。
- 根 URLConf 仍无 schema/docs HTTP 路由，仓库无 OpenAPI artifact；未修改 scheduling/training 完整注解、业务源码或任务 46 范围。

Standards 与 Spec 最终结论：任务 45 通过，正式签字。

待独立审查。执行窗口已完成任务45范围并提供洁净 SQLite/PostgreSQL 可复现证据。
### 独立审查结论（窗口 1，2026-08-11）：暂不通过

洁净依赖脚本与基础生成链路可运行，但实际 OpenAPI 契约和脚本安全顺序仍有以下确定缺陷：

1. **[P1] auth identity 的业务 ID 仍声明并真实返回 JSON number，违反统一字符串 ID 契约。** `interfaces/api/schema.py` 将 identity 的 `account.id`、`coach_profile_id`、`member_profile_id` 定义为 `IntegerField`；真实 `interfaces/api/auth/serializers.py` 也原样返回整数。架构 `api-auth-permissions.md` 明确规定“资源 ID 在 JSON 中按字符串返回”，任务45也把“ID 声明为 JSON number”列为反例。当前测试只检查 Account/Coach/Member/Venue 组件，漏掉 Identity，因此现有最小违规已全绿。应在本任务允许的 auth serializer/view 范围内统一这三个响应 ID 为字符串（profile ID nullable），并同时冻结真实 HTTP 与 schema；不能在 Answer 中以“忠实现状”为由重新裁决架构基线。
2. **[P1] 洁净脚本在安全验证锁文件之前就执行 `pip install -r resolved.txt`。** `verify_openapi_lock.ps1` 先创建 venv 并把原始锁文件交给 pip，之后才调用 `Read-ExactPins` 拒绝 editable、URL、本地路径、非精确或重复条目。最小反例：锁中加入 `package @ https://...`、`-e <path>` 或本地 wheel/path，pip 会先联网、读取本地内容或执行构建元数据，脚本随后才 throw；“拒绝危险/不可复现锁条目”的边界已经太晚。必须先解析完整锁文件并拒绝所有不支持条目，在解析成功且零网络/零本地包执行后才允许安装，同时保持同一 finally cleanup。
3. **[P2] OpenAPI 分页参数没有冻结真实 canonical 契约。** 共享 `PAGE_PARAMETERS` 只把 `page_size` 声明为普通 integer、`cursor` 声明为普通 string，没有 1..100、默认值、canonical 整数文本限制，也没有 opaque signed canonical cursor 说明。最小反例：客户端按 schema 发送 `page_size=0`、`01` 或任意 cursor 文本会被认为合法，真实 API 却返回 400。应按真实资源端点声明 minimum/maximum/default 与 canonical 文本语义，并明确 cursor 为不透明签名值；若各资源默认值不同，不能用失真的统一参数。测试须逐一检查核心列表参数约束。
4. **[P2] 所有核心 operation 复用同一套过宽错误响应。** `ERROR_RESPONSES` 无差别包含 400/401/403/404/409/415/500，并被每个 GET/POST/PATCH/DELETE 展开；因此无正文 GET/DELETE 被错误声明可能 415，多项只读请求被声明 409，且稳定应用错误契约混入泛化 500。最小反例：session GET、accounts/people/venues list/detail 的 schema 当前接受不可能的 415/409，现有测试仍绿。应按无正文读取、严格正文写入、scope detail、状态冲突等 operation/资源族拆分精确错误码集合，并用测试冻结每个 operation 的允许状态码。
5. **[P2] “每个写请求精确 schema”的机器证据不足。** 当前核心测试只检查 Login 与 CreateAccount 字段；credentials PATCH、account PATCH/role POST/DELETE、coach/member/venue 写入、training-profile 与 coach-assignment 的请求 DTO 即使错绑或自动暴露字段也可能全绿。需对全部核心写 operation 检查 requestBody 是否存在/不存在、组件引用及精确字段集合，特别冻结 role 路径操作无正文、DELETE 无正文和 PATCH 不泄漏模型字段。

其余核对通过：`drf-spectacular>=0.30,<0.31` 与 `0.30.0` 及新增传递依赖已精确锁定；settings 使用公共 AutoSchema，测试/脚本通过真实根 URL patterns 与 SchemaGenerator 公共入口；核心路径/方法集合存在且 operationId 基础唯一；根 URLConf 未新增 schema/docs HTTP 路由；未修改 scheduling/training 或越界实现任务46。

独立实跑 SQLite 洁净脚本：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts\verify_openapi_lock.ps1 -BootstrapPython 'C:\Users\82759\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
```

结果退出 0：从 25 项精确锁安装、`pip check`、版本/check、核心 `4 passed`、双生成 hash/bytes 一致均完成；脚本结束后 `$env:TEMP/newyoga-task45-*` 目录计数为 0。直接复用旧 `.venv` site-packages 运行核心测试因尚无 `drf_spectacular` 而在收集期失败，故该旧环境不作为实现失败或洁净证据。PostgreSQL 的洁净退出0、同一25包集合和临时目录清理记录已静态核对 Answer；本窗口未重复执行PG脚本。

绿测无法排除上述最小反例，因此本轮不签字。审查仅修改任务45 Comments，未修改实现或总控地图。

### 返修回复（窗口 2，2026-08-11）

Comments 五项已逐项关闭：Identity 真值与 schema 均为字符串 ID；锁预检在任何创建/安装前拒绝五类非法条目；四类分页默认/范围/canonical signed cursor 与真实 400 已冻结；25 个 operation 使用逐项状态集合；全部写入口 request body/无 body、字段、required/optional、未知字段与非对象契约均有机器断言。SQLite、PostgreSQL 洁净脚本及核心 API 回归已通过，双生成字节一致且无 TEMP 残留。任务保持 `resolved`，未开始任务46。
