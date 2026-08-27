# 44 阶段 6 后端缺口审查与任务拆分

Status: ready-for-agent
Progress: resolved
Type: planning
Blocked by: 43

## 目标

以五份业务基线、后台管理动线和任务 43 验收后的真实 API 为准，识别后端 V1 还缺少哪些角色视角查询、聚合读取和整体业务闭环，并拆成最小、可独立实现与验收的任务。

## 必读上下文

- `.scratch/backend-v1/map.md`
- `.scratch/backend-v1/issues/23-stage2-integration-review.md`
- `.scratch/backend-v1/issues/28-stage3-integration-review.md`
- `.scratch/backend-v1/issues/35-stage4-integration-review.md`
- `.scratch/backend-v1/issues/43-stage5-integration-review.md`
- `docs/architecture/backend-boundaries.md`
- `docs/architecture/api-auth-permissions.md`
- `docs/architecture/testing-and-environments.md`
- `docs/domain/系统范围.md`
- `docs/domain/文档对象.md`
- `docs/domain/数据字典.md`
- `docs/domain/权限矩阵.md`
- `docs/domain/业务规则.md`
- 现有 `backend/application/queries/`、`backend/interfaces/api/`、根 URLConf 及 API 测试

## 允许修改范围

- `.scratch/backend-v1/issues/` 中新增阶段 6 任务文件
- 本任务文件的 `Progress`、`Answer`、`Comments`

不得修改总控地图、业务源码、迁移、架构文档或 `docs/domain/`；总控验收后独占更新地图。

## 审查边界

- 先建立“业务基线能力 → 现有公开 API/查询 → 缺口”的可追溯矩阵，不因后台导航名称重复创建已经能由现有资源接口组合完成的能力。
- 重点核对老板、教练、会员三种角色的工作入口：自己的课程、负责会员、会员课程历史/训练规划/训练记录、场馆使用记录与可用性，以及老板全局管理读取。
- 明确哪些属于后端必要聚合查询，哪些应由前端组合既有资源，避免为页面 Tab 创建重复业务事实或万能 dashboard 接口。
- 保持 Session/CSRF、scope 优先 404、游标分页、字符串 ID、UTC 和统一错误外壳。
- 不扩张到前端实现、生产媒体存储、文件格式/大小/数量决定、课包财务、通知、预约、历史导入、动作库或操作日志。
- 若五份基线和现有 API 已足以形成首版后端闭环，应明确给出“无需新增业务对象”的结论，只拆必要查询/验收/运行交付任务。

## 验收标准

- 缺口矩阵逐项引用真实现有 endpoint/query 或明确缺失证据。
- 新任务依赖无循环，并行任务不共享生产文件；每项包含精确上下文、允许范围、反例和双数据库命令。
- 不新增冗余对象、关系或持久化字段，不把前端动线直接翻译成后端表。
- 阶段末包含三角色真实 Session/CSRF、列表分页/隐藏语义、SQLite/PostgreSQL 全量和必要并发回归。
- 明确媒体生产存储仍属于上线准备阻塞，不误报后端媒体文件功能已完成。

## Answer

### 审查结论

五份业务基线要求的 V1 业务对象、写命令和角色读取能力已经由阶段 2–5 的公共 application query 与真实 HTTP 资源端点覆盖。**无需新增业务对象、关系、持久化字段，也无需新增角色 dashboard、页面 Tab 专用端点或万能聚合 query。** 三角色工作入口可由现有资源接口按字符串 ID 组合；把页面布局翻译为新的后端对象会重复事实并降低模块深度。

真实缺口不在业务查询，而在发布契约和最终交付证据：`docs/architecture/api-auth-permissions.md` 要求生成 OpenAPI，但仓库没有 schema 依赖、生成入口或可复现的机器校验构建产物；现有业务基线未授权匿名公开 schema HTTP 端点，因此首版明确只交付受版本控制的构建产物，不修改根 URLConf。运行手册末尾仍声称“尚无排课业务命令”，已被阶段 4/5 实现推翻；尚缺一次在最终真实根 URLConf 下覆盖三角色完整动线、schema 构建产物、双库全量和既有 PostgreSQL 并发签字的后端 V1 闭环验收。

