# 27 训练规划 HTTP API

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 26

## 目标

实现训练规划子路由、严格传输校验和角色作用域 API 契约；直接测试子路由，不修改根 API 装配。

## 必读上下文

- `.scratch/backend-v1/issues/16-session-api.md`
- `.scratch/backend-v1/issues/20-people-api.md`
- `.scratch/backend-v1/issues/26-training-plan-commands-queries.md`
- `docs/architecture/api-auth-permissions.md` 中统一外壳、游标、训练规划路径与错误顺序
- `docs/domain/权限矩阵.md` 中训练规划权限
- `docs/domain/业务规则.md` 中训练规划与当前教练联动
- `backend/interfaces/api/auth/views.py`
- `backend/interfaces/api/people/`、`backend/interfaces/api/accounts/views.py`
- `backend/tests/test_people_api.py`

## 允许修改范围

- `backend/interfaces/api/training/__init__.py`
- `backend/interfaces/api/training/serializers.py`
- `backend/interfaces/api/training/views.py`
- `backend/interfaces/api/training/urls.py`
- `backend/tests/test_training_plan_api.py`
- 本任务文件的 `Progress`、`Answer`

不得修改根 API 路由、模型/迁移、应用命令/查询、people API、课程/记录/媒体端点、架构或领域文档及总控地图。

## 实现与反例测试接缝

- 实现 `GET /api/v1/training-plans` 和 `GET, PUT /api/v1/members/{member_id}/training-plan`；不提供 POST/PATCH/DELETE，不扩展到训练记录或媒体。
- PUT 只调用任务 26 的一个公开事务命令，表达创建或完整替换；view 不直接 ORM、不自行开启事务、不连续调用多个命令。
- 列表使用与现有资源一致的 canonical opaque cursor（默认 50、最大 100），列表/详情复用同一应用作用域；父会员不可见与规划不存在均为统一 404，避免泄露。
- 认证/作用域/动作/业务错误顺序保持 401 → 404 → 403 → 409；owner 可读不可写，current coach 可读写，member 只读，owner+coach 仅在当前归属分支写。
- 写请求覆盖真实 Session/CSRF 正反例、非对象 JSON、未知字段、未知或重复 query 参数、空 content、错误方法、字符串 ID 输出和统一错误外壳。
- 改派/解绑后用旧 coach Session 请求必须立即 404；新 coach 随即可 GET/PUT。停用 coach 不可见，停用 member 本人仍可只读，owner 仍可读。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pytest backend\tests\test_training_plan_api.py -q
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

## Answer

### 结果摘要

已完成训练规划 HTTP 子路由，不修改根 API 装配：

- `GET /api/v1/training-plans`：按任务 26 角色作用域列出训练规划，支持 canonical opaque cursor。
- `GET /api/v1/members/{member_id}/training-plan`：按同一应用作用域读取会员单例规划。
- `PUT /api/v1/members/{member_id}/training-plan`：当前教练创建或完整替换，只调用一次任务 26 的公开事务命令 `put_training_plan`。

没有提供 POST/PATCH/DELETE，没有实现训练记录、媒体、课程或任务 28 内容。training view 不使用 ORM、`transaction` 或 `atomic`，只做作用域查询、传输校验、单命令调用和 DTO 序列化。

### 改动文件

- `backend/interfaces/api/training/__init__.py`：training API 包。
- `backend/interfaces/api/training/serializers.py`：严格 PUT 输入和训练规划输出投影。
- `backend/interfaces/api/training/views.py`：列表/详情/PUT 薄适配器、canonical cursor、未知参数拒绝及作用域优先顺序。
- `backend/interfaces/api/training/urls.py`：training 子路由；未装入根路由。
- `backend/tests/test_training_plan_api.py`：直接 include training/auth 子路由的 API 契约测试。
- `.scratch/backend-v1/issues/27-training-plan-api.md`：状态和本交接记录。

未修改根 API 路由、模型/迁移、应用命令/查询、people API、架构/领域文档或 `.scratch/backend-v1/map.md`。

### 设计决定

