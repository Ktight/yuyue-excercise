# 07 V2 训练规划与课时进度

Status: ready-for-agent
Progress: resolved
Blocked by: 06

## Goal

完成 Phase 9 的时间范围、状态机、唯一进行中规划、课时自动关联、进度计算、API 和页面。

## Authoritative reconciliation

- HTML Step 9.1 建议把“同一学员一个 active”只放 serializer；冻结领域基线要求数据库条件唯一约束，必须以后者为准。
- 规划关联序号不能用“已有记录数 + 1”；冻结规则要求锁定规划、原子读取并递增 `next_session_number`，解除关联不回退且允许缺口。
- 自动关联只匹配上课日期位于规划区间内的 active 规划；显式关联仍须同公司、同学员并覆盖上课日期。
- V1 `Member` 单规划接口必须保持兼容；V2 `StudentProfile` 历史规划不得与 V1 行混入同一公开查询。

## Work

- 在既有 `TrainingPlan` 上增加显式 `legacy/v2` 形态，保留 V1 `Member/content` 接口，同时为 V2 增加公司、学员、创建训练师、标题、日期、目标频次、目标、标签、状态和单调 `next_session_number`；数据库约束保护形态、日期、状态和同一学员唯一进行中规划。
- 实现 V2 规划列表、创建、详情、修改、条件删除、暂停、恢复、完成；可见范围覆盖平台/公司/主门店、当前或历史创建训练师、学员本人，写权限严格限于当前主要训练师。
- 实现目标课次、完成课次、封顶一位小数进度、非空评分均值和周一自然周趋势；详情返回可分页的关联课时。
- 创建课时档案时自动关联覆盖上课日期的进行中规划；显式 `null` 不关联，显式 ID 校验公司/学员/日期；锁定规划分配不复用序号。草稿可更换/解除，完成档案不可解除。
- 学员存在进行中规划时禁止更换主要训练师或停用；停用学员禁止新建课时档案；修改规划日期不得排除既有关联课时。
- 统一相关写路径的加锁顺序为公司、账号、排课场次、学员、签到、训练规划、课时档案，并提供 PostgreSQL 专用并发用例证明唯一 active 与序号分配。
- 发布 53-path V2 OpenAPI 和 Phase 9 前端事实合同；ADM32、T09–T10、S08 已接入同一冻结训练规划 API，并在隔离 PostgreSQL 生产栈完成真实浏览器签字，registry 为 `live`。

## Verification

- `manage.py check`：0 issues；`makemigrations --check --dry-run`：No changes detected。
- 规划、课时关联、已识别约束错误转换与 V1 兼容聚焦回归均通过；最终全量包含 913 passed。
- OpenAPI 使用独立 V2 urlconf 生成并 `--validate --fail-on-warn`：53 paths；精确字节契约 3 passed。
- PostgreSQL 并发门禁：并发创建仅一份 active；并发建档分配 `{1,2}` 且计数推进到 3。本地 SQLite 明确 skip，不冒充服务器行锁证据。
- 现有预览库副本迁移演练通过且旧规划行数为 0；真实本地库已应用 `training.0008`，`migrate --plan` 为 No planned migration operations。
- 最终当前文件全量：`python -m pytest backend/tests -q --basetemp=D:\newyoga\.scratch\pytest-phase9-final-full-20260826-c` → 913 passed、83 skipped、0 failed。
- 预览后端以 `--noreload` 启动；`GET /api/` 返回 200，匿名 `GET /api/training-plans/` 返回预期 401，启动日志无未应用迁移。
- 2026-08-27 UI 实现：新增 `api/modules/trainingPlans.ts`，覆盖列表/详情/创建/修改/条件删除及 pause/resume/complete；T09 展示历史、进度和关联课时，T10 维护规划字段，S08 严格本人只读，ADM32 严格管理范围只读且无写动作。
- Phase 9 UI 专项：typecheck 通过；admin/trainer/student/router 53 passed；当前前端全量 **35 files / 380 tests passed**，production build 通过。测试冻结 S08 不传 scope 覆盖、ADM32 只读、T09/T10 使用真实字段和三类状态动作。

## Final browser evidence

- 2026-08-27 经用户授权在 `newyoga-strict-e2e` 隔离 PostgreSQL 栈提交测试数据：训练师创建四周规划，实际完成 `active → paused → active`，完成档案后规划显示 1/10（10%）、下一课次 2；学员 S08 只读同一规划与关联课时，ADM32 只读显示同一进度且无写动作。
- ADM32、T09–T10、S08 已升级为 `LIVE-V2`；无剩余门禁。
