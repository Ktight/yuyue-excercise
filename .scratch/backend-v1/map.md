# 后端 V1 总控地图

Status: active

## 总控职责

总控窗口只负责确认方向、维护依赖、分发任务和验收交接，不直接承担大块实现。所有可恢复状态必须写入本文件或对应任务文件。

## 阶段 0：技术设计（已完成）

| 编号 | 任务 | 依赖 | Progress |
|---|---|---|---|
| 01 | 后端模块边界与代码分层 | 无 | resolved |
| 02 | 认证、权限与 API 契约 | 01 | resolved |
| 03 | Django 数据模型与约束设计 | 01 | resolved |
| 04 | 排课事务与并发设计 | 03 | resolved |
| 05 | 测试、环境与验证策略 | 01 | resolved |
| 06 | 技术设计总审查并拆分首个实现阶段 | 01-05 | resolved |

任务文件位于 `.scratch/backend-v1/issues/`。只有依赖全部 `resolved` 的任务可以执行。

## 阶段 1：项目骨架与可运行环境（已完成）

| 编号 | 任务 | 依赖 | Progress |
|---|---|---|---|
| 07 | Python 工具链与依赖基线 | 06 | resolved |
| 08 | Django 项目骨架与基础配置 | 07 | resolved |
| 09 | 自定义账号模型与首次迁移 | 08 | resolved |
| 10 | 首个老板启动入口与 Session 认证烟雾验证 | 09 | resolved |
| 11 | PostgreSQL 验证环境与本地运行手册 | 10 | resolved |

本阶段只建立项目路径、运行时、认证持久化启动链、数据库环境和可验证运行入口；不实现公开业务 API，也不继续拆分后续业务里程碑。

## 阶段 2：账号、人员与场馆（已完成）

| 编号 | 任务 | 依赖 | Progress |
|---|---|---|---|
| 12 | 阶段 2 一致性审查与任务拆分 | 11 | resolved |
| 13 | 教练与会员持久化基础 | 12 | resolved |
| 14 | 场馆持久化基础 | 12 | resolved |
| 15 | 认证应用层基础 | 13, 14 | resolved |
| 16 | Session 认证 API | 15 | resolved |
| 17 | 账号、角色与档案绑定命令 | 15 | resolved |
| 18 | 账号与角色 API | 16, 17 | resolved |
| 19 | 人员档案与当前教练命令 | 17 | resolved |
| 20 | 教练、会员与当前教练 API | 16, 19 | resolved |
| 21 | 场馆应用命令与查询 | 17, 19 | resolved |
| 22 | 场馆 API | 16, 21 | resolved |
| 23 | 阶段 2 API、权限与 PostgreSQL 验收 | 18, 20, 22 | resolved |

任务 12 只拆分账号/角色、Session 登录基础、教练、会员、当前教练和场馆的最小业务闭环，不提前拆分训练规划、课程、训练记录或媒体。源码可并行组为 13/14、16/17、18/19、20/21；每组仅在共同依赖 resolved 后启动。根 API 路由只由任务 23 修改，所有实施窗口不得维护本地图。

## 阶段 3：训练规划及当前教练联动（已完成）

| 编号 | 任务 | 依赖 | Progress |
|---|---|---|---|
| 24 | 阶段 3 训练规划及当前教练联动拆分 | 23 | resolved |
| 25 | 训练规划持久化基础 | 24 | resolved |
| 26 | 训练规划应用命令与角色查询 | 25 | resolved |
| 27 | 训练规划 HTTP API | 26 | resolved |
| 28 | 阶段 3 根路由、联动与 PostgreSQL 验收 | 27 | resolved |

任务 25–28 必须串行：训练规划事实由既有 `training` app 持有，会员训练资料继续由 `people` 持有；任务 27 仅测试 training 子路由，根 API 装配与阶段级 PostgreSQL 竞争测试由任务 28 独占。阶段 3 不创建课程、训练记录或媒体。

## 阶段 4：课程、排课与课程联动（已完成）

| 编号 | 任务 | 依赖 | Progress |
|---|---|---|---|
| 29 | 阶段 4 课程与排课拆分 | 28 | resolved |
| 30 | 课程持久化事实 | 29 | resolved |
| 31 | 课程纯规则与资源 selector | 30 | resolved |
| 32 | 课程命令与角色查询 | 31 | resolved |
| 33 | 真实课程守卫与场馆派生可见性 | 32 | resolved |
| 34 | 课程与场馆排期 HTTP API | 32 | resolved |
| 35 | 阶段 4 根路由、联动与 PostgreSQL 排课验收 | 33, 34 | resolved |