- 列表直接消费任务 26 已授权且按规划 ID 排序的不可变 DTO；HTTP 层仅切片，不访问 ORM。游标使用项目 `SECRET_KEY` 与 training 专用版本化 salt 签名最后规划 ID，并要求验签后的重新编码与原 token 完全相等；客户端不能通过重编码另一正整数伪造 after_id。默认 `page_size=50`、最大 100。
- 详情先调用 `get_training_plan` 建立 training 作用域，再校验 query 参数，因此父会员不可见与规划不存在都保持统一 404，范围外目标不会因非法 query 泄露存在性。
- PUT 对已有规划先调用同一 `get_training_plan` 作用域；无规划时仅调用既有 `get_member` 确认父会员可见，以允许当前教练首次创建。之后严格校验 query/body，并且只调用一次 `put_training_plan`；不复制角色 policy、不自行事务、不串联写命令。
- owner 与 member 的可见规划在命令边界得到 403；owner+coach 只有真实当前教练分支可写。任务 26 的业务冲突沿统一外壳映射为 409。
- 输入只接受对象 JSON 且只有必填 `content`；未知字段、缺失、空串、纯空白和 null 均为 400。输出 ID 均为字符串，日期时间显式使用 UTC RFC 3339 `Z`，不受项目业务展示时区影响。
- 继续复用任务 16 的 `ApplicationAPIView`、SessionAuthentication、CSRF 和统一错误外壳；未新建第二套异常映射。

### TDD 证据

1. 先创建 API 契约测试；首次收集按预期因 `interfaces.api.training` 不存在而失败。
2. 实现最小 training 子路由后首轮为 `29 passed, 1 failed`；唯一失败证明时间输出仍为业务时区 `+08:00`，不符合冻结的 UTC `Z` 契约。
3. 仅在输出 serializer 明确 UTC 后专项转为 `30 passed`。
4. 补充单一命令调用及 409 映射测试后最终专项为 `31 passed`。

测试覆盖：匿名 401、范围外/规划不存在 404、owner/member 可见但只读 403、业务冲突 409；owner/current coach/member/owner+coach 作用域；首次创建和完整替换；改派、解绑、停用 coach、停用 member 本人只读；两页游标无重复；未知/重复/越界/非整数/非 canonical query；非对象 JSON、未知/缺失/空白/null content；未知详情参数；405；字符串 ID；真实 Session/CSRF 缺失反例与登录轮换后 token 正例。

### 验证命令与结果

本窗口原样执行任务指定的仓库 `.venv\Scripts\python.exe` 命令时仍得到 `Unable to create process using 'C:\Users\82759\AppData\Local\Programs\Python\Python312\python.exe'`。该环境不在任务允许修改范围，因此没有改写 `.venv`。

成功验收使用 Codex bundled CPython 3.12.13，并通过 `PYTHONPATH=D:\newyoga\.venv\Lib\site-packages` 使用仓库现有 Django 5.2.16、pytest、DRF 和其他依赖；未安装或升级依赖。清除 `DJANGO_DATABASE_URL` 后结果如下：

| 验证 | 结果 |
|---|---|
| `backend\manage.py check` | 退出 0；`System check identified no issues` |
| `backend\manage.py makemigrations --check --dry-run` | 退出 0；`No changes detected` |
| `python -m pytest backend\tests\test_training_plan_api.py -q` | 退出 0；`31 passed in 23.30s` |
| `python -m pytest backend\tests -q` | 退出 0；`308 passed, 9 skipped in 146.99s` |
| 静态搜索 training views 的 `.objects`、`transaction`、`atomic` | 无匹配；公开 PUT 命令调用点恰有一处 |

pytest 仅报告既有的 `D:\newyoga\.pytest_cache` 不可写警告，不影响断言或退出码。

### 测试层级

- API 契约：真实 DRF request/response、Session、CSRF、子路由、错误外壳和持久化终态。
- 应用边界：通过真实任务 26 查询/命令验证正常路径；仅在代表性 409 适配测试中把公开命令边界替换为稳定 `ConflictError`，并断言调用参数和恰好一次调用。
- 模型/迁移/并发：本任务未修改；真实 PostgreSQL 并发唯一性及改派竞态仍由任务 28 独占。

### 遗留问题

- training 子路由按任务范围尚未装入根 `/api/v1/`；由任务 28 独占根路由和阶段整体验收。
- 仓库 `.venv` 启动器在本窗口仍指向缺失解释器；需由获授权环境任务处理。独立窗口若环境已恢复，应优先原样复跑任务验收命令。
- `.pytest_cache` 当前不可写，仅影响 pytest 缓存。
- 本任务不签 PostgreSQL 并发创建或 PUT 与改派/解绑竞态结论，也未创建训练记录、媒体或课程端点。

### 独立审查返工（窗口 2，2026-08-10）

已严格在任务 27 允许范围内修复独立审查提出的三项问题；没有修改应用命令/查询、根路由、总控地图或任务 28。