### 业务能力 → 现有 query/API → 缺口矩阵

| 业务基线能力 | 现有 application query | 现有真实 endpoint | 结论 |
|---|---|---|---|
| 登录、当前身份、改密/登出 | `identity_for_account`、`current_identity` | `/api/v1/auth/session`、`/api/v1/auth/credentials` | 已覆盖；前端以 identity 的角色并集选择入口，不需要角色首页对象 |
| 老板管理账号与角色 | `list_accounts`、`account_detail` | `/api/v1/accounts`、`/api/v1/accounts/{id}`、role 子资源 | 已覆盖；owner-only scope 与 CSRF 已验收 |
| 老板全局管理教练/会员/场馆 | `list/get_coach`、`list/get_member`、`list/get_venue` | `/coaches`、`/members`、`/venues` 列表/详情 | 已覆盖；状态、绑定、训练资料均由现有资源写入口负责 |
| 教练查找负责会员 | `list_members` 对 coach 按 active current_coach scope | `GET /api/v1/members` | 已覆盖；“负责会员 Tab”只是该集合的前端呈现，不新建 query |
| member 查看/修改本人资料 | `list/get_member` 的 member scope | `/members`、`/members/{id}` | 已覆盖；停用 member 的历史只读由课程/训练 scope 保留，不复制 member 历史对象 |
| 三角色查看课程；老板排课 | `list_courses`、`get_course` | `/courses`、详情、cancellation | 已覆盖；owner 全局、coach/member 自己；display_status 可由前端分组，不需 upcoming/history 专用端点 |
| 场馆使用记录 | `list_venue_courses` | `GET /venues/{id}/courses` | 已覆盖且 owner-only；课程就是唯一使用事实，不新增 usage 表或 DTO 存储 |
| 场馆时段可用性 | `get_venue_availability` | `GET /venues/{id}/availability?start_at&end_at` | 已覆盖；实时派生，不持久化空闲状态 |
| 场馆资料对 coach/member 可见 | `list/get_venue` 通过可见课程派生 | `/venues`、`/venues/{id}` | 已覆盖；前端用 course.venue_id 组合场馆资料 |
| 教练维护当前会员训练资料 | `get_member` + people 写命令 | `/members/{id}/training-profile` | 已覆盖；改派后旧 coach 失去当前资料 scope |
| 三角色查看规划；当前 coach PUT | `list_training_plans`、`get_training_plan` | `/training-plans`、`/members/{id}/training-plan` | 已覆盖；列表/单例可组合，无需 member overview 聚合 |
| 三角色查看训练过程 | `list/get_training_record`、`get_training_record_for_course` | `/training-records`、详情、`/courses/{id}/training-record` | 已覆盖；record DTO 已含课程关系和媒体元数据，前端可与 course/member/venue 资源连接 |
| coach 维护本人课程记录 | 同上 query + task 39 commands | course singleton POST、record PATCH | 已覆盖；owner+coach 不因 owner 角色代写他课 |
| 记录媒体读取、排序、上传/删除阻塞 | media list/get query + task 41 commands/preflight | record media list/detail/order/POST/DELETE | 元数据读取/排序与 fail-closed 已覆盖；生产文件存储仍明确排除，不把 503 包装成成功 |
| coach/member 历史课程与记录 | course/record scope 根据当前时间、取消及停用状态派生 | 既有 course/record 列表/详情 | 已覆盖；无需另存“历史”或新增 history endpoint |

### 前端组合与后端聚合判定

- 前端可组合：课程 DTO 的 `coach_id/member_id/venue_id` 与 people/venues 资源；课程与 `course_id` singleton record；record 内 media；identity 角色集合；按 `display_status` 分组待上课/进行中/已结束/已取消。组合只涉及已经授权的 DTO，不产生新事实。
- 后端已有且必须保留的真正聚合：角色 scope 课程、场馆课程/availability、训练记录携带课程事实与媒体、按 course_id 的记录 singleton。它们隐藏跨对象 scope、时间派生或避免全量筛选，具有足够深度。
- 明确拒绝：`/owner-dashboard`、`/coach-tabs/*`、`/member-home`、统一万能 workspace、持久化场馆使用记录、持久化 upcoming/history、复制训练过程摘要。删除这些假想模块后，复杂度不会回到多个调用者；它们只是页面通传，属于浅模块。

