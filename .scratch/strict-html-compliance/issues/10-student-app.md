# 10 学员端完整闭环

Status: ready-for-agent
Progress: resolved
Blocked by: 09

## Goal

完成 Phase 12 的课程、预约、日程、自助签到、反馈、训练档案、报告和导航。

## Authoritative reconciliation

- HTML 把反馈入口描述为“已签到课程”并建议 `studentCheckIn(attendanceId)`；冻结领域基线要求反馈绑定本人已完成 `ClassRecord`，而签到是在 Attendance 创建前以 Booking 为锚点。因此最终合同使用 `POST /api/bookings/{booking_id}/check-in/`，只有 `attendance.class_record_id` 非空后才开放反馈。
- HTML 建议 `/student/schedule/:id/feedback`；前端可以保留为 S07 辅助别名，但参数必须是 `record_id`，不能用 schedule/attendance ID 绕过反馈对象校验。权威业务路径仍是 `/student/records/:id`。
- 课程封面、训练师头像和反馈照片均是稳定私有媒体引用；页面必须通过 access API 获取短期 URL，不能把引用拼成永久地址。
- Phase 12 是 FE 验收阶段，但后端必须先提供无需客户端拼接或猜测的学员读模型。本任务不由后端窗口直接修改 `frontend` 页面、router 或 registry。

## Work

- 扩展场次列表/详情响应，加入课程说明、难度、私有封面、训练师头像、本人 Booking ID/状态、六值 `booking_availability` 和 `can_book`。
- 为 `/api/schedules/` 增加严格 `available=true|false` 查询；true 时由服务端筛选已发布、未来、未过截止且有余位场次，同时支持日期、门店、类型和排序组合。重复值、非法 ID、类别、状态和布尔值返回 400。
- 扩展本人预约时间线：每项直接返回 nullable Attendance，并在档案完成后返回 `class_record_id`，反馈存在后返回 `feedback_id`；训练师草稿不会经预约读模型泄露给学员。
- 新增空请求体 `POST /api/bookings/{booking_id}/check-in/`；只允许预约学员本人，服务端按开课前 30 分钟至结束前和开课后 10 分钟阈值派生出勤/迟到，重复请求等幂且不重复扣减。
- 学员资料的主要训练师摘要加入 avatar；本人档案/媒体、规划、反馈、published 报告和 student dashboard 沿用既有范围化端点。
- 预约列表查询使用单条带聚合和 select-related 的读模型，新增查询数门禁证明行数增长不会导致 N+1。
- V2 OpenAPI 从 65 增至 66 paths；S01–S13 已接真实页面并完成隔离浏览器验收，成熟度统一为 `LIVE-V2`。

## Verification

- 2026-08-27 前端首段接入时 S02–S05 曾暂标 `partial`，最终浏览器验收后已升级 `live`。S02 固定发送 `available=true` 并组合日期/门店/类别筛选；S03 只按服务端 `can_book` 与六值 `booking_availability` 开放本人预约；S04 读取无范围参数的本人 Booking 时间线且取消动作只调用 `/api/bookings/{booking_id}/cancel/`；S05 从本人时间线定位预约，并通过完全无请求体的 `/api/bookings/{booking_id}/check-in/` 获取系统判定结果。
- 前端精确契约/页面测试：`npm.cmd run test -- --run tests/student-pages.test.ts tests/scheduling-attendance-api.test.ts` → 2 files、17 tests passed；`npm.cmd run typecheck` → passed。精确断言覆盖 `available:true`、本人预约、无客户端出勤选择和无 request body 签到。
- 2026-08-27 第二、三段接入：S06 只读取本人 `completed` 档案；S07 读取本人完成档案与私有媒体，按 `class_record_id` 创建/修改唯一反馈，图片业务保存成功后才标记绑定，并提供 `/student/schedule/:id/feedback` 同守卫别名；S10 只读取 `published` 报告并保留版本；S11 直接渲染不可变 snapshot；S12 只展示 dashboard 与身体评估已有口径，不虚构连续出勤或课程维度趋势。
- 最终当前前端全量：`npm.cmd run test -- --run` → 36 files、401 tests passed、0 failed；`npm.cmd run typecheck` → passed；`npm.cmd run build` → 668 modules transformed、production build passed。生产文案门禁、80 页面注册、角色守卫、别名和精确 API 路径均在本轮回归内。

- `backend/tests/test_v2_student_journey_api.py`：5 passed。HTTP 旅程覆盖可预约筛选→本人预约→时间窗失败→空请求体自助签到→重复签到→完成课时档案→本人反馈→训练师可见→预约时间线关联→发布报告→学员可见→本人资料/看板。
- Phase 12 广义回归（排课命令/API、课时档案、反馈报告、看板提醒和 OpenAPI）：37 passed、0 failed。
- 查询数回归：本人预约从 1 条扩至 7 条时查询数不随行数增长。
- OpenAPI `--validate --fail-on-warn` 通过，当前 66 paths；精确产物回归 3 passed。新增签到动作无 requestBody，200 响应为 Attendance；场次和预约时间线 schema 均有精确断言。
- 本轮无模型变更、无需迁移；`manage.py check` 为 0 issues，`makemigrations --check --dry-run` 为 No changes detected，`migrate --plan` 为 No planned migration operations。
- 最终当前文件全量：`python -m pytest backend/tests -q --basetemp=D:\newyoga\.scratch\pytest-phase12-final-full-20260826` → 928 passed、86 skipped、0 failed（458.26 秒）。
- 本地预览已用 `scripts/start_local_preview.ps1` 以 `--noreload` 重启且未旋转密码；启动日志显示无待迁移，`GET /api/` 真实 HTTP 200，新 `POST /api/bookings/1/check-in/` 匿名请求返回预期 401，监听 PID 4572，日志位于 `.scratch/strict-html-compliance/preview-phase12.*.log`。

## Final browser evidence

- 2026-08-27 隔离浏览器完成 S02/S03 浏览并预约；S04 取消本人 Booking 后待上课列表清空、取消记录保留且权益预占释放，场次未被取消；再次预约后 S05 在窗口内空请求体签到，服务端判定 present 并只核销一次。
- 训练师从 Attendance 建立 completed ClassRecord 并关联 active 规划；学员 S06/S07 读取本人档案、创建唯一反馈；S08 显示规划 1/10；S10/S11 读取 published 版本 1 冻结报告；S01/S12 显示本人完成课时与 4 分评分，正式出勤零分母显示 `—`。
- S01–S13 registry 已升级 `live`，默认学员登录落点切换为 `/student/home`；辅助反馈别名继续复用 student-only 守卫。
