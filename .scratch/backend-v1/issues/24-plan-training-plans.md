# 24 阶段 3 训练规划及当前教练联动拆分

Status: ready-for-agent
Progress: resolved
Type: planning
Blocked by: 23

## 目标

基于已经验收的账号、人员、当前教练和场馆闭环，把“会员训练资料、训练规划及其与当前教练关系的联动”拆成可由独立窗口实现和验收的小任务，为后续课程阶段提供稳定边界。

## 必读上下文

- `.scratch/backend-v1/map.md`
- `.scratch/backend-v1/issues/19-people-commands.md`
- `.scratch/backend-v1/issues/20-people-api.md`
- `.scratch/backend-v1/issues/23-stage2-integration-review.md`
- `docs/architecture/backend-boundaries.md`
- `docs/architecture/api-auth-permissions.md`
- `docs/architecture/data-model.md`
- `docs/architecture/transactions-concurrency.md`
- `docs/architecture/testing-and-environments.md`
- `docs/domain/文档对象.md`
- `docs/domain/数据字典.md`
- `docs/domain/权限矩阵.md`
- `docs/domain/业务规则.md` 中会员训练资料、训练规划、当前教练变更、停用和并发规则
- `backend/apps/people/`、`backend/application/people/`、`backend/interfaces/api/people/` 及相关测试

## 允许修改范围

- `.scratch/backend-v1/issues/` 中新增阶段 3 任务文件
- `.scratch/backend-v1/map.md`
- 本任务文件的 `Progress`、`Answer`、`Comments`

不得创建或修改业务代码、迁移、架构设计和 `docs/domain/`。

## 拆分边界

- 只覆盖会员训练资料、每名会员零或一份训练规划、当前教练维护权限、会员/老板只读查询，以及改派或解绑后的访问联动。
- 不覆盖课程、排课、训练记录、媒体、课包、财务或通知。
- 必须明确训练规划事实归属、数据库唯一约束、命令事务和锁顺序、锁后当前教练重校验、角色视角查询与 API 契约。
- 复用现有 people 领域边界，除非既有架构明确要求新的事实所属 app；不得为了形式新增空模块。
- 每个实现任务只能拥有一组紧密相关文件，避免并行窗口修改同一核心模块。
- 明确可并行和必须串行的任务；根 API 路由和阶段整体验收应由末尾任务独占。
- 阶段末必须包含 SQLite 全量、PostgreSQL 全量，以及训练规划并发唯一性/当前教练变更竞态的真实 PostgreSQL 验收。

## 验收标准

- 任务依赖图从任务 23 的真实代码状态出发，无循环依赖。
- 数据模型、应用命令/查询、HTTP API 和整体验收分层清楚。
- 每项任务列出精确必读上下文、允许修改范围、反例测试和可执行验收命令。
- 训练规划只保存一次，会员 ID 唯一约束与事务锁共同闭合并发创建。
- 教练只能维护当前归属会员；改派/解绑后旧教练权限立即按业务基线变化。
- 不扩张到课程、训练记录和媒体。

## Answer

### 结果摘要

已从任务 23 的真实已验收状态出发完成阶段 3 拆分，新增任务 25—28，并按本规划任务的明确授权维护总控地图。没有实现业务代码、迁移或 API，也没有修改架构及领域基线。

真实代码审查确认：会员训练资料字段和当前教练事实已存在于 `people.Member`，对应写入位于 `application/commands/people.py`；训练规划尚未实现，但既有架构明确将其事实归属到已经注册的 `training` app，而不是 people。当前根 API 已装配 auth、accounts、people、venues，training 尚无模型、应用命令、查询或接口目录。

### 新增与改动文件

- `.scratch/backend-v1/issues/25-training-plan-persistence.md`：`training.TrainingPlan` 模型、迁移、局部 policy/selector 和双数据库约束测试。
- `.scratch/backend-v1/issues/26-training-plan-commands-queries.md`：训练规划 PUT 事务命令、锁后归属重校验、唯一冲突转换和角色查询。
- `.scratch/backend-v1/issues/27-training-plan-api.md`：列表及会员单例 GET/PUT 子路由、Session/CSRF、游标和错误契约。
- `.scratch/backend-v1/issues/28-stage3-integration-review.md`：独占根路由，SQLite/PostgreSQL 全量，以及唯一创建和改派/解绑竞态。
- `.scratch/backend-v1/map.md`：新增阶段 3 依赖表、恢复点和决策摘要。
- `.scratch/backend-v1/issues/24-plan-training-plans.md`：认领、规划结果和验证记录。

### 依赖与执行决定

依赖图为 `23 → 24 → 25 → 26 → 27 → 28`，无循环。四个实现/验收任务必须串行：模型与迁移先确立事实，命令/查询再获得事务边界，API 只适配公开用例，最后由任务 28 独占根路由和并发验收。此拆法不让并行窗口同时修改 training 核心模块，也保留根路由单一所有者。

训练规划归 `training` app；训练资料和当前教练归 `people` app。规划 PUT 采用单一 create-or-replace 命令，锁序固定为账号 → 当前教练 → 会员 → 已有规划；创建时会员行串行不存在事实，会员一对一唯一约束为最终防线。查询按 owner、当前 coach、member 构造作用域，改派/解绑和停用后从最新 people 事实即时生效。

### 验证

- 已核验任务 23 为 `Progress: resolved`。
- 已逐项读取任务 24 指定的地图、任务 19/20/23、五份架构文档、四份业务基线及现有 people 模型、selector、policy、命令、查询、API 和相关测试。
- `rg --files` 确认 `backend/apps/training/` 目前只有 app 配置与空 migrations 包；不存在训练规划业务实现。
- 静态复核四个新任务均包含精确必读上下文、允许修改范围、反例测试接缝和可执行验收命令；依赖均只指向已完成任务或上一张阶段票。
- 静态复核任务 28 同时要求 SQLite 全量、PostgreSQL 全量、同会员并发创建唯一性及规划写入与改派/解绑竞态的真实 PostgreSQL 验收。
- 本任务只写规划文件和获授权地图，因此未运行后端测试；没有业务源码变化需要运行时回归。

### 遗留问题

- 课程尚未实现；阶段 3 不解除 `pre_course_guard.py` 的 fail-closed 课程接缝，也不声称已验证未完成课程对改派/解绑的阻止。
- 训练记录与媒体虽同属 training app，但明确留到后续阶段；任务 25 的首迁移不得提前创建这些模型。
- 阶段 3 全部为串行票，没有安全的业务源码并行组；并行收益不足以抵消共享 training 核心文件的覆盖风险。

## Comments

待审查窗口填写。