### 新任务与依赖

```text
44
└─ 45 OpenAPI 基础与核心资源契约
   └─ 46 排课/训练 OpenAPI 契约与构建产物
      └─ 47 后端 V1 三角色闭环与发布前验收
```

- [任务 45](45-openapi-foundation-core-resources.md)：建立 schema 生成 seam，冻结 auth/accounts/people/venues；不改根路由。
- [任务 46](46-openapi-scheduling-training-publication.md)：冻结 scheduling/training，生成并校验唯一受控 schema 构建产物；不新增任何 schema HTTP 路由，不改业务 query/command。
- [任务 47](47-backend-v1-closure-review.md)：只做最终三角色根路径、双库、并发、配置/手册闭环；发现源码问题只返工，不越权修复。

三任务串行且无循环。45/46 按 endpoint 所有权拆分，避免一个窗口同时理解全部业务；47 不与它们共享生产源码，只在 schema 完成后验收。每份任务均写明精确依赖、必读上下文、允许范围、最小反例与 SQLite/PostgreSQL 命令。

### 范围与遗留

- 未纳入前端、生产媒体存储及格式/大小/数量、财务课包、通知、预约、历史导入、动作库、操作日志。
- 生产媒体文件功能仍是上线准备阻塞；后端 V1 核心业务闭环只能声明媒体元数据与稳定 fail-closed 完成。
- 本规划未运行测试；证据来自任务 23/28/35/43 的已签字结果、真实 query/URLConf/API 测试与当前配置/手册静态核对。

### 修改文件

- 新增 `.scratch/backend-v1/issues/45-openapi-foundation-core-resources.md`
- 新增 `.scratch/backend-v1/issues/46-openapi-scheduling-training-publication.md`
- 新增 `.scratch/backend-v1/issues/47-backend-v1-closure-review.md`
- 更新本任务 `Progress` 与 `Answer`

未修改 `.scratch/backend-v1/map.md`、业务源码、迁移、架构文档或 `docs/domain/`。

### 独立审查返修（2026-08-11）

- OpenAPI 安全/发布决策已冻结为“构建产物，不提供 HTTP 端点”：任务 46 生成并版本控制 `openapi/backend-v1.json`，连续生成须逐字节一致；根 URLConf 不在允许修改范围，匿名、Session 登录后和 owner-only schema 路由均不新增。以后若需 HTTP 暴露，必须另立任务取得业务与安全授权。
- 任务 45 已补洁净依赖证据：从最终 `requirements/resolved.txt` 在全新临时 venv 真实安装，执行 `pip check`、锁定清单精确一致性核对、Django/DRF/drf-spectacular 版本记录，以及隔离生成器两次输出一致性；当前脏 `.venv` 的绿色结果不再能替代可重建证据。
- 任务 47 已补运行闭环：新增仅用于验收的受控 PowerShell 脚本范围，分别创建唯一临时 SQLite 文件库和唯一临时 PostgreSQL 数据库，执行真实 `migrate --noinput`、WSGI import、有限时长 `runserver --noreload` 和真实认证入口请求；所有进程、数据库、日志与环境均须在 `finally` 清理，严禁迁移开发库或留下无界守护进程。
- 允许范围重新核对：45 不改根路由；46 不改根路由、requirements 或 application；47 只可改两份闭环测试、隔离运行验收脚本、条件性的 `.env.example`/runbook 和自身任务文件。任务依赖仍为 44→45→46→47，无并行共享生产文件。

任务 44 保持 `resolved`；本次仅修改任务 44–47 规划文件，未修改 map、业务源码、迁移、配置、架构或领域文档。

### 最终可执行性决定

解释器入口冻结为已实测的 Codex workspace bundled CPython 3.12.13 绝对路径，并通过三份验收脚本的必填 `-BootstrapPython` 参数传入；任务命令不再依赖 `py`、PATH `python` 或失效的仓库 `.venv`。任务 45/46 的锁集合、双次生成、受控产物字节比较与 TEMP cleanup，及任务 47 的洁净双库 suite、精确 PID 强制清理和残留非零断言，均已落实为获授权脚本契约与可直接调用的命令。脚本实现缺少任一 `throw`、退出码检查或 `finally` 清理即不满足对应任务验收。

