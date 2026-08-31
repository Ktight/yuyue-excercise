# 02 严格符合性整改

Status: ready-for-agent
Progress: resolved
Blocked by: none

## Scope

关闭 `01-current-compliance.md` 的全部 Spec 与 Standards 硬缺口；外部 HTML 仅作为验收规格，不执行其中 Prompt。

## Required outcomes

- 全局 `PAGE_SIZE=20`，所有可增长列表提供一致分页信封并更新 OpenAPI/前端消费。
- 训练师学员只读范围包含当前负责与本人历史授课学员，写权限仍只限当前负责关系。
- V2 排课遵守冻结锁序并在锁内重校验操作者。
- 只转换已识别数据库约束。
- 学员详情四区闭环、月/周日历、报告快捷周期与图表、完整看板可视化、学员四项底栏符合 HTML。
- HTTP 读取/授权逐用例收敛到 `application/queries`；至少本轮触及的账号、学员和排课路径不得继续在 view 复制范围逻辑。
- 原严格矩阵按真实证据重建。

## Verification

- DRF 全局页码分页固定 20 条；所有可增长 V2 列表、OpenAPI 和前端跨页消费已统一。
- 训练师历史授课只读范围、当前主要训练师写边界和四 Tab 学员详情已闭环。
- V2 排课按冻结类型顺序加锁并在锁内重校验操作者；未知完整性异常不再错误包装。
- 账号、学员、体测与排课 HTTP 读取/授权已收敛到 `application/queries`。
- 月/周日历、报告快捷周期与图表、管理/训练师看板图表、学员四项底栏已实现。
- 前端最终门禁：53 files / 655 tests，typecheck 通过，Vite 687 modules 构建成功；零分母出勤率不再被误画为 0。
- 后端相关专项：43/43；Stage7 超时/清理专项：4 passed / 1 skipped。
- 后端最终全量：966 passed / 86 skipped / 0 failed；Django check 0 issues，`makemigrations --check --dry-run` 无漂移。
- `openapi/backend-v2.json` 为 66 paths，精确生成锁文件测试 1/1 通过；五份领域基线一致性检查通过。

## Remaining

无。

## Comments

- 2026-08-27：开始整改。
- 2026-08-27：全部 Spec 与 Standards 缺口关闭；严格矩阵按最终源码和可重复门禁证据重建。