任务 30–32 为串行主链，分别独占 scheduling 模型/迁移、app 内规则与 selector、application scheduling 命令与查询。任务 33 与 34 在任务 32 resolved 后可并行：前者独占既有 people/venues 命令、查询和 fail-closed 守卫替换，后者只创建 scheduling HTTP 子路由。根路由、跨模块回归和真实 PostgreSQL 双事务排课竞争由任务 35 独占；所有实现窗口不得维护本地图。

## 阶段 5：训练记录与媒体（已完成）

| 编号 | 任务 | 依赖 | Progress |
|---|---|---|---|
| 36 | 阶段 5 训练记录与媒体拆分 | 35 | resolved |
| 37 | 训练记录与媒体持久化事实 | 36 | resolved |
| 38 | 训练记录与媒体纯规则及 selector | 37 | resolved |
| 39 | 训练记录命令与查询 | 38 | resolved |
| 40 | 课程与训练记录真实守卫联动 | 39 | resolved |
| 41 | 媒体元数据命令与文件存储端口 | 39 | resolved |
| 42 | 训练记录与媒体薄 HTTP 子路由 | 40, 41 | resolved |
| 43 | 阶段 5 训练记录与媒体整体验收 | 42 | resolved |

任务 37–39 为串行主链；任务 40 与 41 在任务 39 resolved 后可并行，且不共享生产文件；任务 42 等待二者，任务 43 独占阶段级 PostgreSQL 竞争与整体回归。媒体数据库元数据、厂商中立存储端口可先完成；生产存储厂商、格式/大小/数量限制和清理补偿仍是实际媒体文件功能上线前的阻塞项，不阻塞训练记录核心开发。

## 阶段 6：角色视角查询与后端整体闭环（已完成）

| 编号 | 任务 | 依赖 | Progress |
|---|---|---|---|
| 44 | 阶段 6 后端缺口审查与任务拆分 | 43 | resolved |
| 45 | OpenAPI 基础与核心资源契约 | 44 | resolved |
| 46 | 排课/训练契约及 schema 构建产物 | 45 | resolved |
| 47 | 三角色闭环与后端发布验收 | 46 | resolved |

能力矩阵确认现有资源 API 已覆盖三角色首版工作入口，无需新增 dashboard、Tab 专用接口、聚合对象或持久化事实。任务 45–47 串行完成 OpenAPI 基础契约、排课/训练 schema 构建产物和隔离双库发布验收；schema 不新增 HTTP 暴露。

## 阶段 7：生产图片/视频存储（已完成）

| 编号 | 任务 | 依赖 | Progress |
|---|---|---|---|
| 48 | 生产媒体存储接入设计与任务拆分 | 47 | resolved |
| 49 | 媒体存储补偿事实与状态机持久化 | 48 | resolved |
| 50 | S3-compatible 私有存储 Adapter 与真实 MinIO | 48 | resolved |
| 51 | 媒体上传、删除与持久补偿重试用例 | 49, 50 | resolved |
| 52 | 媒体短期访问 URL 查询 | 49, 50 | resolved |
| 53 | 生产媒体 HTTP 四接缝与 OpenAPI 发布 | 51, 52 | resolved |
| 54 | 阶段 7 生产媒体三系统整体验收 | 53 | resolved |

任务 48 已冻结共用 S3-compatible 私有对象存储、multipart 上传、短期访问 URL 和持久化补偿/重试边界。任务 49/50 可并行，分别独占训练媒体持久化事实与存储 Adapter/配置；任务 51/52 在两者完成后可并行，任务 53 汇合 HTTP/OpenAPI，任务 54 独占 PostgreSQL、MinIO 与真实 HTTP 三系统验收。图片与视频不拆成两套存储系统。

## 当前恢复点（2026-08-12）