## Comments

已按本节返修同步任务 45–47，待再次独立审查。
### 独立规划审查结论（窗口 1，2026-08-11）：暂不通过

#### 已确认成立的核心结论

- “业务能力 → application query → 真实 endpoint → 缺口”矩阵与当前代码一致：owner 的账号/角色、教练/会员/场馆全局管理读取和全局课程/规划/记录读取；coach 的本人档案、当前负责会员、本人课程、当前会员资料/规划及历史课程/记录/媒体；member 的本人档案、本人课程/规划/记录/媒体只读；场馆使用课程和 availability 均已有真实 query/API。课程、记录、媒体、people/venue DTO 可通过字符串 ID 在前端组合，历史语义已由 scope 与 display status 派生。
- 因此无需新增 owner/coach/member dashboard、页面 Tab endpoint、万能 workspace query、持久化 upcoming/history、场馆 usage 表或其他聚合对象。现有后端深查询已经承载授权、时间派生和 singleton/availability 等必须服务端保证的语义；页面编排不应重复业务事实。
- `docs/architecture/api-auth-permissions.md` 明确要求 OpenAPI 从真实路径、输入/输出 DTO 与稳定错误模型生成；当前仓库确实没有 schema 依赖、生成入口或机器可校验文档，因此“补齐可重复生成的 OpenAPI 契约”是真实缺口。
- 44→45→46→47 依赖无环；45/46 虽共享 `interfaces/api/schema.py`，但严格串行，其他资源目录按 core 与 scheduling/training 分开；47 不共享生产文件。没有前端、生产媒体存储、财务课包、通知、预约、历史导入、动作库或操作日志等范围膨胀。

#### 尚未关闭的最小规划缺口

1. **[P2] OpenAPI 生成是硬要求，但“匿名公开 schema HTTP 路由”缺少现有基线授权。** 架构只要求从真实接口生成 schema，并未要求在业务服务中新增一个无需身份/角色的公网端点；任务44把“没有公开文档路由”也认定为缺口，任务46进一步允许修改根 URLConf 并强制公开只读路由。最小反例：离线可重复生成、CI 机器校验并发布构建产物已经满足架构条款，却仍会被当前规划强制增加一个未决策的公网接口与攻击面。应将 HTTP publication 改为需明确安全/发布决策后才启用的可选项，或补出既有架构/领域条款对匿名公开路由的明确授权；45/46仍可完成生成、全 operation 覆盖和机器校验。
2. **[P2] 任务45没有证明新增 schema 依赖可从锁清单重建。** 任务允许并要求同步 `requirements/base.txt`、`requirements/resolved.txt` 与真实安装验证，但验收命令只在当前 `.venv` 运行 check/pytest。最小反例：执行窗口临时安装一个兼容版本使测试全绿，却把错误版本、遗漏传递依赖或不可安装组合写入 `resolved.txt`，当前验收仍会通过。应加入从 `requirements/resolved.txt` 在隔离环境真实安装的步骤，以及 `pip check` 和锁清单一致性证据；若仓库已有固定锁生成流程，任务中应写明精确命令。
3. **[P2] 任务47的“运行交付闭环”与冻结命令不自洽。** 任务要求 runbook 只记录本任务真实成功的 SQLite/PostgreSQL `migrate`、test、runserver 或等价步骤，但验收仅有 check、`makemigrations --check`、pytest 与 PG 并发回归，没有在受控验收数据库实际执行 `migrate --noinput`，也没有 bounded WSGI/ASGI/runserver 启动与 HTTP smoke。最小反例：空库迁移或生产启动导入失败，全部现有47命令仍绿，runbook 却可被写成已复验。应对 SQLite/PG 使用明确隔离的验收库执行真实 migrate（不得污染开发库），并增加有限超时的 `runserver --noreload`、WSGI/ASGI 启动 smoke 或等价启动/HTTP 健康检查，再允许更新运行手册。

除上述三项外，45/46的 OpenAPI 分工、47的三角色 Session/CSRF、真实根路径、双库全量、阶段2–5必要PG竞争、配置/手册核对及“fake端口不代表生产媒体上线”闭环方向充分。审查仅修改任务44 Comments，未修改任务45–47、业务源码或总控地图。

