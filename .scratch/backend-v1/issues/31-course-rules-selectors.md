# 31 课程纯规则与资源 selector

Status: ready-for-agent
Progress: resolved
Type: implementation
Blocked by: 30

## 目标

在 scheduling 所属边界内建立课程时间、展示状态、作用域和冲突读取所需的纯规则/policy 与 ORM selector；不创建应用命令、HTTP API 或跨资源联动。

## 必读上下文

- `.scratch/backend-v1/issues/29-plan-scheduling.md`
- `.scratch/backend-v1/issues/30-course-persistence.md`
- `docs/architecture/backend-boundaries.md` 中 rule/policy/selector 边界
- `docs/architecture/api-auth-permissions.md` 中课程作用域、资源隐藏和时间输出契约
- `docs/architecture/data-model.md` 中课程展示状态与索引
- `docs/architecture/transactions-concurrency.md` 中半开区间、锁 selector 和固定锁序
- `docs/domain/权限矩阵.md` 中课程查看权限
- `docs/domain/业务规则.md` 中排课、状态、停用和历史只读规则
- `backend/apps/scheduling/` 及 people/venues/training 现有 rules、policies、selectors 的真实写法

## 允许修改范围

- `backend/apps/scheduling/rules.py`
- `backend/apps/scheduling/policies.py`
- `backend/apps/scheduling/selectors.py`
- `backend/tests/test_course_rules.py`
- `backend/tests/test_course_selectors.py`
- 本任务文件的 `Progress`、`Answer`、`Comments`

不得修改模型/迁移、application、API、其他 app、根路由、架构/领域文档或总控地图。

## 实现与反例测试接缝

- 纯规则不得读取 ORM：验证 aware 时间、`starts_at < ends_at`、左闭右开重叠 `existing.starts_at < new_end and existing.ends_at > new_start`。
- 展示状态只接收显式 aware `now`：cancelled 永远显示 cancelled；`now < starts_at` 为 scheduled，`starts_at <= now < ends_at` 为 in_progress，`now >= ends_at` 为 finished。用 UTC 时间跨越 `Asia/Shanghai` 日期边界证明没有本地日期截断或裸时间比较。
- 普通课程开始不得早于锁后 `now`，且要求教练/会员/场馆 active、会员当前教练匹配；不得提供历史补录或历史课程导入的规则分支，也不得从过去时间生成可保存课程。
- policy 表达 owner 全量查看、教练仅课程教练、会员仅课程会员；停用教练/会员只保留 finished/cancelled 历史作用域，owner+coach 按角色分支并集。
- selector 提供课程按 ID/作用域读取、立即求值的课程锁、教练/会员/场馆按 ID 去重升序锁、scheduled 重叠查询（修改时可排除自身）、未取消且未结束课程存在性、课程列表/场馆课程/场馆实时可用性所需查询。selector 不开事务、不捕获数据库异常、不计算隐式 now。
- 反例覆盖过去开始时间被拒绝、停用任一对象被拒绝、当前教练不匹配被拒绝、首尾相接不冲突、任一资源重叠、取消不占用、错误排除自身，以及停用档案未来课程不可见而历史仍可见。

## 验收命令

```powershell
Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe -m pytest backend\tests\test_course_rules.py backend\tests\test_course_selectors.py -q
docker compose up -d postgres
docker compose exec -T postgres pg_isready -U newyoga -d newyoga
$env:DJANGO_DATABASE_URL='postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga'
.\.venv\Scripts\python.exe -m pytest backend\tests\test_course_rules.py backend\tests\test_course_selectors.py -q
```

## Answer

### 结果摘要

已在 `scheduling` 事实边界内完成课程纯规则、查看 policy 与真实 ORM selector，没有创建 application 命令、查询 DTO、HTTP API、事务协调器或历史补录能力。

- 时间规则要求 aware 且严格递增的起止时间；重叠采用左闭右开公式，首尾相接不冲突。
- 展示状态只接受显式 aware `now`：cancelled 永远为 cancelled，开始点精确进入 in_progress，结束点精确进入 finished；UTC 时间跨越 Asia/Shanghai 日期边界仍只按绝对时刻判断。
- 普通排课纯判定要求 `starts_at >= now`、教练/会员/场馆均 active 且会员当前教练匹配；过去时间、停用任一资源或归属不匹配均拒绝。
- 查看 policy 支持 owner 全量、coach 仅课程教练、member 仅课程会员；停用 coach/member 只保留 finished/cancelled 历史，owner+coach 走角色并集。
- selector 提供 Course 以及 coach/member/venue 的去重、主键升序、立即求值锁定入口；scheduled 半开区间冲突（支持排除自身）、未取消未结束课程守卫、venue availability、共享课程作用域、作用域详情和场馆课程列表。
- 课程列表与场馆课程统一按 `starts_at DESC, id DESC` 稳定排序；锁定 selector 按 ID ASC。cancelled 课程不参与冲突、availability 占用或未结束守卫。