- 任务 01—47 已完成并经独立复审，后端 V1 核心业务、OpenAPI 构建产物和发布前隔离验收闭环已经冻结。
- 任务 24—28 已完成并通过独立复审，阶段 3 冻结。最终验收：SQLite `320 passed, 12 skipped`，PostgreSQL `332 passed`，阶段 3 PostgreSQL 真实并发专项 `3 passed`。
- 任务 29—35 已完成并通过独立复审，阶段 4 冻结。最终全量验收：SQLite `495 passed, 25 skipped`，PostgreSQL `520 passed`；任务 35 最新 PostgreSQL 排课与联动并发专项连续两轮 `20 passed`，独立复审复跑 `20 passed`，必要集成 `7 passed`。下一项工作为任务 36 训练记录与媒体拆分。
- 任务 36—43 已完成并通过独立复审，阶段 5 冻结。最终验收：SQLite `660 passed, 52 skipped`，PostgreSQL `712 passed`，阶段 5 PostgreSQL 真实并发专项最终 `25 passed`，必要集成与文件 seam `3 passed`。媒体元数据、权限和 fail-closed API 已完成；生产文件存储仍未上线。
- 任务 44—47 已完成并通过独立复审，阶段 6 冻结。受控 OpenAPI 构建产物覆盖全部现有 API，并逐 operation 描述真实授权 scope 与错误判定顺序；不提供 schema/docs HTTP 路由。
- 最终隔离验收：SQLite `683 passed, 57 skipped`，PostgreSQL `740 passed`，PostgreSQL 必要并发专项 `56 passed`。两库均真实执行迁移、WSGI import、有限 runserver 和匿名 Session 401 HTTP smoke；成功与故意失败路径均验证精确 PID、TEMP、SQLite 文件、PostgreSQL 主库及派生测试库零残留，开发 `backend/db.sqlite3` 指纹不变。
- 后端 V1 的 54 个任务已全部完成并通过独立复审；生产图片/视频原文件已在 Django、PostgreSQL 16 与 S3-compatible MinIO 三系统范围内完成验收。前端实现仍不在本轮后端范围内。
- 恢复工作时先读取 `AGENTS.md`、本文件、`.scratch/backend-v1/execution-protocol.md` 和所认领任务；不要依赖此前聊天上下文。

## 后续里程碑

1. 项目骨架与可运行环境。
2. 账号、角色、教练、会员和场馆。
3. 训练规划及其与当前教练关系的联动。
4. 课程排课、状态、取消和冲突控制。
5. 训练记录与媒体。
6. 角色视角查询接口与整体验收。
7. PostgreSQL 并发验证和部署准备。

里程碑只表达顺序，不在技术设计完成前提前生成全部开发任务。

## Decisions so far