### 返修回复（窗口 2，2026-08-11）

上述三项已在任务 44 Answer 及任务 45–47 中逐项关闭：schema 首版只生成 `openapi/backend-v1.json` 构建产物且根 URLConf 禁止修改；任务 45 强制从锁定清单在全新隔离 venv 安装、`pip check`、版本/锁清单核对和双次确定性生成；任务 47 强制在唯一隔离 SQLite/PG 库真实 migrate，并以有限 deadline 完成 WSGI、runserver 和认证入口 HTTP smoke，`finally` 清理进程、数据库和临时文件。允许范围与验收命令已同步核对，任务 44 保持 `resolved`。
### 最终返修独立复审（窗口 1，2026-08-11）：仍暂不通过

原三项中的两项方向已经关闭：

- OpenAPI 已明确只生成并版本控制 `openapi/backend-v1.json`，45/46 均禁止修改根 URLConf，且要求证明匿名、Session 登录后和 owner 都不存在 schema/docs HTTP 路由；不再扩大 HTTP 暴露面。
- 47 已授权受控验收脚本，并明确唯一临时 SQLite 文件库、唯一随机 PostgreSQL 数据库、真实 `migrate --noinput`、WSGI import、有限隐藏 `runserver --noreload`、真实 `/api/v1/auth/session` HTTP smoke，以及 `try/finally` 停止/等待 PID、删除 SQLite/日志、drop PG 临时库；禁止触碰 `backend/db.sqlite3` 与 `newyoga` 开发库，cleanup 失败即不通过。该范围与方向足以关闭原运行交付反例。

但“命令可执行”仍有以下确定缺口，因此不能签字：

1. **[P1] 任务45强制的洁净 venv bootstrap 在当前机器不可调用。** 验收块硬编码 `py -3.12 -m venv`；独立实测 `py -3.12 --version` 返回 `No installed Python found!`。仓库 `.venv\Scripts\python.exe --version` 也因仍指向不存在的 `C:\Users\82759\AppData\Local\Programs\Python\Python312\python.exe` 而失败。45允许范围又不含工具链修复，所以其 SQLite/PG、洁净安装和生成命令在修改任何 schema 前就无法执行。必须引用一个已经验证、长期可调用的真实项目 CPython 3.12 入口，或先由获授权工具链任务修复/安装；不得用 Codex 内部运行时冒充项目 Python。45–47 所有 `.venv\Scripts\python.exe` 命令也应统一使用该可验证入口。
2. **[P2] 任务45的关键机器断言和清理仍只是注释，并非冻结的可执行验收。** 当前代码块没有实际 `try/finally`、没有 `Remove-Item`，没有运行并规范化 `pip freeze` 后与 `requirements/resolved.txt` 做包名/版本集合精确比较，也没有对两份 schema 做逐字节/hash 比较并在差异时非零退出。最小反例：锁文件漏项/错版或两次生成不同，所有列出的实际命令仍可退出 0；失败时临时 venv/schema 必然残留。应新增允许范围内的受控验证脚本，或给出可直接执行的完整 PowerShell `try/finally`，机器比较锁集合和文件 bytes，任何断言/cleanup 失败均 throw/非零退出。
3. **[P2] 任务46的临时生成文件越出允许范围且没有实际 cleanup。** 验收命令写入 `openapi/backend-v1.generated.json`，但允许修改范围只授权受控产物 `openapi/backend-v1.json`；删除 generated 仍只是注释。如果生成或 pytest 失败，该越权文件会永久残留。应将临时输出放入唯一 TEMP 目录并用实际 `finally` 删除，或明确授权临时路径并提供失败也执行的 cleanup。47末尾的 `Get-Process | Where-Object ...` 也仅显示结果、无论是否残留都退出 0；若它作为额外清理证据，应在发现匹配进程时显式 throw，核心 PID 清理仍应由脚本自身精确断言。

结论：artifact-only 与任务47隔离运行方案已通过；任务45的解释器入口、机器断言/cleanup，以及任务46临时产物 cleanup 仍未形成可执行闭环。审查仅修改任务44 Comments，未修改任务45–47、源码或总控地图。