1. training cursor 从可改写的裸 base64 ID 改为确定性的 Django `Signer` token，显式使用项目 `settings.SECRET_KEY` 和独立 salt `interfaces.api.training.training-plan-cursor.v1`，不包含时间戳。解码必须通过签名校验、得到严格正整数，并满足 `_encode_cursor(decoded) == original` 的 canonical 比对；无跨 salt 回退或未签名兼容路径。
2. 成功首次 PUT 和已有规划成功更新现在分别用包装后的真实 `put_training_plan` 执行，并在每次请求后独立断言调用参数列表恰有一项。两个请求仍验证真实持久化终态，不用 mock 代替事务命令。
3. 非对象 JSON 参数化测试新增数字 `0`、`42` 和布尔值 `true`、`false`；全部稳定返回 `400 validation_error`，并刷新数据库断言原规划内容未变化。

游标反例同时覆盖：

- 在保留原签名时，把已签载荷重编码为另一 canonical 正整数，返回 `400 invalid_cursor`；
- 签名单字符篡改，返回 `400 invalid_cursor`；
- 原 token 追加 padding 的非 canonical 变体，返回 `400 invalid_cursor`；
- 未知、重复、越界和普通无效 cursor 参数仍保持既有统一 400 外壳。

返工 TDD：新增反例首次运行为 `34 passed, 1 failed`，唯一失败是旧 cursor 无签名结构；实现签名 cursor 后为 `35 passed`。

返工后验证（清除 `DJANGO_DATABASE_URL`，bundled CPython 3.12.13 + 仓库既有 site-packages）：

| 验证 | 结果 |
|---|---|
| `backend\manage.py check` | 退出 0；无问题 |
| `backend\manage.py makemigrations --check --dry-run` | 退出 0；`No changes detected` |
| 任务 27 专项 | 退出 0；`35 passed in 22.11s` |
| SQLite 后端全量 | 退出 0；`312 passed, 9 skipped in 113.12s` |
| training view 薄层复核 | 无 ORM `.objects`、`transaction`、`atomic`；公开写命令调用点仍只有一处 |

唯一警告仍是 `.pytest_cache` 不可写，不影响退出码或断言。仓库 `.venv` 启动器在本窗口仍无法启动，因此未越权修改环境文件。

### Cursor 跨秒复审返工（窗口 2，2026-08-10）

已只修复复审指出的合法 cursor 跨秒失效问题：

- `_encode_cursor` / `_decode_cursor` 不再调用带时间戳的 `signing.dumps()` / `signing.loads()`，改用一个确定性的 `django.core.signing.Signer` 实例。
- Signer 仍显式使用项目 `settings.SECRET_KEY` 和独立版本化 salt；payload 是正整数 ID 的 canonical 无 padding URL-safe base64，整体 token 由 Signer 校验签名。
- 验签后仍执行严格类型、正整数和 `_encode_cursor(decoded) == original` 原文比对，因此合法 token 可长期稳定使用，而载荷重编码、签名单字符篡改和 padding/noncanonical 变体继续统一拒绝。
- 没有增加过期回退、未签名兼容或可绕过签名的解析路径。

新增的确定性反例使用 `monkeypatch` 把 `django.core.signing.time.time` 在生成第一页 next link 时冻结为 `1_000_000`，使用 next link 前切换为 `2_000_000`。旧 TimestampSigner 实现稳定得到第二页 400；改用 Signer 后第二页 200 且两页无重复。测试没有使用真实 `sleep`。

TDD 与验证：

| 验证 | 结果 |
|---|---|
| 新增跨时钟反例、修改实现前专项 | 退出 1；`1 failed, 34 passed`，第二页错误为 400 |
| 改用确定性 Signer 后专项 | 退出 0；`35 passed in 22.11s` |
| `backend\manage.py check` | 退出 0；无问题 |
| `backend\manage.py makemigrations --check --dry-run` | 退出 0；`No changes detected` |
| 静态搜索 TimestampSigner、`signing.dumps/loads`、ORM、事务 | training API 无匹配 |

本轮只修改 `backend/interfaces/api/training/views.py`、`backend/tests/test_training_plan_api.py` 和本任务文件；未修改根路由、总控地图、应用层或任务 28。

## Comments

### 独立审查（窗口 1，2026-08-10）

结论：**暂不通过**。Standards 轴未发现阻断问题；Spec 轴有 1 项行为缺陷和 2 项验收测试缺口。未修改实现、总控地图或任务 28。

#### Standards：通过