- 业务基线由 `docs/domain/` 五份文档共同组成。
- 采用总控窗口与单任务执行窗口分离的工作方式。
- 任务进度和交接结果必须写入文件，允许执行窗口完成后立即关闭或刷新。
- 后端采用五个持久化 Django 应用，并由无模型的 `application` 层统一协调跨对象命令、权限和事务；详见 [任务 01](issues/01-backend-boundaries.md)。
- 后端验证分为单元、服务、API、数据库约束和 PostgreSQL 并发五层，真实环境变量与运行命令只在代码读取或实际执行成功后交付；详见 [任务 05](issues/05-verification-environment.md)。
- 数据模型以数据库约束保证单行与唯一事实，以应用命令和 PostgreSQL 行锁保证跨行状态与排课冲突；SQLite 仅承担普通逻辑验证，详见 [任务 03](issues/03-data-model.md)。
- 首版 API 使用服务端 Session、HttpOnly Cookie 与 CSRF；角色权限按用例分支取并集，资源先按可见作用域查询，并以 401/403/404/409 区分认证、授权、不可见与业务冲突；详见 [任务 02](issues/02-api-auth-permissions.md)。
- 并发写入由公开命令在 PostgreSQL `READ COMMITTED` 事务中按固定类型与 ID 顺序锁定事实行、锁后重校验并转换稳定错误；不新增占用表或分布式锁，详见 [任务 04](issues/04-scheduling-concurrency.md)。
- 五份技术设计在事实所有权、API 授权、模型约束、事务锁和测试层级上可以闭环；实施源码根固定为 `backend/`，详见 [任务 06](issues/06-review-and-decompose.md)。
- 自定义 `UserAccount` 必须在项目第一次 `migrate` 前设置并生成首迁移；任务 08 只建骨架且禁止迁移，首次迁移由任务 09 独占完成。
- 首个老板由部署管理命令建立，公开 Session 登录 API 留给后续认证实现阶段；PostgreSQL 环境必须真实运行后才可写入运行手册或认领并发结论。
- 项目使用系统可长期调用的 CPython 3.12.10、仓库 `.venv/`、Django 5.2 LTS 与分层 requirements；总控已复验依赖完整性，详见 [任务 07](issues/07-python-toolchain.md)。
- Django 空骨架已在 `backend/` 建立，五个持久化应用完成注册，Session/CSRF/DRF 与环境读取可加载；总控复验 6 个烟雾测试通过且首次数据库尚未创建，详见 [任务 08](issues/08-django-skeleton.md)。
- 自定义 `accounts.UserAccount`、角色与账号角色关系已在首次数据库迁移中建立，三个固定角色已种入且不存在默认 `auth_user`；总控复验 16 个测试通过，详见 [任务 09](issues/09-auth-model-first-migration.md)。
- 部署专用 `bootstrap_owner` 命令已建立：密码隐藏输入、事务内锁定固定老板角色并拒绝重复初始化；总控复验 19 个测试通过，详见 [任务 10](issues/10-first-owner-bootstrap.md)。
- 本地 PostgreSQL 16 Compose 环境已真实验证，实际运行 16.14；SQLite 测试为 22 通过/1 个 PostgreSQL 专项跳过，PostgreSQL 为 23 通过，运行命令见 `docs/runbook/local-development.md`，详见 [任务 11](issues/11-postgres-and-runbook.md)。
- 阶段 2 按持久化、应用命令、资源 API、整体 PostgreSQL 验收拆为任务 13-23；根 API 路由由任务 23 独占，明确并行组避免共享核心文件，详见 [任务 12](issues/12-plan-accounts-people-venues.md)。
- 教练、会员和场馆持久化基础已建立，包含独立状态约束、历史关系 `PROTECT`、查询索引、纯 policy 与资源内 selector；总控复验 SQLite 66 通过/1 跳过、PostgreSQL 67 通过，详见 [任务 13](issues/13-people-persistence.md) 与 [任务 14](issues/14-venue-persistence.md)。
- 认证应用层已建立稳定错误、最小身份 DTO、账号 policy/selector 及 Session 登录、当前身份、幂等登出和改密用例；总控复验 SQLite 81 通过/1 跳过，详见 [任务 15](issues/15-auth-application-foundation.md)。
- Session 认证 API 子路由已建立，包含匿名登录 CSRF、统一错误外壳、登录/身份/幂等登出/改密适配；总控复验 SQLite 89 通过/1 跳过，详见 [任务 16](issues/16-session-api.md)。
- 账号创建、状态、角色增删、人员档案绑定解绑及账号授权查询命令已建立，并保护合法角色组合和最后正常老板；总控复验 SQLite 100 通过/1 跳过，详见 [任务 17](issues/17-account-role-commands.md)。
- 账号管理 API 子路由已建立，包含 Session/CSRF、opaque 游标分页、状态和角色变更；人员档案与当前教练应用命令已建立，包含状态权限、固定锁序和课程出现即 fail-closed 守卫；总控复验 SQLite 141 通过/1 跳过，详见 [任务 18](issues/18-accounts-api.md) 与 [任务 19](issues/19-people-commands.md)。
- 人员 API、场馆应用命令及场馆 API 子路由已建立，列表均具备 canonical opaque 游标分页，写入具备真实 Session/CSRF 和严格传输校验，人员/场馆课程依赖保持 fail-closed；总控复验 SQLite 234 通过/1 跳过，详见 [任务 20](issues/20-people-api.md)、[任务 21](issues/21-venue-commands.md) 与 [任务 22](issues/22-venues-api.md)。
- 阶段 2 根 API 已装配，跨角色 Session/CSRF 与错误语义通过集成测试；八类账号、档案和当前教练竞争在真实 PostgreSQL 行锁环境通过。最终复验 SQLite 237 通过/9 跳过、PostgreSQL 246 通过，详见 [任务 23](issues/23-stage2-integration-review.md)。
- 阶段 3 按 training 持久化、训练规划应用命令/角色查询、资源 API、根路由及 PostgreSQL 竞争验收串行拆为任务 25–28；会员训练资料仍归 people，规划 PUT 与改派/解绑竞态在阶段末真实验收，详见 [任务 24](issues/24-plan-training-plans.md)。
- 阶段 4 按课程持久化、纯规则/selector、事务命令/查询、旧课程守卫联动、HTTP 子路由和末尾根路由/PostgreSQL 竞争验收拆为任务 30–35；33/34 可在 32 后安全并行，课程事实不增设占用表，详见 [任务 29](issues/29-plan-scheduling.md)。
- 阶段 4 已以真实 PostgreSQL `pg_blocking_pids()` 证明确认竞争事务确实等待数据库行锁后才释放首事务；不以 Python 线程到达、共享操作者账号锁或 SQLite 行为替代数据库并发证据，详见 [任务 35](issues/35-stage4-integration-review.md)。
- 阶段 5 按训练记录/媒体持久化、纯规则与 selector、记录命令查询、课程真实守卫、媒体命令与厂商中立存储端口、HTTP API 和末尾 PostgreSQL 竞争验收拆为任务 37–43；只允许 40/41 并行，详见 [任务 36](issues/36-plan-training-records-media.md)。
- 阶段 5 已通过真实 PostgreSQL blocker 证明同课双创建、记录与课程修改/取消、目标记录/媒体行等待及反向媒体 ID 锁序；所有竞争均冻结精确结果、完整终态和存储端口调用次数，详见 [任务 43](issues/43-stage5-integration-review.md)。
- 阶段 6 缺口审查确认现有 API/query 足以组合老板、教练、会员工作入口；剩余后端工作只包括可复现 OpenAPI 构建产物和隔离双库发布验收，详见 [任务 44](issues/44-plan-role-queries-backend-closure.md)。
- 阶段 6 已交付版本控制内的 `openapi/backend-v1.json`，并通过 SQLite/PostgreSQL 隔离全量、真实 HTTP 启动、三角色 Session/CSRF 闭环和必要 PostgreSQL 并发复验；详见 [任务 45](issues/45-openapi-foundation-core-resources.md)、[任务 46](issues/46-openapi-scheduling-training-publication.md) 与 [任务 47](issues/47-backend-v1-closure-review.md)。

