# 04 加固 V2 逻辑与数据一致性

Status: done
Progress: completed
Blocked by: 03

## Goal

修复 V2 基础实现中已复现的权限越界、状态机矛盾、零扣减、历史排课、学员账号孤儿数据和数据库约束缺口，补齐回归测试并保持 V1 兼容测试通过。

## Context

- `.scratch/domain-v2/spec.md`
- `.scratch/domain-v2/issues/03-implement-v2-foundation.md`
- `CONTEXT.md`
- `docs/domain/权限矩阵.md`
- `docs/domain/业务规则.md`
- `docs/domain/数据字典.md`
- `backend/application/commands/accounts.py`
- `backend/application/commands/v2_scheduling.py`
- `backend/apps/accounts/models.py`
- `backend/apps/people/models.py`
- `backend/apps/scheduling/models.py`
- `backend/tests/test_v2_scheduling_commands.py`

## Test Seams

- V2 账号创建公开命令 `create_v2_account`。
- V2 排课、预约、取消与签到公开命令。
- `CourseSchedule`、`CourseTemplate` 和账号租户字段的数据库约束。
- 旧 V1 scheduling 模型集合测试只验证兼容对象仍存在，不再排斥 V2 对象。

## Constraints

- 本地普通逻辑使用 SQLite 测试；PostgreSQL 行锁竞争留给服务器专项测试。
- 学员自助签到窗口固定为开课前 30 分钟至场次结束前，且只能登记出勤。
- 已有任何签到的预约不得取消；已有出勤或迟到的场次不得取消。
- 不修改前端和 V1 OpenAPI；V2 REST API 仍不在本任务范围。
- 先写失败测试，再做最小修复；每个垂直切片单独验证。

## Work

- [x] 拆分排课、预约和签到权限。
- [x] 加固取消与签到状态机。
- [x] 修复零扣减、历史排课和恢复预约审计。
- [x] 原子创建学员账号、档案和会员权益。
- [x] 补齐数据库枚举与取消字段约束及迁移。
- [x] 修正过期 V1 模型测试并运行完整 SQLite 套件。
- [x] 回写结果、验证和遗留风险。

## Results

- 训练师只可为本人授课场次登记签到，不能代学员预约、取消预约或取消场次；公司管理员和对应门店经理保留管理权限。
- 学员自助签到限制为开课前 30 分钟至场次结束前且只能登记出勤；停用账号或档案不能预约和签到。
- 有签到记录的预约不能取消；场次开始后不能取消；已有出勤或迟到记录的场次不能取消。
- 零成本课程不创建无效权益预占；取消后恢复预约会刷新预约时间；禁止创建已开始场次。
- `create_v2_account` 在一个事务中创建学员账号、学员档案和会员权益，拒绝空姓名、缺少会员字段和非学员携带会员字段。
- 新增 `0006_v2_consistency_constraints.py`，在数据库层约束课程模板/场次枚举、类型容量和取消字段形状。
- V1 scheduling 测试改为验证旧模型仍注册，不再错误排斥 V2 模型。

## Verification

- `pytest backend/tests/test_v2_account_commands.py backend/tests/test_v2_scheduling_commands.py backend/tests/test_v2_scheduling_constraints.py -q`：22 passed（追加非学员会员字段测试后账号文件为 3 passed）。
- `pytest backend/tests -q`：841 passed, 79 skipped；跳过项包含 PostgreSQL 专属测试。
- `python backend/manage.py check`：0 issues。
- `python backend/manage.py makemigrations --check --dry-run`：No changes detected。
- `git diff --check`：通过。

## Remaining Issues

- PostgreSQL 的真实行锁竞争、死锁监控和隔离级别行为必须在服务器数据库执行专项套件；SQLite 只能验证事务结果和约束形状。
- V2 尚未提供账号停用/恢复和角色变更公开命令；后续实现时必须加入“公司至少保留一个正常公司管理员”及历史引用不可改角色/公司规则。
- V2 REST API 不在本任务范围，本次验证的是领域命令与数据库层。

## Comments

- 2026-08-25：根据 SQLite 内存反例验收创建任务；公开命令和数据库约束作为已确认测试边界。
- 2026-08-25：完成权限、状态机、权益、账号原子创建和数据库约束加固；完整 SQLite 回归通过。