- `backend/interfaces/api/training/views.py` 只调用 application 命令/查询和统一 API 基类；无模型 `.objects`、selector、`transaction` 或 `atomic`。PUT 静态只有一个公开写命令调用点，前后查询只用于父/子资源 scope 与响应 DTO。
- serializer 只做传输字段校验、字符串 ID 和 UTC 投影；路由只暴露任务规定的 GET/PUT，没有范围扩张。
- 测试主要经过真实 DRF、Session、数据库及任务 26 公开接口；仅 409 映射在应用命令边界使用替换，未用 mock 冒充 ORM、事务或 CSRF。
- cursor/query 辅助代码与 accounts/people 既有模式有重复，但任务允许范围禁止抽共享基础设施，当前不作为可执行 smell。

#### Spec Findings

1. **[P1] Canonical cursor 可被内容篡改，未满足本次验收要求的 opaque/tamper 反例。** `backend/interfaces/api/training/views.py:24-51` 仅把明文规划 ID 编为无 padding URL-safe Base64，并以重新编码相等判断 canonical；任何调用方都可把真实 token 解码、修改成另一正整数并重新 canonical 编码，服务端会接受。只读最小反例得到 `original='MQ'`、`tampered='Mg'`、`_decode_cursor('Mg') == 2`。`backend/tests/test_training_plan_api.py:136-144` 只覆盖追加 `=` 的 noncanonical 形式，没有覆盖 canonical 内容篡改。应使用不可伪造的 opaque token（例如带独立 salt 的签名），并同时测试单字符/载荷篡改与 padding 等 noncanonical 变体均为 `400 invalid_cursor`。
2. **[P2] 成功首次 PUT 与成功更新没有分别锁定“一次请求只调用一次公开命令”。** `backend/tests/test_training_plan_api.py:172-195` 只断言真实持久化终态；唯一调用次数断言位于 `:198-227` 的已有规划 409 路径。若未来成功路径误调用两次，首次创建可能退化为创建后更新，更新可能重复幂等保存，现有成功测试仍会通过。当前 `views.py:151-173` 静态确实只有一个命令调用点，因此这是验收回归接缝缺口；应分别覆盖无规划成功创建和已有规划成功更新，并断言每次请求调用恰好一次。
3. **[P2] “所有非对象 JSON”测试未覆盖数字与布尔值。** `backend/tests/test_training_plan_api.py:366-376` 只有数组、字符串、`null`。只读 serializer 反例确认整数、`true`、`false` 当前均 `is_valid() == False`，所以未发现现有行为错误，但任务明确要求所有非对象 JSON，应把 number/boolean 加入 HTTP 参数化测试，锁定统一 400 外壳。

#### 已通过的重点反例

- 认证/作用域/动作/业务错误顺序：匿名先 401；隐藏父会员和可见但无规划统一 404；owner/member 对可见规划 PUT 为 403；命令冲突为 409。
- PUT 在 scope 建立前不解析非法 query/body，隐藏父资源保持 404；可见详情未知 query 为 400。
- owner、current coach、member、owner+coach 分支，以及改派、解绑、停用 coach、停用 member 保留只读和 owner 可读均有真实 HTTP 覆盖。
- 重复/未知/越界 query 与 padding noncanonical cursor 被拒绝；真实 Session/CSRF 缺 token 为 403，登录轮换后的最新 token 可写。
- 输出 ID 为字符串，时间字段明确输出 UTC RFC 3339 `Z`；unsupported method 使用统一 405。

#### 独立复跑

- 原样 `\.venv\Scripts\python.exe -m pytest backend\tests\test_training_plan_api.py -q`：退出 1，启动器绑定的 `C:\Users\82759\AppData\Local\Programs\Python\Python312\python.exe` 不存在，`Unable to create process`。
- bundled CPython 3.12 + 仓库 `.venv\Lib\site-packages`，清除 `DJANGO_DATABASE_URL` 后专项：退出 0，`31 passed in 29.89s`。
- pytest 仅有既有 `.pytest_cache` 不可写警告，不影响退出码或断言。

### 独立复审（窗口 1，2026-08-10）

结论：**暂不通过**。三项返修中，成功 PUT 单命令计数和数字/布尔非对象 JSON 已通过；签名 cursor 虽能拒绝载荷/签名篡改及测试中的 noncanonical 变体，但引入了合法 cursor 跨秒失效的阻断回归。未修改实现、总控地图或任务 28。

