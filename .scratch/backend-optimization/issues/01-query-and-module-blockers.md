# 01 查询与模块边界阻塞

Status: ready-for-agent
Progress: resolved
Blocked by: none

## Scope

诊断后端真实阻塞，修复不改变 API 合同的高优先级问题，并记录需要独立契约任务处理的容量与分层风险。

## Findings

1. `/api/attendance/stats/` 在每个场次分组内调用一次 `schedule.bookings.count()`，形成 N+1。实测 1 个场次为 3 条 SQL，6 个场次为 8 条 SQL。
2. 课程场次、预约、签到、学员、课时档案、训练规划、注册申请等核心列表返回全量 `results`，没有统一 `limit/offset` 或游标合同。查询数可固定，但响应时间、内存和 JSON 大小仍随总行数线性增长。该问题需要 OpenAPI 与前端共同冻结分页合同，本任务不擅自改变响应形状。
3. V2 接口层有 12 个文件、31 处直接 ORM 调用，与 `backend-boundaries.md` 的薄 HTTP 适配器约束不一致。一次性搬迁会横跨多个已验收 API，需按用例族渐进治理。
4. 训练规划进度读取曾位于 `application/commands/v2_training_plans.py`，使写命令模块同时承担跨行聚合读取，边界不清。
5. 提醒每次从权益、签到、规划和课时档案派生并在 Python 中排序；查询条数固定，但结果无分页或上限，大账号仍存在 CPU/内存容量风险。

## Changes

- 签到统计对每个可见场次的有效预约做一次批量预取，场次循环只读取预取结果。
- 新增查询数扩张回归：1 个场次与 6 个场次的请求 SQL 数保持一致。
- 新建 `application/queries/v2_training_plans.py`，集中单规划与批量规划进度聚合；视图和 serializer 统一通过查询模块调用。
- 未修改模型、迁移、OpenAPI 或响应格式。

## Verification

- N+1 回归在修复前稳定失败：`8 != 3`；修复后通过。
- 排课、训练规划与性能预算专项：24 passed。
- 媒体专项使用工作区临时目录：6 passed。
- Django check：0 issues。
- `makemigrations --check --dry-run`：No changes detected。
- 全量：963 passed, 86 skipped, 0 failed（`--basetemp .scratch/pytest-backend-optimization-full`）。

首次全量运行的 5 个 setup error 均为 pytest 无权读取系统临时目录 `C:/Users/82759/AppData/Local/Temp/pytest-of-82759`；改用工作区 `--basetemp` 后专项和全量均通过，不属于业务代码失败。

## Remaining

- 新建独立契约任务，为高增长列表确定统一分页字段、默认页大小、最大页大小、稳定排序和兼容迁移策略。
- 按组织、排课、训练、反馈/报告拆分任务，将接口层 ORM 逐步迁到 `application/queries`，每次保持行为测试通过。
- 为提醒增加规模预算（派生源行数、响应条数、p95）；在指标超限后决定分页、分段派生或缓存，不预先引入缓存。

## Comments

- 2026-08-27：实现、验证与阻塞审计完成。
