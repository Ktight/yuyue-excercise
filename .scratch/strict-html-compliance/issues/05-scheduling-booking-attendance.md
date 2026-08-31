# 05 周期排课、预约与考勤闭环

Status: ready-for-agent
Progress: resolved
Blocked by: 04

## Goal

完成 Phase 6、7：周期排课、训练师代负责学员预约、V2 API、日历、批量签到、更正、统计和 PostgreSQL 并发验收。

## Work

- 依据五份冻结领域基线和 ADR 统一排课、预约、考勤语义；预约只预占权益，首次 `present`/`late` 才核销，取消/缺席/请假释放预占，不预建“缺席”考勤。
- 补齐场次完成时间、创建人、预约创建人、场次/预约状态流水和考勤更正审计；将旧权益类型 `amount` 数据迁移为冻结值 `stored_value`。
- 实现单次/周期排课、发布、修改、取消、完成；周期规则限制周几 1–7、周数 1–52、候选不超过 366，任一冲突整批回滚。
- 实现学员本人、管理角色和训练师代当前负责学员预约；训练师不能代取消，学员取消预约不会取消整场，整场取消会批量取消预约并释放预占。
- 实现学员自助签到、人工单人/原子批量登记、带原因更正、完成场次自动补缺勤和考勤统计；重复同状态不重复扣减，不同状态必须走更正。
- 固定相关事务的加锁顺序，并增加 PostgreSQL 专用容量与权益余额并发用例；SQLite 环境只验证普通逻辑，不作为行锁并发证据。
- 发布 11 条新增 scheduling/booking/attendance 路径到 `openapi/backend-v2.json`，总路径数由 22 增至 33；实际基础路径保持 `/api/`，不增加虚构 `/v2` 前缀。
- 接入 ADM26–ADM30、T02–T04 真实页面和路由；S02–S05 明确保留 `TARGET`，不因后端具备 student 权限语义而冒充已上线。
- 更新 `docs/frontend/phase-2-5-backend-contract.md` 与 `docs/frontend/page-component-map.md`，消除 Phase 6–7 “未开放”、URL 前缀和页面成熟度冲突，并向前端任务发送冻结结论。

## Verification

- `python backend/manage.py check`：0 issues。
- `python backend/manage.py makemigrations --check --dry-run`：No changes detected。
- `python backend/manage.py spectacular --urlconf config.v2_urls --custom-settings config.v2_schema.SPECTACULAR_SETTINGS --validate --fail-on-warn`：通过，无警告。
- 排课/预约/考勤/OpenAPI 聚焦回归：18 passed、2 skipped；2 个跳过项均为显式 PostgreSQL 专用并发测试。
- 旧学员最近上课日期夹具与媒体临时目录问题复验：7 passed；旧夹具已补齐已完成场次必须具备的 `completed_at`。
- `npm run typecheck`：通过。
- `npm test`：18 files、93 tests 全部通过。
- `npm run build`：Vue TypeScript 检查及 Vite production build 通过，618 modules transformed。
- `python -m pytest backend -q --basetemp D:\newyoga\.scratch\strict-html-compliance\pytest-task05-full`：892 passed、81 skipped、0 failed；跳过项包含依赖 PostgreSQL 或外部对象存储的环境专用测试。

## Remaining

- PostgreSQL 专用并发用例已实现，但本机没有运行中的 PostgreSQL/Docker 服务；服务器实跑证据移交任务 11 的生产/E2E 门禁。当前 `resolved` 表示 Phase 6–7 实现与本地合同验收完成，不表示 PostgreSQL 并发门禁已经通过。

## Comments

- 2026-08-26：前端成熟度精确冻结为 ADM26–ADM30、T02–T04 `LIVE`；S02–S05 仍为 `TARGET`。API 可用性与页面上线状态分开判断。
