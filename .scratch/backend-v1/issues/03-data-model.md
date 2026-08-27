# 03 Django 数据模型与约束设计

Status: ready-for-agent
Progress: resolved
Type: design
Blocked by: 01

## 目标

将概念对象和逻辑字段转换成可实施的 Django 模型、关系、约束和迁移顺序。

## 必读上下文

- `docs/architecture/backend-boundaries.md`
- `docs/domain/文档对象.md`
- `docs/domain/数据字典.md`
- `docs/domain/业务规则.md`

## 交付物

- `docs/architecture/data-model.md`

## 验收标准

- 每项业务事实只有一个持久化位置。
- 唯一约束、检查约束、外键删除行为和索引意图明确。
- 区分数据库可保证的约束与必须由服务层保证的规则。
- 说明 SQLite 与 PostgreSQL 的能力差异，但不写通用部署教程。

## Answer

### 结果摘要

已完成 `docs/architecture/data-model.md`，将领域对象映射到 `accounts`、`people`、`venues`、`scheduling`、`training` 五个持久化 Django 应用。文档明确了模型字段、关系、唯一/检查约束、外键删除行为、索引意图、数据库与服务层的规则边界，以及无循环的迁移顺序。

### 改动文件

- 新增 `docs/architecture/data-model.md`。
- 更新本任务文件的进度与交接答案。
- 更新 `.scratch/backend-v1/map.md` 中任务 03 的进度和决策摘要。
- 未修改 `docs/domain/` 业务基线。

### 验证命令与结果

执行 PowerShell 结构检查，确认交付文件存在，并逐项检查五个事实所有者、`UniqueConstraint`、`CheckConstraint`、删除策略、索引意图、数据库/服务层边界、SQLite/PostgreSQL 差异和迁移顺序章节。结果全部为 `True`，五个应用无缺失；文件为 UTF-8 Markdown，共 209 行、19378 字节。

本任务只交付设计文档，项目当前尚无 Django 模型代码，因此没有可执行的迁移或测试命令。

### 设计决定

- 主键统一使用 `BigAutoField`；核心对象保留创建/更新时间，媒体以 `uploaded_at` 作为唯一创建时间事实。
- 账号状态只持久化在 `UserAccount.status`，认证 `is_active` 从该状态派生；业务角色只存于 `Role` 与 `AccountRole`。
- 所有历史关系使用 `PROTECT`；当前教练解除必须显式置空，不能由删除隐式触发。
- 课程展示状态、资源占用、分配历史和规划历史不落库，避免重复事实。
- 单行枚举、字段组合和一对一事实由数据库约束保证；角色组合、状态迁移、跨对象权限、时间冲突及依赖“不存在”事实的规则由 `application` 命令在事务与锁内保证。
- V1 不采用 PostgreSQL 专属 exclusion constraint；排课通过锁定资源行并查询正常重叠课程保证，必须由 PostgreSQL 并发测试验收，SQLite 只验证普通逻辑。
- 迁移顺序固定为自定义用户与角色、角色种子、人员、场馆、课程、训练对象，避免跨应用循环依赖。

### 遗留问题

- 媒体格式、大小、数量和物理存储/清理方案仍由后续媒体设计决定；模型只保存存储键与元数据。
- 手机号等输入格式规范尚未由业务基线确定；数据库只保证规范化后精确值唯一。
- 是否保留教练和场馆的低基数状态索引，应在产生真实 PostgreSQL 查询计划后确认，不影响模型事实与约束设计。
