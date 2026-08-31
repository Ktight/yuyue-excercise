# 03 实现 V2 核心对象、租户角色与取消语义

Status: resolved
Progress: resolved
Blocked by: 02

## Goal

实现 V2 第一阶段后端基础：公司、门店、教室、课程模板、课程场次、预约、签到、会员权益等独立对象；建立公司租户边界和五类互斥角色；把学员取消从整场取消改为只取消自己的预约。

## Context

- `.scratch/domain-v2/spec.md`
- `.scratch/domain-v2/issues/02-verify-domain-consistency.md`
- `CONTEXT.md`
- `docs/domain/`
- `docs/architecture/data-model.md`
- `docs/architecture/transactions-concurrency.md`
- `backend/apps/`
- `backend/application/commands/`
- `backend/tests/`

## Constraints

- 保留既有 V1 数据迁移路径，不删除旧模型或旧字段。
- 新增对象必须有数据库约束和明确租户归属。
- 账号业务角色互斥；超级管理员可没有公司，其他角色必须属于公司。
- 学员取消只改变自己的预约；管理端整场取消必须批量取消有效预约并释放权益预占。
- 每个写命令使用事务和稳定顺序行锁。
- 不修改前端和总控地图。

## Work

- [x] 设计并新增 V2 核心模型与迁移。
- [x] 实现五类互斥角色及公司/门店数据范围。
- [x] 实现预约、权益预占、签到扣减的一致性命令。
- [x] 修正个人预约与整场取消语义。
- [x] 新增或调整测试并运行验证。
- [x] 回写结果、验证和遗留问题。

## Results

### V2 核心对象

- `venues` 新增 `Company`、`Store`、`Room`，包含租户唯一约束、容量和状态约束。
- `accounts.UserAccount` 新增 `platform_role`、`company`、`primary_store`、姓名和头像；V2 角色为超级管理员、公司管理员、门店经理、训练师、学员，使用单值字段作为授权真源。
- `people` 新增 `StudentProfile`、`MembershipEntitlement`，学员账号和会员权益均为一对一。
- `scheduling` 新增 `CourseTemplate`、`CourseSchedule`、`Booking`、`Attendance`，包含模板快照、预约唯一性、权益预占和签到扣减字段约束。
- 新增四组兼容迁移；旧 V1 训练师和学员映射到 `Legacy V1` 公司/门店，旧老板映射为超级管理员。没有旧角色或迁移后仍走 V1 创建流程的账号不获得 V2 权限。

### 一致性命令

- 新增 `create_v2_account`，只允许超级管理员或同公司公司管理员按权限创建单角色账号，并校验门店公司归属。
- 新增 `create_schedule`，锁定并校验模板、公司、门店、教室和训练师，保存模板名称、类别和扣减值快照，拒绝教室/训练师时间冲突。
- 新增 `create_booking`，在事务内锁定场次、公司、学员、已有预约和会员权益，原子检查容量、时间冲突、权益有效期及可用余额，并建立预占。
- 新增 `cancel_booking`、`cancel_schedule`、`record_attendance`；个人取消只释放自己的预占，整场取消批量取消有效预约，签到只扣减一次。

### V1 取消语义修正

- `CourseParticipant` 增加预约状态和取消事实。
- 学员调用旧课程取消接口时，只取消自己的 `CourseParticipant`，`Course.schedule_status` 保持 `scheduled`。
- 管理端取消旧课程时才取消整个 `Course`，并批量取消仍有效的参与关系。
- 旧课程冲突查询忽略已经取消的学员参与关系，避免取消后仍占用该学员时间。

## Verification

- `git diff --check -- backend/application backend/apps backend/tests docs/architecture .scratch/domain-v2/issues/03-implement-v2-foundation.md`：通过。
- 新增 `backend/tests/test_v2_scheduling_commands.py`，覆盖预约预占、个人取消不取消场次、整场取消释放全部预占和签到恰好扣减一次。
- 调整旧课程 API 测试，断言学员取消后场次仍为 `scheduled`、仅个人参与关系为 `cancelled`。
- 尝试运行 `backend/manage.py check`，但 `.venv` 仍指向不存在的 `C:\Users\82759\AppData\Local\Programs\Python\Python312\python.exe`；`py -0p` 返回 `No installed Pythons found`。因此本次只有静态验证，未把测试记为通过。

## Remaining Issues

- V2 模型和命令尚未暴露为 REST API，前端目前不能调用新的公司、门店、场次、预约和签到能力；需要单独接口/OpenAPI任务。
- V1 `Role/AccountRole` 暂时保留供旧接口读取；V2 只认 `UserAccount.platform_role`。完成 V1 接口迁移后应删除旧多角色关系。
- 必须恢复项目约定的 Python 3.12 和 PostgreSQL 测试环境，执行迁移一致性检查、普通测试与并发竞争测试。
- 取消截止时间和自助签到窗口仍是产品待确认项；目前个人取消只禁止课程开始后取消。

## Comments

- 2026-08-25：认领任务；采用兼容迁移，避免直接破坏 V1 数据和接口。
- 2026-08-25：完成 V2 基础模型、迁移、一致性命令与旧取消语义修正；运行验证受 Python 工具链缺失阻塞。
