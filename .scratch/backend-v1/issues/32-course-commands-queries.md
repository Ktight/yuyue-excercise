# 32 课程命令与角色查询

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 31

## 目标

实现 scheduling 唯一公开创建、修改、取消命令及角色查询 DTO；以单一事务、固定锁序和锁后重校验保证普通排课正确，不创建 HTTP API。

## 必读上下文

- `.scratch/backend-v1/issues/29-plan-scheduling.md`
- `.scratch/backend-v1/issues/31-course-rules-selectors.md`
- `.scratch/backend-v1/issues/26-training-plan-commands-queries.md` 中公开命令、稳定错误和角色分支先例
- `docs/architecture/backend-boundaries.md` 中 application 边界
- `docs/architecture/api-auth-permissions.md` 中课程可见性、写权限和错误语义
- `docs/architecture/transactions-concurrency.md` 中创建/修改/取消课程事务及固定锁序
- `docs/domain/权限矩阵.md` 中课程权限
- `docs/domain/业务规则.md` 中排课、状态、取消、停用和并发规则
- `backend/application/commands/`、`backend/application/queries/`、`backend/application/errors.py`、`backend/apps/scheduling/`

## 允许修改范围

- `backend/application/commands/scheduling.py`
- `backend/application/queries/scheduling.py`
- `backend/tests/test_course_commands.py`
- `backend/tests/test_course_queries.py`
- 本任务文件的 `Progress`、`Answer`、`Comments`

不得修改模型/迁移、其他公开命令/查询、API、旧 `pre_course_guard`、根路由、架构/领域文档或总控地图。

## 实现与反例测试接缝

