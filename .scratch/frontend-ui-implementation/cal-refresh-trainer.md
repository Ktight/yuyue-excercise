# Cal 视觉刷新 — 训练师端 T01–T20

Status: complete

## 范围

- 视觉真源：`C:/Users/82759/Downloads/DESIGN-cal.md`
- 参考图：`D:/newyoga/.scratch/frontend-flow-review/browser-audit-2026-08-28/design-cal-selected-option-2.png`
- 文件所有权严格限制在 `frontend/src/views/trainer/**` 与 `frontend/src/components/trainer/**`。
- 未修改 router、layouts、global styles、API、合同、领域文档或 maturity。

## 完成内容

- `TrainerPageScaffold.vue`：统一 T01/T09–T20 等共享页的标题层级、细边框卡片、四列指标、列表、表单、筛选 pill、空态/提示态和黑色主 CTA。
- `TrainerTargetPage.vue`：TARGET 页面保持“暂未开放/零写入”语义，只替换为 Cal 的白底、12px 卡片与中性提示层级。
- `Schedule.vue`、`Booking.vue`、`CheckIn.vue`、`ScheduleForm.vue`：排课、场次名单、签到和排课表单统一为白色画布、hairline、黑色主操作和紧凑工具栏；保留全部 LIVE 状态机与权限。
- `AssessmentHistory.vue`、`AssessmentForm.vue`、`Students.vue`、`StudentDetail.vue`：学员、体测、档案卡和详情 tabs 统一 Cal 表面与控件语言。
- `ReportForm.vue`、`ClassTemplateList.vue`：快捷周期与状态 pill 收口为中性 Cal pill；无旧蓝主按钮、无渐变、无大圆角。
- 移动端：在 680/700/720px 断点下改为单列，输入/按钮最小高度 44px，页面 `overflow-x:hidden`，排课日历保留自身受控横向滚动。

## 业务边界

- 所有请求、权限、角色范围、route identity、latest-wins、single-flight、错误收敛、不可逆状态与 LIVE/PARTIAL/TARGET 成熟度均未改动。
- 页面级 route transition 未增加；继续只使用全局唯一转场边界。

## 静态复核

- 训练师范围旧主蓝 `#5b8def` / `#4775bd`：0 命中。
- 训练师范围 `linear-gradient`：0 命中。
- 17px 以上卡片圆角：0 命中。
- `git diff --check`：通过。

## 验证

- 训练师专项：13 files / 213 tests passed。
- `npm run typecheck`：通过。

## 遗留

- 真实训练师有数据会话的逐页 375px 浏览器视觉证据由总控统一执行；本窗口未切换用户会话、未输入凭据。