### 最终可执行性返修回复（窗口 2，2026-08-11）

- 已通过 Codex workspace dependency discovery 实测捆绑解释器 `C:\Users\82759\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe --version` 返回 `Python 3.12.13`。任务 45–47 的冻结命令均以该绝对路径作为 `-BootstrapPython` 接缝，先验证文件存在与 3.12 版本；已移除不可用的 `py -3.12` 和仓库 `.venv` 调用。
- 任务 45 新授权 `scripts/verify_openapi_lock.ps1`：洁净 venv 安装、普通 `pip freeze` 与精确锁集合比较、`pip check`、两次 schema 的 SHA256/逐字节比较均为失败即 `throw` 的机器断言；外部退出码逐项检查，唯一 TEMP 根目录在 `finally` 删除且删除失败也非零退出。
- 任务 46 新授权 `scripts/verify_openapi_artifact.ps1`：generated 文件只进入唯一 TEMP 目录，两次生成互比并与受控 `openapi/backend-v1.json` 比较；成功或失败均在 `finally` 清理，验收命令不再写越权的仓库临时文件。
- 任务 47 新授权洁净 suite 脚本，并强化 runtime 脚本：SQLite/PG 验收库均唯一隔离，PG 不使用开发库；保存的精确 PID 在 `finally` 强制 Stop/Wait，数据库/进程/临时目录任一残留即失败；外层残留扫描在发现进程时显式 `throw`。
- 已逐行核对任务 45–47 验收块：所有变量均在块内赋真实值，所有脚本均在允许范围，所有关键外部命令均检查退出码，不再保留注释占位断言或无条件成功的残留检查。

任务 44 继续保持 `resolved`。本轮仅修改任务 44–47 规划文件，未修改源码、map、迁移、配置或 docs。
### 独立审查正式最终签字（窗口 1，2026-08-11）

**结论：通过。任务44及阶段6任务45–47规划正式签字。** 最后三项可执行性反例均已关闭，Standards 与 Spec 两轴无剩余 finding。

- 指定 bundled CPython 绝对入口 `C:\Users\82759\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe` 已独立实测存在，`--version` 返回 `Python 3.12.13`、退出0。45/46/47均在使用前赋值并验证 `$workspacePython`，再通过必填 `-BootstrapPython` 参数传给脚本；不再依赖 `py`、PATH `python` 或失效仓库 `.venv`。
- 任务45已显式授权 `scripts/verify_openapi_lock.ps1`，契约要求唯一 TEMP venv、从最终 resolved 锁安装、拒绝非精确/重复/editable/URL/本地条目、规范化锁集合全等、`pip check`、版本记录、双 schema 校验、SHA256 与逐字节双重比较；每个外部退出码、`$ErrorActionPreference='Stop'` 和 `try/finally` cleanup 均为失败即非零，不再以注释代替机器断言。
- 任务46保持 artifact-only 且禁止任何 schema HTTP 路由；`verify_openapi_artifact.ps1` 的所有 generated 文件只进入唯一 TEMP 根目录，两次生成互比并与唯一受控 `openapi/backend-v1.json` 做 hash/bytes 三方精确比较，成功或失败均 finally 清理，不再污染仓库临时路径。
- 任务47已授权 suite/runtime 两个受控脚本：唯一 TEMP SQLite 文件库与唯一随机 PostgreSQL 验收库分别真实 migrate；明确禁止 `backend/db.sqlite3` 与 `newyoga` 开发库。runtime 使用 WSGI import、隐藏且 bounded 的 `runserver --noreload`、有限 HTTP timeout 和真实 `/api/v1/auth/session` 精确响应；保存自身 PID，并在 finally Stop/Wait 精确 PID、删除临时文件/日志/venv、drop PG 库、清理环境。任一进程、数据库或路径残留均 throw/非零，外层残留扫描也不再无条件成功。
- 三份脚本均已纳入各自任务允许范围，所有验收块变量在使用前赋值，SQLite/PostgreSQL 参数完整；45/46不会迁移开发库，47只操作自建隔离库。脚本尚待对应执行任务按精确契约实现，这符合规划阶段边界，不构成占位缺陷。

审查仅修改任务44 Comments，未修改任务45–47、业务源码或总控地图。