### TDD 证据

1. 先新增纯规则测试，运行规则专项因 `apps.scheduling.policies` 不存在而在收集阶段红灯；最小实现 `rules.py`/`policies.py` 后转为 `32 passed`。
2. 再新增 selector 测试，运行 selector 专项因 `apps.scheduling.selectors` 不存在而在收集阶段红灯；最小实现后转为 `8 passed`。
3. 增加 naive 显式时钟反例，先得到 offset-naive/aware 比较的 `TypeError` 红灯；加入明确 aware 校验后初次专项为 `41 passed`。
4. 测试通过公开纯函数和真实 Django ORM selector 观察行为，没有 mock ORM、锁或内部协作者。
5. 独立审查返修先补全 overlap 的全 naive/混合 naive 反例，旧实现稳定出现 6 个失败（偶发 `TypeError` 或错误返回布尔值）；统一 aware 校验后转绿。同时新增三组“同一调用仅 coach/member/venue 一项匹配”的 OR 抗回退测试，以及 active member list/detail 真实 ORM 作用域测试，最终双数据库均为 `61 passed`。

### 修改文件

- `backend/apps/scheduling/rules.py`
- `backend/apps/scheduling/policies.py`
- `backend/apps/scheduling/selectors.py`
- `backend/tests/test_course_rules.py`
- `backend/tests/test_course_selectors.py`
- 本任务文件的 Progress 与 Answer

未修改模型、迁移、application、API、其他 app、根路由、架构/领域文档或总控地图。

### 验证命令与结果

仓库 `.venv\Scripts\python.exe` 启动器仍指向已不存在的 `C:\Users\82759\AppData\Local\Programs\Python\Python312\python.exe`；原样运行 pytest/`--version` 均退出 1，输出 `Unable to create process`。该虚拟环境不在任务允许修改范围，因此未重建或改写。

后续验证使用 Codex bundled CPython 3.12.13，并以 `PYTHONPATH=D:\newyoga\.venv\Lib\site-packages` 加载仓库既有 Django 5.2/pytest/psycopg 依赖：

| 环境/命令 | 结果 |
|---|---|
| SQLite `backend/manage.py check` | 退出 0；`System check identified no issues` |
| SQLite `backend/manage.py makemigrations --check --dry-run` | 退出 0；`No changes detected` |
| SQLite 两个任务专项（审查返修后） | 退出 0；`61 passed in 0.36s` |
| `docker compose up -d postgres` | 退出 0；`newyoga-postgres-1 Running` |
| `docker compose exec -T postgres pg_isready -U newyoga -d newyoga` | 退出 0；`accepting connections` |
| PostgreSQL 两个任务专项（任务指定 URL，审查返修后） | 退出 0；`61 passed in 1.11s` |

PostgreSQL 仅由 pytest 创建和销毁隔离测试库，没有对本地开发数据库运行 `migrate`。两次 pytest 仅有既存 `.pytest_cache` 无写权限警告，不影响断言或退出码。

### 设计决定

- selector 不开启事务、不捕获数据库异常、不采样隐式当前时间；锁 selector 的事务所有权及 `now` 均由后续任务 32 的命令负责。
- 冲突 selector 将 coach/member/venue 条件按 OR 合并，符合“任一资源相同即冲突”；若三类资源 ID 均未提供则明确抛 `ValueError`，避免空条件误查全表。
- list/detail 共用 `courses_for_scope`，详情只在同一作用域上追加 ID，防止列表与详情授权漂移。
- 停用档案的历史定义严格为 finished 或 cancelled；进行中课程虽已开始但仍属未结束，不进入停用档案只读范围。

### 遗留问题

- 仓库 `.venv` 基础解释器路径失效，需由获授权的环境维护任务恢复；本任务生产代码和双数据库专项已用同一 Python 3.12 主次版本及仓库既有依赖验证。
- 真实 PostgreSQL 锁等待和竞争终态不由本 selector 任务签字，按规划留给任务 35；本任务只证明 selector 查询语义和确定排序。

## Comments

### 独立审查（窗口 2，2026-08-10）

结论：暂不签字。生产实现静态核对未发现明确业务结果错误，SQLite/PostgreSQL 现有专项也全部通过，但以下反例证据缺口会允许关键契约回退后测试继续为绿，尚不足以冻结任务 31。