- 创建、修改、取消各自是唯一公开写命令；每个命令最外层恰好一个 `transaction.atomic()`，命令之间不得互调，调用者不能绕过事务校验。
- 普通创建锁序为 actor account → coach → member → venue；锁后重校验正常 owner、对象 active、当前教练匹配、开始不早于 `now`、半开区间无冲突，再创建 scheduled 普通课程。
- 创建命令不得提供历史补录、导入或例外分支；过去开始时间、任一停用对象或会员当前教练不匹配均在锁后稳定拒绝并回滚。
- 修改锁序为 actor → course → 旧/新 coach（ID 升序）→ 旧/新 member → 旧/新 venue；锁后确认 scheduled、仍未开始、训练记录不存在的当前阶段接缝、对象 active、当前教练匹配、开始不早于 `now` 和排除自身冲突。已取消课程不可修改。
- 取消锁序为 actor → course；锁后确认 scheduled、仍未开始且无训练记录，再原子写入 cancelled 字段。重复取消及已开始/结束稳定拒绝；没有恢复命令。
- 当前尚无 `TrainingRecord` 模型时，“无记录”按真实缺席成立；一旦模型存在，读取必须 fail closed 或经明确 selector，不能硬编码永久无记录。
- 查询统一复用 scheduling 作用域，返回稳定 DTO 和显式 now 的展示状态，覆盖列表、详情、场馆课程及 availability；未知/越权对象遵守资源隐藏，不复制 ORM 到接口层。
- 反例必须覆盖权限、过去开始时间、锁后对象停用/归属改变、旧/新资源锁顺序、三类资源冲突、首尾相接、取消释放占用、回滚无部分写和 owner+coach 分支。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe -m pytest backend\tests\test_course_commands.py backend\tests\test_course_queries.py -q
docker compose up -d postgres
docker compose exec -T postgres pg_isready -U newyoga -d newyoga
$env:DJANGO_DATABASE_URL='postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga'
.\.venv\Scripts\python.exe -m pytest backend\tests\test_course_commands.py backend\tests\test_course_queries.py -q
```

本任务只验证普通 PostgreSQL 事务行为；真实双连接竞争由任务 35 独占验收。

## Answer

### 结果摘要

已实现课程三个唯一公开写命令 `create_course`、`update_course`、`cancel_course`，以及课程/场馆角色查询 DTO。每个命令各自以一个最外层 `transaction.atomic()` 持有完整事务，不互相调用；没有增加无事务写入口、历史补录、导入或恢复能力。

- 创建按账号 → 教练 → 会员 → 场馆锁定，取得全部锁后调用注入时钟，重校验正常 owner、三类资源存在且 active、会员当前教练、aware 且递增的未来/当前时间，以及三资源任一重叠。
- 修改按账号 → 课程 → 旧/新教练 ID 升序 → 旧/新会员 ID 升序 → 旧/新场馆 ID 升序锁定；锁后确认 scheduled、仍未开始、训练记录接缝可用、目标资源状态/归属/时间有效，并排除自身重查冲突后一次保存。
- 取消按账号 → 课程锁定，锁后采样时钟并确认 scheduled、未开始、无训练记录，再原子写入 cancelled、取消时间、取消人和可选原因。重复取消和已开始/结束均为稳定 `course_not_editable`；没有恢复命令。
- 当前尚无 `TrainingRecord` 模型时，记录缺席按真实缺席成立；未来模型一旦出现而本阶段尚无明确 selector，修改/取消会稳定 `training_record_check_unavailable` fail closed，不会永久硬编码“无记录”。
- 稳定应用错误覆盖：`permission_denied`、`resource_not_found`、`invalid_course_time`、`course_resource_inactive`、`member_assignment_mismatch`、`course_time_conflict`、`course_not_editable` 和未来记录检查不可用；失败事务不留下部分写入。
- 查询返回不可变 `CourseView` / `VenueAvailabilityView`，统一复用 scheduling 作用域和显式 `now` 展示状态；owner 查看全部，coach/member 仅本人课程，停用档案仅保留 finished/cancelled 历史，owner+coach 使用 owner 并集分支。详情沿用同一 scope，未知或越权课程为 `resource_not_found`。
- 场馆课程与 availability 只允许 owner；场馆课程复用 Course DTO，availability 实时查询 scheduled 课程，不保存占用事实。

### TDD 证据

1. 先添加公开命令与查询行为测试，首次运行在收集阶段按预期红灯：`application.commands.scheduling` 和 `application.queries.scheduling` 均不存在，`2 errors`。
2. 最小实现两个公开模块后首轮为 `14 passed, 1 failed`；唯一失败是测试把更新后的明确时间误写成旧时间期望，实现实际已正确更新。修正为独立计算的明确期望值后转绿为 `15 passed`。
3. 随后强化三资源冲突反例，使 coach/member/venue 三组在同一次创建中分别只共享一种资源；SQLite 与 PostgreSQL 最终均保持全绿。
4. 测试只通过公开命令/查询和真实 Django 测试数据库观察业务结果；未 mock ORM、锁 selector 或内部协作者。显式注入时钟是任务规定的时间边界。

### 修改文件

- `backend/application/commands/scheduling.py`
- `backend/application/queries/scheduling.py`
- `backend/tests/test_course_commands.py`
- `backend/tests/test_course_queries.py`
- `.scratch/backend-v1/issues/32-course-commands-queries.md`

未修改模型/迁移、其他公开命令/查询、旧 `pre_course_guard`、API、根路由、架构/领域文档、总控地图或任务 31；未实现历史补录、训练记录或媒体。

### 验证命令与结果

- 清除 `DJANGO_DATABASE_URL` 后，SQLite `backend/manage.py check`：退出 0，`System check identified no issues (0 silenced)`。
- SQLite 最终专项：`15 passed in 0.33s`。
- `docker compose up -d postgres`：PostgreSQL 容器运行；`pg_isready`：`accepting connections`。
- 使用任务指定 URL 的 PostgreSQL pytest 隔离测试库最终专项：`15 passed in 1.21s`。
- PostgreSQL 只运行 pytest 管理的隔离测试库，没有对本地开发数据库执行 `migrate`。本任务只签普通事务行为；真实双连接锁等待、竞争终态和无死锁由任务 35 验收。

### 设计决定与遗留

- 命令接收 `clock: Callable[[], aware datetime]`，默认 `timezone.now`；时钟在取得该命令全部必要锁后才调用，避免等待锁期间使用过期的调用前时间。
- 修改参数使用 `None` 表示该字段不变；课程取消字段不通过修改命令暴露，scheduled 课程修改后仍保持取消字段为空。
- 没有新增跨任务技术决策或业务歧义。训练记录模型出现后的精确记录 selector/课程竞争仍按规划留给训练记录阶段；当前接缝明确 fail closed。

### 独立审查返修结果（窗口 3，2026-08-10）

已按 Comments 的五组缺口补齐公开命令/查询反例。新增反例首轮为 `40 passed, 1 failed`；唯一红灯来自测试把 `starts_at == now` 误当过期，同时预置课程使实现正确返回 `course_time_conflict`。按业务基线将锁后时钟推进到 `starts_at + 1µs` 后，该测试正确验证“等待锁后已过期”。全部新反例未证实生产命令/查询存在业务缺陷，因此本轮遵守“仅修复被新反例证实的问题”，只修改测试与任务交接，没有改生产源码。

补齐的冻结证据：

- update 分别仅共享 coach、member、venue 的三组冲突均稳定 `course_time_conflict`，并逐字段证明原课程无部分修改；同资源/同时间更新证明排除自身，移动到另一课程结束点证明左闭右开首尾相接可用。
- 使用包装但真实调用的公开 selector 接缝证明：所有锁均在事务内；update 依次为 account → course → coach → member → venue → clock，旧新资源全集被传入且 selector 实际返回 ID 升序行；create/cancel 也分别冻结 account → coach → member → venue → clock 与 account → course → clock。没有 mock ORM 或替代数据库行锁。
- create/update/cancel 均证明 clock 在全部必要锁之后采样；锁后时钟越过开始点时稳定拒绝。账号停用、owner 角色移除、coach/member/venue 停用、会员归属改变、课程变为 cancelled 均在真实 selector 取得锁后改变数据库事实并刷新返回对象，公开 update 使用锁后事实拒绝且无命令部分写。
- update/cancel 对 owner、owner+coach、coach、member 四类身份均有直接反例；scheduled 待开始成功、进行中/已结束拒绝、cancelled update、重复 cancel 均直接覆盖，成功 update 的三项取消字段保持为空，失败后的完整课程字段保持不变。
- 在冲突 selector 接缝注入未知 `IntegrityError`，公开 create 原样抛出同一异常对象且 Course 计数保持 0；没有误转为 `course_time_conflict`。
- Course DTO 以调用方显式 `now` 直接验证同一课程在开始点为 `in_progress`、结束点为 `finished`，cancelled 始终优先；owner+coach 查询直接证明 owner 权限并集可见本人及其他教练课程。

返修后最终验证：SQLite `manage.py check` 退出 0；SQLite 专项 `42 passed in 0.57s`；PostgreSQL `pg_isready` 接受连接；PostgreSQL pytest 隔离测试库专项 `42 passed in 2.56s`。未对开发库运行 migrate，未修改 API、旧 guard、根路由、模型/迁移、总控地图或任务 33/34，也未加入历史补录。

## Comments

### 独立审查（窗口 2，2026-08-10）

结论：暂不签字。当前生产实现静态阅读大体符合设计，现有 SQLite/PostgreSQL 专项也全绿，但 15 个测试尚不能证明任务要求的多个关键事务契约；以下回退都可在不触发现有断言的情况下进入代码。

1. **修改课程没有真实冲突反例。** `test_update_locks_old_and_new_resources_revalidates_and_excludes_self` 只把课程成功移动到一组完全空闲的新资源，并不能同时证明“排除自身”与“其他课程仍冲突”。删除 `update_course()` 中整个 `has_scheduled_overlap(..., exclude_course_id=course.id)` 分支，现有测试仍会通过。最小返修应分别构造只有 coach、member、venue 一项与另一 scheduled 课程重叠的更新，断言 `course_time_conflict` 且原课程无部分修改；另保留时间/资源不变的自身排除成功例。
2. **锁序、旧+新资源锁定及锁后重校验没有抗回退证据。** 当前测试名虽称“locks old and new”，但只观察最终成功值，没有观察 selector 调用序列、传入的旧/新 ID 合集或 clock 采样位置。实现若只锁新资源、把 clock 移到锁前、或在锁前缓存对象状态，现有测试仍绿。任务要求的最小证据应证明：
   - create 为 account → coach → member → venue 后才调用 clock/校验；update 为 account → course → 旧新 coach 升序合集 → 旧新 member → 旧新 venue，cancel 为 account → course；每个公开入口只有一个最外层 atomic 且不互调；
   - 模拟取得锁期间 clock 从“未开始”推进到 `starts_at`，create/update/cancel 均使用锁后时刻稳定拒绝，不能使用调用前旧时间；
   - 模拟锁等待前后 coach/member/venue 被停用或 `member.current_coach` 改变，create/update 均以锁后事实返回稳定错误并回滚。当前“预先停用/预先改归属”的 create 测试只能证明普通校验，不能证明等待后的重新读取；update 连预先停用/归属变化反例也没有。
3. **写入口授权与生命周期覆盖只集中在 create。** 非 owner 仅测试 create，没有直接证明 update/cancel 都经各自事务内 `_actor` 授权；owner+coach 也只覆盖 create。已取消课程只测试重复 cancel，没有直接证明 `update_course` 拒绝；修改后取消字段仍为空仅由初始创建断言间接覆盖。建议对三个公开入口分别锁定 owner/owner+coach/非 owner 分支，并直接断言 cancelled update、started update/cancel、重复 cancel 及失败后的完整字段不变。
4. **未知 `IntegrityError` 不误转缺少直接证据。** 当前实现未捕获数据库异常，静态行为正确，但测试没有在 Course create/save 或冲突 selector 接缝注入未知 `IntegrityError` 并断言原异常透传。未来为转换已知冲突加入宽泛捕获时，现有套件无法识别“未知异常被误报为 `course_time_conflict`”的回退。
5. **查询 DTO 的显式 `now` 状态证据不足。** 查询专项只断言一个 future course 为 `scheduled`；没有经 `list_courses`/`get_course` DTO 直接覆盖开始点 `in_progress`、结束点 `finished`、cancelled 优先级，也没有证明改变显式 `now` 会改变同一课程的 DTO 状态。owner+coach 角色并集仅在 create 测试，查询 scope 没有直接覆盖。纯规则测试不能替代 application query 已把调用者提供的同一个 `now` 正确传入 scope 与 DTO 映射。

其余静态核对结果：

- 三个公开写函数各有一个 `@transaction.atomic`，函数之间没有互调；当前源码调用顺序为 create 的 account → coach → member → venue，update 的 account → course → 旧新 coach/member/venue，cancel 的 account → course，clock 均位于当前所需锁之后。
- 当前源码确实锁定 update 的旧/新资源 ID 集合、排除自身查询冲突，并在锁后读取资源状态/会员归属；取消原子写入四个取消字段且未提供恢复入口。
- 当前源码不捕获 `IntegrityError`，未知数据库异常会自然透传；训练记录模型出现时当前接缝 fail closed。
- 查询复用 scheduling scope，详情越权隐藏，coach/member/owner 基本作用域与停用历史收窄实现正确；未发现 API、旧 guard、根路由、任务 33/34 或总控地图越界。

实际复跑：SQLite `manage.py check` 通过，命令/查询专项 `15 passed in 0.39s`；PostgreSQL pytest 隔离测试库专项 `15 passed in 1.49s`。

本次仅修改任务 32 Comments；未修改 commands、queries、测试、总控地图或任务 33/34。

### 返修回复（窗口 3，2026-08-10）

已补齐上述五类反例，最终 SQLite/PostgreSQL 均为 `42 passed`。所有锁序观察器都调用真实 selector 并检查事务内事实，不 mock ORM 或行锁；锁后变化用真实数据库更新和刷新模拟等待后已提交事实。新增反例未发现生产源码缺陷，因此本轮仅修改 `backend/tests/test_course_commands.py`、`backend/tests/test_course_queries.py` 和本任务文件；任务 32 已恢复为 `resolved`，可供独立复审。

### 独立复审签字（窗口 2，2026-08-10）

通过。逐项复核结果如下：

- update 对 coach/member/venue 分别构造“仅该资源冲突”的真实课程，均返回 `course_time_conflict` 且完整回滚；另以安排不变证明排除自身，并以首尾相接证明半开边界可修改。
- 锁序观察器调用真实 selector，并在调用处确认处于 atomic：update 明确记录 account → course → coach → member → venue → clock，旧/新三类资源 ID 合集与 selector 返回升序均被断言；create/update/cancel 的独立观察器分别锁定其完整 selector 顺序且 clock 必须最后采样。源码静态确认三个公开入口各只有一个最外层 `@transaction.atomic` 且互不调用。
- 三个入口均用锁后 clock 构造 `starts_at` 已经过期反例并稳定拒绝；锁 selector 返回后以真实数据库更新并 refresh 模拟 account/owner role、course 状态、coach/member/venue 状态和当前教练归属变化，命令按锁后事实返回对应稳定错误且不产生课程部分修改。create 的资源对象只从真实锁 selector 返回值取得，update 同时覆盖旧新资源集合。
- update/cancel 直接覆盖 owner、owner+coach 成功与 coach/member 拒绝；started、cancelled update、started/repeated cancel 和取消字段原子保存/失败字段不变均有直接断言，没有恢复入口。
- 未知 `IntegrityError` 从真实 create 事务内的冲突查询接缝原对象透传，且事务回滚、不误转成业务冲突。
- 查询 DTO 用同一课程和显式 `now` 直接证明 scheduled、开始点 in_progress、结束点 finished、cancelled 优先；owner+coach 列表走 owner 并集并可见本人及他人课程，既有 coach/member list/detail scope 与资源隐藏保持覆盖。

独立复跑：SQLite `manage.py check` 通过，命令/查询专项 `42 passed in 0.61s`；PostgreSQL pytest 隔离测试库专项 `42 passed in 2.60s`。本次复审未发现最小反例，任务 32 签字通过。

本次仅修改任务 32 Comments；未修改实现、测试、总控地图或任务 33/34。
