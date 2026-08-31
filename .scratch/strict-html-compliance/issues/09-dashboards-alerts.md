# 09 看板与智能提醒

Status: ready-for-agent
Progress: resolved
Blocked by: 08

## Goal

完成 Phase 11 的角色化指标、提醒派生、提醒回执、API 和页面跳转。

## Authoritative reconciliation

- HTML 的看板字段必须服从冻结指标口径：所有日期按 Asia/Shanghai 左闭右开；出勤率只计已完成场次且零分母为 `null`；评分只来自 1–5 分课时完成评分；会员次数和储值金额分开，不展示伪造营收、续费率或“教练绩效”。
- 看板是实时派生读模型，不保存可变聚合。超级管理员看平台，公司管理员看本公司，门店经理看主门店，训练师看个人教学，学员看本人摘要。
- HTML 的“忽略/全部已读”不能只做前端本地状态。提醒正文实时派生，只持久化当前账号对稳定提醒键的 `read/ignored` 回执；已忽略为该键终态，事实消失后自动不再返回。
- 四类提醒及接收人以后端冻结基线为准：会员 7 日内到期、负责学员 14 个完整自然日未训练、进行中规划 7 日内到期、结束超过 24 小时的草稿课时。

## Work

- 新增 `analytics.AlertReceipt`、只读后台注册和 `analytics.0001_initial`；账号与提醒键唯一，状态仅 `read/ignored`，不保存正文、严重级别、链接或看板聚合。
- 发布 `GET /api/dashboard/`，可选 `start_date/end_date`，默认当月首日至今天、最多 366 个自然日。响应按角色分为 management/trainer/student 三种精确 schema，并在查询源头应用平台/公司/门店/训练师/本人范围。
- 管理看板提供学员总数、30 日活跃学员、区间新增、课程量、当前预约量、正式出勤率、按月新增、门店课程/预约/出勤/场地利用、训练师授课与评分、次数卡/储值卡净消耗。查询数不随门店数量增长。
- 训练师看板提供授课量、服务学员数、平均评分与周趋势、负责学员出勤、今日课程和最近完成课时；学员看板提供本人完成课时、评分趋势、正式出勤、下一预约和当前规划。
- 发布提醒列表、单条已读、单条忽略和全部已读 4 组操作。提醒按 danger/warning/info 排序，已读仍显示，已忽略隐藏；重复处置幂等，`read -> ignored` 合法，`ignored -> read` 返回 `alert_ignored`。
- V2 OpenAPI 从 60 增至 65 paths；G07、ADM01、T01、T20、S01 已接入真实角色看板并完成浏览器签字，registry 为 `live`。

## Verification

- `manage.py check`：0 issues；`makemigrations --check --dry-run`：No changes detected；Python 编译检查通过。
- 看板/提醒专项与 OpenAPI 精确合同：9 passed；Phase 6–11 广义回归：30 passed、1 PostgreSQL-only skipped。
- 完整后端：`python -m pytest backend/tests -q --basetemp=D:\newyoga\.scratch\pytest-phase11-final-full-20260826` → 923 passed、86 skipped、0 failed（413.24 秒）。
- OpenAPI 使用独立 V2 urlconf 以 `--validate --fail-on-warn` 生成：65 paths、142 schemas，产物精确字节测试通过。
- 迁移在预览库副本和实际本地 SQLite 均成功应用；`showmigrations analytics` 为 `[X]`，`migrate --plan` 无待执行操作，实际库迁移前已备份。
- 稳定预览后端 `/api/` 返回 200；`/api/dashboard/`、`/api/alerts/` 匿名访问均返回 401；启动日志无待迁移警告，未旋转预览密码。
- PostgreSQL 专测覆盖同一账号/提醒键并发已读只保留一份回执；SQLite 明确 skip，不冒充服务器行锁证据。
- 2026-08-27 UI 实现新增 `api/modules/dashboard.ts`，严格建模 management/trainer/student 三种响应；ADM01 只读展示范围化学员/课程/预约/出勤/门店/训练师/权益净消耗，T01 展示今日授课与最近档案，T20 展示统一教学统计且不衍生绩效，S01 展示本人下一预约、完成课时、评分、正式出勤和当前规划。
- UI 请求只允许 `start_date/end_date`，从不提交 company/store/trainer/student scope 覆盖；专项和完整前端回归当前为 **35 files / 383 tests passed**，typecheck 与 production build 均通过。

## Final browser evidence

- 2026-08-27 公司管理员、训练师、学员真实浏览器分别验收 management/trainer/student schema、身份推导范围、零正式出勤分母和真实评分/规划/档案数据；此前五角色登录已覆盖平台、公司、主门店、负责学员、本人范围。
- 浏览器发现并修正 `course_count` 页面误称“完成课程/已完成授课”的口径错配，现固定显示“课程量/区间授课”，专项测试覆盖不再出现错误标签。