1. **[P1] 合法签名 cursor 会因时间戳变化被误判为 noncanonical。** `backend/interfaces/api/training/views.py:27-33` 使用 `django.core.signing.dumps()`；该便捷函数生成带时间戳的 token。`_decode_cursor()` 在 `:49-53` 验签后调用 `_encode_cursor(item_id)` 重新生成 token 并要求与原文完全相等，但重新生成时使用当前时间戳。只读最小反例：`token = _encode_cursor(7)`，等待 2 秒后 `_decode_cursor(token)` 抛出 `ValidationError/invalid_cursor`。因此当前 next link 只在生成时同一秒内可靠，真实客户端稍后翻页会得到 400；现有篡改测试立即请求，未覆盖这个反例。应改用确定性签名器/不带时间戳的 canonical 编码，或在验签后以保留原签名载荷的方式做 canonical 校验；同时新增跨秒或冻结不同时刻仍可解码的反例，并继续保证载荷篡改、签名篡改和 padding/noncanonical 均拒绝。
2. **首次创建与已有更新单命令：通过。** `backend/tests/test_training_plan_api.py:194-239` 用包装后的真实 `put_training_plan` 分别执行首次创建和已有规划更新，每次清空调用记录并精确断言一项参数；真实数据库终态仍被验证，没有 mock 掉事务行为。
3. **数字/布尔非对象 JSON：通过。** `backend/tests/test_training_plan_api.py:415-429` 已覆盖 `0`、`42`、`true`、`false`，均断言 HTTP 400 `validation_error`，随后刷新原规划并断言内容未变化；数组、字符串、null 覆盖仍保留。

专项复跑：清除 `DJANGO_DATABASE_URL`，bundled CPython 3.12 + 仓库 `.venv\Lib\site-packages`，退出 0，`35 passed in 22.11s`；现有套件未捕获上述跨秒 cursor 回归。唯一警告为既有 `.pytest_cache` 不可写，不影响退出码。

### 返工回复（窗口 2，2026-08-10）

三项审查意见均已闭环：cursor 已使用项目稳定密钥和独立 salt 签名，并覆盖载荷重编码、签名篡改、noncanonical 反例；成功首次 PUT 与成功更新分别证明真实公开命令恰好调用一次；数字和布尔非对象 JSON 均为 400 且无写。专项 `35 passed`，SQLite 全量 `312 passed, 9 skipped`。请复审任务 27；未开始任务 28，未修改总控地图。

### Cursor 跨秒返工回复（窗口 2，2026-08-10）

唯一剩余 P1 已修复：cursor 改用基于项目 `SECRET_KEY` 和独立 salt 的确定性无时间戳 `Signer`；冻结签名时钟跨不同秒值的真实 HTTP 翻页反例通过，载荷/签名/padding 篡改仍稳定 400。专项 `35 passed`，check 与迁移漂移检查通过。未开始任务 28，未修改总控地图。

### Cursor P1 最终独立复审签字（窗口 1，2026-08-10）

结论：**通过。任务 27 独立复审通过。** 本次严格只复审最后的 cursor P1，未扩张其他范围，未修改实现、总控地图或任务 28。

- `backend/interfaces/api/training/views.py` 使用模块级 `django.core.signing.Signer`，显式传入项目 `SECRET_KEY` 和 training 专用版本化 salt；没有使用 `TimestampSigner`、`signing.dumps/loads` 或任何时间戳字段。相同 ID 的 token 是确定性的。
- cursor 唯一解析入口为 `_CURSOR_SIGNER.unsign(cursor)`；`BadSignature` 直接转换为 `400 invalid_cursor`，不存在未签名、旧 base64 或跨 salt 回退。验签后执行严格 Base64 解码、正整数检查和 `_encode_cursor(item_id) == cursor` 原文 canonical 比较。
- HTTP 测试在第一页生成前把 `signing.time.time` 固定为 `1_000_000`，使用 next link 前切换为 `2_000_000`，第二页仍为 200 且两页无重复，证明合法 cursor 不受签名时钟变化影响。
- 同一测试分别覆盖：替换 canonical payload 但保留旧签名、签名单字符篡改、原 token 追加 `=` padding/noncanonical；三者均返回 `400 invalid_cursor`。
- Standards 轴同步复核通过：签名、解码和 canonical 校验仍属于 HTTP 参数适配，view 未引入 ORM、事务或业务规则下沉。

独立专项复跑：清除 `DJANGO_DATABASE_URL`，bundled CPython 3.12 + 仓库 `.venv\Lib\site-packages`，退出 0，`35 passed in 22.43s`。唯一警告为既有 `.pytest_cache` 不可写，不影响断言或退出码。
