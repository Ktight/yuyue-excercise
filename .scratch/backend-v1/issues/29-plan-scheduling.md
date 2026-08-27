# 29 阶段 4 课程与排课拆分

Status: ready-for-agent
Progress: resolved
Type: planning
Blocked by: 28

## 目标

根据已验收的账号、人员、场馆、训练规划边界和五份业务基线，把“课程、排课、修改、取消、显示状态、对象停用联动及时间冲突并发控制”拆成可由独立窗口实现和验收的小任务。

## 必读上下文

- `.scratch/backend-v1/map.md`
- `.scratch/backend-v1/issues/19-people-commands.md`
- `.scratch/backend-v1/issues/21-venue-commands.md`
- `.scratch/backend-v1/issues/23-stage2-integration-review.md`
- `.scratch/backend-v1/issues/28-stage3-integration-review.md`
- `docs/architecture/backend-boundaries.md`
- `docs/architecture/api-auth-permissions.md`
- `docs/architecture/data-model.md`
- `docs/architecture/transactions-concurrency.md`
- `docs/architecture/testing-and-environments.md`
- `docs/domain/文档对象.md`
- `docs/domain/数据字典.md`
- `docs/domain/权限矩阵.md`
- `docs/domain/业务规则.md` 中课程、排课、修改、取消、状态、停用和并发规则
- `backend/apps/scheduling/`、`backend/application/`、`backend/interfaces/api/` 及阶段 2/3 相关测试

## 允许修改范围

- `.scratch/backend-v1/issues/` 中新增阶段 4 任务文件
- `.scratch/backend-v1/map.md`
- 本任务文件的 `Progress`、`Answer`、`Comments`

不得创建或修改业务代码、迁移、架构设计和 `docs/domain/`。

## 拆分边界

- 只覆盖课程事实、普通排课、修改、取消、显示状态、教练/会员/场馆时间冲突、场馆派生可见性、当前教练改派/解绑和对象停用的真实课程守卫。历史补录和历史课程导入不在阶段 4 范围。
- 不覆盖训练记录、媒体、课包、财务、通知、预约申请或导入。
- 必须替换阶段 2 的 `pre_course_guard` fail-closed 过渡接缝，并明确事实所属 app、命令边界、锁定 selector、固定锁序和锁后重校验。
- PostgreSQL 时间冲突不能只靠“同一事务”；任务必须包含真实并发测试，证明教练、会员和场馆任一资源的重叠课程不能并发穿透。
- 普通课程必须在锁后满足开始时间不早于 `now`、教练/会员/场馆 active 且会员当前属于课程教练；半开区间、Asia/Shanghai 显示边界、取消不占用时间及已取消不可恢复必须有反例任务。
- 每个实现任务独占一组紧密相关文件；明确哪些可并行、哪些必须串行；根路由与阶段整体验收由末尾任务独占。
- 阶段末包含 SQLite 全量、PostgreSQL 全量、跨角色 Session/CSRF 和真实 PostgreSQL 竞争验收。

## 验收标准

- 任务依赖图从任务 28 的真实代码状态出发，无循环依赖或共享核心文件的并行写冲突。
- 持久化、纯规则/选择器、应用命令/查询、HTTP API、旧守卫接缝替换和整体验收分层清楚。
- 每项任务列出精确必读上下文、允许修改范围、反例与可执行验收命令。
- 课程作为教练、会员、场馆关系中心且业务事实只保存一次；不新增冗余占用表或使用记录表。
- 不扩张到训练记录和媒体阶段。

## Answer

### 结果摘要

已在重新确认任务 28 为 `resolved` 后完成阶段 4 规划，将课程闭环拆为任务 30–35，并按真实代码所有权安排依赖：

1. [任务 30](30-course-persistence.md)：`scheduling.Course` 唯一持久化事实、首迁移、约束和索引。
2. [任务 31](31-course-rules-selectors.md)：纯时间/状态/权限规则及 scheduling 所属锁定、冲突、作用域 selector。
3. [任务 32](32-course-commands-queries.md)：普通排课、修改、取消的单事务命令与角色查询。
4. [任务 33](33-course-guard-integration.md)：替换 `pre_course_guard` 和 venue visibility 两个 fail-closed 过渡接缝，接通改派/解绑、对象停用和场馆派生可见性。
5. [任务 34](34-course-api.md)：课程、取消、场馆 availability/课程列表薄 HTTP 子路由。
6. [任务 35](35-stage4-integration-review.md)：独占根路由、阶段全量与真实 PostgreSQL 排课/联动竞争验收。

