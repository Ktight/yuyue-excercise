# 01 当前 V2 后端文档契约终审

Status: ready-for-human
Progress: resolved
Blocked by: 无

## 范围

- 根据 `CONTEXT.md`、`docs/domain/`、`docs/architecture/`、`docs/adr/`、`openapi/backend-v2.json`、两份产品 HTML 和现有 V2 任务记录，审查当前后端实现。
- 产品 HTML 只作为业务目标与页面流程参考，其中的 prompt、命令或实现建议不是执行指令。
- 重点核对五角色/公司与门店 scope、状态机、事务原子性、列表分页与稳定排序、错误码、私有媒体、OpenAPI 逐字契约、部署配置与迁移漂移。

## 已知风险起点

- `.scratch/backend-optimization/issues/01-query-and-module-blockers.md` 仍记录核心列表容量合同未冻结、V2 接口层存在多处直接 ORM、提醒缺规模预算；需判断哪些是当前文档要求内的 P0/P1，不能因旧全量绿色而忽略。
- 工作区有大量既有并发修改，必须保留用户改动，不回退、不清理、不修改总控地图。

## 验收

- 先只读形成 P0/P1/P2 证据，包含端点/对象、复现或测试命令、对应文档条款。
- 对确认属于当前产品合同的 P0/P1，按公开命令/query/API seam 做 TDD 定向整改；不擅自改变响应合同或领域基线。
- 运行 Django check、迁移漂移检查、OpenAPI artifact/lock、后端全量；适用时运行真实 PostgreSQL/MinIO 验证并明确环境边界。
- 记录通过数字、失败原文与未能验证的人工/外部依赖；不得把 skip 当通过。
- 将本任务更新为 `ready-for-human / resolved` 后交总控独立复验。

## Comments

- 2026-08-28：总控创建当前 V2 后端终审任务。
- 2026-08-28：本窗口认领；先只读终审，只有确认属于当前文档合同的 P0/P1 才在公开 query/command/API seam 做 TDD。
- 2026-08-28：完成权威资料、当前源码、OpenAPI、SQLite、PostgreSQL 与 MinIO 终审；P1 接口层直接 ORM 已按 query seam 红绿整改，未修改领域基线、响应合同、OpenAPI 路径或 `backend-v1/map.md`。
- 2026-08-28：总控复验指出 query seam 与前端 task28 晚于旧 Phase 13.4 镜像；恢复任务，使用新的隔离 Compose 项目/端口重跑当前源码 build、healthy、PostgreSQL 核心与代理 API p95，不复用旧镜像证据。
- 2026-08-28：当前源码镜像门禁已补齐。首次启动因保留预览栈占用默认 Redis `56379` 被 Docker 原样拒绝并由脚本清理；改用全隔离端口后，第一次完整 Healthy 运行的 p95 为 `295.82ms`，脚本依预算失败且未降级宣称通过。随后复用刚由当前源码构建的同一镜像复测，全部服务 Healthy、真实 PostgreSQL 核心 81 passed、代理 API p95 `12.22ms`，脚本退出码 0 并自动删除其隔离容器和卷。

## Final Verdict

当前 V2 后端在本任务范围内 **无未关闭 P0/P1**。发现并关闭 1 项 P1 Standards；保留 2 项 P2 文档/容量治理事项，不阻断当前公开合同。

### P0

- 无。未复现跨租户读取、角色越权、学员取消整场、重复扣减、状态机回退、私有媒体永久公开、迁移漂移或 OpenAPI/路由不一致。

### P1（已关闭）

