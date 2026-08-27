# 01 后端模块边界与代码分层

Status: ready-for-agent
Progress: resolved
Type: design
Blocked by: none

## 目标

确定 Django 后端的应用边界、依赖方向和业务逻辑落点，为后续模型与 API 设计提供稳定骨架。

## 必读上下文

- `docs/domain/系统范围.md`
- `docs/domain/文档对象.md`
- `docs/domain/业务规则.md`

## 交付物

- `docs/architecture/backend-boundaries.md`
- 如形成不可轻易撤销的选择，新增对应 ADR。

## 必须回答

- Django 应用如何拆分，为什么这些边界足够小但不碎。
- 模型、查询、命令、权限校验和事务分别放在哪里。
- 如何避免视图层承载业务规则。
- 哪些模块可以依赖哪些模块，哪些依赖禁止出现。

## 验收标准

- 五份核心业务对象均有明确归属。
- 跨对象用例有唯一协调入口。
- 方案能支持后续测试替换和 PostgreSQL 事务实现。
- 不创建业务代码。

## Answer

### 结果摘要

完成后端模块边界与代码分层设计。方案采用五个持久化 Django 应用（`accounts`、`people`、`venues`、`scheduling`、`training`），并用不持有模型的项目级 `application` 层作为跨对象写用例、权限和事务的唯一协调入口。HTTP 适配器保持薄层，不直接访问 ORM 或承载业务规则。

领域文档列出的用户账号、教练、会员、场馆、课程、训练规划、训练记录及训练记录媒体均已明确唯一归属。文档同时规定了模型、selector、命令、policy、事务与外部端口的落点，以及允许和禁止的依赖方向。

### 改动文件

- 新增 `docs/architecture/backend-boundaries.md`：应用拆分、对象归属、代码分层、跨对象用例入口、权限/事务落点、依赖规则和测试替换边界。
- 新增 `docs/adr/0001-separate-persistence-apps-from-use-case-coordination.md`：记录持久化应用与跨对象协调层分离的架构决定。
- 更新 `.scratch/backend-v1/issues/01-backend-boundaries.md`：认领、结果与完成状态。
- 更新 `.scratch/backend-v1/map.md`：任务状态、决策摘要和任务路径。

未创建业务代码，未修改 `docs/domain/` 业务基线。

### 验证

执行文档存在性和关键验收词检查：

```powershell
$files = @(
  'docs/architecture/backend-boundaries.md',
  'docs/adr/0001-separate-persistence-apps-from-use-case-coordination.md'
)
$files | ForEach-Object { Get-Item -LiteralPath $_ }
rg -n "用户账号|教练|会员|场馆|课程|训练规划|训练记录|训练记录媒体|唯一入口|transaction\.atomic|select_for_update|PostgreSQL|禁止" docs/architecture/backend-boundaries.md
rg -n "Status: accepted|五个|application|事务|repository" docs/adr/0001-separate-persistence-apps-from-use-case-coordination.md
```

结果：两份交付物存在；架构文档覆盖全部对象归属、唯一协调入口、事务和 PostgreSQL 验证要求、依赖禁令；ADR 为 `accepted` 并记录五个应用、应用层事务协调和不引入通用 repository 的决定。

### 设计决定

- 按业务事实所有权划分五个持久化应用，不采用一模型一应用。
- 项目级 `application` 包是跨对象写用例的唯一协调层，也是公开命令的事务边界。
- 模型约束归拥有者应用；低层只读 ORM 组合归 selector；调用者可见查询归应用查询；对象级授权由应用层组合纯 policy。
- view/serializer 只转换输入输出，不直接访问 ORM、实现业务规则或捕获数据库异常拼响应。
- 持久化应用不反向依赖协调层，不互相调用公开命令；需要反向业务查询的操作上提到 `application`。
- 不建立通用 ORM repository；时钟、文件存储等真实外部能力通过小端口支持测试替换。
- PostgreSQL 的 `transaction.atomic()`、行锁、固定锁顺序与并发冲突转换必须由后续专项集成测试验证，SQLite 不作为并发正确性证据。

### 遗留问题

- 媒体存储的具体实现尚未决定；本任务只确定通过应用端口隔离，留待对应后续设计，不阻塞本边界方案。
- API 契约、模型字段/数据库约束和具体 PostgreSQL 并发测试方案分别属于后续设计任务，本任务未提前展开。
