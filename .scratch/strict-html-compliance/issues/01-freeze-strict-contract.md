# 01 冻结严格符合合同与差距矩阵

Status: ready-for-agent
Progress: resolved
Blocked by: 无

## Goal

把参考 HTML 的全部 Step 转为仓库可执行的严格验收合同，显式解决与现有领域/ADR 的冲突，并建立不可用“基本符合”关闭的差距矩阵。

## Work

- [x] 提取 13 Phase、64 Step 及验证标准。
- [x] 定义需求权威顺序与公开测试接缝。
- [x] 记录 JWT 与 V1 Session 的兼容决策。
- [x] 修正训练师代预约权限基线。
- [x] 建立逐 Step 当前状态矩阵。
- [x] 拆分后续垂直实施任务。

## Verification

- HTML 结构化提取结果：64 Step。
- `matrix.md`：64 行 Step 条目，当前仅 9 项标记 `passed`。
- 领域权限矩阵已将训练师代预约与代取消拆分。
- ADR 0005 已记录 V2 JWT 与 V1 Session 的兼容边界。

## Remaining Issues

- 后续任务必须逐条把 `partial`/`missing` 转为具有证据的 `passed`。
- 前端当前为空，恢复或重建将在前端基础任务中独立处理。

## Comments

- 2026-08-25：用户拒绝“基本符合”，明确要求严格符合参考实施方案。
