# 08 学员反馈与阶段报告

Status: ready-for-agent
Progress: resolved
Blocked by: 07

## Goal

完成 Phase 10 的反馈、报告快照、权限、聚合口径、发布查看和 PDF 页面闭环。

## Authoritative reconciliation

- HTML 的 `StudentFeedback.student → User` 被冻结模型替换为 `StudentProfile`，并冗余公司归属；只能关联本人已完成 `ClassRecord`。
- HTML 的照片 JSON 不接受 URL；固定为最多 9 个 `student_feedback` 私有媒体引用，继承反馈对象权限并使用最长 5 分钟访问地址。
- HTML 的临时 `GET /api/reports/` 聚合不足以满足冻结基线；最终使用实时 preview 加持久化 `StageReport draft → published`，发布时重新聚合并冻结快照。
- “分享给学员”只表示发布状态，不生成永久公开链接；PDF 使用前端打印样式和浏览器打印，不持久化伪造 PDF URL。

## Work

- 新增 `feedback` 应用、`StudentFeedback` 和 `StageReport`。反馈具有课时一对一、感受枚举、私有照片与时间戳；报告具有学员内单调版本、日期、快照、评语/建议和草稿/已发布状态及数据库约束。
- 实现反馈列表/创建/详情/修改且无删除；只有学员本人写，授课训练师、当前主要训练师和管理范围只读。重复反馈、未完成档案、公司/学员停用和跨范围访问均有稳定结果。
- 启用 `student_feedback` 媒体绑定与继承授权；移除图片停止签发并创建原图/缩略图持久化删除操作。
- 实现报告实时预览、列表、创建独立草稿、详情、修改、刷新和发布。发布时重新聚合；学员只读已发布报告；主要训练师变更后旧草稿仅管理角色可见。
- 快照覆盖训练次数、完成场次出勤率、评分趋势、期初/期末身体评估、感受分布、训练师课时评语和学员反馈摘要；空分母和缺失评估返回 `null`，不保存临时 URL。
- V2 OpenAPI 从 53 增至 60 paths；T16–T19、ADM37–ADM40、T13 反馈区、S07、S10–S11 均已完成真实页面和隔离浏览器验收，成熟度为 `LIVE-V2`。

## Verification

- `manage.py check`：0 issues；`makemigrations --check --dry-run`：No changes detected；Python 编译检查通过。
- Phase 10 HTTP 状态机、快照、权限与媒体专项：4 passed；Phase 8–10 广义回归：37 passed、2 PostgreSQL-only skipped。
- OpenAPI 使用 V2 独立 urlconf `--validate --fail-on-warn` 生成：60 paths；Phase 10 + V1/V2 OpenAPI 精确产物回归 13 passed、2 PostgreSQL-only skipped。
- PostgreSQL 专测覆盖同一课时并发反馈唯一性和同一学员并发报告版本分配；SQLite 明确 skip，不冒充服务器行锁证据。
- 最终当前文件全量：`python -m pytest backend/tests -q --basetemp=D:\newyoga\.scratch\pytest-phase10-final-full-20260826` → 917 passed、85 skipped、0 failed（403.86 秒）。
- 预览库副本迁移演练与实际本地 SQLite 均已应用 `feedback.0001_initial`；`showmigrations feedback` 为 `[X]`，`migrate --plan` 为无待执行操作，并保留迁移前备份。
- 预览后端使用 bundled Python 和 `--noreload` 稳定重启；`GET /api/` 返回 200，反馈/报告匿名访问均返回 401，启动日志无待迁移警告；未重建 `.venv`、未旋转预览密码。
- 前端已完成 T16 只读反馈收件箱、T13 单课时反馈展示、T17–T19 报告预览/独立草稿/刷新/一次发布/打印，以及 ADM37–ADM40 管理范围只读监督；管理端没有反馈写入或报告生成/发布动作。
- `frontend/tests/trainer-pages.test.ts`、`admin-workspaces.test.ts` 与 `reports-api.test.ts` 覆盖字面路径、请求体、只读权限及报告版本交互；最终前端全量为 **36 files / 405 tests passed**，`vue-tsc --noEmit` 与生产构建（672 modules）通过。

## Final browser evidence

- 2026-08-27 隔离浏览器完成：学员对 completed 档案创建唯一“适中”反馈；训练师 T16/T13 与管理端 ADM37–ADM38 只读看到同一反馈且无代写/删除；训练师生成报告预览、保存版本 1 草稿并发布，发布后只剩打印/PDF 且不可编辑/刷新/撤回；学员 S10–S11 和管理端 ADM39–ADM40 读取同一冻结快照。
- 浏览器实际快照为总课次 1、评分记录 1、适中反馈 1；出勤率因场次尚未 completed 而保持 `null/—`，符合冻结口径，不以实时签到冒充正式出勤。
