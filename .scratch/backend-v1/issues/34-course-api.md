# 34 课程与场馆排期 HTTP API

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 32

## 目标

实现课程、取消动作、场馆 availability 和场馆课程列表的薄 HTTP 子路由；只调用任务 32 的公开命令/查询，不装配根 API。

## 必读上下文

- `.scratch/backend-v1/issues/27-training-plan-api.md` 中薄适配器、签名 cursor、真实 Session/CSRF 先例
- `.scratch/backend-v1/issues/32-course-commands-queries.md`
- `docs/architecture/backend-boundaries.md` 中接口边界
- `docs/architecture/api-auth-permissions.md` 中课程/场馆端点、严格传输、资源隐藏和错误契约
- `docs/architecture/testing-and-environments.md` 中 API 测试层
- `docs/domain/数据字典.md` 中课程字段
- `docs/domain/权限矩阵.md` 中课程权限
- `backend/interfaces/api/common.py`、现有 accounts/people/venues/training API 及其测试

## 允许修改范围

- `backend/interfaces/api/scheduling/__init__.py`
- `backend/interfaces/api/scheduling/serializers.py`
- `backend/interfaces/api/scheduling/views.py`
- `backend/interfaces/api/scheduling/urls.py`
- `backend/tests/test_course_api.py`
- 本任务文件的 `Progress`、`Answer`、`Comments`

不得修改 application、模型/迁移、people/venues 既有 API、根路由、架构/领域文档或总控地图。

## 实现与反例测试接缝