## Fog

- 生产媒体原文件存储、格式/大小/数量限制、短期访问 URL 与持久清理补偿已经交付；转码、封面/缩略图、CDN、分片上传、病毒扫描和云厂商生产部署认证仍不在 V1 范围内。
- 当前目录尚未初始化 Git 仓库；不阻塞本地开发，但版本控制启用需由用户明确决定。

## 阶段 7 恢复点（2026-08-12）

- 任务 48、49、50、51、52 已完成并通过独立审查；总控地图已将 51 正式标记为 `resolved`。
- 任务 51 已闭合生产媒体上传、删除、持久补偿、有限批量恢复、租约 fencing 与 PostgreSQL operation 单飞屏障。最终定向：SQLite `76 passed, 11 skipped`；PostgreSQL workflow `38 passed`；PostgreSQL 完整定向 `87 passed`；两库 check/迁移检查通过，隔离数据库零残留。
- 任务 53 已实现真实媒体 HTTP/OpenAPI 接缝，并曾通过 SQLite/PostgreSQL 各 `36 passed, 1 skipped`、既有训练记录回归 `49 passed, 1 skipped`、真实 MinIO 根 Session/CSRF JPEG/MP4 三角色短链与删除零残留、洁净 OpenAPI `150 passed, 1 skipped` 和双生成逐字节一致。
- 任务 53 的两个独立审查反例已经关闭并由窗口 1 最终签字：结构化校验拒绝截断 JPEG、HEIC/HEIF/AVIF、未知或截断 BMFF；多 chunk 上传在首次越界时立即停止，尾 chunk 不读取且 storage/DB 零写。返修后 SQLite/PostgreSQL 各 `42 passed, 1 skipped`，真实 MinIO 与洁净 OpenAPI 验收通过；总控已标记 `resolved`。
- 任务 54 已完成并经独立复审最终签字。洁净 SQLite 全量为 `799 passed, 78 skipped`；真实 PostgreSQL、Django ORM/API 与 MinIO 故障恢复矩阵连续两轮通过；验证器的进程树、总/阶段 deadline、挂起 cleanup、随机 PostgreSQL 主/测试库、唯一 MinIO prefix、TEMP 与外部并行资源隔离合约连续两轮各 `5 passed`，最终独立复验 `5 passed`。
- 后端 V1 当前为 `54/54 resolved`。生产图片/视频原文件存储已在本地 S3-compatible MinIO + PostgreSQL 16 + Django 根 HTTP 范围内验收；不包含转码、封面/缩略图、CDN、分片上传、病毒扫描或云厂商生产部署认证。
