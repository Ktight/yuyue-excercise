# 06 V2 课时档案、模板、媒体与批量逐人记录

Status: ready-for-agent
Progress: resolved
Blocked by: 05

## Authoritative reconciliation

- Phase 6–7 prerequisite task `05-scheduling-booking-attendance.md` is resolved and its LIVE contract is present in the V2 OpenAPI.
- The HTML Step 8.2/8.3 suggestion to persist `file_url`/`thumbnail_url` is superseded by the frozen domain baseline: V2 persists private storage keys, returns authorization-checked URLs valid for at most five minutes, and records retryable delete/cleanup operations.
- A V2 class record binds one-to-one to `Attendance` and uses `StudentProfile`, never the legacy `Course`/`Member` `TrainingRecord` pair.
- S02–S05 remain TARGET and are outside this task.

## Goal

完成 Phase 8，并把 V1 训练记录/媒体安全迁移到 Attendance 驱动的 V2 一人一档案闭环。

## Work

- 新增 V2 `ClassRecord`、`ClassMedia`、`ClassTemplate`，以一条 `present/late` Attendance 对应一份独立档案；公司、场次、学员、授课训练师、门店和日期均从权威关系派生并受数据库/模型约束保护。
- 档案状态固定为 `draft/completed`，完成不可退回且不提供删除；已有档案时禁止把签到从出勤/迟到更正为缺席/请假。
- 发布档案列表/创建/详情/修改、嵌套媒体上传/列表/修改/删除、课时模板 CRUD 和批量建档共 7 条路径，V2 OpenAPI 从 40 增至 47 paths。
- 批量建档按 HTML Step 8.5 收紧为服务端自动选取场次全部 `present/late` 签到；请求只含 `schedule_id/common_data/student_overrides`，任一非法整批回滚，客户端不能通过 `attendance_ids` 选择性漏建。
- 图片/视频只保存私有存储键；JPEG/PNG/WebP 图片生成 JPEG 缩略图，MP4/QuickTime 不生成缩略图；单文件 10 MiB、每档 20 项、访问 URL 最长 5 分钟，删除与上传失败具备持久化补偿操作。
- 训练师只写本人授课档案和个人模板；超级/公司管理员维护公司共享模板，门店经理只读；模板内容在建档时深拷贝，停用后才可删除且历史引用受保护。
- 更新 `docs/frontend/phase-2-5-backend-contract.md`、`docs/frontend/page-component-map.md` 与 mobile UI 定义；UI 总控验收后将 T11–T15、ADM33–ADM36 冻结为 `LIVE-V2`，S06–S07 继续 TARGET。
- 接到 UI 总控并发阻断后停止修改 `frontend/src`、前端测试、router 和 registry；不回滚窗口 3 的并发文案变更，由 UI 总控按所有权完成接入。

## Verification

- `showmigrations training`：0001–0007 全部 `[X]`；本地 SQLite 已应用 0006、0007。
- `makemigrations --check --dry-run`：No changes detected；`migrate --plan`：No planned migration operations。
- OpenAPI 使用 `config.v2_schema.SPECTACULAR_SETTINGS` 重新生成并校验：47 paths、0 warnings、0 errors；精确字节测试 3 passed。
- Phase 8 档案/OpenAPI/媒体补偿/签到更正聚焦回归：58 passed、11 skipped。
- 沙箱系统 Temp 不可读导致第一次全量为 899 passed、81 skipped、5 setup errors；改用工作区 `--basetemp` 后受影响媒体专项 6 passed。
- 最终当前文件全量：`python -m pytest backend/tests -q --basetemp=D:\newyoga\.scratch\pytest-phase8-final-full-20260826` → 904 passed、81 skipped、0 failed。
- UI 所有权窗口及总控验收：25 files / 176 tests 全绿，typecheck 通过，production build 通过（648 modules transformed）；新增第 176 条为 router 边界回归。
- 权威成熟度已统一：T11–T15、ADM33–ADM36 `LIVE-V2`；S06–S07 `TARGET-V2`，全局成熟度冲突扫描为零。

## Remaining

- S06–S07 保持 TARGET；本轮不扩张到 Phase 10 学员反馈。
- PostgreSQL 专用并发门禁仍由后续服务器环境验证；本地 SQLite 结果不作为行锁并发证据。
