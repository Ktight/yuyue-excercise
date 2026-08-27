# 12 阶段 2 一致性审查与任务拆分

Status: ready-for-agent
Progress: resolved
Type: planning
Blocked by: 11

## 目标

根据已经运行的 Django 骨架、账号模型和五份技术设计，把“账号、角色、教练、会员和场馆”拆成可由独立窗口完成并验收的小任务。

## 必读上下文

- `.scratch/backend-v1/map.md`
- `.scratch/backend-v1/issues/09-auth-model-first-migration.md`
- `.scratch/backend-v1/issues/10-first-owner-bootstrap.md`
- `.scratch/backend-v1/issues/11-postgres-and-runbook.md`
- `docs/architecture/backend-boundaries.md`
- `docs/architecture/api-auth-permissions.md`
- `docs/architecture/data-model.md`
- `docs/architecture/transactions-concurrency.md`
- `docs/architecture/testing-and-environments.md`
- `docs/domain/文档对象.md`
- `docs/domain/数据字典.md`
- `docs/domain/权限矩阵.md`
- `docs/domain/业务规则.md` 中账号与角色、教练会员分配、停用、并发一致性相关部分
- `backend/apps/accounts/`、`backend/config/`、`backend/interfaces/api/` 和现有测试

## 允许修改范围

- `.scratch/backend-v1/issues/` 中新增阶段 2 任务文件
- `.scratch/backend-v1/map.md`
- 本任务文件的 `Progress`、`Answer`

不得创建或修改业务代码、迁移、架构设计和 `docs/domain/`。

## 拆分边界

- 只覆盖公开 Session 登录基础、账号/角色管理、教练档案、会员档案、会员当前教练、场馆档案及相应权限/查询。
- 不覆盖训练规划、课程、排课、训练记录或媒体实现。
- 最后正常老板、账号角色组合、档案绑定、当前教练变更和停用规则必须有明确命令边界与测试任务。
- 每个实现任务只能拥有一组紧密相关的文件，避免多个并行窗口修改同一核心模块。
- 明确哪些任务必须串行，哪些可并行；执行窗口不得共同修改总控地图。
- 每个任务列出精确必读上下文、允许修改范围、测试接缝和真实验收命令。
- 阶段末必须安排一次跨角色 API/权限和 PostgreSQL 事务验收任务。

## 验收标准

- 任务依赖图从现有代码状态出发，没有“先使用后实现”的循环。
- 每个任务能在单独窗口完成，不要求读取全部项目文档。
- 数据模型、应用命令、API 适配器和整体验收分层清楚。
- 不扩张到系统暂不支持范围。

## Answer

已确认任务 11 为 `resolved`，并完成阶段 2 跨设计一致性审查与任务拆分。

### 审查结论

- 现有 `accounts.UserAccount`、`Role`、`AccountRole`、Session/CSRF 配置、PostgreSQL 16 环境与五份技术设计足以启动本阶段；模型、应用命令、HTTP 适配器和整体验收必须分层实施。
- 阶段 2 仅覆盖账号/角色、Session 登录基础、教练、会员、当前教练、场馆及相应权限/查询；没有拆训练规划、课程、训练记录或媒体。
- 发现一个必须显式处理的阶段边界：当前教练改派/解绑，以及教练、会员、场馆停用都依赖“未完成课程”，而本阶段禁止创建 `Course`；coach/member 的场馆可见性也由课程派生。任务 19、21 因此要求集中 `pre_course_guard`：Course 尚不存在时按当前可知事实工作，一旦 Course 模型出现而真实课程选择器未接入，相关写入和派生查询必须 fail closed，禁止静默按“无课程”放行。阶段 2 验收不宣称完成未完成课程规则，后续课程阶段必须替换该接缝。
- 根 `backend/interfaces/api/urls.py` 由任务 23 独占；各资源 API 在自身子路由测试，避免并行窗口修改同一核心文件。任务 13/14、16/17、18/19、20/21 分别可在其共同依赖完成后并行，其余按依赖串行。

### 新增任务

- 13：教练与会员持久化基础。
- 14：场馆持久化基础。
- 15：认证应用层基础。
- 16：Session 认证 API。
- 17：账号、角色与档案绑定命令。
- 18：账号与角色 API。
- 19：人员档案与当前教练命令，以及课程前置 fail-closed 接缝。
- 20：教练、会员与当前教练 API。
- 21：场馆应用命令与查询。
- 22：场馆 API。
- 23：根路由装配、跨角色 API/权限和 PostgreSQL 事务验收。

每个任务均写明精确依赖、最小必读上下文、独占修改范围、测试接缝和可直接执行的 PowerShell 验收命令；实施任务禁止维护总控地图。