- 子路由提供设计固定端点：`GET, POST /courses`，`GET, PATCH /courses/{id}`，`POST /courses/{id}/cancellation`，`GET /venues/{id}/availability`，`GET /venues/{id}/courses`；不得增加 DELETE、恢复、训练记录或媒体端点。
- 只接受普通排课创建；不暴露历史补录、历史导入或任何对应标记字段。传输层只做严格字段/类型/时区校验，过去开始时间及对象状态/归属由单次公开命令判断；PATCH 不接受取消字段。
- 每个写请求只调用一次对应公开命令；首次创建、更新和取消分别用保留真实命令执行的 spy 证明调用次数，view 不出现 ORM/事务。
- 严格拒绝未知/重复 query、未知 JSON 字段、所有非对象 JSON、naive datetime、非法范围和非 canonical ID；时间响应统一 UTC `Z`，展示状态由查询显式 now 计算。
- 列表使用签名且 canonical 的 opaque cursor；载荷、签名、padding 和非 canonical 变体均 400，合法 cursor 不依赖签名时钟。筛选/排序只接受契约白名单。
- 覆盖 401→资源隐藏 404→角色 403→业务 409 顺序，owner、coach、member、owner+coach 作用域，停用档案历史收窄，取消不可恢复且不出现写入口。
- 使用真实 Django SessionAuthentication 和 CSRFClient 验证写请求；不可用 force_authenticate 冒充最终 Session/CSRF 结论。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe -m pytest backend\tests\test_course_api.py -q
docker compose up -d postgres
docker compose exec -T postgres pg_isready -U newyoga -d newyoga
$env:DJANGO_DATABASE_URL='postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga'
.\.venv\Scripts\python.exe -m pytest backend\tests\test_course_api.py -q
```

本任务测试 scheduling 子路由；根 `/api/v1/` 装配及跨模块回归由任务 35 独占。

## Answer

### 结果摘要

已完成 scheduling 薄 HTTP 子路由，未装配根 API：

- `GET, POST /courses`
- `GET, PATCH /courses/{course_id}`
- `POST /courses/{course_id}/cancellation`
- `GET /venues/{venue_id}/availability`
- `GET /venues/{venue_id}/courses`

视图只调用任务 32 的公开 `create_course`、`update_course`、`cancel_course` 命令和课程/场馆查询；没有 ORM、事务、selector 或模型导入。三个写端点在源码中各只有一个对应命令调用点，成功测试分别包装并保留真实命令执行，证明一次请求恰好调用一次且真实终态正确。

### HTTP 契约

- 复用 `ApplicationAPIView`、DRF `SessionAuthentication`、统一错误外壳和 `IsAuthenticated`；POST 创建、PATCH 修改、POST 取消均有真实 Session/CSRF 反例，缺失 token 为 `403 csrf_failed`，登录轮换后的最新 token 可成功写入。
- 课程详情/修改/取消先经任务 32 同一课程作用域查询；匿名 401、隐藏资源 404、可见但非 owner 写入 403、排课冲突 409 的顺序由真实 HTTP 反例冻结。
- owner 查看全部并写入；coach/member 仅查看自己的课程且不可写；owner+coach 通过 owner 权限并集查看全部并可排课；停用 coach/member 仅保留 finished/cancelled 历史课程。
- 创建严格只接受五个普通排课字段；不接受补录、导入或任何历史标记。PATCH 只接受教练、会员、场馆和起止时间，拒绝取消字段；取消正文只接受可选字符串原因。
- 所有 JSON 写入拒绝未知字段、非对象 JSON、错误类型和 naive datetime；path ID 只接受 `[1-9][0-9]*` canonical 形式，`0`、负数和前导零不解析。
- availability 只接受不重复的 `start_at` / `end_at` aware 时间；场馆课程与 availability 只允许 owner。availability 实时调用任务 32 查询，不保存占用事实。
- 所有 ID 输出为字符串，所有时间输出为 UTC RFC 3339 `Z`；课程 DTO 包含显式 `display_status`。
- 没有 DELETE、恢复、训练记录或媒体端点；不支持历史补录。

### Cursor 与严格 query

- 课程列表及场馆课程列表使用相同的稳定排序位置 cursor：载荷只含 UTC `starts_at` 与课程 ID，先进行 canonical JSON 和无 padding URL-safe Base64 编码，再由项目 `SECRET_KEY` 和独立版本化 salt 的确定性 `Signer` 签名。
- 解码要求签名有效、载荷字段集合/类型/正整数合法，并满足重新编码与原 token 完全一致；载荷篡改、签名篡改、padding/noncanonical 变体均为 `400 invalid_cursor`。Signer 不使用时间戳，合法 cursor 不依赖签名时钟。
- 列表 query 白名单仅为 `page_size`、`cursor`；默认 50、范围 1–100。重复、未知、`01`、`+1`、非 ASCII 数字及无效 cursor 均返回统一 400；当前契约未声明其他筛选/排序，因此全部拒绝。

### TDD 证据

1. 先新增 scheduling 子路由 HTTP 测试，首次收集因 `interfaces.api.scheduling` 不存在按预期红灯。
2. 最小实现后首轮为 `16 passed, 3 failed`，发现两个真实适配器问题：正则 path 参数仍为字符串，传入命令导致新建课程后 PATCH/取消得到 404；自定义 aware 字段复用 DRF 内置错误模板时缺少 `format` 参数，naive 时间错误变成 500。最小修复为在 view 边界转换 canonical path ID，并为字段提供无占位符错误消息。
3. 补强角色/CSRF/严格取消正文后为 `29 passed, 1 failed`；唯一失败是 APIClient 把 Python `None` 当空请求体，而空对象本来允许无原因取消。改为发送字面量 JSON `null` 后正确得到 400。
4. 最终加入创建端非对象/naive/历史扩展字段和 canonical 分页反例，双数据库均为 `41 passed`。

### 修改文件

- `backend/interfaces/api/scheduling/__init__.py`
- `backend/interfaces/api/scheduling/serializers.py`
- `backend/interfaces/api/scheduling/views.py`
- `backend/interfaces/api/scheduling/urls.py`
- `backend/tests/test_course_api.py`
- `.scratch/backend-v1/issues/34-course-api.md`

未修改 application、模型/迁移、people/venues 既有 API、旧守卫、根路由、架构/领域文档、总控地图或任务 33/35。

### 验证

- 清除 `DJANGO_DATABASE_URL` 后 `backend/manage.py check`：退出 0，`System check identified no issues (0 silenced)`。
- SQLite API 专项：`41 passed in 41.34s`。
- `docker compose up -d postgres`：容器运行；`pg_isready`：接受连接。
- PostgreSQL pytest 隔离测试库 API 专项：`41 passed in 44.39s`。
- 静态搜索 scheduling API 的 `.objects`、`transaction`、`atomic`、`apps.*` 模型导入：无匹配；三个公开写命令调用点各一处。
- 根 `backend/interfaces/api/urls.py` 未出现 scheduling 装配。PostgreSQL 未对本地开发数据库执行 migrate。

### 遗留问题

scheduling 子路由按任务范围尚未挂载到根 `/api/v1/`；根装配、跨模块 Session/CSRF 回归及真实 PostgreSQL 排课竞争由任务 35 独占。本任务不签并发正确性。

### 独立审查返修结果（窗口 3，2026-08-10）

已补齐 Comments 指出的四组 API 回归接缝。新增反例在 SQLite 首轮即 `48 passed`，没有证实 scheduling HTTP 生产实现存在行为缺陷，因此遵守“仅修复被证实问题”，本轮只修改测试与任务交接，未修改 serializers/views/urls 生产源码。

补齐证据：

- owner+coach 使用真实绑定教练档案和当前会员，依次成功 POST、PATCH、cancel，各动作通过 owner 权限并集执行。按冻结权限矩阵，课程管理属于 owner 全局权限，owner+coach 即使不是目标课程教练也仍可通过 owner 分支修改；纯 coach 即使是课程教练也得到 403，非课程教练因作用域隐藏先得到 404。未把训练规划“当前教练可写”规则错误套用到课程管理。
- disabled coach/member 分别构造 scheduled、in_progress、finished、cancelled：停用档案本人列表精确只含 cancelled/finished，scheduled/in_progress 详情 404，历史详情 200；owner 始终看全部，另一正常关联角色仍按自己的课程关系看全部。coach/member 对可见课程写入 403；owner 更新涉及停用 profile 的 scheduled 课程为 `409 course_resource_inactive`，但仍可取消。
- disabled venue 不改变课程历史关系和课程作用域：owner/coach/member 都可读取关系内课程；coach/member 写入 403，owner 重排得到 `course_resource_inactive`，owner 仍可取消。
- availability 对同一 scheduled 课程原时段先返回 `is_available=false`；通过真实取消 HTTP 成功后，同一原时段立即返回 `true`。既有首尾相接可用反例保留。
- 课程列表和场馆课程列表各用 5 条完全相同 `starts_at` 的课程、`page_size=2` 遍历全部 next link，精确证明 ID DESC 次键顺序、全集无重复且无遗漏。
- `is_backfill` 使用未来 aware 起止时间、有效 coach/member/venue 和正确归属，独立得到字段级 `unknown_field` 的 `400 invalid_request`，并断言 Course 数量不变；不再可能被过去时间规则掩盖。

返修后验证：SQLite `manage.py check` 退出 0；SQLite API 专项 `48 passed in 56.12s`；PostgreSQL `pg_isready` 接受连接；PostgreSQL pytest 隔离测试库专项 `48 passed in 57.48s`。未对开发库执行 migrate，未修改根路由、application 命令/查询、守卫、模型/迁移、总控地图或任务 35。

### 总控 flaky 反例补强（窗口 3，2026-08-10）

总控指出签名篡改测试使用固定 `signature[:-1] + 'A'` 时，如果原签名末字符本来就是 `A`，所谓篡改 token 实际没有变化，可能产生偶发假失败/假结论。现已只修改任务 34 测试：替代字符按原末字符在合法 `A`/`B` 中选择必定不同的一项；载荷篡改和签名篡改都先形成独立 token，并分别显式断言 `tampered != original` 后再请求。生产 cursor 实现未修改。

补强后复跑：SQLite API 专项 `48 passed in 51.82s`；PostgreSQL 接受连接，隔离测试库 API 专项 `48 passed in 55.05s`。

## Comments

### 独立审查（窗口 1，2026-08-10）

结论：**暂不通过**。Standards 轴通过，未发现当前生产实现的明确行为错误；Spec 轴有 4 项 P2 验收反例缺口。任务 34 在补齐这些可回退测试前不签字。本次只读审查实现并复跑专项，未修改生产代码、根路由、总控地图或任务 35。

#### Standards：通过

- `backend/interfaces/api/scheduling/views.py` 无模型、ORM `.objects`、selector、`transaction` 或 `atomic`；只调用 application 公开命令/查询并装配响应 DTO。
- create、PATCH、cancel 在 `views.py:126,143,154` 各只有一个对应公开写命令调用点；测试包装真实命令并断言每类一次，没有 mock 掉事务终态。
- serializer 只承担严格传输校验与 UTC 投影；URL 只暴露规定子资源。`backend/interfaces/api/urls.py` 未装配 scheduling，测试仅通过局部 URLConf 使用子路由，符合任务 35 独占根装配的边界。
- 确定性 Django `Signer`、独立 salt、canonical 重编码、严格 Base64/JSON 和 query 辅助职责清楚；未发现可执行的代码 smell 或范围扩张。

#### Spec Findings

1. **[P2] 角色并集和停用历史 scope 的 API 反例矩阵不完整。** `backend/tests/test_course_api.py:207` 只证明 owner+coach 列表走 owner 并集，没有证明 owner+coach 可分别成功 POST、PATCH、cancel。停用 coach/member 只断言 finished 列表，未冻结 cancelled 历史仍可见、scheduled/in-progress 详情隐藏，以及 active member 对其他会员课程详情统一 404。当前 application scope 看起来正确，但这些分支回退后现有 API 专项仍可能全绿。应以真实 HTTP 补齐四身份、本人/他人及 scheduled/in-progress/finished/cancelled 的最小矩阵。
2. **[P2] availability 没有证明 cancelled 课程释放原时段。** `test_venue_availability_and_course_list_are_owner_only_and_strict`（`:160`）只验证首尾相接半开区间，不构造 cancelled 课程并查询其原重叠时段。若 HTTP 查询未来错误地把 cancelled 课程继续视为占用，该测试仍会通过。应先建立/取消真实课程，再对完全相同时间段断言 `is_available=true`，同时保留 scheduled 重叠为 false 和首尾相接为 true。
3. **[P2] cursor 未冻结相同开始时间的 ID tie-break。** `test_list_signed_canonical_cursor_and_strict_queries`（`:135`）创建的课程 `starts_at` 均不同，只断言两页 ID 不相交；没有证明 `starts_at` 相同情况下按 `id DESC` 稳定排序，也没有断言跨页无漏项。把实现错误改为只按 starts_at 比较或不稳定处理同起点时，现有测试仍可能全绿。应以多条相同 starts_at 课程跨页，精确断言 `(-starts_at, -id)` 顺序、全集和无重复/无遗漏；场馆课程列表复用同一 cursor 时也应至少有一条对应接缝。
4. **[P2] 历史补录字段反例会被过去时间错误掩盖。** `test_create_rejects_non_object_naive_and_historical_extension_fields`（`:267-282`）中的 `{is_backfill: true}` 同时把起止时间固定为已经过去的 `2026-01-01`。如果 serializer 将来错误接受 `is_backfill`，请求仍会在 application 命令因“开始早于 now”返回 400，测试继续通过，不能证明扩展字段本身被拒。应使用其余字段完全合法的未来排课数据，断言 `is_backfill` 得到字段级 `unknown_field`/统一 400，并断言 Course 数量不变。

#### 已通过的重点

- 代表性 401 → 隐藏资源 404 → 可见非 owner 403 → 业务冲突 409 顺序通过。
- create/PATCH/cancel 各一次真实公开命令；三个写入口均有 SessionAuthentication/CSRF 缺 token 反例，创建另有真实登录、token 轮换后的成功写。
- 非对象 JSON、未知字段、naive 时间、canonical path ID、重复/未知 query 和禁止方法均有覆盖；签名 cursor 的载荷、签名、padding 篡改均为 400。
- 输出课程起止时间为 UTC `Z`；owner、coach、member 基础读取和 owner+coach 列表并集行为正确；根路由未装配。

#### 独立复跑

- 仓库 `.venv\Scripts\python.exe` 仍绑定不存在的 `C:\Users\82759\AppData\Local\Programs\Python\Python312\python.exe`，原样命令无法启动；未越权修改环境。
- bundled CPython 3.12.13 + 仓库 `.venv\Lib\site-packages`，清除 `DJANGO_DATABASE_URL`：`manage.py check` 退出 0；SQLite 专项退出 0，`41 passed in 40.23s`。
- PostgreSQL `pg_isready` 接受连接；任务指定 URL 的隔离测试库专项退出 0，`41 passed in 44.66s`。该次 pytest teardown 额外报告一次 `test_newyoga` 已不存在的非失败 warning；断言和退出码不受影响，但阶段 35 应继续确认测试库生命周期无残留。

### 返修回复（窗口 3，2026-08-10）

四项 P2 反例缺口均已关闭，SQLite/PostgreSQL 最终均为 `48 passed`。新增反例未发现生产实现问题，因此本轮只修改 `backend/tests/test_course_api.py` 与本任务文件，任务 34 已恢复 `resolved`，可供独立复审。根路由、命令、守卫和总控地图均未修改。

### 总控补强回复（窗口 3，2026-08-10）

已关闭签名篡改测试的末字符相同 flaky 路径：替代字符保证不同，载荷/签名两个 tampered token 均显式断言不等于原 cursor。SQLite/PostgreSQL 专项各复跑一次，均为 `48 passed`。仅修改测试和本任务记录，未修改生产实现、根路由或总控地图。

### 独立返修复审签字（窗口 1，2026-08-10）

**通过。** 本轮严格只复核原 Comments 的四项返修，未发现最小反例：

- owner+coach 通过 owner 权限并集真实完成 POST/PATCH/cancel；纯 coach 的本人课程 403、他人课程 404；disabled coach/member 矩阵覆盖 scheduled/in-progress 隐藏、finished/cancelled 历史保留、owner 全量可见、另一 active 关联角色作用域、写 403、停用资源重排 409 与仍可取消。
- 真实 scheduled 课程原时段 availability 先为 false，经真实取消入口后同一时段立即为 true。
- 课程列表和场馆课程列表均以 5 条相同 `starts_at`、`page_size=2` 遍历全部 next link，精确断言 ID DESC 且无重复、无遗漏。
- `is_backfill` 使用其余字段均合法的未来 aware 排课数据，独立得到字段级 `unknown_field`/`400 invalid_request`，并断言无 Course 写入。

独立专项复跑：SQLite `48 passed`；PostgreSQL `pg_isready` 接受连接且专项 `48 passed`。仅有既有 `.pytest_cache` 不可写 warning，不影响断言或退出码。复审未修改生产实现、根路由或总控地图。