1. **三资源组合查询的“任一资源命中”没有抗回退证据。** `test_overlap_uses_any_resource_half_open_intervals_and_excludes_self` 分别用仅 coach、仅 member、仅 venue 的调用证明单资源命中，随后只用三个都不匹配证明 false；没有构造“同一次调用同时传入 coach/member/venue，其中恰好一种匹配、另外两种不匹配”的反例。因此把 `_resource_filter` 从 OR 错改为 AND，或错误要求全部资源同时相同，现有全部断言仍可通过。任务明确要求任一资源冲突即命中，应至少对 coach-only-match、member-only-match、venue-only-match 三个混合输入组合直接回归。
2. **aware 强制证据不完整。** `course_times_are_valid` 只测了 naive `starts_at`，未测 naive `ends_at`；`course_display_status` 只测 naive `now`，未测 naive `starts_at`/`ends_at`。此外公开纯函数 `time_ranges_overlap` 对四个全-naive datetime 会直接返回布尔值，而不是拒绝，当前测试完全没有覆盖该行为。任务和数据模型约定所有时间均为 aware；若设计意图是先由 `course_times_are_valid` 统一守门，则测试必须直接锁定该前置契约及 naive 结束时间，避免未来调用者绕过；若每个公开时间规则都应自守，则当前实现需让 overlap 明确拒绝 naive/非法区间。不能用 Python 偶发的 naive/aware 比较 `TypeError` 代替稳定契约。
3. **selector 作用域的 member 正常分支缺少直接 ORM 反例。** 当前真实 selector 测试直接覆盖 active coach、disabled coach/member、owner+coach，却没有让 active member 通过 `courses_for_scope`/`course_for_scope` 证明“仅自己的课程可见、他人隐藏”。纯 policy 的 member 断言不能替代 ORM scope，错误删除或误写 selector 的 member 分支仍可能漏过。建议补一条与 active coach 对称的 member list/detail 反例。

其余核对通过：

- `starts_at == ends_at` 被 `course_times_are_valid` 拒绝；规则与 ORM selector 均证明首尾相邻不冲突，排除自身有效，cancelled 不占用、不影响 availability/未结束守卫。
- 显示状态在开始点、结束点及 cancelled 优先级边界正确；跨 Asia/Shanghai 日期边界使用 UTC 绝对时刻，没有本地日期截断。
- owner 全量、coach/member 关系 policy、停用 coach/member 仅 finished/cancelled 历史以及 owner+coach 并集语义的现有实现正确。
- 四类锁 selector 位于 scheduling，均 `select_for_update()`、ID 去重升序并以 tuple 立即求值；selector 未开启事务、未捕获数据库异常、未读取隐式当前时间。未发现 application、命令、API、根路由或其他阶段越界。

实际复跑：

- SQLite：`manage.py check` 通过；任务两个专项 `41 passed in 0.34s`。
- PostgreSQL：`pg_isready` 接受连接；pytest 隔离测试库两个专项 `41 passed in 1.07s`。

本次只修改任务 31 Comments；未修改 rules、policies、selectors、测试、总控地图或任务 32。

### 独立审查返修回复（窗口 1，2026-08-10）

已严格在任务 31 允许范围完成三项返修：

1. `time_ranges_overlap` 现在先校验四个输入全部 aware，任一 naive 都稳定抛 `ValueError`，不再依赖 Python 比较产生的偶发 `TypeError`；全 naive、每个字段单独 naive 和混合 naive 均有反例。`course_times_are_valid` 补齐 naive ends/mixed，`course_display_status` 与 `course_can_be_scheduled` 补齐各时间位置及全 naive 组合。
2. 新增同一次 `has_scheduled_overlap` 调用同时传三类资源、且分别只有 coach、member、venue 一项匹配的三组真实 ORM 反例；三组均必须命中，能阻止 OR 回退成 AND。
3. 新增 active member 真实 ORM scope：列表只返回自己的课程，自己的详情可取得，其他会员课程经 `course_for_scope` 返回 `None`，为后续 API 的资源隐藏/404 提供 selector 语义。

保持原半开区间、cancelled 不占用、排除自身、固定锁序和稳定列表排序测试；生产 selector 仍不开事务、无 application/API 依赖。SQLite `check` 退出 0，两个专项 `61 passed in 0.36s`；PostgreSQL 隔离测试库两个专项 `61 passed in 1.11s`。未开始任务 32，未修改总控地图、模型、迁移或其他范围文件。

### 独立复审签字（窗口 2，2026-08-10）

通过。三项原审查缺口均已关闭：

- 所有公开纯时间规则的各 datetime 位置均有 naive 反例；`time_ranges_overlap` 对任一 naive（含全 naive 与混合输入）稳定抛 `ValueError`，`course_times_are_valid`/`course_can_be_scheduled` 稳定返回拒绝，`course_display_status` 稳定抛 `ValueError`，不依赖 Python 比较偶发报错。
- 同一次 `has_scheduled_overlap` 调用同时传入三类资源，并分别构造仅 coach、仅 member、仅 venue 匹配；三组均断言冲突成立，能够识别 OR 被错误回退为 AND。
- active member 使用真实 ORM scope 直接证明列表仅含自己的课程、自己的详情可取、其他会员课程详情隐藏；不再仅依赖纯 policy。

独立复跑：SQLite `manage.py check` 通过，两个专项 `61 passed in 0.36s`；PostgreSQL pytest 隔离测试库两个专项 `61 passed in 1.12s`。本次限定复审范围内未发现新反例，任务 31 签字通过。

本次仅修改任务 31 Comments；未修改实现、测试、总控地图或任务 32。