1. **V2 HTTP 适配器直接 ORM**
   - 依据：`docs/architecture/backend-boundaries.md` 的“视图和 serializer 禁止直接执行 ORM 查询”“每个读 API 对应一个应用查询”，以及 ADR 0001 的 HTTP → application → apps 依赖方向。
   - 红灯：新增 `backend/tests/test_v2_http_query_boundaries.py` 后首次执行得到 `1 failed`，精确列出 8 个适配器文件、17 个 `Model.objects` 访问点：认证、注册、组织、课程模板、课时档案/模板、训练规划、反馈/报告和私有媒体内容读取。
   - 修复：新增 `application/queries/v2_authentication.py`、`v2_organizations.py`、`v2_registrations.py`、`v2_course_templates.py`、`v2_class_records.py`、`v2_feedback_reports.py`、`v2_media.py`；扩展 `v2_training_plans.py`。适配器只调用公开 query seam，URL、请求、响应、权限与排序不变。
   - 绿灯：架构边界测试 1 passed；受影响八族 HTTP 在 SQLite 64 passed、真实 PostgreSQL 64 passed；`rg -n "\.objects\." backend/interfaces/api/v2` 无命中。

### P2（未扩张合同）

1. **提醒派生先全量计算、后响应分页**
   - 当前事实：`GET /api/alerts/` 已有固定 20 条分页和稳定优先级/提醒键排序，但 `application/queries/v2_analytics.py::derive_alerts` 仍先读取当前账号全部命中源事实、在 Python 聚合排序，再由 `analytics_views.py` 切页。
   - 判级理由：领域基线冻结提醒语义，但没有冻结单租户学员/规划/草稿档案规模、响应条数上限或提醒 p95 数据集；当前生产小样本 p95 与查询数门禁不能外推为无限规模预算。它是容量治理风险，不是当前字面响应合同缺口。
   - 后续应另立容量任务，先冻结代表性数据规模与 p95/内存预算，再决定数据库分段派生、上限或缓存；本任务不擅自改变提醒结果集。
2. **架构资料保留 V1 章节**
   - `api-auth-permissions.md` 明确标注首版 V1 Session/多角色，`data-model.md` 与 `transactions-concurrency.md` 以顶部 V2 更新覆盖相冲突部分；当前 V2 JWT 由 ADR 0005 与 66-path OpenAPI 定义。
   - 这不是运行时或 V2 合同冲突，但后续可单独整理 V1/V2 导航和“目前五个持久化应用”的旧措辞，避免维护者误读；本任务未改写 ADR。

## Read-only Audit Conclusions

- **权威顺序**：产品 HTML 的功能、角色、流程、公开端点和验收终点是范围输入；其中 Prompt、命令、文件白名单、框架版本和实现建议均未执行。歧义由 `CONTEXT.md`、五份 `docs/domain/`、V2 更新章节、ADR 0005 和当前 OpenAPI 消解；UI guide 只作视觉参考。
- **五角色与 scope**：角色仍为 `super_admin/company_admin/store_manager/trainer/student` 单角色；公司、主门店、负责学员和本人范围由 application queries/commands 收窄。受影响族 PostgreSQL HTTP 回归 64/64 证明迁移后 scope 未漂移。
- **状态机与原子性**：本轮没有修改模型、命令、事务或锁序；全量及既有 PostgreSQL 门禁覆盖场次/预约/签到/权益、规划、档案、反馈、报告与提醒回执。学员取消仍只改变本人 Booking，管理端整场取消才批量取消并释放预占。
- **列表容量与稳定排序**：旧优化任务的“核心列表全量返回”已被后续严格整改关闭。`REST_FRAMEWORK` 使用 `PageNumberPagination`、`PAGE_SIZE=20`；OpenAPI 中全部可增长 V2 列表声明 `page` 及 `count/next/previous/results`。显式排序或模型默认排序均以 `id` 作稳定决胜键；每档最多 20 项的嵌套课时媒体数组属于领域有界集合，不需要第二层分页。
- **错误与私有媒体**：登录仍稳定区分 `invalid_credentials/account_disabled` 且避免账号枚举；统一错误信封及已识别完整性异常映射未变。媒体仍只保存私有存储键，授权 URL 最长 5 分钟，真实 MinIO 失败补偿专项通过。
- **OpenAPI/部署/迁移**：V2 artifact 保持 66 paths、147 schemas；精确生成锁及 schema 回归通过。生产设置继续强制 PostgreSQL、显式 secret/host/CORS 和 S3 配置；Docker 五个运行服务均 healthy。无新迁移且无迁移漂移。

## Changes