任务 30→31→32 必须串行；任务 33 与 34 在 32 resolved 后修改互不重叠的生产文件，可并行；任务 35 等待二者并独占共享根路由和阶段验收。该图避免了 scheduling 核心、既有 people/venues application 文件和根路由的并行写冲突。

### 真实代码审查

- `backend/apps/scheduling/` 当前仅有 app 配置和空迁移包，没有 Course、规则或 selector。
- `backend/application/pre_course_guard.py` 在 Course 模型出现后固定返回 `unfinished_course_check_unavailable`；people 的教练/会员停用和改派/解绑、venues 停用均仍调用该过渡守卫。
- `backend/application/queries/venues.py` 对非 owner 仍以 `venue_visibility_check_unavailable` fail closed，尚未从可见课程派生场馆作用域。
- 根 API 已装配 accounts、people、venues、training，尚无 scheduling 子路由；因此根装配留给末尾任务，不要求前置实现窗口共享修改。
- 阶段 3 最终验收已经记录 SQLite `320 passed, 12 skipped`、PostgreSQL `332 passed` 以及阶段 3 PostgreSQL 并发专项 `3 passed`，任务 29 的真实起点与地图一致。

### 关键设计决定与反例分配

- Course 继续归 `scheduling`，不创建冗余占用或场馆使用记录表；场馆使用记录复用 Course 查询 DTO，availability 实时查询 scheduled 课程。
- 只允许普通排课：锁后 `starts_at >= now`、教练/会员/场馆均 active 且会员当前教练匹配。历史补录、历史课程导入及其专用字段/命令/例外均不属于阶段 4，也不得由客户端通过普通创建接口绕过。
- 普通课程仅 scheduled、未开始且无训练记录时可修改/取消。当前尚无 TrainingRecord 模型，任务 32 必须保留未来模型出现时不会永久误判“无记录”的接缝。
- 所有展示状态使用显式 aware now；任务 31/34 以 UTC 输入跨越 `Asia/Shanghai` 日期边界验证 scheduled/in_progress/finished，不保存派生状态。
- 取消只创建不可恢复的取消事实；cancelled 课程不参与重叠和未结束守卫。任务 31–35 都包含对应正反例。
- 三资源重叠安全不能由 SQLite 或 mock 锁签字。任务 35 用独立连接、确定同步分别验证 coach/member/venue 冲突、首尾相接、移动新旧资源、停用/改派竞争和反向 ID 顺序无死锁。

### 修改文件

- 新增 `.scratch/backend-v1/issues/30-course-persistence.md`
- 新增 `.scratch/backend-v1/issues/31-course-rules-selectors.md`
- 新增 `.scratch/backend-v1/issues/32-course-commands-queries.md`
- 新增 `.scratch/backend-v1/issues/33-course-guard-integration.md`
- 新增 `.scratch/backend-v1/issues/34-course-api.md`
- 新增 `.scratch/backend-v1/issues/35-stage4-integration-review.md`
- 更新 `.scratch/backend-v1/map.md` 的阶段 4 依赖表、并行边界和 Decisions so far
- 更新本任务 Progress 与 Answer

未创建或修改业务代码、迁移、架构设计或 `docs/domain/`。

### 验证

- 依赖检查：任务 28 文件头为 `Progress: resolved`，任务 29 才从 open 进入 claimed。
- 静态审查：逐项核对 6 张新任务均包含精确必读上下文、允许修改范围、反例和可执行 SQLite/PostgreSQL 命令。
- 依赖图检查：`29→30→31→32→(33 || 34)→35` 无循环；并行任务 33/34 的生产文件集合不重叠。
- 范围检查：本次变更仅涉及任务文件和获授权的总控地图；没有运行后端测试，因为没有业务源码或迁移变化。

### 遗留问题

- 总控已依据五份权威业务基线裁决：首版不支持历史补录，系统范围也排除历史课程导入；原始任务目标中的补录表述已从任务 29–35 全部撤销，不再构成待确认事项。
- TrainingRecord 尚未实现，课程修改/取消的“无训练记录”规则只能保留可替换/fail-closed 接缝，最终与训练记录创建的真实 PostgreSQL 竞争应留到训练记录阶段。

## Comments

### 总控裁决返修（窗口 1，2026-08-10）

已按权威五份业务基线删除阶段 4 全部历史补录规划：不新增补录字段、命令、例外或测试；普通课程始终要求锁后开始时间不早于 `now`、三个对象 active 且会员当前属于课程教练。其余拆分、依赖、取消、冲突、守卫和 PostgreSQL 竞争验收保持不变。
