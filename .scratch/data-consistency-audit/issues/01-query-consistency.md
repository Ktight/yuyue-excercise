# 01 修复查询一致性与冗余

Status: ready-for-agent
Progress: resolved
Blocked by:

## Goal

修复学员场次预约计数重复 JOIN，并消除门店、训练规划、课时档案和学员最新评估查询中的 N+1 或过度读取。

## Implemented

- 学员场次可见性使用相关 `Exists` 子查询，不再为可见性第二次 JOIN 预约表；预约聚合只计算一次。
- 门店教室排序进入 `Prefetch` 并通过 `to_attr` 消费，避免 serializer 重新查询。
- 训练规划进度新增批量聚合；列表按全部规划一次取得汇总和周趋势。
- 课时档案列表按唯一规划批量取得进度，批量建档响应复用同一入口。
- 学员列表用相关子查询只读取最新身体评估字段，移除完整评估历史预取。
- 新增四组公开 REST 行为/查询预算回归测试。

## Verification (2026-08-27)

- 定向模块：`test_v2_student_journey_api.py`、`test_v2_organization_api.py`、`test_v2_training_plan_api.py`、`test_v2_student_api.py` → **30 passed**。
- 完整后端：`pytest backend/tests -q` → **962 passed, 86 skipped, 0 failed**。
- `manage.py check` → 0 issues；`makemigrations --check --dry-run` → No changes detected。
- 真实隔离 PostgreSQL 回滚探针：有效预约实际 2、接口 2；门店 1→6 行均为 2 次业务查询；规划 1→6 行均为 3 次业务查询；学员列表为 1 次业务查询且最新评估照片保持数组类型。公开接口测试另证明课时档案 1→6 行查询数固定。
- `newyoga-strict-e2e` backend、frontend、PostgreSQL、Redis、MinIO 全部 healthy；探针数据均在事务内回滚，现有隔离验收数据未改变。

## Remaining

- 当前多数列表按已冻结合同仍不分页；这是后续容量契约扩展，不属于本次兼容性修复。