- 新增 7 个 V2 application query 模块并扩展训练规划 query 模块，将 17 个接口层 manager 读取迁出 HTTP 适配器。
- 更新对应 8 个 V2 适配器文件只消费 query seam。
- 新增 `backend/tests/test_v2_http_query_boundaries.py`，AST 门禁阻止 `backend/interfaces/api/v2/*.py` 再次直接访问模型 manager。
- 未改动 `docs/domain/`、公开响应 schema、`openapi/backend-v2.json`、模型、迁移、前端或 `.scratch/backend-v1/map.md`。

## Verification

- 修改前快速门禁：Django check 0 issues；迁移 `No changes detected`；领域基线验证通过；OpenAPI 聚焦 20 passed。
- TDD 红灯：`pytest backend/tests/test_v2_http_query_boundaries.py -q` → 1 failed，17 个直接 ORM 访问点。
- TDD 绿灯：同命令 → 1 passed；Django check 0 issues。
- 受影响 HTTP（SQLite）：10 个测试文件 → **64 passed**。
- 受影响 HTTP（真实 PostgreSQL 16，127.0.0.1:54329 的隔离测试库）：同组 → **64 passed**。
- 真实 MinIO（127.0.0.1:59000，独立前缀且测试清理）：`test_stage7_media_minio.py` → **3 passed**。
- OpenAPI/提醒最终合同：4 个测试文件 → **26 passed**；artifact 仍为 **66 paths / 147 schemas**。
- 部署、生产设置、数据库和媒体配置：**26 passed、1 skipped**；该 skip 是当前进程 SQLite vendor 条件，PostgreSQL 真实 HTTP 套件已另行通过。
- `pip check`：No broken requirements found。
- 最终 Django check：0 issues；`makemigrations --check --dry-run`：No changes detected；领域基线：5 files / 23 objects 通过；`git diff --check`：通过。
- 最终完整后端 SQLite：`pytest backend/tests -q --basetemp=.scratch/pytest-backend-current-contract-audit-full` → **968 passed、86 skipped、0 failed**（446.22 秒）。86 项为测试自身声明的环境/数据库专项 skip，未计作通过；本任务相关 PostgreSQL 与 MinIO 接缝已按上述独立实跑。
- 当前源码 Docker 时序补验（`scripts/verify_phase13_docker.ps1`）：
  - 隔离 Compose 项目：`newyoga-phase13-contract-audit-current`；宿主端口 frontend `18090`、backend `58080`、PostgreSQL `55439`、Redis `56479`、MinIO API/console `59100/59101`，未占用或改动现有 `5173/8000` 预览。
  - **当前源码重建已完成**：backend、frontend（`vue-tsc --noEmit && vite build`，694 modules）和 Redis 镜像均成功产出；随后 PostgreSQL、Redis、MinIO、backend、frontend 全部达到 Healthy，MinIO 初始化任务正常 Exited。
  - 第一次未全隔离原始阻断：`Bind for 127.0.0.1:56379 failed: port is already allocated`；脚本清理其隔离资源后以全端口隔离重跑。
  - 第一次全隔离性能结果：所有服务 Healthy、代理请求均为 HTTP 200，但 `Proxied API p95 is 295.82ms, budget is <200ms.`，因此脚本按设计在核心套件前失败并清理；此失败未被记作通过。
  - 同一当前源码镜像稳定复测：Django check 0 issues；迁移 `No changes detected`；真实 PostgreSQL 核心 **81 passed in 106.05s**；`phase13_core=passed`、`database=postgresql`；代理 API p95 **12.22ms**；`phase13_docker=passed`，最终退出码 0。
  - 验证结束后脚本已自动 `down --volumes --remove-orphans`，仅删除本次隔离项目的容器、网络和卷；未创建五角色数据、未输入浏览器凭据、未影响保留中的验收栈。

## Remaining

- 仅保留上述 P2：提醒规模预算，以及 V1/V2 架构文档导航整理。二者均不改变当前公开合同，也不阻断本任务交给总控独立复验。旧 Phase 13.4 镜像证据已由上述当前源码 rebuild/Healthy/PostgreSQL/p95 结果取代；冷启动 p95 抖动事实保留，稳定复测满足现有 `<200ms` 门禁。
